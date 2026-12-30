"""Download the market data the mood scores get tested against.

Writes five files to data/market/:
  cash_rate_changes.csv  every cash rate decision since 1990 (date, change, rate, and both
                         ends of the change; a range counts as its middle)
  aud_daily.csv          AUD/USD and the trade-weighted index, daily since 1983
  bonds_daily.csv        2 and 10 year government bond yields, daily since 1995
  ois_daily.csv          cash rate target and 1 month OIS, daily since July 2001
  release_moves.csv      how expected rates moved around each release, 2001 to 2019
All of it comes from rba.gov.au.
"""
import html
import io
import re
import time
import urllib.request
import warnings
from pathlib import Path

import pandas as pd

from release_moves import URL as RELEASE_URL, release_moves

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "market"
BASE = "https://www.rba.gov.au"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) rba-mood-ring student project"}
FX_FILES = ["1983-1986", "1987-1990", "1991-1994", "1995-1998", "1999-2002", "2003-2006",
            "2007-2009", "2010-2013", "2014-2017", "2018-2022", "2023-current"]


def get(url: str) -> bytes:
    time.sleep(1)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def rba_table(raw: pd.DataFrame, wanted: dict[str, str]) -> pd.DataFrame:
    """RBA sheets have ~10 header rows; the series ID row names the columns."""
    first = raw[0].astype(str)
    id_row = first[first.str.strip().isin(["Series ID", "Mnemonic"])].index[0]
    ids = raw.loc[id_row].astype(str).str.strip()
    cols = {name: ids[ids == sid].index[0] for name, sid in wanted.items() if (ids == sid).any()}
    body = raw.loc[id_row + 1:]
    # Excel sheets give real dates; the CSVs give text like 03-Jan-2023. A guessed
    # format silently drops most rows, so try the RBA's text format first.
    dates = pd.to_datetime(body[0], errors="coerce", format="%d-%b-%Y")
    dates = dates.fillna(pd.to_datetime(body[0], errors="coerce"))
    out = pd.DataFrame({"date": dates})
    for name, c in cols.items():
        out[name] = pd.to_numeric(body[c], errors="coerce")
    return out.dropna(subset=["date"])


def change_range(text: str) -> tuple[float, float]:
    """(low, high) of a rate change cell. Two 1990 cuts read like "-0.50 to -1.00"."""
    ends = [float(x) for x in text.replace("+", "").split("to")] if text else [0.0]
    return min(ends), max(ends)


def cash_rate() -> None:
    page = get(f"{BASE}/statistics/cash-rate/").decode("utf-8", errors="replace")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)]
        if len(cells) >= 3 and re.match(r"\d{1,2} \w{3} \d{4}", cells[0]):
            low, high = change_range(cells[1])
            rows.append({"date": pd.to_datetime(cells[0], format="%d %b %Y"),
                         "change": (low + high) / 2, "rate": cells[2],
                         "change_low": low, "change_high": high})
    df = pd.DataFrame(rows).sort_values("date")
    df.to_csv(OUT / "cash_rate_changes.csv", index=False, date_format="%Y-%m-%d")
    print("cash rate decisions:", len(df), df.date.min().date(), "to", df.date.max().date())


def aud() -> None:
    parts = []
    for name in FX_FILES:
        raw = pd.read_excel(io.BytesIO(get(f"{BASE}/statistics/tables/xls-hist/{name}.xls")), header=None)
        parts.append(rba_table(raw, {"aud_usd": "FXRUSD", "twi": "FXRTWI"}))
    df = pd.concat(parts).dropna(subset=["aud_usd", "twi"], how="all").drop_duplicates("date").sort_values("date")
    df.to_csv(OUT / "aud_daily.csv", index=False, date_format="%Y-%m-%d")
    print("AUD days:", len(df), df.date.min().date(), "to", df.date.max().date())


def bonds() -> None:
    old = pd.read_excel(io.BytesIO(get(f"{BASE}/statistics/tables/xls-hist/f02dhist.xls")), header=None)
    new = pd.read_csv(io.BytesIO(get(f"{BASE}/statistics/tables/csv/f2-data.csv")), header=None,
                      encoding="cp1252", skiprows=1, names=range(40), engine="python")
    want = {"y2": "FCMYGBAG2D", "y10": "FCMYGBAG10D"}
    df = pd.concat([rba_table(old, want), rba_table(new, want)])
    df = df.dropna(subset=["y2", "y10"], how="all").drop_duplicates("date", keep="last").sort_values("date")
    df.to_csv(OUT / "bonds_daily.csv", index=False, date_format="%Y-%m-%d")
    print("bond days:", len(df), df.date.min().date(), "to", df.date.max().date())


def ois() -> None:
    old = pd.read_excel(io.BytesIO(get(f"{BASE}/statistics/tables/xls-hist/f01dhist.xls")), header=None)
    new = pd.read_csv(io.BytesIO(get(f"{BASE}/statistics/tables/csv/f1-data.csv")), header=None,
                      encoding="cp1252", skiprows=1, names=range(40), engine="python")
    want = {"target": "FIRMMCRTD", "ois1m": "FIRMMOIS1D"}
    df = pd.concat([rba_table(old, want), rba_table(new, want)])
    df = df.dropna(subset=["ois1m"]).drop_duplicates("date", keep="last").sort_values("date")
    df.to_csv(OUT / "ois_daily.csv", index=False, date_format="%Y-%m-%d")
    print("OIS days:", len(df), df.date.min().date(), "to", df.date.max().date())


def release() -> None:
    df = release_moves(get(BASE + RELEASE_URL))
    df.to_csv(OUT / "release_moves.csv", index=False, date_format="%Y-%m-%d")
    print("releases:", len(df), df.date.min().date(), "to", df.date.max().date())


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cash_rate()
    aud()
    bonds()
    ois()
    release()
