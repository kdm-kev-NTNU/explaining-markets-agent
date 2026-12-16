# Frosset plan — kø 21B, 26, 27, 28, 29 (modeller som tilpasses)

Fire trials, registrert i `FROZEN_TRIALS` før noen arkivkjøring. Koden ligger
i `ml_models.py`. Kjøres i `research/.venv` (`research/requirements-ml.txt`).
(Jansen kap. 12 og 15; López de Prado kap. 7 og 8; Dixon m.fl. kap. 3 og 5.)

## Validering

Walk-forward per kvartal: hver modell trenes på alle kvartaler før
testkvartalet og testes på det. Testkvartalene er 2026Q1, Q2, Q3 og Q4
(Q4 er ikke forseglet). Kvartalene overlapper ikke, så purging er triviell
(kø 16). Hyperparametrene er frosset her, så det trengs ingen nøstet tuning.
Treningsrader og testrader deler aldri tilpasning: LDA, imputering,
winsorisering og standardisering tilpasses bare på trening.

## Mål

For hvert treningskvartal er målet y (car1-rang i kvartalet) minus OLS-fit
på surprise-rang. Residualen er det ΔR² belønner. Den er avgrenset, så den
trenger ingen winsorisering. Winsorisering (kø 18) gjelder featurene i de
lineære modellene.

## Features

| Gruppe | Features | Kvartaler |
|---|---|---|
| surprise | surprise-rang (for ikke-lineær form) | alle |
| tone | netto tone, guidance-tone (kø 20/21A) | alle |
| temaandeler | guidance-, margin- og etterspørselsandel, antall facts | alle |
| opsjoner | implied vol, 25-delta skew (implied move droppet: = vol·√(2/π)) | Q3, Q4 |
| størrelse/momentum | log10 markedsverdi, 52-ukersposisjon (kø 23) | Q3, Q4 |
| LDA | 8 tema-andeler tilpasset på treningsfacts (21B, 26A) | alle |

Manglende verdier er NaN for LightGBM. De lineære modellene får median og en
indikator for manglende verdi.

## Trials

- **21B:** LDA (k = 8, CountVectorizer min_df 5, max_df 0,5, engelske
  stoppord, 5000 ord, batch, 20 iterasjoner, seed 0), deretter ridge
  (alpha 10) på temaandelene.
- **26A:** LightGBM på alle features. Parametere: 300 trær, læringsrate 0,03,
  15 blader, min_child_samples 50, subsample 0,8, colsample 0,8,
  reg_lambda 1, seed 0.
- **29A:** Bayesiansk ridge (scikit-learn). Prediksjon = rang(snitt /
  prediktiv sd), altså krymping per event.
- **29B:** Gaussisk prosess (konstant · RBF + hvit støy, normalisert y) på
  ≤ 1500 tilfeldige treningsrader (seed 0). Prediksjon = rang(snitt / sd).

## Diagnostikk (ikke trials)

- **Kø 27:** MDA (permutasjon, 5 gjentakelser), klynget MDA per gruppe og
  SHAP-snitt av absoluttverdi for 26A på Q4. Rapporten lagres i
  `results/feature_importance_2026Q4.md`. Regel for neste trial: features
  med MDA ≤ 0 fjernes.
- **Kø 28:** SHAP topp-3 per event for 26A på Q4, lagret i
  `results/explanations/` (gitignorert).

## Sammenligning og port

- **Per testkvartal:** F-test mot surprise, Holm innen arkivet, PBO over
  alle cachede armer på arkivet og ukentlig FM.
- **Bekreftet:** en arm regnes som bekreftet når Q4 består porten i
  `trial_ledger_plan.md`, og ΔR² er positiv med Holm-p < 0,05 i minst to av
  testkvartalene Q1–Q3.
- **Live:** krever en egen manuell kø-post og at modellkortet oppdateres.
  Live-veien har dessuten et praktisk problem: surprise-rang og
  LDA-uttrekket må lages i 5-minuttersvinduet.
