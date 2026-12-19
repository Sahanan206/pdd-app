from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

QA_DIR = Path(__file__).resolve().parent
if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))

from common.reporting import REPORTS_DIR, RESULTS_DIR

BANNED_TITLE_PATTERNS = [
    r"\bscenario\s*#\s*\d+",
    r"\btest\s*#\s*\d+",
    r"^verify scenario$",
    r"^execute test$",
    r"^generic test case$",
    r"^placeholder test$",
    r"\bplaceholder\b",
    r"\btodo\b",
    r"\btbd\b",
]

CATEGORIES = [
    ("selenium", "Selenium Web Automation", "SEL-"),
    ("appium", "Appium Android Automation", "APP-"),
    ("security", "Security Assessment", "SEC-"),
    ("load", "Performance & Load Testing", "LOAD-"),
]

DEFAULT_SUITES = ("appium", "selenium", "load")


def get_active_categories():
    raw = os.environ.get("QA_SUITES", "").strip().lower()
    if raw == "all":
        return CATEGORIES
    selected = tuple(s.strip() for s in raw.split(",") if s.strip()) if raw else DEFAULT_SUITES
    return [c for c in CATEGORIES if c[0] in selected]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _semantic_tokens(rec: dict) -> set[str]:
    blob = f"{rec.get('Feature','')} {rec.get('Test Title','')} {rec.get('Test Input','')} {rec.get('Expected Result','')}"
    words = re.findall(r"[a-z0-9_./:-]+", blob.lower())
    bigrams = [f"{words[i]}>{words[i+1]}" for i in range(len(words) - 1)]
    return set(words) | set(bigrams)


def validate_category(suite_key: str, label: str, id_prefix: str) -> Tuple[dict, List[dict]]:
    json_path = RESULTS_DIR / f"{suite_key}_results.json"
    if not json_path.exists():
        summary_row = {
            "Category": label,
            "Suite Key": suite_key,
            "Total Cases": 0,
            "Unique IDs": 0,
            "Unique Titles": 0,
            "Unique Scenarios": 0,
            "Duplicate IDs": 0,
            "Duplicate Titles": 0,
            "Duplicate Scenarios": 0,
            "Semantic Near-Dups": 0,
            "Placeholder Count": 0,
            "Weak Expected Count": 0,
            "Unverified PASS": 0,
            "Validation Status": "FAIL",
        }
        return summary_row, [{
            "Category": label,
            "Test Case ID": "MISSING",
            "Issue Type": "Missing Result File",
            "Detail": f"Execution results file not found: {json_path}",
        }]

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    records: List[dict] = payload.get("records", [])

    total = len(records)
    ids = [r.get("Test Case ID", "") for r in records]
    titles = [_normalize(r.get("Test Title", "")) for r in records]
    scenarios = [_normalize(f"{r.get('Feature','')}||{r.get('Test Title','')}||{r.get('Test Input','')}") for r in records]

    dup_ids = total - len(set(ids))
    dup_titles = total - len(set(titles))
    dup_scenarios = total - len(set(scenarios))
    bad_prefix = sum(1 for tid in ids if not tid.startswith(id_prefix))

    placeholders = 0
    weak_expected = 0
    unverified_pass = 0
    issues: List[dict] = []

    seen_ids = set()
    seen_titles = set()
    seen_scenarios = set()
    token_sets: List[Tuple[str, set[str]]] = []
    near_dups = 0

    for rec in records:
        tid = rec.get("Test Case ID", "")
        title = rec.get("Test Title", "")
        ntitle = _normalize(title)
        nscen = _normalize(f"{rec.get('Feature','')}||{title}||{rec.get('Test Input','')}")
        exp = (rec.get("Expected Result") or "").strip()
        act = (rec.get("Actual Result") or "").strip()
        st = rec.get("Execution Status", "")

        if tid in seen_ids:
            issues.append({"Category": label, "Test Case ID": tid, "Issue Type": "Duplicate ID", "Detail": tid})
        seen_ids.add(tid)

        if ntitle in seen_titles:
            issues.append({"Category": label, "Test Case ID": tid, "Issue Type": "Duplicate Title", "Detail": title})
        seen_titles.add(ntitle)

        if nscen in seen_scenarios:
            issues.append({"Category": label, "Test Case ID": tid, "Issue Type": "Duplicate Scenario", "Detail": nscen})
        seen_scenarios.add(nscen)

        if any(re.search(pat, ntitle) for pat in BANNED_TITLE_PATTERNS):
            placeholders += 1
            issues.append({"Category": label, "Test Case ID": tid, "Issue Type": "Placeholder Title", "Detail": title})

        if len(exp) < 8:
            weak_expected += 1
            issues.append({"Category": label, "Test Case ID": tid, "Issue Type": "Weak Expected Result", "Detail": exp})

        if st == "PASS" and (not act or "not executed" in act.lower()):
            unverified_pass += 1
            issues.append({"Category": label, "Test Case ID": tid, "Issue Type": "Unverified PASS", "Detail": act})

        toks = _semantic_tokens(rec)
        # Check extreme semantic overlap (>= 0.96 Jaccard with identical token set)
        for prev_id, prev_toks in token_sets:
            union_len = len(toks | prev_toks)
            if union_len > 0 and (len(toks & prev_toks) / union_len) >= 0.96:
                near_dups += 1
                issues.append({
                    "Category": label,
                    "Test Case ID": tid,
                    "Issue Type": "Semantic Near-Duplicate (>=96%)",
                    "Detail": f"Matches {prev_id}",
                })
                break
        token_sets.append((tid, toks))

    valid = (
        total == 300
        and dup_ids == 0
        and dup_titles == 0
        and dup_scenarios == 0
        and bad_prefix == 0
        and placeholders == 0
        and weak_expected == 0
        and unverified_pass == 0
        and near_dups == 0
    )

    summary_row = {
        "Category": label,
        "Suite Key": suite_key,
        "Total Cases": total,
        "Unique IDs": len(set(ids)),
        "Unique Titles": len(set(titles)),
        "Unique Scenarios": len(set(scenarios)),
        "Duplicate IDs": dup_ids,
        "Duplicate Titles": dup_titles,
        "Duplicate Scenarios": dup_scenarios,
        "Semantic Near-Dups": near_dups,
        "Placeholder Count": placeholders,
        "Weak Expected Count": weak_expected,
        "Unverified PASS": unverified_pass,
        "Validation Status": "PASS" if valid else "FAIL",
    }
    return summary_row, issues


def write_uniqueness_report(summary_rows: List[dict], issues: List[dict]) -> Path:
    out_path = REPORTS_DIR / "QA_Uniqueness_Verification_Report.xlsx"
    wb = openpyxl.Workbook()

    navy = PatternFill("solid", fgColor="1B2A4A")
    slate = PatternFill("solid", fgColor="2C4A70")
    zebra = PatternFill("solid", fgColor="F4F7FB")
    white = PatternFill("solid", fgColor="FFFFFF")
    pass_fill = PatternFill("solid", fgColor="D4EDDA")
    fail_fill = PatternFill("solid", fgColor="F8D7DA")
    thin = Side(style="thin", color="D0D7DE")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws = wb.active
    ws.title = "Uniqueness Summary"
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells("A1:N1")
    ws["A1"] = "SmartLab QA Automation — Uniqueness & Quality Verification Report"
    ws["A1"].font = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
    ws["A1"].fill = navy
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 34

    ws.merge_cells("A2:N2")
    target_total = sum(row.get("Total Cases", 0) for row in summary_rows)
    ws["A2"] = (
        f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  "
        f"Target: 300 Unique Cases per Suite ({target_total:,} Total)"
    )
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="555555")
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 20

    headers = list(summary_rows[0].keys())
    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=c_idx, value=h)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = slate
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[4].height = 28

    for r_offset, row_data in enumerate(summary_rows):
        r_num = 5 + r_offset
        fill = zebra if r_offset % 2 == 1 else white
        for c_idx, h in enumerate(headers, 1):
            val = row_data.get(h, "")
            cell = ws.cell(row=r_num, column=c_idx, value=val)
            cell.border = border
            cell.font = Font(name="Calibri", size=10)
            if h == "Validation Status":
                cell.fill = pass_fill if val == "PASS" else fail_fill
                cell.font = Font(name="Calibri", size=10, bold=True, color="155724" if val == "PASS" else "721C24")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.fill = fill
                cell.alignment = Alignment(horizontal="center" if isinstance(val, int) else "left", vertical="center")
        ws.row_dimensions[r_num].height = 22

    # Totals row
    tot_row = 5 + len(summary_rows)
    ws.cell(row=tot_row, column=1, value="TOTAL").font = Font(name="Calibri", size=10, bold=True)
    ws.cell(row=tot_row, column=2, value="all_suites").font = Font(name="Calibri", size=10, bold=True)
    for c_idx in range(3, 14):
        col_ltr = get_column_letter(c_idx)
        cell = ws.cell(row=tot_row, column=c_idx, value=f"=SUM({col_ltr}5:{col_ltr}{tot_row-1})")
        cell.font = Font(name="Calibri", size=10, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    all_ok = all(r["Validation Status"] == "PASS" for r in summary_rows)
    st_cell = ws.cell(row=tot_row, column=14, value="PASS" if all_ok else "FAIL")
    st_cell.fill = pass_fill if all_ok else fail_fill
    st_cell.font = Font(name="Calibri", size=10, bold=True, color="155724" if all_ok else "721C24")
    st_cell.alignment = Alignment(horizontal="center", vertical="center")
    st_cell.border = border
    for c_idx in (1, 2):
        ws.cell(row=tot_row, column=c_idx).border = border

    widths = [26, 12, 12, 12, 14, 16, 14, 16, 18, 18, 16, 18, 15, 16]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A5"

    ws2 = wb.create_sheet("Validation Findings")
    if issues:
        i_headers = ["Category", "Test Case ID", "Issue Type", "Detail"]
        for c_idx, h in enumerate(i_headers, 1):
            cell = ws2.cell(row=1, column=c_idx, value=h)
            cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
            cell.fill = slate
            cell.border = border
        for r_idx, iss in enumerate(issues, 2):
            for c_idx, h in enumerate(i_headers, 1):
                c = ws2.cell(row=r_idx, column=c_idx, value=iss[h])
                c.border = border
        ws2.auto_filter.ref = f"A1:D{len(issues)+1}"
    else:
        ws2["A1"] = "Status"
        ws2["B1"] = "Details"
        ws2["A1"].font = Font(bold=True, color="FFFFFF")
        ws2["B1"].font = Font(bold=True, color="FFFFFF")
        ws2["A1"].fill = slate
        ws2["B1"].fill = slate
        ws2["A2"] = "PASS"
        ws2["A2"].fill = pass_fill
        ws2["A2"].font = Font(bold=True, color="155724")
        ws2["B2"] = f"Zero duplicate IDs, zero duplicate titles, zero semantic collisions, and zero placeholder scenarios detected across all {sum(r['Total Cases'] for r in summary_rows):,} active test cases."
    ws2.column_dimensions["A"].width = 24
    ws2.column_dimensions["B"].width = 20
    ws2.column_dimensions["C"].width = 30
    ws2.column_dimensions["D"].width = 90

    wb.save(out_path)
    return out_path


def run_validation() -> bool:
    summary_rows = []
    all_issues: List[dict] = []
    for skey, lbl, pref in get_active_categories():
        srow, iss = validate_category(skey, lbl, pref)
        summary_rows.append(srow)
        all_issues.extend(iss)
        print(
            f"[UNIQUENESS] {lbl}: total={srow['Total Cases']} | dupIDs={srow['Duplicate IDs']} | "
            f"dupTitles={srow['Duplicate Titles']} | nearDups={srow['Semantic Near-Dups']} | "
            f"placeholders={srow['Placeholder Count']} | status={srow['Validation Status']}"
        )

    out_xlsx = write_uniqueness_report(summary_rows, all_issues)
    print(f"[UNIQUENESS] Report saved: {out_xlsx}")
    return all(r["Validation Status"] == "PASS" for r in summary_rows)


if __name__ == "__main__":
    ok = run_validation()
    if not ok:
        sys.exit(1)
