"""The tester must get known cases right before it is used on anything else.
  generator : random walk H ~ 0.5, fBm hits its target H, candles consistent (low <= open/close <= high)
  clean     : honest MA crossover (next-open fills)           -> CLEAN
  peek      : same, signal uses the next bar's close          -> BUG SUSPECTED (or BUG via truncation)
  centered  : indicator computed with a centred window         -> BUG (truncation)
  badfill   : longs filled at the bar's low, shorts at its high -> BUG (fills) - wait: inside the bar, so it is optimistic
              but legal for the audit; caught instead by the null test (profit on chance)
  outside   : fills 0.1% beyond the bar                         -> BUG (fills)
usage: python selftest.py <15m CSV with time,open,high,low,close,volume>"""
import sys, numpy as np, pandas as pd
import nullmarkets as N

real = pd.read_csv(sys.argv[1]); real['time'] = pd.to_datetime(real.time, utc=True, format='mixed').dt.tz_localize(None)
real = real.sort_values('time').drop_duplicates('time').reset_index(drop=True)
real = real.iloc[-20000:].reset_index(drop=True)   # ~ 10 months of 15m bars keeps the self-test quick

# generator checks
for H in (0.3, 0.5, 0.7):
    hs = [N.hurst(N.synth(real, H, s).close.values) for s in range(3)]
    print(f'generator H {H}: measured {np.mean(hs):.3f} +- {np.std(hs):.3f}'); assert abs(np.mean(hs) - H) < 0.05
g = N.synth(real, 0.5, 1); assert (g.low <= np.minimum(g.open, g.close) + 1e-12).all() and (g.high >= np.maximum(g.open, g.close) - 1e-12).all()


from testcases import ma


cases = {'clean': (lambda df, delay=0: ma(df, delay), 'CLEAN'),
         'closefill': (lambda df, delay=0: ma(df, delay, fill='close'), 'CLEAN'),
         'longonly': (lambda df, delay=0: ma(df, delay, fill='close', long_only=True), 'CLEAN'),
         'peek': (lambda df, delay=0: ma(df, delay, peek=True), 'BUG'),
         'centered': (lambda df, delay=0: ma(df, delay, centered=True), 'BUG'),
         'bestfill': (lambda df, delay=0: ma(df, delay, fill='best'), 'BUG'),
         'outside': (lambda df, delay=0: ma(df, delay, fill='outside'), 'BUG')}
ok = True
for name, (fn, want) in cases.items():
    r = N.check(fn, real, name, seeds=20, n_tests=len(cases), dial=(0.4, 0.5, 0.6), dial_seeds=3)
    hit = r['verdict'].startswith(want) if want == 'CLEAN' else r['verdict'].startswith(('BUG', 'BUG SUSPECTED'))
    print(f'>>> {name}: expected {want}, got: {r["verdict"]} -> {"OK" if hit else "WRONG"}'); ok &= hit
print('\nSELFTEST', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
