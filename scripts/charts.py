"""Draw the three README charts from the real data, into assets/.

rba_ring.png  the cash rate since 1990, colored by the latest statement's tone score
holds.png      the average market move on days the RBA held rates, split by
               which way its last move went
release.png    how those hold days split by the release figure, as stacked bars
"""
import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

# Burgundy look used across the other projects. The tone colors were checked
# with the dataviz palette validator on the panel color.
BG, PANEL, INK, MUTE, GRID = "#efdfe3", "#f6ecee", "#240a13", "#5e2d3a", "#e3ccd2"
TONE = {-2: "#946300", -1: "#cc9a20", 0: "#b3a5a9", 1: "#d46485", 2: "#9c2a48"}
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK,
                     "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE,
                     "axes.edgecolor": GRID, "figure.facecolor": BG, "axes.facecolor": PANEL})

ev = pd.read_csv(ROOT / "data" / "events.csv", parse_dates=["date"])
sc = pd.DataFrame([json.loads(l) for l in open(ROOT / "data" / "scores.jsonl", encoding="utf-8")])
df = ev.merge(sc[["id", "outlook"]], on="id").sort_values("date").reset_index(drop=True)
cash = pd.read_csv(ROOT / "data" / "market" / "cash_rate_changes.csv", parse_dates=["date"])
# Early 1990s targets are ranges like "17.00 to 17.50"; use the middle.
cash["level"] = cash["rate"].astype(str).str.split(" to ").apply(lambda p: np.mean([float(x) for x in p]))


def tidy(ax):
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def tone_pieces(rate_dates, rates, said_dates, tones, end):
    """Cut time at every rate change and statement: (start, stop, rate, tone)."""
    rate = dict(zip(rate_dates, rates))
    tone = dict(zip(said_dates, tones))
    cuts = sorted({*rate, *tone, end})
    pieces, now_rate, now_tone = [], None, None
    for start, stop in zip(cuts, cuts[1:]):
        now_rate = rate.get(start, now_rate)
        now_tone = tone.get(start, now_tone)
        if now_rate is not None and now_tone is not None:
            pieces.append((start, stop, now_rate, now_tone))
    return pieces


def rba_ring():
    fig, ax = plt.subplots(figsize=(12, 6.2))
    end = pd.Timestamp("2026-12-31")
    pieces = tone_pieces(cash.date, cash.level, df.date, df.outlook, end)
    last = None
    for start, stop, rate, tone in pieces:
        if last is not None and rate != last:
            ax.vlines(start, min(last, rate), max(last, rate), color=TONE[tone], linewidth=2.5)
        ax.hlines(rate, start, stop, color=TONE[tone], linewidth=5, capstyle="butt")
        last = rate
    for when, height, name in [("1993-09-01", 14.0, "early 1990s recession"), ("2008-10-01", 8.3, "2008 crisis"),
                               ("2020-06-01", 1.4, "COVID"), ("2022-09-01", 5.6, "inflation returns")]:
        ax.text(pd.Timestamp(when), height, name, ha="center", color=MUTE, fontsize=10)
    ax.set_ylabel("cash rate target, %")
    ax.set_ylim(-0.4, 18.5)
    ax.set_xlim(pd.Timestamp("1989-07-01"), end)
    tidy(ax)
    keys = [(2, "rises ahead"), (1, "leaning up"), (0, "no lean"), (-1, "leaning down"), (-2, "cuts ahead")]
    ax.legend(handles=[plt.Line2D([], [], color=TONE[k], linewidth=5, label=v) for k, v in keys],
              loc="upper right", frameon=False, title="latest statement said", title_fontsize=10.5)

    fig.suptitle("Australia's cash rate since 1990, colored by the mood of the RBA", x=0.07, y=0.975,
                 ha="left", fontsize=16, color=INK, fontweight="semibold")
    fig.text(0.07, 0.905, "The color shows what the latest rate statement said about the next move. "
             "247 statements, scored by Qwen 3.8 running on a laptop.", ha="left", color=MUTE, fontsize=11)
    fig.text(0.07, 0.018, "Before 2008 the RBA mostly spoke only when it moved rates, so those colors last longer. "
             "Source: Reserve Bank of Australia.", ha="left", color=MUTE, fontsize=9.5)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.11)
    fig.savefig(OUT / "rba_ring.png", dpi=170)
    plt.close(fig)


def fell_flat_rose(values):
    values = np.asarray(values)
    return int((values < 0).sum()), int((values == 0).sum()), int((values > 0).sum())


def release():
    moves = df.rate_change.where(df.rate_change != 0)
    df["last_move"] = np.sign(moves.shift(1).ffill())
    h = df[df.rate_change == 0].dropna(subset=["move3m_bp", "move2y_bp"])
    groups = [(1, "after a rise"), (-1, "after a cut")]
    panels = [("move3m_bp", "rate expected over the next 3 months"),
              ("move2y_bp", "rate expected over the next 2 years")]
    parts = [("fell", TONE[-1], INK), ("didn't move", TONE[0], INK), ("rose", TONE[2], PANEL)]
    fig, axes = plt.subplots(2, 1, figsize=(11, 5.2), sharex=True, gridspec_kw={"hspace": 0.45})
    for ax, (col, label) in zip(axes, panels):
        for row, (g, _) in enumerate(groups):
            counts = fell_flat_rose(h.loc[h.last_move == g, col])
            left = 0.0
            for n, (_, colour, text) in zip(counts, parts):
                width = 100 * n / sum(counts)
                ax.barh(row, width, left=left, height=0.62, color=colour, edgecolor=BG, linewidth=2)
                if width >= 4:
                    ax.text(left + width / 2, row, str(n), ha="center", va="center", fontsize=12,
                            color=text, fontweight="semibold")
                left += width
        ax.set_yticks([0, 1])
        ax.set_yticklabels([f"{name}, {(h.last_move == g).sum()} holds" for g, name in groups])
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xticks([])
        ax.set_title(label, loc="left", color=INK, fontsize=12)
        for side in ax.spines.values():
            side.set_visible(False)
        ax.tick_params(length=0)
        ax.set_facecolor(BG)
    fig.suptitle("Which way traders' expected rate went when the RBA held", x=0.04, y=0.97, ha="left",
                 fontsize=15, color=INK, fontweight="semibold")
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, c, _ in parts], [n for n, _, _ in parts],
               loc="upper left", bbox_to_anchor=(0.032, 0.91), ncols=3, frameon=False)
    fig.text(0.04, 0.02, "Number of hold days, 2001 to 2019, measured from 30 minutes before the release to 90 minutes "
             "after.\nSource: Hambur and Haque, RBA research paper 2023-04, CC BY 4.0.", ha="left", color=MUTE,
             fontsize=9.5)
    fig.subplots_adjust(left=0.19, right=0.98, top=0.76, bottom=0.13)
    fig.savefig(OUT / "release.png", dpi=170)
    plt.close(fig)


def holds():
    df["y2_bp"] = df.y2_move * 100
    moves = df.rate_change.where(df.rate_change != 0)
    df["last_move"] = np.sign(moves.shift(1).ffill())
    h = df[df.rate_change == 0]
    groups = [(-1, "after a cut", TONE[-2]), (1, "after a rise", TONE[2])]
    panels = [("aud_move_pct", "Australian dollar, % change", "{:+.2f}%"),
              ("y2_bp", "2 year bond yield, basis points", "{:+.1f}")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.4), gridspec_kw={"wspace": 0.3})
    for ax, (col, label, fmt) in zip(axes, panels):
        vals = [h.loc[h.last_move == g, col].dropna() for g, _, _ in groups]
        means = [v.mean() for v in vals]
        bars = ax.bar([0, 1], means, width=0.36, color=[c for _, _, c in groups])
        for b, m, v in zip(bars, means, vals):
            off = 0.06 * (max(abs(x) for x in means)) * (1 if m >= 0 else -1)
            ax.text(b.get_x() + b.get_width() / 2, m + off, fmt.format(m), ha="center",
                    va="bottom" if m >= 0 else "top", fontsize=13, color=INK, fontweight="semibold")
            ax.text(b.get_x() + b.get_width() / 2, 0, f"\n{len(v)} holds" if m >= 0 else f"{len(v)} holds\n",
                    ha="center", va="top" if m >= 0 else "bottom", fontsize=9.5, color=MUTE)
        ax.axhline(0, color=MUTE, linewidth=1)
        ax.set_xticks([0, 1])
        ax.set_xticklabels([n for _, n, _ in groups])
        ax.set_title(label, loc="left", color=INK, fontsize=12)
        lim = max(abs(x) for x in means) * 1.45
        ax.set_ylim(-lim, lim)
        tidy(ax)
    fig.suptitle("Average market move on days the RBA held rates, by the direction of its last move",
                 x=0.06, y=0.97, ha="left", fontsize=15, color=INK, fontweight="semibold")
    fig.text(0.06, 0.02, f"{len(h)} holds from 1990 to 2026, {h.y2_bp.notna().sum()} with bond data. Moves run from the trading day "
             "before the statement to the statement day. Source: RBA.", ha="left", color=MUTE, fontsize=9.5)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.83, bottom=0.12)
    fig.savefig(OUT / "holds.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rba_ring()
    holds()
    release()
    print("saved", [p.name for p in OUT.glob("*.png")])
