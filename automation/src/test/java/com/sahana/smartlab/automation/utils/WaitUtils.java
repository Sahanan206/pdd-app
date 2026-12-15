package com.sahana.smartlab.automation.utils;

import com.sahana.smartlab.automation.config.ConfigManager;
import io.appium.java_client.android.AndroidDriver;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.time.Duration;
import java.util.List;

/** Explicit-wait helpers used across all page objects and tests. */
public class WaitUtils {

    private static final Logger log = LogManager.getLogger(WaitUtils.class);

    private WaitUtils() {}

    public static WebElement waitForVisible(AndroidDriver driver, By locator) {
        int timeout = ConfigManager.getInstance().getExplicitWait();
        log.debug("Waiting up to {}s for element to be visible: {}", timeout, locator);
        return new WebDriverWait(driver, Duration.ofSeconds(timeout))
                .until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    public static WebElement waitForVisible(AndroidDriver driver, By locator, int timeoutSeconds) {
        log.debug("Waiting up to {}s for element to be visible: {}", timeoutSeconds, locator);
        return new WebDriverWait(driver, Duration.ofSeconds(timeoutSeconds))
                .until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    public static WebElement waitForClickable(AndroidDriver driver, By locator) {
        int timeout = ConfigManager.getInstance().getExplicitWait();
        log.debug("Waiting up to {}s for element to be clickable: {}", timeout, locator);
        return new WebDriverWait(driver, Duration.ofSeconds(timeout))
                .until(ExpectedConditions.elementToBeClickable(locator));
    }

    public static boolean waitForInvisible(AndroidDriver driver, By locator, int timeoutSeconds) {
        try {
            return new WebDriverWait(driver, Duration.ofSeconds(timeoutSeconds))
                    .until(ExpectedConditions.invisibilityOfElementLocated(locator));
        } catch (Exception e) {
            log.debug("Element still visible after {}s: {}", timeoutSeconds, locator);
            return false;
        }
    }

    public static List<WebElement> waitForAll(AndroidDriver driver, By locator) {
        int timeout = ConfigManager.getInstance().getExplicitWait();
        return new WebDriverWait(driver, Duration.ofSeconds(timeout))
                .until(ExpectedConditions.visibilityOfAllElementsLocatedBy(locator));
    }

    public static boolean waitForTextPresent(AndroidDriver driver, By locator, String text) {
        int timeout = ConfigManager.getInstance().getExplicitWait();
        try {
            return new WebDriverWait(driver, Duration.ofSeconds(timeout))
                    .until(ExpectedConditions.textToBePresentInElementLocated(locator, text));
        } catch (Exception e) {
            return false;
        }
    }

    public static boolean isElementPresent(AndroidDriver driver, By locator) {
        try {
            driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(2));
            return !driver.findElements(locator).isEmpty();
        } catch (Exception e) {
            return false;
        } finally {
            driver.manage().timeouts()
                    .implicitlyWait(Duration.ofSeconds(ConfigManager.getInstance().getImplicitWait()));
        }
    }

    public static void hardWait(long milliseconds) {
        try {
            Thread.sleep(milliseconds);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
