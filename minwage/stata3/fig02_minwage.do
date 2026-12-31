*==============================================================================
* fig02_minwage.do -- Figure 2: the population-weighted effective minimum wage and the calendar of state events, 2010-2025.
*
*   This file stands alone: it reads the raw data, builds everything it needs, and writes the output.
*   Before running:  set Stata's working directory to the minwage/ folder (File > Change Working Directory...)
*                    and, once, install the packages:  (no user-written packages needed)
*   Output: output/stata3/fig02_minwage.png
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
* Step 2. Teen population by state (sum of the person weights over 2010-2025; only the relative sizes matter).
*------------------------------------------------------------------------------
use "data/clean/teens_stata3.dta", clear
collapse (sum) teenpop = weight, by(state_fips)
tempfile pop
save `pop'

*------------------------------------------------------------------------------
* Step 3. The effective state minimum (the larger of the state and federal rates), averaged over states with teen
*   population weights, by year.
*------------------------------------------------------------------------------
import delimited "data/raw/minwage/state_mw_monthly.csv", clear varnames(1)
gen year = real(substr(ym, 1, 4))
keep if inrange(year, 2010, 2025)
merge m:1 state_fips using `pop', keep(match) nogen
collapse (mean) mw [pw = teenpop], by(year)
tempfile mwyear
save `mwyear'

*------------------------------------------------------------------------------
* Step 4. The state event calendar: state-driven rises of at least 5 percent after 36 quiet months (the state
*   design's event list; the federal rises of 2007-09 are excluded).  Counted by the year of the first step.
*------------------------------------------------------------------------------
import delimited "data/raw/minwage/mw_events.csv", clear varnames(1) bindquote(strict)
gen year = real(substr(event_ym, 1, 4))
keep if federal_induced == 0 & pct_window >= 0.05 & inrange(year, 2010, 2025)
collapse (count) events = event_id, by(year)
merge 1:1 year using `mwyear', nogen
replace events = 0 if missing(events)

*------------------------------------------------------------------------------
* Step 5. Plot: bars = events (right axis), line = the minimum wage (left axis).
*------------------------------------------------------------------------------
twoway (bar events year, yaxis(2) color(orange%40) barwidth(0.8)) ///
       (connected mw year, lcolor(navy) mcolor(navy) lwidth(medthick)), ///
    ytitle("Dollars") ytitle("Number of events", axis(2)) ylabel(0(1)8, axis(2)) xtitle("Year") xlabel(2010(2)2026) ///
    legend(order(2 "Population-weighted effective minimum (\$)" 1 "Events (state increases of 5%+ after 3 quiet years)") rows(2) size(small) position(11) ring(0)) ///
    title("Minimum wages and the event calendar, 2010-2025", size(medsmall))
graph export "output/stata3/fig02_minwage.png", replace width(2000)
