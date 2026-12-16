# Frosset plan — ut-av-utvalg på Q4 2026 (kø 13, 23, 24)

Skrevet 2026-12-16, før noe Q4-utfall er lest. Ingen resultater i denne fila.

## Data

`EARNINGS_RELEASE_2026Q4.jsonl.gz`, lastet ned 2026-12-15. Arkivet er bygget
2026-12-14 og er **ikke forseglet** (`sealed: false`, events til 11. des).
Dekningen er 2828 skårede rader, 2790 med preview og 1403 med opsjonsstats.
Q4-previewene var live og er point-in-time; Q3-previewene var det ikke.
Kvartalene 2025Q4–2026Q2 har verken preview eller opsjonsstats og kan ikke
teste disse armene.

## Armer

De fem frosne trialene: 13A, 13B, 24A, 23A og 23B. Formlene er uendret,
og ingenting estimeres. Det er ingen nye trials og ingen snudde varianter.
ΔR² bryr seg ikke om fortegn, så retningen leses fra β₁.

## Bekreftelseskriterium per arm

En arm regnes som bekreftet på Q4 bare når alle tre punktene holder:

1. Holm-justert p < 0,05 innen Q4-familien (de fem armene).
2. Samlet β₁ på Q4 har samme fortegn som på Q3. For 13A og 23A er det
   *motsatt* av den opprinnelige hypotesen, for 24A og 23B det samme som
   hypotesen.
3. Ukentlig FM på Q4: samme fortegn i ≥ 60 % av ukene.

PBO og deflatert sannsynlighet rapporteres, men porten for live krever i
tillegg alt i `trial_ledger_plan.md`. En arm som bekreftes blir et nytt
manuelt 3c-punkt, og kan ikke gå rett i prompten.

## Etterpå

Når Q4 forsegles kjøres alt på nytt, og den forseglede kjøringen er den som
gjelder. Resultatene rapporteres uansett utfall.
