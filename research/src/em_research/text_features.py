"""Queue 20 and 21A: tone and topic features from the earnings-call facts.

Jansen ch. 14 (sentiment) and ch. 15 (topics). The facts bullets are the only
call content in the bundle and exist in every archive quarter (2025Q4 onward).

The word lists are written for this project, not copied from Loughran and
McDonald (whose licence covers academic use; a prize competition may not be).
Matching is on lower-case word tokens; there is no negation handling. That is
deliberate: 20A is a simple baseline and a negative control (queue 4: tone is
not expected to be a signal path).

Trials (frozen in text_tone_plan.md before any archive run):
- 20A: prediction = rank(net tone over all facts); no facts → 0.5.
- 21A: prediction = rank(net tone over facts that mention guidance or the
  outlook); no such fact → 0.5.

Topic shares (guidance, margins, demand) are computed for queue 26 and 27 but
are not trials on their own. No language model is called.
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from em_research import archive as archive_mod

FACTS_ID = "earnings-call-facts"
TRIAL_20A = "20A"
TRIAL_21A = "21A"
TRIALS = (TRIAL_20A, TRIAL_21A)
FAMILY = "20-21"
PLAN = "research/plans/text_tone_plan.md"
MISSING = 0.5

POSITIVE = frozenset(
    """
    beat beats exceeded exceeding exceeds record records strong stronger strongest strength
    grew growing accelerated accelerating acceleration improved improving improvement improvements
    expanded expanding expansion raised raising above outperformed outperforming robust momentum
    upside gain gains surpassed surpassing solid healthy favorable ahead profitable profitability
    tailwind tailwinds upgraded upgrade exceptional outstanding best highest increased
    """.split()
)
NEGATIVE = frozenset(
    """
    miss missed misses below declined declining decline declines decreased decreasing weak weaker
    weakness lowered lowering cut cuts reduced reducing headwind headwinds pressure pressures
    pressured challenging challenge challenges soft softer softness loss losses impairment
    impairments shortfall slowed slower slowdown slowing contraction contracted delayed delay delays
    downturn deteriorated deteriorating deterioration unfavorable withdrew withdrawn suspended
    uncertainty uncertain restructuring layoffs worst lowest disappointing
    """.split()
)
GUIDANCE = frozenset(
    """
    guidance guide guided guiding outlook forecast forecasts expects expect expected expecting
    anticipates anticipate reaffirmed reaffirms reiterated reiterates raised lowered
    """.split()
)
MARGINS = frozenset(
    """
    margin margins profitability pricing price prices cost costs expense expenses ebitda
    """.split()
)
DEMAND = frozenset(
    """
    demand orders order backlog bookings booking volume volumes customers customer pipeline
    """.split()
)
_TOKEN = re.compile(r"[a-z]+")


@dataclass(frozen=True)
class TextFeatures:
    n_facts: int
    tone: float
    guidance_tone: float | None
    guidance_share: float
    margin_share: float
    demand_share: float


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def net_tone(words: Sequence[str]) -> float:
    """(positive − negative) / (positive + negative + 1), in (−1, 1)."""
    pos = sum(1 for word in words if word in POSITIVE)
    neg = sum(1 for word in words if word in NEGATIVE)
    return (pos - neg) / (pos + neg + 1)


def features(facts: Sequence[str]) -> TextFeatures | None:
    facts = [fact for fact in facts if isinstance(fact, str) and fact.strip()]
    if not facts:
        return None
    tokenized = [tokens(fact) for fact in facts]
    all_words = [word for words in tokenized for word in words]
    guidance = [words for words in tokenized if any(word in GUIDANCE for word in words)]

    def share(vocabulary: frozenset[str]) -> float:
        return sum(1 for words in tokenized if any(word in vocabulary for word in words)) / len(facts)

    return TextFeatures(
        n_facts=len(facts),
        tone=net_tone(all_words),
        guidance_tone=net_tone([w for words in guidance for w in words]) if guidance else None,
        guidance_share=share(GUIDANCE),
        margin_share=share(MARGINS),
        demand_share=share(DEMAND),
    )


def load_facts(path: str | Path) -> dict[str, list[str]]:
    """event_id → list of fact strings."""
    out: dict[str, list[str]] = {}
    for record in archive_mod.read_jsonl_gz(path):
        event_id = record.get("event_id")
        disclosure = record.get("disclosure")
        if not isinstance(event_id, str) or not isinstance(disclosure, Mapping):
            continue
        for item in disclosure.get("items") or []:
            if isinstance(item, Mapping) and item.get("id") == FACTS_ID:
                content = item.get("content")
                if isinstance(content, str):
                    content = [content]
                if isinstance(content, list):
                    out[event_id] = [c for c in content if isinstance(c, str)]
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
    by_event: Mapping[str, TextFeatures | None],
) -> list[float]:
    found = [by_event.get(row.event_id) for row in rows]
    if trial_id == TRIAL_20A:
        return _rank_or_missing([f.tone if f else None for f in found])
    if trial_id == TRIAL_21A:
        return _rank_or_missing([f.guidance_tone if f else None for f in found])
    raise ValueError(f"unknown trial {trial_id!r}")


def coverage(rows: Sequence[archive_mod.ArchiveRow], by_event: Mapping[str, TextFeatures | None]) -> dict[str, float]:
    """Feature coverage and spread only. Reads no outcome."""
    found = [by_event.get(row.event_id) for row in rows]
    present = [f for f in found if f]
    tones = sorted(f.tone for f in present)
    return {
        "rows": float(len(rows)),
        "with_facts": float(len(present)),
        "with_guidance_fact": float(sum(1 for f in present if f.guidance_tone is not None)),
        "tone_median": tones[len(tones) // 2] if tones else float("nan"),
        "tone_share_zero": sum(1 for t in tones if t == 0.0) / len(tones) if tones else float("nan"),
    }


def main(argv: list[str] | None = None) -> int:
    from em_research import trial_ledger as ledger
    from em_research import validation_hygiene as hygiene

    parser = argparse.ArgumentParser(description="Queue 20/21A tone from call facts.")
    parser.add_argument("--archive", type=Path, help="gzip-JSONL archive file")
    parser.add_argument("--coverage", action="store_true", help="Feature coverage only")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--ledger", type=Path, default=ledger.LEDGER_PATH)
    parser.add_argument("--cache-dir", type=Path, default=ledger.PREDICTIONS_DIR)
    args = parser.parse_args(argv)
    if args.record and not args.run:
        print("refusing: --record requires --run")
        return 2
    if not (args.run or args.coverage):
        print(f"trial={TRIAL_20A},{TRIAL_21A}")
        print(f"positive_words={len(POSITIVE)} negative_words={len(NEGATIVE)}")
        return 0
    if args.archive is None:
        print("refusing: --run and --coverage need --archive PATH")
        return 2
    rows = archive_mod.load_rows(args.archive)
    by_event = {k: features(v) for k, v in load_facts(args.archive).items()}
    print(f"archive={args.archive.name}")
    for key, value in coverage(rows, by_event).items():
        print(f"{key}={value:g}")
    if not args.run:
        return 0
    y, surprise, rows = archive_mod.with_percentiles(rows)
    times = [archive_mod.parse_datetime(r.event_datetime) for r in rows]
    ledger.run_and_record(
        archive_path=args.archive,
        event_ids=[r.event_id for r in rows],
        tickers=[r.ticker for r in rows],
        times=times,  # type: ignore[arg-type]
        y=y,
        surprise=surprise,
        predictions_by_trial={t: predictions(t, rows, by_event) for t in TRIALS},
        family=FAMILY,
        plan=PLAN,
        seed=args.seed,
        n_boot=args.n_boot,
        record=args.record,
        ledger_path=args.ledger,
        cache_dir=args.cache_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
