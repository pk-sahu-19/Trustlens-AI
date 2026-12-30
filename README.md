# TRUSTLENS AI

**Privacy-first, multi-agent AI system for detecting potential fraudulent job and internship offers.**

> *"To develop a privacy-first, multi-agent AI system that detects potential job and internship scams through intelligent document analysis, company investigation, evidence verification, and explainable risk assessment."*

TRUSTLENS AI helps job seekers and students evaluate recruitment opportunities by analyzing job descriptions, offer letters, company information, and recruitment-related documents. It highlights **potential risks**, **available evidence**, and **uncertainty** so users can make informed decisions — it does **not** automatically declare a company fraudulent.

---

## Why TRUSTLENS AI

Job scams are designed to look legitimate. TRUSTLENS AI cross-checks what a document *claims* against established scam indicators and available evidence, and produces a clear, explainable risk score.

**Specific objectives:**
- **Document analysis** — extract and analyze text from uploaded PDF documents.
- **Fraud detection** — identify suspicious patterns (fees, unrealistic pay, pressure tactics, misleading descriptions, fake company info, qualification mismatches).
- **Company investigation** — examine company details (email domain, website reachability) for inconsistencies.
- **Candidate matching** — compare candidate skills/qualifications with job requirements.
- **Evidence verification** — distinguish direct, paraphrased, and uncertain claims.
- **Risk assessment** — generate an understandable, explainable risk score.
- **Privacy protection** — use a locally hosted LLM (Ollama + Qwen3) so sensitive documents do not need to be sent to external AI services.
- **Decision support** — help candidates make informed decisions before applying or accepting offers.

---

## Features

- 📄 **PDF extraction** with PyMuPDF (text per page).
- 🤖 **Multiple specialized agents** working in sequence.
- 🔍 **Scam indicator detection** with evidence quotes, severity, and confidence.
- 🏢 **Company checks** (email domain, website reachability).
- 🎯 **Candidate–job match score** and gap analysis.
- ✅ **Evidence verification** (verified / partial / uncertain).
- 📊 **Explainable risk score** (0–100) with band and reasons.
- 💾 **JSON report export**.
- 🔐 **Privacy-first** — all LLM processing runs locally.

---

## Architecture

A sequential multi-agent workflow:

```
PDF upload
   │
   ▼
Document Extraction (PyMuPDF)
   │
   ▼
Fraud Detection Agent ──► Company Investigation Agent ──► Matching Agent
   │                                                              │
   └──────────────► Evidence Verification Agent ◄─────────────────┘
                          │
                          ▼
                 Risk Assessment Agent
                          │
                          ▼
                 Final Report (JSON export)
```

Agents:
| Agent | Responsibility |
|-------|----------------|
| Document Agent | Extract text from PDF |
| Fraud Detection Agent | Detect scam indicators (heuristics first, optional LLM enhancement) |
| Company Investigation Agent | Check company details / website |
| Matching Agent | Compare candidate profile with job description |
| Evidence Verification Agent | Classify evidence as verified / partial / uncertain |
| Risk Assessment Agent | Combine results into an explainable risk score |

### Detection approach (heuristics + optional LLM)
Because the locally hosted `qwen3:4b` model can be slow and occasionally return empty output, the pipeline uses **fast deterministic heuristics** as the primary detection path (payment/fee keywords, pressure tactics, unrealistic pay patterns, free email domains, etc.). The local **Ollama LLM** is available as an optional enhancement (`use_llm=True`) for richer, LLM-generated analysis.

### Risk scoring
- Severity weights are multiplied by confidence and summed, then clamped to 0–100.
- Company inconsistencies and poor candidate matching add adjustments.
- Bands: **0–29 Low**, **30–59 Medium**, **60–100 High** (thresholds in `utils/config.py`).

---

## Tech Stack

- **Python** 3.11
- **PyMuPDF** — PDF text extraction
- **Ollama + Qwen3:4B** — local LLM (optional enhancement)
- **LangGraph**-style workflow orchestration (sequential agent pipeline)
- **Streamlit** — web UI
- **requests** — lightweight website reachability checks
- **python-dotenv** — configuration

---

## Installation

**Prerequisites**
- Python 3.10+
- [Ollama](https://ollama.ai) installed and running
- Qwen3 model: `ollama pull qwen3:4b`

**Setup**

```bash
# 1. Clone the repository
git clone https://github.com/pk-sahu-19/Trustlens-AI.git
cd Trustlens-AI

# 2. (Recommended) Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Ensure Ollama is running and the model is available
ollama pull qwen3:4b
```

**Environment configuration (optional)**

Copy `.env.example` to `.env` and adjust values as needed:

```bash
copy .env.example .env
```

Key settings:
- `OLLAMA_BASE_URL` (default `http://localhost:11434`)
- `OLLAMA_MODEL` (default `qwen3:4b`)
- `RISK_LOW_THRESHOLD` (default `30`)
- `RISK_MEDIUM_THRESHOLD` (default `60`)

---

## Usage

### Option A — Streamlit web UI (recommended)

```bash
streamlit run app.py
```

Then:
1. Open the shown local URL in your browser.
2. Upload a **PDF** job description or offer letter.
3. (Optional) provide your candidate profile, company details, and a job description.
4. Click **Analyse opportunity**.
5. Review the risk score, indicators, evidence verification, company notes, and match score.
6. Download the JSON report.

### Option B — Command line / programmatic

```python
from workflow.graph import run_workflow
from tools.ollama_client import OllamaClient

report = run_workflow(
    file_path="data/sample_documents/scam_offer.pdf",
    candidate_profile="B.Tech Computer Science, Python, SQL, 6 months internship.",
    job_description="Data Entry Operator, basic typing, salary 45000/month.",
    company_name="Greenfield Tech Solutions",
    email="hr.greenfield@gmail.com",
    phone="+91 99999 99999",
    llm=OllamaClient(),
)

print("Risk:", report["risk_score"], report["risk_band"])
print("Indicators:", len(report["indicators"]))
```

Or run the PDF extraction demo:

```bash
python test_pdf.py
```

---

## Testing

Unit and integration tests (mocked where possible; document extraction uses real sample PDFs):

```bash
python -m unittest tests.test_agents tests.test_workflow -v
```

---

## Sample Documents

- `data/sample_documents/scam_offer.pdf` — an example fraudulent-looking offer (registration/processing fees, urgency, free email domain).
- `data/sample_documents/legit_offer.pdf` — an example legitimate-looking offer (no payment, professional contact domain).
- `data/sample_documents/sample.pdf` — basic extraction sample.

---

## Project Structure

```
Trustlens-AI/
├── agents/
│   ├── document_agent.py
│   ├── fraud_detection_agent.py
│   ├── company_investigation_agent.py
│   ├── matching_agent.py
│   ├── evidence_verification_agent.py
│   └── risk_assessment_agent.py
├── tools/
│   ├── pdf_extractor.py
│   ├── text_processor.py
│   ├── ollama_client.py
│   └── __init__.py
├── workflow/
│   ├── graph.py
│   └── state.py
├── utils/
│   └── config.py
├── tests/
│   ├── test_agents.py
│   └── test_workflow.py
├── data/
│   ├── sample_documents/
│   └── uploads/
├── app.py
├── test_pdf.py
├── requirements.txt
└── .env.example
```

---

## ⚠️ Disclaimer

TRUSTLENS AI provides **advisory risk assessment** and highlights **potential** risks and uncertainty. It does **not** declare any company fraudulent. Always verify independently — including the company's registration, domain ownership, and whether any payment is requested — before applying, accepting an offer, or sending money.

---

## Deploy on Streamlit Community Cloud

TRUSTLENS AI is ready to deploy on [Streamlit Community Cloud](https://share.streamlit.io).

**Steps:**

1. Push your repo to GitHub (already done for pk-sahu-19/Trustlens-AI).
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **New app**.
4. Select:
   - Repository: pk-sahu-19/Trustlens-AI
   - Branch: main
   - Main file path: pp.py
5. (Optional) Set the Python version to 3.11 under **Advanced settings**.
6. Click **Deploy!**

Notes:
- The app works on Streamlit Cloud without Ollama because fraud detection, company
  investigation, and matching use fast deterministic heuristics as the primary path.
  The local Ollama LLM is an optional enhancement (use_llm=True).
- Uploaded files are written to data/uploads/ (created at runtime). The filesystem
  is ephemeral, so uploaded files do not persist across app restarts.
- Add a .streamlit/secrets.toml only if you need to store secrets; the app does
  not require any by default.

---

## License

This project is provided for educational and research purposes. Add a license of your choice (e.g. MIT) before public distribution.
