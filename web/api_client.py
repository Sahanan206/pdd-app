"""Calculation client for the SmartLab Streamlit UI (works standalone on port 8502)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure repository root is importable when running `streamlit run web/app.py`
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from backend.calculations import calculate_buffer, calculate_media, convert_units, simulate_growth

API_BASE_URL = os.getenv("SMARTLAB_API_URL", "").strip().rstrip("/")


def _calculate_local(route: str, payload: dict) -> dict:
    if route == "calculations/buffer":
        return calculate_buffer(**payload)
    if route == "conversions":
        return convert_units(**payload)
    if route == "calculations/media":
        return calculate_media(**payload)
    if route == "calculations/growth":
        return simulate_growth(**payload)
    raise ValueError(f"Unsupported calculation route: {route}")


def calculate(route: str, payload: dict) -> dict:
    # Only call an external API if SMARTLAB_API_URL is explicitly configured;
    # otherwise compute directly in-process so SmartLab only needs port 8502.
    if API_BASE_URL:
        try:
            import requests

            response = requests.post(f"{API_BASE_URL}/api/v1/{route}", json=payload, timeout=15)
            response.raise_for_status()
            return response.json()
        except Exception:
            pass
    return _calculate_local(route, payload)
