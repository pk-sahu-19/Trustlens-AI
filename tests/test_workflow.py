"""Tests for the TRUSTLENS AI workflow and document agent."""

from __future__ import annotations

import os
import unittest
from unittest.mock import MagicMock, patch

from agents.document_agent import analyse_document
from workflow.graph import run_workflow, build_workflow
from workflow.state import TrustLensState


class TestDocumentAgent(unittest.TestCase):
    def test_extract_sample_pdf(self):
        path = "data/sample_documents/scam_offer.pdf"
        self.assertTrue(os.path.exists(path), "sample PDF missing")
        result = analyse_document(path)
        self.assertEqual(result["status"], "success")
        self.assertIn("data entry", result["document_text"].lower())


class TestWorkflowState(unittest.TestCase):
    def test_state_defaults(self):
        state = TrustLensState()
        self.assertEqual(state["document_text"], "")
        self.assertIsNone(state["error"])

    def test_state_custom(self):
        state = TrustLensState(file_path="x.pdf", document_text="hello")
        self.assertEqual(state["file_path"], "x.pdf")


class TestWorkflow(unittest.TestCase):
    @patch("workflow.graph.build_workflow")
    def test_run_workflow_error_propagates(self, mock_build):
        mock_app = MagicMock()
        mock_app.run.return_value = {"final_report": {"error": "boom"}}
        mock_build.return_value = mock_app
        report = run_workflow("x.pdf")
        self.assertEqual(report["error"], "boom")


if __name__ == "__main__":
    unittest.main()
