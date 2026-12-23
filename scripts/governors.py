"""Who was Governor on a given day. Every term so far started on 18 September."""
import pandas as pd

STARTS = [("1989-09-18", "Fraser"), ("1996-09-18", "Macfarlane"), ("2006-09-18", "Stevens"),
          ("2016-09-18", "Lowe"), ("2023-09-18", "Bullock")]

def governor(day: pd.Timestamp) -> str:
    return [name for start, name in STARTS if day >= pd.Timestamp(start)][-1]
