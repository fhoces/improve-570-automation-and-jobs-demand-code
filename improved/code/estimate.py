"""Steps 4-7: equation (4) by industry (Table 1, panel A), the labour share regression (panel B), and the
elasticity of demand with respect to productivity with its test (panel C). Printed pp. 17-20 and p. 48."""
import numpy as np
from scipy import stats

import settings as S


def ols(y, X):
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    meat = (X * e[:, None]).T @ (X * e[:, None])
    V = XtX_inv @ meat @ XtX_inv
    if S.ROBUST == "HC1":
        V = V * n / (n - k)
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return b, V, r2


def panel_a(df):
    x = np.log(df["A"] * df["s"]).values      # ln(sA) = ln(w/p), eq. (2)
    lw = np.log(df["w"]).values
    X = np.column_stack([np.ones(len(x)), x, x ** 2, lw, lw ** 2])
    b, V, r2 = ols(np.log(df["D"]).values, X)
    return {"b": b, "V": V, "r2": r2, "n": len(x), "x": dict(zip(df["year"], x))}


def panel_b(df):
    X = np.column_stack([np.ones(len(df)), np.log(df["A"].values)])
    b, V, r2 = ols(np.log(df["s"].values), X)
    return {"delta": b[1], "se": np.sqrt(V[1, 1]), "r2": r2, "n": len(df)}


def elasticity(pa, pb, year):
    """dlnD/dlnA at a year: (b1 + 2 b2 ln(As)_t) (1 + delta), eq. (3) and p. 19 (C13: observed ln(As))."""
    if year not in pa["x"]:
        raise KeyError("year %d not in the sample" % year)
    x = pa["x"][year]
    R = np.array([0.0, 1.0, 2.0 * x, 0.0, 0.0])
    eps = R @ pa["b"]
    el = eps * (1 + pb["delta"])
    vR = R @ pa["V"] @ R
    if S.F_TEST == "delta_fixed":
        W = (eps - 1.0 / (1 + pb["delta"])) ** 2 / vR
        p = 1 - stats.f.cdf(W, 1, pa["n"] - 5)
    else:
        var = (1 + pb["delta"]) ** 2 * vR + eps ** 2 * pb["se"] ** 2
        z = (el - 1) / np.sqrt(var)
        p = 2 * (1 - stats.norm.cdf(abs(z)))
    se = abs(1 + pb["delta"]) * np.sqrt(vR)   # delta held at its estimate
    return {"year": year, "price_elasticity": eps, "elasticity": el, "se": se, "p_equal_1": p}


def table1(series_df):
    res = {}
    for ind, g in series_df.groupby("industry", sort=False):
        g = g.sort_values("year")
        pa, pb = panel_a(g), panel_b(g)
        res[ind] = {"A": pa, "B": pb, "C": [elasticity(pa, pb, y) for y in S.PANEL_C_YEARS[ind]]}
    return res
