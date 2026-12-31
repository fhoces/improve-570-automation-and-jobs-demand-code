# Improvement of "Automation and Jobs: When Technology Boosts Employment" (James Bessen, 2019)

Economic Policy 34(100), 589-626 (2019); draft for the 69th Economic Policy Panel Meeting, April 2019.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

**Level since 31 December 2026.** The study as published: 3 of 6. With this improvement: 3 of 6. The level of the study as published went from 2 to 3: the author's own Stata program was found with the journal article (the data file that it reads is not public). The improvement no longer raises the level. It still adds code for the steps before that file, from the historical sources to the series. See the note of that date at the end of the report.

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from the long historical series of three industries (cotton textiles, primary steel, motor vehicles) to Table 1, panels A
to C, the elasticity of demand with respect to labour productivity at an early year and about 1950. It was tested on made-up files only and never
run on the author's data. Everything is in `improved/`. It holds none of the author's materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1093/epolic/eiaa001 (journal). The author's Stata program is in the
  supplement of the journal article (found on 31 December 2026, after this code was written); the data file that it reads is not public. Section 2 of
  the report lists the places searched before.
- **Public inputs**: the NBER-CES Manufacturing Industry Database (https://www.nber.org/research/data/nber-ces-manufacturing-industry-database);
  the NBER Macrohistory Database (https://www.nber.org/research/data/nber-macrohistory-database); Historical Statistics of the United States,
  Colonial Times to 1970 (https://www.census.gov/library/publications/1975/compendia/hist_stats_colonial-1970.html), which holds raw steel
  produced, raw cotton used in textiles and motor vehicle factory sales to 1970; the NBER volume with Lebergott and with Davis and Stettler
  (https://www.nber.org/books-and-chapters/output-employment-and-productivity-united-states-after-1800); Whaples on EH.Net
  (https://eh.net/encyclopedia/hours-of-work-in-u-s-history/); the BLS Current Employment Statistics (https://www.bls.gov/ces/); Feenstra and
  Schott import data.
- **Not public**: IPUMS USA 1% samples of 1910 and 1920 (free, with a sign-in, https://usa.ipums.org/); Ward's Automotive Yearbook (bought);
  Historical Statistics of the United States, Millennial Edition (subscription), which the paper cites for steel tons and prices; the books of
  Temin (1964), Sandberg (1971) and Tryon (1917). The paper does not name the sources of population, real GDP per capita and the dollar imports of
  cotton manufactures. Each file the code expects is in `improved/inputs/SOURCES.tsv`.

## Running

Python 3 with numpy, pandas and scipy. From `improved/`:

    python3 test/make_fake.py fake
    python3 code/run_all.py fake out/fake
    python3 test/test_all.py .
