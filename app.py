"""TRUSTLENS AI - Streamlit frontend.

Privacy-first platform for analysing job/internship offers. All LLM processing
runs on a locally hosted Ollama model (Qwen3:4B). Heuristics provide fast,
deterministic detection so the app works even without Ollama.
"""

from __future__ import annotations

import io
import os
import tempfile
import json
from datetime import datetime

import streamlit as st

from tools.ollama_client import OllamaClient
from utils.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from workflow.graph import run_workflow
from agents.document_agent import analyse_document
from agents.matching_agent import MatchingAgent
from database.analytics import log_analysis, get_stats
from tools.report_generator import generate_pdf_report
from tools.highlighter import highlight_evidence

st.set_page_config(page_title="TRUSTLENS AI", page_icon="🔍", layout="wide")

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
if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""
if "match_result" not in st.session_state:
    st.session_state.match_result = None

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_analyze, tab_resume, tab_dashboard = st.tabs(
    ["🔍 Analyze Offer", "📄 Resume Match", "📊 Dashboard"]
)

# =====================================================================
# TAB 1: Analyze Offer
# =====================================================================
with tab_analyze:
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
            email = st.text_input("Contact email *")
        with col2:
            website = st.text_input("Company website *")
            phone = st.text_input("Contact phone *")
        with col3:
            job_description = st.text_area(
                "Job description (paste if different from PDF)",
                placeholder="Paste the JD text here...",
                height=120,
            )

        submitted = st.form_submit_button("Analyse opportunity", type="primary")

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

        os.makedirs("data/uploads", exist_ok=True)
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

        if report.get("error"):
            st.error(report["error"])
        else:
            log_analysis(report)
            st.session_state.report = report
            st.session_state.document_text = extraction.get("document_text", "")

    report = st.session_state.report
    if report:
        # ---- Risk assessment ----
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

        # ---- Suspicious indicators ----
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

        # ---- Highlighted evidence in document (Explainable AI) ----
        st.divider()
        st.subheader("Highlighted Evidence in Document")
        doc_text = st.session_state.get("document_text", "")
        if doc_text and indicators:
            highlighted = highlight_evidence(doc_text, indicators)
            st.markdown(highlighted, unsafe_allow_html=True)
        else:
            st.write("No document text or indicators to highlight.")

        # ---- Company investigation ----
        st.divider()
        st.subheader("🏢 Company Investigation")
        st.write(report.get("company_notes", "No company investigation performed."))

        # ---- Candidate-job matching ----
        st.divider()
        st.subheader("🎯 Candidate-Job Matching")
        match_score = report.get("match_score")
        if match_score is not None:
            st.metric("Match Score", f"{match_score} / 100")
        else:
            st.write("No candidate profile provided.")

        # ---- Export: JSON + PDF ----
        st.divider()
        st.subheader("💾 Export Report")
        col_a, col_b = st.columns(2)
        with col_a:
            report_json = json.dumps(report, indent=2, default=str)
            st.download_button(
                "Download JSON report",
                data=report_json,
                file_name=f"trustlens_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
            )
        with col_b:
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    pdf_path = tmp.name
                generate_pdf_report(report, pdf_path)
                with open(pdf_path, "rb") as f:
                    pdf_bytes = f.read()
                os.remove(pdf_path)
                st.download_button(
                    "Download PDF report",
                    data=pdf_bytes,
                    file_name=f"trustlens_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                    mime="application/pdf",
                )
            except Exception as exc:  # noqa: BLE001
                st.error(f"PDF generation failed: {exc}")

        st.divider()
        st.subheader("⚠️ Important Disclaimer")
        st.warning(
            "TRUSTLENS AI highlights potential risks and uncertainty - it does not "
            "declare any company fraudulent. Always verify independently before "
            "applying or paying any money."
        )

# =====================================================================
# TAB 2: Resume Match
# =====================================================================
with tab_resume:
    st.subheader("📄 AI-Powered Resume & Job Matching")
    st.write("Upload your resume (PDF) and a job description to get a compatibility score.")

    resume_file = st.file_uploader("Upload your resume (PDF)", type=["pdf"], key="resume_uploader")
    if resume_file is not None:
        os.makedirs("data/uploads", exist_ok=True)
        resume_path = os.path.join("data/uploads", "resume_" + resume_file.name)
        with open(resume_path, "wb") as f:
            f.write(resume_file.getbuffer())
        res = analyse_document(resume_path)
        if res.get("status") == "success":
            st.session_state.resume_text = res.get("document_text", "")
            st.success("Resume extracted successfully.")
        else:
            st.error(res.get("message", "Failed to extract resume."))

    resume_text = st.session_state.resume_text
    if resume_text:
        with st.expander("Extracted resume text"):
            st.text(resume_text[:1500])

    jd_text = st.text_area(
        "Job description",
        placeholder="Paste the job description here...",
        height=200,
        key="resume_jd",
    )

    if st.button("Compute match", type="primary"):
        if not resume_text.strip():
            st.error("Please upload a resume first.")
        elif not jd_text.strip():
            st.error("Please provide a job description.")
        else:
            client = OllamaClient(base_url=ollama_url, model=ollama_model)
            agent = MatchingAgent(client)
            result = agent.match(resume_text, jd_text)
            st.session_state.match_result = result

    mr = st.session_state.match_result
    if mr and mr.get("status") == "success":
        st.divider()
        st.metric("Compatibility Score", f"{mr.get('match_score', 0)} / 100")
        st.progress(mr.get("match_score", 0) / 100.0)

        col_a, col_b = st.columns(2)
        with col_a:
            st.write("**Matched skills:**")
            for s in mr.get("matched_skills", []) or []:
                st.write("• " + s)
            if not mr.get("matched_skills"):
                st.write("None detected.")
        with col_b:
            st.write("**Missing skills:**")
            for s in mr.get("missing_skills", []) or []:
                st.write("• " + s)
            if not mr.get("missing_skills"):
                st.write("None.")

        st.write("**Experience gap:** " + mr.get("experience_gap", "—"))
        st.write("**Education gap:** " + mr.get("education_gap", "—"))
        st.write("**Recommendation:** " + mr.get("recommendation", "—"))

        st.divider()
        st.subheader("💾 Export Match Report")
        import json as _json
        from datetime import datetime as _dt
        match_json = _json.dumps(mr, indent=2, default=str)
        st.download_button(
            "Download match report (JSON)",
            data=match_json,
            file_name=f"trustlens_match_{_dt.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
        )

# =====================================================================
# TAB 3: Dashboard
# =====================================================================
with tab_dashboard:
    st.subheader("📊 Fraud Analytics Dashboard")
    stats = get_stats()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Analyses", stats["total"])
    c2.metric("Avg Risk Score", stats["avg_risk"])
    c3.metric("Avg Match Score", stats["avg_match"] if stats["avg_match"] is not None else "—")
    high = stats["bands"].get("High", 0)
    c4.metric("High-Risk Offers", high)

    if stats["total"] == 0:
        st.info("No analyses yet. Run an analysis in the 'Analyze Offer' tab to populate the dashboard.")
    else:
        st.divider()
        col1, col2 = st.columns(2)

        with col1:
            st.write("**Risk band distribution**")
            import pandas as pd
            band_df = pd.DataFrame(
                {"count": [stats["bands"].get(b, 0) for b in ["Low", "Medium", "High"]]},
                index=["Low", "Medium", "High"],
            )
            st.bar_chart(band_df)

        with col2:
            st.write("**Frequently detected indicators**")
            if stats["categories"]:
                cat_df = pd.DataFrame(
                    {"count": list(stats["categories"].values())},
                    index=list(stats["categories"].keys()),
                )
                st.bar_chart(cat_df)
            else:
                st.write("No indicators recorded.")

        st.divider()
        st.write("**Recent analyses**")
        import pandas as pd
        if stats["records"]:
            rdf = pd.DataFrame(stats["records"])
            st.dataframe(rdf[["timestamp", "risk_score", "risk_band", "indicator_count", "match_score"]],
                         use_container_width=True)
