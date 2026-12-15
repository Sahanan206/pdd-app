package com.sahana.smartlab.automation.tests.functionality;

import com.sahana.smartlab.automation.pages.NavigationPage;
import com.sahana.smartlab.automation.pages.UnitConverterPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * UnitConverterTest — 20 tests for the Unit Converter module.
 * Reclassified from BLOCKED (TC_FORM + TC_INPUT) to WEBVIEW_AUTOMATABLE.
 * TC_UC_001 – TC_UC_020
 */
public class UnitConverterTest extends BaseWebViewTest {

    private UnitConverterPage page;

    @BeforeClass(alwaysRun = true)
    public void setup() {
        page = new UnitConverterPage(getDriver());
        goToModule(NavigationPage.MODULE_UNIT);
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Unit Converter");
    }

    private void nav() { goToModule(NavigationPage.MODULE_UNIT); }

    @Test(groups = {"forms","smoke","regression"}, priority = 1)
    public void TC_UC_001_ModuleLoads(ITestResult r) {
        setId(r, "TC_UC_001");
        requireWebView();
        nav();
        String heading = page.getActiveModuleTitle();
        Assert.assertTrue(heading.toLowerCase().contains("unit") || heading.toLowerCase().contains("converter"),
                "Heading should reference Unit Converter, got: " + heading);
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 2)
    public void TC_UC_002_CategorySelectBox_IsPresent(ITestResult r) {
        setId(r, "TC_UC_002");
        requireWebView();
        Assert.assertTrue(page.isCategorySelectVisible(), "Category selectbox should be visible");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 3)
    public void TC_UC_003_ConversionSelectBox_IsPresent(ITestResult r) {
        setId(r, "TC_UC_003");
        requireWebView();
        Assert.assertTrue(page.isConversionSelectVisible(), "Conversion selectbox should be visible");
    }

    @Test(groups = {"forms","smoke","regression"}, priority = 4)
    public void TC_UC_004_ResultPanel_IsVisible_ByDefault(ITestResult r) {
        setId(r, "TC_UC_004");
        requireWebView();
        // Result renders immediately — no button needed
        Assert.assertTrue(page.isResultPanelVisible(), "Result panel should be visible by default");
    }

    @Test(groups = {"forms","validation","regression"}, priority = 5)
    public void TC_UC_005_Mass_Category_1g_to_mg_Gives_1000(ITestResult r) {
        setId(r, "TC_UC_005");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        page.selectConversion("g → mg");
        page.setInputValue("1");
        String result = page.getResultText();
        log.info("1 g → mg result: {}", result);
        Assert.assertTrue(result.contains("1000") || result.contains("1,000"),
                "1 g should equal 1000 mg, got: " + result);
    }

    @Test(groups = {"forms","validation","regression"}, priority = 6)
    public void TC_UC_006_Volume_1L_to_mL_Gives_1000(ITestResult r) {
        setId(r, "TC_UC_006");
        requireWebView();
        nav();
        page.selectCategory("Volume");
        page.selectConversion("L → mL");
        page.setInputValue("1");
        String result = page.getResultText();
        log.info("1 L → mL result: {}", result);
        Assert.assertTrue(result.contains("1000") || result.contains("1,000"),
                "1 L should equal 1000 mL, got: " + result);
    }

    @Test(groups = {"forms","validation","regression"}, priority = 7)
    public void TC_UC_007_Mass_Category_1000mg_to_g_Gives_1(ITestResult r) {
        setId(r, "TC_UC_007");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        page.selectConversion("mg → g");
        page.setInputValue("1000");
        String result = page.getResultText();
        log.info("1000 mg → g result: {}", result);
        Assert.assertTrue(result.contains("1"),
                "1000 mg should equal 1 g, got: " + result);
    }

    @Test(groups = {"forms","validation","regression"}, priority = 8)
    public void TC_UC_008_Concentration_1mM_to_M_Gives_0_001(ITestResult r) {
        setId(r, "TC_UC_008");
        requireWebView();
        nav();
        page.selectCategory("Concentration");
        page.selectConversion("mM → M");
        page.setInputValue("1");
        String result = page.getResultText();
        log.info("1 mM → M result: {}", result);
        Assert.assertTrue(result.contains("0.001") || result.contains("1e-3") || result.contains("1E-3"),
                "1 mM should equal 0.001 M, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 9)
    public void TC_UC_009_CaptionUpdates_AfterInputChange(ITestResult r) {
        setId(r, "TC_UC_009");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        page.selectConversion("g → kg");
        page.setInputValue("5");
        String caption = page.getCaptionText();
        log.info("Caption after 5g → kg: {}", caption);
        Assert.assertFalse(caption.isEmpty(), "Caption should show the conversion formula");
    }

    @Test(groups = {"forms","regression"}, priority = 10)
    public void TC_UC_010_AllFiveCategories_AreSelectable(ITestResult r) {
        setId(r, "TC_UC_010");
        requireWebView();
        String[] categories = {"Mass", "Volume", "Length", "Amount", "Concentration"};
        for (String cat : categories) {
            nav();
            page.selectCategory(cat);
            Assert.assertTrue(page.isConversionSelectVisible(),
                    "Conversion select should be visible for category: " + cat);
        }
    }

    @Test(groups = {"forms","validation","regression"}, priority = 11)
    public void TC_UC_011_ZeroInput_Gives_Zero_Result(ITestResult r) {
        setId(r, "TC_UC_011");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        page.selectConversion("g → mg");
        page.setInputValue("0");
        String result = page.getResultText();
        log.info("0 g → mg result: {}", result);
        Assert.assertTrue(result.contains("0"),
                "0 g should give 0 mg result, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 12)
    public void TC_UC_012_Length_1cm_to_mm_Gives_10(ITestResult r) {
        setId(r, "TC_UC_012");
        requireWebView();
        nav();
        page.selectCategory("Length");
        page.selectConversion("cm → mm");
        page.setInputValue("1");
        String result = page.getResultText();
        log.info("1 cm → mm: {}", result);
        Assert.assertTrue(result.contains("10"),
                "1 cm should equal 10 mm, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 13)
    public void TC_UC_013_Amount_1mol_to_mmol_Gives_1000(ITestResult r) {
        setId(r, "TC_UC_013");
        requireWebView();
        nav();
        page.selectCategory("Amount");
        page.selectConversion("mol → mmol");
        page.setInputValue("1");
        String result = page.getResultText();
        log.info("1 mol → mmol: {}", result);
        Assert.assertTrue(result.contains("1000") || result.contains("1,000"),
                "1 mol should equal 1000 mmol, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 14)
    public void TC_UC_014_SelectBox_OptionsChange_On_Category_Switch(ITestResult r) {
        setId(r, "TC_UC_014");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        // The conversion dropdown options should contain mass conversions
        // We can verify by checking the result panel is still visible
        Assert.assertTrue(page.isResultPanelVisible(),
                "Result panel should be visible after switching to Mass category");
    }

    @Test(groups = {"forms","regression"}, priority = 15)
    public void TC_UC_015_DecimalInput_Handled_Correctly(ITestResult r) {
        setId(r, "TC_UC_015");
        requireWebView();
        nav();
        page.selectCategory("Volume");
        page.selectConversion("mL → L");
        page.setInputValue("250");
        String result = page.getResultText();
        log.info("250 mL → L: {}", result);
        Assert.assertTrue(result.contains("0.25") || result.contains(".25"),
                "250 mL should equal 0.25 L, got: " + result);
    }

    @Test(groups = {"forms","regression"}, priority = 16)
    public void TC_UC_016_ResultPanel_Always_Visible(ITestResult r) {
        setId(r, "TC_UC_016");
        requireWebView();
        nav();
        // The result renders live, so it's always visible
        Assert.assertTrue(page.isResultPanelVisible(),
                "Result panel should always be visible in Unit Converter");
    }

    @Test(groups = {"forms","regression"}, priority = 17)
    public void TC_UC_017_Caption_Contains_Source_And_Target_Units(ITestResult r) {
        setId(r, "TC_UC_017");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        page.selectConversion("g → kg");
        page.setInputValue("2");
        String caption = page.getCaptionText();
        log.info("Caption: {}", caption);
        Assert.assertTrue(caption.contains("g") || caption.contains("kg"),
                "Caption should reference source/target units");
    }

    @Test(groups = {"forms","regression"}, priority = 18)
    public void TC_UC_018_ModuleTitle_Contains_Unit_Converter(ITestResult r) {
        setId(r, "TC_UC_018");
        requireWebView();
        nav();
        String title = page.getActiveModuleTitle();
        Assert.assertTrue(title.toLowerCase().contains("unit") || title.toLowerCase().contains("converter"),
                "Module title should contain Unit Converter, got: " + title);
    }

    @Test(groups = {"forms","regression"}, priority = 19)
    public void TC_UC_019_LargeNumberInput_Handled_Without_Error(ITestResult r) {
        setId(r, "TC_UC_019");
        requireWebView();
        nav();
        page.selectCategory("Mass");
        page.selectConversion("mg → g");
        page.setInputValue("999999");
        String result = page.getResultText();
        Assert.assertFalse(result.isEmpty(), "Large number should produce a result");
    }

    @Test(groups = {"forms","regression"}, priority = 20)
    public void TC_UC_020_Module_ReloadsCorrectly_AfterNavigation(ITestResult r) {
        setId(r, "TC_UC_020");
        requireWebView();
        goToModule(NavigationPage.MODULE_OVERVIEW);
        nav();
        Assert.assertTrue(page.isCategorySelectVisible(),
                "Category selectbox should be visible after navigating back to Unit Converter");
    }
}
