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

## Resultat 34A (kjørt 2026-12-16, etter frysing)
193 felles events. full-preview ΔR² 0,173 mot live 0,154 / 0,160:
ΔΔR² +0,019 [−0,001, +0,041] mot run1 og +0,013 [−0,007, +0,033] mot run2. Ingen kall feilet,
maks latens 40 s. Regelen over er **ikke** oppfylt (begge under 0,014 eller intervall gjennom 0).

## Tillegg 2026-12-16: bekreftelsestest 34B (frosset før kjøring)
34A ga et positivt, men usikkert utslag. Å kjøre flere events og legge dem til 34A ville vært
optional stopping. 34B er derfor en **ny, uavhengig test** på andre events:
- **Data:** samme seedede rekkefølge (`sample_records(seed=0)`), events nr. 201–600
  (`--offset 200 --n 400`), altså 400 Q4-events som ikke var med i 34A.
- **Armer:** `live.json` og `full-preview.json`, begge `--label confirm`, ellers som 34A.
- **Regel:** kø 34 går til en live-PR bare hvis ΔΔR² (full-preview − live) på de nye eventene er
  **over 0,010** (A/A-støygulvet ved ~400 events, 0,014/√2) **og** 95 %-intervallet ligger over 0.
  Ellers parkeres kø 34, og komprimeringen beholdes.
- 34A og 34B rapporteres hver for seg; de slås ikke sammen.

## Resultat 34B (kjørt 2026-12-16, etter frysing)
386 felles events (ingen overlapp med 34A). live ΔR² 0,091, full-preview 0,085:
ΔΔR² **−0,006 [−0,017, +0,004]**, p 0,89. Regelen er ikke oppfylt. Utslaget i 34A var støy.
**Kø 34 parkeres; komprimeringen beholdes.** Ingen kall feilet, maks latens 37 s.
Til sammenligning ga arrangørens Luna+preview-baseline 0,090 på de samme 386 eventene, så
dagens agent ligger fortsatt på nivå med den.
