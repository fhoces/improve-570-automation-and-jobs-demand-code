"""One command: python3 code/run_all.py <inputs folder> [<output folder>]

Builds the series (steps 1-3) and Table 1 panels A to C (steps 4-7) of Bessen (2019) from the historical
source files named in the paper's Appendix. Writes series.tsv, table1.tsv and panel_c.tsv.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd  # noqa: E402

import build_series  # noqa: E402
import estimate  # noqa: E402

NAMES = ["const", "ln_sA", "ln_sA_sq", "ln_w", "ln_w_sq"]


def run(inputs, out):
    series = build_series.build_all(inputs)
    res = estimate.table1(series)
    os.makedirs(out, exist_ok=True)
    series.to_csv(os.path.join(out, "series.tsv"), sep="\t", index=False, float_format="%.10g")
    rows, crow = [], []
    for ind, r in res.items():
        a = r["A"]
        for i, nm in enumerate(NAMES):
            rows.append((ind, "A", nm, a["b"][i], a["V"][i, i] ** 0.5))
        rows += [(ind, "A", "N", a["n"], ""), (ind, "A", "R2", a["r2"], "")]
        rows += [(ind, "B", "ln_A", r["B"]["delta"], r["B"]["se"]), (ind, "B", "N", r["B"]["n"], ""),
                 (ind, "B", "R2", r["B"]["r2"], "")]
        for c in r["C"]:
            crow.append((ind, c["year"], c["price_elasticity"], c["elasticity"], c["se"], c["p_equal_1"]))
    pd.DataFrame(rows, columns=["industry", "panel", "term", "estimate", "robust_se"]).to_csv(
        os.path.join(out, "table1.tsv"), sep="\t", index=False, float_format="%.6g")
    pc = pd.DataFrame(crow, columns=["industry", "year", "price_elasticity", "elasticity", "se", "p_equal_1"])
    pc.to_csv(os.path.join(out, "panel_c.tsv"), sep="\t", index=False, float_format="%.6g")
    return series, res, pc


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<output folder>]")
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
    _, _, pc = run(inp, out)
    print(pc.to_string(index=False))
