"""Queue 37: fit the scorecard → percentile map on replayed cards after the model's cutoff.

A scorecard replay (agent/tools/replay_ab.py with research/replay_arms/queue-37.json)
stores the model's fields per event under ``scorecards``. This module

- ``fit``: ridge regression from the fields to the residual target
  (quarter rank of car1 minus a surprise-rank fit, as in 26A), on events strictly
  after ``CUTOFF_DATE`` only, and writes weights in the agent's SCORECARD_WEIGHTS shape;
- ``rescore``: rewrites ``p_llm`` in a replay run from its stored cards with given
  weights, so trial 37B is scored offline on the same cards as 37A, with no new
  model calls (em_research.replay_score scores the result).

The cutoff guard is the point (FORSKNING.md 2026-W52, Oda & Izumi 2612.28838): the
archive gives ticker and date, so on events before the cutoff the model can recall
the reaction, and a regression trained there learns recall that live events lack.
Events without a timestamp are dropped for the same reason.

    cd research
    uv run python -m em_research.scorecard_regression fit \\
        --archive ../data/archive/EARNINGS_RELEASE_2026Q3.jsonl.gz \\
        --run ../data/replay/2026Q3/queue-37__train.jsonl --out ../data/replay/queue-37-weights.json
    uv run python -m em_research.scorecard_regression rescore \\
        --weights ../data/replay/queue-37-weights.json \\
        ../data/replay/2026Q4/queue-37__confirm.jsonl ../data/replay/2026Q4/queue-37b__confirm.jsonl

Plan: research/plans/scorecard_plan.md (frozen before any replay).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from em_research import archive as archive_mod

# Claude Opus 5.5 (live since queue 38) has a knowledge cutoff at the end of June 2026.
CUTOFF_DATE = "2026-06-30"
DEFAULT_ALPHA = 1.0
MIN_TRAIN = 100
# Same field order as agent/src/explaining_markets/scorecard.py (a test keeps them equal).
FIELD_NAMES: tuple[str, ...] = (
    "guidance",
    "scenario_placement",
    "vs_buyside_bar",
    "forward_content",
    "reaction_history",
    "strategic",
    "option_positioning",
    "residual_surprise",
    "tone",
)
# Mirrors the agent's mapping (scorecard.P_MIN/P_MAX, ensemble.DISAGREEMENT_SPREAD).
P_MIN, P_MAX = 0.02, 0.98
DISAGREEMENT_SPREAD = 0.30

Key = tuple[str, str]


def after_cutoff(event_datetime: str | None, cutoff: str = CUTOFF_DATE) -> bool:
    """True only for a known event date strictly after the cutoff."""
    day = archive_mod.date_of(event_datetime)
    return day is not None and day > cutoff


def load_cards(path: Path) -> dict[Key, list[dict[str, float]]]:
    """(event_id, ticker) → the complete cards stored for it in one replay run."""
    out: dict[Key, list[dict[str, float]]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("error"):
            continue
        for card in row.get("scorecards") or []:
            if not all(isinstance(card.get(name), (int, float)) for name in FIELD_NAMES):
                continue
            key = (str(row["event_id"]), str(card.get("ticker")))
            out.setdefault(key, []).append({name: float(card[name]) for name in FIELD_NAMES})
    return out


def mean_card(cards: Sequence[Mapping[str, float]]) -> list[float]:
    return [sum(card[name] for card in cards) / len(cards) for name in FIELD_NAMES]


@dataclass(frozen=True)
class TrainingSet:
    keys: list[Key]
    features: list[list[float]]
    target: list[float]
    dropped_before_cutoff: int
    dropped_no_outcome: int


def training_set(rows: Sequence[archive_mod.ArchiveRow], cards: Mapping[Key, list[dict[str, float]]]) -> TrainingSet:
    """Residual target on the replayed events after the cutoff.

    y and surprise are quarter ranks over the whole archive (competition definition);
    the residual is y minus an OLS fit on surprise rank, fitted on the kept events.
    """
    y, surprise, rows = archive_mod.with_percentiles_by_quarter(rows)
    index = {(row.event_id, row.ticker): i for i, row in enumerate(rows)}
    keys, xs, ys, ss = [], [], [], []
    before = missing = 0
    for key in sorted(cards):
        i = index.get(key)
        if i is None:
            missing += 1
            continue
        if not after_cutoff(rows[i].event_datetime):
            before += 1
            continue
        keys.append(key)
        xs.append(mean_card(cards[key]))
        ys.append(y[i])
        ss.append(surprise[i])
    if len(keys) < 2:
        return TrainingSet(keys, xs, [], before, missing)
    s_mean, y_mean = sum(ss) / len(ss), sum(ys) / len(ys)
    var = sum((s - s_mean) ** 2 for s in ss)
    slope = sum((s - s_mean) * (v - y_mean) for s, v in zip(ss, ys, strict=True)) / var if var else 0.0
    resid = [v - (y_mean + slope * (s - s_mean)) for s, v in zip(ss, ys, strict=True)]
    return TrainingSet(keys, xs, resid, before, missing)


def fit_ridge(features: Sequence[Sequence[float]], target: Sequence[float], alpha: float = DEFAULT_ALPHA):
    """(intercept, weights) of a ridge fit; the intercept is not penalised."""
    import numpy as np

    x = np.asarray(features, dtype=float)
    y = np.asarray(target, dtype=float)
    x_mean, y_mean = x.mean(axis=0), y.mean()
    xc = x - x_mean
    beta = np.linalg.solve(xc.T @ xc + alpha * np.eye(x.shape[1]), xc.T @ (y - y_mean))
    intercept = float(y_mean - x_mean @ beta)
    return intercept, {name: float(b) for name, b in zip(FIELD_NAMES, beta, strict=True)}


def to_percentile(card: Sequence[float], intercept: float, weights: Mapping[str, float]) -> float:
    p = 0.5 + intercept + sum(weights[name] * value for name, value in zip(FIELD_NAMES, card, strict=True))
    return min(P_MAX, max(P_MIN, p))


def combine(samples: Sequence[float]) -> float:
    """The agent's combine_samples: mean, tilt halved when samples spread more than 0.30."""
    mean = sum(samples) / len(samples)
    if max(samples) - min(samples) > DISAGREEMENT_SPREAD:
        return 0.5 + (mean - 0.5) / 2
    return mean


def fit(archive_paths: Sequence[Path], run_paths: Sequence[Path], alpha: float = DEFAULT_ALPHA) -> dict:
    rows = archive_mod.load_many(archive_paths)
    cards: dict[Key, list[dict[str, float]]] = {}
    for path in run_paths:
        for key, found in load_cards(path).items():
            cards.setdefault(key, []).extend(found)
    data = training_set(rows, cards)
    if len(data.keys) < MIN_TRAIN:
        raise ValueError(f"only {len(data.keys)} replayed events after {CUTOFF_DATE}; need {MIN_TRAIN}")
    intercept, weights = fit_ridge(data.features, data.target, alpha)
    return {
        "intercept": intercept,
        "weights": weights,
        "cutoff": CUTOFF_DATE,
        "alpha": alpha,
        "n_train": len(data.keys),
        "dropped_before_cutoff": data.dropped_before_cutoff,
        "dropped_no_outcome": data.dropped_no_outcome,
        "target": "quarter rank of car1 minus surprise-rank OLS fit",
        "runs": [path.name for path in run_paths],
    }


def rescore(run_path: Path, weights_obj: Mapping, out_path: Path) -> int:
    """Rewrite p_llm (and samples) from stored cards; traces without cards leave the LLM path."""
    intercept = float(weights_obj.get("intercept", 0.0))
    weights = {name: float(weights_obj["weights"][name]) for name in FIELD_NAMES}
    n = 0
    lines = []
    for line in run_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cards = [card for card in row.get("scorecards") or [] if all(name in card for name in FIELD_NAMES)]
        for trace in row.get("traces") or []:
            mine = [card for card in cards if card.get("ticker") == trace.get("ticker")]
            if not mine or trace.get("source") != "llm":
                trace["source"] = "no_scorecard" if trace.get("source") == "llm" else trace.get("source")
                continue
            samples = [to_percentile([float(c[name]) for name in FIELD_NAMES], intercept, weights) for c in mine]
            trace["samples"] = samples
            trace["p_llm"] = combine(samples)
            trace.pop("p_final", None)  # the stacker blend is not recomputed offline
            n += 1
        lines.append(json.dumps(row, ensure_ascii=False))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return n


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 37: scorecard regression after the model cutoff.")
    sub = parser.add_subparsers(dest="command", required=True)
    fit_p = sub.add_parser("fit", help="fit weights on replayed cards after the cutoff")
    fit_p.add_argument("--archive", type=Path, action="append", required=True)
    fit_p.add_argument("--run", type=Path, action="append", required=True)
    fit_p.add_argument("--alpha", type=float, default=DEFAULT_ALPHA)
    fit_p.add_argument("--out", type=Path, required=True)
    re_p = sub.add_parser("rescore", help="rewrite p_llm of a replay run from its cards")
    re_p.add_argument("--weights", type=Path, required=True)
    re_p.add_argument("run", type=Path)
    re_p.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    if args.command == "fit":
        try:
            result = fit(args.archive, args.run, args.alpha)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(
            f"n_train={result['n_train']} dropped_before_cutoff={result['dropped_before_cutoff']} "
            f"dropped_no_outcome={result['dropped_no_outcome']} → {args.out}"
        )
        print("SCORECARD_WEIGHTS=" + json.dumps({"intercept": result["intercept"], "weights": result["weights"]}))
        return 0
    weights_obj = json.loads(args.weights.read_text(encoding="utf-8"))
    n = rescore(args.run, weights_obj, args.out)
    print(f"rescored={n} → {args.out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
