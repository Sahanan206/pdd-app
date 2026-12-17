from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Generator

import pytest
import requests

from common.reporting import LOGS_DIR, REPO_ROOT, SCREENSHOTS_DIR

STREAMLIT_HOST = os.environ.get("SMARTLAB_HOST", "127.0.0.1")
STREAMLIT_PORT = int(os.environ.get("SMARTLAB_PORT", "8501"))
BASE_URL = os.environ.get("SMARTLAB_URL", f"http://{STREAMLIT_HOST}:{STREAMLIT_PORT}").rstrip("/")


def _is_healthy(url: str) -> bool:
    try:
        r = requests.get(f"{url}/_stcore/health", timeout=2)
        return r.status_code == 200 and "ok" in r.text.lower()
    except Exception:
        return False


@pytest.fixture(scope="session")
def streamlit_server() -> Generator[str, None, None]:
    """Ensure a live SmartLab Streamlit server is running for the test session."""
    if _is_healthy(BASE_URL):
        yield BASE_URL
        return

    log_path = LOGS_DIR / "streamlit_qa_server.log"
    app_path = REPO_ROOT / "web" / "app.py"
    log_file = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(app_path),
            "--server.address",
            STREAMLIT_HOST,
            "--server.port",
            str(STREAMLIT_PORT),
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=str(REPO_ROOT),
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    try:
        deadline = time.time() + 45
        while time.time() < deadline:
            if _is_healthy(BASE_URL):
                break
            time.sleep(0.5)
        else:
            proc.terminate()
            raise RuntimeError(f"Streamlit server did not become healthy at {BASE_URL}; see {log_path}")
        yield BASE_URL
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()
