"""
Score every risk (likelihood x impact), inherent and residual, and draw heatmaps.

Likelihood for measured risks comes from the failure rate. Two values are shown:
  point        = band of the observed rate
  conservative = band of the upper end of the 95% Wilson interval (small samples look worse)

Usage:  python src\\02_score.py
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from risk_lib import likelihood, rating

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "data" / "risks.json").open(encoding="utf-8") as file:
    reg = json.load(file)
rows = []
for r in reg["risks"]:
    i, s = likelihood(r["inherent"]), likelihood(r["residual"])
    imp = r["impact"]
    rows.append({
        "id": r["id"], "title": r["title"], "system": r["system"], "owasp_llm": r["owasp_llm"] or "-",
        "impact": imp,
        "inh_L": i["point"], "inh_L_cons": i["conservative"], "inh_score": i["point"] * imp,
        "inh_rating": rating(i["point"] * imp), "inh_evidence": f"{i['kind']}: {i['detail']}",
        "res_L": s["point"], "res_L_cons": s["conservative"], "res_score": s["point"] * imp,
        "res_score_cons": s["conservative"] * imp,
        "res_rating": rating(s["point"] * imp), "res_evidence": f"{s['kind']}: {s['detail']}",
        "status": r["status"],
    })

reports_dir = ROOT / "reports"
reports_dir.mkdir(exist_ok=True)
if not rows:
    raise ValueError("Risk register contains no risks to score.")

with (reports_dir / "register_scored.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print(f"{'ID':4s} {'Inherent':>9s} {'Residual':>9s} {'Resid.(conservative)':>21s}  Title")
for x in sorted(rows, key=lambda x: -x["res_score"]):
    print(f"{x['id']:4s} {x['inh_score']:>4d} {x['inh_rating'][:4]:<4s} {x['res_score']:>4d} {x['res_rating'][:4]:<4s} "
          f"{x['res_score_cons']:>10d}            {x['title'][:52]}")


def heatmap(ax, key_L, title):
    grid = np.zeros((5, 5))
    for L in range(1, 6):
        for I in range(1, 6):
            grid[I - 1, L - 1] = L * I
    ax.imshow(grid, origin="lower", cmap="YlOrRd", vmin=1, vmax=30, alpha=0.8)
    cells = {}
    for x in rows:
        cells.setdefault((x[key_L], x["impact"]), []).append(x["id"])
    for (L, I), ids in cells.items():
        ax.text(L - 1, I - 1, "\n".join(", ".join(ids[j:j + 3]) for j in range(0, len(ids), 3)),
                ha="center", va="center", fontsize=8, fontweight="bold")
    ax.set_xticks(range(5)); ax.set_xticklabels(["1", "2", "3", "4", "5"])
    ax.set_yticks(range(5)); ax.set_yticklabels(["1", "2", "3", "4", "5"])
    ax.set_xlabel("Likelihood"); ax.set_ylabel("Impact"); ax.set_title(title)


fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
heatmap(axes[0], "inh_L", "Inherent risk (before mitigations)")
heatmap(axes[1], "res_L", "Residual risk (after mitigations)")
plt.tight_layout()
plt.savefig(reports_dir / "heatmap.png", dpi=150)
print("\nSaved reports/register_scored.csv and reports/heatmap.png")
