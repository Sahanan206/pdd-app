package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;

/** SlideshowPage — single TextView displaying placeholder text. */
public class SlideshowPage extends BasePage {

    private static final By TEXT_VIEW = By.id("com.sahana.smartlab:id/text_slideshow");

    public SlideshowPage(AndroidDriver driver) {
        super(driver);
    }

    public boolean isTextViewDisplayed() {
        return isPresent(TEXT_VIEW);
    }

    public String getDisplayedText() {
        return getText(TEXT_VIEW);
    }

    public boolean textIsNotEmpty() {
        String t = getDisplayedText();
        return t != null && !t.trim().isEmpty();
    }
}
