"""Who is most exposed to the minimum wage.  Exposure of a demographic cell = the share of its hourly-paid teen
workers (outgoing rotation groups) earning no more than 110 percent of the effective minimum in their unit and month
(the "bite"), and the share of all its teens who are such workers (bite x the hourly-paid employment rate, measured
among teens in their outgoing rotation months, MISH 4 and 8).  Cells are age group x sex x race/ethnicity (5) x poverty
status x metropolitan status.  Teens are split into weighted terciles of their cell's exposure WITHIN each age group
(exposure is otherwise dominated by age); the top tercile is the "most exposed" group used by 63_run_exposure.py.  Writes data/clean/exposure_cells.csv and
output/tables/exposure_by_group.md."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
PF = Path(__file__).resolve().parents[1]; CLEAN = PF / "data" / "clean"; MW = PF / "data" / "raw" / "minwage"; TAB = PF / "output" / "tables"
sys.path.insert(0, str(PF / "python")); from aelib import poverty_ratio
NEAR = 1.10
d = pd.read_csv(CLEAN / "cps_monthly_1624.csv.gz", usecols=["year", "ym", "state_fips", "county", "age", "female", "race5", "hhsize", "faminc", "metro", "enrolled", "employed", "org", "mish", "earnwt", "weight", "hourwage", "paidhour"])
d = d[d.age <= 19].copy(); d["county"] = d.county.fillna(0).astype(int)
U = pd.read_csv(MW / "unit_mw_monthly.csv", usecols=["unit", "kind", "ym", "mw"]); U["ymi"] = U.ym.str[:4].astype(int) * 12 + U.ym.str[5:7].astype(int) - 1
county_units = set(U.unit[U.kind == "county"]); d["geo"] = np.where(d.county.isin(county_units), d.county, d.state_fips)
d = d.merge(U[["unit", "ymi", "mw"]].rename(columns={"unit": "geo", "ymi": "ym"}), on=["geo", "ym"], how="left")
d["band"] = np.where(d.age <= 17, "16-17", "18-19"); d["poor"] = (poverty_ratio(d) < 1).astype(int); d["urban"] = np.where(d.metro.isin([2, 3, 4]), 1, np.where(d.metro == 1, 0, -1))
hw = (d.org == 1) & (d.paidhour == 1) & (d.hourwage > 0) & d.mw.notna()
d["rot"] = d.mish.isin([4, 8]).astype(int); d["hourly"] = hw.astype(int); d["near"] = (hw & (d.hourwage <= NEAR * d.mw)).astype(int); d["atbelow"] = (hw & (d.hourwage <= d.mw + 0.005)).astype(int)
print("hourly-paid teen workers with a wage:", int(hw.sum()), " share at or below the minimum:", round(np.average(d.atbelow[hw], weights=d.earnwt[hw]), 3), " within 10%:", round(np.average(d.near[hw], weights=d.earnwt[hw]), 3))

def bite(g):
    w = g.earnwt[g.hourly == 1]; h = g.hourly == 1
    return pd.Series({"teens_share": g.weight.sum(), "employed": np.average(g.employed, weights=g.weight), "hourly_rate": np.average(g.hourly[g.rot == 1], weights=g.weight[g.rot == 1]),
                      "bite_at_min": np.average(g.atbelow[h], weights=w) if h.sum() else np.nan, "bite_110": np.average(g.near[h], weights=w) if h.sum() else np.nan,
                      "wage_median": float(np.median(g.hourwage[h])) if h.sum() else np.nan, "n_hourly": int(h.sum())})
rows = []
for name, key in [("Age", "band"), ("Sex", "female"), ("Race/ethnicity", "race5"), ("Poverty", "poor"), ("Metro", "urban"), ("Enrolled", "enrolled")]:
    B = d.groupby(key).apply(bite); B["teens_share"] /= d.weight.sum(); B["exposed_share"] = B.bite_110 * B.hourly_rate
    labels = {"female": {0: "Boys", 1: "Girls"}, "race5": {1: "White", 2: "Black", 3: "Hispanic", 4: "Asian/PI", 5: "Other"}, "poor": {0: "At or above poverty", 1: "Below poverty"}, "urban": {-1: "Not identified", 0: "Non-metropolitan", 1: "Metropolitan"}, "enrolled": {0: "Not enrolled", 1: "Enrolled"}}
    for k, r in B.iterrows(): rows.append(dict(dimension=name, group=labels.get(key, {}).get(k, k), **r.to_dict()))
G = pd.DataFrame(rows)
# cell exposure and terciles
CELL = ["band", "female", "race5", "poor", "urban"]
c = d[d.rot == 1].groupby(CELL).apply(lambda g: pd.Series({"bite_110": np.average(g.near[g.hourly == 1], weights=g.earnwt[g.hourly == 1]) if (g.hourly == 1).sum() >= 30 else np.nan,
                                                           "hourly_rate": np.average(g.hourly, weights=g.weight), "n_hourly": int((g.hourly == 1).sum())})).reset_index()
c["exposure"] = c.bite_110 * c.hourly_rate
pop = d.groupby(CELL).weight.sum().rename("pop").reset_index(); c = c.merge(pop, on=CELL)
cuts = {}
for meas, col in (("exposure", "tercile"), ("bite_110", "tercile_bite")):   # weighted terciles of each measure within each age group
    c[col] = 0
    for b in ("16-17", "18-19"):
        m = (c.band == b) & c[meas].notna(); cs = c[m].sort_values(meas); cum = cs["pop"].cumsum() / cs["pop"].sum()
        t1, t2 = cs[meas][cum >= 1 / 3].iloc[0], cs[meas][cum >= 2 / 3].iloc[0]; cuts[(meas, b)] = (t1, t2)
        c.loc[m, col] = np.where(c[meas][m] < t1, 1, np.where(c[meas][m] < t2, 2, 3))
c.to_csv(CLEAN / "exposure_cells.csv", index=False)
d = d.merge(c[CELL + ["exposure", "bite_110", "tercile", "tercile_bite"]], on=CELL, how="left")
comp = []
for col in ("tercile", "tercile_bite"):
  for t in (1, 2, 3):
    x = d[d[col] == t]; w = x.weight
    comp.append(dict(measure="exposed share" if col == "tercile" else "bite", tercile=t, teens_share=w.sum() / d.weight.sum(), exposure=np.average(x.exposure, weights=w), ages_18_19=np.average(x.band == "18-19", weights=w), girls=np.average(x.female, weights=w),
                     white=np.average(x.race5 == 1, weights=w), black=np.average(x.race5 == 2, weights=w), hispanic=np.average(x.race5 == 3, weights=w), asian=np.average(x.race5 == 4, weights=w),
                     poor=np.average(x.poor, weights=w), metro=np.average(x.urban == 1, weights=w), enrolled=np.average(x.enrolled, weights=w), employed=np.average(x.employed, weights=w)))
C = pd.DataFrame(comp)
fmt = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)
md = ["Exposure to the minimum wage among 16-19 year olds, 2010-2025.  Bite = share of hourly-paid workers (ORG, earnings-weighted) earning at or below the effective minimum of their unit and month, or within 10 percent of it.  Exposed share = bite (10%) x share of teens who are hourly-paid workers.\n",
      "| Dimension | Group | Share of teens | Employed | Hourly-paid rate | Bite: at/below min | Bite: within 10% | Exposed share of teens | Median wage | n hourly |", "|---|---|---|---|---|---|---|---|---|---|"]
for r in G.itertuples(): md.append(f"| {r.dimension} | {r.group} | {r.teens_share:.3f} | {r.employed:.3f} | {r.hourly_rate:.3f} | {r.bite_at_min:.3f} | {r.bite_110:.3f} | {r.exposed_share:.3f} | {r.wage_median:.2f} | {r.n_hourly} |")
md += ["", "Terciles within age group (cells: age group x sex x race/ethnicity x poverty x metro).  Two measures: the exposed share (bite within 10% x hourly-paid rate among teens in their outgoing rotation months) and the bite alone.  Cells with under 30 hourly workers unassigned.  Cutoffs: "
       + "; ".join(f"{m} {b}: {v[0]:.3f}, {v[1]:.3f}" for (m, b), v in cuts.items()) + "\n",
       "| Measure | Tercile | Share of teens | Mean exposed share | Ages 18-19 | Girls | White | Black | Hispanic | Asian/PI | Below poverty | Metro | Enrolled | Employed |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in C.itertuples(): md.append(f"| {r.measure} | {r.tercile} | {r.teens_share:.3f} | {r.exposure:.3f} | {r.ages_18_19:.2f} | {r.girls:.2f} | {r.white:.2f} | {r.black:.2f} | {r.hispanic:.2f} | {r.asian:.2f} | {r.poor:.2f} | {r.metro:.2f} | {r.enrolled:.2f} | {r.employed:.2f} |")
RL = {1: "white", 2: "Black", 3: "Hispanic", 4: "Asian/PI", 5: "other"}
for b in ("16-17", "18-19"):
    tb = c[(c.tercile_bite == 3) & (c.band == b)].sort_values("pop", ascending=False).head(6)
    md += ["", f"Ages {b}, largest cells in the top BITE tercile (bite, share of teens):"] + [f"- {'girls' if r.female else 'boys'}, {RL[r.race5]}, {'poor' if r.poor else 'non-poor'}, {'metro' if r.urban == 1 else 'non-metro' if r.urban == 0 else 'metro n/a'}: {r.bite_110:.3f}, {r['pop'] / d.weight.sum():.3f}" for _, r in tb.iterrows()]
    top = c[(c.tercile == 3) & (c.band == b)].sort_values("pop", ascending=False).head(8); bot = c[(c.tercile == 1) & (c.band == b)].sort_values("pop", ascending=False).head(5)
    md += ["", f"Ages {b}, largest cells in the top tercile (exposure, share of teens):"] + [f"- {'girls' if r.female else 'boys'}, {RL[r.race5]}, {'poor' if r.poor else 'non-poor'}, {'metro' if r.urban == 1 else 'non-metro' if r.urban == 0 else 'metro n/a'}: {r.exposure:.3f}, {r['pop'] / d.weight.sum():.3f}" for _, r in top.iterrows()]
    md += ["", f"Ages {b}, largest cells in the bottom tercile:"] + [f"- {'girls' if r.female else 'boys'}, {RL[r.race5]}, {'poor' if r.poor else 'non-poor'}, {'metro' if r.urban == 1 else 'non-metro' if r.urban == 0 else 'metro n/a'}: {r.exposure:.3f}, {r['pop'] / d.weight.sum():.3f}" for _, r in bot.iterrows()]
(TAB / "exposure_by_group.md").write_text("\n".join(md) + "\n"); print("\n".join(md))
