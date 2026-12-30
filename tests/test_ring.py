import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))


class RingTest(unittest.TestCase):
    def test_line_takes_the_tone_of_the_latest_statement(self):
        from charts import tone_pieces
        d = pd.Timestamp
        got = tone_pieces(
            rate_dates=[d("2000-01-01"), d("2000-03-01")], rates=[5.0, 6.0],
            said_dates=[d("2000-01-01"), d("2000-02-01")], tones=[2, -1],
            end=d("2000-04-01"))
        self.assertEqual(got, [
            (d("2000-01-01"), d("2000-02-01"), 5.0, 2),
            (d("2000-02-01"), d("2000-03-01"), 5.0, -1),
            (d("2000-03-01"), d("2000-04-01"), 6.0, -1),
        ])


if __name__ == "__main__":
    unittest.main()
