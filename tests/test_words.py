"""The word count score the model is compared with, and the split by governor."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from governors import governor
from word_count import count, score

class WordCountTest(unittest.TestCase):
    def test_rising_inflation_counts_up_and_weak_growth_counts_down(self):
        self.assertEqual(count("Inflation has increased. Growth remains weak."), (1, 1))

    def test_falling_unemployment_is_a_strong_economy(self):
        self.assertEqual(count("Unemployment has fallen."), (1, 0))

    def test_the_decision_itself_is_left_out(self):
        text = "The Board decided to lower the cash rate as growth is weak. Demand is strong."
        self.assertEqual(count(text), (1, 0))

    def test_a_word_only_counts_next_to_an_economy_word(self):
        self.assertEqual(count("The meeting was strong on detail."), (0, 0))

    def test_score_runs_from_minus_one_to_one(self):
        self.assertEqual(score(3, 1), 0.5)
        self.assertEqual(score(0, 2), -1.0)
        self.assertEqual(score(0, 0), 0.0)

class GovernorTest(unittest.TestCase):
    def test_each_term_starts_on_18_september(self):
        self.assertEqual(governor(pd.Timestamp("1996-09-17")), "Fraser")
        self.assertEqual(governor(pd.Timestamp("1996-09-18")), "Macfarlane")
        self.assertEqual(governor(pd.Timestamp("2016-09-18")), "Lowe")
        self.assertEqual(governor(pd.Timestamp("2026-12-09")), "Bullock")

class SavedScoresTest(unittest.TestCase):
    def test_every_statement_has_a_word_count(self):
        words = pd.read_csv(ROOT / "data" / "word_scores.csv")
        events = pd.read_csv(ROOT / "data" / "events.csv")
        self.assertEqual(set(words["id"]), set(events["id"]))
        self.assertEqual(len(words), len(events))

class ComparisonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "analyse.py")], check=True, capture_output=True)
        cls.r = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))

    def test_both_scores_are_tested_on_the_same_statements(self):
        for period in ("all", "since_2008"):
            w = self.r["word_count"][period]
            self.assertEqual(w["model"]["n"], w["words"]["n"])
            self.assertEqual(w["model"]["n"], w["both"]["n"])

    def test_governors_cover_every_statement_with_a_next_decision(self):
        g = self.r["governors"]
        self.assertEqual(list(g), ["Fraser", "Macfarlane", "Stevens", "Lowe", "Bullock"])
        self.assertEqual(sum(v["statements"] for v in g.values()), 246)


if __name__ == "__main__":
    unittest.main()
