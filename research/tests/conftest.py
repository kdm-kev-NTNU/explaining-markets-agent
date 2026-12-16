"""Fixtures shared by the research tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.helpers import write_timed_archive


@pytest.fixture
def timed_archive(tmp_path: Path) -> Path:
    return write_timed_archive(tmp_path / "timed.jsonl.gz")
