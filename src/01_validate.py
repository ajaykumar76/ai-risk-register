"""Validate the risk register file: required fields, scales, framework IDs.

Usage:  python src\\01_validate.py
"""
import json
import re
import sys

from risk_lib import MIN_N, likelihood

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "risks.json"

try:
    with DATA_FILE.open(encoding="utf-8") as file:
        reg = json.load(file)
except (OSError, json.JSONDecodeError) as exc:
    print(f"Cannot read risk register: {exc}")
    sys.exit(1)

if not isinstance(reg, dict):
    print("PROBLEMS:\\n  - Top-level JSON value must be an object.")
    sys.exit(1)

owasp = reg.get("owasp_llm_top10_2025")
risks = reg.get("risks")
errors, seen = [], set()
NIST_RE = re.compile(r"^(GOVERN|MAP|MEASURE|MANAGE) \\d\\.\\d{1,2}$")

if not isinstance(owasp, dict):
    errors.append("owasp_llm_top10_2025 must be an object.")
    owasp = {}
if not isinstance(risks, list) or not risks:
    errors.append("risks must be a non-empty list.")
    risks = []

for index, risk in enumerate(risks, start=1):
    if not isinstance(risk, dict):
        errors.append(f"risk #{index}: entry must be an object")
        continue
    rid = risk.get("id", f"#{index}")
    if not isinstance(rid, str) or not rid.strip():
        errors.append(f"risk #{index}: id must be a non-empty string")
        rid = f"#{index}"
    if rid in seen:
        errors.append(f"{rid}: duplicate id")
    seen.add(rid)

    required = ("title", "system", "scenario", "inherent", "impact", "mitigations", "residual", "status")
    for field in required:
        if field not in risk:
            errors.append(f"{rid}: missing field {field}")
    for field in ("title", "system", "scenario", "mitigations", "status"):
        if field in risk and (not isinstance(risk[field], str) or not risk[field].strip()):
            errors.append(f"{rid}: {field} must be a non-empty string")

    impact = risk.get("impact")
    if isinstance(impact, bool) or not isinstance(impact, int) or impact not in (1, 2, 3, 4, 5):
        errors.append(f"{rid}: impact must be an integer from 1 to 5")

    owasp_id = risk.get("owasp_llm")
    if owasp_id is not None and (not isinstance(owasp_id, str) or owasp_id not in owasp):
        errors.append(f"{rid}: unknown OWASP LLM id {owasp_id!r}")

    mappings = risk.get("nist_ai_rmf", [])
    if not isinstance(mappings, list):
        errors.append(f"{rid}: nist_ai_rmf must be a list")
    else:
        for mapping in mappings:
            if not isinstance(mapping, str) or not NIST_RE.fullmatch(mapping):
                errors.append(f"{rid}: invalid NIST AI RMF id {mapping!r}")

    for key in ("inherent", "residual"):
        if key not in risk:
            continue
        try:
            likelihood(risk[key])
        except (TypeError, ValueError, KeyError) as exc:
            errors.append(f"{rid}.{key}: {exc}")

print(f"{len(reg['risks'])} risks checked (rates need >= {MIN_N} trials, otherwise a manual likelihood is required)")
if errors:
    print("PROBLEMS:")
    print("\n".join("  - " + e for e in errors))
    sys.exit(1)
print("Register is valid.")
