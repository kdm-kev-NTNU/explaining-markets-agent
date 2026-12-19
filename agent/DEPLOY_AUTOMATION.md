# Modal deploy

Deploy går i GitHub Actions (`.github/workflows/ci.yml`, jobben `deploy`). Den kjører ved push til
`main` når lint og alle testjobbene er grønne, skriver `agent/.env` fra repo-secrets, kjører
`uv run modal deploy modal_app.py`, sjekker `/` og sletter `.env`. Cursor-automasjonen er erstattet.

Repo-secrets (Settings → Secrets and variables → Actions):

| Secret | Krav |
|---|---|
| `MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET` | påkrevd (samme som ops-rapporten) |
| `EM_API_KEY`, `EM_WEBHOOK_SECRET` | påkrevd; uten dem feiler jobben før deploy |
| `OPENAI_API_KEY` | valgfri, bare hvis `LLM_PROVIDER=openai` |

`ANTHROPIC_API_KEY` ligger i Modal-secreten `em-anthropic`, ikke i `.env`.
Ny Claude-nøkkel: `modal secret create em-anthropic --force --from-dotenv <fil med bare ANTHROPIC_API_KEY=...>`.

Deploy skjer bare når en push endrer `agent/` (research-commits trigger ikke deploy).
Manuell deploy: Actions → CI → Run workflow på `main`, eller lokalt `cd agent && uv run modal deploy modal_app.py`.

## Før og under Q1

**Beredskapssjekk** (før vinduet åpner, og etter hver agentendring). Den spiller ~20 arkiverte
Q4-events gjennom det live imaget med ekte modellkall. Ingenting sendes inn, og
produksjonsloggen røres ikke. Den koster ~$0,10–0,50.

```bash
cd agent
uv run modal run tools/readiness_check.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz --n 20
```

`VERDICT: OK` krever at hvert event:

- går gjennom LLM-en og får alle samples;
- får stackeren brukt;
- blir ferdig på under 240 s, uten `[WARN]` eller `[ERROR]`.

Resultatet lagres i `data/own_predictions/readiness/` (gitignorert).

**Daglig ops-rapport** over prediksjonsloggen (Modal Volume `em-prediction-log`):

```bash
uv run --project research python -m em_research.own_predictions --pull --ops --since 2027-01-01
```

Rapporten flagger, og avslutter med exit 1, når:

- fallback eller nøytral 0,5 står for mer enn 5 % av en dag;
- stackeren ikke er brukt på mer enn 5 %;
- det finnes mer enn én konfigurasjon (modell / effort / prompt / stacker) samme dag.

Den kjører daglig i GitHub Actions (`.github/workflows/ops-report.yml`, 07:41 UTC, siste to døgn).
Den trenger repo-secretene `MODAL_TOKEN_ID` og `MODAL_TOKEN_SECRET`. Lag et eget token med
`modal token new`, så det kan trekkes tilbake. Uten secretene hopper den over.
Når noe er flagget, feiler kjøringen, og GitHub sender e-post. Loggene er offentlige (repoet er
offentlig), så rapporten skriver bare tellinger og konfigurasjon.

## Stacker-historikk (hvert kvartal)

Stackeren bruker hver tickers tidligere earnings-reaksjoner (kø 36). Tabellen er realiserte utfall
fra konkurranse-arkivet, så den ligger **ikke** i git, men i den private Modal-volumen
`em-stacker-history`, som `predict_and_submit` monterer på `/stacker_history`.

Når et nytt kvartal er lagt til i arkivet (`data/archive/`), lag modell og tabell på nytt og last opp:

```bash
cd research
uv run python -m em_research.stacker --stage export --history yes --w 0.2 \
    --export-dir ../agent/src/explaining_markets/stacker_model
cd ../agent
MSYS_NO_PATHCONV=1 uv run modal volume put --force em-stacker-history \
    src/explaining_markets/stacker_model/history.json /history.json
```

Commit modellfilene (ikke `history.json`, den er gitignorert) og kjør beredskapssjekken. Den
flagger `stacker history table missing` hvis tabellen ikke ble funnet. Mangler tabellen live, blir
historikken behandlet som ukjent, og `[STACKER]`-linjen viser `hist=MISSING`.

