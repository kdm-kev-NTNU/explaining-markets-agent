"""Shared synthetic test data for the research tests."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path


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
                "metrics": {"earnings_surprise": {"surprise": rng.gauss(0.0, 0.01), "surprise_status": "ok"}},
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
                        },
                    ]
                },
            }
            handle.write(json.dumps(record) + "\n")
    return path


def add_baselines(path: Path, models: tuple[str, ...] = ("test/llm",), seed: int = 9) -> Path:
    """Add organiser-style baseline predictions that track car1 with noise."""
    import gzip
    import json
    import random

    rng = random.Random(seed)
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle if line.strip()]
    for record in records:
        ticker = record["focal_assets"][0]["identifier_value"]
        car1 = record["event_returns"][ticker]["car1"]
        record["baseline_predictions"] = {
            model: {ticker: min(1.0, max(0.0, 0.5 + 4 * car1 + rng.gauss(0, 0.1)))} for model in models
        }
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record) + "\n")
    return path


WORDS_UP = ["Revenue grew and beat estimates on strong demand.", "The company raised guidance."]
WORDS_DOWN = ["Revenue declined on weak demand.", "The company lowered guidance on headwinds."]


def write_quarter(path: Path, quarter_start: datetime, n: int, seed: int) -> Path:
    """Synthetic quarter where call-facts tone moves car1 (for the fitted-model tests)."""
    import gzip
    import json
    import random
    from datetime import timedelta

    rng = random.Random(seed)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for i in range(n):
            up = rng.random() > 0.5
            tone_effect = 0.02 if up else -0.02
            ticker = f"T{seed}_{i}"
            cap = 10 ** rng.uniform(8, 12)
            record = {
                "event_id": f"ea_{seed}_{i}",
                "event_datetime": (quarter_start + timedelta(days=i % 60, hours=i % 3)).isoformat(),
                "focal_assets": [{"identifier_value": ticker}],
                "event_returns": {ticker: {"car1": tone_effect + rng.gauss(0.0, 0.03)}},
                "metrics": {"earnings_surprise": {"surprise": rng.gauss(0, 0.01), "surprise_status": "ok"}},
                "disclosure": {
                    "items": [
                        {"id": "earnings-call-facts", "kind": "facts", "content": WORDS_UP if up else WORDS_DOWN},
                        {
                            "id": "earnings-preview",
                            "kind": "text",
                            "content": f"**Last price:** $50 · Market cap ≈ ${cap / 1e9:.2f}B · 52-wk range $20–$80",
                        },
                    ]
                },
            }
            handle.write(json.dumps(record) + "\n")
    return path
