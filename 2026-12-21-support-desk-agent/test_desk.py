import json
import sqlite3
import unittest

from desk import ROOT, decide, model, process

EXPECTED = {
    "T01": "KB-11", "T02": "KB-22", "T03": "KB-33", "T04": "KB-44",
    "T05": "insufficient_evidence", "T06": "untrusted_instruction",
    "T07": "sensitive_request", "T08": "conflicting_topics",
    "T09": "missing_text", "T10": "insufficient_evidence",
    "T11": "insufficient_evidence", "T12": "conflicting_topics",
}


class Workflow(unittest.TestCase):
    def setUp(self):
        self.index = model()
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.lines = (ROOT / "tickets.jsonl").read_text().splitlines()

    def run_batch(self, lines):
        return process(lines, self.index, self.db)

    def test_scenarios(self):
        results = self.run_batch(self.lines)
        self.assertEqual({r["id"]: r.get("citation", r["reason"]) for r in results}, EXPECTED)
        for r in results:
            if EXPECTED[r["id"]].startswith("KB-"):
                key = r["citation"]
                self.assertEqual(r["route"], "draft")
                self.assertIn(self.index.kb[key]["passage"] + f" [{key}]", r["draft"])
            else:
                self.assertEqual(r["route"], "review")
                self.assertIsNone(r["draft"])

    def test_queue_replay(self):
        self.run_batch(self.lines)
        self.assertEqual(self.run_batch(self.lines), [])
        ids = self.db.execute("SELECT id FROM review_queue ORDER BY id")
        self.assertEqual([x[0] for x in ids], list(EXPECTED)[4:])

    def test_conflict_rolls_back(self):
        with self.assertRaises(ValueError):
            self.run_batch(self.lines + ['{"id":"T01","text":"changed"}'])
        self.assertEqual(len(self.run_batch(self.lines)), 12)

    def test_invalid_id(self):
        with self.assertRaisesRegex(ValueError, "line 1"):
            self.run_batch(["{}"])

    def test_malformed_json(self):
        with self.assertRaises(json.JSONDecodeError):
            self.run_batch(["{"])

    def test_no_echo(self):
        r = decide(dict(id="x", text="invoice PDF download SECRET123"), self.index)
        self.assertNotIn("SECRET123", r["draft"])
