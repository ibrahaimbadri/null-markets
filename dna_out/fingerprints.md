# Strategy fingerprints

z = Sharpe change at equal trait doses / seed noise, against the same-seed random walk, on a fixed reference template per bar size. > +2 helps, < -2 hurts. DIAGNOSIS ONLY: what a strategy depends on, not whether it makes money.

| strategy | template | base_sharpe | min_trades | z mean reversion | z trend persistence | z periodicity | z fat tails | z volatility clustering |
|---|---|---|---|---|---|---|---|---|
| ma | 15m | 0.17 | 2950 | -4.28 | 3.73 | -3.75 | 0.16 | 0.23 |
| emacross | 15m | 0.29 | 717 | -3.27 | 2.13 | -1.08 | -0.8 | 1.01 |
| donchian | 4h | -0.08 | 1481 | -5.8 | 5.51 | -7.01 | 0.02 | 0.6 |
| rsi2 | 1d | 0.05 | 914 | 2.62 | -6.74 | -6.54 | -1.51 | -0.33 |

## Similarity (cosine of the z rows, without periodicity: window/period resonance, not the bet)

| strategy | ma | emacross | donchian | rsi2 |
|---|---|---|---|---|
| ma | 1 | 0.94 | 1 | -0.87 |
| emacross | 0.94 | 1 | 0.95 | -0.73 |
| donchian | 1 | 0.95 | 1 | -0.89 |
| rsi2 | -0.87 | -0.73 | -0.89 | 1 |

- ma vs donchian: +1.00 (different templates: shape only)
- emacross vs donchian: +0.95 (different templates: shape only)
- ma vs emacross: +0.94 (same template) - SAME BET? check before running both
- emacross vs rsi2: -0.73 (different templates: shape only)
- ma vs rsi2: -0.87 (different templates: shape only)
- donchian vs rsi2: -0.89 (different templates: shape only)

Rows with fewer than 30 trades on some dial: none.
