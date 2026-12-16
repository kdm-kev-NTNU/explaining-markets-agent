"""Queue 23: size and momentum read from the earnings preview text.

Jansen ch. 4; Bali, Engle and Murray ch. 11. No external data source is used
(decision 2026-12-15): both factors come from the preview the organisers
attach to the event.

- Size: market capitalisation in USD, from "Market cap ≈ $5.70B" and similar.
- Momentum: position of the last price inside the 52-week range,
  (price − low) / (high − low), as in George and Hwang's 52-week-high
  momentum. Free-text year-to-date moves are too sparse to use.

Trials (frozen in preview_factors_plan.md before any archive run):
- 23A: prediction = 1 − rank(market cap); missing → 0.5.
- 23B: prediction = rank(52-week position); missing → 0.5.

Ranks are robust to outliers, so these standalone arms need no winsorizing;
queue 18 applies when the raw values feed a fitted model. Archived previews
are not strictly point-in-time (queue 7), so an archive gain is an upper
bound. No language model is called and the live agent is not touched.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from em_research import archive as archive_mod
from em_research import implied_move
from em_research import surprise_convexity as convexity
from em_research import validation_hygiene as hygiene

PREVIEW_ID = "earnings-preview"
TRIAL_23A = "23A"
TRIAL_23B = "23B"
TRIALS = (TRIAL_23A, TRIAL_23B)
FAMILY = "23"
PLAN = "research/plans/preview_factors_plan.md"
CUTOFF_ASSUMPTION = "unknown"
MISSING = 0.5
HEAD_LINES = 25
PRICE_SLACK = 0.15

_NUM = r"\$\s?(\d[\d,]*(?:\.\d+)?)"
_DASH = r"(?:–|—|-|‑|‐|to)"
_UNITS = {
    "trillion": 1e12,
    "tn": 1e12,
    "t": 1e12,
    "billion": 1e9,
    "bn": 1e9,
    "b": 1e9,
    "million": 1e6,
    "mn": 1e6,
    "m": 1e6,
}
_CAP_WORD = r"(?:market\s+cap(?:italization|italisation)?|mkt\.?\s*cap)"
_UNIT = r"(trillion|billion|million|tn|bn|mn|T|B|M)\b"
# Between the phrase and the number: punctuation and a few linking words only,
# so "market cap company with $0.1M of revenue" does not match.
_CAP_FILLER = (
    r"(?:[^\w$\n]|\b(?:is|of|was|at|about|roughly|approx(?:imately)?|near|around|just"
    r"|sits|between|stands|currently|now|only)\b){0,12}?"
)
_CAP_RE = re.compile(_CAP_WORD + _CAP_FILLER + _NUM + r"\s*" + _UNIT, re.IGNORECASE)
# "a ~$18M market cap company"
_CAP_BEFORE_RE = re.compile(_NUM + r"\s*" + _UNIT + r"[^\w$\n]{0,3}" + _CAP_WORD, re.IGNORECASE)
_RANGE_RE = re.compile(
    r"52[\s\-‐‑–]?(?:wk|week)[^$\n]{0,30}?" + _NUM + r"\s*" + _DASH + r"\s*\$?\s?(\d[\d,]*(?:\.\d+)?)",
    re.IGNORECASE,
)
_PRICE_RE = re.compile(
    r"(?:last\s+price|share\s+price|stock\s+price|price(?!\s*targets?)|stock|closed\s+at|close"
    r"|enters\s+the\s+print\s+at|trad(?:es|ing)\s+at)[^$\n]{0,15}?"
    + _NUM,
    re.IGNORECASE,
)


@dataclass(frozen=True)
class PreviewFactors:
    market_cap: float | None
    price: float | None
    low_52w: float | None
    high_52w: float | None
    position_52w: float | None


def _number(text: str) -> float | None:
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def parse_market_cap(text: str) -> float | None:
    """Market cap in USD from the earliest matching phrase, or None."""
    candidates = [m for m in (_CAP_RE.search(text), _CAP_BEFORE_RE.search(text)) if m]
    if not candidates:
        return None
    match = min(candidates, key=lambda m: m.start())
    value = _number(match.group(1))
    unit = _UNITS.get(match.group(2).lower())
    if value is None or unit is None or value <= 0:
        return None
    return value * unit


def parse_52w_range(text: str) -> tuple[float, float] | None:
    """(low, high) of the first 52-week range with low < high, or None."""
    match = _RANGE_RE.search(text)
    if not match:
        return None
    low = _number(match.group(1))
    high = _number(match.group(2))
    if low is None or high is None or not 0 < low < high:
        return None
    return low, high


def parse_last_price(text: str) -> float | None:
    """First price-like dollar figure in the preview header, or None."""
    head = "\n".join(text.splitlines()[:HEAD_LINES])
    match = _PRICE_RE.search(head)
    if not match:
        return None
    value = _number(match.group(1))
    return value if value is not None and value > 0 else None


def range_position(price: float | None, low: float | None, high: float | None) -> float | None:
    """(price − low) / (high − low) in [0, 1]; None when the price is implausible."""
    if price is None or low is None or high is None or not 0 < low < high:
        return None
    if price < low * (1 - PRICE_SLACK) or price > high * (1 + PRICE_SLACK):
        return None
    return min(1.0, max(0.0, (price - low) / (high - low)))


def extract(text: str | None) -> PreviewFactors:
    if not isinstance(text, str) or not text.strip():
        return PreviewFactors(None, None, None, None, None)
    cap = parse_market_cap(text)
    window = parse_52w_range(text)
    price = parse_last_price(text)
    low, high = window if window else (None, None)
    return PreviewFactors(cap, price, low, high, range_position(price, low, high))


def load_previews(path: str | Path) -> dict[str, str]:
    """event_id → preview markdown for events that carry one."""
    out: dict[str, str] = {}
    for record in archive_mod.read_jsonl_gz(path):
        event_id = record.get("event_id")
        disclosure = record.get("disclosure")
        if not isinstance(event_id, str) or not isinstance(disclosure, Mapping):
            continue
        items = disclosure.get("items")
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, Mapping) and item.get("id") == PREVIEW_ID:
                content = item.get("content")
                if isinstance(content, str) and content.strip():
                    out[event_id] = content
                break
    return out


def _rank_or_missing(values: Sequence[float | None]) -> list[float]:
    indexed = [(i, float(v)) for i, v in enumerate(values) if v is not None]
    out = [MISSING] * len(values)
    if not indexed:
        return out
    ranks = archive_mod.percentile_ranks([v for _, v in indexed])
    for (i, _), rank in zip(indexed, ranks, strict=True):
        out[i] = rank
    return out


def predictions(
    trial_id: str,
    rows: Sequence[archive_mod.ArchiveRow],
    factors: Mapping[str, PreviewFactors],
) -> list[float]:
    """Frozen prediction vector. factors maps event_id → extracted factors."""
    empty = PreviewFactors(None, None, None, None, None)
    found = [factors.get(row.event_id, empty) for row in rows]
    if trial_id == TRIAL_23A:
        ranks = _rank_or_missing([f.market_cap for f in found])
        return [MISSING if f.market_cap is None else 1.0 - r for f, r in zip(found, ranks, strict=True)]
    if trial_id == TRIAL_23B:
        return _rank_or_missing([f.position_52w for f in found])
    raise ValueError(f"unknown trial {trial_id!r}")


def offline_arms(
    surprise_pct: Sequence[float],
    rows: Sequence[archive_mod.ArchiveRow],
    factors: Mapping[str, PreviewFactors],
) -> dict[str, list[float]]:
    """Every offline arm run so far, for PBO: surprise-only, 13A, 13B, 24A, 23A, 23B."""
    arms = implied_move.offline_arms(surprise_pct, rows)
    for trial_id in TRIALS:
        arms[trial_id] = predictions(trial_id, rows, factors)
    return arms


def coverage(rows: Sequence[archive_mod.ArchiveRow], factors: Mapping[str, PreviewFactors]) -> dict[str, int]:
    """Feature coverage only. Reads no outcome."""
    found = [factors.get(row.event_id) for row in rows]
    return {
        "rows": len(rows),
        "with_preview": sum(1 for f in found if f is not None),
        "with_market_cap": sum(1 for f in found if f and f.market_cap is not None),
        "with_52w_range": sum(1 for f in found if f and f.low_52w is not None),
        "with_price": sum(1 for f in found if f and f.price is not None),
        "with_52w_position": sum(1 for f in found if f and f.position_52w is not None),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 23 size and momentum from the preview.")
    parser.add_argument("--archive", type=Path, help="Path to a gzip-JSONL archive file")
    parser.add_argument("--coverage", action="store_true", help="Feature coverage only, no outcomes")
    parser.add_argument("--run", action="store_true", help="Run 23A and 23B on the archive")
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--record", action="store_true", help="Append to the queue 17 ledger")
    parser.add_argument("--ledger", type=Path, help="Ledger path (default results/trials.jsonl)")
    args = parser.parse_args(argv)
    if args.record and not args.run:
        print("refusing: --record requires --run", file=sys.stderr)
        return 2
    if (args.run or args.coverage) and args.archive is None:
        print("refusing: --run and --coverage need --archive PATH", file=sys.stderr)
        return 2
    if not (args.run or args.coverage):
        print(f"trial={TRIAL_23A},{TRIAL_23B}")
        print(f"missing={MISSING}")
        print(f"cutoff_assumption={CUTOFF_ASSUMPTION}")
        print("prompt=unchanged")
        return 0
    rows = archive_mod.load_rows(args.archive)
    previews = load_previews(args.archive)
    factors = {event_id: extract(text) for event_id, text in previews.items()}
    print(f"archive={args.archive}")
    for key, value in coverage(rows, factors).items():
        print(f"{key}={value}")
    if not args.run:
        return 0
    y, surprise_pct, rows = archive_mod.with_percentiles(rows)
    print("prompt=unchanged")
    results = {}
    for trial_id in TRIALS:
        pred = predictions(trial_id, rows, factors)
        result = hygiene.paired_delta_delta(
            list(y), list(surprise_pct), pred, list(surprise_pct), n_boot=args.n_boot, seed=args.seed
        )
        results[trial_id] = result
        convexity._print_result(trial_id, result)
    if args.record:
        from em_research import trial_ledger as ledger

        times = [archive_mod.parse_datetime(row.event_datetime) for row in rows]
        diagnostics = ledger.family_diagnostics(
            y,
            surprise_pct,
            times,  # type: ignore[arg-type]
            [row.event_id for row in rows],
            offline_arms(surprise_pct, rows, factors),
            TRIALS,
        )
        sha = ledger.file_sha256(args.archive)
        commit = ledger.git_commit()
        for trial_id in TRIALS:
            entry = ledger.make_entry(
                results[trial_id],
                trial_id=trial_id,
                family=FAMILY,
                seed=args.seed,
                plan=PLAN,
                archive=Path(args.archive).name,
                archive_sha256=sha,
                commit=commit,
                diagnostics=diagnostics[trial_id],
            )
            ledger.append(entry, args.ledger or ledger.LEDGER_PATH)
            extra = " ".join(f"{k}={v:.6f}" for k, v in diagnostics[trial_id].items())
            print(f"recorded={trial_id} {extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
