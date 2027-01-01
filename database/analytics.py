"""Analytics storage for TRUSTLENS AI.

Persists a lightweight record of each analysis so the dashboard can show
totals, risk distribution, and frequently detected indicators.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime

DATA_FILE = os.path.join("database", "analytics.json")


def _load() -> list[dict]:
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def _save(records: list[dict]) -> None:
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, default=str)


def log_analysis(report: dict) -> None:
    """Append a record for a completed analysis."""
    indicators = report.get("indicators", []) or []
    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "risk_score": report.get("risk_score", 0),
        "risk_band": report.get("risk_band", "Unknown"),
        "indicator_count": len(indicators),
        "indicator_categories": [i.get("category", "") for i in indicators],
        "match_score": report.get("match_score"),
    }
    records = _load()
    records.append(record)
    _save(records)


def get_stats() -> dict:
    """Aggregate analytics for the dashboard."""
    records = _load()
    total = len(records)
    bands = Counter(r.get("risk_band", "Unknown") for r in records)
    categories = Counter()
    for r in records:
        for c in r.get("indicator_categories", []):
            if c:
                categories[c] += 1

    avg_risk = (sum(r.get("risk_score", 0) for r in records) / total) if total else 0
    avg_match = None
    matches = [r.get("match_score") for r in records if r.get("match_score") is not None]
    if matches:
        avg_match = sum(matches) / len(matches)

    return {
        "total": total,
        "bands": dict(bands),
        "categories": dict(categories),
        "avg_risk": round(avg_risk, 1),
        "avg_match": round(avg_match, 1) if avg_match is not None else None,
        "records": records,
    }
