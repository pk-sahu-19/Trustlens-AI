"""Fraud Detection Agent.

Analyses a job document for recruitment-scam indicators such as requests for
registration fees or payments, unrealistic salary promises, pressure tactics
and misleading descriptions. Returns evidence-backed findings with confidence
scores. Never declares a company fraudulent - only highlights potential risks.

Deterministic heuristic rules run first (fast, always completes). The local
Ollama LLM (Qwen3:4B) is used optionally as an enhancement.
"""

from __future__ import annotations

from typing import Any

import re

from tools.ollama_client import OllamaClient
from tools.text_processor import clean_text, extract_key_phrases

FRAUD_SYSTEM_PROMPT = """You are a fraud-detection assistant for job and internship offers.
Return valid JSON only. Categories: PAYMENT_REQUEST, UNREALISTIC_PAY, PRESSURE_TACTICS, MISLEADING_DESCRIPTION, FAKE_COMPANY_INFO, QUALIFICATION_MISMATCH.
Only flag what is present. Quote exact evidence. Confidence 0-100. Never declare fraud.
Schema: {"indicators":[{"category":"...","severity":"low|medium|high","confidence":0-100,"evidence":"quote","explanation":"..."}],"summary":"...","needs_verification":true|false}
"""


def _heuristic_indicators(text: str) -> list[dict[str, Any]]:
    indicators: list[dict[str, Any]] = []
    severity_conf = {"high": 85, "medium": 65, "low": 45}

    rules = {
        "PAYMENT_REQUEST": [
            (r"(registration|processing|joining|training|security)\s+fee", "high"),
            (r"(pay|transfer|deposit)\s+(rs|₹|inr|\$|usd)\s?[\d,]+", "high"),
            (r"(fee|payment|charge)\s+(of|is|rs|₹)", "medium"),
        ],
        "PRESSURE_TACTICS": [
            (r"(within|in)\s+\d+\s*(hour|hr)", "high"),
            (r"(act now|immediately|urgent|asap)", "high"),
            (r"(limited\s+slots|offer will be cancelled|expire)", "medium"),
        ],
        "UNREALISTIC_PAY": [
            (r"\b\d{2},\s?000\s*(per\s+month|/month)\b", "medium"),
            (r"\b\d+\s*(lakh|lakhs|million)\b", "medium"),
        ],
        "FAKE_COMPANY_INFO": [
            (r"@(gmail|yahoo|outlook|hotmail|rediffmail)\.com", "medium"),
        ],
        "MISLEADING_DESCRIPTION": [
            (r"(data entry|simple work|easy money|no experience required)", "low"),
        ],
    }

    for category, pats in rules.items():
            for pattern, severity in pats:
                m = re.search(pattern, text, re.IGNORECASE)
                if not m:
                    continue
                # Skip negated contexts (e.g. "no payment is required").
                s = max(0, m.start() - 60)
                e = min(len(text), m.end() + 60)
                ctx = text[s:e].lower()
                if re.search(r"\b(no|not|without|none of|free of charge)\b", ctx):
                    continue
                start = max(0, m.start() - 50)
                end = min(len(text), m.end() + 50)
                indicators.append({
                    "category": category,
                    "severity": severity,
                    "confidence": severity_conf[severity],
                    "evidence": text[start:end].strip().replace("\n", " "),
                    "explanation": f"Heuristic match for {category.lower()}.",
                    "source": "heuristic",
                })
                break
    return indicators


class FraudDetectionAgent:
    def __init__(self, llm: OllamaClient | None = None, use_llm: bool = False) -> None:
        self.llm = llm or OllamaClient()
        self.use_llm = use_llm

    def analyse(self, document_text: str) -> dict[str, Any]:
        text = clean_text(document_text)
        if not text:
            return {
                "status": "error",
                "message": "No readable text to analyse.",
                "indicators": [],
                "summary": "",
                "needs_verification": False,
            }

        indicators = _heuristic_indicators(text)

        if self.use_llm:
            try:
                llm_inds = self._llm_indicators(text)
                seen = {i.get("category") for i in indicators}
                for ind in llm_inds:
                    if ind.get("category") not in seen:
                        indicators.append(ind)
                        seen.add(ind.get("category"))
            except Exception:
                pass

        summary = self._summarise(indicators) if indicators else ""
        return {
            "status": "success",
            "indicators": indicators,
            "indicator_count": len(indicators),
            "summary": summary,
            "needs_verification": len(indicators) > 0,
            "key_phrases": extract_key_phrases(text)[:30],
        }

    def _llm_indicators(self, text: str) -> list[dict[str, Any]]:
        from tools.text_processor import chunk_text

        indicators: list[dict[str, Any]] = []
        prompt = (
            "Document excerpt:\n---\n"
            + text[:2500]
            + "\n---\nNotable phrases: "
            + ", ".join(extract_key_phrases(text)[:12])
            + "\n\nReturn the fraud-indicator JSON."
        )
        result = self.llm.extract_json(prompt, system=FRAUD_SYSTEM_PROMPT)
        if result.get("_parse_error"):
            return indicators
        for ind in result.get("indicators", []):
            ind["source"] = "llm"
            indicators.append(ind)
        return indicators

    @staticmethod
    def _summarise(indicators: list[dict[str, Any]]) -> str:
        high = [i for i in indicators if i.get("severity") == "high"]
        cats = ", ".join(sorted({i.get("category", "") for i in indicators}))
        if high:
            return f"Found {len(indicators)} potential scam indicator(s) ({len(high)} high severity): {cats}. Treat with caution and verify independently."
        return f"Found {len(indicators)} potential indicator(s): {cats}. Review the evidence before applying."
