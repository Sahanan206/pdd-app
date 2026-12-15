package com.sahana.smartlab.automation.pages;

import com.sahana.smartlab.automation.config.ConfigManager;
import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.Set;

/**
 * WebViewPage — switches into the WEBVIEW context to interact with the
 * Streamlit application loaded by MainActivity's WebView.
 *
 * NOTE: WebView automation requires the app to have debuggable=true in the
 * debug build and ChromeDriver to be available on the Appium server.
 */
public class WebViewPage extends BasePage {

    private static final String NATIVE_CONTEXT = "NATIVE_APP";
    private String webviewContext = null;

    public WebViewPage(AndroidDriver driver) {
        super(driver);
    }

    /**
     * Waits for a WEBVIEW context to appear and switches into it.
     * Returns true if the switch succeeded.
     */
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
            WaitUtils.hardWait(1000);
        }
        log.warn("No WEBVIEW context found after {}s", timeoutSeconds);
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

    /** Returns the current page title (must be in WebView context). */
    public String getPageTitle() {
        try {
            return driver.getTitle();
        } catch (Exception e) {
            log.warn("Could not get page title: {}", e.getMessage());
            return "";
        }
    }

    /** Returns the current URL (must be in WebView context). */
    public String getCurrentUrl() {
        try {
            return driver.getCurrentUrl();
        } catch (Exception e) {
            log.warn("Could not get current URL: {}", e.getMessage());
            return "";
        }
    }

    /** Checks for Streamlit's main container element (indicates app loaded). */
    public boolean isStreamlitLoaded() {
        try {
            if (!isWebViewContextActive()) return false;
            // Streamlit renders a div.stApp
            return !driver.findElements(By.cssSelector("[data-testid='stApp']")).isEmpty()
                || !driver.findElements(By.cssSelector(".stApp")).isEmpty()
                || !driver.findElements(By.cssSelector("[data-testid='stSidebar']")).isEmpty();
        } catch (Exception e) {
            log.debug("Streamlit load check exception: {}", e.getMessage());
            return false;
        }
    }

    /** Checks whether the page shows a network error (WebView error page). */
    public boolean isNetworkErrorDisplayed() {
        try {
            switchToNative();
            // UiAutomator2 — look for the error page elements
            boolean nativeError = !driver.findElements(
                    By.xpath("//*[contains(@text,'ERR_CONNECTION_REFUSED')]")).isEmpty()
                || !driver.findElements(
                    By.xpath("//*[contains(@text,'net::ERR')]")).isEmpty();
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
