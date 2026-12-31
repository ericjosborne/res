*==============================================================================
* figL_placebo_events.do -- Appendix figure: placebo events.  Each event is reassigned to one of its own clean control units; the distribution of the resulting post-event averages is compared with the actual estimate.
*
*   This file stands alone: it reads the raw data, builds everything it needs, and writes the output.
*   Before running:  set Stata's working directory to the minwage/ folder (File > Change Working Directory...)
*                    and, once, install the packages:  ssc install reghdfe ftools grc1leg
*   Output: output/stata3/figL_placebo_events.png and .csv
*==============================================================================
version 16
clear all
set more off
capture mkdir "output"
capture mkdir "output/stata3"
capture mkdir "data/clean"

*------------------------------------------------------------------------------
* Step 1. The teen file: CPS basic monthly, ages 16-19, January 2010 - December 2025, one row per person-month.
*   Reading the 1.4 GB extract takes several minutes, so the result is saved as data/clean/teens_stata3.dta and
*   reused when it already exists.  Delete that file to rebuild it from the raw extract.
*------------------------------------------------------------------------------
capture confirm file "data/clean/teens_stata3.dta"
if _rc != 0 {
    capture mkdir "data/raw/monthly"
    capture confirm file "data/raw/monthly/cps_00091.csv"
    if _rc != 0 {
        display as error "The CPS extract is missing.  It is too large for GitHub, so it is not in the repository."
        display as error "Download cps_00091.csv.gz from https://github.com/ericjosborne/res/releases/tag/data-cps-monthly,"
        display as error "unzip it, and save it as  minwage/data/raw/monthly/cps_00091.csv  (the folder was just created for you)."
        exit 601
    }
    import delimited "data/raw/monthly/cps_00091.csv", clear varnames(1) case(lower)
    keep if inrange(year, 2010, 2025)
    bysort year month serial: gen hhsize = _N                // persons in the household this month, for the poverty threshold
    keep if inrange(age, 16, 19)
    drop if schlcoll == 0                                    // not asked the school question
    gen ym = year * 12 + month - 1                           // month counter (January 2010 = 24120), to count months between dates

    * school and work
    gen enrolled = inrange(schlcoll, 1, 4)                   // attended school or college last week
    gen employed = inlist(empstat, 10, 12)                   // at work, or has a job but was absent
    gen inlf     = labforce == 2                             // employed or unemployed
    gen enr_emp  = enrolled * employed                       // the four school-work states
    gen enr_only = enrolled * (1 - employed)
    gen emp_only = (1 - enrolled) * employed
    gen neither  = (1 - enrolled) * (1 - employed)
    gen hours    = cond(employed == 0, 0, cond(uhrsworkt < 997, uhrsworkt, .))   // usual weekly hours, 0 if not working; missing if hours vary
    gen hours_emp = hours if employed == 1                   // usual weekly hours among the employed
    gen fulltime = employed * inlist(wkstat, 11, 12, 13, 21)          // employed and usually works 35+ hours (WKSTAT)
    gen parttime = employed * inlist(wkstat, 14, 15, 22, 41, 42)      // employed and usually works under 35 hours
    gen urban    = inlist(metro, 2, 3, 4) if inrange(metro, 1, 4)     // 1 = metropolitan area (central city, suburb or status unknown), 0 = outside a metropolitan area; missing if not identifiable

    * demographics
    gen female   = sex == 2
    gen black    = race == 200
    gen hispanic = inrange(hispan, 1, 899)
    gen white    = race == 100 & hispanic == 0               // non-Hispanic white
    * race and ethnicity in five groups.  Hispanic of any race is Hispanic.  Among the rest: Asian and Pacific Islander
    * codes, alone, with white, or with each other, count as Asian; white with one minority race goes to that minority;
    * two or more minority races, three or more races, or an unspecified combination go to other.  IPUMS RACE codes:
    * 100 white, 200 Black, 300 American Indian, 651 Asian, 652 Pacific Islander, 700 other race, 801-819 named
    * combinations (801 white-Black, 803 white-Asian, 804 white-Pacific Islander, 809 Asian-Pacific Islander,
    * 813 white-Asian-Pacific Islander), 820 and 830 unspecified multiracial.
    gen race5 = 3 if hispanic == 1                                          // 3 Hispanic, any race
    replace race5 = 1 if missing(race5) & race == 100                       // 1 non-Hispanic white
    replace race5 = 2 if missing(race5) & inlist(race, 200, 801)            // 2 Black, including white-Black
    replace race5 = 4 if missing(race5) & inlist(race, 651, 652, 803, 804, 809, 813)   // 4 Asian or Pacific Islander
    replace race5 = 5 if missing(race5)                                     // 5 other
    label define race5 1 "White" 2 "Black" 3 "Hispanic" 4 "Asian/PI" 5 "Other"
    label values race5 race5
    gen finc     = cond(faminc < 900, faminc, 999)           // family income bracket code; 999 = not reported
    gen lowinc   = faminc <= 740                             // family income below $50,000
    gen highinc  = inrange(faminc, 820, 899)                 // family income $50,000 or more

    * poverty status: the midpoint of the family income bracket against the official poverty threshold for a
    * household of this size in this year (Census weighted-average thresholds, data/raw/poverty_thresholds.csv)
    preserve
        import delimited "data/raw/poverty_thresholds.csv", clear varnames(1)
        keep year hhsize threshold
        rename hhsize hhsize9                                // 9 = nine or more persons
        tempfile thresholds
        save `thresholds'
    restore
    gen hhsize9 = min(hhsize, 9)
    merge m:1 year hhsize9 using `thresholds', keep(master match) nogen
    recode faminc (100 = 2500) (210 = 6250) (300 = 8750) (430 = 11250) (470 = 13750) (500 = 17500) (600 = 22500) ///
                  (710 = 27500) (720 = 32500) (730 = 37500) (740 = 45000) (820 = 55000) (830 = 67500) (841 = 87500) ///
                  (842 = 125000) (843 = 175000) (else = .), gen(inc_mid)            // bracket midpoints; top bracket \$150,000+
    gen povratio = inc_mid / threshold                       // family income as a multiple of the poverty line; missing if not reported
    gen poor     = povratio < 1 if !missing(povratio)        // 1 = below the poverty line, 0 = at or above
    drop hhsize9 threshold inc_mid

    * wages: outgoing rotation groups only (a quarter of the sample), with the earnings weight
    gen org = eligorg == 1
    capture confirm variable hourwage2                       // newer IPUMS extracts split the wage variables in two
    if _rc == 0 {
        replace hourwage = hourwage2 if hourwage >= 999 & hourwage2 < 999
        replace earnweek = earnweek2 if earnweek >= 9999 & earnweek2 < 999999
    }
    gen hourwage_c   = cond(hourwage < 999, hourwage, .)     // hourly wage; 999.99 means not applicable
    gen earnweek_c   = cond(earnweek < 9999, earnweek, .)    // usual weekly earnings; 9999.99 means not applicable
    gen log_wage     = ln(hourwage_c) if org == 1 & paidhour == 2 & hourwage_c > 0   // hourly-paid workers
    gen log_earnweek = ln(earnweek_c) if org == 1 & earnweek_c > 0                   // all workers

    * geography: a county with its own minimum wage is its own unit; everyone else belongs to the rest of their state
    preserve
        import delimited "data/raw/minwage/unit_mw_monthly.csv", clear varnames(1)
        keep if kind == "county"
        keep unit
        duplicates drop
        levelsof unit, local(county_units)                   // the 56 county codes
    restore
    gen long geo = statefip                                  // default: the state remainder, coded by state FIPS
    foreach c of local county_units {
        replace geo = `c' if county == `c'                   // the county, coded by its 5-digit FIPS
    }
    rename statefip state_fips
    rename wtfinl weight
    gen band = cond(age <= 17, 1, 2)                         // 1 = ages 16-17, 2 = ages 18-19

    * exposure to the minimum wage.  For each demographic cell (age group x sex x race5 x poverty x metro): the bite,
    * the share of its hourly-paid workers earning within 10 percent of their unit's effective minimum that month, and
    * the exposed share, the bite times the cell's hourly-paid employment rate (measured among teens in their outgoing
    * rotation months, mish 4 and 8, where the earnings questions are asked).  Teens are then split into weighted
    * terciles of each measure within their age group: 1 = least exposed third, 3 = most exposed third.
    preserve
        import delimited "data/raw/minwage/unit_mw_monthly.csv", clear varnames(1)
        gen ym_n = real(substr(ym, 1, 4)) * 12 + real(substr(ym, 6, 2)) - 1
        drop ym
        rename (unit ym_n) (geo ym)
        keep geo ym mw
        tempfile unitmw
        save `unitmw'
    restore
    merge m:1 geo ym using `unitmw', keep(master match) nogen
    gen rot    = inlist(mish, 4, 8)                          // outgoing rotation months
    gen hourly = org == 1 & paidhour == 2 & hourwage_c > 0 & !missing(hourwage_c)   // hourly-paid worker with a wage
    gen near   = hourly * (hourwage_c <= 1.1 * mw)           // ... earning within 10 percent of the minimum
    gen metro3 = cond(missing(urban), -1, urban)
    gen double w_near = near * earnwt
    gen double w_hour = hourly * earnwt
    gen double w_rot  = rot * weight
    gen double w_rh   = rot * hourly * weight
    foreach v in w_near w_hour w_rot w_rh hourly {
        bysort band female race5 poor metro3: egen double s_`v' = total(`v')
    }
    gen bite        = s_w_near / s_w_hour if s_hourly >= 30     // cells with fewer than 30 hourly workers left unassigned
    gen hourly_rate = s_w_rh / s_w_rot
    gen exposure    = bite * hourly_rate
    foreach m in bite exposure {
        gen `m'_terc = .
        foreach b in 1 2 {
            _pctile `m' [pw = weight] if band == `b' & !missing(`m'), p(33.33 66.67)
            replace `m'_terc = cond(`m' < r(r1), 1, cond(`m' < r(r2), 2, 3)) if band == `b' & !missing(`m')
        }
    }
    drop rot hourly near metro3 w_near w_hour w_rot w_rh s_w_near s_w_hour s_w_rot s_w_rh s_hourly mw

    keep year month ym state_fips geo age band weight earnwt female black hispanic white race5 finc lowinc highinc hhsize povratio poor metro urban bite exposure bite_terc exposure_terc ///
         enrolled employed inlf hours hours_emp fulltime parttime enr_emp enr_only emp_only neither org hourwage_c log_wage log_earnweek
    compress
    save "data/clean/teens_stata3.dta", replace
}

*------------------------------------------------------------------------------
* Step 2. The events.  unit_events.csv (one row per event) lists every rise of at least 5 percent in a unit's minimum
*   wage after 36 months without one, with later steps inside 48 months folded into the same event, and the event's
*   clean controls: units in other states with no qualifying rise during the window.  Keep events from January 2013
*   (36 months of pre-period inside the data) to January 2025 (12 months of post-period); events whose unit has no
*   CPS teens drop out when the data are stacked.  That leaves the 70 events of the paper.
*------------------------------------------------------------------------------
import delimited "data/raw/minwage/unit_events.csv", clear varnames(1) bindquote(strict)
keep if pct_window >= 0.05 & event_ym >= "2013-01" & event_ym <= "2025-01"
gen ym = real(substr(event_ym, 1, 4)) * 12 + real(substr(event_ym, 6, 2)) - 1    // the same month counter as the teen file
keep event_id unit state_fips source event_ym ym pct_window controls controls_strict
sort ym unit
tempfile events
save `events'

*------------------------------------------------------------------------------
* Step 3. Cells: average the outcomes within groups of teens.
*   Averaging within unit x month x single year of age and weighting each cell by its number of teens (the sum of the
*   person weights) gives the same estimates as running on the person-month rows, and the files are far smaller.
*   Wage outcomes use the earnings weight and only the outgoing rotation groups.  Hours among the employed (hours_emp) are
*   averaged over employed teens, so that cell is weighted by nemp, the employed teens in the cell.
*------------------------------------------------------------------------------
use "data/clean/teens_stata3.dta", clear
capture confirm variable poor
if _rc != 0 {
    display as error "data/clean/teens_stata3.dta was built by an earlier version of these files and has no poverty variables."
    display as error "Delete it and run this file again; it is rebuilt from the extract."
    exit 111
}
preserve
    keep if org == 1
    collapse (mean) log_wage log_earnweek (rawsum) nw = earnwt [pw = earnwt], by(geo ym age)
    tempfile wagecells
    save `wagecells'
restore
gen wemp = weight * (employed == 1 & !missing(hours_emp))      // weight of the employed teens with reported hours (for hours_emp)
collapse (mean) enrolled employed enr_emp enr_only emp_only neither hours hours_emp fulltime parttime (rawsum) n = weight nemp = wemp (first) state_fips [pw = weight], by(geo ym age)
merge 1:1 geo ym age using `wagecells', nogen
gen band = cond(age <= 17, 1, 2)                             // 1 = ages 16-17, 2 = ages 18-19
tempfile cells
save `cells'

*------------------------------------------------------------------------------
* Step 4. Stack: for each event keep its treated unit and its clean controls for the 84 months from 36 before to
*   47 after the event month, tag the rows with the event number, and append the blocks.  A control unit can serve
*   several events, so it appears once in each of their blocks.
*   This step takes a while, so the result is saved as data/clean/stacked_stata3.dta and reused when it exists.
*------------------------------------------------------------------------------
capture confirm file "data/clean/stacked_stata3.dta"
if _rc != 0 {
    use `events', clear
    local n_events = _N
    forvalues i = 1/`n_events' {
        use in `i' using `events', clear                          // the i-th event
        local ev   = event_id[1]
        local unit = unit[1]
        local t0   = ym[1]                                       // its event month
        local ctrl = controls[1]                                 // its clean control units, a list of unit codes
        use `cells', clear
        gen keep = geo == `unit'
        foreach c of local ctrl {
            replace keep = 1 if geo == `c'
        }
        keep if keep == 1 & inrange(ym - `t0', -36, 47)
        drop keep
        gen event_id = `ev'
        gen ev_month = `t0'
        gen treated  = geo == `unit'
        gen relyear  = floor((ym - `t0') / 12)                   // -3 .. 3: year -1 is the twelve months before the increase
        tempfile block`i'
        save `block`i''
    }
    use `block1', clear
    forvalues i = 2/`n_events' {
        append using `block`i''
    }
    bysort event_id: egen has_treated = max(treated)
    drop if has_treated == 0                                     // events whose unit has no CPS teens (county not identified)
    drop has_treated
    gen post = treated * (relyear >= 0)                          // the regressor of the stacked DiD
    gen d_m3 = treated * (relyear == -3)                         // event-time dummies for the event studies; year -1 is the base
    gen d_m2 = treated * (relyear == -2)
    gen d_0  = treated * (relyear == 0)
    gen d_1  = treated * (relyear == 1)
    gen d_2  = treated * (relyear == 2)
    gen d_3  = treated * (relyear == 3)
    egen event_unit  = group(event_id geo)                       // event x unit fixed effect
    egen event_month = group(event_id ym)                        // event x month fixed effect
    compress
    save "data/clean/stacked_stata3.dta", replace
}
use "data/clean/stacked_stata3.dta", clear

*------------------------------------------------------------------------------
* Step 5. The paper's estimator, written out (equation 6).  For each event: the weighted mean of the outcome among
*   treated teens and among control teens in each relative year; the event effect in year k is the treated change
*   since year -1 minus the control change; events are averaged with weights equal to the treated unit's teen
*   population in year -1; the post-event average is the mean over years 0-3 (pre: years -3 and -2).
*   It is used here instead of the regression because it runs in about a second, and the placebo needs thousands of runs.
*   Usage:  did_means <outcome> <band>   leaves r(post) and r(pre).
*------------------------------------------------------------------------------
capture program drop did_means
program define did_means, rclass
    args y b
    preserve
    keep if band == `b'
    collapse (mean) ybar = `y' (rawsum) pop = n [pw = n], by(event_id treated relyear)
    reshape wide ybar pop, i(event_id relyear) j(treated)        // ybar1 = treated mean, ybar0 = control mean
    gen base1 = ybar1 if relyear == -1
    gen base0 = ybar0 if relyear == -1
    gen w     = pop1  if relyear == -1                           // event weight: treated teen population in the base year
    bysort event_id: egen base1_e = max(base1)
    bysort event_id: egen base0_e = max(base0)
    bysort event_id: egen w_e     = max(w)
    gen tau = (ybar1 - base1_e) - (ybar0 - base0_e)              // the event x relative-year effect
    collapse (mean) tau [pw = w_e], by(relyear)                  // the aggregate effect by relative year
    summarize tau if inrange(relyear, 0, 3), meanonly
    return scalar post = r(mean)
    summarize tau if inlist(relyear, -3, -2), meanonly
    return scalar pre = r(mean)
    restore
end

*------------------------------------------------------------------------------
* Step 6. The actual estimates (rep = 0).
*------------------------------------------------------------------------------
tempfile results
postfile R str12 outcome int band int rep double post double pre using `results', replace
foreach y in enrolled employed neither {
    foreach b in 1 2 {
        did_means `y' `b'
        post R ("`y'") (`b') (0) (r(post)) (r(pre))
    }
}

*------------------------------------------------------------------------------
* Step 7. Placebo draws.  In each draw the real treated unit leaves every block and one of the block's control
*   units, picked at random, is treated as if it had raised its minimum on the real event date; the window, the
*   other controls and the weights are as in the main estimate.  500 draws take about an hour; 200 give the same picture.
*------------------------------------------------------------------------------
local reps = 500
set seed 20260918
forvalues r = 1/`reps' {
    preserve
    drop if treated == 1
    gen u = runiform()
    bysort event_id geo (u): replace u = u[1]                    // one random number per unit within each block
    bysort event_id: egen umin = min(u)
    replace treated = u == umin                                  // the unit with the smallest draw is the placebo treated unit
    foreach y in enrolled employed neither {
        foreach b in 1 2 {
            did_means `y' `b'
            post R ("`y'") (`b') (`r') (r(post)) (r(pre))
        }
    }
    restore
    if mod(`r', 50) == 0 display "placebo draw `r' of `reps'"
}
postclose R

*------------------------------------------------------------------------------
* Step 8. Figure and summary: one histogram per outcome and age group, the actual estimate as a vertical line, and
*   the permutation p-value = share of placebo estimates at least as large in absolute value as the actual one.
*------------------------------------------------------------------------------
use `results', clear
gen a_post = post if rep == 0
gen a_pre  = pre  if rep == 0
bysort outcome band: egen actual_post = max(a_post)
bysort outcome band: egen actual_pre  = max(a_pre)
drop a_post a_pre
drop if rep == 0
gen beat_post = abs(post) >= abs(actual_post)
gen beat_pre  = abs(pre)  >= abs(actual_pre)
bysort outcome band: egen p_post = mean(beat_post)
bysort outcome band: egen p_pre  = mean(beat_pre)
bysort outcome band: egen sd_post = sd(post)
local i = 0
foreach y in enrolled employed neither {
    foreach b in 1 2 {
        local ++i
        summarize actual_post if outcome == "`y'" & band == `b', meanonly
        local act = r(mean)
        summarize p_post if outcome == "`y'" & band == `b', meanonly
        local p : display %4.2f r(mean)
        local ptitle = proper("`y'") + ", ages " + cond(`b' == 1, "16-17", "18-19") + ": p = `p'"
        histogram post if outcome == "`y'" & band == `b', bin(30) color(navy%70) ///
            xline(`act', lcolor(maroon) lwidth(medthick)) xline(0, lcolor(black)) ///
            xtitle("Post-event average under placebo assignment") ytitle("Density") title("`ptitle'", size(medsmall)) name(p`i', replace)
    }
}
graph combine p1 p3 p5 p2 p4 p6, cols(3) title("Placebo events: the post-event average when each event is assigned to one of its clean controls", size(small)) ///
    note("Vertical line: the actual estimate.  p: share of placebo draws at least as large in absolute value.", size(vsmall))
graph export "output/stata3/figL_placebo_events.png", replace width(2400)
collapse (first) actual_post actual_pre sd_post p_post p_pre, by(outcome band)
list, noobs
export delimited using "output/stata3/figL_placebo_events.csv", replace
