"""Draw the two README charts from the real data, into assets/.

mood_ring.png  the cash rate since 1990, with every statement's tone score under it
holds.png      the average market move on days the RBA held rates, split by
               which way its last move went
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

# Burgundy look used across the other projects. The tone colours were checked
# with the dataviz palette validator on the panel colour.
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


def mood_ring():
    fig, (top, low) = plt.subplots(2, 1, figsize=(12, 6.6), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 1.15], "hspace": 0.12})
    end = pd.Timestamp("2026-12-31")
    xs = list(cash.date) + [end]
    ys = list(cash.level) + [cash.level.iloc[-1]]
    top.step(xs, ys, where="post", color=INK, linewidth=2)
    top.set_ylabel("cash rate target, %")
    top.set_ylim(0, 18.5)
    tidy(top)

    rng = np.random.default_rng(7)  # small fixed jitter so stacked dots stay visible
    y = df.outlook + rng.uniform(-0.18, 0.18, len(df))
    low.scatter(df.date, y, s=46, c=df.outlook.map(TONE), edgecolors=PANEL, linewidths=1.6, zorder=3)
    low.set_yticks([-2, -1, 0, 1, 2])
    low.set_yticklabels(["cuts ahead  -2", "-1", "0", "+1", "rises ahead  +2"])
    low.set_ylim(-2.6, 2.6)
    low.set_ylabel("tone of the statement")
    tidy(low)
    low.set_xlim(pd.Timestamp("1989-07-01"), end)

    fig.suptitle("The RBA cash rate since 1990, and the tone of every rate statement", x=0.07, y=0.98,
                 ha="left", fontsize=16, color=INK, fontweight="semibold")
    fig.text(0.07, 0.925, "Each dot is one of 247 statements. Tone is what the wording says about the next move, "
             "scored by Qwen 3.8 running on a laptop.", ha="left", color=MUTE, fontsize=11)
    fig.text(0.07, 0.015, "Before 2008 the RBA mostly spoke only when it moved rates, so the early dots are sparse. "
             "Source: Reserve Bank of Australia.", ha="left", color=MUTE, fontsize=9.5)
    fig.subplots_adjust(left=0.13, right=0.98, top=0.88, bottom=0.08)
    fig.savefig(OUT / "mood_ring.png", dpi=170)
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
    fig.text(0.06, 0.02, "148 holds from 1990 to 2026. Moves run from the trading day before the statement to the "
             "statement day. Bond data starts in 1995. Source: RBA.", ha="left", color=MUTE, fontsize=9.5)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.83, bottom=0.12)
    fig.savefig(OUT / "holds.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    mood_ring()
    holds()
    print("saved", [p.name for p in OUT.glob("*.png")])
