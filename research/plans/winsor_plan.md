# Frosset plan — kø 18, winsorisering

Verktøyplan. (Bali, Engle og Murray, kap. 1.)

## Hva som winsoriseres

- Kontinuerlige features: implied vol, implied abs move, skew, og senere
  størrelse og momentum fra preview (kø 23).
- Rå car1 når den er treningsmål for en modell som tilpasses (kø 26, 29).

## Hva som ikke winsoriseres

Skåringsmålet. Konkurransen rangerer rå car1. Winsorisering før rangering
gir bare bånd (ties) i halene, så rangmålet blir dårligere, ikke bedre.

## Regler

- Grenser p1 / p99, frosset.
- Grenser tilpasses på treningsrader og brukes på testrader
  (`fit_bounds` → `apply_bounds`). Innen kvartal når flere kvartaler slås
  sammen (`winsorize_by_group`).
- Trunkering (`truncate`) er bare en sammenligningsvariant.
- Manglende verdier forblir None.

## Arkivobservasjon (Q3 2026)

car1: min −0,60, p1 −0,34, p99 0,36, maks 0,74. vol/abs_move ligger i
[1,247; 1,260] rundt √(π/2): implied abs move er i praksis
implied vol · √(2/π), så forholdet bærer ingen egen informasjon.
