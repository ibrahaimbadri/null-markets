# Strategy fingerprints

z = Sharpe change at equal trait doses / seed noise, against the same-seed random walk, on a fixed reference template per bar size. > +2 helps, < -2 hurts. DIAGNOSIS ONLY: what a strategy depends on, not whether it makes money.

| strategy | template | base_sharpe | min_trades | z mean reversion | z trend persistence | z short trends | z long trends | z periodicity | z fat tails | z up gaps | z volatility clustering |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ma | 15m | 0.17 | 2950 | -4.28 | 3.73 | 2.5 | 4.54 | -3.75 | 0.16 | -1.03 | 0.23 |
| emacross | 15m | 0.29 | 690 | -3.27 | 2.13 | 1.68 | 0.16 | -1.08 | -0.8 | -1.25 | 1.01 |
| donchian | 4h | -0.08 | 1458 | -5.8 | 5.51 | 8.07 | 4.03 | -7.01 | 0.02 | 0.19 | 0.6 |
| rsi2 | 1d | 0.05 | 914 | 2.62 | -6.74 | -12.9 | -0.78 | -6.54 | -1.51 | -2.27 | -0.33 |

## Similarity (cosine of the z rows, without periodicity: window/period resonance, not the bet)

| strategy | ma | emacross | donchian | rsi2 |
|---|---|---|---|---|
| ma | 1 | 0.79 | 0.89 | -0.6 |
| emacross | 0.79 | 1 | 0.81 | -0.59 |
| donchian | 0.89 | 0.81 | 1 | -0.88 |
| rsi2 | -0.6 | -0.59 | -0.88 | 1 |

- ma vs donchian: +0.89 (different templates: shape only)
- emacross vs donchian: +0.81 (different templates: shape only)
- ma vs emacross: +0.79 (same template)
- emacross vs rsi2: -0.59 (different templates: shape only)
- ma vs rsi2: -0.60 (different templates: shape only)
- donchian vs rsi2: -0.88 (different templates: shape only)

Rows with fewer than 30 trades on some dial: none.
