package com.sahana.smartlab.automation.utils;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sahana.smartlab.automation.config.ConfigManager;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.poi.ss.usermodel.*;
import org.apache.poi.xssf.usermodel.*;

import java.io.*;
import java.text.SimpleDateFormat;
import java.util.Date;

/**
 * BlockedCatalogueWriter — generates Blocked_Test_Catalogue.xlsx.
 *
 * This file is completely separate from the executable test reports.
 * It is written from the static blocked-test-catalogue.json and contains
 * NO executed, passed, or failed counts — those belong in Report 1.
 *
 * Sheet structure:
 *   Sheet 1: Summary     — module totals and unblock requirements
 *   Sheet 2: All Blocked — full catalogue with Test ID, Name, Priority, Reason, Unblock Requirement
 */
public class BlockedCatalogueWriter {

    private static final Logger log = LogManager.getLogger(BlockedCatalogueWriter.class);
    private static final String CATALOGUE_RESOURCE = "data/blocked-test-catalogue.json";

    private BlockedCatalogueWriter() {}

    public static void write() {
        ConfigManager cfg = ConfigManager.getInstance();
        String excelDir = cfg.getExcelReportDir();
        new File(excelDir).mkdirs();

        JsonNode root;
        try (InputStream in = BlockedCatalogueWriter.class
                .getClassLoader().getResourceAsStream(CATALOGUE_RESOURCE)) {
            if (in == null) {
                log.warn("blocked-test-catalogue.json not found on classpath — skipping blocked catalogue Excel.");
                return;
            }
            root = new ObjectMapper().readTree(in);
        } catch (IOException e) {
            log.error("Failed to read blocked-test-catalogue.json: {}", e.getMessage());
            return;
        }

        try (XSSFWorkbook wb = new XSSFWorkbook()) {

            CellStyle headerStyle  = makeHeaderStyle(wb, new byte[]{(byte)39,(byte)124,(byte)104});
            CellStyle blockedStyle = makeHeaderStyle(wb, new byte[]{(byte)200,(byte)80,(byte)60});
            CellStyle subheadStyle = makeHeaderStyle(wb, new byte[]{(byte)71,(byte)123,(byte)189});
            CellStyle bodyStyle    = makeBodyStyle(wb);
            CellStyle wrapStyle    = makeWrapStyle(wb);

            // ── Sheet 1: Summary ────────────────────────────────────────────
            XSSFSheet summary = wb.createSheet("Summary");
            int r = 0;

            setCell(summary, r++, 0, "SmartLab – Blocked Test Catalogue", headerStyle);
            setCell(summary, r++, 0,
                    "Generated: " + new SimpleDateFormat("yyyy-MM-dd HH:mm:ss").format(new Date()),
                    bodyStyle);
            setCell(summary, r++, 0,
                    "These tests are EXCLUDED from executable test counts and pass rate calculations.",
                    bodyStyle);
            r++;

            JsonNode summaryNode = root.path("summary");
            setCell(summary, r,   0, "Total Blocked Test Cases", headerStyle);
            setCell(summary, r++, 1, String.valueOf(summaryNode.path("totalBlockedTestCases").asInt(0)), blockedStyle);
            setCell(summary, r,   0, "Confirmed Absent Modules", headerStyle);
            setCell(summary, r++, 1, String.valueOf(summaryNode.path("confirmedAbsentModules").asInt(0)), bodyStyle);
            r++;

            setCell(summary, r++, 0, "MODULE BREAKDOWN", subheadStyle);
            String[] colHeaders = {"Module", "Blocked Tests", "Reason (Summary)", "Unblock Requirement"};
            Row hRow = summary.createRow(r++);
            for (int i = 0; i < colHeaders.length; i++) {
                Cell c = hRow.createCell(i);
                c.setCellValue(colHeaders[i]);
                c.setCellStyle(headerStyle);
            }

            JsonNode modules = root.path("blockedModules");
            for (JsonNode mod : modules) {
                Row mr = summary.createRow(r++);
                setCell(mr, 0, mod.path("module").asText(), bodyStyle);
                setCell(mr, 1, String.valueOf(mod.path("totalTestCases").asInt(0)), blockedStyle);
                setCell(mr, 2, truncate(mod.path("blockedReason").asText(), 120), wrapStyle);
                setCell(mr, 3, truncate(mod.path("unblockRequirement").asText(), 180), wrapStyle);
            }

            summary.setColumnWidth(0, 7000);
            summary.setColumnWidth(1, 3500);
            summary.setColumnWidth(2, 18000);
            summary.setColumnWidth(3, 22000);

            // ── Sheet 2: All Blocked Tests ─────────────────────────────────
            XSSFSheet catalogue = wb.createSheet("Blocked Test Catalogue");
            String[] catHeaders = {
                "Test Case ID", "Module", "Test Name", "Priority",
                "Implementation Status", "Blocked Reason (Summary)", "Required Feature",
                "Exact Unblock Requirement"
            };
            Row ch = catalogue.createRow(0);
            for (int i = 0; i < catHeaders.length; i++) {
                Cell c = ch.createCell(i);
                c.setCellValue(catHeaders[i]);
                c.setCellStyle(headerStyle);
            }

            int dr = 1;
            for (JsonNode mod : modules) {
                String moduleName       = mod.path("module").asText();
                String implStatus       = mod.path("implementationStatus").asText("NOT_IMPLEMENTED");
                String reasonSummary    = truncate(mod.path("blockedReason").asText(), 100);
                String requiredFeature  = "Implement " + moduleName + " feature";
                String unblockReq       = truncate(mod.path("unblockRequirement").asText(), 200);

                for (JsonNode tc : mod.path("testCases")) {
                    Row tr = catalogue.createRow(dr++);
                    setCell(tr, 0, tc.path("id").asText(), blockedStyle);
                    setCell(tr, 1, moduleName, bodyStyle);
                    setCell(tr, 2, tc.path("name").asText(), bodyStyle);
                    setCell(tr, 3, tc.path("priority").asText("P2"), bodyStyle);
                    setCell(tr, 4, implStatus, bodyStyle);
                    setCell(tr, 5, reasonSummary, wrapStyle);
                    setCell(tr, 6, requiredFeature, bodyStyle);
                    setCell(tr, 7, unblockReq, wrapStyle);
                }
            }

            catalogue.setColumnWidth(0, 4000);
            catalogue.setColumnWidth(1, 5500);
            catalogue.setColumnWidth(2, 16000);
            catalogue.setColumnWidth(3, 2500);
            catalogue.setColumnWidth(4, 5500);
            catalogue.setColumnWidth(5, 15000);
            catalogue.setColumnWidth(6, 7000);
            catalogue.setColumnWidth(7, 20000);

            String path = excelDir + "Blocked_Test_Catalogue.xlsx";
            try (FileOutputStream fos = new FileOutputStream(path)) {
                wb.write(fos);
            }
            log.info("Blocked catalogue Excel written to: {}", path);

        } catch (IOException e) {
            log.error("Failed to write Blocked_Test_Catalogue.xlsx: {}", e.getMessage());
        }
    }

    // ── Helpers ───────────────────────────────────────────────────────────────

    private static void setCell(XSSFSheet sheet, int row, int col, String value, CellStyle style) {
        Row r = sheet.getRow(row);
        if (r == null) r = sheet.createRow(row);
        Cell c = r.createCell(col);
        c.setCellValue(value == null ? "" : value);
        c.setCellStyle(style);
    }

    private static void setCell(Row row, int col, String value, CellStyle style) {
        Cell c = row.createCell(col);
        c.setCellValue(value == null ? "" : value);
        c.setCellStyle(style);
    }

    private static String truncate(String s, int max) {
        if (s == null) return "";
        return s.length() > max ? s.substring(0, max) + "…" : s;
    }

    private static CellStyle makeHeaderStyle(XSSFWorkbook wb, byte[] rgb) {
        XSSFCellStyle style = wb.createCellStyle();
        XSSFFont font = wb.createFont();
        font.setBold(true);
        font.setColor(IndexedColors.WHITE.getIndex());
        style.setFont(font);
        style.setFillForegroundColor(new XSSFColor(rgb, null));
        style.setFillPattern(FillPatternType.SOLID_FOREGROUND);
        style.setBorderBottom(BorderStyle.THIN);
        style.setWrapText(false);
        return style;
    }

    private static CellStyle makeBodyStyle(XSSFWorkbook wb) {
        XSSFCellStyle style = wb.createCellStyle();
        style.setBorderBottom(BorderStyle.THIN);
        style.setWrapText(false);
        return style;
    }

    private static CellStyle makeWrapStyle(XSSFWorkbook wb) {
        XSSFCellStyle style = wb.createCellStyle();
        style.setBorderBottom(BorderStyle.THIN);
        style.setWrapText(true);
        return style;
    }
}
