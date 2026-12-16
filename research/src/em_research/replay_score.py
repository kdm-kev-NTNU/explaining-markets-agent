"""Score paired replay runs (agent/tools/replay_ab.py) against archive outcomes.

Each run is a JSONL file of replayed events. All runs are scored on the events
every run completed through the LLM path, so the comparison is paired:

- ΔR² per run (competition definition, percentile ranks over the archive quarter);
- ΔΔR² of each run against the first, with a paired bootstrap interval;
- the organisers' baselines on the same events, for reference.

``--field p_llm`` (default) scores the LLM average before the stacker;
``--field p_final`` scores the submitted number. Two runs of the same arm
(an A/A comparison) measure the noise floor from LLM sampling alone.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from em_research import archive as archive_mod
from em_research import edge_decay
from em_research import validation_hygiene as hygiene

Run = dict[tuple[str, str], float]


def load_run(path: Path, field: str = "p_llm") -> Run:
    """(event_id, ticker) → value, only for events that took the LLM path without error."""
    out: Run = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("error"):
            continue
        for trace in row.get("traces") or []:
            value = trace.get(field)
            if trace.get("source") == "llm" and isinstance(value, (int, float)):
                out[(str(row["event_id"]), str(trace.get("ticker")))] = float(value)
    return out


def score(archive_path: Path, runs: Sequence[tuple[str, Run]], *, n_boot: int = 2000) -> list[str]:
    rows = archive_mod.load_rows(archive_path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    index = {(r.event_id, r.ticker): i for i, r in enumerate(rows)}
    shared = sorted(set.intersection(*(set(run) for _, run in runs)) & set(index)) if runs else []
    lines = [f"Felles events med utfall: {len(shared)} (av {', '.join(f'{name} {len(run)}' for name, run in runs)})"]
    if len(shared) < 30:
        return lines + ["For få felles events (under 30)."]
    ys = [y[index[k]] for k in shared]
    ss = [surprise[index[k]] for k in shared]
    lines += ["", "| Arm | ΔR² | ΔΔR² mot første | 95 % KI | p |", "|---|---|---|---|---|"]
    first_name, first = runs[0]
    first_pred = [first[k] for k in shared]
    lines.append(f"| {first_name} | {hygiene.delta_r_squared(ys, ss, first_pred):.4f} | – | – | – |")
    for name, run in runs[1:]:
        contrast = hygiene.paired_delta_delta(ys, ss, [run[k] for k in shared], first_pred, n_boot=n_boot)
        lines.append(
            f"| {name} | {contrast.delta_r2_a:.4f} | {contrast.delta_delta:+.4f} | "
            f"[{contrast.ci_low:+.4f}, {contrast.ci_high:+.4f}] | {contrast.p_value:.3f} |"
        )
    baselines = edge_decay.baseline_predictions(archive_path)
    reference = []
    for model, preds in sorted(baselines.items()):
        if all(k in preds for k in shared):
            reference.append(f"| {model} | {hygiene.delta_r_squared(ys, ss, [preds[k] for k in shared]):.4f} |")
    if reference:
        lines += ["", "Arrangørens baselines på de samme events:", "", "| Baseline | ΔR² |", "|---|---|", *reference]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score paired replay runs.")
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("runs", nargs="+", type=Path, help="Replay JSONL files; the first is the reference")
    parser.add_argument("--field", default="p_llm", choices=("p_llm", "p_final"))
    parser.add_argument("--n-boot", type=int, default=2000)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    runs = [(path.stem, load_run(path, args.field)) for path in args.runs]
    print("\n".join(score(args.archive, runs, n_boot=args.n_boot)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
