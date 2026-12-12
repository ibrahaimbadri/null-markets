# Strategy DNA: RSI2 pullback (port)

```

=== RSI2 pullback (port) on SPY daily 2013-22: 2518 bars 2013-01-02 00:00:00 .. 2022-12-30 00:00:00, 20 seeds per null source, alpha 0.01 / 1 test(s)
real data: 91 trades, mean R +0.283 (net of cost 0.0)
1 truncation test: PASS
2 fill audit: 0 of 91 trades with a price outside its bar
3 controls: random entries mean R -0.0383 (two-sided p 0.604, must be > 0.01) | planted lookahead mean R +0.684 (p 9.3e-17, must be < 0.0100) | random entries on shuffled real bars +0.0628 (p 0.424)
4 null test (gross R per trade, mean over series): random walk -0.0481 (p 0.966, 35% of series > 0) | random walk + volatility clustering -0.0239 (p 0.855)
  second generator: shuffled real bars, drift removed +0.0060 (p 0.451, 55% of series > 0)
5 delay test (enter one bar later, random walk): mean R -0.0287 (p 0.893) vs -0.0481
6 profile (information, gross R per trade): H 0.3: +0.429  H 0.4: +0.258  H 0.5: -0.039  H 0.6: -0.500  H 0.7: -1.223 | shuffled real days -0.012 | real +0.283 (measured H of real: 0.443)
VERDICT: CLEAN: no profit where none can exist (honest code - says nothing about an edge)
detection curve, lookahead (5 sets x 20 random walks, alpha 0.0100; strength = share of trades that know the next bar): 1: 100% (+0.707 R) | 0.3: 40% (+0.114 R) | 0.1: 0% (+0.037 R) | 0.03: 0% (+0.009 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 1
detection curve, fill (5 sets x 20 random walks, alpha 0.0100; strength = share of the way from each fill to the bar's best price): 1: 100% (+1.010 R) | 0.3: 100% (+0.303 R) | 0.1: 60% (+0.101 R) | 0.03: 0% (+0.030 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 0.3
  sweep n 2, lo 5: random walk -0.030 (p 0.848), shuffled +0.012 (p 0.408) -> CLEAN
  sweep n 2, lo 10: random walk -0.048 (p 0.966), shuffled +0.006 (p 0.451) -> CLEAN
  sweep n 2, lo 20: random walk -0.027 (p 0.949), shuffled -0.030 (p 0.771) -> CLEAN
  sweep n 3, lo 5: random walk -0.052 (p 0.682), shuffled +0.014 (p 0.453) -> CLEAN
  sweep n 3, lo 10: random walk -0.040 (p 0.833), shuffled -0.010 (p 0.556) -> CLEAN
  sweep n 3, lo 20: random walk -0.040 (p 0.909), shuffled -0.004 (p 0.532) -> CLEAN
  sweep n 4, lo 5: random walk -0.021 (p 0.533), shuffled -0.001 (p 0.501) -> CLEAN
  sweep n 4, lo 10: random walk -0.047 (p 0.684), shuffled -0.011 (p 0.551) -> CLEAN
  sweep n 4, lo 20: random walk -0.024 (p 0.766), shuffled +0.025 (p 0.334) -> CLEAN
sweep: 9 settings, all CLEAN
```

## Strategy DNA (compounded Sharpe and max drawdown as in the profile; gross R per trade for comparison with check(); dials: mean of 5 seeds, trades pooled)

| market | kind | bars | trades | flag | sharpe | MaxDD % | R/trade | hurst | periodicity | period_bars | kurtosis | volclust | flat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| real: SPY daily 2013-22 | information | 2518 | 91 |  | 0.458 | 11.7 | 0.283 | 0.443 | 0.0186 | 2.26 | 14.5 | 0.387 | 0.146 |
| persistence dial H 0.1 | dial | 2518 | 91 |  | 0.976 | 1.74 | 0.482 | 0.109 | 0.0139 | 2.22 | 0.00116 | 0.17 | 0.0804 |
| persistence dial H 0.2 | dial | 2518 | 198 |  | 1.16 | 3.33 | 0.477 | 0.218 | 0.0125 | 2.19 | -0.0049 | 0.107 | 0.0786 |
| persistence dial H 0.3 | dial | 2518 | 315 |  | 1.12 | 6.15 | 0.424 | 0.32 | 0.0111 | 2.23 | -0.0214 | 0.0546 | 0.0825 |
| persistence dial H 0.4 | dial | 2518 | 418 |  | 0.658 | 14.3 | 0.256 | 0.419 | 0.00968 | 4.81 | -0.0448 | 0.0203 | 0.0787 |
| random walk | dial | 2518 | 475 |  | 0.0627 | 20.6 | 0.0273 | 0.515 | 0.00929 | 3.62 | -0.00312 | 0.0114 | 0.0807 |
| persistence dial H 0.6 | dial | 2518 | 498 |  | -0.963 | 56 | -0.46 | 0.611 | 0.0139 | 662 | -0.0896 | 0.0289 | 0.0797 |
| persistence dial H 0.7 | dial | 2518 | 477 |  | -1.9 | 78.3 | -1.06 | 0.704 | 0.0357 | 907 | -0.101 | 0.0992 | 0.0781 |
| crash-gap dial kurtosis 10 | dial | 2518 | 503 |  | -0.0122 | 23.3 | -0.0136 | 0.495 | 0.00946 | 3.54 | 8.11 | -0.00248 | 0.114 |
| crash-gap dial kurtosis 25 | dial | 2518 | 491 |  | 0.146 | 14.5 | 0.0782 | 0.495 | 0.00981 | 11.8 | 23.4 | 0.00876 | 0.114 |
| crash-gap dial kurtosis 50 | dial | 2518 | 487 |  | -0.0471 | 23.8 | -0.00731 | 0.504 | 0.0104 | 5.13 | 46.9 | 0.0278 | 0.118 |
| crash-gap dial kurtosis 75 | dial | 2518 | 489 |  | -0.164 | 27.7 | -0.0947 | 0.5 | 0.00947 | 13.2 | 70.1 | 0.0119 | 0.115 |
| periodicity dial amp 0.5 | dial | 2518 | 483 |  | -0.00643 | 22.8 | -0.00529 | 0.514 | 0.0121 | 20 | -0.00814 | 0.00832 | 0.0779 |
| periodicity dial amp 1.0 | dial | 2518 | 496 |  | -0.351 | 34.6 | -0.152 | 0.511 | 0.0363 | 24 | -0.014 | 0.00521 | 0.0794 |
| periodicity dial amp 2.0 | dial | 2518 | 497 |  | -1.45 | 73.8 | -0.718 | 0.503 | 0.122 | 24 | -0.0399 | 0.00284 | 0.0781 |
| periodicity dial amp 4.0 | dial | 2518 | 547 |  | -3.86 | 99.2 | -2.32 | 0.485 | 0.349 | 24.1 | -0.206 | 0.0308 | 0.0768 |
| alien: temperature | diagnosis | 2518 | 15 | low-N (n=15) | 1.44 | 0.56 | 1.7 | 0.099 | 0.614 | 5.99 | -0.132 | -0.317 | 0.035 |
| alien: tides | diagnosis | 2518 | 77 |  | -2.26 | 74.8 | -1.77 | 0.166 | 0.805 | 12.4 | -1.46 | 0.491 | 0.0409 |
| alien: grid | diagnosis | 2518 | 9 | low-N (n=9) | 1.25 | 0.0837 | 2.59 | 0.0953 | 0.758 | 5.99 | -0.266 | 0.0246 | 0.0854 |
| alien: river | diagnosis | 2518 | 90 | ATR collapse | -1.75 | 19.4 | N/A (ATR collapse) | N/A (stationary/oscillatory; raw est. -0.19) | 0.0076 | 26.2 | 1.92e+03 | 0.168 | 0.946 |
| alien: seismic | diagnosis | 2518 | 133 |  | -2.08 | 92.9 | -2.07 | 0.273 | 0.369 | 12.4 | 74.5 | 0.562 | 0.0807 |

Low-N rows (< 30 trades) are shown for completeness only and left out of any summary: alien: temperature (n=15), alien: grid (n=9). ATR collapse voids only the R/trade column (R = move / ATR explodes); the compounded Sharpe and MaxDD stand.

VERDICT (null markets only): CLEAN: no profit where none can exist (honest code - says nothing about an edge)
Leak size this verdict rules out: only a full one-bar lookahead (every trade knows the next bar) - caught in >= 80% of seed sets, see the detection curve above. Weaker leaks can pass.
Optimistic fills this verdict rules out: fills moved 30% or more of the way to the bar's best price - caught in >= 80% of seed sets. The fill audit only sees fills outside the bar.
Alien markets and dials are DIAGNOSIS ONLY: they have real structure, so profit on them is not a bug, and they never feed the verdict. Alien bars are laid on the real calendar; each alien series is shorter or longer than the real one (bars column).
Sources: Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0), Phoenix AZ 2016-2025 | NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain) | US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain) | USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain) | IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope FDSN; doi:10.7914/SN/IU

## Signed Sensitivity Profile (isolated synthetic dials only; 10 paired seeds per row)

Each dial changes ONE trait of the random walk at an equal, realistic stress dose (per-bar variance held at the real market's) and is scored against the same-seed random walk on equity-curve metrics, not R per trade: annualised Sharpe of per-bar returns and max drawdown of the COMPOUNDED equity (whole account 1x in each position, so 0-100%), in percentage points. Impact share = dSharpe / sum |dSharpe| over non-neutral rows with >= 30 trades, sign kept. z = paired mean / its standard error over seeds; |z| < 2 is read as noise. Raw alien markets are NOT used here.
Baseline random walk: Sharpe +0.05, max drawdown 22.6%, 982 trades

| trait | dose | measured | trades | sharpe | d_sharpe | z_sharpe | d_maxdd_pp | z_maxdd | impact_share_% | direction |
|---|---|---|---|---|---|---|---|---|---|---|
| mean reversion | H 0.45 | Hurst 0.439 | 919 | 0.29 | 0.244 | 2.66 | -2.91 | -1.28 | +11 | + fuel |
| trend persistence | H 0.55 | Hurst 0.538 | 987 | -0.522 | -0.567 | -6.39 | 19.7 | 5.23 | -26 | - fragility |
| periodicity | 5% of variance, period 24 bars, random phase per seed (strongest; P6: +0.17, P12: -0.10, P24: -0.61; phase locked to the calendar instead: P6: +0.16, P12: -0.04, P24: -0.62) | periodicity 0.0541 | 1022 | -0.562 | -0.607 | -6.66 | 19.3 | 6.31 | -28 | - fragility |
| fat tails | crash gaps 12.2 sd at 0.0033/bar (kurtosis target 75; continuous Student-t df 2.2: dSharpe -0.07, dMaxDD -0.3 pp) | kurtosis 70.9 | 1012 | 0.0303 | -0.0155 | -0.168 | 0.0408 | 0.0124 | — (neutral) | neutral |
| up gaps | the crash-gap dose with every gap UP (a stop above a short is jumped) | kurtosis 70.8 | 989 | -0.0409 | -0.0866 | -1.32 | 1.58 | 0.607 | — (neutral) | neutral |
| short trends | hidden trends lasting ~5 bars, long-run variance +50% | Hurst 0.543 | 984 | -0.547 | -0.592 | -8.62 | 20.9 | 6.68 | -27 | - fragility (dominant) |
| long trends | hidden trends lasting ~100 bars, long-run variance +50% | Hurst 0.511 | 997 | 0.216 | 0.17 | 3.83 | -4.76 | -3.73 | +8 | + fuel |
| volatility clustering | regime x3.5 (ac1|r| 0.30) | ac1|r| 0.281 | 1008 | 0.109 | 0.0634 | 1.2 | -0.724 | -0.368 | — (neutral) | neutral |

Mechanical notes (what the code does, not market-timing rules: prescriptive filters failed out of sample, see validate_macro.md):
- mean reversion (+ fuel): harvests bounded oscillations: it earns when prices snap back (code mechanics, not a market-timing filter)
- trend persistence (- fragility): bleeds in sustained trends: it fades moves that keep going (code mechanics, not a market-timing filter)
- periodicity (- fragility): information only: oscillation hurts it; real markets show no return periodicity above noise (<= 1%)
- fat tails (neutral): within seed noise
- up gaps (neutral): within seed noise
- short trends (- fragility (dominant)): is whipsawed by short trends: it fades moves that keep going for a few bars (code mechanics, not a market-timing filter)
- long trends (+ fuel): catches long trends: it earns when moves keep going for ~100 bars (code mechanics, not a market-timing filter)
- volatility clustering (neutral): within seed noise
