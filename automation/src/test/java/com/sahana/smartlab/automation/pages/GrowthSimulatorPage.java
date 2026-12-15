package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

/**
 * GrowthSimulatorPage — Streamlit "Microbial Growth Simulator" module.
 *
 * Inputs:
 *   - st.number_input "Initial OD600" (default 0.05)
 *   - st.number_input "Maximum OD600 (carrying capacity)" (default 2.0)
 *   - st.number_input "Specific growth rate (per hour)" (default 0.5)
 *   - st.number_input "Simulation duration (hours)" (default 24)
 *   - st.number_input "Time interval (hours)" (default 1.0)
 *   - st.number_input "Glucose input (g/L)" (default 10.0)
 *
 * Validation: st.error shown when initial >= maximum
 * Button: "Simulate microbial growth"
 *
 * Post-click outputs:
 *   - 3 result-panel divs (Final OD600, Initial OD600, Maximum OD600)
 *   - Plotly chart
 *   - st.dataframe
 *   - st.download_button "Download simulation CSV"
 *   - Warning box
 */
public class GrowthSimulatorPage extends WebViewPage {

    private static final By SIMULATE_BTN   = By.xpath("//button[normalize-space()='Simulate microbial growth']");
    private static final By RESULT_PANELS  = By.className("result-panel");
    private static final By RESULT_VALUES  = By.className("result-value");
    private static final By PLOTLY_CHART   = By.cssSelector("[data-testid='stPlotlyChart']");
    private static final By DATAFRAME      = By.cssSelector("[data-testid='stDataFrame']");
    private static final By DOWNLOAD_BTN   = By.xpath("//span[contains(text(),'Download simulation CSV')]/..");
    private static final By WARNING_BOX    = By.className("warning");
    private static final By ERROR_ALERT    = By.cssSelector("[data-testid='stAlert']");

    private WebElement getInputByLabel(String partial) {
        return waitForElement(By.xpath(
            "//div[@data-testid='stNumberInput'][.//label[contains(text(),'" + partial + "')]]//input"
        ));
    }

    public GrowthSimulatorPage(AndroidDriver driver) {
        super(driver);
    }

    public void setInitialOD600(String value)   { setNumberInput(getInputByLabel("Initial OD600"), value); }
    public void setMaximumOD600(String value)   { setNumberInput(getInputByLabel("Maximum OD600"), value); }
    public void setGrowthRate(String value)     { setNumberInput(getInputByLabel("growth rate"), value); }
    public void setDuration(String value)       { setNumberInput(getInputByLabel("duration"), value); }
    public void setTimeInterval(String value)   { setNumberInput(getInputByLabel("interval"), value); }
    public void setGlucose(String value)        { setNumberInput(getInputByLabel("Glucose"), value); }

    public void clickSimulate() {
        waitForClickable(SIMULATE_BTN).click();
        waitForStreamlitRerun();
    }

    public boolean isSimulateButtonVisible() {
        return !driver.findElements(SIMULATE_BTN).isEmpty();
    }

    public boolean isSimulateButtonEnabled() {
        return !driver.findElements(SIMULATE_BTN).isEmpty()
                && driver.findElement(SIMULATE_BTN).isEnabled();
    }

    public boolean areResultPanelsVisible() {
        return !driver.findElements(RESULT_PANELS).isEmpty();
    }

    public int getResultPanelCount() {
        return driver.findElements(RESULT_PANELS).size();
    }

    public boolean isPlotlyChartVisible() {
        return !driver.findElements(PLOTLY_CHART).isEmpty();
    }

    public boolean isDataFrameVisible() {
        return !driver.findElements(DATAFRAME).isEmpty();
    }

    public boolean isDownloadButtonVisible() {
        return !driver.findElements(DOWNLOAD_BTN).isEmpty();
    }

    public boolean isWarningVisible() {
        return !driver.findElements(WARNING_BOX).isEmpty();
    }

    public boolean isValidationErrorVisible() {
        return !driver.findElements(ERROR_ALERT).isEmpty();
    }

    public String getFirstResultValue() {
        java.util.List<WebElement> vals = driver.findElements(RESULT_VALUES);
        return vals.isEmpty() ? "" : vals.get(0).getText();
    }
}
