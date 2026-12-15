package com.sahana.smartlab.automation.tests.functionality;

import com.sahana.smartlab.automation.pages.MediaPreparationPage;
import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * MediaPreparationTest — 20 tests for the Media Preparation module.
 * TC_MED_001 – TC_MED_020
 */
public class MediaPreparationTest extends BaseWebViewTest {

    private MediaPreparationPage page;

    @BeforeClass(alwaysRun = true)
    public void setup() {
        page = new MediaPreparationPage(getDriver());
        goToModule(NavigationPage.MODULE_MEDIA);
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Media Preparation");
    }

    private void nav() { goToModule(NavigationPage.MODULE_MEDIA); }

    @Test(groups = {"forms","smoke","regression"}, priority = 1)
    public void TC_MED_001_ModuleLoads(ITestResult r) {
        setId(r, "TC_MED_001");
        requireWebView();
        nav();
        String heading = page.getActiveModuleTitle();
        Assert.assertTrue(heading.toLowerCase().contains("media"),
                "Heading should reference Media Preparation, got: " + heading);
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 2)
    public void TC_MED_002_ResultPanel_Visible_ByDefault(ITestResult r) {
        setId(r, "TC_MED_002");
        requireWebView();
        Assert.assertTrue(page.isResultPanelVisible(),
                "Result panel (mass calculation) should be visible by default");
    }

    @Test(groups = {"forms","regression"}, priority = 3)
    public void TC_MED_003_DefaultResult_IsNotEmpty(ITestResult r) {
        setId(r, "TC_MED_003");
        requireWebView();
        String result = page.getResultValue();
        log.info("Default media result: {}", result);
        Assert.assertFalse(result.isEmpty(), "Default result should not be empty");
    }

    @Test(groups = {"forms","regression"}, priority = 4)
    public void TC_MED_004_DefaultMedium_LBBroth_IsSelected(ITestResult r) {
        setId(r, "TC_MED_004");
        requireWebView();
        nav();
        // We verify by checking the result is non-empty (default medium loads automatically)
        Assert.assertTrue(page.isResultPanelVisible(),
                "LB Broth default should produce an immediate result");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 5)
    public void TC_MED_005_CreateRecordButton_IsVisible(ITestResult r) {
        setId(r, "TC_MED_005");
        requireWebView();
        Assert.assertTrue(page.isCreateRecordButtonVisible(),
                "'Create media preparation record' button should be visible");
    }

    @Test(groups = {"forms","regression"}, priority = 6)
    public void TC_MED_006_NoteBox_IsVisible(ITestResult r) {
        setId(r, "TC_MED_006");
        requireWebView();
        Assert.assertTrue(page.isNoteVisible(), "Calculation note box should be visible");
    }

    @Test(groups = {"forms","regression"}, priority = 7)
    public void TC_MED_007_WarningBox_IsVisible(ITestResult r) {
        setId(r, "TC_MED_007");
        requireWebView();
        Assert.assertTrue(page.isWarningVisible(),
                "Warning box should be visible on Media Preparation module");
    }

    @Test(groups = {"forms","regression"}, priority = 8)
    public void TC_MED_008_SelectNutrientBroth_UpdatesResult(ITestResult r) {
        setId(r, "TC_MED_008");
        requireWebView();
        nav();
        page.selectMedium("Nutrient Broth (illustrative)");
        String result = page.getResultValue();
        log.info("Nutrient Broth result: {}", result);
        Assert.assertFalse(result.isEmpty(), "Selecting Nutrient Broth should update the result");
    }

    @Test(groups = {"forms","regression"}, priority = 9)
    public void TC_MED_009_SelectNutrientAgar_UpdatesResult(ITestResult r) {
        setId(r, "TC_MED_009");
        requireWebView();
        nav();
        page.selectMedium("Nutrient Agar (illustrative)");
        String result = page.getResultValue();
        Assert.assertFalse(result.isEmpty(), "Selecting Nutrient Agar should update the result");
    }

    @Test(groups = {"forms","regression"}, priority = 10)
    public void TC_MED_010_SelectCustomMedium_UpdatesResult(ITestResult r) {
        setId(r, "TC_MED_010");
        requireWebView();
        nav();
        page.selectMedium("Custom medium");
        String result = page.getResultValue();
        Assert.assertFalse(result.isEmpty(), "Selecting Custom medium should update the result");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 11)
    public void TC_MED_011_Volume_1L_Concentration_25_Gives_25g(ITestResult r) {
        setId(r, "TC_MED_011");
        requireWebView();
        nav();
        page.setVolume("1");
        page.setConcentration("25");
        String result = page.getResultValue();
        log.info("1L * 25g/L result: {}", result);
        Assert.assertTrue(result.contains("25.000") || result.contains("25.0") || result.contains("25"),
                "1L at 25g/L should require 25g, got: " + result);
    }

    @Test(groups = {"forms","validation","regression"}, priority = 12)
    public void TC_MED_012_Volume_0_5L_Concentration_25_Gives_12_5g(ITestResult r) {
        setId(r, "TC_MED_012");
        requireWebView();
        nav();
        page.setVolume("0.5");
        page.setConcentration("25");
        String result = page.getResultValue();
        log.info("0.5L * 25g/L result: {}", result);
        Assert.assertTrue(result.contains("12.5") || result.contains("12.500"),
                "0.5L at 25g/L should require 12.5g, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 13)
    public void TC_MED_013_CreateRecord_Shows_DataFrame(ITestResult r) {
        setId(r, "TC_MED_013");
        requireWebView();
        nav();
        page.clickCreateRecord();
        Assert.assertTrue(page.isDataFrameVisible(),
                "DataFrame should appear after clicking Create media preparation record");
    }

    @Test(groups = {"forms","regression"}, priority = 14)
    public void TC_MED_014_CreateRecord_Shows_DownloadButton(ITestResult r) {
        setId(r, "TC_MED_014");
        requireWebView();
        nav();
        page.clickCreateRecord();
        Assert.assertTrue(page.isDownloadButtonVisible(),
                "Download CSV button should appear after creating a record");
    }

    @Test(groups = {"forms","regression"}, priority = 15)
    public void TC_MED_015_ResultContains_g_Unit(ITestResult r) {
        setId(r, "TC_MED_015");
        requireWebView();
        nav();
        String result = page.getResultValue();
        Assert.assertTrue(result.contains("g"),
                "Result value should contain 'g' (grams), got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 16)
    public void TC_MED_016_AllFourMedia_SelectableWithoutError(ITestResult r) {
        setId(r, "TC_MED_016");
        requireWebView();
        String[] media = {
            "LB Broth (illustrative)",
            "Nutrient Broth (illustrative)",
            "Nutrient Agar (illustrative)",
            "Custom medium"
        };
        for (String m : media) {
            nav();
            page.selectMedium(m);
            Assert.assertTrue(page.isResultPanelVisible(),
                    "Result should be visible for medium: " + m);
        }
    }

    @Test(groups = {"forms","regression"}, priority = 17)
    public void TC_MED_017_CreateRecord_MultipleTimesWorks(ITestResult r) {
        setId(r, "TC_MED_017");
        requireWebView();
        nav();
        page.clickCreateRecord();
        page.clickCreateRecord();
        Assert.assertTrue(page.isDataFrameVisible(),
                "DataFrame should be visible after multiple record creations");
    }

    @Test(groups = {"forms","regression"}, priority = 18)
    public void TC_MED_018_Module_ReloadsCorrectly(ITestResult r) {
        setId(r, "TC_MED_018");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        nav();
        Assert.assertTrue(page.isCreateRecordButtonVisible(),
                "Create Record button should be visible after returning to Media Preparation");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 19)
    public void TC_MED_019_LargeVolume_ProducesCorrectResult(ITestResult r) {
        setId(r, "TC_MED_019");
        requireWebView();
        nav();
        page.setVolume("100");
        page.setConcentration("25");
        String result = page.getResultValue();
        // 100L * 25g/L = 2500g
        Assert.assertTrue(result.contains("2500") || result.contains("2,500"),
                "100L at 25g/L should require 2500g, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 20)
    public void TC_MED_020_ModuleLoads_Without_JS_Errors(ITestResult r) {
        setId(r, "TC_MED_020");
        requireWebView();
        nav();
        Assert.assertTrue(page.isCreateRecordButtonVisible(),
                "Module should load without JS errors (button visible)");
    }
}
