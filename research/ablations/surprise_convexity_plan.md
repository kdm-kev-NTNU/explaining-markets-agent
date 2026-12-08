# Frosset plan — kø 13, surprise-konveksitet

To trials, registrert før noen arkivkjøring. Ingen resultater i denne fila.
System-prompten er ikke endret.

## Trial 13A

Prediksjonen er en monoton transform av surprise-persentilen, betinget på
verdsettelsesusikkerhet u fra opsjonsstats. Identitets-trialene `10A`–`10C`
er et annet forsøk; begge forsøkene telles i `FROZEN_TRIALS`.

### u (13A)

Bare `implied_earnings_volatility` og `implied_absolute_earnings_move`.

u = clip(vol / abs_move − 1, 0, 1).

Mangler ett av tallene, eller er et av dem ikke positivt, er u = 0 og
transformen er identiteten. Preview-felt er ikke med. Kø 5 har ikke et
deterministisk uttrekk ennå.

Under normalfordeling er E[|X|]/σ = sqrt(2/π), så vol/abs_move ≈ sqrt(π/2) ≈ 1,25
og u ≈ 0,25 for alle events. Variasjonen i 13A-u kommer da fra opsjonshalene,
ikke fra nivået på usikkerheten. Det er derfor 13B er registrert som eget trial.

## Trial 13B

Samme monotone form og samme k = 2 som 13A. Eneste forskjell er u.

### u (13B)

u er den tverrsnittsrangerte `implied_earnings_volatility` blant events i
analysen som har positiv vol (persentil i [0, 1], min → 0, max → 1). Mangler
vol, eller er den ikke positiv, er u = 0. `implied_absolute_earnings_move`
brukes ikke. Preview-felt er ikke med.

13B er registrert før kjøring. Den erstatter ikke 13A.

## Formen (begge)

s er surprise-persentilen. t = 2s − 1. Med frosset k = 2:

blandet = (1 − u) · t + u · tanh(k t) / tanh(k)

Resultatet er 0,5 + 0,5 · blandet. Endepunktene 0 og 1 og medianen 0,5 ligger
fast. Høy u er brattere ved medianen og slakere mot halene. Lav u er lineær.
k er ikke estimert på arkivet.

## Sammenligning

Mot lineær surprise på samme events, paret ΔΔR² fra kø 12. Hvert trial
rapporteres for seg. Tallet rapporteres uansett fortegn. Cutoff-antagelsen
for Astra er **ukjent**; trialene kaller ingen modell, så kuttet påvirker
ikke prediksjonen, bare hvordan et positivt resultat senere leses inn i 3c.

## Det som ikke gjøres her

Prompt-instruks i 3c bare hvis minst én paret kjøring er positiv.
