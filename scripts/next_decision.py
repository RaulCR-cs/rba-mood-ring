"""What the RBA decided the next time it met, for each statement.

Before 2008 most holds had no statement. Taking the next statement's decision
skips those holds, so this goes by the full list of decisions.
"""
import pandas as pd


def next_change(dates: pd.Series, cash: pd.DataFrame) -> list[float]:
    """Rate change at the decision after each statement's own (NaN if there isn't one yet).

    A decision can be dated up to 3 days after its statement, as in build_events.py.
    """
    cash = cash.sort_values("date").reset_index(drop=True)
    out = []
    for day in dates:
        own = cash.index[(cash.date >= day) & (cash.date <= day + pd.Timedelta("3D"))]
        if not len(own):
            raise ValueError(f"no decision for the statement on {day:%Y-%m-%d}")
        after = own[0] + 1
        out.append(float(cash.change[after]) if after < len(cash) else float("nan"))
    return out
