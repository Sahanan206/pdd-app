from __future__ import annotations

import pytest
from selenium_suite.run_selenium_suite import execute_selenium_300


@pytest.mark.selenium
def test_execute_300_selenium_suite(streamlit_server: str) -> None:
    """Execute the full 300-case SmartLab Selenium suite via pytest and assert 100% pass."""
    summary = execute_selenium_300(base_url=streamlit_server)
    assert summary["total"] == 300, f"Expected 300 cases, got {summary['total']}"
    assert summary["failed"] == 0, f"{summary['failed']} Selenium test(s) failed; see qa/results/selenium_results.json"
