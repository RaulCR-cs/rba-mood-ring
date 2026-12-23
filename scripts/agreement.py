"""How closely two scoring runs of the same statements agree."""
import pandas as pd


def agreement(first: pd.DataFrame, second: pd.DataFrame, column: str) -> dict:
    """Counts over the statements both runs scored. A flip is rises turning into cuts, or back."""
    d = first[["id", column]].merge(second[["id", column]], on="id", suffixes=("_1", "_2"))
    a, b = d[f"{column}_1"], d[f"{column}_2"]
    return {"n": len(d), "same": int((a == b).sum()), "within_one": int(((a - b).abs() <= 1).sum()),
            "flipped": int((a * b < 0).sum()), "correlation": round(float(a.corr(b)), 2),
            "mean_first": round(float(a.mean()), 2), "mean_second": round(float(b.mean()), 2)}
