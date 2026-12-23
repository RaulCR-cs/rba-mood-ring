"""Pair each statement with its rate decision and the market moves around it.

Writes data/events.csv, one row per statement:
  id, date            the statement
  rate_change         cash rate change in percentage points (0 = held)
  aud_before/aud_on   AUD/USD on the last trading day before and on the statement day
  aud_move_pct        percentage change between those two
  y2_move, y10_move   change in 2 and 10 year bond yields over the same days, in percentage points
  priced_in           the rate change markets expected the day before (blank outside 2001 to 2022)
  move3m_bp,          change in expected rates over 3 months and 2 years, from 30 minutes before
  move2y_bp           the release to 90 minutes after, in basis points (blank outside 2001 to 2019)
The RBA dates each decision by when it takes effect, which can be a day or two
after the statement, so a decision counts if it is dated 0 to 3 days later.
"""
from pathlib import Path

import pandas as pd

from priced_in import priced_in

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"

s = pd.read_csv(D / "statements.csv", parse_dates=["date"]).sort_values("date")
c = pd.read_csv(D / "market" / "cash_rate_changes.csv", parse_dates=["date"]).sort_values("date")
aud = pd.read_csv(D / "market" / "aud_daily.csv", parse_dates=["date"]).set_index("date")
bonds = pd.read_csv(D / "market" / "bonds_daily.csv", parse_dates=["date"]).set_index("date")

ev = pd.merge_asof(s[["id", "date"]], c.rename(columns={"date": "decision_date", "change": "rate_change"}),
                   left_on="date", right_on="decision_date", direction="forward",
                   tolerance=pd.Timedelta("3D"))


def around(series: pd.Series, day: pd.Timestamp) -> tuple[float, float]:
    """Value on the last trading day before `day`, and on `day` itself (NaN if no trading)."""
    before = series[series.index < day].dropna()
    on = series.get(day)
    return (before.iloc[-1] if len(before) else float("nan")), (on if pd.notna(on) else float("nan"))


rows = []
for e in ev.itertuples():
    a0, a1 = around(aud["aud_usd"], e.date)
    y2a, y2b = around(bonds["y2"], e.date)
    y10a, y10b = around(bonds["y10"], e.date)
    rows.append({"id": e.id, "date": e.date.date(), "rate_change": e.rate_change,
                 "aud_before": a0, "aud_on": a1, "aud_move_pct": round((a1 / a0 - 1) * 100, 3),
                 "y2_move": round(y2b - y2a, 3), "y10_move": round(y10b - y10a, 3)})
out = pd.DataFrame(rows)
ois = pd.read_csv(D / "market" / "ois_daily.csv", parse_dates=["date"])
out["priced_in"] = priced_in(pd.to_datetime(out.date), ois).round(3)
moves = pd.read_csv(D / "market" / "release_moves.csv", parse_dates=["date"]).set_index("date")
for col in ["move3m_bp", "move2y_bp"]:
    out[col] = pd.to_datetime(out.date).map(moves[col])
out.to_csv(D / "events.csv", index=False)
print(len(out), "events;", out.rate_change.notna().sum(), "matched to a decision;",
      out.aud_move_pct.notna().sum(), "with an AUD move;", out.y2_move.notna().sum(), "with a bond move")
