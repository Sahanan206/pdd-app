from __future__ import annotations

import pytest
from security.run_security_suite import execute_security_300


@pytest.mark.security
def test_execute_300_security_suite(streamlit_server: str) -> None:
    """Execute the 300-case SmartLab non-destructive security suite via pytest."""
    summary = execute_security_300(base_url=streamlit_server)
    assert summary["total"] == 300, f"Expected 300 cases, got {summary['total']}"
    assert summary["failed"] == 0, f"{summary['failed']} Security finding(s) detected; see qa/results/security_results.json"
