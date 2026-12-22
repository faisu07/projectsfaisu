import json
import unittest
from reconcile import ROOT, reconcile


class Scenarios(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "invoices.txt").read_text()
        self.ledger = json.loads((ROOT / "ledger.json").read_text())

    def batch(self):
        return reconcile(self.text, self.ledger)

    def test_all_documents(self):
        duplicate = ["duplicate_invoice", "over_order", "over_received_qty"]
        expected = [[], ["price_mismatch"], ["missing_receipt"], ["missing_order_line"],
                    duplicate, duplicate, ["total_mismatch"], ["over_received_qty"],
                    ["over_received_qty"], ["parse_error"]]
        self.assertEqual([d["issues"] for d in self.batch()], expected)

    def test_evidence(self):
        rows = self.batch()
        self.assertEqual(rows[0]["lines"][0]["receipts"], {"R1": 1, "R2": 2})
        self.assertEqual(rows[1]["lines"][0]["variance_cents"], 100)
        self.assertEqual(rows[4]["related_documents"], [5, 6])
        self.assertEqual(rows[6]["computed"], 2800)
        self.assertEqual(rows[9]["detail"], "invalid item at line 2")

    def test_late_receipt(self):
        self.ledger["receipts"].append(["R9", "P16", "DESK", 1])
        self.assertEqual([d["status"] for d in self.batch()[7:9]], ["matched"] * 2)

    def test_receipt_replay(self):
        self.ledger["receipts"].append(self.ledger["receipts"][0])
        with self.assertRaisesRegex(ValueError, "invalid receipt R1"):
            self.batch()

    def test_vendor_scope(self):
        self.text = self.text.replace("A105 | Vendor NORTH", "A105 | Vendor EAST", 1)
        flags = self.batch()[4]["issues"]
        self.assertIn("wrong_vendor", flags)
        self.assertNotIn("duplicate_invoice", flags)

    def test_split_lines(self):
        self.text = self.text.replace("CABLE 3 x 4.25", "CABLE 2 x 4.25\nCABLE 2 x 4.25")
        self.assertIn("over_order", self.batch()[0]["issues"])

    def test_cent_precision(self):
        self.text = self.text.replace("42.75", "42.76")
        self.assertEqual(self.batch()[0]["issues"], ["total_mismatch"])

    def test_recovery(self):
        self.text = self.text.replace("TRAY ?", "TRAY 1")
        self.assertEqual(self.batch()[-1]["status"], "matched")
