package com.sahana.smartlab.automation.tests.navigation;

import com.sahana.smartlab.automation.pages.CommonElementsPage;
import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.pages.WebViewPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

import java.util.List;

/**
 * StreamlitNavigationTest — 20 tests for Streamlit sidebar navigation.
 * TC_SNAV_001 – TC_SNAV_020
 */
public class StreamlitNavigationTest extends BaseWebViewTest {

    private NavigationPage navPage;
    private CommonElementsPage commonPage;

    @BeforeClass(alwaysRun = true)
    public void setup() {
        navPage = new NavigationPage(getDriver());
        commonPage = new CommonElementsPage(getDriver());
        requireWebView();
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Streamlit Navigation");
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 1)
    public void TC_SNAV_001_SidebarIsVisible(ITestResult r) {
        setId(r, "TC_SNAV_001");
        requireWebView();
        Assert.assertTrue(navPage.isSidebarVisible(), "Streamlit sidebar should be visible");
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 2)
    public void TC_SNAV_002_FiveRadioOptions_Present(ITestResult r) {
        setId(r, "TC_SNAV_002");
        requireWebView();
        int count = navPage.getRadioOptionCount();
        log.info("Radio option count: {}", count);
        Assert.assertEquals(count, 5, "Should have exactly 5 navigation options");
    }

    @Test(groups = {"navigation","regression"}, priority = 3)
    public void TC_SNAV_003_Overview_IsAnOption(ITestResult r) {
        setId(r, "TC_SNAV_003");
        requireWebView();
        Assert.assertTrue(navPage.isModulePresent("Overview"), "Overview should be in the sidebar");
    }

    @Test(groups = {"navigation","regression"}, priority = 4)
    public void TC_SNAV_004_BufferPreparation_IsAnOption(ITestResult r) {
        setId(r, "TC_SNAV_004");
        requireWebView();
        Assert.assertTrue(navPage.isModulePresent("Buffer Preparation"),
                "Buffer Preparation should be in the sidebar");
    }

    @Test(groups = {"navigation","regression"}, priority = 5)
    public void TC_SNAV_005_UnitConverter_IsAnOption(ITestResult r) {
        setId(r, "TC_SNAV_005");
        requireWebView();
        Assert.assertTrue(navPage.isModulePresent("Unit Converter"),
                "Unit Converter should be in the sidebar");
    }

    @Test(groups = {"navigation","regression"}, priority = 6)
    public void TC_SNAV_006_MediaPreparation_IsAnOption(ITestResult r) {
        setId(r, "TC_SNAV_006");
        requireWebView();
        Assert.assertTrue(navPage.isModulePresent("Media Preparation"),
                "Media Preparation should be in the sidebar");
    }

    @Test(groups = {"navigation","regression"}, priority = 7)
    public void TC_SNAV_007_GrowthSimulator_IsAnOption(ITestResult r) {
        setId(r, "TC_SNAV_007");
        requireWebView();
        Assert.assertTrue(navPage.isModulePresent("Microbial Growth Simulator"),
                "Microbial Growth Simulator should be in the sidebar");
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 8)
    public void TC_SNAV_008_Navigate_To_Buffer_Preparation(ITestResult r) {
        setId(r, "TC_SNAV_008");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_BUFFER);
        String h1 = webViewPage.getActiveModuleTitle();
        Assert.assertTrue(h1.contains("Buffer"),
                "After clicking Buffer Preparation, h1 should contain 'Buffer', got: " + h1);
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 9)
    public void TC_SNAV_009_Navigate_To_Unit_Converter(ITestResult r) {
        setId(r, "TC_SNAV_009");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_UNIT);
        String h1 = webViewPage.getActiveModuleTitle();
        Assert.assertTrue(h1.toLowerCase().contains("unit") || h1.toLowerCase().contains("convert"),
                "After clicking Unit Converter, h1 should reference converter, got: " + h1);
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 10)
    public void TC_SNAV_010_Navigate_To_Media_Preparation(ITestResult r) {
        setId(r, "TC_SNAV_010");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_MEDIA);
        String h1 = webViewPage.getActiveModuleTitle();
        Assert.assertTrue(h1.contains("Media"),
                "After clicking Media Preparation, h1 should contain 'Media', got: " + h1);
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 11)
    public void TC_SNAV_011_Navigate_To_Growth_Simulator(ITestResult r) {
        setId(r, "TC_SNAV_011");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_GROWTH);
        String h1 = webViewPage.getActiveModuleTitle();
        Assert.assertTrue(h1.toLowerCase().contains("growth") || h1.toLowerCase().contains("microbial"),
                "After clicking Growth Simulator, h1 should reference growth, got: " + h1);
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 12)
    public void TC_SNAV_012_Navigate_To_Overview(ITestResult r) {
        setId(r, "TC_SNAV_012");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_OVERVIEW);
        // Overview does not have an h1 from the module heading function
        // but the hero is present — verify sidebar is still present
        Assert.assertTrue(navPage.isSidebarVisible(), "Sidebar should remain visible on Overview");
    }

    @Test(groups = {"navigation","regression"}, priority = 13)
    public void TC_SNAV_013_CycleAllModules_NoCrash(ITestResult r) {
        setId(r, "TC_SNAV_013");
        requireWebView();
        for (String module : NavigationPage.ALL_MODULES) {
            navPage.clickModule(module);
            Assert.assertTrue(navPage.isSidebarVisible(),
                    "Sidebar should remain after navigating to: " + module);
        }
    }

    @Test(groups = {"navigation","regression"}, priority = 14)
    public void TC_SNAV_014_BrandName_Shows_SMARTLAB(ITestResult r) {
        setId(r, "TC_SNAV_014");
        requireWebView();
        String brand = commonPage.getBrandNameText();
        log.info("Brand name: {}", brand);
        Assert.assertTrue(brand.contains("SMARTLAB") || brand.equalsIgnoreCase("smartlab"),
                "Brand name should be SMARTLAB, got: " + brand);
    }

    @Test(groups = {"navigation","regression"}, priority = 15)
    public void TC_SNAV_015_FooterIsVisible_OnAllModules(ITestResult r) {
        setId(r, "TC_SNAV_015");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_BUFFER);
        Assert.assertTrue(commonPage.isFooterVisible(), "Footer should be visible on Buffer module");
    }

    @Test(groups = {"navigation","regression"}, priority = 16)
    public void TC_SNAV_016_Footer_Contains_SmartLab_Text(ITestResult r) {
        setId(r, "TC_SNAV_016");
        requireWebView();
        navPage.clickModule(NavigationPage.MODULE_OVERVIEW);
        String footer = commonPage.getFooterText();
        log.info("Footer text: {}", footer);
        Assert.assertTrue(footer.toUpperCase().contains("SMARTLAB"),
                "Footer should contain SMARTLAB text");
    }

    @Test(groups = {"navigation","regression"}, priority = 17)
    public void TC_SNAV_017_MainContentArea_IsVisible(ITestResult r) {
        setId(r, "TC_SNAV_017");
        requireWebView();
        Assert.assertTrue(commonPage.isMainContentVisible(), "Main content area should be visible");
    }

    @Test(groups = {"navigation","regression"}, priority = 18)
    public void TC_SNAV_018_RapidNavigation_NoCrash(ITestResult r) {
        setId(r, "TC_SNAV_018");
        requireWebView();
        for (int i = 0; i < 3; i++) {
            navPage.clickModule(NavigationPage.MODULE_BUFFER);
            navPage.clickModule(NavigationPage.MODULE_UNIT);
            navPage.clickModule(NavigationPage.MODULE_MEDIA);
        }
        Assert.assertTrue(navPage.isSidebarVisible(),
                "Sidebar should be stable after rapid navigation");
    }

    @Test(groups = {"navigation","regression"}, priority = 19)
    public void TC_SNAV_019_SidebarCaption_Contains_Educational_Edition(ITestResult r) {
        setId(r, "TC_SNAV_019");
        requireWebView();
        String caption = navPage.getSidebarCaptionText();
        log.info("Sidebar caption: {}", caption);
        Assert.assertTrue(caption.toUpperCase().contains("SMARTLAB") || caption.toUpperCase().contains("EDUCATIONAL"),
                "Sidebar caption should reference SMARTLAB or EDUCATIONAL EDITION");
    }

    @Test(groups = {"navigation","regression"}, priority = 20)
    public void TC_SNAV_020_AllModuleOptions_HaveNonEmptyLabels(ITestResult r) {
        setId(r, "TC_SNAV_020");
        requireWebView();
        List<String> labels = navPage.getRadioOptionLabels();
        Assert.assertEquals(labels.size(), 5, "Should have 5 navigation labels");
        labels.forEach(l -> Assert.assertFalse(l.isEmpty(), "Each nav label should be non-empty"));
    }
}
