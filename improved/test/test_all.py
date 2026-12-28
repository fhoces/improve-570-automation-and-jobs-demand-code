"""Tests of our code on made-up files. usage: python3 test/test_all.py <work folder>

Writes out/checks.txt (each check with its pair of numbers, passed or failed) and out/switch_effects.tsv.
The printed values of the paper appear only here, in the N gate and in the diagnostic at the end.
"""
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

WORK = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, os.path.join(WORK, "code"))
import settings  # noqa: E402
import build_series  # noqa: E402
import estimate  # noqa: E402

lines, failures = [], []


def check(name, a, b, ok):
    lines.append("%-62s %-28s %-28s %s" % (name, a, b, "passed" if ok else "FAILED"))
    if not ok:
        failures.append(name)


def fresh():
    for m in (settings, build_series, estimate):
        importlib.reload(m)


def run(folder):
    s = build_series.build_all(folder)
    return s, estimate.table1(s)


def elas(res):
    return {(k, c["year"]): c["elasticity"] for k, r in res.items() for c in r["C"]}


def make(folder, *extra):
    subprocess.run([sys.executable, "-I", os.path.join(WORK, "test", "make_fake.py"), folder, *extra],
                   check=True, capture_output=True)
    return json.load(open(os.path.join(folder, "truth.json")))["truth"]


tmp = tempfile.mkdtemp()
EX, NO = os.path.join(tmp, "exact"), os.path.join(tmp, "noise")
t_ex, t_no = make(EX), make(NO, "--noise", "0.05", "--seed", "11")

# 1. exact made-up data: recover the planted elasticities
fresh()
ser, res = run(EX)
E = elas(res)
for ind, t in t_ex.items():
    for y, v in t["planted"].items():
        e = E[(ind, int(y))]
        check("exact: %s %s elasticity vs planted" % (ind, y), "%.8f" % e, "%.8f" % v, abs(e - v) < 1e-6)

# 2. sample sizes against the printed N (Table 1: 52, 35, 61)
PRINTED_N = {"textiles": 52, "steel": 35, "autos": 61}
for ind, r in res.items():
    check("N of %s vs printed N" % ind, r["A"]["n"], PRINTED_N[ind], r["A"]["n"] == PRINTED_N[ind])

# 3. noisy made-up data: same as the generator's own fit, near the planted value
fresh()
_, resn = run(NO)
En = elas(resn)
SEn = {(k, c["year"]): c["se"] for k, r in resn.items() for c in r["C"]}
for ind, t in t_no.items():
    for y in t["planted"]:
        e = En[(ind, int(y))]
        g, p = t["generator_fit"][y], t["planted"][y]
        check("noise .05: %s %s vs generator's own OLS" % (ind, y), "%.8f" % e, "%.8f" % g, abs(e - g) < 1e-6)
        se = SEn[(ind, int(y))]
        check("noise .05: %s %s vs planted (2 robust SE = %.3f)" % (ind, y, 2 * se), "%.4f" % e, "%.4f" % p,
              abs(e - p) < 2 * se)

# 4. units: steel output in short tons instead of thousands leaves every elasticity unchanged
UN = os.path.join(tmp, "units")
shutil.copytree(EX, UN)
f = os.path.join(UN, "hsus_raw_steel.tsv")
d = pd.read_csv(f, sep="\t")
d["short_tons_thou"] *= 1000
d.to_csv(f, sep="\t", index=False, float_format="%.12g")
f = os.path.join(UN, "temin_rail_imports.tsv")   # the other steel quantity file
d = pd.read_csv(f, sep="\t")
d["short_tons"] *= 1000
d.to_csv(f, sep="\t", index=False, float_format="%.12g")
fresh()
Eu = elas(run(UN)[1])
for y in (1870, 1950):
    check("units: steel %d after rescaling output" % y, "%.8f" % Eu[("steel", y)], "%.8f" % E[("steel", y)],
          abs(Eu[("steel", y)] - E[("steel", y)]) < 1e-6)

# 5. a missing input stops with a clear message
MI = os.path.join(tmp, "missing")
shutil.copytree(EX, MI)
os.remove(os.path.join(MI, "temin_rail_imports.tsv"))
p = subprocess.run([sys.executable, "-I", os.path.join(WORK, "code", "run_all.py"), MI, os.path.join(tmp, "o")],
                   capture_output=True, text=True)
check("missing input file stops the run", "exit %d" % p.returncode, "STOP in message",
      p.returncode != 0 and "STOP" in p.stderr)


# 6. planted errors must fail
def planted(name, patch):
    fresh()
    patch()
    try:
        r = run(EX)[1]
        Ep = elas(r)
        dev = max(abs(Ep[k] - E[k]) for k in E)
        nchg = any(r[k]["A"]["n"] != PRINTED_N[k] for k in r)
        devt = max(abs(Ep[(k, int(y))] - v) for k, tt in t_ex.items() for y, v in tt["planted"].items())
        caught = devt > 1e-6 or nchg
        detail = "max change %.3f, N changed %s" % (dev, nchg)
    except (KeyError, SystemExit) as ex:
        caught, detail = True, "stopped: %s" % str(ex)[:40]
    check("planted error caught: " + name, detail, "must be caught", caught)


def p1():
    settings.WEEKS_PER_YEAR = 1


def p2():
    orig = build_series.cotton_net_import_yards
    build_series.cotton_net_import_yards = lambda d, y: -orig(d, y)


def p3():
    settings.SHARE_WAGEBILL = "pay"


def p4():
    settings.HOUSEHOLD_YARDS_1820 = 0.0


def p5():
    settings.SAMPLE_YEARS["autos"] = list(range(1910, 1951, 10)) + list(range(1952, 2008))


def p6():
    ob = estimate.panel_b
    estimate.panel_b = lambda df: dict(ob(df), delta=0.0)


for nm, fn in [("P1 weekly hours not made annual", p1), ("P2 cotton net imports subtracted", p2),
               ("P3 labour share from pay, not prodw", p3), ("P4 household yards of 1820 left out", p4),
               ("P5 auto years 1910-1950 decadal and 1952-2007", p5), ("P6 elasticity without (1+delta)", p6)]:
    planted(nm, fn)

# 7. effect of each alternative switch on the made-up data (a description, not a pass/fail check)
ALTS = [("WEEKS_PER_YEAR", 50), ("SHARE_INTERP", "nearest"), ("SHARE_WAGEBILL", "pay"), ("MANMADE_YARDS_PER_LB", 4.0),
        ("CES_REAL_OUTPUT", "deflate_sum"), ("IMPORT_PENETRATION", "over_consumption"), ("CLOTH_PRICE_1860", "sheeting"),
        ("WARD_PRORATE", "last_ratio"), ("F_TEST", "delta_method"), ("ROBUST", "HC0")]
rows = []
for k, v in ALTS:
    fresh()
    setattr(settings, k, v)
    r = run(EX)[1]
    for ind, rr in r.items():
        for c in rr["C"]:
            rows.append((k, v, ind, c["year"], c["elasticity"] - E[(ind, c["year"])], c["p_equal_1"]))
pd.DataFrame(rows, columns=["switch", "alternative", "industry", "year", "change_in_elasticity", "p_equal_1"]).to_csv(
    os.path.join(WORK, "out", "switch_effects.tsv"), sep="\t", index=False, float_format="%.4g")

# 8. diagnostic on printed values only (Table 1 p. 48 and p. 16): the change of ln(As) between the two
# panel C years implied by the printed b2, delta and elasticities, as a yearly rate, beside the printed
# productivity growth. Not a pass/fail check: As grows as A^(1+delta) only if the share follows panel B.
PR = {"textiles": (-0.13, 0.016, 1.3, 0.2, 130, 0.029), "steel": (-0.75, 0.066, 2.2, -1.2, 80, 0.024),
      "autos": (-0.92, -0.348, 2.4, 0.4, 41, 0.014)}
for ind, (b2, dl, e0, e1, yrs, g) in PR.items():
    dx = (e0 - e1) / (1 + dl) / (-2 * b2)
    lines.append("diagnostic: %-9s implied growth of A (from ln(As) rate / (1+delta)) %.3f a year; printed whole-period %.3f"
                 % (ind, dx / yrs / (1 + dl), g))

lines.append("")
lines.append("ALL PASSED" if not failures else "FAILED: " + "; ".join(failures))
open(os.path.join(WORK, "out", "checks.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
shutil.rmtree(tmp)
sys.exit(1 if failures else 0)
