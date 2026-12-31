"""Main results for the teens most and least exposed to the minimum wage (62_exposure.py): the top and bottom
terciles, within age group, of (a) the exposed share of their demographic cell (bite x hourly-paid rate) and (b) the
bite alone.  Runs 32 (event studies, state block bootstrap) and 51 (stacked regression with controls) for the four
groups, three age groups, six school-work outcomes and the two wage outcomes; writes output/tables/tabE_exposure.md,
output/tables/exposure_eventstudy_summary.csv, paper/figures/figE_exposure_1619.png and figE_bite_1619.png."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"
sys.path.insert(0, str(PF / "python")); from aelib import PALETTE, INK2, style_axes
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = sys.argv[1] if len(sys.argv) > 1 else "49"
OUT = ["enr_emp", "enr_only", "emp_only", "neither", "enrolled", "employed", "log_wage", "log_earnweek"]
TITLES = ["Enrolled and employed", "Enrolled only", "Employed only", "Neither", "Enrolled", "Employed", "Log hourly wage", "Log weekly earnings"]
AGES = [("16", "17"), ("18", "19"), ("16", "19")]
DEFS = [("exp", "exposed share (bite x hourly-paid rate)"), ("bite", "bite (share of hourly workers within 10% of the minimum)")]
GROUPS = [("high", "Most exposed third"), ("low", "Least exposed third")]

def run32(r):
    ages, y, dfn, g = r; tag = f"mw_{ages[0]}{ages[1]}_{y}_unit_{dfn}_{g}"
    if (TAB / f"{tag}_event.csv").exists(): return tag, 0
    p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--B", B, "--ages", *ages, "--outcome", y, "--events", "unit", "--ses", f"{dfn}_{g}", "--tag", tag], capture_output=True, text=True, cwd=PF)
    if p.returncode: print(tag, p.stderr[-600:])
    return tag, p.returncode

def run51():
    names = [f"{dfn}_{g}" for dfn, _ in DEFS for g, _ in GROUPS]; f = TAB / "mw_stacked_controls.csv"
    if f.exists():
        R = pd.read_csv(f)
        if all(set(OUT) <= set(R.outcome[R.group == n]) for n in names): return "51", 0
    p = subprocess.run([sys.executable, str(PF / "python" / "51_stacked_controls.py"), "--groups=" + ",".join(names), "--outcomes=" + ",".join(OUT)], capture_output=True, text=True, cwd=PF)
    print(p.stdout[-2000:]); print(p.stderr[-1500:] if p.returncode else "")
    return "51", p.returncode

if __name__ == "__main__":
    runs = [(a, y, dfn, g) for dfn, _ in DEFS for a in AGES for y in OUT for g, _ in GROUPS]
    with ThreadPoolExecutor(4) as ex:
        f51 = ex.submit(run51)
        for tag, rc in ex.map(run32, runs): print(tag, "ok" if rc == 0 else f"rc={rc}", flush=True)
        print(*f51.result())
    R = pd.read_csv(TAB / "mw_stacked_controls.csv", dtype={"ages": str})
    def star(b, se): z = abs(b / se); return "***" if z > 2.576 else "**" if z > 1.96 else "*" if z > 1.645 else ""
    md = ["Most and least exposed teens: stacked regression estimates with individual controls, coefficient on post x treated, standard errors clustered by state.",
          "Groups are the top and bottom terciles, within age group, of the demographic cell's exposure (62_exposure.py).\n"]
    for dfn, dlab in DEFS:
        md += [f"Definition: {dlab}\n", "| | 16-17 most | 16-17 least | 18-19 most | 18-19 least | 16-19 most | 16-19 least |", "|---|---|---|---|---|---|---|"]
        for y, t in zip(OUT, TITLES):
            b_row, s_row = [], []
            for a in ("1617", "1819", "1619"):
                for g, _ in GROUPS:
                    r = R[(R.ages == a) & (R.group == f"{dfn}_{g}") & (R.outcome == y)].iloc[0]; b_row.append(f"{r.stacked_ctrl:.3f}{star(r.stacked_ctrl, r.stacked_ctrl_se)}"); s_row.append(f"({r.stacked_ctrl_se:.3f})")
            md += [f"| {t} | " + " | ".join(b_row) + " |", "| | " + " | ".join(s_row) + " |"]
        md.append("")
    (TAB / "tabE_exposure.md").write_text("\n".join(md)); print("\n".join(md))
    rows = []
    for dfn, _ in DEFS:
        for a0, a1 in AGES:
            for y in OUT:
                for g, lab in GROUPS:
                    s = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{dfn}_{g}_simple.csv").iloc[0]
                    rows.append(dict(definition=dfn, ages=f"{a0}-{a1}", outcome=y, group=lab, post_avg=s.post_avg, se=s.se, pre_avg=s.pre_avg, se_pre=s.se_pre, n_events=s.n_events, n_obs=s.n_obs))
    S = pd.DataFrame(rows); S.to_csv(TAB / "exposure_eventstudy_summary.csv", index=False); print(S.round(4).to_string(index=False))
    for dfn, dlab in DEFS:
        fig, axes = plt.subplots(2, 4, figsize=(15, 6.5))
        for ax, y, t in zip(axes.flat, OUT, TITLES):
            for (g, lab), col, dx in zip(GROUPS, PALETTE[:2], (-0.12, 0.12)):
                e = pd.read_csv(TAB / f"mw_1619_{y}_unit_{dfn}_{g}_event.csv")
                ax.errorbar(e.k + dx, e.estimate, 1.96 * e.se, fmt="o", ms=4, color=col, lw=1.2, capsize=2, label=lab)
            ax.axhline(0, color=INK2, lw=0.8); ax.axvline(-0.5, color="#dddddd", lw=0.8); ax.set_xticks(range(-3, 4)); style_axes(ax); ax.set_title(t, fontsize=10, loc="left")
        axes[0, 0].legend(frameon=False, fontsize=9, loc="upper left")
        for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
        for ax in axes[:, 0]: ax.set_ylabel("Effect")
        fig.suptitle(f"Most and least exposed teens, ages 16-19, by {dlab}: event-time effects, 95% intervals (state block bootstrap)", fontsize=11, x=0.01, ha="left")
        fig.tight_layout(); fig.savefig(FIG / f"figE_{dfn}_1619.png", dpi=180)
    print("wrote figures")
