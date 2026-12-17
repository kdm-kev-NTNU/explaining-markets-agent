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
