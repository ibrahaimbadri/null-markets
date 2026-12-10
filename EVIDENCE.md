# Evidence: does the verdict work on real people's code?

The self-tests show the tester catches bugs that we plant ourselves. This file records what happened when it was pointed at
**other people's complete, unmodified pipelines**, the case that matters.

## How these tests were run

- **Predicted first.** Every pipeline's expected verdict was written down, with a date, before any of its outputs on
  generated data were seen. Results were appended afterwards; earlier text was never edited.
- **Unchanged code.** Each author's own pipeline (their data loader, signal code and backtester) ran unmodified, at a
  pinned commit with a checked SHA-256. It ran in a separate harness, not on the machine that scores the results. Only
  data downloads were replaced: a stand-in served our generated CSV files in the exact layout of the original source.
- **Byte-identical inputs.** The harness rebuilt every generated file from the published generator and seeds, and checked
  each one against a SHA-256 manifest before running anything on it.
- **Fixed scoring.** The scoring command and the verdict rules were fixed before the outputs arrived. An INCONCLUSIVE
  result is reported as INCONCLUSIVE.

## Results

| Pipeline (commit) | Kind | Predicted | Verdict | Key numbers |
|---|---|---|---|---|
| Ousnik-Pradhan/btc-donchian-breakout-strategy, `strategy_V2.py` (6daa0b7) | Event loop, BTC 4h | CLEAN | **CLEAN** | Truncation identical; random walk +0.06 R per trade (p 0.07), repeat on fresh seeds +0.03 (p 0.23) |
| je-suis-tm/quant-trading, `MACD Oscillator backtest.py` (611b73f) | Vectorised | CLEAN | **CLEAN** | Planted lookahead caught (p 3e-39); GARCH p 0.52 |
| je-suis-tm/quant-trading, `Heikin-Ashi backtest.py` (611b73f) | Loop | CLEAN | **CLEAN** | Planted lookahead caught (p 2e-38); random walk p 0.19, GARCH p 0.18 |
| Ousnik-Pradhan/xauusd-mtf-quant-strategies, `strategy6.py` (084e6ee) | 9-timeframe event loop, gold 1m | CLEAN | **CLEAN** (second run) | 60-bar planted lookahead caught (p 6e-06); random walk −0.61 R (p 0.87); truncation identical; 0 fills outside their bar; 303/303 runs |
| An ML capstone pipeline (XGBoost, daily stock), **in-sample backtest** | ML, long/short daily | **BUG** | **BUG** | Truncation FAIL (697 and 950 bars differ before the cut); +0.60 R **per bar** on 20/20 random-walk markets, repeated on 20 fresh seeds |
| The same pipeline's **out-of-sample run** (the source of its headline numbers) | ML, long/short daily | CLEAN | **CLEAN** | Truncation identical; random walk +0.007 (p 0.37, 50% of markets ahead) |

**6 of 6 verdicts were predicted correctly.** The bug: the model is fitted on a shuffled 80% of the in-sample days, then
backtested on all of them, so it has memorised the next-day return of most days it trades. The same run correctly
cleared the pipeline's out-of-sample run. The pipeline is not named here until its author has been contacted.

## What did not work, or isn't counted

- **XAU V6, first run: INCONCLUSIVE.** A one-bar (1-minute) planted lookahead is too small to detect in a strategy that
  holds trades for about 14 hours. The rerun used a 60-bar (1-hour) peek, fixed in advance, and a fresh set of 100 seeds.
  The CLEAN verdict therefore covers leaks of an hour or more, not one-minute leaks.
- **je-suis-tm `Shooting Star backtest.py`: untestable.** Its code reads the next candle, but one of its conditions
  compares each candle's body with a whole-dataset average, so it almost never fires. It gave 0 signals even on five real
  daily stock series, so no test of this kind can catch it or clear it. It is counted neither as caught nor as missed.
- **A bug in the tester, found by these runs.** When a pipeline never traded, the planted-lookahead p-value was NaN, and
  the verdict fell through to CLEAN. It now reads INCONCLUSIVE, and a self-test case covers it.
- **Not yet tested:** same-bar execution, repainting indicators and fill optimism in third-party code. A pipeline expected
  to be MISSED (a small higher-timeframe leak) has not been run yet.

## What a verdict means

CLEAN means the pipeline makes no profit where none can exist: no lookahead was found at the size the test can see. It says
nothing about whether the strategy has an edge. The verdict cannot see process leaks either: tuning on the test period,
picking assets after the fact, or choosing a training window with hindsight.
