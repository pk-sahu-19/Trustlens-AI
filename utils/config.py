"""TRUSTLENS AI configuration."""

from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

# Ollama / LLM settings (privacy-first: everything runs locally)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")
OLLAMA_TEMPERATURE = float(os.getenv("OLLAMA_TEMPERATURE", "0.2"))
OLLAMA_NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "1024"))

# Application settings
APP_TITLE = os.getenv("APP_TITLE", "TRUSTLENS AI")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

# File paths
DATA_DIR = os.getenv("DATA_DIR", "data")
SAMPLE_DOCUMENTS_DIR = os.getenv("SAMPLE_DOCUMENTS_DIR", "data/sample_documents")
UPLOADS_DIR = os.getenv("UPLOADS_DIR", "data/uploads")
REPORTS_DIR = os.getenv("REPORTS_DIR", "reports")
DATABASE_DIR = os.getenv("DATABASE_DIR", "database")

# Risk score thresholds
RISK_LOW_THRESHOLD = int(os.getenv("RISK_LOW_THRESHOLD", "30"))
RISK_MEDIUM_THRESHOLD = int(os.getenv("RISK_MEDIUM_THRESHOLD", "60"))

# Text processing
MAX_CHUNK_CHARS = int(os.getenv("MAX_CHUNK_CHARS", "3000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
