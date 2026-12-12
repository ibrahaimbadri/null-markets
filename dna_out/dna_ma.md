# Strategy DNA: MA crossover 20/80, next-open fills (testcases.ma)

```

=== MA crossover 20/80, next-open fills (testcases.ma) on BTC 15m, 20000 bars to 2026-11: 20000 bars 2026-05-06 16:00:00 .. 2026-11-30 23:45:00, 20 seeds per null source, alpha 0.01 / 1 test(s)
real data: 316 trades, mean R +0.128 (net of cost 0.0)
1 truncation test: PASS
2 fill audit: 0 of 316 trades with a price outside its bar
3 controls: random entries mean R +0.0163 (two-sided p 0.249, must be > 0.01) | planted lookahead mean R +0.675 (p 2.9e-07, must be < 0.0100) | random entries on shuffled real bars -0.0085 (p 0.655)
4 null test (gross R per trade, mean over series): random walk -0.0030 (p 0.516, 50% of series > 0) | random walk + volatility clustering -0.0249 (p 0.633)
  second generator: shuffled real bars, drift removed -0.0504 (p 0.719, 55% of series > 0)
5 delay test (enter one bar later, random walk): mean R -0.0060 (p 0.529) vs -0.0030
6 profile (information, gross R per trade): H 0.3: -0.802  H 0.4: -0.659  H 0.5: +0.119  H 0.6: +1.969  H 0.7: +7.043 | shuffled real days +0.082 | real +0.128 (measured H of real: 0.488)
VERDICT: CLEAN: no profit where none can exist (honest code - says nothing about an edge)
detection curve, lookahead (5 sets x 20 random walks, alpha 0.0100; strength = share of trades that know the next bar): 1: 100% (+0.651 R) | 0.3: 0% (+0.114 R) | 0.1: 0% (+0.042 R) | 0.03: 0% (+0.014 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 1
detection curve, fill (5 sets x 20 random walks, alpha 0.0100; strength = share of the way from each fill to the bar's best price): 1: 100% (+0.997 R) | 0.3: 100% (+0.299 R) | 0.1: 0% (+0.100 R) | 0.03: 0% (+0.030 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 0.3
  sweep fast 10, slow 50: random walk +0.040 (p 0.132), shuffled -0.037 (p 0.788) -> CLEAN
  sweep fast 10, slow 80: random walk +0.015 (p 0.390), shuffled -0.006 (p 0.534) -> CLEAN
  sweep fast 10, slow 120: random walk -0.021 (p 0.631), shuffled -0.099 (p 0.903) -> CLEAN
  sweep fast 20, slow 50: random walk +0.003 (p 0.476), shuffled -0.013 (p 0.579) -> CLEAN
  sweep fast 20, slow 80: random walk -0.003 (p 0.516), shuffled -0.050 (p 0.719) -> CLEAN
  sweep fast 20, slow 120: random walk -0.030 (p 0.639), shuffled -0.136 (p 0.891) -> CLEAN
  sweep fast 30, slow 50: random walk -0.024 (p 0.660), shuffled -0.005 (p 0.530) -> CLEAN
  sweep fast 30, slow 80: random walk -0.044 (p 0.699), shuffled -0.119 (p 0.908) -> CLEAN
  sweep fast 30, slow 120: random walk +0.003 (p 0.487), shuffled -0.158 (p 0.929) -> CLEAN
sweep: 9 settings, all CLEAN
```

## Strategy DNA (compounded Sharpe and max drawdown as in the profile; gross R per trade for comparison with check(); dials: mean of 5 seeds, trades pooled)

| market | kind | bars | trades | flag | sharpe | MaxDD % | R/trade | hurst | periodicity | period_bars | kurtosis | volclust | flat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| real: BTC 15m, 20000 bars to 2026-11 | information | 20000 | 316 |  | 0.0199 | 29.2 | 0.128 | 0.488 | 0.00141 | 2.09 | 21.5 | 0.291 | 0.141 |
| persistence dial H 0.1 | dial | 20000 | 3717 |  | -9.03 | 87.9 | -0.552 | 0.0913 | 0.00223 | 2.37 | -0.025 | 0.158 | 0.0804 |
| persistence dial H 0.2 | dial | 20000 | 2746 |  | -7.41 | 82.7 | -0.684 | 0.188 | 0.002 | 2.27 | -0.025 | 0.098 | 0.0794 |
| persistence dial H 0.3 | dial | 20000 | 2240 |  | -6.22 | 77.4 | -0.78 | 0.289 | 0.00174 | 2.45 | -0.0216 | 0.0481 | 0.0807 |
| persistence dial H 0.4 | dial | 20000 | 1873 |  | -4.08 | 65.2 | -0.668 | 0.39 | 0.0015 | 3.15 | -0.0179 | 0.0117 | 0.0794 |
| random walk | dial | 20000 | 1616 |  | -0.51 | 35.9 | -0.106 | 0.502 | 0.00141 | 10.3 | 0.000285 | 0.00394 | 0.0787 |
| persistence dial H 0.6 | dial | 20000 | 1371 |  | 7.65 | 16.4 | 2.01 | 0.593 | 0.00253 | 2.69e+03 | -0.0165 | 0.0166 | 0.0793 |
| persistence dial H 0.7 | dial | 20000 | 1123 |  | 19.8 | 15.6 | 6.75 | 0.692 | 0.00827 | 5.15e+03 | -0.0183 | 0.0852 | 0.0793 |
| crash-gap dial kurtosis 10 | dial | 20000 | 1565 |  | -0.265 | 35.5 | -0.0708 | 0.501 | 0.00142 | 4.3 | 8.2 | 0.000349 | 0.106 |
| crash-gap dial kurtosis 25 | dial | 20000 | 1533 |  | -0.594 | 35.8 | -0.205 | 0.5 | 0.00139 | 5.4 | 23 | -0.000625 | 0.111 |
| crash-gap dial kurtosis 50 | dial | 20000 | 1480 |  | -0.5 | 40.4 | -0.173 | 0.5 | 0.00144 | 4.64 | 47.7 | -0.00174 | 0.113 |
| crash-gap dial kurtosis 75 | dial | 20000 | 1536 |  | -0.899 | 39.5 | -0.256 | 0.498 | 0.00148 | 3.62 | 72.2 | -0.000926 | 0.112 |
| periodicity dial amp 0.5 | dial | 20000 | 1612 |  | -0.561 | 34.9 | -0.118 | 0.501 | 0.00717 | 24 | 0.0022 | 0.00269 | 0.079 |
| periodicity dial amp 1.0 | dial | 20000 | 1632 |  | -0.844 | 38.6 | -0.177 | 0.499 | 0.0289 | 24 | 0.0029 | 0.00142 | 0.0785 |
| periodicity dial amp 2.0 | dial | 20000 | 1706 |  | -1.08 | 41.8 | -0.225 | 0.493 | 0.107 | 24 | -0.0127 | 0.00204 | 0.0792 |
| periodicity dial amp 4.0 | dial | 20000 | 2014 |  | -1.8 | 52.6 | -0.346 | 0.479 | 0.32 | 24 | -0.173 | 0.0276 | 0.0774 |
| alien: temperature | diagnosis | 20000 | 1006 |  | -18.8 | 98.6 | -2.16 | 0.0995 | 0.719 | 6 | -0.257 | -0.315 | 0.0387 |
| alien: tides | diagnosis | 17544 | 2812 |  | -209 | 100 | -5.14 | 0.167 | 0.81 | 12.4 | -1.47 | 0.489 | 0.0373 |
| alien: grid | diagnosis | 17401 | 1098 |  | -25.9 | 99.5 | -2.25 | 0.0988 | 0.603 | 6 | -0.375 | 0.00184 | 0.105 |
| alien: river | diagnosis | 17456 | 279 | ATR collapse | -3.68 | 52.6 | N/A (ATR collapse) | 0.543 | 0.00223 | 23.9 | 7.83e+03 | 0.291 | 0.894 |
| alien: seismic | diagnosis | 8778 | 1156 | ATR collapse | -0.104 | 16.4 | N/A (ATR collapse) | N/A (stationary/oscillatory; raw est. -1.03) | 0.00269 | 2.01 | 2.98e+03 | 0.613 | 0.999 |

Low-N rows (< 30 trades) are shown for completeness only and left out of any summary: none. ATR collapse voids only the R/trade column (R = move / ATR explodes); the compounded Sharpe and MaxDD stand.

VERDICT (null markets only): CLEAN: no profit where none can exist (honest code - says nothing about an edge)
Leak size this verdict rules out: only a full one-bar lookahead (every trade knows the next bar) - caught in >= 80% of seed sets, see the detection curve above. Weaker leaks can pass.
Optimistic fills this verdict rules out: fills moved 30% or more of the way to the bar's best price - caught in >= 80% of seed sets. The fill audit only sees fills outside the bar.
Alien markets and dials are DIAGNOSIS ONLY: they have real structure, so profit on them is not a bug, and they never feed the verdict. Alien bars are laid on the real calendar; each alien series is shorter or longer than the real one (bars column).
Sources: Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0), Phoenix AZ 2016-2025 | NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain) | US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain) | USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain) | IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope FDSN; doi:10.7914/SN/IU

## Signed Sensitivity Profile (isolated synthetic dials only; 10 paired seeds per row)

Each dial changes ONE trait of the random walk at an equal, realistic stress dose (per-bar variance held at the real market's) and is scored against the same-seed random walk on equity-curve metrics, not R per trade: annualised Sharpe of per-bar returns and max drawdown of the COMPOUNDED equity (whole account 1x in each position, so 0-100%), in percentage points. Impact share = dSharpe / sum |dSharpe| over non-neutral rows with >= 30 trades, sign kept. z = paired mean / its standard error over seeds; |z| < 2 is read as noise. Raw alien markets are NOT used here.
Baseline random walk: Sharpe +0.18, max drawdown 31.6%, 3142 trades

| trait | dose | measured | trades | sharpe | d_sharpe | z_sharpe | d_maxdd_pp | z_maxdd | impact_share_% | direction |
|---|---|---|---|---|---|---|---|---|---|---|
| mean reversion | H 0.45 | Hurst 0.45 | 3416 | -2.68 | -2.86 | -4.28 | 19.8 | 4.22 | -32 | - fragility (dominant) |
| trend persistence | H 0.55 | Hurst 0.551 | 2972 | 2.5 | 2.32 | 3.58 | -7.51 | -1.93 | +26 | + fuel |
| periodicity | 5% of variance, period 12 bars, random phase per seed (strongest; P6: -0.18, P12: -0.42, P24: -0.09; phase locked to the calendar instead: P6: -0.09, P12: -0.51, P24: -0.19) | periodicity 0.0435 | 3182 | -0.235 | -0.415 | -3.57 | 2.41 | 3.36 | -5 | - fragility |
| fat tails | crash gaps 12.2 sd at 0.0033/bar (kurtosis target 75; continuous Student-t df 2.8: dSharpe +0.48, dMaxDD -2.7 pp) | kurtosis 72.8 | 2950 | 0.241 | 0.0609 | 0.158 | 0.079 | 0.0215 | — (neutral) | neutral |
| up gaps | the crash-gap dose with every gap UP (a stop above a short is jumped) | kurtosis 72.7 | 2977 | -0.485 | -0.665 | -1.05 | 4.67 | 1.2 | — (neutral) | neutral |
| short trends | hidden trends lasting ~5 bars, long-run variance +50% | Hurst 0.549 | 3008 | 1.78 | 1.6 | 2.55 | -0.0866 | -0.0269 | +18 | + fuel |
| long trends | hidden trends lasting ~100 bars, long-run variance +50% | Hurst 0.515 | 3044 | 2.02 | 1.84 | 4.47 | -5.59 | -1.48 | +20 | + fuel |
| volatility clustering | regime x4 (ac1|r| 0.30) | ac1|r| 0.308 | 3131 | 0.257 | 0.0766 | 0.224 | 2 | 0.743 | — (neutral) | neutral |

Mechanical notes (what the code does, not market-timing rules: prescriptive filters failed out of sample, see validate_macro.md):
- mean reversion (- fragility (dominant)): bleeds in chop: it loses when prices snap back (code mechanics, not a market-timing filter)
- trend persistence (+ fuel): harvests directional persistence: it earns when moves keep going (code mechanics, not a market-timing filter)
- periodicity (- fragility): information only: oscillation hurts it; real markets show no return periodicity above noise (<= 1%)
- fat tails (neutral): within seed noise
- up gaps (neutral): within seed noise
- short trends (+ fuel): catches short trends: it earns when moves keep going for a few bars (code mechanics, not a market-timing filter)
- long trends (+ fuel): catches long trends: it earns when moves keep going for ~100 bars (code mechanics, not a market-timing filter)
- volatility clustering (neutral): within seed noise
