# Frosset plan — kø 31, størrelses-tilt i live-agenten

Skrevet 2026-12-16, før noen vekt er regnet ut. 23A er bekreftet ut av
utvalget på Q4: store selskaper får høyere car1-rang. Nesten hele effekten
fanges allerede av LLM-er, og det som gjenstår er 0–0,003 utover arrangørens
baselines.

## Form

p' = klipp(p + w · (størrelsesrang − 0,5), 0, 1)

- p er LLM-snittet etter `combine_samples`.
- Størrelsesrangen er persentilen av log10(markedsverdi) mot en fast
  referansefordeling av markedsverdier fra tidligere previews. Store
  selskaper får høy rang.
- Mangler markedsverdi, eller mangler preview, er p' = p.
- Markedsverdien leses av samme deterministiske regex som i kø 23.

## Valg av w (frosset)

- Rutenett: w ∈ {0; 0,02; 0,04; 0,06; 0,08; 0,10; 0,15}.
- Stedfortreder for vår LLM: hver av arrangørens baselines.
- Mål: snittet av ΔR²(y | surprise, baseline-tiltet) over baselines.
- Utvalg på 2026Q3 (forseglet), med referansefordeling fra Q3-previews.
- Validering på 2026Q4 med samme Q3-referanse, slik det ville vært live.
- Velges w = 0 på Q3, er anbefalingen å ikke deploye. Q4-optimum rapporteres
  da bare som informasjon.

## Live-krav

- Egen PR (`agent/`). Merge til main deployer.
- `MODEL_CARD.md` oppdateres i samme PR.
- Referansefordelingen i agenten bygges fra Q3+Q4-previews (bare fortid
  sett fra Q1 2027).
- `SIZE_TILT_WEIGHT=0` slår tilten av uten ny deploy av kode.
