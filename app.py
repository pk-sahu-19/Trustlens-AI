"""TRUSTLENS AI - Streamlit frontend.

Privacy-first platform for analysing job/internship offers. All LLM processing
runs on a locally hosted Ollama model (Qwen3:4B).
"""

from __future__ import annotations

import json
import os
from datetime import datetime

import streamlit as st

from tools.ollama_client import OllamaClient
from utils.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    RISK_LOW_THRESHOLD,
    RISK_MEDIUM_THRESHOLD,
)
from workflow.graph import run_workflow
from agents.document_agent import analyse_document

st.set_page_config(page_title="TRUSTLENS AI", page_icon="🔍", layout="wide")

st.markdown(
    """
    <style>
    /* Professional gradient background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
        color: #e2e8f0;
    }
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        border-right: 1px solid #334155;
    }
    /* Main container card effect */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    /* Headers */
    h1, h2, h3 {
        color: #f1f5f9 !important;
        font-weight: 600;
        letter-spacing: -0.02em;
    }
    h1 {
        background: linear-gradient(90deg, #60a5fa, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #2563eb, #7c3aed);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4);
    }
    /* Inputs */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background-color: #1e293b;
        color: #e2e8f0;
        border: 1px solid #334155;
        border-radius: 8px;
    }
    /* File uploader */
    section[data-testid="stFileUploader"] {
        background-color: #1e293b;
        border: 1px dashed #475569;
        border-radius: 8px;
        padding: 1rem;
    }
    /* Metrics */
    [data-testid="stMetricValue"] {
        color: #60a5fa;
        font-weight: 700;
    }
    /* Dividers */
    hr {
        border-color: #334155;
    }
    /* Progress bar */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #2563eb, #7c3aed);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🔍 TRUSTLENS AI")
st.caption("Privacy-first scam detection for job and internship offers")

# ---------------------------------------------------------------------------
# Sidebar: configuration
# ---------------------------------------------------------------------------
st.sidebar.header("Configuration")
ollama_url = st.sidebar.text_input("Ollama base URL", value=OLLAMA_BASE_URL)
ollama_model = st.sidebar.text_input("Ollama model", value=OLLAMA_MODEL)

if st.sidebar.button("Check Ollama connection"):
    try:
        client = OllamaClient(base_url=ollama_url, model=ollama_model)
        ok = client.is_available()
        st.sidebar.success("Ollama reachable + model available" if ok else "Model not found")
    except Exception as exc:  # noqa: BLE001
        st.sidebar.error(f"Connection failed: {exc}")

st.divider()

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "report" not in st.session_state:
    st.session_state.report = None

# ---------------------------------------------------------------------------
# Input form
# ---------------------------------------------------------------------------
with st.form("analyse_form"):
    st.subheader("1. Upload recruitment document (PDF)")
    uploaded = st.file_uploader("Upload a PDF job description / offer letter", type=["pdf"])

    st.subheader("2. Candidate profile")
    candidate_profile = st.text_area(
        "Your skills, education and experience",
        placeholder="e.g. B.Tech Computer Science, Python, Java, 1 year internship experience...",
        height=120,
    )

    st.subheader("3. Company details")
    col1, col2, col3 = st.columns(3)
    with col1:
        company_name = st.text_input("Company name")
        email = st.text_input("Contact email")
    with col2:
        website = st.text_input("Company website")
        phone = st.text_input("Contact phone")
    with col3:
        job_description = st.text_area(
            "Job description (paste if different from PDF)",
            placeholder="Paste the JD text here...",
            height=120,
        )

    submitted = st.form_submit_button("Analyse opportunity", type="primary")

# ---------------------------------------------------------------------------
def _ensure_dir(path: str) -> None:
    """Ensure `path` exists as a directory (removing it if it is a file)."""
    if os.path.isfile(path):
        os.remove(path)
    os.makedirs(path, exist_ok=True)


# ---------------------------------------------------------------------------
# Run analysis
# ---------------------------------------------------------------------------
if submitted:
    if not uploaded:
        st.error("Please upload a PDF document first.")
        st.stop()

    if not candidate_profile.strip() or not job_description.strip():
        st.error("Candidate profile and Job description are required.")
        st.stop()

    if not company_name.strip():
        st.error("Company name is required.")
        st.stop()

    _ensure_dir("data/uploads")
    file_path = os.path.join("data/uploads", uploaded.name)
    with open(file_path, "wb") as f:
        f.write(uploaded.getbuffer())

    client = OllamaClient(base_url=ollama_url, model=ollama_model)

    with st.status("Running multi-agent analysis...", expanded=True) as status:
        st.write("Extracting text from PDF...")
        extraction = analyse_document(file_path)
        if extraction.get("status") == "error":
            st.error(extraction.get("message", "Extraction failed."))
            st.stop()
        st.write("✓ Text extracted")

        st.write("Running fraud detection, investigation, matching, evidence & risk agents...")
        report = run_workflow(
            file_path=file_path,
            candidate_profile=candidate_profile,
            job_description=job_description,
            company_name=company_name,
            email=email,
            website=website,
            phone=phone,
            llm=client,
        )
        status.update(label="Analysis complete", state="complete")

    st.session_state.report = report

# ---------------------------------------------------------------------------
# Display report
# ---------------------------------------------------------------------------
report = st.session_state.report
if report:
    if report.get("error"):
        st.error(report["error"])

    st.divider()
    st.subheader("📊 Risk Assessment")

    risk_score = report.get("risk_score", 0)
    risk_band = report.get("risk_band", "Unknown")

    band_color = {"Low": "green", "Medium": "orange", "High": "red"}.get(risk_band, "gray")
    st.metric("Risk Score", f"{risk_score} / 100")
    st.markdown(f"**Risk band:** :{band_color}[{risk_band}]")
    st.progress(risk_score / 100.0)

    st.write("**Reasons:**")
    for reason in report.get("reasons", []) or []:
        st.write("• " + reason)

    st.info(report.get("disclaimer", ""))

    st.divider()
    st.subheader("🚩 Suspicious Indicators")
    indicators = report.get("indicators", []) or []
    if indicators:
        for ind in indicators:
            with st.expander(
                f"{ind.get('category', 'Unknown')} - {ind.get('severity', '').title()} "
                f"(confidence {ind.get('confidence', 0)}%)"
            ):
                st.write("**Evidence:** " + ind.get("evidence", "—"))
                st.write("**Explanation:** " + ind.get("explanation", "—"))
                st.write("**Verification:** " + ind.get("verification_level", "uncertain").title())
    else:
        st.write("No strong scam indicators detected.")

    counts = report.get("evidence_counts", {}) or {}
    if counts:
        st.caption(
            f"Evidence: {counts.get('verified', 0)} verified, "
            f"{counts.get('partial', 0)} partial, {counts.get('uncertain', 0)} uncertain"
        )

    st.divider()
    st.subheader("🏢 Company Investigation")
    st.write(report.get("company_notes", "No company investigation performed."))

    st.divider()
    st.subheader("🎯 Candidate-Job Matching")
    match_score = report.get("match_score")
    if match_score is not None:
        st.metric("Match Score", f"{match_score} / 100")
    else:
        st.write("No candidate profile provided.")

    st.divider()
    st.subheader("⚠️ Important Disclaimer")
    st.warning(
        "TRUSTLENS AI highlights potential risks and uncertainty - it does not "
        "declare any company fraudulent. Always verify independently before "
        "applying or paying any money."
    )

    # -------------------------------------------------------------------
    # Export report
    # -------------------------------------------------------------------
    st.divider()
    st.subheader("💾 Export Report")
    report_json = json.dumps(report, indent=2, default=str)
    st.download_button(
        "Download JSON report",
        data=report_json,
        file_name=f"trustlens_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json",
    )
