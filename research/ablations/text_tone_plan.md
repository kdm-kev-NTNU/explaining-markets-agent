# Frosset plan — kø 20 og 21A, tone fra call-facts

To trials, registrert i `FROZEN_TRIALS` før noen arkivkjøring. Ordlistene er
skrevet for prosjektet og frosset i `text_features.py`. Jeg har sett på
dekningen (bare features), ikke på utfall. (Jansen kap. 14 og 15.)

## Data

`earnings-call-facts` (liste av setninger) finnes i alle fem arkivkvartaler,
2025Q4–2026Q4. Dekningen er nær 100 %, og 93–98 % har minst én setning om
guidance eller outlook.

## Feature

Netto tone = (positive − negative) / (positive + negative + 1) over
små-bokstav-ord. Det er ingen negasjonshåndtering og ingen vekting.
Ordlistene er egne, ikke Loughran–McDonald (lisens).

## Trial 20A

prediksjon = rang(netto tone over alle facts). Uten facts er prediksjonen 0,5.

Hypotese: β₁ > 0. Forventningen er svak (kø 4: tone er ikke en signalvei,
og LLM-er leser tonen allerede). 20A er en negativ kontroll og rapporteres
uansett utfall.

## Trial 21A

prediksjon = rang(netto tone over facts som nevner guidance eller outlook).
Uten slik setning er prediksjonen 0,5.

Hypotese: β₁ > 0, og sterkere enn 20A fordi prompten vekter guidance
høyest.

## Sammenligning

Ingenting tilpasses, så hvert kvartal er en egen test: 2025Q4, 2026Q1,
2026Q2, 2026Q3 og 2026Q4 (Q4 er ikke forseglet).

- **Per kvartal:** F-test mot surprise, Holm innen arkivet, PBO over alle
  cachede armer på arkivet og ukentlig FM.
- **Konsistens:** 20A eller 21A regnes som et funn bare når Holm-p < 0,05 i
  minst tre av fem kvartaler, med samme fortegn i alle tre.
