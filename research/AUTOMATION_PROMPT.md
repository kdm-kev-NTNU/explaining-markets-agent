# Cursor Automation — queue auto-PR

Opprett denne via **Agents Window** → Automations (chat-handoff er ikke tilgjengelig i alle sesjoner).

## Draft

| Felt | Verdi |
|------|--------|
| Name | Explaining Markets — queue auto-PR |
| Description | Hver fredag: ta neste kø-punkt og åpne en PR. `auto_pr`-punkter merges når CI er grønn; `live_prompt`/`live_infra` blir utkast-PR som venter på replay-test og menneskelig godkjenning. |
| Trigger | Cron fredag 11:00 (`0 11 * * 5`) |
| Tools | GitHub (branch + PR), terminal/pytest |
| Repo | `kdm-kev-NTNU/explaining-markets-agent` (default branch) |
| To finish in editor | Bekreft cron-tidssone, repo-scope, Cloud Agent compute |

## Instructions (lim inn som prompt)

```
Du kjører i explaining-markets-agent.

1. Valider research/queue.yaml:
   cd web && python -m app.research_registry --check ../research/queue.yaml --forskning ../research/FORSKNING.md
   Stopp ved feil.

2. Velg neste punkt blant status == queued, lavest rank.
   Rekkefølge: først automation == auto_pr, deretter risk live_prompt eller live_infra
   (de står som automation: manual; validatoren krever det, og det blokkerer ikke arbeidet).
   Hvis ingen: merge åpne, grønne kø-PR-er som IKKE har etiketten needs-replay, og avslutt.

3. live_prompt og live_infra skal implementeres, ikke hoppes over, men ALDRI merges
   av denne automasjonen. En merge til main deployer agenten, og en live-endring må
   først slå dagens agent i en parvis replay-test.
   Endring i agent/src/explaining_markets/ (llm.py, materials.py, ensemble.py) og
   Modal-webhook er lov når punktet krever det. Behold scoring-kontrakten i docs/APPROACH.md.
   Ikke kall OpenAI. Ikke kjør arkiv-prediksjoner. Ikke publiser model card i portalen.

4. Lag branch auto/queue-<id>.

5. Implementer kun det punktet tillater:
   - docs (kø 9): utkast til MODEL_CARD.md via model-card-skill-mønsteret; ikke publiser.
   - offline_analysis (kø 10/12): frosset plan + modul i research/src/em_research/; ingen kjøreresultater.
   - observability (kø 15): passiv spredningslogging (sd / andel i midtbånd) — ingen multi-run LLM-kall.
   - live_prompt / live_infra: den konkrete endringen kø-punktet beskriver, med tester.

6. Kjør testene: `uv run pytest` i agent/ og research/, `pytest` i web/. Stopp ved feil.
   Ikke merge en rød PR.

7. Oppdater queue.yaml: status → in_progress, append history med date, note, pr-URL (når kjent).
   Etter merge: status → partial hvis noe av punktet gjenstår, ellers done.

8. Åpne PR med tittel `type: kort beskrivelse` (feat/fix/docs/test/chore).
   I body: kø-id, trials=1 (eller antall varianter forsøkt), cutoff-antagelse (ukjent for modellen).
   - auto_pr-punkter (docs, offline_analysis, observability): merge når CI er grønn. Ikke force-push.
   - live_prompt / live_infra: åpne som UTKAST-PR med etiketten needs-replay. Ikke merge.
     Legg ved en replay-arm i research/replay_arms/queue-<id>.json som beskriver endringen
     (env, preview_max_chars eller system_prompt_file), og skriv testkommandoen i PR-teksten:
       cd agent && uv run modal run tools/replay_ab.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
           --arm ../research/replay_arms/live.json --label run1 --n 200
       (samme med --arm ../research/replay_arms/queue-<id>.json)
       cd research && uv run python -m em_research.replay_score --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
           ../data/replay/2026Q4/live__run1.jsonl ../data/replay/2026Q4/queue-<id>__run1.jsonl
     Mennesket kjører testen og merger bare hvis varianten slår dagens agent med mer enn
     støygulvet (ca. ±0,014 ΔR² ved 200 events) og MODEL_CARD.md er oppdatert ved behov.
```

## Første kandidater (allerede merket `auto_pr` i queue.yaml)

- #9 model card (docs)
- #15 spredningsvakt / logging (observability) — ikke multi-run
- #10 / #12 ablasjonsplan + script (offline_analysis)

## Research-cron (fredag 09:15) — separat automatisering

Se [`CRON_CONTRACT.md`](CRON_CONTRACT.md). Den ukentlige research-cronen må synke
`queue.yaml` når den skriver nye «Bruk (kø N)»-punkter i FORSKNING.md — ellers
driver ikke siden eller denne auto-PR-automasjonen.
