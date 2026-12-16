"""Repository locations used by the research modules (one place, not per-module parents[...])."""

from __future__ import annotations

from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[2]
REPO = RESEARCH.parent
DATA = REPO / "data"
ARCHIVE_CACHE = DATA / "archive"
RESULTS = RESEARCH / "results"
PLANS = RESEARCH / "plans"
REPLAY_ARMS = RESEARCH / "replay_arms"
