package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.List;

/**
 * TransformPage — RecyclerView with 16 avatar items + text.
 * This is the start destination of the navigation graph.
 */
public class TransformPage extends BasePage {

    private static final By RECYCLER_VIEW = By.id("com.sahana.smartlab:id/recyclerview_transform");
    private static final By ITEM_IMAGE    = By.id("com.sahana.smartlab:id/image_view_item_transform");
    private static final By ITEM_TEXT     = By.id("com.sahana.smartlab:id/text_view_item_transform");

    public TransformPage(AndroidDriver driver) {
        super(driver);
    }

    public boolean isRecyclerViewDisplayed() {
        return isPresent(RECYCLER_VIEW);
    }

    public List<WebElement> getAllItems() {
        return findAll(ITEM_TEXT);
    }

    public int getVisibleItemCount() {
        try {
            return driver.findElements(ITEM_TEXT).size();
        } catch (Exception e) {
            return 0;
        }
    }

    public List<WebElement> getAllImages() {
        return driver.findElements(ITEM_IMAGE);
    }

    public void scrollDown() {
        driver.executeScript("mobile: scrollGesture", buildScrollArgs("down"));
    }

    public void scrollUp() {
        driver.executeScript("mobile: scrollGesture", buildScrollArgs("up"));
    }

    private java.util.Map<String, Object> buildScrollArgs(String direction) {
        java.util.Map<String, Object> args = new java.util.HashMap<>();
        args.put("elementId", findVisible(RECYCLER_VIEW).getAttribute("elementId") != null
                ? findVisible(RECYCLER_VIEW).getAttribute("elementId")
                : findVisible(RECYCLER_VIEW).getAttribute("id"));
        args.put("direction", direction);
        args.put("percent", 0.75);
        return args;
    }
}
