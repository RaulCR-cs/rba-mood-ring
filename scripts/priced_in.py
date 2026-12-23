"""How big a rate change the market expected the day before each statement.

One month OIS is roughly where traders think the cash rate will sit over the
coming month, so OIS minus the cash rate is the change they had priced in.
"""
import pandas as pd


def priced_in(dates: pd.Series, ois: pd.DataFrame) -> pd.Series:
    """Expected change in points, from the last trading day before each date (blank if none that week)."""
    known = ois.dropna(subset=["target", "ois1m"]).sort_values("date")
    known = known.assign(expected=known.ois1m - known.target)
    asked = pd.DataFrame({"date": pd.to_datetime(dates).values, "row": range(len(dates))}).sort_values("date")
    got = pd.merge_asof(asked, known[["date", "expected"]], on="date", direction="backward",
                        allow_exact_matches=False, tolerance=pd.Timedelta("7D"))
    return pd.Series(got.sort_values("row").expected.values, index=dates.index)
