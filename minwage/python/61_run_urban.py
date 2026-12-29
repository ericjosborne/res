"""School-work status in and outside metropolitan areas (CPS METRO: 2-4 metropolitan, 1 not; 0 not identifiable
excluded).  Runs 32 (event studies, state block bootstrap) and 51 (stacked regression with controls) for the two groups,
three age groups, six outcomes; writes output/tables/tabU_urban_rural.md, output/tables/urban_eventstudy_summary.csv,
paper/figures/figU_urban_1619.png and figU_urban_byage.png.  County units are all metropolitan, so the non-metropolitan
estimate uses the state-remainder events only."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"
sys.path.insert(0, str(PF / "python")); from aelib import PALETTE, INK2, style_axes
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = sys.argv[1] if len(sys.argv) > 1 else "99"
OUT = ["enr_emp", "enr_only", "emp_only", "neither", "enrolled", "employed"]
TITLES = ["Enrolled and employed", "Enrolled only", "Employed only", "Neither", "Enrolled", "Employed"]
AGES = [("16", "17"), ("18", "19"), ("16", "19")]
GROUPS = [("urban", "metro >= 2 & metro <= 4", "Metropolitan"), ("rural", "metro == 1", "Non-metropolitan")]

def run32(r):
    ages, y, (g, q, _) = r; tag = f"mw_{ages[0]}{ages[1]}_{y}_unit_{g}"
    if (TAB / f"{tag}_event.csv").exists(): return tag, 0
    p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--B", B, "--ages", *ages, "--outcome", y, "--events", "unit", "--query", q, "--tag", tag], capture_output=True, text=True, cwd=PF)
    if p.returncode: print(tag, p.stderr[-600:])
    return tag, p.returncode

def run51():
    f = TAB / "mw_stacked_controls.csv"
    if f.exists() and {"urban", "rural"} <= set(pd.read_csv(f).group): return "51", 0
    p = subprocess.run([sys.executable, str(PF / "python" / "51_stacked_controls.py"), "--groups=urban,rural", "--outcomes=" + ",".join(OUT)], capture_output=True, text=True, cwd=PF)
    print(p.stdout[-2000:]); print(p.stderr[-1500:] if p.returncode else "")
    return "51", p.returncode

if __name__ == "__main__":
    runs = [(a, y, g) for a in AGES for y in OUT for g in GROUPS]
    with ThreadPoolExecutor(4) as ex:
        f51 = ex.submit(run51)
        for tag, rc in ex.map(run32, runs): print(tag, "ok" if rc == 0 else f"rc={rc}", flush=True)
        print(*f51.result())
    d = pd.read_csv(PF / "data" / "clean" / "cps_monthly_1624.csv.gz", usecols=["age", "metro", "weight"]); d = d[d.age <= 19]
    print("metro shares among teens:", (d.groupby("metro").weight.sum() / d.weight.sum()).round(3).to_dict())
    R = pd.read_csv(TAB / "mw_stacked_controls.csv", dtype={"ages": str})
    def star(b, se): z = abs(b / se); return "***" if z > 2.576 else "**" if z > 1.96 else "*" if z > 1.645 else ""
    lines = ["| | 16-17 metro | 16-17 non-metro | 18-19 metro | 18-19 non-metro | 16-19 metro | 16-19 non-metro |", "|---|---|---|---|---|---|---|"]
    for y, t in zip(OUT, TITLES):
        b_row, s_row = [], []
        for a in ("1617", "1819", "1619"):
            for g, _, _ in GROUPS:
                r = R[(R.ages == a) & (R.group == g) & (R.outcome == y)].iloc[0]; b_row.append(f"{r.stacked_ctrl:.3f}{star(r.stacked_ctrl, r.stacked_ctrl_se)}"); s_row.append(f"({r.stacked_ctrl_se:.3f})")
        lines.append(f"| {t} | " + " | ".join(b_row) + " |"); lines.append("| | " + " | ".join(s_row) + " |")
    md = "Urban/rural split: stacked regression estimates with individual controls, coefficient on post x treated, standard errors clustered by state.\nMetro = CPS METRO 2-4, non-metro = METRO 1; not identifiable excluded.\n\n" + "\n".join(lines) + "\n"
    (TAB / "tabU_urban_rural.md").write_text(md); print(md)
    rows = []
    for a0, a1 in AGES:
        for y in OUT:
            for g, _, lab in GROUPS:
                s = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{g}_simple.csv").iloc[0]
                rows.append(dict(ages=f"{a0}-{a1}", outcome=y, group=lab, post_avg=s.post_avg, se=s.se, pre_avg=s.pre_avg, se_pre=s.se_pre, n_events=s.n_events, n_obs=s.n_obs))
    S = pd.DataFrame(rows); S.to_csv(TAB / "urban_eventstudy_summary.csv", index=False); print(S.round(4).to_string(index=False))
    def panel(ax, a0, a1, y, t, legend=False):
        for (g, _, lab), col, dx in zip(GROUPS, PALETTE[:2], (-0.12, 0.12)):
            e = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_{g}_event.csv")
            ax.errorbar(e.k + dx, e.estimate, 1.96 * e.se, fmt="o", ms=4, color=col, lw=1.2, capsize=2, label=lab)
        ax.axhline(0, color=INK2, lw=0.8); ax.axvline(-0.5, color="#dddddd", lw=0.8); ax.set_xticks(range(-3, 4)); style_axes(ax)
        ax.set_title(f"{t}, ages {a0}-{a1}", fontsize=10, loc="left")
        if legend: ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.5))
    for ax, y, t in zip(axes.flat, OUT, TITLES): panel(ax, "16", "19", y, t, legend=(y == OUT[0]))
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    for ax in axes[:, 0]: ax.set_ylabel("Effect (share)")
    fig.suptitle("School-work status in and outside metropolitan areas, ages 16-19: event-time effects, 95% intervals (state block bootstrap)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figU_urban_1619.png", dpi=180)
    fig, axes = plt.subplots(2, 6, figsize=(16, 6.2))
    for i, (a0, a1) in enumerate(AGES[:2]):
        for j, (y, t) in enumerate(zip(OUT, TITLES)): panel(axes[i, j], a0, a1, y, t, legend=(i == 0 and j == 0))
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    for ax in axes[:, 0]: ax.set_ylabel("Effect (share)")
    fig.suptitle("School-work status in and outside metropolitan areas, by age: event-time effects, 95% intervals", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figU_urban_byage.png", dpi=180); print("wrote figures")
