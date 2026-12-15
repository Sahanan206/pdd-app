package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

/**
 * CommonElementsPage — elements shared across all Streamlit modules:
 * header, footer, sidebar brand block, Streamlit app root.
 */
public class CommonElementsPage extends WebViewPage {

    private static final By STAPP_ROOT     = By.cssSelector("[data-testid='stApp']");
    private static final By STMAIN         = By.cssSelector("[data-testid='stMain']");
    private static final By HEADER         = By.cssSelector("[data-testid='stHeader']");
    private static final By FOOTER_DIV     = By.className("footer");
    private static final By BRAND_ICON     = By.className("brand-icon");
    private static final By BRAND_NAME     = By.className("brand-name");
    private static final By BRAND_SUB_TEXT = By.className("brand-sub");
    private static final By WORKSPACE_NAV  = By.xpath(
            "//p[contains(text(),'WORKSPACE NAVIGATION')]");

    public CommonElementsPage(AndroidDriver driver) {
        super(driver);
    }

    public boolean isAppRootVisible() {
        return !driver.findElements(STAPP_ROOT).isEmpty();
    }

    public boolean isMainContentVisible() {
        return !driver.findElements(STMAIN).isEmpty();
    }

    public boolean isHeaderVisible() {
        return !driver.findElements(HEADER).isEmpty();
    }

    public boolean isFooterVisible() {
        return !driver.findElements(FOOTER_DIV).isEmpty();
    }

    public String getFooterText() {
        try { return driver.findElement(FOOTER_DIV).getText(); } catch (Exception e) { return ""; }
    }

    public boolean isBrandNameVisible() {
        return !driver.findElements(BRAND_NAME).isEmpty();
    }

    public String getBrandNameText() {
        try { return driver.findElement(BRAND_NAME).getText(); } catch (Exception e) { return ""; }
    }

    public String getBrandSubText() {
        try { return driver.findElement(BRAND_SUB_TEXT).getText(); } catch (Exception e) { return ""; }
    }

    public boolean isWorkspaceNavigationLabelVisible() {
        return !driver.findElements(WORKSPACE_NAV).isEmpty();
    }

    public WebElement getAppRoot() {
        return waitForElement(STAPP_ROOT);
    }
}
