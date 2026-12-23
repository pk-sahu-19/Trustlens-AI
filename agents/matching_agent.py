"""Matching Agent.

Compares a candidate's skills and qualifications with a job's requirements,
producing a match score and gap analysis. Purely advisory.

Deterministic heuristic skill/education matching runs first (fast). The local
Ollama LLM is used optionally as an enhancement.
"""

from __future__ import annotations

from typing import Any

import re

from tools.ollama_client import OllamaClient
from tools.text_processor import clean_text


def _tokenise(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z][a-zA-Z\+\.\#\-]{2,}", text.lower()))


def _heuristic_match(candidate_profile: str, job_description: str) -> dict[str, Any]:
    cand_tokens = _tokenise(candidate_profile)
    job_tokens = _tokenise(job_description)

    # Common skill keywords to look for.
    skill_keywords = [
        "python", "java", "sql", "javascript", "react", "node", "c++", "c#",
        "html", "css", "django", "flask", "aws", "azure", "git", "docker",
        "kubernetes", "machine learning", "data analysis", "excel", "communication",
        "leadership", "project management", "backend", "frontend", "full stack",
    ]
    cand_skills = {s for s in skill_keywords if s in candidate_profile.lower()}
    job_skills = {s for s in skill_keywords if s in job_description.lower()}

    matched = sorted(cand_skills & job_skills)
    missing = sorted(job_skills - cand_skills)

    overlap = len(cand_tokens & job_tokens)
    job_len = max(len(job_tokens), 1)
    base = int(min(100, (overlap / job_len) * 100 + 20))
    if matched:
        base = min(100, base + len(matched) * 15)
    if missing:
        base = max(10, base - len(missing) * 10)

    return {
        "match_score": base,
        "matched_skills": matched,
        "missing_skills": missing,
        "experience_gap": "Heuristic: review experience requirements manually.",
        "education_gap": "Heuristic: review education requirements manually.",
        "recommendation": ("Highlight matched skills; consider upskilling in: "
                           + ", ".join(missing[:3]) if missing else "Profile aligns well."),
        "verification_suggested": bool(missing),
        "source": "heuristic",
    }


class MatchingAgent:
    def __init__(self, llm: OllamaClient | None = None, use_llm: bool = False) -> None:
        self.llm = llm or OllamaClient()
        self.use_llm = use_llm

    def match(
        self,
        candidate_profile: str,
        job_description: str,
    ) -> dict[str, Any]:
        candidate_profile = clean_text(candidate_profile)
        job_description = clean_text(job_description)

        if not candidate_profile or not job_description:
            return {
                "status": "error",
                "message": "Both candidate profile and job description are required.",
                "match_score": 0,
            }

        result = _heuristic_match(candidate_profile, job_description)

        if self.use_llm:
            try:
                llm_result = self._llm_match(candidate_profile, job_description)
                if llm_result.get("status") == "success":
                    result = llm_result
                    result["source"] = "llm"
            except Exception:
                pass

        return {"status": "success", **result}

    def _llm_match(self, candidate_profile: str, job_description: str) -> dict[str, Any]:
        system = ("You are a candidate-job matching assistant. Return valid JSON only. "
                  "Schema: {\"match_score\":0-100,\"matched_skills\":[],\"missing_skills\":[],"
                  "\"experience_gap\":\"...\",\"education_gap\":\"...\",\"recommendation\":\"...\","
                  "\"verification_suggested\":true|false}")
        prompt = ("CANDIDATE PROFILE:\n---\n" + candidate_profile[:1500]
                  + "\n---\nJOB DESCRIPTION:\n---\n" + job_description[:1500]
                  + "\n---\nReturn the matching JSON.")
        return self.llm.extract_json(prompt, system=system)
