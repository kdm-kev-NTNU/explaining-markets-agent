# Kø 36 — selskapshistorikk i stackeren (frosset 2026-12-17, før kjøring)

## Spørsmål
Forbedrer historikk om selskapets tidligere earnings-reaksjoner stackerens rangering? 14 av 26
offentlige modellkort i topp 30 bruker selskapshistorikk (FORSKNING.md, «Modellkort topp 30»).

## Features (trial 36A = 26L + disse fire)
For hvert event, bare fra samme tickers events i **tidligere kvartaler** (aldri samme eller senere
kvartal, siden kvartalsrangene bruker hele kvartalets utfall):
- `hist_prev_reaction`: car1-percentil (innen sitt kvartal) i tickerens siste tidligere event;
- `hist_prev_surprise`: surprise-percentil i samme event;
- `hist_mean_reaction`: snitt av car1-percentilene i alle tidligere events;
- `hist_n`: antall tidligere events (0 når tickeren er ny; de tre andre er da NaN).

## Oppsett
- Walk-forward som 26L (`em_research.stacker`, live-features uten surprise-rang, samme LightGBM-
  parametre, LDA og residualmål): tren på alle kvartaler før testkvartalet, test på Q1–Q4 2026.
- 26L og 36A kjøres i samme steg med samme data og frø (`--stage history`).

## Metrikk og regel
Per testkvartal: parvis ΔΔR² (36A − 26L) med bootstrap-KI (2 000 trekk, seed 0) og énsidig p.
36A godkjennes hvis **alle** holder:
1. ΔΔR² > 0 i minst 3 av 4 testkvartaler;
2. 95 %-intervallet for Q4 ligger over 0;
3. Holm-justert p (over de fire kvartalene) < 0,05 i Q4.

Godkjent: egen live-PR (historikktabell per ticker i stacker-modellen, paritetstest, blandevekt
valgt på nytt på Q3 og validert på Q4). Ikke godkjent: kø 36 parkeres.

## Forbehold
- Q4-arkivet er ikke forseglet; utfall kan justeres.
- Ingen LLM og ingen cutoff-risiko: alle features er tall fra arkivet før eventets kvartal.
