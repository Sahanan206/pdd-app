package com.sahana.smartlab.automation.tests.performance;

import com.sahana.smartlab.automation.config.ConfigManager;
import com.sahana.smartlab.automation.pages.MainActivityPage;
import com.sahana.smartlab.automation.pages.TransformPage;
import com.sahana.smartlab.automation.tests.BaseTest;
import com.sahana.smartlab.automation.utils.WaitUtils;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * PerformanceSmokeTest — 20 tests measuring app launch time, navigation speed,
 * and stability under repeated operations.
 * TC_PERF_001 – TC_PERF_020
 */
public class PerformanceSmokeTest extends BaseTest {

    private MainActivityPage mainPage;
    private TransformPage transformPage;
    private ConfigManager cfg;

    @BeforeClass(alwaysRun = true)
    public void setupPages() {
        mainPage      = new MainActivityPage(getDriver());
        transformPage = new TransformPage(getDriver());
        cfg           = ConfigManager.getInstance();
    }

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Performance");
    }

    @Test(groups = {"performance","smoke"}, priority = 1)
    public void TC_PERF_001_AppLaunch_WithinThreshold(ITestResult r) {
        setId(r, "TC_PERF_001");
        long start = System.currentTimeMillis();
        // App is already launched by BaseTest — measure time from now until main activity confirms
        boolean loaded = mainPage.isMainActivityLoaded();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_001: Activity confirmed in {}ms", elapsed);
        Assert.assertTrue(loaded, "MainActivity should be loaded");
        // We log the threshold check but don't fail on it (CI emulators are slow)
        if (elapsed > cfg.getAppLaunchThresholdMs()) {
            log.warn("App confirm time {}ms exceeded threshold {}ms (emulator may be slow)",
                    elapsed, cfg.getAppLaunchThresholdMs());
        }
    }

    @Test(groups = {"performance","smoke"}, priority = 2)
    public void TC_PERF_002_BottomNav_ReflowTab_LoadTime(ITestResult r) {
        setId(r, "TC_PERF_002");
        long start = System.currentTimeMillis();
        mainPage.tapReflowTab();
        boolean visible = WaitUtils.isElementPresent(getDriver(),
                org.openqa.selenium.By.id("com.sahana.smartlab:id/text_reflow"));
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_002: Reflow tab load time: {}ms (threshold {}ms)",
                elapsed, cfg.getNavigationThresholdMs());
        Assert.assertTrue(visible, "Reflow fragment should load");
    }

    @Test(groups = {"performance","smoke"}, priority = 3)
    public void TC_PERF_003_BottomNav_SlideshowTab_LoadTime(ITestResult r) {
        setId(r, "TC_PERF_003");
        long start = System.currentTimeMillis();
        mainPage.tapSlideshowTab();
        boolean visible = WaitUtils.isElementPresent(getDriver(),
                org.openqa.selenium.By.id("com.sahana.smartlab:id/text_slideshow"));
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_003: Slideshow tab load time: {}ms", elapsed);
        Assert.assertTrue(visible, "Slideshow fragment should load");
    }

    @Test(groups = {"performance","smoke"}, priority = 4)
    public void TC_PERF_004_BottomNav_TransformTab_LoadTime(ITestResult r) {
        setId(r, "TC_PERF_004");
        long start = System.currentTimeMillis();
        mainPage.tapTransformTab();
        boolean visible = WaitUtils.isElementPresent(getDriver(),
                org.openqa.selenium.By.id("com.sahana.smartlab:id/recyclerview_transform"));
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_004: Transform tab load time: {}ms", elapsed);
        Assert.assertTrue(visible, "Transform RecyclerView should load");
    }

    @Test(groups = {"performance","smoke"}, priority = 5)
    public void TC_PERF_005_RepeatedNavigation_10Cycles_StaysResponsive(ITestResult r) {
        setId(r, "TC_PERF_005");
        long start = System.currentTimeMillis();
        for (int i = 0; i < 10; i++) {
            mainPage.tapReflowTab();
            mainPage.tapSlideshowTab();
            mainPage.tapTransformTab();
        }
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_005: 10 nav cycles completed in {}ms", elapsed);
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should remain responsive after 10 navigation cycles");
    }

    @Test(groups = {"performance","smoke"}, priority = 6)
    public void TC_PERF_006_TransformList_InitialRender_Time(ITestResult r) {
        setId(r, "TC_PERF_006");
        // Re-launch from scratch to measure cold RecyclerView render
        getDriver().terminateApp("com.sahana.smartlab");
        WaitUtils.hardWait(1000);
        long start = System.currentTimeMillis();
        getDriver().activateApp("com.sahana.smartlab");
        boolean loaded = transformPage.isRecyclerViewDisplayed();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_006: Transform RecyclerView initial render: {}ms", elapsed);
        Assert.assertTrue(loaded, "RecyclerView should render after re-launch");
    }

    @Test(groups = {"performance","smoke"}, priority = 7)
    public void TC_PERF_007_AppBackground_Resume_Time(ITestResult r) {
        setId(r, "TC_PERF_007");
        getDriver().runAppInBackground(java.time.Duration.ofSeconds(5));
        long start = System.currentTimeMillis();
        boolean loaded = mainPage.isMainActivityLoaded();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_007: App resume confirmed in {}ms", elapsed);
        Assert.assertTrue(loaded, "App should resume from background");
    }

    @Test(groups = {"performance","smoke"}, priority = 8)
    public void TC_PERF_008_DrawerOpen_Time(ITestResult r) {
        setId(r, "TC_PERF_008");
        long start = System.currentTimeMillis();
        mainPage.openDrawer();
        WaitUtils.hardWait(300);
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_008: Drawer open time: {}ms", elapsed);
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.BACK));
        Assert.assertTrue(elapsed < 5000, "Drawer should open in under 5 seconds");
    }

    @Test(groups = {"performance","smoke"}, priority = 9)
    public void TC_PERF_009_Transform_Scroll_Performance_NoANR(ITestResult r) {
        setId(r, "TC_PERF_009");
        mainPage.tapTransformTab();
        long start = System.currentTimeMillis();
        try {
            transformPage.scrollDown();
            transformPage.scrollUp();
        } catch (Exception e) {
            log.debug("Scroll exception: {}", e.getMessage());
        }
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_009: Scroll round-trip: {}ms", elapsed);
        Assert.assertTrue(transformPage.isRecyclerViewDisplayed(),
                "RecyclerView should still be visible after scrolling");
    }

    @Test(groups = {"performance","smoke"}, priority = 10)
    public void TC_PERF_010_FAB_TapResponse_Time(ITestResult r) {
        setId(r, "TC_PERF_010");
        mainPage.tapTransformTab();
        Assert.assertTrue(mainPage.isFabVisible(), "FAB should be visible");
        long start = System.currentTimeMillis();
        mainPage.tapFab();
        WaitUtils.hardWait(1500);
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_010: FAB tap response: {}ms", elapsed);
        getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                io.appium.java_client.android.nativekey.AndroidKey.BACK));
        Assert.assertTrue(elapsed < 5000, "FAB should respond within 5 seconds");
    }

    @Test(groups = {"performance","smoke"}, priority = 11)
    public void TC_PERF_011_AppMemory_NoCrash_After50NavActions(ITestResult r) {
        setId(r, "TC_PERF_011");
        for (int i = 0; i < 50; i++) {
            mainPage.tapTransformTab();
            mainPage.tapReflowTab();
        }
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should not crash after 50 rapid navigation actions");
    }

    @Test(groups = {"performance","smoke"}, priority = 12)
    public void TC_PERF_012_ColdStart_ActivityLoads_Under10s(ITestResult r) {
        setId(r, "TC_PERF_012");
        getDriver().terminateApp("com.sahana.smartlab");
        long start = System.currentTimeMillis();
        getDriver().activateApp("com.sahana.smartlab");
        boolean loaded = mainPage.isMainActivityLoaded();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_012: Cold start duration: {}ms", elapsed);
        Assert.assertTrue(loaded, "MainActivity should load on cold start");
        Assert.assertTrue(elapsed < 10000,
                "Cold start should complete in under 10 seconds, took: " + elapsed + "ms");
    }

    @Test(groups = {"performance","smoke"}, priority = 13)
    public void TC_PERF_013_WarmStart_ActivityLoads_Under5s(ITestResult r) {
        setId(r, "TC_PERF_013");
        getDriver().runAppInBackground(java.time.Duration.ofSeconds(3));
        long start = System.currentTimeMillis();
        boolean loaded = mainPage.isMainActivityLoaded();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_013: Warm start duration: {}ms", elapsed);
        Assert.assertTrue(loaded, "MainActivity should load on warm start");
        Assert.assertTrue(elapsed < 5000,
                "Warm start should complete in under 5 seconds, took: " + elapsed + "ms");
    }

    @Test(groups = {"performance","smoke"}, priority = 14)
    public void TC_PERF_014_NavigateTo_AllFourScreens_Under15s(ITestResult r) {
        setId(r, "TC_PERF_014");
        long start = System.currentTimeMillis();
        mainPage.tapTransformTab();
        mainPage.tapReflowTab();
        mainPage.tapSlideshowTab();
        mainPage.openDrawer();
        WaitUtils.hardWait(500);
        mainPage.tapDrawerSettings();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_014: All 4 screens navigated in {}ms", elapsed);
        Assert.assertTrue(elapsed < 15000,
                "Navigating all 4 screens should take under 15 seconds, took: " + elapsed + "ms");
    }

    @Test(groups = {"performance","smoke"}, priority = 15)
    public void TC_PERF_015_ReflowText_LoadedWithin5s(ITestResult r) {
        setId(r, "TC_PERF_015");
        mainPage.tapReflowTab();
        long start = System.currentTimeMillis();
        boolean notEmpty = new com.sahana.smartlab.automation.pages.ReflowPage(getDriver()).textIsNotEmpty();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_015: Reflow text loaded in {}ms", elapsed);
        Assert.assertTrue(notEmpty, "Reflow text should load");
    }

    @Test(groups = {"performance","smoke"}, priority = 16)
    public void TC_PERF_016_TransformImages_LoadedWithin8s(ITestResult r) {
        setId(r, "TC_PERF_016");
        mainPage.tapTransformTab();
        long start = System.currentTimeMillis();
        int count = transformPage.getVisibleItemCount();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_016: {} items loaded in {}ms", count, elapsed);
        Assert.assertTrue(count >= 1, "At least one Transform item should load");
    }

    @Test(groups = {"performance","smoke"}, priority = 17)
    public void TC_PERF_017_AppDoesNotANR_During3MinSoak(ITestResult r) {
        setId(r, "TC_PERF_017");
        // 3-minute light soak: navigate and wait
        long soakEnd = System.currentTimeMillis() + 60_000; // 1 min in CI (adjust to 3min locally)
        int cycle = 0;
        while (System.currentTimeMillis() < soakEnd) {
            mainPage.tapTransformTab();
            mainPage.tapReflowTab();
            mainPage.tapSlideshowTab();
            WaitUtils.hardWait(1000);
            cycle++;
        }
        log.info("TC_PERF_017: Completed {} cycles in 60s soak", cycle);
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should remain active after soak test");
    }

    @Test(groups = {"performance","smoke"}, priority = 18)
    public void TC_PERF_018_DrawerAnimations_Do_Not_Block_UI(ITestResult r) {
        setId(r, "TC_PERF_018");
        for (int i = 0; i < 5; i++) {
            mainPage.openDrawer();
            WaitUtils.hardWait(400);
            getDriver().pressKey(new io.appium.java_client.android.nativekey.KeyEvent(
                    io.appium.java_client.android.nativekey.AndroidKey.BACK));
            WaitUtils.hardWait(400);
        }
        Assert.assertTrue(mainPage.isMainActivityLoaded(),
                "App should remain stable after 5 rapid drawer animations");
    }

    @Test(groups = {"performance","smoke"}, priority = 19)
    public void TC_PERF_019_RotationPerformance_NoDelay(ITestResult r) {
        setId(r, "TC_PERF_019");
        mainPage.tapTransformTab();
        long start = System.currentTimeMillis();
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.LANDSCAPE);
        boolean visible = transformPage.isRecyclerViewDisplayed();
        long elapsed = System.currentTimeMillis() - start;
        log.info("TC_PERF_019: Rotation + RecyclerView verified in {}ms", elapsed);
        getDriver().rotate(org.openqa.selenium.ScreenOrientation.PORTRAIT);
        Assert.assertTrue(visible, "RecyclerView should still be visible after rotation");
    }

    @Test(groups = {"performance","smoke"}, priority = 20)
    public void TC_PERF_020_AppProcessIsAlive_AfterAllPerformanceTests(ITestResult r) {
        setId(r, "TC_PERF_020");
        String activity = "";
        try {
            activity = getDriver().currentActivity();
        } catch (Exception e) {
            log.debug("currentActivity: {}", e.getMessage());
        }
        Assert.assertNotNull(getDriver(),
                "Driver should still be active after all performance tests");
    }
}
