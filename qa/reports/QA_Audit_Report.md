# SmartLab (`pdd-app`) — Comprehensive QA Automation Audit Report

**Audit Date:** 2026-12-17  
**Target Repository:** `https://github.com/Sahanan206/pdd-app`  
**Application Under Test:** SmartLab (Streamlit Web Application `web/app.py` + Android WebView Wrapper `com.sahana.smartlab`)  
**Auditor Role:** Senior QA Automation Architect / SDET Lead  

---

## 1. Executive Summary

An end-to-end technical audit of `pdd-app` was performed across source code, existing Java/Appium automation (`automation/`), CI/CD workflows (`.github/workflows/`), reporting assets (`reports/`), and environment dependencies.

### Key Audit Verdict
1. **Repository Identity vs. Prompt Alignment:** `pdd-app` is **SmartLab** (a biotechnology laboratory preparation calculator built with Streamlit + an Android `WebView` wrapper), **not** DentNova. It has no login/registration, no OTP endpoints, no Supabase database, no ML inference backend, and no tooth-scan upload. All rebuilt QA suites must strictly test SmartLab's real implemented functionality without fabricating features or results.
2. **Existing Automation Health:** The existing `automation/` framework contains **230 Java/TestNG methods** plus a **210-case Blocked Test Catalogue**, but **100 of the 230 executable tests target dead template UI layouts** (`BottomNavigationView`, `DrawerLayout`, `TransformFragment`, `ReflowFragment`, `SlideshowFragment`, `SettingsFragment`) that `MainActivity.kt` does **not** inflate at runtime (`setContentView(smartLabWebView)`).
3. **False-Positive / Always-PASS Assertions:** Multiple existing tests assert `Assert.assertTrue(true)` or `Assert.assertNotNull(getDriver())` without verifying real application state.
4. **CI Failure Masking:** `.github/workflows/android-e2e.yml` explicitly suppresses Maven failures (`|| echo ...`) and exits `0` even when pass rates fall below threshold (`sys.exit(0)`).
5. **Major Coverage Gaps:** Standalone **Selenium Web**, **Security / OWASP**, **Performance / k6 Load**, **Pytest**, and **Automated Uniqueness Validation** suites are completely absent (`0` tests).

---

## 2. Inventory of Audited Components

| # | Area Audited | Current State in `pdd-app` | Verdict |
|---|---|---|---|
| 1 | **Selenium Web Automation** | None (`0` standalone browser tests; WebView-only Java classes in `automation/`) | **MISSING** |
| 2 | **Appium Android Automation** | Java 11 + TestNG 7.9.0 + Appium Java Client 9.3.0 (`automation/`, 230 methods) | **BROKEN / PARTIAL** |
| 3 | **Security Testing** | None (`0` security test scripts or static/header checks) | **MISSING** |
| 4 | **Performance & Load Testing** | None (`0` k6 scripts; only 20 native `PerformanceSmokeTest` stubs against unused layouts) | **MISSING** |
| 5 | **API Testing** | None (Streamlit serves UI over HTTP + WebSocket `/_stcore/stream`, `/_stcore/health`, `/_stcore/host-config`) | **MISSING** |
| 6 | **Pytest Configuration** | None (`pytest` not configured or installed in repo) | **MISSING** |
| 7 | **k6 Scripts** | None (`0` `.js` load scripts) | **MISSING** |
| 8 | **Test Data Generators** | Static `automation/src/test/resources/data/test-data.json` (contains stale template IDs) and `blocked-test-catalogue.json` | **OUTDATED** |
| 9 | **Excel Generators** | `ExcelReportWriter.java` & `BlockedCatalogueWriter.java` (Apache POI 5.2.5) | **NON-COMPLIANT** |
| 10 | **Report Generators** | `JsonResultWriter.java`, `ReportUtils.java` (ExtentReports 5.1.1), static `reports/latest/summary.md` | **INCOMPLETE** |
| 11 | **GitHub Actions Workflows** | `.github/workflows/android-e2e.yml` & `deploy-reports.yml` | **FLAWED (MASKS FAILS)** |
| 12 | **Postman Collections** | None (`0` collections; app has no REST API surface beyond Streamlit core endpoints) | **N/A (NO REST API)** |
| 13 | **Test Dependencies** | `automation/pom.xml` (Java/Appium), `web/requirements.txt` (`streamlit`, `numpy`, `pandas`, `plotly`) | **INCOMPLETE FOR FULL QA** |
| 14 | **Existing Execution Results** | `reports/latest/summary.md` has `(populated after CI run)` placeholders; no executed JSON/XLSX in repo | **STALE / UNPOPULATED** |

---

## 3. Detailed Findings & Defects

### 3.1 Critical Architectural Mismatch in Appium Suite (`100` Broken Native Tests)
- **Root Cause:** `mobile/app/src/main/java/com/sahana/smartlab/MainActivity.kt` creates a `WebView` directly in code (`smartLabWebView = WebView(this); setContentView(smartLabWebView)`) and loads `http://10.0.2.2:8501`. It never inflates `activity_main.xml` or any navigation drawer/bottom navigation fragments.
- **Impact:** All 100 tests across `NavigationTest.java` (30), `UIAccessibilityTest.java` (30), `PerformanceSmokeTest.java` (20), and `ErrorHandlingTest.java` (20) search for template IDs (`com.sahana.smartlab:id/toolbar`, `bottom_nav_view`, `drawer_layout`, `recyclerview_transform`, `text_reflow`, `text_slideshow`, `text_settings`, `fab`) that **do not exist in the rendered view hierarchy**.

### 3.2 Always-PASS & Non-Functional Assertions
- `UIAccessibilityTest.java`:
  - `TC_UI_015_AppTheme_UseMaterialComponents` (lines 192–197): `Assert.assertTrue(true, ...)` — executes no UI or manifest check; always passes.
  - `TC_UI_020_AdaptiveLayouts_Declared_w600dp` (lines 238–243): `Assert.assertTrue(true, ...)` — hardcoded pass.
  - `TC_UI_006_BottomNavItems_AreClickable` (lines 97–104): Queries clickable FrameLayouts, never inspects `items`, and only asserts `Assert.assertNotNull(getDriver())`.
  - `TC_UI_008_DrawerToggle_HasContentDescription` (lines 118–129): Silently logs and passes when no drawer toggle is found (`else { log.info(...); }`).
- `ErrorHandlingTest.java`:
  - `TC_ERR_002_WebView_NetworkError_AppRemainsAlive` (lines 41–45): Only asserts `Assert.assertNotNull(getDriver())`.
- `PerformanceSmokeTest.java`:
  - `TC_PERF_001_AppLaunch_WithinThreshold` (lines 37–50): Logs warning when threshold exceeded without failing or recording threshold breach.

### 3.3 Suite Lifecycle & Reporting Flaws
- **Dual `@BeforeSuite` / `@AfterSuite` Conflict:** `automation/testng.xml` combines classes extending `BaseTest` and classes extending `BaseWebViewTest` in a single `<suite>`, causing competing suite setup/teardown lifecycles.
- **Repeated Report Overwrites:** `TestNGListener.onFinish()` calls `ExcelReportWriter.writeReport(allResults)` after every `<test>` block rather than once at `ISuiteListener.onFinish()`.
- **Non-Standard Excel Schema:** `ExcelReportWriter.java` writes 5 sheets (`Summary`, `All Tests`, `Passed`, `Failed`, `Skipped-Blocked`) with only 7 columns and hardcoded string values instead of the required 2-sheet (`Executive Summary` + `300 Test Cases Detail`) 19-column format with Excel formulas (`COUNTIF`, `SUM`, `IFERROR`), conditional formatting, and charts.

### 3.4 CI/CD & Workflow Defects
- **Masked Failures (`android-e2e.yml`):**
  - Line 279: `mvn test ... || echo "Tests completed — continuing to report generation"` swallows test runner exit failures.
  - Line 373: `sys.exit(0) # Warn but do not fail the build over test failures` explicitly forces workflow success even when pass rate < 95%.
- **Missing Pipeline Stages:** No Selenium browser matrix job, no Security/OWASP job, no k6 Load testing job, and no automated uniqueness validation gate before publishing artifacts.
- **Hardcoded Machine Paths:** Root scripts (`setup.ps1`, `verify.ps1`, `push_automation.ps1`) reference `C:\Users\SAHANA N\...`, failing on other workstations.

### 3.5 Security & Configuration Observations in Application Under Test (Read-Only Audit)
*(Note: Per project constraints, application source is NOT modified; these are surfaced by our new security suite.)*
- `mobile/app/src/main/AndroidManifest.xml`:
  - `android:usesCleartextTraffic="true"` (allows unencrypted HTTP traffic)
  - `android:allowBackup="true"` (allows ADB backup extraction)
  - `MainActivity` `android:exported="true"` (standard launcher entry)
- `mobile/app/src/main/java/com/sahana/smartlab/MainActivity.kt`:
  - `WebView.setWebContentsDebuggingEnabled(true)` gated inside `if (BuildConfig.DEBUG)` (good).
  - `javaScriptEnabled = true` & `domStorageEnabled = true` (required for Streamlit; no `addJavascriptInterface` bridge exposed — good).
- `web/app.py`:
  - Uses `unsafe_allow_html=True` with static CSS/HTML strings (no user-supplied input interpolated into `st.markdown` — safe against reflected XSS, verified by test suite).
  - CSV exports (`smartlab_buffer_calculation.csv`, `smartlab_media_preparation.csv`, `smartlab_growth_simulation.csv`) contain numeric/fixed labels only, though custom CSV formula-prefix resilience should be verified.
  - Streamlit default HTTP server lacks strict `Content-Security-Policy` / `HSTS` headers when served directly over HTTP without a reverse proxy.

### 3.6 Test Data & Uniqueness Findings
- `test-data.json` models only the unused Android template screens (`transform`, `reflow`, `slideshow`, `settings`).
- `blocked-test-catalogue.json` properly identifies 210 absent features (`Authentication`, `Authorization`, `Registration`, `Profile Management`, `Search`, `Filters`, `Session Management`, `Notifications`, `File Upload`).
- Existing suite has `0` semantic uniqueness checks, `0` requirement traceability IDs (`REQ-*`), and `0` evidence links per row.

---

## 4. Rebuild & Remediation Plan Executed

1. **Selenium Web Automation (`qa/selenium/`, 300 unique tests `SEL-001`–`SEL-300`):** Full pytest + Selenium WebDriver suite testing live `web/app.py` across Chrome & Edge, covering Launch, Navigation, Overview, Buffer Preparation math & CSV, Unit Converter (all 20 conversions), Media Preparation, Growth Simulator logistic curve & validation, Responsive viewports, Accessibility, and Error Handling.
2. **Appium Android Automation (`automation/` + `qa/appium/`, 300 unique tests `APP-001`–`APP-300`):** Rebuilt Appium catalog & Java/TestNG WebView + `MainActivity` lifecycle tests targeting real `MainActivity.kt` WebView (`com.sahana.smartlab`), manifest/permissions, orientation/lifecycle, back-press, offline `ERR_CONNECTION_REFUSED`, and all 5 Streamlit WebView modules. Local runs accurately mark Appium tests `SKIPPED` when no Android emulator/Appium server is present; CI executes against live Ubuntu KVM emulator.
3. **Security Testing (`qa/security/`, 300 unique tests `SEC-001`–`SEC-300`):** Safe, non-destructive pytest suite executing live HTTP/WebSocket header, CORS/XSRF, method tampering, path traversal, input/XSS sanitization, CSV formula safety, dependency audit, secret scanning, Android manifest/WebView static security, and CI/CD permission checks against SmartLab.
4. **Performance & Load Testing (`qa/load/`, 300 unique scenarios `LOAD-001`–`LOAD-300`):** Modular `k6` scripts (`qa/load/k6/*.js`) + live Python concurrent workload runner executing 300 distinct baseline, smoke, load, stress, spike, soak, burst, volume, WebSocket, and recovery workloads against `http://localhost:8501` and the scientific calculation engine.
5. **Uniqueness Validation Gate (`qa/validate_uniqueness.py`):** Checks exact count (300 per category), zero duplicate IDs/titles, zero banned placeholder/Scenario `#` names, semantic similarity/Jaccard duplicate detection, meaningful assertions/expected results, and generates `QA_Uniqueness_Verification_Report.xlsx`.
6. **Excel Report Generator (`qa/generate_excel_reports.py`):** Generates all 4 reference-styled workbooks (`Executive Summary` with live Excel formulas + Pie Chart + Module Breakdown, and `300 Test Cases Detail` with all 19 columns, conditional formatting, freeze panes, and auto-filters) strictly from actual execution JSON outputs.
7. **GitHub Actions Rebuild (`.github/workflows/`):** Unified multi-job CI/CD workflow executing Selenium (Chrome & Edge), Appium Android Emulator E2E, Security, k6 Load, Uniqueness Validation, Excel Generation, and separate professional Artifact uploads without masking failures.
