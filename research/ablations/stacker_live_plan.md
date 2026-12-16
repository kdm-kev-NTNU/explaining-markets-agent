# Frosset plan — kø 22 (embeddings) og kø 32 (stacker live)

Skrevet 2026-12-16, før noen embedding er hentet og før noen av trialene
under er kjørt. (Jansen kap. 12 og 16; López de Prado kap. 7 og 11.)

## Embeddings (kø 22)

- **Modell:** `text-embedding-3-small` (1536 dimensjoner) via prosjektets
  OpenAI-nøkkel.
- **Tekster:** call-facts (setningene slått sammen) og preview, kuttet til
  30 000 tegn.
- **Cache:** lokalt i `data/embeddings/` (gitignorert).
- **Vintage-forbehold (Brini, kø 12):** Modellen er trent før eller rundt
  arkivperioden. Embeddings av tekst er ikke utfallsdata, men gevinst målt i
  arkivet kan være en øvre grense.

### Trials

- **22A:** prediksjon = rang(cos(facts, preview)) i samme event. Uten preview
  er prediksjonen 0,5. Fortegnet er ikke forhåndsbestemt; ΔR² bryr seg ikke
  om det.
- **22B:** prediksjon = rang(cos(facts nå, facts forrige kvartal)) for samme
  ticker. Uten forrige kvartal er prediksjonen 0,5. Den kan testes på
  2026Q1–Q4.
- **26B:** 26A-oppsettet (walk-forward, samme mål og LightGBM-parametere) med
  tre tillegg:
  - cos(facts, preview)
  - cos(facts, forrige kvartal)
  - 16 PCA-komponenter av facts-embedding, tilpasset bare på treningskvartalene

## Beslutningsregel for embeddings live (frosset)

Embeddings brukes i live-stackeren bare når begge punktene holder på Q4:

1. 26B mot 26A har paret bootstrap-p < 0,05 (én-sidig).
2. Snittgevinsten utover LLM-baselinene er større for 26B enn for 26A.

Ellers bygges live-stackeren uten embeddings. Det betyr ingen ekstra
API-avhengighet i 5-minuttersvinduet.

## Live-modell (kø 32)

- **26L:** samme oppsett som 26A eller 26B, valgt etter regelen over, men
  **uten surprise-rang**. Surprise-tallet finnes ikke i live-bundlen.
  Evalueres walk-forward på Q1–Q4 som eget trial.
- **Score til persentil:** Stackerens score gjøres om til en persentil mot
  kvantilene av stackerens egne treningsprediksjoner (101 kvantiler). Det
  bruker bare fortidsdata.
- **Blanding:** p' = (1 − w) · p_LLM + w · s_stacker, med
  w ∈ {0; 0,1; 0,2; 0,3; 0,4; 0,5}.
- **Valg av w:**
  - stackeren trenes på ≤ 2026Q2 og predikerer 2026Q3;
  - w velges ved snitt-ΔR² over arrangørens LLM-baselines som p_LLM på Q3;
  - deretter valideres w på Q4 med en stacker trent på ≤ 2026Q3.
- **Hvis valget gir w = 0:** stackeren deployes ikke.
- **Endelig live-modell:** trent på alle fem kvartaler, med fast w.
- **Fallback:** Mangler LLM-snittet, brukes dagens fallback uendret, uten
  stacker.

## Port

Alle trials følger porten i `trial_ledger_plan.md` per arkiv. Live krever i
tillegg en positiv w valgt på Q3 og positiv gevinst på Q4. Modellkortet
oppdateres (`Hybrid`, `boosted trees`, `historically trained ML`,
`weighted / learned ensemble`). Live-PR-en merges av brukeren, fordi merge
deployer.
