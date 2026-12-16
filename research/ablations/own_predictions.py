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
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import archive as archive_mod
import validation_hygiene as hygiene

REPO = Path(__file__).resolve().parents[2]
DEFAULT_DIR = REPO / "data" / "own_predictions"
VOLUME = "em-prediction-log"
MIN_EVENTS = 30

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


def score(archive_path: Path, own: Predictions, *, n_boot: int = 2000) -> list[str]:
    """Markdown lines: coverage and ΔR² per own model, and the stacker's paired gain."""
    rows = archive_mod.load_rows(archive_path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    index = {(r.event_id, r.ticker): i for i, r in enumerate(rows)}
    lines = [f"Arkiv: {archive_path.name}, {len(rows)} events med utfall.", "",
             "| Modell | Logget | Med utfall | ΔR² |", "|---|---|---|---|"]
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
            [y[i] for i in shared], [surprise[i] for i in shared],
            [final[k] for k in keys], [llm[k] for k in keys], n_boot=n_boot,
        )
        lines += ["", f"Stackerens gevinst (own/final − own/llm, n={contrast.n}): "
                  f"ΔΔR² {contrast.delta_delta:+.4f} [{contrast.ci_low:+.4f}, {contrast.ci_high:+.4f}], "
                  f"p {contrast.p_value:.3f}."]
    return lines


def pull(folder: Path) -> int:
    """Copy the Modal Volume to `folder` with the agent's Modal CLI (needs a Modal token)."""
    folder.mkdir(parents=True, exist_ok=True)
    command = ["uv", "run", "--project", str(REPO / "agent"), "modal", "volume", "get", "--force",
               VOLUME, "/", str(folder)]
    return subprocess.call(command)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score our own logged predictions (queue 15/30).")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--pull", action="store_true", help="Copy the Modal Volume first")
    parser.add_argument("--archive", type=Path, help="Archive quarter (gzip-JSONL) to score against")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    if args.pull and (code := pull(args.dir)) != 0:
        return code
    own = load_own(args.dir)
    print("Logget: " + (", ".join(f"{m} {len(v)}" for m, v in sorted(own.items())) or "ingenting"))
    if args.archive:
        print("\n".join(score(args.archive, own)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
