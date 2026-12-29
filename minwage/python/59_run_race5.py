"""Table 6 and Figure 7 with five race/ethnicity groups: non-Hispanic white, Black, Hispanic, Asian or Pacific
Islander, other (coding in 30_build_cps_monthly.py).  Runs 32 (event studies, state block bootstrap) and 51 (stacked
regression with controls) for each group, three age groups, six outcomes; writes output/tables/tab06_race5.md,
output/tables/race5_eventstudy_summary.csv, paper/figures/figR_race5_1619.png and figR_race5_byage.png."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"
sys.path.insert(0, str(PF / "python")); from aelib import PALETTE, INK2, style_axes
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = sys.argv[1] if len(sys.argv) > 1 else "49"
OUT = ["enr_emp", "enr_only", "emp_only", "neither", "enrolled", "employed"]
TITLES = ["Enrolled and employed", "Enrolled only", "Employed only", "Neither", "Enrolled", "Employed"]
AGES = [("16", "17"), ("18", "19"), ("16", "19")]
GROUPS = [(1, "r_white", "White"), (2, "r_black", "Black"), (3, "r_hispanic", "Hispanic"), (4, "r_asian", "Asian/PI"), (5, "r_other", "Other")]
COLORS = PALETTE[:4] + ["#8e6bbf"]

def run32(r):
    ages, y, (k, g, _) = r; tag = f"mw_{ages[0]}{ages[1]}_{y}_unit_{g}"
    if (TAB / f"{tag}_event.csv").exists(): return tag, 0
    p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--B", B, "--ages", *ages, "--outcome", y, "--events", "unit", "--query", f"race5 == {k}", "--tag", tag], capture_output=True, text=True, cwd=PF)
    if p.returncode: print(tag, p.stderr[-600:])
    return tag, p.returncode

def run51():
    f = TAB / "mw_stacked_controls.csv"; names = [g for _, g, _ in GROUPS]
    if f.exists() and set(names) <= set(pd.read_csv(f).group): return "51", 0
    p = subprocess.run([sys.executable, str(PF / "python" / "51_stacked_controls.py"), "--groups=" + ",".join(names), "--outcomes=" + ",".join(OUT)], capture_output=True, text=True, cwd=PF)
    print(p.stdout[-2000:]); print(p.stderr[-1500:] if p.returncode else "")
    return "51", p.returncode

if __name__ == "__main__":
    runs = [(a, y, g) for a in AGES for y in OUT for g in GROUPS]
    with ThreadPoolExecutor(4) as ex:
        f51 = ex.submit(run51)
        for tag, rc in ex.map(run32, runs): print(tag, "ok" if rc == 0 else f"rc={rc}", flush=True)
        print(*f51.result())
    d = pd.read_csv(PF / "data" / "clean" / "cps_monthly_1624.csv.gz", usecols=["age", "race5", "weight"]); d = d[d.age <= 19]
    shares = d.groupby("race5").weight.sum() / d.weight.sum(); print("shares:", {lab: round(float(shares[k]), 3) for k, _, lab in GROUPS})
    R = pd.read_csv(TAB / "mw_stacked_controls.csv", dtype={"ages": str})
    def star(b, se): z = abs(b / se); return "***" if z > 2.576 else "**" if z > 1.96 else "*" if z > 1.645 else ""
    md = ["Table 6 (five groups): stacked regression estimates with individual controls, coefficient on post x treated, standard errors clustered by state.",
          "Shares of teens: " + ", ".join(f"{lab} {shares[k]:.1%}" for k, _, lab in GROUPS) + ".\n"]
    for a, al in (("1617", "16-17"), ("1819", "18-19"), ("1619", "16-19")):
        md += [f"Ages {al}\n", "| | " + " | ".join(lab for _, _, lab in GROUPS) + " |", "|---|" + "---|" * len(GROUPS)]
        for y, t in zip(OUT, TITLES):
            b_row, s_row = [], []
            for _, g, _ in GROUPS:
                r = R[(R.ages == a) & (R.group == g) & (R.outcome == y)].iloc[0]; b_row.append(f"{r.stacked_ctrl:.3f}{star(r.stacked_ctrl, r.stacked_ctrl_se)}"); s_row.append(f"({r.stacked_ctrl_se:.3f})")
            md += [f"| {t} | " + " | ".join(b_row) + " |", "| | " + " | ".join(s_row) + " |"]
        md.append("")
    (TAB / "tab06_race5.md").write_text("\n".join(md)); print("\n".join(md))
    rows = []
    for a0, a1 in AGES:
        for y in OUT:
            for _, g, lab in GROUPS:
                s = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{g}_simple.csv").iloc[0]
                rows.append(dict(ages=f"{a0}-{a1}", outcome=y, group=lab, post_avg=s.post_avg, se=s.se, pre_avg=s.pre_avg, se_pre=s.se_pre, n_events=s.n_events, n_obs=s.n_obs))
    S = pd.DataFrame(rows); S.to_csv(TAB / "race5_eventstudy_summary.csv", index=False); print(S.round(4).to_string(index=False))
    def panel(ax, a0, a1, y, t, legend=False):
        for (k, g, lab), col, dx in zip(GROUPS, COLORS, np.linspace(-0.24, 0.24, 5)):
            e = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{g}_event.csv")
            ax.errorbar(e.k + dx, e.estimate, 1.96 * e.se, fmt="o", ms=3, color=col, lw=1, capsize=1.5, label=lab)
        ax.axhline(0, color=INK2, lw=0.8); ax.axvline(-0.5, color="#dddddd", lw=0.8); ax.set_xticks(range(-3, 4)); style_axes(ax)
        ax.set_title(f"{t}, ages {a0}-{a1}", fontsize=10, loc="left")
        if legend: ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=2)
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.8))
    for ax, y, t in zip(axes.flat, OUT, TITLES): panel(ax, "16", "19", y, t, legend=(y == OUT[0]))
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    for ax in axes[:, 0]: ax.set_ylabel("Effect (share)")
    fig.suptitle("School-work status by race and ethnicity, ages 16-19: event-time effects, 95% intervals (state block bootstrap)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figR_race5_1619.png", dpi=180)
    fig, axes = plt.subplots(2, 6, figsize=(17, 6.4))
    for i, (a0, a1) in enumerate(AGES[:2]):
        for j, (y, t) in enumerate(zip(OUT, TITLES)): panel(axes[i, j], a0, a1, y, t, legend=(i == 0 and j == 0))
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    for ax in axes[:, 0]: ax.set_ylabel("Effect (share)")
    fig.suptitle("School-work status by race and ethnicity and age: event-time effects, 95% intervals", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figR_race5_byage.png", dpi=180); print("wrote figures")
