# Frosset plan — kø 23, størrelse og momentum fra preview

To trials, registrert i `FROZEN_TRIALS` før noen arkivkjøring. Uttrekket er
justert mot preview-teksten (bare features, ingen utfall lest). Ingen
resultater i denne fila. System-prompten er ikke endret.
(Jansen kap. 4; Bali, Engle og Murray kap. 11.)

## Datakilde

Bare `earnings-preview` i bundlen (vedtak 2026-12-15: ingen ekstern kilde).
Uttrekket er deterministisk (regex):

- **Markedsverdi:** første forekomst av «market cap / mkt cap … $X{T,B,M}»
  eller «$X{T,B,M} market cap». Mellom frase og tall er bare tegnsetting og
  enkle bindeord tillatt.
- **52-ukersintervall:** første «52-wk / 52-week … $lav – $høy» med
  lav < høy.
- **Siste kurs:** første kurslignende dollarbeløp i de 25 første linjene.
  «Price target» er utelukket.
- **52-ukersposisjon:** (kurs − lav) / (høy − lav), klippet til [0, 1]. Den
  settes til None når kursen ligger mer enn 15 % utenfor intervallet.

Dekning på Q3 (2275 skårede rader, 1299 med preview): markedsverdi 1151,
52-ukersposisjon 926.

## Trial 23A — størrelse

prediksjon = 1 − rang(markedsverdi). Rangen tas blant rader med verdi.
Mangler verdien, er prediksjonen 0,5.

Hypotese: små selskaper får høyere car1-rang etter rapport (størrelseseffekt).
Forventet fortegn β₁ > 0.

## Trial 23B — momentum

prediksjon = rang(52-ukersposisjon). Mangler posisjonen, er prediksjonen 0,5.

Hypotese: kurs nær 52-ukershøyden gir høyere car1-rang (George og Hwang).
Forventet fortegn β₁ > 0.

## Sammenligning

- Hvert trial måles mot lineær surprise på samme events. p kommer fra
  F-test (kø 17).
- Resultatene logges i `results/trials.jsonl`.
- PBO regnes over alle offline-armer som er kjørt: surprise-only, 13A, 13B,
  24A, 23A og 23B.
- Ukentlig Fama-MacBeth (kø 19).
- Porten i `trial_ledger_plan.md` gjelder.
- Resultatet rapporteres uansett utfall og fortegn.

## Forbehold

- Arkiverte previews er ikke strengt point-in-time (kø 7). Gevinst er derfor
  en øvre grense.
- Rangene er robuste mot ekstremverdier. Winsorisering (kø 18) trengs først
  når råverdiene går inn i en modell som tilpasses (kø 26).
- Trialene kaller ingen modell, så cutoff påvirker ikke prediksjonen.

## Det som ikke gjøres her

Ingen endring i `agent/predict.py`. Et positivt resultat med riktig fortegn
blir et nytt manuelt 3c-punkt. Uttrekket er deterministisk og billig, og kan
gå i samme steg som grid-uttrekket i kø 3. Først må resultatet sjekkes
ut-av-utvalg på Q4-arkivet.
