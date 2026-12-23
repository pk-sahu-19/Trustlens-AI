"""Shared state for the TRUSTLENS AI multi-agent workflow."""

from __future__ import annotations

from typing import Any


class TrustLensState(dict):
    """Workflow state carried between agents.

    Keys:
      file_path, document_text, candidate_profile, job_description,
      company_name, email, website, phone,
      fraud_result, company_result, matching_result,
      evidence_result, risk_result, final_report, error
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__()
        defaults = {
            "file_path": None,
            "document_text": "",
            "candidate_profile": "",
            "job_description": "",
            "company_name": "",
            "email": "",
            "website": "",
            "phone": "",
            "fraud_result": None,
            "company_result": None,
            "matching_result": None,
            "evidence_result": None,
            "risk_result": None,
            "final_report": None,
            "error": None,
        }
        defaults.update(kwargs)
        self.update(defaults)
