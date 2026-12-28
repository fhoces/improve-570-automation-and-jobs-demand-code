"""Diagnostic (not a pass/fail check): how often the robust 2-SE band around each panel C elasticity holds
the planted value, over many seeds of noisy made-up data. usage: python3 test/diag_coverage.py <work> <n seeds>"""
import json, os, subprocess, sys, tempfile
import numpy as np
WORK = os.path.abspath(sys.argv[1]); n = int(sys.argv[2])
sys.path.insert(0, os.path.join(WORK, "code"))
import build_series, estimate
hits, gaps = {}, {}
for seed in range(100, 100 + n):
    d = tempfile.mkdtemp()
    subprocess.run([sys.executable, "-I", os.path.join(WORK, "test", "make_fake.py"), d, "--noise", "0.05", "--seed", str(seed)], check=True, capture_output=True)
    t = json.load(open(os.path.join(d, "truth.json")))["truth"]
    r = estimate.table1(build_series.build_all(d))
    for k, rr in r.items():
        for c in rr["C"]:
            p = t[k]["planted"][str(c["year"])]
            hits.setdefault((k, c["year"]), []).append(abs(c["elasticity"] - p) < 2 * c["se"])
            gaps.setdefault((k, c["year"]), []).append(c["elasticity"] - p)
    subprocess.run(["rm", "-r", d])
with open(os.path.join(WORK, "out", "diag_coverage.txt"), "w") as f:
    f.write("Diagnostic: noise sd .05 on ln D, %d seeds. Share of seeds where |estimate - planted| < 2 robust SE; mean and sd of the gap.\n" % n)
    for k in hits:
        f.write("%-9s %d  coverage %.2f  mean gap %+.3f  sd gap %.3f\n" % (k[0], k[1], np.mean(hits[k]), np.mean(gaps[k]), np.std(gaps[k])))
print(open(os.path.join(WORK, "out", "diag_coverage.txt")).read())
