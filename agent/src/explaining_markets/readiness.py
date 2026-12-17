"""Pre-quarter readiness check: replay archived events through the live pipeline.

Pure helpers for agent/tools/readiness_check.py. The script runs real
archived bundles through ``predict.predict_with_trace`` on the live Modal image
with the live model settings, without submitting anything, and judges whether
every event took the LLM path within the deadline.

The replayed payload carries no outcome: returns, metrics and the organisers'
baseline predictions are dropped before the model sees the event.
"""

from __future__ import annotations

import gzip
import json
import random
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

FACTS_ID = "earnings-call-facts"
PREVIEW_ID = "earnings-preview"
OPTION_STATS_ID = "option-implied-stats"
DEADLINE_SECONDS = 240.0  # 5-minute window, with the organisers' baseline margin
REPLAY_URL = "https://replay.invalid/materials"
_PAYLOAD_FIELDS = ("event_id", "event_type", "event_datetime", "timing_category", "focal_assets")


def event_from_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Webhook-shaped payload for an archived event, without any outcome field."""
    event = {key: record.get(key) for key in _PAYLOAD_FIELDS if key in record}
    event["information_url"] = REPLAY_URL
    return event


def bundle_kind(record: Mapping[str, Any]) -> str | None:
    """'preview+stats', 'preview' or 'facts', by the materials present; None without call facts."""
    items = (record.get("disclosure") or {}).get("items") or []
    ids = {item.get("id") for item in items if isinstance(item, Mapping)}
    if FACTS_ID not in ids:
        return None
    if PREVIEW_ID in ids:
        return "preview+stats" if OPTION_STATS_ID in ids else "preview"
    return "facts"


def select_records(records: Iterable[Mapping[str, Any]], n: int = 20, seed: int = 0) -> list[dict[str, Any]]:
    """Deterministic sample spread over bundle kinds (round-robin, seeded shuffle within each)."""
    by_kind: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        kind = bundle_kind(record)
        if kind is not None:
            by_kind.setdefault(kind, []).append(dict(record))
    rng = random.Random(seed)
    pools = []
    for kind in sorted(by_kind):
        pool = sorted(by_kind[kind], key=lambda r: str(r.get("event_id")))
        rng.shuffle(pool)
        pools.append(pool)
    picked: list[dict[str, Any]] = []
    while len(picked) < n and any(pools):
        for pool in pools:
            if pool and len(picked) < n:
                picked.append(pool.pop())
    return picked


def load_records(path: Path) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def flags_for(result: Mapping[str, Any], deadline_s: float = DEADLINE_SECONDS) -> list[str]:
    """What is wrong with one replayed event; empty when it ran as in production."""
    flags: list[str] = []
    if result.get("error"):
        return [f"error: {result['error']}"]
    for trace in result.get("traces") or []:
        ticker = trace.get("ticker")
        if trace.get("source") != "llm":
            flags.append(f"{ticker}: source {trace.get('source')}")
        samples, wanted = trace.get("samples") or [], trace.get("n_samples") or 0
        if len(samples) < wanted:
            flags.append(f"{ticker}: {len(samples)}/{wanted} samples")
        stacker_info = trace.get("stacker")
        if result.get("has_facts") and trace.get("source") == "llm":
            if (trace.get("stacker_weight") or 0) > 0 and (not stacker_info or "skipped" in stacker_info):
                flags.append(f"{ticker}: stacker not applied")
            elif stacker_info and "history" in stacker_info and stacker_info["history"] is None:
                flags.append(f"{ticker}: stacker history table missing")
    if not result.get("traces"):
        flags.append("no prediction")
    if (result.get("seconds") or 0.0) >= deadline_s:
        flags.append(f"latency {result.get('seconds'):.0f}s")
    for line in result.get("log_lines") or []:
        if line.startswith(("[WARN]", "[ERROR]")):
            flags.append(line[:120])
    return flags


def verdict(results: Sequence[Mapping[str, Any]], deadline_s: float = DEADLINE_SECONDS) -> tuple[bool, list[str]]:
    """(all clean, flags prefixed with the event id)."""
    flags = [f"{r.get('event_id')}: {f}" for r in results for f in flags_for(r, deadline_s)]
    return not flags, flags


def sample_records(records: Iterable[Mapping[str, Any]], n: int, seed: int = 0) -> list[dict[str, Any]]:
    """Uniform seeded sample of scored events with call facts (for paired replay comparisons)."""
    pool = sorted(
        (dict(r) for r in records if bundle_kind(r) is not None and r.get("return_status") == "ok"),
        key=lambda r: str(r.get("event_id")),
    )
    random.Random(seed).shuffle(pool)
    return pool[:n]
