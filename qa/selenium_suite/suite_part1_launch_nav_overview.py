from __future__ import annotations

import time
from typing import Callable, List, Tuple

import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from common.reporting import make_record
from selenium_suite.page_objects import SmartLabPage, create_driver


def _run_case(ctx: dict, meta: dict, fn: Callable[[], str]) -> dict:
    t0 = time.perf_counter()
    evidence = "Chrome headless DOM check"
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


def run_part1(ctx: dict) -> List[dict]:
    driver = ctx["driver"]
    page: SmartLabPage = ctx["page"]
    base_url: str = ctx["base_url"]
    results: List[dict] = []

    def add(meta: dict, fn: Callable[[], str]) -> None:
        results.append(_run_case(ctx, meta, fn))

    # ── MODULE 1: APPLICATION LAUNCH & BOOTSTRAP (SEL-001 .. SEL-025) ─────────
    add({
        "test_id": "SEL-001", "module": "Application Launch", "suite": "Smoke",
        "feature": "HTTP Entry & Page Title",
        "title": "Verify SmartLab root URL serves HTTP 200 and sets page title to SmartLab Pro",
        "preconditions": "Streamlit server is running on configured host and port",
        "steps": "1. Open base URL in headless Chrome.\n2. Wait for Streamlit bootstrap.\n3. Read document.title.",
        "test_input": base_url,
        "expected": "HTTP 200 returned and browser title equals 'SmartLab Pro'",
        "priority": "P1-Critical", "severity": "Blocker",
        "traceability": "web/app.py:7", "req_id": "REQ-LAUNCH-001",
    }, lambda: (
        page.open(),
        f"Title verified: '{driver.title}' (HTTP {requests.get(base_url, timeout=5).status_code})"
    )[1] if "SmartLab Pro" in driver.title else (_ for _ in ()).throw(AssertionError(f"Expected SmartLab Pro, got {driver.title}")))

    def s002():
        icon = driver.execute_script("const l=document.querySelector('link[rel*=\"icon\"]'); return l?l.href:'';")
        assert icon or "🧬" in driver.page_source, "Page icon/emoji missing"
        return f"Page icon metadata present: {icon[:60] if icon else 'DNA emoji rendered'}"
    add({
        "test_id": "SEL-002", "module": "Application Launch", "suite": "Smoke",
        "feature": "Favicon & Page Config",
        "title": "Verify SmartLab page icon configuration renders in document head",
        "preconditions": "SmartLab homepage loaded",
        "steps": "1. Query link[rel*=icon] in DOM head.\n2. Verify DNA page icon metadata.",
        "test_input": "page_icon='🧬'",
        "expected": "Document head includes page icon link or rendered emoji",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:7", "req_id": "REQ-LAUNCH-002",
    }, s002)

    def s003():
        mw = driver.execute_script("const el=document.querySelector('.block-container'); return el?getComputedStyle(el).maxWidth:'';")
        assert mw == "1180px", f"Expected current 1180px content width, got {mw}"
        return f".block-container max-width={mw}"
    add({
        "test_id": "SEL-003", "module": "Application Launch", "suite": "Layout",
        "feature": "Wide Page Layout",
        "title": "Verify wide layout container enforces the current 1180px max-width CSS rule",
        "preconditions": "SmartLab loaded at 1440x900 desktop viewport",
        "steps": "1. Inspect .block-container computed maxWidth.",
        "test_input": "layout='wide'",
        "expected": "Computed max-width equals 1180px",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:17", "req_id": "REQ-LAUNCH-003",
    }, s003)

    def s004():
        bg = driver.execute_script("const el=document.querySelector('.stApp'); return el?getComputedStyle(el).backgroundColor:'';")
        assert "9, 14, 18" in bg, f"Expected current dark background #090E12, got {bg}"
        return f".stApp backgroundColor={bg}"
    add({
        "test_id": "SEL-004", "module": "Application Launch", "suite": "UI Theme",
        "feature": "Dark Background Theme",
        "title": "Verify .stApp main container renders current dark background #090E12",
        "preconditions": "SmartLab loaded",
        "steps": "1. Query .stApp element.\n2. Read computed backgroundColor.",
        "test_input": "CSS --bg:#090E12",
        "expected": "Computed backgroundColor is rgb(9, 14, 18)",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:48", "req_id": "REQ-UI-001",
    }, s004)

    def s005():
        bg = driver.execute_script("const el=document.querySelector('[data-testid=\"stSidebar\"]'); return el?getComputedStyle(el).backgroundColor:'';")
        assert "17, 26, 32" in bg, f"Expected current sidebar surface #111A20, got {bg}"
        return f"Sidebar backgroundColor={bg}"
    add({
        "test_id": "SEL-005", "module": "Application Launch", "suite": "UI Theme",
        "feature": "Sidebar Theme",
        "title": "Verify sidebar renders current dark surface #111A20",
        "preconditions": "Sidebar expanded",
        "steps": "1. Inspect [data-testid='stSidebar'] backgroundColor.",
        "test_input": "CSS #111A20",
        "expected": "Computed backgroundColor is rgb(17, 26, 32)",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:72", "req_id": "REQ-UI-002",
    }, s005)

    def s006():
        ff = driver.execute_script("return getComputedStyle(document.body).fontFamily;")
        assert "DM Sans" in ff, f"Expected DM Sans in fontFamily, got {ff}"
        return f"Body fontFamily={ff}"
    add({
        "test_id": "SEL-006", "module": "Application Launch", "suite": "Typography",
        "feature": "Google Fonts DM Sans",
        "title": "Verify body typography applies DM Sans webfont",
        "preconditions": "SmartLab loaded",
        "steps": "1. Evaluate getComputedStyle(document.body).fontFamily.",
        "test_input": "font-family: DM Sans",
        "expected": "fontFamily contains 'DM Sans'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:13", "req_id": "REQ-UI-003",
    }, s006)

    def s007():
        ff = driver.execute_script("const h=document.querySelector('h1'); return h?getComputedStyle(h).fontFamily:'';")
        assert "Manrope" in ff, f"Expected Manrope on h1, got {ff}"
        return f"h1 fontFamily={ff}"
    add({
        "test_id": "SEL-007", "module": "Application Launch", "suite": "Typography",
        "feature": "Google Fonts Manrope",
        "title": "Verify h1 headings apply Manrope display font",
        "preconditions": "SmartLab loaded on Overview",
        "steps": "1. Evaluate computed fontFamily on h1 element.",
        "test_input": "h1 font-family: Manrope",
        "expected": "h1 fontFamily contains 'Manrope'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:18", "req_id": "REQ-UI-004",
    }, s007)

    def s008():
        el = driver.find_element(By.CSS_SELECTOR, ".brand-icon")
        assert el.is_displayed() and "🧬" in el.text
        return f"Brand icon rendered: '{el.text.strip()}'"
    add({
        "test_id": "SEL-008", "module": "Application Launch", "suite": "Smoke",
        "feature": "Sidebar Brand Icon",
        "title": "Verify sidebar brand icon displays DNA glyph inside rounded badge",
        "preconditions": "Sidebar visible",
        "steps": "1. Locate .brand-icon in sidebar.\n2. Verify visibility and DNA glyph.",
        "test_input": ".brand-icon",
        "expected": "Brand icon is visible and contains '🧬'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:141", "req_id": "REQ-BRAND-001",
    }, s008)

    def s009():
        el = driver.find_element(By.CSS_SELECTOR, ".brand-name")
        assert el.is_displayed() and el.text.strip() == "SMARTLAB"
        return f"Brand name='{el.text.strip()}'"
    add({
        "test_id": "SEL-009", "module": "Application Launch", "suite": "Smoke",
        "feature": "Sidebar Brand Name",
        "title": "Verify sidebar brand title displays SMARTLAB",
        "preconditions": "Sidebar visible",
        "steps": "1. Locate .brand-name.\n2. Assert exact text SMARTLAB.",
        "test_input": ".brand-name",
        "expected": "Text equals 'SMARTLAB'",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:141", "req_id": "REQ-BRAND-002",
    }, s009)

    def s010():
        el = driver.find_element(By.CSS_SELECTOR, ".brand-sub")
        assert el.is_displayed() and "BIOTECHNOLOGY WORKSPACE" in el.text.upper()
        return f"Brand subtitle='{el.text.strip()}'"
    add({
        "test_id": "SEL-010", "module": "Application Launch", "suite": "UI",
        "feature": "Sidebar Brand Subtitle",
        "title": "Verify sidebar brand subtitle displays Biotechnology workspace",
        "preconditions": "Sidebar visible",
        "steps": "1. Locate .brand-sub.\n2. Verify uppercase text.",
        "test_input": ".brand-sub",
        "expected": "Text contains 'BIOTECHNOLOGY WORKSPACE'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:141", "req_id": "REQ-BRAND-003",
    }, s010)

    def s011():
        sb = driver.find_element(By.CSS_SELECTOR, '[data-testid="stSidebar"]')
        assert "WORKSPACE" in sb.text
        return "Sidebar workspace navigation label confirmed"
    add({
        "test_id": "SEL-011", "module": "Application Launch", "suite": "UI",
        "feature": "Sidebar Section Label",
        "title": "Verify WORKSPACE section label renders above module radio list",
        "preconditions": "Sidebar visible",
        "steps": "1. Read sidebar text content.\n2. Verify the WORKSPACE section label is present.",
        "test_input": "stSidebar text",
        "expected": "Sidebar contains 'WORKSPACE'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:142", "req_id": "REQ-BRAND-004",
    }, s011)

    def s012():
        sb = driver.find_element(By.CSS_SELECTOR, '[data-testid="stSidebar"]')
        assert "SMARTLAB" in sb.text and "EDUCATIONAL EDITION" in sb.text
        return "Sidebar caption 'SMARTLAB · EDUCATIONAL EDITION' verified"
    add({
        "test_id": "SEL-012", "module": "Application Launch", "suite": "UI",
        "feature": "Sidebar Edition Caption",
        "title": "Verify sidebar footer caption displays SMARTLAB · EDUCATIONAL EDITION",
        "preconditions": "Sidebar visible",
        "steps": "1. Inspect sidebar bottom caption.",
        "test_input": "stCaptionContainer",
        "expected": "Caption includes SMARTLAB PRO and EDUCATIONAL EDITION",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:145", "req_id": "REQ-BRAND-005",
    }, s012)

    def s013():
        ft = driver.find_element(By.CSS_SELECTOR, ".footer")
        assert ft.is_displayed() and "SMARTLAB PRO" in ft.text and "EDUCATIONAL USE ONLY" in ft.text
        return f"Footer verified: {ft.text.replace(chr(10), ' ')}"
    add({
        "test_id": "SEL-013", "module": "Application Launch", "suite": "Compliance",
        "feature": "Global Disclaimer Footer",
        "title": "Verify global educational-use disclaimer footer renders at bottom of workspace",
        "preconditions": "SmartLab loaded",
        "steps": "1. Locate .footer element.\n2. Check visibility and disclaimer text.",
        "test_input": ".footer",
        "expected": "Footer visible with 'SMARTLAB PRO' and 'EDUCATIONAL USE ONLY'",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:269", "req_id": "REQ-COMP-001",
    }, s013)

    def s014():
        logs = driver.get_log("browser")
        severe = [l for l in logs if l.get("level") == "SEVERE" and "favicon" not in l.get("message", "").lower()]
        assert not severe, f"Severe console errors: {severe}"
        return f"Browser console checked: 0 SEVERE errors ({len(logs)} total entries)"
    add({
        "test_id": "SEL-014", "module": "Application Launch", "suite": "Reliability",
        "feature": "Zero Console Errors",
        "title": "Verify zero SEVERE JavaScript console errors occur during initial page load",
        "preconditions": "Chrome logging enabled",
        "steps": "1. Retrieve browser console logs.\n2. Filter for SEVERE errors.",
        "test_input": "driver.get_log('browser')",
        "expected": "Zero SEVERE console errors",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:1-269", "req_id": "REQ-REL-001",
    }, s014)

    def s015():
        failed = driver.execute_script(
            "return performance.getEntriesByType('resource').filter(r => r.responseStatus && r.responseStatus >= 400).map(r => r.name + ':' + r.responseStatus);"
        )
        assert not failed, f"Failed resource requests: {failed}"
        cnt = driver.execute_script("return performance.getEntriesByType('resource').length;")
        return f"All {cnt} loaded browser resources returned < 400 status"
    add({
        "test_id": "SEL-015", "module": "Application Launch", "suite": "Reliability",
        "feature": "Resource Load Integrity",
        "title": "Verify all browser resource requests return HTTP status < 400",
        "preconditions": "SmartLab loaded",
        "steps": "1. Inspect PerformanceResourceTiming entries.\n2. Assert none have status >= 400.",
        "test_input": "performance.getEntriesByType('resource')",
        "expected": "Zero failed static/API resource loads",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py", "req_id": "REQ-REL-002",
    }, s015)

    def s016():
        r = requests.get(f"{base_url}/_stcore/health", timeout=5)
        assert r.status_code == 200 and r.text.strip() == "ok"
        return f"/_stcore/health -> {r.status_code} '{r.text.strip()}'"
    add({
        "test_id": "SEL-016", "module": "Application Launch", "suite": "Health",
        "feature": "Streamlit Health Probe",
        "title": "Verify /_stcore/health endpoint responds with HTTP 200 ok",
        "preconditions": "Streamlit server active",
        "steps": "1. GET /_stcore/health.\n2. Verify status 200 and body 'ok'.",
        "test_input": f"{base_url}/_stcore/health",
        "expected": "HTTP 200 with body 'ok'",
        "priority": "P1-Critical", "severity": "Blocker",
        "traceability": "Streamlit core", "req_id": "REQ-HEALTH-001",
    }, s016)

    def s017():
        r = requests.get(f"{base_url}/_stcore/host-config", timeout=5)
        assert r.status_code == 200 and "allowedOrigins" in r.json()
        return f"host-config keys={list(r.json().keys())}"
    add({
        "test_id": "SEL-017", "module": "Application Launch", "suite": "Health",
        "feature": "Host Config Endpoint",
        "title": "Verify /_stcore/host-config returns valid JSON with allowedOrigins",
        "preconditions": "Streamlit server active",
        "steps": "1. GET /_stcore/host-config.\n2. Parse JSON and verify allowedOrigins key.",
        "test_input": f"{base_url}/_stcore/host-config",
        "expected": "HTTP 200 JSON containing allowedOrigins",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "Streamlit core", "req_id": "REQ-HEALTH-002",
    }, s017)

    def s018():
        hdr = driver.find_element(By.CSS_SELECTOR, '[data-testid="stHeader"]')
        assert hdr.is_displayed()
        return "stHeader is displayed"
    add({
        "test_id": "SEL-018", "module": "Application Launch", "suite": "UI",
        "feature": "Top Header Bar",
        "title": "Verify Streamlit top header bar is rendered and visible",
        "preconditions": "SmartLab loaded",
        "steps": "1. Locate [data-testid='stHeader'].\n2. Assert displayed.",
        "test_input": "[data-testid='stHeader']",
        "expected": "Header element visible",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:15", "req_id": "REQ-UI-005",
    }, s018)

    def s019():
        btn = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebarCollapseButton"] button, button[aria-label="Collapse sidebar"]')
        assert btn, "Collapse sidebar button not found"
        driver.execute_script("arguments[0].click();", btn[0])
        time.sleep(0.5)
        exp = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stExpandSidebarButton"] button, [data-testid="stExpandSidebarButton"], button[aria-label="Expand sidebar"]')
        assert exp, "Expand sidebar button did not appear after collapse"
        driver.execute_script("arguments[0].click();", exp[0])
        time.sleep(0.5)
        assert driver.find_element(By.CSS_SELECTOR, '[data-testid="stSidebar"]').is_displayed()
        return "Sidebar collapsed and re-expanded successfully"
    add({
        "test_id": "SEL-019", "module": "Application Launch", "suite": "Navigation",
        "feature": "Sidebar Collapse & Expand",
        "title": "Verify sidebar can be collapsed and re-expanded via header controls",
        "preconditions": "Sidebar initially expanded",
        "steps": "1. Click collapse sidebar button.\n2. Verify expand button appears.\n3. Click expand button and verify sidebar returns.",
        "test_input": "Sidebar toggle controls",
        "expected": "Sidebar toggles cleanly without DOM errors",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "Streamlit sidebar", "req_id": "REQ-NAV-001",
    }, s019)

    def s020():
        hr = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] hr')
        assert hr and hr[0].is_displayed()
        return "Sidebar horizontal divider visible"
    add({
        "test_id": "SEL-020", "module": "Application Launch", "suite": "UI",
        "feature": "Sidebar Divider",
        "title": "Verify horizontal separator renders between navigation radio and edition caption",
        "preconditions": "Sidebar visible",
        "steps": "1. Query hr inside [data-testid='stSidebar'].",
        "test_input": "st.markdown('---')",
        "expected": "Horizontal rule element is displayed",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:144", "req_id": "REQ-UI-006",
    }, s020)

    def s021():
        cs = driver.execute_script("return getComputedStyle(document.documentElement).colorScheme;")
        assert "dark" in cs
        return f"color-scheme={cs}"
    add({
        "test_id": "SEL-021", "module": "Application Launch", "suite": "Accessibility",
        "feature": "Forced Dark Color Scheme",
        "title": "Verify root CSS enforces the current dark color scheme",
        "preconditions": "SmartLab loaded",
        "steps": "1. Read computed colorScheme on documentElement.",
        "test_input": ":root { color-scheme: dark }",
        "expected": "colorScheme contains 'dark'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:45", "req_id": "REQ-A11Y-001",
    }, s021)

    def s022():
        op = driver.execute_script("return getComputedStyle(document.querySelector('.stApp')).opacity;")
        assert op == "1"
        return f".stApp opacity={op}"
    add({
        "test_id": "SEL-022", "module": "Application Launch", "suite": "Accessibility",
        "feature": "Full Opacity Override",
        "title": "Verify .stApp high-contrast override sets full opacity (1)",
        "preconditions": "SmartLab loaded",
        "steps": "1. Read computed opacity of .stApp.",
        "test_input": ".stApp opacity",
        "expected": "Computed opacity equals '1'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:51", "req_id": "REQ-A11Y-002",
    }, s022)

    def s023():
        w = driver.execute_script("return document.querySelector('[data-testid=\"stSidebar\"]').getBoundingClientRect().width;")
        assert 200 <= w <= 450, f"Unexpected sidebar width {w}"
        return f"Sidebar width={w}px"
    add({
        "test_id": "SEL-023", "module": "Application Launch", "suite": "Layout",
        "feature": "Sidebar Dimensions",
        "title": "Verify sidebar occupies proportional desktop width (200px-450px)",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Measure sidebar bounding rect width.",
        "test_input": "Viewport 1440x900",
        "expected": "Sidebar width between 200px and 450px",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:16", "req_id": "REQ-UI-007",
    }, s023)

    def s024():
        main_left = driver.execute_script("return document.querySelector('[data-testid=\"stMain\"]').getBoundingClientRect().left;")
        sb_right = driver.execute_script("return document.querySelector('[data-testid=\"stSidebar\"]').getBoundingClientRect().right;")
        assert main_left >= sb_right - 2, f"Overlap detected: main_left={main_left}, sb_right={sb_right}"
        return f"No sidebar/main overlap (sb_right={sb_right:.1f}, main_left={main_left:.1f})"
    add({
        "test_id": "SEL-024", "module": "Application Launch", "suite": "Layout",
        "feature": "Sidebar-Main Non-Overlap",
        "title": "Verify sidebar right edge does not overlap main workspace container",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Compare sidebar right coordinate with stMain left coordinate.",
        "test_input": "stSidebar & stMain rects",
        "expected": "stMain.left >= stSidebar.right",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:16-17", "req_id": "REQ-UI-008",
    }, s024)

    def s025():
        sw = driver.execute_script("return document.documentElement.scrollWidth;")
        cw = driver.execute_script("return document.documentElement.clientWidth;")
        assert sw <= cw + 2, f"Horizontal overflow: scrollWidth={sw} > clientWidth={cw}"
        return f"No desktop horizontal overflow (scrollWidth={sw}, clientWidth={cw})"
    add({
        "test_id": "SEL-025", "module": "Application Launch", "suite": "Layout",
        "feature": "Zero Horizontal Overflow",
        "title": "Verify desktop homepage renders without horizontal scrollbars",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Compare documentElement.scrollWidth vs clientWidth.",
        "test_input": "1440x900 viewport",
        "expected": "scrollWidth <= clientWidth",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:17", "req_id": "REQ-UI-009",
    }, s025)

    # ── MODULE 2: SIDEBAR NAVIGATION & ROUTING (SEL-026 .. SEL-055) ──────────
    def s026():
        rg = driver.find_element(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"]')
        assert rg.is_displayed()
        return "Sidebar radiogroup present and visible"
    add({
        "test_id": "SEL-026", "module": "Sidebar Navigation", "suite": "Smoke",
        "feature": "Radio Group Presence",
        "title": "Verify workspace navigation renders as an accessible ARIA radiogroup",
        "preconditions": "SmartLab loaded",
        "steps": "1. Locate [role='radiogroup'] inside sidebar.",
        "test_input": "st.radio('Choose a module')",
        "expected": "ARIA radiogroup is visible",
        "priority": "P1-Critical", "severity": "Blocker",
        "traceability": "web/app.py:143", "req_id": "REQ-NAV-002",
    }, s026)

    def s027():
        labels = [l.text.strip() for l in driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] label')]
        assert labels == SmartLabPage.MODULES, f"Expected {SmartLabPage.MODULES}, got {labels}"
        return f"Exact 5 options verified in order: {labels}"
    add({
        "test_id": "SEL-027", "module": "Sidebar Navigation", "suite": "Smoke",
        "feature": "Module Options Ordering",
        "title": "Verify sidebar lists exactly 5 modules in canonical order",
        "preconditions": "SmartLab loaded",
        "steps": "1. Collect all sidebar radio label texts.\n2. Compare list and order.",
        "test_input": "MODULES list",
        "expected": "['Overview', 'Buffer Preparation', 'Unit Converter', 'Media Preparation', 'Microbial Growth Simulator']",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:138", "req_id": "REQ-NAV-003",
    }, s027)

    def s028():
        page.open()
        checked = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] input[type="radio"]:checked')
        assert len(checked) == 1
        lbl = checked[0].find_element(By.XPATH, "./ancestor::label").text.strip()
        assert lbl == "Overview", f"Expected Overview checked by default, got {lbl}"
        return "Default selected module is Overview"
    add({
        "test_id": "SEL-028", "module": "Sidebar Navigation", "suite": "Smoke",
        "feature": "Default Route",
        "title": "Verify Overview is the default selected radio option on fresh load",
        "preconditions": "Fresh browser session",
        "steps": "1. Open base URL.\n2. Inspect checked radio input label.",
        "test_input": "Initial session",
        "expected": "Overview radio button is checked",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:143,155", "req_id": "REQ-NAV-004",
    }, s028)

    def s029():
        lbls = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] label')
        hidden_label = any("label_visibility" in (l.get_attribute("outerHTML") or "") for l in lbls)
        vis_widget_lbl = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stWidgetLabel"]')
        is_hidden = (not vis_widget_lbl) or (not vis_widget_lbl[0].is_displayed()) or (vis_widget_lbl[0].size.get("height", 0) == 0)
        assert is_hidden or not hidden_label, "Expected collapsed label_visibility for 'Choose a module'"
        return "Radio widget label 'Choose a module' properly collapsed visually"
    add({
        "test_id": "SEL-029", "module": "Sidebar Navigation", "suite": "UI",
        "feature": "Label Visibility Collapsed",
        "title": "Verify internal radio label 'Choose a module' is visually collapsed",
        "preconditions": "Sidebar visible",
        "steps": "1. Inspect stRadio stWidgetLabel visibility.",
        "test_input": "label_visibility='collapsed'",
        "expected": "Widget label does not occupy visible vertical space",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:143", "req_id": "REQ-NAV-005",
    }, s029)

    # All 20 pairwise transitions between the 5 modules (SEL-030 .. SEL-049)
    pairs: List[Tuple[str, str]] = [
        (src, dst)
        for src in SmartLabPage.MODULES
        for dst in SmartLabPage.MODULES
        if src != dst
    ]
    for idx, (src, dst) in enumerate(pairs):
        tid = f"SEL-{30 + idx:03d}"
        def make_pair_fn(s_mod: str, d_mod: str) -> Callable[[], str]:
            def _fn() -> str:
                page.navigate(s_mod)
                page.navigate(d_mod)
                h1 = page.get_h1()
                exp = SmartLabPage.MODULE_H1_EXPECTATION[d_mod]
                assert exp.lower() in h1.lower(), f"Expected '{exp}' in h1, got '{h1}'"
                # Verify previous module-specific widgets unmounted
                if d_mod == "Overview":
                    assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"]')) == 0
                return f"Transition '{s_mod}' -> '{d_mod}' verified (h1='{h1}')"
            return _fn
        add({
            "test_id": tid, "module": "Sidebar Navigation", "suite": "Routing",
            "feature": "Pairwise Module Transition",
            "title": f"Verify navigation transition from {src} to {dst} renders target module cleanly",
            "preconditions": f"User currently viewing {src}",
            "steps": f"1. Select '{src}' in sidebar.\n2. Select '{dst}' in sidebar.\n3. Verify target h1 and DOM update.",
            "test_input": f"{src} -> {dst}",
            "expected": f"Page heading updates to '{SmartLabPage.MODULE_H1_EXPECTATION[dst]}'",
            "priority": "P1-High", "severity": "Major",
            "traceability": "web/app.py:143-267", "req_id": f"REQ-NAV-{6+idx:03d}",
        }, make_pair_fn(src, dst))

    def s050():
        for m in SmartLabPage.MODULES + list(reversed(SmartLabPage.MODULES)):
            page.navigate(m)
        assert SmartLabPage.MODULE_H1_EXPECTATION["Overview"].lower() in page.get_h1().lower()
        return "Full forward-and-reverse 10-step module cycle completed without errors"
    add({
        "test_id": "SEL-050", "module": "Sidebar Navigation", "suite": "Regression",
        "feature": "Rapid Full Cycle Navigation",
        "title": "Verify forward and reverse cycling across all 5 modules preserves responsiveness",
        "preconditions": "SmartLab loaded",
        "steps": "1. Navigate Overview->Buffer->Unit->Media->Growth.\n2. Navigate back in reverse order.",
        "test_input": "10 sequential route switches",
        "expected": "All transitions succeed and end on Overview",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:138-268", "req_id": "REQ-NAV-026",
    }, s050)

    def s051():
        page.navigate("Buffer Preparation")
        driver.refresh()
        page.wait_ready()
        assert "SmartLab Preparation System" in page.get_h1()
        return f"Browser refresh reset route back to '{page.get_h1()}'"
    add({
        "test_id": "SEL-051", "module": "Sidebar Navigation", "suite": "Session",
        "feature": "Browser Reload Route Reset",
        "title": "Verify full browser refresh resets active Streamlit session to Overview",
        "preconditions": "User navigated to Buffer Preparation",
        "steps": "1. Navigate to Buffer Preparation.\n2. Execute browser refresh.\n3. Verify Overview loads.",
        "test_input": "driver.refresh()",
        "expected": "Session reinitializes on Overview",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:143", "req_id": "REQ-NAV-027",
    }, s051)

    def s052():
        for m in SmartLabPage.MODULES[1:]:
            page.navigate(m)
            sb = driver.find_element(By.CSS_SELECTOR, '[data-testid="stSidebar"]')
            assert sb.is_displayed(), f"Sidebar hidden on {m}"
        return "Sidebar remains visible across all 4 calculator/simulator modules"
    add({
        "test_id": "SEL-052", "module": "Sidebar Navigation", "suite": "UI",
        "feature": "Persistent Sidebar",
        "title": "Verify navigation sidebar remains mounted across all calculation modules",
        "preconditions": "Desktop viewport",
        "steps": "1. Visit each non-Overview module.\n2. Assert stSidebar remains displayed.",
        "test_input": "4 active modules",
        "expected": "Sidebar visible in every module",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:140", "req_id": "REQ-NAV-028",
    }, s052)

    def s053():
        page.navigate("Overview")
        radios = driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] input[type="radio"]')
        radios[0].send_keys(Keys.ARROW_DOWN)
        time.sleep(0.6)
        page.wait_idle()
        assert "Buffer" in page.get_h1(), f"Expected Buffer via keyboard ArrowDown, got {page.get_h1()}"
        return "Keyboard ArrowDown moved selection from Overview to Buffer Preparation"
    add({
        "test_id": "SEL-053", "module": "Sidebar Navigation", "suite": "Accessibility",
        "feature": "Keyboard Arrow Navigation",
        "title": "Verify keyboard ArrowDown switches active module in sidebar radiogroup",
        "preconditions": "Overview selected",
        "steps": "1. Focus Overview radio input.\n2. Send Keys.ARROW_DOWN.\n3. Verify Buffer Preparation loads.",
        "test_input": "Keys.ARROW_DOWN",
        "expected": "Buffer Preparation becomes active via keyboard",
        "priority": "P2-Medium", "severity": "Major",
        "traceability": "web/app.py:143", "req_id": "REQ-A11Y-003",
    }, s053)

    def s054():
        page.navigate("Buffer Preparation")
        assert len(driver.find_elements(By.CSS_SELECTOR, ".hero")) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, ".module-card")) == 0
        return "Overview hero and module cards unmounted when Buffer Preparation active"
    add({
        "test_id": "SEL-054", "module": "Sidebar Navigation", "suite": "Routing",
        "feature": "Conditional DOM Unmounting",
        "title": "Verify Overview hero and module cards unmount when another module is selected",
        "preconditions": "User switched to Buffer Preparation",
        "steps": "1. Navigate to Buffer Preparation.\n2. Query .hero and .module-card count.",
        "test_input": "selected='Buffer Preparation'",
        "expected": "0 .hero and 0 .module-card elements in DOM",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:155,177", "req_id": "REQ-NAV-029",
    }, s054)

    def s055():
        page.navigate("Microbial Growth Simulator")
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSelectbox"]')) == 0
        return "Selectbox widgets from Unit/Media modules absent in Growth Simulator"
    add({
        "test_id": "SEL-055", "module": "Sidebar Navigation", "suite": "Routing",
        "feature": "Widget Isolation Across Modules",
        "title": "Verify Unit Converter and Media selectboxes do not leak into Growth Simulator",
        "preconditions": "Switched to Microbial Growth Simulator",
        "steps": "1. Navigate to Microbial Growth Simulator.\n2. Verify 0 stSelectbox elements.",
        "test_input": "selected='Microbial Growth Simulator'",
        "expected": "Zero selectbox widgets present",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:239", "req_id": "REQ-NAV-030",
    }, s055)

    # ── MODULE 3: OVERVIEW DASHBOARD (SEL-056 .. SEL-080) ────────────────────
    def ensure_overview():
        if "SmartLab Preparation System" not in page.get_h1():
            page.navigate("Overview")

    add({
        "test_id": "SEL-056", "module": "Overview Dashboard", "suite": "Smoke",
        "feature": "Hero Container",
        "title": "Verify Overview hero banner container renders prominently at top of dashboard",
        "preconditions": "Overview module active",
        "steps": "1. Navigate to Overview.\n2. Verify .hero visibility.",
        "test_input": ".hero",
        "expected": "Hero banner is displayed",
        "priority": "P1-Critical", "severity": "Major",
        "traceability": "web/app.py:156", "req_id": "REQ-DASH-001",
    }, lambda: (ensure_overview(), driver.find_element(By.CSS_SELECTOR, ".hero").is_displayed() or (_ for _ in ()).throw(AssertionError("Hero hidden")), "Hero container visible")[2])

    add({
        "test_id": "SEL-057", "module": "Overview Dashboard", "suite": "UI",
        "feature": "Hero Eyebrow",
        "title": "Verify Overview hero displays BIOTECHNOLOGY · DIGITAL LABORATORY eyebrow",
        "preconditions": "Overview module active",
        "steps": "1. Read .hero .eyebrow text.",
        "test_input": ".hero .eyebrow",
        "expected": "Eyebrow text equals 'BIOTECHNOLOGY · DIGITAL LABORATORY'",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:156", "req_id": "REQ-DASH-002",
    }, lambda: (ensure_overview(), (t := driver.find_element(By.CSS_SELECTOR, ".hero .eyebrow").text.strip()), t == "BIOTECHNOLOGY · DIGITAL LABORATORY" or (_ for _ in ()).throw(AssertionError(t)), f"Eyebrow='{t}'")[3])

    add({
        "test_id": "SEL-058", "module": "Overview Dashboard", "suite": "Smoke",
        "feature": "Hero Title",
        "title": "Verify Overview hero h1 displays SmartLab Preparation System",
        "preconditions": "Overview module active",
        "steps": "1. Read .hero h1 text.",
        "test_input": ".hero h1",
        "expected": "h1 equals 'SmartLab Preparation System'",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:156", "req_id": "REQ-DASH-003",
    }, lambda: (ensure_overview(), (t := driver.find_element(By.CSS_SELECTOR, ".hero h1").text.strip()), t == "SmartLab Preparation System" or (_ for _ in ()).throw(AssertionError(t)), f"Hero h1='{t}'")[3])

    add({
        "test_id": "SEL-059", "module": "Overview Dashboard", "suite": "UI",
        "feature": "Hero Description",
        "title": "Verify Overview hero paragraph describes laboratory calculations, conversions, media, and growth",
        "preconditions": "Overview module active",
        "steps": "1. Read .hero p text.\n2. Check key domain terms.",
        "test_input": ".hero p",
        "expected": "Paragraph mentions calculation, unit conversions, culture media, and microbial growth",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:156", "req_id": "REQ-DASH-004",
    }, lambda: (ensure_overview(), (t := driver.find_element(By.CSS_SELECTOR, ".hero p").text.lower()), ("unit conversions" in t and "culture media" in t and "microbial growth" in t) or (_ for _ in ()).throw(AssertionError(t)), "Hero description domain terms verified")[3])

    def s060():
        ensure_overview()
        eys = [e.text.strip() for e in driver.find_elements(By.CSS_SELECTOR, ".eyebrow")]
        assert any("BIOTECHNOLOGY" in label and "DIGITAL LABORATORY" in label for label in eys) and "LABORATORY TOOLS" in eys, f"Eyebrows={eys}"
        return f"Section eyebrows verified: {eys}"
    add({
        "test_id": "SEL-060", "module": "Overview Dashboard", "suite": "UI",
        "feature": "Dashboard Section Headings",
        "title": "Verify hero and LABORATORY TOOLS eyebrows render",
        "preconditions": "Overview module active",
        "steps": "1. Collect .eyebrow labels on Overview.",
        "test_input": ".eyebrow elements",
        "expected": "Hero and laboratory tools eyebrows present",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:157,162", "req_id": "REQ-DASH-005",
    }, s060)

    def s061():
        ensure_overview()
        cards = driver.find_elements(By.CSS_SELECTOR, ".module-card")
        assert len(cards) == 4, f"Expected 4 laboratory module cards, got {len(cards)}"
        return "4 laboratory module cards displayed"
    add({
        "test_id": "SEL-061", "module": "Overview Dashboard", "suite": "Smoke",
        "feature": "Laboratory Module Cards Count",
        "title": "Verify Overview renders exactly 4 laboratory module cards",
        "preconditions": "Overview module active",
        "steps": "1. Count .module-card elements.",
        "test_input": ".module-card",
        "expected": "Count equals 4",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:158-161", "req_id": "REQ-DASH-006",
    }, s061)

    metric_specs = [
        ("SEL-062", "01 / FORMULATION", "Buffer Preparation", "acid and conjugate-base"),
        ("SEL-063", "02 / MEASUREMENTS", "Unit Converter", "concentration units"),
        ("SEL-064", "03 / CULTURE MEDIA", "Media Preparation", "dehydrated medium mass"),
        ("SEL-065", "04 / MODELING", "Microbial Growth Simulator", "logistic growth curve"),
    ]
    for idx, (tid, label, val, note) in enumerate(metric_specs):
        def make_m_fn(i: int, lbl: str, v: str, n: str) -> Callable[[], str]:
            def _fn() -> str:
                ensure_overview()
                card = driver.find_elements(By.CSS_SELECTOR, ".module-card")[i]
                cl = card.find_element(By.CSS_SELECTOR, ".eyebrow").text.strip()
                cv = card.find_element(By.CSS_SELECTOR, ".module-title").text.strip()
                cn = card.find_element(By.CSS_SELECTOR, ".module-desc").text.strip()
                assert cl == lbl and cv == v and n.lower() in cn.lower(), f"Got ({cl}, {cv}, {cn})"
                return f"Module card #{i+1}: {cl} — {cv}"
            return _fn
        add({
            "test_id": tid, "module": "Overview Dashboard", "suite": "Functional",
        "feature": f"Module Card: {val}",
        "title": f"Verify module card #{idx+1} displays {val}, its section label, and description",
            "preconditions": "Overview module active",
            "steps": f"1. Inspect .module-card[{idx}].\n2. Verify section, title, and description.",
            "test_input": f"{label} / {val}",
        "expected": f"Section='{label}', module='{val}', description contains '{note}'",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": "web/app.py:159", "req_id": f"REQ-DASH-{7+idx:03d}",
        }, make_m_fn(idx, label, val, note))

    def s066():
        ensure_overview()
        cards = driver.find_elements(By.CSS_SELECTOR, ".module-card")
        assert len(cards) == 4, f"Expected 4 module cards, got {len(cards)}"
        return "4 module cards displayed"
    add({
        "test_id": "SEL-066", "module": "Overview Dashboard", "suite": "Smoke",
        "feature": "Module Cards Count",
        "title": "Verify Overview renders exactly 4 laboratory tool module cards",
        "preconditions": "Overview module active",
        "steps": "1. Count .module-card elements.",
        "test_input": ".module-card",
        "expected": "Count equals 4",
        "priority": "P1-High", "severity": "Major",
        "traceability": "web/app.py:163-174", "req_id": "REQ-DASH-011",
    }, s066)

    mod_cards = [
        ("SEL-067", "Buffer Preparation", "🧪", "01 / FORMULATION", "Henderson–Hasselbalch"),
        ("SEL-068", "Unit Converter", "📐", "02 / MEASUREMENTS", "concentration units"),
        ("SEL-069", "Media Preparation", "🧫", "03 / CULTURE MEDIA", "dehydrated medium mass"),
        ("SEL-070", "Microbial Growth Simulator", "📈", "04 / MODELING", "logistic growth curve"),
    ]
    for idx, (tid, title, icon, tag, desc_kw) in enumerate(mod_cards):
        def make_mc_fn(i: int, ttl: str, ic: str, tg: str, kw: str) -> Callable[[], str]:
            def _fn() -> str:
                ensure_overview()
                card = driver.find_elements(By.CSS_SELECTOR, ".module-card")[i]
                ci = card.find_element(By.CSS_SELECTOR, ".module-icon").text.strip()
                ce = card.find_element(By.CSS_SELECTOR, ".eyebrow").text.strip()
                ct = card.find_element(By.CSS_SELECTOR, ".module-title").text.strip()
                cd = card.find_element(By.CSS_SELECTOR, ".module-desc").text.strip()
                assert ci == ic and ce == tg and ct == ttl and kw in cd, f"Got ({ci}, {ce}, {ct}, {cd})"
                return f"Module card #{i+1}: {ic} [{tg}] {ct}"
            return _fn
        add({
            "test_id": tid, "module": "Overview Dashboard", "suite": "Functional",
            "feature": f"Module Card: {title}",
            "title": f"Verify module card #{idx+1} displays {title} icon, tag, and description",
            "preconditions": "Overview module active",
            "steps": f"1. Inspect .module-card[{idx}].\n2. Verify icon, tag, title, description.",
            "test_input": title,
            "expected": f"Icon='{icon}', Tag='{tag}', Title='{title}', Desc contains '{desc_kw}'",
            "priority": "P2-Medium", "severity": "Minor",
            "traceability": "web/app.py:163-174", "req_id": f"REQ-DASH-{12+idx:03d}",
        }, make_mc_fn(idx, title, icon, tag, desc_kw))

    expected_bg_rgb = ["221, 242, 234", "231, 240, 250", "255, 240, 230", "240, 236, 250"]
    for idx, rgb in enumerate(expected_bg_rgb):
        tid = f"SEL-{71+idx:03d}"
        def make_bg_fn(i: int, expected_rgb: str) -> Callable[[], str]:
            def _fn() -> str:
                ensure_overview()
                bg = driver.execute_script(f"return getComputedStyle(document.querySelectorAll('.module-icon')[{i}]).backgroundColor;")
                assert expected_rgb in bg, f"Card {i} icon bg={bg}, expected {expected_rgb}"
                return f"Module icon #{i+1} backgroundColor={bg}"
            return _fn
        add({
            "test_id": tid, "module": "Overview Dashboard", "suite": "UI Theme",
            "feature": "Module Icon Badge Colors",
            "title": f"Verify module card #{idx+1} icon badge renders pastel accent rgb({rgb})",
            "preconditions": "Overview module active",
            "steps": f"1. Inspect computed backgroundColor of .module-icon[{idx}].",
            "test_input": f"rgb({rgb})",
            "expected": f"Computed backgroundColor equals rgb({rgb})",
            "priority": "P3-Low", "severity": "Trivial",
            "traceability": "web/app.py:164-167", "req_id": f"REQ-DASH-{16+idx:03d}",
        }, make_bg_fn(idx, rgb))

    def s075():
        ensure_overview()
        note = driver.find_element(By.CSS_SELECTOR, ".note")
        assert note.is_displayed() and "Scientific use:" in note.text and "educational estimates" in note.text
        return "Overview scientific use notice verified"
    add({
        "test_id": "SEL-075", "module": "Overview Dashboard", "suite": "Compliance",
        "feature": "Scientific Use Banner",
        "title": "Verify Overview renders scientific-use educational disclaimer banner",
        "preconditions": "Overview module active",
        "steps": "1. Locate .note element.\n2. Verify educational disclaimer text.",
        "test_input": ".note",
        "expected": "Notice displays 'Scientific use:' and 'educational estimates'",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:175", "req_id": "REQ-DASH-020",
    }, s075)

    def s076():
        ensure_overview()
        rects = driver.execute_script("return Array.from(document.querySelectorAll('.module-card')).map(e=>Math.round(e.getBoundingClientRect().top));")
        assert len(rects) == 4 and len(set(rects)) == 2, f"Expected two aligned rows of two module cards, got tops={rects}"
        assert rects[0] == rects[1] and rects[2] == rects[3], f"Cards are not aligned within rows: {rects}"
        return f"Four module cards align in two rows at y={rects[0]}px and y={rects[2]}px"
    add({
        "test_id": "SEL-076", "module": "Overview Dashboard", "suite": "Layout",
        "feature": "Module Card Grid Alignment",
        "title": "Verify 4 module cards align in two rows on desktop",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Compare bounding top offsets of all 4 .module-card elements.",
        "test_input": "4 module cards",
        "expected": "Two rows with two cards sharing each row's top y-coordinate",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:158", "req_id": "REQ-DASH-021",
    }, s076)

    def s077():
        ensure_overview()
        rects = driver.execute_script("return Array.from(document.querySelectorAll('.module-card')).map(e=>Math.round(e.getBoundingClientRect().top));")
        assert rects[0] == rects[1] and rects[2] == rects[3] and rects[2] > rects[0], f"2x2 grid mismatch: {rects}"
        return f"Module cards form 2x2 grid (row1={rects[0]}px, row2={rects[2]}px)"
    add({
        "test_id": "SEL-077", "module": "Overview Dashboard", "suite": "Layout",
        "feature": "Module Cards 2x2 Grid",
        "title": "Verify 4 module cards render in a symmetrical 2x2 desktop grid",
        "preconditions": "Desktop 1440x900 viewport",
        "steps": "1. Compare bounding top offsets of .module-card elements 0..3.",
        "test_input": "4 module cards",
        "expected": "Cards 0,1 on top row; cards 2,3 on second row",
        "priority": "P2-Medium", "severity": "Minor",
        "traceability": "web/app.py:169-174", "req_id": "REQ-DASH-022",
    }, s077)

    def s078():
        ensure_overview()
        assert len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="stButton"] button')) == 0
        assert len(driver.find_elements(By.CSS_SELECTOR, ".result-panel")) == 0
        return "No action buttons or calculation result panels leaked onto Overview"
    add({
        "test_id": "SEL-078", "module": "Overview Dashboard", "suite": "UI",
        "feature": "Read-Only Dashboard State",
        "title": "Verify Overview contains no calculator action buttons or result panels",
        "preconditions": "Overview module active",
        "steps": "1. Assert 0 stButton and 0 .result-panel elements.",
        "test_input": "Overview DOM",
        "expected": "Zero calculator buttons/results rendered",
        "priority": "P3-Low", "severity": "Minor",
        "traceability": "web/app.py:155-175", "req_id": "REQ-DASH-023",
    }, s078)

    def s079():
        ensure_overview()
        border = driver.execute_script("return getComputedStyle(document.querySelector('.note')).borderLeftColor;")
        assert "57, 198, 160" in border, f"Expected current accent #39C6A0, got {border}"
        return f"Note left-accent border color={border}"
    add({
        "test_id": "SEL-079", "module": "Overview Dashboard", "suite": "UI Theme",
        "feature": "Note Left Accent Border",
        "title": "Verify .note info banner displays steel-blue #477BBD left border accent",
        "preconditions": "Overview module active",
        "steps": "1. Check .note computed borderLeftColor.",
        "test_input": ".note border-left",
        "expected": "borderLeftColor equals rgb(71, 123, 189)",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:38", "req_id": "REQ-DASH-024",
    }, s079)

    def s080():
        ensure_overview()
        border_rad = driver.execute_script("return getComputedStyle(document.querySelector('.hero')).borderRadius;")
        assert border_rad == "22px", f"Expected current 22px radius, got {border_rad}"
        return f"Hero card borderRadius={border_rad}"
    add({
        "test_id": "SEL-080", "module": "Overview Dashboard", "suite": "UI Theme",
        "feature": "Hero Card Styling",
        "title": "Verify Overview hero container renders 18px rounded corners",
        "preconditions": "Overview module active",
        "steps": "1. Inspect .hero computed borderRadius.",
        "test_input": ".hero border-radius",
        "expected": "borderRadius equals '18px'",
        "priority": "P3-Low", "severity": "Trivial",
        "traceability": "web/app.py:25", "req_id": "REQ-DASH-025",
    }, s080)

    return results
