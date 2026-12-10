# null-markets

Runs your backtest, unchanged, on markets that can't exist. Random walks, where no profit is possible, catch lookahead
and other bugs before you spend out-of-sample data. Then "alien markets" made from weather, tides, grid load, river
flow and seismic signals show what the code does on real, exaggerated pathologies.

![RSI2 strategy DNA: CLEAN verdict, sensitivity dials and alien markets](dna_out/dna_rsi2.png)
*One run of `dna.py`: the RSI2 strategy is CLEAN on random walks. It earns in choppy, mean-reverting markets (left
panel, H < 0.5), bleeds in trends, and loses on tides and seismic signals.*

There are four layers. Each answers a different question, and the layers are never mixed:

| # | Layer | Data | Answers | Output |
|---|---|---|---|---|
| 1 | Random walks (`nullmarkets.check()`) | synthetic, no structure by construction | Is the code honest? Pass/fail verdict on bugs and look-ahead | CLEAN / BUG SUSPECTED / BUG / INCONCLUSIVE / TESTER INVALID |
| 2 | Alien Markets (`aliens.py`) | real physical series: weather, tides, grid load, river flow, seismic | What happens on real, exaggerated pathologies? A memorable stress test | diagnosis only |
| 3 | Isolated dials: the Signed Sensitivity Profile (`dna.py`) | random walk with ONE trait changed | Which trait does the code mechanically harvest (+) or break on (−)? (ΔSharpe, compounded ΔMaxDD) | diagnosis only |
| 4 | 20-year reality check (`validate_macro.py`, `validate_real.py`) | real daily markets, 5 asset classes | Do the dial findings show up in real markets, and do textbook fixes help? | `dna_out/validate_macro.md` |

A pass in layer 1 means honest code, not an edge. Layers 2 to 4 never feed the verdict.


**Evidence:** [EVIDENCE.md](EVIDENCE.md) records the verdicts on six real third-party pipelines, all predicted in advance and all correct, including one real bug caught. **Licence:** MIT ([LICENSE](LICENSE)); the ported example strategies keep their authors' MIT notices ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

### What the real data showed (layer 4, read this first)
The test used about 20 years of daily SPY, GLD, TLT and EURUSD, and BTC since 2014: 48 pooled 500-bar windows and 10
asset-halves. Predictions were locked in advance from daily profiles. Nothing was tuned.

- **Hurst barely varies in real markets.** Measured across 500-bar windows, it varies 1.4× (pooled) and 1.1× (within
  one asset) as much as the estimator's own noise on random walks. That cuts both ways:
  - it is why synthetic dials are needed to see what a strategy is built to harvest;
  - it is why lagging regime-timing filters have nothing to time.

  The Hurst signs lean the way the profile predicted, but none is significant.
- **Blind textbook fixes failed out of sample** over 10 asset-halves:
  - Donchian with an ADX14 > 20 chop filter had a lower Sharpe in 9/10 halves (p 0.02);
  - the RSI2 trend filter and post-shock lockout were coin flips against baseline;
  - inverse-ATR volatility sizing deepened MA's max drawdown in 9/10 halves (p 0.02), at an average weight of about 1.05×.

  The profile therefore gives **mechanical notes, not prescriptions**.
- **Volatility clustering is where real markets depart from the drift-free dials.**
  - Real volatility clustering varies for real: spread/noise is 2.6 to 3.0.
  - It went with a higher Sharpe for both a trend follower and a mean reverter:
    - MA: within-asset rho +0.40 (p 0.005);
    - RSI2: pooled rho +0.47 (p 0.001).
  - The drift-free, symmetric volatility-clustering dial stayed neutral for both.
  - Skew and the leverage effect don't explain this; the partial rho stays at +0.35 to +0.38.
  - On 15m intraday bars it does not show: on BTC 15m (40 windows), MA's vol-clustering rho is +0.13 (p 0.41). That is the
    same sign as the daily result, but not significant.

The two engineering warnings that held up are:
- a **phase-locked clock/session artifact**: on the 12-bar cycle, EMACross scored ΔSharpe +0.11 with the cycle locked to
  the calendar, against −0.63 with a random phase (paired z +2.4);
- **gap-through stop fragility**: in the tight-stop positive control, crash gaps jump the stop (worst trade −11 R)
  while continuous fat tails never do.

## Layer 1: random walks, the verdict
`nullmarkets.check(strategy, real_df)` runs the strategy, unchanged, on a set of checks:
- **Code checks:** a truncation test (no look-ahead) and a fill audit (fills inside the bar).
- **Controls:** random entries must come out at zero, and a planted look-ahead must be caught.
- **Null tests:** random walks with and without volatility clustering, with a fresh-seed rerun before any "bug" call.
- **Delay test:** entries one bar later.
- **Profile:** a persistence profile.

Synthetic candles have Brownian-bridge highs and lows, and the price is a martingale (σ²/2 drift correction).
Black-box mode (`blackbox.py`) scores the trades.csv of someone else's unchanged pipeline run on our files.

## Layer 2: Alien Markets, testing strategies on markets that can't exist

*What if we converted weather into candlesticks?*

Random walks stay the zero-structure control group, and they alone give the verdict. Alien Markets add a separate layer
of **diagnosis**. Real, non-financial physical signals are turned into candles. Each signal is chosen
because it exaggerates one market pathology, and the same strategy runs on them unchanged.

| Alien market | Exaggerates | Source (cached in `alien_cache/`) | Candle |
|---|---|---|---|
| temperature | mean reversion + daily/seasonal cycles | Open-Meteo archive (ERA5), Phoenix AZ, hourly, CC BY 4.0 | 4h |
| tides | rigid periodicity | NOAA CO-OPS 8410140 Eastport ME, 6-minute water level | 1h |
| grid | rigid daily + weekly periodicity | US EIA Hourly Electric Grid Monitor, Lower-48 demand | 4h |
| river | flat stretches + violent spikes | USGS 02336300 Peachtree Creek, Atlanta, 15-minute discharge | 1h |
| seismic | fat-tail spikes | IU (GSN) ANMO VHZ 0.1 Hz via EarthScope FDSN (doi:10.7914/SN/IU) | 1h |

Weather data: Open-Meteo.com.

**Every trait is measured, never assumed.** `python -I aliens.py fingerprint` writes `alien_fingerprint.md` with these
measures: Hurst, lag-1 autocorrelation, VR16, periodicity (the share of return variance in the strongest spectral peak, and
its period), excess kurtosis, the largest move in standard deviations, the share of flat bars, and volatility clustering
(lag-1 autocorrelation of |r|). The table also includes real markets and the synthetic dials for comparison.

**The X-ray: one dial per pathology.** Each dial changes ONE trait of the random walk and holds everything else fixed:

- **persistence** (`synth(H=...)`): fractional Brownian motion, H 0.1 to 0.7.
- **crash gaps** (`synth(jump_rate=..., jump_size=...)`): down-gaps at the open, compensated so the price stays a
  martingale, with variance matched. The chart sweeps excess kurtosis 10, 25, 50 and 75, the profile's dose. Continuous
  Student-t tails (`synth(tail_df=...)`) also exist, but they never jump a stop (see Limits).
- **periodicity** (`synth(cycle=..., period=...)`): the same random walk plus a deterministic sine, with the amplitude set in
  per-bar standard deviations.

`python -I dna.py <ma|donchian|rsi2|emacross>` runs one strategy on the real market, the random walks (the verdict, logic
unchanged), every alien market and every dial. It writes a table and a chart (`dna_out/`). Each alien market is drawn on
every dial's x-axis at its measured trait:

- If it lands on a dial's curve, that trait explains the result.
- If it lands far off every curve, something else is at work.

**City mode:** `python -I aliens.py city "<name>" [--pick N] [--candle 4h|1d]`. It geocodes the name, lists the matches
and asks when the name is ambiguous, then caches the readings per city. You can add the result to a report with
`dna.py ... --alien <csv>`. Open-Meteo is hourly, so only 4h or daily candles are allowed. Finer candles would need
interpolated readings, which fake straight-line trends, so they are refused.

### How a signal becomes a price
- The signal's **level** is the price. Using cumulative changes would turn most signals into near random walks.
- The level is standardised. Then log price = log(start) + k·z, where k makes the per-bar log-return standard deviation
  equal the real market's.
- Open and close are the first and last readings in each candle. High and low are the actual extreme readings.
- A candle with fewer than 4 readings is dropped, never filled in.
- The bars are laid on the last n timestamps of the real market's calendar.

## Layer 3: isolated dials, the Signed Sensitivity Profile (in `dna.py`)

The work is split into three jobs, kept strictly apart:

| Job | Data | Answers |
|---|---|---|
| Verdict | random walks | is the code honest (bugs, lookahead)? |
| Headline | raw alien markets | what happens on real physical pathologies? (intuitive, but every signal mixes several traits) |
| Profile | isolated synthetic dials | which ONE trait the code mechanically harvests or breaks on? |
| Reality check | real daily markets (layer 4) | does it show up in real data, and do textbook fixes help? |

**How the profile is built:**
- **Five rows**, each a dial that changes one trait of the random walk:
  - mean reversion (H 0.45);
  - trend persistence (H 0.55);
  - periodicity (5% of variance in a sine; periods 6, 12 and 24 bars are tested and the strongest is reported, since a
    strategy acts as a frequency filter). The sine's phase is drawn at random per seed, so a session filter can't lock
    onto one calendar phase. The report also prints the phase-locked result for comparison;
  - fat tails / jumps (`jump_rate`, `jump_size`): crash gaps at the open, compensated so the price stays a martingale.
    The continuous Student-t version (`tail_df`) is reported alongside;
  - volatility clustering (`regime`: a two-state volatility regime, drift-free, same mean variance).
- **Doses are equal and realistic.** Each is anchored to upper real-market regimes, never to alien extremes:
  - Hurst ±0.05, the spread of real markets in the fingerprint table (0.44–0.49);
  - excess kurtosis about 75, with half the per-bar variance in the jumps (jumps of about 12 sd at 0.33% of bars);
  - vol clustering of about 0.30 (lag-1 autocorrelation of |r|; the regime ratio is calibrated per run).
  - Real markets show no return periodicity above noise, so the 5% cycle dose is a stated stress, not an anchor.
  - Every dial keeps the real market's per-bar return variance.
- **Scored on the equity curve, not R per trade.** Each row is compared with the same-seed random walk:
  - Δ Sharpe (annualised, per-bar returns);
  - Δ max drawdown of the COMPOUNDED equity (the whole account at 1× in each position, so drawdowns stay within 0–100%),
    so a single blow-up isn't smoothed away by the Sharpe.
- **z** = the paired mean over seeds divided by its standard error. Rows with |z| < 2 are marked neutral and get no
  share.
- **Signed impact share** = ΔSharpe / Σ|ΔSharpe| over non-neutral rows with ≥ 30 pooled trades. The sign is kept. Neutral
  rows show "— (neutral)"; rows under 30 trades are flagged low-confidence and excluded.
- **Mechanical notes, not prescriptions.** Each signed row describes what the code does. These notes are not
  market-timing filters: the textbook filters derived from them failed out of sample (layer 4).

| Trait | Sign | Mechanical note |
|---|---|---|
| Mean reversion | + / − | harvests bounded oscillations / bleeds in chop |
| Trend persistence | + / − | harvests directional persistence / bleeds in sustained trends |
| Periodicity (random phase) | + / − | information only: real markets show no return periodicity above noise |
| Volatility clustering | + / − | does better / worse when calm and turbulent stretches cluster |
| Fat tails (crash gaps) | + | positioned for large discontinuous moves |

  A row is also called fragility when its drawdown deepens significantly, even if its Sharpe doesn't drop. Only two
  notes are engineering **WARNINGS**, both validated:
  - **phase-locked clock/session artifact**: the cycle row's ΔSharpe with the phase locked to the calendar differs from
    the random-phase result (paired |z| ≥ 2.4 at any of the three periods, Bonferroni, and a gap of at least 0.25 Sharpe);
  - **gap-through stop fragility**: the crash-gap row is significantly negative, the mechanism shown by the tight-stop
    positive control.

## Layer 4: real-market reality check

### First pass (`validate_real.py`): the report markets
This pass is underpowered: the BTC 15m halves are about 0.3 years each, so the Sharpe standard error is about 1.9.
`python -I validate_real.py [ma donchian rsi2 emacross] [--no-check]`, then `python -I validate_real.py --report`, writes
`dna_out/validate_real.md`. It runs two tests:
- **Regime match.** Each real series is cut into non-overlapping windows: 500 bars, or 250 for SPY daily. The profile's
  fingerprint estimators measure each window's traits. Spearman rho and the top-minus-bottom quartile difference are
  compared with the sign the profile predicted. The **spread/noise** column compares the trait's spread across real windows
  with the same estimator's spread on random-walk windows. Near 1, the windows don't really differ in that trait, so no
  match can be expected. On the public data, the Hurst signs lean the way the profile predicted in all 4 strategies.
  Only RSI2's Sharpe reaches p < 0.05 (rho −0.66, p 0.04, 10 windows), and 1 in 24 tests at that level is what chance
  alone gives.
- **Blind intervention.** One textbook default per DNA action, fixed before any real result, with the inverted gate as the
  negative control. It is scored on the first and second half of the real data:
  - ADX14 > 20 (chop filter);
  - ADX14 < 25 (trend filter);
  - no entries for 5 bars after a move larger than 3 trailing sd;
  - inverse-ATR sizing.

  Gated strategies are rerun through `check()`. A causality self-test checks that gates and weights computed on a
  truncated series equal the full-series values.

### High-power version (`validate_macro.py`)
 It uses about 20 years of daily bars for SPY, GLD, TLT and EURUSD, and BTC
since 2014, from Yahoo's keyless chart endpoint.
- **Data:** cached in `real_cache/`, which is git-ignored. ETFs are scaled by adjclose/close. Vendor spikes that open, close
  and fully reverse more than 3–5 sd away are dropped and counted (5 bars in EURUSD 2008).
- **Predictions:** locked first by daily profiles on the SPY template (`--profile <s>`).
- **Tests:** 48 pooled 500-bar windows, raw and demeaned within each asset, plus 10-year halves with pooled win rates.
- **Coverage:** MA, Donchian and RSI2 only. EMACross's New York session filter never fires on daily bars.
- **Run order:** `--fetch`, then `--profile ma|donchian|rsi2`, then a plain run, which writes `dna_out/validate_macro.md`.

Gates use the optional `gate=` argument in `strategies.py`. The default None leaves every strategy unchanged.

## Limits (read before quoting a result)
- **Diagnosis only.** Alien markets have real structure, so profit or loss on them is not a bug. They never feed the
  verdict.
- **A pass means honest code, not an edge.** This applies to every part of the tester.
- **The calendar is borrowed.** An alien "4h" candle sits on a 15-minute, 4-hour or daily bar of the real market. A daily cycle
  becomes a 6-bar cycle whatever the bars are labelled. Session filters (for example, New York hours) see arbitrary
  labels.
- **Fingerprints depend on the window.** The report re-measures them on the bars actually used. For example, the last
  ~2,500 seismic hours are dominated by the 12.4-hour earth tide, not by earthquakes.
- **Most aliens carry more than one pathology:**
  - The tides and grid signals are also strongly mean-reverting.
  - The seismic level is zero-mean ground velocity. It is fat-tailed (excess kurtosis ~3,000), and it is also extreme
    mean reversion (lag-1 autocorrelation −0.6).
  - The river has even fatter tails than the seismic signal; one storm (Helene, Sept 2024) dominates it.
  - **Hurst is shown only inside [0, 1].** The estimator is applied the same way everywhere: aggregated variance of
    per-bar log returns. On a stationary, zero-mean level such as seismic ground velocity, those returns are
    over-differenced, and the raw estimate falls below 0. Tables then show "N/A (stationary/oscillatory; raw est. …)",
    and the raw value stays in `hurst_raw`.

    For seismic this holds at every cadence measured on the full series: 1h −1.03, 4h −0.70, daily −1.46. Resampling
    does not bring it back into range, because ground velocity is a stationary level at all of these scales. The value
    also depends on the window: RSI2's run on the last 2,518 hourly bars measures 0.27, inside the range.
- **The dials don't reach the river or seismic tails.** The alien signals measure kurtosis of 3,000 to 8,000. The
  profile deliberately doses at about 75 instead.
- **Fat tails need gaps to bite.** Synthetic candles open at the previous close and move continuously inside a candle,
  so with Student-t tails (`tail_df`) a stop is always filled at its own level. In the positive control
  (`dials_selftest.py`), a tight-stop strategy's worst loss stays exactly at the stop on Student-t tails, and its
  drawdown even shrinks. On crash gaps the stop is jumped (worst trade −11 R) and the drawdown deepens (+6.8 pp,
  z +2.9). That is why the profile's fat-tail row uses gaps.
- **Drift-free dials can still shift the Sharpe.** The Sharpe is a ratio measured over one finite path, so
  path-dependent entries and exits and skewed returns can move it, and drawdown moves with them. On the current public
  templates, though, the crash-gap and volatility-clustering rows are within seed noise for all four strategies. The
  result depends on the template the dials are built on.
- **Sample kurtosis is unstable at these tails.** The `dose` column states the target; the `measured` column states what
  the run seeds actually had.
- **The profile measures sensitivity, not an edge.** A dial that helps the strategy shows what kind of market it needs.
  It doesn't show that the real market is that kind; compare with the measured fingerprint of the real market.
- **The periodicity dial cycles at 24 bars.** The aliens cycle at 6 bars (temperature, grid) or 12.4 bars (tides). A
  strategy's response depends on the period relative to its lookbacks, so read the cycle dial as a direction, not a
  calibration.
- **R per trade explodes on flat signals, so every row also carries compounded Sharpe and max drawdown.** R is
  measured against ATR14 at entry. On a flat stretch the ATR is close to zero, so the river's R values used to run to
  ±100. Every row of the DNA table now has the profile's compounded Sharpe and MaxDD. R per trade is kept only for
  comparison with `check()`, and it shows "N/A (ATR collapse)" when either:
  - more than half the bars are flat (|r| < 0.1 sd); or
  - more than 10% of trades enter with ATR14/close below 0.1 × the median non-zero (high−low)/close.

  The Sharpe can still be extreme, for example MA's −209 on tides. That figure is real: a nearly deterministic
  oscillation that the strategy loses on every cycle.
- **Low-N rows are flagged, not summarised.** Any row with fewer than 30 trades is flagged "low-N (n=…)", the same guard
  the profile uses. Low-N rows are greyed on every Sharpe chart and left out of every summary. ATR collapse voids only
  the R/trade column; that row's compounded Sharpe and MaxDD still stand.
- **Real-market windows are contemporaneous.** In layer 4, each window's trait is measured on the same bars it is scored
  on, so it shows association, not a forecast. Pooled rows mix cross-asset differences; the within-asset columns
  remove them.

## Data sources, attribution and licences
Raw data is cached locally and never committed: `alien_cache/` and `real_cache/` are git-ignored, and `aliens.py` /
`validate_macro.py --fetch` recreate them.
- **Weather:** "Weather data: Open-Meteo.com". The licence is CC BY 4.0, so attribution is required on every output
  (`aliens.CREDITS`). The underlying data is ERA5 reanalysis.
- **Seismic:** IU (GSN) network via EarthScope Consortium FDSN web services. Cite the network as doi:10.7914/SN/IU and
  credit the EarthScope Consortium data services.
- **Tides (NOAA CO-OPS), river (USGS NWIS) and grid (US EIA):** US government data, in the public domain. Credit is
  given.
- **Real markets:** all public and keyless, fetched on first use into `real_cache/`, and never redistributed:
  - BTCUSDT spot klines from Binance's public archive (data.binance.vision): 1h resampled to 4h, 2019-08-20 to
    2026-11 (Donchian), and 15m, the 20,000 bars to 2026-11-30 (MA and EMACross);
  - Yahoo Finance daily, used for research only: SPY 2013–22 (RSI2) and the layer-4 assets.

  The intraday reference is BTC because no keyless equity-index intraday feed passed the data checks. Yahoo's NQ=F hourly
  bars carry quarterly roll gaps (+2.6% to +2.9% on expiry Fridays) and vendor spikes. QQQ with extended hours has 58%
  zero-volume bars and a +21% print. QQQ regular-hours bars have no 16:00 bar, so EMACross's session exit would never
  fire. Nothing is interpolated.

  `dials_selftest.py` needs no market data. `selftest.py` and `blackbox_selftest.py` take a 15m OHLC CSV:
  `python -I aliens.py real-csv "BTC 15m" btc15m.csv` writes one from the public cache. The MTF pack is built from an m5
  CSV you supply.

## Self-tests
`python dials_selftest.py` covers the dials, candle builder, compounded equity, jump dial, tight-stop positive control,
and bit-identical synth defaults by hash. The other self-tests are `python selftest.py btc15m.csv`,
`blackbox_selftest.py`, `blackbox_bars_selftest.py` and `mtf_selftest.py`. Gates and sizing in
`validate_real.py` / `validate_macro.py` also run a truncation causality self-test on every run.
