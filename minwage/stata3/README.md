# stata3: one self-contained do-file per table and figure of the main text

Each file here reproduces one table or figure of the paper (draft 3, main text) on its own. No file calls
another do-file, sets globals elsewhere, or needs a data set built by another file: every file reads the raw
CPS extract and the minimum wage CSVs, builds the cells and the stacked event file it needs, runs the estimates,
and writes its output. The data-building steps are therefore repeated word for word in each file; a reader can
follow any one file from top to bottom.

## Before running

1. Get the CPS extract. It is 1.4 GB, too large for GitHub, so it is not in the repository and the folder it
   belongs in is git-ignored. Download `cps_00091.csv.gz` from the release
   https://github.com/ericjosborne/res/releases/tag/data-cps-monthly, unzip it, create the folder
   `minwage/data/raw/monthly/` and save the file there as `cps_00091.csv`. (Each do-file creates the folder and
   stops with this instruction if the file is missing.) The minimum wage CSVs in `data/raw/minwage/` are in the repository.
2. Set Stata's working directory to `minwage/` (File > Change Working Directory...). All paths are relative to it.
3. Install the packages once: `ssc install reghdfe ftools grc1leg`. Figure 1, Figure 2 and Table 1 need none.
4. Stata 16 or later. Reading the 1.4 GB extract needs several GB of memory.

Outputs go to `output/stata3/`: tables as `.csv` laid out as in the paper (estimate with stars, standard error in
parentheses; the same numbers are also printed to the Results window), figures as `.png`.

## Files

| Paper item | File | Notes |
|---|---|---|
| Figure 1 trends 1995-2025 | `fig01_trends.do` | the only file that uses years before 2010 |
| Figure 2 effective minimum and the state event calendar | `fig02_minwage.do` | teen population weights from the CPS |
| Table 1 means in the year before the event | `tab01_means.do` | event units vs clean controls, three age groups |
| Table 2 wages and weekly earnings | `tab02_wages.do` | stacked DiD with individual controls, earnings weights |
| Figure 3 wage event study by age | `fig03_wage_eventstudy.do` | |
| Table 3 school-work status | `tab03_schoolwork.do` | six outcomes x three age groups |
| Table 3b hours and full/part-time | `tab03b_hours.do` | usual hours (all teens, employed teens), full-time and part-time shares |
| Figure 4 school-work event study by age | `fig04_schoolwork_eventstudy.do` | six panels |
| Figure 4b hours and full/part-time | `fig04b_hours_eventstudy.do` | event studies for the four hours outcomes by age |
| Table 4 by poverty status | `tab04_poverty.do` | family income below / at or above the official poverty threshold for the household's size |
| Table 4, alternative split | `tab04_income.do` | family income below / at or above $50,000 |
| Figure 5 by poverty status | `fig05_poverty_eventstudy.do` | event studies by poverty status, ages 16-19 |
| Figure 5, alternative split | `fig05_income_eventstudy.do` | event studies by the $50,000 line, ages 16-19 |
| Table 5 by sex | `tab05_sex.do` | |
| Figure 6 event study by sex | `fig06_sex_eventstudy.do` | ages 16-19 |
| Table 6 by race, five groups | `tab06_race5.do` | white, Black, Hispanic, Asian or Pacific Islander, other |
| Table 6, alternative split | `tab06_race.do` | non-Hispanic white versus all other |
| Table by metropolitan status | `tabU_urban_rural.do` | teens in and outside metropolitan areas (CPS METRO) |
| Figure by metropolitan status | `figU_urban_rural_eventstudy.do` | event studies in and outside metropolitan areas, ages 16-19 |
| Table, most vs least exposed teens | `tabE_exposure.do`, `tabE_bite.do` | top vs bottom exposure tercile within age group, by the exposed share and by the bite |
| Figure, most vs least exposed teens | `figE_exposure_eventstudy.do`, `figE_bite_eventstudy.do` | event studies for the two exposure groups, ages 16-19 |
| Figure 7 by race, five groups | `fig07_race5_eventstudy.do` | event studies for the five groups, ages 16-19 |
| Figure 7, alternative split | `fig07_race_eventstudy.do` | white versus all other, ages 16-19 |
| Table 7 robustness | `tab07_robustness.do` | eleven variants incl. the state design and strict controls |
| Appendix: leave-one-state-out | `figL_leave_one_state_out.do` | the main estimates with each of the 31 treated states dropped |
| Appendix: Figure 6 re-based | `figA_sex_rebased.do` | the by-sex event studies measured from the mean of years -3 to -1 instead of year -1; ages 16-19 and 16-17 |
| Appendix: placebo events | `figL_placebo_events.do` | each event reassigned to one of its clean controls, 500 draws; permutation p-values |

The group tables (4-6) report all six outcomes; the paper's tables show the first four rows.

## How each file is built

Every file has the same first steps, numbered in the comments:

1. **Teen file.** Ages 16-19, January 2010 - December 2025, from the raw extract: enrollment, employment, the four
   school-work states, demographics, family income bracket, the ORG wage variables, and the geographic unit (the
   56 counties with their own minimum wage are separate units; everyone else is in their state's remainder).
2. **Events.** The 70 events from `unit_events.csv`: a rise of at least 5 percent after 36 quiet months, later
   steps within 48 months folded in, event months January 2013 - January 2025, with each event's clean controls
   (units in other states with no qualifying rise in the window).
3. **Cells.** Means by unit x month x age (figures, Table 7) or unit x month x age x sex x race x income bracket
   (the regression tables), weighted by the teens in the cell. A weighted regression on these cells equals the
   person-level regression.
4. **Stack.** For each event, its treated unit and its controls for the 84 months from 36 before to 47 after,
   appended over events, with event x unit and event x month fixed effects and the event-time dummies.
5. **Estimates.** Tables 2-6: `reghdfe y post, absorb(event_unit event_month age female race4 finc) cluster(state_fips)`.
   Figures 3-7 and Table 7: `reghdfe y d_m3 d_m2 d_0 d_1 d_2 d_3, absorb(event_unit event_month) cluster(state_fips)`,
   year -1 the base; the post-event average is `lincom (d_0 + d_1 + d_2 + d_3) / 4`.

### Two time-savers that do not break self-containment

Reading the extract and stacking the fine cells take a while, so a file saves the teen file as
`data/clean/teens_stata3.dta` and the stacked files as `data/clean/stacked_stata3.dta` (unit x month x age) and
`data/clean/stacked_controls_stata3.dta` (with the control categories), and reuses them when they already exist.
Every file contains the code that builds them, so any file can be run first. Delete the `.dta` files to rebuild
them (for instance after a new extract).

## How these numbers relate to the paper's

Tables 2-6 are the same specification as in the paper and should match to the third decimal. The event-study
figures and Table 7 use the stacked regression with analytic state clustering; the paper computes the same
relative-year effects event by event as differences of weighted means, weights events by their treated teen
population, and uses a state block bootstrap. The estimates agree closely (the regression weights cells rather
than events); the bootstrap standard errors are 10-30 percent larger than the clustered ones.

Two rows of Table 7 are approximations of the paper's: "Equal weight per event" rescales each event block's
weights to sum to one, and "Drop 2020-21" removes the pandemic months and the events whose base year or year 0
falls entirely inside them.

The placebo file writes out the paper's own estimator (equation 6: differences of weighted means by relative year,
events weighted by treated teen population) as a short program, because it has to run a few thousand times; the
leave-one-state-out file uses the regression, as Table 7 does.

Race and ethnicity (Step 1 of every file) is in five groups: Hispanic of any race; then, among non-Hispanics, white
alone; Black alone or white-Black; Asian or Pacific Islander alone, with white, or with each other; and other (American
Indian, other race, white-American Indian, two or more minority races, three or more races, unspecified multiracial).
The same five groups are the race fixed effects in every regression with controls.

Hours and full-time status (Step 1): `hours` is usual weekly hours at all jobs (UHRSWORKT), 0 for teens not employed
and missing when hours vary; `hours_emp` is the same among the employed, and its cells are weighted by the employed
teens in the cell (`nemp`); `fulltime` and `parttime` are shares of all teens employed and usually working 35 or more
hours (WKSTAT 11-13, 21) or fewer (14, 15, 22, 41, 42). Metropolitan status is CPS METRO: 2-4 in a metropolitan area,
1 outside, 0 not identifiable (excluded). County units are all metropolitan, so the non-metropolitan estimates use the
state-remainder events only.

Exposure to the minimum wage (Step 1): for each cell of age group x sex x race/ethnicity x poverty x metro, the bite
is the share of hourly-paid workers earning within 10 percent of their unit's effective minimum that month, and the
exposed share is the bite times the cell's hourly-paid employment rate among teens in their outgoing rotation months.
Teens are split into weighted terciles of each measure within their age group; the exposure files compare the top
and bottom thirds.

Poverty status (Step 1 of every file) is the midpoint of the CPS family income bracket divided by the Census
weighted-average poverty threshold for a household of that size in that year, from `data/raw/poverty_thresholds.csv`
(2010-2021 as published, 2022-2025 carried forward with the CPI; verify against the Census table before publication).
Household size is the number of CPS records in the household that month. If `data/clean/teens_stata3.dta` was built
by an earlier version of these files it lacks these variables; the files say so and ask you to delete it.

These files were written without access to Stata and have not been executed; syntax was kept to plain commands.
