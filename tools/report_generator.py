"""PDF report generator for TRUSTLENS AI.

Builds a professional, downloadable PDF report from an analysis result.
"""

from __future__ import annotations

import os
from datetime import datetime

import pymupdf


def generate_pdf_report(report: dict, output_path: str) -> str:
    """Render an analysis report to a PDF file. Returns the output path."""
    doc = pymupdf.open()

    def add_page(title: str | None = None) -> pymupdf.Page:
        page = doc.new_page()
        if title:
            page.insert_text((50, 50), title, fontsize=16, fontname="helv")
        return page

    # ---- Cover / summary page ----
    page = add_page("TRUSTLENS AI - Recruitment Risk Assessment Report")
    y = 80
    page.insert_text((50, y), f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    fontsize=10, fontname="helv")
    y += 20
    page.insert_text((50, y), f"Document: {report.get('file_path', 'N/A')}", fontsize=10)
    y += 30

    risk_score = report.get("risk_score", 0)
    risk_band = report.get("risk_band", "Unknown")
    page.insert_text((50, y), f"Risk Score: {risk_score} / 100", fontsize=14, fontname="helv")
    y += 20
    page.insert_text((50, y), f"Risk Band: {risk_band}", fontsize=12)
    y += 30

    page.insert_text((50, y), "Reasons:", fontsize=12, fontname="helv")
    y += 18
    for reason in report.get("reasons", []) or []:
        page.insert_text((60, y), "- " + reason[:110], fontsize=9)
        y += 14
        if y > 750:
            page = add_page("TRUSTLENS AI - Report (continued)")
            y = 80

    # ---- Indicators ----
    page = add_page("Suspicious Indicators")
    y = 80
    indicators = report.get("indicators", []) or []
    if not indicators:
        page.insert_text((50, y), "No strong scam indicators detected.", fontsize=10)
        y += 20
    for ind in indicators:
        page.insert_text((50, y), f"{ind.get('category', 'Unknown')} - {ind.get('severity', '').title()} "
                                  f"(confidence {ind.get('confidence', 0)}%)", fontsize=11, fontname="helv")
        y += 16
        page.insert_text((60, y), "Evidence: " + str(ind.get("evidence", "—"))[:100], fontsize=9)
        y += 13
        page.insert_text((60, y), "Explanation: " + str(ind.get("explanation", "—"))[:100], fontsize=9)
        y += 13
        page.insert_text((60, y), "Verification: " + str(ind.get("verification_level", "uncertain")).title(),
                        fontsize=9)
        y += 20
        if y > 740:
            page = add_page("Suspicious Indicators (continued)")
            y = 80

    # ---- Company ----
    page = add_page("Company Investigation")
    y = 80
    page.insert_text((50, y), report.get("company_notes", "No company investigation performed."), fontsize=10)
    y += 30

    # ---- Matching ----
    page = add_page("Candidate-Job Matching")
    y = 80
    ms = report.get("match_score")
    page.insert_text((50, y), f"Match Score: {ms} / 100" if ms is not None else "No candidate profile provided.",
                    fontsize=11)
    y += 30

    # ---- Disclaimer ----
    page = add_page("Disclaimer")
    y = 80
    page.insert_text((50, y), report.get("disclaimer", ""), fontsize=10)
    y += 20
    page.insert_text((50, y), "TRUSTLENS AI provides advisory risk assessment only. It does not declare any "
                              "company fraudulent. Always verify independently.", fontsize=10)

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    doc.save(output_path)
    doc.close()
    return output_path
