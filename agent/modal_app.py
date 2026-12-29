"""Modal deployment for the Explaining Markets starter.

This is plumbing — you shouldn't need to edit it. It defines a small FastAPI app
and deploys it as a persistent, public web endpoint:

    GET  /    health check
    POST /    receive a signed event, verify, ACK, then predict and submit
              (POST /competition/webhook is kept as an alias of the same handler)

The webhook is served at the root path on purpose: the URL Modal prints on deploy
*is* your webhook URL — paste it into the portal as-is, nothing to append.

Deploy:    uv run modal deploy modal_app.py
Dev/local: uv run modal serve modal_app.py

The webhook handler ACKs first, then predicts. It verifies the signature, returns
200, and spawns `predict_and_submit` — a separate Modal function with its own
container — to run your `predict()` from predict.py and POST the result. Two
clocks:

  * 20 seconds to ACK the delivery. Miss it and the platform retries; repeated
    failures disable your webhook.
  * 5 minutes from that ACK to submit your prediction.

Predicting before the ACK spends the 5-minute budget inside the 20-second one.
Spawning rather than using a background task also means the work doesn't depend
on the web container staying alive.

Deliveries are deduped on the `Webhook-Id` header (the server retries on
4xx/5xx/timeout, so the same event can arrive more than once).

Note: we deliberately do NOT use `from __future__ import annotations` here. The
route handlers are defined inside `web()`, and FastAPI must see the real `Request`
/ `Response` classes (not stringized annotations it can't resolve from this nested
scope) to inject them correctly — otherwise it treats `request` as a query
parameter and rejects every delivery with 422.
"""

from datetime import UTC
from pathlib import Path

import modal

app = modal.App("explaining-markets-starter")

image = (
    modal.Image.debian_slim()
    .apt_install("libgomp1")  # OpenMP runtime that the LightGBM wheel links against
    .pip_install(
        "fastapi[standard]",
        "httpx",
        "openai",
        "pydantic",
        # Stacker (research queue 32): versions pinned to the ones it was trained with.
        "numpy==2.4.6",
        "scikit-learn==1.9.1",
        "lightgbm==4.7.0",
        "joblib==1.6.0",
        "anthropic==2.22.0",
    )
    .add_local_python_source("explaining_markets", "predict")
    .add_local_dir(
        str(Path(__file__).resolve().parent / "src" / "explaining_markets" / "stacker_model"),
        remote_path="/root/stacker_model",
    )
)

# Distributed key-value store for idempotency, keyed on the Webhook-Id header.
# Three states:
#
#   "in_flight"   a job is running right now — skip duplicates so you never pay
#                 for the same model call twice
#   "done"        the API accepted a prediction — skip forever
#   absent        never seen, or the last attempt raised — (re)run it
#
# Marking an event done up front would be the bug: a failed prediction would
# look handled. This Dict persists across redeploys, so "done" is durable.
seen_webhooks = modal.Dict.from_name("em-webhook-dedupe", create_if_missing=True)

# Submitted percentiles by calendar quarter, for the passive spread log.
# Written only after the API has accepted the prediction. Reading it back
# never changes the number that was submitted. A failed write is ignored.
spread_observations = modal.Dict.from_name("em-prediction-spread", create_if_missing=True)

# Durable per-asset prediction log (research queue 15/30): one JSON file per
# scored asset with the LLM samples, the stacker's part and the submitted
# number. A Volume, not a Dict: Dict entries expire after 7 idle days. Written
# only after the API has accepted the prediction; a failed write is ignored.
prediction_log = modal.Volume.from_name("em-prediction-log", create_if_missing=True)
PREDICTION_LOG_ROOT = "/pred_log"

# Per-ticker earnings-reaction history for the stacker (research queue 36). Realised outcomes from
# the competition archive, so they live in a private Volume, not in git or the image source.
# Refresh each quarter: uv run modal volume put --force em-stacker-history <history.json> /history.json
stacker_history = modal.Volume.from_name("em-stacker-history", create_if_missing=True)

# Credentials are read from your local .env at deploy time (see .env.example). The Claude key
# (research queue 38A) lives in Modal's secret store, so a deploy that writes .env without it
# (the deploy automation) still has it:  modal secret create em-anthropic --from-dotenv <file>
secrets = [modal.Secret.from_dotenv(__file__), modal.Secret.from_name("em-anthropic")]


def _claim(webhook_id):
    """Reserve this webhook_id. False means it's already in flight or done.

    `skip_if_exists` makes this an atomic claim, so two containers handling a
    duplicate delivery at the same moment can't both win.
    """
    if not webhook_id:
        return True
    return seen_webhooks.put(webhook_id, "in_flight", skip_if_exists=True)


async def _claim_aio(webhook_id):
    """`_claim` for the async route.

    Modal's blocking interfaces run their own event loop under the hood, so
    calling them from inside an `async def` stalls the loop — the exact problem
    ACKing first is meant to solve. The `.aio` variants are the async-native
    ones; the request path must use these, and only these.
    """
    if not webhook_id:
        return True
    return await seen_webhooks.put.aio(webhook_id, "in_flight", skip_if_exists=True)


def _release(webhook_id, submitted):
    """Mark the claim done on success, or drop it so a redelivery can retry."""
    if not webhook_id:
        return
    if submitted:
        seen_webhooks[webhook_id] = "done"
    else:
        seen_webhooks.pop(webhook_id, None)


@app.function(
    image=image,
    secrets=secrets,
    timeout=600,
    retries=0,
    volumes={PREDICTION_LOG_ROOT: prediction_log, "/stacker_history": stacker_history},
)
def predict_and_submit(event: dict, webhook_id: str | None = None):
    """Run the model and submit the prediction, off the request path.

    Runs in its own container, so it is unaffected by the web endpoint scaling
    down. The delivery has already been ACKed by the time this starts, which
    means nothing upstream will retry it — the single retry configured on the
    model call in predict.py is the only one you get.

    After a scored submit is accepted, the percentile is appended to the
    quarter's spread log. That write cannot change the submitted number, and
    a failure there still leaves the delivery marked done.
    """
    from explaining_markets.client import submit_predictions
    from explaining_markets.config import Config
    from explaining_markets.event_utils import is_test, neutral_predictions
    from explaining_markets.pipeline import predict_with_trace

    submitted = False
    predictions = None
    traces: list[dict] = []
    try:
        if is_test(event):
            predictions = neutral_predictions(event)
        else:
            predictions, traces = predict_with_trace(event)
        submit_predictions(
            event_id=event["event_id"],
            predictions=predictions,
            config=Config.from_env(),
        )
        submitted = True
    except Exception as exc:
        # Log loudly — `modal app logs explaining-markets-starter` finds it.
        print(f"[ERROR] prediction failed for event {event.get('event_id')}: {exc}")
    else:
        # After acceptance. A logging failure must not look like a missed submit.
        _record_spread(event, predictions)
        _record_predictions(event, traces)
    finally:
        _release(webhook_id, submitted)


def _record_predictions(event, traces):
    """Write one durable record per scored asset. Never raises."""
    if not traces or event.get("event_type") == "TEST":
        return
    try:
        from datetime import datetime
        from pathlib import Path

        from explaining_markets import prediction_log as plog
        from explaining_markets.llm import active_system_prompt

        context = plog.run_context(active_system_prompt())
        accepted_at = datetime.now(UTC).isoformat()
        root = Path(PREDICTION_LOG_ROOT)
        for trace in traces:
            record = plog.build_record(event, trace, accepted_at=accepted_at, context=context)
            print(plog.log_line(record))
            if root.is_dir():  # the Volume mount; absent outside Modal
                plog.write_record(root, record)
        if root.is_dir():
            prediction_log.commit()
    except Exception as exc:
        print(f"[WARN] prediction log failed for event {event.get('event_id')}: {exc}")


def _record_spread(event, predictions):
    """Log quarter spread for a scored submit. Test deliveries are not scored."""
    if not predictions or event.get("event_type") == "TEST":
        return
    try:
        from explaining_markets.dispersion import observe_submitted

        observe_submitted(event, predictions, spread_observations)
    except Exception as exc:
        print(f"[WARN] dispersion log failed for event {event.get('event_id')}: {exc}")


@app.function(image=image, secrets=secrets)
@modal.asgi_app(label="explaining-markets")
def web():
    from fastapi import FastAPI, Request, Response

    from explaining_markets import WebhookVerificationError, verify_webhook
    from explaining_markets.config import Config
    from explaining_markets.event_utils import log_deadline

    api = FastAPI(title="Explaining Markets starter")

    @api.get("/")
    def health() -> dict:
        return {"ok": True, "service": "explaining-markets-starter"}

    @api.post("/")
    @api.post("/competition/webhook")  # alias, so an explicit-path URL also works
    async def competition_webhook(request: Request) -> Response:
        config = Config.from_env()

        raw_body = await request.body()  # raw bytes — never request.json()
        try:
            event = verify_webhook(
                raw_body=raw_body,
                headers=request.headers,
                secret=config.webhook_secret,
            )
        except WebhookVerificationError as exc:
            return Response(content=str(exc), status_code=401)

        webhook_id = event.get("id")
        if not await _claim_aio(webhook_id):
            return Response(status_code=200)

        log_deadline(event)
        # Everything slow happens after this 200 goes out. The portal's "Test
        # Webhook" button sends a synthetic TEST event; it takes the same path
        # and submits a neutral prediction (accepted by the API, never scored)
        # so the test exercises your full receive -> submit loop.
        await predict_and_submit.spawn.aio(event, webhook_id)
        return Response(status_code=200)

    return api
