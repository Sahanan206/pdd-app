package com.sahana.smartlab.automation.listeners;

import com.aventstack.extentreports.ExtentTest;
import com.aventstack.extentreports.Status;
import com.aventstack.extentreports.MediaEntityBuilder;
import com.sahana.smartlab.automation.drivers.DriverFactory;
import com.sahana.smartlab.automation.utils.BlockedCatalogueWriter;
import com.sahana.smartlab.automation.utils.ExcelReportWriter;
import com.sahana.smartlab.automation.utils.JsonResultWriter;
import com.sahana.smartlab.automation.utils.ReportUtils;
import com.sahana.smartlab.automation.utils.ScreenshotUtils;
import io.appium.java_client.android.AndroidDriver;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.testng.ISuite;
import org.testng.ISuiteListener;
import org.testng.ITestContext;
import org.testng.ITestListener;
import org.testng.ITestResult;

import java.util.*;

/**
 * TestNGListener — hooks into TestNG lifecycle to:
 *   - Create ExtentTest entries per test
 *   - Capture screenshots on failure
 *   - Record results to JSON and Excel once per suite
 */
public class TestNGListener implements ITestListener, ISuiteListener {

    private static final Logger log = LogManager.getLogger(TestNGListener.class);

    // Accumulates results for end-of-suite Excel write
    private static final List<Map<String, Object>> allResults =
            Collections.synchronizedList(new ArrayList<>());

    @Override
    public void onStart(ITestContext context) {
        log.info("═══════════════════════════════════════════════════════");
        log.info("  TEST SUITE STARTED: {}", context.getName());
        log.info("═══════════════════════════════════════════════════════");
    }

    @Override
    public void onTestStart(ITestResult result) {
        String testName = result.getMethod().getMethodName();
        log.info("▶ TEST STARTED: {}", testName);
        ReportUtils.createTest(testName);
    }

    @Override
    public void onTestSuccess(ITestResult result) {
        String testName = result.getMethod().getMethodName();
        long duration = result.getEndMillis() - result.getStartMillis();
        log.info("✔ PASSED: {} ({}ms)", testName, duration);

        ExtentTest test = ReportUtils.getTest();
        if (test != null) test.log(Status.PASS, "Test passed.");

        recordResult(result, "PASSED", null, duration);
    }

    @Override
    public void onTestFailure(ITestResult result) {
        String testName = result.getMethod().getMethodName();
        long duration = result.getEndMillis() - result.getStartMillis();
        Throwable throwable = result.getThrowable();
        String reason = throwable != null ? throwable.getMessage() : "Unknown failure";

        log.error("✘ FAILED: {} — {}", testName, reason);
        if (throwable != null) log.debug("Stack trace:", throwable);

        String screenshotPath = "";
        try {
            if (DriverFactory.isDriverActive()) {
                AndroidDriver driver = DriverFactory.getDriver();
                screenshotPath = ScreenshotUtils.capture(driver, testName);
                String b64 = ScreenshotUtils.captureBase64(driver);

                ExtentTest test = ReportUtils.getTest();
                if (test != null) {
                    test.log(Status.FAIL, "Test failed: " + reason);
                    if (!b64.isEmpty()) {
                        test.fail("Screenshot at failure",
                                MediaEntityBuilder.createScreenCaptureFromBase64String(b64).build());
                    }
                    if (throwable != null) test.fail(throwable);
                }
            }
        } catch (Exception e) {
            log.warn("Could not capture screenshot: {}", e.getMessage());
        }

        recordResult(result, "FAILED", reason, duration);
    }

    @Override
    public void onTestSkipped(ITestResult result) {
        String testName = result.getMethod().getMethodName();
        long duration = result.getEndMillis() - result.getStartMillis();
        log.warn("⚠ SKIPPED: {}", testName);

        ExtentTest test = ReportUtils.getTest();
        if (test != null) test.log(Status.SKIP, "Test skipped.");

        recordResult(result, "SKIPPED", null, duration);
    }

    @Override
    public void onFinish(ITestContext context) {
        log.info("═══════════════════════════════════════════════════════");
        log.info("  TEST SUITE FINISHED: {}", context.getName());
        log.info("  Passed: {} | Failed: {} | Skipped: {}",
                context.getPassedTests().size(),
                context.getFailedTests().size(),
                context.getSkippedTests().size());
        log.info("═══════════════════════════════════════════════════════");
    }

    @Override
    public void onStart(ISuite suite) {
        log.info("Suite started: {}", suite.getName());
    }

    @Override
    public void onFinish(ISuite suite) {
        ReportUtils.flush();
        JsonResultWriter.writeReport();
        ExcelReportWriter.writeReport(allResults);
        BlockedCatalogueWriter.write();
    }

    // ─── Private helpers ──────────────────────────────────────────────────────

    private void recordResult(ITestResult result, String status, String reason, long durationMs) {
        String testName = result.getMethod().getMethodName();
        // Test ID is set via ITestResult attributes by test classes, default to method name
        Object idAttr = result.getAttribute("testId");
        String testId = idAttr != null ? idAttr.toString() : testName;
        Object moduleAttr = result.getAttribute("module");
        String module = moduleAttr != null ? moduleAttr.toString() : result.getTestClass().getName();

        Map<String, Object> entry = new LinkedHashMap<>();
        entry.put("testId", testId);
        entry.put("testName", testName);
        entry.put("module", module);
        entry.put("status", status);
        entry.put("failureReason", reason == null ? "" : reason);
        entry.put("durationMs", durationMs);
        entry.put("timestamp", new java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss")
                .format(new java.util.Date()));
        allResults.add(entry);

        JsonResultWriter.recordResult(testId, testName, module, status, reason, "", durationMs);
    }

    /** Provides access to accumulated results for ExcelReportWriter. */
    public static List<Map<String, Object>> getAllResults() {
        return Collections.unmodifiableList(allResults);
    }
}
