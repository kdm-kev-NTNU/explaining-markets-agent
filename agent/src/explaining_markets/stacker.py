"""Stacker blended with the LLM average (research queue 26/32).

A gradient-boosted model trained on five quarters of the competition archive
scores the event from the delivered materials only: tone of the call facts,
topic shares, option stats, and company size and 52-week position from the
research note. Its score becomes a percentile against its own training scores
and is blended with the LLM average:

    p' = (1 - w) * p_llm + w * stacker_percentile

The blend weight w was chosen once on 2026Q3 and checked on 2026Q4 (frozen
procedure, research/plans/stacker_live_plan.md). STACKER_WEIGHT=0 turns
the stacker off. Any failure leaves the LLM average unchanged.

The feature code is a verbatim port of research/src/em_research/text_features.py and
preview_factors.py; research/tests/test_stacker_parity.py checks they agree.
"""

from __future__ import annotations

import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path

FACTS_ID = "earnings-call-facts"
PREVIEW_ID = "earnings-preview"
OPTION_STATS_ID = "option-implied-stats"
MODEL_DIRS = (
    Path(os.environ.get("STACKER_MODEL_DIR", "")) if os.environ.get("STACKER_MODEL_DIR") else None,
    Path(__file__).resolve().parent / "stacker_model",
    Path("/root/stacker_model"),
)

# --------------------------------------------------------------- tone ---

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


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def _net_tone(words: list[str]) -> float:
    pos = sum(1 for word in words if word in POSITIVE)
    neg = sum(1 for word in words if word in NEGATIVE)
    return (pos - neg) / (pos + neg + 1)


def text_features(facts: list[str]) -> list[float]:
    """[tone, guidance_tone, guidance_share, margin_share, demand_share, n_facts]; NaN when absent."""
    facts = [fact for fact in facts if isinstance(fact, str) and fact.strip()]
    if not facts:
        return [math.nan] * 6
    tokenized = [_tokens(fact) for fact in facts]
    words = [w for ws in tokenized for w in ws]
    guidance = [ws for ws in tokenized if any(w in GUIDANCE for w in ws)]

    def share(vocabulary: frozenset[str]) -> float:
        return sum(1 for ws in tokenized if any(w in vocabulary for w in ws)) / len(facts)

    return [
        _net_tone(words),
        _net_tone([w for ws in guidance for w in ws]) if guidance else math.nan,
        share(GUIDANCE),
        share(MARGINS),
        share(DEMAND),
        float(len(facts)),
    ]


# ------------------------------------------------------ size, momentum ---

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
_CAP_FILLER = (
    r"(?:[^\w$\n]|\b(?:is|of|was|at|about|roughly|approx(?:imately)?|near|around|just"
    r"|sits|between|stands|currently|now|only)\b){0,12}?"
)
_CAP_RE = re.compile(_CAP_WORD + _CAP_FILLER + _NUM + r"\s*" + _UNIT, re.IGNORECASE)
_CAP_BEFORE_RE = re.compile(_NUM + r"\s*" + _UNIT + r"[^\w$\n]{0,3}" + _CAP_WORD, re.IGNORECASE)
_RANGE_RE = re.compile(
    r"52[\s\-‐‑–]?(?:wk|week)[^$\n]{0,30}?" + _NUM + r"\s*" + _DASH + r"\s*\$?\s?(\d[\d,]*(?:\.\d+)?)",
    re.IGNORECASE,
)
_PRICE_RE = re.compile(
    r"(?:last\s+price|share\s+price|stock\s+price|price(?!\s*targets?)|stock|closed\s+at|close"
    r"|enters\s+the\s+print\s+at|trad(?:es|ing)\s+at)[^$\n]{0,15}?" + _NUM,
    re.IGNORECASE,
)


def _number(text: str) -> float | None:
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def parse_market_cap(text: str) -> float | None:
    candidates = [m for m in (_CAP_RE.search(text), _CAP_BEFORE_RE.search(text)) if m]
    if not candidates:
        return None
    match = min(candidates, key=lambda m: m.start())
    value = _number(match.group(1))
    unit = _UNITS.get(match.group(2).lower())
    if value is None or unit is None or value <= 0:
        return None
    return value * unit


def _parse_52w_range(text: str) -> tuple[float, float] | None:
    match = _RANGE_RE.search(text)
    if not match:
        return None
    low, high = _number(match.group(1)), _number(match.group(2))
    if low is None or high is None or not 0 < low < high:
        return None
    return low, high


def _parse_last_price(text: str) -> float | None:
    head = "\n".join(text.splitlines()[:HEAD_LINES])
    match = _PRICE_RE.search(head)
    if not match:
        return None
    value = _number(match.group(1))
    return value if value is not None and value > 0 else None


def preview_features(text: str | None) -> list[float]:
    """[log10 market cap, 52-week position]; NaN when absent."""
    if not isinstance(text, str) or not text.strip():
        return [math.nan, math.nan]
    cap = parse_market_cap(text)
    window = _parse_52w_range(text)
    price = _parse_last_price(text)
    position = math.nan
    if window and price is not None:
        low, high = window
        if low * (1 - PRICE_SLACK) <= price <= high * (1 + PRICE_SLACK):
            position = min(1.0, max(0.0, (price - low) / (high - low)))
    return [math.log10(cap) if cap else math.nan, position]


# ------------------------------------------------------------ bundle ---


def _items(bundle: object) -> dict[str, object]:
    out: dict[str, object] = {}
    if isinstance(bundle, dict):
        for item in bundle.get("items") or []:
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"] not in out:
                out[item["id"]] = item.get("content")
    return out


def _stat(content: object, field: str) -> float:
    if not isinstance(content, dict):
        return math.nan
    block = content.get(field)
    if not isinstance(block, dict) or block.get("status") != "ok":
        return math.nan
    value = block.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return math.nan
    return float(value)


def facts_list(content: object) -> list[str]:
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        return [c for c in content if isinstance(c, str)]
    return []


def base_features(bundle: object) -> tuple[list[float], str]:
    """Live base features in model order, and the facts text for the topic model."""
    items = _items(bundle)
    facts = facts_list(items.get(FACTS_ID))
    stats = items.get(OPTION_STATS_ID)
    preview = items.get(PREVIEW_ID)
    row = (
        text_features(facts)
        + [_stat(stats, "implied_earnings_volatility"), _stat(stats, "skew_25_delta")]
        + preview_features(preview if isinstance(preview, str) else None)
    )
    return row, " ".join(facts)


# ----------------------------------------------------------- history ---

# Research queue 36: each ticker's earlier earnings reactions (car1 percentile of its latest event,
# that event's surprise percentile, mean reaction, number of events), built from the archived
# quarters before the live one. These are realised outcomes from the competition archive, so the
# table is not in git: it reaches the agent through a private Modal Volume mounted at
# /stacker_history (agent/DEPLOY_AUTOMATION.md). A missing table makes history unknown (NaN),
# never wrong, and is logged once.
HISTORY_PATHS = (
    Path(os.environ.get("STACKER_HISTORY_PATH", "")) if os.environ.get("STACKER_HISTORY_PATH") else None,
    Path("/stacker_history/history.json"),
    Path(__file__).resolve().parent / "stacker_model" / "history.json",
)


@lru_cache(maxsize=1)
def _history() -> dict[str, list] | None:
    for path in HISTORY_PATHS:
        if path is not None and path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    print("[WARN] stacker history table missing; history features are unknown")
    return None


def history_values(ticker: str | None, n_features: int) -> tuple[list[float], bool | None]:
    """(feature values, found) for one ticker. found is None when there is no table at all."""
    table = _history()
    if table is None:
        return [math.nan] * n_features, None
    row = table.get(ticker or "")
    if row is None:  # a ticker the archive has never seen: no earlier events
        return [math.nan] * (n_features - 1) + [0.0], False
    return [math.nan if v is None else float(v) for v in row], True


# ------------------------------------------------------------- model ---


@lru_cache(maxsize=1)
def _model():
    import joblib
    import lightgbm

    for folder in MODEL_DIRS:
        if folder is not None and (folder / "meta.json").exists():
            meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
            booster = lightgbm.Booster(model_file=str(folder / "lgbm.txt"))
            topics = joblib.load(folder / "lda.joblib")
            return meta, booster, topics
    raise FileNotFoundError("stacker model directory not found")


def features(bundle: object, ticker: str | None = None) -> list[float]:
    meta, _, topics = _model()
    row, text = base_features(bundle)
    shares = topics["lda"].transform(topics["vectorizer"].transform([text]))[0]
    values = row + [float(v) for v in shares]
    if meta.get("history_features"):
        values += history_values(ticker, len(meta["history_features"]))[0]
    if len(values) != len(meta["features"]):
        raise ValueError("feature count does not match the model")
    return values


def score(values: list[float]) -> float:
    import numpy as np

    _, booster, _ = _model()
    return float(booster.predict(np.asarray([values], dtype=float))[0])


def contributions(values: list[float], k: int = 3) -> list[tuple[str, float]]:
    """The k largest feature contributions (TreeSHAP, in raw score units) for one event.

    Logged next to the blend (research queue 28); never feeds the prediction.
    """
    import numpy as np

    meta, booster, _ = _model()
    contrib = booster.predict(np.asarray([values], dtype=float), pred_contrib=True)[0][:-1]
    ranked = sorted(zip(meta["features"], contrib), key=lambda item: abs(item[1]), reverse=True)
    return [(name, float(value)) for name, value in ranked[:k]]


def percentile(raw: float) -> float:
    import numpy as np

    meta, _, _ = _model()
    quantiles = meta["score_quantiles"]
    return float(np.interp(raw, quantiles, np.linspace(0.0, 1.0, len(quantiles))))


def default_weight() -> float:
    try:
        return float(_model()[0].get("blend_weight", 0.0))
    except Exception:
        return 0.0


def blend_details(p: float, bundle: object, weight: float, ticker: str | None = None) -> tuple[float, dict | None]:
    """Blended percentile and what went into it. Unchanged when weight is 0 or anything fails.

    ``info`` is None when the stacker does not apply (weight 0, no call facts);
    otherwise it holds ``percentile``, ``raw``, ``weight`` and ``top`` (logging
    only), or ``skipped`` with the reason the model could not score the event.
    """
    if weight <= 0:
        return p, None
    if not any(fact.strip() for fact in facts_list(_items(bundle).get(FACTS_ID))):
        return p, None  # every training event had call facts; do not extrapolate
    try:
        values = features(bundle, ticker)
        raw = score(values)
        s = percentile(raw)
    except Exception as exc:  # never let the stacker cost an event
        return p, {"skipped": f"{type(exc).__name__}: {exc}", "weight": weight}
    blended = min(1.0, max(0.0, (1.0 - weight) * p + weight * s))
    info: dict = {"percentile": s, "raw": raw, "weight": weight, "top": None}
    if _model()[0].get("history_features"):
        info["history"] = history_values(ticker, len(_model()[0]["history_features"]))[1]
    try:
        info["top"] = [[name, value] for name, value in contributions(values)]
    except Exception:  # explanation is logging only
        pass
    return blended, info


def note_of(p: float, blended: float, info: dict | None) -> str | None:
    """The [STACKER] log note for one blend_details result."""
    if info is None:
        return None
    if "skipped" in info:
        return f"skipped ({info['skipped']})"
    note = f"stacker={info['percentile']:.3f} w={info['weight']:.2f} {p:.3f}→{blended:.3f}"
    if info["top"]:
        note += " top=" + ",".join(f"{name}{value:+.3f}" for name, value in info["top"])
    if "history" in info:
        note += " hist=" + {True: "yes", False: "new", None: "MISSING"}[info["history"]]
    return note


def blend(p: float, bundle: object, weight: float, ticker: str | None = None) -> tuple[float, str | None]:
    """Blended percentile and a log note. Unchanged when weight is 0 or anything fails."""
    blended, info = blend_details(p, bundle, weight, ticker)
    return blended, note_of(p, blended, info)
