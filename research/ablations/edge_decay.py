"""Queue 30: does the LLM edge fade over the quarters? (Pedersen ch. 6 and 10)

The organisers' archive carries baseline LLM predictions for every event
(gemini and openai in all five quarters, more in Q3 and Q4). They are the only
LLM predictions with realised outcomes we have, so they stand in for our own
until the agent's submissions can be joined to outcomes.

Per baseline the module reports:
- ΔR² per quarter (the competition metric) and the trend across quarters;
- weekly adjusted ΔR² via Fama-MacBeth periods (queue 19), and a rolling
  4-week window whose 95 % interval is checked against zero.

Frozen alarm rule: the edge is "fading" when the rolling 4-week interval for
adjusted ΔR² covers zero in 3 consecutive windows, or when the quarterly
ΔR² falls in each of the last 3 quarters.

Our own leaderboard history (data/leaderboard_history.csv) is summarised
alongside. Nothing here is a trial; no prediction is changed.
"""

from __future__ import annotations

import argparse
import csv
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import archive as archive_mod
import fama_macbeth as fm
import validation_hygiene as hygiene

WINDOW = 4
CONSECUTIVE = 3
QUARTERS = ("2025Q4", "2026Q1", "2026Q2", "2026Q3", "2026Q4")
REPO = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class QuarterEdge:
    quarter: str
    n: int
    delta_r2: float
    weekly: tuple[tuple[str, float], ...]  # (period label, adjusted ΔR²)


def baseline_predictions(path: Path) -> dict[str, dict[tuple[str, str], float]]:
    """model → (event_id, ticker) → predicted percentile."""
    out: dict[str, dict[tuple[str, str], float]] = {}
    for record in archive_mod.read_jsonl_gz(path):
        event_id = record.get("event_id")
        models = record.get("baseline_predictions")
        if not isinstance(event_id, str) or not isinstance(models, Mapping):
            continue
        for model, by_ticker in models.items():
            if not isinstance(by_ticker, Mapping):
                continue
            for ticker, value in by_ticker.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    out.setdefault(model, {})[(event_id, ticker)] = float(value)
    return out


def quarter_edge(path: Path, quarter: str) -> dict[str, QuarterEdge]:
    rows = archive_mod.load_rows(path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    times = [archive_mod.parse_datetime(r.event_datetime) for r in rows]
    out: dict[str, QuarterEdge] = {}
    for model, preds in baseline_predictions(path).items():
        idx = [i for i, r in enumerate(rows) if (r.event_id, r.ticker) in preds]
        if len(idx) < 100:
            continue
        yy = [y[i] for i in idx]
        ss = [surprise[i] for i in idx]
        pp = [preds[(rows[i].event_id, rows[i].ticker)] for i in idx]
        results, _ = fm.fama_macbeth(yy, ss, pp, [times[i] for i in idx], period="week")
        out[model] = QuarterEdge(
            quarter=quarter,
            n=len(idx),
            delta_r2=hygiene.delta_r_squared(yy, ss, pp),
            weekly=tuple((r.label, r.delta_adj) for r in results),
        )
    return out


def rolling_alarm(values: Sequence[float], window: int = WINDOW, consecutive: int = CONSECUTIVE) -> tuple[list[tuple[float, float]], bool]:
    """Rolling (mean, half-width of 95 % interval); alarm when the interval covers 0 `consecutive` times in a row."""
    windows: list[tuple[float, float]] = []
    run = 0
    alarm = False
    for end in range(window, len(values) + 1):
        chunk = values[end - window : end]
        mean = sum(chunk) / window
        sd = math.sqrt(sum((v - mean) ** 2 for v in chunk) / (window - 1)) if window > 1 else 0.0
        half = 1.96 * sd / math.sqrt(window)
        windows.append((mean, half))
        run = run + 1 if mean - half <= 0.0 else 0
        alarm = alarm or run >= consecutive
    return windows, alarm


def falling(values: Sequence[float], quarters: int = CONSECUTIVE) -> bool:
    """True when each of the last `quarters` values is below the one before."""
    if len(values) < quarters + 1:
        return False
    tail = values[-(quarters + 1) :]
    return all(b < a for a, b in zip(tail, tail[1:]))


def leaderboard_summary(path: Path) -> list[str]:
    if not path.exists():
        return ["(ingen leaderboard-historikk)"]
    with path.open(encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("period") == "2026Q4"]
    if not rows:
        return ["(ingen 2026Q4-rader)"]
    first, last = rows[0], rows[-1]
    scores = [float(r["score"]) for r in rows]
    return [
        f"Egen ΔR² (imputert, 2026Q4): {float(first['score']):.4f} ({first['captured_at'][:10]}) → "
        f"{float(last['score']):.4f} ({last['captured_at'][:10]}), min {min(scores):.4f}, maks {max(scores):.4f}, "
        f"rang {first['rank']} → {last['rank']} av {last['total']}."
    ]


def report(archive_dir: Path, leaderboard: Path) -> tuple[list[str], dict[str, bool]]:
    by_model: dict[str, list[QuarterEdge]] = {}
    for quarter in QUARTERS:
        path = archive_dir / f"EARNINGS_RELEASE_{quarter}.jsonl.gz"
        if not path.exists():
            continue
        for model, edge in quarter_edge(path, quarter).items():
            by_model.setdefault(model, []).append(edge)
    lines = ["| Baseline | " + " | ".join(QUARTERS) + " | Uker | Alarm |", "|---|" + "---|" * (len(QUARTERS) + 2)]
    alarms: dict[str, bool] = {}
    for model in sorted(by_model):
        edges = {e.quarter: e for e in by_model[model]}
        cells = [f"{edges[q].delta_r2:.4f}" if q in edges else "–" for q in QUARTERS]
        weekly = [value for q in QUARTERS if q in edges for _, value in edges[q].weekly]
        windows, rolling = rolling_alarm(weekly)
        quarterly = [edges[q].delta_r2 for q in QUARTERS if q in edges]
        alarm = rolling or falling(quarterly)
        alarms[model] = alarm
        name = model.split("/")[0] + "/" + model.split("/")[-1][:26]
        lines.append(f"| {name} | " + " | ".join(cells) + f" | {len(weekly)} | {'JA' if alarm else 'nei'} |")
    lines += ["", *leaderboard_summary(leaderboard)]
    return lines, alarms


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 30 edge-decay monitor.")
    parser.add_argument("--archive-dir", type=Path, default=REPO / "data" / "archive")
    parser.add_argument("--leaderboard", type=Path, default=REPO / "data" / "leaderboard_history.csv")
    parser.add_argument("--write", type=Path, help="Write the report as markdown")
    args = parser.parse_args(argv)
    lines, alarms = report(args.archive_dir, args.leaderboard)
    print("\n".join(lines))
    if args.write:
        header = (
            "# Kø 30 — edge decay\n\n"
            "ΔR² per kvartal for arrangørens LLM-baselines (stedfortreder for vår egen LLM). "
            f"Alarm: rullerende {WINDOW}-ukers 95 %-intervall for justert ΔR² dekker 0 i "
            f"{CONSECUTIVE} vinduer på rad, eller kvartals-ΔR² faller {CONSECUTIVE} kvartaler på rad.\n\n"
        )
        args.write.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return 1 if any(alarms.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
