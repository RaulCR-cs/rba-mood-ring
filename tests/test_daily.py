import unittest

from scripts.daily import column, rows

SAMPLE = """F11.1  EXCHANGE RATES
Title,A$1=USD,Trade-weighted Index May 1970 = 100,A$1=CNY
Source,WM/Reuters,RBA,RBA
24-Dec-2026,0.66,61.2,4.7
25-Dec-2026,,,
29-Dec-2026,0.67,61.5,4.8
"""


class Daily(unittest.TestCase):
    def test_reads_a_column_by_name_and_skips_empty_days(self):
        got = column(SAMPLE, "Trade-weighted Index May 1970 = 100")
        self.assertEqual(got, {"2026-12-24": "61.2", "2026-12-29": "61.5"})

    def test_refuses_data_the_bank_did_not_make(self):
        with self.assertRaises(ValueError):
            column(SAMPLE, "A$1=USD")

    def test_keeps_only_days_with_both_numbers(self):
        rate = {"2026-12-24": "4.85", "2026-12-30": "4.85"}
        twi = {"2026-12-24": "61.2", "2026-12-29": "61.5"}
        self.assertEqual(rows(rate, twi), [("2026-12-24", "4.85", "61.2")])


if __name__ == "__main__":
    unittest.main()
