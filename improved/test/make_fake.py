"""Made-up input files shaped like the paper's sources (Appendix, pp. 40-42), built backwards from a
planted demand model, so that the true elasticities are known.

usage: python3 test/make_fake.py <out folder> [--noise SD] [--seed N]

Nothing here is the authors' data. Column names follow the real files where they are known (NBER-CES:
sic, year, emp, pay, prode, prodh, prodw, vship, ..., piship). Decadal files hold decadal years only;
the Lebergott steel column is blank before 1860; Whaples' hours have gaps; Ward's sales start in 1951.
This file is independent of code/: it repeats the paper's rules in its own, plain way, and writes
truth.json with (a) the planted elasticities and (b) its own OLS fit on its own series.
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--noise", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=7)
args = ap.parse_args()
rng = np.random.default_rng(args.seed)
os.makedirs(args.out, exist_ok=True)

ALL = np.arange(1820, 2010)
SAMPLE = {
    "textiles": list(range(1820, 1951, 10)) + list(range(1958, 1996)),
    "steel": list(range(1860, 1951, 10)) + list(range(1958, 1983)),
    "autos": [1910, 1920, 1930, 1940] + list(range(1951, 2008)),
}
PC_YEARS = {"textiles": (1820, 1950), "steel": (1870, 1950), "autos": (1910, 1951)}
# planted demand parameters: alpha, b1, b2, g1, g2 (not the paper's estimates)
PARAMS = {
    "textiles": (0.0, 0.80, -0.12, -0.50, 0.03),
    "steel": (0.0, -5.0, -0.60, 1.20, -0.05),
    "autos": (0.0, -11.0, -0.85, 2.50, -0.12),
}
LEVEL_D = {"textiles": 12.0, "steel": 0.05, "autos": 0.002}   # per capita level in the first sample year


def w(path, df, sep="\t"):
    df.to_csv(os.path.join(args.out, path), sep=sep, index=False, float_format="%.12g")


# ------------------------------------------------------------ macro
pop = 9600 * np.exp(0.0235 * (ALL - 1820)) / (1 + 0.004 * np.maximum(ALL - 1900, 0))  # thousands
gdp = 1800 * np.exp(0.0165 * (ALL - 1820)) * (1 + 0.04 * np.sin(ALL / 3.0))
w("population_gdp.tsv", pd.DataFrame({"year": ALL, "population_thou": pop, "real_gdp_pc": gdp}))
POP = dict(zip(ALL, pop * 1000))
GDP = dict(zip(ALL, gdp))

# ------------------------------------------------------------ hours
wy = [1830, 1840, 1850, 1860, 1870, 1880, 1890, 1900, 1910, 1920, 1925, 1930, 1935, 1938]
wh = [69.1, 67.1, 65.5, 62.0, 61.1, 60.7, 59.0, 55.9, 54.9, 48.1, 48.0, 43.6, 37.0, 37.5]
w("whaples_hours.tsv", pd.DataFrame({"year": wy, "weekly_hours": wh}))
my = np.arange(1939, 2010)
mh = 40 + 1.5 * np.sin(my / 4.0)
w("bls_ces_mfg_hours.tsv", pd.DataFrame({"year": my, "weekly_hours": mh}))


def weekly_mfg(y):
    if y >= 1939:
        return mh[y - 1939]
    return float(np.interp(y, wy, wh))   # np.interp holds the first value before 1830


mvy = np.arange(1929, 2010)
mv_weekly = 41 + 2 * np.cos(mvy / 5.0)
MVW = dict(zip(mvy, mv_weekly))

# ------------------------------------------------------------ labour share points
CENSUS = [1849, 1859, 1869, 1879, 1889, 1899, 1904, 1909, 1914, 1919, 1921, 1923, 1925, 1927, 1929, 1931,
          1933, 1935, 1937, 1939, 1947, 1954]
CY = np.arange(1958, 2010)
share_pts, census_rows = {}, []
for ind, base, start in [("textiles", 0.24, 1849), ("steel", 0.19, 1869), ("autos", 0.14, 1909)]:
    cy = [y for y in CENSUS if y >= start]
    cs = base * np.exp(0.15 * np.sin(np.arange(len(cy)) / 2.0) + rng.normal(0, 0.03, len(cy)))
    ss = base * 0.9 * np.exp(0.1 * np.cos(np.arange(len(CY)) / 6.0) + rng.normal(0, 0.03, len(CY)))
    share_pts[ind] = (list(cy) + list(CY), list(cs) + list(ss))
    for y, s in zip(cy, cs):
        v = 1000 * (1 + (y - 1849) / 10)
        census_rows.append((ind, y, s * v, v))
w("census_mfg_labour_share.tsv",
  pd.DataFrame(census_rows, columns=["industry", "year", "wage_bill_thou", "value_shipped_thou"]))


def share(ind, y):
    x, v = share_pts[ind]
    return float(np.interp(y, x, v))


# ------------------------------------------------------------ productivity paths (true)
def lnA(ind, y):
    if ind == "textiles":
        return 0.0 + 0.029 * (y - 1820) + 0.04 * np.sin(y / 2.0)
    if ind == "steel":
        return -4.6 + 0.024 * (y - 1860) + 0.04 * np.cos(y / 3.0)
    return -6.5 + 0.03 * (y - 1910) + 0.03 * np.sin(y / 2.5)


truth, series = {}, {}
for ind in SAMPLE:
    a, b1, b2, g1, g2 = PARAMS[ind]
    ys = SAMPLE[ind]
    la = np.array([lnA(ind, y) for y in ys])
    ls = np.log([share(ind, y) for y in ys])
    x = la + ls
    lw = np.log([GDP[y] for y in ys])
    core = b1 * x + b2 * x ** 2 + g1 * lw + g2 * lw ** 2
    a = np.log(LEVEL_D[ind]) - core[0]
    lnD = a + core + rng.normal(0, args.noise, len(ys)) * (args.noise > 0)
    series[ind] = dict(zip(ys, zip(la, ls, lnD)))
    # the generator's own fit of eq. (4) and panel B, plain least squares
    X = np.column_stack([np.ones(len(ys)), x, x ** 2, lw, lw ** 2])
    bf = np.linalg.lstsq(X, lnD, rcond=None)[0]
    dl = np.linalg.lstsq(np.column_stack([np.ones(len(ys)), la]), ls, rcond=None)[0][1]
    xi = dict(zip(ys, x))
    truth[ind] = {
        "n": len(ys),
        "delta_fit": dl,
        "planted": {str(t): (b1 + 2 * b2 * xi[t]) * (1 + dl) for t in PC_YEARS[ind]},
        "generator_fit": {str(t): (bf[1] + 2 * bf[2] * xi[t]) * (1 + dl) for t in PC_YEARS[ind]},
    }


def Q_C_H(ind, y):
    """true consumption C, and the hours implied once output Q is set"""
    la, ls, lnD = series[ind][y]
    return np.exp(lnD) * POP[y], np.exp(la)


# ------------------------------------------------------------ textiles
ces_rows = []
pen_rows = []
leb = {y: {"cotton_textiles": np.nan, "iron_steel": np.nan} for y in range(1820, 1951, 10)}
fibre = {}
cot_imp, ds_rows = [], []
sandberg = {y: 0.22 - 0.002 * (y - 1820) for y in range(1820, 1861)}
sheet = {y: 15.0 + 3 * np.sin(y / 7.0) for y in range(1820, 1975)}
RATIO = 2.4e6          # yards per million 1987 dollars of NBER-CES real output
for y in SAMPLE["textiles"]:
    C, A = Q_C_H("textiles", y)
    if y < 1958:
        imp = C * (0.12 - 0.0008 * (y - 1820))
        Q = C - imp
        price = sandberg[y] if y <= 1860 else sheet[y] / 100
        cot_imp.append((y, imp * price / 1000))
        workers = Q / (A * weekly_mfg(y) * 52)
        if y == 1820:
            fac = workers - 5600
            ds_rows.append((1820, (Q - 9.6e6) / fac))
            leb[y]["cotton_textiles"] = fac / 1000
        elif y == 1830:
            ds_rows.append((1831, Q / workers))
            leb[y]["cotton_textiles"] = workers / 1000
        else:
            leb[y]["cotton_textiles"] = workers / 1000
            mm = 0.0 if y < 1930 else Q / 3 * (0.05 + 0.01 * (y - 1930) / 10)
            fibre[y] = ((Q / 3 - mm) / 1e6, (mm / 1e6) if y >= 1930 else np.nan)
    else:
        m = 0.04 + 0.006 * (y - 1958)
        pen_rows.append(("feenstra" if y <= 1994 else "schott", "textiles", y, m))
        Q = C / (1 + m)
        R = Q / RATIO
        prodh = Q / A / 1e6
        s = share("textiles", y)
        # the two industries get different wage-bill shares with the same pooled share (second check, 28 Dec:
        # with equal shares, a share averaged over the industries instead of pooled could not be caught)
        v1, v2 = R * 0.6 * (1 + 0.01 * (y - 1987)), R * 0.4 * (1 + 0.015 * (y - 1987))
        kk = {2211: 1.1, 2221: 1 - 0.1 * v1 / v2}
        for sic, part, pi in [(2211, 0.6, 1 + 0.01 * (y - 1987)), (2221, 0.4, 1 + 0.015 * (y - 1987))]:
            vship = R * part * pi
            ces_rows.append((sic, y, part * prodh * 1e6 / (weekly_mfg(y) * 52) / 1000 * 1.2, s * kk[sic] * vship * 1.3,
                             part * prodh * 1e6 / (weekly_mfg(y) * 52) / 1000, part * prodh, s * kk[sic] * vship, vship, pi))
        if y <= 1967:
            mm = Q / 3 * 0.35
            fibre[y] = ((Q / 3 - mm) / 1e6, mm / 1e6)
# textiles CES years outside the sample (1996-2009) and fibre years outside the sample
for y in range(1996, 2010):
    s = share("textiles", y)
    for sic, part, pi in [(2211, 0.6, 1 + 0.01 * (y - 1987)), (2221, 0.4, 1 + 0.015 * (y - 1987))]:
        vship = 3000 * part * pi
        ces_rows.append((sic, y, 50 * part, s * vship * 1.3, 40 * part, 80 * part, s * vship, vship, pi))
for y in range(1840, 1958):
    if y not in fibre:
        mm = np.nan if y < 1930 else 50.0
        fibre[y] = (1000.0 + 20 * (y - 1840), mm)
for y in range(1959, 1960):
    pass

# ------------------------------------------------------------ steel
steel_out = {}
temin = {y: 5000.0 + 100 * (y - 1860) for y in range(1860, 1890)}
for y in SAMPLE["steel"]:
    C, A = Q_C_H("steel", y)
    if y < 1958:
        imp = C * 0.2 if y <= 1889 else 0.0
        if y <= 1889:
            temin[y] = imp
        Q = C - imp
        leb[y]["iron_steel"] = Q / (A * weekly_mfg(y) * 52) / 1000
    else:
        m = 0.03 + 0.005 * (y - 1958)
        pen_rows.append(("feenstra", "steel", y, m))
        Q = C / (1 + m)
        prodh = Q / A / 1e6
        s = share("steel", y)
        vship = Q / 1000 * 0.4
        ces_rows.append((3312, y, prodh * 1e6 / (weekly_mfg(y) * 52) / 1000 * 1.25, s * vship * 1.3,
                         prodh * 1e6 / (weekly_mfg(y) * 52) / 1000, prodh, s * vship, vship, 1.0))
    steel_out[y] = Q / 1000
for y in range(1983, 2010):
    s = share("steel", y)
    ces_rows.append((3312, y, 200.0, s * 9000 * 1.3, 160.0, 330.0, s * 9000, 9000.0, 1.0))
for y in range(1958, 1995):
    pen_rows.append(("feenstra", "steel", y, 0.1)) if y > 1982 else None
for y in range(1995, 2008):
    pen_rows.append(("schott", "steel", y, 0.2))
    pen_rows.append(("schott", "textiles", y, 0.3)) if y > 1995 else None
for y in range(1860, 1996):
    if y not in steel_out:
        steel_out[y] = 1000.0 + 500 * (y - 1860)

# ------------------------------------------------------------ autos
PRORATE = 1.03
nber = {y: 100000.0 + 50000 * (y - 1913) for y in range(1913, 1951)}
wards_p, wards_s = {}, {}
bls_mv = {y: (300.0 + 2 * (y - 1929), MVW[y]) for y in range(1929, 2010)}
ipums = {}
ip1930 = bls_mv[1930][0] * 1000 / 0.85
for y in SAMPLE["autos"]:
    C, A = Q_C_H("autos", y)
    if y <= 1950:
        Q = C
    else:
        Q = C / (1.0 + 0.1 * np.sin(y / 4.0))
        wards_s[y] = C
        wards_p[y] = Q / PRORATE
    if y >= 1929:
        workers = Q / (A * MVW[y] * 52)
        bls_mv[y] = (workers / 1000, MVW[y])
        if y in (1930, 1940):
            nber[y] = Q
    else:
        workers = Q / (A * weekly_mfg(y) * 52)
        if y == 1910:
            wiki = Q
        else:
            nber[y] = Q
    if y < 1929:
        ipums[y] = workers  # divided by the ratio below
    if y >= 1958:
        s = share("autos", y)
        vship = Q / 1000 * 3
        ces_rows.append((3711, y, workers / 1000 * 1.3, s * vship * 1.3, workers / 1000, workers * MVW[y] * 52 / 1e6,
                         s * vship, vship, 1.0))
emp_ratio = bls_mv[1930][0] * 1000 / ip1930
ipums = {y: v / emp_ratio for y, v in ipums.items()}
ipums[1930] = ip1930
for y in range(1946, 1951):
    wards_p[y] = nber[y] / PRORATE
for y in range(2008, 2010):
    wards_p[y], wards_s[y] = 8e6, 1.2e7
    s = share("autos", y)
    ces_rows.append((3711, y, 250.0, s * 90000 * 1.3, 200.0, 400.0, s * 90000, 90000.0, 1.0))
# fill CES 3711 for 1958 onwards if any year is missing (none expected)

# ------------------------------------------------------------ write
w("lebergott_wage_earners.tsv", pd.DataFrame([(y, v["cotton_textiles"], v["iron_steel"]) for y, v in sorted(leb.items())],
                                              columns=["year", "cotton_textiles", "iron_steel"]))
w("davis_stettler_table9.tsv", pd.DataFrame(ds_rows, columns=["year", "yards_per_man_year"]))
w("cotton_fibre_consumption.tsv", pd.DataFrame([(y, *fibre[y]) for y in sorted(fibre)],
                                               columns=["year", "cotton_lbs_mill", "manmade_lbs_mill"]))
w("cotton_net_imports.tsv", pd.DataFrame(cot_imp, columns=["year", "net_imports_dollars_thou"]))
w("sandberg_import_price.tsv", pd.DataFrame(sorted(sandberg.items()), columns=["year", "dollars_per_yard"]))
w("hsus_cc205_sheeting.tsv", pd.DataFrame(sorted(sheet.items()), columns=["year", "cents_per_yard"]))
w("import_penetration.tsv", pd.DataFrame(pen_rows, columns=["source", "industry", "year", "ratio"]).drop_duplicates(["industry", "year"]))
w("hsus_raw_steel.tsv", pd.DataFrame(sorted(steel_out.items()), columns=["year", "short_tons_thou"]))
w("temin_rail_imports.tsv", pd.DataFrame(sorted(temin.items()), columns=["year", "short_tons"]))
w("nber_macrohistory_mv.tsv", pd.DataFrame([(y, 0.8 * q, 0.2 * q) for y, q in sorted(nber.items())],
                                           columns=["year", "passenger_cars", "trucks"]))
w("wikipedia_mv_1910.tsv", pd.DataFrame([(1910, wiki)], columns=["year", "vehicles"]))
w("wards_motor_vehicles.tsv", pd.DataFrame([(y, wards_p[y], wards_s.get(y, np.nan)) for y in sorted(wards_p)],
                                           columns=["year", "production", "sales"]))
w("bls_ces_motor_vehicles.tsv", pd.DataFrame([(y, *bls_mv[y]) for y in sorted(bls_mv)],
                                             columns=["year", "production_workers", "weekly_hours"]))
w("ipums_motor_vehicles.tsv", pd.DataFrame(sorted(ipums.items()), columns=["year", "employees"]))
ces = pd.DataFrame(ces_rows, columns=["sic", "year", "emp", "pay", "prode", "prodh", "prodw", "vship", "piship"])
for col in ["matcost", "vadd", "invest", "invent", "energy", "cap", "equip", "plant", "pimat", "piinv", "pien"]:
    ces[col] = np.nan
filler = pd.DataFrame([(sic, y, 10.0, 5.0, 8.0, 16.0, 4.0, 100.0, 1.0) for sic in (2011, 2211 + 1, 3313) for y in range(1958, 2010)],
                      columns=["sic", "year", "emp", "pay", "prode", "prodh", "prodw", "vship", "piship"])
ces = pd.concat([ces, filler], ignore_index=True).sort_values(["sic", "year"])
w("nber_ces_sic.csv", ces, sep=",")
json.dump({"noise": args.noise, "seed": args.seed, "truth": truth}, open(os.path.join(args.out, "truth.json"), "w"), indent=1)
print("made-up files written to", args.out)
