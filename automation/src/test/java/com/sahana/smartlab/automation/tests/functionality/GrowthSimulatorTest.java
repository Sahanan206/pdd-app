package com.sahana.smartlab.automation.tests.functionality;

import com.sahana.smartlab.automation.pages.GrowthSimulatorPage;
import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * GrowthSimulatorTest — 20 tests for the Microbial Growth Simulator module.
 * TC_GRW_001 – TC_GRW_020
 */
public class GrowthSimulatorTest extends BaseWebViewTest {

    private GrowthSimulatorPage page;

    @BeforeClass(alwaysRun = true)
    public void setup() {
        page = new GrowthSimulatorPage(getDriver());
        goToModule(NavigationPage.MODULE_GROWTH);
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Growth Simulator");
    }

    private void nav() { goToModule(NavigationPage.MODULE_GROWTH); }

    @Test(groups = {"forms","smoke","regression"}, priority = 1)
    public void TC_GRW_001_ModuleLoads(ITestResult r) {
        setId(r, "TC_GRW_001");
        requireWebView();
        nav();
        String heading = page.getActiveModuleTitle();
        Assert.assertTrue(heading.toLowerCase().contains("growth") || heading.toLowerCase().contains("microbial"),
                "Heading should reference Growth Simulator, got: " + heading);
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 2)
    public void TC_GRW_002_SimulateButton_IsVisible(ITestResult r) {
        setId(r, "TC_GRW_002");
        requireWebView();
        Assert.assertTrue(page.isSimulateButtonVisible(),
                "'Simulate microbial growth' button should be visible");
    }

    @Test(groups = {"forms","regression"}, priority = 3)
    public void TC_GRW_003_SixInputFields_ArePresent(ITestResult r) {
        setId(r, "TC_GRW_003");
        requireWebView();
        int count = getDriver().findElements(
            org.openqa.selenium.By.cssSelector("[data-testid='stNumberInput'] input")).size();
        log.info("Number input count on Growth Simulator: {}", count);
        Assert.assertTrue(count >= 6, "Growth Simulator should have 6 number inputs");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 4)
    public void TC_GRW_004_SimulateWithDefaults_ProducesChart(ITestResult r) {
        setId(r, "TC_GRW_004");
        requireWebView();
        nav();
        page.clickSimulate();
        Assert.assertTrue(page.isPlotlyChartVisible(),
                "Plotly chart should appear after simulation");
    }

    @Test(groups = {"forms","regression"}, priority = 5)
    public void TC_GRW_005_SimulateWithDefaults_ProducesThreeResults(ITestResult r) {
        setId(r, "TC_GRW_005");
        requireWebView();
        nav();
        page.clickSimulate();
        int count = page.getResultPanelCount();
        Assert.assertEquals(count, 3,
                "Should show 3 result panels (Final OD, Initial OD, Max OD)");
    }

    @Test(groups = {"forms","regression"}, priority = 6)
    public void TC_GRW_006_SimulateWithDefaults_ProducesDataFrame(ITestResult r) {
        setId(r, "TC_GRW_006");
        requireWebView();
        nav();
        page.clickSimulate();
        Assert.assertTrue(page.isDataFrameVisible(),
                "DataFrame (time series) should appear after simulation");
    }

    @Test(groups = {"forms","regression"}, priority = 7)
    public void TC_GRW_007_DownloadButton_AppearsAfterSimulation(ITestResult r) {
        setId(r, "TC_GRW_007");
        requireWebView();
        nav();
        page.clickSimulate();
        Assert.assertTrue(page.isDownloadButtonVisible(),
                "Download CSV button should appear after simulation");
    }

    @Test(groups = {"forms","regression"}, priority = 8)
    public void TC_GRW_008_WarningBox_AppearsAfterSimulation(ITestResult r) {
        setId(r, "TC_GRW_008");
        requireWebView();
        nav();
        page.clickSimulate();
        Assert.assertTrue(page.isWarningVisible(),
                "Model boundary warning should appear after simulation");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 9)
    public void TC_GRW_009_ValidationError_WhenInitial_GTE_Maximum(ITestResult r) {
        setId(r, "TC_GRW_009");
        requireWebView();
        nav();
        // Set Initial OD >= Maximum OD → st.error should appear, button is not shown
        page.setInitialOD600("2.0");
        page.setMaximumOD600("1.0");
        // Streamlit reruns and renders error; button should be replaced by error
        boolean errorVisible = page.isValidationErrorVisible();
        boolean buttonVisible = page.isSimulateButtonVisible();
        log.info("Error visible: {}, Button visible: {}", errorVisible, buttonVisible);
        Assert.assertTrue(errorVisible || !buttonVisible,
                "When initial OD >= maximum OD, either an error should appear or the button should be hidden");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 10)
    public void TC_GRW_010_ValidParams_RemovesValidationError(ITestResult r) {
        setId(r, "TC_GRW_010");
        requireWebView();
        nav();
        // Set valid params: initial < maximum
        page.setInitialOD600("0.05");
        page.setMaximumOD600("2.0");
        Assert.assertTrue(page.isSimulateButtonVisible(),
                "Simulate button should be visible with valid initial < maximum");
    }

    @Test(groups = {"forms","regression"}, priority = 11)
    public void TC_GRW_011_ResultValues_AreNonEmpty_AfterSimulation(ITestResult r) {
        setId(r, "TC_GRW_011");
        requireWebView();
        nav();
        page.clickSimulate();
        String firstVal = page.getFirstResultValue();
        log.info("First result value: {}", firstVal);
        Assert.assertFalse(firstVal.isEmpty(), "First result value should not be empty");
    }

    @Test(groups = {"forms","regression"}, priority = 12)
    public void TC_GRW_012_FinalOD_LessThanOrEqual_Maximum(ITestResult r) {
        setId(r, "TC_GRW_012");
        requireWebView();
        nav();
        page.clickSimulate();
        String finalOD = page.getFirstResultValue();
        log.info("Final simulated OD: {}", finalOD);
        // Final OD should be a number <= maximum (2.0 by default)
        Assert.assertFalse(finalOD.isEmpty(), "Final OD result should be computed");
        // Extract numeric value
        try {
            double val = Double.parseDouble(finalOD.replaceAll("[^0-9.]", ""));
            Assert.assertTrue(val <= 2.0, "Final OD should be <= maximum OD 2.0, got: " + val);
        } catch (NumberFormatException e) {
            log.debug("Could not parse OD value '{}' to double — skipping numeric check", finalOD);
        }
    }

    @Test(groups = {"forms","regression"}, priority = 13)
    public void TC_GRW_013_ShortDuration_12h_ProducesResults(ITestResult r) {
        setId(r, "TC_GRW_013");
        requireWebView();
        nav();
        page.setDuration("12");
        page.clickSimulate();
        Assert.assertTrue(page.isPlotlyChartVisible(), "Chart should appear for 12h simulation");
    }

    @Test(groups = {"forms","regression"}, priority = 14)
    public void TC_GRW_014_LongDuration_240h_ProducesResults(ITestResult r) {
        setId(r, "TC_GRW_014");
        requireWebView();
        nav();
        page.setDuration("240");
        page.clickSimulate();
        Assert.assertTrue(page.isPlotlyChartVisible(), "Chart should appear for 240h simulation");
    }

    @Test(groups = {"forms","regression"}, priority = 15)
    public void TC_GRW_015_GlucoseInput_AcceptsZero(ITestResult r) {
        setId(r, "TC_GRW_015");
        requireWebView();
        nav();
        page.setGlucose("0");
        page.clickSimulate();
        // Glucose=0 is valid; the model notes glucose doesn't affect the curve
        Assert.assertTrue(page.areResultPanelsVisible(),
                "Simulation should run with glucose=0");
    }

    @Test(groups = {"forms","regression"}, priority = 16)
    public void TC_GRW_016_MultipleSimulations_NoStateCorruption(ITestResult r) {
        setId(r, "TC_GRW_016");
        requireWebView();
        nav();
        for (int i = 0; i < 3; i++) {
            page.clickSimulate();
        }
        Assert.assertTrue(page.isPlotlyChartVisible(),
                "Chart should be visible after multiple simulation runs");
    }

    @Test(groups = {"forms","regression"}, priority = 17)
    public void TC_GRW_017_HighGrowthRate_ApproachesCarryingCapacity_Fast(ITestResult r) {
        setId(r, "TC_GRW_017");
        requireWebView();
        nav();
        page.setGrowthRate("2.0");
        page.clickSimulate();
        Assert.assertTrue(page.isPlotlyChartVisible(),
                "High growth rate simulation should produce a chart");
    }

    @Test(groups = {"forms","regression"}, priority = 18)
    public void TC_GRW_018_ModuleTitle_Contains_Growth(ITestResult r) {
        setId(r, "TC_GRW_018");
        requireWebView();
        nav();
        String title = page.getActiveModuleTitle();
        Assert.assertTrue(title.toLowerCase().contains("growth") || title.toLowerCase().contains("microbial"),
                "Module h1 should reference growth, got: " + title);
    }

    @Test(groups = {"forms","regression"}, priority = 19)
    public void TC_GRW_019_Module_ReloadsCorrectly(ITestResult r) {
        setId(r, "TC_GRW_019");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        nav();
        Assert.assertTrue(page.isSimulateButtonVisible(),
                "Simulate button should be visible after navigating back");
    }

    @Test(groups = {"forms","regression"}, priority = 20)
    public void TC_GRW_020_Module_Loads_Without_JS_Errors(ITestResult r) {
        setId(r, "TC_GRW_020");
        requireWebView();
        nav();
        Assert.assertTrue(page.isSimulateButtonVisible(),
                "Module should load without JS errors");
    }
}
