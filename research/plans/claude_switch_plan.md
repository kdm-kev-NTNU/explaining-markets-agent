# Kø 38 — Claude i stedet for GPT-6 Luna (frosset 2026-12-17, før kjøring)

## Bakgrunn
Brukeren har valgt å bytte til Claude (6 av 8 i topp 10 bruker Claude; ingen bruker GPT som
hovedmodell). Testen skal sikre at byttet ikke gjør agenten dårligere, og måle kostnad og drift.

## Armer (trial 38A)
- **Referanse:** dagens agent med GPT-6 Luna (xhigh), allerede kjørt på de samme eventene:
  `live__run1`/`live__run2` (events 1–200) og `live__confirm` (events 201–600).
- **38A:** `research/replay_arms/claude-opus.json`: `LLM_PROVIDER=anthropic`,
  `ANTHROPIC_MODEL=claude-opus-5-5`, `ANTHROPIC_EFFORT=high`. Samme prompt, materials og to kall
  per event. Stackeren påvirker ikke `p_llm`.

## Data
2026Q4-arkivet, `sample_records(seed=0)`: `--offset 0 --n 200 --label run1` og
`--offset 200 --n 400 --label confirm`. Kostnad anslått ~$55.

## Metrikk
ΔR² på `p_llm`, parvis ΔΔR² (Claude − Luna), bootstrap 2 000, seed 0. Hovedtall: de 400
bekreftelses-eventene (`*__confirm`). De første 200 rapporteres i tillegg, mot `live__run1`.

## Regel (ikke-dårligere, fordi brukeren ønsker byttet)
Claude går live hvis **alle** holder:
1. nedre grense i 95 %-intervallet for ΔΔR² på bekreftelses-eventene er over −0,014 (ikke
   klart dårligere enn Luna);
2. ingen event bruker 240 s eller mer, og andelen events utenfor LLM-veien er ikke høyere enn i
   referansen;
3. målt kostnad per event (fra `usage`) er rapportert.
Punktestimatet og om Claude slår Luna rapporteres uansett.

## Forbehold
- Claude Opus 5.5 har kunnskaps-cutoff i juni 2026; Q4-eventene (okt–des 2026) ligger etter den,
  så Claude-armen er uten lekkasje. Lunas cutoff er ukjent og kan favorisere Luna.
- Effort `high` er valgt uten tuning; en effort-sammenligning er en egen trial.

## Endring 2026-12-19, før kjøring: budsjett ~$10 (erstatter Armer, Data og Regel over)
Brukeren har satt et budsjett på om lag $10. Ingen Claude-event er kjørt før denne endringen.

- **Arm 38A:** `research/replay_arms/claude-opus-1s.json`: som over, men `PREDICTION_SAMPLES=1`
  (ett kall per event i stedet for to). Det er konservativt mot Claude: snittet av to kall har
  mindre støy enn ett. Består Claude med ett kall, holder konklusjonen med to.
- **Smoke:** 5 eventer utenfor test-eventene (`--offset 600 --n 5 --label smoke`) for å måle
  kostnad per event fra `usage` (ny logging i `llm.USAGE_LOG`, lagret per event av
  `replay_ab.py`). Pris: Claude Opus 5.5 $4 / $20 per million input/output-tokens, cache-lesing
  $0,20 (thinking telles som output). Smoke-eventene skåres ikke.
- **Hovedkjøring:** `--offset 200 --n 200 --label confirm`, altså de første 200 av
  bekreftelses-eventene, parvis mot de samme eventene i `live__confirm` (Luna, to kall). Blir
  smoke-kostnaden over $0,05 per event, reduseres n slik at anslått totalkostnad holder seg
  under $10, likevel ikke under 150; under 150 stoppes testen og brukeren spørres.
- **Metrikk:** ΔΔR² på `p_llm` (Claude − Luna), bootstrap 2 000, seed 0.
- **Regel:** som over (nedre grense i 95 %-KI over −0,014; ingen event ≥ 240 s; andelen utenfor
  LLM-veien ikke høyere enn i referansen; kostnad rapportert). Med ~200 eventer er halv
  KI-bredde ~0,014 (målt på eksisterende replayer), så i praksis må Claude score omtrent som
  Luna eller bedre for å bestå.
- **Utfall:** bestått → Claude går live (egen PR). Øvre grense under 0 → bli på Luna.
  Ellers uavgjort → én utvidelse med de neste 200 bekreftelses-eventene
  (`--offset 400 --n 200`, ~$10 til, etter brukerens ja), og regelen brukes på alle ~400 samlet.
  Én utvidelse er hele sekvensen; ingen flere kikk.
- Events 1–200 (`run1`) kjøres ikke i denne versjonen.
