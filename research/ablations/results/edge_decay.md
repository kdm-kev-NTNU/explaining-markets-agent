# Kø 30 — edge decay

ΔR² per kvartal for arrangørens LLM-baselines (stedfortreder for vår egen LLM). Alarm: rullerende 13-ukers 95 %-intervall for justert ΔR² dekker 0 i 2 vinduer på rad, eller kvartals-ΔR² faller 3 kvartaler på rad. Første regel (4 uker, 3 på rad) ga 96 % falsk alarm i placebo og er erstattet; denne gir 5 %.

| Baseline | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 | 2026Q4 | Uker | Alarm |
|---|---|---|---|---|---|---|---|
| deepseek/ea-explain-contemp-summary | – | – | – | 0.0786 | 0.0631 | 18 | nei |
| gemini/ea-explain-contemp-summary | 0.0482 | 0.0582 | 0.0579 | 0.0900 | 0.0707 | 43 | nei |
| moonshotai/ea-explain-contemp-summary | – | – | – | 0.0731 | 0.0655 | 18 | nei |
| openai/ea-explain-contemp-summary | 0.0225 | 0.0583 | 0.0474 | 0.0557 | 0.0513 | 43 | nei |
| openai/ea-explain-contemp-summary | – | – | – | – | 0.1179 | 9 | nei |
| z-ai/ea-explain-contemp-summary | – | – | – | 0.0874 | 0.0625 | 18 | nei |

Egen ΔR² (imputert, 2026Q4): 0.0459 (2026-11-27) → 0.0521 (2026-12-08), min 0.0458, maks 0.0521, rang 170 → 164 av 392.
