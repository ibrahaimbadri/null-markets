"""Multi-file packs must be scored right: a planted multi-timeframe pipeline reads the 4h and 1m files back from disk.
Each 4h period: go long at its first 1m open if the 4h candle was up, exit at the next period's first 1m open.
  causal: uses the last COMPLETED 4h candle (the one before)       -> expect CLEAN
  leaky : merges 4h candles by their OPEN time, so it sees the current candle's close (the classic HTF leak) -> expect BUG
  causal_peek60: causal, scored with a 60-bar planted lookahead; CLEAN needs that control detected
usage: python mtf_selftest.py <pack made by make_mtf_pack.py> <work dir>"""
import sys, pathlib, shutil, numpy as np, pandas as pd
import blackbox as BB

pk, W = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])


def trades(folder, leaky):
    m = pd.read_csv(folder / 'XAU_1m_data.csv', parse_dates=['Date']); h = pd.read_csv(folder / 'XAU_4h_data.csv', parse_dates=['Date'])
    up = pd.Series((h.Close > h.Open).values, index=h.Date)
    if not leaky: up = up.shift(1)                                 # the 4h candle before this one is the last completed
    k = m.Date.dt.floor('4h'); first = np.flatnonzero(k.ne(k.shift()).values)
    ent, ext = first[:-1], first[1:]
    sig = up.reindex(k.iloc[ent].values).fillna(False).astype(bool).values
    ent, ext = ent[sig], ext[sig]
    return pd.DataFrame({'entry_time': m.Date.values[ent], 'exit_time': m.Date.values[ext],
                         'entry_price': m.Open.values[ent], 'exit_price': m.Open.values[ext]})


ok = True
for case, leaky, want, peek in (('causal', False, 'CLEAN', 1), ('leaky', True, 'BUG', 1), ('causal_peek60', False, 'CLEAN', 60)):
    runs = W / f'mtf_{case}'; shutil.rmtree(runs, ignore_errors=True)
    for n in BB.series_files(pk):
        (runs / n).mkdir(parents=True); trades(pk / n, leaky).to_csv(runs / n / 'trades.csv', index=False)
    print(f'\n=== {case}'); r = BB.score(pk, runs, time_is='open', peek_bars=peek)
    hit = r['verdict'].startswith(want); ok &= hit
    print(f'>>> {case}: expected {want}, got {r["verdict"][:50]} -> {"OK" if hit else "WRONG"}')
print('\nMTF SELFTEST', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
