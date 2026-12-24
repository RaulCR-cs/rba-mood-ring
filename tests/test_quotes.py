"""Quotes in the model's reasons that aren't the Bank's own words get marked."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

BODY = "Demand has not so far developed the momentum expected. It moved further in the direction of inflation concerns."


class Quotes(unittest.TestCase):
    def test_reworded_quotes_are_marked_as_paraphrases(self):
        from check_quotes import check
        reason = "The Bank's 'momentum expected' matters, but it 'has not developed the momentum expected'."
        pieces, paraphrases = check(reason, BODY)
        self.assertEqual(pieces, 2)
        self.assertEqual(paraphrases, [{"quote": "has not developed the momentum expected", "only_small_words": False}])

    def test_a_dropped_the_is_still_a_paraphrase(self):
        from check_quotes import check
        pieces, paraphrases = check("It sees 'more in direction of inflation concerns'.", BODY + " It is more in the direction of inflation concerns.")
        self.assertEqual(paraphrases, [{"quote": "more in direction of inflation concerns", "only_small_words": True}])

    def test_both_scoring_runs_are_checked(self):
        from check_quotes import check
        saved = json.loads((ROOT / "results" / "quote_check.json").read_text(encoding="utf-8"))
        for run, name in [("first", "scores"), ("second", "scores_again")]:
            lines = (ROOT / "data" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
            quoted = sum(check(json.loads(line)["reason"], "")[0] for line in lines)
            self.assertEqual(saved[run]["pieces"], quoted)
            self.assertEqual(saved[run]["word_for_word"] + len(saved[run]["paraphrases"]), quoted)


if __name__ == "__main__":
    unittest.main()
