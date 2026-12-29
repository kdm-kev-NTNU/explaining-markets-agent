"""Paired replay of archived events through the live pipeline, one arm at a time.

Runs ``predict.predict_with_trace`` on the live Modal image with the live
secrets (so the live model and effort unless the arm overrides them), on a
seeded sample of scored archive events. Nothing is submitted; outcomes and the
organisers' baselines never leave this machine. One JSONL line per event goes
to data/replay/<quarter>/<arm>__<label>.jsonl (gitignored); a rerun resumes.
em_research.replay_score (research/) scores the runs pairwise.

An arm is a JSON file (research/replay_arms/):
    {"name": "live"}                                  current configuration
    {"name": "effort-max", "env": {"OPENAI_REASONING_EFFORT": "max"}}
    {"name": "full-preview", "preview_max_chars": 200000}
    {"name": "new-prompt", "system_prompt_file": "prompts/x.txt"}  (path relative to the arm file)
    {"name": "queue-37", "env": {"LLM_OUTPUT_MODE": "scorecard"}}  scorecard fields, saved per event

Every call restores the live defaults before applying the arm, because Modal
reuses containers across inputs.

    cd agent
    uv run modal run tools/replay_ab.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
        --arm ../research/replay_arms/live.json --label run1 --n 200

Cost: about 2 x n model calls per arm and label (Luna xhigh: ~$1-3 per 200 events).
Any comparison that decides something is a trial: freeze its plan and register
it in FROZEN_TRIALS before running (research/plans/validation_plan.md).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

AGENT = Path(__file__).resolve().parents[1]
REPO = AGENT.parent
sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "src"))

import modal  # noqa: E402
import modal_app  # noqa: E402

from explaining_markets import readiness  # noqa: E402

ENV_KNOBS = (
    "OPENAI_MODEL",
    "OPENAI_REASONING_EFFORT",
    "PREDICTION_SAMPLES",
    "STACKER_WEIGHT",
    "LLM_PROVIDER",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_EFFORT",
    "LLM_OUTPUT_MODE",
    "SCORECARD_WEIGHTS",
)
image = modal_app.image.add_local_file(str(AGENT / "modal_app.py"), "/root/modal_app.py")
replay_app = modal.App("replay-ab")


@replay_app.function(
    image=image,
    secrets=modal_app.secrets,
    timeout=600,
    max_containers=16,
    volumes={"/stacker_history": modal_app.stacker_history},
)
def replay(record: dict, arm: dict) -> dict:
    import contextlib
    import io
    import os
    import time

    import httpx

    import explaining_markets.client as client
    from explaining_markets import llm, materials, pipeline
    from explaining_markets import prediction_log as plog

    # Live defaults, captured once per container, restored before every call.
    defaults = getattr(llm, "_replay_defaults", None)
    if defaults is None:
        defaults = {
            "env": {key: os.environ.get(key) for key in ENV_KNOBS},
            "SYSTEM_PROMPT": llm.SYSTEM_PROMPT,
            "preview": materials.compress_preview.__defaults__,
        }
        llm._replay_defaults = defaults
    for key, value in defaults["env"].items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    llm.SYSTEM_PROMPT = defaults["SYSTEM_PROMPT"]
    materials.compress_preview.__defaults__ = defaults["preview"]
    for key, value in (arm.get("env") or {}).items():
        if key not in ENV_KNOBS:
            raise ValueError(f"unsupported env knob {key}")
        os.environ[key] = str(value)
    if arm.get("system_prompt"):
        llm.SYSTEM_PROMPT = arm["system_prompt"]
    if arm.get("preview_max_chars"):
        materials.compress_preview.__defaults__ = (int(arm["preview_max_chars"]),)

    def no_submit(**_kwargs):
        raise RuntimeError("replay never submits")

    client.submit_predictions = no_submit
    bundle = record["disclosure"]

    class Response:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return bundle

    httpx.get = lambda *a, **k: Response()
    llm.USAGE_LOG.clear()
    llm.SCORECARD_LOG.clear()
    out = io.StringIO()
    error, traces = None, []
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(out):
            _, traces = pipeline.predict_with_trace(readiness.event_from_record(record))
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    return {
        "event_id": record.get("event_id"),
        "seconds": round(time.perf_counter() - started, 1),
        "error": error,
        "traces": traces,
        "warnings": [line[:160] for line in out.getvalue().splitlines() if line.startswith(("[WARN]", "[ERROR]"))],
        "usage": list(llm.USAGE_LOG),  # Claude calls only; empty for OpenAI arms
        "scorecards": list(llm.SCORECARD_LOG),  # scorecard arms only (queue 37): regression training data
        **{
            k: v
            for k, v in plog.run_context(llm.active_system_prompt()).items()
            if k in ("provider", "model", "reasoning_effort", "output_mode")
        },
    }


def load_arm(path: Path) -> dict:
    arm = json.loads(path.read_text(encoding="utf-8"))
    if not arm.get("name"):
        raise ValueError("arm needs a name")
    if arm.get("system_prompt_file"):
        arm["system_prompt"] = (path.parent / arm.pop("system_prompt_file")).read_text(encoding="utf-8")
    return arm


@replay_app.local_entrypoint()
def main(archive: str, arm: str, label: str = "run1", n: int = 200, seed: int = 0, offset: int = 0) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = load_arm(Path(arm))
    # offset skips the first events of the same seeded order: a later run on new, disjoint events.
    records = readiness.sample_records(readiness.load_records(Path(archive)), n=offset + n, seed=seed)[offset:]
    quarter = Path(archive).name.split("_")[-1].split(".")[0]
    out = REPO / "data" / "replay" / quarter / f"{spec['name']}__{label}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(line)["event_id"] for line in out.read_text(encoding="utf-8").splitlines() if line}
    keep = ("event_id", "event_type", "event_datetime", "timing_category", "focal_assets", "disclosure")
    payloads = [{k: r.get(k) for k in keep} for r in records if r["event_id"] not in done]
    print(f"arm {spec['name']} / {label}: {len(payloads)} to run, {len(done)} already in {out}")
    failures = 0
    with out.open("a", encoding="utf-8") as handle:
        for result in replay.map(payloads, kwargs={"arm": spec}, order_outputs=False, return_exceptions=True):
            if not isinstance(result, dict):
                failures += 1
                print(f"  exception: {result!r}"[:200])
                continue
            failures += bool(result["error"])
            line = {"arm": spec["name"], "label": label, "seed": seed, "offset": offset, **result}
            handle.write(json.dumps(line) + "\n")
            handle.flush()
    print(f"done: {out} ({failures} failures)")
