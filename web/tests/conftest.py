"""Fixtures for the web app tests (web/pyproject.toml puts web/ on the path)."""

from __future__ import annotations

import pytest


@pytest.fixture
def admin_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sett admin-credentials for tester som trenger innlogging."""
    monkeypatch.setenv("ADMIN_USERNAME", "ADMIN")
    monkeypatch.setenv("ADMIN_PASSWORD", "FUTURE")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret-not-for-prod")
