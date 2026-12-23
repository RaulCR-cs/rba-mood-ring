"""The README's numbers, worked out again from the saved data and results."""
import json
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    return json.loads((ROOT / "results" / f"{name}.json").read_text(encoding="utf-8"))


def quotes():
    r, check = load("results"), load("quote_check")
    nxt, holds = r["next_decision"], r["holds"]
    ev = pd.read_csv(ROOT / "data" / "events.csv")
    up, down = nxt["by_outlook"]["2"], nxt["by_outlook"]["-2"]
    early, late = nxt["by_outlook_before_2008"]["2"], nxt["by_outlook_since_2008"]["2"]
    aud, y2 = (holds[k]["mean_by_last_move"] for k in ("aud_move_pct", "y2_bp"))
    p = {k: holds[k]["both"]["p"]["outlook"] for k in ("aud_move_pct", "y2_bp")}
    w, gov = r["word_count"], r["governors"]
    model, words, both = (w["since_2008"][k] for k in ("model", "words", "both"))
    rows = [f"| {name} | {g['statements']} | {g['then_rose']} of {g['leaned_up']} | {g['then_cut']} of {g['leaned_down']} |"
            for name, g in gov.items()]
    return rows + [
        "The two scores only loosely agree.",
        f"| Today's decision alone | {w['all']['neither']['r2']:.3f} | {w['since_2008']['neither']['r2']:.3f} |",
        f"| Plus the model's score | {w['all']['model']['r2']:.3f} | {model['r2']:.3f} |",
        f"| Plus the word count | {w['all']['words']['r2']:.3f} | {words['r2']:.3f} |",
        f"| Plus both | {w['all']['both']['r2']:.3f} | {both['r2']:.3f} |",
        "Since 2008 the word count holds up and the model's score could just be luck.",
        f"I scored the tone of all {len(ev)} of them",
        f"Of the {up['statements']} statements scored +2 (rises ahead), {up['next_was_rise']} were followed by a rise at the "
        f"next meeting and {up['next_was_hold']} by a hold.",
        f"of the {down['statements']} scored -2, {down['next_was_cut']} were followed by a cut and {down['next_was_hold']} by a hold.",
        f"just {early['next_was_rise']} of {early['statements']} \"rises ahead\" statements led straight to a rise. "
        f"Since 2008 it's {late['next_was_rise']} of {late['statements']}.",
        "the tone still adds a little over the whole period, but since 2008 it could just be luck.",
        f"Across the {(ev['rate_change'] == 0).sum()} statements where the RBA left rates alone",
        f"a hold took the dollar down {-aud['1.0']['mean']:.2f}% and 2 year yields down {-y2['1.0']['mean']:.1f} basis points "
        f"on average ({aud['1.0']['count']:.0f} holds).",
        f"the dollar up {aud['-1.0']['mean']:.2f}% and yields up {y2['-1.0']['mean']:.1f} basis points "
        f"({aud['-1.0']['count']:.0f} holds, {y2['-1.0']['count']:.0f} with bond data).",
        "Once you account for which way rates last moved, the tone stops mattering.",
        f"{check['word_for_word']} of the {check['pieces']} pieces appear word for word. Of the other {len(check['misses'])},",
        f"None of the {(ev['rate_change'] < 0).sum()} statements announcing a cut",
        f"none of the {(ev['rate_change'] > 0).sum()} announcing a rise",
    ]


class Readme(unittest.TestCase):
    def test_what_is_called_luck_really_is_shaky(self):
        r = load("results")
        nxt, holds, w = r["next_decision"], r["holds"], r["word_count"]
        self.assertLess(nxt["regression"]["p"]["outlook"], 0.05)
        self.assertGreater(nxt["regression_since_2008"]["p"]["outlook"], 0.05)
        self.assertLess(w["since_2008"]["words"]["p"]["words"], 0.05)
        self.assertGreater(w["since_2008"]["model"]["p"]["outlook"], 0.05)
        for k in ("aud_move_pct", "y2_bp"):
            self.assertGreater(holds[k]["both"]["p"]["outlook"], 0.05)
        self.assertTrue(0.2 < w["corr_with_model"] < 0.6)

    def test_quoted_numbers_match_the_saved_results(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for quote in quotes():
            with self.subTest(quote):
                self.assertIn(quote, text)


if __name__ == "__main__":
    unittest.main()
