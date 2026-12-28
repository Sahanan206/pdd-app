package com.sahana.smartlab.automation.drivers;

import com.sahana.smartlab.automation.config.ConfigManager;
import io.appium.java_client.android.AndroidDriver;
import io.appium.java_client.android.options.UiAutomator2Options;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.remote.DesiredCapabilities;

import java.io.File;
import java.net.MalformedURLException;
import java.net.URL;
import java.time.Duration;

/**
 * DriverFactory — creates and manages the AndroidDriver instance.
 * Uses ThreadLocal for future parallel-execution support.
 */
public class DriverFactory {

    private static final Logger log = LogManager.getLogger(DriverFactory.class);
    private static final ThreadLocal<AndroidDriver> driverThreadLocal = new ThreadLocal<>();

    private DriverFactory() {}

    /**
     * Initialises a new AndroidDriver with capabilities from ConfigManager.
     * Stores it in a ThreadLocal so each test thread gets its own driver.
     */
    public static AndroidDriver initDriver() {
        ConfigManager cfg = ConfigManager.getInstance();

        UiAutomator2Options options = new UiAutomator2Options();

        // Platform
        options.setPlatformName(cfg.getPlatformName());
        options.setAutomationName(cfg.getAutomationName());
        options.setDeviceName(cfg.getDeviceName());
        if (!cfg.getPlatformVersion().isEmpty()) {
            options.setPlatformVersion(cfg.getPlatformVersion());
        }

        // APK: if pre-installed by CI, launch directly to avoid slow/flaky reinstall during newSession
        boolean preinstalled = Boolean.parseBoolean(System.getProperty("app.preinstalled", "false"));
        File apkFile = new File(cfg.getApkPath());
        if (preinstalled) {
            options.setAppPackage(cfg.getAppPackage());
            options.setAppActivity(cfg.getAppActivity());
            options.setNoReset(true);
            options.setFullReset(false);
            log.info("APK pre-installed; launching directly: {}/{}", cfg.getAppPackage(), cfg.getAppActivity());
        } else if (apkFile.exists()) {
            options.setApp(apkFile.getAbsolutePath());
            options.setNoReset(false);
            options.setFullReset(false);
            log.info("APK found at: {}", apkFile.getAbsolutePath());
        } else {
            options.setAppPackage(cfg.getAppPackage());
            options.setAppActivity(cfg.getAppActivity());
            options.setNoReset(false);
            options.setFullReset(false);
            log.warn("APK not found at '{}'; launching by package/activity.", cfg.getApkPath());
        }

        options.setNewCommandTimeout(Duration.ofSeconds(120));

        // Auto-grant permissions and skip unnecessary unlock checks
        options.setAutoGrantPermissions(true);
        options.setCapability("appium:skipUnlock", true);

        // Allow Appium chromedriver_autodownload to fetch a matching binary for the WebView
        options.setChromedriverUseSystemExecutable(false);
        options.setCapability("appium:ignoreHiddenApiPolicyError", true);
        options.setCapability("appium:adbExecTimeout", 60000);
        options.setCapability("appium:androidInstallTimeout", 90000);
        options.setCapability("appium:uiautomator2ServerInstallTimeout", 60000);
        options.setCapability("appium:uiautomator2ServerLaunchTimeout", 60000);
        options.setCapability("appium:webviewConnectTimeout", 45000);
        options.setCapability("appium:nativeWebScreenshot", true);

        URL serverUrl;
        try {
            serverUrl = new URL(cfg.getAppiumServerUrl());
        } catch (MalformedURLException e) {
            throw new RuntimeException("Invalid Appium server URL: " + cfg.getAppiumServerUrl(), e);
        }

        log.info("Starting AndroidDriver against {} | device: {} | pkg: {}",
                serverUrl, cfg.getDeviceName(), cfg.getAppPackage());

        AndroidDriver driver = null;
        RuntimeException lastError = null;
        for (int attempt = 1; attempt <= 3; attempt++) {
            try {
                driver = new AndroidDriver(serverUrl, options);
                break;
            } catch (RuntimeException e) {
                lastError = e;
                log.warn("AndroidDriver session attempt {}/3 failed: {}", attempt, e.getMessage());
                if (attempt < 3) {
                    try {
                        new ProcessBuilder("adb", "reconnect", "offline").start().waitFor();
                        new ProcessBuilder("adb", "wait-for-device").start().waitFor();
                    } catch (Exception ignored) {}
                    try { Thread.sleep(5000); } catch (InterruptedException ignored) { Thread.currentThread().interrupt(); }
                }
            }
        }
        if (driver == null) {
            throw lastError;
        }
        driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(cfg.getImplicitWait()));

        driverThreadLocal.set(driver);
        log.info("Driver initialised successfully.");
        return driver;
    }

    /** Returns the driver for the current thread. */
    public static AndroidDriver getDriver() {
        AndroidDriver driver = driverThreadLocal.get();
        if (driver == null) {
            throw new IllegalStateException("Driver has not been initialised. Call initDriver() first.");
        }
        return driver;
    }

    /** Quits and removes the driver for the current thread. */
    public static void quitDriver() {
        AndroidDriver driver = driverThreadLocal.get();
        if (driver != null) {
            try {
                driver.quit();
                log.info("Driver quit successfully.");
            } catch (Exception e) {
                log.warn("Exception while quitting driver: {}", e.getMessage());
            } finally {
                driverThreadLocal.remove();
            }
        }
    }

    /** Checks whether a driver is active for the current thread. */
    public static boolean isDriverActive() {
        return driverThreadLocal.get() != null;
    }
}
