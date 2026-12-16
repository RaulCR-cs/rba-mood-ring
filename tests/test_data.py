"""Checks on the saved data and on the numbers the README quotes.

They use only what's in the repo, so they run without the RBA site or LM Studio.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def load_scores() -> pd.DataFrame:
    with open(DATA / "scores.jsonl", encoding="utf-8") as f:
        return pd.DataFrame([json.loads(line) for line in f])


class EventsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = pd.read_csv(DATA / "events.csv", parse_dates=["date"])

    def test_one_row_per_statement(self):
        statements = pd.read_csv(DATA / "statements.csv")
        self.assertEqual(len(self.ev), 247)
        self.assertTrue(self.ev["id"].is_unique)
        self.assertEqual(set(self.ev["id"]), set(statements["id"]))

    def test_every_statement_has_a_decision(self):
        self.assertEqual(self.ev["rate_change"].isna().sum(), 0)

    def test_aud_move_matches_the_prices(self):
        ev = self.ev.dropna(subset=["aud_before", "aud_on"])
        worked_out = (ev["aud_on"] / ev["aud_before"] - 1) * 100
        self.assertLess((worked_out - ev["aud_move_pct"]).abs().max(), 0.001)

    def test_no_bond_moves_before_1995(self):
        early = self.ev[self.ev["date"] < "1995-01-03"]
        self.assertTrue(early["y2_move"].isna().all())


class ScoresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sc = load_scores()
        ev = pd.read_csv(DATA / "events.csv")
        cls.both = cls.sc.merge(ev, on="id")

    def test_every_statement_scored_once(self):
        self.assertEqual(len(self.sc), 247)
        self.assertTrue(self.sc["id"].is_unique)
        self.assertEqual(len(self.both), 247)

    def test_scores_in_range(self):
        self.assertTrue(self.sc["outlook"].between(-2, 2).all())
        self.assertTrue(self.sc["inflation_worry"].between(0, 3).all())
        self.assertTrue(self.sc["growth_worry"].between(0, 3).all())

    def test_tone_never_points_the_wrong_way_on_a_move(self):
        cuts = self.both[self.both["rate_change"] < 0]
        rises = self.both[self.both["rate_change"] > 0]
        self.assertEqual(len(cuts), 54)
        self.assertEqual(len(rises), 45)
        self.assertTrue((cuts["outlook"] <= 0).all())
        self.assertTrue((rises["outlook"] >= 0).all())


class ResultsTest(unittest.TestCase):
    """Rerun the analysis and check the figures the README quotes."""

    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "analyse.py")],
                       check=True, capture_output=True)
        cls.r = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))

    def test_tone_adds_nothing_to_the_next_move(self):
        p = self.r["next_decision"]["regression"]["p"]["outlook"]
        self.assertAlmostEqual(p, 0.77, places=2)

    def test_hold_moves_by_last_move(self):
        aud = self.r["holds"]["aud_move_pct"]["mean_by_last_move"]
        y2 = self.r["holds"]["y2_bp"]["mean_by_last_move"]
        self.assertAlmostEqual(aud["1.0"]["mean"], -0.35, places=2)
        self.assertEqual(aud["1.0"]["count"], 39)
        self.assertAlmostEqual(aud["-1.0"]["mean"], 0.31, places=2)
        self.assertEqual(aud["-1.0"]["count"], 109)
        self.assertAlmostEqual(y2["1.0"]["mean"], -4.3, places=1)
        self.assertAlmostEqual(y2["-1.0"]["mean"], 1.7, places=1)
        self.assertEqual(y2["-1.0"]["count"], 107)

    def test_tone_drops_out_once_last_move_is_known(self):
        aud = self.r["holds"]["aud_move_pct"]["both"]["p"]["outlook"]
        y2 = self.r["holds"]["y2_bp"]["both"]["p"]["outlook"]
        self.assertAlmostEqual(aud, 0.76, places=2)
        self.assertAlmostEqual(y2, 0.70, places=2)


if __name__ == "__main__":
    unittest.main()
