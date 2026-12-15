package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.List;
import java.util.stream.Collectors;

/**
 * NavigationPage — Streamlit sidebar navigation.
 *
 * The sidebar contains:
 *   - Brand block (.brand-name = "SMARTLAB")
 *   - "WORKSPACE NAVIGATION" label
 *   - st.radio with 5 options: Overview, Buffer Preparation, Unit Converter,
 *     Media Preparation, Microbial Growth Simulator
 *   - Caption: "SMARTLAB PRO · EDUCATIONAL EDITION"
 */
public class NavigationPage extends WebViewPage {

    public static final String MODULE_OVERVIEW    = "Overview";
    public static final String MODULE_BUFFER      = "Buffer Preparation";
    public static final String MODULE_UNIT        = "Unit Converter";
    public static final String MODULE_MEDIA       = "Media Preparation";
    public static final String MODULE_GROWTH      = "Microbial Growth Simulator";

    // All 5 module names in order
    public static final String[] ALL_MODULES = {
        MODULE_OVERVIEW, MODULE_BUFFER, MODULE_UNIT, MODULE_MEDIA, MODULE_GROWTH
    };

    private static final By SIDEBAR_CAPTION = By.cssSelector(
            "[data-testid='stSidebar'] [data-testid='stCaptionContainer']");
    private static final By BRAND_SUB       = By.className("brand-sub");

    public NavigationPage(AndroidDriver driver) {
        super(driver);
    }

    public boolean isSidebarVisible() {
        return !driver.findElements(SIDEBAR).isEmpty();
    }

    public List<String> getRadioOptionLabels() {
        return driver.findElements(RADIO_OPTIONS)
                .stream()
                .map(WebElement::getText)
                .collect(Collectors.toList());
    }

    public int getRadioOptionCount() {
        return driver.findElements(RADIO_OPTIONS).size();
    }

    public boolean isModulePresent(String moduleName) {
        List<String> labels = getRadioOptionLabels();
        return labels.stream().anyMatch(l -> l.contains(moduleName));
    }

    public void clickModule(String moduleName) {
        navigateTo(moduleName);
    }

    public String getBrandSubText() {
        try {
            return driver.findElement(BRAND_SUB).getText();
        } catch (Exception e) { return ""; }
    }

    public String getSidebarCaptionText() {
        try {
            return driver.findElement(SIDEBAR_CAPTION).getText();
        } catch (Exception e) { return ""; }
    }
}
