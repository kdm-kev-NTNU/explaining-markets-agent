# Frosset skjelett — kø 20–30 (bok-batch, Pri 2–4)

Hvert punkt får sin egen `<navn>_plan.md` og sine trial-id-er i
`FROZEN_TRIALS` når arbeidet starter, før kjøring. Skjelettet under låser
armer, mål og port nå. Alle punkter skåres med kø 17-porten
(`trial_ledger_plan.md`). Armer som tilpasses går gjennom kø 16 (purged CV).

Felles forbehold:
- Arkivets previews er ikke point-in-time (kø 7). Gevinst fra preview-features i
  arkivet er en øvre grense.
- LLM-baserte features (20 hvis LLM, 22, 25) har ukjent cutoff. Skriv
  antagelsen før tolkning.
- SEC-rapporter og ekstern pris-/markedsdata er utenfor; bare leverte
  materials (vedtak 2026-12-15).

## Pri 2

**20 Sentiment-baseline (Jansen kap. 14).** Arm 20A: Loughran–McDonald
netto-tone (pos − neg) / ord på `earnings-call-facts`, ordliste lastet ned til
`data/lexicon/` (gitignored). Ingen tilpasning. Forventning: svak (FORSKNING
kø 4: tone er ikke signalvei). Rapporteres som negativ kontroll uansett utfall.

**21 Topic-features (Jansen kap. 15).** Arm 21A: seedede temaer (guidance,
marginer, etterspørsel) som ordandeler, uten tilpasning. Arm 21B: LDA
(k frosset før kjøring) tilpasset bare på treningsfold, temaandeler + lineær
kombinasjon tilpasset i fold. Krever scikit-learn i et eget research-miljø.

**22 Embeddings (Jansen kap. 16).** Arm 22A: cosinusavstand mellom facts og
preview i samme event (hva skjedde mot hva var ventet), tilgjengelig nå. Arm
22B: avstand til samme tickers forrige kvartal, krever minst to
arkivkvartaler. Embedding-modellen må være vintage-begrenset, ellers er
gevinsten retrieval (Brini, kø 12). SEC er parkert.

**23 Størrelse og momentum fra preview (Jansen kap. 4; Bali kap. 11).**
Deterministisk uttrekk av markedsverdi og kursutvikling (YTD, 3 og 12 mnd)
fra preview-markdown. Arm 23A: log-størrelse-rang. Arm 23B: momentum-rang.
Manglende verdier = midten + indikator. Winsoriseres (kø 18). Dekning bare
events med preview.

**24 Implied move-skalering (Natenberg kap. 7, 19).** Arm 24A:
(s − 0,5) · rang(implied abs move), der s er surprise-persentilen. Det er en
ikke-lineær interaksjon som benchmarken ikke har. Merk: implied abs move er
≈ implied vol · √(2/π), så vol og move er samme feature; bruk én. Fortsetter
kø 2 og 13.

## Pri 3

**25 Narrativ endring (Damodaran kap. 8–9).** LLM klassifiserer facts mot
preview-tesen: bryter / endrer / bekrefter, pluss retning. Arm 25A:
kategorisk feature i en frosset lineær mapping. Offline på events med
preview, billig modell, kostnad estimert før kjøring. Live: et strukturert
felt i eksisterende prompt, ikke et ekstra kall. «Fra historie til tall»
(Damodaran kap. 5–7) er kø 5-uttrekket og gir vekst-, margin- og
risikofelt til kø 26.

**26 LightGBM-stacker (Jansen kap. 12).** Mål: winsorisert rå car1
residualisert mot surprise-rang, regnet i treningsfold. Features: opsjonsstats,
20–25, kø 5-felt. Hyperparametere med nøstet purged CV. Arm 26A mot beste arm
fra 13/24. Live krever modellartefakt i Modal-imaget, `lightgbm` som
avhengighet, nytt manuelt kø-punkt og oppdatert `MODEL_CARD.md`.

**27 Feature importance (López de Prado kap. 8).** MDA (permutasjon på purged
OOF), SFI og klynget MDA for substitusjon, SHAP for 26. Frosset regel:
features med MDA ≤ 0 i flertallet av foldene fjernes før neste trial.

**28 Forklaring per prediksjon (Dixon kap. 5).** SHAP topp-3 + LLM-`reason`
logges per event ved siden av spredningsloggen (kø 15). Observability, ingen
påvirkning på prediksjonen.

## Pri 4

**29 Usikkerhet (Dixon kap. 3).** Arm 29A: konjugert bayesiansk lineær
regresjon på featuresettet; prediktiv sd σ_i gir krymping
p_i = 0,5 + (μ_i − 0,5) · κ_i. Arm 29B: GP. Krymping per event endrer
rangeringen; jevn krymping gjør det ikke. Dekningssjekk på purged folds.
Sammenlignes med dagens 0,30-regel i `combine_samples`.

**30 Edge decay (Pedersen kap. 6, 10).** Rullerende ukentlig FM-ΔR² og β₁
(kø 19) over kvartaler, leaderboard-CSV og egne innsendte prediksjoner når
utfallene kommer. Varsel når rullerende KI for ΔR² dekker 0 i k vinduer på
rad (k frosset før første kvartal med data). Krever logg event_id →
prediksjon.
