"""From LLM samples to one submitted percentile per asset.

PREDICTION_SAMPLES parallel model calls are averaged (the tilt is halved when
they disagree), blended with the archive-trained stacker, and fall back to the
option skew and finally to 0.5 when the model gives nothing. Each step is
recorded in the asset's trace for the prediction log.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from explaining_markets import llm, materials, stacker
from explaining_markets.config import prediction_samples, stacker_weight


def option_fallback(bundle: dict) -> float | None:
    """Deterministic fallback from the option signal alone.

    Skew is the most directional of the three: negative skew (richer put
    protection) → downward expectation. Weak but VARYING signal — better
    than a constant 0.5 (which scores exactly ΔR² 0).
    """
    skew = materials.stat_value(bundle, "skew_25_delta")
    if skew is None:
        return None
    capped = max(-0.10, min(0.10, skew))
    return 0.5 - capped * 1.5  # negative skew → below 0.5; positive → above


DISAGREEMENT_SPREAD = 0.30  # max-min across samples above this halves the tilt


def combine_samples(samples: list[float]) -> float | None:
    """Mean of the samples, pulled halfway to 0.5 when they disagree widely.

    Disagreeing samples are a low-confidence read; halving the tilt keeps
    the rank order of confident events above them without discarding the
    direction.
    """
    if not samples:
        return None
    mean = sum(samples) / len(samples)
    if max(samples) - min(samples) > DISAGREEMENT_SPREAD:
        return 0.5 + (mean - 0.5) / 2
    return mean


def sample_llm(*, ticker: str, event_type: str, materials: str, option_signal: str,
                trace: dict | None = None) -> float | None:
    """`prediction_samples()` parallel `ask_llm` calls; failed samples are dropped."""
    n = prediction_samples()

    def one(_: int) -> float | None:
        try:
            return llm.ask_llm(
                ticker=ticker, event_type=event_type, materials=materials, option_signal=option_signal
            )
        except Exception as exc:
            print(f"[WARN] LLM call failed for {ticker}: {exc}")
            return None

    with ThreadPoolExecutor(max_workers=n) as pool:
        samples = [p for p in pool.map(one, range(n)) if p is not None]
    p = combine_samples(samples)
    if trace is not None:
        trace["n_samples"] = n
        trace["samples"] = samples
        trace["p_llm"] = p
    if n > 1 and samples:
        print(
            f"[INFO] LLM samples for {ticker}: "
            + ", ".join(f"{s:.3f}" for s in samples)
            + f" → {p:.3f}"
        )
    return p


def stacker_blend(p: float, bundle: dict | None, ticker: str, trace: dict | None = None) -> float:
    """Blend the LLM average with the archive-trained stacker (research queue 32)."""
    weight = stacker_weight(stacker.default_weight())
    blended, info = stacker.blend_details(p, bundle or {}, weight)
    note = stacker.note_of(p, blended, info)
    if note:
        print(f"[STACKER] {ticker}: {note}")
    if trace is not None:
        trace["stacker_weight"] = weight
        trace["stacker"] = info
    return blended


def predict_one(*, ticker: str, event_type: str, materials: str, option_signal: str,
                 bundle: dict | None = None, trace: dict | None = None) -> float:
    """One asset's percentile. `trace`, when given, is filled for the prediction log."""
    trace = {} if trace is None else trace
    if event_type == "TEST":
        trace.update(source="test", p_final=0.5)
        return 0.5  # portal test deliveries: neutral, never scored

    source = "llm"
    p = sample_llm(
        ticker=ticker, event_type=event_type, materials=materials, option_signal=option_signal, trace=trace
    )
    if p is not None:
        p = stacker_blend(p, bundle, ticker, trace)

    if p is None:
        source = "option_fallback"
        p = option_fallback(bundle or {})
        if p is not None:
            print(f"[WARN] Using option-stats fallback for {ticker}: {p:.3f}")
    if p is None:
        source = "neutral"
        print(f"[WARN] No signals — submitting 0.5 for {ticker} (avoids imputation; ΔR² contribution 0)")
        p = 0.5
    trace.update(source=source, p_final=p)
    return p
