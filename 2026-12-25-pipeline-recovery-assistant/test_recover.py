import json
import sqlite3
import tempfile
import unittest

from recover import ROOT, aggregate, load, report, setup, tick


class Recovery(unittest.TestCase):
    def setUp(self):
        self.logs, self.data = load()
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        setup(self.db)

    def test_routes(self):
        self.assertEqual(tick(self.db, self.logs, self.data), 4)
        self.assertEqual(tick(self.db, self.logs, self.data), 2)
        result = report(self.db)
        self.assertEqual([r["attempts"] for r in result["jobs"]], [1, 2, 2, 0, 0, 0, 1])
        self.assertEqual([r["run"] for r in result["review"]], list("CDEFG"))
        self.assertEqual(result["review"][0]["reason"], "limit_reached")
        self.assertEqual(result["review"][-1]["code"], "SCHEMA")
        self.assertEqual(result["jobs"][0]["total_cents"], 1625)
        self.assertEqual(result["jobs"][1]["total_cents"], 800)

    def test_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            for expected in (4, 2, 0):
                db = sqlite3.connect(folder + "/run.db")
                try:
                    setup(db)
                    self.assertEqual(tick(db, self.logs, self.data), expected)
                    if expected == 0:
                        self.assertEqual(report(db), json.loads((ROOT / "example.json").read_text()))
                finally:
                    db.close()

    def test_duplicate_and_conflict(self):
        tick(self.db, self.logs * 2, self.data)
        before = report(self.db)
        self.assertEqual(len(before["audit"]), 11)
        self.data["east"]["rows"].clear()
        with self.assertRaises(ValueError):
            tick(self.db, self.logs, self.data)
        self.assertEqual(report(self.db), before)

    def test_rollback(self):
        def interrupt(batch, attempt):
            if batch["faults"]:
                raise RuntimeError("interrupted")
            return aggregate(batch, attempt)
        with self.assertRaises(RuntimeError):
            tick(self.db, self.logs, self.data, interrupt)
        self.assertFalse(report(self.db)["jobs"])
        self.assertFalse(report(self.db)["audit"])
        self.assertEqual(tick(self.db, self.logs, self.data), 4)

    def test_validation(self):
        for name, code in [("legacy", "SCHEMA"), ("returns", "QUALITY")]:
            self.assertEqual(aggregate(self.data[name], 1), (code, None))

    def test_unknown_code(self):
        def forbidden(*args):
            self.fail("Unexpected execution")
        self.assertEqual(tick(self.db, self.logs[3:6], self.data, forbidden), 0)

    def test_fault_cannot_fake_success(self):
        with self.assertRaises(ValueError):
            aggregate({"faults":["OK"], "rows":[]}, 1)

    def test_resume_without_log_replay(self):
        tick(self.db, self.logs, self.data)
        self.assertEqual(tick(self.db, [], {}), 2)
        self.assertEqual(tick(self.db, [], {}), 0)
