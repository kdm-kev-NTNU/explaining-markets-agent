# Kø 37 — Strukturert scorecard + regresjon (frosset 2026-12-25, før kjøring)

Ingen scorecard-event er kjørt før denne planen. Trial 37A og 37B er registrert i
`FROZEN_TRIALS` i samme commit som planen.

## Bakgrunn
5 av 26 offentlige modellkort i topp 30 (nr. 4, 11, 13, 27, 28) lar LLM-en fylle ut faste felt som
en regresjon mapper til percentil, i stedet for å skrive tallet direkte (kø 35). Spørsmålet er om
det rangerer bedre enn dagens agent (Claude Opus 5.5, effort high, ett kall, direkte percentil).

## Cutoff-grense (skrevet før replay)
Claude Opus 5.5 har kunnskaps-cutoff i juni 2026. Grensen er `CUTOFF_DATE = 2026-06-30`
(`em_research.scorecard_regression`). Bare eventer med dato **strengt etter** grensen brukes til
trening og test; eventer uten tidsstempel droppes. Begrunnelse: arkivet oppgir ticker og dato, så
på eventer før cutoff kan modellen gjenkalle reaksjonen (Oda & Izumi 2612.28838: 81,2 % treff når
teksten kan dateres, 50,4 % når den ikke kan). En regresjon trent der lærer gjenkalling som
live-eventene ikke har. `fit` håndhever grensen og rapporterer hvor mange eventer som ble droppet.

## Endringen (av som standard)
`LLM_OUTPUT_MODE=scorecard` (agent/src/explaining_markets/scorecard.py): modellen fyller ni felt,
hvert et heltall fra −2 til +2, i samme prioritetsrekkefølge som dagens prompt: guidance,
scenario_placement, vs_buyside_bar, forward_content, reaction_history, strategic,
option_positioning, residual_surprise, tone. 0 betyr nøytralt eller ikke dekket. Strukturert utdata
(JSON-skjema) for Claude. Mappingen er lineær: `p = clip(0,5 + a + Σ w·felt, 0,02, 0,98)`.
Feltene lagres per event i replayen (`scorecards`); det er treningsdataene.

## Armer
- **Referanse:** dagens agent, `research/replay_arms/claude-opus-1s.json`, allerede kjørt i 38A på
  de samme eventene: `claude-opus-1s__confirm` (2026Q4, `sample_records(seed=0)`, offset 200, n 200).
  System-prompten og materials er uendret siden den kjøringen (siste endring i `llm.py`, 163ebd0,
  var før kjøringen og rørte bare kostnadsloggingen).
- **37A (prior):** `research/replay_arms/queue-37.json`, prior-vektene i `scorecard.PRIOR_WEIGHTS`
  (0,060 / 0,050 / 0,040 / 0,030 / 0,020 / 0,020 / 0,015 / 0,015 / 0,005, intercept 0), satt for hånd
  etter promptens rekkefølge uten å se data. Samme eventer som referansen → `queue-37__confirm`.
- **37B (ridge):** de samme 37A-kortene mappet med vekter fra `scorecard_regression fit`
  (ridge, alpha 1,0, ikke tunet; mål = kvartalsrang av car1 minus OLS-tilpasning på surprise-rang,
  som i 26A). Skåres offline med `scorecard_regression rescore` → `queue-37b__confirm`.
  Ingen nye modellkall.

## Treningsdata for 37B
`queue-37.json` på 2026Q3-arkivet (juli–september 2026, etter cutoff), `--offset 0 --n 400
--label train`. Disjunkt fra test-eventene (annet kvartal).
Reserve, bestemt nå: hvis 2026Q3-postene mangler `disclosure` (replayen trenger materials),
trenes det på 2026Q4 `--offset 610 --n 400 --label train`, disjunkt fra offset 0–605 som
38A og smoke har brukt.

## Kommandoer
```
cd agent
uv run modal run tools/replay_ab.py --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
    --arm ../research/replay_arms/queue-37.json --label confirm --n 200 --offset 200
uv run modal run tools/replay_ab.py --archive ../data/archive/EARNINGS_RELEASE_2026Q3.jsonl.gz \
    --arm ../research/replay_arms/queue-37.json --label train --n 400
cd ../research
uv run python -m em_research.scorecard_regression fit \
    --archive ../data/archive/EARNINGS_RELEASE_2026Q3.jsonl.gz \
    --run ../data/replay/2026Q3/queue-37__train.jsonl --out ../data/replay/queue-37-weights.json
uv run python -m em_research.scorecard_regression rescore --weights ../data/replay/queue-37-weights.json \
    ../data/replay/2026Q4/queue-37__confirm.jsonl ../data/replay/2026Q4/queue-37b__confirm.jsonl
uv run python -m em_research.replay_score --archive ../data/archive/EARNINGS_RELEASE_2026Q4.jsonl.gz \
    ../data/replay/2026Q4/claude-opus-1s__confirm.jsonl \
    ../data/replay/2026Q4/queue-37__confirm.jsonl ../data/replay/2026Q4/queue-37b__confirm.jsonl
```

## Metrikk
ΔR² på `p_llm`, parvis ΔΔR² mot referansen, bootstrap 2 000, seed 0 (`em_research.replay_score`).

## Regel
En variant (37A eller 37B) kan gå live hvis **alle** holder:
1. punktestimatet for ΔΔR² mot referansen er over **+0,014** (støygulvet fra A/A-replayen, kø 15);
2. andelen eventer utenfor LLM-veien (manglende eller ufullstendige kort) er ikke høyere enn i
   referansen;
3. ingen event bruker 240 s eller mer;
4. målt kostnad per event (fra `usage`) er rapportert.
Består begge, velges den med størst ΔΔR²; begge rapporteres (to trials). Begge punktestimatene og
intervallene rapporteres uansett.

**Utfall:** bestått → live-PR som setter `LLM_OUTPUT_MODE=scorecard` (og `SCORECARD_WEIGHTS` for 37B),
MODEL_CARD oppdateres (strukturert LLM-uttrekk + lært lineær mapping) og publiseres på nytt, og
beredskapssjekk på live-imaget. Punktestimat i (0, +0,014] → uavgjort: én utvidelse med de neste
200 bekreftelses-eventene (`--offset 400 --n 200`) for **både** referanse og 37A (~$14, etter
brukerens ja), regelen brukes på alle ~400 samlet; én utvidelse er hele sekvensen. Ellers → parkert.

## Kostnad
~$0,035 per event (målt $0,033 i 38A; kortet er noen tokens lengre enn ett tall): 37A 200 eventer
~$7, trening 400 eventer ~$14. Totalt ~$21. 37B koster ingenting ekstra.

## Forbehold
- Prior-vektene er satt for hånd; alpha er ikke tunet. Et søk over alpha eller felt er nye trials.
- Trening på Q3 og test på Q4 kan ha ulik fordeling; det er meningen (ut-av-tid), men kan straffe 37B.
- Kortene er Claude-spesifikke; vektene gjelder ikke for `LLM_PROVIDER=openai`.
- Stackeren påvirker ikke `p_llm`; `rescore` fjerner `p_final`, så 37B skåres bare på `p_llm`.
