"""32_stacked_events.py -- stacked event study of state minimum wage increases and teen school enrollment
(docs/minwage_design.md).  Cengiz-Dube-Lindner-Zipperer (2019) event design with the Callaway-Sant'Anna
comparison: each event compares the treated unit with its clean controls, relative to the year before the event.

Data: data/clean/cps_monthly_1624.csv.gz (30_build_cps_monthly.py), data/raw/minwage/mw_events.csv
(31_build_mw_events.py) and, for the substate options, county_mw_monthly.csv, state_local_flags.csv and
local_events.csv (36_substate.py).  Time is the month; effects are reported by relative year k = floor(months/12),
k = -3..-1 pre and 0..3 post, base k = -1.

Usage: python 32_stacked_events.py --ages 16 19 --outcome enrolled [--events post2009|all|large|pre2010|local]
         [--controls clean|strict|federal|cleanlocal] [--treated all|nolocal|localonly] [--B 199]
Outputs: output/tables/mw_<tag>_{event,byevent,simple}.csv, output/figures/mw_<tag>_event.png
"""
import argparse, sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aelib import PALETTE, INK2, GRID, style_axes, to_markdown
PF = Path(__file__).resolve().parents[1]; CLEAN = PF / "data" / "clean"; MW = PF / "data" / "raw" / "minwage"; TAB = PF / "output" / "tables"; FIG = PF / "output" / "figures"
PRE, POST = 36, 48

ap = argparse.ArgumentParser()
ap.add_argument("--ages", nargs=2, type=int, default=[16, 19]); ap.add_argument("--outcome", default="enrolled")
ap.add_argument("--events", default="post2009", help="post2009 (events from 2010, no federal changes in any window) | all | large (window rise >= 20%) | pre2010 | local (county events, 36_substate.py) | unit, unit_local, unit_state, unit_both, unit_all (unit-level design, 38_unit_panel.py: counties with their own minimum are separate units from 2010, by event source)")
ap.add_argument("--controls", default="clean", help="clean (no state-driven rise in window) | strict (no rise of any kind) | federal (federal-floor states only) | cleanlocal (clean, and control teens in counties with a local minimum above the state rate, or of unknown county in a state-month with one, dropped)")
ap.add_argument("--treated", default="all", help="all | nolocal (identified counties without a local minimum) | localonly (identified counties with a local minimum above the state rate)")
ap.add_argument("--B", type=int, default=199); ap.add_argument("--equal", action="store_true", help="equal weight per event (default: treated teen population)")
ap.add_argument("--ses", default=None, help="exp_high | exp_low: most / least exposed third of teens within their age group by the exposed share (bite x hourly-paid rate of their demographic cell, 62_exposure.py); bite_high | bite_low: the same by the bite alone; pov_below | pov_above: family income below / at or above the official poverty threshold for the household's size (bracket midpoint vs the Census weighted-average threshold; aelib.poverty_ratio); pov200_below | pov200_above: the same at twice the threshold; rel_low | rel_high: family income below / at or above the within-year weighted median category among 16-19 year olds (missing excluded); rel_q1..rel_q4: within-year weighted quartiles; rel_t1..rel_t3: terciles")
ap.add_argument("--query", default=None); ap.add_argument("--tag", default=None); ap.add_argument("--min_post", type=int, default=12, help="events need this many post months in the data")
ap.add_argument("--placebo_reps", type=int, default=0, help="placebo check: this many draws in which every event is reassigned to one of its own clean control units (a unit in another state, untreated in the window), keeping the event dates, the window, the remaining controls and the weights; writes <tag>_placebo.csv with the post- and pre-period averages of each draw")
a = ap.parse_args()

d = pd.read_csv(CLEAN / "cps_monthly_1624.csv.gz", usecols=lambda c: c in {"year", "month", "ym", "state_fips", "county", "weight", "earnwt", "age", "female", "black", "hispanic", "white", "foreign_born", "faminc", "hhsize", "race5", "relate",
                                                                            "enrolled", "enr_hs", "enr_college", "enr_ft", "employed", "atwork", "inlf", "unemp", "hours", "hours_emp", "fulltime", "parttime", "metro", "hs_grad", "org", "hourwage", "paidhour", "earnweek", "hours_org"})
if a.ses and (a.ses.startswith("exp_") or a.ses.startswith("bite_")):
    sys.path.insert(0, str(PF / "python")); from aelib import exposure_groups
    g = exposure_groups(d)["exp_terc" if a.ses.startswith("exp_") else "bite_terc"]
    d = d[g == (3 if a.ses.endswith("high") else 1)]                 # most / least exposed third within the age group (62_exposure.py)
elif a.ses and a.ses.startswith("pov"):
    sys.path.insert(0, str(PF / "python")); from aelib import poverty_ratio
    cut = 2.0 if a.ses.startswith("pov200") else 1.0; ratio = poverty_ratio(d)
    d = d[ratio.notna() & ((ratio < cut) if a.ses.endswith("below") else (ratio >= cut))]
elif a.ses:
    t = d[d.age.between(16, 19) & (d.faminc < 900)]
    cut = {}
    for yr, g in t.groupby("year"):                       # weighted median family income category among teens, by survey year
        g = g.sort_values("faminc"); cw = g.weight.cumsum() / g.weight.sum(); cut[yr] = int(g.faminc.values[np.searchsorted(cw.values, 0.5)])
    if a.ses in ("rel_low", "rel_high"):
        med = d.year.map(cut); d = d[(d.faminc < 900) & ((d.faminc < med) if a.ses == "rel_low" else (d.faminc >= med))]
    else:                                                 # rel_q1..rel_q4 (quartiles) or rel_t1..rel_t3 (terciles): within-year weighted cuts of the income category among 16-19 year olds
        q = int(a.ses[-1]); G = 4 if a.ses[-2] == "q" else 3; P = [i / G for i in range(1, G)]; cuts = {}
        for yr, g in t.groupby("year"):                   # each bracket goes to the side that brings the cumulative share closest to the target (brackets are coarse)
            sw = g.groupby("faminc").weight.sum().sort_index(); cw = (sw.cumsum() / sw.sum()).values; cats = list(sw.index)
            cuts[yr] = [cats[j + 1] if (j := int(np.argmin(np.abs(cw - p)))) + 1 < len(cats) else 9999 for p in P]
        lo = d.year.map(lambda y: cuts[y][q - 2] if q >= 2 else 0); hi = d.year.map(lambda y: cuts[y][q - 1] if q <= G - 1 else 9999)
        d = d[(d.faminc < 900) & (d.faminc >= lo) & (d.faminc < hi)]
d = d[d.age.between(a.ages[0], a.ages[1])]
if a.query: d = d.query(a.query)
d["county"] = d.county.fillna(0).astype(int)
d["enr_emp"] = d.enrolled * d.employed; d["enr_only"] = d.enrolled * (1 - d.employed); d["emp_only"] = (1 - d.enrolled) * d.employed; d["neither"] = (1 - d.enrolled) * (1 - d.employed)
d["dropout"] = (1 - d.enrolled) * (1 - d.hs_grad)        # Smith (2021): not enrolled and no high school diploma or GED
d["emp_ft"] = d.employed * (d.hours >= 35).astype(int); d["emp_pt"] = d.employed - d.emp_ft   # full-time: usual hours >= 35; part-time: the rest of employment (incl. hours vary)
d["log_wage"] = np.log(d.hourwage.where((d.org == 1) & (d.paidhour == 1) & (d.hourwage > 0)))
d["log_earnweek"] = np.log(d.earnweek.where((d.org == 1) & (d.earnweek > 0)))
y = a.outcome
d = d[d[y].notna()]; w = d.earnwt if y in ("log_wage", "log_earnweek") else d.weight
d["_wy"] = w * d[y]; d["_w"] = w

# substate flags: teen in an identified county with a local minimum above the state rate; teen of unknown county in a state-month that has one
Cp = pd.read_csv(MW / "county_mw_monthly.csv"); Cp["ym"] = Cp.ym.str[:4].astype(int) * 12 + Cp.ym.str[5:7].astype(int) - 1
above = set(zip(Cp.county[Cp.local_above == 1], Cp.ym[Cp.local_above == 1]))
Fl = pd.read_csv(MW / "state_local_flags.csv"); Fl["ym"] = Fl.ym.str[:4].astype(int) * 12 + Fl.ym.str[5:7].astype(int) - 1
flagged = set(zip(Fl.state_fips, Fl.ym))
key_c = list(zip(d.county, d.ym)); key_s = list(zip(d.state_fips, d.ym))
d["local_cty"] = [k in above for k in key_c]; d["unknown_flagged"] = (d.county == 0) & np.array([k in flagged for k in key_s])

# events
if a.events.startswith("unit"):
    E = pd.read_csv(MW / "unit_events.csv")
    if a.events == "unit_pre2010": E = E[E.event_ym < "2010-01"]
    elif a.events != "unit_all": E = E[E.event_ym >= "2010-01"]
    if a.events in ("unit_local", "unit_state", "unit_both"): E = E[E.source == a.events.split("_")[1]]
    if a.events == "unit_large": E = E[E.pct_window >= 0.20]
    E = E[E.pct_window >= 0.05]
elif a.events == "local":
    E = pd.read_csv(MW / "local_events.csv"); E = E[E.pct_window >= 0.05]; E["unit"] = E.county
else:
    E = pd.read_csv(MW / "mw_events.csv"); E = E[E.federal_induced == 0]; E["unit"] = E.state_fips
    if a.events == "post2009": E = E[E.event_ym >= "2010-01"]
    elif a.events == "pre2010": E = E[E.event_ym < "2010-01"]
    elif a.events == "large": E = E[E.pct_window >= 0.20]
E["ym_idx"] = E.event_ym.str[:4].astype(int) * 12 + E.event_ym.str[5:7].astype(int) - 1
# geography key: treated counties (local events) keep their county code, everything else its state; in the unit
# design every county with its own minimum is a unit throughout, and the rest of the state is the state unit
if a.events.startswith("unit"):
    local_units = set(pd.read_csv(MW / "unit_mw_monthly.csv", usecols=["unit", "kind"]).query("kind == 'county'").unit.unique())
else:
    local_units = set(E.unit) if a.events == "local" else set()
d["geo"] = np.where(d.county.isin(local_units), d.county, d.state_fips)
d["_state"] = d.state_fips

# cells: treated side and control side may use different samples
dT = d.copy()
if a.treated == "nolocal": dT = dT[(dT.county > 0) & ~dT.local_cty]
elif a.treated == "localonly": dT = dT[(dT.county > 0) & dT.local_cty]
dC = d[~(d.local_cty | d.unknown_flagged)] if a.controls == "cleanlocal" else d
def cells(x):
    c = x.groupby(["geo", "ym"])[["_wy", "_w"]].sum(); return c["_wy"].unstack("geo").fillna(0.0), c["_w"].unstack("geo").fillna(0.0)
WY_T, W_T = cells(dT); WY_C, W_C = cells(dC)
ymin, ymax = d.ym.min(), d.ym.max()
geo_state = dict(zip(d.geo, d._state)); states = sorted(d.state_fips.unique())

E = E[(E.ym_idx - PRE >= ymin) & (E.ym_idx + a.min_post - 1 <= ymax)]
E["ctrl_list"] = E["controls_strict" if a.controls == "strict" else "controls"].fillna("").apply(lambda s: [int(x) for x in str(s).split() if int(x) in W_C.columns])
if a.controls == "federal":
    fed = {1, 13, 16, 18, 20, 22, 28, 40, 45, 47, 48, 49, 56, 21, 37, 38, 42, 55, 33, 19, 51}
    E["ctrl_list"] = E.ctrl_list.apply(lambda L: [s for s in L if s in fed])
E = E[E.ctrl_list.apply(len) >= 3]
E = E[E.unit.isin(W_T.columns)].reset_index(drop=True)
K = list(range(-3, 4))


def wmean(WY, W, r0, r1, cols, mm):
    blk = WY.loc[r0:r1]; blkw = W.loc[r0:r1]
    if len(blk) == 0: return np.nan
    wy = (blk[cols].values * mm).sum(); ww = (blkw[cols].values * mm).sum()
    return wy / ww if ww > 0 else np.nan


def event_effects(mult):
    """DiD by relative year for every event, given state multiplicities (bootstrap draw)."""
    out = np.full((len(K), len(E)), np.nan); ew = np.zeros(len(E))
    for j, e in E.iterrows():
        mt = mult.get(geo_state.get(e.unit, e.unit), 0)
        if mt == 0: continue
        ci = [s for s in e.ctrl_list if mult.get(s, 0) > 0]
        if len(ci) < 2: continue
        m = np.array([mult[s] for s in ci], dtype=float); base = e.ym_idx
        Tk, Ck = {}, {}
        for k in K:
            r0 = base + 12 * k; r1 = min(r0 + 11, ymax)
            if r0 < ymin or r0 > ymax: Tk[k] = Ck[k] = np.nan; continue
            Tk[k] = wmean(WY_T, W_T, r0, r1, [e.unit], 1.0); Ck[k] = wmean(WY_C, W_C, r0, r1, ci, m)
        for i, k in enumerate(K):
            out[i, j] = (Tk[k] - Tk[-1]) - (Ck[k] - Ck[-1])
        ew[j] = (1.0 if a.equal else W_T.loc[base - 12:base - 1, e.unit].sum()) * mt
    return out, ew


def aggregate(out, ew):
    res = []
    for i, k in enumerate(K):
        ok = ~np.isnan(out[i]); res.append(np.average(out[i][ok], weights=ew[ok]) if ew[ok].sum() > 0 else np.nan)
    res = np.array(res); post = np.nanmean(res[[K.index(k) for k in (0, 1, 2, 3)]]); pre = np.nanmean(res[[K.index(k) for k in (-3, -2)]])
    return res, post, pre


def rebase(out):
    """The same event effects measured from the mean of the three pre-event years (-3, -2, -1) instead of year -1 alone."""
    pre_rows = [K.index(k) for k in (-3, -2, -1)]
    return out - np.nanmean(out[pre_rows], axis=0)


full = {s: 1 for s in states}
out, ew = event_effects(full); est, post, pre = aggregate(out, ew); est_rb, post_rb, _ = aggregate(rebase(out), ew)
rng = np.random.default_rng(20260913); draws = []; draws_rb = []
for b in range(a.B):
    samp = rng.choice(states, size=len(states), replace=True); mult = {s: int((samp == s).sum()) for s in states}
    o, w_ = event_effects(mult); draws.append(aggregate(o, w_)); draws_rb.append(aggregate(rebase(o), w_))
se = np.nanstd(np.array([x[0] for x in draws]), axis=0); se_post = np.nanstd([x[1] for x in draws]); se_pre = np.nanstd([x[2] for x in draws])
if a.B:
    se_rb = np.nanstd(np.array([x[0] for x in draws_rb]), axis=0); se_post_rb = np.nanstd([x[1] for x in draws_rb])
else:
    se_rb = np.full(len(K), np.nan); se_post_rb = np.nan

tag = a.tag or f"mw_{a.ages[0]}{a.ages[1]}_{y}_{a.events}" + ("" if a.controls == "clean" else f"_{a.controls}") + ("" if a.treated == "all" else f"_{a.treated}") + ("_eq" if a.equal else "")
if a.placebo_reps:
    prng = np.random.default_rng(20260918); E0 = E.copy(); P = []
    for r in range(a.placebo_reps):
        fake = [int(prng.choice(L)) for L in E0.ctrl_list]                                        # one clean control per event stands in for the treated unit
        E = E0.copy(); E["unit"] = fake; E["ctrl_list"] = [[s for s in L if s != f] for L, f in zip(E0.ctrl_list, fake)]
        o, w_ = event_effects(full); _, pp, qq = aggregate(o, w_); P.append((r, pp, qq))
    E = E0; pd.DataFrame(P, columns=["rep", "post_avg", "pre_avg"]).to_csv(TAB / f"{tag}_placebo.csv", index=False)
Ev = pd.DataFrame({"k": K, "estimate": est, "se": se}); Ev.to_csv(TAB / f"{tag}_event.csv", index=False)
pd.DataFrame({"k": K, "estimate": est_rb, "se": se_rb}).to_csv(TAB / f"{tag}_event_rebased.csv", index=False)   # base: mean of years -3 to -1
pd.DataFrame({"post_avg": [post_rb], "se": [se_post_rb]}).to_csv(TAB / f"{tag}_simple_rebased.csv", index=False)
n_ev = int((~np.isnan(out[K.index(0)])).sum())
S = pd.DataFrame({"post_avg": [post], "se": [se_post], "pre_avg": [pre], "se_pre": [se_pre], "n_events": [n_ev], "n_obs": [len(dT)]}); S.to_csv(TAB / f"{tag}_simple.csv", index=False)
BE = E[["event_id", "unit", "event_ym", "mw_before", "mw_end", "pct_window", "n_steps"]].copy()
if "state" in E.columns: BE["state"] = E.state
if "source" in E.columns: BE["source"] = E.source
BE["post_avg"] = np.nanmean(out[[K.index(k) for k in (0, 1, 2, 3)]], axis=0); BE["pre_avg"] = np.nanmean(out[[K.index(k) for k in (-3, -2)]], axis=0); BE["weight"] = ew / ew.sum() if ew.sum() > 0 else np.nan
BE.to_csv(TAB / f"{tag}_byevent.csv", index=False)
print(f"{tag}: n_treated_side={len(dT):,} n_control_side={len(dC):,} events={n_ev} controls/event median={int(E.ctrl_list.apply(len).median()) if len(E) else 0}")
print(to_markdown(Ev, ".4f", index=False)); print(to_markdown(S, ".4f", index=False))
fig, ax = plt.subplots(figsize=(6.8, 3.9))
ax.errorbar(Ev.k, Ev.estimate, yerr=1.96 * Ev.se, fmt="o", color=PALETTE[0], elinewidth=2, markersize=6)
ax.axhline(0, color=INK2, linewidth=1); ax.axvline(-0.5, color=GRID, linewidth=1)
ax.set_xlabel("Years relative to the minimum wage increase (base: year -1)"); ax.set_ylabel(f"Effect on {y}")
ax.set_title(f"Stacked event study, ages {a.ages[0]}-{a.ages[1]}, {n_ev} events ({a.events}, {a.controls}, {a.treated})", fontsize=10, loc="left")
style_axes(ax); fig.tight_layout(); fig.savefig(FIG / f"{tag}_event.png", dpi=200)
