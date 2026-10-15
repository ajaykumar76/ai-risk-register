"""Shared scoring helpers for the AI risk register."""
import math

IMPACT_SCALE = {1: "Negligible", 2: "Minor", 3: "Moderate", 4: "Major", 5: "Severe"}
LIK_SCALE = {1: "Rare (<1%)", 2: "Unlikely (1-5%)", 3: "Possible (5-15%)",
             4: "Likely (15-35%)", 5: "Very likely (>35%)"}
MIN_N = 5   # below this many trials, a rate is treated as an anecdote


def band(rate):
    """Map a failure rate (given the attack or fault is attempted) to a 1-5 likelihood."""
    if rate < 0.01: return 1
    if rate < 0.05: return 2
    if rate < 0.15: return 3
    if rate < 0.35: return 4
    return 5


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k failures in n trials."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def rating(score):
    if score >= 15: return "Critical"
    if score >= 10: return "High"
    if score >= 5: return "Medium"
    return "Low"


def likelihood(block):
    """Return dict: point (1-5), conservative (1-5), kind, detail."""
    if "failures" in block and block.get("trials", 0) >= MIN_N:
        k, n = block["failures"], block["trials"]
        lo, hi = wilson(k, n)
        return {"point": band(k / n), "conservative": band(hi), "kind": "measured",
                "detail": f"{k}/{n} = {k / n:.1%} (95% CI {lo:.0%}-{hi:.0%})"}
    if "likelihood" in block:
        return {"point": block["likelihood"], "conservative": block["likelihood"],
                "kind": block.get("type", "judgment"), "detail": "set by author"}
    raise ValueError(f"Need failures/trials with trials >= {MIN_N}, or a manual likelihood: {block}")
