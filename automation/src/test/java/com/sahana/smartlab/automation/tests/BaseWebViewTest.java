package com.sahana.smartlab.automation.tests;

import com.sahana.smartlab.automation.drivers.DriverFactory;
import com.sahana.smartlab.automation.pages.WebViewPage;
import com.sahana.smartlab.automation.utils.ReportUtils;
import com.sahana.smartlab.automation.utils.ScreenshotUtils;
import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.AndroidDriver;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.testng.ITestResult;
import org.testng.SkipException;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.AfterSuite;
import org.testng.annotations.BeforeSuite;

/**
 * BaseWebViewTest — parent for all WebView (Streamlit) tests.
 *
 * Extends the driver lifecycle from BaseTest and adds:
 *   - WebView context verification before each suite
 *   - Helper to skip test when WebView is unavailable (not a failure)
 *   - Helper to ensure we're in WebView context at start of each test
 */
public abstract class BaseWebViewTest {

    protected static final Logger log = LogManager.getLogger(BaseWebViewTest.class);
    protected AndroidDriver driver;
    protected WebViewPage webViewPage;

    @BeforeSuite(alwaysRun = true)
    public void globalSetup() {
        log.info("=== WebView Test Suite Setup ===");
        driver = DriverFactory.initDriver();
        webViewPage = new WebViewPage(driver);
        log.info("Driver ready. Waiting for WebView context...");

        // Allow extra time for the app to load and WebView to initialise
        WaitUtils.hardWait(3000);

        boolean switched = webViewPage.switchToWebView();
        if (!switched) {
            log.error("CRITICAL: WEBVIEW context not available. " +
                "Check: 1) WebView.setWebContentsDebuggingEnabled(true) in MainActivity, " +
                "2) ChromeDriver installed on Appium server, " +
                "3) Streamlit server reachable through the configured emulator URL");
            throw new IllegalStateException("Appium could not switch to the application's WebView.");
        }

        log.info("WEBVIEW context confirmed: {}", webViewPage.getActiveWebViewContext());
        boolean ready = webViewPage.waitForStreamlitReady();
        if (!ready) {
            // The WebView can be created before the first navigation finishes. Retry
            // through the emulator's host alias so the CI host's Streamlit server is
            // reachable even when the initial WebView request was lost during launch.
            String streamlitUrl = System.getProperty("streamlit.url", "http://10.0.2.2:8501");
            try {
                log.warn("Streamlit was not ready after app launch; navigating WebView to {}", streamlitUrl);
                driver.get(streamlitUrl);
                ready = webViewPage.waitForStreamlitReady();
            } catch (Exception e) {
                log.warn("WebView retry navigation failed: {}", e.getMessage());
            }
        }
        log.info("Streamlit ready: {}", ready);
        if (!ready) {
            String currentUrl = "unavailable";
            try {
                currentUrl = driver.getCurrentUrl();
            } catch (Exception urlEx) {
                log.warn("Could not read WebView URL after timeout: {}", urlEx.getMessage());
            }
            log.error("Streamlit did not render in WebView. Current URL: {}", currentUrl);
            throw new IllegalStateException("Streamlit did not become ready in the Android WebView (url=" + currentUrl + ").");
        }
    }

    @AfterMethod(alwaysRun = true)
    public void afterEachTest(ITestResult result) {
        if (result.getStatus() == ITestResult.FAILURE && DriverFactory.isDriverActive()) {
            ScreenshotUtils.capture(DriverFactory.getDriver(),
                    result.getMethod().getMethodName() + "_FAIL");
        }
        // Always return to WebView after each test to keep context consistent
        try {
            if (DriverFactory.isDriverActive() && !webViewPage.isWebViewContextActive()) {
                webViewPage.switchToWebView();
            }
        } catch (Exception ignored) {}
    }

    @AfterSuite(alwaysRun = true)
    public void globalTeardown() {
        log.info("=== WebView Test Suite Teardown ===");
        ReportUtils.flush();
        DriverFactory.quitDriver();
    }

    protected AndroidDriver getDriver() {
        if (driver == null || !DriverFactory.isDriverActive()) {
            driver = DriverFactory.getDriver();
        }
        return driver;
    }

    /**
     * Ensures the driver is in WEBVIEW context before running a test.
     * Skips the test (not fails) if the WEBVIEW context is unavailable,
     * because that is an infrastructure constraint, not an app bug.
     */
    protected void requireWebView() {
        if (!DriverFactory.isDriverActive()) {
            throw new SkipException("Driver not active — skipping WebView test.");
        }
        if (!webViewPage.isWebViewContextActive()) {
            boolean switched = webViewPage.switchToWebView();
            if (!switched) {
                throw new SkipException(
                    "WEBVIEW context unavailable. " +
                    "Requires: debuggable APK + ChromeDriver on Appium server + Streamlit running.");
            }
        }
        // Ensure Streamlit is loaded before proceeding
        if (!webViewPage.isStreamlitLoaded()) {
            webViewPage.waitForStreamlitReady();
        }
    }

    /**
     * Navigate to a module by name and wait for it to load.
     */
    protected void goToModule(String moduleName) {
        requireWebView();
        webViewPage.navigateTo(moduleName);
    }
}
