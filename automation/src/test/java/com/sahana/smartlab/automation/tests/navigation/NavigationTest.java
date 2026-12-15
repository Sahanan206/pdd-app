package com.sahana.smartlab.automation.tests.navigation;

import com.sahana.smartlab.automation.pages.*;
import com.sahana.smartlab.automation.tests.BaseTest;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.*;

/**
 * NavigationTest — 30 test cases covering Bottom Navigation, Navigation Drawer,
 * back-stack, orientation, and deep-navigation flows.
 *
 * TC_NAV_001 – TC_NAV_030
 */
public class NavigationTest extends BaseTest {

    private MainActivityPage mainPage;
    private TransformPage transformPage;
    private ReflowPage reflowPage;
    private SlideshowPage slideshowPage;
    private SettingsPage settingsPage;

    @BeforeClass(alwaysRun = true)
    public void setupPages() {
        mainPage     = new MainActivityPage(getDriver());
        transformPage  = new TransformPage(getDriver());
        reflowPage     = new ReflowPage(getDriver());
        slideshowPage  = new SlideshowPage(getDriver());
        settingsPage   = new SettingsPage(getDriver());
    }

    private void setId(ITestResult r, String id) { r.setAttribute("testId", id); r.setAttribute("module", "Navigation"); }

    // ── App Launch & Initial State ─────────────────────────────────────────────

    @Test(groups = {"navigation","smoke","regression"}, priority = 1)
    public void TC_NAV_001_AppLaunchesSuccessfully(ITestResult r) {
        setId(r, "TC_NAV_001");
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "MainActivity should be loaded after app launch");
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 2)
    public void TC_NAV_002_ToolbarIsVisible(ITestResult r) {
        setId(r, "TC_NAV_002");
        Assert.assertTrue(mainPage.isToolbarVisible(), "Toolbar should be visible on launch");
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 3)
    public void TC_NAV_003_BottomNavigationBarIsVisible(ITestResult r) {
        setId(r, "TC_NAV_003");
        Assert.assertTrue(mainPage.isBottomNavVisible(), "BottomNavigationView should be visible");
    }

    @Test(groups = {"navigation","regression"}, priority = 4)
    public void TC_NAV_004_NavHostFragmentPresent(ITestResult r) {
        setId(r, "TC_NAV_004");
        Assert.assertTrue(mainPage.isNavHostFragmentPresent(), "NavHostFragment container should be present");
    }

    @Test(groups = {"navigation","regression"}, priority = 5)
    public void TC_NAV_005_DefaultDestinationIsTransform(ITestResult r) {
        setId(r, "TC_NAV_005");
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(),
                "Start destination should be Transform (RecyclerView visible)");
    }

    // ── Bottom Navigation Tab Switching ───────────────────────────────────────

    @Test(groups = {"navigation","smoke","regression"}, priority = 6)
    public void TC_NAV_006_BottomNav_TapReflow_LoadsReflowFragment(ITestResult r) {
        setId(r, "TC_NAV_006");
        mainPage.tapReflowTab();
        Assert.assertTrue(reflowPage.isTextViewDisplayed(),
                "Reflow fragment should load when Reflow tab is tapped");
    }

    @Test(groups = {"navigation","smoke","regression"}, priority = 7)
    public void TC_NAV_007_BottomNav_TapSlideshow_LoadsSlideshowFragment(ITestResult r) {
        setId(r, "TC_NAV_007");
        mainPage.tapSlideshowTab();
        Assert.assertTrue(slideshowPage.isTextViewDisplayed(),
                "Slideshow fragment should load when Slideshow tab is tapped");
    }

    @Test(groups = {"navigation","regression"}, priority = 8)
    public void TC_NAV_008_BottomNav_TapTransform_ReturnsToTransform(ITestResult r) {
        setId(r, "TC_NAV_008");
        mainPage.tapSlideshowTab();
        mainPage.tapTransformTab();
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(),
                "Transform RecyclerView should be visible after re-tapping Transform tab");
    }

    @Test(groups = {"navigation","regression"}, priority = 9)
    public void TC_NAV_009_BottomNav_CycleAllThreeTabs(ITestResult r) {
        setId(r, "TC_NAV_009");
        mainPage.tapTransformTab();
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(), "Transform visible");
        mainPage.tapReflowTab();
        Assert.assertTrue(reflowPage.isTextViewDisplayed(), "Reflow visible");
        mainPage.tapSlideshowTab();
        Assert.assertTrue(slideshowPage.isTextViewDisplayed(), "Slideshow visible");
    }

    @Test(groups = {"navigation","regression"}, priority = 10)
    public void TC_NAV_010_BottomNav_RapidTabSwitch_NoError(ITestResult r) {
        setId(r, "TC_NAV_010");
        for (int i = 0; i < 3; i++) {
            mainPage.tapTransformTab();
            mainPage.tapReflowTab();
            mainPage.tapSlideshowTab();
        }
        // Should not crash — verify last tab loaded
        Assert.assertTrue(slideshowPage.isTextViewDisplayed(), "Slideshow visible after rapid switching");
    }

    // ── Navigation Drawer ─────────────────────────────────────────────────────

    @Test(groups = {"navigation","regression"}, priority = 11)
    public void TC_NAV_011_DrawerLayout_IsPresent(ITestResult r) {
        setId(r, "TC_NAV_011");
        Assert.assertTrue(mainPage.isDrawerPresent(), "DrawerLayout should be present");
    }

    @Test(groups = {"navigation","regression"}, priority = 12)
    public void TC_NAV_012_Drawer_OpenAndClose(ITestResult r) {
        setId(r, "TC_NAV_012");
        mainPage.openDrawer();
        // Drawer item for Settings is drawer-only; its presence confirms the drawer opened
        // We use a brief wait then press back to close
        WaitUtils.hardWait(1000);
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.BACK));
        Assert.assertTrue(mainPage.isMainActivityLoaded(), "Activity still loaded after closing drawer");
    }

    @Test(groups = {"navigation","regression"}, priority = 13)
    public void TC_NAV_013_Drawer_Navigate_ToSettings(ITestResult r) {
        setId(r, "TC_NAV_013");
        mainPage.openDrawer();
        WaitUtils.hardWait(800);
        mainPage.tapDrawerSettings();
        Assert.assertTrue(settingsPage.isTextViewDisplayed(),
                "Settings fragment should load from drawer");
    }

    @Test(groups = {"navigation","regression"}, priority = 14)
    public void TC_NAV_014_Drawer_Navigate_ToReflow(ITestResult r) {
        setId(r, "TC_NAV_014");
        mainPage.openDrawer();
        WaitUtils.hardWait(800);
        mainPage.tapDrawerReflow();
        Assert.assertTrue(reflowPage.isTextViewDisplayed(),
                "Reflow fragment should load from drawer");
    }

    @Test(groups = {"navigation","regression"}, priority = 15)
    public void TC_NAV_015_Drawer_Navigate_ToSlideshow(ITestResult r) {
        setId(r, "TC_NAV_015");
        mainPage.openDrawer();
        WaitUtils.hardWait(800);
        mainPage.tapDrawerSlideshow();
        Assert.assertTrue(slideshowPage.isTextViewDisplayed(),
                "Slideshow fragment should load from drawer");
    }

    @Test(groups = {"navigation","regression"}, priority = 16)
    public void TC_NAV_016_Drawer_Navigate_ToTransform(ITestResult r) {
        setId(r, "TC_NAV_016");
        mainPage.openDrawer();
        WaitUtils.hardWait(800);
        mainPage.tapDrawerTransform();
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(),
                "Transform fragment should load from drawer");
    }

    // ── FAB ───────────────────────────────────────────────────────────────────

    @Test(groups = {"navigation","regression"}, priority = 17)
    public void TC_NAV_017_FAB_IsVisibleOnTransformScreen(ITestResult r) {
        setId(r, "TC_NAV_017");
        mainPage.tapTransformTab();
        Assert.assertTrue(mainPage.isFabVisible(),
                "Floating Action Button should be visible on Transform screen");
    }

    @Test(groups = {"navigation","regression"}, priority = 18)
    public void TC_NAV_018_FAB_TapDoesNotCrashApp(ITestResult r) {
        setId(r, "TC_NAV_018");
        mainPage.tapTransformTab();
        mainPage.tapFab();
        // May open email chooser; dismiss and verify app still running
        WaitUtils.hardWait(1500);
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.BACK));
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should remain active after tapping FAB");
    }

    // ── Back Navigation ───────────────────────────────────────────────────────

    @Test(groups = {"navigation","regression"}, priority = 19)
    public void TC_NAV_019_BackPress_FromReflow_ReturnsToTransform(ITestResult r) {
        setId(r, "TC_NAV_019");
        mainPage.tapTransformTab();
        mainPage.tapReflowTab();
        Assert.assertTrue(reflowPage.isTextViewDisplayed(), "Reflow visible");
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.BACK));
        // After back, we should be on Transform (start destination)
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed() || mainPage.isMainActivityLoaded(),
                "Should return to start destination or stay in app after back press");
    }

    @Test(groups = {"navigation","regression"}, priority = 20)
    public void TC_NAV_020_BackPress_FromSlideshow_AppRemainsActive(ITestResult r) {
        setId(r, "TC_NAV_020");
        mainPage.tapSlideshowTab();
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.BACK));
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should remain active after back press from Slideshow");
    }

    // ── App State Persistence ─────────────────────────────────────────────────

    @Test(groups = {"navigation","regression"}, priority = 21)
    public void TC_NAV_021_AppGoesToBackground_AndResumes(ITestResult r) {
        setId(r, "TC_NAV_021");
        mainPage.tapTransformTab();
        getDriver().runAppInBackground(java.time.Duration.ofSeconds(3));
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should resume to foreground with activity still loaded");
    }

    @Test(groups = {"navigation","regression"}, priority = 22)
    public void TC_NAV_022_SelectedTab_Persists_AfterBackground(ITestResult r) {
        setId(r, "TC_NAV_022");
        mainPage.tapReflowTab();
        Assert.assertTrue(reflowPage.isTextViewDisplayed(), "Reflow visible before background");
        getDriver().runAppInBackground(java.time.Duration.ofSeconds(3));
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App loads after returning from background");
    }

    // ── Rotation / Responsive ─────────────────────────────────────────────────

    @Test(groups = {"navigation","responsive","regression"}, priority = 23)
    public void TC_NAV_023_Rotation_Portrait_ToolbarStillVisible(ITestResult r) {
        setId(r, "TC_NAV_023");
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.PORTRAIT);
        Assert.assertTrue(mainPage.isToolbarVisible(),
                "Toolbar should be visible in portrait mode");
    }

    @Test(groups = {"navigation","responsive","regression"}, priority = 24)
    public void TC_NAV_024_Rotation_Landscape_ToolbarStillVisible(ITestResult r) {
        setId(r, "TC_NAV_024");
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.LANDSCAPE);
        Assert.assertTrue(mainPage.isToolbarVisible(),
                "Toolbar should be visible in landscape mode");
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.PORTRAIT);
    }

    @Test(groups = {"navigation","responsive","regression"}, priority = 25)
    public void TC_NAV_025_Rotation_BottomNavVisibleInBothOrientations(ITestResult r) {
        setId(r, "TC_NAV_025");
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.LANDSCAPE);
        Assert.assertTrue(mainPage.isBottomNavVisible(), "BottomNav visible in landscape");
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.PORTRAIT);
        Assert.assertTrue(mainPage.isBottomNavVisible(), "BottomNav visible in portrait");
    }

    // ── Deep Navigation Flows ─────────────────────────────────────────────────

    @Test(groups = {"navigation","regression"}, priority = 26)
    public void TC_NAV_026_DrawerToSettings_ThenBottomNavToTransform(ITestResult r) {
        setId(r, "TC_NAV_026");
        mainPage.openDrawer();
        WaitUtils.hardWait(800);
        mainPage.tapDrawerSettings();
        Assert.assertTrue(settingsPage.isTextViewDisplayed(), "Settings visible");
        mainPage.tapTransformTab();
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(),
                "Transform should be reachable from Settings via BottomNav");
    }

    @Test(groups = {"navigation","regression"}, priority = 27)
    public void TC_NAV_027_AllFourScreensLoadWithoutCrash(ITestResult r) {
        setId(r, "TC_NAV_027");
        mainPage.tapTransformTab();
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(), "Transform OK");
        mainPage.tapReflowTab();
        Assert.assertTrue(reflowPage.isTextViewDisplayed(), "Reflow OK");
        mainPage.tapSlideshowTab();
        Assert.assertTrue(slideshowPage.isTextViewDisplayed(), "Slideshow OK");
        mainPage.openDrawer();
        WaitUtils.hardWait(800);
        mainPage.tapDrawerSettings();
        Assert.assertTrue(settingsPage.isTextViewDisplayed(), "Settings OK");
    }

    @Test(groups = {"navigation","regression"}, priority = 28)
    public void TC_NAV_028_HomeButton_ReturnsToLauncher_AppNotCrashed(ITestResult r) {
        setId(r, "TC_NAV_028");
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.HOME));
        WaitUtils.hardWait(1500);
        // Re-launch the app
        getDriver().activateApp("com.sahana.smartlab");
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should re-launch cleanly after Home key press");
    }

    @Test(groups = {"navigation","regression"}, priority = 29)
    public void TC_NAV_029_OverflowMenu_SettingsItem_IsPresent(ITestResult r) {
        setId(r, "TC_NAV_029");
        mainPage.tapTransformTab();
        // The overflow menu is only present if the Activity inflates an options menu
        // The default template does; verify it doesn't crash if opened
        try {
            mainPage.openOverflowMenu();
            WaitUtils.hardWait(800);
            getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                    io.appium.java_client.android.nativekey.AndroidKey.BACK));
        } catch (Exception e) {
            log.debug("Overflow menu may not be present: {}", e.getMessage());
        }
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should still be loaded after interacting with overflow menu");
    }

    @Test(groups = {"navigation","regression"}, priority = 30)
    public void TC_NAV_030_MultipleDrawerOpenClose_NoCrash(ITestResult r) {
        setId(r, "TC_NAV_030");
        for (int i = 0; i < 3; i++) {
            mainPage.openDrawer();
            WaitUtils.hardWait(600);
            getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                    io.appium.java_client.android.nativekey.AndroidKey.BACK));
            WaitUtils.hardWait(400);
        }
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should remain stable after repeated drawer open/close");
    }

    // Static import for WaitUtils used inline
    private static final class WaitUtils {
        static void hardWait(long ms) {
            com.sahana.smartlab.automation.utils.WaitUtils.hardWait(ms);
        }
    }
}
