import json
import unittest
from search import Encoder, Index, ROOT, evaluate, fuse, metrics, tokens


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.index = Index()

    def test_two_paths(self):
        for query in ("EXPORT_TIMEOUT", "Why does my report download keep timing out?"):
            self.assertEqual(self.index.answer(query)["guide"], "EXPORT_TIMEOUT")

    def test_recovery(self):
        self.assertEqual(self.index.answer("xyzzy")["status"], "clarify")
        self.assertEqual(self.index.answer("DISK_FULL")["guide"], "DISK_FULL")

    def test_context_and_codes(self):
        enc = Encoder(["car auto", "truck van"])
        self.assertEqual(enc.encode(["car"]), enc.encode(["auto"]))
        self.assertNotEqual(enc.encode(["car"]), enc.encode(["van"]))
        self.assertEqual(tokens("API_LIMIT"), ["api_limit", "api", "limit"])

    def test_fusion(self):
        self.assertEqual(fuse(["a", "b"], ["b", "a"]), ["b", "a"])
        self.assertEqual(fuse(["a"], []), ["a"])

    def test_cutoff(self):
        self.assertEqual(metrics([1, 10, 11, None]), {"MRR@10": 0.275, "Recall@10": 0.5})

    def test_saved_scenarios(self):
        report = evaluate(self.index)
        self.assertEqual(len(report["cases"]), 16)
        self.assertEqual(report, json.loads((ROOT / "benchmark.json").read_text()))
