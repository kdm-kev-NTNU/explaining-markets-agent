"""Small size tilt after the LLM average (research queue 31).

Larger companies land higher in the quarter's next-day abnormal-return ranking
than smaller ones. In the competition archive this held in 2026Q3 and out of
sample in 2026Q4. The LLM already captures most of it, so the tilt is small.

    p' = clip(p + w * (size_rank - 0.5), 0, 1)

size_rank is where the company's market cap, read from the attached research
note, sits in a fixed reference distribution of market caps from earlier
quarters' notes. No note or no market cap means no tilt. The weight was chosen
once on 2026Q3 and checked on 2026Q4; SIZE_TILT_WEIGHT=0 turns it off.
"""

from __future__ import annotations

import bisect
import math
import re

PREVIEW_ID = "earnings-preview"

# log10(market cap in USD) at percentiles 0, 1, ..., 100 of 3,734 research notes
# from 2026Q3 and 2026Q4 (all before the quarter this is used in).
REFERENCE_LOG10_CAP_QUANTILES: tuple[float, ...] = (
    5.9031, 6.8346, 7.1049, 7.2355, 7.3956, 7.4900, 7.5682, 7.6232, 7.7012, 7.7924,
    7.8451, 7.9031, 7.9542, 8.0128, 8.0630, 8.1367, 8.1855, 8.2304, 8.2742, 8.3054,
    8.3495, 8.3890, 8.4204, 8.4548, 8.4886, 8.5198, 8.5527, 8.5843, 8.6183, 8.6460,
    8.6811, 8.7075, 8.7408, 8.7604, 8.7869, 8.8146, 8.8432, 8.8723, 8.8982, 8.9242,
    8.9553, 8.9830, 9.0128, 9.0453, 9.0792, 9.0969, 9.1179, 9.1430, 9.1673, 9.1931,
    9.2253, 9.2480, 9.2768, 9.3010, 9.3222, 9.3486, 9.3802, 9.3979, 9.4267, 9.4472,
    9.4771, 9.5051, 9.5230, 9.5500, 9.5798, 9.6021, 9.6209, 9.6396, 9.6652, 9.6902,
    9.7243, 9.7450, 9.7610, 9.7819, 9.8041, 9.8325, 9.8633, 9.8867, 9.9191, 9.9529,
    9.9823, 10.0128, 10.0533, 10.0934, 10.1250, 10.1555, 10.1931, 10.2380, 10.2765, 10.3332,
    10.3874, 10.4346, 10.4887, 10.5897, 10.6703, 10.7456, 10.8418, 10.9435, 11.0825, 11.2923,
    12.7193,
)

_NUM = r"\$\s?(\d[\d,]*(?:\.\d+)?)"
_UNIT = r"(trillion|billion|million|tn|bn|mn|T|B|M)\b"
_UNITS = {
    "trillion": 1e12, "tn": 1e12, "t": 1e12,
    "billion": 1e9, "bn": 1e9, "b": 1e9,
    "million": 1e6, "mn": 1e6, "m": 1e6,
}
_CAP_WORD = r"(?:market\s+cap(?:italization|italisation)?|mkt\.?\s*cap)"
_CAP_FILLER = (
    r"(?:[^\w$\n]|\b(?:is|of|was|at|about|roughly|approx(?:imately)?|near|around|just"
    r"|sits|between|stands|currently|now|only)\b){0,12}?"
)
_CAP_RE = re.compile(_CAP_WORD + _CAP_FILLER + _NUM + r"\s*" + _UNIT, re.IGNORECASE)
_CAP_BEFORE_RE = re.compile(_NUM + r"\s*" + _UNIT + r"[^\w$\n]{0,3}" + _CAP_WORD, re.IGNORECASE)


def parse_market_cap(text: str) -> float | None:
    """Market cap in USD from the earliest 'market cap ... $X{T,B,M}' phrase, or None."""
    if not isinstance(text, str):
        return None
    found = [m for m in (_CAP_RE.search(text), _CAP_BEFORE_RE.search(text)) if m]
    if not found:
        return None
    match = min(found, key=lambda m: m.start())
    try:
        value = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    unit = _UNITS.get(match.group(2).lower())
    if unit is None or value <= 0:
        return None
    return value * unit


def size_rank(market_cap: float) -> float:
    """Percentile in [0, 1] of log10(market_cap) in the reference distribution."""
    q = REFERENCE_LOG10_CAP_QUANTILES
    x = math.log10(market_cap)
    if x <= q[0]:
        return 0.0
    if x >= q[-1]:
        return 1.0
    i = bisect.bisect_right(q, x) - 1
    width = q[i + 1] - q[i]
    frac = (x - q[i]) / width if width > 0 else 0.0
    return (i + frac) / (len(q) - 1)


def preview_text(bundle: object) -> str | None:
    if not isinstance(bundle, dict):
        return None
    for item in bundle.get("items") or []:
        if isinstance(item, dict) and item.get("id") == PREVIEW_ID:
            content = item.get("content")
            return content if isinstance(content, str) and content.strip() else None
    return None


def apply(p: float, bundle: object, weight: float) -> tuple[float, str | None]:
    """Tilted percentile and a log note; unchanged with no note, no cap, or weight 0."""
    if weight <= 0:
        return p, None
    text = preview_text(bundle)
    cap = parse_market_cap(text) if text else None
    if cap is None:
        return p, None
    rank = size_rank(cap)
    tilted = min(1.0, max(0.0, p + weight * (rank - 0.5)))
    return tilted, f"cap={cap:.3g} size_rank={rank:.3f} w={weight:.3f} {p:.3f}→{tilted:.3f}"
