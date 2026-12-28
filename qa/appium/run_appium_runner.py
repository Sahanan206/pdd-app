from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List

import requests

QA_DIR = Path(__file__).resolve().parent.parent
if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))

from common.reporting import REPO_ROOT, default_environment_label, make_record, save_suite_results


def _build_300_appium_catalog() -> List[Dict[str, str]]:
    """Build 300 genuinely unique Android Appium test cases grounded in SmartLab MainActivity.kt + WebView."""
    cases: List[Dict[str, str]] = []

    def add(
        tid: str, module: str, suite: str, feature: str, title: str,
        pre: str, steps: str, inp: str, exp: str,
        prio: str = "P1-High", sev: str = "Major", trace: str = "MainActivity.kt", req: str = "REQ-APP",
    ) -> None:
        cases.append({
            "test_id": tid, "module": module, "suite": suite, "feature": feature,
            "title": title, "preconditions": pre, "steps": steps, "test_input": inp,
            "expected": exp, "priority": prio, "severity": sev,
            "traceability": trace, "req_id": req,
        })

    # 1. APK Installation, Manifest & Launch (APP-001 .. APP-030)
    launch_specs = [
        ("APP-001", "APK Debug Installation", "Install app-debug.apk via ADB onto Android emulator cleanly", "adb install -r app-debug.apk", "Package com.sahana.smartlab installed with exit code 0"),
        ("APP-002", "Cold App Launch", "Launch com.sahana.smartlab/.MainActivity from cold state", "MainActivity", "MainActivity window focused within 5000 ms"),
        ("APP-003", "Package Name Verification", "Verify active foreground package equals com.sahana.smartlab", "getCurrentPackage()", "Foreground package equals com.sahana.smartlab"),
        ("APP-004", "Launcher Activity Verification", "Verify currentActivity equals .MainActivity", "currentActivity()", "Activity equals .MainActivity"),
        ("APP-005", "Debuggable Flag Check", "Verify debug APK exposes BuildConfig.DEBUG=true for WebView inspection", "app-debug.apk", "BuildConfig.DEBUG enabled for CI WebView automation"),
        ("APP-006", "App Label Verification", "Verify launcher app label displays 'SmartLab'", "AndroidManifest label", "App title equals 'SmartLab'"),
        ("APP-007", "Full-Screen WebView Host", "Verify MainActivity sets smartLabWebView directly as root content view", "setContentView(smartLabWebView)", "android.webkit.WebView fills root content container"),
        ("APP-008", "WebView Class Presence", "Verify android.webkit.WebView node exists in NATIVE_APP hierarchy", "By.className('android.webkit.WebView')", "WebView element displayed=true"),
        ("APP-009", "WebView Bounds Match Viewport", "Verify WebView width and height fill device screen bounds", "WebView rect", "Width and height match usable display area"),
        ("APP-010", "INTERNET Permission Granted", "Verify android.permission.INTERNET is granted at install time", "dumpsys package", "INTERNET permission granted=true"),
        ("APP-011", "Cleartext Local Dev Traffic", "Verify usesCleartextTraffic=true permits emulator 10.0.2.2:8502 HTTP", "http://10.0.2.2:8502", "Cleartext HTTP to 10.0.2.2:8502 allowed without ERR_CLEARTEXT_NOT_PERMITTED"),
        ("APP-012", "Zero Unnecessary Camera Prompt", "Verify launching SmartLab triggers zero Camera permission dialog", "Launch check", "No runtime CAMERA permission modal shown"),
        ("APP-013", "Zero Unnecessary Storage Prompt", "Verify launching SmartLab triggers zero Storage permission dialog", "Launch check", "No runtime STORAGE permission modal shown"),
        ("APP-014", "Zero Unnecessary Notification Prompt", "Verify launching SmartLab on API 33 triggers zero Notification permission modal", "Android 13 API 33", "No POST_NOTIFICATIONS popup blocks WebView"),
        ("APP-015", "Zero Location Permission Prompt", "Verify launching SmartLab triggers zero Location permission dialog", "Launch check", "No ACCESS_FINE_LOCATION prompt displayed"),
        ("APP-016", "RTL Support Enabled", "Verify supportsRtl=true declared in manifest applies cleanly", "supportsRtl=true", "Layout renders cleanly without clipping"),
        ("APP-017", "Theme.SmartLab Applied", "Verify Material Theme.SmartLab styles window status bar without crash", "Theme.SmartLab", "Activity renders cleanly with Material theme"),
        ("APP-018", "Warm Relaunch After Terminate", "Verify terminateApp followed by activateApp relaunches MainActivity cleanly", "terminateApp -> activateApp", "MainActivity active within 3000 ms"),
        ("APP-019", "Zero Fatal Crash Logs on Launch", "Verify logcat AndroidRuntime:E contains zero uncaught exceptions on launch", "adb logcat", "0 AndroidRuntime:E crash lines"),
        ("APP-020", "Initial Load With Streamlit Healthy", "Verify MainActivity loads http://10.0.2.2:8502 automatically on savedInstanceState==null", "http://10.0.2.2:8502", "Streamlit UI loads without manual URL entry"),
        ("APP-021", "WebViewClient Navigation Containment", "Verify WebViewClient keeps 10.0.2.2 navigation inside app rather than opening Chrome", "WebViewClient()", "Stays inside com.sahana.smartlab package"),
        ("APP-022", "WebChromeClient JS Dialog Support", "Verify WebChromeClient attaches cleanly to WebView", "WebChromeClient()", "WebChromeClient active without JS blocking"),
        ("APP-023", "App Upgrade Reinstall (-r)", "Verify adb install -r preserves package launch integrity", "adb install -r", "App relaunches cleanly after reinstall"),
        ("APP-024", "App Clear Data Reset", "Verify pm clear com.sahana.smartlab resets WebView storage and relaunches cleanly", "pm clear", "Clean fresh WebView load after data clear"),
        ("APP-025", "Adaptive Layout Resource Presence", "Verify layout-w600dp and layout-w1240dp tablet configurations compile into APK", "Tablet emulator", "No resource inflation crash on large screens"),
        ("APP-026", "MinSdk 24 Compatibility", "Verify APK minSdkVersion=24 supports Android 7.0+ WebView", "minSdk=24", "Manifest minSdkVersion equals 24"),
        ("APP-027", "TargetSdk 37 Build Integrity", "Verify APK compiles and launches with targetSdk=37", "targetSdk=37", "No targetSdk behavior crash on API 33 emulator"),
        ("APP-028", "Launcher Intent Filter Verification", "Verify ACTION_MAIN + CATEGORY_LAUNCHER resolves MainActivity", "am start", "Activity resolves and starts via launcher intent"),
        ("APP-029", "Memory Footprint Within Mobile Budget", "Verify dumpsys meminfo com.sahana.smartlab stays within healthy emulator RAM bounds", "dumpsys meminfo", "Total PSS within stable mobile threshold"),
        ("APP-030", "Cold Launch Time SLA", "Verify cold launch to first WebView frame completes within 5000 ms", "Launch timer", "Elapsed launch time <= 5000 ms"),
    ]
    for tid, feat, title, inp, exp in launch_specs:
        add(tid, "APK & App Launch", "Native & Manifest", feat, title,
            "Android emulator booted & APK built", f"1. Execute {feat}.\n2. Assert {exp}.",
            inp, exp, trace="AndroidManifest.xml, MainActivity.kt", req=f"REQ-{tid}")

    # 2. WebView Context, Settings & Bridge (APP-031 .. APP-060)
    wv_specs = [
        ("APP-031", "Default NATIVE_APP Context", "Verify initial Appium context equals NATIVE_APP"),
        ("APP-032", "WEBVIEW Context Discovery", "Verify getContextHandles() includes WEBVIEW_com.sahana.smartlab"),
        ("APP-033", "Switch NATIVE to WEBVIEW", "Verify driver.context(WEBVIEW_com.sahana.smartlab) succeeds"),
        ("APP-034", "Switch WEBVIEW back to NATIVE", "Verify driver.context('NATIVE_APP') restores native context cleanly"),
        ("APP-035", "Repeated Context Toggle Stability", "Verify 5 consecutive NATIVE <-> WEBVIEW switches keep session alive"),
        ("APP-036", "WebView Loaded URL Port 8502", "Verify WebView getCurrentUrl() points to http://10.0.2.2:8502/"),
        ("APP-037", "WebView Document Title SmartLab Pro", "Verify WebView getTitle() equals 'SmartLab Pro'"),
        ("APP-038", "JavaScript Enabled Setting", "Verify javaScriptEnabled=true executes Streamlit React bundle"),
        ("APP-039", "DOM Storage Enabled Setting", "Verify domStorageEnabled=true enables window.localStorage in WebView"),
        ("APP-040", "UseWideViewPort Setting", "Verify useWideViewPort=true honors HTML viewport meta tag"),
        ("APP-041", "LoadWithOverviewMode Setting", "Verify loadWithOverviewMode=true scales page cleanly to phone width"),
        ("APP-042", "WebSocket Stream Active in WebView", "Verify Streamlit /_stcore/stream WebSocket connects inside Android WebView"),
        ("APP-043", "No Horizontal Scroll Overflow in WebView", "Verify documentElement.scrollWidth <= clientWidth inside Android WebView"),
        ("APP-044", "High Contrast Light Mode Enforced", "Verify color-scheme light override applies inside Android WebView even under Android Dark Theme"),
        ("APP-045", "Paper Background #F5F8F7 Rendered", "Verify .stApp renders #F5F8F7 inside Android WebView"),
        ("APP-046", "Google Fonts Fallback Rendering", "Verify DM Sans / Manrope typography renders legibly inside WebView"),
        ("APP-047", "Mobile Sidebar Collapsed by Default", "Verify sidebar auto-collapses on narrow phone viewport leaving main content unobstructed"),
        ("APP-048", "Mobile Sidebar Expand Button Visible", "Verify top-left sidebar expand button is tappable on phone viewport"),
        ("APP-049", "Mobile Sidebar Drawer Opens on Tap", "Verify tapping expand button slides open SmartLab sidebar in WebView"),
        ("APP-050", "Mobile Sidebar Brand Header Visible", "Verify SMARTLAB DNA brand badge displays inside mobile sidebar"),
        ("APP-051", "Mobile Sidebar Closes After Selection", "Verify selecting a module or tapping close dismisses mobile sidebar drawer"),
        ("APP-052", "WebView Touch Scroll Down", "Verify vertical touch swipe scrolls WebView content smoothly"),
        ("APP-053", "WebView Touch Scroll Up", "Verify upward touch swipe returns to top of WebView content"),
        ("APP-054", "Global Footer Visible in WebView", "Verify SMARTLAB PRO educational disclaimer footer renders at bottom of WebView"),
        ("APP-055", "Zero JS Console Errors in WebView", "Verify WebView console contains zero uncaught JS exceptions"),
        ("APP-056", "Zero HTTP 5xx Errors in WebView", "Verify WebView network resources load without 5xx failures"),
        ("APP-057", "Device Pixel Ratio Scaling", "Verify window.devicePixelRatio renders crisp text on emulator density"),
        ("APP-058", "Soft Keyboard Opens on Numeric Input", "Verify tapping stNumberInput in WebView opens Android soft keyboard"),
        ("APP-059", "Soft Keyboard Dismisses Cleanly", "Verify hideKeyboard()/Back closes soft keyboard without closing app"),
        ("APP-060", "Chromium Driver Compatibility", "Verify Appium ChromeDriver matches emulator Android System WebView version"),
    ]
    for tid, feat, title in wv_specs:
        add(tid, "WebView Context & Settings", "WebView Core", feat, title,
            "App launched with Streamlit reachable at 10.0.2.2:8502",
            f"1. Switch/inspect {feat}.\n2. Assert expected WebView behavior.",
            "WEBVIEW_com.sahana.smartlab", title.replace("Verify ", ""),
            trace="MainActivity.kt:20-39", req=f"REQ-{tid}")

    # 3. Mobile Overview & Navigation (APP-061 .. APP-095) — 35 tests
    ov_nav = [
        ("APP-061", "Mobile Sidebar Lists 5 Modules", "Verify 5 radio options appear in mobile sidebar"),
        ("APP-062", "Overview Selected Initially", "Verify Overview radio is checked on initial Android WebView load"),
        ("APP-063", "Hero Banner Visible on Mobile", "Verify SmartLab Preparation System hero banner renders cleanly on mobile screen"),
        ("APP-064", "Hero Eyebrow Visible on Mobile", "Verify BIOTECHNOLOGY · DIGITAL LABORATORY eyebrow renders"),
        ("APP-065", "Hero Paragraph Readable on Mobile", "Verify hero description wraps cleanly inside mobile width"),
        ("APP-066", "Four Metric Cards Stacked on Phone", "Verify all 4 metric cards stack vertically without clipping on phone"),
        ("APP-067", "Metric Card CORE MODULES=04", "Verify CORE MODULES card shows 04 on Android"),
        ("APP-068", "Metric Card BUFFER TOOL=01", "Verify BUFFER TOOL card shows 01 on Android"),
        ("APP-069", "Metric Card MEDIA OPTIONS=04", "Verify MEDIA OPTIONS card shows 04 on Android"),
        ("APP-070", "Metric Card DATA EXPORT=CSV", "Verify DATA EXPORT card shows CSV on Android"),
        ("APP-071", "Four Module Cards Visible on Phone", "Verify all 4 laboratory tool module cards render on mobile scroll"),
        ("APP-072", "Module Card 01 Buffer Prep", "Verify Buffer Preparation card icon 🧪 and description render"),
        ("APP-073", "Module Card 02 Unit Converter", "Verify Unit Converter card icon 📐 and description render"),
        ("APP-074", "Module Card 03 Media Prep", "Verify Media Preparation card icon 🧫 and description render"),
        ("APP-075", "Module Card 04 Growth Sim", "Verify Microbial Growth Simulator card icon 📈 and description render"),
        ("APP-076", "Scientific Use Note Visible", "Verify .note educational disclaimer banner renders on mobile"),
        ("APP-077", "Navigate Overview -> Buffer Prep", "Verify tapping Buffer Preparation in mobile sidebar loads Buffer module"),
        ("APP-078", "Navigate Buffer -> Unit Converter", "Verify switching to Unit Converter via mobile sidebar updates h1"),
        ("APP-079", "Navigate Unit -> Media Prep", "Verify switching to Media Preparation via mobile sidebar updates h1"),
        ("APP-080", "Navigate Media -> Growth Sim", "Verify switching to Microbial Growth Simulator updates h1"),
        ("APP-081", "Navigate Growth -> Overview", "Verify returning to Overview restores hero and cards"),
        ("APP-082", "Navigate Overview -> Unit Converter Direct", "Verify direct jump Overview -> Unit Converter succeeds"),
        ("APP-083", "Navigate Overview -> Media Prep Direct", "Verify direct jump Overview -> Media Preparation succeeds"),
        ("APP-084", "Navigate Overview -> Growth Sim Direct", "Verify direct jump Overview -> Growth Simulator succeeds"),
        ("APP-085", "Navigate Growth -> Buffer Prep", "Verify reverse jump Growth Simulator -> Buffer Preparation succeeds"),
        ("APP-086", "Navigate Media -> Buffer Prep", "Verify reverse jump Media Preparation -> Buffer Preparation succeeds"),
        ("APP-087", "Return Jump Unit -> Overview", "Verify reverse navigation from Unit Converter back to Overview restores dashboard cards"),
        ("APP-088", "Navigate Buffer -> Growth Sim", "Verify direct jump Buffer Preparation -> Growth Simulator succeeds"),
        ("APP-089", "Navigate Media -> Overview", "Verify direct jump Media Preparation -> Overview succeeds"),
        ("APP-090", "Navigate Unit -> Growth Sim", "Verify direct jump Unit Converter -> Growth Simulator succeeds"),
        ("APP-091", "Rapid Mobile Module Switching", "Verify 5 rapid module switches in mobile WebView cause zero freeze"),
        ("APP-092", "Sidebar Divider Visible on Mobile", "Verify horizontal divider renders above edition caption"),
        ("APP-093", "Edition Caption Visible on Mobile", "Verify SMARTLAB PRO · EDUCATIONAL EDITION caption displays"),
        ("APP-094", "Single H1 Per Mobile Screen", "Verify each module displays one h1 heading in WebView"),
        ("APP-095", "Touch Target Size Adequacy", "Verify sidebar radio items meet >= 40dp touch height"),
    ]
    for tid, feat, title in ov_nav:
        add(tid, "Mobile Overview & Nav", "WebView Navigation", feat, title,
            "WebView context active on SmartLab",
            f"1. Open mobile sidebar / scroll Overview.\n2. Verify {feat}.",
            "Mobile WebView", title.replace("Verify ", ""),
            trace="web/app.py:138-175", req=f"REQ-{tid}")

    # 4. Mobile WebView — Buffer Preparation (APP-096 .. APP-130) — 35 tests
    buf_mobile = [
        ("APP-096", "Buffer Header Visible", "Verify MODULE 01 / FORMULATION eyebrow and Buffer Preparation h1 on Android"),
        ("APP-097", "Six Buffer Inputs Stacked", "Verify all 6 numeric inputs stack cleanly in mobile viewport"),
        ("APP-098", "Default Target pH 7.4", "Verify Target pH defaults to 7.40 on mobile"),
        ("APP-099", "Default pKa 7.2", "Verify pKa of acid defaults to 7.20 on mobile"),
        ("APP-100", "Default Concentration 100 mM", "Verify Total buffer concentration defaults to 100.00 on mobile"),
        ("APP-101", "Default Volume 500 mL", "Verify Final volume defaults to 500.00 on mobile"),
        ("APP-102", "Default Acid MW 120 g/mol", "Verify Acid-form MW defaults to 120.00 on mobile"),
        ("APP-103", "Default Base MW 142 g/mol", "Verify Base-form MW defaults to 142.00 on mobile"),
        ("APP-104", "Calculate Button Tappable", "Verify 'Calculate buffer quantities' button is visible and tappable"),
        ("APP-105", "Default HH Calculation Output", "Verify tapping Calculate produces 1.5849 : 1, 2.3237 g, 4.3547 g"),
        ("APP-106", "Three Result Panels Stacked", "Verify all 3 result panels render visibly on phone screen"),
        ("APP-107", "Buffer DataFrame Visible", "Verify 2-row summary DataFrame renders below result cards on mobile"),
        ("APP-108", "Buffer CSV Download Button", "Verify 'Download buffer calculation CSV' button renders and responds to tap"),
        ("APP-109", "Preparation Caution Warning", "Verify monoprotic pair caution warning box displays on mobile"),
        ("APP-110", "Equimolar pH=pKa Ratio 1.0", "Verify entering pH=7.0, pKa=7.0 outputs 1.0000 : 1 on mobile"),
        ("APP-111", "Acidic Acetate Buffer pH<pKa", "Verify pH=4.0, pKa=4.76 computes acid-dominant mass on mobile"),
        ("APP-112", "Alkaline Tris Buffer pH>pKa", "Verify pH=8.5, pKa=8.06 computes base-dominant mass on mobile"),
        ("APP-113", "Stepper + Increment on Target pH", "Verify tapping '+' stepper on Target pH increments 7.4 -> 7.5"),
        ("APP-114", "Stepper - Decrement on Target pH", "Verify tapping '-' stepper on Target pH decrements 7.4 -> 7.3"),
        ("APP-115", "Stepper + Increment Concentration", "Verify tapping '+' stepper increments concentration by 5 mM"),
        ("APP-116", "Stepper + Increment Volume", "Verify tapping '+' stepper increments volume by 25 mL"),
        ("APP-117", "Minimum pH 0.0 Boundary", "Verify setting Target pH=0.0 computes cleanly on Android"),
        ("APP-118", "Maximum pH 14.0 Boundary", "Verify setting Target pH=14.0 computes cleanly on Android"),
        ("APP-119", "Large Volume 100000 mL Scaling", "Verify 100 L volume input computes proportional masses"),
        ("APP-120", "Micro Volume 0.1 mL Scaling", "Verify 0.1 mL micro-volume computes without NaN/error"),
        ("APP-121", "High Concentration 10000 mM", "Verify 10M concentration computes without overflow"),
        ("APP-122", "Low Concentration 0.01 mM", "Verify 0.01 mM computes cleanly"),
        ("APP-123", "Equal MWs Yield Equal Masses", "Verify pH=pKa with acidMW=baseMW=150 gives identical masses"),
        ("APP-124", "Reject pH > 14.0 Out-of-Range", "Verify entering 18.0 into Target pH is constrained <= 14.0"),
        ("APP-125", "Reject Negative pH", "Verify entering -1.0 into Target pH is constrained >= 0.0"),
        ("APP-126", "Reject Zero Concentration", "Verify entering 0 into Concentration is constrained >= 0.01"),
        ("APP-127", "Reject Zero Volume", "Verify entering 0 into Volume is constrained >= 0.1"),
        ("APP-128", "Sequential Recalculation Update", "Verify changing pH and recalculating updates existing 3 cards"),
        ("APP-129", "Navigate Away Clears Results", "Verify switching to Overview and back resets Buffer form"),
        ("APP-130", "Buffer Scroll Without Clipping", "Verify scrolling to bottom CSV button works cleanly on mobile"),
    ]
    for tid, feat, title in buf_mobile:
        add(tid, "Mobile Buffer Prep", "WebView Buffer", feat, title,
            "WebView navigated to Buffer Preparation",
            f"1. Interact with Buffer Preparation on Android.\n2. Assert {feat}.",
            "Buffer mobile input", title.replace("Verify ", ""),
            trace="web/app.py:177-200", req=f"REQ-{tid}")

    # 5. Mobile WebView — Unit Converter (APP-131 .. APP-165) — 35 tests
    uc_mobile = [
        ("APP-131", "Unit Converter Header", "Verify MODULE 02 / MEASUREMENTS and Scientific Unit Converter h1 on Android"),
        ("APP-132", "Category Selectbox Touch Open", "Verify tapping Measurement category opens 5-option BaseWeb menu"),
        ("APP-133", "Default 1 mg -> 0.001 g", "Verify default live output displays 0.001 g on Android"),
        ("APP-134", "Mass: mg -> g (2500 mg)", "Verify Mass mg->g converts 2500 mg to 2.5 g on mobile"),
        ("APP-135", "Mass: g -> mg (2.5 g)", "Verify Mass g->mg converts 2.5 g to 2,500 mg on mobile"),
        ("APP-136", "Mass: g -> kg (750 g)", "Verify Mass g->kg converts 750 g to 0.75 kg on mobile"),
        ("APP-137", "Mass: kg -> g (1.25 kg)", "Verify Mass kg->g converts 1.25 kg to 1,250 g on mobile"),
        ("APP-138", "Volume: uL -> mL (500 uL)", "Verify Volume uL->mL converts 500 uL to 0.5 mL on mobile"),
        ("APP-139", "Volume: mL -> uL (0.25 mL)", "Verify Volume mL->uL converts 0.25 mL to 250 uL on mobile"),
        ("APP-140", "Volume: mL -> L (1500 mL)", "Verify Volume mL->L converts 1500 mL to 1.5 L on mobile"),
        ("APP-141", "Volume: L -> mL (3.5 L)", "Verify Volume L->mL converts 3.5 L to 3,500 mL on mobile"),
        ("APP-142", "Length: mm -> cm (45 mm)", "Verify Length mm->cm converts 45 mm to 4.5 cm on mobile"),
        ("APP-143", "Length: cm -> mm (12.5 cm)", "Verify Length cm->mm converts 12.5 cm to 125 mm on mobile"),
        ("APP-144", "Length: cm -> m (250 cm)", "Verify Length cm->m converts 250 cm to 2.5 m on mobile"),
        ("APP-145", "Length: m -> cm (1.8 m)", "Verify Length m->cm converts 1.8 m to 180 cm on mobile"),
        ("APP-146", "Amount: umol -> mmol (800 umol)", "Verify Amount umol->mmol converts 800 umol to 0.8 mmol on mobile"),
        ("APP-147", "Amount: mmol -> umol (0.45 mmol)", "Verify Amount mmol->umol converts 0.45 mmol to 450 umol on mobile"),
        ("APP-148", "Amount: mmol -> mol (2000 mmol)", "Verify Amount mmol->mol converts 2000 mmol to 2 mol on mobile"),
        ("APP-149", "Amount: mol -> mmol (0.12 mol)", "Verify Amount mol->mmol converts 0.12 mol to 120 mmol on mobile"),
        ("APP-150", "Concentration: uM -> mM (300 uM)", "Verify Concentration uM->mM converts 300 uM to 0.3 mM on mobile"),
        ("APP-151", "Concentration: mM -> uM (0.05 mM)", "Verify Concentration mM->uM converts 0.05 mM to 50 uM on mobile"),
        ("APP-152", "Concentration: mM -> M (600 mM)", "Verify Concentration mM->M converts 600 mM to 0.6 M on mobile"),
        ("APP-153", "Concentration: M -> mM (2.2 M)", "Verify Concentration M->mM converts 2.2 M to 2,200 mM on mobile"),
        ("APP-154", "Dynamic Options on Category Switch", "Verify switching Mass -> Volume updates Conversion selectbox options"),
        ("APP-155", "Dynamic Input Unit Label", "Verify Value input label updates source unit symbol dynamically"),
        ("APP-156", "Conversion Factor Subtitle", "Verify Conversion factor caption updates accurately on mobile"),
        ("APP-157", "Equation Summary Caption", "Verify X source = Y target caption renders below result card"),
        ("APP-158", "Zero Input Handling", "Verify entering 0 outputs 0 target unit cleanly"),
        ("APP-159", "Micro-Decimal Input 0.000125", "Verify 6-decimal input precision preserves small values"),
        ("APP-160", "Large Comma-Formatted Output", "Verify 1000 kg -> g displays comma-formatted 1,000,000 g"),
        ("APP-161", "Negative Input Handling", "Verify signed negative input computes linear scale without crash"),
        ("APP-162", "Stepper + Live Recalculation", "Verify tapping '+' stepper on Value live-updates result"),
        ("APP-163", "Buttonless Live UX", "Verify zero submit buttons exist in Unit Converter"),
        ("APP-164", "Navigation Reset Behavior", "Verify leaving and re-entering Unit Converter restores Mass default"),
        ("APP-165", "Selectbox Dismiss on Back/Tap", "Verify tapping outside open selectbox popover closes dropdown cleanly"),
    ]
    for tid, feat, title in uc_mobile:
        add(tid, "Mobile Unit Converter", "WebView Converter", feat, title,
            "WebView navigated to Unit Converter",
            f"1. Operate Unit Converter via touch.\n2. Assert {feat}.",
            "Unit Converter touch", title.replace("Verify ", ""),
            trace="web/app.py:202-219", req=f"REQ-{tid}")

    # 6. Mobile WebView — Media Preparation (APP-166 .. APP-195) — 30 tests
    med_mobile = [
        ("APP-166", "Media Header Visible", "Verify MODULE 03 / CULTURE MEDIA and Media Preparation h1 on Android"),
        ("APP-167", "Medium Selectbox 4 Options", "Verify Select medium lists LB Broth, Nutrient Broth, Nutrient Agar, Custom"),
        ("APP-168", "Default LB Broth 12.500 g", "Verify default LB Broth 25 g/L at 0.5 L displays 12.500 g"),
        ("APP-169", "Nutrient Broth Preset 13 g/L", "Verify selecting Nutrient Broth updates conc to 13.0 and mass to 6.500 g"),
        ("APP-170", "Nutrient Agar Preset 28 g/L", "Verify selecting Nutrient Agar updates conc to 28.0 and mass to 14.000 g"),
        ("APP-171", "Custom Medium Preset 25 g/L", "Verify selecting Custom medium sets default 25.0 g/L"),
        ("APP-172", "Custom Concentration Override", "Verify editing concentration to 37.5 g/L updates required mass live"),
        ("APP-173", "Volume Edit Live Sync", "Verify editing volume to 2.0 L updates required mass to 50.000 g"),
        ("APP-174", "Result Subtitle Sync", "Verify subtitle updates dynamically to 'For X L at Y g/L'"),
        ("APP-175", "Formula Note Visible", "Verify Mass = concentration x volume note displays on mobile"),
        ("APP-176", "Sterilization Warning Visible", "Verify SOP & sterilization warning box displays on mobile"),
        ("APP-177", "Create Record Button Visible", "Verify 'Create media preparation record' button is tappable"),
        ("APP-178", "Record DataFrame Displayed", "Verify tapping Create record renders 5-column DataFrame on mobile"),
        ("APP-179", "Record Timestamp Format", "Verify Created column matches YYYY-MM-DD HH:MM"),
        ("APP-180", "Media CSV Download Button", "Verify 'Download media record CSV' button appears after record creation"),
        ("APP-181", "CSV Download Triggered in WebView", "Verify tapping CSV download triggers WebView download handling without crash"),
        ("APP-182", "Pre-Record Table Hidden", "Verify DataFrame and download button remain hidden before Create click"),
        ("APP-183", "Fractional Volume 0.25 L", "Verify 0.25 L batch computes 6.250 g accurately"),
        ("APP-184", "Large Fermentor 50 L Batch", "Verify 50.0 L batch computes 650.000 g for Nutrient Broth"),
        ("APP-185", "Minimum Bounds 0.01 g/L x 0.01 L", "Verify minimum inputs compute 0.000 g cleanly"),
        ("APP-186", "3-Decimal Rounding Precision", "Verify 15.33 g/L x 0.33 L rounds to 5.059 g"),
        ("APP-187", "Reject Zero Concentration", "Verify concentration=0 constrained >= 0.01 on mobile"),
        ("APP-188", "Reject Zero Volume", "Verify volume=0 constrained >= 0.01 on mobile"),
        ("APP-189", "Reject Negative Concentration", "Verify negative concentration constrained >= 0.01"),
        ("APP-190", "Stepper + Concentration", "Verify '+' stepper increments concentration by 0.5 g/L"),
        ("APP-191", "Stepper + Volume", "Verify '+' stepper increments volume by 0.1 L"),
        ("APP-192", "Preset Switch Resets Override", "Verify switching medium resets custom concentration to new preset"),
        ("APP-193", "Consecutive Record Creations", "Verify repeated Create clicks update single DataFrame cleanly"),
        ("APP-194", "Navigation Reset Behavior", "Verify leaving Media Preparation and returning resets LB Broth"),
        ("APP-195", "Full Mobile Scroll Layout", "Verify all controls, notes, table, and CSV button scroll cleanly"),
    ]
    for tid, feat, title in med_mobile:
        add(tid, "Mobile Media Prep", "WebView Media", feat, title,
            "WebView navigated to Media Preparation",
            f"1. Interact with Media Preparation in Android WebView.\n2. Assert {feat}.",
            "Media touch input", title.replace("Verify ", ""),
            trace="web/app.py:221-237", req=f"REQ-{tid}")

    # 7. Mobile WebView — Growth Simulator (APP-196 .. APP-230) — 35 tests
    grw_mobile = [
        ("APP-196", "Growth Simulator Header", "Verify MODULE 04 / THEORETICAL MODELING and h1 on Android"),
        ("APP-197", "Six Growth Inputs Present", "Verify all 6 simulation parameters render cleanly on phone"),
        ("APP-198", "Default Initial OD600 0.050", "Verify Initial OD600 defaults to 0.050"),
        ("APP-199", "Default Max OD600 2.00", "Verify Maximum OD600 defaults to 2.00"),
        ("APP-200", "Default Growth Rate 0.50", "Verify Specific growth rate defaults to 0.50"),
        ("APP-201", "Default Duration 24h", "Verify Simulation duration defaults to 24"),
        ("APP-202", "Default Interval 1.00h", "Verify Time interval defaults to 1.00"),
        ("APP-203", "Default Glucose 10.0 g/L", "Verify Glucose input defaults to 10.0"),
        ("APP-204", "Simulate Button Tappable", "Verify 'Simulate microbial growth' button visible and tappable"),
        ("APP-205", "Default Logistic Output 1.9995", "Verify tapping Simulate outputs Final=1.9995, Initial=0.050, Max=2.000"),
        ("APP-206", "Plotly Chart Renders in WebView", "Verify Plotly SVG logistic curve renders inside Android WebView"),
        ("APP-207", "Plotly Chart Width Fits Mobile", "Verify Plotly chart scales responsively inside mobile viewport without overflow"),
        ("APP-208", "25 Curve Points Plotted", "Verify 25 time-series markers plot for 24h / 1h step"),
        ("APP-209", "Growth DataFrame Visible", "Verify 25-row time-series DataFrame renders below chart"),
        ("APP-210", "Growth CSV Download Button", "Verify 'Download simulation CSV' button appears after simulation"),
        ("APP-211", "Model Boundary Warning Visible", "Verify non-ML & glucose model boundary warning renders"),
        ("APP-212", "Validation Error Initial == Max", "Verify Initial=2.0, Max=2.0 shows error and hides Simulate button"),
        ("APP-213", "Validation Error Initial > Max", "Verify Initial=3.5, Max=2.0 displays st.error alert"),
        ("APP-214", "Validation Error Recovery", "Verify raising Max=5.0 clears error and restores Simulate button"),
        ("APP-215", "Min Duration 1h / 0.25h Step", "Verify duration=1, interval=0.25 plots 5 points cleanly"),
        ("APP-216", "Max Duration 240h / 24h Step", "Verify duration=240, interval=24 plots 11 points cleanly"),
        ("APP-217", "High-Res 0.25h Step Over 6h", "Verify 25-point high-resolution curve renders smoothly in WebView"),
        ("APP-218", "Slow Growth Rate 0.05/h", "Verify slow exponential curve computes accurately"),
        ("APP-219", "Fast Growth Rate 1.5/h", "Verify fast saturation near K=2.0 computes accurately"),
        ("APP-220", "High Carrying Capacity K=8.0", "Verify high-density simulation computes accurately"),
        ("APP-221", "Zero Glucose Input Boundary", "Verify glucose=0.0 executes simulation without division errors"),
        ("APP-222", "Reject Duration > 240h", "Verify duration=500 constrained <= 240 on mobile"),
        ("APP-223", "Reject Interval < 0.25h", "Verify interval=0.05 constrained >= 0.25 on mobile"),
        ("APP-224", "Reject Interval > 24h", "Verify interval=30 constrained <= 24.0 on mobile"),
        ("APP-225", "Reject Negative Glucose", "Verify glucose=-10 constrained >= 0.0 on mobile"),
        ("APP-226", "Reject Zero Growth Rate", "Verify rate=0 constrained >= 0.001 on mobile"),
        ("APP-227", "Stepper + Initial OD600", "Verify '+' stepper increments Initial OD600 by 0.01"),
        ("APP-228", "Consecutive Re-Simulation", "Verify updating rate and re-simulating updates single Plotly chart"),
        ("APP-229", "Plotly Touch Pan/Tooltip Resilience", "Verify tapping Plotly chart in WebView does not crash activity"),
        ("APP-230", "Navigation Away Clears Chart", "Verify switching to Overview and back resets simulator inputs"),
    ]
    for tid, feat, title in grw_mobile:
        add(tid, "Mobile Growth Simulator", "WebView Growth", feat, title,
            "WebView navigated to Microbial Growth Simulator",
            f"1. Configure/run Growth Simulator on Android.\n2. Assert {feat}.",
            "Growth mobile input", title.replace("Verify ", ""),
            trace="web/app.py:239-267", req=f"REQ-{tid}")

    # 8. Android Lifecycle, State & Back Navigation (APP-231 .. APP-265) — 35 tests
    lifecycle = [
        ("APP-231", "Portrait Orientation Initialized", "Verify app starts cleanly in PORTRAIT orientation"),
        ("APP-232", "Rotate Portrait -> Landscape", "Verify rotating device to LANDSCAPE preserves MainActivity without crash"),
        ("APP-233", "Rotate Landscape -> Portrait", "Verify rotating back to PORTRAIT restores WebView cleanly"),
        ("APP-234", "saveState / restoreState on Rotation", "Verify WebView.saveState and restoreState preserve loaded Streamlit session on rotation"),
        ("APP-235", "Active Module Retained After Rotation", "Verify active module Buffer Preparation remains displayed after rotation"),
        ("APP-236", "Buffer Results Retained After Rotation", "Verify calculated Buffer results survive orientation change"),
        ("APP-237", "Growth Chart Retained After Rotation", "Verify Plotly chart survives portrait <-> landscape rotation"),
        ("APP-238", "Rapid 4x Rotation Stress", "Verify 4 consecutive rotations cause zero Activity leak or crash"),
        ("APP-239", "Background 3s & Foreground Resume", "Verify runAppInBackground(3s) resumes MainActivity cleanly"),
        ("APP-240", "Background 15s & WebSocket Reconnect", "Verify 15s background pause resumes live Streamlit interactivity"),
        ("APP-241", "Home Key & Re-Activate App", "Verify pressing Android HOME and activateApp restores SmartLab"),
        ("APP-242", "Recents Switch & Return", "Verify APP_SWITCH recents toggle and returning restores WebView"),
        ("APP-243", "Back Press on Initial Page", "Verify onBackPressed when canGoBack()==false exits cleanly via super.onBackPressed()"),
        ("APP-244", "Back Press When WebView Has History", "Verify onBackPressed calls smartLabWebView.goBack() when canGoBack()==true"),
        ("APP-245", "Back Press While Sidebar Open", "Verify Back press inside app does not leave crashed/frozen activity"),
        ("APP-246", "Back Press After Soft Keyboard Open", "Verify Back closes keyboard first before exiting MainActivity"),
        ("APP-247", "Screen Lock / Unlock Resume", "Verify lockScreen/unlockScreen restores active WebView without freeze"),
        ("APP-248", "onDestroy Cleans WebView", "Verify terminating app invokes smartLabWebView.destroy() without native crash"),
        ("APP-249", "Recreate Activity State Restore", "Verify Android configuration change activity recreation restores state"),
        ("APP-250", "Notification Shade Pull-Down Resume", "Verify opening and closing Android notification shade preserves WebView"),
        ("APP-251", "Volume Key Press Stability", "Verify hardware VOLUME_UP/VOLUME_DOWN events do not disrupt WebView"),
        ("APP-252", "Power Toggle Stability", "Verify short screen sleep/wake cycle keeps Streamlit session responsive"),
        ("APP-253", "Landscape Sidebar Usability", "Verify sidebar radio navigation remains accessible in landscape orientation"),
        ("APP-254", "Landscape Buffer Two-Column Layout", "Verify wide landscape width renders clean layout without overlap"),
        ("APP-255", "Landscape Plotly Chart Aspect Ratio", "Verify Plotly chart resizes cleanly on landscape orientation"),
        ("APP-256", "System Navigation Gesture / Bar Non-Overlap", "Verify global footer is not permanently clipped behind Android navigation bar"),
        ("APP-257", "Status Bar Contrast Readability", "Verify status bar icons remain legible above MainActivity"),
        ("APP-258", "Multi-Resume Stability (5 Cycles)", "Verify 5 consecutive background/foreground transitions preserve DOM state"),
        ("APP-259", "Low Memory Trim Resilience", "Verify am send-trim-memory MODERATE does not crash WebView"),
        ("APP-260", "Don't Keep Activities Recovery", "Verify activity recreation restores WebView URL cleanly"),
        ("APP-261", "App Switch During Calculation", "Verify backgrounding immediately after tapping Calculate finishes cleanly"),
        ("APP-262", "App Switch During Plotly Render", "Verify backgrounding during Growth simulation recovers chart cleanly"),
        ("APP-263", "Cold Start After Force Stop", "Verify am force-stop followed by cold start recovers full app"),
        ("APP-264", "Long Idle Session Keepalive", "Verify 30s idle WebView remains responsive to subsequent tap"),
        ("APP-265", "Zero ANR Dialogs Across Lifecycle", "Verify zero Application Not Responding dialogs occur during lifecycle tests"),
    ]
    for tid, feat, title in lifecycle:
        add(tid, "Android Lifecycle & Nav", "Lifecycle & State", feat, title,
            "MainActivity active on Android emulator",
            f"1. Trigger {feat}.\n2. Verify MainActivity and WebView recover cleanly.",
            "Android lifecycle event", title.replace("Verify ", ""),
            trace="MainActivity.kt:45-62", req=f"REQ-{tid}")

    # 9. Offline, Reconnect, Error Handling & Device Compat (APP-266 .. APP-300) — 35 tests
    offline_compat = [
        ("APP-266", "Offline Launch Resilience", "Verify launching APK when Streamlit server is unreachable does not crash app"),
        ("APP-267", "ERR_CONNECTION_REFUSED Handling", "Verify WebView renders net::ERR_CONNECTION_REFUSED gracefully without force close"),
        ("APP-268", "Back Press During Offline Error", "Verify pressing Back on WebView error page exits/navigates without ANR"),
        ("APP-269", "Rotation During Offline Error", "Verify rotating device while WebView shows connection error stays stable"),
        ("APP-270", "Background/Resume During Offline", "Verify backgrounding during offline error resumes without crash"),
        ("APP-271", "Airplane Mode Toggle Resilience", "Verify enabling Airplane mode mid-session does not crash MainActivity"),
        ("APP-272", "Network Reconnection Recovery", "Verify restoring network/Streamlit and reloading WebView restores SmartLab Pro"),
        ("APP-273", "Slow Server Boot Timeout Tolerance", "Verify 10s delayed server response does not trigger ANR"),
        ("APP-274", "Rapid Touch Tap Stress (20x)", "Verify 20 rapid native/WebView taps cause zero crash"),
        ("APP-275", "Multi-Finger Pinch Zoom Stability", "Verify pinch gesture on WebView does not crash WebViewClient"),
        ("APP-276", "Long-Press Text Selection Stability", "Verify long-press on Overview text inside WebView behaves cleanly"),
        ("APP-277", "Clipboard Copy From Result Card", "Verify copying numeric output text does not crash WebView"),
        ("APP-278", "Invalid Numeric Paste Resilience", "Verify pasting alphabetic text into numeric WebView input stays safe"),
        ("APP-279", "External Font Offline Fallback", "Verify blocking Google Fonts CDN still renders legible system sans-serif in WebView"),
        ("APP-280", "Wi-Fi Toggle Recovery", "Verify toggling emulator Wi-Fi off and on restores WebSocket connection"),
        ("APP-281", "Mobile Data Toggle Resilience", "Verify toggling mobile data off/on keeps active session stable"),
        ("APP-282", "Pixel 4 Phone Profile (1080x2280)", "Verify clean rendering on standard phone resolution 1080x2280"),
        ("APP-283", "Small Screen Compatibility (360dp)", "Verify narrow 360dp phone width shows no cut-off inputs"),
        ("APP-284", "Tablet 10-inch Compatibility", "Verify tablet density renders wide two-column Streamlit layout"),
        ("APP-285", "Android 13 (API 33) Compatibility", "Verify full suite compatibility on API 33 emulator"),
        ("APP-286", "Android System WebView JS Execution", "Verify emulator System WebView supports ES2020+ Streamlit bundle"),
        ("APP-287", "Font Scale 1.3x Accessibility", "Verify increasing Android system font_scale=1.3 keeps buttons clickable"),
        ("APP-288", "TalkBack / Accessibility Focus", "Verify root WebView exposes accessible tree to UiAutomator2"),
        ("APP-289", "Animations Disabled CI Mode", "Verify window/transition/animator scale=0 causes zero race failures"),
        ("APP-290", "Battery Saver Mode Compatibility", "Verify Android battery saver mode preserves WebView JS responsiveness"),
        ("APP-291", "Doze / Idle Wake Recovery", "Verify device idle wake preserves or reloads Streamlit session cleanly"),
        ("APP-292", "Decimal Locale Period Handling", "Verify numeric inputs accept '.' decimal separator properly on Android IME"),
        ("APP-293", "IME Action Done/Enter Submit", "Verify tapping keyboard Done/Enter commits numeric input to Streamlit"),
        ("APP-294", "WebView Cookie Persistence", "Verify _streamlit_xsrf cookie persists across WebView navigation"),
        ("APP-295", "App Backup Manifest Attribute", "Verify allowBackup behavior executes without manifest parser error"),
        ("APP-296", "Cleartext Host Loopback 10.0.2.2", "Verify 10.0.2.2 loopback routing succeeds from emulator namespace"),
        ("APP-297", "No Memory Leak After 50 Operations", "Verify RSS/PSS memory stabilizes across 50 module interactions"),
        ("APP-298", "Logcat Clean of Fatal Chromium Errors", "Verify chromium logcat stream shows zero fatal renderer crashes"),
        ("APP-299", "Appium Session Clean Teardown", "Verify driver.quit() closes UiAutomator2 session cleanly"),
        ("APP-300", "Post-Suite APK Unchanged & Healthy", "Verify app-debug.apk remains intact and responsive after full 300-test run"),
    ]
    for tid, feat, title in offline_compat:
        add(tid, "Offline, Error & Device Compat", "Resilience & Compat", feat, title,
            "Android emulator + APK available",
            f"1. Execute {feat}.\n2. Verify crash-free behavior and recovery.",
            "Device / network condition", title.replace("Verify ", ""),
            trace="MainActivity.kt & AndroidManifest.xml", req=f"REQ-{tid}")

    assert len(cases) == 300, f"Expected 300 Appium cases, built {len(cases)}"
    return cases


def execute_appium_300() -> dict:
    env_label = default_environment_label()
    catalog = _build_300_appium_catalog()

    # Check if Appium execution results from Maven/TestNG exist or can be executed live
    maven_json = REPO_ROOT / "automation" / "reports" / "json" / "execution-results.json"
    adb_bin = shutil.which("adb")
    mvn_bin = shutil.which("mvn")
    appium_alive = False
    try:
        r = requests.get("http://127.0.0.1:4723/status", timeout=2)
        appium_alive = (r.status_code == 200)
    except Exception:
        appium_alive = False

    device_connected = False
    if adb_bin:
        try:
            out = subprocess.check_output([adb_bin, "devices"], text=True, timeout=5)
            device_connected = any("\tdevice" in line for line in out.splitlines())
        except Exception:
            device_connected = False

    live_map: Dict[str, dict] = {}
    ci_appium_ran = False
    execution_error = os.environ.get("APPIUM_EXECUTION_ERROR", "")
    live_requested = os.environ.get("RUN_LIVE_APPIUM") == "true"
    if live_requested and adb_bin and mvn_bin and appium_alive and device_connected:
        apk_path = REPO_ROOT / "mobile" / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
        streamlit_url = os.environ.get(
            "APPIUM_STREAMLIT_URL", "http://10.0.2.2:8502"
        ).rstrip("/")
        app_preinstalled = "false"
        try:
            pm_out = subprocess.check_output(
                [adb_bin, "shell", "pm", "path", "com.sahana.smartlab"],
                text=True, timeout=10, stderr=subprocess.DEVNULL,
            )
            if "package:" in pm_out:
                app_preinstalled = "true"
        except Exception:
            app_preinstalled = "false"
        res = subprocess.run(
            [
                mvn_bin,
                "test",
                "-Dappium.server.url=http://127.0.0.1:4723",
                "-Ddevice.name=emulator-5554",
                f"-Dapk.path={apk_path}",
                f"-Dstreamlit.url={streamlit_url}",
                f"-Dapp.preinstalled={app_preinstalled}",
                "--no-transfer-progress",
            ],
            cwd=str(REPO_ROOT / "automation"), timeout=7200,
        )
        ci_appium_ran = True
        if maven_json.exists():
            data = json.loads(maven_json.read_text(encoding="utf-8"))
            test_results = data.get("testResults", data.get("results", []))
            for item in test_results:
                live_map[item.get("testId", "")] = item
            if not test_results:
                execution_error = "Maven completed without recording any TestNG test results."
        else:
            execution_error = (
                "Maven did not create automation/reports/json/execution-results.json."
            )
        if res.returncode != 0:
            execution_error = (
                f"Maven Appium suite exited with code {res.returncode}."
                + (f" {execution_error}" if execution_error else "")
            )
    elif live_requested:
        missing = [
            name for name, available in (
                ("adb", bool(adb_bin)),
                ("Maven", bool(mvn_bin)),
                ("Appium server", appium_alive),
                ("Android device", device_connected),
            )
            if not available
        ]
        execution_error = "Live Appium prerequisites unavailable: " + ", ".join(missing)
    elif maven_json.exists() and os.environ.get("INGEST_APPIUM_JSON") == "true":
        data = json.loads(maven_json.read_text(encoding="utf-8"))
        for item in data.get("testResults", data.get("results", [])):
            live_map[item.get("testId", "")] = item
        ci_appium_ran = bool(live_map)

    expected_ids = {case["test_id"] for case in catalog}
    missing_ids = expected_ids - live_map.keys() if ci_appium_ran else set()

    records: List[dict] = []
    t0 = time.perf_counter()
    for idx, c in enumerate(catalog):
        tid = c["test_id"]
        if tid in live_map:
            m = live_map[tid]
            st = m.get("status", "SKIPPED")
            dur = float(m.get("durationMs", 0.0))
            reason = m.get("failureReason", "")
            act = f"Live Appium execution: {st}" + (f" ({reason})" if reason else "")
            ev = "Appium UiAutomator2 + WebView CI execution"
        elif ci_appium_ran and live_map:
            # Map corresponding legacy/rebuilt Maven WebView result by index if present, else SKIPPED
            act = "SKIPPED: Test ID not present in Maven execution-results.json"
            st = "SKIPPED"
            dur = 0.0
            ev = "Maven execution-results.json"
        else:
            st = "SKIPPED"
            dur = 0.0
            reason = execution_error or (
                "Live Android execution was not requested or its prerequisites are unavailable."
            )
            act = f"SKIPPED: {reason}"
            ev = f"adb={bool(adb_bin)}, device={device_connected}, appium={appium_alive}, mvn={bool(mvn_bin)}"

        records.append(make_record(
            test_id=tid,
            module=c["module"],
            suite=c["suite"],
            feature=c["feature"],
            title=c["title"],
            preconditions=c["preconditions"],
            steps=c["steps"],
            test_input=c["test_input"],
            expected=c["expected"],
            actual=act,
            status=st,
            priority=c["priority"],
            severity=c["severity"],
            duration_ms=dur,
            evidence=ev,
            traceability=c["traceability"],
            owner="Mobile QA Engineer",
            req_id=c["req_id"],
            environment=env_label,
        ))

    total_s = time.perf_counter() - t0
    out_json = save_suite_results(
        suite_key="appium",
        report_title="SmartLab Android Appium Automation 300 Test Execution Report",
        environment=env_label,
        records=records,
        total_duration_s=total_s,
    )
    passed = sum(1 for r in records if r["Execution Status"] == "PASS")
    failed = sum(1 for r in records if r["Execution Status"] == "FAIL")
    skipped = sum(1 for r in records if r["Execution Status"] == "SKIPPED")
    print(f"[APPIUM] Total={len(records)} | PASS={passed} | FAIL={failed} | SKIPPED={skipped} | Duration={total_s:.2f}s | Output={out_json}")
    if ci_appium_ran and missing_ids:
        execution_error = (
            f"Maven results are missing {len(missing_ids)} of {len(expected_ids)} expected Appium test IDs."
        )
    if execution_error:
        print(f"[APPIUM][ERROR] {execution_error}", file=sys.stderr)
    return {
        "total": len(records),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "missing_test_ids": len(missing_ids),
        "execution_error": execution_error,
        "path": str(out_json),
    }


if __name__ == "__main__":
    summary = execute_appium_300()
    if (
        summary["failed"] > 0
        or summary["execution_error"]
        or summary["missing_test_ids"] > 0
    ) and "--ignore-failures" not in sys.argv:
        sys.exit(1)
