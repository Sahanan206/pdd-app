package com.sahana.smartlab.automation.utils;

import com.sahana.smartlab.automation.config.ConfigManager;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.poi.ss.usermodel.*;
import org.apache.poi.ss.util.CellRangeAddress;
import org.apache.poi.xssf.usermodel.*;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.stream.Collectors;

/**
 * ExcelReportWriter — generates multi-sheet XLSX reports using Apache POI.
 *
 * Sheets: Summary | All Tests | Passed | Failed | Skipped
 */
public class ExcelReportWriter {

    private static final Logger log = LogManager.getLogger(ExcelReportWriter.class);

    private ExcelReportWriter() {}

    public static void writeReport(List<Map<String, Object>> results) {
        ConfigManager cfg = ConfigManager.getInstance();
        String excelDir = cfg.getExcelReportDir();
        new File(excelDir).mkdirs();

        try (XSSFWorkbook wb = new XSSFWorkbook()) {

            // Styles
            CellStyle headerStyle = createHeaderStyle(wb);
            CellStyle passStyle   = createStatusStyle(wb, IndexedColors.BRIGHT_GREEN);
            CellStyle failStyle   = createStatusStyle(wb, IndexedColors.RED);
            CellStyle skipStyle   = createStatusStyle(wb, IndexedColors.LIGHT_YELLOW);
            CellStyle bodyStyle   = createBodyStyle(wb);

            // Computed totals
            long passed  = results.stream().filter(r -> "PASSED".equals(r.get("status"))).count();
            long failed  = results.stream().filter(r -> "FAILED".equals(r.get("status"))).count();
            long skipped = results.stream().filter(r -> "SKIPPED".equals(r.get("status"))).count();
            long blocked = results.stream().filter(r -> "BLOCKED".equals(r.get("status"))).count();
            long executed = passed + failed;
            double passRate = executed > 0 ? (double) passed / executed * 100.0 : 0.0;

            // ── Sheet 1: Summary ──────────────────────────────────
            XSSFSheet summary = wb.createSheet("Summary");
            int r = 0;
            addSummaryRow(summary, r++, "SmartLab Automation Execution Summary", headerStyle);
            addSummaryRow(summary, r++, "Generated: " + new SimpleDateFormat("yyyy-MM-dd HH:mm:ss").format(new Date()), bodyStyle);
            r++;
            addKvRow(summary, r++, "Total Test Cases", String.valueOf(results.size()), bodyStyle);
            addKvRow(summary, r++, "Executed",  String.valueOf(executed), bodyStyle);
            addKvRow(summary, r++, "Passed",    String.valueOf(passed),  passStyle);
            addKvRow(summary, r++, "Failed",    String.valueOf(failed),  failStyle);
            addKvRow(summary, r++, "Skipped",   String.valueOf(skipped), skipStyle);
            addKvRow(summary, r++, "Blocked",   String.valueOf(blocked), bodyStyle);
            addKvRow(summary, r++, "Pass Rate", String.format("%.2f%%", passRate), bodyStyle);
            summary.autoSizeColumn(0);
            summary.autoSizeColumn(1);

            // ── Sheet 2: All Tests ────────────────────────────────
            writeTestSheet(wb, "All Tests", results, headerStyle, passStyle, failStyle, skipStyle, bodyStyle);

            // ── Sheet 3: Passed ───────────────────────────────────
            writeTestSheet(wb, "Passed",
                    results.stream().filter(x -> "PASSED".equals(x.get("status"))).collect(Collectors.toList()),
                    headerStyle, passStyle, failStyle, skipStyle, bodyStyle);

            // ── Sheet 4: Failed ───────────────────────────────────
            writeTestSheet(wb, "Failed",
                    results.stream().filter(x -> "FAILED".equals(x.get("status"))).collect(Collectors.toList()),
                    headerStyle, passStyle, failStyle, skipStyle, bodyStyle);

            // ── Sheet 5: Skipped / Blocked ───────────────────────
            List<Map<String, Object>> skippedList = results.stream()
                    .filter(x -> "SKIPPED".equals(x.get("status")) || "BLOCKED".equals(x.get("status")))
                    .collect(Collectors.toList());
            writeTestSheet(wb, "Skipped-Blocked", skippedList, headerStyle, passStyle, failStyle, skipStyle, bodyStyle);

            // Write file
            String filePath = excelDir + "Automation_Test_Report.xlsx";
            try (FileOutputStream fos = new FileOutputStream(filePath)) {
                wb.write(fos);
            }
            log.info("Excel report written to: {}", filePath);

        } catch (IOException e) {
            log.error("Failed to write Excel report: {}", e.getMessage());
        }
    }

    // ─── Helpers ──────────────────────────────────────────────────────────────

    private static void writeTestSheet(XSSFWorkbook wb, String sheetName,
                                        List<Map<String, Object>> rows,
                                        CellStyle headerStyle, CellStyle passStyle,
                                        CellStyle failStyle, CellStyle skipStyle,
                                        CellStyle bodyStyle) {
        XSSFSheet sheet = wb.createSheet(sheetName);
        String[] headers = {"Test ID", "Test Name", "Module", "Status", "Failure Reason", "Duration (ms)", "Timestamp"};
        Row hRow = sheet.createRow(0);
        for (int i = 0; i < headers.length; i++) {
            Cell c = hRow.createCell(i);
            c.setCellValue(headers[i]);
            c.setCellStyle(headerStyle);
        }
        int r = 1;
        for (Map<String, Object> row : rows) {
            Row dataRow = sheet.createRow(r++);
            String status = String.valueOf(row.getOrDefault("status", ""));
            CellStyle rowStyle = "PASSED".equals(status) ? passStyle
                               : "FAILED".equals(status) ? failStyle
                               : "SKIPPED".equals(status) || "BLOCKED".equals(status) ? skipStyle
                               : bodyStyle;
            setCellString(dataRow, 0, row.get("testId"), rowStyle);
            setCellString(dataRow, 1, row.get("testName"), rowStyle);
            setCellString(dataRow, 2, row.get("module"), rowStyle);
            setCellString(dataRow, 3, row.get("status"), rowStyle);
            setCellString(dataRow, 4, row.get("failureReason"), rowStyle);
            setCellString(dataRow, 5, row.get("durationMs"), rowStyle);
            setCellString(dataRow, 6, row.get("timestamp"), rowStyle);
        }
        for (int i = 0; i < headers.length; i++) sheet.autoSizeColumn(i);
        if (rows.size() > 1) {
            sheet.setAutoFilter(new CellRangeAddress(0, rows.size(), 0, headers.length - 1));
        }
    }

    private static void setCellString(Row row, int col, Object value, CellStyle style) {
        Cell c = row.createCell(col);
        c.setCellValue(value == null ? "" : String.valueOf(value));
        c.setCellStyle(style);
    }

    private static void addSummaryRow(XSSFSheet sheet, int rowIdx, String text, CellStyle style) {
        Row row = sheet.createRow(rowIdx);
        Cell c = row.createCell(0);
        c.setCellValue(text);
        c.setCellStyle(style);
    }

    private static void addKvRow(XSSFSheet sheet, int rowIdx, String key, String value, CellStyle style) {
        Row row = sheet.createRow(rowIdx);
        Cell k = row.createCell(0); k.setCellValue(key);
        Cell v = row.createCell(1); v.setCellValue(value); v.setCellStyle(style);
    }

    private static CellStyle createHeaderStyle(XSSFWorkbook wb) {
        XSSFCellStyle style = wb.createCellStyle();
        XSSFFont font = wb.createFont();
        font.setBold(true);
        font.setColor(IndexedColors.WHITE.getIndex());
        style.setFont(font);
        style.setFillForegroundColor(new XSSFColor(new byte[]{(byte) 39, (byte) 124, (byte) 104}, null));
        style.setFillPattern(FillPatternType.SOLID_FOREGROUND);
        style.setBorderBottom(BorderStyle.THIN);
        return style;
    }

    private static CellStyle createStatusStyle(XSSFWorkbook wb, IndexedColors color) {
        XSSFCellStyle style = wb.createCellStyle();
        style.setFillForegroundColor(color.getIndex());
        style.setFillPattern(FillPatternType.SOLID_FOREGROUND);
        style.setBorderBottom(BorderStyle.THIN);
        return style;
    }

    private static CellStyle createBodyStyle(XSSFWorkbook wb) {
        XSSFCellStyle style = wb.createCellStyle();
        style.setBorderBottom(BorderStyle.THIN);
        return style;
    }
}
