"""Table 4 and Figure 5 with the split by poverty status instead of the $50,000 line.  Poverty status: family income
bracket midpoint against the Census weighted-average threshold for the household's size (aelib.poverty_ratio).
Runs 32 (event studies, state block bootstrap) for below / at-or-above the line, three age groups, six outcomes, and
51 (stacked regression with controls) for the same groups; writes output/tables/tab04_poverty.md,
output/tables/poverty_eventstudy_summary.csv, paper/figures/figP_poverty_1619.png and figP_poverty_byage.png."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"
sys.path.insert(0, str(PF / "python")); from aelib import PALETTE, INK2, style_axes, poverty_ratio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = sys.argv[1] if len(sys.argv) > 1 else "99"
OUT = ["enr_emp", "enr_only", "emp_only", "neither", "enrolled", "employed"]
TITLES = ["Enrolled and employed", "Enrolled only", "Employed only", "Neither", "Enrolled", "Employed"]
AGES = [("16", "17"), ("18", "19"), ("16", "19")]
GROUPS = [("pov_below", "Below poverty line"), ("pov_above", "At or above")]

def run32(r):
    ages, y, g = r; tag = f"mw_{ages[0]}{ages[1]}_{y}_unit_{g}"
    if (TAB / f"{tag}_event.csv").exists(): return tag, 0
    p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--B", B, "--ages", *ages, "--outcome", y, "--events", "unit", "--ses", g, "--tag", tag], capture_output=True, text=True, cwd=PF)
    if p.returncode: print(tag, p.stderr[-600:])
    return tag, p.returncode

def run51():
    f = TAB / "mw_stacked_controls.csv"
    if f.exists() and {"pov_below", "pov_above"} <= set(pd.read_csv(f).group): return "51", 0     # already done
    p = subprocess.run([sys.executable, str(PF / "python" / "51_stacked_controls.py"), "--groups=pov_below,pov_above", "--outcomes=" + ",".join(OUT)], capture_output=True, text=True, cwd=PF)
    print(p.stdout[-3000:]); print(p.stderr[-1500:] if p.returncode else "")
    return "51", p.returncode

if __name__ == "__main__":
    runs = [(a, y, g) for a in AGES for y in OUT for g, _ in GROUPS]
    with ThreadPoolExecutor(4) as ex:
        f51 = ex.submit(run51)
        for tag, rc in ex.map(run32, runs): print(tag, "ok" if rc == 0 else f"rc={rc}", flush=True)
        print(*f51.result())
    # shares below the line, for the text
    d = pd.read_csv(PF / "data" / "clean" / "cps_monthly_1624.csv.gz", usecols=["year", "age", "faminc", "hhsize", "weight"]); d = d[d.age <= 19]
    pr = poverty_ratio(d); ok = pr.notna()
    shares = {f"{a0}-{a1}": float(np.average((pr[ok & d.age.between(a0, a1)] < 1), weights=d.weight[ok & d.age.between(a0, a1)])) for a0, a1 in ((16, 17), (18, 19), (16, 19))}
    print("share of teens below the poverty line (income reported):", {k: round(v, 3) for k, v in shares.items()}, " income not reported:", round(1 - ok[d.age <= 19].mean(), 3))
    # Table 4 (stacked regression with controls)
    R = pd.read_csv(TAB / "mw_stacked_controls.csv", dtype={"ages": str}); R = R[R.group.isin(["pov_below", "pov_above"])]
    def star(b, se): z = abs(b / se); return "***" if z > 2.576 else "**" if z > 1.96 else "*" if z > 1.645 else ""
    lines = ["| | 16-17 below | 16-17 above | 18-19 below | 18-19 above | 16-19 below | 16-19 above |", "|---|---|---|---|---|---|---|"]
    for y, t in zip(OUT, TITLES):
        b_row, s_row = [], []
        for a in ("1617", "1819", "1619"):
            for g in ("pov_below", "pov_above"):
                r = R[(R.ages == a) & (R.group == g) & (R.outcome == y)].iloc[0]; b_row.append(f"{r.stacked_ctrl:.3f}{star(r.stacked_ctrl, r.stacked_ctrl_se)}"); s_row.append(f"({r.stacked_ctrl_se:.3f})")
        lines.append(f"| {t} | " + " | ".join(b_row) + " |"); lines.append("| | " + " | ".join(s_row) + " |")
    md = ("Table 4 (poverty split): stacked regression estimates with individual controls, coefficient on post x treated, standard errors clustered by state.\n"
          "Below = family income below the official poverty threshold for the household's size; above = at or above it; income not reported excluded.\n"
          f"Share of teens below the line: 16-17 {shares['16-17']:.1%}, 18-19 {shares['18-19']:.1%}.\n\n" + "\n".join(lines) + "\n")
    (TAB / "tab04_poverty.md").write_text(md); print(md)
    # event-study summary and figures
    rows = []
    for a0, a1 in AGES:
        for y in OUT:
            for g, _ in GROUPS:
                s = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{g}_simple.csv").iloc[0]
                rows.append(dict(ages=f"{a0}-{a1}", outcome=y, group=g, post_avg=s.post_avg, se=s.se, pre_avg=s.pre_avg, se_pre=s.se_pre, n_events=s.n_events, n_obs=s.n_obs))
    S = pd.DataFrame(rows); S.to_csv(TAB / "poverty_eventstudy_summary.csv", index=False); print(S.round(4).to_string(index=False))
    def panel(ax, a0, a1, y, t, legend=False):
        for (g, lab), col, dx in zip(GROUPS, PALETTE[:2], (-0.12, 0.12)):
            e = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{g}_event.csv")
            ax.errorbar(e.k + dx, e.estimate, 1.96 * e.se, fmt="o", ms=4, color=col, lw=1.2, capsize=2, label=lab)
        ax.axhline(0, color=INK2, lw=0.8); ax.axvline(-0.5, color="#dddddd", lw=0.8); ax.set_xticks(range(-3, 4)); style_axes(ax)
        ax.set_title(f"{t}, ages {a0}-{a1}", fontsize=10, loc="left")
        if legend: ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.5))
    for ax, y, t in zip(axes.flat, OUT, TITLES): panel(ax, "16", "19", y, t, legend=(y == OUT[0]))
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    for ax in axes[:, 0]: ax.set_ylabel("Effect (share)")
    fig.suptitle("School-work status by poverty status, ages 16-19: event-time effects, 95% intervals (state block bootstrap)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figP_poverty_1619.png", dpi=180)
    fig, axes = plt.subplots(2, 6, figsize=(16, 6.2))
    for i, (a0, a1) in enumerate(AGES[:2]):
        for j, (y, t) in enumerate(zip(OUT, TITLES)): panel(axes[i, j], a0, a1, y, t, legend=(i == 0 and j == 0))
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    for ax in axes[:, 0]: ax.set_ylabel("Effect (share)")
    fig.suptitle("School-work status by poverty status and age: event-time effects, 95% intervals", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figP_poverty_byage.png", dpi=180); print("wrote figures")
