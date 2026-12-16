# Presentation site (FastAPI)

Public pages for the project (standings, approach) and an admin-only research board that renders
`research/FORSKNING.md` and `research/queue.yaml` straight from GitHub (`main`, cached 10 minutes).

## Run locally

```bash
cd web
pip install -r requirements-dev.txt     # requirements.txt alone is the runtime set Railway installs
uvicorn app.main:app --reload --port 8000
```

## Admin login (research board)

The research page needs a login. Set all three variables; without them login is disabled (fail closed).

| Variable | Purpose |
|---|---|
| `ADMIN_USERNAME` | admin user name |
| `ADMIN_PASSWORD` | admin password |
| `SESSION_SECRET` | signs the session cookie (any long random string) |

On Railway, set the same variables under the service's Variables.

## Standings

The home page shows the project's place on the organisers' public leaderboard JSON (cached 10 minutes). The
name defaults to the submission's public name and can be overridden with `LEADERBOARD_NAME`. If the fetch
fails, the card is hidden. History is logged daily by `.github/workflows/leaderboard-snapshot.yml` to
`data/leaderboard_history.csv` (run by hand: `python scripts/snapshot_leaderboard.py`).

## Research queue tools

The research cron uses these from `web/`:

```bash
python -m app.research_registry --check ../research/queue.yaml --forskning ../research/FORSKNING.md
python -m app.queue_mutate set-status --id 15 --status partial --note "…"
```

`--check` also runs in CI.

## Tests and deploy

```bash
pytest --cov            # CI requires 89 %
```

Railway reads `railway.json` (root directory `web/`). Health check: `GET /healthz`.
