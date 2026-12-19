# Explaining Markets agent (Modal)

<p align="center">
  <img src="docs/images/submission_flow.png" alt="Submission flow: the competition platform signs and delivers an event webhook to your endpoint, predict() returns a percentile per asset, and the app submits it back to the API, all inside the 5-minute window." width="800">
</p>

The live agent: a signed webhook receiver on [Modal](https://modal.com) that predicts each earnings event's
cross-sectional return percentile and submits it to the [Explaining Markets](https://explainingmarkets.ai/)
API. Started from the organisers' Modal starter; the strategy has since grown into a package.

When an event fires, the competition sends a **signed webhook**. The app verifies it, ACKs within the
**20-second** limit, and predicts and submits in a separate worker within the **5-minute** window.

## Layout

```
modal_app.py                 FastAPI webhook app, dedupe, worker, prediction log (Modal)
predict.py                   entry point: re-exports predict / predict_with_trace / SYSTEM_PROMPT
src/explaining_markets/
  pipeline.py                fetch the event's materials, predict every focal asset
  materials.py               format call facts, preview and option stats for the model
  llm.py                     system prompt, parameter forms, model call and parsing
  ensemble.py                parallel samples → average → stacker blend → fallbacks
  stacker.py                 archive-trained LightGBM scored from the materials
  stacker_model/             model, topic model, metadata, parity fixture
  prediction_log.py          one durable JSON record per submitted asset
  dispersion.py              quarter spread log of submitted percentiles
  readiness.py               helpers for the pre-quarter replay check
  config.py, client.py, event_utils.py, webhook_verification.py
tools/
  readiness_check.py         replay archived events on the live image, judge the run
  replay_ab.py               paired replay of a prompt/config variant (offline A/B)
tests/                       offline: no API key, no network
```

## Configuration

Read from the environment; Modal loads `.env` at deploy time (template: `.env.example`).

| Variable | Default | Purpose |
|---|---|---|
| `EM_API_KEY` | required | API key, sent as `X-API-Key` |
| `EM_WEBHOOK_SECRET` | required | verifies incoming webhooks (`whsec_...`) |
| `LLM_PROVIDER` | `anthropic` | `openai` calls an OpenAI-compatible endpoint instead (the setup before queue 38A) |
| `ANTHROPIC_API_KEY` | Modal secret `em-anthropic` | required for Claude; without it the agent uses the option-skew fallback, then 0.5 |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Claude model |
| `ANTHROPIC_EFFORT` | `high` | Claude effort (`low` … `max`) |
| `OPENAI_API_KEY` | unset | required when `LLM_PROVIDER=openai` |
| `OPENAI_BASE_URL` | OpenAI | any OpenAI-compatible endpoint |
| `OPENAI_MODEL` | `gpt-5.4-nano` | the OpenAI setup used `gpt-6-luna` |
| `OPENAI_REASONING_EFFORT` | unset | the OpenAI setup used `xhigh` |
| `PREDICTION_SAMPLES` | 1 | parallel model calls per asset (1–5) |
| `STACKER_WEIGHT` | 0.1 (from the model) | blend weight of the stacker (0–0.8); `0` turns it off |
| `EM_API_BASE_URL` | production | API base URL |

## Tools

Both run on the live image with the live secrets and never submit anything.

```bash
# Before a quarter, and after any change to the agent (~$0.2)
uv run modal run tools/readiness_check.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz --n 20

# Offline A/B: replay a variant on archived events, then score pairs in research/
uv run modal run tools/replay_ab.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
    --arm ../research/replay_arms/live.json --label run1 --n 200
```

---

## Prerequisites

This repo uses [uv](https://docs.astral.sh/uv/) — install it from the
[uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

> **Prefer pip?** Run `python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`
> instead of `uv sync`, and drop the `uv run` prefix from every command below.

## Quickstart

### 0. Install and sign in to Modal

```bash
uv sync
```

If you're new to Modal, create a free account and authenticate (one time — skip if
you already have a Modal token on this machine):

```bash
uv run modal setup
```

### 1. Create an account and your first submission

Go to [Explaining Markets](https://portal.explainingmarkets.ai) and click
**Sign in** at the top right, then **Create an account**, and complete the
sign-up flow.

Once you're in, create a submission from the
[Submissions](https://portal.explainingmarkets.ai/submissions) page and
give it a public name. You'll land on its **Overview** tab, which has a
**Setup checklist** that walks you through the rest:

> **Credentials → Webhook URL → Submission is live → Verify your endpoint works**

The next steps map onto that checklist; the submission goes live automatically once
the first two are done.

### 2. Initialize credentials (checklist: *Credentials*)

Click **Initialize credentials** (the checklist's first item) to mint your **API
key** and **webhook signing secret**. A dialog shows them **once**, under the
heading *"Ready to paste into .env"*, already formatted — exactly the two lines this
starter needs:

> `EM_API_KEY=...`
>
> `EM_WEBHOOK_SECRET=whsec_...`

Click **Copy** (the dialog won't let you continue until you do) — you won't see
these again, so don't close it before the next step. (The API key authenticates
your prediction requests; the signing secret verifies incoming webhooks.)

**Note:** If you ever need new credentials — e.g., because they were accidentally
leaked — that same item becomes **Replace credentials**. Clicking it mints a new set
you can use to continue from **Step 3**.

### 3. Put your credentials in `.env`

Create your `.env` from the template, then paste the copied box into it, replacing
the two placeholder lines:

```bash
cp .env.example .env
```

That's the whole secret setup — Modal reads `.env` automatically at deploy time, so
there's no command to run. (`.env` is gitignored; never commit it. Add
`OPENAI_API_KEY` here too if you want real LLM predictions instead of the baseline.)

### 4. Deploy

```bash
uv run modal deploy modal_app.py
```

Modal prints a persistent public URL like
`https://<your-workspace>--explaining-markets.modal.run`. **That URL is your webhook
URL — copy it as-is, nothing to append.** The deployment keeps running after you
close your laptop.

### 5. Set your webhook URL, go live, and verify

Back on the Overview checklist, do **Webhook URL**: paste the URL from the previous
step (it must be reachable over HTTPS in production; `http://` is allowed in dev)
and click **Save webhook URL**. As soon as credentials and a URL are both set,
**Submission is live** flips on automatically — no extra action.

The last item, **Verify your endpoint works**, is optional but strongly
recommended. Click **Send test event** to send a synthetic delivery. Your
handler verifies it, sees `event_type == "TEST"`, submits a neutral 0.5
prediction back (test predictions are never scored), and ACKs with 200; the
checklist confirms your endpoint responded and your prediction came back. If
nothing appears right away, check the **Health** tab for rolling delivery
counters.

### 6. Where the strategy lives

`predict(event)` is called once per event after verification and returns one prediction per focal asset:

```python
[{"identifier_value": "AAPL", "predicted_percentile": 0.92}]
```

`predicted_percentile` is a float in `[0, 1]`: how the asset's next-day abnormal (market-adjusted) return will
rank across **all of the quarter's event outcomes** (0 = most negative, 0.50 = median, 1 = most positive). It is
a cross-sectional rank, not a percentile within the asset's own history.

`predict.py` only re-exports the package. The strategy is in `src/explaining_markets/` (see *Layout*): change
the prompt in `llm.py`, how materials are shown in `materials.py`, and sampling or blending in `ensemble.py`.
Test a change offline with `tools/replay_ab.py` before deploying it.

Only the first submission for an event is scored; re-POSTing is accepted but does not overwrite it.

---

## Rules & knowledge cutoff

Every event on the calendar (`GET /v1/events`) carries a `knowledge_cutoff`:
your agent must not use any information from after that instant. The value is
an ISO 8601 date-time in UTC (e.g. `2026-01-13T21:00:00Z`). The event payload
delivered to your webhook describes the event itself and is fair game. Subject
to that cutoff, there are no restrictions on data sources, models, or tools.
Full rules live in the [FAQ](https://explainingmarkets.ai/faq).

---

## Run the tests

```bash
uv sync --group dev
uv run pytest --cov
```

All tests run offline: no API key, no network. They cover the materials formatting, the model call's
parameter forms and parsing, sampling and fallbacks, the stacker (including parity with the research export),
the prediction log, the webhook app and the verifier against the competition's frozen signing vectors. CI
requires 92 % coverage.

---

## Troubleshooting

Webhook signatures cover the **exact bytes** the server sent. The most common
mistakes (all handled correctly by `modal_app.py`, but worth knowing if you
customize it):

- **Re-serializing the body before verification.** `json.dumps(json.loads(body))`
  reorders keys and adds spaces — verification fails. Always verify the raw bytes.
- **Using `request.json()` instead of `request.body()`.** Same issue: the parsed
  dict is no longer the original byte string. The handler reads `await
  request.body()`.
- **Ignoring the timestamp.** The verifier defaults to a 5-minute tolerance. If
  your clock drifts, pass `tolerance_seconds=` to `verify_webhook`.
- **Not deduping on `Webhook-Id`.** The server retries on 5xx and timeout, so the
  same event can arrive more than once. This app dedupes via a `modal.Dict`.

If predictions aren't landing: confirm your `.env` has `EM_API_KEY` and
`EM_WEBHOOK_SECRET` filled in (then re-deploy so Modal reloads it), that the
submission shows as live (the checklist's **Submission is live** item), and that
you pasted the deploy URL into the portal. The **Health** tab's prediction counter
should increment for non-TEST events.

If `modal deploy` errors that it can't find `.env`, you're missing the file —
`cp .env.example .env` and fill it in. Modal needs it present at deploy time.

For queue-based processing, swapping the vendored verifier for a published
package, and other extensions, see [`docs/advanced.md`](docs/advanced.md).
