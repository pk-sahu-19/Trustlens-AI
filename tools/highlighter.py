"""Highlighting utilities for explainable risk analysis.

Wraps the document text so that evidence quoted by fraud indicators is
visually highlighted in the UI.
"""

from __future__ import annotations

import html


def highlight_evidence(document_text: str, indicators: list[dict]) -> str:
    """Return HTML with evidence quotes highlighted in the document text."""
    if not document_text:
        return ""

    text = html.escape(document_text)
    # Sort evidence by length (longest first) to avoid partial overlaps.
    evidences = sorted(
        { (i.get("evidence") or "").strip() for i in indicators if i.get("evidence") },
        key=len,
        reverse=True,
    )

    for ev in evidences:
        if not ev:
            continue
        escaped = html.escape(ev)
        # Case-insensitive replace of the evidence span with a highlighted span.
        import re
        pattern = re.compile(re.escape(escaped), re.IGNORECASE)
        text = pattern.sub(
            lambda m: f'<mark style="background-color:#fbbf24;color:#1f2937;padding:2px 4px;border-radius:4px;">{m.group(0)}</mark>',
            text,
        )

    # Preserve line breaks.
    text = text.replace("\n", "<br>")
    return f'<div style="line-height:1.6;font-family:monospace;font-size:0.9rem;">{text}</div>'
