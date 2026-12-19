from __future__ import annotations

import json
import os
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List

import openpyxl
from openpyxl.chart import PieChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

QA_DIR = Path(__file__).resolve().parent
if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))

from common.reporting import EXCEL_COLUMNS, REPORTS_DIR, RESULTS_DIR

WORKBOOK_TARGETS = [
    ("selenium", "Selenium_Automation_300_Test_Report.xlsx"),
    ("appium", "Appium_Android_300_Test_Report.xlsx"),
    ("security", "Security_300_Test_Report.xlsx"),
    ("load", "Performance_Load_300_Test_Report.xlsx"),
]

DEFAULT_SUITES = ("appium", "selenium", "load")


def get_active_targets():
    raw = os.environ.get("QA_SUITES", "").strip().lower()
    if raw == "all":
        return WORKBOOK_TARGETS
    selected = tuple(s.strip() for s in raw.split(",") if s.strip()) if raw else DEFAULT_SUITES
    return [t for t in WORKBOOK_TARGETS if t[0] in selected]


def _build_workbook(json_path: Path, out_xlsx: Path) -> Path:
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    records: List[dict] = payload["records"]
    summary = payload["summary"]
    report_title = payload["report_title"]
    generated_at = payload["generated_at"]
    environment = payload["environment"]

    wb = openpyxl.Workbook()

    # Palette matching DentNova reference workbook
    navy_fill = PatternFill("solid", fgColor="1B2A4A")
    steel_fill = PatternFill("solid", fgColor="4682B4")
    green_hdr_fill = PatternFill("solid", fgColor="2E7D32")
    red_hdr_fill = PatternFill("solid", fgColor="C62828")
    amber_hdr_fill = PatternFill("solid", fgColor="F57F17")
    teal_hdr_fill = PatternFill("solid", fgColor="00838F")
    purple_hdr_fill = PatternFill("solid", fgColor="4A148C")
    table_hdr_fill = PatternFill("solid", fgColor="1B2A4A")
    zebra_fill = PatternFill("solid", fgColor="F4F7FB")
    white_fill = PatternFill("solid", fgColor="FFFFFF")

    pass_fill = PatternFill("solid", fgColor="D4EDDA")
    pass_font = Font(name="Calibri", size=10, bold=True, color="155724")
    fail_fill = PatternFill("solid", fgColor="F8D7DA")
    fail_font = Font(name="Calibri", size=10, bold=True, color="721C24")
    skip_fill = PatternFill("solid", fgColor="FFF3CD")
    skip_font = Font(name="Calibri", size=10, bold=True, color="856404")

    thin = Side(style="thin", color="D0D7DE")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # ═══════════════════════════════════════════════════════════════════════════
    # SHEET 1: Executive Summary
    # ═══════════════════════════════════════════════════════════════════════════
    ws1 = wb.active
    ws1.title = "Executive Summary"
    ws1.views.sheetView[0].showGridLines = True

    ws1.merge_cells("A1:H1")
    ws1["A1"] = report_title
    ws1["A1"].font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    ws1["A1"].fill = navy_fill
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[1].height = 36

    ws1.merge_cells("A3:H3")
    ws1["A3"] = f"Generated Date: {generated_at}  |  Environment: {environment}"
    ws1["A3"].font = Font(name="Calibri", size=10, italic=True, color="555555")
    ws1["A3"].alignment = Alignment(horizontal="left", vertical="center")
    ws1.row_dimensions[3].height = 20

    last_detail_row = 1 + len(records)  # Row 2..301
    # Row 5: KPI Headers | Row 6: Formula-driven KPI Values
    kpi_defs = [
        ("A", "Total Test Cases", steel_fill, f"=COUNTA('300 Test Cases Detail'!A2:A{last_detail_row})"),
        ("B", "Executed Tests", navy_fill, "=C6+D6"),
        ("C", "Passed Tests", green_hdr_fill, f'=COUNTIF(\'300 Test Cases Detail\'!K2:K{last_detail_row},"PASS")'),
        ("D", "Failed Tests", red_hdr_fill, f'=COUNTIF(\'300 Test Cases Detail\'!K2:K{last_detail_row},"FAIL")'),
        ("E", "Skipped Tests", amber_hdr_fill, f'=COUNTIF(\'300 Test Cases Detail\'!K2:K{last_detail_row},"SKIPPED")'),
        ("F", "Overall Pass %", teal_hdr_fill, "=IFERROR(C6/(C6+D6),0)"),
        ("G", "Total Duration (s)", purple_hdr_fill, f"=SUM('300 Test Cases Detail'!N2:N{last_detail_row})/1000"),
    ]
    ws1.row_dimensions[5].height = 24
    ws1.row_dimensions[6].height = 30
    for col_ltr, label, hdr_fill, formula in kpi_defs:
        hc = ws1[f"{col_ltr}5"]
        hc.value = label
        hc.font = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
        hc.fill = hdr_fill
        hc.alignment = Alignment(horizontal="center", vertical="center")
        hc.border = border

        vc = ws1[f"{col_ltr}6"]
        vc.value = formula
        vc.font = Font(name="Calibri", size=14, bold=True, color="111111")
        vc.alignment = Alignment(horizontal="center", vertical="center")
        vc.border = border
        if col_ltr == "F":
            vc.number_format = "0.0%"
        elif col_ltr == "G":
            vc.number_format = "0.00"
        else:
            vc.number_format = "#,##0"

    # Execution Overview Note (Row 8)
    ws1.merge_cells("A8:H8")
    ws1["A8"] = (
        f"Execution Overview: {summary['total']} total cases | {summary['executed']} executed | "
        f"{summary['passed']} passed | {summary['failed']} failed | {summary['skipped']} skipped | "
        f"Pass Rate: {summary['pass_rate']:.2f}% | Wall Duration: {summary['total_duration_s']:.2f}s"
    )
    ws1["A8"].font = Font(name="Calibri", size=10, bold=True, color="1B2A4A")
    ws1["A8"].fill = PatternFill("solid", fgColor="EAF3EF")
    ws1["A8"].alignment = Alignment(horizontal="left", vertical="center")
    ws1["A8"].border = border
    ws1.row_dimensions[8].height = 24

    # Module-wise Test Summary Table (starting Row 10)
    mod_headers = [
        "Module Name", "Suite Coverage", "Total Cases",
        "Passed", "Failed", "Skipped", "Pass Rate (%)", "Avg Duration (ms)"
    ]
    ws1.row_dimensions[10].height = 26
    for idx, mh in enumerate(mod_headers, 1):
        c = ws1.cell(row=10, column=idx, value=mh)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = table_hdr_fill
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border

    modules_grouped: Dict[str, List[dict]] = OrderedDict()
    for r in records:
        modules_grouped.setdefault(r["Module"], []).append(r)

    r_ptr = 11
    for idx, (mod_name, mod_rows) in enumerate(modules_grouped.items()):
        fill = zebra_fill if idx % 2 == 1 else white_fill
        suites = ", ".join(sorted({x["Suite"] for x in mod_rows}))
        ws1.row_dimensions[r_ptr].height = 22

        c1 = ws1.cell(row=r_ptr, column=1, value=mod_name)
        c2 = ws1.cell(row=r_ptr, column=2, value=suites)
        c3 = ws1.cell(row=r_ptr, column=3, value=f'=COUNTIF(\'300 Test Cases Detail\'!B2:B{last_detail_row},A{r_ptr})')
        c4 = ws1.cell(row=r_ptr, column=4, value=f'=COUNTIFS(\'300 Test Cases Detail\'!B2:B{last_detail_row},A{r_ptr},\'300 Test Cases Detail\'!K2:K{last_detail_row},"PASS")')
        c5 = ws1.cell(row=r_ptr, column=5, value=f'=COUNTIFS(\'300 Test Cases Detail\'!B2:B{last_detail_row},A{r_ptr},\'300 Test Cases Detail\'!K2:K{last_detail_row},"FAIL")')
        c6 = ws1.cell(row=r_ptr, column=6, value=f'=COUNTIFS(\'300 Test Cases Detail\'!B2:B{last_detail_row},A{r_ptr},\'300 Test Cases Detail\'!K2:K{last_detail_row},"SKIPPED")')
        c7 = ws1.cell(row=r_ptr, column=7, value=f"=IFERROR(D{r_ptr}/(D{r_ptr}+E{r_ptr}),0)")
        c8 = ws1.cell(row=r_ptr, column=8, value=f"=IFERROR(AVERAGEIF('300 Test Cases Detail'!B2:B{last_detail_row},A{r_ptr},'300 Test Cases Detail'!N2:N{last_detail_row}),0)")

        for col_i, cell in enumerate((c1, c2, c3, c4, c5, c6, c7, c8), 1):
            cell.font = Font(name="Calibri", size=10)
            cell.fill = fill
            cell.border = border
            cell.alignment = Alignment(horizontal="left" if col_i <= 2 else "center", vertical="center")
        c7.number_format = "0.0%"
        c8.number_format = "0.00"
        r_ptr += 1

    # Total Summary Row
    ws1.row_dimensions[r_ptr].height = 24
    ws1.cell(row=r_ptr, column=1, value="TOTAL").font = Font(name="Calibri", size=10, bold=True)
    ws1.cell(row=r_ptr, column=2, value="All Modules").font = Font(name="Calibri", size=10, bold=True)
    for col_i, col_ltr in [(3, "C"), (4, "D"), (5, "E"), (6, "F")]:
        c = ws1.cell(row=r_ptr, column=col_i, value=f"=SUM({col_ltr}11:{col_ltr}{r_ptr-1})")
        c.font = Font(name="Calibri", size=10, bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border
    c_rate = ws1.cell(row=r_ptr, column=7, value=f"=IFERROR(D{r_ptr}/(D{r_ptr}+E{r_ptr}),0)")
    c_rate.font = Font(name="Calibri", size=10, bold=True)
    c_rate.number_format = "0.0%"
    c_rate.alignment = Alignment(horizontal="center", vertical="center")
    c_rate.border = border
    c_avg = ws1.cell(row=r_ptr, column=8, value=f"=IFERROR(AVERAGE('300 Test Cases Detail'!N2:N{last_detail_row}),0)")
    c_avg.font = Font(name="Calibri", size=10, bold=True)
    c_avg.number_format = "0.00"
    c_avg.alignment = Alignment(horizontal="center", vertical="center")
    c_avg.border = border
    for col_i in (1, 2):
        ws1.cell(row=r_ptr, column=col_i).border = border

    # Pie Chart matching reference workbook
    pie = PieChart()
    pie.title = "Overall Test Execution Status"
    data_ref = Reference(ws1, min_col=3, max_col=5, min_row=6, max_row=6)
    cats_ref = Reference(ws1, min_col=3, max_col=5, min_row=5, max_row=5)
    pie.add_data(data_ref, from_rows=True, titles_from_data=False)
    pie.set_categories(cats_ref)
    pie.width = 14
    pie.height = 9
    ws1.add_chart(pie, f"A{r_ptr + 2}")

    # Open Security Findings Summary Table (for Security Report when findings exist)
    open_findings = [
        rec for rec in records
        if str(rec.get("Actual Result", "")).startswith("OPEN SECURITY FINDING")
    ]
    if open_findings:
        f_start = r_ptr + 20
        ws1.merge_cells(f"A{f_start}:H{f_start}")
        ws1[f"A{f_start}"] = f"OPEN SECURITY FINDINGS ({len(open_findings)} Hardening Gaps Detected — App Unmodified Per Scope)"
        ws1[f"A{f_start}"].font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        ws1[f"A{f_start}"].fill = red_hdr_fill
        ws1[f"A{f_start}"].alignment = Alignment(horizontal="left", vertical="center")
        ws1.row_dimensions[f_start].height = 24

        fh_row = f_start + 1
        f_headers = ["Test Case ID", "Module", "Severity", "Security Control Evaluated", "Observed Finding"]
        ws1.row_dimensions[fh_row].height = 24
        for ci, htxt in enumerate(f_headers, 1):
            c = ws1.cell(row=fh_row, column=ci, value=htxt)
            c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
            c.fill = table_hdr_fill
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = border
        for mcol in (6, 7):
            mc = ws1.cell(row=fh_row, column=mcol)
            mc.fill = table_hdr_fill
            mc.border = border
        ws1.merge_cells(start_row=fh_row, start_column=5, end_row=fh_row, end_column=7)
        c_st_hdr = ws1.cell(row=fh_row, column=8, value="Finding Status")
        c_st_hdr.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c_st_hdr.fill = table_hdr_fill
        c_st_hdr.alignment = Alignment(horizontal="center", vertical="center")
        c_st_hdr.border = border

        for f_idx, frec in enumerate(open_findings):
            fr = fh_row + 1 + f_idx
            ws1.row_dimensions[fr].height = 28
            ws1.merge_cells(start_row=fr, start_column=5, end_row=fr, end_column=7)
            vals = [
                (1, frec["Test Case ID"]),
                (2, frec["Module"]),
                (3, frec["Severity"]),
                (4, frec["Feature"]),
                (5, frec["Actual Result"]),
                (8, "OPEN"),
            ]
            for ci, v in vals:
                cell = ws1.cell(row=fr, column=ci, value=v)
                cell.border = border
                if ci == 8:
                    cell.fill = fail_fill
                    cell.font = fail_font
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                else:
                    cell.fill = zebra_fill if f_idx % 2 == 1 else white_fill
                    cell.font = Font(name="Calibri", size=9, bold=(ci == 1))
                    cell.alignment = Alignment(horizontal="center" if ci in (1, 3) else "left", vertical="center", wrap_text=True)
            for mcol in (6, 7):
                ws1.cell(row=fr, column=mcol).border = border

    s1_widths = [30, 34, 15, 13, 13, 13, 16, 18]
    for i, w in enumerate(s1_widths, 1):
        ws1.column_dimensions[get_column_letter(i)].width = w
    ws1.freeze_panes = "A11"

    # ═══════════════════════════════════════════════════════════════════════════
    # SHEET 2: 300 Test Cases Detail (19 Required Columns)
    # ═══════════════════════════════════════════════════════════════════════════
    ws2 = wb.create_sheet("300 Test Cases Detail")
    ws2.views.sheetView[0].showGridLines = True

    ws2.row_dimensions[1].height = 28
    for c_idx, col_name in enumerate(EXCEL_COLUMNS, 1):
        c = ws2.cell(row=1, column=c_idx, value=col_name)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = table_hdr_fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border

    for r_idx, rec in enumerate(records, 2):
        row_fill = zebra_fill if r_idx % 2 == 1 else white_fill
        ws2.row_dimensions[r_idx].height = 34
        for c_idx, col_name in enumerate(EXCEL_COLUMNS, 1):
            val = rec.get(col_name, "")
            cell = ws2.cell(row=r_idx, column=c_idx, value=val)
            cell.border = border
            if col_name == "Execution Status":
                if val == "PASS":
                    cell.fill = pass_fill
                    cell.font = pass_font
                elif val == "FAIL":
                    cell.fill = fail_fill
                    cell.font = fail_font
                else:
                    cell.fill = skip_fill
                    cell.font = skip_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.fill = row_fill
                cell.font = Font(name="Calibri", size=10, bold=(col_name == "Test Case ID"))
                if col_name in ("Test Case ID", "Priority", "Severity", "Execution Time", "Requirement ID"):
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                if col_name == "Execution Time":
                    cell.number_format = "0.00"

    # Conditional formatting rules on Execution Status column K
    status_range = f"K2:K{last_detail_row}"
    ws2.conditional_formatting.add(status_range, CellIsRule(operator="equal", formula=['"PASS"'], fill=pass_fill, font=pass_font))
    ws2.conditional_formatting.add(status_range, CellIsRule(operator="equal", formula=['"FAIL"'], fill=fail_fill, font=fail_font))
    ws2.conditional_formatting.add(status_range, CellIsRule(operator="equal", formula=['"SKIPPED"'], fill=skip_fill, font=skip_font))

    col_widths = [
        14, 24, 18, 26, 48, 28, 44, 28, 36, 44,
        16, 13, 12, 15, 28, 24, 22, 16, 32,
    ]
    for i, w in enumerate(col_widths, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:S{last_detail_row}"

    wb.save(out_xlsx)
    return out_xlsx


def generate_all_reports() -> List[Path]:
    generated: List[Path] = []
    missing: List[Path] = []
    for suite_key, xlsx_name in get_active_targets():
        json_path = RESULTS_DIR / f"{suite_key}_results.json"
        if not json_path.exists():
            print(f"[EXCEL][WARN] Missing {json_path}; skipping {xlsx_name}.")
            missing.append(json_path)
            continue
        out_path = REPORTS_DIR / xlsx_name
        _build_workbook(json_path, out_path)
        print(f"[EXCEL] Generated {out_path}")
        generated.append(out_path)
    if missing:
        raise FileNotFoundError(
            "Missing execution results JSON(s): " + ", ".join(str(p) for p in missing)
        )
    return generated


if __name__ == "__main__":
    generate_all_reports()
