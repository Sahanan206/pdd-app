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

        // APK
        File apkFile = new File(cfg.getApkPath());
        if (apkFile.exists()) {
            options.setApp(apkFile.getAbsolutePath());
            log.info("APK found at: {}", apkFile.getAbsolutePath());
        } else {
            // Fall back to launching by package/activity (app already installed)
            options.setAppPackage(cfg.getAppPackage());
            options.setAppActivity(cfg.getAppActivity());
            log.warn("APK not found at '{}'; launching by package/activity.", cfg.getApkPath());
        }

        options.setNoReset(false);
        options.setFullReset(false);
        options.setNewCommandTimeout(Duration.ofSeconds(60));

        // Auto-grant permissions
        options.setAutoGrantPermissions(true);

        // Suppress chromedriver version mismatch and ensure stable WebView attachment
        options.setChromedriverUseSystemExecutable(false);
        options.setCapability("appium:chromedriverDisableBuildCheck", true);
        options.setCapability("appium:ensureWebviewsHavePages", true);
        options.setCapability("appium:webviewConnectTimeout", 30000);
        options.setCapability("appium:nativeWebScreenshot", true);

        URL serverUrl;
        try {
            serverUrl = new URL(cfg.getAppiumServerUrl());
        } catch (MalformedURLException e) {
            throw new RuntimeException("Invalid Appium server URL: " + cfg.getAppiumServerUrl(), e);
        }

        log.info("Starting AndroidDriver against {} | device: {} | pkg: {}",
                serverUrl, cfg.getDeviceName(), cfg.getAppPackage());

        AndroidDriver driver = new AndroidDriver(serverUrl, options);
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
