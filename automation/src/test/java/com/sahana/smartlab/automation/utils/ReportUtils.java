package com.sahana.smartlab.automation.utils;

import com.aventstack.extentreports.ExtentReports;
import com.aventstack.extentreports.ExtentTest;
import com.aventstack.extentreports.reporter.ExtentSparkReporter;
import com.aventstack.extentreports.reporter.configuration.Theme;
import com.sahana.smartlab.automation.config.ConfigManager;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.File;

/**
 * ReportUtils — manages the ExtentReports singleton used for HTML reporting.
 * ThreadLocal<ExtentTest> allows future parallel test reporting.
 */
public class ReportUtils {

    private static final Logger log = LogManager.getLogger(ReportUtils.class);
    private static ExtentReports extent;
    private static final ThreadLocal<ExtentTest> testThread = new ThreadLocal<>();

    private ReportUtils() {}

    public static synchronized ExtentReports getExtent() {
        if (extent == null) {
            ConfigManager cfg = ConfigManager.getInstance();
            String htmlDir = cfg.getHtmlReportDir();
            new File(htmlDir).mkdirs();

            String reportPath = htmlDir + "execution-report.html";
            ExtentSparkReporter spark = new ExtentSparkReporter(reportPath);
            spark.config().setTheme(Theme.STANDARD);
            spark.config().setDocumentTitle("SmartLab Automation Report");
            spark.config().setReportName("SmartLab E2E Execution Report");
            spark.config().setEncoding("UTF-8");

            extent = new ExtentReports();
            extent.attachReporter(spark);
            extent.setSystemInfo("Application", "SmartLab");
            extent.setSystemInfo("Package", "com.sahana.smartlab");
            extent.setSystemInfo("Automation", "Appium 2 + TestNG + Java");

            log.info("ExtentReports initialised at: {}", reportPath);
        }
        return extent;
    }

    public static ExtentTest createTest(String testName) {
        ExtentTest test = getExtent().createTest(testName);
        testThread.set(test);
        return test;
    }

    public static ExtentTest getTest() {
        return testThread.get();
    }

    public static void flush() {
        if (extent != null) {
            extent.flush();
        }
    }
}
