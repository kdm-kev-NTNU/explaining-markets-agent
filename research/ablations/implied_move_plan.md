# Frosset plan — kø 24, implied move-skalering

Ett trial, registrert i `FROZEN_TRIALS` før noen arkivkjøring. Ingen
resultater i denne fila. System-prompten er ikke endret.
(Natenberg, kap. 7 og 19.)

## Hypotese

Opsjonsmarkedet priser hvor stort kursutslaget rundt rapporten blir. For en
gitt overraskelse havner et selskap med stort priset utslag lenger ut i
kvartalets car1-fordeling enn et selskap med lite. Den lineære benchmarken har
bare surprise; interaksjonen surprise × priset utslag er ny.

Forventet fortegn: β₁ > 0 i y = a + b₂ · s + b₁ · prediksjon.

## Trial 24A

s er surprise-persentilen i kvartalet. m er den tverrsnittsrangerte
`implied_absolute_earnings_move` blant events med positiv verdi (persentil i
[0, 1]). Mangler move, eller er den ikke positiv, er m = 0,5 (midten).

prediksjon = 0,5 + (s − 0,5) · m

`implied_earnings_volatility` brukes ikke: på Q3 er move = vol · √(2/π)
(kø 18), så de to er samme feature. Ingen parameter estimeres.

## Sammenligning

- Mot lineær surprise på samme events. Siden ΔR²(B) = 0, gir partiell
  F-test p (kø 17).
- Logges i `results/trials.jsonl` med diagnostikk.
- PBO regnes over alle offline-armer som er kjørt: surprise-only, 13A, 13B og
  24A.
- Ukentlig Fama-MacBeth (kø 19).
- Porten i `trial_ledger_plan.md` gjelder. Holm-justeringen tar med alle
  kjørte trials.
- Rapporteres uansett utfall og fortegn.

## Cutoff

Trialet kaller ingen modell, så kuttet påvirker ikke prediksjonen.

## Det som ikke gjøres her

Ingen prompt-endring. Et positivt resultat med riktig fortegn blir et nytt
manuelt 3c-punkt for Q1, og først etter ut-av-utvalg-sjekk på Q4-arkivet.
