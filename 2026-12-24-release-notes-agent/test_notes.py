import json
import re
import unittest
from notes import ROOT, compile_notes, render


class Scenarios(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "snapshot.json").read_text())

    def build(self):
        return compile_notes(self.data)

    def test_all_routes(self):
        result = self.build()
        self.assertEqual([r["decision"] for r in result["decisions"]],
                         ["draft", "draft", "reverted", "unsupported_or_unsafe",
                          "internal", "draft", "duplicate", "unmerged", "missing_issue"])
        self.assertEqual(result["disabled"], {"C03": ["C07"]})
        self.assertEqual(len(result["changes"]), 3)

    def test_links_and_deduplication(self):
        files = render(self.build())
        draft = files["draft.md"]
        self.assertEqual(draft.count("filter orders by warehouse"), 1)
        links = re.findall(r"evidence.md#(\w+)", draft)
        self.assertEqual(len(links), 11)
        for link in links:
            self.assertIn(f"## {link.upper()}\n", files["evidence.md"])

    def test_claim_recovery(self):
        self.assertNotIn("80%", render(self.build())["draft.md"])
        self.data["prs"][3]["note"] = "Reports reuse cached totals."
        self.assertEqual(self.build()["decisions"][3]["decision"], "draft")

    def test_restore(self):
        self.data["commits"].append({"id":"C09", "reverts":"C07"})
        self.assertIn("schedule exports", render(self.build())["draft.md"])

    def test_partial_revert(self):
        self.data["commits"].append({"id":"C09", "pr":"P73", "verified":"Different change."})
        self.assertNotIn("schedule exports", render(self.build())["draft.md"])

    def test_bad_revert(self):
        self.data["commits"][6]["reverts"] = "C08"
        with self.assertRaisesRegex(ValueError, "Invalid revert"):
            self.build()

    def test_replay_and_conflict(self):
        before = render(self.build())
        self.data["commits"] *= 2
        self.assertEqual(render(self.build()), before)
        self.data["commits"].append({"id":"C01", "pr":"P72"})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.build()

    def test_markup(self):
        self.data["prs"][1]["note"] = self.data["commits"][1]["verified"] = "[click](bad)"
        self.assertNotIn("[click]", render(self.build())["draft.md"])
