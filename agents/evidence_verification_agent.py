"""Evidence Verification Agent.

Evaluates the strength and reliability of evidence supporting each fraud
indicator. Distinguishes verified information (direct quotes from the
document) from uncertain claims, so users see what is solid vs speculative.
"""

from __future__ import annotations

from typing import Any


class EvidenceVerificationAgent:
    def verify(self, indicators: list[dict[str, Any]], document_text: str) -> dict[str, Any]:
        """Attach a verification level to each indicator based on source strength."""
        verified_indicators: list[dict[str, Any]] = []

        for indicator in indicators:
            evidence = indicator.get("evidence", "")
            category = indicator.get("category", "")

            verification_level = "uncertain"
            basis = "No direct evidence found in document."

            if evidence and evidence.strip():
                # Direct quote present in the document -> strong evidence.
                norm_doc = document_text.replace("\n", " ")
                norm_ev = evidence.replace("\n", " ")
                if norm_ev in norm_doc:
                    verification_level = "verified"
                    basis = "Directly quoted from the uploaded document."
                else:
                    verification_level = "partial"
                    basis = "Paraphrased from document; wording may differ."

            verified_indicators.append({
                **indicator,
                "verification_level": verification_level,
                "verification_basis": basis,
            })

        verified_count = sum(
            1 for i in verified_indicators if i["verification_level"] == "verified"
        )
        partial_count = sum(
            1 for i in verified_indicators if i["verification_level"] == "partial"
        )
        uncertain_count = sum(
            1 for i in verified_indicators if i["verification_level"] == "uncertain"
        )

        return {
            "status": "success",
            "indicators": verified_indicators,
            "counts": {
                "verified": verified_count,
                "partial": partial_count,
                "uncertain": uncertain_count,
                "total": len(verified_indicators),
            },
            "conclusion": (
                f"{verified_count} of {len(verified_indicators)} indicators are "
                "directly supported by document text."
            ),
        }
