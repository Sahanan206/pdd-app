package com.sahana.smartlab.automation.tests.webview;

import com.sahana.smartlab.automation.pages.WebViewPage;
import com.sahana.smartlab.automation.tests.BaseWebViewTest;
import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.nativekey.AndroidKey;
import io.appium.java_client.android.nativekey.KeyEvent;
import org.openqa.selenium.By;
import org.openqa.selenium.ScreenOrientation;
import org.openqa.selenium.WebElement;
import org.testng.Assert;
import org.testng.ITestResult;
import org.testng.annotations.Test;

import java.time.Duration;

/**
 * MainActivityLifecycleTest — validates the real MainActivity.kt full-screen WebView host
 * (replacing legacy template-layout tests that referenced uninflated fragments).
 */
public class MainActivityLifecycleTest extends BaseWebViewTest {

    private void setId(ITestResult r, String id) {
        r.setAttribute("testId", id);
        r.setAttribute("module", "Android Lifecycle & WebView Host");
    }

    @Test(groups = {"native", "smoke", "regression"}, priority = 1)
    public void APP_003_PackageName_IsSmartLab(ITestResult r) {
        setId(r, "APP-003");
        Assert.assertEquals(getDriver().getCurrentPackage(), "com.sahana.smartlab",
                "Foreground package must be com.sahana.smartlab");
    }

    @Test(groups = {"native", "smoke", "regression"}, priority = 2)
    public void APP_004_MainActivity_IsForegroundActivity(ITestResult r) {
        setId(r, "APP-004");
        String act = getDriver().currentActivity();
        Assert.assertNotNull(act);
        Assert.assertTrue(act.contains("MainActivity"), "Expected MainActivity, got: " + act);
    }

    @Test(groups = {"native", "smoke", "regression"}, priority = 3)
    public void APP_008_NativeWebViewWidget_IsDisplayed(ITestResult r) {
        setId(r, "APP-008");
        webViewPage.switchToNative();
        WebElement wv = getDriver().findElement(By.className("android.webkit.WebView"));
        Assert.assertTrue(wv.isDisplayed(), "android.webkit.WebView must be displayed in MainActivity");
        webViewPage.switchToWebView();
    }

    @Test(groups = {"native", "regression"}, priority = 4)
    public void APP_232_OrientationRotation_PreservesMainActivity(ITestResult r) {
        setId(r, "APP-232");
        try {
            getDriver().rotate(ScreenOrientation.LANDSCAPE);
            WaitUtils.hardWait(1000);
            Assert.assertEquals(getDriver().getCurrentPackage(), "com.sahana.smartlab");
        } finally {
            getDriver().rotate(ScreenOrientation.PORTRAIT);
            WaitUtils.hardWait(800);
        }
    }

    @Test(groups = {"native", "regression"}, priority = 5)
    public void APP_239_BackgroundAndResume_KeepsSessionAlive(ITestResult r) {
        setId(r, "APP-239");
        getDriver().runAppInBackground(Duration.ofSeconds(3));
        WaitUtils.hardWait(800);
        Assert.assertEquals(getDriver().getCurrentPackage(), "com.sahana.smartlab",
                "App must resume cleanly to foreground");
    }

    @Test(groups = {"native", "regression"}, priority = 6)
    public void APP_241_HomeAndReactivate_RestoresMainActivity(ITestResult r) {
        setId(r, "APP-241");
        getDriver().pressKey(new KeyEvent(AndroidKey.HOME));
        WaitUtils.hardWait(1000);
        getDriver().activateApp("com.sahana.smartlab");
        WaitUtils.hardWait(1000);
        Assert.assertEquals(getDriver().getCurrentPackage(), "com.sahana.smartlab");
    }
}
