"""Main results for hours and full-time / part-time work: usual weekly hours over all teens (0 if not employed), usual
hours among the employed, and the shares of teens employed full-time (usually 35+ hours, WKSTAT) and part-time.
Runs 32 (event studies, state block bootstrap) and 51 (stacked regression with controls) by age group; writes
output/tables/tab03b_hours.md, output/tables/hours_eventstudy_summary.csv and paper/figures/figH_hours.png."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
PF = Path(__file__).resolve().parents[1]; TAB = PF / "output" / "tables"; FIG = PF / "paper" / "figures"
sys.path.insert(0, str(PF / "python")); from aelib import PALETTE, INK2, style_axes
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = sys.argv[1] if len(sys.argv) > 1 else "99"
OUT = ["hours", "hours_emp", "fulltime", "parttime"]
TITLES = ["Usual weekly hours, all teens", "Usual weekly hours, employed teens", "Employed full-time (share)", "Employed part-time (share)"]
AGES = [("16", "17"), ("18", "19"), ("16", "19")]

def run32(r):
    ages, y = r; tag = f"mw_{ages[0]}{ages[1]}_{y}_unit"
    if (TAB / f"{tag}_event.csv").exists(): return tag, 0
    p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--B", B, "--ages", *ages, "--outcome", y, "--events", "unit", "--tag", tag], capture_output=True, text=True, cwd=PF)
    if p.returncode: print(tag, p.stderr[-600:])
    return tag, p.returncode

def run51():
    f = TAB / "mw_stacked_controls.csv"
    if f.exists():
        R = pd.read_csv(f)
        if set(OUT) <= set(R.outcome[R.group == "all"]): return "51", 0
    p = subprocess.run([sys.executable, str(PF / "python" / "51_stacked_controls.py"), "--groups=all", "--outcomes=" + ",".join(OUT)], capture_output=True, text=True, cwd=PF)
    print(p.stdout[-2000:]); print(p.stderr[-1500:] if p.returncode else "")
    return "51", p.returncode

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        f51 = ex.submit(run51)
        for tag, rc in ex.map(run32, [(a, y) for a in AGES for y in OUT]): print(tag, "ok" if rc == 0 else f"rc={rc}", flush=True)
        print(*f51.result())
    d = pd.read_csv(PF / "data" / "clean" / "cps_monthly_1624.csv.gz", usecols=["age", "employed", "hours", "hours_emp", "fulltime", "parttime", "weight"]); d = d[d.age <= 19]
    for a0, a1 in AGES:
        x = d[d.age.between(a0 if isinstance(a0, int) else int(a0), int(a1))]; w = x.weight
        print(f"ages {a0}-{a1}: employed {np.average(x.employed, weights=w):.3f}  full-time {np.average(x.fulltime, weights=w):.3f}  part-time {np.average(x.parttime, weights=w):.3f}  "
              f"hours (all) {np.average(x.hours.fillna(0), weights=w):.2f}  hours (employed) {np.average(x.hours_emp.dropna(), weights=w[x.hours_emp.notna()]):.2f}")
    R = pd.read_csv(TAB / "mw_stacked_controls.csv", dtype={"ages": str}); R = R[R.group == "all"]
    def star(b, se): z = abs(b / se); return "***" if z > 2.576 else "**" if z > 1.96 else "*" if z > 1.645 else ""
    lines = ["| | Ages 16-17 | Ages 18-19 | Ages 16-19 |", "|---|---|---|---|"]
    for y, t in zip(OUT, TITLES):
        b_row, s_row = [], []
        for a in ("1617", "1819", "1619"):
            r = R[(R.ages == a) & (R.outcome == y)].iloc[0]; f = "{:.2f}" if y.startswith("hours") else "{:.3f}"
            b_row.append(f.format(r.stacked_ctrl) + star(r.stacked_ctrl, r.stacked_ctrl_se)); s_row.append("(" + f.format(r.stacked_ctrl_se) + ")")
        lines.append(f"| {t} | " + " | ".join(b_row) + " |"); lines.append("| | " + " | ".join(s_row) + " |")
    md = "Table 3b: stacked regression estimates with individual controls, coefficient on post x treated, standard errors clustered by state.\n\n" + "\n".join(lines) + "\n"
    (TAB / "tab03b_hours.md").write_text(md); print(md)
    rows = []
    for a0, a1 in AGES:
        for y in OUT:
            s = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_simple.csv").iloc[0]
            rows.append(dict(ages=f"{a0}-{a1}", outcome=y, post_avg=s.post_avg, se=s.se, pre_avg=s.pre_avg, se_pre=s.se_pre, n_events=s.n_events, n_obs=s.n_obs))
    S = pd.DataFrame(rows); S.to_csv(TAB / "hours_eventstudy_summary.csv", index=False); print(S.round(4).to_string(index=False))
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    for ax, y, t in zip(axes.flat, OUT, TITLES):
        for (a0, a1), col, dx in zip(AGES, PALETTE[:3], (-0.15, 0, 0.15)):
            e = pd.read_csv(TAB / f"mw_{a0}{a1}_{y}_unit_event.csv")
            ax.errorbar(e.k + dx, e.estimate, 1.96 * e.se, fmt="o", ms=4, color=col, lw=1.2, capsize=2, label=f"Ages {a0}-{a1}" + (" (pooled)" if a0 == "16" and a1 == "19" else ""))
        ax.axhline(0, color=INK2, lw=0.8); ax.axvline(-0.5, color="#dddddd", lw=0.8); ax.set_xticks(range(-3, 4)); style_axes(ax); ax.set_title(t, fontsize=10, loc="left")
        ax.set_ylabel("Effect (hours)" if y.startswith("hours") else "Effect (share)")
    axes[0, 0].legend(frameon=False, fontsize=9, loc="upper left")
    for ax in axes[1]: ax.set_xlabel("Years relative to the increase")
    fig.suptitle("Hours and full-time / part-time work, 70 events: event-time effects by age, 95% intervals (state block bootstrap)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figH_hours.png", dpi=180); print("wrote figure")
