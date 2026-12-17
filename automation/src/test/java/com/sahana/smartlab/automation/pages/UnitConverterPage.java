package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.time.Duration;

/**
 * UnitConverterPage — Streamlit "Unit Converter" module.
 *
 * Inputs:
 *   - st.selectbox "Measurement category": Mass, Volume, Length, Amount, Concentration
 *   - st.selectbox "Conversion": depends on category (e.g. "mg → g")
 *   - st.number_input "Value (source_unit)"
 *
 * Output (live, no button required):
 *   - result-panel div showing converted value
 *   - st.caption with formula
 */
public class UnitConverterPage extends WebViewPage {

    private static final By CATEGORY_SELECT  = By.xpath(
            "(//div[@data-testid='stSelectbox'])[1]//*[@role='combobox']");
    private static final By CONVERSION_SELECT = By.xpath(
            "(//div[@data-testid='stSelectbox'])[2]//*[@role='combobox']");
    private static final By VALUE_INPUT      = By.xpath(
            "//div[@data-testid='stNumberInput']//input");
    private static final By RESULT_PANEL     = By.className("result-panel");
    private static final By RESULT_VALUE     = By.className("result-value");
    private static final By CAPTION          = By.cssSelector("[data-testid='stCaptionContainer']");

    // Selectbox dropdown option (Streamlit 1.68 react-aria div[role='option'])
    private By optionByText(String text) {
        return By.xpath("//*[@role='option'][normalize-space()='" + text + "']");
    }

    public UnitConverterPage(AndroidDriver driver) {
        super(driver);
    }

    public void selectCategory(String category) {
        waitForClickable(CATEGORY_SELECT).click();
        waitForClickable(optionByText(category)).click();
        waitForStreamlitRerun();
    }

    public void selectConversion(String conversion) {
        waitForClickable(CONVERSION_SELECT).click();
        waitForClickable(optionByText(conversion)).click();
        waitForStreamlitRerun();
    }

    public void setInputValue(String value) {
        WebElement input = waitForElement(VALUE_INPUT);
        setNumberInput(input, value);
        waitForStreamlitRerun();
    }

    public boolean isResultPanelVisible() {
        return !driver.findElements(RESULT_PANEL).isEmpty();
    }

    public String getResultText() {
        try {
            return waitForElement(RESULT_VALUE).getText();
        } catch (Exception e) { return ""; }
    }

    public String getCaptionText() {
        try {
            return driver.findElement(CAPTION).getText();
        } catch (Exception e) { return ""; }
    }

    public boolean isCategorySelectVisible() {
        return !driver.findElements(CATEGORY_SELECT).isEmpty();
    }

    public boolean isConversionSelectVisible() {
        return !driver.findElements(CONVERSION_SELECT).isEmpty();
    }
}
