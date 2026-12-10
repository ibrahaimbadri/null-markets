"""Black-box mode must get known pipelines right, through files only: pack -> each 'pipeline' writes its own trades.csv per
CSV (reading the CSV back, as a user's engine would) -> score. Same 7 cases as selftest.py.
open-fill cases write bar OPEN times; the close-fill cases write bar CLOSE times (exercises --time-is auto).
usage: python blackbox_selftest.py <15m CSV with time,open,high,low,close,volume> <work dir>"""
import sys, pathlib, shutil, pandas as pd
import blackbox as BB
from testcases import ma

real = BB.read_real(sys.argv[1]).iloc[-20000:].reset_index(drop=True)
W = pathlib.Path(sys.argv[2]); pk = W / 'pack'
if not (pk / 'MANIFEST.csv').exists(): BB.pack(real, pk, seeds=20)
names = pd.read_csv(pk / 'MANIFEST.csv').file.str[:-4]
cases = {'clean': (dict(), 'CLEAN'), 'closefill': (dict(fill='close'), 'CLEAN'),
         'longonly': (dict(fill='close', long_only=True), 'CLEAN'), 'peek': (dict(peek=True), 'BUG'),
         'centered': (dict(centered=True), 'BUG'), 'bestfill': (dict(fill='best'), 'BUG'), 'outside': (dict(fill='outside'), 'BUG')}
ok = True
for case, (kw, want) in cases.items():
    runs = W / f'runs_{case}'; shutil.rmtree(runs, ignore_errors=True); runs.mkdir()
    for n in names:
        df = BB.read_real(pk / f'{n}.csv'); t = df.time
        sh = t.diff().median() if kw.get('fill') == 'close' else pd.Timedelta(0)   # close fills are stamped with the bar's close time
        tr = ma(df, **kw)
        pd.DataFrame({'Entry Time': [t[i] + sh for i, *_ in tr], 'Exit Time': [t[j] + sh for _, j, *_ in tr],
                      'Side': ['Long' if d > 0 else 'Short' for _, _, d, *_ in tr],
                      'Entry Price': [x[3] for x in tr], 'Exit Price': [x[4] for x in tr]}).to_csv(runs / f'{n}.csv', index=False)
    print(f'\n=== {case}')
    r = BB.score(pk, runs)
    hit = r['verdict'].startswith(want)
    want_ti = 'close' if kw.get('fill') == 'close' else 'open'
    print(f'>>> {case}: expected {want} (times read as {want_ti}), got {r["verdict"][:40]} (times read as {r["time_is"]}) -> '
          f'{"OK" if hit else "WRONG"}'); ok &= hit
print('\nBLACKBOX SELFTEST', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
