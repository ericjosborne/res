"""56_placebo_events.py -- placebo (permutation) check for the main post-event averages.

Each of the 70 events is reassigned to one of its own clean control units, drawn at random: a unit in another state
with no qualifying increase in the window.  The paper's estimator (32_stacked_events.py, --placebo_reps) is then
run as if those units had been treated on the real event dates, keeping the event calendar, the window, the
remaining controls and the population weights.  Repeating this gives the distribution of the estimate under no
treatment; the share of placebo estimates at least as large in absolute value as the actual one is a permutation
p-value, and the placebo standard deviation is a check on the block-bootstrap standard error.

Usage:  python python/56_placebo_events.py [--reps 500] [--plot_only]
Outputs: output/tables/placebo_summary.md, paper/figures/figL_placebo.png
"""
import argparse, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aelib import PALETTE, INK2, style_axes

PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"; LOG = PF / "output" / "logs"; LOG.mkdir(exist_ok=True, parents=True)
ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=500); ap.add_argument("--plot_only", action="store_true"); a = ap.parse_args()
OUTS = [("enrolled", "Enrolled"), ("employed", "Employed"), ("neither", "Neither")]; AGES = [("1617", "Ages 16-17"), ("1819", "Ages 18-19")]
runs = [(ag, y) for ag, _ in AGES for y, _ in OUTS]

if not a.plot_only:
    def go(r):
        ag, y = r; tag = f"placebo_{ag}_{y}"
        p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--ages", ag[:2], ag[2:], "--outcome", y, "--events", "unit", "--B", "0",
                            "--placebo_reps", str(a.reps), "--tag", tag], capture_output=True, text=True, cwd=PF)
        (LOG / f"{tag}.log").write_text(p.stdout + p.stderr); return tag, p.returncode
    with ThreadPoolExecutor(3) as ex:
        for tag, rc in ex.map(go, runs): print(tag, "rc", rc, flush=True)

lines = ["# Placebo events: each event reassigned to one of its own clean control units, %d draws\n" % a.reps,
         "Actual: the main estimate with its block-bootstrap s.e. Placebo s.d.: standard deviation of the placebo post-event averages. p: share of placebo estimates at least as large in absolute value as the actual one "
         "(two-sided permutation p-value). Pre: the same for the pre-period average (years -3 and -2).\n",
         "| Ages | Outcome | Actual post (s.e.) | Placebo s.d. | p (post) | Actual pre | Placebo s.d. (pre) | p (pre) |", "|---|---|---|---|---|---|---|---|"]
fig, axes = plt.subplots(2, 3, figsize=(12, 6.2))
for i, (ag, al) in enumerate(AGES):
    for j, (y, yl) in enumerate(OUTS):
        f = TAB / f"placebo_{ag}_{y}_placebo.csv"
        if not f.exists(): continue
        P = pd.read_csv(f); S = pd.read_csv(TAB / f"mw_{ag}_{y}_unit_simple.csv").iloc[0]
        p_post = float((P.post_avg.abs() >= abs(S.post_avg)).mean()); p_pre = float((P.pre_avg.abs() >= abs(S.pre_avg)).mean())
        lines.append(f"| {al} | {yl} | {S.post_avg:.4f} ({S.se:.4f}) | {P.post_avg.std():.4f} | {p_post:.2f} | {S.pre_avg:.4f} | {P.pre_avg.std():.4f} | {p_pre:.2f} |")
        ax = axes[i, j]; ax.hist(P.post_avg, bins=30, color=PALETTE[0], alpha=0.75, edgecolor="white", linewidth=0.5)
        ax.axvline(S.post_avg, color=PALETTE[1], lw=2); ax.axvline(0, color=INK2, lw=0.8)
        ax.set_title(f"{yl}, {al.lower()}: p = {p_post:.2f}", fontsize=11, loc="left"); style_axes(ax)
        if i == 1: ax.set_xlabel("Post-event average under placebo assignment")
        if j == 0: ax.set_ylabel("Placebo draws")
(TAB / "placebo_summary.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))
fig.suptitle("Placebo events: distribution of the post-event average when each event is assigned to one of its clean controls (orange line: actual estimate)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(); fig.savefig(FIG / "figL_placebo.png", dpi=200); print("wrote", FIG / "figL_placebo.png")
