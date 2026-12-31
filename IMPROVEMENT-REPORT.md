# Improvement report: Automation and Jobs (Bessen 2019)

| | |
|---|---|
| Study | Automation and Jobs: When Technology Boosts Employment |
| Authors | James Bessen, 2019 |
| Version used | Draft for the 69th Economic Policy Panel Meeting, April 2019 (the journal article, Economic Policy 34(100), 589-626, doi 10.1093/epolic/eiaa001, refused the script) |
| Census score before | 3 of 6 since 31 December 2026: the author's Stata program for the tables and figures is posted with the journal article, and the data file that it reads is not. Before that date: 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the paper, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5 (build), under the census project's improvement protocol; second check by a new agent, also Claude Opus 5.5 |
| Cost | 5.77 dollars at API list prices: 2.66 for the searches, the code and its checks and 3.11 for the second check and this repository |

## 1. Summary
No code or data of the author was found when this work was done (a program of the author was found later, see the note of 31 December 2026), and several of the historical series behind the main table sit in sources that need a subscription, a purchase or a sign-in. This improvement adds code, written from the paper alone, that goes from the historical source files the Appendix names to Table 1, panels A to C: the elasticity of demand with respect to labour productivity at an early year and about 1950. The code was tested on made-up files built from a known demand model, and it was never run on the author's data, so the score with it is 3.

## 2. What the authors published
The paper and its Appendix ("Historical data sources", printed pp. 40-42). No code or data. Places searched on 28 December 2026: GitHub (two searches, no result); DataCite by title (no candidate); Harvard Dataverse (no usable answer); Zenodo (no result for the exact title); openICPSR (search page error); the author's own site, researchoninnovation.org, whose data page lists patent and fee-shifting data only. Earlier searches by the census (18 November 2026): OSF, Zenodo, Dataverse, GitHub, no result. The journal page refuses the script; its supplementary material was not seen.

## 3. What was improved
Code (folder `code/`). `build_series.py` builds, for each industry and sample year, per capita consumption, labour productivity, the labour share and real GDP per capita, following the Appendix step by step: wage earners and hours spliced from the historical sources to the NBER-CES database in 1958; cotton output from fibre pounds at three yards a pound, with the household workers and yards of 1820 and the Davis-Stettler productivity for 1820 and 1830; net imports in yards from dollar imports and cloth prices; steel rail imports before 1890; auto production spliced from the NBER Macrohistory series to Ward's; the labour share as wage bill over shipments. `estimate.py` fits equation (4) by industry with robust standard errors (Table 1 panel A), the labour share regression (panel B), and the elasticity (b1 + 2 b2 ln(sA)) (1 + delta) at the panel C years with a two-tailed F test of elasticity equal to one (panel C). `settings.py` holds every choice the paper leaves open as a named switch with its page. One command runs it all.

Tests (folder `test/`). `make_fake.py` writes made-up files shaped like the sources (the same files, columns, decadal years before 1958, blanks), built backwards from a planted demand model so the true elasticities are known. `test_all.py` checks the code against them and plants six errors.

The sibling paper, "Artificial intelligence and jobs: The role of demand" (Bessen 2018), uses the same three industries, the same long series of population, imports, productivity and hours, and the lognormal demand model of Table 2 of this paper. It does not use the quadratic regression of panel C. The series part of this code (`build_series.py`) is the shared part; the lognormal fit is not built here.

## 4. How it was checked
By the building agent, on made-up files, then by a second agent (below). Results are in `out/checks.txt`.
- Exact made-up data: the six panel C elasticities equal the planted ones to within 1e-8.
- Sample sizes: 52, 35 and 61 years, as printed in Table 1. The years of the auto sample are an inference from that count.
- Noisy made-up data (noise 0.05 on log demand): our estimates equal an independent least-squares fit written inside the generator, to 1e-8. Five of six lie within two robust standard errors of the planted value; textiles 1820 does not (1.62 against 1.10, two standard errors 0.33). This check failed and stays failed. A diagnostic over 100 seeds (`out/diag_coverage.txt`) shows no bias and a two-standard-error coverage of 85 to 90 percent at the early years, against 94 to 98 percent around 1950.
- Units: rescaling every steel quantity by 1,000 leaves every elasticity unchanged. The first version of this test rescaled one file only and failed; the test was wrong and was fixed.
- A missing input file stops the run with a message.
- Six planted errors, each caught by the exact recovery test: hours left weekly (largest move 1.92), cotton imports subtracted (0.057), labour share from all pay (0.26), household yards of 1820 left out (0.028), another set of auto years (the run stops), the factor (1 + delta) left out (0.23).
- The code ran again from a clean copy, with identical outputs.
- A diagnostic on printed values only: the printed coefficients and panel C imply productivity growth between the two panel C years of 3.2 percent a year for textiles and 2.5 percent for steel; the paper prints 2.9 and 2.4 for the whole samples. The periods differ, so this is not a test. For autos they differ most: 6.2 percent for 1910 to 1951 against 1.4 percent for 1910 to 2007, and the paper says growth in autos was faster early. With the printed digits, the autos figure lies between about 5.9 and 6.6 percent, and it rests on the panel B coefficient of autos (-0.348).
- Second check (a new agent, 28 December 2026): its own code, written from the paper before this code was read, gives the same six elasticities on the same made-up files (to 1e-12) and the same sample sizes. It planted two more errors, the two textile industries taken as a range of industry codes and the 1958-on labour share averaged over the two industries instead of pooled. Both are caught by the exact recovery test (moves of 0.019 and 0.025). The second was invisible at first, because the made-up files gave both industries the same labour share; the generator now gives them different shares with the same pooled share, and every result above is unchanged. Three of the eight planted errors move an elasticity by less than 0.05, so the recovery test, not a 0.05 band, is the one that catches them.

## 5. What it does not do
It does not reproduce any number of the paper: it was never run on the author's series. It does not hold or fetch any data. It does not build Table 2 (the lognormal demand model fitted by nonlinear least squares), panel D, or Figures 1 to 3. The made-up files are not data and say nothing about the industries.

## 6. Choices the paper does not state
Seventeen choices, each a switch in `code/settings.py` and listed in `out/choices.tsv` with its page. The ones that move the result most on made-up data (`out/switch_effects.tsv`): the wage bill in the labour share (production worker wages, the default, or all pay), the interpolation of the labour share between Census years (linear, the default, or nearest year), the definition of import penetration (net imports over production, as footnote 18 defines it, or over consumption), and the years of the auto sample. Others: hours per year as weekly hours times 52; cloth price in 1860; Ward's production prorated by the mean ratio over overlap years; the F test with delta held at its estimate (the alternative adds delta's variance). The sources of population and real GDP per capita are not named in the paper.

## 7. How to get the data
None of the data is held here. Public: the NBER-CES database, the NBER Macrohistory database, Historical Statistics of the United States (1975 edition) on the Census Bureau site, the NBER volume with Lebergott and Davis and Stettler, Whaples on EH.Net, Census of Manufactures volumes, Feenstra and Schott import data. Raw steel produced (series P 265-269, 1860 to 1970), raw cotton used in textiles (P 228, 1860 to 1970) and motor vehicle factory sales (Q 148-151, 1900 to 1970) are in the free 1975 edition; later years are in the Statistical Abstract. The paper cites the Millennial Edition (subscription) for steel tons and prices; the steel rail prices do not enter panel C. Behind a sign-in: IPUMS (auto employment 1910 and 1920). Bought: Ward's Automotive Yearbook (auto production from 1951 and sales). In books: Temin (1964), Sandberg (1971), Tryon (1917). The BLS employment series are public but the BLS site refuses scripts. Not named: population, real GDP per capita, net dollar imports of cotton manufactures. `inputs/SOURCES.tsv` lists each file the code expects and its source.

## 8. How to run it
Python 3.11 with numpy, pandas and scipy. From the folder `improved/`:

    python3 test/make_fake.py fake            # writes made-up files shaped like the sources, with truth.json
    python3 code/run_all.py fake out/fake     # Table 1 panels A to C on them
    python3 test/test_all.py .                # every check; writes out/checks.txt and out/switch_effects.tsv

`test/test_all.py` ends with exit status 1 because one check on noisy made-up files fails and stays failed (section 4). With the real series, put the 19 files named in `code/build_series.py` in one folder and run `python3 code/run_all.py <folder>`.

## 9. Files
`improved/code/`: settings (every open choice), the series, the estimation, one command. `improved/test/`: the made-up file generator, the tests, the coverage diagnostic. `improved/inputs/SOURCES.tsv`: each input file, its source and its access. `improved/out/`: checks, choices, switch effects, coverage.

## Note of 31 December 2026: the level of the study

Some levels of the census changed on this date, after a second assessment of its studies. Nothing in the code or the results of this repository changed. The level of the study as published went from 2 to 3: the author's own Stata program was found with the journal article (the data file that it reads is not public). The improvement no longer raises the level. It still adds code for the steps before that file, from the historical sources to the series. The program is in the supplement of the journal article, https://academic.oup.com/economicpolicy/article-abstract/34/100/589/5709812. It was not known when this code was written, and it was not used or compared here. The level with this improvement stays at 3, now equal to the level as published: neither program has run on the author's data here. The author's program starts from a prepared data file. The code of this repository also builds the series from the historical sources that the paper names.

31 December 2026: as published 2 to 3 of 6; with this improvement 3 of 6, unchanged.
