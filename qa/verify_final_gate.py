from __future__ import annotations

import os
import sys
from pathlib import Path

import openpyxl

QA_DIR = Path(__file__).resolve().parent
REPORTS_DIR = QA_DIR / "reports"

ALL_REPORT_FILES = [
    ("selenium", "Selenium_Automation_300_Test_Report.xlsx"),
    ("appium", "Appium_Android_300_Test_Report.xlsx"),
    ("security", "Security_300_Test_Report.xlsx"),
    ("load", "Performance_Load_300_Test_Report.xlsx"),
]
DEFAULT_SUITES = ("appium", "selenium", "load")


def get_required_files() -> list[str]:
    raw = os.environ.get("QA_SUITES", "").strip().lower()
    if raw == "all":
        return [fname for _, fname in ALL_REPORT_FILES]
    selected = tuple(s.strip() for s in raw.split(",") if s.strip()) if raw else DEFAULT_SUITES
    return [fname for key, fname in ALL_REPORT_FILES if key in selected]


def verify_all_excels() -> bool:
    required_files = get_required_files()
    expected_total = 300 * len(required_files)
    grand_total = 0
    grand_pass = 0
    ok = True

    for fname in required_files:
        fpath = REPORTS_DIR / fname
        if not fpath.exists():
            print(f"[GATE FAIL] Missing Excel report: {fpath}")
            ok = False
            continue
        wb = openpyxl.load_workbook(fpath, data_only=False)
        if "Executive Summary" not in wb.sheetnames or "300 Test Cases Detail" not in wb.sheetnames:
            print(f"[GATE FAIL] {fname} missing required sheets: {wb.sheetnames}")
            ok = False
            continue
        ws = wb["300 Test Cases Detail"]
        rows = ws.max_row - 1
        statuses = [ws.cell(r, 11).value for r in range(2, ws.max_row + 1)]
        passed = sum(1 for s in statuses if s == "PASS")
        failed = sum(1 for s in statuses if s == "FAIL")
        skipped = sum(1 for s in statuses if s == "SKIPPED")
        grand_total += rows
        grand_pass += passed
        print(f"[GATE] {fname}: total={rows} | PASS={passed} | FAIL={failed} | SKIPPED={skipped}")
        if rows != 300 or passed != 300 or failed != 0 or skipped != 0:
            ok = False

    print(f"[GATE TOTAL] {grand_pass}/{grand_total} PASS (expected {expected_total})")
    if grand_total != expected_total or grand_pass != expected_total:
        ok = False
    return ok


if __name__ == "__main__":
    if not verify_all_excels():
        sys.exit(1)
