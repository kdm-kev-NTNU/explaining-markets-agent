# Research (`em_research`)

Offline research for the agent: load the competition archive, run frozen trials, judge them with multiplicity
and time-aware validation, and score replays of the live pipeline. The research log is
[`FORSKNING.md`](FORSKNING.md) and the idea queue is [`queue.yaml`](queue.yaml), both in Norwegian.

## Layout

```
src/em_research/     the package (one module per tool or trial family)
tests/               offline tests on synthetic archives
plans/               frozen plans, committed before any archive run
results/             trials.jsonl (append-only ledger), reports
replay_arms/         arm definitions for agent/tools/replay_ab.py
FORSKNING.md         research log
queue.yaml           idea queue (validated in CI by web/app/research_registry.py)
collect.py           weekly paper collector for the research cron: arXiv, OpenAlex (top finance and
                     accounting journals, SSRN, NBER) and new citations of seeds.json (kept at this path)
seeds.json           key papers whose citations the collector follows
```

## Setup

```bash
cd research
uv sync --extra ml          # core is stdlib-only; `ml` adds numpy, scikit-learn, lightgbm, shap, openai
uv run pytest --cov         # CI requires 85 %
```

The archive is downloaded into `data/archive/` at the repo root (gitignored). Downloading needs `EM_API_KEY`:

```bash
uv run python -m em_research.archive --list
uv run python -m em_research.archive --download 2026Q4
```

## Modules

| Area | Modules |
|---|---|
| Data | `archive` (loader, percentile ranks per quarter, API client), `paths` |
| Validation | `validation_hygiene` (paired bootstrap, partial F-test, FROZEN_TRIALS), `trial_ledger` (ledger, Holm, deflated probability, PBO/CSCV, gate), `purged_cv`, `winsorize`, `fama_macbeth` |
| Trials | `surprise_convexity` (13), `implied_move` (24), `preview_factors` (23), `text_features` (20/21), `identity_arms` (10), `ml_models` (21B/26/27/29), `embeddings` (22), `stacker` (26L/32, including the export the agent ships), `size_tilt_weight` (31) |
| Monitoring | `edge_decay` (30), `own_predictions` (prediction log → outcomes, daily ops report), `replay_score` (paired replay scoring) |
| Batch | `cache_arms` (per-archive prediction cache for PBO) |

Every module is runnable as `uv run python -m em_research.<module> --help`.

## Running a trial

1. Write the plan in `plans/<name>_plan.md`: arms, metric, gate, cutoff assumption. Commit it.
2. Register the trial id in `FROZEN_TRIALS` (`validation_hygiene.py`).
3. Run with `--record` so the result is appended to `results/trials.jsonl`.
4. `uv run python -m em_research.trial_ledger --report` gives raw and Holm-adjusted p-values, the deflated
   probability, PBO and the gate verdict per archive.
5. Record the outcome in `queue.yaml` (history is append-only) and `FORSKNING.md`.

A change to the live agent is a separate queue item. It is tested with a paired replay first:

```bash
cd agent
uv run modal run tools/replay_ab.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
    --arm ../research/replay_arms/<variant>.json --label run1 --n 200
cd ../research
uv run python -m em_research.replay_score --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
    ../data/replay/2026Q4/live__run1.jsonl ../data/replay/2026Q4/<variant>__run1.jsonl
```

Two runs of the same configuration differ by up to about ±0.014 ΔR² on 200 events. A variant has to clear that
noise floor, or be run on more events.

## Own predictions

```bash
uv run python -m em_research.own_predictions --pull --ops --since 2027-01-01   # daily health (also in CI)
uv run python -m em_research.own_predictions --archive ../data/archive/EARNINGS_RELEASE_2027Q1.jsonl.gz
```

The second command scores the logged predictions against outcomes once the quarter's archive is out. It
reports ΔR² for the LLM part and the submitted number, and the stacker's paired gain.
