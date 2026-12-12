"""Black-box mode: test a COMPLETE backtest pipeline (any language, any engine) without touching its code.

  1. pack   python blackbox.py pack  --real real.csv --out pack/   [--seeds 20] [--columns time=Date,open=Open,...] [--sig 8]
            Writes candle CSVs on the real file's own calendar and volatility, plus MANIFEST.csv and RUN_INSTRUCTIONS.md:
              real_full, real_cut50, real_cut75    the real data, and the same with the last 50% / 25% of rows deleted
              rw_s{0..2n-1}                        random walk (first n: the test, last n: fresh seeds for the repeat)
              garch_s{0..n-1}                      random walk + volatility clustering
              h{30..70}_s{0..2}                    Hurst dial (profile, information only)
  2. the user runs their unchanged pipeline on every CSV, saving each trade list as runs/<name>/trades.csv (or runs/<name>.csv)
  3. score  python blackbox.py score --pack pack/ --runs runs/ [--time-is auto|open|close] [--map entry_time=Col,...]
            Per-bar output instead of trades (vectorised backtests): runs/<name>/bars.csv with time and position and/or
            strategy_return and/or equity per bar (bar open times) -> truncation, controls, null + repeat, profile.
            Same checks and verdicts as nullmarkets.check(): truncation, fill audit, controls, null + repeat, profile,
            except the second null generator (shuffled real bars), which packs don't include yet.

Trade files: one row per trade; columns found by name (override with --map): entry time, exit time, entry price, exit price,
optional direction (long/buy/1 or short/sell/-1; absent = long), optional is_open/status (open trades are skipped).
Times are bar open or bar close times (--time-is; auto decides from the prices)."""
import argparse, hashlib, pathlib, re, sys
import numpy as np, pandas as pd
from scipy import stats
import nullmarkets as N

ALIASES = {'entry_time': ['entrytime', 'entrydate', 'entrydatetime', 'opentime', 'timein', 'datein', 'entry'],
           'exit_time': ['exittime', 'exitdate', 'exitdatetime', 'closetime', 'timeout', 'dateout', 'exit'],
           'entry_price': ['entryprice', 'priceentry', 'openprice', 'pricein', 'entrypx', 'avgentryprice'],
           'exit_price': ['exitprice', 'priceexit', 'closeprice', 'priceout', 'exitpx', 'avgexitprice'],
           'direction': ['direction', 'side', 'dir', 'type', 'position', 'marketposition'],
           'is_open': ['isopen', 'status']}
norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower())


# ---------------------------------------------------------------- pack
def read_real(path):
    d = pd.read_csv(path); d.columns = [norm(c) for c in d.columns]
    tcol = next(c for c in ('time', 'datetime', 'date', 'timestamp', 'opentime') if c in d.columns)
    d['time'] = pd.to_datetime(d[tcol], utc=True, format='mixed').dt.tz_localize(None)
    if 'volume' not in d.columns: d['volume'] = 1.0
    return d.sort_values('time').drop_duplicates('time')[['time', 'open', 'high', 'low', 'close', 'volume']].reset_index(drop=True)


def pack(real, out, seeds=20, columns=None, sig=8):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    cols = dict(c.split('=', 1) for c in columns.split(',')) if columns else \
        {k: k for k in ('time', 'open', 'high', 'low', 'close', 'volume')}
    sets = {'real_full': real, 'real_cut50': real.iloc[:len(real) // 2], 'real_cut75': real.iloc[:int(len(real) * 0.75)]}
    sets.update({f'rw_s{s}': N.synth(real, 0.5, s) for s in range(2 * seeds)})
    sets.update({f'garch_s{s}': N.synth(real, 0.5, 1000 + s, garch=True) for s in range(seeds)})
    sets.update({f'h{int(h * 100)}_s{s}': N.synth(real, h, 2000 + s) for h in (0.3, 0.4, 0.5, 0.6, 0.7) for s in range(3)})
    rows = []
    for name, d in sets.items():
        x = d.assign(time=pd.to_datetime(d.time).dt.strftime('%Y-%m-%d %H:%M:%S'))
        assert (x[['open', 'high', 'low', 'close']] > 0).all().all() and (x.high >= x[['open', 'close']].max(axis=1)).all()
        x = x[list(cols)].rename(columns=cols); f = out / f'{name}.csv'
        x.to_csv(f, index=False, float_format=f'%.{sig}g')
        rows.append((f.name, len(x), hashlib.sha256(f.read_bytes()).hexdigest()))
    pd.DataFrame(rows, columns=['file', 'rows', 'sha256']).to_csv(out / 'MANIFEST.csv', index=False)
    (out / 'RUN_INSTRUCTIONS.md').write_text(INSTR.format(n=len(rows)), encoding='utf-8')
    return len(rows)


INSTR = """# Running your pipeline on this pack
1. Run your backtest, unchanged and with the same settings, on each of the {n} CSV files here (not MANIFEST.csv).
   Don't tune, filter or skip anything per file: the point is to see what the same pipeline does on data with no edge in it.
2. Save each run's trade list as `runs/<file name without .csv>/trades.csv` (or `runs/<name>.csv`): one row per trade, with
   entry time, exit time, entry price, exit price and (if it trades both ways) direction. Times are bar open or close times.
   If your pipeline is vectorised (no trade list), save `runs/<name>/bars.csv` instead: one row per bar (time = the bar's
   open time) with the position held and/or your strategy return per bar and/or the equity curve, exactly as your code
   computes them.
3. Send back the `runs/` folder. Optional: check each CSV's SHA-256 against MANIFEST.csv first.
"""


# ---------------------------------------------------------------- score
def series_files(pk):
    """Series name -> its base candle file: <name>.csv, or for a multi-file pack (SERIES.csv) <name>/<base>."""
    f = pk / 'SERIES.csv'
    if f.exists(): s = pd.read_csv(f); return {n: pk / n / b for n, b in zip(s.series, s.base)}
    return {n: pk / f'{n}.csv' for n in pd.read_csv(pk / 'MANIFEST.csv').file.str[:-4]}


def trades_file(runs, name):
    for p in (runs / name / 'trades.csv', runs / f'{name}.csv'):
        if p.exists(): return p
    raise FileNotFoundError(f'no trade list for {name} in {runs}')


def load_trades(p, mapping):
    try: t = pd.read_csv(p)
    except pd.errors.EmptyDataError:   # a run with no trades may write a blank file, not even a header
        return pd.DataFrame({'et': pd.Series(dtype='datetime64[ns]'), 'xt': pd.Series(dtype='datetime64[ns]'), 'd': [], 'ep': [], 'xp': []})
    have = {norm(c): c for c in t.columns}
    col = {}
    for k, names in ALIASES.items():
        if k in mapping: col[k] = mapping[k]; continue
        col[k] = next((have[n] for n in [norm(k)] + names if n in have), None)
    miss = [k for k in ('entry_time', 'exit_time', 'entry_price', 'exit_price') if col[k] is None]
    if miss: raise ValueError(f'{p}: cannot find {miss} among {list(t.columns)}; use --map {miss[0]}=<column>')
    if col['is_open'] is not None:
        v = t[col['is_open']].astype(str).str.lower()
        t = t[~v.isin(['true', '1', 'open', 'yes'])]
    d = np.ones(len(t))
    if col['direction'] is not None:
        v = t[col['direction']].astype(str).str.lower().str.strip()
        d = np.where(v.str.contains('short|sell') | v.isin(['-1', '-1.0']), -1.0, 1.0)
    tt = lambda c: pd.to_datetime(t[c], utc=True, format='mixed').dt.tz_localize(None).values
    return pd.DataFrame({'et': tt(col['entry_time']), 'xt': tt(col['exit_time']), 'd': d,
                         'ep': t[col['entry_price']].astype(float).values, 'xp': t[col['exit_price']].astype(float).values})


def to_index(df, t, time_is):
    """Trade rows -> nullmarkets tuples (entry bar, exit bar, dir, entry price, exit price) on df's bars."""
    bar = df.time.diff().median()
    key = df.time + (bar if time_is == 'close' else pd.Timedelta(0))
    idx = pd.Series(np.arange(len(df)), index=key.values)
    idx = idx[~idx.index.duplicated()]
    i, j = idx.reindex(t.et).values, idx.reindex(t.xt).values
    bad = np.isnan(i) | np.isnan(j)
    if bad.any(): raise ValueError(f'{bad.sum()} trade times are not bar {time_is} times (first: {t.et[bad][0]}); try --time-is')
    return [(int(a), int(b), d, ep, xp) for a, b, d, ep, xp in zip(i, j, t.d, t.ep, t.xp)]


def guess_time_is(df, t):
    """Prices tell which bar a time names: a fill at bar k's close (time = its close) or at bar k's open (time = its open).
    On gapless data both readings give the same fill price; then the choice barely matters (ATR one bar apart)."""
    o = pd.Series(df.open.values, index=df.time); c = pd.Series(df.close.values, index=df.time + df.time.diff().median())
    po = np.isclose(o.reindex(t.et).values, t.ep, rtol=1e-9).mean(); pc = np.isclose(c.reindex(t.et).values, t.ep, rtol=1e-9).mean()
    return ('close' if pc > po else 'open'), po, pc


def score(pk, runs, time_is='auto', mapping=None, alpha=0.01, log=print, peek_bars=1):
    pk, runs = pathlib.Path(pk), pathlib.Path(runs); mapping = mapping or {}
    files = series_files(pk); names = list(files)
    seeds = sum(n.startswith('garch_s') for n in names)
    cache = {}

    def get(name):
        if name not in cache:
            df = read_real(files[name]); t = load_trades(trades_file(runs, name), mapping)
            cache[name] = (df, to_index(df, t, ti), t)
        return cache[name]
    real = read_real(files['real_full']); t0 = load_trades(trades_file(runs, 'real_full'), mapping)
    ti, po, pc = (time_is, None, None) if time_is != 'auto' else guess_time_is(real, t0)
    log(f'black-box check: {len(names)} files, {seeds} seeds per null source, alpha {alpha}; trade times read as bar {ti} times'
        + (f' (entry price = bar open {100 * po:.0f}%, = bar close {100 * pc:.0f}%)' if po is not None else ''))
    df, full, _ = get('real_full')
    log(f'real data: {len(full)} closed trades, mean R {N.rvals(df, full).mean():+.3f} (gross)')

    # 1 truncation: trades closed before each cut must be the same with and without the later bars
    trunc = []
    for cut in ('real_cut50', 'real_cut75'):
        if cut not in names: continue
        dc, part, _ = get(cut); end = len(dc) - 1
        a = sorted(x for x in full if x[1] < end); b = sorted(x for x in part if x[1] < end)
        same = len(a) == len(b) and all(p[:3] == q[:3] and np.isclose(p[3:], q[3:], rtol=1e-9).all() for p, q in zip(a, b))
        if not same: trunc.append(f'{cut}: {len(a)} vs {len(b)} trades, {sum(p != q for p, q in zip(a, b))} differ')
        log(f'1 truncation test ({cut}): {len(a)} trades closed before the cut, {len(b)} on the cut file -> {"PASS" if same else "FAIL"}')

    # 2 fill audit
    audit = ['real_full'] + [f'rw_s{s}' for s in range(seeds)]
    bad = sum(N.fill_audit(get(n)[0], get(n)[1]) for n in audit)
    log(f'2 fill audit: {bad} trades with a price outside its bar ({len(audit)} files)')

    # 3 controls (tester-side): random entries ~0, planted lookahead on the user's own random-walk trades detected
    rw = [f'rw_s{s}' for s in range(seeds)]
    neg = np.array([N.rvals(get(n)[0], N.random_entry(get(n)[0], s)).mean() for s, n in enumerate(rw)])
    pos = np.array([N.rvals(get(n)[0], N.oracle(get(n)[0], get(n)[1], peek_bars)).mean() for n in rw])
    neg_p = stats.ttest_1samp(neg, 0).pvalue; pos_p = N._p_pos(pos)
    log(f'3 controls: random entries {neg.mean():+.4f} (two-sided p {neg_p:.3f}, must be > 0.01) | planted lookahead ({peek_bars}-bar peek) {np.nanmean(pos):+.3f} '
        f'(p {pos_p:.1e}, must be < {alpha})')

    # 4 null + repeat on fresh seeds
    mr = lambda n: N.rvals(get(n)[0], get(n)[1]).mean() if get(n)[1] else np.nan
    m_rw = np.array([mr(n) for n in rw]); m_g = np.array([mr(f'garch_s{s}') for s in range(seeds)])
    p_rw, p_g = N._p_pos(m_rw), N._p_pos(m_g)
    log(f'4 null test (gross R per trade, mean over series): random walk {np.nanmean(m_rw):+.4f} (p {p_rw:.3f}, '
        f'{100 * np.mean(m_rw > 0):.0f}% > 0) | + volatility clustering {np.nanmean(m_g):+.4f} (p {p_g:.3f})')
    log(f'  series with trades: random walk {np.isfinite(m_rw).sum()}/{len(m_rw)}, volatility clustering {np.isfinite(m_g).sum()}/{len(m_g)}')
    sig = min(p_rw, p_g) < alpha; rep = None
    if sig:
        m2 = np.array([mr(f'rw_s{s}') for s in range(seeds, 2 * seeds)]); rep = N._p_pos(m2)
        log(f'  repeat on {seeds} fresh seeds: {np.nanmean(m2):+.4f} (p {rep:.3f})')

    # 5 profile (information)
    prof = {h: np.nanmean([mr(f'h{h}_s{s}') for s in range(3)]) for h in (30, 40, 50, 60, 70) if f'h{h}_s0' in names}
    log('5 profile (information): ' + '  '.join(f'H 0.{h // 10}: {v:+.3f}' for h, v in prof.items()))

    if trunc or bad: v = 'BUG: ' + ('lookahead (truncation test)' if trunc else 'fills outside the bar')
    elif neg_p < 0.01: v = 'TESTER INVALID: random entries do not come out at zero'
    elif not pos_p < alpha: v = 'INCONCLUSIVE: too few trades to detect even a planted lookahead'
    elif sig and rep < alpha: v = 'BUG SUSPECTED: profit on pure chance, repeated on fresh seeds'
    elif sig: v = 'INCONCLUSIVE: profit on pure chance did not repeat on fresh seeds (luck)'
    else: v = 'CLEAN: no profit where none can exist (honest pipeline - says nothing about an edge)'
    log(f'VERDICT: {v}')
    log('Not covered here: the one-bar delay test.')
    return dict(verdict=v, truncation=trunc, fills_bad=bad, null=m_rw.mean(), p=p_rw, repeat=rep, profile=prof, time_is=ti)


# ---------------------------------------------------------------- score, per-bar output (vectorised backtests)
BAR_ALIASES = {'time': ['time', 'date', 'datetime', 'timestamp', 'opentime'],
               'position': ['position', 'pos', 'signal', 'holding', 'exposure'],
               'strategy_return': ['strategyreturn', 'strategyreturns', 'stratret', 'strategy', 'pnl', 'returns'],
               'equity': ['equity', 'equitycurve', 'portfolio', 'portfoliovalue', 'cumreturn', 'cumulativereturns']}


def bars_file(runs, name):
    for q in (runs / name / 'bars.csv', runs / f'{name}_bars.csv'):
        if q.exists(): return q
    return None


def load_bars(p, df, mapping):
    """Per-bar output -> DataFrame on df's bars: pos (if given) and r (strategy return per bar, from returns or equity)."""
    t = pd.read_csv(p); have = {norm(c): c for c in t.columns}
    col = {k: mapping.get(k) or next((have[n] for n in [norm(k)] + v if n in have), None) for k, v in BAR_ALIASES.items()}
    if col['time'] is None: raise ValueError(f'{p}: no time column among {list(t.columns)}')
    tt = pd.to_datetime(t[col['time']], utc=True, format='mixed').dt.tz_localize(None)
    out = pd.DataFrame(index=tt.values)
    if col['position'] is not None: out['pos'] = t[col['position']].astype(float).values
    if col['strategy_return'] is not None: out['r'] = t[col['strategy_return']].astype(float).values
    elif col['equity'] is not None: out['r'] = t[col['equity']].astype(float).pct_change().values
    if 'r' not in out and 'pos' not in out: raise ValueError(f'{p}: needs a position, strategy-return or equity column')
    out = out[~out.index.duplicated()].reindex(df.time.values)
    if out.isna().all(axis=None): raise ValueError(f'{p}: no row time matches a bar open time of the pack file')
    return out


def score_bars(pk, runs, mapping=None, alpha=0.01, log=print):
    """Vectorised pipelines: R = strategy return per bar / the series' own per-bar volatility, averaged over bars in the
    market. With only positions, the strategy return is position[t-1] x the bar's return (the honest convention)."""
    pk, runs = pathlib.Path(pk), pathlib.Path(runs); mapping = mapping or {}
    files = series_files(pk); names = list(files); seeds = sum(n.startswith('garch_s') for n in names)
    cache = {}

    def get(n):
        if n not in cache:
            df = read_real(files[n]); b = load_bars(bars_file(runs, n), df, mapping)
            ret = df.close.pct_change().values; sig = np.nanstd(np.diff(np.log(df.close.values)))
            r = b['r'].values if 'r' in b else np.r_[np.nan, b['pos'].values[:-1]] * ret
            cache[n] = (df, b, r, ret, sig)
        return cache[n]

    def unit(n, r=None):   # mean R per bar in the market
        df, b, rr, ret, sig = get(n); rr = rr if r is None else r
        live = np.isfinite(rr) & (rr != 0); return rr[live].mean() / sig if live.any() else np.nan

    df, b, r, _, _ = get('real_full'); kind = ', '.join(c for c in ('pos', 'r') if c in b)
    log(f'black-box check (per-bar output: {kind}): {len(names)} files, {seeds} seeds per null source, alpha {alpha}')
    log(f'real data: {np.isfinite(r).sum()} bars, {np.mean(r[np.isfinite(r)] != 0) * 100:.0f}% in the market, mean R per bar in the market '
        f'{unit("real_full"):+.4f}')

    trunc = []
    for cut in ('real_cut50', 'real_cut75'):
        if cut not in names: continue
        dc, bc, rc, _, _ = get(cut); m = len(dc)
        cols = [c for c in ('pos', 'r') if c in b]
        a = np.c_[tuple(b[c].values[:m - 1] if c == 'pos' else get('real_full')[2][:m - 1] for c in cols)]
        z = np.c_[tuple(bc[c].values[:m - 1] if c == 'pos' else rc[:m - 1] for c in cols)]
        same = np.allclose(np.nan_to_num(a, nan=1e300), np.nan_to_num(z, nan=1e300), rtol=1e-9, atol=1e-12)
        nd = int((~np.isclose(np.nan_to_num(a, nan=1e300), np.nan_to_num(z, nan=1e300), rtol=1e-9, atol=1e-12)).any(axis=1).sum())
        if not same: trunc.append(f'{cut}: {nd} bars differ')
        log(f'1 truncation test ({cut}): {m - 1} bars before the cut -> {"PASS" if same else f"FAIL ({nd} bars differ)"}')
    log('2 fill audit: not applicable (per-bar output has no fill prices)')

    rw = [f'rw_s{s}' for s in range(seeds)]
    rng = np.random.default_rng(7)
    def rand_pos(n):   # negative control: random long/short/flat runs, lagged one bar as an honest pipeline would
        df, _, _, ret, sig = get(n); p = np.repeat(rng.choice([-1, 0, 1], size=len(df) // 20 + 1), 20)[:len(df)]
        return np.r_[np.nan, p[:-1]] * ret
    neg = np.array([unit(n, rand_pos(n)) for n in rw])
    if 'pos' in b:   # planted lookahead: the user's own positions, kept only on bars whose own return agrees with them
        def peek(n):
            df, bb, _, ret, _ = get(n); p = np.r_[np.nan, bb['pos'].values[:-1]]
            return np.where(np.sign(p) == np.sign(ret), p * ret, 0.0)
        pos = np.array([unit(n, peek(n)) for n in rw]); ctl = 'their positions'
    else:
        pos = np.array([unit(n, np.where(get(n)[2] > 0, get(n)[2], 0.0)) for n in rw]); ctl = 'limited: no position column'
    neg_p = stats.ttest_1samp(neg, 0).pvalue; pos_p = N._p_pos(pos)
    log(f'3 controls: random positions {neg.mean():+.4f} (two-sided p {neg_p:.3f}, must be > 0.01) | planted lookahead ({ctl}) '
        f'{np.nanmean(pos):+.3f} (p {pos_p:.1e}, must be < {alpha})')

    m_rw = np.array([unit(n) for n in rw]); m_g = np.array([unit(f'garch_s{s}') for s in range(seeds)])
    p_rw, p_g = N._p_pos(m_rw), N._p_pos(m_g)
    log(f'4 null test (R per bar in the market, mean over series): random walk {np.nanmean(m_rw):+.4f} (p {p_rw:.3f}, '
        f'{100 * np.mean(m_rw > 0):.0f}% > 0) | + volatility clustering {np.nanmean(m_g):+.4f} (p {p_g:.3f})')
    log(f'  series with trades: random walk {np.isfinite(m_rw).sum()}/{len(m_rw)}, volatility clustering {np.isfinite(m_g).sum()}/{len(m_g)}')
    sig = min(p_rw, p_g) < alpha; rep = None
    if sig:
        m2 = np.array([unit(f'rw_s{s}') for s in range(seeds, 2 * seeds)]); rep = N._p_pos(m2)
        log(f'  repeat on {seeds} fresh seeds: {np.nanmean(m2):+.4f} (p {rep:.3f})')
    prof = {h: np.nanmean([unit(f'h{h}_s{s}') for s in range(3)]) for h in (30, 40, 50, 60, 70) if f'h{h}_s0' in names}
    log('5 profile (information): ' + '  '.join(f'H 0.{h // 10}: {v:+.4f}' for h, v in prof.items()))
    if trunc: v = 'BUG: lookahead (truncation test)'
    elif neg_p < 0.01: v = 'TESTER INVALID: random positions do not come out at zero'
    elif not pos_p < alpha: v = 'INCONCLUSIVE: too little exposure to detect even a planted lookahead'
    elif sig and rep < alpha: v = 'BUG SUSPECTED: profit on pure chance, repeated on fresh seeds'
    elif sig: v = 'INCONCLUSIVE: profit on pure chance did not repeat on fresh seeds (luck)'
    else: v = 'CLEAN: no profit where none can exist (honest pipeline - says nothing about an edge)'
    log(f'VERDICT: {v}'); log('Not covered here: the one-bar delay test; fill audit (no fill prices).')
    return dict(verdict=v, truncation=trunc, null=m_rw.mean(), p=p_rw, repeat=rep, profile=prof)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    a = sp.add_parser('pack'); a.add_argument('--real', required=True); a.add_argument('--out', required=True)
    a.add_argument('--seeds', type=int, default=20); a.add_argument('--columns'); a.add_argument('--sig', type=int, default=8)
    a.add_argument('--resample', help='e.g. 4h: build candles of this size from the real file first')
    a.add_argument('--since')
    b = sp.add_parser('score'); b.add_argument('--pack', required=True); b.add_argument('--runs', required=True)
    b.add_argument('--time-is', default='auto', choices=['auto', 'open', 'close']); b.add_argument('--map')
    b.add_argument('--report'); b.add_argument('--peek-bars', type=int, default=1, help='planted lookahead horizon in bars')
    g = ap.parse_args()
    if g.cmd == 'pack':
        r = read_real(g.real)
        if g.resample:
            r = r.set_index('time').resample(g.resample, label='left', closed='left').agg(
                {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna().reset_index()
        if g.since: r = r[r.time >= g.since].reset_index(drop=True)
        print(f'{pack(r, g.out, g.seeds, g.columns, g.sig)} files in {g.out}')
    else:
        lines = []; log = lambda s: (print(s, flush=True), lines.append(s))
        mp = dict(x.split('=', 1) for x in g.map.split(',')) if g.map else None
        res = (score_bars(g.pack, g.runs, mp, log=log) if bars_file(pathlib.Path(g.runs), 'real_full')
               else score(g.pack, g.runs, g.time_is, mp, log=log, peek_bars=g.peek_bars))
        if g.report: pathlib.Path(g.report).write_text('\n'.join(lines), encoding='utf-8')
        sys.exit(0 if res['verdict'].startswith('CLEAN') else 1)
