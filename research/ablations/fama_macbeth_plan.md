# Frosset plan — kø 19, Fama-MacBeth per periode

Verktøyplan. (Bali, Engle og Murray, kap. 6.)

## Modell per periode

y = a + b₂ · surprise_pct + b₁ · prediksjon, der y og surprise_pct er
konkurransens kvartalsrang. Per periode lagres b₁, b₂, R² full og
surprise-only, ΔR² og justert ΔR².

## Perioder

- Standard: ISO-uke. Alternativ: måned, kvartal.
- Perioder med færre enn 30 rader slås sammen med forrige periode (første
  periode med neste).

## Sammendrag

Snitt av b₁ og ΔR² over perioder (likt vektet; n-vektet som alternativ),
Fama-MacBeth-SE, Newey-West-SE med 2 lags, andel perioder med b₁ > 0 og
andel med samme fortegn som snittet.

## Bruk

- Port-kriterium 5 i `trial_ledger_plan.md`.
- Input til kø 30 (edge decay): samme tabell over kvartaler.
- Fortegnet på b₁ er hypotesesjekken. Konkurransen ignorerer fortegnet på
  hele prediksjonen, men ikke på en komponent som legges oppå en annen.
