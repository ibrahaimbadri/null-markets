# null-markets

Runs your backtest, unchanged, on markets that can't exist. Random walks, where no profit is possible, catch lookahead
and other bugs before you spend out-of-sample data. Then "alien markets" made from weather, tides, grid load, river
flow and seismic signals show what the code does on real, exaggerated pathologies.

> **Status: work in progress.** This is a research tool, not a finished product. Interfaces, thresholds and reported
> numbers may change as it is tested on more pipelines. It makes no claim that any strategy has an edge.

![RSI2 strategy DNA: CLEAN verdict, sensitivity dials and alien markets](dna_out/dna_rsi2.png)
*One run of `dna.py`: the RSI2 strategy is CLEAN on the null markets. It earns in choppy, mean-reverting markets (left
panel, H < 0.5), bleeds in trends, and loses on tides and seismic signals.*

**New here? Start with a one-page report.** Each answers five questions with a chart and a plain-English sentence:
is the code honest, how small a bug would the test catch, what the strategy depends on, how it behaves on strange
markets, and whether it stays honest at other parameter settings. [MA crossover](dna_out/report_ma.md) · [EMACross](dna_out/report_emacross.md) ·
[Donchian](dna_out/report_donchian.md) · [RSI2](dna_out/report_rsi2.md). `python dna.py <strategy>` writes one.

## Quickstart

Tested on Python 3.12 with numpy 1.26, pandas 3.0, scipy 1.13, matplotlib 3.9 and openpyxl 3.1.

```bash
pip install numpy pandas scipy matplotlib openpyxl
python dials_selftest.py                       # self-test, no data needed
python aliens.py real-csv "SPY daily" spy.csv  # public SPY daily bars (Yahoo) -> spy.csv
python aliens.py fetch                         # download the alien markets (weather, tides, grid, river, seismic)
python dna.py rsi2                             # full report for a built-in example -> dna_out/dna_rsi2.md and .png
```

**Test your own strategy.** A strategy is a function `strat(df, delay=0)` that takes OHLC bars (columns `time, open,
high, low, close, volume`) and returns a list of trades `(entry_i, exit_i, direction, entry_price, exit_price)`, where
`direction` is +1 or −1. It must accept `delay` (shift entries that many bars later), because one of the checks uses it.

```python
import pandas as pd
import nullmarkets as N

def my_strategy(df, delay=0):
    """Long while the close is above its 50-bar mean. Signal on bar i's close, fill at the next open (+ delay bars)."""
    c, o = df.close.values, df.open.values
    above = c > pd.Series(c).rolling(50).mean().values
    trades, entry = [], None
    for i in range(50, len(df) - 1 - delay):
        k = i + 1 + delay                      # the bar we can actually trade on
        if above[i] and entry is None: entry = k
        elif not above[i] and entry is not None: trades.append((entry, k, 1, o[entry], o[k])); entry = None
    return trades

real = pd.read_csv('spy.csv', parse_dates=['time'])   # your data: time, open, high, low, close, volume
print(N.check(my_strategy, real, 'my strategy')['verdict'])
```

On the SPY file above, this prints `CLEAN` in under a minute. Black-box mode (`blackbox.py`) handles a pipeline you
can't import: it builds input files and scores the `trades.csv` your unchanged pipeline writes.

## The four layers

Each layer answers a different question, and the layers are never mixed:

| # | Layer | Data | Answers | Output |
|---|---|---|---|---|
| 1 | Null markets (`nullmarkets.check()`) | random walks, plus your real bars shuffled with drift removed: no structure by construction | Is the code honest? Pass/fail verdict on bugs and look-ahead | CLEAN / BUG SUSPECTED / BUG / INCONCLUSIVE / TESTER INVALID |
| 2 | Alien Markets (`aliens.py`) | real physical series: weather, tides, grid load, river flow, seismic | What happens on real, exaggerated pathologies? A memorable stress test | diagnosis only |
| 3 | Isolated dials: the Signed Sensitivity Profile (`dna.py`; comparable rows in `fingerprint.py`) | random walk with ONE trait changed | Which trait does the code mechanically harvest (+) or break on (−)? (ΔSharpe, compounded ΔMaxDD) | diagnosis only |
| 4 | Reality check (`validate_macro.py`, `validate_real.py`) | real markets: 20 years of daily data, 5 asset classes | Do the dial findings show up in real markets, and do textbook fixes help? | `dna_out/validate_macro.md` |

**A pass in layer 1 means honest code, not an edge.** Layers 2 to 4 never feed the verdict.

**Evidence:** [EVIDENCE.md](EVIDENCE.md) records the verdicts on six real third-party pipelines. All were predicted in
advance and all were correct, including one real bug caught. **Licence:** MIT ([LICENSE](LICENSE)); the ported
example strategies keep their authors' MIT notices ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

## What the real-market check showed

About 20 years of daily SPY, GLD, TLT, EURUSD and BTC were tested, with predictions locked in advance and nothing
tuned. Full tables: [dna_out/validate_macro.md](dna_out/validate_macro.md).

- **Hurst barely varies in real markets.** Across windows, its spread is only 1.1–1.4× the estimator's own noise.
  The dials are needed to see what a strategy is built to harvest, and regime-timing filters have little to time.
- **Textbook fixes failed out of sample.** An ADX chop filter lowered Donchian's Sharpe in 9 of 10 asset-halves, and
  inverse-ATR sizing deepened MA's drawdown in 9 of 10. So the profile gives **mechanical notes, not prescriptions**.
- **Volatility clustering is where real markets depart from the dials.** On daily data it went with a higher Sharpe
  for both a trend follower and a mean reverter (rho +0.40 to +0.47), while the drift-free dial stayed neutral. On
  BTC 15m bars it did not show (rho +0.13, not significant).
- **Two engineering warnings held up:** session logic that locks onto the clock (EMACross), and stops that crash gaps
  jump through (shown by a positive control).

<details>
<summary>The numbers behind these bullets</summary>

The test used 48 pooled 500-bar windows and 10 asset-halves (BTC since 2014).

- **Hurst:** spread/noise is 1.4 pooled and 1.1 within one asset. The Hurst signs lean the way the profile predicted,
  but none is significant.
- **Fixes:**
  - Donchian with ADX14 > 20 had a lower Sharpe in 9/10 halves (p 0.02).
  - The RSI2 trend filter and the post-shock lockout were coin flips against baseline.
  - Inverse-ATR sizing deepened MA's max drawdown in 9/10 halves (p 0.02), at an average weight of about 1.05×.
- **Volatility clustering:**
  - Spread/noise is 2.6 to 3.0, so it varies for real.
  - MA: within-asset rho +0.40 (p 0.005). RSI2: pooled rho +0.47 (p 0.001).
  - Skew and the leverage effect don't explain it; the partial rho stays at +0.35 to +0.38.
  - On BTC 15m (40 windows), MA's rho is +0.13 (p 0.41): the same sign, not significant.
- **Phase lock:** on the 12-bar cycle, EMACross scored ΔSharpe +0.11 with the cycle locked to the calendar, against
  −0.63 with a random phase (paired z +2.4).
- **Gap-through:** in the tight-stop positive control, crash gaps jump the stop (worst trade −11 R), while continuous
  fat tails never do.

</details>

## Layer 1: random walks, the verdict
`nullmarkets.check(strategy, real_df)` runs the strategy, unchanged, on a set of checks:
- **Code checks:** a truncation test (no look-ahead) and a fill audit (fills inside the bar).
- **Controls:** random entries must come out at zero, and a planted look-ahead must be caught.
- **Null tests:** three markets where no profit can exist, each with a fresh-seed rerun before any "bug" call:
  - a random walk;
  - a random walk with volatility clustering;
  - a second generator built from your real bars (`shuffle_slots`). Each bar moves to a random day at the same clock
    time, and each time slot's drift is removed. This keeps real fat tails, the intraday volatility profile and real bar
    shapes, but breaks every link between bars. A strategy that leans on a quirk of one generator still has to pass
    the other.

  Random entries must come out at zero on both generators, or the verdict is TESTER INVALID. Black-box packs
  (`blackbox.py`) don't include the second generator yet.
- **Parameter sweep** (`sweep(make, grid, real_df)`): the truncation test, the fill audit and the null test at every
  setting of a parameter grid, with alpha split over the settings and a fresh-seed rerun for any flag. It catches bugs
  that only appear at some settings. It tests the code; it does not pick a best setting. A bigger grid needs more data,
  because each setting gets a stricter threshold.
- **Delay test:** entries one bar later.
- **Detection curve** (`detection_curve()`, separate from the verdict): the planted look-ahead at five strengths, from
  every trade knowing the next bar down to 3% of trades and none. Each strength is scored on 5 fresh sets of 20 random
  walks. The result says which leak sizes a CLEAN verdict actually rules out for this strategy and data length.
  `kind='fill'` does the same for optimistic fills inside the bar (each fill moved part of the way to the bar's best
  price). The fill audit can't see those, because they never leave the bar; it does catch a single fill 0.001%
  outside its bar.
- **Profile:** a persistence profile.

Synthetic candles have Brownian-bridge highs and lows, and the price is a martingale (σ²/2 drift correction).

## Layer 2: Alien Markets, testing strategies on markets that can't exist

*What if we converted weather into candlesticks?*

Random walks stay the zero-structure control group, and they alone give the verdict. Alien Markets add a separate layer
of **diagnosis**. Real, non-financial physical signals are turned into candles. Each signal is chosen because it
exaggerates one market pathology, and the same strategy runs on them unchanged.

| Alien market | Exaggerates | Source (cached in `alien_cache/`) | Candle |
|---|---|---|---|
| temperature | mean reversion + daily/seasonal cycles | Open-Meteo archive (ERA5), Phoenix AZ, hourly, CC BY 4.0 | 4h |
| tides | rigid periodicity | NOAA CO-OPS 8410140 Eastport ME, 6-minute water level | 1h |
| grid | rigid daily + weekly periodicity | US EIA Hourly Electric Grid Monitor, Lower-48 demand | 4h |
| river | flat stretches + violent spikes | USGS 02336300 Peachtree Creek, Atlanta, 15-minute discharge | 1h |
| seismic | fat-tail spikes | IU (GSN) ANMO VHZ 0.1 Hz via EarthScope FDSN (doi:10.7914/SN/IU) | 1h |

Weather data: Open-Meteo.com.

**Every trait is measured, never assumed.** `python aliens.py fingerprint` writes `alien_fingerprint.md` with Hurst,
lag-1 autocorrelation, VR16, periodicity (the share of return variance in the strongest spectral peak, and its period),
excess kurtosis, the largest move in standard deviations, the share of flat bars and volatility clustering (lag-1
autocorrelation of |r|). Real markets and the synthetic dials are included for comparison.

**City mode:** `python aliens.py city "<name>" [--pick N] [--candle 4h|1d]` geocodes the name (it asks when the name is
ambiguous) and caches that city's weather. Add it to a report with `dna.py ... --alien <csv>`. Open-Meteo is hourly, so
only 4h or daily candles are allowed; finer candles would need interpolated readings, which fake straight-line trends.

**How a signal becomes a price:**
- The signal's **level** is the price; cumulative changes would turn most signals into near random walks.
- The level is standardised, then log price = log(start) + k·z, where k makes the per-bar log-return standard
  deviation equal the real market's.
- Open and close are the first and last readings in each candle; high and low are the actual extreme readings.
- A candle with fewer than 4 readings is dropped, never filled in.
- The bars are laid on the last n timestamps of the real market's calendar.

## Layer 3: isolated dials, the Signed Sensitivity Profile (in `dna.py`)

Alien signals mix several traits. The dials change ONE trait of the random walk and hold everything else fixed:
- **persistence** (`synth(H=...)`): fractional Brownian motion;
- **crash gaps** (`synth(jump_rate=..., jump_size=...)`): down-gaps at the open, compensated so the price stays a
  martingale, with variance matched. Continuous Student-t tails (`synth(tail_df=...)`) also exist, but they never jump
  a stop (see Limits);
- **periodicity** (`synth(cycle=..., period=...)`): the same random walk plus a deterministic sine;
- **volatility clustering** (`regime`): a drift-free two-state volatility regime with the same mean variance;
- **up gaps** (`jump_sign=+1`): the crash-gap dial with every gap up;
- **trend length** (`synth(trend_tau=..., trend_share=...)`): a hidden drift with a typical duration of `trend_tau`
  bars, unlike H, which adds persistence at every scale. The drift is removed on average, and the per-bar variance
  is unchanged.

`python dna.py <ma|donchian|rsi2|emacross>` runs one strategy on the real market, the random walks (the verdict),
every alien market and every dial, and writes a table and a chart to `dna_out/`. The chart sweeps each dial
(H 0.1 to 0.7; crash-gap kurtosis 10 to 75; a 24-bar sine at four amplitudes) and draws each alien market at its
measured trait. If an alien lands on a dial's curve, that trait explains its result; far off every curve, something
else is at work.

**The profile** scores eight rows against the same-seed random walk:
- **Rows:**
  - mean reversion (H 0.45);
  - trend persistence (H 0.55);
  - periodicity (5% of variance in a sine);
  - crash gaps (excess kurtosis about 75), and up gaps at the same dose;
  - short and long trends (~5 and ~100 bars), each raising the long-run variance by 50%;
  - volatility clustering (lag-1 autocorrelation of |r| about 0.30).
- **Doses** are anchored to upper real-market regimes, never to alien extremes, and every dial keeps the real market's
  per-bar return variance.
- **Scores:** Δ Sharpe (annualised) and Δ max drawdown of the compounded equity. **z** is the paired mean over seeds
  divided by its standard error; rows with |z| < 2 are neutral.

| Trait | Sign | Mechanical note |
|---|---|---|
| Mean reversion | + / − | harvests bounded oscillations / bleeds in chop |
| Trend persistence | + / − | harvests directional persistence / bleeds in sustained trends |
| Periodicity (random phase) | + / − | information only: real markets show no return periodicity above noise |
| Volatility clustering | + / − | does better / worse when calm and turbulent stretches cluster |
| Fat tails (crash gaps) | + | positioned for large discontinuous moves |

These notes describe what the code does; they are not market-timing filters (the textbook filters failed, see above).
Only two notes are engineering **WARNINGS**:
- **phase-locked clock/session artifact**: the cycle row changes when the sine's phase is locked to the calendar;
- **gap-through stop fragility**: the crash-gap row is significantly negative.

<details>
<summary>Profile details: doses, periods, scoring and warning thresholds</summary>

- **Doses:**
  - Hurst ±0.05, the spread of real markets in the fingerprint table (0.44–0.49).
  - Excess kurtosis about 75, with half the per-bar variance in the jumps (jumps of about 12 sd at 0.33% of bars).
  - Vol clustering of about 0.30; the regime ratio is calibrated per run.
  - Real markets show no return periodicity above noise, so the 5% cycle dose is a stated stress, not an anchor.
- **Periods:** the profile tests periods of 6, 12 and 24 bars and reports the strongest, since a strategy acts as a
  frequency filter. The sine's phase is drawn at random per seed, so a session filter can't lock onto one calendar
  phase. The phase-locked result is printed for comparison. The chart's cycle dial uses 24 bars only.
- **Drawdown:** Δ max drawdown is measured on the COMPOUNDED equity (the whole account at 1× in each position, so
  drawdowns stay within 0–100%). That way a single blow-up isn't smoothed away by the Sharpe.
- **Impact share:** ΔSharpe / Σ|ΔSharpe| over non-neutral rows with ≥ 30 pooled trades, with the sign kept. Rows under
  30 trades are flagged low-confidence and excluded.
- **Fragility:** a row is also called fragility when its drawdown deepens significantly, even if its Sharpe doesn't
  drop.
- **Phase-lock warning:** the locked and random-phase ΔSharpe differ with paired |z| ≥ 2.4 at any of the three periods
  (Bonferroni), and by at least 0.25 Sharpe.
- **Gap-through warning:** the crash-gap row is significantly negative. The tight-stop positive control in
  `dials_selftest.py` shows the mechanism.
- **The continuous Student-t row** (`tail_df`) is reported alongside the crash-gap row.

</details>

### Comparable fingerprints (`fingerprint.py`)
Each DNA profile above runs on its strategy's own market, so two profiles can't be compared fairly. `fingerprint.py`
runs the same profile on a **fixed reference template per bar size** (15m, 4h, daily: fixed length, volatility and
seeds). The output is one row per strategy, the z of the Sharpe change for each trait, plus a similarity score
(cosine) between rows. It's in [dna_out/fingerprints.md](dna_out/fingerprints.md):

| strategy | template | mean reversion | trend persistence | short trends (~5 bars) | long trends (~100 bars) | periodicity | crash gaps | up gaps | vol clustering |
|---|---|---|---|---|---|---|---|---|---|
| MA 20/80 | 15m | −4.3 | +3.7 | +2.5 | +4.5 | −3.7 | +0.2 | −1.0 | +0.2 |
| EMACross | 15m | −3.3 | +2.1 | +1.7 | +0.2 | −1.1 | −0.8 | −1.3 | +1.0 |
| Donchian | 4h | −5.8 | +5.5 | +8.1 | +4.0 | −7.0 | +0.0 | +0.2 | +0.6 |
| RSI2 | daily | +2.6 | −6.7 | −12.9 | −0.8 | −6.5 | −1.5 | −2.3 | −0.3 |

The three trend followers come out at similarity +0.79 to +0.89, and −0.59 to −0.88 against RSI2.

Before you read much into it:
- **Trend length is what tells trend followers apart.** The first version only had mean reversion and trend
  persistence, which are nearly mirror images, so it could only say "trend follower or mean reverter": MA and
  EMACross scored +0.94 and got a "same bet?" flag. Two dials now add trends of one typical length, short (~5 bars)
  or long (~100 bars), at the same total strength. In the self-test, MA 10/40 scores short +8.5 and long +4.9, and
  MA 40/160 short +0.5 and long +7.5. EMACross turns out to need short trends (long trends do nothing for it), while
  MA 20/80 leans on long ones, so the pair drops to +0.79. RSI2 is hurt badly by short trends (−12.9) and not by long
  ones.
- **Up gaps** mirror the crash-gap dial with every gap up. They hit short trades and the stops above them. None of
  the built-ins clearly depends on them yet.
- **Periodicity is shown but left out of the similarity score.** The self-test exposed it: near-identical MAs flip
  sign on it (20/80 z −3.7, 22/88 +4.1, 18/72 −8.6), because it measures resonance between the MA window and the
  cycle period, not the bet. Real markets show no return periodicity above noise anyway. This decision came after
  seeing the self-test, so treat it as a fix, not a prediction.
- **Compare within a template.** z grows with series length and seed count, so across templates only the shape
  compares.
- **It says nothing about profit.**

```
python fingerprint.py ma emacross donchian rsi2                       # the built-ins
python fingerprint.py --strategy my_file.py:my_strategy --template 15m  # add yours to the library
```

## Layer 4: real-market reality check

- **`validate_macro.py`, the main test:**
  - Data: about 20 years of daily SPY, GLD, TLT, EURUSD and BTC (since 2014) from Yahoo's keyless chart endpoint.
  - Predictions are locked first by daily profiles on the SPY template.
  - Tests: 48 pooled 500-bar windows (raw and demeaned within each asset), plus 10-year halves with pooled win rates.
  - Covers MA, Donchian and RSI2. EMACross's New York session filter never fires on daily bars.
  - Run: `python validate_macro.py --fetch`, then `--profile ma|donchian|rsi2`, then a plain run, which writes
    `dna_out/validate_macro.md`.
- **`validate_real.py`, a smaller test on the report markets:**
  - Run: `python validate_real.py [ma donchian rsi2 emacross]`, then `python validate_real.py --report`.
  - It is underpowered: on BTC 15m each half is about 0.3 years, so the Sharpe standard error is about 1.9.

Both tests run the same two checks:
- **Regime match:** each real series is cut into windows; each window's traits are measured and compared with the
  sign the profile predicted (Spearman rho and the top-minus-bottom quartile). **Spread/noise** compares the trait's
  spread across real windows with the estimator's spread on random walks. Near 1, no match can be expected.
- **Blind intervention:** one textbook default per profile note, fixed before any real result, with an inverted
  control, scored on the first and second half of the data. The defaults are:
  - ADX14 > 20 (chop filter);
  - ADX14 < 25 (trend filter);
  - no entries for 5 bars after a move larger than 3 trailing sd;
  - inverse-ATR sizing.

  Gated strategies are rerun through `check()`.

<details>
<summary>Layer 4 details</summary>

- **Data:** ETFs are scaled by adjclose/close. Vendor spikes that open, close and fully reverse more than 3–5 sd away
  are dropped and counted (5 bars in EURUSD 2008).
- **Causality:** gates use the optional `gate=` argument in `strategies.py`; the default None leaves every strategy
  unchanged. A causality self-test checks that gates and weights computed on a truncated series equal the full-series
  values.
- **`validate_real.py` results:** windows are 500 bars, or 250 for SPY daily. On the public data, the Hurst signs lean
  the way the profile predicted for all 4 strategies. Only RSI2's Sharpe reaches p < 0.05 (rho −0.66, p 0.04, 10
  windows), and 1 hit in 24 tests at that level is what chance alone gives.

</details>

## Locked out-of-sample test (`oos.py`)
Layer 4's real data already existed when its predictions were made. `oos.py` closes that gap. On **2026-12-12** it
locked what each built-in strategy's profile predicts, in [dna_out/oos_lock.json](dna_out/oos_lock.json)
(SHA-256 `960b8c0ec675a8c64ea22d46ea06f296b985222c57879bc8aab05adb8935b8c2`), before any of the data it will be scored on
exists:

| strategy | market | scored windows | scoreable from |
|---|---|---|---|
| MA 20/80, EMACross | BTCUSDT 15m (Binance archive) | 500 bars, from 2027-01-01 to 2027-12-31 | 2028-01-07 |
| Donchian | BTCUSDT 4h | 500 bars, from 2027-01-01 to 2029-12-31 | 2030-01-07 |
| RSI2 | daily SPY, GLD, TLT, EURUSD, BTC (pooled) | 250 bars, from 2027-01-01 to 2029-12-31 | 2030-01-07 |

- **What's predicted:** the sign of the rank correlation between a window's Hurst exponent and its Sharpe (and max
  drawdown). Trend followers should do better in higher-Hurst windows, RSI2 worse. That makes 8 non-zero predictions.
  Volatility clustering and crash gaps were within noise for every strategy, so they predict nothing. The trend-length
  traits aren't predicted, because no per-window estimator for them has been validated yet.
- **The pass rule was fixed before scoring:** a one-sided sign test over all 8 predictions, so at least 7 of 8 in the
  predicted direction. Each prediction is also scored Match / Mismatch (p < 0.05) or Weak, as in Layer 4.
- **Commands:** `python oos.py verify` checks the lock's hash and whether the scoring code has changed since (if so,
  score with the commit that holds the lock). `python oos.py score` refuses a strategy until its period has ended;
  `--interim` scores what exists so far, labelled INTERIM, not the test.
- **Self-test:** `python oos_selftest.py` scores past BTC data, checks that flipping every predicted sign flips every
  verdict, and confirms that a lock is written once, that any edit to it changes its hash, and that nothing is scored
  early.

## Limits (read before quoting a result)
- **A pass rules out only large leaks.** On the four built-in strategies, a full one-bar look-ahead is caught every
  time, but a leak on 30% of trades is caught in 80% of seed sets for Donchian and in 0–40% for the other three. Leaks
  on 10% of trades are never caught. Optimistic fills are caught sooner, because they touch every trade: fills moved
  30% of the way to the bar's best price are always caught, and 10% only for Donchian. Noisy per-trade results hide
  small bugs, so read section 2 of each report before quoting a CLEAN.
- **The truncation test checks two cut points.** A look-ahead that happens to change no trade that closed shortly before
  either cut passes it. The sweep self-test hit this once, when a second planted bug thinned the trades near the cuts.
  The null test and the detection curve are the other lines of defence.
- **A pass means honest code, not an edge.** This applies to every part of the tester. The verdict also can't see
  process leaks: tuning on the test period, picking assets after the fact, or choosing a training window with hindsight.
- **Alien markets and dials are diagnosis only.** They have real structure, so profit or loss on them is not a bug, and
  they never feed the verdict.
- **The calendar is borrowed.** An alien "4h" candle sits on a 15-minute, 4-hour or daily bar of the real market. A
  daily cycle becomes a 6-bar cycle whatever the bars are labelled, and session filters (for example, New York hours)
  see arbitrary labels.
- **Most aliens carry more than one pathology.** Tides and grid are also strongly mean-reverting, and seismic is both
  fat-tailed and extremely mean-reverting.
- **Fat tails need gaps to bite.** Synthetic candles move continuously inside a candle, so a stop on Student-t tails
  always fills at its own level. Only crash gaps jump a stop, which is why the profile uses them.
- **Real-market windows are contemporaneous.** Each window's trait is measured on the same bars it is scored on, so
  layer 4 shows association, not a forecast.
- **One symbol at a time.** `check()` tests a single series. Multi-asset and panel pipelines have an extra leak class
  that it can't see: misaligned timestamps across markets, for example trading a US open off a bar that closed later
  elsewhere.
- **Calendars from outside the data are invisible.** Synthetic and alien bars reuse your data's timestamps, so holidays,
  half-days and session changes in the data stay in. Any calendar derived from the bars' own timestamps is also covered
  by the truncation test.
  - A schedule from outside the data (a hardcoded close time, or a holiday or expiry library) is the same in every run,
    and knowing it earns nothing on a random walk. A schedule that was only published later therefore passes every test.
  - Check such code by reading it; for example, the built-in EMACross hardcodes the 09:30–16:00 New York session.
  - A calendar truncation test (change the schedule only after a cut date, then confirm no earlier trade changes) is
    possible when the calendar is passed in as data.

<details>
<summary>Detailed caveats</summary>

- **Fingerprints depend on the window.** The report re-measures them on the bars actually used. For example, the last
  ~2,500 seismic hours are dominated by the 12.4-hour earth tide, not by earthquakes.
- **Alien details:**
  - The seismic level is zero-mean ground velocity: excess kurtosis ~3,000 and lag-1 autocorrelation −0.6.
  - The river has even fatter tails; one storm (Helene, Sept 2024) dominates it.
- **Hurst is shown only inside [0, 1].** The estimator is the aggregated variance of per-bar log returns. On a
  stationary, zero-mean level such as seismic ground velocity, those returns are over-differenced, and the raw estimate
  falls below 0. Tables then show "N/A (stationary/oscillatory; raw est. …)", and the raw value stays in `hurst_raw`.
  - For seismic this holds at every cadence measured on the full series: 1h −1.03, 4h −0.70, daily −1.46.
  - The value depends on the window: RSI2's run on the last 2,518 hourly bars measures 0.27, inside the range.
- **The dials don't reach the river or seismic tails.** Those signals measure kurtosis of 3,000 to 8,000; the profile
  doses at about 75.
- **Gap-through positive control** (`dials_selftest.py`): a tight-stop strategy's worst loss stays exactly at the stop
  on Student-t tails, and its drawdown even shrinks. On crash gaps the stop is jumped (worst trade −11 R) and the
  drawdown deepens (+6.8 pp, z +2.9).
- **Drift-free dials can still shift the Sharpe.** The Sharpe is a ratio over one finite path, so path-dependent exits
  and skewed returns can move it. On the current public templates, the crash-gap and volatility-clustering rows are
  within seed noise for all four strategies; the result depends on the template.
- **Sample kurtosis is unstable at these tails.** The `dose` column states the target; the `measured` column states
  what the run seeds actually had.
- **The profile measures sensitivity, not an edge.** A dial that helps shows what kind of market the strategy needs,
  not that the real market is that kind. Compare with the real market's measured fingerprint.
- **Cycle periods are relative.** The chart's dial cycles at 24 bars, while the aliens cycle at 6 bars (temperature,
  grid) or 12.4 bars (tides). Read the cycle dial as a direction, not a calibration.
- **R per trade is unreliable on flat signals.** R is measured against ATR14 at entry, which is close to zero on a
  flat stretch. Every DNA row therefore carries compounded Sharpe and max drawdown, and R/trade shows
  "N/A (ATR collapse)" when either:
  - more than half the bars are flat (|r| < 0.1 sd); or
  - more than 10% of trades enter with ATR14/close below 0.1 × the median non-zero (high−low)/close.
- **Extreme Sharpes can be real.** MA's −209 on tides is a nearly deterministic oscillation that the strategy loses on
  every cycle.
- **Low-N rows are flagged, not summarised.** Rows with fewer than 30 trades are flagged "low-N (n=…)", greyed on
  every chart and left out of every summary.
- **Pooled rows mix cross-asset differences.** The within-asset columns in layer 4 remove them.

</details>

## Roadmap
In order. Finished items stay on the list, struck out, with where to find them.
1. ~~**A detection curve.** The planted-lookahead control was full-strength, so a CLEAN verdict only ruled out a leak
   that large. Plant weaker leaks and report how often each is caught.~~ **Done:** `detection_curve()`, section 2 of
   every report.
2. ~~**Graded fill and delay controls.** Plant a known small violation in the fill audit and the delay test and check
   that it trips.~~ **Done for fills:** the audit trips on one fill 0.001% outside its bar, and optimistic fills
   inside the bar (which it can't see) have their own curve, `detection_curve(kind='fill')`. **Dropped for delay:**
   the delay test runs on the null markets, where any profit at lag 0 is already caught by the null test, so a
   planted delay bug would only re-measure the null test. A lag curve on real data (does the edge fade smoothly or
   fall off a cliff after one bar?) would be the useful version, as information only.
3. ~~**Parameter sweeps on the null markets.** Every parameter setting must earn about zero on a null market, not only
   the default. A bug that only appears at some settings (a lookback that lines up with an indexing error, or a stop
   multiple that triggers a same-bar fill) would then be caught. This tests the code across its parameter space; it
   does not search for the best parameters.~~ **Done:** `sweep()`, section 5 of every report.
4. ~~**Comparable strategy fingerprints.** A fixed reference template, one row per strategy, and a library starting
   with the four built-ins.~~ **Done:** `fingerprint.py`, [dna_out/fingerprints.md](dna_out/fingerprints.md).
5. ~~**Sharper fingerprints.** The first version only separates trend followers from mean reverters. Telling two trend
   followers apart needs traits on other axes, such as holding-time sensitivity, reaction to gaps of each sign, or the
   volatility clustering × trend interaction from item 7.~~ **Done:** trend-length dials (short ~5 bars, long ~100
   bars) and an up-gap dial, in every profile, fingerprint and report. Holding-time sensitivity is left: trend length
   covers most of what it would show.
6. ~~**A truly out-of-sample test.** Lock the profile's predictions now, with a date, and score them on market data
   that doesn't exist yet. Layer 4's halves were already in the data when the predictions were made.~~ **Locked
   2026-12-12:** `oos.py`, [dna_out/oos_lock.json](dna_out/oos_lock.json). First score in January 2028.
7. **Interaction experiments.** Combine dials (`synth()` already accepts several at once), starting with volatility
   clustering × the others. The real-data check found that volatility clustering varies across real windows while
   Hurst barely does.

Out of scope, on purpose:
- **Selection bias from parameter searches** (deflated Sharpe and similar). That is a process leak, which this
  verdict cannot see; it belongs in a separate overfitting tool. `check()` does split alpha across strategies
  (`n_tests`) and reruns on fresh seeds before calling a bug.
- **Execution realism** (spreads, slippage, partial fills). These matter for profitability, not for catching
  lookahead: costs only push random-walk results down. `check()` has a `cost` parameter, a fill audit and a one-bar
  delay test.

## Data sources, attribution and licences
Raw data is cached locally and never committed: `alien_cache/` and `real_cache/` are git-ignored and are recreated on
first use.
- **Weather:** "Weather data: Open-Meteo.com". The licence is CC BY 4.0, so attribution is required on every output
  (`aliens.CREDITS`). The underlying data is ERA5 reanalysis.
- **Seismic:** IU (GSN) network via EarthScope Consortium FDSN web services. Cite the network as doi:10.7914/SN/IU and
  credit the EarthScope Consortium data services.
- **Tides (NOAA CO-OPS), river (USGS NWIS) and grid (US EIA):** US government data, in the public domain. Credit is
  given.
- **Real markets:** all public and keyless, and never redistributed:
  - BTCUSDT spot klines from Binance's public archive (data.binance.vision): 1h resampled to 4h, 2019-08-20 to
    2026-11 (Donchian), and 15m, the 20,000 bars to 2026-11-30 (MA and EMACross);
  - Yahoo Finance daily, used for research only: SPY 2013–22 (RSI2) and the layer-4 assets.

  The intraday reference is BTC because no keyless equity-index intraday feed passed the data checks:
  - Yahoo's NQ=F hourly bars carry quarterly roll gaps (+2.6% to +2.9% on expiry Fridays) and vendor spikes.
  - QQQ with extended hours has 58% zero-volume bars and a +21% print.
  - QQQ regular-hours bars have no 16:00 bar, so EMACross's session exit would never fire.

  Nothing is interpolated.

## Self-tests
- `python dials_selftest.py` needs no market data. It covers the dials, the candle builder, compounded equity, the
  jump dial, the tight-stop positive control, and bit-identical synth defaults by hash.
- `selftest.py` and `blackbox_selftest.py` take a 15m OHLC CSV.
  `python aliens.py real-csv "BTC 15m" btc15m.csv` writes one from public data, then run
  `python selftest.py btc15m.csv`.
- `blackbox_bars_selftest.py` and `mtf_selftest.py` take a generated pack; the MTF pack is built from an m5 CSV you
  supply.
- `python fingerprint_selftest.py` needs no market data (about 2 minutes). Near-identical MAs (20/80, 22/88) must match more
  closely than either matches RSI2, and a trend follower and a mean reverter must land on opposite sides.
- Gates and sizing in `validate_real.py` / `validate_macro.py` run a truncation causality self-test on every run.
