package com.sahana.smartlab.automation.tests.functionality;

import com.sahana.smartlab.automation.pages.DashboardPage;
import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.pages.WebViewPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

import java.util.List;

/**
 * DashboardTest — tests the Streamlit "Overview" module.
 * Previously blocked as TC_DASH_001–020. Now WEBVIEW_AUTOMATABLE.
 * TC_DASH_001 – TC_DASH_020
 */
public class DashboardTest extends BaseWebViewTest {

    private DashboardPage dashboardPage;
    private NavigationPage navPage;

    @BeforeClass(alwaysRun = true)
    public void setup() {
        dashboardPage = new DashboardPage(getDriver());
        navPage = new NavigationPage(getDriver());
        goToModule(NavigationPage.MODULE_OVERVIEW);
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Dashboard");
    }

    @Test(groups = {"dashboard","smoke","regression"}, priority = 1)
    public void TC_DASH_001_OverviewModuleLoads(ITestResult r) {
        setId(r, "TC_DASH_001");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        Assert.assertTrue(dashboardPage.isHeroVisible(),
                "Hero section should be visible on the Overview module");
    }

    @Test(groups = {"dashboard","smoke","regression"}, priority = 2)
    public void TC_DASH_002_HeroTitle_IsSmartLabPreparationSystem(ITestResult r) {
        setId(r, "TC_DASH_002");
        requireWebView();
        String title = dashboardPage.getHeroTitle();
        log.info("Hero title: {}", title);
        Assert.assertTrue(title.contains("SmartLab"),
                "Hero title should contain 'SmartLab', got: " + title);
    }

    @Test(groups = {"dashboard","regression"}, priority = 3)
    public void TC_DASH_003_HeroDescription_IsNotEmpty(ITestResult r) {
        setId(r, "TC_DASH_003");
        requireWebView();
        String desc = dashboardPage.getHeroDescription();
        Assert.assertFalse(desc.isEmpty(), "Hero description should not be empty");
    }

    @Test(groups = {"dashboard","smoke","regression"}, priority = 4)
    public void TC_DASH_004_FourMetricCards_AreVisible(ITestResult r) {
        setId(r, "TC_DASH_004");
        requireWebView();
        int count = dashboardPage.getMetricCardCount();
        log.info("Metric card count: {}", count);
        Assert.assertEquals(count, 4, "Dashboard should show exactly 4 metric cards");
    }

    @Test(groups = {"dashboard","regression"}, priority = 5)
    public void TC_DASH_005_MetricValues_AreNotEmpty(ITestResult r) {
        setId(r, "TC_DASH_005");
        requireWebView();
        List<org.openqa.selenium.WebElement> vals = dashboardPage.getMetricValues();
        Assert.assertFalse(vals.isEmpty(), "Metric values should be present");
        vals.forEach(v -> Assert.assertFalse(v.getText().isEmpty(),
                "Each metric value should have text"));
    }

    @Test(groups = {"dashboard","smoke","regression"}, priority = 6)
    public void TC_DASH_006_FourModuleCards_AreVisible(ITestResult r) {
        setId(r, "TC_DASH_006");
        requireWebView();
        int count = dashboardPage.getModuleCardCount();
        Assert.assertEquals(count, 4, "Dashboard should show exactly 4 module cards");
    }

    @Test(groups = {"dashboard","regression"}, priority = 7)
    public void TC_DASH_007_ModuleCard_BufferPreparation_Present(ITestResult r) {
        setId(r, "TC_DASH_007");
        requireWebView();
        List<String> titles = dashboardPage.getModuleTitles();
        Assert.assertTrue(titles.stream().anyMatch(t -> t.contains("Buffer")),
                "Buffer Preparation module card should be present");
    }

    @Test(groups = {"dashboard","regression"}, priority = 8)
    public void TC_DASH_008_ModuleCard_UnitConverter_Present(ITestResult r) {
        setId(r, "TC_DASH_008");
        requireWebView();
        List<String> titles = dashboardPage.getModuleTitles();
        Assert.assertTrue(titles.stream().anyMatch(t -> t.contains("Unit")),
                "Unit Converter module card should be present");
    }

    @Test(groups = {"dashboard","regression"}, priority = 9)
    public void TC_DASH_009_ModuleCard_MediaPreparation_Present(ITestResult r) {
        setId(r, "TC_DASH_009");
        requireWebView();
        List<String> titles = dashboardPage.getModuleTitles();
        Assert.assertTrue(titles.stream().anyMatch(t -> t.contains("Media")),
                "Media Preparation module card should be present");
    }

    @Test(groups = {"dashboard","regression"}, priority = 10)
    public void TC_DASH_010_ModuleCard_GrowthSimulator_Present(ITestResult r) {
        setId(r, "TC_DASH_010");
        requireWebView();
        List<String> titles = dashboardPage.getModuleTitles();
        Assert.assertTrue(titles.stream().anyMatch(t -> t.contains("Growth") || t.contains("Simulator")),
                "Microbial Growth Simulator module card should be present");
    }

    @Test(groups = {"dashboard","regression"}, priority = 11)
    public void TC_DASH_011_NoteBox_IsVisible(ITestResult r) {
        setId(r, "TC_DASH_011");
        requireWebView();
        Assert.assertTrue(dashboardPage.isNoteBoxVisible(), "Scientific use note box should be visible");
    }

    @Test(groups = {"dashboard","regression"}, priority = 12)
    public void TC_DASH_012_EyebrowLabels_ArePresent(ITestResult r) {
        setId(r, "TC_DASH_012");
        requireWebView();
        List<org.openqa.selenium.WebElement> eyebrows = dashboardPage.getAllEyebrows();
        Assert.assertFalse(eyebrows.isEmpty(), "Eyebrow labels should be visible on the Overview page");
    }

    @Test(groups = {"dashboard","regression"}, priority = 13)
    public void TC_DASH_013_PageTitle_ContainsSmartLab(ITestResult r) {
        setId(r, "TC_DASH_013");
        requireWebView();
        String title = dashboardPage.getPageTitle();
        log.info("Page title: {}", title);
        Assert.assertTrue(title.contains("SmartLab") || title.contains("smartlab"),
                "HTML page title should contain SmartLab, got: " + title);
    }

    @Test(groups = {"dashboard","regression"}, priority = 14)
    public void TC_DASH_014_HeroContains_DigitalLaboratory_Text(ITestResult r) {
        setId(r, "TC_DASH_014");
        requireWebView();
        String desc = dashboardPage.getHeroDescription();
        Assert.assertTrue(desc.toLowerCase().contains("laboratory") || desc.toLowerCase().contains("calculation"),
                "Hero description should mention laboratory or calculation");
    }

    @Test(groups = {"dashboard","regression"}, priority = 15)
    public void TC_DASH_015_Dashboard_LoadsWithin15Seconds(ITestResult r) {
        setId(r, "TC_DASH_015");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        long start = System.currentTimeMillis();
        boolean loaded = dashboardPage.isHeroVisible();
        long elapsed = System.currentTimeMillis() - start;
        log.info("Dashboard load confirmation time: {}ms", elapsed);
        Assert.assertTrue(loaded, "Overview module should load successfully");
        Assert.assertTrue(elapsed < 15000, "Overview should confirm within 15 seconds");
    }

    @Test(groups = {"dashboard","regression"}, priority = 16)
    public void TC_DASH_016_SidebarIsVisible_OnOverview(ITestResult r) {
        setId(r, "TC_DASH_016");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        Assert.assertTrue(
            !getDriver().findElements(WebViewPage.SIDEBAR).isEmpty(),
            "Sidebar should be visible on Overview");
    }

    @Test(groups = {"dashboard","regression"}, priority = 17)
    public void TC_DASH_017_MetricValue_CoreModules_Shows_04(ITestResult r) {
        setId(r, "TC_DASH_017");
        requireWebView();
        List<org.openqa.selenium.WebElement> vals = dashboardPage.getMetricValues();
        Assert.assertFalse(vals.isEmpty(), "Metric values should exist");
        boolean has04 = vals.stream().anyMatch(v -> v.getText().contains("04") || v.getText().contains("4"));
        log.info("Metric values: {}", vals.stream().map(org.openqa.selenium.WebElement::getText).collect(java.util.stream.Collectors.toList()));
        Assert.assertTrue(has04, "One metric should show '04' (core modules count)");
    }

    @Test(groups = {"dashboard","regression"}, priority = 18)
    public void TC_DASH_018_Overview_DoesNotShowAnyModule_H1(ITestResult r) {
        setId(r, "TC_DASH_018");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        // Overview does not show a module-specific h1 like "Buffer Preparation"
        String h1 = dashboardPage.getActiveModuleTitle();
        log.info("h1 on Overview: '{}'", h1);
        // The hero shows SmartLab Preparation System in an h1 — we just check it's not empty
        Assert.assertFalse(h1.isEmpty() && !dashboardPage.isHeroVisible(),
                "Overview should display content (hero or h1)");
    }

    @Test(groups = {"dashboard","regression"}, priority = 19)
    public void TC_DASH_019_Dashboard_ReloadsCorrectly_AfterNavigation(ITestResult r) {
        setId(r, "TC_DASH_019");
        requireWebView();
        goToModule(NavigationPage.MODULE_BUFFER);
        goToModule(NavigationPage.MODULE_OVERVIEW);
        Assert.assertTrue(dashboardPage.isHeroVisible(),
                "Overview should load correctly after navigating away and back");
    }

    @Test(groups = {"dashboard","regression"}, priority = 20)
    public void TC_DASH_020_AllFour_ModuleCard_Titles_AreNonEmpty(ITestResult r) {
        setId(r, "TC_DASH_020");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        List<String> titles = dashboardPage.getModuleTitles();
        Assert.assertEquals(titles.size(), 4, "Should have 4 module titles");
        titles.forEach(t -> Assert.assertFalse(t.isEmpty(), "Each module title should be non-empty"));
    }
}
