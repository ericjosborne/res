"""Re-based event studies by sex: the Figure 6 estimates measured from the mean of the three pre-event years rather
than from year -1 alone.  Runs 32 for girls and boys, ages 16-17 and 16-19, six school-work outcomes, and draws
paper/figures/figA_sex_rebased.png (two rows: ages 16-19 and 16-17; year -1 base in grey, re-based in colour).
Tags mw_<ages>_<y>_unit_<female|male>_rb."""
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
runs = [(ages, y, q, g) for ages in (("16", "19"), ("16", "17")) for y in OUT for q, g in (("female==1", "female"), ("female==0", "male"))]

def run(r):
    ages, y, q, g = r; tag = f"mw_{ages[0]}{ages[1]}_{y}_unit_{g}_rb"
    if (TAB / f"{tag}_event_rebased.csv").exists(): return tag, 0
    p = subprocess.run([sys.executable, str(PF / "python" / "32_stacked_events.py"), "--B", B, "--ages", *ages, "--outcome", y, "--events", "unit", "--query", q, "--tag", tag], capture_output=True, text=True, cwd=PF)
    if p.returncode: print(tag, p.stderr[-800:])
    return tag, p.returncode

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        for tag, rc in ex.map(run, runs): print(tag, "ok" if rc == 0 else f"rc={rc}", flush=True)
    fig, axes = plt.subplots(2, 6, figsize=(16, 6.2), sharey=False)
    rows = []
    for i, ages in enumerate((("16", "19"), ("16", "17"))):
        for j, (y, t) in enumerate(zip(OUT, TITLES)):
            ax = axes[i, j]
            for g, col, dx in (("female", PALETTE[0], -0.12), ("male", PALETTE[1], 0.12)):
                tag = f"mw_{ages[0]}{ages[1]}_{y}_unit_{g}_rb"
                e0 = pd.read_csv(TAB / f"{tag}_event.csv"); e1 = pd.read_csv(TAB / f"{tag}_event_rebased.csv")
                ax.errorbar(e0.k + dx, e0.estimate, 1.96 * e0.se, fmt="o", ms=3, color="#b8b8b8", lw=0.8, capsize=0, zorder=1)
                ax.errorbar(e1.k + dx, e1.estimate, 1.96 * e1.se, fmt="o", ms=4, color=col, lw=1.2, capsize=2, zorder=2, label={"female": "Girls", "male": "Boys"}[g])
                s0 = pd.read_csv(TAB / f"{tag}_simple.csv"); s1 = pd.read_csv(TAB / f"{tag}_simple_rebased.csv")
                rows.append(dict(ages=f"{ages[0]}-{ages[1]}", outcome=y, group=g, post_base_m1=s0.post_avg[0], se_base_m1=s0.se[0], pre_base_m1=s0.pre_avg[0],
                                 post_rebased=s1.post_avg[0], se_rebased=s1.se[0]))
            ax.axhline(0, color=INK2, lw=0.8); ax.axvline(-0.5, color="#dddddd", lw=0.8)
            ax.set_title(f"{t}, ages {ages[0]}-{ages[1]}", fontsize=10, loc="left"); ax.set_xticks(range(-3, 4)); style_axes(ax)
            if j == 0: ax.set_ylabel("Effect (share)")
            if i == 1: ax.set_xlabel("Years relative to the increase")
    axes[0, 0].legend(frameon=False, fontsize=9, loc="upper left")
    fig.suptitle("School-work status by sex: event-time effects re-based on the mean of years -3 to -1 (colour) and on year -1 alone (grey)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "figA_sex_rebased.png", dpi=180); print("wrote", FIG / "figA_sex_rebased.png")
    R = pd.DataFrame(rows); R.to_csv(TAB / "sex_rebased_summary.csv", index=False); print(R.round(4).to_string(index=False))
