from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import requests

QA_DIR = Path(__file__).resolve().parent.parent
if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))

from common.reporting import LOGS_DIR, REPO_ROOT, default_environment_label, save_suite_results
from security.sec_part1_http_ws import run_sec_part1
from security.sec_part2_app_mobile_ci import run_sec_part2


def _is_healthy(url: str) -> bool:
    try:
        r = requests.get(f"{url}/_stcore/health", timeout=2)
        return r.status_code == 200 and "ok" in r.text.lower()
    except Exception:
        return False


def execute_security_300(base_url: str | None = None) -> dict:
    host = os.environ.get("SMARTLAB_HOST", "127.0.0.1")
    port = int(os.environ.get("SMARTLAB_PORT", "8501"))
    target_url = (base_url or os.environ.get("SMARTLAB_URL") or f"http://{host}:{port}").rstrip("/")

    started_proc = None
    log_fh = None
    if not _is_healthy(target_url):
        log_path = LOGS_DIR / "streamlit_security.log"
        log_fh = open(log_path, "w", encoding="utf-8")
        started_proc = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run",
                str(REPO_ROOT / "web" / "app.py"),
                "--server.address", host,
                "--server.port", str(port),
                "--server.headless", "true",
                "--browser.gatherUsageStats", "false",
            ],
            cwd=str(REPO_ROOT),
            stdout=log_fh,
            stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 45
        while time.time() < deadline:
            if _is_healthy(target_url):
                break
            time.sleep(0.5)
        else:
            started_proc.terminate()
            raise RuntimeError(f"Streamlit did not become healthy at {target_url}")

    ctx = {
        "base_url": target_url,
        "repo_root": REPO_ROOT,
        "env_label": default_environment_label(),
    }

    t_start = time.perf_counter()
    try:
        records = []
        records.extend(run_sec_part1(ctx))
        records.extend(run_sec_part2(ctx))
    finally:
        if started_proc is not None:
            started_proc.terminate()
            try:
                started_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                started_proc.kill()
        if log_fh is not None:
            log_fh.close()

    total_s = time.perf_counter() - t_start
    out_json = save_suite_results(
        suite_key="security",
        report_title="SmartLab Security Assessment 300 Test Execution Report",
        environment=ctx["env_label"],
        records=records,
        total_duration_s=total_s,
    )
    passed = sum(1 for r in records if r["Execution Status"] == "PASS")
    failed = sum(1 for r in records if r["Execution Status"] == "FAIL")
    skipped = sum(1 for r in records if r["Execution Status"] == "SKIPPED")
    print(f"[SECURITY] Total={len(records)} | PASS={passed} | FAIL={failed} | SKIPPED={skipped} | Duration={total_s:.2f}s | Output={out_json}")
    return {"total": len(records), "passed": passed, "failed": failed, "skipped": skipped, "path": str(out_json)}


if __name__ == "__main__":
    summary = execute_security_300()
    if summary["failed"] > 0 and "--ignore-failures" not in sys.argv:
        sys.exit(1)
