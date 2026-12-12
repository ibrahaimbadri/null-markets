# Strategy DNA: Donchian 20/10 + EMA200, long only (port)

```

=== Donchian 20/10 + EMA200, long only (port) on BTC 4h 2019-26: 15959 bars 2019-08-20 00:00:00 .. 2026-11-30 20:00:00, 20 seeds per null source, alpha 0.01 / 1 test(s)
real data: 269 trades, mean R +0.910 (net of cost 0.0)
1 truncation test: PASS
2 fill audit: 0 of 269 trades with a price outside its bar
3 controls: random entries mean R -0.0359 (two-sided p 0.218, must be > 0.01) | planted lookahead mean R +0.574 (p 1.2e-11, must be < 0.0100) | random entries on shuffled real bars -0.0410 (p 0.132)
4 null test (gross R per trade, mean over series): random walk +0.0575 (p 0.055, 65% of series > 0) | random walk + volatility clustering +0.0528 (p 0.052)
  second generator: shuffled real bars, drift removed +0.0354 (p 0.113, 55% of series > 0)
5 delay test (enter one bar later, random walk): mean R +0.0520 (p 0.077) vs +0.0575
6 profile (information, gross R per trade): H 0.3: -0.975  H 0.4: -0.715  H 0.5: +0.038  H 0.6: +1.397  H 0.7: +5.098 | shuffled real days +0.179 | real +0.910 (measured H of real: 0.494)
VERDICT: CLEAN: no profit where none can exist (honest code - says nothing about an edge)
detection curve, lookahead (5 sets x 20 random walks, alpha 0.0100; strength = share of trades that know the next bar): 1: 100% (+0.517 R) | 0.3: 80% (+0.100 R) | 0.1: 0% (+0.027 R) | 0.03: 0% (+0.008 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 0.3
detection curve, fill (5 sets x 20 random walks, alpha 0.0100; strength = share of the way from each fill to the bar's best price): 1: 100% (+2.073 R) | 0.3: 100% (+0.622 R) | 0.1: 100% (+0.207 R) | 0.03: 20% (+0.062 R) | 0: 0% (+0.000 R) -> caught in >= 80% of sets down to strength 0.1
  sweep entry 10, exit 5: random walk +0.001 (p 0.466), shuffled +0.013 (p 0.225) -> CLEAN
  sweep entry 10, exit 10: random walk +0.023 (p 0.211), shuffled +0.033 (p 0.126) -> CLEAN
  sweep entry 10, exit 20: random walk +0.006 (p 0.440), shuffled +0.026 (p 0.311) -> CLEAN
  sweep entry 20, exit 5: random walk +0.013 (p 0.252), shuffled +0.015 (p 0.163) -> CLEAN
  sweep entry 20, exit 10: random walk +0.057 (p 0.055), shuffled +0.035 (p 0.113) -> CLEAN
  sweep entry 20, exit 20: random walk +0.067 (p 0.122), shuffled +0.024 (p 0.323) -> CLEAN
  sweep entry 40, exit 5: random walk +0.005 (p 0.426), shuffled -0.004 (p 0.561) -> CLEAN
  sweep entry 40, exit 10: random walk +0.052 (p 0.105), shuffled +0.002 (p 0.483) -> CLEAN
  sweep entry 40, exit 20: random walk +0.023 (p 0.366), shuffled -0.029 (p 0.672) -> CLEAN
sweep: 9 settings, all CLEAN
```

## Strategy DNA (compounded Sharpe and max drawdown as in the profile; gross R per trade for comparison with check(); dials: mean of 5 seeds, trades pooled)

| market | kind | bars | trades | flag | sharpe | MaxDD % | R/trade | hurst | periodicity | period_bars | kurtosis | volclust | flat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| real: BTC 4h 2019-26 | information | 15959 | 269 |  | 1.22 | 29 | 0.91 | 0.494 | 0.00191 | 2.91 | 19.7 | 0.221 | 0.163 |
| persistence dial H 0.1 | dial | 15959 | 2342 |  | -6.16 | 100 | -0.988 | 0.096 | 0.00291 | 2.22 | -0.0186 | 0.162 | 0.0803 |
| persistence dial H 0.2 | dial | 15959 | 2070 |  | -5.15 | 100 | -1.03 | 0.2 | 0.00259 | 2.18 | 0.00512 | 0.102 | 0.0804 |
| persistence dial H 0.3 | dial | 15959 | 1832 |  | -3.86 | 100 | -0.964 | 0.301 | 0.00227 | 2.17 | 0.0231 | 0.0517 | 0.0793 |
| persistence dial H 0.4 | dial | 15959 | 1580 |  | -2.27 | 99.4 | -0.723 | 0.402 | 0.00193 | 2.2 | 0.0351 | 0.0142 | 0.0793 |
| random walk | dial | 15959 | 1357 |  | -0.0222 | 66.4 | -0.0117 | 0.503 | 0.00181 | 9.08 | 0.0129 | 0.00492 | 0.0782 |
| persistence dial H 0.6 | dial | 15959 | 1191 |  | 2.71 | 29 | 1.52 | 0.602 | 0.00274 | 2.82e+03 | 0.041 | 0.0178 | 0.08 |
| persistence dial H 0.7 | dial | 15959 | 995 |  | 6.32 | 21.2 | 5.1 | 0.699 | 0.00941 | 4.39e+03 | 0.0323 | 0.088 | 0.0801 |
| crash-gap dial kurtosis 10 | dial | 15959 | 1255 |  | 0.0993 | 60.1 | 0.0548 | 0.507 | 0.00184 | 5.08 | 8.23 | 0.00171 | 0.105 |
| crash-gap dial kurtosis 25 | dial | 15959 | 1321 |  | 0.0686 | 61.9 | 0.0434 | 0.511 | 0.00178 | 55.8 | 23.4 | 0.00772 | 0.11 |
| crash-gap dial kurtosis 50 | dial | 15959 | 1334 |  | 0.102 | 64.6 | 0.0551 | 0.506 | 0.0018 | 2.82 | 48.3 | 0.00157 | 0.11 |
| crash-gap dial kurtosis 75 | dial | 15959 | 1374 |  | 0.211 | 60.8 | 0.107 | 0.503 | 0.00171 | 3.37 | 72.6 | 0.00162 | 0.108 |
| periodicity dial amp 0.5 | dial | 15959 | 1363 |  | -0.112 | 68.8 | -0.0475 | 0.502 | 0.00806 | 24 | 0.0131 | 0.00342 | 0.0786 |
| periodicity dial amp 1.0 | dial | 15959 | 1408 |  | -0.286 | 75.7 | -0.118 | 0.5 | 0.0318 | 24 | 0.0118 | 0.00186 | 0.0787 |
| periodicity dial amp 2.0 | dial | 15959 | 1556 |  | -1.18 | 94.4 | -0.417 | 0.494 | 0.117 | 24 | -0.00806 | 0.00181 | 0.0797 |
| periodicity dial amp 4.0 | dial | 15959 | 1858 |  | -3.55 | 100 | -1.05 | 0.479 | 0.348 | 24 | -0.174 | 0.0272 | 0.0777 |
| alien: temperature | diagnosis | 15959 | 538 |  | -6.43 | 100 | -2.71 | 0.125 | 0.675 | 6 | -0.258 | -0.321 | 0.0387 |
| alien: tides | diagnosis | 15959 | 647 |  | -20.7 | 100 | -5.17 | 0.167 | 0.877 | 12.4 | -1.47 | 0.489 | 0.0374 |
| alien: grid | diagnosis | 15959 | 448 |  | -4.43 | 100 | -2.56 | 0.0903 | 0.533 | 6 | -0.37 | 0.00738 | 0.102 |
| alien: river | diagnosis | 15959 | 137 | ATR collapse | 1.06 | 75.3 | N/A (ATR collapse) | 0.152 | 0.0024 | 24.9 | 7.66e+03 | 0.275 | 0.897 |
| alien: seismic | diagnosis | 8778 | 337 | ATR collapse | -0.553 | 46 | N/A (ATR collapse) | N/A (stationary/oscillatory; raw est. -1.03) | 0.00269 | 2.01 | 2.98e+03 | 0.613 | 0.999 |

Low-N rows (< 30 trades) are shown for completeness only and left out of any summary: none. ATR collapse voids only the R/trade column (R = move / ATR explodes); the compounded Sharpe and MaxDD stand.

VERDICT (null markets only): CLEAN: no profit where none can exist (honest code - says nothing about an edge)
Leak size this verdict rules out: a one-bar lookahead known on 30% of trades or more - caught in >= 80% of seed sets, see the detection curve above. Weaker leaks can pass.
Optimistic fills this verdict rules out: fills moved 10% or more of the way to the bar's best price - caught in >= 80% of seed sets. The fill audit only sees fills outside the bar.
Alien markets and dials are DIAGNOSIS ONLY: they have real structure, so profit on them is not a bug, and they never feed the verdict. Alien bars are laid on the real calendar; each alien series is shorter or longer than the real one (bars column).
Sources: Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0), Phoenix AZ 2016-2025 | NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain) | US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain) | USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain) | IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope FDSN; doi:10.7914/SN/IU

## Signed Sensitivity Profile (isolated synthetic dials only; 10 paired seeds per row)

Each dial changes ONE trait of the random walk at an equal, realistic stress dose (per-bar variance held at the real market's) and is scored against the same-seed random walk on equity-curve metrics, not R per trade: annualised Sharpe of per-bar returns and max drawdown of the COMPOUNDED equity (whole account 1x in each position, so 0-100%), in percentage points. Impact share = dSharpe / sum |dSharpe| over non-neutral rows with >= 30 trades, sign kept. z = paired mean / its standard error over seeds; |z| < 2 is read as noise. Raw alien markets are NOT used here.
Baseline random walk: Sharpe +0.03, max drawdown 66.4%, 2745 trades

| trait | dose | measured | trades | sharpe | d_sharpe | z_sharpe | d_maxdd_pp | z_maxdd | impact_share_% | direction |
|---|---|---|---|---|---|---|---|---|---|---|
| mean reversion | H 0.45 | Hurst 0.455 | 2822 | -1.12 | -1.15 | -8.44 | 26.8 | 6.28 | -25 | - fragility |
| trend persistence | H 0.55 | Hurst 0.555 | 2422 | 1.28 | 1.26 | 6.88 | -26.7 | -4.75 | +27 | + fuel |
| periodicity | 5% of variance, period 24 bars, random phase per seed (strongest; P6: -0.12, P12: -0.48, P24: -0.52; phase locked to the calendar instead: P6: -0.16, P12: -0.56, P24: -0.57) | periodicity 0.0492 | 2988 | -0.496 | -0.522 | -7.17 | 12.4 | 4.38 | -11 | - fragility |
| fat tails | crash gaps 12.2 sd at 0.0033/bar (kurtosis target 75; continuous Student-t df 2.5: dSharpe -0.09, dMaxDD -8.2 pp) | kurtosis 73.4 | 2805 | 0.0166 | -0.00922 | -0.0828 | 5.88 | 1.54 | — (neutral) | neutral |
| up gaps | the crash-gap dose with every gap UP (a stop above a short is jumped) | kurtosis 72.4 | 2340 | 0.00769 | -0.0182 | -0.0966 | -5.39 | -0.922 | — (neutral) | neutral |
| short trends | hidden trends lasting ~5 bars, long-run variance +50% | Hurst 0.548 | 2612 | 1.33 | 1.3 | 10.7 | -26.8 | -5.28 | +28 | + fuel (dominant) |
| long trends | hidden trends lasting ~100 bars, long-run variance +50% | Hurst 0.514 | 2678 | 0.435 | 0.409 | 5.57 | -9.85 | -2.44 | +9 | + fuel |
| volatility clustering | regime x4 (ac1|r| 0.30) | ac1|r| 0.309 | 2691 | -0.0069 | -0.0328 | -0.339 | 0.312 | 0.0639 | — (neutral) | neutral |

Mechanical notes (what the code does, not market-timing rules: prescriptive filters failed out of sample, see validate_macro.md):
- mean reversion (- fragility): bleeds in chop: it loses when prices snap back (code mechanics, not a market-timing filter)
- trend persistence (+ fuel): harvests directional persistence: it earns when moves keep going (code mechanics, not a market-timing filter)
- periodicity (- fragility): information only: oscillation hurts it; real markets show no return periodicity above noise (<= 1%)
- fat tails (neutral): within seed noise
- up gaps (neutral): within seed noise
- short trends (+ fuel (dominant)): catches short trends: it earns when moves keep going for a few bars (code mechanics, not a market-timing filter)
- long trends (+ fuel): catches long trends: it earns when moves keep going for ~100 bars (code mechanics, not a market-timing filter)
- volatility clustering (neutral): within seed noise
