# Kø 27 — feature importance (26A)

26A test ΔR²=0.04145 on 2026Q4

| Feature | MDA | SHAP mean abs |
|---|---|---|
| surprise_rank | +0.00279 | 0.01059 |
| tone | +0.02032 | 0.02957 |
| guidance_tone | +0.01689 | 0.01734 |
| guidance_share | -0.00010 | 0.00240 |
| margin_share | +0.00073 | 0.00557 |
| demand_share | -0.00023 | 0.00233 |
| n_facts | +0.00000 | 0.00000 |
| implied_vol | +0.00331 | 0.00893 |
| skew_25d | -0.00021 | 0.00227 |
| log_market_cap | +0.01518 | 0.01948 |
| position_52w | +0.00196 | 0.01554 |
| lda_0 | +0.00080 | 0.00515 |
| lda_1 | +0.00007 | 0.00486 |
| lda_2 | +0.00073 | 0.00591 |
| lda_3 | +0.00199 | 0.00688 |
| lda_4 | +0.00413 | 0.01279 |
| lda_5 | -0.00203 | 0.00406 |
| lda_6 | +0.00198 | 0.01048 |
| lda_7 | +0.00266 | 0.00694 |

| Cluster | Clustered MDA |
|---|---|
| surprise | +0.00426 |
| tone | +0.03709 |
| topic_shares | -0.00018 |
| options | +0.00434 |
| size_momentum | +0.01399 |
| lda | +0.01567 |
