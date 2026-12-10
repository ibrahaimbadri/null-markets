# High-power real-market validation of the Strategy DNA (daily, 5 asset classes)

Gross of costs, compounded (whole account 1x per position), as in the profile. Same gates, sizing and estimators as validate_real.py; nothing tuned. Data: Yahoo Finance daily (ETFs scaled by adjclose/close). EMACross skipped: its New York 09:30-16:00 session filter needs intraday timestamps, so it never trades on daily bars.

| asset | bars | from | to | 500-bar windows | vendor spikes dropped | inconsistent bars widened |
|---|---|---|---|---|---|---|
| SPY | 5267 | 2006-01-03 | 2026-12-09 | 10 | 0 | 0 |
| GLD | 5267 | 2006-01-03 | 2026-12-09 | 10 | 0 | 0 |
| TLT | 5267 | 2006-01-03 | 2026-12-09 | 10 | 0 | 0 |
| EURUSD=X | 5426 | 2006-01-02 | 2026-12-09 | 10 | 5 | 127 |
| BTC-USD | 4467 | 2014-09-17 | 2026-12-09 | 8 | 0 | 0 |

## 1 Pooled regime match (prediction check)

Predictions locked before the real run: daily Signed Sensitivity Profiles on the SPY 20-year template (dna_out/macro_profile_<s>.csv; sign of each row with |z| >= 2, mean reversion = low Hurst). Primary test: Spearman rho over all pooled 500-bar windows. Within-asset: trait and metric demeaned per asset, so only regimes that vary in time inside an asset count. Match / Mismatch need p < 0.05. spread/noise = sd of the trait across windows / sd of the same estimator on random-walk windows of the same size (pooled, and within-asset demeaned).

| strategy | trait | windows | spread/noise pooled | within | Sharpe pred | rho pooled (p) | verdict | rho within (p) | verdict | top-bottom Q Sharpe | MaxDD pred | rho pooled (p) | verdict | rho within (p) | verdict | top-bottom Q MaxDD (pp) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ma | Hurst | 48 | 1.4 | 1.1 | + | +0.11 (0.450) | Weak (same sign) | +0.11 (0.442) | Weak (same sign) | +0.22 | 0 | +0.26 (0.070) | — (no prediction) | +0.06 (0.699) | — (no prediction) | +15.5 |
| ma | ac1|r| (vol clustering) | 48 | 3.0 | 2.6 | 0 | +0.33 (0.022) | — (no prediction) | +0.40 (0.005) | — (no prediction) | +0.59 | 0 | +0.22 (0.132) | — (no prediction) | -0.14 (0.328) | — (no prediction) | +7.2 |
| ma | excess kurtosis (tails) | 48 | 23.1 | 21.1 | 0 | +0.12 (0.399) | — (no prediction) | +0.19 (0.190) | — (no prediction) | +0.34 | 0 | +0.33 (0.024) | — (no prediction) | +0.16 (0.277) | — (no prediction) | +13.6 |
| donchian | Hurst | 48 | 1.4 | 1.1 | + | +0.19 (0.186) | Weak (same sign) | +0.04 (0.794) | Weak (same sign) | +0.20 | − | +0.27 (0.067) | Weak (opposite sign) | +0.01 (0.949) | Weak (opposite sign) | +8.8 |
| donchian | ac1|r| (vol clustering) | 48 | 3.0 | 2.6 | 0 | +0.28 (0.055) | — (no prediction) | +0.20 (0.172) | — (no prediction) | +0.68 | 0 | +0.30 (0.039) | — (no prediction) | -0.02 (0.880) | — (no prediction) | +2.4 |
| donchian | excess kurtosis (tails) | 48 | 23.1 | 21.1 | 0 | +0.23 (0.110) | — (no prediction) | +0.09 (0.541) | — (no prediction) | +0.37 | − | +0.31 (0.030) | Mismatch | +0.17 (0.257) | Weak (opposite sign) | +5.5 |
| rsi2 | Hurst | 48 | 1.4 | 1.1 | − | -0.25 (0.092) | Weak (same sign) | -0.19 (0.205) | Weak (same sign) | -0.45 | + | +0.42 (0.003) | Match | +0.22 (0.128) | Weak (same sign) | +10.7 |
| rsi2 | ac1|r| (vol clustering) | 48 | 3.0 | 2.6 | 0 | +0.47 (0.001) | — (no prediction) | +0.37 (0.009) | — (no prediction) | +0.83 | 0 | +0.08 (0.575) | — (no prediction) | -0.19 (0.192) | — (no prediction) | +1.0 |
| rsi2 | excess kurtosis (tails) | 48 | 23.1 | 21.1 | 0 | +0.28 (0.056) | — (no prediction) | +0.18 (0.232) | — (no prediction) | +0.59 | 0 | +0.21 (0.160) | — (no prediction) | -0.08 (0.608) | — (no prediction) | +3.9 |

MaxDD sign: + means deeper drawdown. Contemporaneous: each window is scored on the bars its trait is measured on. 24 tests per column: about one p < 0.05 is expected by chance.

### Does the MA vol-clustering result on BTC 15m replicate (rho +0.13, p 0.41)? Skew / leverage?

leverage = Spearman rho of r(t) with |r(t+1)| inside the window (negative = falls raise volatility); vol = annualised sd.

| sample | rho(volclust,Sharpe) | rho(skew,Sharpe) | rho(leverage,Sharpe) | rho(vol,Sharpe) | rho(volclust,skew) | rho(volclust,leverage) | rho(volclust,vol) | partial rho(volclust,Sharpe | skew, leverage) | partial rho(volclust,Sharpe | skew, leverage, vol) |
|---|---|---|---|---|---|---|---|---|---|
| pooled | +0.33 (p 0.022) | -0.03 (p 0.831) | +0.09 (p 0.523) | +0.21 (p 0.148) | -0.19 (p 0.206) | -0.15 (p 0.294) | +0.38 (p 0.008) | +0.35 (p 0.015) | +0.29 (p 0.044) |
| within-asset | +0.40 (p 0.005) | -0.02 (p 0.878) | +0.16 (p 0.279) | +0.05 (p 0.742) | -0.14 (p 0.342) | +0.14 (p 0.338) | +0.21 (p 0.154) | +0.38 (p 0.008) | +0.37 (p 0.009) |

## 2 Blind intervention on chronological halves

Same textbook defaults as validate_real.py, inverted gate / inverted sizing as negative control. Sizing: inverse ATR% to a trailing 1000-bar median ATR% target (cap 2x), so the average weight stays near 1x (column w) and a drawdown cut is not just lower leverage. Sharpe standard error per half ~ 1/sqrt(years) (column SE).

### Pooled win rate over the 10 asset-halves (binomial two-sided p against a coin flip)

| strategy | fix | Sharpe > baseline | MaxDD < baseline | Sharpe > control | MaxDD < control |
|---|---|---|---|---|---|
| donchian | chop filter: ADX14 > 20 | 1/10 (p 0.02) | 5/10 (p 1.00) | 2/10 (p 0.11) | 4/10 (p 0.75) |
| donchian | inverse-ATR vol sizing (cap 2x) | 7/10 (p 0.34) | 7/10 (p 0.34) | 7/10 (p 0.34) | 8/10 (p 0.11) |
| ma | chop filter: ADX14 > 20 | 4/10 (p 0.75) | 6/10 (p 0.75) | 6/10 (p 0.75) | 3/10 (p 0.34) |
| ma | inverse-ATR vol sizing (cap 2x) | 8/10 (p 0.11) | 1/10 (p 0.02) | 7/10 (p 0.34) | 8/10 (p 0.11) |
| rsi2 | shock lockout: no entry 5 bars after |r| > 3 sd | 3/10 (p 0.34) | 5/10 (p 1.00) | 6/10 (p 0.75) | 1/10 (p 0.02) |
| rsi2 | inverse-ATR vol sizing (cap 2x) | 3/10 (p 0.34) | 6/10 (p 0.75) | 3/10 (p 0.34) | 7/10 (p 0.34) |
| rsi2 | trend filter: ADX14 < 25 | 3/10 (p 0.34) | 5/10 (p 1.00) | 4/10 (p 0.75) | 1/10 (p 0.02) |

### Per asset

| strategy | asset | variant | role | SE | H1 trades | H1 Sharpe | H1 MaxDD % | H1 w | H2 trades | H2 Sharpe | H2 MaxDD % | H2 w |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ma | SPY | baseline | baseline | 0.31 | 33 | +0.15 | 35.2 | 1.00 | 28 | +0.23 | 36.7 | 1.00 |
| ma | SPY | chop filter: ADX14 > 20 | fix | 0.31 | 17 | -0.17 | 56.0 | 1.00 | 21 | +0.02 | 47.9 | 1.00 |
| ma | SPY | inverted: ADX14 <= 20 | control | 0.31 | 16 | +0.53 | 19.1 | 1.00 | 7 | +0.40 | 19.3 | 1.00 |
| ma | SPY | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 33 | +0.16 | 37.1 | 0.91 | 28 | +0.31 | 33.4 | 0.80 |
| ma | SPY | inverted: ATR-proportional sizing | control | 0.31 | 33 | +0.16 | 41.6 | 1.18 | 28 | +0.19 | 49.8 | 1.33 |
| ma | GLD | baseline | baseline | 0.31 | 44 | -0.06 | 50.5 | 1.00 | 31 | +0.56 | 25.4 | 1.00 |
| ma | GLD | chop filter: ADX14 > 20 | fix | 0.31 | 16 | -0.30 | 52.2 | 1.00 | 12 | +0.51 | 23.9 | 1.00 |
| ma | GLD | inverted: ADX14 <= 20 | control | 0.31 | 28 | +0.19 | 35.3 | 1.00 | 19 | +0.28 | 33.3 | 1.00 |
| ma | GLD | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 44 | +0.12 | 54.9 | 1.11 | 31 | +0.60 | 34.2 | 1.05 |
| ma | GLD | inverted: ATR-proportional sizing | control | 0.31 | 44 | -0.21 | 58.4 | 0.96 | 31 | +0.43 | 38.9 | 1.03 |
| ma | TLT | baseline | baseline | 0.31 | 38 | +0.54 | 21.2 | 1.00 | 41 | +0.13 | 37.8 | 1.00 |
| ma | TLT | chop filter: ADX14 > 20 | fix | 0.31 | 15 | +0.63 | 16.4 | 1.00 | 12 | +0.29 | 23.7 | 1.00 |
| ma | TLT | inverted: ADX14 <= 20 | control | 0.31 | 23 | +0.07 | 22.2 | 1.00 | 29 | -0.03 | 24.1 | 1.00 |
| ma | TLT | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 38 | +0.58 | 23.9 | 1.00 | 41 | +0.10 | 37.9 | 1.07 |
| ma | TLT | inverted: ATR-proportional sizing | control | 0.31 | 38 | +0.46 | 25.8 | 1.08 | 41 | +0.11 | 43.6 | 1.02 |
| ma | EURUSD=X | baseline | baseline | 0.31 | 36 | +0.08 | 26.0 | 1.00 | 49 | -0.07 | 19.0 | 1.00 |
| ma | EURUSD=X | chop filter: ADX14 > 20 | fix | 0.31 | 21 | +0.26 | 24.1 | 1.00 | 20 | -0.13 | 19.1 | 1.00 |
| ma | EURUSD=X | inverted: ADX14 <= 20 | control | 0.31 | 15 | -0.25 | 22.1 | 1.00 | 29 | +0.04 | 14.6 | 1.00 |
| ma | EURUSD=X | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 36 | +0.37 | 26.5 | 0.97 | 49 | -0.12 | 23.2 | 1.15 |
| ma | EURUSD=X | inverted: ATR-proportional sizing | control | 0.31 | 36 | -0.13 | 46.9 | 1.17 | 49 | -0.04 | 18.6 | 0.95 |
| ma | BTC-USD | baseline | baseline | 0.40 | 32 | +0.66 | 86.9 | 1.00 | 32 | +0.64 | 74.1 | 1.00 |
| ma | BTC-USD | chop filter: ADX14 > 20 | fix | 0.40 | 24 | +0.59 | 84.4 | 1.00 | 23 | +0.74 | 70.0 | 1.00 |
| ma | BTC-USD | inverted: ADX14 <= 20 | control | 0.40 | 8 | +0.28 | 50.2 | 1.00 | 9 | -0.01 | 57.7 | 1.00 |
| ma | BTC-USD | inverse-ATR vol sizing (cap 2x) | fix | 0.40 | 32 | +0.77 | 94.2 | 1.23 | 32 | +0.79 | 82.1 | 1.19 |
| ma | BTC-USD | inverted: ATR-proportional sizing | control | 0.40 | 32 | +0.40 | 96.8 | 0.91 | 32 | +0.43 | 80.6 | 0.92 |
| donchian | SPY | baseline | baseline | 0.31 | 65 | +0.25 | 12.2 | 1.00 | 70 | +0.74 | 10.7 | 1.00 |
| donchian | SPY | chop filter: ADX14 > 20 | fix | 0.31 | 43 | +0.08 | 14.8 | 1.00 | 48 | +0.28 | 20.8 | 1.00 |
| donchian | SPY | inverted: ADX14 <= 20 | control | 0.31 | 48 | +0.50 | 10.0 | 1.00 | 46 | +0.45 | 13.9 | 1.00 |
| donchian | SPY | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 65 | +0.18 | 13.8 | 1.09 | 70 | +0.84 | 10.0 | 0.98 |
| donchian | SPY | inverted: ATR-proportional sizing | control | 0.31 | 65 | +0.26 | 16.7 | 0.99 | 70 | +0.58 | 15.3 | 1.13 |
| donchian | GLD | baseline | baseline | 0.31 | 49 | +0.33 | 24.3 | 1.00 | 60 | +0.28 | 23.7 | 1.00 |
| donchian | GLD | chop filter: ADX14 > 20 | fix | 0.31 | 33 | +0.10 | 28.0 | 1.00 | 39 | +0.30 | 15.0 | 1.00 |
| donchian | GLD | inverted: ADX14 <= 20 | control | 0.31 | 35 | +0.53 | 10.4 | 1.00 | 41 | +0.39 | 22.5 | 1.00 |
| donchian | GLD | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 49 | +0.44 | 18.1 | 1.13 | 60 | +0.42 | 19.8 | 1.00 |
| donchian | GLD | inverted: ATR-proportional sizing | control | 0.31 | 49 | +0.15 | 35.8 | 0.94 | 60 | +0.13 | 29.0 | 1.08 |
| donchian | TLT | baseline | baseline | 0.31 | 50 | +0.48 | 12.1 | 1.00 | 45 | -0.18 | 27.2 | 1.00 |
| donchian | TLT | chop filter: ADX14 > 20 | fix | 0.31 | 35 | +0.23 | 13.5 | 1.00 | 15 | -0.18 | 9.6 | 1.00 |
| donchian | TLT | inverted: ADX14 <= 20 | control | 0.31 | 36 | +0.61 | 11.5 | 1.00 | 36 | -0.14 | 24.9 | 1.00 |
| donchian | TLT | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 50 | +0.48 | 11.9 | 0.99 | 45 | -0.22 | 29.1 | 1.16 |
| donchian | TLT | inverted: ATR-proportional sizing | control | 0.31 | 50 | +0.44 | 19.3 | 1.10 | 45 | -0.15 | 27.4 | 0.93 |
| donchian | EURUSD=X | baseline | baseline | 0.31 | 50 | -0.23 | 28.5 | 1.00 | 43 | +0.23 | 7.3 | 1.00 |
| donchian | EURUSD=X | chop filter: ADX14 > 20 | fix | 0.31 | 37 | -0.49 | 30.0 | 1.00 | 35 | +0.11 | 6.5 | 1.00 |
| donchian | EURUSD=X | inverted: ADX14 <= 20 | control | 0.31 | 26 | +0.15 | 10.3 | 1.00 | 21 | +0.11 | 6.9 | 1.00 |
| donchian | EURUSD=X | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 50 | -0.09 | 24.1 | 1.07 | 43 | +0.13 | 8.9 | 1.09 |
| donchian | EURUSD=X | inverted: ATR-proportional sizing | control | 0.31 | 50 | -0.36 | 36.8 | 1.05 | 43 | +0.32 | 6.2 | 0.98 |
| donchian | BTC-USD | baseline | baseline | 0.40 | 38 | +1.69 | 49.8 | 1.00 | 40 | +1.01 | 38.1 | 1.00 |
| donchian | BTC-USD | chop filter: ADX14 > 20 | fix | 0.40 | 36 | +1.66 | 42.1 | 1.00 | 34 | +0.94 | 33.0 | 1.00 |
| donchian | BTC-USD | inverted: ADX14 <= 20 | control | 0.40 | 13 | +1.44 | 22.3 | 1.00 | 18 | +0.38 | 46.4 | 1.00 |
| donchian | BTC-USD | inverse-ATR vol sizing (cap 2x) | fix | 0.40 | 38 | +1.76 | 34.8 | 1.16 | 40 | +1.08 | 35.0 | 1.19 |
| donchian | BTC-USD | inverted: ATR-proportional sizing | control | 0.40 | 38 | +1.31 | 70.8 | 1.06 | 40 | +0.82 | 53.0 | 0.93 |
| rsi2 | SPY | baseline | baseline | 0.31 | 97 | +0.69 | 17.0 | 1.00 | 110 | +0.39 | 13.3 | 1.00 |
| rsi2 | SPY | trend filter: ADX14 < 25 | fix | 0.31 | 70 | +0.22 | 15.9 | 1.00 | 77 | +0.43 | 10.9 | 1.00 |
| rsi2 | SPY | inverted: ADX14 >= 25 | control | 0.31 | 36 | +0.94 | 5.4 | 1.00 | 38 | +0.13 | 10.1 | 1.00 |
| rsi2 | SPY | shock lockout: no entry 5 bars after |r| > 3 sd | fix | 0.31 | 88 | +0.56 | 16.7 | 1.00 | 95 | +0.50 | 9.8 | 1.00 |
| rsi2 | SPY | inverted: entries only within 5 bars after a shock | control | 0.31 | 13 | +0.49 | 3.0 | 1.00 | 17 | +0.01 | 9.9 | 1.00 |
| rsi2 | SPY | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 97 | +0.57 | 19.0 | 1.02 | 110 | +0.50 | 11.7 | 1.01 |
| rsi2 | SPY | inverted: ATR-proportional sizing | control | 0.31 | 97 | +0.68 | 15.8 | 1.13 | 110 | +0.29 | 18.8 | 1.12 |
| rsi2 | GLD | baseline | baseline | 0.31 | 103 | +0.23 | 16.9 | 1.00 | 96 | +0.10 | 17.4 | 1.00 |
| rsi2 | GLD | trend filter: ADX14 < 25 | fix | 0.31 | 72 | +0.07 | 18.0 | 1.00 | 69 | -0.12 | 13.6 | 1.00 |
| rsi2 | GLD | inverted: ADX14 >= 25 | control | 0.31 | 35 | +0.34 | 10.5 | 1.00 | 34 | +0.13 | 13.0 | 1.00 |
| rsi2 | GLD | shock lockout: no entry 5 bars after |r| > 3 sd | fix | 0.31 | 91 | +0.18 | 17.1 | 1.00 | 86 | -0.02 | 19.6 | 1.00 |
| rsi2 | GLD | inverted: entries only within 5 bars after a shock | control | 0.31 | 12 | +0.16 | 7.4 | 1.00 | 15 | +0.24 | 7.9 | 1.00 |
| rsi2 | GLD | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 103 | +0.27 | 15.9 | 1.06 | 96 | -0.05 | 22.0 | 0.96 |
| rsi2 | GLD | inverted: ATR-proportional sizing | control | 0.31 | 103 | +0.19 | 19.6 | 1.01 | 96 | +0.17 | 24.2 | 1.15 |
| rsi2 | TLT | baseline | baseline | 0.31 | 101 | +0.42 | 10.4 | 1.00 | 106 | +0.27 | 8.6 | 1.00 |
| rsi2 | TLT | trend filter: ADX14 < 25 | fix | 0.31 | 81 | +0.41 | 11.5 | 1.00 | 89 | +0.55 | 7.5 | 1.00 |
| rsi2 | TLT | inverted: ADX14 >= 25 | control | 0.31 | 25 | +0.27 | 6.8 | 1.00 | 22 | -0.20 | 11.9 | 1.00 |
| rsi2 | TLT | shock lockout: no entry 5 bars after |r| > 3 sd | fix | 0.31 | 100 | +0.38 | 10.4 | 1.00 | 106 | +0.27 | 8.6 | 1.00 |
| rsi2 | TLT | inverted: entries only within 5 bars after a shock | control | 0.31 | 2 | +0.55 | 0.4 | 1.00 | 0 |  | 0.0 | 1.00 |
| rsi2 | TLT | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 101 | +0.31 | 13.8 | 0.91 | 106 | +0.23 | 8.2 | 1.06 |
| rsi2 | TLT | inverted: ATR-proportional sizing | control | 0.31 | 101 | +0.46 | 13.3 | 1.22 | 106 | +0.29 | 10.7 | 1.04 |
| rsi2 | EURUSD=X | baseline | baseline | 0.31 | 105 | -0.21 | 19.3 | 1.00 | 117 | +0.19 | 7.6 | 1.00 |
| rsi2 | EURUSD=X | trend filter: ADX14 < 25 | fix | 0.31 | 64 | -0.48 | 21.4 | 1.00 | 83 | +0.20 | 9.2 | 1.00 |
| rsi2 | EURUSD=X | inverted: ADX14 >= 25 | control | 0.31 | 47 | +0.40 | 6.5 | 1.00 | 36 | -0.01 | 7.1 | 1.00 |
| rsi2 | EURUSD=X | shock lockout: no entry 5 bars after |r| > 3 sd | fix | 0.31 | 102 | -0.15 | 16.6 | 1.00 | 111 | +0.20 | 7.6 | 1.00 |
| rsi2 | EURUSD=X | inverted: entries only within 5 bars after a shock | control | 0.31 | 4 | -0.19 | 4.2 | 1.00 | 7 | -0.08 | 5.9 | 1.00 |
| rsi2 | EURUSD=X | inverse-ATR vol sizing (cap 2x) | fix | 0.31 | 105 | -0.18 | 13.8 | 0.97 | 117 | +0.09 | 6.8 | 1.10 |
| rsi2 | EURUSD=X | inverted: ATR-proportional sizing | control | 0.31 | 105 | -0.21 | 29.9 | 1.17 | 117 | +0.32 | 10.2 | 1.00 |
| rsi2 | BTC-USD | baseline | baseline | 0.40 | 89 | +0.22 | 56.8 | 1.00 | 99 | +0.56 | 42.7 | 1.00 |
| rsi2 | BTC-USD | trend filter: ADX14 < 25 | fix | 0.40 | 44 | -0.04 | 42.2 | 1.00 | 52 | -0.25 | 45.5 | 1.00 |
| rsi2 | BTC-USD | inverted: ADX14 >= 25 | control | 0.40 | 51 | +0.50 | 40.1 | 1.00 | 52 | +0.79 | 33.2 | 1.00 |
| rsi2 | BTC-USD | shock lockout: no entry 5 bars after |r| > 3 sd | fix | 0.40 | 82 | +0.07 | 59.3 | 1.00 | 93 | +0.53 | 33.7 | 1.00 |
| rsi2 | BTC-USD | inverted: entries only within 5 bars after a shock | control | 0.40 | 12 | +1.12 | 10.6 | 1.00 | 7 | -0.01 | 31.5 | 1.00 |
| rsi2 | BTC-USD | inverse-ATR vol sizing (cap 2x) | fix | 0.40 | 89 | -0.13 | 70.1 | 1.14 | 99 | +0.27 | 41.7 | 1.10 |
| rsi2 | BTC-USD | inverted: ATR-proportional sizing | control | 0.40 | 89 | +0.39 | 61.2 | 1.07 | 99 | +0.61 | 59.0 | 1.01 |

Halves: SPY 2006-01-03 (10.5y) / 2016-06-20 (10.5y); GLD 2006-01-03 (10.5y) / 2016-06-20 (10.5y); TLT 2006-01-03 (10.5y) / 2016-06-20 (10.5y); EURUSD=X 2006-01-02 (10.5y) / 2016-07-05 (10.4y); BTC-USD 2014-09-17 (6.1y) / 2020-10-28 (6.1y)
