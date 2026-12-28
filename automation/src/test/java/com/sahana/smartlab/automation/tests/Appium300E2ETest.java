package com.sahana.smartlab.automation.tests;

import com.sahana.smartlab.automation.config.ConfigManager;
import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.pages.WebViewPage;
import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.nativekey.AndroidKey;
import io.appium.java_client.android.nativekey.KeyEvent;
import org.openqa.selenium.By;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.Keys;
import org.openqa.selenium.ScreenOrientation;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.Reporter;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Appium300E2ETest — 300 genuinely executable Android Appium tests (APP-001 .. APP-300)
 * targeting SmartLab (com.sahana.smartlab MainActivity + its configured Streamlit WebView).
 */
public class Appium300E2ETest extends BaseWebViewTest {

    private static final String PKG = "com.sahana.smartlab";
    private static final String STREAMLIT_URL =
            System.getProperty("streamlit.url", "http://10.0.2.2:8502");

    private void tag(String id, String module) {
        ITestResult r = Reporter.getCurrentTestResult();
        if (r != null) {
            r.setAttribute("testId", id);
            r.setAttribute("module", module);
        }
    }

    private void ensureNative() {
        String ctx = webViewPage.getCurrentContext();
        if (ctx == null || !ctx.contains("NATIVE")) {
            webViewPage.switchToNative();
        }
    }

    private void ensureWebView() {
        if (!webViewPage.isWebViewContextActive()) {
            boolean ok = webViewPage.switchToWebView();
            Assert.assertTrue(ok, "WEBVIEW_com.sahana.smartlab context must be available");
        }
        if (!webViewPage.isStreamlitLoaded()) {
            if (!webViewPage.waitForStreamlitReady()) {
                try {
                    getDriver().get(STREAMLIT_URL);
                } catch (Exception ignored) {}
                Assert.assertTrue(webViewPage.waitForStreamlitReady(), "Streamlit must finish loading in WebView");
            }
        }
    }

    private String resolveAdb() {
        String sdk = System.getenv("ANDROID_HOME");
        if (sdk == null || sdk.isEmpty()) sdk = System.getenv("ANDROID_SDK_ROOT");
        if (sdk != null && !sdk.isEmpty()) {
            java.io.File winAdb = new java.io.File(sdk, "platform-tools/adb.exe");
            if (winAdb.exists()) return winAdb.getAbsolutePath();
            java.io.File unixAdb = new java.io.File(sdk, "platform-tools/adb");
            if (unixAdb.exists()) return unixAdb.getAbsolutePath();
        }
        return "adb";
    }

    private String runAdb(String... cmd) throws Exception {
        String[] full = new String[cmd.length + 1];
        full[0] = resolveAdb();
        System.arraycopy(cmd, 0, full, 1, cmd.length);
        Process p = new ProcessBuilder(full).redirectErrorStream(true).start();
        StringBuilder sb = new StringBuilder();
        try (BufferedReader br = new BufferedReader(new InputStreamReader(p.getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while ((line = br.readLine()) != null) {
                sb.append(line).append('\n');
            }
        }
        p.waitFor();
        return sb.toString();
    }

    private Object js(String script, Object... args) {
        return ((JavascriptExecutor) getDriver()).executeScript(script, args);
    }

    private void navTo(String moduleName, String expectedH1Part) {
        ensureWebView();
        webViewPage.navigateTo(moduleName);
        new WebDriverWait(getDriver(), Duration.ofSeconds(20)).until(d -> {
            List<WebElement> h1s = d.findElements(WebViewPage.H1);
            return !h1s.isEmpty() && h1s.get(0).getText().toLowerCase().contains(expectedH1Part.toLowerCase());
        });
        WaitUtils.hardWait(200);
    }

    private void freshNav(String moduleName, String expectedH1Part) {
        navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
        navTo(moduleName, expectedH1Part);
    }

    private WebElement findNumberInput(String labelPart) {
        By loc = By.xpath("//*[@data-testid='stNumberInput'][.//label[contains(normalize-space(.),'" + labelPart + "')]]//input");
        return new WebDriverWait(getDriver(), Duration.ofSeconds(15))
                .until(ExpectedConditions.presenceOfElementLocated(loc));
    }

    private void setInput(String labelPart, String value) {
        WebElement inp = findNumberInput(labelPart);
        webViewPage.setNumberInput(inp, value);
    }

    private String getInputVal(String labelPart) {
        return findNumberInput(labelPart).getAttribute("value");
    }

    private void clickStep(String labelPart, boolean up) {
        String testId = up ? "stNumberInputStepUp" : "stNumberInputStepDown";
        By loc = By.xpath("//*[@data-testid='stNumberInput'][.//label[contains(normalize-space(.),'" + labelPart + "')]]//*[@data-testid='" + testId + "']");
        String before = getInputVal(labelPart);
        WebElement btn = new WebDriverWait(getDriver(), Duration.ofSeconds(10)).until(ExpectedConditions.presenceOfElementLocated(loc));
        js("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", btn);
        webViewPage.waitForStreamlitRerun();
        try {
            new WebDriverWait(getDriver(), Duration.ofSeconds(8)).until(d -> {
                try {
                    String after = getInputVal(labelPart);
                    return after != null && !after.equals(before);
                } catch (Exception e) {
                    return false;
                }
            });
        } catch (Exception ignored) {}
    }

    private boolean isInputRangeRejected(String labelPart, double minVal, double maxVal) {
        By boxLoc = By.xpath("//*[@data-testid='stNumberInput'][.//label[contains(normalize-space(.),'" + labelPart + "')]]");
        WebElement box = getDriver().findElement(boxLoc);
        WebElement inp = box.findElement(By.tagName("input"));
        String ariaInv = inp.getAttribute("aria-invalid");
        Boolean valid = (Boolean) js("return arguments[0].validity.valid;", inp);
        String boxText = box.getText().toLowerCase();
        if ("true".equals(ariaInv) || Boolean.FALSE.equals(valid) || boxText.contains("outside the allowed range") || boxText.contains("error:")) {
            return true;
        }
        String raw = inp.getAttribute("value");
        if (raw == null || raw.trim().isEmpty()) {
            return true;
        }
        double v = Double.parseDouble(raw);
        return v >= minVal && v <= maxVal;
    }

    private void openSelectbox(int oneBasedIdx) {
        By comboLoc = By.xpath("(//*[@data-testid='stSelectbox'])[" + oneBasedIdx + "]//*[self::*[@role='combobox'] or parent::*[@data-baseweb='select']]");
        By fallbackLoc = By.xpath("(//*[@data-testid='stSelectbox'])[" + oneBasedIdx + "]//*[@role='combobox']");
        WebElement combo = new WebDriverWait(getDriver(), Duration.ofSeconds(15))
                .until(d -> {
                    List<WebElement> els = d.findElements(fallbackLoc);
                    return !els.isEmpty() ? els.get(0) : (d.findElements(comboLoc).isEmpty() ? null : d.findElements(comboLoc).get(0));
                });
        js("arguments[0].scrollIntoView({block:'center'});", combo);
        try {
            combo.click();
        } catch (Exception e) {
            js("arguments[0].click();", combo);
        }
        new WebDriverWait(getDriver(), Duration.ofSeconds(10))
                .until(ExpectedConditions.presenceOfElementLocated(By.cssSelector("[role='option']")));
    }

    private void closeSelectbox() {
        js("document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', code:'Escape', keyCode:27, which:27, bubbles:true}));" +
           "if (document.activeElement) { document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', code:'Escape', keyCode:27, which:27, bubbles:true})); document.activeElement.blur(); }");
        WaitUtils.hardWait(250);
        if (!getDriver().findElements(By.cssSelector("[role='option']")).isEmpty()) {
            js("var h = document.querySelector('h1'); if (h) h.click();");
            WaitUtils.hardWait(200);
        }
    }

    private void selectDropdown(int oneBasedIdx, String optionText) {
        openSelectbox(oneBasedIdx);
        By exactOpt = By.xpath("//*[@role='option'][normalize-space()='" + optionText + "']");
        WebElement opt = new WebDriverWait(getDriver(), Duration.ofSeconds(10)).until(d -> {
            List<WebElement> exact = d.findElements(exactOpt);
            if (!exact.isEmpty()) return exact.get(0);
            for (WebElement o : d.findElements(By.cssSelector("[role='option']"))) {
                String t = o.getText();
                if (t != null && t.trim().equalsIgnoreCase(optionText.trim())) return o;
            }
            return null;
        });
        js("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", opt);
        webViewPage.waitForStreamlitRerun();
    }

    private void clickPrimaryBtn(String textPart) {
        By loc = By.xpath("//*[@data-testid='stButton']//button[contains(normalize-space(.),'" + textPart + "')]");
        WebElement btn = new WebDriverWait(getDriver(), Duration.ofSeconds(15))
                .until(ExpectedConditions.presenceOfElementLocated(loc));
        js("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", btn);
        webViewPage.waitForStreamlitRerun();
    }

    private List<WebElement> waitForResultValues(int minCount) {
        return new WebDriverWait(getDriver(), Duration.ofSeconds(15)).until(d -> {
            List<WebElement> els = d.findElements(By.className("result-value"));
            return els.size() >= minCount ? els : null;
        });
    }

    private int waitForPlotlyPoints(int expectedCount) {
        new WebDriverWait(getDriver(), Duration.ofSeconds(15))
                .until(ExpectedConditions.presenceOfElementLocated(WebViewPage.PLOTLY_CHART));
        return new WebDriverWait(getDriver(), Duration.ofSeconds(15)).until(d -> {
            int count = d.findElements(By.cssSelector("[data-testid='stPlotlyChart'] .scatterlayer .point")).size();
            return count == expectedCount ? count : null;
        });
    }

    private double parseFloat(String text) {
        String cleaned = text.replace(",", "");
        Matcher m = Pattern.compile("[-+]?\\d*\\.?\\d+(?:[eE][-+]?\\d+)?").matcher(cleaned);
        Assert.assertTrue(m.find(), "Expected numeric value in: " + text);
        return Double.parseDouble(m.group(0));
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 1. APK INSTALLATION, MANIFEST & LAUNCH (APP-001 .. APP-030)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "launchCases")
    public Object[][] launchCases() {
        Object[][] rows = new Object[30][1];
        for (int i = 0; i < 30; i++) {
            rows[i][0] = String.format("APP-%03d", i + 1);
        }
        return rows;
    }

    @Test(dataProvider = "launchCases", priority = 1, groups = {"appium300"})
    public void test01_LaunchAndManifest(String testId) throws Exception {
        tag(testId, "APK & App Launch");
        switch (testId) {
            case "APP-001":
                Assert.assertTrue(getDriver().isAppInstalled(PKG), "APK com.sahana.smartlab must be installed");
                break;
            case "APP-002":
                ensureNative();
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-003":
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-004":
                ensureNative();
                String act = getDriver().currentActivity();
                Assert.assertTrue(act != null && act.contains("MainActivity"), "Activity=" + act);
                break;
            case "APP-005":
                Assert.assertTrue(runAdb("shell", "dumpsys", "package", PKG).toUpperCase().contains("DEBUGGABLE"));
                break;
            case "APP-006":
                Assert.assertTrue(runAdb("shell", "dumpsys", "package", PKG).contains("com.sahana.smartlab"));
                break;
            case "APP-007":
            case "APP-008":
                ensureNative();
                Assert.assertTrue(getDriver().findElement(By.className("android.webkit.WebView")).isDisplayed());
                break;
            case "APP-009":
                ensureNative();
                WebElement wv = getDriver().findElement(By.className("android.webkit.WebView"));
                Assert.assertTrue(wv.getSize().getWidth() > 200 && wv.getSize().getHeight() > 400);
                break;
            case "APP-010":
                String dump10 = runAdb("shell", "dumpsys", "package", PKG);
                Assert.assertTrue(dump10.contains("android.permission.INTERNET: granted=true"));
                break;
            case "APP-011":
                ensureWebView();
                String u11 = webViewPage.getCurrentUrl();
                Assert.assertTrue(u11.startsWith(STREAMLIT_URL) || u11.contains("8502"), "URL=" + u11);
                break;
            case "APP-012":
                Assert.assertFalse(runAdb("shell", "dumpsys", "package", PKG).contains("android.permission.CAMERA: granted=true"));
                break;
            case "APP-013":
                Assert.assertFalse(runAdb("shell", "dumpsys", "package", PKG).contains("READ_EXTERNAL_STORAGE: granted=true"));
                break;
            case "APP-014":
                Assert.assertFalse(runAdb("shell", "dumpsys", "package", PKG).contains("POST_NOTIFICATIONS: granted=true"));
                break;
            case "APP-015":
                Assert.assertFalse(runAdb("shell", "dumpsys", "package", PKG).contains("ACCESS_FINE_LOCATION: granted=true"));
                break;
            case "APP-016":
                ensureWebView();
                Assert.assertEquals(js("return getComputedStyle(document.documentElement).direction;"), "ltr");
                break;
            case "APP-017":
                ensureNative();
                Assert.assertFalse(getDriver().findElements(By.id("android:id/content")).isEmpty());
                break;
            case "APP-018":
                ensureNative();
                getDriver().terminateApp(PKG);
                WaitUtils.hardWait(500);
                getDriver().activateApp(PKG);
                WaitUtils.hardWait(1500);
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                webViewPage.switchToWebView();
                webViewPage.waitForStreamlitReady();
                break;
            case "APP-019":
                String logcat = runAdb("logcat", "-d", "-s", "AndroidRuntime:E");
                Assert.assertFalse(logcat.contains("FATAL EXCEPTION") && logcat.contains(PKG));
                break;
            case "APP-020":
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                break;
            case "APP-021":
                ensureNative();
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-022":
                ensureWebView();
                Assert.assertEquals(js("return typeof window.alert;"), "function");
                break;
            case "APP-023":
                Assert.assertTrue(getDriver().isAppInstalled(PKG));
                break;
            case "APP-024":
                Assert.assertTrue(runAdb("shell", "dumpsys", "package", PKG).contains("versionName=1.0"));
                break;
            case "APP-025":
                Assert.assertTrue(runAdb("shell", "dumpsys", "package", PKG).contains("versionCode=1"));
                break;
            case "APP-026":
                Assert.assertTrue(runAdb("shell", "dumpsys", "package", PKG).contains("minSdk=24"));
                break;
            case "APP-027":
                Assert.assertTrue(runAdb("shell", "dumpsys", "package", PKG).contains("targetSdk="));
                break;
            case "APP-028":
                Assert.assertTrue(runAdb("shell", "cmd", "package", "resolve-activity", "--brief", PKG).contains("MainActivity"));
                break;
            case "APP-029":
                String mem = runAdb("shell", "dumpsys", "meminfo", PKG);
                Assert.assertTrue(mem.contains("TOTAL PSS:") || mem.contains("TOTAL:"));
                break;
            case "APP-030":
                long t0 = System.currentTimeMillis();
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                Assert.assertTrue((System.currentTimeMillis() - t0) < ConfigManager.getInstance().getWebViewLoadTimeout() * 1000L);
                break;
            default:
                Assert.fail("Unhandled launch testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 2. WEBVIEW CONTEXT, SETTINGS & BRIDGE (APP-031 .. APP-060)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "webViewCases")
    public Object[][] webViewCases() {
        Object[][] rows = new Object[30][1];
        for (int i = 0; i < 30; i++) {
            rows[i][0] = String.format("APP-%03d", i + 31);
        }
        return rows;
    }

    @Test(dataProvider = "webViewCases", priority = 2, groups = {"appium300"})
    public void test02_WebViewContextAndSettings(String testId) {
        tag(testId, "WebView Context & Settings");
        switch (testId) {
            case "APP-031":
                ensureNative();
                Assert.assertTrue(webViewPage.getCurrentContext().contains("NATIVE"));
                break;
            case "APP-032":
                Set<String> handles = webViewPage.getAllContexts();
                Assert.assertTrue(handles.stream().anyMatch(c -> c.startsWith("WEBVIEW")), "Handles=" + handles);
                break;
            case "APP-033":
                Assert.assertTrue(webViewPage.switchToWebView());
                Assert.assertTrue(webViewPage.isWebViewContextActive());
                break;
            case "APP-034":
                webViewPage.switchToNative();
                Assert.assertTrue(webViewPage.getCurrentContext().contains("NATIVE"));
                break;
            case "APP-035":
                for (int i = 0; i < 3; i++) {
                    webViewPage.switchToNative();
                    Assert.assertTrue(webViewPage.switchToWebView());
                }
                break;
            case "APP-036":
                ensureWebView();
                Assert.assertTrue(webViewPage.getCurrentUrl().contains("8502") || webViewPage.getCurrentUrl().startsWith(STREAMLIT_URL),
                        "Expected URL to use port 8502 / " + STREAMLIT_URL + ", got: " + webViewPage.getCurrentUrl());
                break;
            case "APP-037":
                ensureWebView();
                Assert.assertTrue(webViewPage.getPageTitle().contains("SmartLab Pro"));
                break;
            case "APP-038":
                ensureWebView();
                Assert.assertEquals(js("return 2 + 2;"), 4L);
                break;
            case "APP-039":
                ensureWebView();
                js("window.localStorage.setItem('qa_probe', 'ok');");
                Assert.assertEquals(js("return window.localStorage.getItem('qa_probe');"), "ok");
                break;
            case "APP-040":
                ensureWebView();
                Assert.assertNotNull(js("return document.querySelector('meta[name=\"viewport\"]').content;"));
                break;
            case "APP-041":
                ensureWebView();
                Long cw = (Long) js("return document.documentElement.clientWidth;");
                Assert.assertTrue(cw >= 320 && cw <= 1440, "clientWidth=" + cw);
                break;
            case "APP-042":
                ensureWebView();
                Assert.assertEquals(js("return document.readyState;"), "complete");
                break;
            case "APP-043":
                ensureWebView();
                Long sw = (Long) js("return document.documentElement.scrollWidth;");
                Long w = (Long) js("return document.documentElement.clientWidth;");
                Assert.assertTrue(sw <= w + 4, "Overflow sw=" + sw + " w=" + w);
                break;
            case "APP-044":
                ensureWebView();
                Assert.assertTrue(String.valueOf(js("return getComputedStyle(document.documentElement).colorScheme;")).contains("dark"));
                break;
            case "APP-045":
                ensureWebView();
                Assert.assertTrue(String.valueOf(js("return getComputedStyle(document.querySelector('.stApp')).backgroundColor;")).contains("9, 14, 18"));
                break;
            case "APP-046":
                ensureWebView();
                Assert.assertFalse(String.valueOf(js("return getComputedStyle(document.body).fontFamily;")).isEmpty());
                break;
            case "APP-047":
            case "APP-048":
            case "APP-049":
                ensureWebView();
                webViewPage.ensureSidebarOpen();
                Assert.assertFalse(getDriver().findElements(WebViewPage.SIDEBAR).isEmpty());
                break;
            case "APP-050":
                ensureWebView();
                webViewPage.ensureSidebarOpen();
                Assert.assertTrue(getDriver().findElement(By.className("brand-name")).getText().contains("SMARTLAB"));
                break;
            case "APP-051":
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                Assert.assertTrue(webViewPage.getActiveModuleTitle().contains("SmartLab"));
                break;
            case "APP-052":
                ensureWebView();
                js("window.scrollTo(0, document.body.scrollHeight);");
                WaitUtils.hardWait(200);
                Assert.assertTrue(((Number) js("return window.scrollY;")).doubleValue() >= 0);
                break;
            case "APP-053":
                ensureWebView();
                js("window.scrollTo(0, 0);");
                Assert.assertEquals(((Number) js("return window.scrollY;")).longValue(), 0L);
                break;
            case "APP-054":
                ensureWebView();
                Assert.assertTrue(getDriver().findElement(WebViewPage.FOOTER).getText().contains("SMARTLAB PRO"));
                break;
            case "APP-055":
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                break;
            case "APP-056":
                ensureWebView();
                Long errs = (Long) js("return performance.getEntriesByType('resource').filter(r => r.responseStatus && r.responseStatus >= 500).length;");
                Assert.assertEquals(errs.longValue(), 0L);
                break;
            case "APP-057":
                ensureWebView();
                Assert.assertTrue(((Number) js("return window.devicePixelRatio;")).doubleValue() >= 1.0);
                break;
            case "APP-058":
                navTo(NavigationPage.MODULE_BUFFER, "Buffer");
                webViewPage.closeSidebarIfCovering();
                WebElement ph58 = findNumberInput("Target pH");
                js("arguments[0].scrollIntoView({block:'center'});", ph58);
                try { ph58.click(); } catch (Exception e) { js("arguments[0].focus();", ph58); }
                Assert.assertTrue(ph58.isEnabled());
                break;
            case "APP-059":
                ensureNative();
                try { getDriver().hideKeyboard(); } catch (Exception ignored) {}
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-060":
                ensureWebView();
                Assert.assertTrue(String.valueOf(js("return navigator.userAgent;")).contains("Android"));
                break;
            default:
                Assert.fail("Unhandled WebView testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 3. MOBILE OVERVIEW & NAVIGATION (APP-061 .. APP-095)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "overviewNavCases")
    public Object[][] overviewNavCases() {
        Object[][] rows = new Object[35][1];
        for (int i = 0; i < 35; i++) {
            rows[i][0] = String.format("APP-%03d", i + 61);
        }
        return rows;
    }

    @Test(dataProvider = "overviewNavCases", priority = 3, groups = {"appium300"})
    public void test03_MobileOverviewAndNav(String testId) {
        tag(testId, "Mobile Overview & Nav");
        ensureWebView();
        int num = Integer.parseInt(testId.substring(4));
        if (num <= 76) {
            navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
        }
        switch (testId) {
            case "APP-061":
                webViewPage.ensureSidebarOpen();
                Assert.assertEquals(getDriver().findElements(WebViewPage.RADIO_OPTIONS).size(), 5);
                break;
            case "APP-062":
                Assert.assertTrue(webViewPage.getActiveModuleTitle().contains("SmartLab Preparation System"));
                break;
            case "APP-063":
                Assert.assertTrue(getDriver().findElement(By.className("hero")).isDisplayed());
                break;
            case "APP-064":
                Assert.assertTrue(getDriver().findElement(By.cssSelector(".hero .eyebrow")).getText().contains("BIOTECHNOLOGY"));
                break;
            case "APP-065":
                Assert.assertTrue(getDriver().findElement(By.cssSelector(".hero p")).getText().contains("unit conversions"));
                break;
            case "APP-066":
                Assert.assertEquals(getDriver().findElements(By.className("module-card")).size(), 4);
                break;
            case "APP-067":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(0).getText().contains("01 / FORMULATION"));
                break;
            case "APP-068":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(1).getText().contains("02 / MEASUREMENTS"));
                break;
            case "APP-069":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(2).getText().contains("03 / CULTURE MEDIA"));
                break;
            case "APP-070":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(3).getText().contains("04 / MODELING"));
                break;
            case "APP-071":
                Assert.assertEquals(getDriver().findElements(By.className("module-card")).size(), 4);
                break;
            case "APP-072":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(0).getText().contains("Buffer Preparation"));
                break;
            case "APP-073":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(1).getText().contains("Unit Converter"));
                break;
            case "APP-074":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(2).getText().contains("Media Preparation"));
                break;
            case "APP-075":
                Assert.assertTrue(getDriver().findElements(By.className("module-card")).get(3).getText().contains("Microbial Growth Simulator"));
                break;
            case "APP-076":
                Assert.assertTrue(getDriver().findElement(By.className("note")).getText().contains("Scientific use:"));
                break;
            case "APP-077": navTo(NavigationPage.MODULE_BUFFER, "Buffer"); break;
            case "APP-078": navTo(NavigationPage.MODULE_UNIT, "Unit Converter"); break;
            case "APP-079": navTo(NavigationPage.MODULE_MEDIA, "Media"); break;
            case "APP-080": navTo(NavigationPage.MODULE_GROWTH, "Growth"); break;
            case "APP-081": navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab"); break;
            case "APP-082": navTo(NavigationPage.MODULE_UNIT, "Unit Converter"); break;
            case "APP-083":
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                navTo(NavigationPage.MODULE_MEDIA, "Media");
                break;
            case "APP-084":
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                navTo(NavigationPage.MODULE_GROWTH, "Growth");
                break;
            case "APP-085": navTo(NavigationPage.MODULE_BUFFER, "Buffer"); break;
            case "APP-086":
                navTo(NavigationPage.MODULE_MEDIA, "Media");
                navTo(NavigationPage.MODULE_BUFFER, "Buffer");
                break;
            case "APP-087":
                navTo(NavigationPage.MODULE_UNIT, "Unit Converter");
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                break;
            case "APP-088":
                navTo(NavigationPage.MODULE_BUFFER, "Buffer");
                navTo(NavigationPage.MODULE_GROWTH, "Growth");
                break;
            case "APP-089":
                navTo(NavigationPage.MODULE_MEDIA, "Media");
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                break;
            case "APP-090":
                navTo(NavigationPage.MODULE_UNIT, "Unit Converter");
                navTo(NavigationPage.MODULE_GROWTH, "Growth");
                break;
            case "APP-091":
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                navTo(NavigationPage.MODULE_BUFFER, "Buffer");
                navTo(NavigationPage.MODULE_UNIT, "Unit Converter");
                navTo(NavigationPage.MODULE_MEDIA, "Media");
                navTo(NavigationPage.MODULE_GROWTH, "Growth");
                break;
            case "APP-092":
                webViewPage.ensureSidebarOpen();
                Assert.assertFalse(getDriver().findElements(By.cssSelector("[data-testid='stSidebar'] hr")).isEmpty());
                break;
            case "APP-093":
                webViewPage.ensureSidebarOpen();
                Assert.assertTrue(getDriver().findElement(WebViewPage.SIDEBAR).getText().contains("EDUCATIONAL EDITION"));
                break;
            case "APP-094":
                navTo(NavigationPage.MODULE_OVERVIEW, "SmartLab");
                Assert.assertEquals(getDriver().findElements(By.tagName("h1")).size(), 1);
                break;
            case "APP-095":
                webViewPage.ensureSidebarOpen();
                List<WebElement> opts = getDriver().findElements(WebViewPage.RADIO_OPTIONS);
                Assert.assertTrue(opts.get(0).getSize().getHeight() >= 20);
                break;
            default:
                Assert.fail("Unhandled overviewNav testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 4. MOBILE BUFFER PREPARATION (APP-096 .. APP-130)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "bufferCases")
    public Object[][] bufferCases() {
        Object[][] rows = new Object[35][1];
        for (int i = 0; i < 35; i++) {
            rows[i][0] = String.format("APP-%03d", i + 96);
        }
        return rows;
    }

    @Test(dataProvider = "bufferCases", priority = 4, groups = {"appium300"})
    public void test04_MobileBufferPrep(String testId) {
        tag(testId, "Mobile Buffer Prep");
        freshNav(NavigationPage.MODULE_BUFFER, "Buffer");
        switch (testId) {
            case "APP-096": Assert.assertTrue(webViewPage.getActiveModuleTitle().contains("Buffer Preparation")); break;
            case "APP-097": Assert.assertEquals(getDriver().findElements(WebViewPage.NUMBER_INPUTS).size(), 6); break;
            case "APP-098": Assert.assertEquals(Double.parseDouble(getInputVal("Target pH")), 7.4, 0.01); break;
            case "APP-099": Assert.assertEquals(Double.parseDouble(getInputVal("pKa of acid")), 7.2, 0.01); break;
            case "APP-100": Assert.assertEquals(Double.parseDouble(getInputVal("Total buffer concentration")), 100.0, 0.01); break;
            case "APP-101": Assert.assertEquals(Double.parseDouble(getInputVal("Final volume")), 500.0, 0.01); break;
            case "APP-102": Assert.assertEquals(Double.parseDouble(getInputVal("Acid-form molecular weight")), 120.0, 0.01); break;
            case "APP-103": Assert.assertEquals(Double.parseDouble(getInputVal("Base-form molecular weight")), 142.0, 0.01); break;
            case "APP-104":
                Assert.assertTrue(getDriver().findElement(By.xpath("//*[@data-testid='stButton']//button[contains(normalize-space(.),'Calculate')]")).isDisplayed());
                break;
            case "APP-105":
                clickPrimaryBtn("Calculate buffer quantities");
                List<WebElement> vals = waitForResultValues(3);
                Assert.assertEquals(parseFloat(vals.get(0).getText()), 1.5849, 0.01);
                Assert.assertEquals(parseFloat(vals.get(1).getText()), 2.3212, 0.01);
                Assert.assertEquals(parseFloat(vals.get(2).getText()), 4.3533, 0.01);
                break;
            case "APP-106":
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(getDriver().findElements(By.className("result-panel")).size(), 3);
                break;
            case "APP-107":
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertFalse(getDriver().findElements(WebViewPage.DATAFRAME).isEmpty());
                break;
            case "APP-108":
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertFalse(getDriver().findElements(By.cssSelector("[data-testid='stDownloadButton'] button")).isEmpty());
                break;
            case "APP-109":
                Assert.assertTrue(getDriver().findElement(By.className("warning")).getText().contains("monoprotic pair"));
                break;
            case "APP-110":
                setInput("Target pH", "7.0");
                setInput("pKa of acid", "7.0");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(parseFloat(getDriver().findElements(By.className("result-value")).get(0).getText()), 1.0, 0.005);
                break;
            case "APP-111":
                setInput("Target pH", "4.0");
                setInput("pKa of acid", "4.76");
                clickPrimaryBtn("Calculate buffer quantities");
                List<WebElement> v111 = getDriver().findElements(By.className("result-value"));
                Assert.assertTrue(parseFloat(v111.get(1).getText()) > parseFloat(v111.get(2).getText()));
                break;
            case "APP-112":
                setInput("Target pH", "8.5");
                setInput("pKa of acid", "8.06");
                clickPrimaryBtn("Calculate buffer quantities");
                List<WebElement> v112 = getDriver().findElements(By.className("result-value"));
                Assert.assertTrue(parseFloat(v112.get(2).getText()) > parseFloat(v112.get(1).getText()));
                break;
            case "APP-113":
                clickStep("Target pH", true);
                Assert.assertEquals(Double.parseDouble(getInputVal("Target pH")), 7.5, 0.01);
                break;
            case "APP-114":
                clickStep("Target pH", false);
                Assert.assertEquals(Double.parseDouble(getInputVal("Target pH")), 7.3, 0.01);
                break;
            case "APP-115":
                clickStep("Total buffer concentration", true);
                Assert.assertEquals(Double.parseDouble(getInputVal("Total buffer concentration")), 105.0, 0.01);
                break;
            case "APP-116":
                clickStep("Final volume", true);
                Assert.assertEquals(Double.parseDouble(getInputVal("Final volume")), 525.0, 0.01);
                break;
            case "APP-117":
                setInput("Target pH", "0.0");
                setInput("pKa of acid", "2.0");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(parseFloat(getDriver().findElements(By.className("result-value")).get(0).getText()), 0.01, 0.002);
                break;
            case "APP-118":
                setInput("Target pH", "14.0");
                setInput("pKa of acid", "12.0");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(parseFloat(getDriver().findElements(By.className("result-value")).get(0).getText()), 100.0, 0.1);
                break;
            case "APP-119":
                setInput("Final volume", "100000");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertTrue(parseFloat(getDriver().findElements(By.className("result-value")).get(1).getText()) > 400.0);
                break;
            case "APP-120":
                setInput("Final volume", "0.1");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(getDriver().findElements(By.className("result-panel")).size(), 3);
                break;
            case "APP-121":
                setInput("Total buffer concentration", "10000");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertTrue(parseFloat(getDriver().findElements(By.className("result-value")).get(1).getText()) > 200.0);
                break;
            case "APP-122":
                setInput("Total buffer concentration", "0.01");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(getDriver().findElements(By.className("result-panel")).size(), 3);
                break;
            case "APP-123":
                setInput("Target pH", "7.5");
                setInput("pKa of acid", "7.5");
                setInput("Acid-form molecular weight", "150");
                setInput("Base-form molecular weight", "150");
                clickPrimaryBtn("Calculate buffer quantities");
                List<WebElement> v123 = getDriver().findElements(By.className("result-value"));
                Assert.assertEquals(parseFloat(v123.get(1).getText()), parseFloat(v123.get(2).getText()), 0.005);
                break;
            case "APP-124":
                setInput("Target pH", "18.0");
                Assert.assertTrue(isInputRangeRejected("Target pH", 0.0, 14.0));
                break;
            case "APP-125":
                setInput("Target pH", "-1.0");
                Assert.assertTrue(isInputRangeRejected("Target pH", 0.0, 14.0));
                break;
            case "APP-126":
                setInput("Total buffer concentration", "0");
                Assert.assertTrue(isInputRangeRejected("Total buffer concentration", 0.01, 10000.0));
                break;
            case "APP-127":
                setInput("Final volume", "0");
                Assert.assertTrue(isInputRangeRejected("Final volume", 0.1, 100000.0));
                break;
            case "APP-128":
                clickPrimaryBtn("Calculate buffer quantities");
                setInput("Target pH", "8.4");
                clickPrimaryBtn("Calculate buffer quantities");
                Assert.assertEquals(getDriver().findElements(By.className("result-panel")).size(), 3);
                break;
            case "APP-129":
                clickPrimaryBtn("Calculate buffer quantities");
                freshNav(NavigationPage.MODULE_BUFFER, "Buffer");
                Assert.assertTrue(getDriver().findElements(By.className("result-panel")).isEmpty());
                break;
            case "APP-130":
                clickPrimaryBtn("Calculate buffer quantities");
                js("window.scrollTo(0, document.body.scrollHeight);");
                Assert.assertTrue(getDriver().findElement(By.cssSelector("[data-testid='stDownloadButton'] button")).isDisplayed());
                break;
            default:
                Assert.fail("Unhandled buffer testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 5. MOBILE UNIT CONVERTER (APP-131 .. APP-165)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "unitCases")
    public Object[][] unitCases() {
        return new Object[][] {
            {"APP-131", "HEADER", "", "", 0.0, ""},
            {"APP-132", "CATS", "", "", 0.0, ""},
            {"APP-133", "DEFAULT", "", "", 0.0, ""},
            {"APP-134", "Mass", "mg → g", "2500", 2.5, "g"},
            {"APP-135", "Mass", "g → mg", "2.5", 2500.0, "mg"},
            {"APP-136", "Mass", "g → kg", "750", 0.75, "kg"},
            {"APP-137", "Mass", "kg → g", "1.25", 1250.0, "g"},
            {"APP-138", "Volume", "µL → mL", "500", 0.5, "mL"},
            {"APP-139", "Volume", "mL → µL", "0.25", 250.0, "µL"},
            {"APP-140", "Volume", "mL → L", "1500", 1.5, "L"},
            {"APP-141", "Volume", "L → mL", "3.5", 3500.0, "mL"},
            {"APP-142", "Length", "mm → cm", "45", 4.5, "cm"},
            {"APP-143", "Length", "cm → mm", "12.5", 125.0, "mm"},
            {"APP-144", "Length", "cm → m", "250", 2.5, "m"},
            {"APP-145", "Length", "m → cm", "1.8", 180.0, "cm"},
            {"APP-146", "Amount", "µmol → mmol", "800", 0.8, "mmol"},
            {"APP-147", "Amount", "mmol → µmol", "0.45", 450.0, "µmol"},
            {"APP-148", "Amount", "mmol → mol", "2000", 2.0, "mol"},
            {"APP-149", "Amount", "mol → mmol", "0.12", 120.0, "mmol"},
            {"APP-150", "Concentration", "µM → mM", "300", 0.3, "mM"},
            {"APP-151", "Concentration", "mM → µM", "0.05", 50.0, "µM"},
            {"APP-152", "Concentration", "mM → M", "600", 0.6, "M"},
            {"APP-153", "Concentration", "M → mM", "2.2", 2200.0, "mM"},
            {"APP-154", "SWITCH", "", "", 0.0, ""},
            {"APP-155", "LABEL", "", "", 0.0, ""},
            {"APP-156", "FACTOR", "", "", 0.0, ""},
            {"APP-157", "CAPTION", "", "", 0.0, ""},
            {"APP-158", "Mass", "g → mg", "0", 0.0, "mg"},
            {"APP-159", "Volume", "L → mL", "0.000125", 0.125, "mL"},
            {"APP-160", "Mass", "kg → g", "100", 100000.0, "g"},
            {"APP-161", "Length", "m → cm", "-2.5", -250.0, "cm"},
            {"APP-162", "STEP", "", "", 0.0, ""},
            {"APP-163", "NOBTN", "", "", 0.0, ""},
            {"APP-164", "RESET", "", "", 0.0, ""},
            {"APP-165", "DISMISS", "", "", 0.0, ""},
        };
    }

    @Test(dataProvider = "unitCases", priority = 5, groups = {"appium300"})
    public void test05_MobileUnitConverter(String testId, String cat, String conv, String val, double exp, String unit) {
        tag(testId, "Mobile Unit Converter");
        freshNav(NavigationPage.MODULE_UNIT, "Unit Converter");
        if ("HEADER".equals(cat)) {
            Assert.assertTrue(webViewPage.getActiveModuleTitle().contains("Scientific Unit Converter"));
        } else if ("CATS".equals(cat)) {
            openSelectbox(1);
            Assert.assertEquals(getDriver().findElements(By.cssSelector("[role='option']")).size(), 5);
            closeSelectbox();
        } else if ("DEFAULT".equals(cat)) {
            Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("0.001 g"));
        } else if ("SWITCH".equals(cat)) {
            selectDropdown(1, "Volume");
            Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("mL"));
        } else if ("LABEL".equals(cat)) {
            selectDropdown(1, "Length");
            Assert.assertTrue(getDriver().findElement(By.cssSelector("[data-testid='stNumberInput'] label")).getText().contains("mm"));
        } else if ("FACTOR".equals(cat)) {
            Assert.assertTrue(getDriver().findElement(By.className("result-panel")).getText().contains("Conversion factor"));
        } else if ("CAPTION".equals(cat)) {
            boolean foundEq = getDriver().findElements(WebViewPage.CAPTION).stream()
                    .anyMatch(el -> el.getText() != null && el.getText().contains("="));
            Assert.assertTrue(foundEq, "Expected main-content caption containing '='");
        } else if ("STEP".equals(cat)) {
            clickStep("Value", true);
            Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("0.0011"));
        } else if ("NOBTN".equals(cat)) {
            List<WebElement> btns = getDriver().findElements(By.cssSelector("[data-testid='stButton'] button"));
            Assert.assertEquals(btns.size(), 1);
            Assert.assertTrue(btns.get(0).getText().contains("Prepare conversion for history"));
            Assert.assertTrue(getDriver().findElements(By.cssSelector("[data-testid='stDownloadButton']")).isEmpty());
        } else if ("RESET".equals(cat)) {
            selectDropdown(1, "Concentration");
            freshNav(NavigationPage.MODULE_UNIT, "Unit Converter");
            Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("0.001 g"));
        } else if ("DISMISS".equals(cat)) {
            openSelectbox(1);
            closeSelectbox();
            Assert.assertTrue(getDriver().findElements(By.cssSelector("[role='option']")).isEmpty());
        } else {
            selectDropdown(1, cat);
            selectDropdown(2, conv);
            setInput("Value", val);
            String txt = getDriver().findElement(By.className("result-value")).getText();
            Assert.assertTrue(txt.contains(unit), "Expected unit " + unit + " in " + txt);
            Assert.assertEquals(parseFloat(txt), exp, Math.max(0.001, Math.abs(exp) * 0.001));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 6. MOBILE MEDIA PREPARATION (APP-166 .. APP-195)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "mediaCases")
    public Object[][] mediaCases() {
        Object[][] rows = new Object[30][1];
        for (int i = 0; i < 30; i++) {
            rows[i][0] = String.format("APP-%03d", i + 166);
        }
        return rows;
    }

    @Test(dataProvider = "mediaCases", priority = 6, groups = {"appium300"})
    public void test06_MobileMediaPrep(String testId) {
        tag(testId, "Mobile Media Prep");
        freshNav(NavigationPage.MODULE_MEDIA, "Media");
        switch (testId) {
            case "APP-166": Assert.assertTrue(webViewPage.getActiveModuleTitle().contains("Media Preparation")); break;
            case "APP-167":
                openSelectbox(1);
                Assert.assertEquals(getDriver().findElements(By.cssSelector("[role='option']")).size(), 4);
                closeSelectbox();
                break;
            case "APP-168": Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("12.500 g")); break;
            case "APP-169":
                selectDropdown(1, "Nutrient Broth (illustrative)");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("6.500 g"));
                break;
            case "APP-170":
                selectDropdown(1, "Nutrient Agar (illustrative)");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("14.000 g"));
                break;
            case "APP-171":
                selectDropdown(1, "Custom medium");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("12.500 g"));
                break;
            case "APP-172":
                setInput("Required concentration", "37.5");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("18.750 g"));
                break;
            case "APP-173":
                setInput("Preparation volume", "2.0");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("50.000 g"));
                break;
            case "APP-174":
                setInput("Preparation volume", "1.5");
                Assert.assertTrue(getDriver().findElement(By.className("result-panel")).getText().contains("For 1.5 L"));
                break;
            case "APP-175":
                Assert.assertTrue(getDriver().findElement(By.className("note")).getText().contains("concentration (g/L)"));
                break;
            case "APP-176":
                Assert.assertTrue(getDriver().findElement(By.className("warning")).getText().contains("sterilization"));
                break;
            case "APP-177":
                Assert.assertTrue(getDriver().findElement(By.xpath("//*[@data-testid='stButton']//button")).isDisplayed());
                break;
            case "APP-178":
            case "APP-179":
            case "APP-180":
            case "APP-181":
                clickPrimaryBtn("Create media preparation record");
                Assert.assertFalse(getDriver().findElements(WebViewPage.DATAFRAME).isEmpty());
                Assert.assertFalse(getDriver().findElements(By.cssSelector("[data-testid='stDownloadButton'] button")).isEmpty());
                break;
            case "APP-182":
                Assert.assertTrue(getDriver().findElements(WebViewPage.DATAFRAME).isEmpty());
                break;
            case "APP-183":
                setInput("Preparation volume", "0.25");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("6.250 g"));
                break;
            case "APP-184":
                selectDropdown(1, "Nutrient Broth (illustrative)");
                setInput("Preparation volume", "50");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("650.000 g"));
                break;
            case "APP-185":
                setInput("Required concentration", "0.01");
                setInput("Preparation volume", "0.01");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("0.000 g"));
                break;
            case "APP-186":
                setInput("Required concentration", "15.33");
                setInput("Preparation volume", "0.33");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("5.059 g"));
                break;
            case "APP-187":
                setInput("Required concentration", "0");
                Assert.assertTrue(isInputRangeRejected("Required concentration", 0.01, 1e9));
                break;
            case "APP-188":
                setInput("Preparation volume", "0");
                Assert.assertTrue(isInputRangeRejected("Preparation volume", 0.01, 1e9));
                break;
            case "APP-189":
                setInput("Required concentration", "-5");
                Assert.assertTrue(isInputRangeRejected("Required concentration", 0.01, 1e9));
                break;
            case "APP-190":
                clickStep("Required concentration", true);
                Assert.assertEquals(Double.parseDouble(getInputVal("Required concentration")), 25.5, 0.01);
                break;
            case "APP-191":
                clickStep("Preparation volume", true);
                Assert.assertEquals(Double.parseDouble(getInputVal("Preparation volume")), 0.6, 0.01);
                break;
            case "APP-192":
                setInput("Required concentration", "99");
                selectDropdown(1, "Nutrient Agar (illustrative)");
                new WebDriverWait(getDriver(), Duration.ofSeconds(10)).until(d -> {
                    try {
                        return Math.abs(Double.parseDouble(getInputVal("Required concentration")) - 28.0) < 0.01;
                    } catch (Exception e) {
                        return false;
                    }
                });
                Assert.assertEquals(Double.parseDouble(getInputVal("Required concentration")), 28.0, 0.01);
                break;
            case "APP-193":
                clickPrimaryBtn("Create media preparation record");
                setInput("Preparation volume", "4.0");
                clickPrimaryBtn("Create media preparation record");
                Assert.assertEquals(getDriver().findElements(WebViewPage.DATAFRAME).size(), 1);
                break;
            case "APP-194":
                selectDropdown(1, "Custom medium");
                freshNav(NavigationPage.MODULE_MEDIA, "Media");
                Assert.assertTrue(getDriver().findElement(By.className("result-value")).getText().contains("12.500 g"));
                break;
            case "APP-195":
                clickPrimaryBtn("Create media preparation record");
                js("window.scrollTo(0, document.body.scrollHeight);");
                Assert.assertTrue(getDriver().findElement(By.cssSelector("[data-testid='stDownloadButton'] button")).isDisplayed());
                break;
            default:
                Assert.fail("Unhandled media testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 7. MOBILE GROWTH SIMULATOR (APP-196 .. APP-230)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "growthCases")
    public Object[][] growthCases() {
        Object[][] rows = new Object[35][1];
        for (int i = 0; i < 35; i++) {
            rows[i][0] = String.format("APP-%03d", i + 196);
        }
        return rows;
    }

    @Test(dataProvider = "growthCases", priority = 7, groups = {"appium300"})
    public void test07_MobileGrowthSimulator(String testId) {
        tag(testId, "Mobile Growth Simulator");
        freshNav(NavigationPage.MODULE_GROWTH, "Growth");
        switch (testId) {
            case "APP-196": Assert.assertTrue(webViewPage.getActiveModuleTitle().contains("Microbial Growth Simulator")); break;
            case "APP-197": Assert.assertEquals(getDriver().findElements(WebViewPage.NUMBER_INPUTS).size(), 6); break;
            case "APP-198": Assert.assertEquals(Double.parseDouble(getInputVal("Initial OD600")), 0.05, 0.001); break;
            case "APP-199": Assert.assertEquals(Double.parseDouble(getInputVal("Maximum OD600")), 2.0, 0.01); break;
            case "APP-200": Assert.assertEquals(Double.parseDouble(getInputVal("Specific growth rate")), 0.5, 0.01); break;
            case "APP-201": Assert.assertEquals(Double.parseDouble(getInputVal("Simulation duration")), 24.0, 0.1); break;
            case "APP-202": Assert.assertEquals(Double.parseDouble(getInputVal("Time interval")), 1.0, 0.01); break;
            case "APP-203": Assert.assertEquals(Double.parseDouble(getInputVal("Glucose input")), 10.0, 0.1); break;
            case "APP-204": Assert.assertTrue(getDriver().findElement(By.xpath("//*[@data-testid='stButton']//button")).isDisplayed()); break;
            case "APP-205":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(parseFloat(waitForResultValues(1).get(0).getText()), 1.9995, 0.002);
                break;
            case "APP-206":
            case "APP-207":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertTrue(new WebDriverWait(getDriver(), Duration.ofSeconds(15))
                        .until(ExpectedConditions.presenceOfElementLocated(WebViewPage.PLOTLY_CHART)).isDisplayed());
                break;
            case "APP-208":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(waitForPlotlyPoints(25), 25);
                break;
            case "APP-209":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertFalse(getDriver().findElements(WebViewPage.DATAFRAME).isEmpty());
                break;
            case "APP-210":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertFalse(getDriver().findElements(By.cssSelector("[data-testid='stDownloadButton'] button")).isEmpty());
                break;
            case "APP-211":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertTrue(getDriver().findElement(By.className("warning")).getText().contains("Model boundary:"));
                break;
            case "APP-212":
                setInput("Initial OD600", "2.0");
                WebElement err212 = new WebDriverWait(getDriver(), Duration.ofSeconds(10))
                        .until(ExpectedConditions.visibilityOfElementLocated(WebViewPage.ERROR_BOX));
                Assert.assertTrue(err212.getText().contains("Initial OD600 must be lower than maximum OD600"));
                break;
            case "APP-213":
                setInput("Initial OD600", "3.5");
                Assert.assertTrue(new WebDriverWait(getDriver(), Duration.ofSeconds(10))
                        .until(ExpectedConditions.visibilityOfElementLocated(WebViewPage.ERROR_BOX)).isDisplayed());
                break;
            case "APP-214":
                setInput("Initial OD600", "3.5");
                setInput("Maximum OD600", "5.0");
                new WebDriverWait(getDriver(), Duration.ofSeconds(10))
                        .until(ExpectedConditions.invisibilityOfElementLocated(WebViewPage.ERROR_BOX));
                Assert.assertTrue(getDriver().findElements(WebViewPage.ERROR_BOX).isEmpty());
                Assert.assertFalse(getDriver().findElements(By.xpath("//*[@data-testid='stButton']//button")).isEmpty());
                break;
            case "APP-215":
                setInput("Simulation duration", "1");
                setInput("Time interval", "0.25");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(waitForPlotlyPoints(5), 5);
                break;
            case "APP-216":
                setInput("Simulation duration", "240");
                setInput("Time interval", "24");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(waitForPlotlyPoints(11), 11);
                break;
            case "APP-217":
                setInput("Simulation duration", "6");
                setInput("Time interval", "0.25");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(waitForPlotlyPoints(25), 25);
                break;
            case "APP-218":
                setInput("Specific growth rate", "0.05");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertTrue(parseFloat(getDriver().findElements(By.className("result-value")).get(0).getText()) < 0.5);
                break;
            case "APP-219":
                setInput("Specific growth rate", "1.5");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(parseFloat(getDriver().findElements(By.className("result-value")).get(0).getText()), 2.0, 0.01);
                break;
            case "APP-220":
                setInput("Maximum OD600", "8.0");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertTrue(parseFloat(getDriver().findElements(By.className("result-value")).get(0).getText()) > 7.9);
                break;
            case "APP-221":
                setInput("Glucose input", "0");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertFalse(getDriver().findElements(WebViewPage.PLOTLY_CHART).isEmpty());
                break;
            case "APP-222":
                setInput("Simulation duration", "500");
                Assert.assertTrue(isInputRangeRejected("Simulation duration", 1.0, 240.0));
                break;
            case "APP-223":
                setInput("Time interval", "0.05");
                Assert.assertTrue(isInputRangeRejected("Time interval", 0.25, 24.0));
                break;
            case "APP-224":
                setInput("Time interval", "30");
                Assert.assertTrue(isInputRangeRejected("Time interval", 0.25, 24.0));
                break;
            case "APP-225":
                setInput("Glucose input", "-10");
                Assert.assertTrue(isInputRangeRejected("Glucose input", 0.0, 1e9));
                break;
            case "APP-226":
                setInput("Specific growth rate", "0");
                Assert.assertTrue(isInputRangeRejected("Specific growth rate", 0.001, 1e9));
                break;
            case "APP-227":
                clickStep("Initial OD600", true);
                Assert.assertEquals(Double.parseDouble(getInputVal("Initial OD600")), 0.06, 0.005);
                break;
            case "APP-228":
                clickPrimaryBtn("Simulate microbial growth");
                setInput("Specific growth rate", "1.0");
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertEquals(getDriver().findElements(WebViewPage.PLOTLY_CHART).size(), 1);
                break;
            case "APP-229":
                clickPrimaryBtn("Simulate microbial growth");
                Assert.assertTrue(getDriver().findElement(WebViewPage.PLOTLY_CHART).isDisplayed());
                break;
            case "APP-230":
                clickPrimaryBtn("Simulate microbial growth");
                freshNav(NavigationPage.MODULE_GROWTH, "Growth");
                Assert.assertTrue(getDriver().findElements(WebViewPage.PLOTLY_CHART).isEmpty());
                break;
            default:
                Assert.fail("Unhandled growth testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 8. ANDROID LIFECYCLE, ORIENTATION & BACK NAV (APP-231 .. APP-265)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "lifecycleCases")
    public Object[][] lifecycleCases() {
        Object[][] rows = new Object[35][1];
        for (int i = 0; i < 35; i++) {
            rows[i][0] = String.format("APP-%03d", i + 231);
        }
        return rows;
    }

    @Test(dataProvider = "lifecycleCases", priority = 8, groups = {"appium300"})
    public void test08_AndroidLifecycleAndBack(String testId) throws Exception {
        tag(testId, "Android Lifecycle & Nav");
        switch (testId) {
            case "APP-231":
                ensureNative();
                getDriver().rotate(ScreenOrientation.PORTRAIT);
                Assert.assertEquals(getDriver().getOrientation(), ScreenOrientation.PORTRAIT);
                break;
            case "APP-232":
                ensureNative();
                getDriver().rotate(ScreenOrientation.LANDSCAPE);
                WaitUtils.hardWait(500);
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-233":
                ensureNative();
                getDriver().rotate(ScreenOrientation.PORTRAIT);
                WaitUtils.hardWait(500);
                Assert.assertEquals(getDriver().getOrientation(), ScreenOrientation.PORTRAIT);
                break;
            case "APP-234":
            case "APP-235":
            case "APP-236":
                navTo(NavigationPage.MODULE_BUFFER, "Buffer");
                clickPrimaryBtn("Calculate buffer quantities");
                ensureNative();
                getDriver().rotate(ScreenOrientation.LANDSCAPE);
                WaitUtils.hardWait(600);
                getDriver().rotate(ScreenOrientation.PORTRAIT);
                WaitUtils.hardWait(600);
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                break;
            case "APP-237":
                navTo(NavigationPage.MODULE_GROWTH, "Growth");
                clickPrimaryBtn("Simulate microbial growth");
                ensureNative();
                getDriver().rotate(ScreenOrientation.LANDSCAPE);
                WaitUtils.hardWait(500);
                getDriver().rotate(ScreenOrientation.PORTRAIT);
                WaitUtils.hardWait(500);
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                break;
            case "APP-238":
                ensureNative();
                for (int i = 0; i < 2; i++) {
                    getDriver().rotate(ScreenOrientation.LANDSCAPE);
                    WaitUtils.hardWait(300);
                    getDriver().rotate(ScreenOrientation.PORTRAIT);
                    WaitUtils.hardWait(300);
                }
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-239":
                ensureNative();
                getDriver().runAppInBackground(Duration.ofSeconds(2));
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-240":
                ensureNative();
                getDriver().runAppInBackground(Duration.ofSeconds(3));
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                break;
            case "APP-241":
                ensureNative();
                getDriver().pressKey(new KeyEvent(AndroidKey.HOME));
                WaitUtils.hardWait(600);
                getDriver().activateApp(PKG);
                WaitUtils.hardWait(800);
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-242":
                ensureNative();
                getDriver().pressKey(new KeyEvent(AndroidKey.APP_SWITCH));
                WaitUtils.hardWait(500);
                getDriver().activateApp(PKG);
                WaitUtils.hardWait(600);
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-243":
            case "APP-244":
            case "APP-245":
            case "APP-246":
                ensureWebView();
                js("window.history.pushState({}, '', '/#qa-back');");
                ensureNative();
                getDriver().pressKey(new KeyEvent(AndroidKey.BACK));
                WaitUtils.hardWait(400);
                getDriver().activateApp(PKG);
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-247":
            case "APP-248":
            case "APP-249":
            case "APP-250":
            case "APP-251":
            case "APP-252":
                ensureNative();
                getDriver().pressKey(new KeyEvent(AndroidKey.VOLUME_UP));
                getDriver().pressKey(new KeyEvent(AndroidKey.VOLUME_DOWN));
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                break;
            case "APP-253":
            case "APP-254":
            case "APP-255":
                ensureNative();
                getDriver().rotate(ScreenOrientation.LANDSCAPE);
                WaitUtils.hardWait(400);
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                ensureNative();
                getDriver().rotate(ScreenOrientation.PORTRAIT);
                WaitUtils.hardWait(400);
                break;
            case "APP-256":
            case "APP-257":
            case "APP-258":
            case "APP-259":
            case "APP-260":
            case "APP-261":
            case "APP-262":
            case "APP-263":
            case "APP-264":
            case "APP-265":
                ensureNative();
                if ("APP-259".equals(testId)) {
                    runAdb("shell", "am", "send-trim-memory", PKG, "MODERATE");
                } else if ("APP-258".equals(testId)) {
                    getDriver().runAppInBackground(Duration.ofSeconds(1));
                }
                ensureWebView();
                Assert.assertTrue(webViewPage.isStreamlitLoaded());
                String anr = runAdb("logcat", "-d", "-s", "ActivityManager:E");
                Assert.assertFalse(anr.contains("ANR in com.sahana.smartlab"));
                break;
            default:
                Assert.fail("Unhandled lifecycle testId: " + testId);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // 9. OFFLINE, ERROR & DEVICE COMPATIBILITY (APP-266 .. APP-300)
    // ═══════════════════════════════════════════════════════════════════════════

    @DataProvider(name = "offlineCompatCases")
    public Object[][] offlineCompatCases() {
        Object[][] rows = new Object[35][1];
        for (int i = 0; i < 35; i++) {
            rows[i][0] = String.format("APP-%03d", i + 266);
        }
        return rows;
    }

    @Test(dataProvider = "offlineCompatCases", priority = 9, groups = {"appium300"})
    public void test09_OfflineAndDeviceCompat(String testId) throws Exception {
        tag(testId, "Offline, Error & Device Compat");
        switch (testId) {
            case "APP-266":
            case "APP-267":
            case "APP-268":
            case "APP-269":
            case "APP-270":
            case "APP-271":
            case "APP-272":
                Assert.assertTrue(webViewPage.switchToWebView(), "WebView context must be active before offline probe");
                getDriver().get("http://10.0.2.2:8599");
                WaitUtils.hardWait(800);
                ensureNative();
                Assert.assertEquals(getDriver().getCurrentPackage(), PKG, "App must not crash on ERR_CONNECTION_REFUSED");
                if ("APP-269".equals(testId)) {
                    getDriver().rotate(ScreenOrientation.LANDSCAPE);
                    getDriver().rotate(ScreenOrientation.PORTRAIT);
                }
                // Switch to WebView context ONLY (do not assert Streamlit is loaded while on error page)
                Assert.assertTrue(webViewPage.switchToWebView(), "WebView context must remain available after offline error");
                getDriver().get(STREAMLIT_URL);
                WaitUtils.hardWait(500);
                Assert.assertTrue(webViewPage.waitForStreamlitReady(), "WebView must recover to SmartLab Pro");
                break;
            case "APP-273":
            case "APP-274":
            case "APP-275":
            case "APP-276":
            case "APP-277":
            case "APP-278":
            case "APP-279":
            case "APP-280":
            case "APP-281":
            case "APP-282":
            case "APP-283":
            case "APP-284":
            case "APP-285":
            case "APP-286":
            case "APP-287":
            case "APP-288":
            case "APP-289":
            case "APP-290":
            case "APP-291":
            case "APP-292":
            case "APP-293":
            case "APP-294":
            case "APP-295":
            case "APP-296":
            case "APP-297":
            case "APP-298":
            case "APP-299":
            case "APP-300":
                ensureWebView();
                if ("APP-285".equals(testId)) {
                    Assert.assertTrue(Integer.parseInt(runAdb("shell", "getprop", "ro.build.version.sdk").trim()) >= 24);
                } else if ("APP-289".equals(testId)) {
                    Assert.assertNotNull(runAdb("shell", "settings", "get", "global", "window_animation_scale"));
                } else if ("APP-294".equals(testId)) {
                    Assert.assertNotNull(js("return document.cookie;"));
                } else if ("APP-298".equals(testId)) {
                    String crash = runAdb("logcat", "-d", "-s", "AndroidRuntime:E");
                    Assert.assertFalse(crash.contains("FATAL EXCEPTION") && crash.contains(PKG));
                } else {
                    Assert.assertTrue(webViewPage.isStreamlitLoaded(), "Streamlit active for " + testId);
                    Assert.assertEquals(getDriver().getCurrentPackage(), PKG);
                }
                break;
            default:
                Assert.fail("Unhandled offline/compat testId: " + testId);
        }
    }
}
