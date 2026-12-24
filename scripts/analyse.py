"""Test whether the tone of RBA statements moves markets and hints at the next decision.

Reads data/events.csv, data/scores.jsonl, data/scores_again.jsonl and data/word_scores.csv and writes
results/results.json.
Each market test is a regression of the move on the rate change and the tone
score, with error bars that allow for uneven noise, so tone only counts for what the decision
itself doesn't explain.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from agreement import agreement
from governors import governor
from next_decision import next_change

ROOT = Path(__file__).resolve().parent.parent
CRISIS_DAYS = ["2008-10-07", "2020-03-19"]

ev = pd.read_csv(ROOT / "data" / "events.csv", parse_dates=["date"])
sc = pd.DataFrame([json.loads(l) for l in open(ROOT / "data" / "scores.jsonl", encoding="utf-8")])
df = ev.merge(sc[["id", "outlook", "inflation_worry", "growth_worry"]], on="id").sort_values("date")
words = pd.read_csv(ROOT / "data" / "word_scores.csv")
df = df.merge(words[["id", "score"]].rename(columns={"score": "words"}), on="id")
df["y2_bp"] = df.y2_move * 100
df["y10_bp"] = df.y10_move * 100
cash = pd.read_csv(ROOT / "data" / "market" / "cash_rate_changes.csv", parse_dates=["date"])
df["next_change"] = next_change(df.date, cash)


def fit(formula: str, data: pd.DataFrame) -> dict:
    m = smf.ols(formula, data=data).fit(cov_type="HC1")
    return {"n": int(m.nobs), "r2": round(m.rsquared, 3),
            "coef": {k: round(v, 3) for k, v in m.params.items()},
            "p": {k: round(v, 4) for k, v in m.pvalues.items()}}


samples = {
    "all": df,
    "without_crisis_days": df[~df.date.dt.strftime("%Y-%m-%d").isin(CRISIS_DAYS)],
    "since_2008": df[df.date >= "2008-01-01"],
}
out = {"market": {}, "next_decision": {}}
for name, d in samples.items():
    out["market"][name] = {
        "aud_move_pct": fit("aud_move_pct ~ rate_change + outlook", d.dropna(subset=["aud_move_pct"])),
        "y2_bp": fit("y2_bp ~ rate_change + outlook", d.dropna(subset=["y2_bp"])),
        "y10_bp": fit("y10_bp ~ rate_change + outlook", d.dropna(subset=["y10_bp"])),
    }

# Holds only: no decision is tangled up with the tone. last_move is the
# direction of the most recent rise or cut, which tells you the rate cycle.
moves = df.rate_change.where(df.rate_change != 0)
df["last_move"] = np.sign(moves.shift(1).ffill()).fillna(0)
holds = df[df.rate_change == 0]
out["holds"] = {"tone_by_last_move": {int(k): v for k, v in pd.crosstab(holds.last_move, holds.outlook).T.to_dict().items()}}
for y in ["aud_move_pct", "y2_bp"]:
    d = holds.dropna(subset=[y])
    out["holds"][y] = {"tone_only": fit(f"{y} ~ outlook", d), "last_move_only": fit(f"{y} ~ last_move", d),
                       "both": fit(f"{y} ~ outlook + last_move", d),
                       "mean_by_last_move": d.groupby("last_move")[y].agg(["mean", "count"]).round(3).T.to_dict()}

# The same tests against the surprise: the decision minus what was priced in.
df["surprise"] = df.rate_change - df.priced_in
priced = df.dropna(subset=["surprise"])
held = priced[priced.rate_change == 0]
out["priced_in"] = {"from": str(priced.date.min().date()), "to": str(priced.date.max().date())}
for name, d in [("all", priced), ("without_crisis_days", priced[~priced.date.dt.strftime("%Y-%m-%d").isin(CRISIS_DAYS)])]:
    out["priced_in"][name] = {
        y: {"surprise": fit(f"{y} ~ surprise", d.dropna(subset=[y])),
            "surprise_and_tone": fit(f"{y} ~ surprise + outlook", d.dropna(subset=[y]))}
        for y in ["aud_move_pct", "y2_bp", "y10_bp"]}
out["priced_in"]["holds"] = {
    "mean_surprise_by_last_move": held.groupby("last_move").surprise.mean().round(3).to_dict(),
    "mean_move_by_last_move": held.groupby("last_move")[["aud_move_pct", "y2_bp"]].mean().round(3).to_dict()}
for y in ["aud_move_pct", "y2_bp"]:
    d = held.dropna(subset=[y])
    out["priced_in"]["holds"][y] = {"surprise": fit(f"{y} ~ surprise", d), "last_move": fit(f"{y} ~ last_move", d),
                                    "surprise_and_last_move": fit(f"{y} ~ surprise + last_move", d),
                                    "n_by_last_move": d.groupby("last_move").size().to_dict()}

# Before 2008 a statement mostly meant rates had just moved, and after 2008 every
# decision has one, so the two periods are shown apart as well as together.
nxt = df.dropna(subset=["next_change"])
for suffix, d in [("", nxt), ("_before_2008", nxt[nxt.date < "2008-01-01"]), ("_since_2008", nxt[nxt.date >= "2008-01-01"])]:
    out["next_decision"]["regression" + suffix] = fit("next_change ~ outlook + rate_change", d)
    out["next_decision"]["by_outlook" + suffix] = {
        int(o): {"statements": int(len(g)), "next_was_cut": int((g.next_change < 0).sum()),
                 "next_was_hold": int((g.next_change == 0).sum()), "next_was_rise": int((g.next_change > 0).sum())}
        for o, g in d.groupby("outlook")}
out["corr_outlook_same_day_change"] = round(df.outlook.corr(df.rate_change), 2)

# The model against counting words, each asked for the next decision.
out["word_count"] = {"corr_with_model": round(df.outlook.corr(df.words), 2)}
for name, d in [("all", nxt), ("since_2008", nxt[nxt.date >= "2008-01-01"])]:
    out["word_count"][name] = {"model": fit("next_change ~ outlook + rate_change", d),
                               "words": fit("next_change ~ words + rate_change", d),
                               "both": fit("next_change ~ outlook + words + rate_change", d),
                               "neither": fit("next_change ~ rate_change", d)}

# Did a lean get followed by a move the same way, under each Governor?
out["governors"] = {}
for name, d in nxt.groupby(nxt.date.map(governor), sort=False):
    up, down = d[d.outlook > 0], d[d.outlook < 0]
    out["governors"][name] = {"statements": len(d), "mean_outlook": round(float(d.outlook.mean()), 2),
                              "leaned_up": len(up), "then_rose": int((up.next_change > 0).sum()),
                              "leaned_down": len(down), "then_cut": int((down.next_change < 0).sum())}

# Hold days again, with how far expected rates moved around the release itself.
released = df[df.rate_change == 0].dropna(subset=["move3m_bp", "move2y_bp"])
explains = {name: round(float(smf.ols(f"{col} ~ move2y_bp", data=released.dropna(subset=[col])).fit().rsquared), 3)
            for name, col in [("y2_yield", "y2_bp"), ("dollar", "aud_move_pct")]}
out["release"] = {"explains": explains, "statements": int(df.move2y_bp.notna().sum()), "holds": {
    name: {"n": len(g), "move3m_bp": round(float(g.move3m_bp.mean()), 2), "move2y_bp": round(float(g.move2y_bp.mean()), 2),
           "move2y_fell": int((g.move2y_bp < 0).sum())}
    for name, g in [("after_rise", released[released.last_move == 1]), ("after_cut", released[released.last_move == -1])]}}

# The same statements scored again with reworded instructions, and the tests that lean on the score.
again = pd.DataFrame([json.loads(l) for l in open(ROOT / "data" / "scores_again.jsonl", encoding="utf-8")])
second = {"agreement": {c: agreement(sc, again, c) for c in ["outlook", "growth_worry", "inflation_worry"]},
          "strong": {}, "next_decision": {}, "tone_p_given_surprise": {}, "tone_p_on_holds_given_last_move": {}}
df2 = df.drop(columns="outlook").merge(again[["id", "outlook"]], on="id")
for run, d in [("first", df), ("second", df2)]:
    second["strong"][run] = {"rise": int((d.outlook == 2).sum()), "cut": int((d.outlook == -2).sum())}
    n = d.dropna(subset=["next_change"])
    late = n[n.date >= "2008-01-01"]
    res = {}
    for name, part in [("all", n), ("since_2008", late)]:
        r = fit("next_change ~ outlook + rate_change", part)
        res[name] = {"r2": r["r2"], "p": r["p"]["outlook"]}
    top = late[late.outlook == 2]
    res["strong_rise_since_2008"] = {"statements": len(top), "then_rose": int((top.next_change > 0).sum())}
    second["next_decision"][run] = res
for y in ["aud_move_pct", "y2_bp"]:
    second["tone_p_given_surprise"][y] = fit(f"{y} ~ surprise + outlook", df2.dropna(subset=["surprise", y]))["p"]["outlook"]
    held2 = df2[df2.rate_change == 0].dropna(subset=[y])
    second["tone_p_on_holds_given_last_move"][y] = fit(f"{y} ~ outlook + last_move", held2)["p"]["outlook"]
out["second_run"] = second


def predict_in_turn(d: pd.DataFrame, cols: list, count: int = 200) -> dict:
    """Predict each of the last `count` next decisions from earlier statements only."""
    d = d.dropna(subset=["next_change"]).sort_values("date")
    x, y = np.c_[np.ones(len(d)), d[cols]], d["next_change"].to_numpy()
    miss = np.array([y[i] - x[i] @ np.linalg.lstsq(x[:i], y[:i], rcond=None)[0]
                     for i in range(len(d) - count, len(d))]) * 100  # basis points
    return {"predictions": count, "mean_miss_bp": round(float(np.abs(miss).mean()), 2),
            "rms_miss_bp": round(float(np.sqrt((miss ** 2).mean())), 2)}


# Does the score help when it can't see the future?
out["rolling"] = {run: {"today_only": predict_in_turn(d, ["rate_change"]),
                        "with_score": predict_in_turn(d, ["rate_change", "outlook"])}
                  for run, d in [("first", df), ("second", df2)]}

(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

for name in samples:
    for y in ["aud_move_pct", "y2_bp", "y10_bp"]:
        r = out["market"][name][y]
        print(f"{name:20s} {y:13s} n={r['n']:3d}  rate_change {r['coef']['rate_change']:+.3f} (p {r['p']['rate_change']:.3f})"
              f"  outlook {r['coef']['outlook']:+.3f} (p {r['p']['outlook']:.3f})  r2 {r['r2']}")
for suffix in ["", "_before_2008", "_since_2008"]:
    r = out["next_decision"]["regression" + suffix]
    print(f"next decision{suffix.replace('_', ' ')}: outlook {r['coef']['outlook']:+.3f} (p {r['p']['outlook']:.4f}), today's change {r['coef']['rate_change']:+.3f} (p {r['p']['rate_change']:.4f}), n={r['n']}")
    for o, g in out["next_decision"]["by_outlook" + suffix].items():
        print(f"  outlook {o:+d}: {g}")
w = out["word_count"]
print(f"word count against model: correlation {w['corr_with_model']}")
for name in ["all", "since_2008"]:
    for k, r in w[name].items():
        print(f"  {name:10s} {k:7s} n={r['n']} r2 {r['r2']}  " + "  ".join(f"{c} p {p}" for c, p in r["p"].items() if c != "Intercept"))
for name, g in out["governors"].items():
    print(f"{name:11s} {g}")
print(f"second run agreement: {second['agreement']['outlook']}")
print(f"second run next decision: {second['next_decision']['second']}")
print(f"predicting in turn: {out['rolling']}")
for y in ["aud_move_pct", "y2_bp"]:
    h = out["holds"][y]
    print(f"holds {y}: tone alone {h['tone_only']['coef']['outlook']:+.3f} (p {h['tone_only']['p']['outlook']:.3f}),"
          f" with last move: tone {h['both']['coef']['outlook']:+.3f} (p {h['both']['p']['outlook']:.3f}),"
          f" last move {h['both']['coef']['last_move']:+.3f} (p {h['both']['p']['last_move']:.3f})")
