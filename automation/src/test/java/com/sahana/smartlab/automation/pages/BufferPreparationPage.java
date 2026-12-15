package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.List;

/**
 * BufferPreparationPage — Streamlit "Buffer Preparation" module.
 *
 * Inputs (all st.number_input):
 *   - Target pH (default 7.4, range 0–14)
 *   - pKa of acid (default 7.2, range 0–14)
 *   - Total buffer concentration (mM) (default 100.0)
 *   - Final volume (mL) (default 500.0)
 *   - Acid-form molecular weight (g/mol) (default 120.0)
 *   - Base-form molecular weight (g/mol) (default 142.0)
 *
 * Button: "Calculate buffer quantities"
 *
 * Outputs (after button click):
 *   - 3 result-panel divs (Base:acid ratio, Acid mass, Base mass)
 *   - st.dataframe with 4 columns
 *   - st.download_button "Download buffer calculation CSV"
 *   - Warning div
 */
public class BufferPreparationPage extends WebViewPage {

    // Inputs — Streamlit renders number inputs with data-testid="stNumberInput"
    // We locate them by their label text to be resilient to DOM order changes
    private static final String LABEL_PH     = "Target pH";
    private static final String LABEL_PKA    = "pKa of acid";
    private static final String LABEL_CONC   = "Total buffer concentration (mM)";
    private static final String LABEL_VOL    = "Final volume (mL)";
    private static final String LABEL_ACID   = "Acid-form molecular weight (g/mol)";
    private static final String LABEL_BASE   = "Base-form molecular weight (g/mol)";

    private static final By CALCULATE_BTN    = By.xpath("//button[normalize-space()='Calculate buffer quantities']");
    private static final By RESULT_PANELS    = By.className("result-panel");
    private static final By RESULT_VALUES    = By.className("result-value");
    private static final By DOWNLOAD_CSV_BTN = By.xpath("//span[contains(text(),'Download buffer calculation CSV')]/..");
    private static final By WARNING_BOX      = By.className("warning");
    private static final By DATAFRAME_TABLE  = By.cssSelector("[data-testid='stDataFrame']");

    public BufferPreparationPage(AndroidDriver driver) {
        super(driver);
    }

    private WebElement getInputByLabel(String labelText) {
        // Streamlit labels are siblings of the input container
        By labelLocator = By.xpath(
            "//div[@data-testid='stNumberInput'][.//label[normalize-space()='" + labelText + "']]//input"
        );
        return waitForElement(labelLocator);
    }

    public void setTargetPH(String value)         { setNumberInput(getInputByLabel(LABEL_PH), value); }
    public void setPKa(String value)               { setNumberInput(getInputByLabel(LABEL_PKA), value); }
    public void setConcentration(String value)     { setNumberInput(getInputByLabel(LABEL_CONC), value); }
    public void setVolume(String value)            { setNumberInput(getInputByLabel(LABEL_VOL), value); }
    public void setAcidMolecularWeight(String v)   { setNumberInput(getInputByLabel(LABEL_ACID), v); }
    public void setBaseMolecularWeight(String v)   { setNumberInput(getInputByLabel(LABEL_BASE), v); }

    public String getTargetPHValue() {
        return getInputByLabel(LABEL_PH).getAttribute("value");
    }

    public void clickCalculate() {
        waitForClickable(CALCULATE_BTN).click();
        waitForStreamlitRerun();
    }

    public boolean isCalculateButtonVisible() {
        return !driver.findElements(CALCULATE_BTN).isEmpty();
    }

    public boolean areResultPanelsVisible() {
        return !driver.findElements(RESULT_PANELS).isEmpty();
    }

    public int getResultPanelCount() {
        return driver.findElements(RESULT_PANELS).size();
    }

    public List<WebElement> getResultValues() {
        return driver.findElements(RESULT_VALUES);
    }

    public boolean isDataFrameVisible() {
        return !driver.findElements(DATAFRAME_TABLE).isEmpty();
    }

    public boolean isDownloadButtonVisible() {
        return !driver.findElements(DOWNLOAD_CSV_BTN).isEmpty();
    }

    public boolean isWarningVisible() {
        return !driver.findElements(WARNING_BOX).isEmpty();
    }

    public String getFirstResultValue() {
        List<WebElement> vals = driver.findElements(RESULT_VALUES);
        return vals.isEmpty() ? "" : vals.get(0).getText();
    }
}
