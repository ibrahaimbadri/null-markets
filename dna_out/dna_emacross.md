# Strategy DNA: EMACross 13/26 + MACD + volume (port)

```

=== EMACross 13/26 + MACD + volume (port) on BTC 15m, 20000 bars to 2026-11: 20000 bars 2026-05-06 16:00:00 .. 2026-11-30 23:45:00, 20 seeds per null source, alpha 0.01 / 1 test(s)
real data: 91 trades, mean R +0.030 (net of cost 0.0)
1 truncation test: PASS
2 fill audit: 0 of 91 trades with a price outside its bar
3 controls: random entries mean R +0.0163 (two-sided p 0.249, must be > 0.01) | planted lookahead mean R +0.732 (p 6.6e-14, must be < 0.0100) | random entries on shuffled real bars -0.0085 (p 0.655)
4 null test (gross R per trade, mean over series): random walk +0.0121 (p 0.327, 65% of series > 0) | random walk + volatility clustering +0.0360 (p 0.108)
  second generator: shuffled real bars, drift removed -0.0687 (p 0.957, 20% of series > 0)
5 delay test (enter one bar later, random walk): mean R +0.0627 (p 0.029) vs +0.0121
6 profile (information, gross R per trade): H 0.3: -0.631  H 0.4: -0.359  H 0.5: -0.063  H 0.6: +0.306  H 0.7: +0.592 | shuffled real days +0.032 | real +0.030 (measured H of real: 0.488)
VERDICT: CLEAN: no profit where none can exist (honest code - says nothing about an edge)
detection curve, lookahead (5 sets x 20 random walks, alpha 0.0100; strength = share of trades that know the next bar): 1: 100% (+0.656 R) | 0.3: 20% (+0.112 R) | 0.1: 0% (+0.034 R) | 0.03: 0% (+0.009 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 1
detection curve, fill (5 sets x 20 random walks, alpha 0.0100; strength = share of the way from each fill to the bar's best price): 1: 100% (+1.176 R) | 0.3: 100% (+0.353 R) | 0.1: 60% (+0.118 R) | 0.03: 0% (+0.035 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 0.3
  sweep fast 8, stop_k 0.5: random walk +0.004 (p 0.402), shuffled -0.061 (p 0.996) -> CLEAN
  sweep fast 8, stop_k 1: random walk -0.054 (p 0.923), shuffled -0.050 (p 0.829) -> CLEAN
  sweep fast 8, stop_k 2: random walk -0.109 (p 0.952), shuffled -0.021 (p 0.613) -> CLEAN
  sweep fast 13, stop_k 0.5: random walk +0.010 (p 0.255), shuffled -0.058 (p 0.980) -> CLEAN
  sweep fast 13, stop_k 1: random walk +0.012 (p 0.327), shuffled -0.069 (p 0.957) -> CLEAN
  sweep fast 13, stop_k 2: random walk +0.062 (p 0.119), shuffled -0.065 (p 0.856) -> CLEAN
  sweep fast 21, stop_k 0.5: random walk -0.009 (p 0.676), shuffled -0.037 (p 0.949) -> CLEAN
  sweep fast 21, stop_k 1: random walk -0.019 (p 0.693), shuffled -0.036 (p 0.803) -> CLEAN
  sweep fast 21, stop_k 2: random walk +0.097 (p 0.122), shuffled +0.033 (p 0.354) -> CLEAN
sweep: 9 settings, all CLEAN
```

## Strategy DNA (compounded Sharpe and max drawdown as in the profile; gross R per trade for comparison with check(); dials: mean of 5 seeds, trades pooled)

| market | kind | bars | trades | flag | sharpe | MaxDD % | R/trade | hurst | periodicity | period_bars | kurtosis | volclust | flat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| real: BTC 15m, 20000 bars to 2026-11 | information | 20000 | 91 |  | 0.275 | 3.72 | 0.0296 | 0.488 | 0.00141 | 2.09 | 21.5 | 0.291 | 0.141 |
| persistence dial H 0.1 | dial | 20000 | 977 |  | -13.6 | 54.9 | -0.803 | 0.0913 | 0.00223 | 2.37 | -0.025 | 0.158 | 0.0804 |
| persistence dial H 0.2 | dial | 20000 | 724 |  | -10.5 | 38.6 | -0.738 | 0.188 | 0.002 | 2.27 | -0.025 | 0.098 | 0.0794 |
| persistence dial H 0.3 | dial | 20000 | 601 |  | -6.65 | 24.9 | -0.568 | 0.289 | 0.00174 | 2.45 | -0.0216 | 0.0481 | 0.0807 |
| persistence dial H 0.4 | dial | 20000 | 498 |  | -3.12 | 11.7 | -0.301 | 0.39 | 0.0015 | 3.15 | -0.0179 | 0.0117 | 0.0794 |
| random walk | dial | 20000 | 421 |  | -0.699 | 6.11 | -0.076 | 0.502 | 0.00141 | 10.3 | 0.000285 | 0.00394 | 0.0787 |
| persistence dial H 0.6 | dial | 20000 | 333 |  | 2.76 | 2.16 | 0.344 | 0.593 | 0.00253 | 2.69e+03 | -0.0165 | 0.0166 | 0.0793 |
| persistence dial H 0.7 | dial | 20000 | 273 |  | 4.58 | 1.55 | 0.62 | 0.692 | 0.00827 | 5.15e+03 | -0.0183 | 0.0852 | 0.0793 |
| crash-gap dial kurtosis 10 | dial | 20000 | 285 |  | 0.267 | 4.02 | 0.0301 | 0.501 | 0.00142 | 4.3 | 8.2 | 0.000349 | 0.106 |
| crash-gap dial kurtosis 25 | dial | 20000 | 353 |  | 0.702 | 3.44 | 0.125 | 0.5 | 0.00139 | 5.4 | 23 | -0.000625 | 0.111 |
| crash-gap dial kurtosis 50 | dial | 20000 | 345 |  | 0.191 | 3.52 | 0.000519 | 0.5 | 0.00144 | 4.64 | 47.7 | -0.00174 | 0.113 |
| crash-gap dial kurtosis 75 | dial | 20000 | 386 |  | -0.399 | 5.72 | -0.0604 | 0.498 | 0.00148 | 3.62 | 72.2 | -0.000926 | 0.112 |
| periodicity dial amp 0.5 | dial | 20000 | 404 |  | -0.252 | 5.33 | -0.0205 | 0.501 | 0.00717 | 24 | 0.0022 | 0.00269 | 0.079 |
| periodicity dial amp 1.0 | dial | 20000 | 400 |  | -0.0966 | 5.5 | -0.00299 | 0.499 | 0.0289 | 24 | 0.0029 | 0.00142 | 0.0785 |
| periodicity dial amp 2.0 | dial | 20000 | 481 |  | 1.22 | 3.56 | 0.124 | 0.493 | 0.107 | 24 | -0.0127 | 0.00204 | 0.0792 |
| periodicity dial amp 4.0 | dial | 20000 | 700 |  | 4.14 | 2.76 | 0.332 | 0.479 | 0.32 | 24 | -0.173 | 0.0276 | 0.0774 |
| alien: temperature | diagnosis | 20000 | 260 |  | -18.6 | 40.3 | -0.978 | 0.0995 | 0.719 | 6 | -0.257 | -0.315 | 0.0387 |
| alien: tides | diagnosis | 17544 | 334 |  | -24.6 | 48.6 | -0.955 | 0.167 | 0.81 | 12.4 | -1.47 | 0.489 | 0.0373 |
| alien: grid | diagnosis | 17401 | 269 |  | -21.3 | 45.2 | -1.07 | 0.0988 | 0.603 | 6 | -0.375 | 0.00184 | 0.105 |
| alien: river | diagnosis | 17456 | 56 | ATR collapse | 5.94 | 0.124 | N/A (ATR collapse) | 0.543 | 0.00223 | 23.9 | 7.83e+03 | 0.291 | 0.894 |
| alien: seismic | diagnosis | 8778 | 138 | ATR collapse | -11 | 0.147 | N/A (ATR collapse) | N/A (stationary/oscillatory; raw est. -1.03) | 0.00269 | 2.01 | 2.98e+03 | 0.613 | 0.999 |

Low-N rows (< 30 trades) are shown for completeness only and left out of any summary: none. ATR collapse voids only the R/trade column (R = move / ATR explodes); the compounded Sharpe and MaxDD stand.

VERDICT (null markets only): CLEAN: no profit where none can exist (honest code - says nothing about an edge)
Leak size this verdict rules out: only a full one-bar lookahead (every trade knows the next bar) - caught in >= 80% of seed sets, see the detection curve above. Weaker leaks can pass.
Optimistic fills this verdict rules out: fills moved 30% or more of the way to the bar's best price - caught in >= 80% of seed sets. The fill audit only sees fills outside the bar.
Alien markets and dials are DIAGNOSIS ONLY: they have real structure, so profit on them is not a bug, and they never feed the verdict. Alien bars are laid on the real calendar; each alien series is shorter or longer than the real one (bars column).
Sources: Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0), Phoenix AZ 2016-2025 | NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain) | US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain) | USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain) | IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope FDSN; doi:10.7914/SN/IU

## Signed Sensitivity Profile (isolated synthetic dials only; 10 paired seeds per row)

Each dial changes ONE trait of the random walk at an equal, realistic stress dose (per-bar variance held at the real market's) and is scored against the same-seed random walk on equity-curve metrics, not R per trade: annualised Sharpe of per-bar returns and max drawdown of the COMPOUNDED equity (whole account 1x in each position, so 0-100%), in percentage points. Impact share = dSharpe / sum |dSharpe| over non-neutral rows with >= 30 trades, sign kept. z = paired mean / its standard error over seeds; |z| < 2 is read as noise. Raw alien markets are NOT used here.
Baseline random walk: Sharpe +0.24, max drawdown 4.7%, 816 trades

| trait | dose | measured | trades | sharpe | d_sharpe | z_sharpe | d_maxdd_pp | z_maxdd | impact_share_% | direction |
|---|---|---|---|---|---|---|---|---|---|---|
| mean reversion | H 0.45 | Hurst 0.45 | 801 | -2.11 | -2.35 | -4.34 | 3.46 | 3 | -67 | - fragility (dominant) |
| trend persistence | H 0.55 | Hurst 0.551 | 683 | 1.41 | 1.17 | 1.95 | -1.61 | -2.47 | — (neutral) | neutral |
| periodicity | 5% of variance, period 12 bars, random phase per seed (strongest; P6: -0.57, P12: -0.63, P24: +0.32; phase locked to the calendar instead: P6: -0.34, P12: +0.11, P24: +0.20) | periodicity 0.0435 | 839 | -0.385 | -0.626 | -1.3 | 0.612 | 0.663 | — (neutral) | neutral |
| fat tails | crash gaps 12.2 sd at 0.0033/bar (kurtosis target 75; continuous Student-t df 2.8: dSharpe -0.88, dMaxDD -0.8 pp) | kurtosis 72.8 | 744 | -0.471 | -0.712 | -1.13 | -0.143 | -0.13 | — (neutral) | neutral |
| up gaps | the crash-gap dose with every gap UP (a stop above a short is jumped) | kurtosis 72.7 | 705 | 0.112 | -0.129 | -0.26 | -0.75 | -0.99 | — (neutral) | neutral |
| short trends | hidden trends lasting ~5 bars, long-run variance +50% | Hurst 0.549 | 698 | 1.41 | 1.17 | 2.38 | -1.31 | -2.48 | +33 | + fuel |
| long trends | hidden trends lasting ~100 bars, long-run variance +50% | Hurst 0.515 | 737 | 0.401 | 0.16 | 0.238 | -0.824 | -0.911 | — (neutral) | neutral |
| volatility clustering | regime x4 (ac1|r| 0.30) | ac1|r| 0.308 | 788 | 0.00648 | -0.235 | -0.446 | -0.502 | -0.777 | — (neutral) | neutral |

Mechanical notes (what the code does, not market-timing rules: prescriptive filters failed out of sample, see validate_macro.md):
- mean reversion (- fragility (dominant)): bleeds in chop: it loses when prices snap back (code mechanics, not a market-timing filter)
- trend persistence (neutral): within seed noise
- periodicity (neutral): WARNING phase-locked clock/session artifact: with the cycle locked to the calendar, dSharpe differs from random phase (P12: +0.11 vs -0.63, z +2.4): the result depends on where the cycle sits on the clock (session/time-of-day logic). within seed noise
- fat tails (neutral): within seed noise
- up gaps (neutral): within seed noise
- short trends (+ fuel): catches short trends: it earns when moves keep going for a few bars (code mechanics, not a market-timing filter)
- long trends (neutral): within seed noise
- volatility clustering (neutral): within seed noise
