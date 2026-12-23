"""What the market had priced in before each statement."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


class PricedIn(unittest.TestCase):
    OIS = pd.DataFrame({"date": pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"]),
                        "target": [1.00, 1.00, 1.25], "ois1m": [1.20, 1.15, 1.25]})

    def test_uses_the_day_before_not_the_day_itself(self):
        from priced_in import priced_in
        got = priced_in(pd.Series(pd.to_datetime(["2020-01-03"])), self.OIS)
        self.assertAlmostEqual(got.iloc[0], 0.15)

    def test_blank_before_the_data_starts_or_after_a_long_gap(self):
        from priced_in import priced_in
        got = priced_in(pd.Series(pd.to_datetime(["2020-01-01", "2020-03-01"])), self.OIS)
        self.assertTrue(got.isna().all())

    def test_saved_figures_run_from_2001_to_2022(self):
        # the RBA table stops carrying OIS on 1 Dec 2022
        ev = pd.read_csv(ROOT / "data" / "events.csv", parse_dates=["date"])
        have = ev.dropna(subset=["priced_in"])
        self.assertEqual(len(have), 180)
        self.assertEqual(int(ev[ev.date.between("2001-08-01", "2022-11-30")].priced_in.isna().sum()), 0)
        self.assertGreaterEqual(have.date.min(), pd.Timestamp("2001-07-03"))
        self.assertLessEqual(have.date.max(), pd.Timestamp("2022-12-08"))
        self.assertLess(have.priced_in.abs().max(), 1.1)  # Feb 2009: traders expected a cut of just over 1 point


if __name__ == "__main__":
    unittest.main()
