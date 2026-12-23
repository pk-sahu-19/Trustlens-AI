"""Company Investigation Agent.

Examines publicly available company information (website, domain, contact
details) to identify inconsistencies. Uses lightweight public checks only;
results are treated as unverified leads, not proof.

Deterministic heuristic checks run first (fast). The local Ollama LLM is used
optionally as an enhancement.
"""

from __future__ import annotations

from typing import Any

import re

import requests

from tools.ollama_client import OllamaClient
from tools.text_processor import extract_key_phrases


def _heuristic_investigate(
    company_name: str,
    email: str,
    website: str,
    phone: str,
    document_text: str,
) -> dict[str, Any]:
    red_flags: list[str] = []
    consistency = 70

    # Free email provider -> suspicious for a company.
    if email:
        domain = email.split("@")[-1].lower() if "@" in email else ""
        if domain in {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com"}:
            red_flags.append("Uses a free email domain (" + domain + ") instead of a company domain.")
            consistency -= 25

    # Website reachability (best-effort, short timeout).
    reachable = None
    if website and website not in {"", "Not provided"}:
        url = website if website.startswith("http") else "https://" + website
        try:
            resp = requests.get(url, timeout=6, headers={"User-Agent": "TRUSTLENS-AI/1.0"})
            reachable = resp.status_code < 400
            if not reachable:
                red_flags.append("Company website returned status " + str(resp.status_code) + ".")
                consistency -= 15
        except Exception:
            reachable = False
            red_flags.append("Company website could not be reached.")
            consistency -= 20

    if not phone:
        red_flags.append("No contact phone number provided.")
        consistency -= 10
    if not company_name or company_name in {"", "Not provided"}:
        red_flags.append("Company name not mentioned in the document.")
        consistency -= 15

    consistency = max(0, min(100, consistency))
    notes = ("Company details appear consistent." if consistency >= 70
             else "Some company details could not be confirmed; treat with caution.")

    return {
        "company_name": company_name or "Not mentioned",
        "red_flags": red_flags,
        "consistency_score": consistency,
        "notes": notes,
        "website_reachable": reachable,
        "investigation_basis": "heuristic public checks",
        "source": "heuristic",
    }


class CompanyInvestigationAgent:
    def __init__(self, llm: OllamaClient | None = None, use_llm: bool = False) -> None:
        self.llm = llm or OllamaClient()
        self.use_llm = use_llm

    def investigate(
        self,
        company_name: str = "",
        email: str = "",
        website: str = "",
        phone: str = "",
        document_text: str = "",
    ) -> dict[str, Any]:
        if not company_name:
            phrases = extract_key_phrases(document_text or "")
            company_name = ", ".join(phrases[:5]) if phrases else "Not mentioned"

        result = _heuristic_investigate(company_name, email, website, phone, document_text)

        if self.use_llm:
            try:
                llm_result = self._llm_investigate(company_name, email, website, phone, document_text)
                if llm_result.get("status") == "success":
                    result = llm_result
                    result["source"] = "llm"
            except Exception:
                pass

        return {"status": "success", **result}

    def _llm_investigate(self, company_name, email, website, phone, document_text):
        system = ("You are a company-investigation assistant. Return valid JSON only. "
                  "Schema: {\"company_name\":\"...\",\"website\":\"...\",\"email_domain\":\"...\","
                  "\"red_flags\":[],\"consistency_score\":0-100,\"notes\":\"...\"}")
        prompt = ("Company name: " + company_name + "\nEmail: " + email
                  + "\nWebsite: " + website + "\nPhone: " + phone
                  + "\nDocument excerpt:\n---\n" + (document_text or "")[:1500]
                  + "\n---\nReturn the company-investigation JSON.")
        return self.llm.extract_json(prompt, system=system)
