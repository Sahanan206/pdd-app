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
        long passed  = results.stream().filter(r -> "PASSED".equals(r.get("status"))).count();
        long failed  = results.stream().filter(r -> "FAILED".equals(r.get("status"))).count();
        long skipped = results.stream().filter(r -> "SKIPPED".equals(r.get("status"))).count();
        long blocked = results.stream().filter(r -> "BLOCKED".equals(r.get("status"))).count();
        long executed = passed + failed;
        double passRate = executed > 0 ? (double) passed / executed * 100.0 : 0.0;

        Map<String, Object> report = new LinkedHashMap<>();
        report.put("reportTitle", "SmartLab Automation Execution Results");
        report.put("generatedAt", new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss").format(new Date()));
        report.put("totalDurationMs", totalMs);
        report.put("summary", Map.of(
                "total", results.size(),
                "passed", passed,
                "failed", failed,
                "skipped", skipped,
                "blocked", blocked,
                "passRate", String.format("%.2f%%", passRate)
        ));
        report.put("testResults", results);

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
