package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;

/** SettingsPage — reachable only via the Navigation Drawer (not in BottomNav). */
public class SettingsPage extends BasePage {

    private static final By TEXT_VIEW = By.id("com.sahana.smartlab:id/text_settings");

    public SettingsPage(AndroidDriver driver) {
        super(driver);
    }

    public boolean isTextViewDisplayed() {
        return isPresent(TEXT_VIEW);
    }

    public String getDisplayedText() {
        return getText(TEXT_VIEW);
    }
}
