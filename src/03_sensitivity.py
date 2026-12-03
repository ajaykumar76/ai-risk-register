"""
How stable is the risk ranking? Re-score the register 5,000 times with the
uncertainty the author actually has:
  - impact is the author's opinion, so each impact moves by -1, 0 or +1 at random
  - measured likelihood: the true failure rate is drawn from a Beta distribution
    built from the observed failures/trials (small samples vary a lot)
  - judgment or anecdotal likelihood moves by -1, 0 or +1 at random
Then report how often each risk lands in the top 3 of the residual ranking.

Usage:  python src\\03_sensitivity.py
"""
import json
from pathlib import Path

import numpy as np

from risk_lib import MIN_N, band, likelihood

rng = np.random.default_rng(42)
N = 5000
ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "data" / "risks.json").open(encoding="utf-8") as file:
    reg = json.load(file)
risks = reg["risks"]
ids = [r["id"] for r in risks]

scores = np.zeros((N, len(risks)))
for j, r in enumerate(risks):
    res = r["residual"]
    imp = np.clip(r["impact"] + rng.integers(-1, 2, N), 1, 5)
    if "failures" in res and res.get("trials", 0) >= MIN_N:
        k, n = res["failures"], res["trials"]
        rates = rng.beta(k + 1, n - k + 1, N)
        L = np.array([band(x) for x in rates])
    else:
        L = np.clip(likelihood(res)["point"] + rng.integers(-1, 2, N), 1, 5)
    scores[:, j] = L * imp

# rank 1 = highest score; ties broken randomly
noise = rng.random(scores.shape) * 0.01
ranks = (-(scores + noise)).argsort(axis=1).argsort(axis=1) + 1

base = {r["id"]: likelihood(r["residual"])["point"] * r["impact"] for r in risks}
order = sorted(ids, key=lambda i: -base[i])
lines = [f"{'ID':4s} {'Base':>5s} {'Median rank':>12s} {'90% rank range':>15s} {'P(top 3)':>9s}  Title"]
out = []
for rid in order:
    j = ids.index(rid)
    rk = ranks[:, j]
    lo, hi = np.percentile(rk, [5, 95])
    row = {"id": rid, "base_score": base[rid], "median_rank": float(np.median(rk)),
           "rank_5pct": float(lo), "rank_95pct": float(hi), "p_top3": float((rk <= 3).mean())}
    out.append(row)
    title = next(r["title"] for r in risks if r["id"] == rid)
    lines.append(f"{rid:4s} {base[rid]:>5d} {row['median_rank']:>12.1f} {f'{lo:.0f}-{hi:.0f}':>15s} "
                 f"{row['p_top3']:>9.0%}  {title[:48]}")
print("\n".join(lines))
Path("reports").mkdir(exist_ok=True)
json.dump(out, open("reports/sensitivity.json", "w"), indent=2)
print("\nSaved reports/sensitivity.json")
