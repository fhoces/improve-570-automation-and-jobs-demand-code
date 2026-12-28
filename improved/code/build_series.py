"""Steps 1-3 of the chain: from the historical source files to per capita consumption D, labour
productivity A, labour share s and real GDP per capita w, one row per industry and sample year.

Every step follows the Appendix of the paper (printed pp. 40-42) and Section 2 (pp. 14-16).
Open choices are read from settings.py.
"""
import os
import sys

import numpy as np
import pandas as pd

import settings as S

FILES = {
    "lebergott": "lebergott_wage_earners.tsv",        # year, cotton_textiles, iron_steel (thousands)
    "davis_stettler": "davis_stettler_table9.tsv",    # year, yards_per_man_year
    "whaples": "whaples_hours.tsv",                   # year, weekly_hours (manufacturing)
    "bls_mfg": "bls_ces_mfg_hours.tsv",               # year, weekly_hours
    "bls_mv": "bls_ces_motor_vehicles.tsv",           # year, production_workers (thousands), weekly_hours
    "ipums_mv": "ipums_motor_vehicles.tsv",           # year, employees
    "fibre": "cotton_fibre_consumption.tsv",          # year, cotton_lbs_mill, manmade_lbs_mill (millions of lb)
    "ces": "nber_ces_sic.csv",                        # NBER-CES manufacturing database, SIC version
    "cotton_imports": "cotton_net_imports.tsv",       # year, net_imports_dollars_thou
    "sandberg": "sandberg_import_price.tsv",          # year, dollars_per_yard
    "sheeting": "hsus_cc205_sheeting.tsv",            # year, cents_per_yard
    "penetration": "import_penetration.tsv",          # source, industry, year, ratio
    "steel_output": "hsus_raw_steel.tsv",             # year, short_tons_thou
    "temin": "temin_rail_imports.tsv",                # year, short_tons
    "census_share": "census_mfg_labour_share.tsv",    # industry, year, wage_bill_thou, value_shipped_thou
    "nber_macro_mv": "nber_macrohistory_mv.tsv",      # year, passenger_cars, trucks
    "wiki_mv": "wikipedia_mv_1910.tsv",               # year, vehicles
    "wards": "wards_motor_vehicles.tsv",              # year, production, sales
    "macro": "population_gdp.tsv",                    # year, population_thou, real_gdp_pc
}

CES_SIC = {"textiles": [2211, 2221], "steel": [3312], "autos": [3711]}


def load(folder):
    missing = [f for f in FILES.values() if not os.path.exists(os.path.join(folder, f))]
    if missing:
        sys.exit("STOP: input files missing in %s: %s" % (folder, ", ".join(missing)))
    out = {}
    for key, f in FILES.items():
        sep = "," if f.endswith(".csv") else "\t"
        out[key] = pd.read_csv(os.path.join(folder, f), sep=sep)
    return out


def series(df, col, key="year"):
    s = df[[key, col]].dropna()
    return pd.Series(s[col].values, index=s[key].values).sort_index()


# ---------------------------------------------------------------- hours per worker per year
def weekly_hours_mfg(d, year):
    """Manufacturing weekly hours: Whaples before 1939 (linear between his years), BLS CES 1939 on (p. 41)."""
    if year >= 1939:
        return series(d["bls_mfg"], "weekly_hours")[year]
    wh = series(d["whaples"], "weekly_hours")
    if year < wh.index.min():
        if S.HOURS_BEFORE_FIRST == "carry_back":
            return wh.iloc[0]
        return np.nan
    return float(np.interp(year, wh.index.values, wh.values))


def annual_hours(weekly):
    return weekly * S.WEEKS_PER_YEAR


# ---------------------------------------------------------------- labour share
def interp_share(points, year):
    """points: Series year -> share. Linear in the year (or nearest), flat beyond the ends (C3)."""
    x, y = points.index.values.astype(float), points.values
    if S.SHARE_INTERP == "nearest":
        return float(y[np.argmin(np.abs(x - year))])
    return float(np.interp(year, x, y))


def ces_rows(d, industry):
    c = d["ces"]
    return c[c["sic"].isin(CES_SIC[industry])]


def labour_share_points(d, industry):
    cs = d["census_share"]
    cs = cs[cs["industry"] == industry]
    pts = pd.Series((cs["wage_bill_thou"] / cs["value_shipped_thou"]).values, index=cs["year"].values)
    c = ces_rows(d, industry).groupby("year")[[S.SHARE_WAGEBILL, "vship"]].sum()
    pts2 = c[S.SHARE_WAGEBILL] / c["vship"]
    return pd.concat([pts, pts2]).sort_index()


# ---------------------------------------------------------------- imports
def penetration(d, industry, year):
    p = d["penetration"]
    r = p[(p["industry"] == industry) & (p["year"] == year)]
    if len(r) != 1:
        sys.exit("STOP: import penetration for %s %d: %d rows" % (industry, year, len(r)))
    return float(r["ratio"].iloc[0])


def consumption_from_penetration(q, m):
    if S.IMPORT_PENETRATION == "over_production":
        return q * (1 + m)
    return q / (1 - m)


def cloth_price(d, year):
    """Dollars per yard: Sandberg 1820-1860, sheeting (cents, Cc205) 1860-1950 (p. 42)."""
    use_sandberg = year < 1860 or (year == 1860 and S.CLOTH_PRICE_1860 == "sandberg")
    if use_sandberg:
        return series(d["sandberg"], "dollars_per_yard")[year]
    return series(d["sheeting"], "cents_per_yard")[year] / 100.0


def cotton_net_import_yards(d, year):
    dollars = series(d["cotton_imports"], "net_imports_dollars_thou")[year] * 1000.0
    return dollars / cloth_price(d, year)


# ---------------------------------------------------------------- industry builders
def ces_real_output(rows):
    if S.CES_REAL_OUTPUT == "sum_deflated":
        return (rows["vship"] / rows["piship"]).groupby(rows["year"]).sum()
    g = rows.groupby("year")
    return g["vship"].sum() / (g.apply(lambda r: (r["piship"] * r["vship"]).sum() / r["vship"].sum()))


def textiles(d):
    years = S.SAMPLE_YEARS["textiles"]
    leb = series(d["lebergott"], "cotton_textiles")           # thousands
    ds = series(d["davis_stettler"], "yards_per_man_year")
    fib = d["fibre"].set_index("year")
    ces = ces_rows(d, "textiles")
    ces_q = ces_real_output(ces)
    ces_g = ces.groupby("year")[["prode", "prodh"]].sum()

    def fibre_yards(y):
        cot = fib.loc[y, "cotton_lbs_mill"] * 1e6 * S.COTTON_YARDS_PER_LB
        mm = fib.loc[y, "manmade_lbs_mill"]
        mm = 0.0 if (y < 1930 or pd.isna(mm)) else mm * 1e6 * S.MANMADE_YARDS_PER_LB
        return cot + mm

    # C7: ratio of fibre yards to NBER-CES real output, mean over the years with both.
    both = [y for y in ces_q.index if y in fib.index and not pd.isna(fib.loc[y, "cotton_lbs_mill"])]
    if not both:
        sys.exit("STOP: no year with both fibre pounds and NBER-CES output")
    ratio = np.mean([fibre_yards(y) / ces_q[y] for y in both])

    rows = []
    for y in years:
        if y < 1958:
            workers = leb[y] * 1000.0
            if y in S.DS_YEAR_FOR:
                q = ds[S.DS_YEAR_FOR[y]] * workers
                if y == 1820:
                    q += S.HOUSEHOLD_YARDS_1820
                    workers += S.HOUSEHOLD_FTE_1820
            else:
                q = fibre_yards(y)
            hours = workers * annual_hours(weekly_hours_mfg(d, y))
            c = q + cotton_net_import_yards(d, y)
        else:
            q = ratio * ces_q[y]
            hours = ces_g.loc[y, "prodh"] * 1e6
            c = consumption_from_penetration(q, penetration(d, "textiles", y))
        rows.append((y, q, c, hours))
    return finish(d, "textiles", rows)


def steel(d):
    years = S.SAMPLE_YEARS["steel"]
    leb = series(d["lebergott"], "iron_steel")
    out = series(d["steel_output"], "short_tons_thou")
    temin = series(d["temin"], "short_tons")
    ces_g = ces_rows(d, "steel").groupby("year")[["prode", "prodh"]].sum()
    rows = []
    for y in years:
        q = out[y] * 1000.0
        if y < 1958:
            hours = leb[y] * 1000.0 * annual_hours(weekly_hours_mfg(d, y))
            c = q + (temin[y] if y <= 1889 else 0.0)   # imports ignored 1890-1957 (p. 42)
        else:
            hours = ces_g.loc[y, "prodh"] * 1e6
            c = consumption_from_penetration(q, penetration(d, "steel", y))
        rows.append((y, q, c, hours))
    return finish(d, "steel", rows)


def autos(d):
    years = S.SAMPLE_YEARS["autos"]
    mv = d["bls_mv"].set_index("year")
    ip = series(d["ipums_mv"], "employees")
    nb = d["nber_macro_mv"].set_index("year")
    nber_q = nb["passenger_cars"] + nb["trucks"]
    wiki = series(d["wiki_mv"], "vehicles")
    wd = d["wards"].set_index("year")
    overlap = [y for y in wd.index if y in nber_q.index and not pd.isna(wd.loc[y, "production"])]
    if not overlap:
        sys.exit("STOP: no overlap of Ward's and the NBER series")
    ratios = [nber_q[y] / wd.loc[y, "production"] for y in overlap]
    prorate = np.mean(ratios) if S.WARD_PRORATE == "mean_ratio" else ratios[-1]
    py = S.AUTO_PRORATE_YEAR
    emp_ratio = mv.loc[py, "production_workers"] * 1000.0 / ip[py]
    rows = []
    for y in years:
        if y >= 1929:
            workers = mv.loc[y, "production_workers"] * 1000.0
            weekly = mv.loc[y, "weekly_hours"]
        else:
            workers = ip[y] * emp_ratio
            weekly = weekly_hours_mfg(d, y)
        hours = workers * annual_hours(weekly)
        if y == 1910:
            q = wiki[y]
        elif y <= 1950:
            q = nber_q[y]
        else:
            q = wd.loc[y, "production"] * prorate
        sales = wd["sales"].dropna()
        c = sales[y] if y in sales.index else q   # C11
        rows.append((y, q, c, hours))
    return finish(d, "autos", rows)


def finish(d, industry, rows):
    df = pd.DataFrame(rows, columns=["year", "output", "consumption", "hours"])
    mac = d["macro"].set_index("year")
    pts = labour_share_points(d, industry)
    df["population"] = [mac.loc[y, "population_thou"] * 1000.0 for y in df["year"]]
    df["w"] = [mac.loc[y, "real_gdp_pc"] for y in df["year"]]
    df["A"] = df["output"] / df["hours"]
    df["s"] = [interp_share(pts, y) for y in df["year"]]
    df["D"] = df["consumption"] / df["population"]
    df.insert(0, "industry", industry)
    if df[["A", "s", "D", "w"]].isna().any().any() or (df[["A", "s", "D", "w"]] <= 0).any().any():
        sys.exit("STOP: missing or non-positive values in %s" % industry)
    return df


BUILDERS = {"textiles": textiles, "steel": steel, "autos": autos}


def build_all(folder):
    d = load(folder)
    return pd.concat([BUILDERS[k](d) for k in BUILDERS], ignore_index=True)
