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


class RateChangeTest(unittest.TestCase):
    """Two 1990 cuts were announced as a range. Keep both ends and use the middle."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "scripts"))
        cls.cash = pd.read_csv(DATA / "market" / "cash_rate_changes.csv").set_index("date")
        cls.ev = pd.read_csv(DATA / "events.csv").set_index("date")

    def test_a_range_is_read_from_both_ends(self):
        from get_market import change_range
        self.assertEqual(change_range("-0.50 to -1.00"), (-1.0, -0.5))
        self.assertEqual(change_range("-1.00 to -1.50"), (-1.5, -1.0))
        self.assertEqual(change_range("+0.25"), (0.25, 0.25))
        self.assertEqual(change_range(""), (0.0, 0.0))

    def test_the_saved_1990_cuts_use_the_middle(self):
        for day, low, high in [("1990-01-23", -1.0, -0.5), ("1990-04-04", -1.5, -1.0)]:
            row = self.cash.loc[day]
            self.assertEqual((row["change_low"], row["change_high"]), (low, high))
            self.assertEqual(row["change"], (low + high) / 2)
            self.assertEqual(self.ev.loc[day, "rate_change"], (low + high) / 2)


class NextDecisionTest(unittest.TestCase):
    """The next decision comes off the RBA's calendar, whether or not it had a statement."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "scripts"))
        from next_decision import next_change
        ev = pd.read_csv(DATA / "events.csv", parse_dates=["date"])
        cls.cash = pd.read_csv(DATA / "market" / "cash_rate_changes.csv", parse_dates=["date"])
        cls.nxt = dict(zip(ev["date"].dt.strftime("%Y-%m-%d"), next_change(ev["date"], cls.cash)))

    def test_a_hold_without_a_statement_still_counts(self):
        # the cut on 15 Feb 1990 was followed by a hold on 7 March
        self.assertEqual(self.nxt["1990-02-15"], 0.0)

    def test_a_decision_dated_the_day_after_its_statement_is_not_the_next_one(self):
        # announced 7 Oct 2008 (dated the 8th): down 1.00. the next was 4 Nov: down 0.75
        self.assertEqual(self.nxt["2008-10-07"], -0.75)

    def test_only_the_newest_statement_has_no_next_decision(self):
        self.assertEqual([d for d, v in self.nxt.items() if pd.isna(v)], [max(self.nxt)])


class ResultsTest(unittest.TestCase):
    """Rerun the analysis and check the figures the README quotes."""

    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "analyse.py")],
                       check=True, capture_output=True)
        cls.r = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))

    def test_tone_and_the_next_decision(self):
        n = self.r["next_decision"]
        self.assertAlmostEqual(n["regression"]["p"]["outlook"], 0.004, places=3)
        self.assertAlmostEqual(n["regression_since_2008"]["p"]["outlook"], 0.19, places=2)
        self.assertEqual(n["by_outlook"]["2"]["next_was_rise"], 22)
        self.assertEqual(n["by_outlook"]["2"]["statements"], 46)
        self.assertEqual(n["by_outlook_since_2008"]["2"]["next_was_rise"], 19)
        self.assertEqual(n["by_outlook_since_2008"]["2"]["statements"], 30)
        self.assertEqual(n["by_outlook"]["-2"]["next_was_cut"], 5)
        self.assertEqual(n["by_outlook"]["-2"]["next_was_hold"], 32)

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

    def test_tone_adds_nothing_once_the_surprise_is_known(self):
        p = self.r["priced_in"]["all"]
        self.assertEqual(p["aud_move_pct"]["surprise"]["n"], 180)
        self.assertGreater(p["aud_move_pct"]["surprise_and_tone"]["p"]["outlook"], 0.3)
        self.assertGreater(p["y2_bp"]["surprise_and_tone"]["p"]["outlook"], 0.3)
        self.assertLess(p["y2_bp"]["surprise"]["p"]["surprise"], 0.001)

    def test_the_surprise_is_too_small_to_explain_the_hold_days(self):
        h = self.r["priced_in"]["holds"]
        self.assertLess(abs(h["mean_surprise_by_last_move"]["1.0"]), 0.05)
        for y in ["aud_move_pct", "y2_bp"]:
            self.assertLess(h[y]["surprise_and_last_move"]["p"]["last_move"], 0.01)

    def test_tone_drops_out_once_last_move_is_known(self):
        aud = self.r["holds"]["aud_move_pct"]["both"]["p"]["outlook"]
        y2 = self.r["holds"]["y2_bp"]["both"]["p"]["outlook"]
        self.assertAlmostEqual(aud, 0.76, places=2)
        self.assertAlmostEqual(y2, 0.70, places=2)


if __name__ == "__main__":
    unittest.main()
