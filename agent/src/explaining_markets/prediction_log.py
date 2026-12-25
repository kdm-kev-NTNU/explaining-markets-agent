"""Durable per-asset log of submitted predictions (research queue 15/30).

One small JSON file per scored asset, ``{root}/{quarter}/{event_id}__{ticker}.json``,
on a Modal Volume. A Volume keeps files until they are deleted; a Modal Dict
drops entries after 7 days without reads or writes, which is why the quarter
spread log alone cannot be scored against outcomes later.

A record holds numbers and identifiers only: the LLM samples, their average,
the stacker's part, the submitted percentile and the configuration that made
them. It never holds call facts or preview text.

Writing a record cannot change what was submitted: callers log after the
submit is accepted and swallow any error here.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from explaining_markets.config import (
    anthropic_effort,
    anthropic_model,
    llm_output_mode,
    llm_provider,
    openai_model,
    openai_reasoning_effort,
)
from explaining_markets.dispersion import quarter_key

SCHEMA_VERSION = 1
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def _stacker_sha() -> str | None:
    from explaining_markets import stacker

    for folder in stacker.MODEL_DIRS:
        if folder is not None and (folder / "meta.json").exists():
            return _sha((folder / "meta.json").read_bytes())
    return None


def run_context(system_prompt: str) -> dict[str, Any]:
    """Configuration shared by every record of one run."""
    anthropic = llm_provider() == "anthropic"
    return {
        "provider": llm_provider(),
        "model": anthropic_model() if anthropic else openai_model(),
        "reasoning_effort": anthropic_effort() if anthropic else openai_reasoning_effort(),
        "prompt_sha": _sha(system_prompt.encode("utf-8")),
        "output_mode": llm_output_mode(),
        "stacker_sha": _stacker_sha(),
    }


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def build_record(
    event: Mapping[str, Any], trace: Mapping[str, Any], *, accepted_at: str, context: Mapping[str, Any]
) -> dict[str, Any]:
    """One asset's record from the webhook payload and its prediction trace."""
    stacker_info = trace.get("stacker")
    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": event.get("event_id"),
        "ticker": trace.get("ticker"),
        "event_type": event.get("event_type"),
        "event_datetime": event.get("event_datetime"),
        "quarter": quarter_key(event),
        "source": trace.get("source"),
        "n_samples": trace.get("n_samples"),
        "samples": [float(s) for s in trace.get("samples") or []],
        "p_llm": _number(trace.get("p_llm")),
        "stacker_weight": _number(trace.get("stacker_weight")),
        "stacker": dict(stacker_info) if isinstance(stacker_info, Mapping) else None,
        "p_final": _number(trace.get("p_final")),
        "accepted_at": accepted_at,
        **dict(context),
    }


def record_path(root: Path, record: Mapping[str, Any]) -> Path:
    quarter = _UNSAFE.sub("_", str(record.get("quarter") or "unknown"))
    name = f"{record.get('event_id')}__{record.get('ticker')}"
    return root / quarter / f"{_UNSAFE.sub('_', name)}.json"


def write_record(root: Path, record: Mapping[str, Any]) -> Path:
    """Write one record atomically; a later write for the same asset replaces it."""
    path = record_path(root, record)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(record, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)
    return path


def log_line(record: Mapping[str, Any]) -> str:
    """Compact backup line for the Modal log."""
    keep = ("event_id", "ticker", "quarter", "source", "samples", "p_llm", "p_final")
    stacker_info = record.get("stacker") or {}
    compact = {key: record.get(key) for key in keep}
    compact["stacker"] = stacker_info.get("percentile") if isinstance(stacker_info, Mapping) else None
    return "[PRED] " + json.dumps(compact, separators=(",", ":"))
