# FORSKNING — Explaining Markets: kuratert research for systemforbedring

> Vedlikeholdes ukentlig av explaining-markets-research-cron (fredag 09:15).
> Hvert paper er filtrert mot scoring-mekanikken i ../NOTES.md: ΔR² over
> surprise-benchmarken; kalibrering scorees ikke, kun rangeringsinformasjon.
>
> **To filer:** prosa her i `FORSKNING.md`; maskinlesbar kø-status i
> [`queue.yaml`](queue.yaml). Cron-kontrakt: [`CRON_CONTRACT.md`](CRON_CONTRACT.md).

## Ukentlige funn

### Uke 2026-W53 (1. jan 2027)

Collect FEILET: alle tre kildene, for andre uke på rad. Sesjonens nettverk avviser
`export.arxiv.org`, `arxiv.org` og `api.openalex.org` (proxy 403), så alle seks
arXiv-søk, de fire OpenAlex-søkene og siteringssporet ga null (11 av 11 feilet).
`state.json` ligger ikke i klonen. Den ble seedet fra 109 arXiv-ID-er og 34 DOI-er
som allerede står i fila, men fikk ingen treff å filtrere. WebFetch mot arXiv-API-et
og OpenAlex ble ikke godkjent (ingen til stede i den planlagte kjøringen), og direkte
henting fra arxiv.org ble gjentatte ganger avvist av fetch-tjenestens grense. Kompensert
med web-søk og WebFetch: q-fin-lista for siste uke (lagret kopi fra 27. des, bare 50 av
118 poster, så 21.–22. des er delvis udekket), q-fin/new fra 23. des, ti målrettede søk
mot arXiv, SSRN og tidsskrifter med samme temaer som `collect.py`, og to daglige
research-digester (26. og 31. des) som lister nye arXiv- og SSRN-arbeider. Abstrakt er
lest fra arXiv-siden eller et speil der det gikk. Dekningen er tynnere enn et normalt
collect-løp, særlig for cs.CL og tidsskriftene. Vinduet er 11. des–1. jan. 16 kandidater
vurdert: 0 beholdt, 16 forkastet.

Ingen av de 16 er en ny signalkilde for car1-persentilen utover surprise, og ingen gir
et tall som endrer hvordan arkiv-ΔR² skal leses. **Ingen nye «Bruk (kø N)» for papers.**
**Én kø-endring fra plattformen:** Q1 2027-reglene ble publisert 29. des, med
registreringsfrist 10. jan. Det blir nytt kø-punkt 39 (se «Plattform-endringer»
2027-01-01), og 39 står først i anbefalt rekkefølge fordi fristen er hard. Neste ledige
id er 40. Kø 32 og 36 venter fortsatt på første live-event. Q1-scoringen starter 11. jan.

To treff ligger nærmest filteret. Zhang, SSRN 7811199 (10.2139/ssrn.7811199), finner
at resonneringsmodeller (fra o1-preview, 12. sep 2024) flytter informasjon i komplekse
10-Q/10-K fra drift inn i avkastningen på annonseringsdagen, konsentrert i små og
mellomstore selskaper. Store selskaper (over $2 mrd, flere enn 10 analytikere) har
verken drift før bruddet eller endring etter. Tallene er lest fra en tredjeparts
gjennomgang, ikke fra PDF-en: drift-helningen for komplekse filings faller fra −0,0883
(t = −4,55) til −0,0195. Arkivet vårt (2025Q4–2026Q4) ligger helt etter bruddet, så
arkiv og live er i samme regime, og filing-kompleksitet er ikke i materials. Paperet
endrer derfor ikke lesingen av ΔR². Xia, arXiv 2612.48760, viser at sentiment-rangeringer
snur når en earnings beat skrives med prognosen som subjekt («prognosen bommet») i
stedet for resultatet. ChronoBERT snur 152 av 160 korte sammenligninger, ChronoGPT
alle 160. Gemma 2 9B rangerer de fleste riktig når sammenligningsordet holdes fast.
På et numerisk EPS-panel er skårene riktige begge veier. Cellen er syntetiske setninger
og små modeller, uten avkastningsmål. Surprise kommer hos oss fra tall, ikke fra en
tekstskår. Ingen av de to flytter kø 20, 21 eller 37.

(Forkastet: 2612.48760 «Do Language Models Read Earnings News Correctly? Ranking Reversals in Financial Sentiment Scores» — Xia, 31. des. Tallene står i avsnittet over. Syntetiske setninger, ChronoBERT, ChronoGPT og Gemma 2 9B, ikke en frontier-modell og ikke car1. 2612.48738 «When Labels Are Scarce: Synthetic Supervision for Financial Text Analysis» — LLM-genererte etiketter for seks oppgaver. Et mål for ledelsestone over 27 295 earnings calls følger den menneskelige referansen i regresjoner på meravkastning. Nyhetssentiment-spreaden er signifikant med like vekter, men ikke med verdivekter (t = 1,30). Tone på calls er allerede bekreftet og live i stackeren (kø 20), og paperet rapporterer ikke ΔR² utover surprise. 2612.23417 «LEXICON» — tolkbar faktormodell med frosne begrepsankere, KDD 2027, postet 14. des. Snitt-RankIC 0,0773 på CSI 300 og 0,0128 på S&P 500, høyest blant 11 baselines. Generell tverrsnittsavkastning, ikke car1 utover surprise. 2612.37019 «Point-in-Time Financial Signals from Satellite, Drone and Wearable Imagery: The EARTH Framework» — reanalyse av en publisert benchmark der vanlige språkmodell-agenter taper 18,9 prosentpoeng mer alfa ut av utvalget enn point-in-time-modeller. Agent-alfa, ikke car1. Cutoff-kravet står allerede i kø 12 og 37. 10.2139/ssrn.7811199 «When Does Generative AI Move Stock Prices?» — Zhang, datert nov 2026 og fanget opp 26. des. Tallene står i avsnittet over. Samme regime i arkiv og live, store selskaper uendret, og kilden er ikke i materials. 2612.41077 «FactorLLM1.0 Technical Report» — Qwen-modell finjustert for faktorutvinning, testet bare på CSI 300. Ikke car1. 2612.35567 «Pairs Trading: A Change Point Perspective» — overvåking av par-handler, ingen earnings. 2612.48039 «Vibe Trading» — strategigenerering med deterministisk utførelse, ni ende-til-ende-forsøk, ingen avkastningsmål. 2612.47398 «What the Trading Desk Knows» — 65 spørsmål om opsjonsprising. Ikke aksje-car1. 2612.45402 — oversikt over generering av finansielle tidsserier, 131 studier. 2612.48492 «Time-Varying Asset Pricing Models with Omitted Factors» — tidsvarierende risikopremier. Ikke annonseringspersentil. 2612.39817 «Kernel conditional factor models» — bare simuleringer. 2612.35709 «HERMES» — forhåndstrent på minuttdata, varsler volatilitet og volum, ikke avkastning. 10.2139/ssrn.7855381 «Trust and Trend» — transformer for risikoallokering, Sharpe 32 % over markedet 2006–2025, ikke signifikant mot en fast regel. 10.2139/ssrn.7857221 «Simulating the Fed» — agent-simulering av 211 FOMC-møter, avkastning før FOMC, ikke earnings. 10.2139/ssrn.7808961 «38 Classic Quantitative Performance Metrics on Trial» — de fleste mål i utvalget predikerer ikke overlevelse ut av utvalget. Ikke ΔR². Vurdert på tittel fra q-fin-lista, utenfor filteret: 2612.40417 (AI-benchmarkskårer og et ledende leaderboard), 2612.37404 (markedsverdi av ujevne AI-evner), 2612.38654 (replikasjoner med blindede AI-agenter), 2612.37911 «SHARP» (obligasjonsprising) og 2612.39317 «DeepCreditBench» (kredittrisiko). Treff fra før vinduet ble ikke vurdert: 2612.04972, 2612.03106, 2612.14819, 2611.36771 og 2610.22043, som også ligger på SSRN som 7616018.)

### Uke 2026-W52 (25. des 2026)

Collect FEILET: alle tre kildene. Sesjonens nettverk avviser `export.arxiv.org`
og `api.openalex.org` (proxy 403), så alle seks arXiv-søk, OpenAlex-søkene og
siteringssporet ga null, og kjøringen ble stoppet etter to minutter.
`state.json` ligger ikke i klonen. Den ble seedet fra 86 arXiv-ID-er og 33 DOI-er
som allerede står i fila, men ble ikke brukt. Kompensert med web-søk og WebFetch:
arXiv-lista for q-fin siste uke (50 poster, lagret kopi fra 20. des), fem målrettede
søk mot arXiv og SSRN med de samme temaene som `collect.py`, og abstrakt eller
fulltekst for hver kandidat. Dekningen er tynnere enn et normalt collect-løp, særlig
for cs.CL og tidsskriftene. 15 kandidater vurdert: 1 beholdt, 14 forkastet. Treff fra
før vinduet (2606.29734, 2605.23905, 2607.21625, 2511.15364 og 2611.18872) ble ikke
vurdert.

Det beholdte paperet er en målekorreksjon, ikke en ny signalkilde. Det måler
lekkasje for Claude Opus 5.5, som er live-modellen vår siden kø 38. **Én
kø-endring:** kø 37 får en history-note og en arXiv-kilde. Status og rang står.
Ingen ny kø-id; neste ledige er fortsatt 39. Anbefalt rekkefølge står. Kø 38s
test 38A står: Q4-eventene (okt–des) ligger etter Claudes cutoff i juni 2026.
Web-sjekk: blogg, hjemmeside, docs, contest rules og Substack-RSS. GitHub-org kunne
ikke sjekkes ferskt (se «Plattform-endringer» 2026-12-25).

**Undated but Datable: Masked Bond-Market News and the Limits of LLM Backtests**
Oda & Izumi, 2026-12-17 · https://arxiv.org/abs/2612.28838 · q-fin.CP, cs.CL
300 udaterte markedskommentarer om japanske statsrenter, med eksplisitte datoer
fjernet. Claude Opus 5.5 predikerer 20-dagers retning på tiårsrenten med balansert
treffrate 77,2 %. Forfatterne ber så modellen anslå hvilket år hver kommentar er
skrevet, og deler treffraten etter om anslaget var riktig. Riktig år gir 81,2 %, feil
år gir 50,4 %, altså tilfeldig. GPT-5.5 viser samme mønster, og det samme gjelder 221
amerikanske rentekommentarer under sterkere maskering. Når modellen ikke klarer å
plassere teksten i tid, er hele forspranget borte. Maskering fjerner datoen, men ikke
evnen til å datere. Forfatterne anbefaler å rapportere treffraten delt etter
daterbarhet ved siden av totaltallet.

**Bruk (kø 37 — treningsdata etter cutoff; kø 12 og 38 står):** Engelberg (W49)
sa at grensen på 12–36 % gjelder daglige aksjenyheter, ikke frontier-modeller eller
aggregert markedstiming. Dette paperet er det første tallet vi har for live-modellen
selv. Cellen er en annen enn vår (20-dagers rente-retning på maskert tekst, ikke
kvartalsvis car1). Mekanismen gjelder likevel sterkere hos oss: arkivet oppgir ticker,
kvartal og event-dato, så hvert event før Claudes cutoff ligger i 81,2 %-cellen og
ikke i 50,4 %-cellen. Arkiv-ΔR² for Claude på eventer før juni 2026 måler derfor
gjenkalling like mye som forståelse. Det treffer ikke 38A, som brukte bare Q4. Det
treffer kø 37: en regresjon som mapper scorecard-felt til percentil, lærer vekter fra
det den trenes på. Trenes den på Claude-replay av eventer før cutoff, kan vektene
belønne gjenkalte reaksjoner som live-eventene ikke har. Planen for kø 37 må skrive
cutoff-grensen før replay og bruke bare eventer etter den til trening og test. Kø 12s
krav om å skrive cutoff-antagelsen dekker allerede målingen, så kø 12 får ingen ny
note. Ingen arkivkjøring.

(Forkastet: 2612.27852 «Beyond Numerical Accuracy» — samme forfattere, RCRT-test for om en modell husker daglige verdier og ikke bare nivåer. Claude Opus 4.5 har median absolutt feil 1,0 bp på både amerikanske og japanske tiårsrenter, men stigningen på residualene utover ukentlig rekonstruksjon er 0,65 [0,46, 0,80] for USA og −0,03 [−0,11, 0,05] for Japan. Det sier at gjenkalling er finere der teksten er tett, som for store amerikanske aksjer. Utfallet er renter, og paperet gir ikke et car1-tall utover det beholdte. 2612.23047 «Decoupling Calibration, Cross-Sectional Ranking, and Execution in Financial News Models» — 150 623 artikler og 103 279 ticker-dager 2019–2023. ECE 0,0113 (GPT) med AUC nær 0,5, men daglig Rank IC 0,0204 og 0,0241. Overnight-IC er 0,0329 mot 0,0032 intradag. Bekrefter at kalibrering og rangering er forskjellige mål, som scoren allerede forutsetter. Daglige nyheter, ikke car1 utover surprise. Sidens v1-dato er 13. okt. 2612.14020 «Semantic Dispersion in Earnings Conference Calls and Stock Market Reactions» — 3053 call-transkript fra 95 NASDAQ-100-firmaer 2014–2024. Dispersjon på CAR(−1, 1) er 1,140 med standardfeil 25,231, ikke signifikant, og R² er 0,019. Bare CAR(2, 30) er signifikant (−52,925). Surprise er sesong-random-walk, ikke analytikerbasert, og inkrementell R² rapporteres ikke. 2612.17389 «Evaluation Choices Account for the Reported Edge of an LLM Trading Pipeline» — reimplementering av Trading-R1. Momentum-IC faller fra 0,266 til 0,064 med rå sju-dagers etikett, og ingen signal er signifikant tosidig etter alle korreksjoner. 45,1 % av earnings announcements kommer etter stenging, så et naivt drift-signal leser dem en dag for tidlig. Plattformen setter event-dato og car1-vindu, så tallet flytter ikke vår ΔR². 2612.22990 «When Fabricated Risk Histories Alter LLM Trading Decisions» — 1620 kjøringer der forfalsket handelshistorikk gjør agenten mer passiv (q ≤ 0,0127). Agentens minne, ikke ΔR². 2612.23048 «PEG-Bench» — kryptoordrebok over 90 dager, rangering mot proxy-avkastning etter kost. Ikke aksjer. 2612.01126 «Benchmarking LLM Trading Agents on Multimodal Financial Data» — sju aksjer, kjøp/hold/salg ved månedsslutt. Transkriptet endret 106 av 413 handlinger for Claude, og 42 av endringene forbedret fem-dagers avkastning. 20-dagers momentum (6,73 % CAGR) slår Claude (4,58 %). Ikke car1. Postet 1. des, før vinduet. 10.2139/ssrn.7728862 «Do Large Language Models Extract Market-Relevant Information from Earnings Disclosures?» — 14 448 kvartalsvise disclosures 2018–2025. Åtte LLM-dimensjoner løfter justert R² med 0,96–1,41 prosentpoeng, men over en tradisjonell NLP-benchmark, ikke over surprise. Surprise-klarhet er en LLM-feature, ikke en kontroll. Samme klasse som tekstfeatures avvist i kø 5. Postet 1. des. Vurdert på tittel fra q-fin-lista, utenfor filteret: 2612.25491 «TRACE» (protokoll for LLM-betingede event-generatorer), 2612.26143 (symbolske regler i agenter med forsinket tilbakemelding), 2612.23469 (FinBERT-indeks for Fed-kommunikasjon), 2612.28958 (LLM-markedet og subsidier), 2612.23036 (lead-lag for finans-influencere) og 2612.22999 (invariant trening for finans-bildemodeller).)

### Uke 2026-W51 (18. des 2026)

Collect OK: 47 nye papers, 0 feilede søk. 0 beholdt, 47 forkastet.
Første ukentlige kjøring med alle tre kildene i `collect.py`: arXiv, OpenAlex
(JF, JFE, RFS, JFQA, Management Science, JAR, TAR, RAST, SSRN og NBER) og nye
siteringer av `seeds.json`. `state.json` ligger ikke i klonen. Dedup ble seedet
fra de 73 arXiv-ID-ene som allerede står i fila, pluss fem SSRN-DOI-er som
allerede er nevnt. Vinduet er 27. nov–18. des. 13 av treffene har arXiv-id og
står i forkastet-blokken under. De 34 øvrige er tidsskrift, SSRN eller
OpenAlex og står i avsnittet etter blokken, så DOI-ene blir med i neste
seeding.

Ingen av de 47 er en ny signalkilde for car1-persentilen utover surprise, og
ingen gir et tall som korrigerer hvordan arkiv-ΔR² på den persentilen skal
leses. **Ingen nye «Bruk (kø N)» og ingen statusflytt.** `queue.yaml` er
gjennomgått og ikke mutert. Anbefalt rekkefølge står. Køen går allerede til
id 38 etter arbeidet siden W50; neste ledige id er 39. Denne kjøringen legger
ikke til et punkt og appender ikke history. Web-sjekk: blogg, hjemmeside,
contest rules, GitHub-org og Substack (se «Plattform-endringer» 2026-12-18).
Q4-vinduet lukket 15. des.

Tre treff ligger nærmest filteret. Chen, Kelly og Xiu, arXiv 2612.17923,
også SSRN 4416687, revidert 1. des og lagt på arXiv 11. des, bygger RIE-tekstoverraskelse
som en ut-av-utvalg-prediksjon av annonseringsavkastningen CAR[0, 1]. Det de
deretter tester, er drift: høy-mot-lav er 1,84 prosentpoeng ved dag +60, mot
1,06 for SUE, og koeffisienten på CAR[+2, +60] er 0,270 etter både SUE og
realisert CAR[0, 1] (N = 120331, justert R² 0,003). Avhengig variabel er
driften etter annonseringen. Annonseringsvinduet skiller ytterkvintilene om
lag like mye som SUE, uten en rapportert inkrementell ΔR² på car1. Scoren
rangerer annonseringspersentilen, ikke driften etter at den er realisert.
Zhang, arXiv 2611.38503, finner gjennomsnittlig parvis feilkorrelasjon 0,96
og effektivt 1,03 uavhengige velgere blant Claude, Gemini og DeepSeek på
daglige kjøp og salg. Observert flertallstreff er 59,9 %, mot 60,1 % for
snittet av én modell. Det er ikke en car1-persentil, og en felles bullish
skjevhet gir ΔR² = 0 på et tverrsnitts-demeant mål. Feltrin, SSRN 7794620,
Zenodo 7. des, måler memorering som differanse-i-differanser 0,005 med
intervall fra −0,008 til 0,017 på fortegnet av tre-dagers meravkastning etter
8-K, for åpne modeller fra 0,5B til 8B, på filings etter modellens cutoff.
Beste AUC etter cutoff er 0,531, under TF-IDF på 0,537. Intervallet
inneholder null, utfallet er AUC, og cellen er ikke en frontier-modell på
kvartalsvis car1. Ingen av de tre flytter kø 10, 12 eller 15.

(Forkastet: 2612.28470 «PACE-Bench» — treningsvitenskap og klinisk treningsforskrivning. Treffet kommer fra det brede llm-finans-søket. Utfallet er en benchmark for råd om trening, ikke en car1-persentil. 2612.28039 «When Is Context Reuse Worthwhile in Collaborative LLM Workflows?» — om delte prompt-prefiks endrer mellomliggende svar. Inferens, ikke ΔR². 2612.23783 «FIELD» — prospektiv sports-benchmark for språkmodeller som oppdaterer tro. Utfallet er sportsvarsel, ikke announcement-avkastning. 2612.21344 «Implied Volatility Surface Forecasting Under Earnings-Driven Distribution Shift» — flaten rundt earnings hopper, og modeller som er sterke på vanlige dager blir 6,0 til 7,9 ganger dårligere mot matchede ikke-event-dager. Event-LoRA ligger 22 % under en lineær regresjon tilpasset tidligere earnings-dager og senker break-even-treffraten i et bud-ask-oppsett med 0,42 prosentpoeng. Utfallet er opsjonspris mot kvotert spread, ikke car1 utover surprise. Implied move er allerede en feature, og paperet gir ikke et nytt aksje-ΔR². 2612.21640 «VIC-HTN» — språkmodellen som upålitelig parser av DeFi-intensjoner. Ingen avkastning. 2612.19943 «Beyond News Sentiment» — FBPA skiller faktum, tro og pris og rapporterer +0,4591 % fem-dagers nettoavkastning og Sharpe 0,3454 på US200 under DeepSeek, med gebyr 0,1 %. Det er en handelsbok, ikke en car1-persentil utover surprise. 2612.17923 «Expected Returns and Large Language Models» — Chen, Kelly og Xiu, også SSRN 4416687. RIE-tekstoverraskelse er en ut-av-utvalg-prediksjon av CAR[0, 1], men den testede gevinsten er drift til dag +60: 1,84 prosentpoeng høy-mot-lav mot 1,06 for SUE, og 0,270 på CAR[+2, +60] etter SUE og realisert annonseringsavkastning. Ingen inkrementell ΔR² på car1. 2612.13003 «Look-Ahead Bias and Point-in-Time Modeling in LLM-Based Financial Forecasting» — oversikt som samler kjent lekkasje-litteratur. Ingen nytt car1-tall og ingen prosent som flytter cutoff-antagelsen. 2612.11667 «SWELL» — destillerer LLM-skjønn på årsrapporter til vedvarende selskaps-karakteristikker. Om lag halvparten av variansen ligger utenfor stil og sektor. Det er variansen i karakteristikken, ikke en ΔR² på car1. 2612.03979 «Financial News and Next-Day Equity Returns» — 86048 artikkel-aksje-observasjoner for 43 selskaper. 16 av 32 tekst-oppsett slår matchet modell uten tekst-embedding etter multiplisitetskorreksjon, men gevinstene snur med splitt og kapasitet. Utfallet er neste-dags retning, ikke car1-persentil. 2612.02419 «TextPredOpt» — testbenk for prognose mot beslutningsanger. På de ekte oppgavene senker ingen tekst-representasjon angeren signifikant. Beslutningskost, ikke ΔR². 2611.40527 «Adversarial Vulnerability of Relational Reasoning in LVLMs» — bildestøy mot visuelle språkmodeller. Sikkerhet, ikke rangeringsinformasjon om avkastning. 2611.38503 «Unanimously Bullish» — Zhang. Parvis feilkorrelasjon 0,96 og effektivt 1,03 uavhengige velgere på daglige kjøp og salg fra tre modeller. Flertallet treffer 59,9 % mot 60,1 % for ett modellsnitt. Ikke car1, og felles skjevhet gir ΔR² = 0 på et tverrsnitts-demeant mål.)

Tidsskrift, SSRN og OpenAlex, samme filter: 10.1007/978-3-032-32865-6_3
«Why You Should Not (Yet) Use ChatGPT for Evaluating Annual Reports» —
bærekraftsvurdering av årsrapporter, ingen avkastning. OpenAlex daterer den
2027-02-02, og en fremtidig dato slipper gjennom 21-dagersfilteret.
10.3390/fintech5040122 — selvrapporterte investeringsvaner blant brukere av
generativ AI, spørreundersøkelse, ikke car1. 10.2139/ssrn.7365901 «Mind the
Gap» — sammenheng mellom visjon/misjon-koherens og meravkastning, r = 0,370,
p = 0,002, n = 65, over et langt vindu. Ikke annonseringspersentil og ikke
utover surprise. 10.1093/rfs/hhag108 «The China-U.S. Equity Valuation Gap» —
earnings yield Kina mot USA, ikke announcement-car1.
10.1017/s0022109026103585 — analytikerdekning før IPO i Kina og
første-dagsavkastning. 10.1080/23311908.2026.2761767 — skala for opplevd
kognitiv hjelp hos retail-tradere, ingen avkastning.
10.1007/s11573-026-01296-5 — ChatGPT-ESG mot byråenes ESG for HDAX, ikke
car1. 10.1002/fut.70154 — tospråklig olje-nyhetstone og Shanghai-futures.
10.1007/s11142-026-10004-1 «YouTube influencers as information
intermediaries» — videoer henger sammen med retail-flyt rundt earnings og med
mer effektiv prising av earnings-nyheter. Ingen ΔR² utover surprise, og
kilden er ikke i materials. 10.1038/s41598-026-82719-9 — risikoindekser fra
farmasi-10-K og senere usikkerhet: volatilitet, krasj, spread og spredning i
analytikerestimater. Årsrapport, ikke car1-persentil.
10.54254/2755-2721/2027.se39802 — oversikt over LLM og aksjepris, ingen nytt
car1-tall. https://openalex.org/W7249124335 «BERTopic and LLM Sentiment
Analysis of Indonesian Financial News During the 2026 MSCI Shock» — temaer i
indonesiske nyheter etter et indeksfall på 7,3 %. Ingen DOI. Ikke car1.
10.1287/mnsc.2024.07984 — felteksperiment om AI-forklaringer når tidlig
innovasjon siles, ikke avkastning. 10.2139/ssrn.7794620 «No Peeking» —
Feltrin, tallene står i avsnittet over. Fortegn-AUC på 8-K, ikke car1-ΔR².
10.21203/rs.3.rs-11809965/v1 — litteraturgjennomgang der 5 av 18 studier
oppfyller fem krav til en investerbar prognose. Ingen car1-ΔR².
10.1002/fut.70157 — nyhetsembeddings og realisert volatilitet i
landbruksfutures. 10.1007/s10614-026-11491-9 «DEPL» — valutakurs.
10.3390/make8120425 — svak merking med etterfølgende prisrespons. På 2197
thailandske bankdager har den trente modellen 16,05 % høyere tap enn en nullprognose, og
tekst legger ikke noe målbart til markedsfeatures.
10.1016/j.frl.2026.111146 «Multimodal models misread brokerage charts» —
OpenAlex har ikke sammendrag. Tittelen er diagramlesing, ikke car1.
10.2139/ssrn.7787660 «Multilingual Content Production with AI Assistance» —
OpenAlex har ikke sammendrag. Tittelen er innholdsproduksjon, og det finnes
ikke et car1-tall å beholde. 10.1177/0193841x261513215 — nyhetsbilder og
kinesiske indeksderivater under covid. 10.59324/ejtas.2026.4(6).28 —
oversikt over earnings management og regnskapssvindel, ingen avkastningsmål.
10.65310/rkfs0928 — oversikt over generativ AI i investeringsbeslutninger,
ingen car1-ΔR². 10.1061/jccee5.cpeng-8086 — uttrekk fra bruinspeksjonsrapporter,
truffet av siteringssporet. 10.3390/forecast8060120 — nyheter og retning på
fem kinesiske A-aksjer. AUC-løft 0,0024 og 0,0050, og intervallene inneholder
null. Et lekkasjefelt som nesten gjenskaper fremtidig avkastning løfter AUC
til 0,9984. Det er en positiv kontroll, ikke et tall for arkiv-ΔR².
10.54254/2754-1169/2026.ld39647 «From Text to Factor» — likviditetsrisiko fra
10-K, Fama–MacBeth −0,146 % per måned, t = −2,14, 91 firmaer. Månedspremie,
ikke car1 utover surprise. 10.71317/jgst.2.12.2026.1177 — ansvarlighet og
tilsyn med generativ AI i regnskapsrapportering, ikke avkastning.
10.1002/isaf.70049 «EAGLE» — LLM-vurdering av bankers noter i EU-stresstest.
10.1287/mnsc.2024.04384 — kundevurderinger på en gig-plattform, truffet av
earnings-ordet i tidsskriftsøket. 10.2139/ssrn.7772063 «NoLBERT Calls It» —
samme paper som 2611.41813, forkastet i W49. Mention-utfall, ikke car1.
10.1080/0015198x.2026.2745575 «The Self-Driving Portfolio» — om lag 50 agenter
for strategisk allokering, ingen car1-ΔR². 10.21203/rs.3.rs-11824380/v1 —
tone i 3781 influencer-videoer. LLM-ene har sterkere endags-samvariasjon enn
eldre instrumenter, om lag som beste FinBERT, og maskering av firma og dato
gir lignende vurderinger. Ikke car1 utover surprise, og ikke et nytt
cutoff-tall. 10.3390/ijfs14120331 — ukeavkastning på åtte aksjer på Borsa
İstanbul, makro-nyheter mot firma-nyheter. 10.1017/jwe.2026.10134 —
vinetiketter og hedonisk pris, truffet av siteringssporet.

### Uke 2026-W50 (11. des 2026)

Collect OK: 13 nye arXiv-papers, 0 feilede søk. 0 beholdt, 13 forkastet.
`state.json` ligger ikke i klonen (gitignorert). Dedup ble seedet fra de 60
arXiv-ID-ene som allerede står i denne fila. Vinduet er de siste 21 dagene
etter det settet. De tretten er publisert 30. nov–10. des. 2612.00074 er
datert 30. nov og sto ikke i fila, så den var ikke seedet; den vurderes her.

Ingen av de tretten er en ny signalkilde for car1 utover surprise, og ingen
gir et tall som korrigerer hvordan arkiv-ΔR² skal leses. Treffene kommer fra
det brede llm-finans-søket eller fra ordstrengen «earnings call». **Ingen nye
«Bruk (kø N)» og ingen statusflytt.** `queue.yaml` er gjennomgått og ikke
mutert; anbefalt rekkefølge står. Web-sjekk: blogg, hjemmeside, contest rules
og GitHub-org uendret (se «Plattform-endringer» 2026-12-11). Live-vinduet og
model-card-fristen (kø 9) har 4 dager igjen.

(Forkastet: 2612.16401 «From Monolithic Optimization to Deterministic Governance» — agentisk GraphRAG på et skatteregulativ. Lett og tungt lag treffer 95 % og 96 % på vanskelige skattespørsmål. Deterministiske regler i notater løfter pilotens konklusjonslag fra 90,9 % med kjøring-til-kjøring-spredning til 100 %. Utfallet er svar-treff på skatt, ikke en car1-persentil. Spredningen kø 15 logger er sd i predicted_percentile etter submit, og dette paperet gir ikke det tallet. 2612.14463 «FINCH 2.0» — samtale-tekst-til-SQL over 16 finansdatabaser, 13 024 samtaler og 176 860 turer. Åpne modeller avslår ubesvarbare spørsmål med recall 89,5–95,3 %, men spør om avklaring på bare 34,9–57,7 % av turene som trenger det, og alle ligger under 94,0 % action accuracy for strategien som alltid svarer. SQL-kvalitet faller fra 0,53–0,57 på lette spørringer til 0,28–0,33 på harde. Utfallet er SQL, ikke ΔR². 2612.14246 «BadCarrier» — prompt-injeksjon mot GraphRAG. Markøren kommer inn i 52,1–92,9 % av svarene fra GPT-4o-mini på HotpotQA og 2WikiMultiHopQA, 3,8–45,8 prosentpoeng over sterkeste baseline. Sikkerhet, ikke rangeringsinformasjon om avkastning. 2612.14213 «TESS» — spekulativ sampling som bruker faste mal-felt som utkast-tokens. 1,1–4,6 ganger raskere på Llama-3.1, DeepSeek R1 og Qwen3, om lag 50 % på en generell benchmark, og saktere enn EAGLE-3 når lite av svaret er fast. Inferenskost, ikke car1. Vi kaller ett API og måler ikke tokens per sekund. 2612.12661 «cbias» — verktøy for kontekst-bias i talegjenkjenning, sju metoder på Whisper-large-v3 og Parakeet, målt på LibriSpeech og Contextual Earnings-22. LM shallow fusion senker både total og biaset ordfeilrate på begge modeller. Vi får ferdige call-sammendrag fra plattformen og transkriberer ikke. Ordfeilrate er ikke ΔR². 2612.11042 «TAIL» — utvalg av finjusteringsdata via token-nivå oppmerksomhet. 7,16 ganger raskere utvalg og 51,45 % lavere toppminne i ett oppsett. Vi finjusterer ikke. 2612.10291 «AI Token Economics» — analytisk kostnadsmodell for LLM-inferens. Treffer DeepSeek-V3/R1 sin produksjonskost per token innen om lag 7 %. Kost per token er ikke rangeringsinformasjon om announcement-avkastning. 2612.10349 «Bounds on Trading Exposure in Event Contracts» — posisjonsgrenser på binære ordkontrakter. I ett president-tale-marked var slutt-pålydende på YES over 86 000 dollar mens alle YES-kjøp kostet om lag 952 dollar. I et første utvalg på 520 earnings-call-ordkontrakter utelukket rapporterte kjøp det vanlige ansvarstaket på 25 000 dollar per strike under anskaffelseskost-tolkningen. Et andre utvalg på 174 kontrakter lot én YES-side stå åpen i den forhåndsregistrerte testen; en etterhåndsgrense lukket den også. Eierforhold og talerens effekt på oppgjørssannsynligheten er uobservert. Utfallet er om et ord blir sagt og hvor stor posisjon reglene tillater, ikke en car1-persentil utover surprise. Samme klasse som mention-kontraktene forkastet i W49, uten et nytt avkastningstall. 2612.09314 «Do AI Agent Teams Earn Their Keep?» — Recursive Collective Intelligence på 45 471 kode-episoder fra 463 utviklere. Delegerte episoder får om lag en femtedel færre feilrapporter enn sammenlignbare solo-episoder, og en agent som blir spurt på nytt løser flere oppgaver til kostnaden av ett delegert forsøk. Utfallet er programvarearbeid, ikke car1. 2612.08834 «QuantCrew» — tre roller som replikerer publiserte kvantitative studier og holder tilbake dommen når utvalg, protokoll eller datarom spriker. QPaperBench er fem studier: online porteføljevalg, faktor-prising og aksjebevegelse med alternative data. Tidslekkasje er nevnt som en feilkilde, men paperet rapporterer ingen car1-ΔR² og ingen prosent som flytter cutoff-antagelsen i kø 12 eller Brinis resultat på avkastning. Rolleseparasjon er et replikeringsverktøy, ikke en live-endring, og planen for arkivkjøring er allerede frosset. 2612.08550 «FinAuditor» — agent som vurderer investeringsrapporter med søk i earnings-call-transkript, en kode-tolk for historiske priser og websøk. På Earnings2Insights gir den høyere Spearman-korrelasjon med benchmarkens lag-rangering enn en dommer uten verktøy, for alle fem ryggmargsmodeller. Estimatene hviler på 12 lag, og 95 %-konfidensintervallet for hver korrelasjon inneholder null. Rangeringen er rapportkvalitet, ikke en car1-persentil, og intervallet gjennom null er ikke en ny målekorreksjon. 2612.07863 «LLMs for Reliable and Robust Emotion Annotations in Financial Corpora» — GPT-4o merker følelser i ytringer fra earnings calls, ti oppsett, med og uten akustiske trekk og med ulik temperatur. Lav temperatur gir stabile, forankrede merker, og forklaringskonsistens samvarierer svakt med merke-enighet. En preferansestudie blant fagstudenter viser en liten, rekkefølge-konfundert preferanse for lav temperatur og ingen pålitelig preferanse for akustiske trekk. Målet er merke-pålitelighet uten fasit, ikke avkastning. Tone er allerede utenfor signalveien, og en ny tekstfeature uten inkrementell test mot offentlig info er allerede avvist av kø 5. 2612.00074 «Polaris-Mist» — inline personvernport som bytter ut personopplysninger, hemmeligheter og flertrinns data før tekst sendes til en sky-modell. Ingen avkastning og ingen ΔR². Datert 30. nov, innenfor 21-dagersvinduet, ikke i det seedede settet.)

### Uke 2026-W49 (4. des 2026)

Collect OK: 10 nye arXiv-papers, 0 feilede søk. 1 beholdt, 9 forkastet.
`state.json` ligger ikke i klonen (gitignorert). Dedup ble seedet fra de 49
arXiv-ID-ene som allerede står i denne fila, pluss 2611.34161, som fredagen
27. nov ble forkastet (CoordRoute, compute-ruting) uten at forkastingen ble
skrevet inn her. Vinduet er de siste 21 dagene etter det settet — i praksis
25. nov–3. des.

Ingen av de ti er en ny signalkilde for car1 utover surprise. Det ene beholdte
paperet er en målekorreksjon: den publiserte øvre grensen for lookahead i
nyhetssentiment gjelder daglige aksjer, og forfatterne sier selv at den ikke
dekker kvartalsprognoser med en frontier-modell. Det er cellen en arkiv-ΔR²
på gpt-6-astra ville ligge i. **Ingen ny kø.** Kø 10 og 12 får et
tolkningsforbehold; status, rang og anbefalt rekkefølge står. Web-sjekk:
blogg, hjemmeside, contest rules og GitHub-org uendret (se
«Plattform-endringer» 2026-12-04). Live-vinduet og model-card-fristen (kø 9)
har 11 dager igjen.

**Lookahead Bias in Large Language Models: Measurement and Mitigation**
Engelberg, He, Lv, Manela, Mullins, Vulicevic & Wu, 2026-12-03 · https://arxiv.org/abs/2612.05165 · q-fin.GN, cs.CL, econ.EM
Oversikt over hvordan lookahead måles når modellen har lest nyere tekst enn
dokumentet den scorer. To strategier. Endre teksten: entity neutering lar
modellen selv maskere og parafrasere til en uavhengig instans ikke lenger kan
navngi firmaet. Endre modellen: ChronoBERT og ChronoGPT er trent bare på tekst
som fantes før hvert historiske kutt. Begge er illustrert på daglig
aksjeavkastning fra nyheter. Der er funnet beroligende: anonymisert tekst
predikerer nesten like godt som rå tekst, og de kronologisk konsistente
modellene matcher større, tidsinkonsistente alternativer på
embedding-strategier og beholder økonomisk meningsfull kraft i
prompt-strategier. Oversikten oppgir ikke en prosent for det siste.

Tallene som setter grensen, kommer fra entity-neutering-studien de rapporterer,
på over 500 000 Dow Jones-artikler 2000–2022. Etter første maskering
identifiserer GPT-5 nano fortsatt firmaet i 11,3 % av artiklene. Etter høyst
ni iterasjoner er raten 0,11 %, og gjetting av datoen innen et to-ukers vindu
treffer 0,03 %. Sentiment fra nøytralisert og rå tekst er enig i 96,72 % av
tilfellene for GPT-5 nano, og i 95,81 % når ChronoBERT 1999 scorer 390 060
artikler fra 2008–2023. Gapet i neste-dags predikerbarhet er en øvre grense,
fordi nøytraliseringen også kan slette innhold som faktisk predikerer: høyst
12–36 % av forbedringen i neste-dags avkastningspredikerbarhet kan komme fra
lookahead, avhengig av spesifikasjon.

**Bruk (kø 10 og kø 12 — tolkning av arkiv-ΔR², ingen ny arm):** Forfatterne
skriver at grensen er målt på daglige aksjenyheter, og at den ikke skal antas
å gjelde månedlige eller kvartalsvise prognoser, aggregert markedstiming,
eller de største frontier-modellene. Det er cellen arkivkjøringen vår ville
ligge i: kvartalsvis car1, gpt-6-astra, kutt ukjent. De siterer også Levy
(2026): salg og nettoresultat sammen identifiserer unikt mer enn 99,9 % av
årlige earnings announcements i hans utvalg. Prosenten er det utvalget, ikke
våre 546 kvartals-events. Mekanismen gjelder factsene likevel: tallene er en
identitet. Kø 10s arm B (ticker, kvartal, event-dato) måler identitets-prioren
uten materials. Den avgrenser ikke lekkasjen som sitter i tallene inni arm A,
så ΔR²(A) − ΔR²(B) blander materials-innhold med numerisk identitet så lenge
modellen kan ha lest announcement-tallene. Entity neutering er arkivverktøyet
som ville gitt en øvre grense, og det er ikke en live-endring. Ni iterative
kall passer ikke i 5-minuttersvinduet, og å nøytralisere tallene ville slette
surprise-signalet scoren belønner. Ingen ny kø-id, ingen ny arm, ingen
arkivkjøring. Kø 12s krav står: skriv cutoff-antagelsen og tell trials. Brinis
resultat — arkiv-ΔR² på avkastningsprognoser er ikke systematisk oppblåst — er
et annet utfall enn daglig nyhetssentiment, og denne oversikten reviderer det
ikke.

(Forkastet: 2612.04357 «Grounded Policy Learning for Computer Use Agents» —
skjermagenter som handler på et skrivebord; utfallet er oppgavegjennomføring,
ikke car1. 2612.03059 «LLM-Assisted Exploration of Equally Good Concept
Bottleneck Models» — PluralCBM finner flere like treffsikre
begrepsflaskehalser for tekstklassifisering i medisin, finans og
innholdssikkerhet; ingen avkastning og ingen ΔR². 2612.02996 «Valid Inference
with AI-Generated Covariates in Clustered Business Panels» — simulert dekning
for regresjonskoeffisienter når en KI-kovariat rettes med menneskemerker.
Scoren vår er prediktiv ΔR², simuleringen er ikke kalibrert mot
språkmodell-output, og temporal kontaminering er allerede dekket av det
beholdte paperet uten et car1-tall. 2612.01493 «Prompt-Induced Residual
Trajectories» — latente dimensjoner i residualstrømmen, illustrert på 5 672
parlamentstaler. Vi kaller et API og leser ikke skjulte tilstander.
2611.40358 «AI Agent Observability in Finance» — FinAO-taksonomi for tilsyn
med handelsagenter. Ingen studie i utvalget logger nok til å rekonstruere én
beslutning. Kø 15 logger spredning i predicted_percentile etter submit, og
surveyen gir ikke et nytt spredningstall. 2611.41813 «NoLBERT Calls It: What
Managers Will Say, and When the Market Knows It» — samme forfattere som
NoLBERT-Calls. Modellen slår ord-historikk med 2,7 % i Brier på 70 231
syntetiske mention-kontrakter, og sammen med Kalshi-prisen en uke før call
kutter den prisens Brier med 0,0040, som er 2,3 %. Innen call-timen har prisen
lukket 0,32 av gapet, lik den andelen utfallet rettferdiggjør, og tekstens
bidrag er null. Handelen er +5,4 cent per kontrakt etter gebyr på 1 154
testkontrakter, mot +0,3 cent på prisen alene. Utfallet er om et ord blir
sagt, og ved vårt beslutningstidspunkt er forspranget borte. Look-ahead-premien
på mention-Brier er 0,0053 for FinBERT-Calls mot 0,0010 for NoLBERT-Calls,
5,5 ganger så stor. Det kvalifiserer Foley-paperet fra W47, der premien var
null på svar-utvelgelse, men det reviderer ikke Brini på avkastningsprognoser
og gir ikke et nytt målekrav utover kø 12s cutoff-notat. 2611.36371 «ProvenanceTrace»
— visjonspaper om påstandsverifikasjon, uten rangeringsmål. 2611.36330
«Unilateral Adoption of LLM-Written Policy Weights in a Multi-UAV Aerial Base
Station Game» — drone-basestasjoner og SINR, truffet av det brede
llm-finans-søket. 2611.35190 «Benign Reinforcement Learning Can Amplify Latent
Backdoors» — RL løfter latent bakdør-suksess fra 0–0,2 % til 40–98 %;
sikkerhet, ikke ΔR².)

### Uke 2026-W48 (27. nov 2026)

Collect OK: 1 nye arXiv-paper, 0 feilede søk. 0 beholdt, 1 forkastet.
`state.json` ligger ikke i klonen (gitignorert), så dedup ble seedet fra de 49
arXiv-ID-ene som allerede står i denne fila — inkludert de seks W48-forkastelsene
fra 25. nov — før collect. Vinduet er de siste 21 dagene etter det settet.

Ingen ny signalkilde, og ingen metodisk korreksjon av hvordan vi måler ΔR².
Treffet kommer fra det brede llm-finans-søket; papiret selv handler ikke om
earnings, avkastning eller asset pricing. **Ingen nye «Bruk (kø N)» og ingen
statusflytt.** `queue.yaml` er gjennomgått og ikke mutert; anbefalt rekkefølge
står. Web-sjekk: blogg, hjemmeside, GitHub-org og Substack uendret (se
«Plattform-endringer» 2026-11-27).

(Forkastet: 2611.34161 «CoordRoute» — koordinert ruting av forespørsler mellom
store språkmodeller av ulik størrelse under ett fast compute-budsjett.
Relative-demand-prediksjon, lookahead-solver og runtime-korreksjon øker total
brukertilfredshet med 18,72 % over sterkeste eksisterende router på Azure
Conversation- og BurstGPT-spor, og fullfører 91,88 % av ankomstene mot 80,13 %.
Utfallet er tilfredshet under et FLOP-tak, ikke en car1-persentil utover
surprise-benchmarken. Vi kaller én vertsmodell, gpt-6-astra, valgt fra
arrangørens R²-tabell, og vi ruter ikke et vindu av kall mot hverandre.)

### Uke 2026-W48 (25. nov 2026)

Collect OK: 6 nye arXiv-papers, 0 feilede søk. 0 beholdt, 6 forkastet.
`state.json` ligger ikke i klonen (gitignorert), så dedup ble seedet fra de 43
arXiv-ID-ene som allerede står i denne fila før collect. Vinduet er de siste
21 dagene etter det settet — i praksis 20.–24. nov, etter at W47 allerede har
tatt alt eldre.

Ingen av de seks er en ny signalkilde, og ingen er en metodisk korreksjon av
hvordan vi måler ΔR². Alle treffer via det brede llm-finans-søket eller via
ordstrengen «earnings call», og utfallet er noe annet enn tverrsnittsrangering
av car1 utover surprise-benchmarken. **Ingen nye «Bruk (kø N)» og ingen
statusflytt.** `queue.yaml` er gjennomgått og ikke mutert; anbefalt rekkefølge
står. Web-sjekk: blogg, hjemmeside og GitHub-org uendret (se
«Plattform-endringer» 2026-11-25).

(Forkastet: 2611.33050 «Worth the Wait?» — responstid og streaming flytter
blinde preferansestemmer på chatbot-svar med 25,8 prosentpoeng, men stemmene
rangerer tekst, ikke car1, og vårt modellvalg hviler på arrangørens egen
R²-tabell, ikke på arena-stemmer. 2611.32316 «ASTERISM» — ett bilde alene
avgjør 24,2 % av oppgavene i en revisjon av multi-bilde-benchmarks; ingen
tekst, ingen avkastning, ingen vei til persentilrangering. 2611.29079
«Factory-simulator» — deterministisk fabrikkmiljø der LLM-agenter måles mot
optimeringsreferanser; utfallet er fabrikkprofitt, ikke car1. 2611.28881
«FormaFin» — små språkmodeller oversetter lånevilkår til SMT og treffer
92,6–96,8 % på covenant-spørsmål; vi finjusterer ikke, og compliance er ikke
rangeringsinformasjon om avkastning. 2611.27369 «AMARIS» — subrom-sammenslåing
av generalist- og spesialistvekter, med 98,4 % spesialist-retensjon i et
Qwen3-8B finans-oppsett; vi kaller en vertsmodell og merger ikke sjekkpunkter,
og retensjon er ikke ΔR². 2611.27210 «The Rise of Agents and the Labor Market»
— agentic beta, samvariasjon mellom aksjeavkastning og aggregerte agent-tokens,
predikerer 2,11 % lavere stillingsvekst neste seks måneder, og earnings calls
brukes bare til å sjekke at firmaet nevner AI-utrulling. Avkastningen er en
eksponerings-input, ikke en announcement-residual over surprise, og
call-omtalen er ikke testet som inkrementell rangeringsfeature. Å ta den inn
uten den testen ville bryte kø 5.)

### Uke 2026-W47 (20. nov 2026)

Collect OK: 7 nye arXiv-papers, 0 feilede søk. 4 beholdt, 3 forkastet.
Ingen av ukens papers gir en ny *signalkilde* — alle fire er metodiske, og to av
dem er rene negative resultater om LLM-handelsagenter. Men de treffer det
svakeste punktet i systemet vårt: vi vet fortsatt ikke hvor mye av ΔR² som
kommer fra materials og hvor mye som kommer fra modellens minne om tickeren
(kø 10), og vi har ingen tallfestet håndtering av støy i egen prediksjon.
Ukens viktigste tall: en LLM som bare får ticker + dato treffer *retningen* på
59,2 % av 598 earnings-announcements før treningskuttet og 53,3 % etter —
identitets-prioren er reell, men beskjeden, og den forsvinner nesten helt
utenfor treningsvinduet. Ukens viktigste design-idé: ablationsarmen «kun
ticker + dato» er en bedre identitetstest enn navnemaskering (som OLIVIA viste
at modellene gjennomskuer i 62–74 % av tilfellene).

**The Only Edge Was Memorized in Training: LLM Trading Agents Around Earnings and Bad News**
Jackson Wang, 2026-11-17 · https://arxiv.org/abs/2611.22177 · cs.AI, cs.MA
Tester LLM-handelsagenter på de to eneste stedene penger kan ligge igjen når
nyheter ellers prises inn i løpet av minutter: *før* planlagte earnings (datoen
er kjent på forhånd) og *etter* store fall (hvis markedet falt for langt).
Look-ahead-fri benchmark over 598 earnings-announcements og 409 bad-news-fall i
store US-aksjer, der all input kuttes ved beslutningsstengningen, hver beslutning
kjøres både med og uten aksjenavn, og staged agenter sammenlignes med enkeltkall,
enkle regler og en logistisk regresjon. Over fem modeller fra fire leverandører
slo ingen agent de enkle veddemålene: før earnings kjøpte de stort sett og tjente
nøyaktig det samme som å kjøpe før hver announcement, og etter dårlige nyheter
kalte en Gemini-agent nesten hvert fall for en overreaksjon uten å plukke bedre
dip enn å kjøpe alle. De eneste gevinstene kom fra det modellene hadde memorert:
gitt **bare ticker og datoer** kalte en GPT-modell retningen på 59,2 % av
announcementene før treningskuttet og 53,3 % etter. **Bruk (kø 10 — dette
erstatter navnemaskering som design):** kjør arkivprediksjonene våre i en tredje
arm der modellen får *kun* ticker, kvartal og event-dato — ingen facts, ingen
preview, ingen opsjonsstats. ΔR² fra den armen er den rene identitets-prioren,
målt uten maskeringsartefakter og uten at vi trenger å gjette hva «anonymisert»
betyr. Er ticker-only-ΔR² en stor andel av full-materials-ΔR², er mesteparten av
poenget vårt minne, ikke analyse: lovlig (kun `knowledge_cutoff` gjelder), men
sårbart for reflektivitet og bør nedvektes der materials er rike. **Viktig
avgrensning:** deres målvariabel er porteføljeavkastning, og «no alpha, only
beta»-funnet overføres *ikke* til oss — vårt y er kvartalsvis persentilrangert og
dermed tverrsnitts-demeanet, så en felles drift (kjøpe før alle announcements)
gir ΔR² = 0 per konstruksjon. Det er identitets-tallene (59,2 / 53,3) som gjelder
for oss, ikke avkastningskonklusjonen. Åpent: vi vet ikke gpt-6-astras
treningskutt, og Q3-2026-arkivet ligger nær det — er arkivet post-cutoff for
Astra, er hele kø 10-risikoen liten. Sjekk dette før ablasjonen tolkes.

**LLM Trading Agents Earn Beta, Not Alpha: A Look-Ahead-Free Benchmark**
Jackson Wang, 2026-11-14 · https://arxiv.org/abs/2611.19530 · cs.AI, cs.MA
(kode/benchmark: github.com/jackson-cmd/risk-aware-trading-agents)
Introduserer `rta-bench-1`: backtest over tre US-markeder (rally, bjørn, krasj)
der hver overskrift først vises i publiseringsminuttet, hver periode spilles både
blindt og navngitt, hver kjøring sjekkes for look-ahead, og hver avkastning
dekomponeres i faktor-eksponering og alfa og scores mot tilfeldige valg i samme
dag/sektor. I 91 kjøringer av seks modeller fra fire leverandører var **ingen alfa
signifikant**, markeds-/stil-eksponering forklarte median 78 % av avkastningen,
og beslutningene var ikke bedre enn tilfeldige aksjer i samme sektor — i
ablasjoner tjente agentene like mye *uten* overskriftene sine. To funn er
direkte overførbare. (a) **Støyen er stor nok til å dominere:** to kjøringer av
samme modell som bare skilte i seed endte 5,2 prosentpoeng fra hverandre i snitt,
så ferdighet kan ikke skilles fra flaks uten mange kjøringer. Vår regressor er
`predicted_percentile`; støy i den attenuatorer β₁ og senker ΔR²
(errors-in-variables), så to parallelle kall med ulik seed som gjennomsnittes er
gratis variansreduksjon innenfor 5-min-vinduet (parallelt = ingen latensøkning,
~2x kostnad, uvesentlig ved vårt volum) — ny kø 15. (b) **Prompt-instrukser
biter:** én kontantregel i prompten kuttet en GPT-agents aksjeandel med 30,3
prosentpoeng i alle seks par — instruksjonsfølgingen er pålitelig, altså er
kø 3–8/13s prompt-nivå-endringer ikke placebo. Forbehold: 5,2 pp er
*avkastnings*spredning, ikke persentilspredning — mål vår egen spredning før
tallet brukes til noe.

**NoLBERT-Calls: Reading Earnings Calls Without Hindsight**
Foley, Hartadi, Prakash, Suwanphibun & Vatsal, 2026-11-15 · https://arxiv.org/abs/2611.19849 · cs.CL, cs.IR, cs.LG, q-fin.GN
Adapterer NoLBERT — en encoder forhåndstrent *kun* på tekst publisert 1976–1995 —
til earnings calls uten å la den lese noe datert etter 31.12.2023, med calls
selv som treningssignal (hvert analyst-spørsmål etterfølges av ledelsens svar, og
modellen lærer å plukke riktig svar blant samme calls øvrige svar). Testes på
alle US-calls jan 2025–okt 2026 (20 323 calls, 254 575 spørsmål), med alle
modellvalg tatt på 2024-calls: den tilpassede modellen rangerer riktig svar
først i 78,0 % av spørsmålene (95 %-intervall 77,8–78,2; sjanse 8,0 %) mot 26,3 %
før tilpasning, og ligger 3,4 pp foran call-adaptert FinBERT. Det viktigste
funnet for oss er likevel år-for-år-testen 2013–2026: **ingen look-ahead-premie**
— modellen er ikke bedre på årene den ble trent på enn på år den aldri har sett.
Prisen for kuttet er compute (13 GPU-timer staged tilpasning mot en felles
150-minutters oppskrift, der NoLBERT tilpasser seg dårligst av fire encodere).
**Bruk (forsterker kø 12 — andre uavhengige tallfesting etter Brini 2611.14325):**
to vintage-begrensede tekstarbeider finner nå samme sak: kuttet koster ytelse,
men det kjøper *rent* mål — hindsight sitter i features, ikke i testperioden, og
en ærlig encoder gir ingen premie på treningsårene. For vår 3b betyr det at
arkivkjøringer ikke er systematisk oppblåst, men også at tekstforbedringer målt i
arkivet skal leses som retrieval-gevinst til vi har vist noe annet. Forbehold:
(a) målvariabelen er svarutvelgelse, ikke car1 — designevidens; (b)
QA-paret er et *treningssignal* vi ikke kan bruke i et 5-minuttersvindu (vi
finjusterer ikke); (c) 3,4 pp over FinBERT er på retrieval, ikke på rangering av
avkastning — ingen grunn til å bytte tekstkilde i 3c.

**Short Windows, Unmodelled Costs, Unknown Cutoffs: A Pre-Registered Evidence Audit of 91 LLM Trading Papers**
Henry Zhang, 2026-11-13 · https://arxiv.org/abs/2611.18934 · q-fin.CP, q-fin.GN, q-fin.TR
(kode: github.com/henryzhangpku/llm-trading-evidence-audit; også SSRN 7687481)
Pre-registrert revisjon av evidensen bak 91 LLM-handelspapers Sharpe-tall: population,
ti-felts koderubrikk, analysescript og fem retningshypoteser ble committet *før*
koding, hver kode er bundet til et verbatim-sitat som et script sjekker mot
papirteksten, og en blind andrekoder rekodet 20 %. Funn: 51 % trekker ingen
handelskostnader og bare 9 % modellerer dem fra data; median testvindu er 12
måneder og en fjerdedel er ≤ 6 måneder; blant de 51 papers der vinduet *ikke* er
kjent å ligge etter modellens kutt, tester 98 % verken etter kuttet, live, eller
med kronologisk konsistent modell; bare 9 % rapporterer multiplicitetsjustert
resultat, og kun fem papers kombinerer kostnader, lekkasjekontroll og rapportert
trial-antall. To av fem hypoteser holder (korte vinduer; ukontrollert look-ahead);
tre faller — bl.a. er de fleste «trial counts» gjentatte seeds, ikke antall
strategier søkt. **Bruk (utvider kø 12 — dette er base-raten for hvorfor vi må
telle våre egne forsøk):** (i) *tell trials*: hver prompt-variant vi prøver på
546-events-arkivet er et trial. Med SE ≈ 0,034–0,036 på ΔR² (arrangørens egen
leaderboard-regresjon) er en enkeltvariant som «vinner» med under ca. 0,03 ikke
bevis — bruk derfor *paret* design (samme events, begge varianter, paret
bootstrap på ΔΔR²) der variansen på differansen er langt mindre enn 2·SE, og
rapporter antall varianter forsøkt uansett utfall. (ii) Skriv cut-off-antagelsen
eksplisitt: vi vet ikke gpt-6-astras kutt, og 98 %-funnet over er nøyaktig vårt
hull. (iii) Kostnadshalen av kritikken rammer oss ikke — vi har ingen
handelskostnader; det er lekkasje- og multiplicitetsdelen som gjelder.
Forbehold: 6 siders teknisk note, få tall per hypotese, og «headline Sharpe» er
ikke vår metrikk.

(Forkastet: 2611.25951 «Measuring climate credibility?» — Earnings-to-Talk-index
fra call-språk kobles til gjeldssammensetning og RepRisk-hendelser; utfallet er
kapitalstruktur, ikke car1, og indeksen er en klimanarrativ-måling uten vei til
tverrsnittsrangering. 2611.19292 «Zero-Shot Weight-Space Programming» —
håndkonstruerte feed-forward-nett uten gradientdescent for tabulære datasett;
interessant kompilasjonsidé, men ingen kobling til tekst+stats → persentil, og
ingen av demonstrasjonene er finans. 2611.18130 JFinBench — japansk
finanssertifiserings-benchmark som kontinuerlig refreshes mot eksamenslekkasje;
måler modellkunnskap om japansk finansregulering, ikke rangeringsinformasjon om
avkastning.)

### Uke 2026-W46 (13. nov 2026)

Collect OK: 6 nye arXiv-papers, 0 feilede søk. 3 beholdt, 3 forkastet.
Ukens viktigste treff er det første paperet vi har funnet som gir et *direkte*
ΔR²-håndtak: heterogen og konveks surprise-følsomhet, altså en ikke-lineær
bruk av surprise som benchmarken (lineær β₂) ikke fanger. De to andre er
metodiske: én overførbar ICL-idé (referanseklasse i prompten) og én
kvantitativ måling av hvor mye tekst-look-ahead blåser opp arkivtall.
Web-sjekk: bloggen uendret (29. sep), GitHub-org uendret på 6 repos — men
commit-historikken i `examples` ga to nye scoring-detaljer (se
«Plattform-endringer» 2026-11-13).

**Huge If True: Learning from the Size of the Surprise**
Graeber, Roth, Sammon & Schesch, 2026-11-11 · https://arxiv.org/abs/2611.15747 · econ.GN
Modellerer at reaksjonen på en earnings-surprise går via en ukjent multiplikator
λ som mapper earnings-tall til verdi (r ≈ λ·s). Investorene lærer om både nyheten
og λ fra **samme tall**: store surprises kan signalisere lav λ og små høy λ.
Større usikkerhet om λ demper gjennomsnittsfølsomheten, men gjør den *brattere
nær null-surprise*. Bekreftet i incentivert eksperiment (prosesseringsbegrensninger
senker snittfølsomhet, hever den nær null) og i ekte earnings-announcements:
aksjer med høy verdsettelsesusikkerhet (deres proxy for λ-usikkerhet) reagerer
mindre i snitt, men brattere nær null. **Bruk (3c, ny kø 13):** benchmarken
fatter surprise som én lineær β₂ over hele tverrsnittet. Er λ heterogen og
fallende i verdsettelsesusikkerhet, er E[car1|s] ikke-lineær — og en ikke-lineær,
monoton transform av surprise kan gi ΔR² > 0 selv om surprise selv ligger i
benchmarken (ΔR² måles mot den *lineære* surprise-regressoren). Konkret: la
prediksjonen komprimere surprise-percentilen i halene og ekspandere den nær
midten for selskaper med høy verdsettelsesusikkerhet u, med omvendt (nærmest
lineær) behandling for lav u. u må approksimeres fra det vi får: opsjonsstats
(høy `implied_earnings_volatility` relativt til `implied_absolute_earnings_move`),
og preview-felt (multipler/verdsettelsesdiskusjon, «hvor mye er priset inn»,
analytikerspredning i konsensustabellen). Ekstraksjonssteget (kø 5) bør hente
verdsettelsesusikkerhet som eget tallfelt, ikke som narrativ. Forbehold:
λ-modellen er formulert på announcement-dagsavkastning = samme målvariabel som
car1 (god match), men 546 arkiv-events er lite for en interaksjonskoeffisient —
kjør som arkiv-ablasjon etter kø 12-formatet (frosset plan) før den rører live.

**Tabular Foundation Models in Financial Predictions**
deHaan & Huang, 2026-11-10 · https://arxiv.org/abs/2611.13550 · cs.LG, q-fin.CP, q-fin.ST
Teknisk note som introduserer tabular foundation models (TFM) i regnskapsforskning:
Google Research' TabFM gir numeriske prediksjoner via **in-context learning** uten
trening eller tuning, og er mer nøyaktig enn både en finstilt open-weight-LLM fra
nyere regnskapsforskning og flere trebaserte modeller — på oppgaven «prediker
selskapets earnings-endring neste år». Viktig designpoeng: TFM-ene er forhåndstrent
på **syntetiske** tabulardata og unngår dermed look-ahead-bias fra å memorere
selskapenes utfall. **Bruk (3c, ny kø 14):** to overførbare ting. (1) Selve
ICL-mekanikken trenger ikke en TFM: gi prediksjonskallet et lite sett historiske
referanseeventer (features + realisert car1-percentil) og be modellen *interpolere
i referanseklassen* i stedet for å resonnere fritt om selskapet — samme «les av
naboene»-operasjon som tabellmodellen gjør, og den flytter rangeringsarbeidet fra
selskapsminne til leverte data (jf. kø 10). (2) Argumentet om syntetiske
treningsdata er et alternativ til identitetsmaskering når vi skal måle hvor mye av
ΔR² som er memorering: en modell som aldri har sett selskapets utfall kan ikke
lekke det. Forbehold: (a) målvariabelen er neste års earnings-endring, ikke
car1 — designevidens, ikke metode; (b) vi har ikke TabFM i 5-min-vinduet, kun
prinsippet; (c) referanse-rader må være vintage-begrenset (neste paper) og små
(5–15 rader) for ikke å sprenge tegnbudsjettet i prompten.

**Point-in-Time Encoders for Earnings Calls**
Brini, 2026-11-10 · https://arxiv.org/abs/2611.14325 · cs.CL, cs.IR, q-fin.ST
(IEEE BigData 2026-workshop; kode: github.com/Alessiobrini/point-in-time-encoders-for-earnings-calls)
Trener «vintage»-encodere på 412 248 calls med årlige cutoffs 2010–2024, der hver
vintage bare har lest tekst datert ≤ cutoff — kur mot look-ahead-bias i backtester.
33,8M-parameters encodere trent på calls alene slår de generelle retrieverne de
testet i hvert testkvartal, og vektorene **hever rangkorrelasjonen mellom neste
dags avkastning og prognoser bygget på tidligere avkastning + selskapsstørrelse
med ca. 50 %**. Men konklusjonen er todelt: 2024-vintagen prognoserer
earnings-surprises bedre (intervallet inkluderer null på calls ingen vintage leste),
og **avkastning «no better» — point-in-time vintages betyr mest for retrieval og
lite for avkastningsprognoser**. **Bruk (3b, forsterker kø 12):** (i) dette er den
første kvantitative målingen vi har av hvor mye tekst-look-ahead blåser opp en
arkiv-backtest, og den sier at oppblåsningen er stor for retrieval-/
surprise-prognoser men liten for avkastning. For vår 3b: ΔR² fra arkivkjøringer
er ikke systematisk oppblåst av at gpt-6-astra leste tekst etter cutoff — men
*alle tekstforbedringer vi måler i arkivet* skal leses som retrieval-gevinst, ikke
som avkastningsgevinst. (ii) Det setter et tak på hva bedre tekst-encoding/
retrieval kan gi oss: tekst hjelper mest der benchmarken allerede står (surprise) —
samme advarsel som Efe/OLIVIA, nå med tall. (iii) Praktisk hygiene hvis vi en gang
bruker embeddings/retrieval i 3c: indeksen må være vintage-begrenset til
`knowledge_cutoff`, ellers måler vi i arkivet noe vi ikke kan gjenta live.

(Forkastet: 2611.17072 «Reasoning Supervision and Capability Retention in LoRA
Domain Adaptation» — LoRA-SFT på finansdata; vi finjusterer ikke, og
«behold generalisering under SFT» har ingen prompt-tids motstykke vi kan
handtere. 2611.14421 «Earlybird» — streaming-ASR med 29M parametere; call facts
kommer levert som tekst, vi har ingen ASR-pipeline. 2611.09232 «RAG-Enhanced LLMs
for Interactive Explainability in Clinical Decision Support» — klinisk
XAI/grensesnitt, ingen vei til avkastningsrangering.)

### Uke 2026-W45 (6. nov 2026)

Collect OK: 7 nye arXiv-papers, 0 feilede søk. 3 beholdt, 4 forkastet.
(Merk: ingen W44-oppføring i denne fila — forrige oppdatering er 23. okt;
cron-kjøringen 30. okt har ikke skrevet til dokumentet. Ukens `state.json`
har derimot alle 7 persistert, så dedup-setet er intakt — kun
dokumentasjonen har et hull.)

Ukens treff er metodiske snarere enn signalmessige: to av tre papers er
*negative* resultater om hvor mye tekst- og identitetsinformasjon egentlig
tilfører utover offentlig selskapsinformasjon — som er nøyaktig vår
ΔR²-definisjon. Det viktigste nye arbeidspunktet er en identitets-ablation
(kø 10): vi har hele tiden antatt at rangeringsinfo kommer fra materials,
men vet ikke hvor mye som kommer fra modellens minne om tickeren.

**Thinking Fast, Trading Late: System One Decision Models vs the Market** (OLIVIA-protokollen)
Dehkordi, Kargarzadeh, Khaledian, Parvini, Ghatak & Khaledian, 2026-11-02 ·
https://arxiv.org/abs/2611.03985 · cs.AI, cs.CL, cs.LG, q-fin.ST
Foreslår OLIVIA, en protokoll som skal drepe tre gratis-lunsjer i
avkastningsprediksjon med LLM: point-in-time-input med **maskerte
selskapsnavn**, seleksjon kun på valideringsdata, analyseplan fryst med
kryptografisk hash, og én avblinding av testperioden via logget lås. Anvendt
på nyhetslesing for S&P 500: en finstilt modell holdt IC 0,055/0,065 i to
valideringskvartaler, men falt til 0,020 (t = 1,7) i den blindede
jan–jul-2026-testen; kommersielle modeller treffer nattbevegelsen fram til
åpning (IC 0,074–0,077), men ikke bevegelsen etter åpning. To funn treffer
oss direkte: (i) **maskering skjuler navn, ikke selskaper** — kommersielle
modeller identifiserer det maskerte selskapet i 62–74 % av tilfellene mot en
28 %-baseline. Det er samme mekanisme som Khetan & Balasubramanian
(«Thin Evidence, Thick Priors», kø 6) og restatering-papiret under: modellen
leser seg til hvem det er og henter et narrativ fra treningen. (ii) Ingen
modell klarte å skille over- fra underreaksjon, og ingen pre-registrert
strategi overlevde kostnader + deflated Sharpe — et nyttig tak på
forventningene til rene nyhetssignaler. **Bruk:** kø 10 (identitets-ablation
i 3b/3c) og 3b-valideringshygiene (frys analyseplan før arkivkjøring, ikke
etter). Forbehold: nyhetsstrøm før åpning ≠ våre post-call-materials, så
«priced at the open»-funnet rammer ikke car1 direkte — det rammer
eventuelle eksterne nyhetssignaler vi måtte vurdere i kø 2/4.

**Do Earnings Calls Help Predict Financial Restatements? Evaluating Text Beyond Public Firm Information**
Efe, Sapra & Ahmed, 2026-10-31 · https://arxiv.org/abs/2611.01123 · cs.CL, cs.LG
109 call-transkript før restateringer mot 218 matchede kontroller: call-teksten
predikerer restateringer bedre enn sjanse, men gir **ingen påvisbar
rangeringsgevinst utover offentlig selskapsinformasjon** (en modell med kun
offentlig info scorer marginalt høyere; 95 %-intervallet for tekstens bidrag
er −0,05 til 0,11 AUROC). Klassifikatoren vinner hovedsakelig på
SPAC-relaterte restateringer — altså en artefakt av utvalget, ikke et språklig
varselsignal. LLM-en scorer høyere, men navngir eksakt ticker i **66 % av
maskerte transkript**, og modellen er lansert etter at restateringene skjedde.
**Bruk:** dette er den reneste demonstrasjonen av testen vi bør kjøre før vi
adopterer en ny tekstfeature (kø 5): (1) bygg en offentlig-info-baseline
først, (2) mål inkrementell rangeringsevne mot den, (3) sjekk om modellen
egentlig bare kjenner selskapet. Forventningen vår om at «unik call-tekst»
(OT-papiret, kø 4) bærer inkrementell kraft står, men listen for hva som
teller som bevis heves. Forbehold: restatering ≠ avkastningsreaksjon, og
n = 109 er lite.

**LENS: Reliability-Aware Stock Prediction via LLM-Extracted Priors and News-Driven Semantic Graphs**
Zhou, Ma & Costa Sperb, 2026-11-03 · https://arxiv.org/abs/2611.04217 · cs.LG (CIKM 2026)
GNN-rammeverk som gjør **pålitelighet til et førsteklasses signal**: statiske
LLM-utledede selskapsrelasjoner aggregeres over flere kjøringer med
konfidensvekting, slik at lav-konsistente kanter nedvektes; den dynamiske
nyhetsgrafen temporal-aggregeres med eksponentiell decay for å håndtere
**ujevn dekning**; en kontekstavhengig gated fusion rebalanserer de to
grafene per aksje per dag. +16,4 % AR@5 / +22,6 % SR@5 mot sterkeste baseline
på S&P 500, med ablationsstudie og menneskevalidering av utvalgte relasjoner.
**Bruk (3c):** selve arkitekturen er ikke transplanterbar til vårt
5-minutters LLM-kall, men to prinsipper er det: (a) *agreement-vekting* —
kjør den kritiske felt-ekstraksjonen to ganger og la uenighet mellom kjøringene
senke vekten/flagge feltet i stedet for å bruke det rått (Khaybullina viste
51–96 % numerisk nøyaktighet; dette er den billigste måten å fange de feilene);
(b) *ujevn dekning som eksplisitt gating* — events uten preview/option-stats
(<50 %) skal ha en egen, navngitt gren, ikke bare mangle tekst i prompten
(forsterker kø 6). Latens-forbehold: to ekstraksjonskall à 120 s passer i
5-min-vinduet, men bare så vidt — kjør dem parallelt, eller bruk den billige
modellen til den andre lesingen.

(Forkastet: 2611.06989 «The Two-Ledger Model» — kostnadsregnskap for
multi-agent-systemer, ingen kobling til avkastningsrangering; 2611.05611
«Hybrid Spark» — spekulativ dekoding/serving-latens, påvirker ikke
rangeringsinformasjon (og vi styrer ikke serveringen hos OpenAI); 2611.05515
«TSFM Meets LLM» — tekst som kovariater i tidsserieprognoser, men vårt utfall
er én dags tverrsnittsreaksjon, ikke en numerisk serie å predikere; 2611.03993
crowdfunding-algoritmeaudit — demografi/reputasjon, feil litteratur.)

### Uke 2026-W43 (23. okt 2026)

Collect OK: 8 nye arXiv-papers, 0 feilede søk (state.json verifisert: alle 8
persistert med last_seen 2026-10-23; sete vokst 28 → 36 seen-papers). 2
beholdt, 6 forkastet. Web-sjekk: bloggen uendret (siste fortsatt
«earnings-previews», 29. sep) og ingen nye modell-benchmarks — men
GitHub-orgen har 6 repos: model-card-skill nyoppdaget for oss (se
«Plattform-endringer» 2026-10-23 og ny kø 9).

**From SEC Filings to Financial Signals: Evaluating LLMs on Stock Market Reactions and Analyst Forecasts**
Wang, Ji, Wang, Mansi, Lu & Chen, 2026-10-16 · https://arxiv.org/abs/2610.24268 · cs.AI
Evaluerer prompted zero-shot-output fra 13 generelle og finans-spesialiserte
LLM-er på 45 964 Form 10-Q-filingeventer (2001–2024), med MD&A-tekst koblet
mot tverrsnitts-rangeringer av fundamentaltall, pre-filing-analystestimater
og realiserte abnormale avkastninger — samme målvariabel-familie som vår
car1. Funn: direkte LLM-forecast ligger i snitt på 43,4-persentilen i
analystfordelingen og slår ikke enkeltanalytikere konsistent; konsensus-
ankring hever gjennomsnittlig inside-range-andel fra 41,1 % til 59,5 %, men
øker EPS-feilen. For oss: (i) direkte «prognotiser avkastningen»-prompting
er underlegen strukturert ekstraksjon; (ii) konsensus-ankrede outputs
rekoderer nettopp det surprise-benchmarken allerede har — ΔR²-verdiløs.
Bruk (3c, forsterker kø 4+5): ekstrahér avviks-felt (hva i facts/preview
avviker fra forventet), aldri nivåer; aldri be om direkte prognose.
Forbehold: 10-Q MD&A er ikke earnings-call facts — designevidens, ikke
metode.

**Same Probabilities, Different Advice: Gain-Loss Framing Effects in High-Stakes LLM Decision Support**
Zhang, Cui, Zhu, Lu, Guo & Han, 2026-10-21 · https://arxiv.org/abs/2610.29294 · cs.AI, cs.CL
FrameBench-HPS: 2 880 prompts fra 240 høyinnsats-scenarioer (helse, finans,
utdanning/karriere, juridisk) over sju LLM-er. Gain-loss-ramming av samme
sannsynlighet skifter anbefalingskategori i 32,4 % av komplette grupper
(mest usikkerhetsskifter, ikke reversaler), holder under parafraser og
overstiger vanlig generasjonsvariasjon; sannsynlyskanonialisering reduserer
effekten betydelig. Previewen mizer allerede gain-/loss-rammer (bull
+6–11 % vs bear −8–13 %). Bruk (3c, mate kø 5): kanoniser retningen i
ekstraksjonsspørsmålene — elisiter alltid P(opp) i samme ramme, eller begge
retninger og forlikt deterministisk, før percentile-mapping; billig
prompt-hygiene mot rangeringsstøy. Forbehold: ikke earnings-spesifikt —
robusthetshygiene, ikke signalkilde.

(Forkastet: 2610.31012 «Artificial Wisdom»-rammeverk — beslutningsregulering,
ikke avkastning; 2610.28787 kartell-RL — prisagent-kollusjon; 2610.24520
HABIT-Bench — agent-minne; 2610.22980 KiranaBench — butikksimulering;
2610.26887 Navalia — post-trening av cowork-agenter på syntetiske
finansoppgaver, ingen vei til vår tekst+stats-prediksjon; 2610.28653
SciTaste — forskningsdomme-benchmark.)

### Uke 2026-W42 (16. okt 2026)

Collect OK: 7 nye arXiv-papers, 0 feilede søk (state.json verifisert: alle 7
persistert med last_seen 2026-10-16; sete 21 dedup-papers). 2 beholdt, 5
forkastet. Web-sjekk: ingen nye bloggposter (siste fortsatt «earnings-previews»,
29. sep) og GitHub-org uendret — men scoring.py-snutter bekrefter
ranking/tie-break-reglene, og en tredjepartsgjennomgang av arrangørens
NVDA-eksempel validerer scenario-mapping (kø 3). Detaljer under
«Plattform-endringer» 2026-10-16.

**Momentum, Commentary Tone, and Earnings Surprise in LLM Financial Forecasts**
Khaybullina, 2026-10-15 · https://arxiv.org/abs/2610.22043 · cs.LG, cs.AI, cs.CL, q-fin.GN
Syntetiske earnings-annonser der 20-dagers momentum, non-informational
kommentar-tone og EPS-beat-mot-manipulert konsensus varieres uavhengig; 2 016
prompts per modell over seks checkpoints fra fire familier (0,49–7,61B, lokalt
Q8_0). Funn: primær EPS-kontrakt spenner fra −0,19 til 86,80 prosentpoeng (én
modell reagerer knapt på selve overraskelsen), signert tone-kontrast skygger
over EPS i 5 av 6 modeller og momentum i 5 av 6; numerisk diagnostisk
nøyaktighet 51,0–95,8 %. Måler betingede answer-prefix-skårer — ikke
kalibrerte sannsynligheter, og etablerer ingen realisert
avkastningspredikerbarhet. Forbehold: små checkpoints (≤7,6B) — gpt-6-astra
kan oppføre seg annerledes. Bruk (3c, mate kø 4/5): la ikke tone drive
prediksjonen — ekstraher konkrete tallfelt (guidance-tall, scenarioplassering)
i stedet for tone-ratings; verifiser tallene i steg 1 av to-trinns-designen
slik at lesefeil ikke forveksles med rangeringsinformasjon. Momentum/posisjon
(previewens trading-setup) ligger utenfor benchmarken, men papiret gir ingen
evidens for at momentum predikerer car1 — aktuell som 3b-ablasjon, med
arkiv-forbeholdet i kø 7.

**When Does "Post-Call" Begin? An Availability Contract for Earnings-Call NLP Benchmarks**
Ma, Koa, Liu & Huang, 2026-10-15 · https://arxiv.org/abs/2610.21659 · q-fin.CP, cs.CL, cs.LG
Innfører en «Availability Contract» for earnings-call-benchmarks: oppgi
input-grense, bevis for input-tilgjengelighet, start på utfallsklokken og
hvilke claims beviset bærer; anvendt på 552 earnings calls fra 24 selskaper.
Funn: labels og tap avhenger vesentlig av deklarert utfallsklokke selv når
modellrangeringer ser stabile ut — within-event timing-mismatch overlever
kronologiske train–test-splits fordi den oppstår inne i enkeltevents, ikke
på tvers av utvalg. Bruk (3b-hygiene): eksplisitt tilgjengelighetskontrakt per
inputkilde i arkiv-backtester — facts = levert post-cutoff (lov som levert),
preview = «illustrative, not strictly point-in-time», arkiverte option-stats
= én sesjon gamle — så ablasjonstall ikke sammenlignes på tvers av ulike
tilgjengelighetsregimer (forsterker arkiv-forbeholdet i kø 7). Live-drift er
urørt: kun leverte materials er post-cutoff-lovlige, eget hentet materiale
må holde knowledge_cutoff.

(Forkastet: 2610.18435 LLM-peer-review i finans/regnskap — referee-arbeid,
ikke avkastningsprediksjon; 2610.18052 memory-unlearning i agenter —
agent-minne utenfor earnings; 2610.17856 MMTA tri-modal
tidsserie/visjon-benchmark — ingen implementasjonsvei for vår tekst+stats-
input; 2610.17214 density-matrix-RL — RL-teori; 2610.13432 EWC/mini-KFAC på
earnings-call-ASR — vi får call facts levert som tekst, ingen ASR-pipeline.)

### Uke 2026-W41 (9. okt 2026 — ukentlig cron: collect-timeout, web-kompensasjon)

Collect: 0 nye arXiv-papers (søket «earnings-reaksjon» timeoutet; setet står
på 21 dedup-papers). Kompensert med web-søk mot arXiv/SSRN/NBER: 23 kandidater
vurdert, 4 beholdt. Ingen nye bloggposter; nye plattform-detaljer funnet i
examples-repoet — se «Plattform-endringer» 2026-10-09.

**Measuring What is Repeated and Novel in Earnings Disclosures Using Optimal Transport**
Wu, Tao, Martineau, Grégoire & Veneris, 2026-10-02 · https://arxiv.org/abs/2610.04094 · cs.CE
Optimal transport deler 105 000 dokumentpar (pressemedling vs. konferansekall,
2008–2023) i aligned/unaligned innhold. Funn: det unike call-innholdet
(fremoverrettet info som ikke står i pressemedlingen) har substansiell
inkrementell forklaringskraft for announcement-dagsavkastningen, soft-
informasjonen slår earnings-surprise målt i Shapley-verdier, og markedet
overreagerer på gjentatt innhold mens det underreagerer på unikt call-innhold.
Bruk (3c): treffer residualiseringskravet vårt direkte — be modellen skille
fakta som gjenforteller overraskelsen (allerede i benchmarken → nedveies) fra
fremoverrettet nyinformasjon i call facts (oppveies). Kø-item 4.

**Which Voices Move Markets? Speaker Identity and the Cross-Section of Post-Earnings Returns**
Sidhu, Fan & Pishgar, 2026-04-14 · https://arxiv.org/abs/2604.13260 · q-fin.TR
FinBERT-sentiment over 16 428 S&P 500-calltranskript (2015–2025) med empirisk
utledede talervekter: analyst 49 %, CFO 30 %, exec 16 %. Gir OOS Spearman IC
0,142 og 2,03 % månedlig long-short-alpha uforklart av FF5 (t = 6,49),
signifikant etter kontroll for SUE, og subsumerer Loughran-McDonald
fullstendig (FinBERT t = 5,90 vs. LM t = 0,86). Bruk (3c): hvis call facts
inneholder Q&A-deriverte elementer, vektlegg analyst-/CFO-uttalelser høyere enn
forberedte exec-tekster. Kø-item 4.

**LLMs and Systematic Measurement Error**
Grieser, Cookson, Fathollahi & Venugopal, 2026-05-04 (SSRN-postet jul 2026) · https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7177500
LLM-utledde mål har ikke-klassisk målefeil fra to distortions: utelatelse
(omission) og injeksjon (injection) — målene forsømmer meningsfull terminologi
og reshaper tone. Verst for konstrukt-ratings av lange dokumenter (10-K risk
factors), mildere på korte call-tekster, mest attenuert for direkte spørsmål.
Bruk (3b/3c): be ikke om holistisk «preview-sentiment 1–10» på den 8000-tegns
previewen — ekstraher direkte, konkrete felt (guidance-retning,
scenarioplassering, katalysatorstatus). Kø-item 5.

**Seeing the Goal, Missing the Truth: Human Accountability for AI Bias**
Cao, Jiang & Xu, NBER WP 35142, apr 2026 · https://www.nber.org/papers/w35142
Å avsløre nedstrømsbruken («dette skal predikere aksjeavkastning») i prompten
skifter LLM-mellommålene systematisk mot det avslørte målet — purpose-
conditioned bias med in-sample-overfitting før knowledge cutoff og ingen
fordel etter cutoff; prompt-regulering fjerner ikke effekten. Bruk
(3c-arkitektur): to-trinnsdesign — (1) formålsnøytral ekstraksjon av
strukturerte felt fra materials (ingen omtale av prediksjon/avkastning),
(2) separat mapping til percentile. Kø-item 5.

(Forkastet bl.a.: analyst-forecast-papirene 2511.15214 og manager-non-respons,
MM-FinEval-benchmarket 2609.38523, nyhets-«priced in»-corpuset 2608.14014,
LLM-embedding-alfa SSRN 6351439 (~546 arkivevents er for lite treningsgrunnlag
+ embedding-cutoff-lekkasje), AlphaAgents 2508.11152, lokale-LLM-evalueringen
SSRN 4627143, samt eldre oversikter.)

### Uke 2026-W41 (8. okt 2026 — etableringskjøring)

**SOTA: Stock Options Trading Agents Guided by Option-Implied Return Distributions**
Xie & Liu, 2026-10-07 · https://arxiv.org/abs/2610.10407 · cs.AI, q-fin.TR
LLM-agenter for opsjonshandel styrt av opsjonsimplisitte avkastningsfordelinger.
Relevans: vi får `option-implied-stats` (implied vol, abs move, 25-delta skew)
levert per event — dette paperet viser hvordan slike fordelinger kan guide
agent-beslutninger direkte. Bruk: la opsjonsstatistikken veie tyngre i
prediksjonsmodulen (3c), ikke bare som prompt-tekst.

**Thin Evidence, Thick Priors: How Language Models Substitute Identity for Missing Financial Facts**
Khetan & Balasubramanian, 2026-10-06 · https://arxiv.org/abs/2610.07798 · cs.AI
LLMer substituerer identitet/priorer når fakta mangler — målt over 96 600 prompts.
Relevans: advarsel for vår agent. Når materials er tynne (ingen preview, ingen
opsjonsstats — >50 % av events!), vil LLM-en falle tilbake på ticker-priorer.
Det kan være greit (fortsatt rangeringsinfo) men må bevisst designes:
håndter «missing data»-casen eksplisitt i prompten (3c).

(Se collect-utskrift 2026-10-08 for 19 ytterligere kandidater vurdert og
forkastet denne uken — utenfor earnings/abnormal-return/LLM-finans-kjernen.)

**Andre kjøring 8. okt 16:37:** 0 nye arXiv-papers (dedup mot etableringskjøringens
21). Ingen nye bloggposter; web-sjekken fant nye plattform-detaljer — notert
under «Plattform-endringer» 2026-10-08 (2) og ny kø-item 4.

## Konkurranselandskap Q4 2026 (2026-12-16)

Kilde: arrangørens offentlige leaderboard-JSON for 2026Q4 (`python -m em_research.competitors`,
rapport i `research/results/competitors_2026Q4.md`). Arrangørens 29 baselines er rangert blant
363 deltakere, og navnene deres (`<modell> (<effort>) — <input>`) gjør dem til et kontrollert
eksperiment på modell, innsats og input, alle på ~2 820 events.

- **Fordeling:** nr. 1 har ΔR² 0,209, nr. 10 0,173, nr. 30 0,156, median 0,027. Vi har 0,056
  (plass 135), nesten helt fra den tidlige agenten; replay av dagens agent ligger på nivå med
  Luna-baselinen med preview (se kø 30).
- **Modell betyr mest.** Med «Summary + Preview»: Gemini 4 Argon (high) 0,143, GPT-6 Astra
  (xhigh) 0,140, GPT-6.1 Sol (max) 0,139, mot GPT-6 Luna (xhigh) 0,113. Astra over Luna er
  +0,027, samme størrelse som i Q3-lift-eksperimentet (+0,024 på 546 events, da innenfor 1 SE),
  nå på fem ganger så mange events.
- **Innsats betyr lite.** Luna med «Summary + Preview»: none 0,111, medium 0,113, xhigh 0,113,
  max 0,118.
- **Preview er verdt mest per krone.** Luna uten preview 0,061–0,065; med preview 0,111–0,118.
- **Full transkripsjon hjelper** (Luna xhigh: 0,134 med transkripsjon og preview mot 0,113 med
  sammendrag og preview), men arkivet og bundlene våre har bare call facts, preview og
  opsjonsstats. Om deltakere kan få transkripsjonen, er et spørsmål til arrangøren.
- **Toppen er langt over alle baselines.** Topp 30 ligger 0,156–0,209, mot beste baseline 0,143.
  26 av topp 30 har offentlige modellkort. Kortene vises bare i nettleseren (leaderboardet
  tegnes med JavaScript) og er ikke lest ennå; `competitors.py --cards <csv>` oppsummerer dem
  per plassering når de er lagt inn (kø 35).

Hypoteser lagt i køen: kø 33 (større modell), kø 34 (hel preview), kø 35 (les modellkortene).
Alle live-endringer testes parvis med replay-runneren før noe merges.

### Modellkort topp 30 (lest 2026-12-17, kø 35)

26 av topp 30 har offentlige modellkort, lest med Claude in Chrome (bare lesing, ingen navn eller
lenker lagret). Taksonomi og en kort metodenotis per rang ligger i
`research/results/competitor_cards_2026Q4.csv`; fordelingen per plassering i
`research/results/competitors_2026Q4.md` (`em_research.competitors --cards`).

- **Arkitekturen er den samme som vår:** 23 av 26 er hybride: en LLM leser materialene, og et ML-lag
  trent på historiske data (ridge-regresjon eller gradient-boostede trær) eller faste regler justerer
  resultatet. 7 av 8 i topp 10 har et historisk trent lag.
- **Selskapshistorikk er den største forskjellen:** 14 av 26 bruker selskapets historikk (tidligere
  kursreaksjoner, tidligere earnings surprise, forrige call), blant dem nr. 1, 2, 4, 5 og 6. 6 av 26
  har en egen regel for tidligere surprise. Vi bruker bare det aktuelle eventets materialer.
- **Opsjons- og markedsdata i ML-laget:** 11 av 26. Vi har opsjonsstats i stackeren.
- **Strukturert scorecard + regresjon:** 5 av 26 lar LLM-en fylle ut felt som en regresjon mapper til
  percentil (nr. 4, 11, 13, 27, 28). Nr. 13 gjør det med Gemini Flash-Lite, en billig modell.
- **Modellfamilie:** Claude hos 13 av 26 (6 av 8 i topp 10), Gemini hos 6, DeepSeek hos 1. Ingen bruker
  GPT som hovedmodell (bare til uttrekk eller som reserve). 7 oppgir ikke modell.
- **Flere trekk snittet:** 8 av 26, som vårt to-kall-oppsett.

Hypoteser: kø 36 (selskapshistorikk i stackeren, kan testes gratis på arkivet), kø 37 (strukturert
scorecard + regresjon), kø 38 (modellfamilie, krever brukerens valg av modell og nøkkel).

## Implementeringskø (prioritert idébank)

> **Status 2026-11-20 — anbefalt rekkefølge for live-vinduet (til 15. des):**
> 1 (blokkerende, parser) → 9 (model card, hard frist) → **13 (surprise-konveksitet,
> høyest forventet ΔR² per innsats)** → 2/3 (opsjon + scenario) → **15 (multi-run +
> spredningsvakt, billig og risikofri beskyttelse av alt annet)** → 10/12
> (3b-ablasjoner, ingen live-risiko) → 14 (referanseklasse i prompten).
> Kø 4–8, 11 er prompt-hygiene som allerede er delvis implementert; ikke rør
> SYSTEM_PROMPT mer enn én endring av gangen nå som vi er midt i scoring.
> Merk fra W47: bredden i egne prediksjoner er en forutsetning for all ΔR² —
> sjekk kø 15-vakten før flere prompt-eksperimenter, ellers måler vi støy.
> **W48 (2026-11-25):** 0 beholdte papers. Ingen nye kø-punkter, ingen
> statusflytt. Rekkefølgen over står, og `queue.yaml` er uendret.
> **W48 (2026-11-27):** 1 nytt paper, forkastet (2611.34161). Fortsatt ingen
> nye kø-punkter og ingen statusflytt.
> **W49 (2026-12-04):** 1 beholdt paper, en målekorreksjon av arkiv-ΔR².
> Ingen ny kø. Kø 10 og 12 får et tolkningsforbehold i `queue.yaml`;
> status og rekkefølge står.
> **Status 2026-12-15 — bok-batch (kø 16–30):** Q4-vinduet er lukket, og
> neste live-endring er Q1 2027. Seksten konsepter fra López de Prado, Bali
> m.fl., Jansen, Natenberg, Damodaran, Dixon m.fl. og Pedersen er oversatt til
> dette systemet: en zero-shot-LLM som rangerer car1, skåret med ΔR² utover
> surprise. Pri 1 (kø 16–19) er grunnmuren og er bygget offline. Pri 2–4
> (kø 20–30) står i kø med frosne skjeletter i
> `research/plans/book_roadmap_plan.md`. Tilpasninger: (a) skåringsmålet
> er rang av rå car1 og winsoriseres aldri; (b) treningsmål i CV regnes fra
> treningsfolden, ellers lekker kvartalsrangen; (c) prediksjonsintervaller
> teller ikke i ΔR², bare krymping per event gjør; (d) størrelse og momentum
> hentes bare fra preview-teksten, og SEC er parkert. Ny rekkefølge:
> 9 → 17 → 16 → 19 → 18 → 13 (revurder) → 24 → 23 → 20 → 21 → 25 → 22 → 26 → 27
> → 29 → 30 → 28, deretter resten. **Første funn med kø 17/19:** 13A har
> motsatt fortegn av hypotesen, og u i 13A er i praksis «har opsjonsstats»
> (se tillegget til kø 13).
> **Status 2026-12-16 — bok-batch kjørt på fem arkivkvartaler (2025Q4–2026Q4):**
> Alt er frosset og committet før kjøring, og alt er logget i
> `results/trials.jsonl`.
> - **Bekreftet:** 23A (størrelse), 20A/21A (tone), 26A (LightGBM) og 29A
>   (bayesiansk ridge).
> - **Ikke bekreftet:** 13A/B, 24A, 23B, 21B og 29B.
> - **Tilleggsverdi:** Bare 26A/29A gir klar gevinst utover LLM-ene
>   (+0,004–0,012 på Q4). Tone og størrelse fanges i hovedsak allerede av
>   LLM-ene.
> - **Live:** kø 31 (størrelses-tilt, PR #14) er klar. Kø 32 (stacker) er
>   neste.
> - **Edge decay (kø 30):** ingen tegn til fall i LLM-fordelen over fem
>   kvartaler.

> **W50 (2026-12-11):** 0 beholdte papers av 13 nye. Ingen ny kø og ingen
> statusflytt. `queue.yaml` er ikke mutert. Rekkefølgen står.

1. **Parser-robusthet i 2c (blokkerende)**: `item.content` må akseptere vilkårlig
   JSON-type — option-implied-stats er et objekt, og examples-repoet hadde selv
   en schema-bug der en `str | list[str]`-annotasjon avviste HELE bundlen ved
   første stats-item. Feil her = missed events = common-sample-
   imputeringsstraff. (Plattform-funn 2026-10-09.)
2. **Opsjonsimplisitt veiing i 3c**: mappede signaler (skew-negativ → ned-justert
   percentile; implied abs move som konfidens-modulator) — se SOTA-paperet fra
   8. okt. Caveat 2026-10-09: previewen inneholder ofte implied move fra
   opsjoner allerede — unngå dobbelttelling for aksjer med likvide opsjoner.
3. **Scenario-mapping i 3c**: plasser realiserte call facts i previewens
   bull/base/bear-scenariogrid (Anthropic-skillen inkluderer forventet
   aksjereaksjon per scenario) og rangér etter scenarioplassering, ikke bare
   etter fakta alene. (Plattform-funn 2026-10-09.)
   *Status 2026-10-13: implementert som prompt-instruksjon (vekt-punkt 2);
   gjenstår: deterministisk grid-ekstraksjon + validering mot arkiv/live.*
   *Status 2026-10-16: tredjepartsgjennomgang (quantide.cn) av arrangørens
   eget NVDA-eksempel treffer metoden punkt for punkt — realiserte tall (rev
   $96B, guide $108B, DC $89B) falt i bull-rutene, og realisert +8,1 % landet
   innenfor bull-rangens estimerte +6 til +11 %; deterministisk
   grid-ekstraksjon gjenstår som arbeidspunkt.*
4. **Surprise-residualisering + novelty-/taler-vekting i 3c**: prompt-føring:
   fakta som gjenforteller overraskelsen er allerede i benchmarken (nedveies);
   unikt fremoverrettet call-innhold og analyst-/CFO-uttalelser oppveies.
   (OT-paperet + Sidhu et al., 9. okt.)
   *Tillegg 2026-10-16 (Khaybullina 2610.22043): vektlegg innhold med påvist
   alpha — men la ikke non-informational tone drive forecasten; tone-kontrast
   skygger over EPS i 5/6 modeller og er ingen signalvei for oss. Tallfelt >
   tone-ratings i ekstraksjonen.*
5. **Formålsnøytral to-trinns-ekstraksjon i 3c**: steg 1 ekstraherer strukturerte
   felt uten å nevne prediksjonsformålet; steg 2 mappere til percentile.
   Foretrekk direkte spørsmål fremfor konstrukt-ratings, særlig på den
   8000-tegns previewen. (NBER w35142 + SSRN 7177500, 9. okt.)
   *Tillegg 2026-10-16 (Khaybullina 2610.22043): steg 1 må hente konkrete
   tallfelt (guidance-tall, scenarioplassering) og verifisere dem mot
   kildeteksten — numerisk diagnostisk nøyaktighet er 51–96 %, og lesefeil i
   steg-2-innputten blir støy i rangeringen.*
   *Tillegg 2026-10-23 (Wang et al. 2610.24268): direkte zero-shot-
   prognoser lander i snitt på 43,4-persentilen av analystfordelingen og
   slår ikke enkeltanalytikere konsistent; konsensus-ankring øker
   inside-rate (41,1 → 59,5 %) men øker EPS-feil — rekoderer altså
   konsensusinformasjon benchmarken allerede har. Ekstrahér avviks-felt,
   ikke nivåer.*
   *Tillegg 2026-10-23 (Zhang et al. 2610.29294): kanoniser
   sannsynlighetretningen i promptene — gain/loss-ramming skifter
   anbefalingskategori i 32,4 % av grupper; spør alltid i samme retning
   (eller begge + deterministisk forlikning) før percentile-mapping.*
   *Tillegg 2026-11-06 (Efe et al. 2611.01123): før en ny tekstfeature
   adopteres, kjør tre trinn — offentlig-info-baseline, inkrementell
   rangeringsevne mot den, og masked-identity-sjekk. Call-tekst ga
   −0,05 til 0,11 AUROC utover offentlig info i restateringsutvalget,
   og LLM-en navnga ticker i 66 % av maskerte transkript.*
   *Tillegg 2026-12-15 (bok, Damodaran kap. 5–7):* «fra historie til tall» er
   dette punktet. Steg 1 skal oversette det ledelsen sier om vekst, marginer
   og risiko til strukturerte felt. Feltene blir features i kø 26. Om
   rapporten bryter eller bekrefter historien er kø 25.
6. **Missing-data-grener**: eksplisitte fallback-regler når preview/opsjonsstats
   mangler (LLM-prior-advarsel fra Khetan & Balasubramanian, 8. okt).
7. **Preview-håndtering etter arrangørens eget mønster** (plattform-funn
   2026-10-08): baseline-repoet sender preview FØR call facts (Luna max effort)
   — gjør det samme i 3c-prompten, slik at trunkering treffer facts, ikke
   preview. Arkiv-caveat for 3b: arkiverte previews er attached etter faktum
   (ikke strengt point-in-time) — ikke overvurder preview-signalet i
   arkiv-backtests; valider heller mot live events.
   *Status 2026-10-13: gjort — stats → preview → facts-rekkefølge + verdibasert
   seksjonskomprimering i predict.py; arkiv-caveat gjelder fortsatt for 3b.*
8. **Modell/innsats-valg (3c)**: bloggen viser reasoning-innsats betaler
   FØRST med preview (Luna medium 0,245 → max 0,288, <$3/1000).
   *Status 2026-10-13: delvis løst i commit c7c99b6 — OPENAI_MODEL=gpt-6-astra
   direkte mot OpenAI + adaptive completion-params (max_completion_tokens med
   fallback-former); bloggen viser Astra 0,309–0,312, så effort-parameter er
   margenal. Gjenstår: overvåk om LLM_MAX_TOKENS=3000 kapper resonneringen
   (tegn: hyppige «[WARN] Using option-stats fallback» i Modal-loggen).*
9. **Model card — prize-eligibility (F1/F4; ikke ΔR², men hard krav-frist)**:
   arrangørens `model-card-skill` (github.com/explaining-markets/
   model-card-skill) skriver konkurransens standardkort (`em-model-card
   v1`) fra submissionskoden. Kjør skillen i mappen med agent-koden
   (default: IP-beskyttet nivå), valider med `validate_card.py`, lim inn
   i portalen (Public Profile → Model card → Preview → Publish).
   Kortet er public ved publisering og må holdes oppdatert ved
   materielle metodeendringer (Official Rules §3). Frist: Q4-slutt
   15. des. (Plattform-funn 2026-10-23.)
10. **Identitets-ablation (3b/3c)**: vi vet ikke hvor mye av ΔR² som kommer fra
   materials og hvor mye som kommer fra modellens minne om tickeren. Kjør
   arkiv-events på nytt med ticker/selskapsnavn erstattet av en anonym kode
   (preview og facts inneholder navnet — erstatt det også, eller sammenlign
   en variant hvor modellen instrueres til å ikke bruke selskapskunnskap og
   begrunne kun fra de leverte feltene). Faller ΔR² kraftig, er mye av poenget
   vårt «identity prior» — som er lovlig (kun knowledge_cutoff gjelder) men
   sårbart for reflektivitet, og som bør nedvektes der materials er rike.
   (OLIVIA 2611.03985 + Efe 2611.01123, 6. nov.) Ingen kodelås — dette er
   en 3b-analyse som kan kjøres mot arkivet uten å røre live-agenten.
   *Tillegg 2026-11-20 (Wang 2611.22177):* **bytt design fra maskering til en
   tredje ablasjonsarm.** Maskering er upålitelig (OLIVIA: modellene
   identifiserer maskerte selskaper i 62–74 % mot 28 % baseline; Efe: 66 %
   navngitt ticker), så den måler sin egen lekkasje. Kjør i stedet tre armer på
   samme arkiv-events: (A) full materials, (B) kun ticker + kvartal + event-dato
   (ingen facts/preview/stats), (C) materials med eksplisitt instruks om å
   begrunne kun fra leverte felt. ΔR²(A) − ΔR²(B) er den ærlige
   materials-gevinsten, og ΔR²(B) er identitets-prioren direkte. Wangs tall for
   armenes referanseverdi: ticker+dato alene traff retningen på 59,2 % før
   treningskuttet og 53,3 % etter — så forvent *liten* ΔR²(B) hvis arkivet
   ligger etter Astra-kuttet. **Blokkering:** avklar gpt-6-astras treningskutt
   (og om Q3-2026-arkivet ligger etter det) *før* armen tolkes; ellers vet vi
   ikke om B er pre- eller post-cutoff.
   *Tillegg 2026-12-04 (Engelberg m.fl. 2612.05165):* arm B avgrenser ikke
   tall-lekkasje i arm A. Levy, sitert der, finner at salg og nettoresultat
   sammen identifiserer mer enn 99,9 % av årlige announcements i hans utvalg.
   Prosenten er ikke vårt kvartalsutvalg. Konsekvensen er at ΔR²(A) − ΔR²(B)
   blander materials med numerisk identitet hvis Astra har lest tallene.
   Entity neutering er en arkiv-øvre-grense, ikke en ny arm og ikke en
   live-endring: ni iterative kall passer ikke i 5-minuttersvinduet, og
   tallene er surprise-signalet scoren belønner. Ingen arkivkjøring.
11. **Agreement-vektet felt-ekstraksjon (3c)**: kjør den kritiske
   ekstraksjonen to ganger (parallelt, eller modell 2 = billig modell) og
   nedvekt/flagg felt der kjøringene er uenige, i stedet for å bruke rå
   enkeltlesing. Billigste motmiddel mot 51–96 % numerisk nøyaktighet i
   felt-uttrekk (Khaybullina) og samme prinsipp som LENS' konfidensvekting.
   Latensvakt: to kall à 120 s ligger nær 5-min-grensen — mål faktisk
   veggklokke i live-events før dette slås på for alle events; vurder
   kun for events med rik preview. (LENS 2611.04217, 6. nov.)
12. **Valideringshygiene for 3b**: frys analyseplan (hvilke events, hvilke
   features, hvilken metrikk) før en arkivkjøring, ikke etter — OLIVIA viser
   hvor mye av «funnet» som fordamper når seleksjonen bare har lov å skje på
   valideringsdata. Praktisk: skriv ablasjonsplanen i kanban-kommentar først,
   kjør, rapporter uansett utfall.
   *Tillegg 2026-11-13 (Brini 2611.14325): vintage-encodere på 412 248 calls gir
   den første tallfestede kalibreringen av hvor mye tekst-look-ahead betyr —
   stor gevinst for retrieval og surprise-prognoser, «no better» for
   avkastningsprognoser. To konsekvenser: (a) ΔR² fra arkivkjøringer er ikke
   systematisk oppblåst, men enhver tekstforbedring målt i arkivet er en
   retrieval-gevinst til vi har vist noe annet; (b) bruker vi embeddings/retrieval i 3c, må indeksen være vintage-begrenset til `knowledge_cutoff`.*
   *Tillegg 2026-11-20 (Zhang 2611.18934 + Foley et al. 2611.19849):* **tell
   trials, og bruk paret design.** Revisjonen av 91 LLM-handelspapers fant at
   bare 9 % rapporterer multiplicitetsjustert resultat og at de fleste oppgitte
   «trial counts» er gjentatte seeds, ikke antall strategier søkt — og at 98 %
   av papers hvis testvindu ikke er kjent post-cutoff mangler enhver
   kronologisk kontroll. Vi har samme struktur: ett 546-events-arkiv, mange
   prompt-varianter, SE ≈ 0,034. Praktisk regel: (1) hver variant = ett trial,
   tell og rapporter antallet uansett utfall; (2) mål A/B på *samme* events og
   rapporter paret ΔΔR² med paret bootstrap — variansen på differansen er langt
   mindre enn 2·SE, så en reell effekt på 0,01–0,02 er påvisbar der en
   uavhengig sammenlikning ikke er det; (3) skriv cutoff-antagelsen for
   Astra/arkivet eksplisitt i hver 3b-rapport. Foley et al. legger til den
   motsatte halen: en vintage-begrenset encoder viser *ingen* premie på
   treningsårene (2013–2026), så arkivet er et brukbart måleinstrument —
   problemet er multiplicitet og cutoff-dokumentasjon, ikke systematisk
   oppblåsing.
   *Tillegg 2026-12-04 (Engelberg m.fl. 2612.05165):* den øvre grensen på
   høyst 12–36 % av neste-dags predikerbarhet er daglig nyhetssentiment.
   Forfatterne sier at den ikke dekker kvartalsprognoser eller de største
   frontier-modellene. Ikke importer den til arkiv-ΔR² på car1. Brinis
   avkastningsresultat står. Cutoff-antagelsen for Astra skal fortsatt
   skrives før armen tolkes. NoLBERT-Mentions 2611.41813, forkastet denne
   uken, kvalifiserer bare Foley på mention-Brier og endrer ikke dette
   kravet.
   *Tillegg 2026-12-15 (bok, López de Prado kap. 7 og 11):* videreført i kø 16
   og 17. Korreksjon av egen metode: når arm B er surprise selv, er ΔR²(B) = 0,
   og ΔR²(A) i utvalget er aldri negativ. Da kan den parede bootstrapen ikke
   krysse 0, og en KI over 0 er ikke bevis. p kommer nå fra partiell F-test
   av armens kolonne, og støygulvet 1/(n − 3) ≈ 0,00044 rapporteres.
13. **Surprise-konveksitet betinget på verdsettelsesusikkerhet (3c — høyest
   forventet ΔR² per innsats)**: benchmarken bruker surprise som én lineær β₂.
   Graeber et al. viser at reaksjonen går via en heterogen multiplikator λ
   (earnings → verdi) som er fallende i verdsettelsesusikkerhet: høy-usikkerhet
   reagerer mindre i snitt men brattere nær null. Implementer som en monoton,
   ikke-lineær transform *oppå* surprise-percentilen: komprimer halene og
   ekspander midten for høy-u-selskaper, nærmest lineært for lav-u. u hentes fra
   opsjonsstats (implied vol vs. implied abs move) og preview-felt (multipler,
   «priset inn», analytikerspredning) via kø 5-ekstraksjonen. Dette er lovlig
   ΔR² fordi residualen ligger i *formen* på surprise-relasjonen, ikke i
   surprise-nivået. Rekkefølge: (1) frosset arkiv-ablasjon etter kø 12-formatet,
   (2) bare hvis positiv: prompt-instruks i 3c. (Graeber/Roth/Sammon/Schesch
   2611.15747, 13. nov.)
   *Tillegg 2026-12-15 (kø 17 + 19 på Q3-arkivet, n = 2275):* 13A passerer den
   statistiske porten: F-test p = 0,0074, Holm 0,015, deflatert 0,985,
   PBO 0,20, samme fortegn 8 av 9 uker. Men fortegnet er **feil**: FM-β₁ har
   snitt −1,42 (Newey-West t −3,5). Selskaper med opsjonsstats reagerer altså
   *slakere* nær medianen og *brattere* mot halene enn den felles lineære
   surprise-relasjonen, ikke omvendt.
   ΔR² er positiv bare fordi målet ignorerer fortegnet. I tillegg er
   vol/abs_move ≈ √(π/2) med sd 0,001: implied move er vol · √(2/π), så u i
   13A er ≈ 0,25 for alle med opsjonsstats og 0 ellers. 13A måler derfor «har
   opsjonsstats» × kurvatur (korrelasjon 0,99999), ikke
   verdsettelsesusikkerhet. 13B feiler porten (Holm 0,056, deflatert 0,92).
   Konsekvens: ingen prompt-instruks i hypotesens retning. En snudd variant
   er post hoc og et nytt trial, og den må testes ut-av-utvalg på
   Q4-arkivet før den vurderes for live.
14. **Referanseklasse i prompten (3c, ICL-prinsippet)**: gi prediksjonskallet
   5–15 historiske referanseeventer (surprise-pct, opsjonsstats, nøkkel-facts,
   realisert car1-pct) og instruer modellen til å *interpolere i referanseklassen*
   framfor å resonnere fritt om selskapet — samme operasjon en tabellmodell gjør
   med kontekst-rader. Flytter rangeringsarbeidet fra selskapsminne til leverte
   data (jf. kø 10) og gir samtidig en naturlig plassering i kvartalets fordeling.
   Krav: radene må være pre-cutoff (vintage-hygiene, kø 12), lite tegnbudsjett,
   og valg av referanse må være deterministisk (samme regel hver gang) — ellers
   blir det støy. (deHaan & Huang 2611.13550, 13. nov.)

15. **Prediksjonsstøy: multi-run-gjennomsnitt + spredningsvakt (3c/F4 — billig,
   risikofri gevinst)**: Wang 2611.19530 viser at to kjøringer av samme modell
   som bare skilte i seed endte 5,2 prosentpoeng fra hverandre i snitt over 91
   kjøringer — støy på beslutningsnivå er stor nok til å dominere «ferdighet».
   Hos oss sitter støyen i regressoren: `predicted_percentile` med additiv støy
   attenuatorer β₁ og senker ΔR² (errors-in-variables), så (a) kjør to kall per
   event med ulik seed **parallelt** og bruk gjennomsnittet — ingen
   latensøkning i 5-min-vinduet, ~2x kostnad som er uvesentlig ved vårt volum;
   vær obs på at preview+facts må formateres én gang og gjenbrukes, ellers
   kaster vi bort tid på dobbel parsing. (b) **Vakten er viktigere enn
   gjennomsnittet:** logg tverrsnitts-spredningen av `predicted_percentile` per
   kvartal (sd, andel i [0,3;0,7], andel utenfor [0,1;0,9]). Kollapser
   spredningen, kollapser ΔR² uansett hvor gode enkeltvurderingene er — og
   gjeldende scorer *floorer* en regressor uten spredning (examples-commit
   501bd31, 5. aug), så det er ikke en teoretisk risiko. Kalibrer terskelen fra
   Q3-arkivprediksjonene våre (mål faktisk sd først, ikke gjett), og varsle når
   rullende 10-events-vindu faller klart under. Forbehold: 5,2 pp er
   avkastningsspredning, ikke persentilspredning — overfør ikke tallet, mål vårt
   eget. Rekkefølge: (b) først (passiv logging, null live-risiko), deretter (a)
   hvis spredningen viser seg ustabil. (Wang 2611.19530, 20. nov.)

*Bok-batch 2026-12-15, kø 16–30. Felles port før live (kø 17,
`trial_ledger_plan.md`): frosset plan og trial før kjøring, Holm-justert
p < 0,05, deflatert sannsynlighet ≥ 0,95, PBO ≤ 0,2 når familien har minst 3
armer, samme FM-fortegn i ≥ 60 % av ukene, cutoff skrevet for LLM-armer.
Live-endring = nytt manuelt kø-punkt og oppdatert `MODEL_CARD.md`.*

16. **Purged k-fold + embargo (3b, Pri 1)**: kryssvalidering der
   testfoldene er sammenhengende i tid, gruppert på `event_id`. Treningsrader
   hvis car1-vindu (4 dager) overlapper testen fjernes, og en embargo på 2
   dager etter testens etikettspenn fjernes også. Treningsmålet regnes fra
   treningsfolden; kvartalsrangen bruker test-car1 og lekker. Gjelder alle
   armer som tilpasses (21B, 26, 29). På Q3 fjerner purge 124–930 rader per
   fold fordi rapportsesongen er tett; flere kvartaler hjelper.
   (López de Prado, AFML kap. 7.) *Bygget: `purged_cv.py`.*
17. **Trial-logg + multiplisitet (3b, Pri 1)**: hver kjøring av et frosset
   trial skrives til `results/trials.jsonl`, uansett utfall. Rapporten
   justerer med Holm (kjørte trials), Bonferroni (alle frosne), deflatert
   sannsynlighet (forventet maks av N null-z) og PBO ved CSCV over 8
   kronologiske blokker med justert ΔR². p fra F-test når arm B er surprise,
   fordi bootstrapen ikke kan krysse 0 der (tillegg kø 12).
   (López de Prado, AFML kap. 11.) *Bygget: `trial_ledger.py`.*
18. **Winsorisering (3b, Pri 1)**: p1/p99 tilpasset på trening og brukt på
   test, per kvartal. Bare på features og på rå car1 som treningsmål, aldri på
   skåringsmålet (rang av rå car1; klipping gir bare bånd i halene). Funn:
   vol/abs_move ∈ [1,247; 1,260], så implied move og implied vol er samme
   feature. (Bali m.fl. kap. 1.) *Bygget: `winsorize.py`.*
19. **Fama-MacBeth per periode (3b, Pri 1)**: OLS av y på surprise og
   prediksjon per ISO-uke (n ≥ 30, små uker slås sammen), snitt over uker med
   FM- og Newey-West-SE, andel uker med samme fortegn. Fortegnet på β₁ er
   hypotesesjekken: konkurransen ignorerer fortegnet på hele prediksjonen,
   ikke på en komponent oppå en annen. Input til kø 30. (Bali m.fl. kap. 6.)
   *Bygget: `fama_macbeth.py`.*
20. **Sentiment-baseline på call facts (3b, Pri 2)**: Loughran–McDonald
   netto-tone på `earnings-call-facts` som én feature, uten tilpasning.
   Forventet svak (kø 4: tone er ikke signalvei); rapporteres som negativ
   kontroll uansett. (Jansen kap. 14.)
   *Tillegg 2026-12-16 (kjørt på alle fem kvartaler):* Ordlisten er laget for
   prosjektet, ikke hentet fra Loughran–McDonald (lisens). Planen ble frosset
   og committet før kjøringen. Resultatet er det motsatte av forventningen:
   - **Alene:** ΔR² 0,011–0,032 og z 4,8–9,2 i hvert kvartal 2025Q4–2026Q4.
     β er positiv og har samme ukefortegn i 80–100 % av ukene. Funnet er
     bekreftet 5 av 5.
   - **Utover arrangørens LLM-baselines:** bare 0–0,004, og ≈ 0 mot de
     sterkeste.

   LLM-ene leser altså tonen selv. Tonen er et ekte signal, men gir liten
   tilleggsverdi for en LLM-agent. Den går inn som feature i 26A.
21. **Topic-features (3b, Pri 2)**: 21A seedede ordandeler for guidance,
   marginer og etterspørsel; 21B LDA tilpasset i purged treningsfold. Krever
   et eget research-miljø med scikit-learn, ikke i `web/` eller `agent/`.
   (Jansen kap. 15.)
   *Tillegg 2026-12-16:* 21A (tone i guidance-setninger) er bekreftet 5 av 5:
   ΔR² 0,006–0,030 og z 3,6–9,6. Den er sterkere enn 20A bare på Q4. 21B (LDA
   → ridge, walk-forward) kjøres med `uv sync --extra ml` i `research/`. Se tillegget til kø 26.
22. **Embeddings og tone-endring (3b, Pri 2)**: 22A cosinusavstand mellom
   facts og preview i samme event, altså hva som skjedde mot hva som var
   ventet. Den finnes allerede i Q3. 22B måler mot samme tickers forrige
   kvartal og trenger minst to arkivkvartaler. Embedding-modellen må være
   vintage-begrenset (Brini, kø 12). SEC-rapporter er parkert, og bare
   leverte materials brukes. (Jansen kap. 16.)
   *Tillegg 2026-12-16 (kjørt, `stacker_live_plan.md` frosset før første
   embedding):* Modellen er `text-embedding-3-small`, og hele arkivet kostet
   rundt 16M tokens (under $1).
   - **Alene er begge svake:** 22A (facts mot preview) gir ΔR² ≤ 0,002, og
     22B (facts mot forrige kvartal) ≤ 0,002.
   - **26B** (26A + embeddings) er bedre i Q1–Q3, men ikke på Q4: ΔΔR² −0,001
     (p 0,59), og gevinsten utover LLM-baselinene er 0,0087 mot 0,0098.

   Etter den frosne regelen brukes embeddings **ikke** live. Det betyr ingen
   ekstra API-avhengighet i 5-minuttersvinduet.
23. **Størrelse og momentum fra preview (3b, Pri 2)**: deterministisk
   uttrekk av markedsverdi og kursutvikling (YTD, 3 og 12 mnd) fra
   preview-teksten, uten ekstern datakilde. Ranger, winsoriser (kø 18).
   Manglende verdier settes til midten med en indikator. Dekningen er bare
   events med preview. (Jansen kap. 4; Bali m.fl. kap. 11.)
   *Tillegg 2026-12-15 (kjørt, Q3, n = 2275):* Planen ble frosset og committet
   før kjøringen. Fritekst om kursutvikling hittil i år (YTD) finnes bare i 268
   av 1365 previews. Momentum måles derfor som posisjon i 52-ukersintervallet
   (George og Hwang). Dekning: markedsverdi 1151, posisjon 926.
   - **23A (1 − størrelsesrang):** ΔR² = 0,0053, F-test p = 0,0003, Holm
     0,0013. Fortegnet er motsatt av hypotesen: store selskaper fikk høyere
     car1-rang. β er dessuten ustabil (samme ukefortegn i 44 %, positiv 2 av 8
     store rapportdager), og PBO er 0,40.
     Forklaring: car1 = r_i − r_m er bare markedsjustert, så rangen bærer
     dagens forskjell mellom små og store selskaper. Den kan ikke kjennes på
     forhånd.
   - **23B (52-ukersposisjon):** riktig fortegn (t +2,19, 6 av 8 dager), men
     Holm 0,086. Den feiler.

   Begge er parkert. En snudd 23A er et nytt trial, og må sjekkes ut-av-utvalg
   på Q4 før den tolkes. Fem kjørte trials gjør at 13A nå feiler den
   deflaterte terskelen (0,910).
   *Tillegg 2026-12-16 (ut-av-utvalg på Q4):* Arkivet har fem kvartaler,
   2025Q4–2026Q4. Bare Q3 og Q4 har preview og opsjonsstats, og Q4-previewene
   er point-in-time. `oos_q4_plan.md` ble frosset og committet før kjøringen.
   Q4 har n = 2828 og er ikke forseglet.
   - **23A er bekreftet:** ΔR² = 0,0117, z = 6,0, Holm ≈ 0, PBO 0,16, samme
     ukefortegn 89 %. Fortegnet er det samme som på Q3: store selskaper får
     høyere car1-rang.
   - **Effekten er stabil på tvers av kvartaler:** minste tredjedel har
     snittrang 0,456 (Q3: 0,455) og median 0,40. Største tredjedel har 0,529
     (Q3: 0,530).
   - **LLM-ene tar mesteparten:** utover hver av arrangørens LLM-baselines
     tilfører størrelse ≈ 0 på Q3 og 0,001–0,003 på Q4.
   - **Resten er ikke bekreftet:** 13A (Holm 0,41), 13B (0,60), 24A (1,0) og
     23B (1,0).

   Live-veien er kø 31: en liten deterministisk tilt etter LLM-snittet, først i
   Q1 2027, og bare med brukerens godkjenning og oppdatert modellkort.

31. **Størrelses-tilt i 3c (fra bekreftet 23A, live_infra, manuell)**:
   p' = klipp(p + w · (størrelsesrang − 0,5), 0, 1) etter LLM-snittet.
   Størrelsesrangen er markedsverdi fra preview mot en fast fordeling fra
   tidligere kvartalers previews. Den frosne prosedyren (`size_tilt_plan.md`)
   valgte w = 0,06 på Q3-baselines, med gevinst +0,0002. Ut av utvalget på Q4
   ga samme w +0,0013. Forventet live-effekt er rundt +0,001 ΔR²: lav risiko og
   liten gevinst. Endringen er implementert i `agent/` med
   `SIZE_TILT_WEIGHT` (0 slår av), og modellkortet er oppdatert
   (`validate_card.py`: 0 feil). Den ligger i PR #14 og er ikke merget, fordi
   merge deployer. Kortet må publiseres på nytt etter merge.

32. **Stacker oppå LLM i 3c (fra bekreftet 26A/29A, live_infra, manuell)**:
   Kandidat til å erstatte kø 31. Gevinsten utover LLM-baselines (+0,007–0,012)
   er rundt ti ganger størrelses-tilten.

   Live krever:
   - modellartefakter (LightGBM, LDA og ordlister) i Modal-imaget;
   - at featurene beregnes i 5-minuttersvinduet, uten surprise-rang, som ikke
     finnes i live-bundlen (MDA bare +0,003);
   - en blandevekt mellom LLM og stacker, valgt etter frosset prosedyre på
     Q3-baselines og validert på Q4, slik som i kø 31;
   - ny klassifisering i modellkortet (`historically trained ML`,
     `weighted / learned ensemble`).

   Neste steg er å fryse den prosedyren.
   *Tillegg 2026-12-16:* Prosedyren er frosset og kjørt.
   - **26L** (live-features uten surprise-rang) har ΔR² 0,005 / 0,007 / 0,014
     / 0,039 på Q1–Q4.
   - **Blandevekten** er w = 0,1, valgt på Q3-baselines (+0,0004). Ut av
     utvalget på Q4 gir den +0,0050, omtrent 10 % av egen ΔR².
   - **Modellen** er trent på alle fem kvartaler (n = 11 255). Agentens
     features er identiske med forskningskoden (0 avvik på 2828 events), og
     scoren avviker med høyst 5e-9.
   - **Modellkortet** er oppdatert (`Hybrid`, `boosted trees`,
     `historically trained ML`) og gir 0 feil i validatoren.

   Endringen ligger i PR #16. Den erstatter kø 31 (PR #14), så bare én av
   dem skal merges. Merge deployer.
24. **Implied move-skalering (3b, Pri 2)**: 24A er
   (s − 0,5) · rang(implied abs move), en ikke-lineær interaksjon som den
   lineære benchmarken ikke har. Kursutslaget opsjonsmarkedet priser inn,
   avgjør hvor langt ut i halen en overraskelse havner. Vol og move er samme
   feature. Dette fortsetter kø 2 og 13 og er billigst av Pri 2, fordi dataene
   allerede ligger i arkivet. (Natenberg kap. 7 og 19.)
   *Tillegg 2026-12-15 (kjørt, Q3, n = 2275):* 24A ble frosset og registrert
   før kjøring, og `FROZEN_TRIALS` har nå 6 trials. Resultatet:
   - ΔR² = 0,00014, som er under støygulvet på 0,00044.
   - F-test p = 0,56.
   - PBO 0,40 over fire armer.
   - Riktig fortegn (FM-β₁ > 0) i 6 av 9 uker.

   Det er et **nullresultat**, og 24A feiler porten. Punktet er parkert til
   flere kvartaler finnes. Med tre kjørte trials har 13A Holm-p 0,022 og
   består fortsatt statistisk, men fortegnet er fortsatt motsatt av
   hypotesen.
25. **Narrativ endring (3b, Pri 3)**: en LLM klassifiserer om facts bryter,
   endrer eller bekrefter preview-tesen, og angir retning. Offline kjøres den
   bare på events med preview, med en billig modell og et kostnadsestimat
   først. Cutoff er ukjent, så antagelsen skrives før tolkning. Live blir den
   et strukturert felt i eksisterende prompt, ikke et ekstra kall
   (5-minuttersvinduet). (Damodaran kap. 8–9.)
   *Tillegg 2026-12-16:* **Forkastet** før kjøring. Engangskostnaden er
   liten (~4 300 kall, ~$2–13), men forventet gevinst utover LLM-en er
   0–0,003 ΔR². Kø 22 (embeddings, samme sammenligning facts↔preview) ga
   ingen gevinst utover stackeren på Q4, og LLM-en gjør allerede
   sammenligningen (kø 3). Et nytt trial ville også hevet terskelen for
   resten av loggen, og cutoff-risikoen gjør at bare Q4 kunne telle.
26. **LightGBM-stacker (3b, Pri 3)**: målet er winsorisert car1
   residualisert mot surprise-rang, regnet i treningsfolden. Features er
   opsjonsstats, kø 20–25 og kø 5-feltene. Hyperparametrene velges med nøstet
   purged CV. Live krever modellartefakt og `lightgbm` i Modal-imaget, et nytt
   `live_infra`-punkt og oppdatert `MODEL_CARD.md`. (Jansen kap. 12.)
   *Tillegg 2026-12-16 (walk-forward, `ml_models_plan.md` frosset og committet
   før kjøring):* Modellen trenes på alle tidligere kvartaler og testes på
   neste. Målet er kvartalsrang minus surprise-fit.

   26A har ΔR² 0,005 (Q1), 0,009 (Q2), 0,018 (Q3) og **0,041 (Q4, z 11,5)**.
   Den består porten på Q4 og har Holm < 0,05 i Q1–Q3, så den er
   **bekreftet**.

   Utover hver av arrangørens LLM-baselines på Q4 tilfører 26A **+0,0065 til
   +0,0124** (t 4,8–6,4), også mot den sterkeste (egen ΔR² 0,118). Det er det
   eneste funnet i batchen med klar tilleggsverdi for en LLM-agent. Effekten
   er størst når preview- og opsjonsfeatures finnes (Q3–Q4); i Q1–Q2 er den
   ≈ 0 utover LLM. Live-veien er kø 32.
27. **Feature importance (3b, Pri 3)**: MDA (permutasjon på purged OOF),
   SFI og klynget MDA mot substitusjonseffekter, SHAP for kø 26. Frosset
   regel: features med MDA ≤ 0 i flertallet av foldene fjernes før neste
   trial. (López de Prado kap. 8.)
   *Tillegg 2026-12-16 (26A på Q4, `results/feature_importance_2026Q4.md`):*
   Klynget MDA:
   - tone: +0,037
   - LDA-temaer: +0,016
   - størrelse/momentum: +0,014
   - opsjoner: +0,004
   - surprise-form: +0,004
   - temaandeler: ≈ 0

   SHAP gir samme rekkefølge. MDA ≤ 0 (kandidater til fjerning før neste
   trial): guidance- og demand-andel, antall facts, skew og ett LDA-tema.
28. **Forklaring per prediksjon (F4, Pri 3)**: SHAP topp-3 + LLM-`reason`
   logges per event ved siden av spredningsloggen (kø 15). Passer
   «explaining» i konkurransenavnet; påvirker ikke prediksjonen.
   (Dixon m.fl. kap. 5.)
   *Tillegg 2026-12-16:* Offline er SHAP topp-3 skrevet for alle 2828
   Q4-events (`results/explanations/`, gitignorert). Live-logging venter på kø 32.
29. **Usikkerhet (3b, Pri 4)**: 29A er konjugert bayesiansk lineær regresjon
   og 29B en gaussisk prosess. Begge gir prediktiv sd per event, som brukes
   til krymping mot 0,5. Intervaller teller ikke i ΔR², men krymping som
   varierer fra event til event endrer rangeringen. Resultatet sammenlignes
   med 0,30-regelen i `combine_samples`. (Dixon m.fl. kap. 3.)
   *Tillegg 2026-12-16:* 29A (bayesiansk ridge) er **bekreftet**: ΔR² 0,013,
   0,010, 0,036 og 0,039 (Q4, z 11,2). Utover LLM-baselines tilfører den
   +0,004–0,009.

   Men usikkerheten bidrar ikke. Den prediktive sd er nær konstant (cv
   0,001), fordi støyleddet dominerer ved n ≈ 8000. Derfor er rang(snitt/sd)
   lik rang(snitt) (diagnose: ΔΔR² 0,0000), og verdien i 29A er den lineære
   modellen.

   29B (GP) kollapset til konstant prediksjon fordi kjernen endte på ren
   støy, og fikk ΔR² 0. Krymping per event krever en modell for varians
   eller kvantiler; det er et nytt trial.
30. **Edge-decay-monitor (F4, Pri 4)**: rullerende ukentlig FM-ΔR² og β₁
   (kø 19) over kvartaler, leaderboard-CSV og egne prediksjoner når
   utfallene kommer. Varsel når rullerende KI dekker 0 i k vinduer på rad.
   Krever logg event_id → prediksjon. (Pedersen kap. 6 og 10.)
   *Tillegg 2026-12-16:* `edge_decay.py` følger arrangørens LLM-baselines.
   Gemini og OpenAI finnes i alle fem kvartaler, og de er stedfortreder for
   vår egen LLM. Den første frosne regelen (4 uker, 3 på rad) slo alarm for
   nesten alle baselinene og ga 96 % falsk alarm i en placebo uten fall. Den
   er derfor åpent erstattet med 13 uker og 2 på rad, som gir 5 % falsk alarm.

   Med ny regel er det ingen alarm. ΔR² per kvartal er stabil til økende:
   Gemini 0,048 → 0,058 → 0,058 → 0,090 → 0,071, og OpenAI 0,023 → 0,058 →
   0,047 → 0,056 → 0,051. Egen leaderboard-ΔR² gikk fra 0,046 til 0,052.
   For å overvåke vår egen agent må egne prediksjoner kobles til utfall.
   Spredningsloggen i Modal har dem, men Modal-tokenet mangler lokalt.

33. **Større modell: GPT-6 Astra i stedet for Luna (3c, live_infra, manuell)**:
   Arrangørens baselines på 2026Q4 viser Astra (xhigh) 0,140 mot Luna (xhigh) 0,113 med
   samme input (+0,027), og Gemini 4 Argon (high) 0,143. Test: replay-armen
   `research/replay_arms/astra-xhigh.json` mot `live.json` på de samme 200 Q4-eventene, parvis
   med `em_research.replay_score`. Kravet er å slå dagens agent med klart mer enn støygulvet
   (~0,014). **Kostnad:** Astra xhigh kostet $126,93 per 1 000 events i Q3-lift-eksperimentet
   (Luna max $2,57), altså rundt $50 for replay-testen med to samples, og rundt $380–760 per
   kvartal live (ett eller to samples). Krever brukerens godkjenning før testen kjøres, og
   MODEL_CARD-oppdatering før deploy. Gemini 4 Argon krever eget endepunkt og egen nøkkel og
   testes bare hvis Astra ikke holder.
   *Tillegg 2026-12-16:* **Avvist** av brukeren; vi blir på GPT-6 Luna. Ingen replay-test kjørt.
34. **Hel preview uten komprimering (3c, live_prompt, manuell)**: Arrangørens baselines sender
   previewen ordrett; vi komprimerer den til 8 000 tegn med seksjonsbudsjetter. Test:
   `research/replay_arms/full-preview.json` (`preview_max_chars` 200 000) mot `live.json`.
   Forventet effekt er liten, og testen er billig (~$2), så den kjøres sammen med kø 33.
   *Tillegg 2026-12-16 (plan frosset før hver kjøring, `plans/full_preview_plan.md`):* kø 33 ble
   avvist (vi blir på Luna), så kø 34 ble kjørt alene. 34A på 193 events ga +0,019 og +0,013
   mot de to live-kjøringene, men under regelen (0,014 og intervall over 0). En ny, uavhengig
   bekreftelse (34B) på 386 andre Q4-events ga **−0,006 [−0,017, +0,004]**. Utslaget var støy.
   **Parkert**; komprimeringen beholdes. På de nye eventene ga dagens agent 0,091 mot 0,090 for
   arrangørens Luna+preview-baseline, så den ligger fortsatt på nivå med den.
35. **Les de offentlige modellkortene til topp 30 (3b, offline_analysis, manuell)**: 26 av
   topp 30 har publisert modellkort. De vises bare i nettleseren, så de må leses manuelt eller
   med nettleser og legges i en CSV (rang + taksonomifelt: approach, models, learning,
   architecture, prediction). `python -m em_research.competitors --cards <csv>` gir
   fordelingen per plassering (topp 10, 11–30, 31–100, 101+). Ingen personnavn eller
   personlenker lagres.

36. **Selskapshistorikk i stackeren (3b → 3c, offline_analysis først)**: Den vanligste idéen blant
   topp 30 (14 av 26). Features per ticker fra tidligere kvartaler i arkivet: forrige kvartals
   reaksjon (car1-rang), forrige earnings surprise, snitt av tidligere reaksjoner og antall tidligere
   events. Bare utfall fra før eventets kvartal brukes, så det er ingen lekkasje, og de er fra før
   kunnskaps-cutoff. Test: walk-forward per kvartal som 26L, med og uten historikk-features, parvis
   ΔΔR² og samme port (Holm, PBO, FM-fortegn). Plan fryses før kjøring. Gratis (ingen LLM-kall).
   Live krever en historikktabell per ticker i stacker-modellen, oppdatert når nye arkiv forsegles.
   *Tillegg 2026-12-17 (plan frosset før kjøring):* **36A godkjent.** Walk-forward mot 26L:
   ΔΔR² +0,0078 (Q2), +0,0096 (Q3), +0,0099 (Q4), Holm 0,028, Q4-intervall [+0,0015, +0,0188].
   Q1 er 0 fordi treningskvartalet (2025Q4) ikke har tidligere kvartaler. Stackerens Q4-ΔR² går
   fra 0,039 til 0,049. Neste: live-PR.
37. **Strukturert scorecard + regresjon (3c, manuell)**: 5 av 26 lar LLM-en fylle ut faste felt
   (f.eks. guidance, marginer, overraskelse mot preview) som en regresjon mapper til percentil, i
   stedet for et direkte tall. Krever ny prompt og en replay på arkivet for å lage treningsdata
   (LLM-kall), så den vurderes etter kø 36.
38. **Modellfamilie: Claude eller Gemini (3c, live_infra, manuell)**: Claude hos 6 av 8 i topp 10,
   ingen med GPT som hovedmodell. Krever brukerens valg av modell, egen API-nøkkel og et
   kostnadsestimat; testes med replay-runneren (ny arm) bare etter brukerens godkjenning.
   Brukeren har valgt å bli på GPT-6 Luna inntil videre.
   *Tillegg 2026-12-19 (plan frosset før kjøring, `plans/claude_switch_plan.md`, $10-versjonen):*
   Brukeren valgte å bytte til Claude. **38A bestått.** Claude Opus 5.5 (effort high, ett kall per
   event) mot Luna (xhigh, to kall) på de samme 192 bekreftelses-eventene: ΔR² 0,149 mot 0,130,
   ΔΔR² **+0,019 [−0,011, +0,050]** (p 0,11), over grensen −0,014. Ikke signifikant bedre, men
   ikke dårligere, og med halvparten så mange kall. Submitted-tallet (`p_final`) +0,018
   [−0,014, +0,051]. Tid: maks 18,7 s (Luna 36,9 s), median 5 s (Luna 12 s). 0 av 200 utenfor
   LLM-veien (Luna 0). Kostnad målt fra `usage`: $0,033 per event (ca. 5 950 input- og
   440 output-tokens), $6,52 for 200 eventer pluss $0,16 smoke. Ingen refusals eller fallback.
   Det er omtrent 10 ganger Lunas kostnad per event. Arrangørens beste baseline på de samme
   eventene (Luna + preview) har 0,135. Neste: live-PR (`LLM_PROVIDER=anthropic`) og MODEL_CARD.
   *Tillegg 2026-12-19:* **Live.** Brukeren godtok ett kall per event (~$95 per kvartal). Claude er
   standard i koden, nøkkelen ligger i Modal-secreten `em-anthropic`. Beredskapssjekk: VERDICT OK.
   **Ferdig:** merget (#37), deployet, modellkortet publisert i portalen og utgiftsgrense satt.
39. **Q1 2027: bekreft påmelding før 10. jan (F4, docs, manuell)**: Q1-reglene (sist oppdatert
   29. des 2026) stenger registreringen 10. jan 2027 kl. 23:59 CT; scoring 11. jan–26. mars 2027.
   Reglene sier ikke om Q4-submissionen følger med. Brukeren sjekker i portalen at submissionen er
   koblet til Q1 og at modellkortet (Claude Opus 5.5 + stacker) fortsatt stemmer. Ingen kodeendring.
   (Plattform-funn 2027-01-01, W53.)

## Plattform-endringer

- 2027-01-01 — ukentlig web-sjekk (hjemmeside, bloggside, contest rules for Q1 2027
  og Q4 2026, FAQ og leaderboard lest, de fleste som lagrede kopier fra 31. des–1. jan;
  GitHub-org og Substack ikke ferskt sjekket):
  - **Contest rules: Q1 2027 publisert, sist oppdatert 29. des 2026.** Registreringen
    stenger **10. jan 2027 kl. 23:59 CT**. Scoringperioden er **11. jan–26. mars 2027**.
    Scorer-pinnen er fortsatt `501bd31`. Premiepotten er fortsatt $7 500. For å delta må
    man opprette eller bli med i en submission og koble den til plattformen. Reglene sier
    ikke om en Q4-submission følger med automatisk. Resten er likt Q4-reglene: per-event
    `knowledge_cutoff` styrer, forbud mot henting, prompter, eksterne søk og manuell
    research etter cutoff, mulig AI-revisjon, modellkort kreves for premie og må
    oppdateres ved vesentlig metodeendring, og opptil fem submissions per person. «Earlier
    quarters» lister nå Q4 2026 og Q3 2026. **Handling: kø 39** (bekreft påmelding og
    modellkort i portalen før 10. jan).
  - **Hjemmeside:** «Live» og «Q1 scoring runs January 11 through March 26». Ingen
    vinnerliste for Q4.
  - **Leaderboard:** viser ingen Q4-resultater eller verifiserte vinnere i lagret kopi
    (bare «Loading leaderboard…»). Reglene sier at vinnerne legges ut etter verifisering.
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep), nå
    tretten og en halv uke gammel. **Ingen nye modell-benchmarks.**
  - **FAQ:** uendret. Ingen Q1-detaljer.
  - **GitHub-org: ikke ferskt sjekket.** `gh api` er begrenset til vårt eget repo i
    denne sesjonen. Scorer-pinnen i reglene er uendret.
  - **Substack:** ikke nådd (ingen søketreff, og direkte henting krevde godkjenning).

- 2026-12-25 — ukentlig web-sjekk (bloggside, hjemmeside, docs og contest rules
  lest; Substack-RSS lest; GitHub-org ikke ferskt sjekket):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep),
    nå tolv og en halv uke gammel. **Ingen nye modell-benchmarks.**
  - **Hjemmeside:** sier fortsatt «Live» og «Q4 scoring runs October 12 through
    December 15», ti dager etter at vinduet lukket. Ingen vinnerliste og intet
    neste kvartal annonsert.
    Premiepotten er $7 500 ($2 500, $2 000, $1 500, $1 000, $500).
  - **Contest rules:** sist oppdatert 29. sep 2026. Scorer-pinnen er fortsatt
    `501bd31`. Scoringperioden er 12. okt–15. des 2026. Model card kreves for
    premie. Vinnerlisten legges på leaderboarden etter verifisering; potensielle
    vinnere får e-post og har 10 dager på å svare. Ingen dato er gitt. Ingen
    Q1-regler; bare Q3 2026 står under «Earlier quarters». Docs-siden har heller
    ikke noe om Q1 2027.
  - **GitHub-org: ikke ferskt sjekket.** `gh api` mot `explaining-markets/*` er
    avvist i denne sesjonen (repoet er ikke lagt til den planlagte oppgaven), og
    org-siden kom bare som en lagret kopi fra 24. okt. Den viser de samme 6
    repoene og datoene som 2026-12-18.
  - **Substack:** RSS svarer. Kanalen har ingen poster.
  - **Ikke notert før:** Optiver kunngjorde partnerskap med Explaining Markets
    31. jul 2026 (optiver.com/insights/news). Kunngjøringen sier ingenting om
    kvartaler, datoer eller premier.
  - **Ingen platform-endring å handle på.**

- 2026-12-18 — ukentlig web-sjekk (bloggside, hjemmeside, earnings-previews-posten
  og contest rules lest i fulltekst; GitHub API mot orgens 6 repos; Substack-RSS
  svarer):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep)
    — nå elleve og en halv uke gammel. Posten sier fortsatt at surprise
    forklarer om lag 10 %, at call facts løfter forklaringen til 21–23 %, og
    indeksen sier at Astra forklarer mer enn 30 %. **Ingen nye
    modell-benchmarks.**
  - **Hjemmeside:** sier fortsatt «Q4 scoring runs October 12 through December
    15» og «Live». Vinduet lukket 15. des, tre dager før denne sjekken. Siden
    annonserer ikke et neste kvartal.
  - **Contest rules:** sist oppdatert 29. sep 2026. Scorer-pinnen er fortsatt
    `501bd31`. Scoringperioden er 12. okt–15. des 2026. Model card kreves
    fortsatt for premie, og en submission uten kort kan fortsatt stå på
    leaderboarden. Ingen Q1-regler.
  - **GitHub-org: uendret, 6 repos, ingen nye commits.** `examples` 450204f
    (10. okt), `starter-modal` 12434cd og `starter-railway` b8f708b (30. sep),
    `baseline-earnings-summary` a118c46 (30. sep), `model-card-skill` 2361c76
    (21. sep), `.github` 3f8be96 (6. jul). Ingen SDK- eller materials-endring
    som berører 2c/3c.
  - **Substack:** RSS svarer 200. Kanalen har ingen poster.
  - **Ingen platform-endring å handle på.** Kø 9 står som publisert 15. des.
    Fristen er passert.

- 2026-12-11 — ukentlig web-sjekk (bloggside, hjemmeside og contest rules lest
  i fulltekst; GitHub API mot orgens 6 repos; Substack-RSS svarer):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep)
    — nå ti og en halv uke gammel. Live-vinduet (12. okt–15. des) har 4 dager
    igjen. Hjemmesiden gjentar «Q4 scoring runs October 12 through December
    15». Bloggposten gjengir samme R²-tabell som før: surprise 0,099, call
    facts 0,208–0,231, preview løfter alle GPT-6-modellene, og Astra
    forklarer mer enn 30 %.
    **Ingen nye modell-benchmarks → OPENAI_MODEL=gpt-6-astra står.**
  - **Contest rules:** sist oppdatert 29. sep 2026. Scorer-pinnen er fortsatt
    `501bd31`. Model card kreves for premie, og en submission uten kort kan
    fortsatt stå på leaderboarden.
  - **GitHub-org: uendret, 6 repos, ingen nye commits.** `examples` topp er
    fortsatt 450204f (10. okt, PR #7 options-market-data). `starter-modal`
    12434cd og `starter-railway` b8f708b (30. sep), `baseline-earnings-summary`
    a118c46 (30. sep), `model-card-skill` 2361c76 (21. sep, v1.0.0), `.github`
    3f8be96 (6. jul). Ingen SDK- eller materials-endring som berører 2c/3c.
  - **Substack:** RSS svarer 200. Kanalen har ingen poster.
  - **Ingen platform-endring å handle på.** Tidskritisk gjenstående er kø 9
    (model card, frist 15. des) — 4 dager. Utkastet ligger i repoet;
    publisering i portalen er fortsatt det reglene krever, og køen har den
    ikke registrert som gjort.

- 2026-12-04 — ukentlig web-sjekk (bloggside, hjemmeside og contest rules lest
  i fulltekst; GitHub API mot orgens 6 repos; Substack-RSS svarer):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep)
    — nå ni og en halv uke gammel. Live-vinduet (12. okt–15. des) har 11 dager
    igjen. Hjemmesiden gjentar «Q4 scoring runs October 12 through December
    15». Bloggposten gjengir samme R²-tabell som før: surprise om lag 10 %,
    call facts 21–23 %, preview løfter alle GPT-6-modellene, Astra mer enn
    30 %. **Ingen nye modell-benchmarks → OPENAI_MODEL=gpt-6-astra står.**
  - **Contest rules:** sist oppdatert 29. sep 2026. Scorer-pinnen er fortsatt
    `501bd31`. Model card kreves for premie, og en submission uten kort kan
    fortsatt stå på leaderboarden.
  - **GitHub-org: uendret, 6 repos, ingen nye commits.** `examples` topp er
    fortsatt 450204f (10. okt, PR #7 options-market-data). `starter-modal`
    12434cd og `starter-railway` b8f708b (30. sep), `baseline-earnings-summary`
    a118c46 (30. sep), `model-card-skill` 2361c76 (21. sep, v1.0.0), `.github`
    3f8be96 (6. jul). Ingen SDK- eller materials-endring som berører 2c/3c.
  - **Substack:** RSS svarer 200. Kanalen har ingen poster.
  - **Ingen platform-endring å handle på.** Tidskritisk gjenstående er kø 9
    (model card, frist 15. des) — 11 dager. Utkastet ligger i repoet og er
    ikke publisert i portalen.

- 2026-11-27 — ukentlig web-sjekk (bloggside og hjemmeside lest i fulltekst;
  GitHub API mot orgens 6 repos; contest rules lest i fulltekst; Substack-RSS
  svarer):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep)
    — nå 8,5 uker gammel. Live-vinduet (12. okt–15. des) har 18 dager igjen.
    Hjemmesiden gjentar «Q4 scoring runs October 12 through December 15».
    Blogg-søket gjengir samme påstand som før: surprise forklarer om lag 10 %,
    og GPT-6 Astra mer enn 30 % med preview. **Ingen nye modell-benchmarks →
    OPENAI_MODEL=gpt-6-astra står.**
  - **GitHub-org: uendret, 6 repos, ingen nye commits siden 25. nov.**
    `examples` topp er fortsatt 450204f (10. okt, PR #7 options-market-data).
    `starter-modal` 12434cd og `starter-railway` b8f708b (30. sep),
    `baseline-earnings-summary` a118c46 (30. sep), `model-card-skill` 2361c76
    (21. sep, v1.0.0), `.github` 3f8be96 (6. jul). Ingen SDK- eller
    materials-endring som berører 2c/3c.
  - **Contest rules:** sist oppdatert 29. sep. Scoringperioden er fortsatt
    12. okt–15. des, og reglene peker fortsatt på den frosne scorer-commiten
    `501bd31`. Model card er fortsatt vilkår for premie, ikke for
    leaderboard-deltakelse. Kø 9 står, frist 15. des — 18 dager.
  - **Substack:** RSS-feeden svarer 200. Kanalen har null poster.
  - **Ingen platform-endring å handle på.**

- 2026-11-25 — ukentlig web-sjekk (bloggside og hjemmeside lest i fulltekst;
  GitHub API mot orgens 6 repos; Substack-RSS svarer):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026» (29. sep)
    — nå 8 uker gammel. Live-vinduet (12. okt–15. des) har 20 dager igjen.
    Hjemmesiden gjentar «Q4 scoring runs October 12 through December 15».
    Blogg-søket gjengir samme påstand som før: surprise forklarer om lag 10 %,
    og GPT-6 Astra mer enn 30 % med preview. **Ingen nye modell-benchmarks →
    OPENAI_MODEL=gpt-6-astra står.**
  - **GitHub-org: uendret, 6 repos, ingen nye commits siden 20. nov.**
    `examples` topp er fortsatt 450204f (10. okt, PR #7 options-market-data).
    `starter-modal` 12434cd og `starter-railway` b8f708b (30. sep),
    `baseline-earnings-summary` a118c46 (30. sep), `model-card-skill` 2361c76
    (21. sep, v1.0.0), `.github` 3f8be96 (6. jul). Ingen SDK- eller
    materials-endring som berører 2c/3c. Contest rules peker fortsatt på den
    frosne scorer-commiten `501bd31`.
  - **Substack:** RSS-feeden svarer nå (tidligere avvist som XML i cron-crawleren)
    men kanalen har null poster, og forsiden viser heller ingen. Ingenting å
    lese.
  - **Ingen platform-endring å handle på.** Tidskritisk gjenstående er fortsatt
    kø 9 (model card, frist 15. des) — 20 dager.

- 2026-11-20 — ukentlig web-sjekk (web_search mot blogg/leaderboard; web_extract
  OK mot arxiv.org og github.com/orgs, fortsatt bare søkesnutter mot
  explainingmarkets.ai):
  - **Blogg: ingen nye poster.** Fortsatt «New data for Q4 2026» (29. sep) —
    nå 7,5 uke gammel, midt i live-vinduet (12. okt–15. des, som er ~4 uker fra
    å stenge). Søkesnuttene gjengir R²-tabellen uendret (surprise ~10 %;
    facts 21–23 %; «every model does clearly better» med preview; Astra xhigh
    >30 %; Luna 24 % medium → 29 % max). **Ingen nye modell-benchmarks →
    OPENAI_MODEL=gpt-6-astra står.**
  - **GitHub-org: uendret, 6 repos, ingen nye commits.** `examples` sist pushet
    10. okt (PR #7 options-market-data), `starter-modal` 30. sep,
    `starter-railway`/`baseline-earnings-summary` 30. sep, `model-card-skill`
    21. sep. Commit-historikken i `examples` er identisk med forrige ukes
    lesning (topp: 450204f 10. okt). Ingen SDK-/materials-endringer som berører
    2c/3c.
  - Tredjepart (quantide.cn, uendret artikkel): bekrefter på nytt at preview- og
    opsjonsstats-feltene er **valgfrie** og må ha graceful fallback, og at
    <50 % av Q3-events hadde opsjonsstats. Deres formulering «still 70 % of the
    variance unexplained» er utledet fra arrangørens 30 %-tallet, ikke et nytt
    måltall — ikke legg vekt på den.
  - **Ingen platform-endring å handle på denne uken.** Eneste tidskritiske
    gjenstående: kø 9 (model card, frist 15. des) — under 4 uker igjen.

- 2026-11-13 — ukentlig web-sjekk (web_search mot blogg/leaderboard; web_extract
  OK mot github.com, fortsatt kun søkesnutter mot explainingmarkets.ai):
  - **Blogg: ingen nye poster.** Fortsatt «New data for Q4 2026» (29. sep) —
    nå 6,5 uker gammel, midt i live-vinduet (12. okt–15. des). Søkesnuttene
    gjengir R²-tabellen uendret (surprise ~10 %; facts 21–23 %; «every model
    does clearly better» med preview; Astra xhigh >30 %; Luna 24 % medium →
    29 % max for under \$3/1000). **Ingen nye modell-benchmarks →
    OPENAI_MODEL=gpt-6-astra står.**
  - **GitHub-org: uendret, 6 repos** (starter-modal, examples,
    starter-railway, baseline-earnings-summary, .github, model-card-skill).
    examples sist pushet 10. okt (PR #7 `options-market-data`: notebook for
    opsjonsmarkedsdata + implied-move-rescaling-helper); starter-modal og
    starter-railway 30. sep; model-card-skill 21. sep. Ingen SDK-/materials-
    endringer som berører 2c/3c.
  - **Nye scoring-detaljer fra `examples`-commit-historikken (bradfordlynch,
    aug 2026 — ikke tidligere logget):** 4. aug «Gate scoring credit on the sign
    of the prediction coefficient», 5. aug «Drop the sign gate and floor a
    no-spread prediction regressor». Gjeldende offentlige scorer har altså
    **ingen fortegns-gate** — kreditten er ren ΔR² — og en prediksjon uten
    spredning er eksplisitt *flooret*, ikke bare implisitt null. Bekrefter
    NOTES §3.1–§3.2: kun monotone rangeringsforskjeller teller, fortegn/skala
    er likegyldig. Praktisk konsekvens for kø 13: en monoton transform av
    surprise-percentilen kan implementeres uten orienteringshensyn.
  - Leaderboard/hjemmeside: uendret struktur (2026Q4, own/common sample);
    «Q4 scoring runs October 12 through December 15» bekreftet på nytt.

- 2026-11-06 — ukentlig web-sjekk (web_search + web_extract mot GitHub OK;
  explainingmarkets.ai kun søkesnutter, substack-feed avvises av backend
  med CRAWL_UNEXPECTED_CONTENT_TYPE = XML):
  - **Blogg: ingen nye poster.** Fortsatt kun «New data for Q4 2026»
    (29. sep) — den er nå 5 uker gammel, og vi er midt i live-vinduet
    (12. okt–15. des). Ingen nye modell-benchmarks → **OPENAI_MODEL=
    gpt-6-astra står**. Søkesnuttene gjengir R²-tabellen uendret
    (Luna 0,218–0,222 uten preview / 0,245–0,288 med; Sol 0,208–0,223 /
    0,281–0,305; Astra 0,230–0,231 / 0,309–0,312; surprise alene 0,099),
    og formuleringen «Astra xhigh explains more than 30%» er bekreftet.
  - **GitHub-org: uendret, 6 repos.** examples sist pushet 10. okt;
    starter-modal, starter-railway og baseline-earnings-summary 29.–30. sep;
    model-card-skill 21. sep; .github 6. jul. Ingen SDK-/materials-endringer
    som berører 2c/3c denne uken.
  - **Nye kilder oppdaget i org-README (legges til overvåkingen):**
    nyhetsbrev på explainingmarkets.substack.com og X-konto
    @explainingmrkts — arrangøren sier at kvartalsresultater,
    SDK-releaser og kunngjøringer går der. Cron kan ikke lese
    Substack-feeden (XML avvises), så ved mistanke om ny post må Kevin
    hente fulltekst interaktivt; X er heller ikke lesbart herfra.
  - **Verifisert detalj:** org-README lenker arbeidsartikkelen til
    SSRN abstract_id **6474601** — samme papir som NOTES.md §1 omtaler,
    nå med direkte ID (nyttig for fulltekstlesing av
    metodeavsnittet/scoring-validering).
  - Presse-/tredjepartssøk ga ingen nye tekniske detaljer utover NOTES.md.

- 2026-10-23 — ukentlig web-sjekk (web_search; explainingmarkets.ai
  fortsatt kun søkesnutter i cron — GitHub fungerte via web_extract):
  - Blogg: ingen nye poster (siste fortsatt «earnings-previews»,
    29. sep). Hjemmesiden bekrefter Q4-scoring 12. okt–15. des — vi er
    inne i live-vinduet. Ingen nye modell-benchmarks → OPENAI_MODEL=
    gpt-6-astra står (R²-tabellen fra 13. okt gjelder fortsatt;
    søksnuttene viser Astra 0,312 xhigh med preview).
  - GitHub-org: 6 repos. Nyoppdaget for oss (opprettet 21. sep, oversett
    i tidligere søkesnutt-sjekker): **model-card-skill** — Agent Skill
    (Claude Code/Codex/Cursor/Gemini CLI/Copilot) som leser
    submissionskoden og fyller konkurransens standard model card-format
    (`em-model-card v1`: sammendrag + seksraders klassifiseringstabell
    + fem korte seksjoner) til `MODEL_CARD.md`; to IP-nivåer («Protect
    my IP» default — ingen prompts/modellversjoner/settings — vs
    «Showcase my work»); validator `validate_card.py` (Python 3.8+,
    ingen deps, `--json`), taxonomy.json versjonert med CHANGELOG.
    Submission krever publisert model card i portalen for
    prize-eligibility. Kø 9.
  - Ellers uendret: examples sist pushet 10. okt, starter-modal/
    starter-railway/baseline-earnings-summary 30. sep — ingen
    SDK-endringer som berører 2c/3c denne uken.
  - Leaderboard-sidene bruker kjente parametre (2026Q4, -CONTEST,
    own/common sample) — ingen strukturendringer utover NOTES.md.
    Presse (UChicago News + Booth Review) dekker arbeidsartikkelen
    uten nye tekniske detaljer.

- 2026-10-16 — ukentlig web-sjekk (cron: web_extract er blokkert mot
  explainingmarkets.ai, søkesnutter kun):
  - Blogg: ingen nye poster (siste fortsatt «earnings-previews», 29. sep).
    Hjemmesiden bekrefter at Q4-scoring kjører 12. okt–15. des — vi er inne i
    live-vinduet. Ingen nye modell-benchmarks denne uken → OPENAI_MODEL=
    gpt-6-astra står (R²-tabellen fra 13. okt gjelder fortsatt).
  - GitHub: org uendret (examples, starter-modal, starter-railway,
    baseline-earnings-summary + offisielle baselines). scoring.py-snutter
    bekrefter ranking-reglene: primærmetrikk `delta_r_squared_imputed`
    (common-sample), første tie-break = høyest `n_obs` (timely coverage FØR
    imputering), deretter submission-id. Konsekvens: dekning teller dobbelt —
    imputeringsstraff OG tie-break — kø 1 (parser-robusthet) er dobbelt
    begrunnet som blokkerende.
  - Tredjeparts: quantide.cn gjennomgår arrangørens NVDA-eksempel
    (scenario-plassering → reaksjonsrange; «beat and retreat»: 4 strake
    beats på rev/EPS/guide, falt påfølgende dag hver gang, snitt ~4,8 %);
    noah-news dekker kun arbeidsartikkelen. Ingen nye tekniske detaljer
    utover NOTES.md.

- 2026-10-13 — fulltekstlesing av «earnings-previews»-bloggen (arrangørens
  egne R²-målinger, 546 Q3-2026-events, leaderboard-regresjonen; SE ≈ 0,034–0,036):
  - **R²-tabellen:** surprise alene 0,099. Call facts alene: Luna 0,218–0,222,
    Sol 0,208–0,223, Astra 0,230–0,231 — reasoning-innsats (medium/xhigh/max)
    flytter ingenting. MED preview: Luna 0,245/0,272/0,288, Sol 0,281/0,299/0,305,
    Astra 0,309/0,312 (medium/xhigh/max; Astra max ikke rapportert).
  - **Nøkkelinnsikt — interaksjon:** preview er verdt +0,02–0,09 R² avhengig av
    modell/innsats, og innsats betaler FØRST med preview. Kost/effekt-topp:
    billig modell på max innsats (Luna max 0,288 for $2,57 per 1000 events);
    Astra xhigh 0,312 for $126,93 = 49x pris for +0,024 (innenfor 1 SE).
  - **Handling 3c (implementert 2026-10-13):** SYSTEM_PROMPT oppgradert —
    scenario-plassering (kø 3), buy-side/whisper-bar, reaksjonshistorikk
    («beats repeatedly sold»-mønster). Preview-trunkering byttet fra head-cut
    (som kuttet scenario/trading-slutt for lange previews) til verdibasert
    seksjonskomprimering: consensus kappes først, scenario/katalysator/trading
    bevarer budsjettet. 28 tester grønne.
  - Arkiverte opsjonsstats er én sesjon eldre enn live-verdier (forbehold for
    3b-backtester).

- 2026-10-09 — ingen nye bloggposter (siste er fortsatt 29. sep: previews +
  opsjonsdata for Q4) og GitHub-org uendret (5 repos). Nye detaljer fra
  examples-repo-README:
  - **Previewen bygges med Anthropics offentlige «Earnings Preview Skill»**
    (github.com/anthropics/financial-services → earnings-reviewer/skills/
    earnings-preview): output = konsensus-estimater, rangert katalysator-
    checkliste, bull/base/bear-scenariotabell MED forventet aksjereaksjon,
    trading setup inkl. implied move fra opsjoner. Gir oss et ferdig
    scenario-raster å mappa facts mot (kø 3) — og betyr at preview delvis
    koder opsjonsinfo allerede (caveat i kø 2).
  - **Parser-advarsel**: et items `content` må ta vilkårlig JSON-type
    (stats-itemen er et objekt); examples-repoets egen `DisclosureItem`-
    annotasjon avviste hele bundlen inntil denne releasen. Kø 1.
  - Nytt hjelpemodul i examples: `option_stats` (`option_implied_stats_from_
    disclosure`, `statistic_value`) — ingen option-stats-notebook enda; lev
    mot live arkiv.
- 2026-10-08: Q4-materials bekreftet i docs: earnings preview (Claude,
  pre-cutoff) + option-implied-stats på events med likvide opsjoner. Blogg:
  GPT-6 Astra >30 % R² med preview. Starter-repo: starter-modal (Modal),
  starter-railway. Eksempler-repo har offentlig scoring-transform
  (src/examples/scoring.py) — verbatim port av produksjonsscoreren.
- 2026-10-08 (2) — detaljer fra earnings-previews-posten + repos (andre kjøring):
  - Examples-repo: ny notebook `03_earnings_previews.ipynb` — preview-itemet vs
    call vs faktisk markedsreaksjon. Les i 3a/3b.
  - Baseline (baseline-earnings-summary): preview sendes til modellen FØR call
    facts; GPT-6 Luna kjører på max effort → arrangøren behandler preview som
    høyverdi-input.
  - Preview-dekning Q3 2026: 542/546 contest-events (~99 %) hadde preview;
    itemet forblir valgfritt (TEST-events har aldri) — behold fallback.
  - Arkiv-forbehold: previews finnes bare delvis i Q3-arkivet, attached etter
    faktum (skrevet før release, men ikke alltid før knowledge cutoff) →
    «illustrative, not strictly point-in-time». Preview inngår i alle
    submissions fra 3. okt 2026; nye events er skrevet før cutoff.

## Kilder overvåket

- arXiv: earnings announcement/return, earnings calls, option-implied,
  PEAD, LLM-finans, abnormal return prediction (6 søk, 21-dagers vindu)
- OpenAlex (fra 2026-12-16, i `collect.py`): ledende finans- og regnskapstidsskrifter
  (JF, JFE, RFS, JFQA, Management Science, JAR, TAR, RAST), SSRN og NBER, og nye
  arbeider som siterer nøkkelartiklene i `research/seeds.json`
- Arrangørens offentlige leaderboard (`em_research.competitors`): fordeling, baselines
  og offentlige modellkort
- explainingmarkets.ai/blog (via ukentlig web-sjekk i agent-turnen)
- explainingmarkets.substack.com (arrangørens nyhetsbrev — kunngjøringer og
  kvartalsresultater; RSS svarer, kanalen har hatt null poster gjennom
  2026-12-18) og X @explainingmrkts
- github.com/explaining-markets/* (SDK/starter-endringer)
