package com.sahana.smartlab.automation.pages;

import io.appium.java_client.android.AndroidDriver;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

import java.util.List;

/**
 * MainActivityPage — represents the root activity.
 * Contains locators for Toolbar, NavigationDrawer, BottomNav, and FAB.
 *
 * Resource IDs are prefixed with the app package: com.sahana.smartlab
 */
public class MainActivityPage extends BasePage {

    // ── Locators ───────────────────────────────────────────────────────────────
    private static final By TOOLBAR           = By.id("com.sahana.smartlab:id/toolbar");
    private static final By DRAWER_LAYOUT     = By.id("com.sahana.smartlab:id/drawer_layout");
    private static final By FAB               = By.id("com.sahana.smartlab:id/fab");
    private static final By BOTTOM_NAV        = By.id("com.sahana.smartlab:id/bottom_nav_view");
    private static final By NAV_HOST_FRAGMENT = By.id("com.sahana.smartlab:id/nav_host_fragment_content_main");
    private static final By COORDINATOR       = By.id("com.sahana.smartlab:id/coordinator_layout");

    // BottomNav items — using text matcher (locale-safe alternative)
    private static final By BOT_TRANSFORM     = By.xpath("//*[@text='Transform']");
    private static final By BOT_REFLOW        = By.xpath("//*[@text='Reflow']");
    private static final By BOT_SLIDESHOW     = By.xpath("//*[@text='Slideshow']");

    // Drawer nav items
    private static final By DRAWER_TRANSFORM  = By.xpath("//*[@resource-id='com.sahana.smartlab:id/nav_transform']");
    private static final By DRAWER_REFLOW     = By.xpath("//*[@resource-id='com.sahana.smartlab:id/nav_reflow']");
    private static final By DRAWER_SLIDESHOW  = By.xpath("//*[@resource-id='com.sahana.smartlab:id/nav_slideshow']");
    private static final By DRAWER_SETTINGS   = By.xpath("//*[@resource-id='com.sahana.smartlab:id/nav_settings']");

    // Hamburger / overflow
    private static final By HAMBURGER         = By.xpath(
            "//android.widget.ImageButton[@content-desc='Open navigation drawer']");
    private static final By OVERFLOW_MENU     = By.xpath(
            "//android.widget.ImageView[@content-desc='More options']");
    private static final By SETTINGS_OVERFLOW = By.xpath("//*[@text='Settings']");

    public MainActivityPage(AndroidDriver driver) {
        super(driver);
    }

    // ── Toolbar ────────────────────────────────────────────────────────────────
    public boolean isToolbarVisible()      { return isPresent(TOOLBAR); }
    public WebElement getToolbar()         { return findVisible(TOOLBAR); }

    // ── Bottom Navigation ──────────────────────────────────────────────────────
    public boolean isBottomNavVisible()    { return isPresent(BOTTOM_NAV); }
    public void tapTransformTab()          { tap(BOT_TRANSFORM); }
    public void tapReflowTab()             { tap(BOT_REFLOW); }
    public void tapSlideshowTab()          { tap(BOT_SLIDESHOW); }

    // ── Navigation Drawer ──────────────────────────────────────────────────────
    public boolean isDrawerPresent()       { return isPresent(DRAWER_LAYOUT); }

    public void openDrawer() {
        log.debug("Opening navigation drawer");
        if (isPresent(HAMBURGER)) {
            tap(HAMBURGER);
        } else {
            // Swipe from left edge to open drawer
            driver.executeScript("mobile: swipeGesture", buildSwipeArgs());
        }
    }

    public void tapDrawerTransform()  { tap(DRAWER_TRANSFORM); }
    public void tapDrawerReflow()     { tap(DRAWER_REFLOW); }
    public void tapDrawerSlideshow()  { tap(DRAWER_SLIDESHOW); }
    public void tapDrawerSettings()   { tap(DRAWER_SETTINGS); }

    // ── FAB ────────────────────────────────────────────────────────────────────
    public boolean isFabVisible()          { return isPresent(FAB); }
    public void tapFab()                   { tap(FAB); }

    // ── App state helpers ──────────────────────────────────────────────────────
    public boolean isMainActivityLoaded() {
        return isPresent(TOOLBAR) || isPresent(BOTTOM_NAV);
    }

    public boolean isNavHostFragmentPresent() {
        return isPresent(NAV_HOST_FRAGMENT);
    }

    // ── Overflow menu ──────────────────────────────────────────────────────────
    public void openOverflowMenu()         { tap(OVERFLOW_MENU); }
    public void tapSettingsFromOverflow()  { tap(SETTINGS_OVERFLOW); }

    // ─────────────────────────────────────────────────────────────────────────
    private java.util.Map<String, Object> buildSwipeArgs() {
        java.util.Map<String, Object> args = new java.util.HashMap<>();
        args.put("direction", "right");
        args.put("percent", 0.75);
        args.put("left", 0);
        args.put("top", 400);
        args.put("width", 10);
        args.put("height", 400);
        return args;
    }
}
