from __future__ import annotations

import math
import time
from pathlib import Path
from typing import List, Optional

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def create_driver(browser: str = "chrome", download_dir: Optional[Path] = None, width: int = 1440, height: int = 900) -> WebDriver:
    prefs = {}
    if download_dir is not None:
        download_dir.mkdir(parents=True, exist_ok=True)
        prefs = {
            "download.default_directory": str(download_dir.resolve()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        }

    b = browser.lower()
    if b == "edge":
        opts = EdgeOptions()
        opts.page_load_strategy = "eager"
        opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--disable-extensions")
        opts.add_argument("--disable-software-rasterizer")
        opts.add_argument(f"--window-size={width},{height}")
        if prefs:
            opts.add_experimental_option("prefs", prefs)
        driver = webdriver.Edge(options=opts)
    else:
        opts = ChromeOptions()
        opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-gpu")
        opts.add_argument(f"--window-size={width},{height}")
        opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
        if prefs:
            opts.add_experimental_option("prefs", prefs)
        driver = webdriver.Chrome(options=opts)

    driver.set_page_load_timeout(90 if b == "edge" else 45)
    return driver


class SmartLabPage:
    """Reliable Selenium Page Object for SmartLab (Streamlit)."""

    MODULES = [
        "Overview",
        "Buffer Preparation",
        "Unit Converter",
        "Media Preparation",
        "Microbial Growth Simulator",
    ]

    MODULE_H1_EXPECTATION = {
        "Overview": "SmartLab Preparation System",
        "Buffer Preparation": "Buffer Preparation",
        "Unit Converter": "Scientific Unit Converter",
        "Media Preparation": "Media Preparation",
        "Microbial Growth Simulator": "Microbial Growth Simulator",
    }

    def __init__(self, driver: WebDriver, base_url: str) -> None:
        self.driver = driver
        self.base_url = base_url

    def open(self) -> None:
        self.driver.get(self.base_url)
        self.wait_ready()

    def wait_ready(self, timeout: int = 30) -> None:
        wait = WebDriverWait(self.driver, timeout)
        wait.until(lambda d: "SmartLab Pro" in d.title)
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] label')) == 5)
        self.wait_idle(timeout=timeout)

    def wait_idle(self, timeout: int = 20) -> None:
        end = time.time() + timeout
        while time.time() < end:
            running = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stStatusWidget"] [data-testid="stBaseButton-headerNoPadding"], [data-testid="stStatusWidget"] label')
            # Also check data-script-run-state or running status icon text
            status_els = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stStatusWidget"]')
            is_running = any("running" in (el.text or "").lower() for el in status_els)
            if not is_running:
                time.sleep(0.15)
                return
            time.sleep(0.1)

    def ensure_sidebar_open(self) -> None:
        sidebars = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"]')
        if sidebars and sidebars[0].is_displayed():
            # Check aria-expanded or rect width
            rect = self.driver.execute_script("return arguments[0].getBoundingClientRect();", sidebars[0])
            if rect and rect.get("width", 0) > 50 and rect.get("left", -999) >= -5:
                return
        # Click expand button if collapsed
        for sel in [
            '[data-testid="stExpandSidebarButton"]',
            '[data-testid="collapsedControl"] button',
            'button[aria-label*="sidebar" i]',
        ]:
            btns = self.driver.find_elements(By.CSS_SELECTOR, sel)
            for b in btns:
                if b.is_displayed():
                    self.safe_click(b)
                    time.sleep(0.3)
                    return

    def safe_click(self, element: WebElement) -> None:
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        try:
            element.click()
        except (ElementClickInterceptedException, StaleElementReferenceException):
            self.driver.execute_script("arguments[0].click();", element)

    def navigate(self, module_name: str, timeout: int = 20) -> None:
        self.ensure_sidebar_open()
        labels = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] label')
        target = None
        for lbl in labels:
            if module_name.lower() in (lbl.text or "").strip().lower():
                target = lbl
                break
        if target is None:
            raise AssertionError(f"Sidebar module '{module_name}' not found among {[l.text for l in labels]}")
        self.safe_click(target)
        expected_h1 = self.MODULE_H1_EXPECTATION[module_name]
        def _arrived(d):
            checked = d.find_elements(By.CSS_SELECTOR, '[data-testid="stSidebar"] [role="radiogroup"] input[type="radio"]:checked')
            if not checked:
                return False
            lbl_txt = checked[0].find_element(By.XPATH, "./ancestor::label").text.strip().lower()
            hs = d.find_elements(By.TAG_NAME, "h1")
            h1_ok = any(expected_h1.lower() in (h.text or "").lower() for h in hs)
            return (module_name.lower() in lbl_txt) and h1_ok
        WebDriverWait(self.driver, timeout).until(_arrived)
        time.sleep(0.25)
        self.wait_idle(timeout=timeout)

    def get_h1(self) -> str:
        hs = self.driver.find_elements(By.TAG_NAME, "h1")
        return hs[0].text.strip() if hs else ""

    def set_number_input_by_label(self, label_substring: str, value: str) -> None:
        inputs = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"]')
        target_input = None
        for box in inputs:
            lbls = box.find_elements(By.CSS_SELECTOR, 'label, [data-testid="stWidgetLabel"]')
            lbl_text = " ".join(l.text for l in lbls)
            if label_substring.lower() in lbl_text.lower():
                target_input = box.find_element(By.TAG_NAME, "input")
                break
        if target_input is None:
            raise AssertionError(f"Number input '{label_substring}' not found")
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", target_input)
        target_input.click()
        target_input.send_keys(Keys.CONTROL + "a")
        target_input.send_keys(Keys.BACKSPACE)
        target_input.send_keys(str(value))
        target_input.send_keys(Keys.ENTER)
        target_input.send_keys(Keys.TAB)
        time.sleep(0.35)
        self.wait_idle()

    def is_number_input_rejected(self, label_substring: str, min_val: float | None = None, max_val: float | None = None) -> bool:
        inputs = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"]')
        for box in inputs:
            lbls = box.find_elements(By.CSS_SELECTOR, 'label, [data-testid="stWidgetLabel"]')
            if label_substring.lower() in " ".join(l.text for l in lbls).lower():
                inp = box.find_element(By.TAG_NAME, "input")
                aria_inv = inp.get_attribute("aria-invalid") == "true"
                validity_bad = not self.driver.execute_script("return arguments[0].validity.valid;", inp)
                err_txt = "outside the allowed range" in (box.text or "").lower() or "error:" in (box.text or "").lower()
                val = float(inp.get_attribute("value") or 0)
                clamped_min = (min_val is not None and val >= min_val)
                clamped_max = (max_val is not None and val <= max_val)
                if aria_inv or validity_bad or err_txt:
                    return True
                if min_val is not None and max_val is not None:
                    return min_val <= val <= max_val
                if min_val is not None:
                    return clamped_min
                if max_val is not None:
                    return clamped_max
        raise AssertionError(f"Number input '{label_substring}' not found")

    def get_number_input_by_label(self, label_substring: str) -> str:
        inputs = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"]')
        for box in inputs:
            lbls = box.find_elements(By.CSS_SELECTOR, 'label, [data-testid="stWidgetLabel"]')
            if label_substring.lower() in " ".join(l.text for l in lbls).lower():
                return box.find_element(By.TAG_NAME, "input").get_attribute("value") or ""
        raise AssertionError(f"Number input '{label_substring}' not found")

    def click_step_button(self, label_substring: str, direction: str = "up") -> None:
        inputs = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stNumberInput"]')
        for box in inputs:
            lbls = box.find_elements(By.CSS_SELECTOR, 'label, [data-testid="stWidgetLabel"]')
            if label_substring.lower() in " ".join(l.text for l in lbls).lower():
                sel = '[data-testid="stNumberInputStepUp"]' if direction == "up" else '[data-testid="stNumberInputStepDown"]'
                btn = box.find_element(By.CSS_SELECTOR, sel)
                self.safe_click(btn)
                time.sleep(0.35)
                self.wait_idle()
                return
        raise AssertionError(f"Step button for '{label_substring}' not found")

    def select_option(self, label_substring: str, option_text: str) -> None:
        boxes = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSelectbox"]')
        target_box = None
        for box in boxes:
            lbls = box.find_elements(By.CSS_SELECTOR, 'label, [data-testid="stWidgetLabel"]')
            if label_substring.lower() in " ".join(l.text for l in lbls).lower():
                target_box = box
                break
        if target_box is None:
            raise AssertionError(f"Selectbox '{label_substring}' not found")
        trigger = target_box.find_element(By.CSS_SELECTOR, '[role="combobox"], [data-baseweb="select"] > div')
        self.safe_click(trigger)
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[role="option"]'))
        )
        opts = self.driver.find_elements(By.CSS_SELECTOR, '[role="option"]')
        for opt in opts:
            if (opt.text or "").strip() == option_text:
                self.safe_click(opt)
                time.sleep(0.35)
                self.wait_idle()
                return
        raise AssertionError(f"Option '{option_text}' not found in '{label_substring}'; got {[o.text for o in opts]}")

    def get_selectbox_options(self, label_substring: str) -> List[str]:
        boxes = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stSelectbox"]')
        for box in boxes:
            lbls = box.find_elements(By.CSS_SELECTOR, 'label, [data-testid="stWidgetLabel"]')
            if label_substring.lower() in " ".join(l.text for l in lbls).lower():
                trigger = box.find_element(By.CSS_SELECTOR, '[role="combobox"], [data-baseweb="select"] > div')
                self.safe_click(trigger)
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, '[role="option"]'))
                )
                opts = [o.text.strip() for o in self.driver.find_elements(By.CSS_SELECTOR, '[role="option"]')]
                self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                time.sleep(0.2)
                return opts
        raise AssertionError(f"Selectbox '{label_substring}' not found")

    def click_button(self, text_substring: str) -> None:
        btns = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stButton"] button')
        for b in btns:
            if text_substring.lower() in (b.text or "").lower():
                self.safe_click(b)
                time.sleep(0.45)
                self.wait_idle()
                return
        raise AssertionError(f"Button '{text_substring}' not found; available={[b.text for b in btns]}")

    def click_download_and_read_csv(self, download_dir: Path, expected_filename: str, timeout: int = 12) -> str:
        target_file = download_dir / expected_filename
        if target_file.exists():
            target_file.unlink()
        btns = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="stDownloadButton"] button')
        if not btns:
            raise AssertionError("Download button not present")
        self.safe_click(btns[0])
        deadline = time.time() + timeout
        while time.time() < deadline:
            if target_file.exists() and target_file.stat().st_size > 0:
                return target_file.read_text(encoding="utf-8")
            time.sleep(0.25)
        raise AssertionError(f"CSV file '{expected_filename}' was not downloaded to {download_dir}")

    def get_result_panels(self) -> List[dict]:
        for attempt in range(4):
            try:
                panels = self.driver.find_elements(By.CSS_SELECTOR, ".result-panel")
                out = []
                for p in panels:
                    lbl = p.find_element(By.CSS_SELECTOR, ".result-label").text.strip()
                    val = p.find_element(By.CSS_SELECTOR, ".result-value").text.strip()
                    out.append({"label": lbl, "value": val, "full_text": p.text.strip()})
                return out
            except StaleElementReferenceException:
                if attempt == 3:
                    raise
                time.sleep(0.3)
        return []
