package com.sahana.smartlab.automation.utils;

import com.sahana.smartlab.automation.config.ConfigManager;
import io.appium.java_client.android.AndroidDriver;
import org.apache.commons.io.FileUtils;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Date;

/** Screenshot capture and storage utilities. */
public class ScreenshotUtils {

    private static final Logger log = LogManager.getLogger(ScreenshotUtils.class);

    private ScreenshotUtils() {}

    /**
     * Captures a screenshot and saves it to the configured screenshots directory.
     *
     * @param driver   the active AndroidDriver
     * @param testName used to construct the filename
     * @return absolute path to the saved screenshot, or empty string on failure
     */
    public static String capture(AndroidDriver driver, String testName) {
        if (driver == null) {
            log.warn("Cannot capture screenshot — driver is null.");
            return "";
        }
        try {
            String dir = ConfigManager.getInstance().getScreenshotDir();
            File screenshotDir = new File(dir);
            if (!screenshotDir.exists()) {
                screenshotDir.mkdirs();
            }

            String timestamp = new SimpleDateFormat("yyyyMMdd_HHmmss").format(new Date());
            String safeName = testName.replaceAll("[^a-zA-Z0-9_\\-]", "_");
            String fileName = safeName + "_" + timestamp + ".png";
            File destination = new File(screenshotDir, fileName);

            File source = ((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE);
            FileUtils.copyFile(source, destination);

            log.info("Screenshot saved: {}", destination.getAbsolutePath());
            return destination.getAbsolutePath();

        } catch (IOException e) {
            log.error("Failed to save screenshot for '{}': {}", testName, e.getMessage());
            return "";
        } catch (Exception e) {
            log.error("Screenshot capture failed for '{}': {}", testName, e.getMessage());
            return "";
        }
    }

    /**
     * Returns a base-64 encoded screenshot string (used for embedding in HTML reports).
     */
    public static String captureBase64(AndroidDriver driver) {
        if (driver == null) return "";
        try {
            return ((TakesScreenshot) driver).getScreenshotAs(OutputType.BASE64);
        } catch (Exception e) {
            log.error("Base64 screenshot capture failed: {}", e.getMessage());
            return "";
        }
    }
}
