"""How market rates moved around each release, from the RBA's research paper."""
import io
import sys
import unittest
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


class Release(unittest.TestCase):
    def test_reads_day_first_dates_and_turns_points_into_basis_points(self):
        from release_moves import MEMBER, release_moves
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(MEMBER, "dates,,m_3_surprise_raw,m_24_surprise_raw,exp_dir_pc1\n"
                               "4/04/2001,2001m4,-0.15,-0.1,1.7\n5/11/2019,2019m11,0.01,0.02,-0.2\n")
        got = release_moves(buf.getvalue())
        self.assertEqual(list(got.date), list(pd.to_datetime(["2001-04-04", "2019-11-05"])))
        self.assertEqual(list(got.move3m_bp), [-15.0, 1.0])
        self.assertEqual(list(got.move2y_bp), [-10.0, 2.0])

    def test_saved_figures_cover_2001_to_2019_and_agree_with_the_surprise(self):
        ev = pd.read_csv(ROOT / "data" / "events.csv", parse_dates=["date"])
        have = ev.dropna(subset=["move3m_bp", "move2y_bp"])
        self.assertEqual(len(have), 144)
        self.assertEqual(have.date.min(), pd.Timestamp("2001-04-04"))
        self.assertEqual(have.date.max(), pd.Timestamp("2019-12-03"))
        both = have.dropna(subset=["priced_in"])
        surprise = (both.rate_change - both.priced_in) * 100
        # two separate sources for the same news: wrong dates would break this
        self.assertGreater(both.move3m_bp.corr(surprise), 0.85)


if __name__ == "__main__":
    unittest.main()
