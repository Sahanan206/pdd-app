package com.sahana.smartlab.automation.config;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/**
 * ConfigManager — singleton that loads config.properties and allows
 * overrides via JVM system properties (set by Maven -D flags or CI env vars).
 */
public class ConfigManager {

    private static final Logger log = LogManager.getLogger(ConfigManager.class);
    private static ConfigManager instance;
    private final Properties props = new Properties();

    private ConfigManager() {
        try (InputStream in = getClass().getClassLoader()
                .getResourceAsStream("config/config.properties")) {
            if (in == null) {
                throw new RuntimeException("config/config.properties not found on classpath.");
            }
            props.load(in);
            log.info("Configuration loaded from config.properties");
        } catch (IOException e) {
            throw new RuntimeException("Failed to load config.properties", e);
        }
    }

    public static synchronized ConfigManager getInstance() {
        if (instance == null) {
            instance = new ConfigManager();
        }
        return instance;
    }

    /** Returns the value from system property first, then config file. */
    private String get(String key) {
        return System.getProperty(key, props.getProperty(key, ""));
    }

    private long getLong(String key, long defaultValue) {
        try {
            return Long.parseLong(get(key));
        } catch (NumberFormatException e) {
            return defaultValue;
        }
    }

    private int getInt(String key, int defaultValue) {
        try {
            return Integer.parseInt(get(key));
        } catch (NumberFormatException e) {
            return defaultValue;
        }
    }

    // ── Appium ──────────────────────────────────────────────────
    public String getAppiumServerUrl()   { return get("appium.server.url"); }

    // ── Device ──────────────────────────────────────────────────
    public String getDeviceName()        { return get("device.name"); }
    public String getPlatformName()      { return get("platform.name"); }
    public String getPlatformVersion()   { return get("platform.version"); }
    public String getAutomationName()    { return get("automation.name"); }

    // ── Application ─────────────────────────────────────────────
    public String getApkPath()           { return get("apk.path"); }
    public String getAppPackage()        { return get("app.package"); }
    public String getAppActivity()       { return get("app.activity"); }

    // ── Timeouts ────────────────────────────────────────────────
    public int getImplicitWait()         { return getInt("implicit.wait", 10); }
    public int getExplicitWait()         { return getInt("explicit.wait", 30); }
    public int getPageLoadTimeout()      { return getInt("page.load.timeout", 60); }
    public int getWebViewLoadTimeout()   { return getInt("webview.load.timeout", 45); }
    public int getAppLaunchTimeout()     { return getInt("app.launch.timeout", 15); }

    // ── Reporting ───────────────────────────────────────────────
    public String getScreenshotDir()     { return get("screenshot.dir"); }
    public String getReportDir()         { return get("report.dir"); }
    public String getExcelReportDir()    { return get("excel.report.dir"); }
    public String getHtmlReportDir()     { return get("html.report.dir"); }
    public String getJsonReportDir()     { return get("json.report.dir"); }
    public String getLogDir()            { return get("log.dir"); }
    public boolean isScreenshotOnFailure() {
        return Boolean.parseBoolean(get("screenshot.on.failure"));
    }

    // ── Performance thresholds (ms) ─────────────────────────────
    public long getAppLaunchThresholdMs()      { return getLong("app.launch.threshold.ms", 5000); }
    public long getWebViewLoadThresholdMs()    { return getLong("webview.load.threshold.ms", 15000); }
    public long getNavigationThresholdMs()     { return getLong("navigation.threshold.ms", 3000); }

    // ── Retry ───────────────────────────────────────────────────
    public int getRetryCount()           { return getInt("retry.count", 1); }

    // ── Pass-rate ───────────────────────────────────────────────
    public double getPassRateThreshold() {
        try {
            return Double.parseDouble(get("pass.rate.threshold"));
        } catch (NumberFormatException e) {
            return 95.0;
        }
    }
}
