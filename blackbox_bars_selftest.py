"""Black-box mode, per-bar output (vectorised backtests), must get known pipelines right through files only.
MA 20/80 sign as the position; the classic bug is strategy_return = position[t] x return[t] (no one-bar lag).
usage: python blackbox_bars_selftest.py <pack dir made by blackbox.py pack> <work dir>"""
import sys, pathlib, shutil, numpy as np, pandas as pd
import blackbox as BB

pk, W = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
names = pd.read_csv(pk / 'MANIFEST.csv').file.str[:-4]


def pipeline(df, lag=True, centered=False, cols=('position', 'strategy_return'), never=False):
    c = df.close; f = c.rolling(20, center=centered).mean(); s = c.rolling(80, center=centered).mean()
    pos = np.sign(f - s).fillna(0.0) * (0 if never else 1); ret = c.pct_change().fillna(0.0)
    sr = (pos.shift(1).fillna(0.0) if lag else pos) * ret
    out = pd.DataFrame({'Date': df.time, 'position': pos, 'strategy_return': sr, 'equity': 10000 * (1 + sr).cumprod()})
    return out[['Date', *cols]]


cases = {'honest': (dict(), 'CLEAN'), 'positions_only': (dict(cols=('position',)), 'CLEAN'),
         'equity_only': (dict(cols=('equity',)), 'CLEAN'), 'unlagged': (dict(lag=False), 'BUG'),
         'unlagged_equity_only': (dict(lag=False, cols=('equity',)), 'BUG'), 'centered': (dict(centered=True), 'BUG'),
         'never_trades': (dict(never=True, cols=('position',)), 'INCONCLUSIVE')}
ok = True
for case, (kw, want) in cases.items():
    runs = W / f'bars_{case}'; shutil.rmtree(runs, ignore_errors=True)
    for n in names:
        (runs / n).mkdir(parents=True, exist_ok=True); pipeline(BB.read_real(pk / f'{n}.csv'), **kw).to_csv(runs / n / 'bars.csv', index=False)
    print(f'\n=== {case}'); r = BB.score_bars(pk, runs)
    hit = r['verdict'].startswith(want); ok &= hit
    print(f'>>> {case}: expected {want}, got {r["verdict"][:45]} -> {"OK" if hit else "WRONG"}')
print('\nBLACKBOX BARS SELFTEST', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
