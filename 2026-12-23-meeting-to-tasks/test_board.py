import unittest
from datetime import date
from board import ROOT, compile_board, deadline, read, render


class Workflow(unittest.TestCase):
    def setUp(self):
        self.data = read(ROOT / "meeting.json")
        self.answers = read(ROOT / "answers.json")

    def test_transcript(self):
        board = compile_board(self.data, {})
        self.assertEqual(board["skipped"], ["launch-17/" + x for x in ("03", "06", "08")])
        expected = {"01": ("Mira", "2026-12-24"), "02": ("Sam", "2026-12-25"),
                    "04": (None, "2026-12-28"), "05": ("Dev", None),
                    "07": (None, None), "09": ("Sam", "2026-12-31")}
        self.assertEqual(len(board["cards"]), 6)
        for turn, pair in expected.items():
            c = board["cards"]["launch-17/" + turn]
            self.assertEqual((c["owner"], c["due"]), pair)
            self.assertEqual(len(c["questions"]), pair.count(None))
            self.assertEqual(c["quote"], self.data["turns"][int(turn)-1][2])

    def test_confirmations(self):
        cards = compile_board(self.data, self.answers)["cards"]
        self.assertTrue(all(c["status"] == "Draft" for c in cards.values()))
        self.assertEqual(cards["launch-17/07"]["confirmed"], ["due", "owner"])
        self.assertEqual(cards["launch-17/07"]["due"], "2026-12-29")

    def test_replay(self):
        first = compile_board(self.data, self.answers)
        self.data["turns"] *= 2
        self.assertEqual(first, compile_board(self.data, self.answers))

    def test_conflict(self):
        self.data["turns"].append(["01", "Sam", "I'll quit."])
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            compile_board(self.data, {})

    def test_reject_bad_answers(self):
        for key, value in [("quote", "different"), ("owner", "Unknown"),
                           ("due", "2026-02-30"), ("due", "2026-12-01")]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                compile_board(self.data, {"launch-17/07": {**self.answers["launch-17/07"], key:value}})

    def test_no_override(self):
        self.answers["launch-17/04"]["due"] = "2027-01-01"
        with self.assertRaisesRegex(ValueError, "overwrite"):
            compile_board(self.data, self.answers)

    def test_year_boundary(self):
        self.assertEqual(deadline("thursday", date(2026, 12, 31)), date(2027, 1, 7))

    def test_html_escape(self):
        self.data["turns"].append(["10", "Sam", "I'll review <script> by tomorrow."])
        html = render(compile_board(self.data, {}))
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
