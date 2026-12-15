package com.sahana.smartlab.automation.pages;

import com.sahana.smartlab.automation.utils.WaitUtils;
import io.appium.java_client.android.AndroidDriver;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.List;

/** BasePage — shared driver reference and reusable interactions for all page objects. */
public abstract class BasePage {

    protected final AndroidDriver driver;
    protected final Logger log = LogManager.getLogger(getClass());

    protected BasePage(AndroidDriver driver) {
        this.driver = driver;
    }

    protected WebElement findVisible(By locator) {
        return WaitUtils.waitForVisible(driver, locator);
    }

    protected WebElement findClickable(By locator) {
        return WaitUtils.waitForClickable(driver, locator);
    }

    protected void tap(By locator) {
        findClickable(locator).click();
    }

    protected String getText(By locator) {
        return findVisible(locator).getText();
    }

    protected boolean isPresent(By locator) {
        return WaitUtils.isElementPresent(driver, locator);
    }

    protected List<WebElement> findAll(By locator) {
        return WaitUtils.waitForAll(driver, locator);
    }

    protected boolean waitForText(By locator, String text) {
        return WaitUtils.waitForTextPresent(driver, locator, text);
    }
}
