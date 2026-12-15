"""Load one quarter of the Explaining Markets historical archive.

Reads gzip-JSONL event records into typed rows for offline 3b trials. Rows
without a usable car1 or earnings surprise are rejected explicitly. Missing
option stats become None, never 0.

This module does not call a language model and does not change the live agent.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

OPTION_STATS_ID = "option-implied-stats"
DEFAULT_API_BASE = "https://api.explainingmarkets.ai/v1"
DEFAULT_CACHE = Path(__file__).resolve().parents[2] / "data" / "archive"


@dataclass(frozen=True)
class ArchiveRow:
    """One scored (event, asset) outcome with optional pre-release option stats.

    The last three fields were added for time-aware 3b tools (queue 16, 19).
    They default to None so rows built positionally by older code stay valid.
    """

    event_id: str
    ticker: str
    car1: float
    surprise: float
    implied_vol: float | None
    implied_abs_move: float | None
    event_datetime: str | None = None
    quarter: str | None = None
    skew_25d: float | None = None


class ArchiveSchemaError(ValueError):
    """Raised when a file has events but none carry both car1 and surprise."""


def quarter_of(raw: object) -> str | None:
    """Calendar quarter of an ISO timestamp, or None when it is missing."""
    if not isinstance(raw, str) or len(raw) < 7 or raw[4] != "-":
        return None
    try:
        year = int(raw[0:4])
        month = int(raw[5:7])
    except ValueError:
        return None
    if not 1 <= month <= 12:
        return None
    return f"{year}Q{(month - 1) // 3 + 1}"


def date_of(raw: object) -> str | None:
    """YYYY-MM-DD of an ISO timestamp, or None when it is missing."""
    if not isinstance(raw, str) or len(raw) < 10 or raw[4] != "-" or raw[7] != "-":
        return None
    try:
        year = int(raw[0:4])
        month = int(raw[5:7])
        day = int(raw[8:10])
    except ValueError:
        return None
    if not 1 <= month <= 12 or not 1 <= day <= 31:
        return None
    return f"{year:04d}-{month:02d}-{day:02d}"


def parse_datetime(raw: object) -> datetime | None:
    """Timezone-aware datetime of an ISO timestamp. Naive values are read as UTC."""
    if not isinstance(raw, str) or not raw:
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value


def read_jsonl_gz(path: str | Path) -> Iterator[dict]:
    """Yield each JSON object from a gzip-JSONL file, skipping blank lines."""
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                yield json.loads(line)


def _stat_value(block: object) -> float | None:
    if not isinstance(block, dict) or block.get("status") != "ok":
        return None
    value = block.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _option_stats(
    record: Mapping[str, object],
) -> tuple[float | None, float | None, float | None]:
    """(implied vol, implied abs move, 25-delta skew); each None when missing."""
    disclosure = record.get("disclosure")
    if not isinstance(disclosure, Mapping):
        return None, None, None
    items = disclosure.get("items")
    if not isinstance(items, list):
        return None, None, None
    for item in items:
        if not isinstance(item, Mapping) or item.get("id") != OPTION_STATS_ID:
            continue
        content = item.get("content")
        if not isinstance(content, Mapping):
            return None, None, None
        return (
            _stat_value(content.get("implied_earnings_volatility")),
            _stat_value(content.get("implied_absolute_earnings_move")),
            _stat_value(content.get("skew_25_delta")),
        )
    return None, None, None


def _surprise(record: Mapping[str, object]) -> float | None:
    metrics = record.get("metrics")
    if not isinstance(metrics, Mapping):
        return None
    block = metrics.get("earnings_surprise")
    if not isinstance(block, Mapping) or block.get("surprise_status") != "ok":
        return None
    value = block.get("surprise")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def iter_scored_rows(records: Iterable[Mapping[str, object]]) -> Iterator[ArchiveRow]:
    """Yield rows that have both car1 and surprise. Missing option stats stay None."""
    for record in records:
        event_id = record.get("event_id")
        if not isinstance(event_id, str) or not event_id:
            continue
        surprise = _surprise(record)
        if surprise is None:
            continue
        returns = record.get("event_returns")
        if not isinstance(returns, Mapping):
            continue
        vol, move, skew = _option_stats(record)
        raw_dt = record.get("event_datetime")
        event_dt = raw_dt if isinstance(raw_dt, str) and raw_dt else None
        assets = record.get("focal_assets")
        if not isinstance(assets, list):
            continue
        for asset in assets:
            if not isinstance(asset, Mapping):
                continue
            ticker = asset.get("identifier_value")
            if not isinstance(ticker, str) or not ticker:
                continue
            leg = returns.get(ticker)
            if not isinstance(leg, Mapping):
                continue
            car1 = leg.get("car1")
            if isinstance(car1, bool) or not isinstance(car1, (int, float)):
                continue
            yield ArchiveRow(
                event_id=event_id,
                ticker=ticker,
                car1=float(car1),
                surprise=float(surprise),
                implied_vol=vol,
                implied_abs_move=move,
                event_datetime=event_dt,
                quarter=quarter_of(event_dt),
                skew_25d=skew,
            )


def load_rows(path: str | Path) -> list[ArchiveRow]:
    """Load scored rows from one gzip-JSONL archive file.

    Raises ArchiveSchemaError when the file has event records but none carry
    both car1 and a usable surprise — the fields 3b trials need.
    """
    records = list(read_jsonl_gz(path))
    rows = list(iter_scored_rows(records))
    if records and not rows:
        raise ArchiveSchemaError(
            f"{path}: {len(records)} event(s) but none with both car1 and surprise"
        )
    return rows


def load_many(paths: Iterable[str | Path]) -> list[ArchiveRow]:
    """Load several archive files (one per quarter) into one row list, in order."""
    rows: list[ArchiveRow] = []
    for path in paths:
        rows.extend(load_rows(path))
    return rows


def percentile_ranks(values: Sequence[float]) -> list[float]:
    """Competition percentile ranks in [0, 1]. Ties share the average rank."""
    n = len(values)
    if n == 0:
        return []
    if n == 1:
        return [0.5]
    order = sorted(range(n), key=lambda index: values[index])
    ranks = [0.0] * n
    i = 0
    denom = n - 1
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        rank = ((i + j) / 2.0) / denom
        for k in range(i, j + 1):
            ranks[order[k]] = rank
        i = j + 1
    return ranks


def with_percentiles(
    rows: Sequence[ArchiveRow],
) -> tuple[list[float], list[float], list[ArchiveRow]]:
    """Return (y_pct, surprise_pct, rows) for one period's common sample."""
    if not rows:
        return [], [], []
    y = percentile_ranks([row.car1 for row in rows])
    surprise = percentile_ranks([row.surprise for row in rows])
    return y, surprise, list(rows)


def ranks_within_groups(values: Sequence[float], groups: Sequence[object]) -> list[float]:
    """Percentile ranks computed separately inside each group, in input order."""
    if len(values) != len(groups):
        raise ValueError("values and groups must have the same length")
    members: dict[object, list[int]] = {}
    for index, group in enumerate(groups):
        members.setdefault(group, []).append(index)
    out = [0.0] * len(values)
    for indices in members.values():
        ranks = percentile_ranks([values[i] for i in indices])
        for index, rank in zip(indices, ranks, strict=True):
            out[index] = rank
    return out


def with_percentiles_by_quarter(
    rows: Sequence[ArchiveRow],
) -> tuple[list[float], list[float], list[ArchiveRow]]:
    """Like with_percentiles, but car1 and surprise are ranked inside each quarter.

    This is how the competition ranks when several quarters are pooled. Rows
    without a quarter form their own group.
    """
    if not rows:
        return [], [], []
    groups = [row.quarter for row in rows]
    y = ranks_within_groups([row.car1 for row in rows], groups)
    surprise = ranks_within_groups([row.surprise for row in rows], groups)
    return y, surprise, list(rows)


def list_quarters(
    *,
    api_base: str = DEFAULT_API_BASE,
    api_key: str | None = None,
) -> object:
    """Return the raw JSON of GET /archive. The response shape is not assumed."""
    key = api_key if api_key is not None else os.environ.get("EM_API_KEY", "").strip()
    if not key:
        raise RuntimeError("EM_API_KEY is not set")
    request = urllib.request.Request(f"{api_base.rstrip('/')}/archive", headers={"X-API-Key": key})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"archive listing {exc.code}: {body}") from exc


def download_quarter(
    quarter: str,
    *,
    dest_dir: str | Path = DEFAULT_CACHE,
    event_type: str = "EARNINGS_RELEASE",
    api_base: str = DEFAULT_API_BASE,
    api_key: str | None = None,
) -> Path:
    """Download one archive file into dest_dir. Returns the local path."""
    key = api_key if api_key is not None else os.environ.get("EM_API_KEY", "").strip()
    if not key:
        raise RuntimeError("EM_API_KEY is not set")
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    meta_url = f"{api_base.rstrip('/')}/archive/{event_type}/{quarter}"
    request = urllib.request.Request(meta_url, headers={"X-API-Key": key})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"archive metadata {exc.code}: {body}") from exc
    url = payload.get("url") if isinstance(payload, dict) else None
    filename = payload.get("filename") if isinstance(payload, dict) else None
    if not isinstance(url, str) or not url:
        raise RuntimeError("archive metadata missing signed url")
    if not isinstance(filename, str) or not filename:
        filename = f"{event_type}_{quarter}.jsonl.gz"
    target = dest / filename
    with urllib.request.urlopen(url, timeout=120) as response, target.open("wb") as handle:
        while True:
            chunk = response.read(1 << 16)
            if not chunk:
                break
            handle.write(chunk)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load Explaining Markets archive rows.")
    parser.add_argument("--path", type=Path, help="Local gzip-JSONL archive file")
    parser.add_argument("--download", metavar="QUARTER", help="Download one quarter, e.g. 2026Q3")
    parser.add_argument("--dest", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--list", action="store_true", help="Print GET /archive (available quarters)")
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps(list_quarters(), indent=2, ensure_ascii=False))
        return 0
    path = args.path
    if args.download:
        path = download_quarter(args.download, dest_dir=args.dest)
        print(f"downloaded={path}")
    if path is None:
        parser.error("pass --path or --download QUARTER")
    rows = load_rows(path)
    with_vol = sum(1 for row in rows if row.implied_vol is not None)
    with_move = sum(1 for row in rows if row.implied_abs_move is not None)
    with_skew = sum(1 for row in rows if row.skew_25d is not None)
    with_time = sum(1 for row in rows if row.event_datetime is not None)
    print(f"rows={len(rows)}")
    print(f"with_implied_vol={with_vol}")
    print(f"with_implied_abs_move={with_move}")
    print(f"with_skew_25d={with_skew}")
    print(f"with_event_datetime={with_time}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
