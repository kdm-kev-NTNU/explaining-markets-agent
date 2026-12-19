# Cursor Automation — Modal deploy

Erstatt Hermes `explaining-markets-deploy` (hvert 10. min) med denne.

## Draft (lim inn i Create Automation)

| Felt | Verdi |
|------|--------|
| Name | Explaining Markets — Modal deploy |
| Description | Ved push til main: pytest, deretter `modal deploy`. Ingen Hermes. |
| Trigger | Git push til `main` på `kdm-kev-NTNU/explaining-markets-agent` |
| Tools | Terminal, GitHub |
| Repo | `kdm-kev-NTNU/explaining-markets-agent` · branch `main` |
| Secrets (Cloud Agent) | `MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET`, og evt. `EM_API_KEY` + `EM_WEBHOOK_SECRET` + `OPENAI_API_KEY` hvis deploy fortsatt leser `.env` |

> Modal-appen bruker `Secret.from_dotenv` ved deploy, pluss Modal-secreten `em-anthropic` (Claude-nøkkelen, kø 38A). Cloud Agent har ikke din lokale `.env`.  
> Ny Claude-nøkkel: `modal secret create em-anthropic --force --from-dotenv <fil med bare ANTHROPIC_API_KEY=...>`.  
> **Før første kjøring:** legg token + EM-nøkler som Cloud Agent-secrets, og la automasjonen skrive `agent/.env` midlertidig før deploy (se prompt under). Eller flytt credentials til Modal Secret Store og oppdater `modal_app.py` senere.

## Instructions (lim inn som prompt)

```
Du deployer Explaining Markets Modal-webhooken.

Repo: explaining-markets-agent. Jobb kun under agent/.

1. cd agent
2. Installer deps: uv sync
3. Kjør tester: uv run pytest
   Stopp ved feil. Ikke deploy.
4. Sørg for at Modal er autentisert via miljøvariablene MODAL_TOKEN_ID og MODAL_TOKEN_SECRET
   (allerede satt som Cloud Agent-secrets — ikke logg dem, ikke commit dem).
5. Skriv agent/.env fra secrets (aldri commit):
   EM_API_KEY=…
   EM_WEBHOOK_SECRET=…
   OPENAI_API_KEY=…   # hvis satt
   (Claude-nøkkelen ligger i Modal-secreten em-anthropic og skal ikke skrives her.
   Claude med ett kall er standard i koden siden kø 38A; LLM_PROVIDER trengs ikke.)
6. Deploy:
   uv run modal deploy modal_app.py
7. Health-sjekk: GET på Modal-URLen som printes (path /). Forvent 200/JSON health.
8. Slett agent/.env etter deploy hvis du opprettet den.
9. Avslutt med én linje: DEPLOY ok:true · <modal-url>  eller DEPLOY ok:false · <årsak>

HARD STOP:
- Ikke endre predict.py, SYSTEM_PROMPT, eller webhook-logikk «underveis».
- Ikke merge PRs. Ikke rør research/ eller web/ i denne jobben.
- Ikke print secrets.
```

## Etter at den er lagret

1. Deaktiver Hermes `explaining-markets-deploy`.
2. Push en tom/no-op commit til `main` (eller **Run now**) for å verifisere.
3. Behold Hermes deploy **ikke** parallelt — dobbel deploy er rot.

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

