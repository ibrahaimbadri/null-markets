# Alien-market fingerprints (measured on per-bar log returns)

| market | intended | bars | hurst | ac1 | vr16 | periodicity | period_bars | kurtosis | max_move | flat | volclust |
|---|---|---|---|---|---|---|---|---|---|---|---|
| alien: temperature (4h) | mean reversion + daily/seasonal cycles | 21918 | 0.117 | 0.304 | 0.165 | 0.722 | 6 | -0.199 | 3.49 | 0.0378 | -0.31 |
| alien: tides (1h) | rigid periodicity | 17544 | 0.167 | 0.87 | 0.616 | 0.81 | 12.4 | -1.47 | 1.9 | 0.0373 | 0.489 |
| alien: grid (4h) | rigid daily + weekly periodicity | 17401 | 0.0988 | 0.352 | 0.178 | 0.603 | 6 | -0.375 | 3.5 | 0.105 | 0.00184 |
| alien: river (1h) | flat stretches + violent spikes | 17456 | 0.543 | 0.29 | 2 | 0.00223 | 23.9 | 7.83e+03 | 108 | 0.894 | 0.291 |
| alien: seismic (1h) | fat-tail spikes | 8778 | N/A (stationary/oscillatory; raw est. -1.03) | -0.612 | 0.0921 | 0.00269 | 2.01 | 2.98e+03 | 59.4 | 0.999 | 0.613 |
| real: BTC 4h (Binance 2019-08 to 2026-11) |  | 15959 | 0.494 | -0.0224 | 0.896 | 0.00191 | 2.91 | 19.7 | 18.2 | 0.163 | 0.221 |
| real: BTC 15m (Binance, 20000 bars to 2026-11) |  | 20000 | 0.488 | 0.00175 | 0.923 | 0.00141 | 2.09 | 21.5 | 18.8 | 0.141 | 0.291 |
| real: SPY daily (Yahoo 2013-22) |  | 2518 | 0.443 | -0.127 | 0.758 | 0.0186 | 2.26 | 14.5 | 10.6 | 0.146 | 0.387 |
| synthetic: random walk | (mean of 3 seeds) | 15000 | 0.501 | 0.00751 | 1.02 | 0.00176 | 3.49 | -0.0189 | 4.27 | 0.0811 | -1.53e-05 |
| synthetic: random walk + vol clustering | (mean of 3 seeds) | 15000 | 0.5 | 0.011 | 1.02 | 0.00178 | 6.7 | 0.838 | 5.37 | 0.0875 | 0.0902 |
| synthetic: persistence dial H 0.3 | (mean of 3 seeds) | 15000 | 0.29 | -0.241 | 0.336 | 0.00236 | 2.11 | 0.00399 | 4.22 | 0.0789 | 0.0553 |
| synthetic: persistence dial H 0.7 | (mean of 3 seeds) | 15000 | 0.68 | 0.313 | 2.88 | 0.00757 | 1.84e+03 | 0.0257 | 4.15 | 0.0779 | 0.0939 |
| synthetic: fat-tail dial df 3 | (mean of 3 seeds) | 15000 | 0.503 | 0.00336 | 1.02 | 0.00178 | 53.4 | 188 | 34.4 | 0.131 | -0.0016 |
| synthetic: periodicity dial amp 2 | (mean of 3 seeds) | 15000 | 0.491 | 0.119 | 1.21 | 0.117 | 24 | -0.0556 | 4.41 | 0.0818 | 0.00925 |

Read before quoting a number:
- **Seismic: Hurst is shown as N/A because the raw estimate of -1.03 is not a Hurst exponent.** The aggregated-variance estimator is only valid
  between 0 and 1. Raw ground velocity oscillates around zero (lag-1 autocorrelation -0.61), so variance shrinks as
  the scale grows. Read it as extreme mean reversion.
- **River (USGS 02336300 Peachtree Creek, Atlanta): Hurricane Helene (Sept 2024) dominates the tails.** Excess kurtosis
  is about 7,800 and the largest move is 108 sd.
- **River: R per trade explodes.** 89% of bars are flat, so ATR14 collapses toward zero and R per trade (move / ATR)
  explodes to about +-100. This is why the Signed Sensitivity Profile scores compounded equity (Sharpe, max drawdown)
  instead of R.
- Any Hurst value outside 0-1 means a few huge moves or a zero-mean oscillation dominate the series.

Sources: Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0), Phoenix AZ 2016-2025 | NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain) | US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain) | USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain) | IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope FDSN; doi:10.7914/SN/IU
