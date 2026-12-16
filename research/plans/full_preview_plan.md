# Kø 34 — hel preview uten komprimering (frosset 2026-12-16, før kjøring)

## Spørsmål
Gir det bedre rangering å sende previewen ordrett, slik arrangørens baseline gjør, i stedet for
dagens komprimering til 8 000 tegn med seksjonsbudsjetter (`materials.compress_preview`)?

## Armer (trial 34A, én trial)
- **Referanse:** dagens live-agent, `research/replay_arms/live.json`. Allerede kjørt to ganger
  (`live__run1`, `live__run2`) på samme utvalg; de to kjøringene er A/A-støygulvet.
- **34A:** `research/replay_arms/full-preview.json` (`preview_max_chars` 200 000), ellers identisk:
  GPT-6 Luna, xhigh, to kall per event, samme prompt.

## Data
- 2026Q4-arkivet, `readiness.sample_records(n=200, seed=0)`: de samme 200 eventene som A/A-testen.
- Én kjøring av 34A (`label run1`), med ekte Luna-kall på live-imaget, ingen innsending. Kostnad ~$2.

## Metrikk
- ΔR² på LLM-delen (`p_llm`), percentilrang over hele Q4-arkivet, felles events som alle tre
  kjøringer fullførte via LLM-en (`em_research.replay_score --field p_llm`).
- Parvis ΔΔR² for 34A mot hver av `live__run1` og `live__run2`, bootstrap-KI (2 000 trekk, seed 0).

## Beslutningsregel
34A går videre til en live-PR bare hvis **alle** holder:
1. ΔΔR² mot begge referansekjøringene er over 0,014 (A/A-støygulvet ved ~200 events).
2. Begge 95 %-intervallene ligger over 0.
3. Ingen event bommer på fristen (240 s) eller faller ut av LLM-veien oftere enn i referansen.

Ellers: kø 34 settes til `rejected` (eller `parked` hvis effekten er positiv men under gulvet), og
komprimeringen beholdes.

## Forbehold
- Cutoff for Luna er ukjent; Q4-utfall kan være kjent for modellen. Det rammer begge armer likt,
  så den parvise sammenligningen er mer robust enn nivåene.
- 200 events oppdager bare effekter over ~0,014.
