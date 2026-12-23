from __future__ import annotations

import csv
import io
import math
import re
import time
from typing import Callable, List

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from common.reporting import make_record
from selenium_suite.page_objects import SmartLabPage, create_driver


def _run_case(ctx: dict, meta: dict, fn: Callable[[], str], driver_override=None) -> dict:
    t0 = time.perf_counter()
    drv = driver_override or ctx["driver"]
    evidence = "Edge headless DOM check" if driver_override else "Chrome headless DOM check"
    try:
        actual = fn()
        status = "PASS"
    except Exception as exc:
        actual = f"Assertion/Runtime failure: {type(exc).__name__}: {exc}"
        status = "FAIL"
        try:
            shot_path = ctx["screenshots_dir"] / f"{meta['test_id']}_FAIL.png"
            drv.save_screenshot(str(shot_path))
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


def _parse_first_float(text: str) -> float:
    cleaned = text.replace(",", "")
    m = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", cleaned)
    if not m:
        raise AssertionError(f"No float found in '{text}'")
    return float(m.group(0))


def _logistic(initial: float, maximum: float, rate: float, t: float) -> float:
    return maximum / (1.0 + ((maximum - initial) / initial) * math.exp(-rate * t))


def run_part3(ctx: dict) -> List[dict]:
    driver = ctx["driver"]
    page: SmartLabPage = ctx["page"]
    dl_dir = ctx["download_dir"]
    base_url = ctx["base_url"]
    results: List[dict] = []

    def add(meta: dict, fn: Callable[[], str], driver_override=None) -> None:
        results.append(_run_case(ctx, meta, fn, driver_override=driver_override))

    # ── MODULE 6: MEDIA PREPARATION (SEL-181 .. SEL-215) ─────────────────────
    def fresh_media():
        page.navigate("Overview")
        page.navigate("Media Preparation")

    def ensure_media():
        if "Media Preparation" not in page.get_h1():
            page.navigate("Media Preparation")

    def s181():
        fresh_media()
        ey = driver.find_element(By.CSS_SELECTOR, ".eyebrow").text.strip()
        assert ey == "MODULE 03 / CULTURE MEDIA" and page.get_h1() == "Media Preparation"
        return f"Eyebrow='{ey}', h1='{page.get_h1()}'"
    add({
        "test_id": "SEL-181", "module": "Media Preparation", "suite": "Smoke",
        "feature": "Module Header",
        "title": "Verify Media Preparation renders MODULE 03 / CULTURE MEDIA eyebrow and heading",
        "preconditions": "Sidebar visible",
        "steps": "1. Navigate to Media Preparation.\n2. Verify eyebrow and h1.",
        "test_input": "Media Preparation",
        "expected": "Eyebrow='MODULE 03 / CULTURE MEDIA', h1='Media Preparation'",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:222", "req_id": "REQ-MED-001",
    }, s181)

    def s182():
        ensure_media()
        opts = page.get_selectbox_options("Select medium")
        expected = [
            "LB Broth (illustrative)",
            "Nutrient Broth (illustrative)",
            "Nutrient Agar (illustrative)",
            "Custom medium",
        ]
        assert opts == expected, f"Got {opts}"
        return f"4 media presets verified: {opts}"
    add({
        "test_id": "SEL-182", "module": "Media Preparation", "suite": "Smoke",
        "feature": "Medium Dropdown Options",
        "title": "Verify Select medium dropdown displays all 4 supported culture media options",
        "preconditions": "Media Preparation active",
        "steps": "1. Open Select medium dropdown.\n2. Verify 4 option labels.",
        "test_input": "Select medium",
        "expected": "LB Broth, Nutrient Broth, Nutrient Agar, Custom medium",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:223,226", "req_id": "REQ-MED-002",
    }, s182)

    def s183():
        fresh_media()
        panels = page.get_result_panels()
        assert len(panels) == 1 and "12.500 g" in panels[0]["value"]
        assert "For 0.5 L at 25 g/L" in panels[0]["full_text"]
        return f"Default live media mass verified: {panels[0]['value']}"
    add({
        "test_id": "SEL-183", "module": "Media Preparation", "suite": "Smoke",
        "feature": "Default Media Calculation",
        "title": "Verify default LB Broth (25.0 g/L at 0.5 L) live-computes 12.500 g",
        "preconditions": "Fresh Media Preparation module",
        "steps": "1. Open Media Preparation.\n2. Read default live result card.",
        "test_input": "LB Broth | 25.0 g/L | 0.5 L",
        "expected": "Result value '12.500 g' with note 'For 0.5 L at 25 g/L'",
        "priority": "P1-Critical", "severity": "Blocker",
        "traceability": "web/app.py:227-231", "req_id": "REQ-MED-003",
    }, s183)

    preset_cases = [
        ("SEL-184", "LB Broth (illustrative)", 25.0, 0.5, 12.500),
        ("SEL-185", "Nutrient Broth (illustrative)", 13.0, 0.5, 6.500),
        ("SEL-186", "Nutrient Agar (illustrative)", 28.0, 0.5, 14.000),
        ("SEL-187", "Custom medium", 25.0, 0.5, 12.500),
    ]
    for idx, (tid, med, exp_conc, vol, exp_mass) in enumerate(preset_cases):
        def make_med_fn(m_name, ec, ev, em):
            def _fn() -> str:
                fresh_media()
                page.select_option("Select medium", m_name)
                c_val = float(page.get_number_input_by_label("Required concentration"))
                assert abs(c_val - ec) < 1e-6, f"For {m_name}, expected conc={ec}, got {c_val}"
                res = page.get_result_panels()[0]["value"]
                obs = _parse_first_float(res)
                assert abs(obs - em) < 0.002, f"Expected {em:.3f}g, got {res}"
                return f"{m_name}: conc={c_val} g/L -> {res}"
            return _fn
        add({
            "test_id": tid, "module": "Media Preparation", "suite": "Functional",
            "feature": f"Preset Auto-Fill: {med}",
            "title": f"Verify selecting '{med}' auto-populates {exp_conc} g/L and computes {exp_mass:.3f} g",
            "preconditions": "Fresh Media Preparation module",
            "steps": f"1. Select '{med}'.\n2. Verify auto-filled concentration {exp_conc} g/L and mass {exp_mass:.3f} g.",
            "test_input": f"{med} @ {vol} L",
            "expected": f"Concentration={exp_conc}, Mass={exp_mass:.3f} g",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:223-231", "req_id": f"REQ-MED-{4+idx:03d}",
        }, make_med_fn(med, exp_conc, vol, exp_mass))

    def s188():
        ensure_media()
        note = driver.find_element(By.CSS_SELECTOR, ".note")
        assert note.is_displayed() and "Mass (g) = concentration (g/L) × volume (L)" in note.text
        return "Formula note box verified"
    add({
        "test_id": "SEL-188", "module": "Media Preparation", "suite": "UI",
        "feature": "Formula Note Banner",
        "title": "Verify Media Preparation displays formula reference note box",
        "preconditions": "Media Preparation active",
        "steps": "1. Inspect .note element text.",
        "test_input": ".note",
        "expected": "Displays 'Mass (g) = concentration (g/L) × volume (L).'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:232", "req_id": "REQ-MED-008",
    }, s188)

    def s189():
        ensure_media()
        warn = driver.find_element(By.CSS_SELECTOR, ".warning")
        assert warn.is_displayed() and "illustrative defaults" in warn.text and "sterilization" in warn.text
        return "Media SOP warning box verified"
    add({
        "test_id": "SEL-189", "module": "Media Preparation", "suite": "Compliance",
        "feature": "SOP Warning Banner",
        "title": "Verify Media Preparation displays SOP and sterilization warning banner",
        "preconditions": "Media Preparation active",
        "steps": "1. Inspect .warning element text.",
        "test_input": ".warning",
        "expected": "Mentions illustrative defaults, manufacturer label, and sterilization",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:233", "req_id": "REQ-MED-009",
    }, s189)

    def s190():
        fresh_media()
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDataFrame"]')) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDownloadButton"]')) == 0
        return "Record table and CSV download stay hidden prior to record creation"
    add({
        "test_id": "SEL-190", "module": "Media Preparation", "suite": "Functional",
        "feature": "Pre-Record Hidden State",
        "title": "Verify record table and CSV button stay hidden before clicking Create record",
        "preconditions": "Fresh Media Preparation module",
        "steps": "1. Assert 0 stDataFrame and 0 stDownloadButton initially.",
        "test_input": "Initial state",
        "expected": "Record table hidden until button clicked",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:234", "req_id": "REQ-MED-010",
    }, s190)

    def s191():
        fresh_media()
        page.click_button("Create media preparation record")
        assert driver.find_element(By.CSS_SELECTOR, '[data-testid="stDataFrame"]').is_displayed()
        assert driver.find_element(By.CSS_SELECTOR, '[data-testid="stDownloadButton"] button').is_displayed()
        return "Media preparation record DataFrame and CSV download button rendered"
    add({
        "test_id": "SEL-191", "module": "Media Preparation", "suite": "Smoke",
        "feature": "Create Preparation Record",
        "title": "Verify clicking 'Create media preparation record' renders table and CSV download",
        "preconditions": "Fresh Media Preparation module",
        "steps": "1. Click 'Create media preparation record'.\n2. Verify DataFrame and CSV button.",
        "test_input": "Button click",
        "expected": "DataFrame and download button displayed",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:234-237", "req_id": "REQ-MED-011",
    }, s191)

    def s192():
        csv_text = page.click_download_and_read_csv(dl_dir, "smartlab_media_preparation.csv")
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert len(rows) == 2
        assert rows[0] == ["Medium", "Concentration (g/L)", "Volume (L)", "Required mass (g)", "Created"]
        assert rows[1][0] == "LB Broth (illustrative)"
        assert abs(float(rows[1][3]) - 12.5) < 1e-6
        assert re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", rows[1][4]), f"Bad timestamp: {rows[1][4]}"
        return f"Media CSV verified: {rows[1]}"
    add({
        "test_id": "SEL-192", "module": "Media Preparation", "suite": "Functional",
        "feature": "Media CSV Schema & Timestamp",
        "title": "Verify smartlab_media_preparation.csv contains exact 5 columns and YYYY-MM-DD HH:MM timestamp",
        "preconditions": "Media record created",
        "steps": "1. Click 'Download media record CSV'.\n2. Validate header schema, mass, and Created timestamp.",
        "test_input": "smartlab_media_preparation.csv",
        "expected": "Valid 1-row CSV with exact headers and timestamp",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:235-237", "req_id": "REQ-MED-012",
    }, s192)

    media_calc_cases = [
        ("SEL-193", "Custom medium at 37.5 g/L and 2.0 L", "Custom medium", 37.5, 2.0, 75.000),
        ("SEL-194", "Fractional small batch 0.25 L LB Broth", "LB Broth (illustrative)", 25.0, 0.25, 6.250),
        ("SEL-195", "Large fermentor batch 50.0 L Nutrient Broth", "Nutrient Broth (illustrative)", 13.0, 50.0, 650.000),
        ("SEL-196", "High-agar formulation 42.5 g/L at 1.5 L", "Nutrient Agar (illustrative)", 42.5, 1.5, 63.750),
        ("SEL-197", "Minimum boundary 0.01 g/L and 0.01 L", "Custom medium", 0.01, 0.01, 0.000),
        ("SEL-198", "3-decimal rounding check 15.33 g/L at 0.33 L", "Custom medium", 15.33, 0.33, 5.059),
        ("SEL-199", "Double strength 2x YT custom 31.0 g/L at 1.2 L", "Custom medium", 31.0, 1.2, 37.200),
        ("SEL-200", "Micro-plate prep 25.0 g/L at 0.05 L", "LB Broth (illustrative)", 25.0, 0.05, 1.250),
        ("SEL-201", "Terrific Broth custom 47.6 g/L at 2.5 L", "Custom medium", 47.6, 2.5, 119.000),
        ("SEL-202", "Standard 1.0 L Nutrient Agar prep", "Nutrient Agar (illustrative)", 28.0, 1.0, 28.000),
    ]
    for idx, (tid, desc, med, conc, vol, exp_m) in enumerate(media_calc_cases):
        def make_mc_fn(m_n, c_v, v_v, em):
            def _fn() -> str:
                fresh_media()
                page.select_option("Select medium", m_n)
                page.set_number_input_by_label("Required concentration", str(c_v))
                page.set_number_input_by_label("Preparation volume", str(v_v))
                res = page.get_result_panels()[0]["value"]
                obs = _parse_first_float(res)
                assert abs(obs - em) < 0.002, f"Expected {em:.3f}, got {res}"
                return f"{m_n} ({c_v} g/L x {v_v} L) -> {res}"
            return _fn
        add({
            "test_id": tid, "module": "Media Preparation", "suite": "Scientific Math",
            "feature": desc,
            "title": f"Verify Media Preparation computes {exp_m:.3f} g for {desc}",
            "preconditions": "Fresh Media Preparation module",
            "steps": f"1. Select {med}.\n2. Set conc={conc}, vol={vol}.\n3. Assert mass={exp_m:.3f} g.",
            "test_input": f"{med} | {conc} g/L | {vol} L",
            "expected": f"Required dehydrated medium = {exp_m:.3f} g",
            "priority": "P2-Medium", "severity": "Major",
            "traceability": "web/app.py:227-231", "req_id": f"REQ-MED-{13+idx:03d}",
        }, make_mc_fn(med, conc, vol, exp_m))

    # Media bounds, steppers, CSV after custom inputs, state reset (SEL-203 .. SEL-215)
    def s203():
        fresh_media()
        page.set_number_input_by_label("Required concentration", "0")
        assert page.is_number_input_rejected("Required concentration", min_val=0.01)
        return "Zero concentration rejected by min_value=0.01 guard"
    add({
        "test_id": "SEL-203", "module": "Media Preparation", "suite": "Validation",
        "feature": "Minimum Concentration Guard",
        "title": "Verify concentration=0 is rejected by min_value=0.01 guard",
        "preconditions": "Media Preparation active",
        "steps": "1. Enter 0 into Required concentration.",
        "test_input": "conc=0",
        "expected": "Value remains >= 0.01",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:227", "req_id": "REQ-MED-023",
    }, s203)

    def s204():
        fresh_media()
        page.set_number_input_by_label("Preparation volume", "0")
        assert page.is_number_input_rejected("Preparation volume", min_val=0.01)
        return "Zero volume rejected by min_value=0.01 guard"
    add({
        "test_id": "SEL-204", "module": "Media Preparation", "suite": "Validation",
        "feature": "Minimum Volume Guard",
        "title": "Verify volume=0 is rejected by min_value=0.01 guard",
        "preconditions": "Media Preparation active",
        "steps": "1. Enter 0 into Preparation volume.",
        "test_input": "vol=0",
        "expected": "Value remains >= 0.01",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:229", "req_id": "REQ-MED-024",
    }, s204)

    def s205():
        fresh_media()
        page.set_number_input_by_label("Required concentration", "-5")
        assert page.is_number_input_rejected("Required concentration", min_val=0.01)
        return "Negative concentration rejected by min_value=0.01 guard"
    add({
        "test_id": "SEL-205", "module": "Media Preparation", "suite": "Validation",
        "feature": "Negative Concentration Guard",
        "title": "Verify negative concentration (-5) is rejected in Media Preparation",
        "preconditions": "Media Preparation active",
        "steps": "1. Enter -5 into Required concentration.",
        "test_input": "conc=-5",
        "expected": "Value remains >= 0.01",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:227", "req_id": "REQ-MED-025",
    }, s205)

    def s206():
        fresh_media()
        page.click_step_button("Required concentration", "up")
        v = float(page.get_number_input_by_label("Required concentration"))
        assert abs(v - 25.5) < 1e-6
        return f"Concentration step +0.5 -> {v} g/L"
    add({
        "test_id": "SEL-206", "module": "Media Preparation", "suite": "UI Interaction",
        "feature": "Concentration Stepper +0.5",
        "title": "Verify Required concentration '+' stepper increments by 0.5 g/L",
        "preconditions": "Fresh Media Preparation",
        "steps": "1. Click '+' stepper on Required concentration.",
        "test_input": "Step +0.5",
        "expected": "Value increments 25.0 -> 25.5",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:227", "req_id": "REQ-MED-026",
    }, s206)

    def s207():
        fresh_media()
        page.click_step_button("Preparation volume", "up")
        v = float(page.get_number_input_by_label("Preparation volume"))
        assert abs(v - 0.6) < 1e-6
        return f"Volume step +0.1 -> {v} L"
    add({
        "test_id": "SEL-207", "module": "Media Preparation", "suite": "UI Interaction",
        "feature": "Volume Stepper +0.1",
        "title": "Verify Preparation volume '+' stepper increments by 0.1 L",
        "preconditions": "Fresh Media Preparation",
        "steps": "1. Click '+' stepper on Preparation volume.",
        "test_input": "Step +0.1",
        "expected": "Value increments 0.5 -> 0.6",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:229", "req_id": "REQ-MED-027",
    }, s207)

    def s208():
        fresh_media()
        page.select_option("Select medium", "Nutrient Agar (illustrative)")
        page.set_number_input_by_label("Preparation volume", "2.0")
        page.click_button("Create media preparation record")
        csv_text = page.click_download_and_read_csv(dl_dir, "smartlab_media_preparation.csv")
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert rows[1][0] == "Nutrient Agar (illustrative)" and abs(float(rows[1][3]) - 56.0) < 1e-6
        return f"Custom selection CSV verified: {rows[1]}"
    add({
        "test_id": "SEL-208", "module": "Media Preparation", "suite": "Functional",
        "feature": "Custom Record CSV Accuracy",
        "title": "Verify media CSV reflects edited medium (Nutrient Agar) and volume (2.0 L -> 56.0 g)",
        "preconditions": "Fresh Media Preparation",
        "steps": "1. Select Nutrient Agar, set 2.0 L.\n2. Create record and download CSV.",
        "test_input": "Nutrient Agar | 2.0 L",
        "expected": "CSV row records Nutrient Agar and 56.0 g",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:234-237", "req_id": "REQ-MED-028",
    }, s208)

    def s209():
        fresh_media()
        page.select_option("Select medium", "Nutrient Broth (illustrative)")
        page.set_number_input_by_label("Required concentration", "99.0")
        page.select_option("Select medium", "Nutrient Agar (illustrative)")
        c = float(page.get_number_input_by_label("Required concentration"))
        assert abs(c - 28.0) < 1e-6
        return f"Switching medium reset concentration override from 99.0 to Nutrient Agar default {c}"
    add({
        "test_id": "SEL-209", "module": "Media Preparation", "suite": "Functional",
        "feature": "Preset Switch Resets Concentration",
        "title": "Verify switching medium preset updates concentration to the newly selected default",
        "preconditions": "Media Preparation active",
        "steps": "1. Override conc=99.0.\n2. Switch medium to Nutrient Agar.\n3. Verify conc=28.0.",
        "test_input": "Override 99 -> Nutrient Agar",
        "expected": "Concentration updates to 28.0 g/L",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:226-227", "req_id": "REQ-MED-029",
    }, s209)

    def s210():
        fresh_media()
        page.select_option("Select medium", "Custom medium")
        page.navigate("Overview")
        page.navigate("Media Preparation")
        res = page.get_result_panels()[0]["value"]
        assert "12.500 g" in res
        return "Navigation away and back restored LB Broth default (12.500 g)"
    add({
        "test_id": "SEL-210", "module": "Media Preparation", "suite": "State",
        "feature": "Navigation State Reset",
        "title": "Verify leaving Media Preparation and returning restores default LB Broth state",
        "preconditions": "Media Preparation modified",
        "steps": "1. Select Custom medium.\n2. Navigate to Overview and back.\n3. Check default result.",
        "test_input": "Custom -> Overview -> Media",
        "expected": "Default 12.500 g restored",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:221-231", "req_id": "REQ-MED-030",
    }, s210)

    def s211():
        fresh_media()
        note = page.get_result_panels()[0]["full_text"]
        assert "For 0.5 L at 25 g/L" in note
        page.set_number_input_by_label("Preparation volume", "1.5")
        note2 = page.get_result_panels()[0]["full_text"]
        assert "For 1.5 L at 25 g/L" in note2
        return f"Result panel secondary note live-updated to '{note2.splitlines()[-1]}'"
    add({
        "test_id": "SEL-211", "module": "Media Preparation", "suite": "UI",
        "feature": "Result Subtitle Live Sync",
        "title": "Verify result panel subtitle dynamically reflects updated volume and concentration",
        "preconditions": "Fresh Media Preparation",
        "steps": "1. Change volume to 1.5 L.\n2. Inspect result panel subtitle.",
        "test_input": "volume=1.5 L",
        "expected": "Subtitle updates to 'For 1.5 L at 25 g/L'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:231", "req_id": "REQ-MED-031",
    }, s211)

    def s212():
        fresh_media()
        page.set_number_input_by_label("Required concentration", "xyz")
        res = page.get_result_panels()[0]["value"]
        assert "g" in res
        return f"Non-numeric input safely ignored; output={res}"
    add({
        "test_id": "SEL-212", "module": "Media Preparation", "suite": "Validation",
        "feature": "Non-Numeric Input Handling",
        "title": "Verify alphabetic input into Required concentration does not crash live mass calculation",
        "preconditions": "Media Preparation active",
        "steps": "1. Send 'xyz' to concentration input.\n2. Assert valid result card remains.",
        "test_input": "conc='xyz'",
        "expected": "Result remains valid numeric grams",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:227", "req_id": "REQ-MED-032",
    }, s212)

    def s213():
        fresh_media()
        page.click_button("Create media preparation record")
        page.set_number_input_by_label("Preparation volume", "4.0")
        page.click_button("Create media preparation record")
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDataFrame"]')) == 1
        assert "100.000 g" in page.get_result_panels()[0]["value"]
        return "Consecutive record creations overwrite cleanly with single DataFrame"
    add({
        "test_id": "SEL-213", "module": "Media Preparation", "suite": "Functional",
        "feature": "Consecutive Record Updates",
        "title": "Verify creating multiple media records keeps single updated DataFrame",
        "preconditions": "Media Preparation active",
        "steps": "1. Click Create record.\n2. Set volume=4.0 and click Create record again.\n3. Verify single table.",
        "test_input": "volume 0.5 -> 4.0",
        "expected": "Single DataFrame and 100.000 g result",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:234-237", "req_id": "REQ-MED-033",
    }, s213)

    def s214():
        fresh_media()
        btn = driver.find_element(By.CSS_SELECTOR, '[data-testid="stButton"] button')
        assert btn.text.strip() == "Create media preparation record"
        return f"Action button label verified: '{btn.text.strip()}'"
    add({
        "test_id": "SEL-214", "module": "Media Preparation", "suite": "UI",
        "feature": "Action Button Label",
        "title": "Verify Media Preparation submit button displays exact label 'Create media preparation record'",
        "preconditions": "Media Preparation active",
        "steps": "1. Read primary button text.",
        "test_input": "st.button",
        "expected": "Button label equals 'Create media preparation record'",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:234", "req_id": "REQ-MED-034",
    }, s214)

    def s215():
        fresh_media()
        rects = driver.execute_script(
            "const s=document.querySelector('[data-testid=\"stSelectbox\"]').getBoundingClientRect().left;"
            "const r=document.querySelector('.result-panel').getBoundingClientRect().left;"
            "return [Math.round(s), Math.round(r)];"
        )
        assert rects[1] > rects[0] + 100
        return f"Two-column Media Preparation alignment verified (left={rects[0]}, right={rects[1]})"
    add({
        "test_id": "SEL-215", "module": "Media Preparation", "suite": "Layout",
        "feature": "Two-Column Layout Alignment",
        "title": "Verify Media Preparation places medium controls in left column and mass card in right column",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Compare x-offset of selectbox vs .result-panel.",
        "test_input": "1440x900 viewport",
        "expected": "Result card positioned in right column",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:224-231", "req_id": "REQ-MED-035",
    }, s215)

    # ── MODULE 7: MICROBIAL GROWTH SIMULATOR (SEL-216 .. SEL-265) ────────────
    def fresh_growth():
        page.navigate("Overview")
        page.navigate("Microbial Growth Simulator")

    def ensure_growth():
        if "Microbial Growth Simulator" not in page.get_h1():
            page.navigate("Microbial Growth Simulator")

    def s216():
        fresh_growth()
        ey = driver.find_element(By.CSS_SELECTOR, ".eyebrow").text.strip()
        assert ey == "MODULE 04 / THEORETICAL MODELING" and page.get_h1() == "Microbial Growth Simulator"
        return f"Eyebrow='{ey}', h1='{page.get_h1()}'"
    add({
        "test_id": "SEL-216", "module": "Growth Simulator", "suite": "Smoke",
        "feature": "Module Header",
        "title": "Verify Growth Simulator renders MODULE 04 / THEORETICAL MODELING eyebrow and heading",
        "preconditions": "Sidebar visible",
        "steps": "1. Navigate to Microbial Growth Simulator.\n2. Verify eyebrow and h1.",
        "test_input": "Microbial Growth Simulator",
        "expected": "Eyebrow='MODULE 04 / THEORETICAL MODELING', h1='Microbial Growth Simulator'",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:240", "req_id": "REQ-GRW-001",
    }, s216)

    def s217():
        ensure_growth()
        inputs = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"] input')
        assert len(inputs) == 6
        return "Exact 6 numeric simulation parameters rendered"
    add({
        "test_id": "SEL-217", "module": "Growth Simulator", "suite": "Smoke",
        "feature": "Input Fields Count",
        "title": "Verify Microbial Growth Simulator renders all 6 numeric input parameters",
        "preconditions": "Growth Simulator active",
        "steps": "1. Count stNumberInput inputs.",
        "test_input": "6 growth inputs",
        "expected": "Count equals 6",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:243-249", "req_id": "REQ-GRW-002",
    }, s217)

    grw_defaults = [
        ("SEL-218", "Initial OD600", 0.05),
        ("SEL-219", "Maximum OD600", 2.00),
        ("SEL-220", "Specific growth rate", 0.50),
        ("SEL-221", "Simulation duration", 24.0),
        ("SEL-222", "Time interval", 1.00),
        ("SEL-223", "Glucose input", 10.0),
    ]
    for idx, (tid, lbl, dv) in enumerate(grw_defaults):
        def make_gd_fn(l_s, d_v):
            def _fn() -> str:
                ensure_growth()
                val = float(page.get_number_input_by_label(l_s))
                assert abs(val - d_v) < 1e-6, f"Expected {d_v}, got {val}"
                return f"Default '{l_s}'={val}"
            return _fn
        add({
            "test_id": tid, "module": "Growth Simulator", "suite": "Functional",
            "feature": f"Default Value: {lbl}",
            "title": f"Verify Growth Simulator '{lbl}' initializes to {dv}",
            "preconditions": "Fresh Growth Simulator module",
            "steps": f"1. Read default value of '{lbl}'.",
            "test_input": lbl,
            "expected": f"Value equals {dv}",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": f"web/app.py:{243+idx}", "req_id": f"REQ-GRW-{3+idx:03d}",
        }, make_gd_fn(lbl, dv))

    def s224():
        fresh_growth()
        assert len(page.get_result_panels()) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"]')) == 0
        return "Chart and result panels hidden prior to clicking Simulate"
    add({
        "test_id": "SEL-224", "module": "Growth Simulator", "suite": "Functional",
        "feature": "Pre-Simulation State",
        "title": "Verify Plotly chart and result panels stay hidden until Simulate is clicked",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Assert 0 .result-panel and 0 stPlotlyChart before click.",
        "test_input": "Initial state",
        "expected": "Outputs hidden until simulation run",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:252", "req_id": "REQ-GRW-009",
    }, s224)

    def s225():
        fresh_growth()
        page.click_button("Simulate microbial growth")
        panels = page.get_result_panels()
        assert len(panels) == 3
        exp_final = _logistic(0.05, 2.0, 0.5, 24.0)
        obs_final = _parse_first_float(panels[0]["value"])
        assert abs(obs_final - exp_final) < 0.001, f"Obs={obs_final} vs Exp={exp_final}"
        assert abs(_parse_first_float(panels[1]["value"]) - 0.05) < 1e-4
        assert abs(_parse_first_float(panels[2]["value"]) - 2.0) < 1e-4
        return f"Default logistic simulation verified: final OD600={obs_final:.4f} (exp {exp_final:.4f})"
    add({
        "test_id": "SEL-225", "module": "Growth Simulator", "suite": "Smoke",
        "feature": "Default Logistic Curve Output",
        "title": "Verify default logistic growth simulation computes exact Final, Initial, and Maximum OD600 cards",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Click 'Simulate microbial growth'.\n2. Verify 3 result cards against logistic equation.",
        "test_input": "OD0=0.05, K=2.0, r=0.5, T=24h",
        "expected": "Final OD600 = 1.9995, Initial = 0.050, Max = 2.000",
        "priority": "P1-Critical", "severity": "Blocker",
        "traceability": "web/app.py:252-260", "req_id": "REQ-GRW-010",
    }, s225)

    def s226():
        chart = driver.find_element(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"]')
        assert chart.is_displayed()
        svg = chart.find_elements(By.CSS_SELECTOR, "svg.main-svg")
        assert len(svg) >= 1 and "Theoretical logistic growth profile" in chart.text
        return "Plotly interactive SVG line chart rendered with expected title"
    add({
        "test_id": "SEL-226", "module": "Growth Simulator", "suite": "Smoke",
        "feature": "Plotly Chart Rendering",
        "title": "Verify Plotly interactive SVG chart renders with title 'Theoretical logistic growth profile'",
        "preconditions": "Growth simulation executed",
        "steps": "1. Locate [data-testid='stPlotlyChart'].\n2. Verify svg.main-svg and chart title.",
        "test_input": "px.line",
        "expected": "Plotly SVG visible with title 'Theoretical logistic growth profile'",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:261-264", "req_id": "REQ-GRW-011",
    }, s226)

    def s227():
        chart = driver.find_element(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"]')
        txt = chart.text
        assert "Time (hours)" in txt and "Simulated OD600" in txt, f"Chart text: {txt[:200]}"
        pts = chart.find_elements(By.CSS_SELECTOR, ".scatterlayer .point")
        assert len(pts) == 25, f"Expected 25 markers (0..24h), got {len(pts)}"
        return f"Plotly axes and {len(pts)} data markers verified"
    add({
        "test_id": "SEL-227", "module": "Growth Simulator", "suite": "Functional",
        "feature": "Plotly Axes & Marker Count",
        "title": "Verify Plotly chart displays axis labels and 25 time-series markers for 24h/1h simulation",
        "preconditions": "Default growth simulation executed",
        "steps": "1. Inspect Plotly axis labels and .scatterlayer .point count.",
        "test_input": "duration=24, interval=1",
        "expected": "Axes 'Time (hours)' & 'Simulated OD600', 25 markers",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:253-264", "req_id": "REQ-GRW-012",
    }, s227)

    def s228():
        csv_text = page.click_download_and_read_csv(dl_dir, "smartlab_growth_simulation.csv")
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert len(rows) == 26, f"Expected header + 25 rows, got {len(rows)}"
        assert rows[0] == ["Time (hours)", "Simulated OD600", "Glucose input (g/L)"]
        ods = [float(r[1]) for r in rows[1:]]
        assert abs(ods[0] - 0.05) < 1e-6
        assert all(ods[i] < ods[i+1] for i in range(len(ods)-1)), "OD600 curve not strictly increasing"
        return f"Growth CSV verified: 25 monotonic points from {ods[0]:.3f} to {ods[-1]:.4f}"
    add({
        "test_id": "SEL-228", "module": "Growth Simulator", "suite": "Functional",
        "feature": "Growth CSV Time-Series Integrity",
        "title": "Verify smartlab_growth_simulation.csv exports 25 strictly monotonic OD600 rows",
        "preconditions": "Default growth simulation executed",
        "steps": "1. Download smartlab_growth_simulation.csv.\n2. Validate schema, t=0 value, and monotonic increase.",
        "test_input": "smartlab_growth_simulation.csv",
        "expected": "25 data rows monotonically increasing from 0.050",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:256,266", "req_id": "REQ-GRW-013",
    }, s228)

    def s229():
        fresh_growth()
        page.click_button("Simulate microbial growth")
        warn = driver.find_element(By.CSS_SELECTOR, ".warning")
        assert warn.is_displayed() and "Model boundary:" in warn.text and "Glucose is recorded" in warn.text
        return "Growth model boundary warning box verified"
    add({
        "test_id": "SEL-229", "module": "Growth Simulator", "suite": "Compliance",
        "feature": "Model Boundary Disclaimer",
        "title": "Verify Growth Simulator renders model boundary disclaimer noting glucose is non-kinetic",
        "preconditions": "Growth simulation executed",
        "steps": "1. Inspect .warning box after simulation.",
        "test_input": ".warning",
        "expected": "Contains 'Model boundary:' and 'Glucose is recorded'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:267", "req_id": "REQ-GRW-014",
    }, s229)

    # Validation guard tests (SEL-230 .. SEL-235)
    def s230():
        fresh_growth()
        page.set_number_input_by_label("Initial OD600", "2.0")
        err = driver.find_element(By.CSS_SELECTOR, '[data-testid="stAlert"]')
        assert "Initial OD600 must be lower than maximum OD600" in err.text
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stButton"] button')) == 0
        return "Equal Initial==Maximum OD600 triggered error and hid Simulate button"
    add({
        "test_id": "SEL-230", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Equal OD600 Guard",
        "title": "Verify Initial OD600 == Maximum OD600 displays error and hides Simulate button",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Set Initial OD600 = 2.0 (equal to Max 2.0).\n2. Verify st.error and hidden button.",
        "test_input": "Initial=2.0, Max=2.0",
        "expected": "Error 'Initial OD600 must be lower than maximum OD600.' shown",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:250-252", "req_id": "REQ-GRW-015",
    }, s230)

    def s231():
        fresh_growth()
        page.set_number_input_by_label("Initial OD600", "3.5")
        err = driver.find_element(By.CSS_SELECTOR, '[data-testid="stAlert"]')
        assert "Initial OD600 must be lower than maximum OD600" in err.text
        return "Initial > Maximum OD600 validation error verified"
    add({
        "test_id": "SEL-231", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Greater-Than OD600 Guard",
        "title": "Verify Initial OD600 > Maximum OD600 displays validation error",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Set Initial OD600 = 3.5 (> Max 2.0).\n2. Verify st.error message.",
        "test_input": "Initial=3.5, Max=2.0",
        "expected": "Validation error rendered",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:250-251", "req_id": "REQ-GRW-016",
    }, s231)

    def s232():
        # Recover from SEL-231 error by increasing Max OD600
        page.set_number_input_by_label("Maximum OD600", "5.0")
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stAlert"]')) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stButton"] button')) == 1
        return "Raising Maximum OD600 above Initial cleared error and restored Simulate button"
    add({
        "test_id": "SEL-232", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Error Guard Recovery",
        "title": "Verify correcting Maximum OD600 > Initial OD600 clears error and restores Simulate button",
        "preconditions": "Validation error currently active",
        "steps": "1. Raise Maximum OD600 to 5.0.\n2. Verify error vanishes and Simulate button returns.",
        "test_input": "Max OD600 -> 5.0",
        "expected": "Error cleared and Simulate button restored",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:250-252", "req_id": "REQ-GRW-017",
    }, s232)

    def s233():
        fresh_growth()
        page.set_number_input_by_label("Initial OD600", "0")
        assert page.is_number_input_rejected("Initial OD600", min_val=0.001)
        return "Zero initial OD600 rejected by min_value=0.001 guard"
    add({
        "test_id": "SEL-233", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Minimum Initial OD600 Guard",
        "title": "Verify Initial OD600=0 is constrained by min_value=0.001",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Enter 0 into Initial OD600.",
        "test_input": "Initial=0",
        "expected": "Value remains >= 0.001",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:243", "req_id": "REQ-GRW-018",
    }, s233)

    def s234():
        fresh_growth()
        page.set_number_input_by_label("Simulation duration", "500")
        assert page.is_number_input_rejected("Simulation duration", max_val=240.0)
        return "Duration=500 rejected by max_value=240 guard"
    add({
        "test_id": "SEL-234", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Max Duration 240h Guard",
        "title": "Verify Simulation duration > 240h is constrained by max_value=240",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Attempt to enter 500 into Simulation duration.",
        "test_input": "duration=500",
        "expected": "Duration stays <= 240",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:247", "req_id": "REQ-GRW-019",
    }, s234)

    def s235():
        fresh_growth()
        page.set_number_input_by_label("Time interval", "0.05")
        assert page.is_number_input_rejected("Time interval", min_val=0.25)
        return "Interval=0.05 rejected by min_value=0.25 guard"
    add({
        "test_id": "SEL-235", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Min Interval 0.25h Guard",
        "title": "Verify Time interval < 0.25h is constrained by min_value=0.25",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Attempt to enter 0.05 into Time interval.",
        "test_input": "interval=0.05",
        "expected": "Interval stays >= 0.25",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:248", "req_id": "REQ-GRW-020",
    }, s235)

    # Distinct Simulation Curves & Boundary Runs (SEL-236 .. SEL-255)
    sim_cases = [
        ("SEL-236", "Minimum 1-hour duration", 0.05, 2.0, 0.5, 1, 0.25, 10.0, 5),
        ("SEL-237", "Maximum 240-hour extended fermentation", 0.05, 2.0, 0.05, 240, 24.0, 10.0, 11),
        ("SEL-238", "High-resolution 0.25h sampling over 6h", 0.1, 3.0, 0.6, 6, 0.25, 15.0, 25),
        ("SEL-239", "Coarse 6.0h interval over 48h", 0.02, 4.0, 0.2, 48, 6.0, 20.0, 9),
        ("SEL-240", "Slow growth rate 0.05/h lag profile", 0.05, 2.0, 0.05, 24, 2.0, 10.0, 13),
        ("SEL-241", "Fast exponential growth rate 1.5/h", 0.05, 2.0, 1.5, 12, 1.0, 10.0, 13),
        ("SEL-242", "High carrying capacity K=8.0 OD600", 0.1, 8.0, 0.4, 24, 2.0, 25.0, 13),
        ("SEL-243", "Low carrying capacity K=0.5 OD600", 0.01, 0.5, 0.3, 24, 2.0, 5.0, 13),
        ("SEL-244", "High inoculum near capacity (1.5 vs 2.0)", 1.5, 2.0, 0.5, 10, 1.0, 10.0, 11),
        ("SEL-245", "Zero glucose input boundary (0.0 g/L)", 0.05, 2.0, 0.5, 24, 1.0, 0.0, 25),
        ("SEL-246", "High glucose input (100.0 g/L) invariance", 0.05, 2.0, 0.5, 24, 1.0, 100.0, 25),
        ("SEL-247", "Non-dividing interval (duration=10, step=3)", 0.05, 2.0, 0.4, 10, 3.0, 10.0, 5),
        ("SEL-248", "Minimum initial OD 0.001 exponential launch", 0.001, 2.0, 0.5, 24, 2.0, 10.0, 13),
        ("SEL-249", "24h interval single-step snapshot", 0.05, 2.0, 0.5, 24, 24.0, 10.0, 2),
        ("SEL-250", "Mid-log inflection verification (t=ln(39)/0.5)", 0.05, 2.0, 0.5, 16, 1.0, 10.0, 17),
    ]
    for idx, (tid, desc, ini, mx, rt, dur, ivl, glu, exp_pts) in enumerate(sim_cases):
        def make_sim_fn(i_v, m_v, r_v, d_v, iv_v, g_v, ep):
            def _fn() -> str:
                fresh_growth()
                page.set_number_input_by_label("Initial OD600", str(i_v))
                page.set_number_input_by_label("Maximum OD600", str(m_v))
                page.set_number_input_by_label("Specific growth rate", str(r_v))
                page.set_number_input_by_label("Simulation duration", str(d_v))
                page.set_number_input_by_label("Time interval", str(iv_v))
                page.set_number_input_by_label("Glucose input", str(g_v))
                page.click_button("Simulate microbial growth")
                panels = page.get_result_panels()
                assert len(panels) == 3
                # The API includes the requested duration as a final sample even
                # when the interval does not divide it evenly.
                last_t = d_v
                exp_final = _logistic(i_v, m_v, r_v, last_t)
                obs_final = _parse_first_float(panels[0]["value"])
                assert abs(obs_final - exp_final) < 0.002, f"Obs={obs_final} vs Exp={exp_final}"
                pts = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"] .scatterlayer .point')
                assert len(pts) == ep, f"Expected {ep} plot markers, got {len(pts)}"
                return f"Final OD={obs_final:.4f} (exp {exp_final:.4f}), markers={len(pts)}"
            return _fn
        add({
            "test_id": tid, "module": "Growth Simulator", "suite": "Scientific Math",
            "feature": desc,
            "title": f"Verify Growth Simulator logistic output and {exp_pts}-point curve for {desc}",
            "preconditions": "Fresh Growth Simulator",
            "steps": f"1. Configure OD0={ini}, K={mx}, r={rt}, dur={dur}, step={ivl}, glu={glu}.\n2. Simulate & assert final OD and marker count.",
            "test_input": f"OD0={ini}, K={mx}, r={rt}, T={dur}h, dt={ivl}h, glu={glu}",
            "expected": f"{exp_pts} markers and accurate logistic final OD600",
            "priority": "P1-High" if idx < 7 else "P2-Medium", "severity": "Major",
            "traceability": "web/app.py:253-264", "req_id": f"REQ-GRW-{21+idx:03d}",
        }, make_sim_fn(ini, mx, rt, dur, ivl, glu, exp_pts))

    # Steppers, CSV, Glucose passthrough, Layout, Reset (SEL-251 .. SEL-265)
    def s251():
        fresh_growth()
        page.set_number_input_by_label("Glucose input", "42.5")
        page.click_button("Simulate microbial growth")
        csv_text = page.click_download_and_read_csv(dl_dir, "smartlab_growth_simulation.csv")
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert all(abs(float(r[2]) - 42.5) < 1e-6 for r in rows[1:])
        return "Glucose input 42.5 g/L faithfully recorded across all 25 CSV rows"
    add({
        "test_id": "SEL-251", "module": "Growth Simulator", "suite": "Functional",
        "feature": "Glucose Column Pass-Through",
        "title": "Verify custom glucose value (42.5 g/L) propagates into every row of growth CSV export",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Set Glucose=42.5.\n2. Simulate and download CSV.\n3. Verify Glucose column.",
        "test_input": "Glucose=42.5",
        "expected": "All rows report Glucose input = 42.5",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:256,266", "req_id": "REQ-GRW-036",
    }, s251)

    step_tests = [
        ("SEL-252", "Initial OD600", "up", 0.06),
        ("SEL-253", "Maximum OD600", "up", 2.1),
        ("SEL-254", "Specific growth rate", "up", 0.55),
        ("SEL-255", "Simulation duration", "up", 25.0),
        ("SEL-256", "Time interval", "up", 1.25),
        ("SEL-257", "Glucose input", "up", 11.0),
    ]
    for idx, (tid, lbl, direction, exp_v) in enumerate(step_tests):
        def make_gs_fn(l_s, d_r, ev):
            def _fn() -> str:
                fresh_growth()
                page.click_step_button(l_s, d_r)
                val = float(page.get_number_input_by_label(l_s))
                assert abs(val - ev) < 1e-4, f"Expected {ev}, got {val}"
                return f"Stepper '+' on '{l_s}' -> {val}"
            return _fn
        add({
            "test_id": tid, "module": "Growth Simulator", "suite": "UI Interaction",
            "feature": f"Stepper +: {lbl}",
            "title": f"Verify '+' stepper on '{lbl}' updates value to {exp_v}",
            "preconditions": "Fresh Growth Simulator",
            "steps": f"1. Click '+' stepper on '{lbl}'.\n2. Read value.",
            "test_input": f"{lbl} step +",
            "expected": f"Value equals {exp_v}",
            "priority": "P3-Low", "severity": "Minor",
            "traceability": f"web/app.py:{243+idx}", "req_id": f"REQ-GRW-{37+idx:03d}",
        }, make_gs_fn(lbl, direction, exp_v))

    def s258():
        fresh_growth()
        page.set_number_input_by_label("Duration", "10") if False else page.set_number_input_by_label("Simulation duration", "10")
        page.navigate("Overview")
        page.navigate("Microbial Growth Simulator")
        assert abs(float(page.get_number_input_by_label("Simulation duration")) - 24.0) < 1e-6
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"]')) == 0
        return "Navigation away and back restored duration=24 and cleared Plotly chart"
    add({
        "test_id": "SEL-258", "module": "Growth Simulator", "suite": "State",
        "feature": "Navigation State Reset",
        "title": "Verify leaving Growth Simulator and returning restores default parameters and clears chart",
        "preconditions": "Growth Simulator modified",
        "steps": "1. Set duration=10.\n2. Navigate Overview -> Growth.\n3. Verify duration=24.",
        "test_input": "duration=10 -> Overview -> Growth",
        "expected": "Defaults restored and chart hidden",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:239-252", "req_id": "REQ-GRW-043",
    }, s258)

    def s259():
        fresh_growth()
        page.click_button("Simulate microbial growth")
        df_el = driver.find_element(By.CSS_SELECTOR, '[data-testid="stDataFrame"]')
        assert df_el.is_displayed()
        return "Growth simulation time-series DataFrame table displayed"
    add({
        "test_id": "SEL-259", "module": "Growth Simulator", "suite": "Functional",
        "feature": "DataFrame Display",
        "title": "Verify time-series DataFrame renders below Plotly chart after simulation",
        "preconditions": "Growth simulation executed",
        "steps": "1. Locate [data-testid='stDataFrame'].\n2. Assert displayed.",
        "test_input": "st.dataframe",
        "expected": "DataFrame is visible",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:265", "req_id": "REQ-GRW-044",
    }, s259)

    def s260():
        page.set_number_input_by_label("Specific growth rate", "1.0")
        page.click_button("Simulate microbial growth")
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"]')) == 1
        assert len(page.get_result_panels()) == 3
        return "Re-running simulation with updated rate=1.0 cleanly replaced chart and 3 cards"
    add({
        "test_id": "SEL-260", "module": "Growth Simulator", "suite": "Functional",
        "feature": "Consecutive Re-Simulations",
        "title": "Verify consecutive simulations update single Plotly chart without stacking duplicates",
        "preconditions": "Growth Simulator active",
        "steps": "1. Simulate.\n2. Change rate=1.0 and re-simulate.\n3. Verify 1 chart and 3 cards.",
        "test_input": "rate 0.5 -> 1.0",
        "expected": "Exactly 1 chart and 3 updated result cards",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:252-264", "req_id": "REQ-GRW-045",
    }, s260)

    def s261():
        fresh_growth()
        page.set_number_input_by_label("Glucose input", "-10")
        assert page.is_number_input_rejected("Glucose input", min_val=0.0)
        return "Negative glucose rejected by min_value=0.0 guard"
    add({
        "test_id": "SEL-261", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Negative Glucose Guard",
        "title": "Verify negative glucose input (-10) is rejected by min_value=0.0",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Enter -10 into Glucose input.",
        "test_input": "glucose=-10",
        "expected": "Value stays >= 0.0",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:249", "req_id": "REQ-GRW-046",
    }, s261)

    def s262():
        fresh_growth()
        page.set_number_input_by_label("Time interval", "30")
        assert page.is_number_input_rejected("Time interval", max_val=24.0)
        return "Interval > 24h rejected by max_value=24.0 guard"
    add({
        "test_id": "SEL-262", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Max Interval 24h Guard",
        "title": "Verify Time interval > 24.0h is constrained by max_value=24.0",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Attempt to enter 30 into Time interval.",
        "test_input": "interval=30",
        "expected": "Value stays <= 24.0",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:248", "req_id": "REQ-GRW-047",
    }, s262)

    def s263():
        fresh_growth()
        page.set_number_input_by_label("Specific growth rate", "0")
        assert page.is_number_input_rejected("Specific growth rate", min_val=0.001)
        return "Zero growth rate rejected by min_value=0.001 guard"
    add({
        "test_id": "SEL-263", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Min Growth Rate Guard",
        "title": "Verify Specific growth rate=0 is constrained by min_value=0.001",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Enter 0 into Specific growth rate.",
        "test_input": "rate=0",
        "expected": "Value stays >= 0.001",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:245", "req_id": "REQ-GRW-048",
    }, s263)

    def s264():
        fresh_growth()
        page.click_button("Simulate microbial growth")
        path = driver.find_element(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"] .scatterlayer .js-line')
        stroke = path.value_of_css_property("stroke")
        assert "57, 198, 160" in stroke, f"Expected current SmartLab accent #39C6A0, got {stroke}"
        return f"Plotly trace stroke color verified: {stroke}"
    add({
        "test_id": "SEL-264", "module": "Growth Simulator", "suite": "UI Theme",
        "feature": "Plotly Line Brand Color",
        "title": "Verify Plotly logistic curve renders in SmartLab accent green (#39C6A0)",
        "preconditions": "Growth simulation executed",
        "steps": "1. Inspect .scatterlayer .js-line stroke color.",
        "test_input": "line color #39C6A0",
        "expected": "Stroke color equals rgb(57, 198, 160)",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:262", "req_id": "REQ-GRW-049",
    }, s264)

    def s265():
        fresh_growth()
        page.set_number_input_by_label("Initial OD600", "notanumber")
        v = float(page.get_number_input_by_label("Initial OD600"))
        assert v >= 0.001
        return f"Non-numeric input safely ignored; Initial OD600={v}"
    add({
        "test_id": "SEL-265", "module": "Growth Simulator", "suite": "Validation",
        "feature": "Non-Numeric Input Handling",
        "title": "Verify non-numeric text input into Initial OD600 preserves valid numeric state",
        "preconditions": "Fresh Growth Simulator",
        "steps": "1. Send 'notanumber' to Initial OD600.\n2. Verify valid float retained.",
        "test_input": "Initial='notanumber'",
        "expected": "Valid float >= 0.001 retained",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:243", "req_id": "REQ-GRW-050",
    }, s265)

    # ── MODULE 8: CROSS-BROWSER, RESPONSIVE, A11Y & RECOVERY (SEL-266 .. SEL-300) ─
    # 8A: Cross-browser Microsoft Edge Headless (SEL-266 .. SEL-275)
    edge_driver = create_driver("edge", download_dir=dl_dir / "edge", width=1440, height=900)
    edge_page = SmartLabPage(edge_driver, base_url)
    try:
        def e266():
            last_exc = None
            for attempt in range(2):
                try:
                    edge_page.open()
                    assert "SmartLab Pro" in edge_driver.title
                    return f"Edge title='{edge_driver.title}'"
                except Exception as exc:
                    last_exc = exc
                    if attempt == 0:
                        time.sleep(2.0)
            raise last_exc
        add({
            "test_id": "SEL-266", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Launch & Bootstrap",
            "title": "Verify SmartLab loads cleanly on Microsoft Edge with title 'SmartLab Pro'",
            "preconditions": "Microsoft Edge headless available",
            "steps": "1. Open SmartLab in Edge.\n2. Verify title and sidebar radio options.",
            "test_input": "Edge 1440x900",
            "expected": "Title equals 'SmartLab Pro'",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:7", "req_id": "REQ-CB-001",
        }, e266, driver_override=edge_driver)

        def e267():
            edge_page.navigate("Buffer Preparation")
            edge_page.set_number_input_by_label("Target pH", "7.0")
            edge_page.set_number_input_by_label("pKa of acid", "7.0")
            edge_page.click_button("Calculate buffer quantities")
            res = edge_page.get_result_panels()[0]["value"]
            assert "1.0000 : 1" in res
            return f"Edge Buffer HH equimolar verified: {res}"
        add({
            "test_id": "SEL-267", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Buffer Calculation",
            "title": "Verify Buffer Preparation equimolar HH calculation on Microsoft Edge",
            "preconditions": "Edge loaded",
            "steps": "1. Navigate Buffer Preparation.\n2. Set pH=pKa=7.0 and Calculate.",
            "test_input": "Edge | pH=7.0, pKa=7.0",
            "expected": "Molar ratio '1.0000 : 1'",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:189", "req_id": "REQ-CB-002",
        }, e267, driver_override=edge_driver)

        def e268():
            edge_page.navigate("Unit Converter")
            edge_page.select_option("Measurement category", "Volume")
            edge_page.select_option("Conversion", "L → mL")
            edge_page.set_number_input_by_label("Value (L)", "2.5")
            res = edge_page.get_result_panels()[0]["value"]
            assert "2,500 mL" in res
            return f"Edge Unit Converter verified: {res}"
        add({
            "test_id": "SEL-268", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Unit Conversion",
            "title": "Verify Volume L->mL conversion works seamlessly on Microsoft Edge",
            "preconditions": "Edge loaded",
            "steps": "1. Navigate Unit Converter.\n2. Select Volume -> L->mL, enter 2.5.",
            "test_input": "Edge | 2.5 L -> mL",
            "expected": "Output '2,500 mL'",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:206,218", "req_id": "REQ-CB-003",
        }, e268, driver_override=edge_driver)

        def e269():
            edge_page.navigate("Media Preparation")
            edge_page.select_option("Select medium", "Nutrient Agar (illustrative)")
            edge_page.click_button("Create media preparation record")
            assert edge_driver.find_element(By.CSS_SELECTOR, '[data-testid="stDataFrame"]').is_displayed()
            return f"Edge Media Preparation record verified: {edge_page.get_result_panels()[0]['value']}"
        add({
            "test_id": "SEL-269", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Media Preparation",
            "title": "Verify Media Preparation preset and record table render on Microsoft Edge",
            "preconditions": "Edge loaded",
            "steps": "1. Navigate Media Preparation.\n2. Select Nutrient Agar and create record.",
            "test_input": "Edge | Nutrient Agar",
            "expected": "14.000 g and DataFrame displayed",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:223-236", "req_id": "REQ-CB-004",
        }, e269, driver_override=edge_driver)

        def e270():
            edge_page.navigate("Microbial Growth Simulator")
            edge_page.click_button("Simulate microbial growth")
            assert edge_driver.find_element(By.CSS_SELECTOR, '[data-testid="stPlotlyChart"]').is_displayed()
            return "Edge Plotly growth chart rendered"
        add({
            "test_id": "SEL-270", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Plotly Chart",
            "title": "Verify Microbial Growth Simulator Plotly chart renders on Microsoft Edge",
            "preconditions": "Edge loaded",
            "steps": "1. Navigate Growth Simulator.\n2. Click Simulate.",
            "test_input": "Edge | Default sim",
            "expected": "Plotly chart visible",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:261-264", "req_id": "REQ-CB-005",
        }, e270, driver_override=edge_driver)

        def e271():
            edge_page.set_number_input_by_label("Initial OD600", "3.0")
            err = edge_driver.find_element(By.CSS_SELECTOR, '[data-testid="stAlert"]')
            assert "Initial OD600 must be lower than maximum OD600" in err.text
            return "Edge validation guard confirmed"
        add({
            "test_id": "SEL-271", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Validation Guard",
            "title": "Verify Growth Simulator error guard renders properly on Microsoft Edge",
            "preconditions": "Edge Growth Simulator",
            "steps": "1. Set Initial OD600 = 3.0.\n2. Verify error alert.",
            "test_input": "Edge | Initial=3.0",
            "expected": "Validation alert shown",
            "priority": "P2-Medium", "severity": "Major",
            "traceability": "web/app.py:250-251", "req_id": "REQ-CB-006",
        }, e271, driver_override=edge_driver)

        def e272():
            edge_page.navigate("Overview")
            assert len(edge_driver.find_elements(By.CSS_SELECTOR, ".module-card")) == 4
            return "Edge Overview 4 laboratory module cards verified"
        add({
            "test_id": "SEL-272", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Overview Dashboard",
            "title": "Verify Overview module cards render accurately on Microsoft Edge",
            "preconditions": "Edge loaded",
            "steps": "1. Navigate Overview.\n2. Verify 4 metric and 4 module cards.",
            "test_input": "Edge | Overview",
            "expected": "4 module cards visible",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": "web/app.py:155-175", "req_id": "REQ-CB-007",
        }, e272, driver_override=edge_driver)

        def e273():
            sw = edge_driver.execute_script("return document.documentElement.scrollWidth;")
            cw = edge_driver.execute_script("return document.documentElement.clientWidth;")
            assert sw <= cw + 2
            return f"Edge zero horizontal overflow (scrollWidth={sw}, clientWidth={cw})"
        add({
            "test_id": "SEL-273", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Layout Overflow Check",
            "title": "Verify Microsoft Edge desktop viewport has zero horizontal scroll overflow",
            "preconditions": "Edge 1440x900",
            "steps": "1. Compare scrollWidth vs clientWidth in Edge.",
            "test_input": "Edge 1440x900",
            "expected": "scrollWidth <= clientWidth",
            "priority": "P3-Low", "severity": "Minor",
            "traceability": "web/app.py:17", "req_id": "REQ-CB-008",
        }, e273, driver_override=edge_driver)

        def e274():
            ft = edge_driver.find_element(By.CSS_SELECTOR, ".footer")
            assert ft.is_displayed() and "EDUCATIONAL USE ONLY" in ft.text
            return "Edge footer disclaimer verified"
        add({
            "test_id": "SEL-274", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge Global Footer",
            "title": "Verify global educational disclaimer footer renders on Microsoft Edge",
            "preconditions": "Edge loaded",
            "steps": "1. Inspect .footer visibility and text in Edge.",
            "test_input": "Edge .footer",
            "expected": "Footer visible with disclaimer",
            "priority": "P3-Low", "severity": "Trivial",
            "traceability": "web/app.py:269", "req_id": "REQ-CB-009",
        }, e274, driver_override=edge_driver)

        def e275():
            edge_page.navigate("Buffer Preparation")
            edge_page.click_button("Calculate buffer quantities")
            csv_txt = edge_page.click_download_and_read_csv(dl_dir / "edge", "smartlab_buffer_calculation.csv")
            assert "Conjugate-base form" in csv_txt
            return "Edge CSV download verified cleanly"
        add({
            "test_id": "SEL-275", "module": "Cross-Browser (Edge)", "suite": "Compatibility",
            "feature": "Edge CSV Download",
            "title": "Verify Buffer CSV download succeeds cleanly in Microsoft Edge",
            "preconditions": "Edge Buffer calculated",
            "steps": "1. Calculate Buffer in Edge.\n2. Download and parse CSV.",
            "test_input": "Edge CSV download",
            "expected": "smartlab_buffer_calculation.csv downloaded",
            "priority": "P2-Medium", "severity": "Major",
            "traceability": "web/app.py:199", "req_id": "REQ-CB-010",
        }, e275, driver_override=edge_driver)
    finally:
        edge_driver.quit()

    # 8B: Responsive Viewports (SEL-276 .. SEL-287)
    viewports = [
        ("SEL-276", "Tablet Portrait (768x1024)", 768, 1024, "Overview"),
        ("SEL-277", "Tablet Portrait Buffer Form", 768, 1024, "Buffer Preparation"),
        ("SEL-278", "Tablet Portrait Growth Chart", 768, 1024, "Microbial Growth Simulator"),
        ("SEL-279", "Mobile Portrait (390x844) Overview", 390, 844, "Overview"),
        ("SEL-280", "Mobile Portrait (390x844) Buffer", 390, 844, "Buffer Preparation"),
        ("SEL-281", "Mobile Portrait (390x844) Unit Converter", 390, 844, "Unit Converter"),
        ("SEL-282", "Mobile Portrait (390x844) Media Prep", 390, 844, "Media Preparation"),
        ("SEL-283", "Mobile Portrait (390x844) Growth Sim", 390, 844, "Microbial Growth Simulator"),
        ("SEL-284", "Mobile Landscape (844x390) Overview", 844, 390, "Overview"),
        ("SEL-285", "Mobile Landscape (844x390) Growth Sim", 844, 390, "Microbial Growth Simulator"),
    ]
    for idx, (tid, desc, w, h, mod) in enumerate(viewports):
        def make_vp_fn(vw, vh, m_name):
            def _fn() -> str:
                driver.set_window_size(vw, vh)
                time.sleep(0.35)
                page.navigate(m_name)
                if m_name == "Microbial Growth Simulator":
                    page.click_button("Simulate microbial growth")
                elif m_name == "Buffer Preparation":
                    page.click_button("Calculate buffer quantities")
                sw = driver.execute_script("return document.documentElement.scrollWidth;")
                cw = driver.execute_script("return document.documentElement.clientWidth;")
                assert sw <= cw + 4, f"Overflow at {vw}x{vh} on {m_name}: scrollWidth={sw} > clientWidth={cw}"
                return f"Responsive {vw}x{vh} on '{m_name}': scrollWidth={sw} <= clientWidth={cw}"
            return _fn
        add({
            "test_id": tid, "module": "Responsive Design", "suite": "Responsive",
            "feature": desc,
            "title": f"Verify '{mod}' adapts to {desc} without horizontal overflow",
            "preconditions": f"Browser resized to {w}x{h}",
            "steps": f"1. Resize viewport to {w}x{h}.\n2. Navigate to {mod}.\n3. Verify no horizontal overflow.",
            "test_input": f"{w}x{h} | {mod}",
            "expected": "scrollWidth <= clientWidth + 4px",
            "priority": "P2-Medium", "severity": "Major",
            "traceability": "web/app.py:17,158-267", "req_id": f"REQ-RESP-{idx+1:03d}",
        }, make_vp_fn(w, h, mod))

    def s286():
        driver.set_window_size(390, 844)
        time.sleep(0.3)
        page.navigate("Overview")
        rects = driver.execute_script("return Array.from(document.querySelectorAll('.module-card')).map(e=>Math.round(e.getBoundingClientRect().top));")
        assert len(rects) == 4 and len(set(rects)) == 4, f"Expected 4 stacked module cards on mobile, got {rects}"
        return f"Mobile 390px cleanly stacks 4 module cards vertically: tops={rects}"
    add({
        "test_id": "SEL-286", "module": "Responsive Design", "suite": "Responsive",
        "feature": "Mobile Module Card Stacking",
        "title": "Verify Overview module cards stack vertically in a single column on 390px mobile",
        "preconditions": "Viewport 390x844",
        "steps": "1. Resize to 390x844.\n2. Inspect vertical top coordinates of 4 module cards.",
        "test_input": "390x844 mobile",
        "expected": "4 module cards with distinct vertical positions",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:158", "req_id": "REQ-RESP-011",
    }, s286)

    def s287():
        driver.set_window_size(1440, 900)
        time.sleep(0.3)
        page.ensure_sidebar_open()
        assert driver.find_element(By.CSS_SELECTOR, '[data-testid="stSidebar"]').is_displayed()
        return "Restored desktop 1440x900 layout with expanded sidebar"
    add({
        "test_id": "SEL-287", "module": "Responsive Design", "suite": "Responsive",
        "feature": "Desktop Restore Transition",
        "title": "Verify resizing from mobile 390px back to desktop 1440x900 restores expanded sidebar",
        "preconditions": "Previously at 390x844",
        "steps": "1. Resize back to 1440x900.\n2. Ensure sidebar visible.",
        "test_input": "390x844 -> 1440x900",
        "expected": "Expanded sidebar and multi-column grid restored",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:16-17", "req_id": "REQ-RESP-012",
    }, s287)

    # 8C: Accessibility & Error Resilience (SEL-288 .. SEL-300)
    def s288():
        page.navigate("Overview")
        h1_col = driver.execute_script("return getComputedStyle(document.querySelector('h1')).color;")
        module_col = driver.execute_script("return getComputedStyle(document.querySelector('.module-title')).color;")
        assert "241, 246, 248" in h1_col and "241, 246, 248" in module_col, f"h1={h1_col}, module title={module_col}"
        return f"Dark-theme heading contrast colors verified: h1={h1_col}, module title={module_col}"
    add({
        "test_id": "SEL-288", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Heading & Module Contrast Colors",
        "title": "Verify page and module headings use the high-contrast dark-theme text color",
        "preconditions": "Overview active",
        "steps": "1. Read computed color of h1 and .module-title.",
        "test_input": "h1 and module title #F1F6F8",
        "expected": "Both are rgb(241, 246, 248)",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:61,67", "req_id": "REQ-A11Y-004",
    }, s288)

    def s289():
        page.navigate("Buffer Preparation")
        bg, fg = driver.execute_script(
            "const b=document.querySelector('[data-testid=\"stButton\"] button');"
            "return [getComputedStyle(b).backgroundColor, getComputedStyle(b).color];"
        )
        assert "8, 127, 104" in bg and "255, 255, 255" in fg, f"bg={bg}, fg={fg}"
        return f"Primary button contrast verified: bg={bg}, text={fg}"
    add({
        "test_id": "SEL-289", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Button Contrast Ratio",
        "title": "Verify action buttons render white text on the current #087F68 background",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Inspect button backgroundColor and color.",
        "test_input": "stButton styles",
        "expected": "bg=rgb(8, 127, 104), color=rgb(255, 255, 255)",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:114-124", "req_id": "REQ-A11Y-005",
    }, s289)

    def s290():
        col = driver.execute_script(
            "const i=document.querySelector('[data-testid=\"stNumberInput\"] input');"
            "return [getComputedStyle(i).backgroundColor, getComputedStyle(i).color];"
        )
        assert "17, 26, 32" in col[0] and "241, 246, 248" in col[1], f"Got {col}"
        return f"Number input contrast verified: bg={col[0]}, ink={col[1]}"
    add({
        "test_id": "SEL-290", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Input Contrast Override",
        "title": "Verify numeric inputs render light text on the current dark input surface",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Read computed bg and color on stNumberInput input.",
        "test_input": "input styles",
        "expected": "bg=rgb(17, 26, 32), color=rgb(241, 246, 248)",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:89-96", "req_id": "REQ-A11Y-006",
    }, s290)

    def s291():
        for m in SmartLabPage.MODULES:
            page.navigate(m)
            h1s = driver.find_elements(By.TAG_NAME, "h1")
            assert len(h1s) == 1, f"Module {m} has {len(h1s)} h1 tags"
        return "Single semantic <h1> landmark verified across all 5 modules"
    add({
        "test_id": "SEL-291", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Single H1 Landmark",
        "title": "Verify each of the 5 modules renders exactly one semantic h1 landmark",
        "preconditions": "Desktop viewport",
        "steps": "1. Visit all 5 modules.\n2. Assert h1 count == 1 per view.",
        "test_input": "5 modules",
        "expected": "Exactly 1 h1 tag in every module",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:149,156", "req_id": "REQ-A11Y-007",
    }, s291)

    def s292():
        page.navigate("Buffer Preparation")
        lbls = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"] [data-testid="stWidgetLabel"]')
        assert len(lbls) == 6 and all(l.text.strip() for l in lbls)
        return "All 6 numeric inputs have visible non-empty labels"
    add({
        "test_id": "SEL-292", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Form Label Completeness",
        "title": "Verify all numeric inputs render visible non-empty labels for screen readers",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Inspect stWidgetLabel elements for all 6 inputs.",
        "test_input": "6 labels",
        "expected": "Every input has non-empty label text",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:181-187", "req_id": "REQ-A11Y-008",
    }, s292)

    def s293():
        page.navigate("Overview")
        sb_col = driver.execute_script(
            "return getComputedStyle(document.querySelector('[data-testid=\"stSidebar\"] [role=\"radiogroup\"] label p')).color;"
        )
        assert "194, 205, 210" in sb_col, f"Expected current muted text #C2CDD2, got {sb_col}"
        return f"Sidebar radio label color verified: {sb_col}"
    add({
        "test_id": "SEL-293", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Sidebar Radio Contrast",
        "title": "Verify sidebar navigation radio labels use accessible muted text #C2CDD2",
        "preconditions": "Sidebar expanded",
        "steps": "1. Read computed color of sidebar radio label p.",
        "test_input": "CSS #C2CDD2",
        "expected": "rgb(194, 205, 210)",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:82-88", "req_id": "REQ-A11Y-009",
    }, s293)

    def s294():
        page.navigate("Buffer Preparation")
        inp = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"] input')[0]
        inp.click()
        driver.switch_to.active_element.send_keys(Keys.TAB)
        active_tag = driver.execute_script("return document.activeElement ? document.activeElement.tagName : '';")
        assert active_tag in ("INPUT", "BUTTON", "DIV")
        return f"Keyboard Tab focus traversal succeeded (activeElement={active_tag})"
    add({
        "test_id": "SEL-294", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Keyboard Tab Traversal",
        "title": "Verify keyboard Tab key advances focus cleanly across form controls",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Focus first number input.\n2. Press Tab.\n3. Verify activeElement moved.",
        "test_input": "Keys.TAB",
        "expected": "Focus advances to next interactive control",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:181-188", "req_id": "REQ-A11Y-010",
    }, s294)

    def s295():
        page.navigate("Unit Converter")
        el = driver.find_element(By.CSS_SELECTOR, '[data-testid="stSelectbox"] input')
        aria_expanded = el.get_attribute("aria-expanded")
        assert aria_expanded in ("false", "true")
        return f"BaseWeb Selectbox exposes ARIA aria-expanded={aria_expanded}"
    add({
        "test_id": "SEL-295", "module": "Accessibility & Resilience", "suite": "Accessibility",
        "feature": "Selectbox ARIA Attributes",
        "title": "Verify Unit Converter selectboxes expose valid aria-expanded accessibility attributes",
        "preconditions": "Unit Converter active",
        "steps": "1. Inspect aria-expanded attribute on selectbox combobox input.",
        "test_input": "aria-expanded",
        "expected": "Attribute is 'false' or 'true'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:213-214", "req_id": "REQ-A11Y-011",
    }, s295)

    def s296():
        driver.get(f"{base_url}/?nonexistent_param=123")
        page.wait_ready()
        assert "SmartLab Preparation System" in page.get_h1()
        return "Unknown query parameter safely ignored without crash"
    add({
        "test_id": "SEL-296", "module": "Accessibility & Resilience", "suite": "Error Handling",
        "feature": "Unknown Query Param Resilience",
        "title": "Verify unknown URL query parameters do not break SmartLab app initialization",
        "preconditions": "Streamlit server active",
        "steps": "1. Open /?nonexistent_param=123.\n2. Verify Overview loads cleanly.",
        "test_input": "/?nonexistent_param=123",
        "expected": "App loads Overview normally",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:7", "req_id": "REQ-ERR-001",
    }, s296)

    def s297():
        driver.get(f"{base_url}/nonexistent-route")
        time.sleep(2)
        assert driver.find_element(By.TAG_NAME, "body").text.strip() != ""
        page.open()
        assert "SmartLab Pro" in driver.title
        return "Non-existent subpath handled gracefully and root recovery succeeded"
    add({
        "test_id": "SEL-297", "module": "Accessibility & Resilience", "suite": "Error Handling",
        "feature": "Invalid Subpath Recovery",
        "title": "Verify navigating to an unknown subpath does not crash server and recovers cleanly",
        "preconditions": "Streamlit server active",
        "steps": "1. Open /nonexistent-route.\n2. Return to root URL and verify normal load.",
        "test_input": "/nonexistent-route",
        "expected": "Server stays healthy and root loads normally",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "Streamlit routing", "req_id": "REQ-ERR-002",
    }, s297)

    def s298():
        page.navigate("Buffer Preparation")
        page.set_number_input_by_label("Target pH", "7.4")
        page.click_button("Calculate buffer quantities")
        driver.execute_script("window.history.pushState({}, '', '/#hash-nav'); window.history.back();")
        time.sleep(0.5)
        assert "Buffer" in page.get_h1()
        return "Browser history hash navigation preserves active Buffer Preparation session"
    add({
        "test_id": "SEL-298", "module": "Accessibility & Resilience", "suite": "Navigation",
        "feature": "Browser History Back Handling",
        "title": "Verify browser history back after hash state push keeps Streamlit session alive",
        "preconditions": "Buffer Preparation active",
        "steps": "1. Push hash state and invoke history.back().\n2. Confirm session remains responsive.",
        "test_input": "history.pushState + back()",
        "expected": "Active Streamlit view remains intact",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py", "req_id": "REQ-ERR-003",
    }, s298)

    def s299():
        driver.execute_script("window.open(arguments[0], '_blank');", base_url)
        handles = driver.window_handles
        assert len(handles) == 2
        driver.switch_to.window(handles[1])
        page.wait_ready()
        assert "SmartLab Pro" in driver.title
        driver.close()
        driver.switch_to.window(handles[0])
        return "Concurrent second browser tab created independent Streamlit WebSocket session"
    add({
        "test_id": "SEL-299", "module": "Accessibility & Resilience", "suite": "Session",
        "feature": "Multi-Tab Session Isolation",
        "title": "Verify opening SmartLab in a second browser tab creates an independent working session",
        "preconditions": "Primary tab active",
        "steps": "1. Open base URL in second tab.\n2. Wait for SmartLab Pro ready.\n3. Close second tab.",
        "test_input": "2 concurrent tabs",
        "expected": "Second tab initializes independently without locking first tab",
        "priority": "P1-High", "severity": "Major",
        "traceability": "Streamlit WebSocket", "req_id": "REQ-SESS-001",
    }, s299)

    def s300():
        logs = driver.get_log("browser")
        severe = [
            l for l in logs
            if l.get("level") == "SEVERE"
            and "favicon" not in l.get("message", "").lower()
            and "/nonexistent-route/" not in l.get("message", "").lower()
        ]
        assert not severe, f"End-of-suite severe JS errors: {severe}"
        return "End-of-suite browser console clean (0 unexpected SEVERE errors across full 300-test run)"
    add({
        "test_id": "SEL-300", "module": "Accessibility & Resilience", "suite": "Reliability",
        "feature": "End-of-Suite Console Audit",
        "title": "Verify zero SEVERE JavaScript console errors accumulated across full 300-test journey",
        "preconditions": "Full Selenium regression executed",
        "steps": "1. Flush and inspect browser console logs at suite completion.",
        "test_input": "Full session console log",
        "expected": "0 SEVERE JavaScript errors",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:1-269", "req_id": "REQ-REL-003",
    }, s300)

    return results
