"""Pytest path setup: web/ er root for `app`-pakken."""

from __future__ import annotations

import sys
from datetime import UTC
from pathlib import Path

import pytest

WEB_ROOT = Path(__file__).resolve().parents[1]
if str(WEB_ROOT) not in sys.path:
    sys.path.insert(0, str(WEB_ROOT))


@pytest.fixture
def admin_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sett admin-credentials for tester som trenger innlogging."""
    monkeypatch.setenv("ADMIN_USERNAME", "ADMIN")
    monkeypatch.setenv("ADMIN_PASSWORD", "FUTURE")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret-not-for-prod")


def write_timed_archive(path: Path, n: int = 64, seed: int = 4) -> Path:
    """Synthetic gzip-JSONL archive with timestamps and option stats for 3b CLIs."""
    import gzip
    import json
    import random
    from datetime import datetime, timedelta

    rng = random.Random(seed)
    facts_rng = random.Random(seed + 1)  # separate stream: other fields stay as before
    start = datetime(2026, 7, 6, 20, 0, tzinfo=UTC)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for i in range(n):
            ticker = f"T{i}"
            vol = 0.04 + 0.08 * rng.random()
            record = {
                "event_id": f"ea_{i}",
                "event_datetime": (start + timedelta(days=i // 2, hours=i % 2)).isoformat(),
                "focal_assets": [{"identifier_value": ticker}],
                "event_returns": {ticker: {"car1": rng.gauss(0.0, 0.05)}},
                "metrics": {
                    "earnings_surprise": {"surprise": rng.gauss(0.0, 0.01), "surprise_status": "ok"}
                },
                "disclosure": {
                    "items": [
                        {
                            "id": "earnings-call-facts",
                            "kind": "facts",
                            "content": [
                                "Revenue grew and beat estimates."
                                if facts_rng.random() > 0.5
                                else "Revenue declined on weak demand.",
                                "The company raised guidance."
                                if facts_rng.random() > 0.5
                                else "The company lowered guidance.",
                            ],
                        },
                        {
                            "id": "earnings-preview",
                            "kind": "text",
                            "content": (
                                f"# T{i} preview\n**Last price:** ${20 + i}.00 · "
                                f"Market cap ≈ ${1 + i}.5B · 52-wk range $10.00–${60 + i}.00\n"
                            ),
                        },
                        {
                            "id": "option-implied-stats",
                            "kind": "stats",
                            "content": {
                                "implied_earnings_volatility": {"value": vol, "status": "ok"},
                                "implied_absolute_earnings_move": {
                                    "value": vol / (1.0 + rng.random()),
                                    "status": "ok",
                                },
                            },
                        }
                    ]
                },
            }
            handle.write(json.dumps(record) + "\n")
    return path


@pytest.fixture
def timed_archive(tmp_path: Path) -> Path:
    return write_timed_archive(tmp_path / "timed.jsonl.gz")
