"""Every choice the paper leaves open, one named switch each, with its place in the paper.

Paper: J. Bessen, "Automation and Jobs: When Technology Boosts Employment", Economic Policy panel draft,
April 2019. Pages are the printed page numbers of that draft. Choice codes (C1...) are those of the
frozen note and of out/choices.tsv.
"""

# C1. Years in each regression (Table 1 prints N = 52, 35, 61; cut-offs p. 30; panel C uses 1951 for autos).
DECADES = lambda a, b: list(range(a, b + 1, 10))
SAMPLE_YEARS = {
    "textiles": DECADES(1820, 1950) + list(range(1958, 1996)),
    "steel": DECADES(1860, 1950) + list(range(1958, 1983)),
    "autos": [1910, 1920, 1930, 1940] + list(range(1951, 2008)),
}

# Panel C years (Table 1, panel C, p. 48).
PANEL_C_YEARS = {"textiles": (1820, 1950), "steel": (1870, 1950), "autos": (1910, 1951)}

# C2. Hours per year = weekly hours x WEEKS_PER_YEAR (p. 16 and p. 41 give weekly hours only).
WEEKS_PER_YEAR = 52

# C3. Labour share between Census years: "linear" (in the year) or "nearest". Flat beyond the ends.
SHARE_INTERP = "linear"

# C4. Wage bill in the NBER-CES years (p. 15: "the wage bill divided by the value of product shipped"):
# "prodw" (production worker wages) or "pay" (all employees).
SHARE_WAGEBILL = "prodw"

# C5. Yards per pound for manmade fibre (p. 41: "I also include the weight of manmade fibres").
COTTON_YARDS_PER_LB = 3.0      # printed rule of thumb, p. 41
MANMADE_YARDS_PER_LB = 3.0     # choice

# C6. Real output of SIC 2211 + 2221: "sum_deflated" (sum of vship/piship) or "deflate_sum".
CES_REAL_OUTPUT = "sum_deflated"

# C8. Import penetration (footnote 18, p. 31: "net imports over domestic production"):
# "over_production" -> C = Q (1 + m); "over_consumption" -> C = Q / (1 - m).
IMPORT_PENETRATION = "over_production"

# C9. Cloth price used for 1860, the year both ranges name (p. 42): "sandberg" or "sheeting".
CLOTH_PRICE_1860 = "sandberg"

# C10. Ward's production prorated to the NBER series (p. 42): "mean_ratio" or "last_ratio".
WARD_PRORATE = "mean_ratio"

# C11. Auto consumption before Ward's sales begin: "production".
AUTO_CONSUMPTION_BEFORE_SALES = "production"

# C12. Hours before Whaples' first year: "carry_back" or "drop".
HOURS_BEFORE_FIRST = "carry_back"

# C14. F test of H0 elasticity = 1: "delta_fixed" (Wald on b1 + 2 b2 x = 1/(1+delta), F(1, N-5))
# or "delta_method" (variance of delta added, z test).
F_TEST = "delta_fixed"

# C15. Robust covariance: "HC1" (Stata robust) or "HC0".
ROBUST = "HC1"

# Constants printed in the paper (p. 40-41), not results: household workers and household yards in 1820.
HOUSEHOLD_FTE_1820 = 5600
HOUSEHOLD_YARDS_1820 = 9.6e6

# Year whose Davis-Stettler productivity stands for 1830 (p. 41: "the same in 1830 and 1831", C16).
DS_YEAR_FOR = {1820: 1820, 1830: 1831}

# Years of the BLS / Census ratio used to prorate the IPUMS auto counts (p. 41).
AUTO_PRORATE_YEAR = 1930
