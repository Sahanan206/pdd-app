from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

QA_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = QA_DIR.parent
RESULTS_DIR = QA_DIR / "results"
REPORTS_DIR = QA_DIR / "reports"
EVIDENCE_DIR = QA_DIR / "evidence"
SCREENSHOTS_DIR = EVIDENCE_DIR / "screenshots"
LOGS_DIR = EVIDENCE_DIR / "logs"

for _d in (RESULTS_DIR, REPORTS_DIR, EVIDENCE_DIR, SCREENSHOTS_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

EXCEL_COLUMNS = [
    "Test Case ID",
    "Module",
    "Suite",
    "Feature",
    "Test Title",
    "Preconditions",
    "Test Steps",
    "Test Input",
    "Expected Result",
    "Actual Result",
    "Execution Status",
    "Priority",
    "Severity",
    "Execution Time",
    "Evidence",
    "Traceability",
    "Owner",
    "Requirement ID",
    "Environment",
]


def make_record(
    *,
    test_id: str,
    module: str,
    suite: str,
    feature: str,
    title: str,
    preconditions: str,
    steps: str,
    test_input: str,
    expected: str,
    actual: str,
    status: str,
    priority: str = "P1-High",
    severity: str = "Major",
    duration_ms: float = 0.0,
    evidence: str = "",
    traceability: str = "",
    owner: str = "QA Automation Lead",
    req_id: str = "REQ-SMARTLAB-001",
    environment: str = "Local Windows 11 / Python 3.12 / Streamlit 1.68",
) -> Dict[str, Any]:
    norm_status = status.upper()
    if norm_status in ("PASSED", "PASS"):
        norm_status = "PASS"
    elif norm_status in ("FAILED", "FAIL"):
        norm_status = "FAIL"
    elif norm_status in ("SKIPPED", "SKIP"):
        norm_status = "SKIPPED"
    return {
        "Test Case ID": test_id,
        "Module": module,
        "Suite": suite,
        "Feature": feature,
        "Test Title": title,
        "Preconditions": preconditions,
        "Test Steps": steps,
        "Test Input": test_input,
        "Expected Result": expected,
        "Actual Result": actual,
        "Execution Status": norm_status,
        "Priority": priority,
        "Severity": severity,
        "Execution Time": round(float(duration_ms), 2),
        "Evidence": evidence,
        "Traceability": traceability,
        "Owner": owner,
        "Requirement ID": req_id,
        "Environment": environment,
    }


def save_suite_results(
    suite_key: str,
    report_title: str,
    environment: str,
    records: List[Dict[str, Any]],
    total_duration_s: float,
) -> Path:
    out_path = RESULTS_DIR / f"{suite_key}_results.json"
    passed = sum(1 for r in records if r["Execution Status"] == "PASS")
    failed = sum(1 for r in records if r["Execution Status"] == "FAIL")
    skipped = sum(1 for r in records if r["Execution Status"] == "SKIPPED")
    executed = passed + failed
    pass_rate = (passed / executed * 100.0) if executed > 0 else 0.0
    payload = {
        "suite_key": suite_key,
        "report_title": report_title,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "environment": environment,
        "summary": {
            "total": len(records),
            "executed": executed,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "pass_rate": round(pass_rate, 2),
            "total_duration_s": round(total_duration_s, 2),
        },
        "records": records,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


def default_environment_label() -> str:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return f"GitHub Actions CI (Ubuntu / Run #{os.environ.get('GITHUB_RUN_NUMBER', 'local')})"
    return "Local Windows / Streamlit 1.68 / Headless Chrome & Edge"
