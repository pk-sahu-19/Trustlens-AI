"""Text processing utilities for TRUSTLENS AI.

Handles cleaning, normalisation and chunking of extracted document text so it
can be fed to the local LLM within its context window.
"""

from __future__ import annotations

import re


def clean_text(text: str) -> str:
    """Normalise whitespace and remove stray artifacts from extracted text."""
    if not text:
        return ""
    text = text.replace("\x00", "")
    text = re.sub(r"\r\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(line for line in lines if line)
    return text.strip()


def chunk_text(text: str, max_chars: int = 3000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks of roughly max_chars characters."""
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunk = text[start:end]
        chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def extract_key_phrases(text: str) -> list[str]:
    """Heuristic extraction of currency amounts, emails, phones and URLs."""
    phrases: list[str] = []
    phrases.extend(re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", text))
    phrases.extend(re.findall(r"\+?\d[\d\s\-]{7,}\d", text))
    phrases.extend(re.findall(r"https?://\S+", text))
    phrases.extend(re.findall(r"(?:₹|Rs\.?|INR|USD|\$)\s?[\d,]+(?:\.\d+)?", text, re.IGNORECASE))
    phrases.extend(re.findall(r"\b\d{1,2}\s?(?:lakh|lakhs|million|thousand|k)\b", text, re.IGNORECASE))
    return phrases
