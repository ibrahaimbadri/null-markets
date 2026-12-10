"""Multi-timeframe pack: for pipelines that read one file per timeframe (first user: Ousnik XAU MTF V6, 9 files).

Each series is ONE synthetic path on the real gold calendar:
- 5m bars for the history, because the monthly EMAs need about 3 years before the strategy is 'ready';
- 1m bars for the last --months months, because the pipeline trades on 1m.
Every higher timeframe is resampled from that same path and labelled at bar OPEN, so all 9 files agree with each other.

'real_full / real_cut50 / real_cut75' here are a fixed synthetic path (seed 777), cut at 50% and 75% of its 1m window:
no real 1m gold is available, and the truncation test only needs the cut, not real prices. The higher-timeframe
files of a cut are resampled from the cut path, so the last bar of each is partial, as it would be live.

usage: python make_mtf_pack.py <gold 5m csv: timestamp(ms),open,high,low,close,volume> <out dir> [--seeds 10] [--months 12]
       [--seed-base 0]   added to every seed: a fresh, never-seen pack (0 = the first C7 pack)
       [--only S1,S2]    build only these series (no MANIFEST/SERIES written): lets a runner build, run and delete one at a time
"""
import argparse, hashlib, pathlib
import numpy as np, pandas as pd
import nullmarkets as N

FILES = {'1month': 'XAU_1Month_data.csv', '1w': 'XAU_1w_data.csv', '1d': 'XAU_1d_data.csv', '4h': 'XAU_4h_data.csv',
         '1h': 'XAU_1h_data.csv', '30m': 'XAU_30m_data.csv', '15m': 'XAU_15m_data.csv', '5m': 'XAU_5m_data.csv',
         '1m': 'XAU_1m_data.csv'}
FLOOR = {'5m': '5min', '15m': '15min', '30m': '30min', '1h': '1h', '4h': '4h', '1d': '1D'}
KEEP_DAYS = {'5m': 60, '15m': 60, '30m': 60, '1h': 120, '4h': 120}   # history kept before the 1m window; others: all
BASE = '1m'


def bar_key(t, tf):
    if tf == '1w': return (t - pd.to_timedelta((t.dt.dayofweek + 1) % 7, unit='D')).dt.normalize()   # week opens Sunday
    if tf == '1month': return t.dt.to_period('M').dt.start_time
    return t.dt.floor(FLOOR[tf])


def resample(d, tf):
    return (d.groupby(bar_key(d.time, tf).values)
             .agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), volume=('volume', 'sum'))
             .rename_axis('time').reset_index())


def frames(hist5, win1):
    """The 9 timeframe frames of one path: 5m history + 1m window."""
    start = win1.time.iloc[0]
    base5 = pd.concat([hist5[hist5.time < start], resample(win1, '5m')], ignore_index=True)
    out = {'1m': win1}
    for tf in FILES:
        if tf == '1m': continue
        d = base5 if tf == '5m' else resample(base5, tf)
        if tf in KEEP_DAYS: d = d[d.time >= start - pd.Timedelta(days=KEEP_DAYS[tf])]
        out[tf] = d.reset_index(drop=True)
    return out


def path(hist_tpl, win_tpl, sig5, seed, garch):
    h = N.synth(hist_tpl, 0.5, seed, garch=garch, sig=sig5)
    w = N.synth(win_tpl.assign(open=h.close.iloc[-1]), 0.5, seed + 500_000, garch=garch, sig=sig5 / np.sqrt(5))
    return h, w


def write(fr, folder):
    folder.mkdir(parents=True, exist_ok=True); rows = []
    for tf, name in FILES.items():
        d = fr[tf]
        assert (d[['open', 'high', 'low', 'close']] > 0).all().all() and (d.high >= d[['open', 'close']].max(axis=1)).all() \
            and (d.low <= d[['open', 'close']].min(axis=1)).all()
        x = pd.DataFrame({'Date': d.time.dt.strftime('%Y-%m-%d %H:%M'), 'Open': d.open, 'High': d.high, 'Low': d.low,
                          'Close': d.close, 'Volume': d.volume})
        f = folder / name; x.to_csv(f, index=False, float_format='%.8g')
        rows.append((f'{folder.name}/{name}', len(x), hashlib.sha256(f.read_bytes()).hexdigest()))
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('real5'); ap.add_argument('out')
    ap.add_argument('--seeds', type=int, default=10); ap.add_argument('--months', type=int, default=12)
    ap.add_argument('--seed-base', type=int, default=0); ap.add_argument('--only')
    a = ap.parse_args(); out = pathlib.Path(a.out)
    r = pd.read_csv(a.real5); r['time'] = pd.to_datetime(r.timestamp, unit='ms')
    r = r.sort_values('time').drop_duplicates('time').reset_index(drop=True)[['time', 'open', 'high', 'low', 'close', 'volume']]
    lr = np.diff(np.log(r.close.values)); sig5 = float(np.std(lr))
    start = r.time.iloc[-1].normalize() - pd.DateOffset(months=a.months)
    hist_tpl = r[r.time < start].reset_index(drop=True)
    w5 = r[r.time >= start]
    t1 = (np.repeat(w5.time.values, 5) + np.tile(np.arange(5) * np.timedelta64(1, 'm'), len(w5)))
    win_tpl = pd.DataFrame({'time': t1, 'open': 0.0, 'high': 0.0, 'low': 0.0, 'close': 0.0,
                            'volume': np.repeat(w5.volume.values / 5, 5)})
    print(f'calendar: history {hist_tpl.time.iloc[0]} .. {start} ({len(hist_tpl)} 5m bars), 1m window {len(win_tpl)} bars; '
          f'5m log std {sig5:.2e}')

    B = a.seed_base; want = set(a.only.split(',')) if a.only else None
    plan = {'real_full': (B + 777, False)}
    plan.update({f'rw_s{s}': (B + s, False) for s in range(2 * a.seeds)})
    plan.update({f'garch_s{s}': (B + 1000 + s, True) for s in range(a.seeds)})
    rows, series = [], []
    for name, (seed, garch) in plan.items():
        cuts = (('real_cut50', 0.5), ('real_cut75', 0.75)) if name == 'real_full' else ()
        names = [name] + [c for c, _ in cuts]; series += names
        if want is not None and not want & set(names): continue
        h, w = path(hist_tpl, win_tpl, sig5, seed, garch)
        if want is None or name in want: rows += write(frames(h, w), out / name)
        for cut, frac in cuts:
            if want is None or cut in want:
                rows += write(frames(h, w.iloc[:int(len(w) * frac)].reset_index(drop=True)), out / cut)
        print(name, 'done', flush=True)
    if want is not None: return
    pd.DataFrame(rows, columns=['file', 'rows', 'sha256']).to_csv(out / 'MANIFEST.csv', index=False)
    pd.DataFrame({'series': series, 'base': FILES[BASE]}).to_csv(out / 'SERIES.csv', index=False)


if __name__ == '__main__':
    main()
