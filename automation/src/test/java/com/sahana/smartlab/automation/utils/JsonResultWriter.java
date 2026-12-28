package com.sahana.smartlab.automation.utils;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.sahana.smartlab.automation.config.ConfigManager;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.*;

/** Writes execution results to JSON for CI consumption and historical tracking. */
public class JsonResultWriter {

    private static final Logger log = LogManager.getLogger(JsonResultWriter.class);
    private static final List<Map<String, Object>> results = Collections.synchronizedList(new ArrayList<>());
    private static long suiteStartMs = System.currentTimeMillis();

    private JsonResultWriter() {}

    public static void recordResult(String testId, String testName, String module,
                                     String status, String failureReason, String screenshotPath,
                                     long durationMs) {
        Map<String, Object> entry = new LinkedHashMap<>();
        entry.put("testId", testId);
        entry.put("testName", testName);
        entry.put("module", module);
        entry.put("status", status);           // PASSED | FAILED | SKIPPED | BLOCKED
        entry.put("failureReason", failureReason == null ? "" : failureReason);
        entry.put("screenshotPath", screenshotPath == null ? "" : screenshotPath);
        entry.put("durationMs", durationMs);
        entry.put("timestamp", new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss").format(new Date()));
        results.add(entry);
    }

    public static void writeReport() {
        ConfigManager cfg = ConfigManager.getInstance();
        String jsonDir = cfg.getJsonReportDir();
        new File(jsonDir).mkdirs();

        long totalMs = System.currentTimeMillis() - suiteStartMs;
        // Deduplicate by testId so retried tests record their final outcome only.
        Map<String, Map<String, Object>> dedupMap = new LinkedHashMap<>();
        synchronized (results) {
            for (Map<String, Object> entry : results) {
                String id = String.valueOf(entry.get("testId"));
                dedupMap.put(id, entry);
            }
        }
        List<Map<String, Object>> finalResults = new ArrayList<>(dedupMap.values());

        long passed  = finalResults.stream().filter(r -> "PASSED".equals(r.get("status"))).count();
        long failed  = finalResults.stream().filter(r -> "FAILED".equals(r.get("status"))).count();
        long skipped = finalResults.stream().filter(r -> "SKIPPED".equals(r.get("status"))).count();
        long blocked = finalResults.stream().filter(r -> "BLOCKED".equals(r.get("status"))).count();
        long executed = passed + failed;
        double passRate = executed > 0 ? (double) passed / executed * 100.0 : 0.0;

        Map<String, Object> report = new LinkedHashMap<>();
        report.put("reportTitle", "SmartLab – Executable Test Execution Results");
        report.put("reportNote", "This report covers only executable tests. Blocked tests (absent features) are in Blocked_Test_Catalogue.xlsx and blocked-test-catalogue.json.");
        report.put("generatedAt", new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss").format(new Date()));
        report.put("totalDurationMs", totalMs);

        // Report 1 metrics — executable tests ONLY
        Map<String, Object> executableSummary = new LinkedHashMap<>();
        executableSummary.put("totalExecutable", finalResults.size());
        executableSummary.put("executed", executed);
        executableSummary.put("passed", passed);
        executableSummary.put("failed", failed);
        executableSummary.put("skipped", skipped);
        executableSummary.put("passPercentage", String.format("%.2f%%", passRate));
        executableSummary.put("passPercentageNote",
            "Pass% = passed / (passed + failed). Skipped tests are excluded from this calculation. Blocked tests are not in this file.");
        report.put("executableTestSummary", executableSummary);

        // Blocked reference — counts only, no details (details are in blocked-test-catalogue.json)
        Map<String, Object> blockedRef = new LinkedHashMap<>();
        blockedRef.put("totalBlockedTestCases", 210);
        blockedRef.put("confirmedAbsentModules", 9);
        blockedRef.put("catalogueFile", "data/blocked-test-catalogue.json");
        blockedRef.put("excelCatalogueFile", "reports/excel/Blocked_Test_Catalogue.xlsx");
        blockedRef.put("note", "Blocked tests are not counted in totalExecutable, executed, passed, failed, or pass%.");
        report.put("blockedTestReference", blockedRef);

        report.put("testResults", finalResults);

        ObjectMapper mapper = new ObjectMapper();
        mapper.enable(SerializationFeature.INDENT_OUTPUT);
        try {
            File out = new File(jsonDir + "execution-results.json");
            mapper.writeValue(out, report);
            log.info("JSON report written to: {}", out.getAbsolutePath());
        } catch (IOException e) {
            log.error("Failed to write JSON report: {}", e.getMessage());
        }
    }
}
