package com.sahana.smartlab.automation.tests;

import com.sahana.smartlab.automation.drivers.DriverFactory;
import com.sahana.smartlab.automation.utils.ReportUtils;
import com.sahana.smartlab.automation.utils.ScreenshotUtils;
import io.appium.java_client.android.AndroidDriver;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.testng.ITestResult;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.AfterSuite;
import org.testng.annotations.BeforeSuite;

/**
 * BaseTest — parent of every test class.
 * Handles driver lifecycle and common setup/teardown.
 */
public abstract class BaseTest {

    protected static final Logger log = LogManager.getLogger(BaseTest.class);
    protected AndroidDriver driver;

    @BeforeSuite(alwaysRun = true)
    public void globalSetup() {
        log.info("Global suite setup — initialising driver.");
        driver = DriverFactory.initDriver();
        log.info("Driver ready. Session ID: {}", driver.getSessionId());
    }

    @AfterMethod(alwaysRun = true)
    public void afterEachTest(ITestResult result) {
        // Capture screenshot on failure (also done in listener, this is belt-and-braces)
        if (result.getStatus() == ITestResult.FAILURE && DriverFactory.isDriverActive()) {
            ScreenshotUtils.capture(DriverFactory.getDriver(),
                    result.getMethod().getMethodName() + "_FAIL");
        }
    }

    @AfterSuite(alwaysRun = true)
    public void globalTeardown() {
        log.info("Global suite teardown — quitting driver.");
        ReportUtils.flush();
        DriverFactory.quitDriver();
    }

    /** Convenience accessor so sub-classes don't need to call DriverFactory. */
    protected AndroidDriver getDriver() {
        if (driver == null || !DriverFactory.isDriverActive()) {
            driver = DriverFactory.getDriver();
        }
        return driver;
    }
}
