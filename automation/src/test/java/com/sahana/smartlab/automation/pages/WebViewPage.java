package com.sahana.smartlab.automation.pages;

import com.sahana.smartlab.automation.config.ConfigManager;
import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.time.Duration;
import java.util.List;
import java.util.Set;

/**
 * WebViewPage — switches into the WEBVIEW context and provides
 * Streamlit-aware helpers used by all Streamlit page objects.
 *
 * REQUIREMENT: The debug APK must have WebView.setWebContentsDebuggingEnabled(true)
 * called in MainActivity.onCreate(). This is now implemented.
 */
public class WebViewPage extends BasePage {

    private static final String NATIVE_CONTEXT = "NATIVE_APP";
    private String webviewContext = null;

    // ── Streamlit structural selectors ────────────────────────────────────────
    // These are stable Streamlit data-testid attributes present across all versions
    // Streamlit versions expose the app root as .stApp and/or stAppViewContainer;
    // data-testid="stApp" is not present in current releases.
    public static final By STAPP            = By.cssSelector(".stApp, [data-testid='stAppViewContainer'], [data-testid='stMain']");
    public static final By SIDEBAR_EXPAND   = By.cssSelector("[data-testid='stExpandSidebarButton'] button, [data-testid='stExpandSidebarButton'], button[aria-label='Expand sidebar']");
    public static final By SIDEBAR_COLLAPSE = By.cssSelector("[data-testid='stSidebarCollapseButton'] button, button[aria-label='Collapse sidebar']");
    public static final By SIDEBAR          = By.cssSelector("[data-testid='stSidebar']");
    public static final By SIDEBAR_CONTENT  = By.cssSelector("[data-testid='stSidebarContent']");
    public static final By MAIN_CONTENT     = By.cssSelector("[data-testid='stMain']");
    public static final By SPINNER          = By.cssSelector("[data-testid='stSpinner']");

    // Streamlit radio group (sidebar navigation)
    public static final By RADIO_GROUP      = By.cssSelector("[data-testid='stRadio']");
    public static final By RADIO_OPTIONS    = By.cssSelector("[data-testid='stRadio'] label");

    // Generic Streamlit widgets
    public static final By ALL_BUTTONS      = By.cssSelector("[data-testid='baseButton-secondary'], [data-testid='baseButton-primary']");
    public static final By NUMBER_INPUTS    = By.cssSelector("[data-testid='stNumberInput'] input");
    public static final By SELECT_BOXES     = By.cssSelector("[data-testid='stSelectbox']");
    public static final By DATAFRAME        = By.cssSelector("[data-testid='stDataFrame']");
    public static final By DOWNLOAD_BTN     = By.cssSelector("[data-testid='stDownloadButton']");
    public static final By MARKDOWN         = By.cssSelector("[data-testid='stMarkdownContainer']");
    public static final By CAPTION          = By.cssSelector("[data-testid='stCaptionContainer']");
    public static final By ERROR_BOX        = By.cssSelector("[data-testid='stAlert']");
    public static final By PLOTLY_CHART     = By.cssSelector("[data-testid='stPlotlyChart']");
    public static final By METRIC           = By.cssSelector("[data-testid='metric-container']");
    public static final By WIDGET_LABEL     = By.cssSelector("[data-testid='stWidgetLabel']");
    public static final By H1               = By.cssSelector("h1");
    public static final By FOOTER           = By.className("footer");

    public WebViewPage(AndroidDriver driver) {
        super(driver);
    }

    // ── Context management ────────────────────────────────────────────────────

    public boolean switchToWebView() {
        int timeoutSeconds = ConfigManager.getInstance().getWebViewLoadTimeout();
        long deadline = System.currentTimeMillis() + (long) timeoutSeconds * 1000;

        while (System.currentTimeMillis() < deadline) {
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
            WaitUtils.hardWait(1500);
        }
        log.warn("No WEBVIEW context found after {}s. " +
                "Ensure WebView.setWebContentsDebuggingEnabled(true) is called and " +
                "ChromeDriver is on the Appium server PATH.", timeoutSeconds);
        return false;
    }

    public void switchToNative() {
        driver.context(NATIVE_CONTEXT);
        log.debug("Switched back to NATIVE_APP context.");
    }

    public String getCurrentContext() {
        return driver.getContext();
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

    /**
     * Waits for Streamlit's root element to appear.
     * Returns true once the app is interactive (spinner gone, stApp present).
     */
    public boolean waitForStreamlitReady() {
        if (!isWebViewContextActive()) return false;
        int timeout = ConfigManager.getInstance().getWebViewLoadTimeout();
        try {
            // 1. Wait for stApp
            new WebDriverWait(driver, Duration.ofSeconds(timeout))
                    .until(d -> d.findElements(STAPP).stream().anyMatch(WebElement::isDisplayed));
            // 2. Wait for spinner to disappear (Streamlit rerun complete)
            new WebDriverWait(driver, Duration.ofSeconds(timeout))
                    .until(ExpectedConditions.invisibilityOfElementLocated(SPINNER));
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

    /** After any widget interaction, Streamlit reruns the script.
     *  This waits for the spinner to clear before proceeding. */
    public void waitForStreamlitRerun() {
        int timeout = ConfigManager.getInstance().getExplicitWait();
        try {
            // Brief pause to let the rerun start
            WaitUtils.hardWait(300);
            new WebDriverWait(driver, Duration.ofSeconds(timeout))
                    .until(ExpectedConditions.invisibilityOfElementLocated(SPINNER));
        } catch (Exception ignored) {
            // Spinner may never appear for fast reruns — that's fine
        }
    }

    // ── Navigation helpers ────────────────────────────────────────────────────

    public void ensureSidebarOpen() {
        try {
            List<WebElement> sidebars = driver.findElements(SIDEBAR);
            if (!sidebars.isEmpty()) {
                Object rect = ((JavascriptExecutor) driver).executeScript(
                    "var r = arguments[0].getBoundingClientRect(); return r.width > 50 && r.left >= -5;", sidebars.get(0));
                if (Boolean.TRUE.equals(rect)) {
                    return;
                }
            }
            List<WebElement> expands = driver.findElements(SIDEBAR_EXPAND);
            for (WebElement btn : expands) {
                try {
                    ((JavascriptExecutor) driver).executeScript("arguments[0].click();", btn);
                    WaitUtils.hardWait(400);
                    return;
                } catch (Exception ignored) {}
            }
        } catch (Exception e) {
            log.debug("ensureSidebarOpen note: {}", e.getMessage());
        }
    }

    /**
     * Clicks a sidebar radio option by its visible text label.
     * Ensures mobile sidebar is expanded first, then waits for Streamlit rerun.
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
                        if (!els.isEmpty()) {
                            return els.get(0);
                        }
                        // Fallback: ensure sidebar is expanded on narrow mobile viewports
                        ensureSidebarOpen();
                        return null;
                    });
            ((JavascriptExecutor) driver).executeScript("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", label);
            waitForStreamlitRerun();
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

    /** Clears a number input and types a value using React-compatible focus+select+Enter commit. */
    public void setNumberInput(WebElement input, String value) {
        ((JavascriptExecutor) driver).executeScript("arguments[0].scrollIntoView({block:'center'}); arguments[0].focus(); arguments[0].select();", input);
        input.sendKeys(org.openqa.selenium.Keys.BACK_SPACE);
        input.sendKeys(value);
        input.sendKeys(org.openqa.selenium.Keys.ENTER);
        input.sendKeys(org.openqa.selenium.Keys.TAB);
        waitForStreamlitRerun();
    }

    /** Finds a Streamlit button by its visible label text. */
    public WebElement findButtonByText(String text) {
        return waitForClickable(By.xpath(
            "//button[normalize-space()='" + text + "']"
        ));
    }

    /** Returns true if a Streamlit alert/error box is visible. */
    public boolean isErrorVisible() {
        return !driver.findElements(ERROR_BOX).isEmpty();
    }

    /** Returns the text of the first visible h1. */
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
