"""Competitive landscape from the public leaderboard and public model cards.

The organisers publish each quarter's standings as JSON (the same file the web
app reads). Their own baselines are ranked among the participants, named
"<model> (<effort>) — <inputs>", which makes them a controlled experiment on
model, reasoning effort and inputs. This module reports:

- the participant ΔR² distribution and where we stand;
- the baselines grouped by model, effort and inputs;
- with a CSV of public model cards (``--cards``), the taxonomy fields by rank
  bucket (top 10, 11–30, 31–100, rest), to see what separates the top.

Other participants' names are never written out: rows are reported by rank.
Nothing here is a trial; no prediction is changed.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
import urllib.request
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

STANDINGS_URL = "https://df48ooei1lq8t.cloudfront.net/leaderboards/v1/lb_global/{period}.json"
METRIC = "delta_r_squared_imputed"
OURS = "Tokenmaxxer"
BUCKETS = ((1, 10, "topp 10"), (11, 30, "11–30"), (31, 100, "31–100"), (101, 10**6, "101+"))
CARD_FIELDS = ("approach", "models", "learning", "architecture", "prediction")
_BASELINE_NAME = re.compile(r"^(?P<model>.+?)(?: \((?P<effort>[^)]+)\))? — (?P<inputs>.+)$")


@dataclass(frozen=True)
class Row:
    rank: int
    name: str
    delta_r2: float
    n_obs: int
    baseline: bool
    has_model_card: bool


def parse_rows(payload: dict, metric: str = METRIC) -> list[Row]:
    """Standings rows with a score, in rank order."""
    rows = []
    for raw in payload.get("rows") or []:
        score = (raw.get("metrics") or {}).get(metric)
        if not isinstance(score, (int, float)):
            continue
        rows.append(
            Row(
                rank=int(raw.get("rank") or 0),
                name=str(raw.get("public_name") or ""),
                delta_r2=float(score),
                n_obs=int(raw.get("n_obs") or 0),
                baseline=bool(raw.get("baseline")),
                has_model_card=bool(raw.get("has_model_card")),
            )
        )
    return sorted(rows, key=lambda r: r.rank)


def load_standings(period: str, url: str = STANDINGS_URL) -> list[Row]:
    request = urllib.request.Request(url.format(period=period.upper()), headers={"User-Agent": "em-research/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return parse_rows(json.loads(response.read().decode("utf-8")))


def participant_rank(rows: Sequence[Row], row: Row) -> int:
    """Rank among participants only (baselines removed)."""
    return 1 + sum(1 for r in rows if not r.baseline and r.rank < row.rank)


def distribution(rows: Sequence[Row], ours: str = OURS) -> list[str]:
    people = [r for r in rows if not r.baseline]
    scores = [r.delta_r2 for r in people]
    lines = [
        f"Deltakere: {len(people)}, baselines: {len(rows) - len(people)}.",
        "",
        "| Deltakerplass | ΔR² |",
        "|---|---|",
    ]
    for place in (1, 5, 10, 30, 50, 100, 200):
        if place <= len(scores):
            lines.append(f"| {place} | {scores[place - 1]:.4f} |")
    if scores:
        lines.append(f"| median | {statistics.median(scores):.4f} |")
    mine = [r for r in rows if r.name == ours]
    if mine:
        r = mine[0]
        lines += ["", f"Vi: ΔR² {r.delta_r2:.4f}, plass {participant_rank(rows, r)} av {len(people)} deltakere."]
    top = people[:30]
    lines.append(f"Topp 30 med offentlig modellkort: {sum(r.has_model_card for r in top)} av {len(top)}.")
    return lines


def baseline_table(rows: Sequence[Row]) -> list[str]:
    """The organisers' baselines, best first, split into model, effort and inputs."""
    lines = ["| Plass | ΔR² | Modell | Effort | Input |", "|---|---|---|---|---|"]
    for r in rows:
        if not r.baseline:
            continue
        match = _BASELINE_NAME.match(r.name)
        model, effort, inputs = (
            (match["model"], match["effort"] or "–", match["inputs"]) if match else (r.name, "–", "–")
        )
        lines.append(f"| {r.rank} | {r.delta_r2:.4f} | {model} | {effort} | {inputs} |")
    return lines


def load_cards(path: Path) -> list[dict[str, str]]:
    """Model-card rows: rank plus the taxonomy fields (semicolon-separated values)."""
    with path.open(encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def bucket_of(place: int) -> str:
    return next(label for low, high, label in BUCKETS if low <= place <= high)


def summarise_cards(cards: Sequence[dict[str, str]], rows: Sequence[Row]) -> list[str]:
    """Share of cards per taxonomy value within each participant-rank bucket."""
    by_rank = {r.rank: r for r in rows}
    buckets: dict[str, list[dict[str, str]]] = {label: [] for _, _, label in BUCKETS}
    for card in cards:
        row = by_rank.get(int(card.get("rank") or 0))
        if row is None or row.baseline:
            continue
        buckets[bucket_of(participant_rank(rows, row))].append(card)
    lines = ["| Felt | Verdi | " + " | ".join(f"{label} (n={len(buckets[label])})" for _, _, label in BUCKETS) + " |"]
    lines.append("|---|---|" + "---|" * len(BUCKETS))
    for field in CARD_FIELDS:
        values = Counter(v.strip() for c in cards for v in (c.get(field) or "").split(";") if v.strip())
        for value, _ in values.most_common():
            shares = []
            for _, _, label in BUCKETS:
                group = buckets[label]
                hits = sum(value in [v.strip() for v in (c.get(field) or "").split(";")] for c in group)
                shares.append(f"{hits / len(group):.0%}" if group else "–")
            lines.append(f"| {field} | {value} | " + " | ".join(shares) + " |")
    return lines


def report(rows: Sequence[Row], period: str, cards: Sequence[dict[str, str]] | None = None) -> list[str]:
    lines = [f"# Konkurranselandskap {period}", "", "## Fordeling", "", *distribution(rows)]
    lines += ["", "## Arrangørens baselines", "", *baseline_table(rows)]
    if cards:
        lines += ["", "## Modellkort etter plassering", "", *summarise_cards(cards, rows)]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Competitive landscape from the public leaderboard.")
    parser.add_argument("--period", default="2026Q4")
    parser.add_argument("--cards", type=Path, help="CSV of public model cards (rank + taxonomy fields)")
    parser.add_argument("--write", type=Path, help="Write the report as markdown (e.g. research/results/)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = load_standings(args.period)
    cards = load_cards(args.cards) if args.cards else None
    text = "\n".join(report(rows, args.period, cards)) + "\n"
    print(text)
    if args.write:
        args.write.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
