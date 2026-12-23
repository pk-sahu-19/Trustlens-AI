"""Tests for TRUSTLENS AI agents."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from tools.text_processor import clean_text, chunk_text, extract_key_phrases
from agents.fraud_detection_agent import FraudDetectionAgent
from agents.evidence_verification_agent import EvidenceVerificationAgent
from agents.risk_assessment_agent import assess
from agents.matching_agent import MatchingAgent


class TestTextProcessor(unittest.TestCase):
    def test_clean_text(self):
        self.assertEqual(clean_text("  hello   world  \n\n\n  "), "hello world")

    def test_chunk_text_short(self):
        self.assertEqual(chunk_text("short"), ["short"])

    def test_chunk_text_long(self):
        text = "a" * 1000
        chunks = chunk_text(text, max_chars=300, overlap=50)
        self.assertGreater(len(chunks), 1)

    def test_extract_key_phrases(self):
        text = "Contact hr@gmail.com or pay Rs 2,000 to +91 99999 99999"
        phrases = extract_key_phrases(text)
        self.assertIn("hr@gmail.com", phrases)


class TestFraudDetectionAgent(unittest.TestCase):
    def test_analyse_empty(self):
        agent = FraudDetectionAgent()
        result = agent.analyse("")
        self.assertEqual(result["status"], "error")

    def test_analyse_returns_structure(self):
        agent = FraudDetectionAgent()
        mock_llm = MagicMock()
        mock_llm.extract_json.return_value = {
            "indicators": [
                {
                    "category": "PAYMENT_REQUEST",
                    "severity": "high",
                    "confidence": 90,
                    "evidence": "pay Rs 2,000",
                    "explanation": "registration fee requested",
                }
            ],
            "summary": "payment requested",
        }
        agent.llm = mock_llm
        result = agent.analyse("please pay Rs 2,000 registration fee")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["indicator_count"], 1)
        self.assertEqual(result["indicators"][0]["category"], "PAYMENT_REQUEST")


class TestEvidenceVerification(unittest.TestCase):
    def test_verify_marks_quoted(self):
        agent = EvidenceVerificationAgent()
        indicators = [
            {
                "category": "PAYMENT_REQUEST",
                "severity": "high",
                "confidence": 90,
                "evidence": "pay Rs 2,000",
                "explanation": "fee",
            }
        ]
        result = agent.verify(indicators, "please pay Rs 2,000 now")
        self.assertEqual(result["indicators"][0]["verification_level"], "verified")
        self.assertEqual(result["counts"]["verified"], 1)


class TestRiskAssessment(unittest.TestCase):
    def test_assess_score(self):
        fraud = {
            "indicators": [
                {"category": "PAYMENT_REQUEST", "severity": "high", "confidence": 100}
            ]
        }
        evidence = {
            "indicators": [
                {
                    **fraud["indicators"][0],
                    "verification_level": "verified",
                }
            ]
        }
        result = assess(fraud_result=fraud, evidence_result=evidence)
        self.assertIn("risk_score", result)
        self.assertIn("risk_band", result)
        self.assertIn("reasons", result)
        self.assertGreaterEqual(result["risk_score"], 0)
        self.assertLessEqual(result["risk_score"], 100)

    def test_band_labels(self):
        self.assertEqual(assess(fraud_result={"indicators": []})["risk_band"], "Low")


class TestMatchingAgent(unittest.TestCase):
    def test_match_empty(self):
        agent = MatchingAgent()
        result = agent.match("", "job desc")
        self.assertEqual(result["status"], "error")


if __name__ == "__main__":
    unittest.main()
