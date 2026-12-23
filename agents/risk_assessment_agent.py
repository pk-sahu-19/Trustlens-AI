"""Risk Assessment Agent.

Combines fraud-indicator results, company investigation, candidate-job
matching and evidence verification into a single explainable risk score
(0-100) with plain-language reasons.

Score bands:
- 0-29: Low risk
- 30-59: Medium risk
- 60-100: High risk

This is an advisory score, not a fraud declaration.
"""

from __future__ import annotations

from typing import Any

from utils.config import RISK_LOW_THRESHOLD, RISK_MEDIUM_THRESHOLD


def _band(score: int) -> str:
    if score <= RISK_LOW_THRESHOLD:
        return "Low"
    if score <= RISK_MEDIUM_THRESHOLD:
        return "Medium"
    return "High"


def assess(
    fraud_result: dict[str, Any],
    company_result: dict[str, Any] | None = None,
    matching_result: dict[str, Any] | None = None,
    evidence_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    indicators = fraud_result.get("indicators", []) or []
    evidence = evidence_result.get("indicators", []) if evidence_result else indicators

    # Base score from indicator severities and confidence.
    score = 0
    reasons: list[str] = []
    severity_weights = {"low": 10, "medium": 25, "high": 45}

    for ind in evidence:
        sev = (ind.get("severity") or "low").lower()
        conf = int(ind.get("confidence", 50) or 50)
        weight = severity_weights.get(sev, 10)
        contrib = weight * (conf / 100.0)
        score += contrib

        level = ind.get("verification_level", "uncertain")
        if level == "verified":
            reasons.append(
                f"Verified {sev} risk: {ind.get('category', 'unknown')} - "
                f"{ind.get('explanation', '')[:90]}"
            )
        elif level == "partial":
            reasons.append(
                f"Partial {sev} indicator: {ind.get('category', 'unknown')}"
            )
        else:
            reasons.append(
                f"Uncertain {sev} indicator: {ind.get('category', 'unknown')}"
            )

    # Company investigation adjustment.
    if company_result:
        consistency = int(company_result.get("consistency_score", 50) or 50)
        if consistency < 40:
            score += 15
            reasons.append("Company details look inconsistent or unverifiable.")
        elif consistency < 60:
            score += 7
            reasons.append("Some company details could not be confirmed.")
        if not company_result.get("website_reachable", True):
            score += 10
            reasons.append("Company website could not be reached.")

    # Matching adjustment: a poor match with high pay is suspicious.
    if matching_result:
        match_score = int(matching_result.get("match_score", 50) or 50)
        if match_score < 30:
            score += 10
            reasons.append("Candidate profile poorly matches the job requirements.")

    score = int(min(max(score, 0), 100))
    band = _band(score)

    return {
        "status": "success",
        "risk_score": score,
        "risk_band": band,
        "reasons": reasons,
        "indicator_count": len(indicators),
        "disclaimer": (
            "This is an advisory risk score, not a fraud declaration. "
            "Please verify independently before applying."
        ),
    }
