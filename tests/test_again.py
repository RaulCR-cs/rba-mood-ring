"""The second scoring run, with the instructions reworded."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


class Again(unittest.TestCase):
    def test_plain_run_still_writes_the_original_scores(self):
        from score import parse_args
        a = parse_args([])
        self.assertEqual((a.prompt.name, a.out.name, a.limit), ("score.txt", "scores.jsonl", None))

    def test_second_run_goes_to_its_own_file(self):
        from score import parse_args
        a = parse_args(["5", "--prompt", "prompts/score_again.txt", "--out", "data/scores_again.jsonl"])
        self.assertEqual((a.prompt.name, a.out.name, a.limit), ("score_again.txt", "scores_again.jsonl", 5))

    def test_agreement_counts(self):
        from agreement import agreement
        a = pd.DataFrame({"id": list("abcd"), "outlook": [2, 1, -1, 0]})
        b = pd.DataFrame({"id": list("dcba"), "outlook": [2, -1, 1, 1]})
        got = agreement(a, b, "outlook")
        self.assertEqual((got["n"], got["same"], got["within_one"], got["flipped"]), (4, 2, 3, 0))

    def test_a_flip_is_a_rise_turning_into_a_cut(self):
        from agreement import agreement
        a = pd.DataFrame({"id": ["a"], "outlook": [1]})
        b = pd.DataFrame({"id": ["a"], "outlook": [-1]})
        self.assertEqual(agreement(a, b, "outlook")["flipped"], 1)


class Results(unittest.TestCase):
    """The numbers the README gives for the second run."""

    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "analyse.py")], cwd=ROOT, check=True, capture_output=True)
        cls.r = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))["second_run"]

    def test_the_two_runs_mostly_agree(self):
        a = self.r["agreement"]["outlook"]
        self.assertEqual((a["n"], a["same"], a["within_one"], a["flipped"], a["correlation"]), (247, 148, 247, 0, 0.87))

    def test_the_second_run_uses_the_ends_less(self):
        self.assertEqual(self.r["strong"], {"first": {"rise": 46, "cut": 37}, "second": {"rise": 20, "cut": 13}})

    def test_next_decision_since_2008_depends_on_the_wording(self):
        n = self.r["next_decision"]
        self.assertGreater(n["first"]["since_2008"]["p"], 0.05)
        self.assertLess(n["second"]["since_2008"]["p"], 0.01)
        self.assertEqual((n["second"]["all"]["r2"], n["second"]["since_2008"]["r2"]), (0.232, 0.442))
        self.assertEqual(n["second"]["strong_rise_since_2008"], {"statements": 11, "then_rose": 10})

    def test_the_market_findings_hold(self):
        for y in ["aud_move_pct", "y2_bp"]:
            self.assertGreater(self.r["tone_p_given_surprise"][y], 0.05)
            self.assertGreater(self.r["tone_p_on_holds_given_last_move"][y], 0.05)


if __name__ == "__main__":
    unittest.main()
