# Review of draft 4

Organised as: (A) things that are wrong as written, (B) the standard-error and estimator language now that
everything is produced in Stata, (C) text that no longer matches a table or figure, (D) references,
(E) recommendations. Items marked **fix** are errors; items marked *suggest* are judgement calls.

## A. Structural errors

1. **fix** Two sections are numbered 4 (Descriptive Statistics and Empirical Strategy). Renumber: 3 Data,
   4 Descriptive statistics, 5 Empirical strategy, 6 Results, 7 Robustness, 8 Discussion, 9 Conclusion,
   or fold descriptives into Data.
2. **fix** The roadmap at the end of the introduction says Section 3 is the empirical strategy, Section 4 the
   data, and "Section 6 concludes". None of that matches the current order. Rewrite after renumbering.
3. **fix** Results subsections run 5.1, 5.5, 5.6, 5.7, 5.8. Make them 5.1 to 5.5.
4. **fix** Section 4.3 says "Section 6 shows the results with control sets that vary..." and the Discussion opens
   with "The results match the third case of Section 2." Section 2 no longer enumerates cases. Replace with
   "the monopsony case of Section 2" or similar.
5. **fix** Stale cross-references left from the long draft:
   - "Table 93" (Figure 4 paragraph) should be Table 3.
   - "Specification as in Table 9" in the notes to Tables 2, 4, 5 and 6 should be Table 3.
   - "regression (6)" in the Table 3 notes should be equation (7).
   - "Table 13" twice in the Discussion should be Table 7.
   - "Appendix E" and "Appendix C" in the Discussion no longer exist (see C.8 below).
   - Footnote 3 "See Appendix Table 23" and footnote 4 "Appendix Table 15" refer to the old appendix numbering.
   - Footnote 9 is unfinished ("see appendix Figures...").
   - Footnote 1 says the CPS files are 2007–2026; the Data section says January 2010 through December 2025.
6. **fix** Section 4.2: "These have as few as 12 months of post-treatment." The last event is January 2024, so
   the shortest post window is 24 months (January 2024 through December 2025).
7. **fix** Figure 2 caption says "the calendar of state events"; the events plotted are unit events (state
   remainders and counties). Say "events".
8. **fix** Figure 3 and Figure 4 notes say "73 events from 2010". The paper has 70 events from 2013. The Figure 4
   note also still says "95 percent intervals from the state block bootstrap" (see B).
9. Typos: "occured" (Section 4), "This is substantial change" (Data), "One further checks ask" (Robustness),
   "Despite this modest differences" is fixed but "modest difference notwithstanding" in the Table 1
   paragraph should be "modest differences notwithstanding". "Smith (2011); Smith (2012)" in the Discussion
   should be "Smith (2011, 2012)".

## B. Standard errors and estimator, now that Stata produces everything

The paper still describes the Python inference. Every place below needs to change, because the Stata files
estimate everything by `reghdfe` with analytic standard errors clustered by state (51 clusters).

1. **fix** Section 4.3, the inference paragraph ("Inference is by block bootstrap over states: in each of 99
   draws..." through "...the other two are provided as checks"). Replace with something like:

   > Standard errors are clustered by state, the level at which the policy is set and at which the
   > treated and control units are sampled, in every table and figure. Clustering by state also absorbs
   > the repeated observation of the same teens across the months of their CPS rotation. With 51
   > clusters the usual cluster-robust variance is reliable; the wild cluster bootstrap gives the same
   > inference for the main estimates.

   Drop the last sentence unless you run `boottest` and it is true. Also drop the sentence describing the
   Stata replication as containing Callaway–Sant'Anna and de Chaisemartin–D'Haultfœuille estimators unless
   those files are part of what you intend to ship.

2. **fix** Section 4.3 also needs one sentence saying how equation (6) is estimated, since the figures are no
   longer differences of means: "Equation (6) is estimated as the stacked regression of the outcome on
   event-time indicators interacted with treatment, with event-by-unit and event-by-month fixed effects,
   weighted by the teen population of each unit–month cell, and the aggregate post-event average is the mean
   of the four post coefficients." Then Section 4.4's "differs in three respects" list is still correct.

3. **fix** Notes to Figures 3–7: "95 percent intervals from the state block bootstrap" becomes "95 percent
   intervals from standard errors clustered by state". Notes to Table 7: "block-bootstrap standard errors in
   parentheses" becomes "standard errors clustered by state in parentheses".

4. **fix** Discussion, last paragraph: "Standard errors are from a 99-draw block bootstrap; the wild cluster
   bootstrap in the Stata replication is the inference to report." Delete, or replace with a one-line note
   that the analytic clustered standard errors are 10–30 percent smaller than a state block bootstrap and the
   placebo exercise suggests they are not too small (that is the one useful thing the placebo bought you).

5. **fix** Table 7 is still the Python table (it is byte-identical to draft 3, and the standard errors are the
   bootstrap ones). Regenerate it with `tab07_robustness.do` so every number in the paper comes from the same
   code. Expect the standard errors to shrink and one or two cells to pick up a star.

6. **fix** Figure 8 is still the Python figure (the font and the blue band give it away). Replace with the
   output of `figL_leave_one_state_out.do` and re-read the numbers in the leave-one-state-out paragraph
   ("0.8 of its standard error", "19 percent", "1.2 to 0.6", "−0.5 to −0.1") from the Stata CSV. With
   narrower clustered intervals the claim "all 31 leave-one-out estimates fall inside the full-sample
   confidence interval" needs to be re-checked, not assumed.

## C. Text that no longer matches a table or figure

1. **fix** Table 1 paragraph: "earning \$9.60 and \$10.70". Table 1 shows 9.44 and 10.49 for event units. The
   other Table 1 numbers in that paragraph (85, 64, 18, 39 percent) match.
2. **fix** Figure 3 paragraph. The year-by-year numbers are from the old Python figure. Reading the Stata figure
   now in the draft: ages 16–17 are about 2.3, 6.1, 4.9 and 7.0 percent in years 0–3 (text says 1.9, 7.2, 5.6,
   7.0); ages 18–19 about 0.3, 3.4, 2.5, 4.7 (text 0.3, 3.7, 2.9, 5.1); pooled about 1.0, 4.4, 3.2, 5.8 (text
   0.8, 4.8, 3.7, 6.1). The post averages "5.4, 3.0, 3.9" are the Python ones too. Take the exact values from
   the `coefs` output of `fig03_wage_eventstudy.do`.
3. **fix** Figure 6 paragraph. "declines by an average of 1.4 percentage points ... exclusively enrolled
   increases by 1.3 ... employment declines by 1.3 ... virtually no change in school enrollment" are Python
   numbers for ages 16–17, but the figure in the text is the pooled 16–19 Stata figure, whose girls' post
   averages are roughly −0.4 (enrolled and employed), +1.2 (enrolled only), −0.6 (employed) and +0.8
   (enrolled). More important, the girls' pre-period coefficients in Panels B, D and E are large and
   significant (enrolled +1.9 and +1.6 points in years −3 and −2), so the post coefficients measured from
   year −1 overstate any change. The paragraph should (a) quote the Table 5 regression, which uses all 36
   pre months as the base and is the defensible number, (b) say that the event-study base year is a low
   point for girls' enrollment so the dynamic estimates for girls should be read against the pre-period
   average, and (c) drop "provide some evidence of an employment response among younger females" unless the
   16–17 appendix figure supports it after that adjustment.
4. **fix** Figure 7 paragraph: "declines by 1.3 percentage points among those aged 16–17 and increases by 1.2
   among those aged 18–19" cannot be read from the pooled figure shown and are the Python values. Re-read from
   the Stata appendix figures A.8 and A.9 or quote Table 6 instead (−0.7 and +1.6).
5. **fix** Robustness paragraph 3: "Extending the analysis to young adults aged 20–24 also provides little
   evidence..." There is no 20–24 analysis anywhere in this draft. Delete or add the row.
6. **fix** Robustness paragraph 4: "local-only events increasing hourly wages among teenagers aged 16–17 by an
   estimated 8.7 percent" and "the post-treatment estimates exceed the corresponding pre-treatment averages by
   approximately two to three percentage points" both refer to wage and pre-average columns that Table 7 no
   longer has. Either restore those columns or drop the sentences.
7. **fix** Discussion paragraph 1: "a 38 percent rise in the wage floor" versus 39 percent in Sections 4.2 and
   5.1 (the mean window rise is 38.7). Pick one.
8. **fix** Discussion paragraph 3 rests on "Appendix E" (low-income enrollment and dropout intervals) and
   "Appendix C" (the two-way fixed-effects distributed-lag replication of Smith's specification). Neither is in
   the draft. Either bring back a short appendix with that table or cut the paragraph to its first two
   sentences plus "Two differences could reconcile the findings..." and stop before "Appendix C shows".
9. **fix** Discussion paragraph 2: "the most negative cell in Table 13, −4.7 points (s.e. 5.1)" is the local-only
   18–19 employment cell of Table 7; after regenerating Table 7 in Stata the standard error will differ.
10. Section 4.2 numbers all check against the event file: 70 events, 62 multi-step, median 28 controls, window
    rise 5 to 86 percent averaging 39, first step 12.5 percent, 62 events at or above 20 percent. (62 appears
    twice for two different reasons; that is a coincidence, not an error.)
11. Table 7 text says the main-row enrollment standard error is 0.004 and 0.010; those will change with Stata.
    The sentence "the estimates remain within two standard errors of zero" should be re-checked after the
    regeneration (September–May 16–17 enrolled is −0.007 with 0.004, already 1.75 SE).

## D. References

Cited in the text but missing from the reference list: Lester (1947); Neumark and Wascher (1992); Zavodny
(2000); Keil, Robertson and Symons (2001); Sabia (2006); Cunningham (1981); Turner and Demiralp (2001);
Dube and Zipperer (2015); Pan (2016); Lee (2020); Wursten and Reich (2023); Vergara (2025); Wiltshire et al.
(2026); Schanzenbach, Turner and Turner (2026).

Year mismatches: text cites Chaplin, Turner and Pape (2001), list has 2003 (the list is right); text cites
Neumark and Wascher (2005) for schooling, list has the 2003 Economics of Education Review paper (use 2003);
text cites Allegretto, Dube and Reich (2011), list has Allegretto, Dube, Reich and Zipperer (2017), a different
paper (add the 2011 Industrial Relations article).

In the list but never cited: Allegretto et al. (2017); Campolieti, Fang and Gunderson (2005); Card and Krueger
(1994, 1995); Clemens and Wither (2019); Dube (2019); Flood et al. (2024); Mincer (1976); Morisi (2008); Meer and
West (2016); Robinson (1933); Warren and Hamrock (2010). Flood et al. should be cited in the Data section
(IPUMS requires it); the rest can go or be worked in.

## E. Recommendations

1. **One estimator, one code base.** After the Stata regeneration, every number in the text should trace to a
   file in `stata3/`. The fastest way to find leftovers is to search the draft for the Python-era values
   listed in C above.
2. **Minimum detectable effect.** The paper's claim is a precise zero, so say what it can rule out. One
   sentence at the end of Section 5.5 (or in the Conclusion, which already gestures at it): with a standard
   error of 0.4 points for enrollment at 16–17, the design has 80 percent power against effects of about 1.1
   points, roughly one-seventh of the 7–8 point enrollment rise of the 2000s in Figure 1. Use the Stata SEs.
3. **Placebo.** Keep it to one sentence attached to the leave-one-state-out paragraph, as discussed. The figure
   stays in the replication files.
4. **Figure 6 and the pre-trends.** Add a sentence in 4.3 or 5.7 acknowledging that pre-period coefficients are
   measured from a single base year and are correlated across years, and show girls' estimates re-based on
   the −3 to −1 average in the appendix (one extra `lincom` per coefficient in `fig06_sex_eventstudy.do`).
   That turns the weakest figure in the paper into a controlled one.
5. **Titles and vocabulary.** Tables 4–6 say "Stacked difference-in-differences estimates", Tables 2–3 say
   "Stacked regression estimates". Table 5 says Girls/Boys, the text says female/male, the heading says sex and
   the paragraph says gender. Appendix titles say "by poverty" where the split is family income. Pick one of
   each.
6. **Appendix.** The appendix is a list of titles. Before circulating, either populate it or move the footnotes
   that point to it into "available on request".
7. **Opening of Section 5.** "Without this, there would be no hope for any meaningful results" reads as
   informal. "Without a first-stage wage effect, null effects on schooling and work would be uninformative"
   says the same thing.
8. **Discussion paragraph 3 (Smith 2021).** If you cut Appendix C, the paragraph still works as a bounding
   statement: his implied 2–4 point dropout effect for low-SES teens is outside the low-income intervals here,
   and the difference in the SES measure and in the period are the two candidate explanations.
