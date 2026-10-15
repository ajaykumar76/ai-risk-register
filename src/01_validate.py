"""Validate the risk register file: required fields, scales, framework IDs.

Usage:  python src\\01_validate.py
"""
import json
import re
import sys

from risk_lib import MIN_N, likelihood

reg = json.load(open("data/risks.json", encoding="utf-8"))
owasp = reg["owasp_llm_top10_2025"]
errors, seen = [], set()
NIST_RE = re.compile(r"^(GOVERN|MAP|MEASURE|MANAGE) \d\.\d{1,2}$")

for r in reg["risks"]:
    rid = r.get("id", "?")
    if rid in seen:
        errors.append(f"{rid}: duplicate id")
    seen.add(rid)
    for f in ("title", "system", "scenario", "inherent", "impact", "mitigations", "residual", "status"):
        if f not in r:
            errors.append(f"{rid}: missing field {f}")
    if r.get("impact") not in (1, 2, 3, 4, 5):
        errors.append(f"{rid}: impact must be 1-5")
    if r.get("owasp_llm") and r["owasp_llm"] not in owasp:
        errors.append(f"{rid}: unknown OWASP LLM id {r['owasp_llm']}")
    for n in r.get("nist_ai_rmf", []):
        if not NIST_RE.match(n):
            errors.append(f"{rid}: odd NIST AI RMF id '{n}'")
    for key in ("inherent", "residual"):
        try:
            likelihood(r[key])
        except Exception as e:
            errors.append(f"{rid}.{key}: {e}")

print(f"{len(reg['risks'])} risks checked (rates need >= {MIN_N} trials, otherwise a manual likelihood is required)")
if errors:
    print("PROBLEMS:")
    print("\n".join("  - " + e for e in errors))
    sys.exit(1)
print("Register is valid.")
