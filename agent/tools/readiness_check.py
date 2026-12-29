"""Pre-quarter readiness check on the live Modal image (research queue 15).

Replays archived events through ``predict.predict_with_trace`` with the live
image, the live secrets and therefore the live model and reasoning effort.
Nothing is submitted (the submit client is replaced by one that raises) and
nothing is written to the production prediction log. Each event must take the
LLM path, get every sample, be blended by the stacker and finish within 240 s.

    cd agent
    uv run modal run tools/readiness_check.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz --n 20

Cost: about 2 x n model calls (~$0.10-0.50 for n=20 with Luna at xhigh).
Results (numbers only) go to data/own_predictions/readiness/ (gitignored).
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

AGENT = Path(__file__).resolve().parents[1]
REPO = AGENT.parent
sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "src"))

import modal  # noqa: E402
import modal_app  # noqa: E402

from explaining_markets import readiness  # noqa: E402

BASELINE = "openai/ea-explain-contemp-summary-preview"

image = modal_app.image.add_local_file(str(AGENT / "modal_app.py"), "/root/modal_app.py")
check = modal.App("q1-readiness-check")


@check.function(
    image=image, secrets=modal_app.secrets, timeout=600, volumes={"/stacker_history": modal_app.stacker_history}
)
def replay(record: dict) -> dict:
    import contextlib
    import io
    import time

    import httpx

    import explaining_markets.client as client
    from explaining_markets import llm, pipeline
    from explaining_markets import prediction_log as plog
    from explaining_markets import readiness as ready

    def no_submit(**_kwargs):
        raise RuntimeError("the readiness check never submits")

    client.submit_predictions = no_submit
    bundle = record["disclosure"]

    class Response:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return bundle

    httpx.get = lambda *a, **k: Response()
    event = ready.event_from_record(record)
    out = io.StringIO()
    error = None
    predictions: list = []
    traces: list = []
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(out):
            predictions, traces = pipeline.predict_with_trace(event)
    except Exception as exc:  # report, do not hide
        error = f"{type(exc).__name__}: {exc}"
    seconds = time.perf_counter() - started
    return {
        "event_id": record.get("event_id"),
        "kind": ready.bundle_kind(record),
        "has_facts": ready.bundle_kind(record) is not None,
        "seconds": seconds,
        "predictions": predictions,
        "traces": traces,
        "error": error,
        "log_lines": [line for line in out.getvalue().splitlines() if line.startswith("[")],
        "context": plog.run_context(llm.active_system_prompt()),
    }


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else None


@check.local_entrypoint()
def main(archive: str, n: int = 20, seed: int = 0) -> None:
    records = readiness.select_records(readiness.load_records(Path(archive)), n=n, seed=seed)
    keep = ("event_id", "event_type", "event_datetime", "timing_category", "focal_assets", "disclosure")
    payloads = [{key: r.get(key) for key in keep} for r in records]  # no outcomes leave this machine
    results = list(replay.map(payloads, order_outputs=True, return_exceptions=True))
    results = [
        r if isinstance(r, dict) else {"event_id": p["event_id"], "error": repr(r)} for p, r in zip(payloads, results)
    ]
    ok, flags = readiness.verdict(results)

    baseline = {r["event_id"]: (r.get("baseline_predictions") or {}).get(BASELINE) or {} for r in records}
    ours, theirs = [], []
    print("| event | kind | samples | p_llm | stacker | p_final | s |")
    print("|---|---|---|---|---|---|---|")
    for result in results:
        for trace in result.get("traces") or []:
            stacker_info = trace.get("stacker") or {}
            samples = ", ".join(f"{s:.2f}" for s in trace.get("samples") or [])
            p_llm, p_final = trace.get("p_llm"), trace.get("p_final")
            print(
                f"| {result['event_id']} | {result.get('kind')} | {samples} | "
                f"{p_llm if p_llm is None else f'{p_llm:.3f}'} | "
                f"{stacker_info.get('percentile', float('nan')):.3f} | {p_final:.3f} | {result.get('seconds', 0):.0f} |"
            )
            other = baseline.get(result["event_id"], {}).get(trace.get("ticker"))
            if isinstance(other, (int, float)) and isinstance(p_final, (int, float)):
                ours.append(float(p_final))
                theirs.append(float(other))
    seconds = [r.get("seconds") or 0.0 for r in results]
    context = next((r.get("context") for r in results if r.get("context")), {})
    corr = _pearson(ours, theirs)
    print(f"\nConfig: {context}")
    print(f"Latency: max {max(seconds):.0f}s, median {sorted(seconds)[len(seconds) // 2]:.0f}s")
    print(f"Correlation with {BASELINE} (information only, n={len(ours)}): {corr if corr is None else f'{corr:.2f}'}")
    print(f"VERDICT: {'OK' if ok else 'FLAGGED'}")
    for flag in flags:
        print(f"  - {flag}")

    folder = REPO / "data" / "own_predictions" / "readiness"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    summary = {
        "ok": ok,
        "flags": flags,
        "context": context,
        "baseline_correlation": corr,
        "results": [
            {key: r.get(key) for key in ("event_id", "kind", "seconds", "predictions", "traces", "error")}
            for r in results
        ],
    }
    (folder / f"{stamp}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    if not ok:
        raise SystemExit(1)
