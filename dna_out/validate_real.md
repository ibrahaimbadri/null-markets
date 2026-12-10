# Real-market validation of the Strategy DNA

Gross of costs, compounded (whole account 1x per position), as in the profile. Markets as in dna.py: MA and EMACross on BTC 15m (Binance, 20000 bars to 2026-11), Donchian on BTC 4h 2019-26, RSI2 on SPY daily 2013-22.

## 1 Regime match (prediction check)

Non-overlapping windows; traits from the same fingerprint estimators as the profile; Spearman rho over windows. Prediction = sign of the profile row with |z| >= 2 (mean reversion counts as low Hurst). Match / Mismatch need p < 0.05; otherwise Weak. "spread/noise" = sd of the trait across real windows / sd of the same estimator on random-walk windows of the same size: near 1 means the windows differ in that trait about as much as estimator noise alone would make them.

| strategy | trait | windows (bars) | spread/noise | Sharpe: synth sign | real rho (p) | top-bottom Q | verdict | MaxDD: synth sign | real rho (p) | top-bottom Q (pp) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| donchian | Hurst | 31 (500) | 1.0 | + | +0.22 (0.243) | +1.34 | Weak (same sign) | − | -0.29 (0.115) | -2.6 | Weak (same sign) |
| donchian | ac1|r| (vol clustering) | 31 (500) | 1.4 | 0 | -0.31 (0.092) | -1.51 | — (no prediction) | 0 | +0.04 (0.848) | -0.1 | — (no prediction) |
| donchian | excess kurtosis (tails) | 31 (500) | 35.8 | 0 | -0.09 (0.620) | +0.42 | — (no prediction) | 0 | +0.16 (0.376) | +0.7 | — (no prediction) |
| emacross | Hurst | 31 (500) | 1.1 | + | +0.02 (0.919) | -0.16 | Weak (same sign) | − | -0.07 (0.704) | -0.0 | Weak (same sign) |
| emacross | ac1|r| (vol clustering) | 31 (500) | 1.5 | 0 | +0.00 (0.981) | +1.21 | — (no prediction) | 0 | -0.03 (0.853) | -0.1 | — (no prediction) |
| emacross | excess kurtosis (tails) | 31 (500) | 41.2 | 0 | +0.20 (0.277) | +5.33 | — (no prediction) | 0 | -0.33 (0.073) | -0.4 | — (no prediction) |
| ma | Hurst | 40 (500) | 1.0 | + | +0.30 (0.057) | +5.29 | Weak (same sign) | − | -0.20 (0.223) | -1.0 | Weak (same sign) |
| ma | ac1|r| (vol clustering) | 40 (500) | 1.7 | 0 | +0.13 (0.411) | +3.92 | — (no prediction) | 0 | -0.16 (0.323) | +0.1 | — (no prediction) |
| ma | excess kurtosis (tails) | 40 (500) | 40.4 | 0 | +0.24 (0.131) | +6.23 | — (no prediction) | 0 | -0.23 (0.145) | -0.5 | — (no prediction) |
| rsi2 | Hurst | 10 (250) | 1.7 | − | -0.66 (0.038) | -1.25 | Match | + | +0.43 (0.214) | +2.5 | Weak (same sign) |
| rsi2 | ac1|r| (vol clustering) | 10 (250) | 2.9 | 0 | -0.14 (0.701) | -0.50 | — (no prediction) | 0 | +0.32 (0.365) | +2.9 | — (no prediction) |
| rsi2 | excess kurtosis (tails) | 10 (250) | 8.6 | 0 | -0.13 (0.726) | -0.93 | — (no prediction) | 0 | +0.28 (0.425) | +3.8 | — (no prediction) |

MaxDD sign: + means deeper drawdown. Contemporaneous: each window is scored on the bars its trait is measured on.

## 2 Blind intervention (action check)

One textbook default per DNA action, fixed before any real result; the inverted gate is the negative control. H1 / H2 = first / second half of the real bars (split date per strategy below). Sharpe annualised; MaxDD and return in % of the compounded account.

| strategy | variant | role | H1 trades | H1 Sharpe | H1 MaxDD % | H1 return % | H2 trades | H2 Sharpe | H2 MaxDD % | H2 return % | random-walk check() |
|---|---|---|---|---|---|---|---|---|---|---|---|
| donchian | baseline | baseline | 125 | +1.52 | 24.7 | +447.6 | 144 | +0.83 | 29.0 | +85.1 | see dna report |
| donchian | chop filter: ADX14 > 20 | fix | 105 | +1.46 | 21.6 | +350.9 | 110 | +0.61 | 27.3 | +47.4 | CLEAN: no profit where none can exist |
| donchian | inverted: ADX14 <= 20 | control | 58 | +1.01 | 26.6 | +109.6 | 70 | +0.71 | 21.5 | +41.2 | CLEAN: no profit where none can exist |
| emacross | baseline | baseline | 47 | +0.29 | 2.5 | +0.5 | 44 | +0.26 | 3.2 | +0.4 | see dna report |
| emacross | chop filter: ADX14 > 20 | fix | 25 | +0.86 | 2.1 | +0.9 | 18 | -0.33 | 2.8 | -0.4 | CLEAN: no profit where none can exist |
| emacross | inverted: ADX14 <= 20 | control | 22 | -0.26 | 2.3 | -0.4 | 26 | +0.58 | 2.6 | +0.8 | CLEAN: no profit where none can exist |
| emacross | inverse-ATR vol sizing (cap 2x) | fix | 47 | +0.68 | 1.9 | +0.9 | 44 | -0.27 | 2.2 | -0.4 | same trades as baseline (sizing only; weights pass the causality self-test) |
| emacross | inverted: ATR-proportional sizing | control | 47 | -0.15 | 4.6 | -0.6 | 44 | +0.57 | 4.8 | +1.6 | same trades as baseline (sizing only; weights pass the causality self-test) |
| ma | baseline | baseline | 166 | -1.75 | 28.2 | -18.8 | 150 | +1.58 | 21.2 | +18.2 | see dna report |
| ma | chop filter: ADX14 > 20 | fix | 87 | -0.97 | 18.6 | -9.2 | 79 | +1.50 | 14.9 | +14.3 | CLEAN: no profit where none can exist |
| ma | inverted: ADX14 <= 20 | control | 79 | -1.64 | 17.8 | -10.6 | 71 | +0.60 | 10.4 | +3.4 | CLEAN: no profit where none can exist |
| rsi2 | baseline | baseline | 38 | +0.77 | 5.1 | +18.2 | 53 | +0.36 | 11.6 | +15.8 | see dna report |
| rsi2 | trend filter: ADX14 < 25 | fix | 29 | +0.76 | 3.7 | +13.9 | 35 | +0.23 | 10.8 | +7.4 | CLEAN: no profit where none can exist |
| rsi2 | inverted: ADX14 >= 25 | control | 11 | +0.47 | 3.2 | +6.8 | 20 | +0.30 | 5.9 | +8.9 | CLEAN: no profit where none can exist |
| rsi2 | shock lockout: no entry 5 bars after |r| > 3 sd | fix | 32 | +0.66 | 5.1 | +14.1 | 48 | +0.54 | 9.8 | +22.4 | CLEAN: no profit where none can exist |
| rsi2 | inverted: entries only within 5 bars after a shock | control | 8 | +0.59 | 1.5 | +6.1 | 7 | -0.05 | 8.9 | -2.0 | CLEAN: no profit where none can exist |
| rsi2 | both fixes | fix | 24 | +0.75 | 3.7 | +12.0 | 33 | +0.39 | 9.8 | +12.9 | CLEAN: no profit where none can exist |
- donchian: halves split at 2023-04-11 00:00:00; each half ~3.6 years, so the Sharpe standard error per half is ~0.52 (1/sqrt(years)): Sharpe differences smaller than ~2x that are noise.
- emacross: halves split at 2026-08-18 20:00:00; each half ~0.3 years, so the Sharpe standard error per half is ~1.87 (1/sqrt(years)): Sharpe differences smaller than ~2x that are noise.
- ma: halves split at 2026-08-18 20:00:00; each half ~0.3 years, so the Sharpe standard error per half is ~1.87 (1/sqrt(years)): Sharpe differences smaller than ~2x that are noise.
- rsi2: halves split at 2018-01-02 00:00:00; each half ~5.0 years, so the Sharpe standard error per half is ~0.45 (1/sqrt(years)): Sharpe differences smaller than ~2x that are noise.
