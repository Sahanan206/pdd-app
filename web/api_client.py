"""Small synchronous client used by the Streamlit web and Android WebView UI."""

from __future__ import annotations

import os

import requests

API_BASE_URL = os.getenv("SMARTLAB_API_URL", "http://127.0.0.1:8001").rstrip("/")


def calculate(route: str, payload: dict) -> dict:
    response = requests.post(f"{API_BASE_URL}/api/v1/{route}", json=payload, timeout=15)
    response.raise_for_status()
    return response.json()
