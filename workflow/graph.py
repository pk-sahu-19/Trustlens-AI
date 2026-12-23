"""Multi-agent workflow orchestration for TRUSTLENS AI.

Runs the pipeline as a reliable sequential sequence of agent nodes:
  document extraction -> fraud detection -> company investigation ->
  candidate matching -> evidence verification -> risk assessment -> report.
"""

from __future__ import annotations

from typing import Any

from agents.document_agent import analyse_document
from agents.fraud_detection_agent import FraudDetectionAgent
from agents.company_investigation_agent import CompanyInvestigationAgent
from agents.matching_agent import MatchingAgent
from agents.evidence_verification_agent import EvidenceVerificationAgent
from agents.risk_assessment_agent import assess
from workflow.state import TrustLensState
from tools.ollama_client import OllamaClient


class TrustLensWorkflow:
    def __init__(self, llm: OllamaClient | None = None) -> None:
        self.llm = llm or OllamaClient()
        self.fraud_agent = FraudDetectionAgent(self.llm)
        self.company_agent = CompanyInvestigationAgent(self.llm)
        self.matching_agent = MatchingAgent(self.llm)
        self.evidence_agent = EvidenceVerificationAgent()

    def _extract_document(self, state: TrustLensState) -> TrustLensState:
        file_path = state.get("file_path")
        if not file_path:
            state["error"] = "No file path provided."
            return state
        result = analyse_document(file_path)
        if result.get("status") == "error":
            state["error"] = result.get("message", "Extraction failed.")
        else:
            state["document_text"] = result.get("document_text", "")
        return state

    def _detect_fraud(self, state: TrustLensState) -> TrustLensState:
        state["fraud_result"] = self.fraud_agent.analyse(state.get("document_text", ""))
        return state

    def _investigate_company(self, state: TrustLensState) -> TrustLensState:
        state["company_result"] = self.company_agent.investigate(
            company_name=state.get("company_name", ""),
            email=state.get("email", ""),
            website=state.get("website", ""),
            phone=state.get("phone", ""),
            document_text=state.get("document_text", ""),
        )
        return state

    def _match_candidate(self, state: TrustLensState) -> TrustLensState:
        state["matching_result"] = self.matching_agent.match(
            candidate_profile=state.get("candidate_profile", ""),
            job_description=state.get("job_description", ""),
        )
        return state

    def _verify_evidence(self, state: TrustLensState) -> TrustLensState:
        fraud_result = state.get("fraud_result") or {}
        indicators = fraud_result.get("indicators", [])
        state["evidence_result"] = self.evidence_agent.verify(
            indicators, state.get("document_text", "")
        )
        return state

    def _assess_risk(self, state: TrustLensState) -> TrustLensState:
        state["risk_result"] = assess(
            fraud_result=state.get("fraud_result") or {},
            company_result=state.get("company_result"),
            matching_result=state.get("matching_result"),
            evidence_result=state.get("evidence_result"),
        )
        return state

    def _build_report(self, state: TrustLensState) -> TrustLensState:
        fraud_result = state.get("fraud_result") or {}
        company_result = state.get("company_result") or {}
        matching_result = state.get("matching_result") or {}
        evidence_result = state.get("evidence_result") or {}
        risk_result = state.get("risk_result") or {}

        state["final_report"] = {
            "file_path": state.get("file_path"),
            "risk_score": risk_result.get("risk_score", 0),
            "risk_band": risk_result.get("risk_band", "Unknown"),
            "reasons": risk_result.get("reasons", []),
            "indicators": evidence_result.get("indicators", []),
            "evidence_counts": evidence_result.get("counts", {}),
            "company_notes": company_result.get("notes", ""),
            "website_reachable": company_result.get("website_reachable"),
            "match_score": matching_result.get("match_score"),
            "disclaimer": risk_result.get("disclaimer", ""),
            "error": state.get("error"),
        }
        return state

    def run(self, state: TrustLensState) -> TrustLensState:
        if state.get("error"):
            return state
        state = self._extract_document(state)
        if state.get("error"):
            return state
        state = self._detect_fraud(state)
        state = self._investigate_company(state)
        state = self._match_candidate(state)
        state = self._verify_evidence(state)
        state = self._assess_risk(state)
        state = self._build_report(state)
        return state


def build_workflow(llm: OllamaClient | None = None) -> TrustLensWorkflow:
    return TrustLensWorkflow(llm)


def run_workflow(
    file_path: str,
    candidate_profile: str = "",
    job_description: str = "",
    company_name: str = "",
    email: str = "",
    website: str = "",
    phone: str = "",
    llm: OllamaClient | None = None,
) -> dict[str, Any]:
    workflow = build_workflow(llm)
    initial_state = TrustLensState(
        file_path=file_path,
        candidate_profile=candidate_profile,
        job_description=job_description,
        company_name=company_name,
        email=email,
        website=website,
        phone=phone,
    )
    final_state = workflow.run(initial_state)
    return final_state.get("final_report", {"error": final_state.get("error")})
