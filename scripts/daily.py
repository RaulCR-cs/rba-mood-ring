"""Fetch the Reserve Bank's daily numbers and redraw assets/daily.png.

Only columns the RBA publishes as its own are kept (CC BY 4.0).
"""
import csv
import io
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "daily.csv"
PNG = ROOT / "assets" / "daily.png"
BASE = "https://www.rba.gov.au/statistics/tables/csv/"


def column(text, title):
    """{date: value} for one column of an RBA table."""
    table = [r for r in csv.reader(io.StringIO(text)) if r]
    head = {r[0]: r for r in table if r[0] in ("Title", "Source")}
    at = head["Title"].index(title)
    if head["Source"][at] != "RBA":
        raise ValueError(f"{title} comes from {head['Source'][at]}, not the RBA")
    out = {}
    for r in table:
        try:
            day = datetime.strptime(r[0], "%d-%b-%Y").date().isoformat()
        except ValueError:
            continue
        if len(r) > at and r[at]:
            out[day] = r[at]
    return out


def rows(rate, twi):
    return [(d, rate[d], twi[d]) for d in sorted(rate) if d in twi]


def fetch(name):
    ask = urllib.request.Request(BASE + name, headers={"User-Agent": "data-fetch/1.0"})
    with urllib.request.urlopen(ask, timeout=60) as reply:
        return reply.read().decode("cp1252")


def draw(table):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    bg, panel, ink, mute, grid = "#efdfe3", "#f6ecee", "#240a13", "#5e2d3a", "#e3ccd2"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11,
                         "text.color": ink, "axes.labelcolor": mute, "xtick.color": mute,
                         "ytick.color": mute, "figure.facecolor": bg, "axes.facecolor": panel})
    last = datetime.fromisoformat(table[-1][0])
    year = [r for r in table if datetime.fromisoformat(r[0]) > last - timedelta(days=365)]
    days = [datetime.fromisoformat(r[0]) for r in year]
    fig, axes = plt.subplots(2, 1, figsize=(12, 6.2), sharex=True)
    for ax, i, name, color in zip(axes, (1, 2),
                                  ("cash rate target, %", "Australian dollar against trading partners' money (index)"),
                                  ("#9c2a48", "#a07820")):
        values = [float(r[i]) for r in year]
        ax.plot(days, values, color=color, linewidth=2, drawstyle="steps-post" if i == 1 else "default")
        ax.annotate(year[-1][i], (days[-1], values[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", color=ink)
        ax.set_title(name, loc="left", fontsize=11, color=mute)
        ax.grid(axis="y", color=grid, linewidth=0.8)
        ax.tick_params(length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    from matplotlib.dates import DateFormatter
    axes[1].xaxis.set_major_formatter(DateFormatter("%b %Y"))
    fig.text(0.99, 0.01, f"Source: Reserve Bank of Australia. Last number {last.day} {last:%B %Y}.",
             ha="right", color=mute, fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(PNG, dpi=130)


def main():
    table = rows(column(fetch("f1-data.csv"), "Cash Rate Target"),
                 column(fetch("f11.1-data.csv"), "Trade-weighted Index May 1970 = 100"))
    new = "date,cash_rate,trade_weighted_index\n" + "".join(",".join(r) + "\n" for r in table)
    if PNG.exists() and DATA.exists() and DATA.read_text(encoding="utf-8") == new:
        print("nothing new")
        return
    draw(table)
    DATA.write_text(new, encoding="utf-8", newline="\n")
    print(len(table), "days, latest", table[-1])


if __name__ == "__main__":
    main()
