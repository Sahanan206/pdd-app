package com.sahana.smartlab.automation.pages;

import com.sahana.smartlab.automation.config.ConfigManager;
import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.Keys;
import org.openqa.selenium.WebDriverException;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.time.Duration;
import java.util.List;
import java.util.Set;

/**
 * WebViewPage — switches into the WEBVIEW context and provides
 * Streamlit-aware helpers used by all Streamlit page objects.
 */
public class WebViewPage extends BasePage {

    private static final String NATIVE_CONTEXT = "NATIVE_APP";
    private String webviewContext = null;

    // ── Streamlit structural selectors ────────────────────────────────────────
    public static final By STAPP            = By.cssSelector(".stApp, [data-testid='stAppViewContainer'], [data-testid='stMain']");
    public static final By SIDEBAR_EXPAND   = By.cssSelector(
            "[data-testid='stExpandSidebarButton'] button, [data-testid='stExpandSidebarButton'], " +
            "[data-testid='stSidebarCollapsedControl'] button, [data-testid='collapsedControl'] button, " +
            "button[aria-label*='sidebar' i], button[aria-label*='Expand' i]");
    public static final By SIDEBAR_COLLAPSE = By.cssSelector(
            "[data-testid='stSidebarCollapseButton'] button, [data-testid='stSidebarCollapseButton'], " +
            "button[aria-label*='Collapse sidebar' i], button[aria-label*='Close sidebar' i]");
    public static final By SIDEBAR          = By.cssSelector("[data-testid='stSidebar']");
    public static final By SIDEBAR_CONTENT  = By.cssSelector("[data-testid='stSidebarContent']");
    public static final By MAIN_CONTENT     = By.cssSelector("[data-testid='stMain']");
    public static final By SPINNER          = By.cssSelector("[data-testid='stSpinner']");

    // Streamlit radio group (sidebar navigation)
    public static final By RADIO_GROUP      = By.cssSelector("[data-testid='stRadio']");
    public static final By RADIO_OPTIONS    = By.cssSelector("[data-testid='stSidebar'] [role='radiogroup'] label, [data-testid='stRadio'] label");

    // Generic Streamlit widgets
    public static final By ALL_BUTTONS      = By.cssSelector("[data-testid='stButton'] button, [data-testid='baseButton-secondary'], [data-testid='baseButton-primary']");
    public static final By NUMBER_INPUTS    = By.cssSelector("[data-testid='stNumberInput'] input");
    public static final By SELECT_BOXES     = By.cssSelector("[data-testid='stSelectbox']");
    public static final By DATAFRAME        = By.cssSelector("[data-testid='stDataFrame']");
    public static final By DOWNLOAD_BTN     = By.cssSelector("[data-testid='stDownloadButton']");
    public static final By MARKDOWN         = By.cssSelector("[data-testid='stMarkdownContainer']");
    public static final By CAPTION          = By.cssSelector("[data-testid='stMain'] [data-testid='stCaptionContainer']");
    public static final By ERROR_BOX        = By.cssSelector("[data-testid='stAlert']");
    public static final By PLOTLY_CHART     = By.cssSelector("[data-testid='stPlotlyChart']");
    public static final By METRIC           = By.cssSelector("[data-testid='metric-container']");
    public static final By WIDGET_LABEL     = By.cssSelector("[data-testid='stWidgetLabel']");
    public static final By H1               = By.cssSelector("[data-testid='stMain'] h1, h1");
    public static final By FOOTER           = By.className("footer");

    public WebViewPage(AndroidDriver driver) {
        super(driver);
    }

    // ── Context management ────────────────────────────────────────────────────

    public boolean switchToWebView() {
        int timeoutSeconds = ConfigManager.getInstance().getWebViewLoadTimeout();
        long deadline = System.currentTimeMillis() + (long) timeoutSeconds * 1000;

        while (System.currentTimeMillis() < deadline) {
            try {
                Set<String> contexts = driver.getContextHandles();
                log.debug("Available contexts: {}", contexts);
                for (String ctx : contexts) {
                    if (ctx.startsWith("WEBVIEW")) {
                        driver.context(ctx);
                        webviewContext = ctx;
                        log.info("Switched to WebView context: {}", ctx);
                        return true;
                    }
                }
            } catch (WebDriverException e) {
                log.debug("Transient error while switching to WebView: {}", e.getMessage());
            }
            WaitUtils.hardWait(1500);
        }
        log.warn("No WEBVIEW context found after {}s.", timeoutSeconds);
        return false;
    }

    public void switchToNative() {
        try {
            driver.context(NATIVE_CONTEXT);
            log.debug("Switched back to NATIVE_APP context.");
        } catch (WebDriverException e) {
            log.debug("switchToNative note: {}", e.getMessage());
        }
    }

    public String getCurrentContext() {
        try {
            return driver.getContext();
        } catch (WebDriverException e) {
            return NATIVE_CONTEXT;
        }
    }

    public boolean isWebViewContextActive() {
        String ctx = getCurrentContext();
        return ctx != null && ctx.startsWith("WEBVIEW");
    }

    public Set<String> getAllContexts() {
        return driver.getContextHandles();
    }

    public String getActiveWebViewContext() {
        return webviewContext;
    }

    // ── Streamlit readiness ───────────────────────────────────────────────────

    public boolean waitForStreamlitReady() {
        if (!isWebViewContextActive()) return false;
        int timeout = ConfigManager.getInstance().getWebViewLoadTimeout();
        try {
            new WebDriverWait(driver, Duration.ofSeconds(timeout))
                    .until(d -> {
                        try {
                            return !d.findElements(STAPP).isEmpty()
                                && !d.findElements(By.cssSelector("[data-testid='stSidebar']")).isEmpty();
                        } catch (Exception e) {
                            return false;
                        }
                    });
            new WebDriverWait(driver, Duration.ofSeconds(timeout))
                    .until(ExpectedConditions.invisibilityOfElementLocated(SPINNER));
            waitForStreamlitRerun();
            log.info("Streamlit is ready.");
            return true;
        } catch (Exception e) {
            log.warn("waitForStreamlitReady timed out: {}", e.getMessage());
            return false;
        }
    }

    public boolean isStreamlitLoaded() {
        try {
            if (!isWebViewContextActive()) return false;
            return !driver.findElements(STAPP).isEmpty()
                || !driver.findElements(By.cssSelector(".stApp")).isEmpty()
                || !driver.findElements(SIDEBAR).isEmpty();
        } catch (Exception e) {
            log.debug("Streamlit load check exception: {}", e.getMessage());
            return false;
        }
    }

    /** Waits for any active Streamlit script run / spinner to complete. */
    public void waitForStreamlitRerun() {
        int timeout = Math.min(ConfigManager.getInstance().getExplicitWait(), 20);
        long end = System.currentTimeMillis() + (long) timeout * 1000;
        WaitUtils.hardWait(200);
        while (System.currentTimeMillis() < end) {
            try {
                boolean hasSpinner = !driver.findElements(SPINNER).isEmpty();
                boolean running = Boolean.TRUE.equals(((JavascriptExecutor) driver).executeScript(
                        "var s = document.querySelector(\"[data-testid='stStatusWidget']\");" +
                        "return s ? (s.innerText || '').toLowerCase().includes('running') : false;"
                ));
                if (!hasSpinner && !running) {
                    WaitUtils.hardWait(120);
                    return;
                }
            } catch (Exception ignored) {
                return;
            }
            WaitUtils.hardWait(120);
        }
    }

    // ── Sidebar helpers ───────────────────────────────────────────────────────

    public boolean isSidebarOpen() {
        try {
            Object open = ((JavascriptExecutor) driver).executeScript(
                "var sb = document.querySelector(\"[data-testid='stSidebar']\");" +
                "if (!sb) return false;" +
                "var st = getComputedStyle(sb);" +
                "if (st.display === 'none' || st.visibility === 'hidden') return false;" +
                "var r = sb.getBoundingClientRect();" +
                "if (r.width <= 50 || r.left < -5) return false;" +
                "var ae = sb.getAttribute('aria-expanded');" +
                "if (ae === 'false') return false;" +
                "return true;"
            );
            return Boolean.TRUE.equals(open);
        } catch (Exception e) {
            return false;
        }
    }

    public void ensureSidebarOpen() {
        try {
            if (isSidebarOpen()) return;
            List<WebElement> expands = driver.findElements(SIDEBAR_EXPAND);
            for (WebElement btn : expands) {
                try {
                    ((JavascriptExecutor) driver).executeScript("arguments[0].click();", btn);
                    long deadline = System.currentTimeMillis() + 5000;
                    while (System.currentTimeMillis() < deadline) {
                        if (isSidebarOpen()) {
                            WaitUtils.hardWait(200);
                            return;
                        }
                        WaitUtils.hardWait(150);
                    }
                    return;
                } catch (Exception ignored) {}
            }
        } catch (Exception e) {
            log.debug("ensureSidebarOpen note: {}", e.getMessage());
        }
    }

    public void closeSidebarIfCovering() {
        try {
            Object narrow = ((JavascriptExecutor) driver).executeScript("return window.innerWidth <= 800;");
            if (!Boolean.TRUE.equals(narrow) || !isSidebarOpen()) return;
            List<WebElement> closes = driver.findElements(SIDEBAR_COLLAPSE);
            for (WebElement btn : closes) {
                try {
                    ((JavascriptExecutor) driver).executeScript("arguments[0].click();", btn);
                    WaitUtils.hardWait(250);
                    return;
                } catch (Exception ignored) {}
            }
        } catch (Exception ignored) {}
    }

    /**
     * Clicks a sidebar radio option by its visible text label, waits until the
     * radio is checked and Streamlit finishes rerunning, then closes mobile drawer.
     */
    public void navigateTo(String moduleName) {
        log.info("Navigating to module: {}", moduleName);
        ensureSidebarOpen();
        By labelLocator = By.xpath(
            "//*[@data-testid='stSidebar']//label[normalize-space()='" + moduleName + "']"
        );
        try {
            WebElement label = new WebDriverWait(driver, Duration.ofSeconds(
                    ConfigManager.getInstance().getExplicitWait()))
                    .until(d -> {
                        List<WebElement> els = d.findElements(labelLocator);
                        if (!els.isEmpty()) return els.get(0);
                        ensureSidebarOpen();
                        return null;
                    });
            ((JavascriptExecutor) driver).executeScript(
                    "arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", label);
            new WebDriverWait(driver, Duration.ofSeconds(20)).until(d -> {
                try {
                    Object checked = ((JavascriptExecutor) d).executeScript(
                        "var inputs = document.querySelectorAll(\"[data-testid='stSidebar'] [role='radiogroup'] input[type='radio']\");" +
                        "for (var i = 0; i < inputs.length; i++) {" +
                        "  if (inputs[i].checked) {" +
                        "    var lbl = inputs[i].closest('label');" +
                        "    if (lbl && lbl.innerText.toLowerCase().includes(arguments[0].toLowerCase())) return true;" +
                        "  }" +
                        "}" +
                        "return false;",
                        moduleName
                    );
                    return Boolean.TRUE.equals(checked);
                } catch (Exception e) {
                    return false;
                }
            });
            waitForStreamlitRerun();
            closeSidebarIfCovering();
            log.info("Navigated to: {}", moduleName);
        } catch (Exception e) {
            log.error("Failed to navigate to '{}': {}", moduleName, e.getMessage());
            throw e;
        }
    }

    /** Returns the text of the currently active module heading (h1). */
    public String getActiveModuleTitle() {
        try {
            return driver.findElement(H1).getText();
        } catch (Exception e) {
            return "";
        }
    }

    // ── Generic element helpers ───────────────────────────────────────────────

    public WebElement waitForElement(By locator) {
        return new WebDriverWait(driver, Duration.ofSeconds(
                ConfigManager.getInstance().getExplicitWait()))
                .until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    public WebElement waitForClickable(By locator) {
        return new WebDriverWait(driver, Duration.ofSeconds(
                ConfigManager.getInstance().getExplicitWait()))
                .until(ExpectedConditions.elementToBeClickable(locator));
    }

    /**
     * Reliably replaces a Streamlit number input value on Android Chrome/WebView + React 18.
     * Uses the native HTMLInputElement value setter first to empty the field (avoiding
     * Chromium's no-op select() on type="number"), then types the value and commits with Enter+Tab.
     */
    public void setNumberInput(WebElement input, String value) {
        JavascriptExecutor jse = (JavascriptExecutor) driver;
        jse.executeScript(
            "var el = arguments[0];" +
            "el.scrollIntoView({block:'center'});" +
            "el.focus();" +
            "var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;" +
            "setter.call(el, '');" +
            "el.dispatchEvent(new Event('input', { bubbles: true }));" +
            "el.dispatchEvent(new Event('change', { bubbles: true }));",
            input
        );
        input.sendKeys(value);
        input.sendKeys(Keys.ENTER);
        input.sendKeys(Keys.TAB);
        waitForStreamlitRerun();

        // Safety net: if WebView dropped keystrokes, apply value via React native setter
        try {
            String current = input.getAttribute("value");
            if (current == null || current.trim().isEmpty()) {
                jse.executeScript(
                    "var el = arguments[0];" +
                    "var val = arguments[1];" +
                    "el.focus();" +
                    "var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;" +
                    "setter.call(el, val);" +
                    "el.dispatchEvent(new Event('input', { bubbles: true }));" +
                    "el.dispatchEvent(new Event('change', { bubbles: true }));" +
                    "el.dispatchEvent(new Event('blur', { bubbles: true }));",
                    input, value
                );
                input.sendKeys(Keys.ENTER);
                waitForStreamlitRerun();
            }
        } catch (Exception ignored) {
            // Input may have re-rendered on Streamlit rerun (already committed).
        }
    }

    public WebElement findButtonByText(String text) {
        return waitForClickable(By.xpath(
            "//button[normalize-space()='" + text + "']"
        ));
    }

    public boolean isErrorVisible() {
        return !driver.findElements(ERROR_BOX).isEmpty();
    }

    public String getPageHeading() {
        try {
            return waitForElement(H1).getText();
        } catch (Exception e) {
            return "";
        }
    }

    // ── URL / title ───────────────────────────────────────────────────────────

    public String getPageTitle() {
        try { return driver.getTitle(); } catch (Exception e) { return ""; }
    }

    public String getCurrentUrl() {
        try { return driver.getCurrentUrl(); } catch (Exception e) { return ""; }
    }

    // ── Offline / error ───────────────────────────────────────────────────────

    public boolean isNetworkErrorDisplayed() {
        try {
            switchToNative();
            boolean nativeError =
                !driver.findElements(By.xpath("//*[contains(@text,'ERR_CONNECTION_REFUSED')]")).isEmpty()
             || !driver.findElements(By.xpath("//*[contains(@text,'net::ERR')]")).isEmpty();
            if (nativeError) return true;
            if (switchToWebView()) {
                return !driver.findElements(
                    By.xpath("//*[contains(text(),'ERR_CONNECTION_REFUSED')]")).isEmpty();
            }
            return false;
        } catch (Exception e) {
            return false;
        }
    }
}
