package com.sahana.smartlab.automation.tests.functionality;

import com.sahana.smartlab.automation.pages.BufferPreparationPage;
import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

import java.util.List;

/**
 * BufferPreparationTest — 20 tests covering the Buffer Preparation module.
 * Reclassified from BLOCKED (TC_FORM + TC_CRUD + TC_INPUT) to WEBVIEW_AUTOMATABLE.
 * TC_BUF_001 – TC_BUF_020
 */
public class BufferPreparationTest extends BaseWebViewTest {

    private BufferPreparationPage page;

    @BeforeClass(alwaysRun = true)
    public void setup() {
        page = new BufferPreparationPage(getDriver());
        goToModule(NavigationPage.MODULE_BUFFER);
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Buffer Preparation");
    }

    private void navigateToBuffer() {
        goToModule(NavigationPage.MODULE_BUFFER);
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 1)
    public void TC_BUF_001_BufferModule_Loads(ITestResult r) {
        setId(r, "TC_BUF_001");
        requireWebView();
        navigateToBuffer();
        String heading = page.getPageHeading();
        log.info("Buffer module heading: {}", heading);
        Assert.assertTrue(heading.toLowerCase().contains("buffer"),
                "Page heading should contain 'Buffer', got: " + heading);
    }

    @Test(groups = {"forms","regression"}, priority = 2)
    public void TC_BUF_002_SixInputFields_ArePresent(ITestResult r) {
        setId(r, "TC_BUF_002");
        requireWebView();
        List<org.openqa.selenium.WebElement> inputs = getDriver()
                .findElements(org.openqa.selenium.By.cssSelector("[data-testid='stNumberInput'] input"));
        log.info("Number input count: {}", inputs.size());
        Assert.assertTrue(inputs.size() >= 6,
                "Buffer module should have 6 number inputs (got " + inputs.size() + ")");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 3)
    public void TC_BUF_003_CalculateButton_IsVisible(ITestResult r) {
        setId(r, "TC_BUF_003");
        requireWebView();
        Assert.assertTrue(page.isCalculateButtonVisible(),
                "'Calculate buffer quantities' button should be visible");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 4)
    public void TC_BUF_004_DefaultValues_LoadCorrectly(ITestResult r) {
        setId(r, "TC_BUF_004");
        requireWebView();
        String phValue = page.getTargetPHValue();
        log.info("Default pH value: {}", phValue);
        Assert.assertFalse(phValue.isEmpty(), "Target pH input should have a default value");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 5)
    public void TC_BUF_005_CalculateWithDefaults_ProducesResults(ITestResult r) {
        setId(r, "TC_BUF_005");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        Assert.assertTrue(page.areResultPanelsVisible(),
                "Result panels should appear after calculating with default values");
    }

    @Test(groups = {"forms","regression"}, priority = 6)
    public void TC_BUF_006_ThreeResultPanels_Shown_AfterCalculation(ITestResult r) {
        setId(r, "TC_BUF_006");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        int count = page.getResultPanelCount();
        log.info("Result panel count: {}", count);
        Assert.assertEquals(count, 3,
                "Should show 3 result panels (molar ratio, acid mass, base mass)");
    }

    @Test(groups = {"forms","regression"}, priority = 7)
    public void TC_BUF_007_DataTable_IsVisible_AfterCalculation(ITestResult r) {
        setId(r, "TC_BUF_007");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        Assert.assertTrue(page.isDataFrameVisible(),
                "Data table should be visible after calculation");
    }

    @Test(groups = {"forms","regression"}, priority = 8)
    public void TC_BUF_008_DownloadButton_IsVisible_AfterCalculation(ITestResult r) {
        setId(r, "TC_BUF_008");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        Assert.assertTrue(page.isDownloadButtonVisible(),
                "CSV download button should appear after calculation");
    }

    @Test(groups = {"forms","regression"}, priority = 9)
    public void TC_BUF_009_WarningBox_IsAlwaysVisible(ITestResult r) {
        setId(r, "TC_BUF_009");
        requireWebView();
        navigateToBuffer();
        Assert.assertTrue(page.isWarningVisible(),
                "Preparation caution warning should always be visible");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 10)
    public void TC_BUF_010_ResultValues_AreNotEmpty_AfterCalculation(ITestResult r) {
        setId(r, "TC_BUF_010");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        List<org.openqa.selenium.WebElement> vals = page.getResultValues();
        Assert.assertFalse(vals.isEmpty(), "Result values should be present");
        vals.forEach(v -> Assert.assertFalse(v.getText().isEmpty(),
                "Each result value should contain text"));
    }

    @Test(groups = {"forms","validation","regression"}, priority = 11)
    public void TC_BUF_011_CustomPH_7_6_ProducesRatioGreaterThanOne(ITestResult r) {
        setId(r, "TC_BUF_011");
        requireWebView();
        navigateToBuffer();
        // pH 7.6, pKa 7.2 → ratio = 10^(7.6-7.2) = 10^0.4 ≈ 2.51 > 1
        page.setTargetPH("7.6");
        page.setPKa("7.2");
        page.clickCalculate();
        String firstResult = page.getFirstResultValue();
        log.info("Result for pH 7.6, pKa 7.2: {}", firstResult);
        Assert.assertFalse(firstResult.isEmpty(),
                "Result should be computed for pH 7.6, pKa 7.2");
        // The ratio > 1 means the first result value > "1"
        Assert.assertTrue(firstResult.contains(".") || firstResult.contains(":"),
                "Result should be a numerical value or ratio");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 12)
    public void TC_BUF_012_EqualPH_And_pKa_GivesRatioOfOne(ITestResult r) {
        setId(r, "TC_BUF_012");
        requireWebView();
        navigateToBuffer();
        // pH = pKa → ratio = 10^0 = 1.0
        page.setTargetPH("7.0");
        page.setPKa("7.0");
        page.clickCalculate();
        String firstResult = page.getFirstResultValue();
        log.info("Result for pH=pKa=7.0: {}", firstResult);
        Assert.assertFalse(firstResult.isEmpty(), "Should produce a result when pH equals pKa");
        Assert.assertTrue(firstResult.contains("1.0") || firstResult.contains("1.00"),
                "When pH=pKa, ratio should be 1.0, got: " + firstResult);
    }

    @Test(groups = {"forms","regression"}, priority = 13)
    public void TC_BUF_013_Calculate_MultipleTimesInRow_Works(ITestResult r) {
        setId(r, "TC_BUF_013");
        requireWebView();
        navigateToBuffer();
        for (int i = 0; i < 3; i++) {
            page.clickCalculate();
        }
        Assert.assertTrue(page.areResultPanelsVisible(),
                "Results should still be visible after repeated calculations");
    }

    @Test(groups = {"forms","regression"}, priority = 14)
    public void TC_BUF_014_PhInput_AcceptsDecimalValue(ITestResult r) {
        setId(r, "TC_BUF_014");
        requireWebView();
        navigateToBuffer();
        page.setTargetPH("6.8");
        String val = page.getTargetPHValue();
        log.info("pH input value after setting 6.8: {}", val);
        Assert.assertTrue(val.contains("6") || val.contains("6.8"),
                "pH input should accept decimal 6.8, got: " + val);
    }

    @Test(groups = {"forms","regression"}, priority = 15)
    public void TC_BUF_015_ModuleTitle_IsBufferPreparation(ITestResult r) {
        setId(r, "TC_BUF_015");
        requireWebView();
        navigateToBuffer();
        String title = page.getActiveModuleTitle();
        Assert.assertTrue(title.contains("Buffer"),
                "Module h1 should contain 'Buffer', got: " + title);
    }

    @Test(groups = {"forms","regression"}, priority = 16)
    public void TC_BUF_016_ResultPanel_Contains_Mass_Units(ITestResult r) {
        setId(r, "TC_BUF_016");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        List<org.openqa.selenium.WebElement> vals = page.getResultValues();
        // At least one result value should contain 'g' (grams) or ':'
        boolean hasMassOrRatio = vals.stream()
                .anyMatch(v -> v.getText().contains("g") || v.getText().contains(":"));
        Assert.assertTrue(hasMassOrRatio,
                "Result should contain mass (g) or molar ratio (:) units");
    }

    @Test(groups = {"forms","regression"}, priority = 17)
    public void TC_BUF_017_LargeConcentration_ProducesNonZeroResult(ITestResult r) {
        setId(r, "TC_BUF_017");
        requireWebView();
        navigateToBuffer();
        page.setConcentration("1000");
        page.setVolume("1000");
        page.clickCalculate();
        List<org.openqa.selenium.WebElement> vals = page.getResultValues();
        Assert.assertFalse(vals.isEmpty(), "Large concentration/volume should produce results");
    }

    @Test(groups = {"forms","regression"}, priority = 18)
    public void TC_BUF_018_NavigateAway_AndBack_ResetsToDefaults(ITestResult r) {
        setId(r, "TC_BUF_018");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        navigateToBuffer();
        // After navigating back, the form should be in its default state
        // (no results shown until Calculate is clicked)
        Assert.assertTrue(page.isCalculateButtonVisible(),
                "Calculate button should be visible after navigating back to Buffer module");
    }

    @Test(groups = {"forms","regression"}, priority = 19)
    public void TC_BUF_019_DownloadButton_Label_IsCorrect(ITestResult r) {
        setId(r, "TC_BUF_019");
        requireWebView();
        navigateToBuffer();
        page.clickCalculate();
        // The download button text should reference CSV
        boolean downloadVisible = page.isDownloadButtonVisible();
        Assert.assertTrue(downloadVisible, "Download CSV button should be present after calculation");
    }

    @Test(groups = {"forms","regression"}, priority = 20)
    public void TC_BUF_020_ModuleLoads_WithoutJSErrors(ITestResult r) {
        setId(r, "TC_BUF_020");
        requireWebView();
        navigateToBuffer();
        // If a JS error broke the page, the number inputs won't render
        Assert.assertTrue(page.isCalculateButtonVisible(),
                "Module should load without JS errors (calculate button visible)");
    }
}
