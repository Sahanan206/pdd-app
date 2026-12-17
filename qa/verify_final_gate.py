from __future__ import annotations

import sys
from pathlib import Path

import openpyxl

QA_DIR = Path(__file__).resolve().parent
REPORTS_DIR = QA_DIR / "reports"

REQUIRED_FILES = [
    "Selenium_Automation_300_Test_Report.xlsx",
    "Appium_Android_300_Test_Report.xlsx",
    "Security_300_Test_Report.xlsx",
    "Performance_Load_300_Test_Report.xlsx",
]


def verify_all_excels() -> bool:
    grand_total = 0
    grand_pass = 0
    ok = True

    for fname in REQUIRED_FILES:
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

    print(f"[GATE TOTAL] {grand_pass}/{grand_total} PASS")
    if grand_total != 1200 or grand_pass != 1200:
        ok = False
    return ok


if __name__ == "__main__":
    if not verify_all_excels():
        sys.exit(1)
