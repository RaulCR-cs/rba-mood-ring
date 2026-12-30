"""Builds docs/data.json, the numbers behind the live page."""
import json
from pathlib import Path

import pandas as pd

from next_decision import next_change

ROOT = Path(__file__).resolve().parent.parent


def middle(rate: str) -> float:
    """"17.00 to 17.50" gives 17.25."""
    ends = [float(x) for x in str(rate).split(" to ")]
    return sum(ends) / len(ends)


def build() -> dict:
    data = ROOT / "data"
    statements = pd.read_csv(data / "statements.csv", parse_dates=["date"]).sort_values("date")
    events = pd.read_csv(data / "events.csv").set_index("id")
    cash = pd.read_csv(data / "market/cash_rate_changes.csv", parse_dates=["date"])
    cash = cash.sort_values("date").reset_index(drop=True)
    lines = (data / "scores.jsonl").read_text(encoding="utf-8").splitlines()
    scores = {s["id"]: s for s in map(json.loads, lines)}

    items = []
    for row, after in zip(statements.itertuples(), next_change(statements.date, cash)):
        # the decision can be dated a few days after its statement
        own = cash[cash.date >= row.date].iloc[0]
        score = scores[row.id]
        items.append({
            "date": row.date.strftime("%Y-%m-%d"),
            "url": row.url,
            "tone": score["outlook"],
            "reason": score["reason"],
            "change": float(events.rate_change[row.id]),
            "rate": str(own.rate),
            "mid": middle(own.rate),
            "next": None if pd.isna(after) else after,
        })

    results = json.loads((ROOT / "results/results.json").read_text(encoding="utf-8"))["holds"]
    holds = {}
    for side, key in (("rise", "1.0"), ("cut", "-1.0")):
        aud = results["aud_move_pct"]["mean_by_last_move"][key]
        y2 = results["y2_bp"]["mean_by_last_move"][key]
        holds[side] = {"count": int(aud["count"]), "aud": round(aud["mean"], 2),
                       "y2": round(y2["mean"], 1)}
    return {"statements": items, "holds": holds}


if __name__ == "__main__":
    out = ROOT / "docs/data.json"
    out.write_bytes((json.dumps(build(), separators=(",", ":")) + "\n").encode("utf-8"))
    print("wrote", out)
