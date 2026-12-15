# Frosset plan — kø 16, purged k-fold med embargo

Verktøyplan. Den registrerer splittreglene før noen arm som tilpasses blir
kjørt. Den inneholder ingen resultater. (López de Prado, AFML kap. 7.)

## Når den gjelder

Alle 3b-armer som estimerer noe på arkivet: terskler, vekter, LDA-temaer,
LightGBM, bayesiansk regresjon. Armer uten estimerte parametere (13A, 13B)
trenger ikke CV; de skåres på hele utvalget med kø 12- og kø 17-reglene.

## Splitt

- `n_splits = 5`, sammenhengende i tid etter `event_datetime`, ikke tilfeldig.
- Gruppe = `event_id`. Alle rader i ett event havner i samme fold.
- Etiketthorisont `h = 4` kalenderdager (car1 over en helg).
- Purge: treningsrad fjernes når `[t_i, t_i + h]` overlapper
  `[t_start, t_end + h]` for testfolden.
- Embargo: treningsrader med `t_i ∈ (t_end + h, t_end + h + 2 dager]` fjernes.
  Embargoen ligger etter testens etikettspenn. Tidligere ligger den inne i
  purge-vinduet og ville ikke gjort noe.

## Mål

- Treningsmål regnes bare fra treningsfolden (`fold_target`): rang innen
  folden eller winsorisert rå car1 (kø 18). Kvartalsrangen bruker test-car1 og
  lekker derfor.
- Skåring bruker konkurransens kvartalsrang av car1 og surprise.
- Rapport: samlet OOF-ΔR², justert OOF-ΔR² og ΔR² per fold. A/B mellom armer
  er paret på samme OOF-vektorer (`paired_delta_delta`), og trial telles i
  kø 17.

## Arkivobservasjon (Q3 2026, n = 2275)

Fold 1–3 dekker 29. jul–11. aug: rapportsesongen er tett, så purge tar
477–930 rader per fold. Det er forventet. Flere kvartaler (Q4-arkivet) gir
mer trening per fold.

## Det som ikke gjøres her

Ingen modell tilpasses. Ingen endring i live-agenten.
