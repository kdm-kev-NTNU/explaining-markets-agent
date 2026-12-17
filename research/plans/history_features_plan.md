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

## Resultat (kjørt 2026-12-17, etter frysing; `python -m em_research.stacker --stage history --record`)
| Kvartal | Dekning | 26L | 36A | ΔΔR² | 95 % KI | p | Holm |
|---|---|---|---|---|---|---|---|
| 2026Q1 | 74 % | 0,0050 | 0,0050 | +0,0000 | [0, 0] | 1,000 | 1,000 |
| 2026Q2 | 96 % | 0,0066 | 0,0143 | +0,0078 | [+0,0015, +0,0156] | 0,007 | 0,028 |
| 2026Q3 | 97 % | 0,0136 | 0,0231 | +0,0096 | [+0,0017, +0,0192] | 0,007 | 0,028 |
| 2026Q4 | 80 % | 0,0392 | 0,0491 | +0,0099 | [+0,0015, +0,0188] | 0,009 | 0,028 |

Q1 er identisk fordi treningsdataene (bare 2025Q4) ikke har tidligere kvartaler, så historikk-
kolonnene er konstante i trening. Positiv i 3 av 4, Q4-intervallet over 0, Holm 0,028 < 0,05:
**36A GODKJENT.** Ledger: PBO 0 (Q3 og Q4), FM-fortegn likt i 100 % av ukene i Q4.
Neste steg: live-PR (historikktabell per ticker i stacker-modellen, paritet, blandevekt på nytt).

## Tillegg 2026-12-17: live-eksport (frosset før blandesteget kjøres)
Samme frosne prosedyre som den opprinnelige stackeren (`stacker_live_plan.md`), nå med historikk:
1. `python -m em_research.stacker --stage blend --history yes`: velg w fra `BLEND_GRID` som gir
   høyest snitt-ΔR² over arrangørens LLM-baselines på **2026Q3** (minste w ved likhet).
2. Rapporter gevinsten på **2026Q4** ved den valgte w (validering, ikke nytt valg).
3. Hvis Q4-gevinsten ved valgt w er ≤ 0: bruk w = 0,1 som i dag (ingen økning av vekten).
4. `--stage export --history yes --w <valgt>`: modell trent på alle fem kvartaler, `history.json`
   per ticker fra alle fem kvartaler (gjelder for neste kvartals events), paritetsfixture fra Q4.
