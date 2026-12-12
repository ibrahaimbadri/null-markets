# RSI2 pullback (port)
Tested on SPY daily 2013-22. Detailed numbers: [dna_rsi2.md](dna_rsi2.md).

## 1  Is the code honest?
![honest](report_rsi2_1_honest.png)

*How to read it:* each dot is one market where profit is impossible (a random walk, or your own bars shuffled). An honest strategy's dots sit around the dashed zero line, like random entries. The orange dots are the same strategy with a leak planted on purpose: they should stand far to the right. Your strategy's dots can spread wider than random entries (it holds trades longer); what matters is that its averages (black lines) sit at zero.

**No sign of a bug.** On markets where profit is impossible, your strategy averaged -0.022 R per trade, close to zero like random entries. The same strategy with a planted leak averaged +0.68 R and was caught, so the test works. This says the code is honest, not that the strategy makes money.

## 2  How small a bug would this catch?
![sensitivity](report_rsi2_2_sensitivity.png)

*How to read it:* each bar is a leak of a given size planted on purpose, and how often the test caught it. Bars above the dashed line are caught reliably. The "none" bar is the false-alarm rate.

**Only big leaks are caught reliably.** A leak on every trade is caught in at least 80% of tests; a leak on 10% of trades is caught 0% of the time. With no leak, the test raised a false alarm 0% of the time. So a clean verdict above rules out large leaks only: a small one could still be hiding.

## 3  What does the strategy depend on?
![fingerprint](report_rsi2_3_fingerprint.png)

*How to read it:* each bar turns up one market trait in a synthetic market and measures the change in Sharpe. Blue = the trait helps, orange = it hurts, grey (inside the shaded band) = noise. This shows what the strategy needs from a market, not whether real markets will give it that.

In short, this strategy is a **mean reverter**.
- Helped by: mean reversion (prices snapping back).
- Hurt by: trend persistence (moves that keep going), periodicity (regular cycles).
- Not affected: sudden crash gaps, calm and wild stretches.
- Cycles: real markets show none above noise, so read that row as a quirk of the code's window length, not a risk.
- Closest strategies in the library (similarity from +1 = same bet to −1 = opposite bet): emacross -0.73 (other bar size: rough), ma -0.87 (other bar size: rough), donchian -0.89 (other bar size: rough).

## 4  How does it behave on strange markets?
![dials and natural signals](dna_rsi2.png)

*How to read it:* the blue line is a synthetic market with one trait turned up step by step; the orange dots are natural signals (weather, tides, rivers, earthquakes) placed at their measured trait. A dot on the line means that trait explains its result; a dot far off it means something else does.

Best natural signal: river (Sharpe -1.75); worst: tides (Sharpe -2.26). Profit or loss here is not a bug: these signals have real structure. They show where the strategy could break that the dials don't cover.

---
Sections 3 and 4 are diagnosis only and never change the verdict in section 1.
Sources: Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0), Phoenix AZ 2016-2025 | NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain) | US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain) | USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain) | IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope FDSN; doi:10.7914/SN/IU
