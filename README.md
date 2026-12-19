# Explaining Markets agent

[![CI](https://github.com/kdm-kev-NTNU/explaining-markets-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/kdm-kev-NTNU/explaining-markets-agent/actions/workflows/ci.yml)

An AI agent for [Explaining Markets](https://explainingmarkets.ai/), a quarterly, out-of-sample benchmark run by
Ralph S. J. Koijen and Bradford Levy (University of Chicago Booth) in collaboration with Optiver. Historical
backtests leak and markets are reflexive, so the only honest test is real-time prediction against realised
outcomes.

**The question.** Right after an earnings call, where will this stock's next-day market-adjusted return rank in
the quarter's cross-section, from 0 (most negative) to 1 (most positive)?

**The score.** ΔR² beyond the earnings surprise:
`R²(y ~ 1 + surprise + prediction) − R²(y ~ 1 + surprise)`, where `y` is the percentile rank of the return.
A constant prediction scores exactly zero, and any affine remapping scores the same. Only ranking information
that the surprise does not already carry counts.

## How the agent works

Each event arrives as a signed webhook. The agent has 20 seconds to acknowledge it and 5 minutes to submit.

```mermaid
flowchart LR
  hook[Signed webhook] --> ack[Verify + ACK]
  ack --> fetch[Fetch materials:<br/>call facts, preview,<br/>option stats]
  fetch --> fmt[Format for the model]
  fmt --> llm1[LLM sample 1]
  fmt --> llm2[LLM sample 2]
  llm1 --> avg[Average;<br/>halve tilt if they disagree]
  llm2 --> avg
  fetch --> stk[Stacker:<br/>gradient-boosted model<br/>on text + size + options]
  avg --> blend["Blend: 0.9 LLM + 0.1 stacker"]
  stk --> blend
  blend --> submit[Submit percentile]
  submit --> log[(Prediction log)]
  log --> ops[Daily ops report]
```

- **LLM.** Claude Opus 5.5 at `high` effort, one call per asset, structured JSON output (GPT-6 Luna with two
  samples until queue 38A, 2026-12-19). The prompt asks for the
  residual reaction: guidance against the prior path, where the print lands in the preview's bull/base/bear
  grid, the buy-side bar, and the option market's positioning. Not the raw surprise, which the benchmark
  already prices.
- **Stacker.** LightGBM trained on five archive quarters (11,255 events) using only features available at
  prediction time: call-facts tone and topics, company size and 52-week position from the preview, and option
  statistics. Blended at weight 0.1, which was chosen on 2026Q3 and validated on 2026Q4 under a frozen
  procedure.
- **Fallbacks.** When the model returns nothing, the option skew gives a weak but varying signal. 0.5 is the
  last resort.
- **Prediction log.** Every submitted number is stored durably with its LLM samples, the stacker's part and
  the configuration. A daily GitHub Actions report flags fallbacks, a stacker that did not load, or
  configuration drift.

The model card the competition requires is in [`MODEL_CARD.md`](MODEL_CARD.md).

## Results so far

| Measurement | ΔR² |
|---|---|
| 2026Q4 leaderboard (rank 162 of 392), mostly an earlier version of the agent | 0.056 |
| Current agent, LLM part, replayed on 193 Q4 events (two runs) | 0.154 / 0.160 |
| Organisers' best baseline (Luna + preview) on the same events | 0.156 |
| Organisers' Gemini baseline on the same events | 0.077 |
| Stacker beyond the LLM baselines, 2026Q4 out of sample | +0.005 |

The current agent matches the organisers' strongest baseline. Two runs of the identical agent differ by up to
about ±0.014 ΔR² on 200 events, so smaller differences cannot be told apart from sampling noise. The model's
knowledge cutoff is unknown, so replayed levels may be optimistic. Paired comparisons between variants are more
robust than levels.

## Repository layout

| Path | What it is |
|---|---|
| [`agent/`](agent/) | The live agent on [Modal](https://modal.com): webhook app, strategy package, stacker model, tools |
| [`research/`](research/) | Research package `em_research`: archive loaders, frozen trials, validation, replay scoring |
| [`research/FORSKNING.md`](research/FORSKNING.md), [`research/queue.yaml`](research/queue.yaml) | Research log and idea queue (Norwegian) |
| [`web/`](web/) | Presentation site (FastAPI + Jinja2 on Railway): standings, research board |
| [`docs/`](docs/) | [`APPROACH.md`](docs/APPROACH.md) (scoring and signal design), [`CONCEPTS.md`](docs/CONCEPTS.md) (glossary) |
| [`scripts/`](scripts/) | Daily leaderboard snapshot |
| [`.github/workflows/`](.github/workflows/) | CI, daily ops report, leaderboard snapshot |

## Getting started

Each part is its own Python project. Python 3.11+ and [uv](https://docs.astral.sh/uv/) are required.

```bash
# Agent: tests, then deploy (see agent/README.md for credentials and the webhook URL)
cd agent && uv sync && uv run pytest
uv run modal deploy modal_app.py

# Research: the `ml` extra adds numpy, scikit-learn, lightgbm, shap
cd research && uv sync --extra ml && uv run pytest
uv run python -m em_research.archive --list        # quarters available (needs EM_API_KEY)

# Web
cd web && pip install -r requirements-dev.txt && pytest
uvicorn app.main:app --reload
```

Lint and format are shared across the repo through [`ruff.toml`](ruff.toml):
`uvx ruff check .` and `uvx ruff format .`.

## Research process

Ideas enter [`research/queue.yaml`](research/queue.yaml) and move through `queued → in_progress → partial →
done / parked / rejected`. Anything that touches the archive follows the same hygiene:

1. **Freeze the plan before looking.** Every trial has a plan in [`research/plans/`](research/plans/), committed
   before the first archive run, and is registered in `FROZEN_TRIALS`.
2. **Log every run.** [`research/results/trials.jsonl`](research/results/trials.jsonl) is append-only and
   records git commit, archive hash, sample size and result.
3. **Adjust for the number of tries.** Holm correction, a deflated probability (expected maximum of the trials
   run so far) and the probability of backtest overfitting (CSCV) together form the gate.
4. **Respect time.** Purged k-fold with embargo, walk-forward by quarter, and weekly Fama-MacBeth with
   Newey-West errors for stability.
5. **Test offline before going live.** [`agent/tools/replay_ab.py`](agent/tools/replay_ab.py) replays archived
   events through the live pipeline with any prompt or configuration variant, at about $1–3 per 200 events.
   Nothing is submitted.

Book concepts (López de Prado, Bali et al., Jansen, Natenberg, Damodaran, Dixon et al., Pedersen) are mapped to
queue items 16–30. The research log explains what was confirmed, what failed the gate and why.

## Operations

| What | How |
|---|---|
| CI | [`ci.yml`](.github/workflows/ci.yml): ruff lint and format, then each project's tests with a coverage floor (agent 92 %, research 85 %, web 89 %) |
| Deploy | A Cursor automation runs the agent tests and `modal deploy` on push to `main` ([`agent/DEPLOY_AUTOMATION.md`](agent/DEPLOY_AUTOMATION.md)) |
| Daily ops report | [`ops-report.yml`](.github/workflows/ops-report.yml) pulls the prediction log and fails on fallbacks, an unloaded stacker or config drift |
| Before each quarter | `agent/tools/readiness_check.py` replays 20 archived events with real model calls and checks every one takes the LLM path within 240 s |
| Off switch for the stacker | `STACKER_WEIGHT=0` |

## Data and privacy

The competition archive (`data/archive/`), cached embeddings and the prediction log are gitignored. Only
derived numbers are committed (for example the stacker's parity fixture). The model card and this README
describe the method, not any participant's data.

## Links

- Competition docs: https://explainingmarkets.ai/docs
- API base: `https://api.explainingmarkets.ai/v1`
- Contact: contact@explainingmarkets.ai
