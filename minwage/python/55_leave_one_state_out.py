"""55_leave_one_state_out.py -- leave-one-state-out check for the main post-event averages.

For each state that contains a treated unit, drop every teen in that state (treated units and controls alike) and
re-estimate the post-event average with the paper's estimator (32_stacked_events.py, unit design, 70 events).
Outcomes: enrolled, employed, neither; ages 16-17 and 18-19, as in Table 7.  Point estimates only (--B 0); the
full-sample estimate and its block-bootstrap standard error come from the existing mw_<ages>_<y>_unit_simple.csv.

Usage:  python python/55_leave_one_state_out.py [--P 4] [--plot_only]
Outputs: output/tables/loso_estimates.csv, output/tables/loso_summary.md, paper/figures/figL_loso.png
"""
import argparse, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aelib import PALETTE, INK2, GRID, style_axes, to_markdown

PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"; LOG = PF / "output" / "logs"; LOG.mkdir(exist_ok=True, parents=True)
ap = argparse.ArgumentParser(); ap.add_argument("--P", type=int, default=4); ap.add_argument("--plot_only", action="store_true"); a = ap.parse_args()
USPS = {1: "AL", 2: "AK", 4: "AZ", 5: "AR", 6: "CA", 8: "CO", 9: "CT", 10: "DE", 11: "DC", 12: "FL", 13: "GA", 15: "HI", 16: "ID", 17: "IL", 18: "IN", 19: "IA", 20: "KS", 21: "KY", 22: "LA", 23: "ME", 24: "MD", 25: "MA", 26: "MI", 27: "MN", 28: "MS", 29: "MO", 30: "MT", 31: "NE", 32: "NV", 33: "NH", 34: "NJ", 35: "NM", 36: "NY", 37: "NC", 38: "ND", 39: "OH", 40: "OK", 41: "OR", 42: "PA", 44: "RI", 45: "SC", 46: "SD", 47: "TN", 48: "TX", 49: "UT", 50: "VT", 51: "VA", 53: "WA", 54: "WV", 55: "WI", 56: "WY"}
OUTS = [("enrolled", "Enrolled"), ("employed", "Employed"), ("neither", "Neither")]; AGES = [("1617", "Ages 16-17"), ("1819", "Ages 18-19")]

# treated states and their weight in the main estimate (from the by-event file of the main run)
BE = pd.read_csv(TAB / "mw_1617_enrolled_unit_byevent.csv")
BE["state"] = np.where(BE.unit < 100, BE.unit, BE.unit // 1000).astype(int)
wstate = BE.groupby("state").weight.sum().sort_values(ascending=False); nstate = BE.groupby("state").size()
states = sorted(wstate.index)

if not a.plot_only:
    runs = [(ag, y, s) for ag, _ in AGES for y, _ in OUTS for s in states]
    def go(r):
        ag, y, s = r; tag = f"loso_{ag}_{y}_{s}"
        if (TAB / f"{tag}_simple.csv").exists(): return tag, 0
        p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--ages", ag[:2], ag[2:], "--outcome", y, "--events", "unit", "--B", "0",
                            "--query", f"state_fips != {s}", "--tag", tag], capture_output=True, text=True, cwd=PF)
        (LOG / f"{tag}.log").write_text(p.stdout + p.stderr); return tag, p.returncode
    with ThreadPoolExecutor(a.P) as ex:
        for i, (tag, rc) in enumerate(ex.map(go, runs), 1):
            print(f"[{i}/{len(runs)}] {tag} rc={rc}", flush=True)

# ---- collect ----
rows = []
for ag, _ in AGES:
    for y, _ in OUTS:
        full = pd.read_csv(TAB / f"mw_{ag}_{y}_unit_simple.csv").iloc[0]
        for s in states:
            f = TAB / f"loso_{ag}_{y}_{s}_simple.csv"
            if not f.exists(): continue
            r = pd.read_csv(f).iloc[0]
            rows.append(dict(ages=ag, outcome=y, state=s, usps=USPS[s], weight_share=wstate[s], n_events_state=int(nstate[s]), post_avg=r.post_avg, pre_avg=r.pre_avg, n_events=int(r.n_events),
                             full_post=full.post_avg, full_se=full.se, full_pre=full.pre_avg))
R = pd.DataFrame(rows); R["shift_in_se"] = (R.post_avg - R.full_post) / R.full_se
R.to_csv(TAB / "loso_estimates.csv", index=False)

# ---- summary table ----
lines = ["# Leave-one-state-out: post-event averages when each treated state is dropped entirely\n",
         "Unit design, 70 events, clean controls, population weights; the paper's estimator (differences of weighted means by relative year, year -1 the base, events weighted by treated teen population). "
         "Dropping a state removes its treated units and its control units. Full: the main estimate with its block-bootstrap s.e. Min/Max: the smallest and largest of the %d leave-one-out estimates, with the state dropped. "
         "Shift: (leave-one-out minus full) / full s.e.\n" % len(states),
         "| Ages | Outcome | Full (s.e.) | Min [state] | Max [state] | Largest shift (s.e. units) [state] | Events range |", "|---|---|---|---|---|---|---|"]
for ag, al in AGES:
    for y, yl in OUTS:
        g = R[(R.ages == ag) & (R.outcome == y)]
        if g.empty: continue
        lo, hi = g.loc[g.post_avg.idxmin()], g.loc[g.post_avg.idxmax()]; big = g.loc[g.shift_in_se.abs().idxmax()]
        lines.append(f"| {al} | {yl} | {g.full_post.iloc[0]:.4f} ({g.full_se.iloc[0]:.4f}) | {lo.post_avg:.4f} [{lo.usps}] | {hi.post_avg:.4f} [{hi.usps}] | {big.shift_in_se:+.2f} [{big.usps}] | {g.n_events.min()}-{g.n_events.max()} |")
lines += ["", "## Weight of each treated state in the main estimate (ages 16-17, enrolled run; shares of the event weights)\n", "| State | Events | Weight share |", "|---|---|---|"]
for s in wstate.index[:12]:
    lines.append(f"| {USPS[s]} | {int(nstate[s])} | {wstate[s]:.3f} |")
lines += ["", "## Estimates dropping the three largest states\n", "| Ages | Outcome | Full | drop CA | drop NY | drop " + USPS[wstate.index[2]] + " |", "|---|---|---|---|---|---|"]
for ag, al in AGES:
    for y, yl in OUTS:
        g = R[(R.ages == ag) & (R.outcome == y)].set_index("state")
        if g.empty: continue
        vals = [f"{g.post_avg.get(s, np.nan):.4f}" for s in (6, 36, wstate.index[2])]
        lines.append(f"| {al} | {yl} | {g.full_post.iloc[0]:.4f} | " + " | ".join(vals) + " |")
(TAB / "loso_summary.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

# ---- figure: one panel per (age group, outcome); dots = leave-one-out estimates sorted, line = full estimate, band = its 95% interval ----
fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=False)
for i, (ag, al) in enumerate(AGES):
    for j, (y, yl) in enumerate(OUTS):
        ax = axes[i, j]; g = R[(R.ages == ag) & (R.outcome == y)].sort_values("post_avg").reset_index(drop=True)
        if g.empty: continue
        fp, fs = g.full_post.iloc[0], g.full_se.iloc[0]
        ax.axhspan(fp - 1.96 * fs, fp + 1.96 * fs, color=PALETTE[0], alpha=0.10, lw=0)
        ax.axhline(fp, color=PALETTE[0], lw=1.5); ax.axhline(0, color=INK2, lw=0.8)
        big = g.weight_share >= 0.10
        ax.scatter(g.index[~big], g.post_avg[~big], s=28, color=PALETTE[0], zorder=3)
        ax.scatter(g.index[big], g.post_avg[big], s=46, color=PALETTE[1], zorder=4)
        for k in g.index[big]: ax.annotate(g.usps[k], (k, g.post_avg[k]), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8, color=INK2)
        ax.set_xticks(g.index); ax.set_xticklabels(g.usps, rotation=90, fontsize=6.5)
        ax.set_title(f"{yl}, {al.lower()}", fontsize=11, loc="left"); style_axes(ax)
        if j == 0: ax.set_ylabel("Post-event average (share)")
fig.suptitle("Leave-one-state-out: the main estimate with each treated state dropped (line and band: full-sample estimate and 95% interval; orange: states with 10%+ of the weight)", fontsize=10, x=0.01, ha="left")
fig.tight_layout(); fig.savefig(FIG / "figL_loso.png", dpi=200); print("wrote", FIG / "figL_loso.png")
