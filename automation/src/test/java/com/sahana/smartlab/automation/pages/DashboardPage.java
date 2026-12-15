package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.List;

/**
 * DashboardPage — Streamlit "Overview" module.
 *
 * DOM landmarks (all within WebView context):
 *   - Hero div with class "hero" containing h1 "SmartLab Preparation System"
 *   - 4 metric-card divs (04, 01, 04, CSV)
 *   - 4 module-card divs
 *   - A note div
 */
public class DashboardPage extends WebViewPage {

    // ── Locators ──────────────────────────────────────────────────────────────
    private static final By HERO            = By.className("hero");
    private static final By HERO_H1         = By.cssSelector(".hero h1");
    private static final By HERO_P          = By.cssSelector(".hero p");
    private static final By METRIC_CARDS    = By.className("metric-card");
    private static final By METRIC_VALUES   = By.className("metric-value");
    private static final By METRIC_LABELS   = By.className("metric-label");
    private static final By MODULE_CARDS    = By.className("module-card");
    private static final By MODULE_TITLES   = By.className("module-title");
    private static final By EYEBROW        = By.className("eyebrow");
    private static final By NOTE_BOX        = By.className("note");
    private static final By BRAND_NAME      = By.className("brand-name");

    public DashboardPage(AndroidDriver driver) {
        super(driver);
    }

    public boolean isHeroVisible() {
        return !driver.findElements(HERO).isEmpty();
    }

    public String getHeroTitle() {
        try { return waitForElement(HERO_H1).getText(); } catch (Exception e) { return ""; }
    }

    public String getHeroDescription() {
        try { return driver.findElement(HERO_P).getText(); } catch (Exception e) { return ""; }
    }

    public int getMetricCardCount() {
        return driver.findElements(METRIC_CARDS).size();
    }

    public List<WebElement> getMetricValues() {
        return driver.findElements(METRIC_VALUES);
    }

    public int getModuleCardCount() {
        return driver.findElements(MODULE_CARDS).size();
    }

    public List<String> getModuleTitles() {
        return driver.findElements(MODULE_TITLES).stream()
                .map(WebElement::getText)
                .collect(java.util.stream.Collectors.toList());
    }

    public boolean isNoteBoxVisible() {
        return !driver.findElements(NOTE_BOX).isEmpty();
    }

    public boolean isBrandNameVisible() {
        return !driver.findElements(BRAND_NAME).isEmpty();
    }

    public List<WebElement> getAllEyebrows() {
        return driver.findElements(EYEBROW);
    }
}
