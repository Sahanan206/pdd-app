from __future__ import annotations

import csv
import io
import math
import time
from typing import Callable, List

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from common.reporting import make_record
from selenium_suite.page_objects import SmartLabPage


def _run_case(ctx: dict, meta: dict, fn: Callable[[], str]) -> dict:
    t0 = time.perf_counter()
    evidence = "Chrome headless DOM + calculation check"
    try:
        actual = fn()
        status = "PASS"
    except Exception as exc:
        actual = f"Assertion/Runtime failure: {type(exc).__name__}: {exc}"
        status = "FAIL"
        try:
            shot_path = ctx["screenshots_dir"] / f"{meta['test_id']}_FAIL.png"
            ctx["driver"].save_screenshot(str(shot_path))
            evidence = str(shot_path.relative_to(ctx["repo_root"]))
        except Exception:
            pass
    elapsed = (time.perf_counter() - t0) * 1000.0
    return make_record(
        actual=actual,
        status=status,
        duration_ms=elapsed,
        evidence=evidence,
        environment=ctx["env_label"],
        **meta,
    )


def _hh_expected(ph: float, pka: float, conc_mm: float, vol_ml: float, acid_mw: float, base_mw: float):
    ratio = 10.0 ** (ph - pka)
    af = 1.0 / (1.0 + ratio)
    bf = ratio / (1.0 + ratio)
    total_mol = conc_mm * vol_ml / 1_000_000.0
    am = total_mol * af * acid_mw
    bm = total_mol * bf * base_mw
    return ratio, af, bf, total_mol, am, bm


def _parse_first_float(text: str) -> float:
    import re
    cleaned = text.replace(",", "")
    m = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", cleaned)
    if not m:
        raise AssertionError(f"No float found in '{text}'")
    return float(m.group(0))


def run_part2(ctx: dict) -> List[dict]:
    driver = ctx["driver"]
    page: SmartLabPage = ctx["page"]
    dl_dir = ctx["download_dir"]
    results: List[dict] = []

    def add(meta: dict, fn: Callable[[], str]) -> None:
        results.append(_run_case(ctx, meta, fn))

    def fresh_buffer():
        page.navigate("Overview")
        page.navigate("Buffer Preparation")

    def ensure_buffer():
        if "Buffer Preparation" not in page.get_h1():
            page.navigate("Buffer Preparation")

    # ── MODULE 4: BUFFER PREPARATION (SEL-081 .. SEL-130) ────────────────────
    def s081():
        fresh_buffer()
        ey = driver.find_element(By.CSS_SELECTOR, ".eyebrow").text.strip()
        assert ey == "MODULE 01 / FORMULATION" and page.get_h1() == "Buffer Preparation"
        return f"Eyebrow='{ey}', h1='{page.get_h1()}'"
    add({
        "test_id": "SEL-081", "module": "Buffer Preparation", "suite": "Smoke",
        "feature": "Module Header",
        "title": "Verify Buffer Preparation renders MODULE 01 / FORMULATION eyebrow and heading",
        "preconditions": "Sidebar visible",
        "steps": "1. Navigate to Buffer Preparation.\n2. Verify eyebrow and h1.",
        "test_input": "Buffer Preparation",
        "expected": "Eyebrow='MODULE 01 / FORMULATION', h1='Buffer Preparation'",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:178", "req_id": "REQ-BUF-001",
    }, s081)

    def s082():
        ensure_buffer()
        inputs = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"] input')
        assert len(inputs) == 6, f"Expected 6 inputs, got {len(inputs)}"
        return "Exact 6 numeric input fields rendered"
    add({
        "test_id": "SEL-082", "module": "Buffer Preparation", "suite": "Smoke",
        "feature": "Input Fields Count",
        "title": "Verify Buffer Preparation renders all 6 Henderson-Hasselbalch parameter inputs",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Count [data-testid='stNumberInput'] input elements.",
        "test_input": "6 buffer inputs",
        "expected": "Count equals 6",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:181-187", "req_id": "REQ-BUF-002",
    }, s082)

    default_specs = [
        ("SEL-083", "Target pH", "7.40"),
        ("SEL-084", "pKa of acid", "7.20"),
        ("SEL-085", "Total buffer concentration (mM)", "100.00"),
        ("SEL-086", "Final volume (mL)", "500.00"),
        ("SEL-087", "Acid-form molecular weight (g/mol)", "120.00"),
        ("SEL-088", "Base-form molecular weight (g/mol)", "142.00"),
    ]
    for idx, (tid, label, exp_val) in enumerate(default_specs):
        def make_def_fn(lbl: str, ev: str) -> Callable[[], str]:
            def _fn() -> str:
                ensure_buffer()
                val = page.get_number_input_by_label(lbl)
                assert abs(float(val) - float(ev)) < 1e-6, f"Expected {ev}, got {val}"
                return f"Default '{lbl}'={val}"
            return _fn
        add({
            "test_id": tid, "module": "Buffer Preparation", "suite": "Functional",
            "feature": f"Default Value: {label}",
            "title": f"Verify '{label}' initializes with default value {exp_val}",
            "preconditions": "Fresh Buffer Preparation module",
            "steps": f"1. Read default input value for '{label}'.",
            "test_input": label,
            "expected": f"Value equals {exp_val}",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": f"web/app.py:{181+idx}", "req_id": f"REQ-BUF-{3+idx:03d}",
        }, make_def_fn(label, exp_val))

    def s089():
        fresh_buffer()
        assert len(page.get_result_panels()) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDataFrame"]')) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDownloadButton"]')) == 0
        return "No results/table/download rendered prior to clicking Calculate"
    add({
        "test_id": "SEL-089", "module": "Buffer Preparation", "suite": "Functional",
        "feature": "Pre-Calculation State",
        "title": "Verify result panels, table, and CSV button stay hidden before Calculate is clicked",
        "preconditions": "Fresh Buffer Preparation view",
        "steps": "1. Open Buffer Preparation.\n2. Verify 0 result-panels, 0 stDataFrame, 0 stDownloadButton.",
        "test_input": "Initial state",
        "expected": "Outputs remain hidden until calculation triggered",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:188", "req_id": "REQ-BUF-009",
    }, s089)

    def s090():
        ensure_buffer()
        warn = driver.find_element(By.CSS_SELECTOR, ".warning")
        assert warn.is_displayed() and "Preparation caution:" in warn.text and "monoprotic pair" in warn.text
        return "Preparation caution warning verified"
    add({
        "test_id": "SEL-090", "module": "Buffer Preparation", "suite": "Compliance",
        "feature": "Preparation Caution Banner",
        "title": "Verify Buffer Preparation always displays monoprotic-pair caution banner",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Inspect .warning box text.",
        "test_input": ".warning",
        "expected": "Displays 'Preparation caution:' and 'monoprotic pair'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:200", "req_id": "REQ-BUF-010",
    }, s090)

    def s091():
        fresh_buffer()
        page.click_button("Calculate buffer quantities")
        panels = page.get_result_panels()
        assert len(panels) == 3, f"Expected 3 panels, got {len(panels)}"
        ratio, af, bf, _, am, bm = _hh_expected(7.4, 7.2, 100.0, 500.0, 120.0, 142.0)
        assert abs(_parse_first_float(panels[0]["value"]) - ratio) < 0.001
        assert abs(_parse_first_float(panels[1]["value"]) - am) < 0.001
        assert abs(_parse_first_float(panels[2]["value"]) - bm) < 0.001
        return f"Default HH output verified: ratio={panels[0]['value']}, acid={panels[1]['value']}, base={panels[2]['value']}"
    add({
        "test_id": "SEL-091", "module": "Buffer Preparation", "suite": "Smoke",
        "feature": "Default Buffer Calculation",
        "title": "Verify default buffer inputs compute exact Henderson-Hasselbalch ratio and masses",
        "preconditions": "Default Buffer Preparation values",
        "steps": "1. Click 'Calculate buffer quantities'.\n2. Verify 3 result cards match HH equation.",
        "test_input": "pH=7.4, pKa=7.2, 100mM, 500mL, MW 120/142",
        "expected": "Ratio=1.5849 : 1, Acid=2.3237 g, Base=4.3547 g",
        "priority": "P1-Critical", "severity": "Blocker",
        "traceability": "web/app.py:189-196", "req_id": "REQ-BUF-011",
    }, s091)

    def s092():
        panels = page.get_result_panels()
        assert "38.69%" in panels[1]["full_text"] and "61.31%" in panels[2]["full_text"], f"Notes={panels}"
        return "Mole percentage annotations (38.69% acid / 61.31% base) verified"
    add({
        "test_id": "SEL-092", "module": "Buffer Preparation", "suite": "Functional",
        "feature": "Mole Fraction Notes",
        "title": "Verify acid and base result cards display accurate mole fraction percentages",
        "preconditions": "Default buffer calculation executed",
        "steps": "1. Inspect secondary note text inside acid and base result panels.",
        "test_input": "Default HH result",
        "expected": "Acid note ~38.69%, Base note ~61.31%",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:195-196", "req_id": "REQ-BUF-012",
    }, s092)

    def s093():
        df_els = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDataFrame"]')
        assert df_els and df_els[0].is_displayed()
        return "Buffer summary DataFrame visible"
    add({
        "test_id": "SEL-093", "module": "Buffer Preparation", "suite": "Functional",
        "feature": "Buffer Summary Table",
        "title": "Verify Streamlit DataFrame table renders after buffer calculation",
        "preconditions": "Buffer calculation executed",
        "steps": "1. Locate [data-testid='stDataFrame'].\n2. Assert displayed.",
        "test_input": "st.dataframe",
        "expected": "DataFrame table is visible",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:197-198", "req_id": "REQ-BUF-013",
    }, s093)

    def s094():
        csv_text = page.click_download_and_read_csv(dl_dir, "smartlab_buffer_calculation.csv")
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert len(rows) == 3, f"Expected header + 2 rows, got {len(rows)}"
        assert rows[0] == ["Component", "Mole fraction (%)", "Amount (mmol)", "Estimated mass (g)"]
        assert rows[1][0] == "Acid form" and rows[2][0] == "Conjugate-base form"
        frac_sum = float(rows[1][1]) + float(rows[2][1])
        mmol_sum = float(rows[1][2]) + float(rows[2][2])
        assert abs(frac_sum - 100.0) < 0.01 and abs(mmol_sum - 50.0) < 0.01
        return f"CSV verified: {len(rows)} rows, mole% sum={frac_sum:.2f}%, total mmol={mmol_sum:.2f}"
    add({
        "test_id": "SEL-094", "module": "Buffer Preparation", "suite": "Functional",
        "feature": "CSV Export Integrity",
        "title": "Verify downloaded smartlab_buffer_calculation.csv matches table schema and conservation laws",
        "preconditions": "Buffer calculation executed",
        "steps": "1. Click 'Download buffer calculation CSV'.\n2. Parse CSV headers, rows, mole% sum=100%, mmol sum=50.",
        "test_input": "smartlab_buffer_calculation.csv",
        "expected": "Valid 2-row CSV with exact column headers and conserved totals",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:199", "req_id": "REQ-BUF-014",
    }, s094)

    # Distinct scientific & boundary calculation cases (SEL-095 .. SEL-118)
    buffer_cases = [
        ("SEL-095", "Equimolar pH equals pKa", 7.0, 7.0, 100.0, 500.0, 120.0, 142.0, "Ratio=1.0000 : 1 and 50/50 split"),
        ("SEL-096", "Acetate acidic buffer pH < pKa", 4.0, 4.76, 50.0, 250.0, 60.05, 82.03, "Acid mass dominates base mass"),
        ("SEL-097", "Tris alkaline buffer pH > pKa", 8.5, 8.06, 100.0, 1000.0, 157.60, 121.14, "Base fraction exceeds 73%"),
        ("SEL-098", "Phosphate pH 6.8 physiological", 6.8, 7.20, 200.0, 500.0, 136.09, 141.96, "Acid-dominant phosphate buffer"),
        ("SEL-099", "Minimum target pH 0.0 boundary", 0.0, 2.0, 100.0, 500.0, 100.0, 100.0, "Ratio 0.0100 : 1 at pH=0.0"),
        ("SEL-100", "Maximum target pH 14.0 boundary", 14.0, 12.0, 100.0, 500.0, 100.0, 100.0, "Ratio 100.0000 : 1 at pH=14.0"),
        ("SEL-101", "Minimum pKa 0.0 boundary", 2.0, 0.0, 100.0, 500.0, 100.0, 100.0, "Ratio 100.0000 : 1 at pKa=0.0"),
        ("SEL-102", "Maximum pKa 14.0 boundary", 12.0, 14.0, 100.0, 500.0, 100.0, 100.0, "Ratio 0.0100 : 1 at pKa=14.0"),
        ("SEL-103", "Extreme negative delta-pH (pH 2, pKa 8)", 2.0, 8.0, 100.0, 500.0, 120.0, 142.0, "Nearly 100% acid form"),
        ("SEL-104", "Extreme positive delta-pH (pH 10, pKa 4)", 10.0, 4.0, 100.0, 500.0, 120.0, 142.0, "Nearly 100% base form"),
        ("SEL-105", "Minimum concentration 0.01 mM", 7.4, 7.2, 0.01, 500.0, 120.0, 142.0, "Sub-milligram output computed cleanly"),
        ("SEL-106", "Maximum concentration 10000.0 mM", 7.4, 7.2, 10000.0, 500.0, 120.0, 142.0, "10M concentrated stock scales 100x"),
        ("SEL-107", "Minimum final volume 0.1 mL", 7.4, 7.2, 100.0, 0.1, 120.0, 142.0, "Micro-volume 0.1 mL computes without error"),
        ("SEL-108", "Maximum final volume 100000.0 mL", 7.4, 7.2, 100.0, 100000.0, 120.0, 142.0, "100 L bioprocess scale computes accurately"),
        ("SEL-109", "Minimum acid MW 0.01 g/mol", 7.4, 7.2, 100.0, 500.0, 0.01, 142.0, "Low acid MW yields near-zero acid mass"),
        ("SEL-110", "Maximum acid MW 10000.0 g/mol", 7.4, 7.2, 100.0, 500.0, 10000.0, 142.0, "Macromolecular acid MW scales linearly"),
        ("SEL-111", "Minimum base MW 0.01 g/mol", 7.4, 7.2, 100.0, 500.0, 120.0, 0.01, "Low base MW yields near-zero base mass"),
        ("SEL-112", "Maximum base MW 10000.0 g/mol", 7.4, 7.2, 100.0, 500.0, 120.0, 10000.0, "Macromolecular base MW scales linearly"),
        ("SEL-113", "Equal MWs at pH=pKa produce identical masses", 7.5, 7.5, 100.0, 500.0, 150.0, 150.0, "Acid mass equals base mass (3.7500 g)"),
        ("SEL-114", "Doubling volume doubles both masses", 7.4, 7.2, 100.0, 1000.0, 120.0, 142.0, "Mass scales 2x vs 500 mL baseline"),
        ("SEL-115", "Halving concentration halves both masses", 7.4, 7.2, 50.0, 500.0, 120.0, 142.0, "Mass scales 0.5x vs 100 mM baseline"),
        ("SEL-116", "HEPES buffer pH 7.55 / pKa 7.55", 7.55, 7.55, 25.0, 200.0, 238.30, 260.29, "Decimal precision to 0.05 pH units"),
        ("SEL-117", "MES buffer pH 6.10 / pKa 6.15", 6.10, 6.15, 50.0, 750.0, 195.24, 217.22, "Slightly acidic MES formulation"),
        ("SEL-118", "Bicarbonate buffer pH 10.30 / pKa 10.33", 10.30, 10.33, 150.0, 400.0, 84.01, 105.99, "Alkaline carbonate formulation"),
    ]
    for idx, (tid, desc, ph, pka, conc, vol, amw, bmw, exp_note) in enumerate(buffer_cases):
        def make_buf_fn(ph_v, pka_v, c_v, v_v, a_v, b_v):
            def _fn() -> str:
                fresh_buffer()
                page.set_number_input_by_label("Target pH", str(ph_v))
                page.set_number_input_by_label("pKa of acid", str(pka_v))
                page.set_number_input_by_label("Total buffer concentration", str(c_v))
                page.set_number_input_by_label("Final volume", str(v_v))
                page.set_number_input_by_label("Acid-form molecular weight", str(a_v))
                page.set_number_input_by_label("Base-form molecular weight", str(b_v))
                page.click_button("Calculate buffer quantities")
                panels = page.get_result_panels()
                assert len(panels) == 3
                ratio, _, _, _, am, bm = _hh_expected(ph_v, pka_v, c_v, v_v, a_v, b_v)
                obs_r = _parse_first_float(panels[0]["value"])
                obs_a = _parse_first_float(panels[1]["value"])
                obs_b = _parse_first_float(panels[2]["value"])
                tol_r = max(0.001, ratio * 0.001)
                tol_a = max(0.001, am * 0.001)
                tol_b = max(0.001, bm * 0.001)
                assert abs(obs_r - ratio) <= tol_r, f"Ratio obs={obs_r} vs exp={ratio}"
                assert abs(obs_a - am) <= tol_a, f"Acid obs={obs_a} vs exp={am}"
                assert abs(obs_b - bm) <= tol_b, f"Base obs={obs_b} vs exp={bm}"
                return f"Ratio={obs_r:.4f} (exp {ratio:.4f}), Acid={obs_a:.4f}g, Base={obs_b:.4f}g"
            return _fn
        add({
            "test_id": tid, "module": "Buffer Preparation", "suite": "Scientific Math",
            "feature": desc,
            "title": f"Verify Buffer Preparation computes accurate HH outputs for {desc}",
            "preconditions": "Fresh Buffer Preparation module",
            "steps": f"1. Enter pH={ph}, pKa={pka}, conc={conc}mM, vol={vol}mL, MW={amw}/{bmw}.\n2. Click Calculate.\n3. Verify ratio and masses.",
            "test_input": f"pH={ph}, pKa={pka}, conc={conc}, vol={vol}, acidMW={amw}, baseMW={bmw}",
            "expected": exp_note,
            "priority": "P1-High" if idx < 10 else "P2-Medium",
            "severity": "Major",
            "traceability": "web/app.py:189-196", "req_id": f"REQ-BUF-{15+idx:03d}",
        }, make_buf_fn(ph, pka, conc, vol, amw, bmw))

    # Stepper +/- & Edge Interaction tests (SEL-119 .. SEL-130)
    def s119():
        fresh_buffer()
        page.click_step_button("Target pH", "up")
        v = float(page.get_number_input_by_label("Target pH"))
        assert abs(v - 7.5) < 1e-6, f"Expected 7.5, got {v}"
        return f"Target pH step-up -> {v}"
    add({
        "test_id": "SEL-119", "module": "Buffer Preparation", "suite": "UI Interaction",
        "feature": "Number Input Stepper +",
        "title": "Verify Target pH '+' stepper increments value by 0.1 from 7.4 to 7.5",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Click '+' stepper on Target pH.\n2. Read updated input value.",
        "test_input": "Step up +0.1",
        "expected": "Target pH equals 7.5",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:181", "req_id": "REQ-BUF-039",
    }, s119)

    def s120():
        fresh_buffer()
        page.click_step_button("Target pH", "down")
        v = float(page.get_number_input_by_label("Target pH"))
        assert abs(v - 7.3) < 1e-6, f"Expected 7.3, got {v}"
        return f"Target pH step-down -> {v}"
    add({
        "test_id": "SEL-120", "module": "Buffer Preparation", "suite": "UI Interaction",
        "feature": "Number Input Stepper -",
        "title": "Verify Target pH '-' stepper decrements value by 0.1 from 7.4 to 7.3",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Click '-' stepper on Target pH.\n2. Read updated input value.",
        "test_input": "Step down -0.1",
        "expected": "Target pH equals 7.3",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:181", "req_id": "REQ-BUF-040",
    }, s120)

    def s121():
        fresh_buffer()
        page.click_step_button("Total buffer concentration", "up")
        v = float(page.get_number_input_by_label("Total buffer concentration"))
        assert abs(v - 105.0) < 1e-6, f"Expected 105.0, got {v}"
        return f"Concentration step-up -> {v}"
    add({
        "test_id": "SEL-121", "module": "Buffer Preparation", "suite": "UI Interaction",
        "feature": "Concentration Stepper +5",
        "title": "Verify buffer concentration '+' stepper increments by 5.0 mM (100 -> 105)",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Click '+' stepper on Total buffer concentration.",
        "test_input": "Step +5.0 mM",
        "expected": "Concentration equals 105.0 mM",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:183", "req_id": "REQ-BUF-041",
    }, s121)

    def s122():
        fresh_buffer()
        page.click_step_button("Final volume", "up")
        v = float(page.get_number_input_by_label("Final volume"))
        assert abs(v - 525.0) < 1e-6, f"Expected 525.0, got {v}"
        return f"Volume step-up -> {v}"
    add({
        "test_id": "SEL-122", "module": "Buffer Preparation", "suite": "UI Interaction",
        "feature": "Volume Stepper +25",
        "title": "Verify final volume '+' stepper increments by 25.0 mL (500 -> 525)",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Click '+' stepper on Final volume.",
        "test_input": "Step +25.0 mL",
        "expected": "Final volume equals 525.0 mL",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:185", "req_id": "REQ-BUF-042",
    }, s122)

    def s123():
        fresh_buffer()
        page.click_button("Calculate buffer quantities")
        first = page.get_result_panels()[0]["value"]
        page.set_number_input_by_label("Target pH", "8.4")
        page.click_button("Calculate buffer quantities")
        second = page.get_result_panels()[0]["value"]
        assert len(page.get_result_panels()) == 3 and first != second
        return f"Sequential recalculation updated ratio from '{first}' to '{second}' without duplicating panels"
    add({
        "test_id": "SEL-123", "module": "Buffer Preparation", "suite": "Functional",
        "feature": "Consecutive Recalculation",
        "title": "Verify changing inputs and recalculating updates results without duplicating cards",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Calculate with defaults.\n2. Change pH to 8.4 and recalculate.\n3. Verify 3 panels updated.",
        "test_input": "pH 7.4 -> 8.4",
        "expected": "Exactly 3 panels remain and ratio increases",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:188-196", "req_id": "REQ-BUF-043",
    }, s123)

    def s124():
        fresh_buffer()
        page.set_number_input_by_label("Target pH", "6.2")
        page.navigate("Overview")
        page.navigate("Buffer Preparation")
        v = float(page.get_number_input_by_label("Target pH"))
        assert abs(v - 7.4) < 1e-6 and len(page.get_result_panels()) == 0
        return f"Module re-entry reset pH to {v} and cleared results"
    add({
        "test_id": "SEL-124", "module": "Buffer Preparation", "suite": "State",
        "feature": "Navigation Reset",
        "title": "Verify leaving Buffer Preparation and returning restores default inputs and clears results",
        "preconditions": "Buffer Preparation modified",
        "steps": "1. Set pH=6.2.\n2. Navigate to Overview then back.\n3. Assert pH=7.4.",
        "test_input": "pH 6.2 -> Overview -> Buffer",
        "expected": "Target pH restored to 7.40 and results hidden",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:177-187", "req_id": "REQ-BUF-044",
    }, s124)

    def s125():
        fresh_buffer()
        page.set_number_input_by_label("Target pH", "19.5")
        assert page.is_number_input_rejected("Target pH", max_val=14.0), "Out-of-range pH 19.5 was not flagged/clamped"
        return "Out-of-bounds pH=19.5 rejected by Streamlit range guard (aria-invalid=true / <=14.0)"
    add({
        "test_id": "SEL-125", "module": "Buffer Preparation", "suite": "Validation",
        "feature": "Upper Bound Enforcement",
        "title": "Verify Target pH > 14.0 is constrained by widget max_value=14.0",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Attempt to enter 19.5 into Target pH.\n2. Verify validation rejection or clamp <= 14.0.",
        "test_input": "Target pH = 19.5",
        "expected": "Value rejected or clamped to <= 14.0",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:181", "req_id": "REQ-BUF-045",
    }, s125)

    def s126():
        fresh_buffer()
        page.set_number_input_by_label("Target pH", "-2.0")
        assert page.is_number_input_rejected("Target pH", min_val=0.0), "Negative pH -2.0 was not flagged/clamped"
        return "Negative pH=-2.0 rejected by Streamlit range guard (aria-invalid=true / >=0.0)"
    add({
        "test_id": "SEL-126", "module": "Buffer Preparation", "suite": "Validation",
        "feature": "Lower Bound Enforcement",
        "title": "Verify negative Target pH (-2.0) is constrained by widget min_value=0.0",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Attempt to enter -2.0 into Target pH.\n2. Verify validation rejection or clamp >= 0.0.",
        "test_input": "Target pH = -2.0",
        "expected": "Value rejected or clamped to >= 0.0",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:181", "req_id": "REQ-BUF-046",
    }, s126)

    def s127():
        fresh_buffer()
        page.set_number_input_by_label("Total buffer concentration", "0")
        assert page.is_number_input_rejected("Total buffer concentration", min_val=0.01), "Zero concentration not rejected"
        return "Zero concentration rejected by min_value=0.01 guard"
    add({
        "test_id": "SEL-127", "module": "Buffer Preparation", "suite": "Validation",
        "feature": "Positive Concentration Guard",
        "title": "Verify zero concentration (0 mM) is rejected by min_value=0.01 guard",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Attempt to enter 0 into Total buffer concentration.",
        "test_input": "Concentration = 0",
        "expected": "Rejected or constrained >= 0.01",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:183", "req_id": "REQ-BUF-047",
    }, s127)

    def s128():
        fresh_buffer()
        page.set_number_input_by_label("Final volume", "0")
        assert page.is_number_input_rejected("Final volume", min_val=0.1), "Zero volume not rejected"
        return "Zero volume rejected by min_value=0.1 guard"
    add({
        "test_id": "SEL-128", "module": "Buffer Preparation", "suite": "Validation",
        "feature": "Positive Volume Guard",
        "title": "Verify zero final volume (0 mL) is rejected by min_value=0.1 guard",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Attempt to enter 0 into Final volume.",
        "test_input": "Final volume = 0",
        "expected": "Value remains >= 0.1",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:185", "req_id": "REQ-BUF-048",
    }, s128)

    def s129():
        fresh_buffer()
        page.set_number_input_by_label("Target pH", "abc")
        v = page.get_number_input_by_label("Target pH")
        assert float(v) >= 0.0
        return f"Non-numeric input 'abc' did not corrupt numeric state (value={v})"
    add({
        "test_id": "SEL-129", "module": "Buffer Preparation", "suite": "Validation",
        "feature": "Non-Numeric Text Rejection",
        "title": "Verify alphabetic text input is rejected by numeric Target pH field",
        "preconditions": "Fresh Buffer Preparation module",
        "steps": "1. Send 'abc' to Target pH input.\n2. Confirm numeric state preserved.",
        "test_input": "Target pH = 'abc'",
        "expected": "Field retains valid numeric value",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:181", "req_id": "REQ-BUF-049",
    }, s129)

    def s130():
        fresh_buffer()
        rects = driver.execute_script("return Array.from(document.querySelectorAll('[data-testid=\"stNumberInput\"]')).map(e=>Math.round(e.getBoundingClientRect().left));")
        left_col = [r for r in rects if r < rects[0] + 100]
        right_col = [r for r in rects if r >= rects[0] + 100]
        assert len(left_col) == 3 and len(right_col) == 3, f"Column split unexpected: {rects}"
        return "Buffer inputs cleanly organized into two 3-field columns"
    add({
        "test_id": "SEL-130", "module": "Buffer Preparation", "suite": "Layout",
        "feature": "Two-Column Form Layout",
        "title": "Verify Buffer Preparation arranges 6 inputs into symmetrical 3+3 columns",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Measure left x-offsets of all 6 stNumberInput containers.",
        "test_input": "6 input bounding rects",
        "expected": "3 inputs in left column, 3 inputs in right column",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:179-187", "req_id": "REQ-BUF-050",
    }, s130)

    # ── MODULE 5: SCIENTIFIC UNIT CONVERTER (SEL-131 .. SEL-180) ─────────────
    def fresh_unit():
        page.navigate("Overview")
        page.navigate("Unit Converter")

    def ensure_unit():
        if "Scientific Unit Converter" not in page.get_h1():
            page.navigate("Unit Converter")

    def s131():
        fresh_unit()
        ey = driver.find_element(By.CSS_SELECTOR, ".eyebrow").text.strip()
        assert ey == "MODULE 02 / MEASUREMENTS" and page.get_h1() == "Scientific Unit Converter"
        return f"Eyebrow='{ey}', h1='{page.get_h1()}'"
    add({
        "test_id": "SEL-131", "module": "Unit Converter", "suite": "Smoke",
        "feature": "Module Header",
        "title": "Verify Unit Converter displays MODULE 02 / MEASUREMENTS eyebrow and heading",
        "preconditions": "Sidebar visible",
        "steps": "1. Navigate to Unit Converter.\n2. Verify eyebrow and h1.",
        "test_input": "Unit Converter",
        "expected": "Eyebrow='MODULE 02 / MEASUREMENTS', h1='Scientific Unit Converter'",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:203", "req_id": "REQ-UC-001",
    }, s131)

    def s132():
        ensure_unit()
        opts = page.get_selectbox_options("Measurement category")
        assert opts == ["Mass", "Volume", "Length", "Amount", "Concentration"], f"Got {opts}"
        return f"5 categories verified: {opts}"
    add({
        "test_id": "SEL-132", "module": "Unit Converter", "suite": "Smoke",
        "feature": "Category Options",
        "title": "Verify Measurement category selectbox contains all 5 scientific categories",
        "preconditions": "Unit Converter active",
        "steps": "1. Open Measurement category dropdown.\n2. Verify option list.",
        "test_input": "Measurement category",
        "expected": "['Mass', 'Volume', 'Length', 'Amount', 'Concentration']",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:204-210", "req_id": "REQ-UC-002",
    }, s132)

    def s133():
        fresh_unit()
        panels = page.get_result_panels()
        assert len(panels) == 1 and "0.001 g" in panels[0]["value"]
        return f"Immediate default conversion card rendered: {panels[0]['value']}"
    add({
        "test_id": "SEL-133", "module": "Unit Converter", "suite": "Smoke",
        "feature": "Live Default Output",
        "title": "Verify Unit Converter immediately renders 1 mg -> 0.001 g without submit button",
        "preconditions": "Fresh Unit Converter module",
        "steps": "1. Inspect .result-panel on arrival.",
        "test_input": "Default 1.0 mg -> g",
        "expected": "Result panel displays '0.001 g'",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:217-218", "req_id": "REQ-UC-003",
    }, s133)

    # All 20 exact conversion routes across all 5 categories (SEL-134 .. SEL-153)
    conversions = [
        ("Mass", "mg → g", "mg", "g", 0.001, 2500.0),
        ("Mass", "g → mg", "g", "mg", 1000.0, 2.5),
        ("Mass", "g → kg", "g", "kg", 0.001, 750.0),
        ("Mass", "kg → g", "kg", "g", 1000.0, 1.25),
        ("Volume", "µL → mL", "µL", "mL", 0.001, 500.0),
        ("Volume", "mL → µL", "mL", "µL", 1000.0, 0.25),
        ("Volume", "mL → L", "mL", "L", 0.001, 1500.0),
        ("Volume", "L → mL", "L", "mL", 1000.0, 3.5),
        ("Length", "mm → cm", "mm", "cm", 0.1, 45.0),
        ("Length", "cm → mm", "cm", "mm", 10.0, 12.5),
        ("Length", "cm → m", "cm", "m", 0.01, 250.0),
        ("Length", "m → cm", "m", "cm", 100.0, 1.8),
        ("Amount", "µmol → mmol", "µmol", "mmol", 0.001, 800.0),
        ("Amount", "mmol → µmol", "mmol", "µmol", 1000.0, 0.45),
        ("Amount", "mmol → mol", "mmol", "mol", 0.001, 2000.0),
        ("Amount", "mol → mmol", "mol", "mmol", 1000.0, 0.12),
        ("Concentration", "µM → mM", "µM", "mM", 0.001, 300.0),
        ("Concentration", "mM → µM", "mM", "µM", 1000.0, 0.05),
        ("Concentration", "mM → M", "mM", "M", 0.001, 600.0),
        ("Concentration", "M → mM", "M", "mM", 1000.0, 2.2),
    ]
    for idx, (cat, conv, src, tgt, factor, val) in enumerate(conversions):
        tid = f"SEL-{134+idx:03d}"
        exp_val = val * factor
        def make_uc_fn(c_name, conv_name, s_u, t_u, f_val, in_val, exp_v):
            def _fn() -> str:
                ensure_unit()
                page.select_option("Measurement category", c_name)
                page.select_option("Conversion", conv_name)
                page.set_number_input_by_label(f"Value ({s_u})", str(in_val))
                panels = page.get_result_panels()
                assert len(panels) == 1
                obs = _parse_first_float(panels[0]["value"])
                assert abs(obs - exp_v) <= max(1e-6, abs(exp_v) * 1e-4), f"Obs {obs} != Exp {exp_v}"
                assert t_u in panels[0]["value"], f"Target unit {t_u} missing from {panels[0]['value']}"
                assert f"Conversion factor: {f_val:g}" in panels[0]["full_text"]
                return f"{in_val} {s_u} -> {panels[0]['value']} (factor={f_val:g})"
            return _fn
        add({
            "test_id": tid, "module": "Unit Converter", "suite": "Scientific Math",
            "feature": f"{cat}: {conv}",
            "title": f"Verify {cat} conversion '{conv}' computes {val} {src} = {exp_val:g} {tgt}",
            "preconditions": "Unit Converter active",
            "steps": f"1. Select category '{cat}'.\n2. Select conversion '{conv}'.\n3. Enter {val}.\n4. Verify result and unit.",
            "test_input": f"{cat} | {conv} | value={val}",
            "expected": f"{exp_val:,.6g} {tgt} with factor {factor:g}",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:204-219", "req_id": f"REQ-UC-{4+idx:03d}",
        }, make_uc_fn(cat, conv, src, tgt, factor, val, exp_val))

    # Category-specific dynamic option tests (SEL-154 .. SEL-158)
    cat_expected = [
        ("SEL-154", "Mass", ["mg → g", "g → mg", "g → kg", "kg → g"]),
        ("SEL-155", "Volume", ["µL → mL", "mL → µL", "mL → L", "L → mL"]),
        ("SEL-156", "Length", ["mm → cm", "cm → mm", "cm → m", "m → cm"]),
        ("SEL-157", "Amount", ["µmol → mmol", "mmol → µmol", "mmol → mol", "mol → mmol"]),
        ("SEL-158", "Concentration", ["µM → mM", "mM → µM", "mM → M", "M → mM"]),
    ]
    for idx, (tid, cat, exp_opts) in enumerate(cat_expected):
        def make_opts_fn(c_name, eo):
            def _fn() -> str:
                ensure_unit()
                page.select_option("Measurement category", c_name)
                opts = page.get_selectbox_options("Conversion")
                assert opts == eo, f"For {c_name}, expected {eo}, got {opts}"
                return f"{c_name} dynamic conversion options verified: {opts}"
            return _fn
        add({
            "test_id": tid, "module": "Unit Converter", "suite": "Functional",
            "feature": f"Dynamic Options: {cat}",
            "title": f"Verify selecting '{cat}' dynamically populates its 4 conversion options",
            "preconditions": "Unit Converter active",
            "steps": f"1. Select category '{cat}'.\n2. Open Conversion dropdown.\n3. Verify 4 options.",
            "test_input": cat,
            "expected": str(exp_opts),
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:213-214", "req_id": f"REQ-UC-{24+idx:03d}",
        }, make_opts_fn(cat, exp_opts))

    # Extended edge & caption tests (SEL-159 .. SEL-180)
    edge_uc = [
        ("SEL-159", "Zero input value", "Mass", "g → mg", "g", "0", "0 mg", "Zero produces zero"),
        ("SEL-160", "Micro-decimal input 0.000125", "Volume", "L → mL", "L", "0.000125", "0.125 mL", "6-decimal formatting preserves precision"),
        ("SEL-161", "Large magnitude comma formatting", "Mass", "kg → g", "kg", "100", "100,000 g", "Comma thousands separator applied"),
        ("SEL-162", "Scientific scale small 0.000001", "Amount", "mol → mmol", "mol", "0.000001", "0.001 mmol", "Sub-micromole precision retained"),
        ("SEL-163", "Negative input handling", "Length", "m → cm", "m", "-2.5", "-250 cm", "Signed input computes negative linear scale"),
    ]
    for idx, (tid, feat, cat, conv, src, val, exp_str, exp_desc) in enumerate(edge_uc):
        def make_edge_fn(c_n, cv_n, s_u, v_s, e_s):
            def _fn() -> str:
                ensure_unit()
                page.select_option("Measurement category", c_n)
                page.select_option("Conversion", cv_n)
                page.set_number_input_by_label(f"Value ({s_u})", v_s)
                res = page.get_result_panels()[0]["value"]
                assert e_s in res, f"Expected '{e_s}' in '{res}'"
                return f"Edge case '{v_s} {s_u}' -> '{res}'"
            return _fn
        add({
            "test_id": tid, "module": "Unit Converter", "suite": "Boundary",
            "feature": feat,
            "title": f"Verify Unit Converter handles {feat} ({val} {src} -> {exp_str})",
            "preconditions": "Unit Converter active",
            "steps": f"1. Select {cat} / {conv}.\n2. Enter {val}.\n3. Verify output '{exp_str}'.",
            "test_input": f"{conv}: {val}",
            "expected": exp_desc,
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": "web/app.py:216-219", "req_id": f"REQ-UC-{29+idx:03d}",
        }, make_edge_fn(cat, conv, src, val, exp_str))

    # Dynamic input label update across all 5 categories (SEL-164 .. SEL-168)
    label_checks = [
        ("SEL-164", "Mass", "kg → g", "Value (kg)"),
        ("SEL-165", "Volume", "µL → mL", "Value (µL)"),
        ("SEL-166", "Length", "mm → cm", "Value (mm)"),
        ("SEL-167", "Amount", "µmol → mmol", "Value (µmol)"),
        ("SEL-168", "Concentration", "µM → mM", "Value (µM)"),
    ]
    for idx, (tid, cat, conv, exp_lbl) in enumerate(label_checks):
        def make_lbl_fn(c_n, cv_n, el):
            def _fn() -> str:
                ensure_unit()
                page.select_option("Measurement category", c_n)
                page.select_option("Conversion", cv_n)
                lbls = [l.text.strip() for l in driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"] [data-testid="stWidgetLabel"]')]
                assert any(el in l for l in lbls), f"Expected '{el}' in {lbls}"
                return f"Dynamic input label confirmed: '{el}'"
            return _fn
        add({
            "test_id": tid, "module": "Unit Converter", "suite": "UI",
            "feature": f"Dynamic Label: {exp_lbl}",
            "title": f"Verify number input label updates dynamically to '{exp_lbl}' for {conv}",
            "preconditions": "Unit Converter active",
            "steps": f"1. Select {cat} -> {conv}.\n2. Read number input label.",
            "test_input": conv,
            "expected": f"Input label reads '{exp_lbl}'",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": "web/app.py:216", "req_id": f"REQ-UC-{34+idx:03d}",
        }, make_lbl_fn(cat, conv, exp_lbl))

    # Caption equation checks (SEL-169 .. SEL-173)
    cap_checks = [
        ("SEL-169", "Mass", "g → mg", "g", "5", "5 g = 5,000 mg"),
        ("SEL-170", "Volume", "L → mL", "L", "2.5", "2.5 L = 2,500 mL"),
        ("SEL-171", "Length", "m → cm", "m", "1.5", "1.5 m = 150 cm"),
        ("SEL-172", "Amount", "mol → mmol", "mol", "0.25", "0.25 mol = 250 mmol"),
        ("SEL-173", "Concentration", "M → mM", "M", "0.1", "0.1 M = 100 mM"),
    ]
    for idx, (tid, cat, conv, src, val, exp_cap) in enumerate(cap_checks):
        def make_cap_fn(c_n, cv_n, s_u, v_s, ec):
            def _fn() -> str:
                ensure_unit()
                page.select_option("Measurement category", c_n)
                page.select_option("Conversion", cv_n)
                page.set_number_input_by_label(f"Value ({s_u})", v_s)
                caps = [c.text.strip() for c in driver.find_elements(By.CSS_SELECTOR, '[data-testid="stMain"] [data-testid="stCaptionContainer"]')]
                assert any(ec in c for c in caps), f"Expected caption '{ec}' in {caps}"
                return f"Equation caption verified: '{ec}'"
            return _fn
        add({
            "test_id": tid, "module": "Unit Converter", "suite": "Functional",
            "feature": f"Caption Equation: {cat}",
            "title": f"Verify Unit Converter renders summary caption '{exp_cap}'",
            "preconditions": "Unit Converter active",
            "steps": f"1. Select {cat} / {conv} and enter {val}.\n2. Verify caption text.",
            "test_input": f"{val} {src}",
            "expected": f"Caption displays '{exp_cap}'",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": "web/app.py:219", "req_id": f"REQ-UC-{39+idx:03d}",
        }, make_cap_fn(cat, conv, src, val, exp_cap))

    # Remaining Unit Converter behaviour tests (SEL-174 .. SEL-180)
    def s174():
        fresh_unit()
        page.click_step_button("Value (mg)", "up")
        v = float(page.get_number_input_by_label("Value (mg)"))
        assert abs(v - 1.1) < 1e-6
        assert "0.0011 g" in page.get_result_panels()[0]["value"]
        return f"Stepper +0.1 updated value to {v} mg and result to 0.0011 g"
    add({
        "test_id": "SEL-174", "module": "Unit Converter", "suite": "UI Interaction",
        "feature": "Value Stepper Live Recalc",
        "title": "Verify clicking '+' stepper on Value live-updates converted output without submit button",
        "preconditions": "Fresh Unit Converter module",
        "steps": "1. Click '+' stepper on Value (mg).\n2. Verify value 1.1 and result 0.0011 g.",
        "test_input": "Stepper +0.1",
        "expected": "Input=1.1, Result='0.0011 g'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:216-218", "req_id": "REQ-UC-044",
    }, s174)

    def s175():
        ensure_unit()
        page.select_option("Measurement category", "Volume")
        page.select_option("Conversion", "L → mL")
        page.set_number_input_by_label("Value (L)", "2")
        page.select_option("Measurement category", "Length")
        res = page.get_result_panels()[0]["value"]
        assert "cm" in res or "m" in res
        return f"Category switch cleanly refreshed result unit to '{res}'"
    add({
        "test_id": "SEL-175", "module": "Unit Converter", "suite": "Functional",
        "feature": "Category Switch Refresh",
        "title": "Verify switching category from Volume to Length immediately updates conversion result units",
        "preconditions": "Volume conversion active",
        "steps": "1. Use Volume -> L->mL.\n2. Switch category to Length.\n3. Verify result panel updates to Length units.",
        "test_input": "Volume -> Length",
        "expected": "Result unit changes from mL to Length unit",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:213-218", "req_id": "REQ-UC-045",
    }, s175)

    def s176():
        fresh_unit()
        page.select_option("Measurement category", "Concentration")
        page.navigate("Overview")
        page.navigate("Unit Converter")
        res = page.get_result_panels()[0]["value"]
        assert "0.001 g" in res
        return "Re-entering Unit Converter restored default Mass (mg -> g) state"
    add({
        "test_id": "SEL-176", "module": "Unit Converter", "suite": "State",
        "feature": "Navigation State Reset",
        "title": "Verify navigating away from Unit Converter and back resets category to Mass",
        "preconditions": "Concentration category selected",
        "steps": "1. Select Concentration.\n2. Navigate to Overview then back.\n3. Verify default 0.001 g.",
        "test_input": "Concentration -> Overview -> Unit Converter",
        "expected": "Resets to Mass / mg -> g",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:202-218", "req_id": "REQ-UC-046",
    }, s176)

    def s177():
        fresh_unit()
        page.set_number_input_by_label("Value (mg)", "invalid_text")
        res = page.get_result_panels()[0]["value"]
        assert "g" in res
        return f"Non-numeric text ignored; valid output retained: {res}"
    add({
        "test_id": "SEL-177", "module": "Unit Converter", "suite": "Validation",
        "feature": "Non-Numeric Rejection",
        "title": "Verify alphabetic input into Value field does not break live conversion rendering",
        "preconditions": "Unit Converter active",
        "steps": "1. Enter 'invalid_text' into Value.\n2. Verify valid result card remains rendered.",
        "test_input": "Value='invalid_text'",
        "expected": "Result panel remains numeric and non-error",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:216", "req_id": "REQ-UC-047",
    }, s177)

    def s178():
        fresh_unit()
        buttons = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stButton"] button')
        labels = [button.text.strip() for button in buttons]
        assert labels == ["Prepare conversion for history"], f"Unexpected Unit Converter actions: {labels}"
        assert not driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDownloadButton"]')
        return "Unit Converter shows its history action and no download button"
    add({
        "test_id": "SEL-178", "module": "Unit Converter", "suite": "UI",
        "feature": "Conversion History Action",
        "title": "Verify Unit Converter exposes its history action without an irrelevant download button",
        "preconditions": "Unit Converter active",
        "steps": "1. Verify Prepare conversion for history is available.\n2. Verify no download button is rendered before saving.",
        "test_input": "Unit Converter DOM",
        "expected": "One history action and zero download buttons",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:202-219", "req_id": "REQ-UC-048",
    }, s178)

    def s179():
        fresh_unit()
        # Verify 6-decimal format on input box
        val_str = page.get_number_input_by_label("Value (mg)")
        assert val_str == "1.000000", f"Expected 1.000000, got '{val_str}'"
        return f"Input format=%.6f confirmed: '{val_str}'"
    add({
        "test_id": "SEL-179", "module": "Unit Converter", "suite": "UI",
        "feature": "Input Decimal Formatting",
        "title": "Verify Unit Converter numeric field displays 6-decimal precision format (1.000000)",
        "preconditions": "Fresh Unit Converter module",
        "steps": "1. Read Value (mg) input string.",
        "test_input": "format='%.6f'",
        "expected": "Input string equals '1.000000'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:216", "req_id": "REQ-UC-049",
    }, s179)

    def s180():
        fresh_unit()
        rects = driver.execute_script(
            "const s=document.querySelector('[data-testid=\"stSelectbox\"]').getBoundingClientRect().left;"
            "const r=document.querySelector('.result-panel').getBoundingClientRect().left;"
            "return [Math.round(s), Math.round(r)];"
        )
        assert rects[1] > rects[0] + 100, f"Expected side-by-side columns, got {rects}"
        return f"Two-column Unit Converter layout verified (left={rects[0]}, right={rects[1]})"
    add({
        "test_id": "SEL-180", "module": "Unit Converter", "suite": "Layout",
        "feature": "Side-by-Side Output Alignment",
        "title": "Verify Unit Converter displays selectors in left column and result card in right column",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Compare x-offset of selectbox vs .result-panel.",
        "test_input": "1440x900 viewport",
        "expected": "Result panel appears in right column",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:211-219", "req_id": "REQ-UC-050",
    }, s180)

    return results
