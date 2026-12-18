*==============================================================================
* fig01_trends.do -- Figure 1: employment, enrollment and school-work status of 16-19 year olds, 1995-2025.
*
*   This file stands alone: it reads the raw data, builds everything it needs, and writes the output.
*   Before running:  set Stata's working directory to the minwage/ folder (File > Change Working Directory...)
*                    and, once, install the packages:  (no user-written packages needed)
*   Output: output/stata3/fig01_trends.png
*==============================================================================
version 16
clear all
set more off
capture mkdir "output"
capture mkdir "output/stata3"
capture mkdir "data/clean"

*------------------------------------------------------------------------------
* Step 1. Annual weighted means from the raw extract.  This is the only output that uses years before 2010; it
*   shows the decline the paper is about.  Reading the extract takes several minutes.
*------------------------------------------------------------------------------
capture mkdir "data/raw/monthly"
capture confirm file "data/raw/monthly/cps_00091.csv"
if _rc != 0 {
    display as error "The CPS extract is missing.  It is too large for GitHub, so it is not in the repository."
    display as error "Download cps_00091.csv.gz from https://github.com/ericjosborne/res/releases/tag/data-cps-monthly,"
    display as error "unzip it, and save it as  minwage/data/raw/monthly/cps_00091.csv  (the folder was just created for you)."
    exit 601
}
import delimited "data/raw/monthly/cps_00091.csv", clear varnames(1) case(lower)
keep if inrange(age, 16, 19) & inrange(year, 1995, 2025)
drop if schlcoll == 0                                        // not asked the school question
gen enrolled = inrange(schlcoll, 1, 4)
gen employed = inlist(empstat, 10, 12)
gen enr_emp  = enrolled * employed
gen enr_only = enrolled * (1 - employed)
gen emp_only = (1 - enrolled) * employed
gen neither  = (1 - enrolled) * (1 - employed)
gen band     = cond(age <= 17, 1, 2)                         // 1 = ages 16-17, 2 = ages 18-19
tempfile teens
save `teens'

*------------------------------------------------------------------------------
* Step 2. Left panel: employment and enrollment by age group.
*------------------------------------------------------------------------------
collapse (mean) employed enrolled [pw = wtfinl], by(year band)
reshape wide employed enrolled, i(year) j(band)             // one column per age group
twoway (connected employed1 year, lcolor(navy)   mcolor(navy)   msize(small)) ///
       (connected employed2 year, lcolor(maroon) mcolor(maroon) msize(small)) ///
       (connected enrolled1 year, lcolor(navy)   mcolor(navy)   msize(small) lpattern(dash) msymbol(square)) ///
       (connected enrolled2 year, lcolor(maroon) mcolor(maroon) msize(small) lpattern(dash) msymbol(square)), ///
    xline(2009.5 2025.5, lcolor(gs12)) ylabel(0(0.2)1) xlabel(1996(4)2024) ///
    legend(order(1 "Employed, 16-17" 2 "Employed, 18-19" 3 "Enrolled, 16-17" 4 "Enrolled, 18-19") rows(2) size(small)) ///
    ytitle("Share") xtitle("Year") title("Employment and school enrollment, ages 16-19", size(medsmall)) name(g1, replace)

*------------------------------------------------------------------------------
* Step 3. Right panel: the four school-work states, all 16-19 year olds.
*------------------------------------------------------------------------------
use `teens', clear
collapse (mean) enr_emp enr_only emp_only neither [pw = wtfinl], by(year)
twoway (connected enr_emp year,  msize(small)) (connected enr_only year, msize(small)) ///
       (connected emp_only year, msize(small)) (connected neither year,  msize(small)), ///
    xline(2009.5 2025.5, lcolor(gs12)) xlabel(1996(4)2024) ///
    legend(order(1 "Enrolled and employed" 2 "Enrolled only" 3 "Employed only" 4 "Neither") rows(2) size(small)) ///
    ytitle("Share") xtitle("Year") title("School-work status, ages 16-19", size(medsmall)) name(g2, replace)

graph combine g1 g2, cols(2) xsize(10) ysize(4) note("The vertical lines mark the 2010-2025 analysis window; the earlier years enter no estimate.", size(vsmall))
graph export "output/stata3/fig01_trends.png", replace width(2400)
