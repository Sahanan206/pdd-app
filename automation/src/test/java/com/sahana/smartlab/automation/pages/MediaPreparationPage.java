package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

/**
 * MediaPreparationPage — Streamlit "Media Preparation" module.
 *
 * Inputs:
 *   - st.selectbox "Select medium": LB Broth, Nutrient Broth, Nutrient Agar, Custom medium
 *   - st.number_input "Required concentration (g/L)"
 *   - st.number_input "Preparation volume (L)"
 *
 * Live output:
 *   - result-panel showing "Required dehydrated medium" in grams
 *
 * Button: "Create media preparation record"
 * Post-click output:
 *   - st.dataframe
 *   - st.download_button "Download media record CSV"
 */
public class MediaPreparationPage extends WebViewPage {

    private static final By MEDIUM_SELECT    = By.cssSelector("[data-testid='stSelectbox']");
    private static final By CONC_INPUT       = By.xpath(
            "//div[@data-testid='stNumberInput'][.//label[contains(text(),'concentration')]]//input");
    private static final By VOL_INPUT        = By.xpath(
            "//div[@data-testid='stNumberInput'][.//label[contains(text(),'volume')]]//input");
    private static final By RESULT_PANEL     = By.className("result-panel");
    private static final By RESULT_VALUE     = By.className("result-value");
    private static final By CREATE_RECORD_BTN = By.xpath(
            "//button[normalize-space()='Create media preparation record']");
    private static final By DOWNLOAD_BTN_CSV = By.xpath(
            "//span[contains(text(),'Download media record CSV')]/..");
    private static final By NOTE_BOX         = By.className("note");
    private static final By WARNING_BOX      = By.className("warning");
    private static final By DATAFRAME        = By.cssSelector("[data-testid='stDataFrame']");

    private By optionByText(String text) {
        return By.xpath("//li[@role='option'][normalize-space()='" + text + "']");
    }

    public MediaPreparationPage(AndroidDriver driver) {
        super(driver);
    }

    public void selectMedium(String mediumName) {
        waitForClickable(MEDIUM_SELECT).click();
        waitForClickable(optionByText(mediumName)).click();
        waitForStreamlitRerun();
    }

    public void setConcentration(String value) {
        setNumberInput(waitForElement(CONC_INPUT), value);
        waitForStreamlitRerun();
    }

    public void setVolume(String value) {
        setNumberInput(waitForElement(VOL_INPUT), value);
        waitForStreamlitRerun();
    }

    public String getResultValue() {
        try { return waitForElement(RESULT_VALUE).getText(); } catch (Exception e) { return ""; }
    }

    public boolean isResultPanelVisible() {
        return !driver.findElements(RESULT_PANEL).isEmpty();
    }

    public void clickCreateRecord() {
        waitForClickable(CREATE_RECORD_BTN).click();
        waitForStreamlitRerun();
    }

    public boolean isCreateRecordButtonVisible() {
        return !driver.findElements(CREATE_RECORD_BTN).isEmpty();
    }

    public boolean isDataFrameVisible() {
        return !driver.findElements(DATAFRAME).isEmpty();
    }

    public boolean isDownloadButtonVisible() {
        return !driver.findElements(DOWNLOAD_BTN_CSV).isEmpty();
    }

    public boolean isNoteVisible() {
        return !driver.findElements(NOTE_BOX).isEmpty();
    }

    public boolean isWarningVisible() {
        return !driver.findElements(WARNING_BOX).isEmpty();
    }
}
