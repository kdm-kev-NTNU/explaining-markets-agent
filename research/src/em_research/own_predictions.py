"""Queue 15/30: our own submitted predictions, joined to archive outcomes.

The agent writes one JSON record per scored asset to the Modal Volume
``em-prediction-log`` (agent/src/explaining_markets/prediction_log.py).
``--pull`` copies it to data/own_predictions/ (gitignored); ``--score`` joins
the records to an archive quarter and reports:

- ``own/final``: the submitted percentile (LLM average blended with the stacker);
- ``own/llm``: the LLM average before the stacker;
- ``own/spread``: percentiles rescued from the quarter spread log
  (``*_spread.json``; numbers only, no LLM/stacker split).

ΔR² uses the competition definition on the archive quarter's percentile ranks
(validation_hygiene.delta_r_squared). own/final vs own/llm on the same events is
the stacker's realised gain. Records hold numbers and identifiers only.
Nothing here is a trial; no prediction is changed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from em_research import archive as archive_mod
from em_research import paths
from em_research import validation_hygiene as hygiene

REPO = paths.REPO
DEFAULT_DIR = REPO / "data" / "own_predictions"
VOLUME = "em-prediction-log"
MIN_EVENTS = 30
DISAGREEMENT_SPREAD = 0.30  # agent/predict.py: samples further apart than this halve the tilt
FALLBACK_LIMIT = 0.05
STACKER_SKIP_LIMIT = 0.05
CONFIG_FIELDS = ("model", "reasoning_effort", "prompt_sha", "stacker_sha")

Predictions = dict[str, dict[tuple[str, str], float]]


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def load_own(folder: Path) -> Predictions:
    """model → (event_id, ticker) → percentile, from logged records and rescued spread files."""
    out: Predictions = {}
    if not folder.exists():
        return out
    for path in sorted(folder.glob("*/*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(record, Mapping) or record.get("source") == "test":
            continue
        key = (str(record.get("event_id")), str(record.get("ticker")))
        for model, field in (("own/final", "p_final"), ("own/llm", "p_llm")):
            value = _number(record.get(field))
            if value is not None:
                out.setdefault(model, {})[key] = value
    for path in sorted(folder.glob("*_spread.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        keys, values = payload.get("keys") or [], payload.get("percentiles") or []
        for raw, value in zip(keys, values):
            event_id, _, ticker = str(raw).rpartition(":")
            number = _number(value)
            if event_id and number is not None:
                out.setdefault("own/spread", {})[(event_id, ticker)] = number
    return out


def load_records(folder: Path, since: str | None = None) -> list[dict]:
    """Raw scored records (no test deliveries), optionally from `since` (YYYY-MM-DD, by accepted_at)."""
    records = []
    for path in sorted(folder.glob("*/*.json")) if folder.exists() else []:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(record, dict) or record.get("source") == "test":
            continue
        if since and str(record.get("accepted_at") or "")[:10] < since:
            continue
        records.append(record)
    return records


def ops_report(records: list[dict]) -> tuple[list[str], list[str]]:
    """(markdown lines, flags): daily volume, fallback share, stacker use, sample disagreement, config drift."""
    by_day: dict[str, list[dict]] = {}
    for record in records:
        by_day.setdefault(str(record.get("accepted_at") or "?")[:10], []).append(record)
    lines = [
        "| Dag | n | llm | fallback | nøytral | stacker brukt | sprik > 0,30 | konfig |",
        "|---|---|---|---|---|---|---|---|",
    ]
    flags: list[str] = []
    for day in sorted(by_day):
        rows = by_day[day]
        n = len(rows)
        sources = [r.get("source") for r in rows]
        fallback, neutral = sources.count("option_fallback"), sources.count("neutral")
        llm_rows = [r for r in rows if r.get("source") == "llm"]
        weighted = [r for r in llm_rows if (r.get("stacker_weight") or 0) > 0]
        applied = [r for r in weighted if isinstance(r.get("stacker"), dict) and "skipped" not in r["stacker"]]
        spread = [
            r
            for r in llm_rows
            if len(r.get("samples") or []) > 1 and max(r["samples"]) - min(r["samples"]) > DISAGREEMENT_SPREAD
        ]
        configs = {tuple(r.get(f) for f in CONFIG_FIELDS) for r in rows}
        lines.append(
            f"| {day} | {n} | {len(llm_rows)} | {fallback} | {neutral} | {len(applied)}/{len(weighted)} | "
            f"{len(spread)} | {len(configs)} |"
        )
        if (fallback + neutral) / n > FALLBACK_LIMIT:
            flags.append(f"{day}: fallback/nøytral {fallback + neutral}/{n}")
        if weighted and 1 - len(applied) / len(weighted) > STACKER_SKIP_LIMIT:
            flags.append(f"{day}: stacker ikke brukt {len(weighted) - len(applied)}/{len(weighted)}")
        if len(configs) > 1:
            flags.append(f"{day}: {len(configs)} konfigurasjoner")
    configs = sorted({tuple(str(r.get(f)) for f in CONFIG_FIELDS) for r in records})
    lines += ["", "Konfigurasjoner (" + ", ".join(CONFIG_FIELDS) + "):", *[f"- {' / '.join(c)}" for c in configs]]
    return lines, flags


def score(archive_path: Path, own: Predictions, *, n_boot: int = 2000) -> list[str]:
    """Markdown lines: coverage and ΔR² per own model, and the stacker's paired gain."""
    rows = archive_mod.load_rows(archive_path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    index = {(r.event_id, r.ticker): i for i, r in enumerate(rows)}
    lines = [
        f"Arkiv: {archive_path.name}, {len(rows)} events med utfall.",
        "",
        "| Modell | Logget | Med utfall | ΔR² |",
        "|---|---|---|---|",
    ]
    for model in sorted(own):
        matched = [index[key] for key in own[model] if key in index]
        keys = [(rows[i].event_id, rows[i].ticker) for i in matched]
        if len(matched) < MIN_EVENTS:
            cell = f"(under {MIN_EVENTS})"
        else:
            cell = f"{hygiene.delta_r_squared([y[i] for i in matched], [surprise[i] for i in matched], [own[model][k] for k in keys]):.4f}"
        lines.append(f"| {model} | {len(own[model])} | {len(matched)} | {cell} |")
    final, llm = own.get("own/final", {}), own.get("own/llm", {})
    shared = [index[k] for k in final if k in llm and k in index]
    if len(shared) >= MIN_EVENTS:
        keys = [(rows[i].event_id, rows[i].ticker) for i in shared]
        contrast = hygiene.paired_delta_delta(
            [y[i] for i in shared],
            [surprise[i] for i in shared],
            [final[k] for k in keys],
            [llm[k] for k in keys],
            n_boot=n_boot,
        )
        lines += [
            "",
            f"Stackerens gevinst (own/final − own/llm, n={contrast.n}): "
            f"ΔΔR² {contrast.delta_delta:+.4f} [{contrast.ci_low:+.4f}, {contrast.ci_high:+.4f}], "
            f"p {contrast.p_value:.3f}.",
        ]
    return lines


def pull_command(folder: Path) -> list[str]:
    """`modal volume get` with the Modal CLI on PATH (CI), else the agent's uv environment (local)."""
    get = ["volume", "get", "--force", VOLUME, "/", str(folder)]
    if shutil.which("modal"):
        return ["modal", *get]
    return ["uv", "run", "--project", str(REPO / "agent"), "modal", *get]


def pull(folder: Path) -> int:
    """Copy the Modal Volume to `folder` (needs a Modal token)."""
    folder.mkdir(parents=True, exist_ok=True)
    return subprocess.call(pull_command(folder))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score our own logged predictions (queue 15/30).")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--pull", action="store_true", help="Copy the Modal Volume first")
    parser.add_argument("--archive", type=Path, help="Archive quarter (gzip-JSONL) to score against")
    parser.add_argument("--ops", action="store_true", help="Daily health report; exit 1 when something is flagged")
    parser.add_argument("--since", help="Ops report from this date (YYYY-MM-DD)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    if args.pull and (code := pull(args.dir)) != 0:
        return code
    own = load_own(args.dir)
    print("Logget: " + (", ".join(f"{m} {len(v)}" for m, v in sorted(own.items())) or "ingenting"))
    if args.archive:
        print("\n".join(score(args.archive, own)))
    if args.ops:
        lines, flags = ops_report(load_records(args.dir, args.since))
        print("\n".join(lines))
        print("OPS: " + ("OK" if not flags else "FLAGGET"))
        for flag in flags:
            print(f"  - {flag}")
        return 1 if flags else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
