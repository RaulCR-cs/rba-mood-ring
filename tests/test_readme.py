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
    again = (ROOT / "data" / "scores_again.jsonl").read_text(encoding="utf-8").splitlines()
    again = {row["id"]: row["outlook"] for row in map(json.loads, again)}
    cut_up = ((ev["rate_change"] < 0) & (ev["id"].map(again) > 0)).sum()
    up, down = nxt["by_outlook"]["2"], nxt["by_outlook"]["-2"]
    early, late = nxt["by_outlook_before_2008"]["2"], nxt["by_outlook_since_2008"]["2"]
    aud, y2 = (holds[k]["mean_by_last_move"] for k in ("aud_move_pct", "y2_bp"))
    p = {k: holds[k]["both"]["p"]["outlook"] for k in ("aud_move_pct", "y2_bp")}
    w, gov = r["word_count"], r["governors"]
    model, words, both = (w["since_2008"][k] for k in ("model", "words", "both"))
    rows = [f"| {name} | {g['statements']} | {g['then_rose']} of {g['leaned_up']} | {g['then_cut']} of {g['leaned_down']} |"
            for name, g in gov.items()]
    priced = r["priced_in"]
    a, ph = priced["all"], priced["holds"]
    short, move = ph["mean_surprise_by_last_move"], ph["mean_move_by_last_move"]
    after_rise = ph["y2_bp"]["n_by_last_move"]["1.0"]
    after_cut = ph["aud_move_pct"]["n_by_last_move"]["-1.0"]
    calm = priced["without_crisis_days"]
    rise, cut = (r["release"]["holds"][k] for k in ("after_rise", "after_cut"))
    first, second = check["first"], check["second"]
    small = sum(p["only_small_words"] for p in first["paraphrases"])
    roll = r["rolling"]
    return rows + [
        f"| Change on hold days, basis points | After a rise ({rise['n']}) | After a cut ({cut['n']}) |",
        f"| Rate expected over the next 3 months | {rise['move3m_bp']:+.1f} | {cut['move3m_bp']:+.1f} |",
        f"| Rate expected over the next 2 years | {rise['move2y_bp']:+.1f} | {cut['move2y_bp']:+.1f} |",
        f"On {rise['move2y_fell']} of those {rise['n']} days the 2 year figure fell.",
        f"That's {a['aud_move_pct']['surprise']['n']} statements for the dollar and {a['y2_bp']['surprise']['n']} for 2 year yields",
        f"| The dollar | {a['aud_move_pct']['surprise']['r2']:.3f} | {calm['aud_move_pct']['surprise']['r2']:.3f} |",
        f"| 2 year yields | {a['y2_bp']['surprise']['r2']:.3f} | {calm['y2_bp']['surprise']['r2']:.3f} |",
        f"Before the {after_rise} holds that came after a rise, traders had priced in {-short['1.0']:.2f} of a point "
        f"of a rise on average. Before the {after_cut} that came after a cut, {short['-1.0']:.2f} of a point of a cut.",
        f"Yet after those same {after_rise} holds the dollar fell {-move['aud_move_pct']['1.0']:.2f}% and 2 year yields "
        f"{-move['y2_bp']['1.0']:.1f} basis points, on average.",
        "The two scores only loosely agree.",
        f"| Today's decision alone | {w['all']['neither']['r2']:.3f} | {w['since_2008']['neither']['r2']:.3f} |",
        f"| Plus the model's score | {w['all']['model']['r2']:.3f} | {model['r2']:.3f} |",
        f"| Plus the word count | {w['all']['words']['r2']:.3f} | {words['r2']:.3f} |",
        f"| Plus both | {w['all']['both']['r2']:.3f} | {both['r2']:.3f} |",
        "Since 2008 the word count holds up and the model's first scores could just be luck.",
        f"I scored the tone of {len(ev)} statements",
        f"Of the {up['statements']} statements scored +2 (rises ahead), {up['next_was_rise']} were followed by a rise at the "
        f"next meeting and {up['next_was_hold']} by a hold.",
        f"of the {down['statements']} scored -2, {down['next_was_cut']} were followed by a cut and {down['next_was_hold']} by a hold.",
        f"just {early['next_was_rise']} of {early['statements']} \"rises ahead\" statements led straight to a rise. "
        f"Since 2008 it's {late['next_was_rise']} of {late['statements']}.",
        "the tone still adds a little over the whole period, but since 2008 it could just be luck.",
        f"The RBA left rates alone in {(ev['rate_change'] == 0).sum()} statements. Across those, a tone pointing to higher rates went with a weaker dollar and, "
        f"in the {holds['y2_bp']['tone_only']['n']} with bond data, lower 2 year yields.",
        f"When the last move was a rise, a hold took the dollar down {-aud['1.0']['mean']:.2f}% and 2 year yields down {-y2['1.0']['mean']:.1f} basis points "
        f"on average ({aud['1.0']['count']:.0f} holds).",
        f"the dollar up {aud['-1.0']['mean']:.2f}% and yields up {y2['-1.0']['mean']:.1f} basis points "
        f"({aud['-1.0']['count']:.0f} holds, {y2['-1.0']['count']:.0f} with bond data).",
        "Once you account for which way rates last moved, the tone no longer adds anything clear.",
        f"The table covers {sum(g['statements'] for g in gov.values())} of the {len(ev)} statements. The latest one is left out",
        f"In the first run {first['word_for_word']} of the {first['pieces']} pieces appear word for word, "
        f"and in the second {second['word_for_word']} of {second['pieces']}.",
        f"Read the other {len(first['paraphrases']) + len(second['paraphrases'])} as the model's paraphrase, not the Bank's words.",
        f"Of the first run's {len(first['paraphrases'])}, {small} only drop small words",
        f"the average miss from {roll['second']['today_only']['mean_miss_bp']:.1f} to "
        f"{roll['second']['with_score']['mean_miss_bp']:.1f} basis points",
        f"{roll['second']['today_only']['rms_miss_bp']:.1f} down to {roll['second']['with_score']['rms_miss_bp']:.1f}",
        f"{roll['first']['with_score']['mean_miss_bp']:.1f} and {roll['first']['with_score']['rms_miss_bp']:.1f}",
        f"In the first run, none of the {(ev['rate_change'] < 0).sum()} statements announcing a cut scored above zero",
        f"none of the {(ev['rate_change'] > 0).sum()} announcing a rise scored below zero",
        f"In the second, {"one cut" if cut_up == 1 else f"{cut_up} cuts"} got a +1.",
    ]


class Readme(unittest.TestCase):
    def test_page_counts_the_bond_data_holds_separately(self):
        holds = load("results")["holds"]
        dollar, bond = (holds[k]["mean_by_last_move"]["-1.0"]["count"] for k in ("aud_move_pct", "y2_bp"))
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"({dollar:.0f} holds for the dollar, {bond:.0f} for yields)", " ".join(page.split()))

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
        p = r["priced_in"]
        for k in ("aud_move_pct", "y2_bp"):  # "the tone showed little extra"
            self.assertGreater(p["all"][k]["surprise_and_tone"]["p"]["outlook"], 0.3)
            # "two fewer in each without the crisis days"
            self.assertEqual(p["all"][k]["surprise"]["n"] - p["without_crisis_days"][k]["surprise"]["n"], 2)
        for run in ("first", "second"):  # "the score didn't clearly help"
            alone, scored = r["rolling"][run]["today_only"], r["rolling"][run]["with_score"]
            self.assertEqual(alone["predictions"], 200)
            self.assertGreater(scored["mean_miss_bp"], alone["mean_miss_bp"])
            self.assertLess(scored["rms_miss_bp"], alone["rms_miss_bp"])

    def test_no_score_goes_the_wrong_way_beyond_the_one_admitted(self):
        ev = pd.read_csv(ROOT / "data" / "events.csv")
        for file, cuts_up in (("scores", 0), ("scores_again", 1)):
            rows = map(json.loads, (ROOT / "data" / f"{file}.jsonl").read_text(encoding="utf-8").splitlines())
            score = ev["id"].map({row["id"]: row["outlook"] for row in rows})
            self.assertEqual(((ev["rate_change"] < 0) & (score > 0)).sum(), cuts_up, file)
            self.assertEqual(((ev["rate_change"] > 0) & (score < 0)).sum(), 0, file)

    def test_quoted_numbers_match_the_saved_results(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for quote in quotes():
            with self.subTest(quote):
                self.assertIn(quote, text)


if __name__ == "__main__":
    unittest.main()
