# Frosset plan — kø 17, trial-logg og multiplisitet

Verktøyplan. Den fryser loggformat, justeringer og porten før nye trials.
(López de Prado, AFML kap. 11; Bailey og López de Prado om deflatert Sharpe.)

## Logg

- `research/ablations/results/trials.jsonl`, append-only, sporet i git.
- Én linje per kjøring: trial, familie, arm, n, seed, ΔR² A/B, ΔΔR², KI, p,
  z, p-metode, cutoff, plan, arkivfil og sha256, commit (`-dirty` når treet
  har ucommittede endringer), tidspunkt, diagnostikk (PBO, ukentlig FM).
- Trial-id må finnes i `FROZEN_TRIALS`. Ny seed er ikke nytt trial; rapporten
  bruker siste kjøring per trial.

## p-verdi

ΔR² i utvalget er aldri negativ når en kolonne legges til. Når arm B er
surprise-benchmarken (ΔR²(B) = 0), er hver bootstrap-differanse ≥ 0, og
KI-grensen over 0 er garantert. Da brukes partiell F-test av armens kolonne
(t² = F, tosidig, normaltilnærming; metoden ignorerer fortegn som
konkurransen). Mellom to ikke-trivielle armer brukes én-sidig paret bootstrap:
(#{ΔΔR² ≤ 0} + 1) / (n_boot + 1). Støygulv 1/(n − 3) rapporteres.

## Justering

- Holm over trials som er kjørt.
- Bonferroni over `len(FROZEN_TRIALS)` som konservativ referanse.
- Deflatert sannsynlighet Φ(z − √V · E[max z | N]), V = max(1, varians av
  trialenes z). Rapporteres for N = kjørte og N = frosne.
- PBO ved CSCV: S = 8 kronologiske blokker, alle 70 halveringer, mål =
  justert ΔR² per blokk (en støyarm kan da tape mot surprise-only).

## Port før live (alle kø-punkter fra Pri 2 til Pri 4, og kø 13)

1. Frosset plan og trial i `FROZEN_TRIALS` før kjøring.
2. Holm-justert p < 0,05.
3. Deflatert sannsynlighet ≥ 0,95 (N = kjørte trials).
4. PBO ≤ 0,2 når familien har minst 3 armer.
5. Ukentlig Fama-MacBeth (kø 19): β₁ har samme fortegn som snittet i ≥ 60 %
   av ukene.
6. Cutoff-antagelse skrevet for LLM-baserte armer.
7. Live-endring = nytt manuelt kø-punkt, og `MODEL_CARD.md` oppdateres før
   deploy (Official Rules §3).

Porten sier om et signal er robust. Den sier ikke at retningen i
hypotesen stemmer: les fortegnet på β₁ før en prompt-instruks skrives.
