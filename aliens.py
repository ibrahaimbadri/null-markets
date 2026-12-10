"""Alien Markets: real, non-financial physical signals turned into candles. Each one is chosen because it exaggerates ONE
market pathology; its fingerprint is MEASURED (python aliens.py fingerprint), never assumed.

  temperature  mean reversion + daily/seasonal cycles  Open-Meteo archive (ERA5), hourly       -> 4h candles   CC BY 4.0
  tides        rigid periodicity                       NOAA CO-OPS water level, 6-minute       -> 1h candles   public domain
  grid         rigid daily + weekly periodicity        US EIA Grid Monitor, US48 demand, hourly -> 4h candles  public domain
  river        flat stretches + violent spikes         USGS discharge, 15-minute               -> 1h candles   public domain
  seismic      fat-tail spikes                         IU (GSN) ANMO VHZ, 0.1 Hz, via FDSN     -> 1h candles   open, credit IU

Level -> price: the signal LEVEL is the price (not cumulative changes, which would turn most signals into near random walks).
Each level is standardised, then log price = log(start price) + k * z, with k chosen so the per-bar log-return std equals the
reference market's (the same scale synth() matches). Candles: open/close = first/last reading in the candle, high/low = the
actual extreme readings; candles with fewer than MIN_READINGS readings are dropped (gaps) - nothing is interpolated.
Bars are then laid on the reference market's own calendar (the last n of its timestamps).

Alien markets have real structure, so profit on them is NOT a bug: they are diagnosis only and never feed the verdict.
Weather data: Open-Meteo.com.

usage: python -I aliens.py fetch [all|temperature|tides|grid|river|seismic]   download + cache (alien_cache/)
       python -I aliens.py city "<name>" [--pick N] [--candle 4h|1d] [--years 10]   weather for any city
       python -I aliens.py fingerprint                                        measure -> alien_fingerprint.csv / .md
"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))   # -I drops the script folder from sys.path
import argparse, io, json, time, urllib.error, urllib.parse, urllib.request, zipfile
import numpy as np, pandas as pd
from scipy import stats

CACHE = HERE / 'alien_cache'
MIN_READINGS = 4
UA = {'User-Agent': 'null-markets/0.1 (research)'}   # generic: no personal details in requests
OPEN_METEO = 'Weather data: Open-Meteo.com (ERA5 reanalysis, CC BY 4.0)'


def get(url, tries=5, timeout=180):
    err = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (204, 404): return b''   # no data for this window
            err = e
        except Exception as e: err = e
        time.sleep(10 * (k + 1))
    raise RuntimeError(f'{url}: {err}')


def save(df, f):
    CACHE.mkdir(exist_ok=True); df = df.dropna().sort_values('time').drop_duplicates('time')
    df.to_csv(f, index=False, float_format='%.6g'); print(f'{f.name}: {len(df)} rows {df.time.iloc[0]} .. {df.time.iloc[-1]}', flush=True)


# ------------------------------------------------------------------------------------------------------------ fetchers
def fetch_temperature(f, lat, lon, y0=2016, y1=2025):
    parts = []
    for y in range(y0, y1 + 1, 5):
        j = json.loads(get(f'https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={y}-01-01'
                           f'&end_date={min(y + 4, y1)}-12-31&hourly=temperature_2m&timezone=GMT'))
        parts.append(pd.DataFrame({'time': pd.to_datetime(j['hourly']['time']), 'value': j['hourly']['temperature_2m']}))
        time.sleep(2)
    save(pd.concat(parts), f)


def fetch_tides(f, station='8410140', start='2023-01-01', end='2024-12-31'):
    parts = []
    for m in pd.date_range(start, end, freq='MS'):   # CO-OPS: 6-minute data at most one month per request
        raw = get('https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=water_level&application=null_markets'
                  f'&begin_date={m:%Y%m%d}&end_date={m + pd.offsets.MonthEnd(0):%Y%m%d}&datum=MLLW&station={station}'
                  '&time_zone=gmt&units=metric&format=csv')
        x = pd.read_csv(io.BytesIO(raw)); x.columns = x.columns.str.strip()
        if 'Water Level' not in x: print(f'tides {m:%Y-%m}: no data ({raw[:80]!r})'); continue
        parts.append(pd.DataFrame({'time': pd.to_datetime(x['Date Time']), 'value': pd.to_numeric(x['Water Level'], errors='coerce')}))
        time.sleep(1)
    save(pd.concat(parts), f)


def fetch_grid(f, region='US48', since='2019-01-01'):
    """EIA's API needs a key (API_KEY_MISSING), so this reads EIA's keyless Hourly Electric Grid Monitor download instead:
    the same public-domain data. The 38 MB workbook is deleted once the demand column is cached."""
    raw = CACHE / '_raw' / f'Region_{region}.xlsx'; raw.parent.mkdir(parents=True, exist_ok=True)
    if not raw.exists(): raw.write_bytes(get(f'https://www.eia.gov/electricity/gridmonitor/knownissues/xls/Region_{region}.xlsx'))
    import openpyxl   # directly: pandas.read_excel wants a newer openpyxl than is installed
    wb = openpyxl.load_workbook(raw, read_only=True); rows = wb['Published Hourly Data'].iter_rows(values_only=True)
    head = next(rows); it, idm = head.index('UTC time'), head.index('Demand')
    x = pd.DataFrame([(r[it], r[idm]) for r in rows], columns=['time', 'value']); wb.close()
    x = x[pd.to_datetime(x.time) >= since]   # the first years of EIA-930 reporting are patchy
    save(x.assign(time=pd.to_datetime(x.time), value=pd.to_numeric(x.value, errors='coerce')), f)
    raw.unlink()


TZ = {'EST': -5, 'EDT': -4, 'CST': -6, 'CDT': -5, 'MST': -7, 'MDT': -6, 'PST': -8, 'PDT': -7, 'UTC': 0, 'GMT': 0}


def fetch_river(f, site='02336300', y0=2023, y1=2024):
    parts = []
    for y in range(y0, y1 + 1):
        txt = get(f'https://nwis.waterservices.usgs.gov/nwis/iv/?sites={site}&parameterCd=00060&startDT={y}-01-01&endDT={y}-12-31'
                  '&format=rdb').decode()
        x = pd.read_csv(io.StringIO(txt), sep='\t', comment='#').iloc[1:]   # row 1 holds the RDB field formats
        v = next(c for c in x.columns if c.endswith('_00060'))
        t = pd.to_datetime(x.datetime) - pd.to_timedelta(x.tz_cd.map(TZ), unit='h')   # local -> UTC
        parts.append(pd.DataFrame({'time': t, 'value': pd.to_numeric(x[v], errors='coerce')}))
    save(pd.concat(parts), f)


def fetch_seismic(f, net='IU', sta='ANMO', loc='00', cha='VHZ', start='2024-01-01', days=366):
    """One day of 0.1 Hz samples per request (GeoCSV text, no miniSEED parser needed); cached as hourly OHLC of the actual
    samples plus their count n, so candles of 1h or coarser keep exact highs and lows. Resumes from a .part file."""
    part = f.with_suffix('.part'); done = set(pd.read_csv(part).time.str[:10]) if part.exists() else set()
    for d in pd.date_range(start, periods=days, freq='D'):
        if f'{d:%Y-%m-%d}' in done: continue
        txt = get(f'https://service.iris.edu/fdsnws/dataselect/1/query?net={net}&sta={sta}&loc={loc}&cha={cha}'
                  f'&starttime={d:%Y-%m-%d}T00:00:00&endtime={d + pd.Timedelta(days=1):%Y-%m-%d}T00:00:00&format=geocsv').decode()
        rows = [l.split(',') for l in txt.splitlines() if l and l[0].isdigit()]
        if not rows: print(f'seismic {d:%Y-%m-%d}: no data'); continue
        x = pd.DataFrame({'time': pd.to_datetime([r[0] for r in rows], utc=True).tz_localize(None), 'value': [float(r[1]) for r in rows]})
        h = x.groupby(x.time.dt.floor('1h')).value.agg(open='first', high='max', low='min', close='last', n='size').reset_index()
        h.to_csv(part, mode='a', header=not part.exists(), index=False)
        if d.day == 1: print(f'seismic {d:%Y-%m}', flush=True)
    x = pd.read_csv(part); x['time'] = pd.to_datetime(x.time); save(x, f); part.unlink()


SOURCES = {
    'temperature': dict(file='temperature_phoenix.csv', fetch=lambda f: fetch_temperature(f, 33.45, -112.07), candle='4h',
                        pathology='mean reversion + daily/seasonal cycles', credit=OPEN_METEO + ', Phoenix AZ 2016-2025'),
    'tides': dict(file='tides_8410140.csv', fetch=fetch_tides, candle='1h', pathology='rigid periodicity',
                  credit='NOAA CO-OPS station 8410140 Eastport ME, 6-minute water level 2023-2024 (public domain)'),
    'grid': dict(file='grid_US48.csv', fetch=fetch_grid, candle='4h', pathology='rigid daily + weekly periodicity',
                 credit='US EIA Hourly Electric Grid Monitor, Lower-48 demand (public domain)'),
    'river': dict(file='river_02336300.csv', fetch=fetch_river, candle='1h', pathology='flat stretches + violent spikes',
                  credit='USGS 02336300 Peachtree Creek at Atlanta GA, 15-minute discharge 2023-2024 (public domain)'),
    'seismic': dict(file='seismic_IU_ANMO_00_VHZ.csv', fetch=fetch_seismic, candle='1h', pathology='fat-tail spikes',
                    credit='IU network (GSN, Albuquerque Seismological Laboratory/USGS), ANMO VHZ 2024, via EarthScope '
                           'FDSN; doi:10.7914/SN/IU'),
}
CREDITS = ' | '.join(s['credit'] for s in SOURCES.values())


def available():
    miss = [k for k, s in SOURCES.items() if not (CACHE / s['file']).exists()]
    if miss: print(f'WARNING alien markets not fetched, left out (run: python -I aliens.py fetch): {", ".join(miss)}', file=sys.stderr)
    return [k for k in SOURCES if k not in miss]


def readings(src):
    x = pd.read_csv(CACHE / SOURCES[src]['file'] if src in SOURCES else src, parse_dates=['time'])
    if 'value' in x: x = x.assign(open=x.value, high=x.value, low=x.value, close=x.value, n=1)
    return x[['time', 'open', 'high', 'low', 'close', 'n']]


# ------------------------------------------------------------------------------------------------------------ candles
def candles(src, freq=None, x=None):
    """Signal-unit OHLC candles of `freq` from the actual readings. Refuses a candle that would hold fewer than MIN_READINGS
    readings: a finer candle would need interpolated readings, i.e. straight-line fake trends."""
    x = readings(src) if x is None else x; freq = freq or SOURCES[src]['candle']
    step = x.time.diff().median(); per = pd.Timedelta(freq) / step * x.n.median()
    if pd.Timedelta(freq) < step or per < MIN_READINGS:
        raise ValueError(f'{src}: readings every {step / x.n.median()}, so a {freq} candle holds {per:.1f} of them (< {MIN_READINGS}). '
                         f'Interpolating finer readings would fake trends; use a coarser candle (>= {step * MIN_READINGS / x.n.median()}).')
    c = (x.groupby(x.time.dt.floor(freq)).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'),
                                              close=('close', 'last'), n=('n', 'sum')))
    return c[c.n >= MIN_READINGS].rename_axis('time').reset_index()


def to_market(c, real, seed=0):
    """Signal candles -> a positive price series on the last n bars of `real`'s calendar, per-bar log std = real's."""
    n = min(len(real), len(c)); c = c.iloc[-n:]; real = real.iloc[-n:]
    lr = np.diff(np.log(real.close.values)); target = np.std(lr[np.isfinite(lr)])
    x = c[['open', 'high', 'low', 'close']].values; z = (x - x[:, 3].mean()) / x[:, 3].std()
    k = target / np.std(np.diff(z[:, 3])); px = np.exp(np.log(real.open.values[0]) + k * z)
    cr = np.r_[0, np.diff(z[:, 3])] * k / target; rng = np.random.default_rng(seed)
    vol = np.nanmedian(real.volume.values) * np.exp(0.6 * np.abs(cr) - 0.4 + 0.4 * rng.standard_normal(n))   # as synth()
    return pd.DataFrame({'time': real.time.values, 'open': px[:, 0], 'high': px[:, 1], 'low': px[:, 2], 'close': px[:, 3], 'volume': vol})


def market(src, real, freq=None): return to_market(candles(src, freq), real)


# ------------------------------------------------------------------------------------------------------------ fingerprint
def fingerprint(close):
    """Measured traits of a price series (per-bar log returns r): persistence, periodicity, fat tails, clustering."""
    import nullmarkets as N
    r = np.diff(np.log(close)); r = r[np.isfinite(r)]; s = pd.Series(r); sd = r.std()
    vr = lambda q: s.rolling(q).sum()[q - 1::q].var() / (q * s.var())
    p = np.abs(np.fft.rfft(r - r.mean())) ** 2; p[0] = 0; b = np.convolve(p, np.ones(3), 'same'); k = int(np.argmax(b[1:]) + 1)
    return dict(bars=len(r) + 1, hurst=N.hurst(close), ac1=s.autocorr(1), vr16=vr(16),
                periodicity=b[k] / p.sum(), period_bars=len(r) / k,                     # share of variance in the top peak (+-1 bin)
                kurtosis=stats.kurtosis(r), max_move=np.abs(r).max() / sd,              # excess kurtosis; largest |move| in sd
                flat=np.mean(np.abs(r) < 0.1 * sd), volclust=pd.Series(np.abs(r)).autocorr(1))  # flat bars; ac1 of |r|


def hurst_domain(t):
    """A Hurst exponent lives in [0, 1]. The estimator is applied the same way everywhere (aggregated variance of per-bar
    log returns of the price); when the price is a stationary, zero-mean oscillating level (seismic), the increments are
    over-differenced and the raw estimate falls below 0. Keep the raw estimate in hurst_raw; hurst becomes NaN there."""
    t = t.copy(); t['hurst_raw'] = t.hurst; t['hurst'] = t.hurst.where(t.hurst.between(0, 1)); return t


def show_hurst(t):
    """Render out-of-domain Hurst as text for tables (drops the hurst_raw helper column)."""
    t = t.copy(); raw = t.pop('hurst_raw') if 'hurst_raw' in t else t.hurst
    t['hurst'] = [f'{h:.3g}' if np.isfinite(h) else f'N/A (stationary/oscillatory; raw est. {r:.2f})' if np.isfinite(r) else 'N/A'
                  for h, r in zip(t.hurst.astype(float), raw.astype(float))]
    return t


FP_CAVEATS = """Read before quoting a number:
- **Seismic: Hurst is shown as N/A because the raw estimate of -1.03 is not a Hurst exponent.** The aggregated-variance estimator is only valid
  between 0 and 1. Raw ground velocity oscillates around zero (lag-1 autocorrelation -0.61), so variance shrinks as
  the scale grows. Read it as extreme mean reversion.
- **River (USGS 02336300 Peachtree Creek, Atlanta): Hurricane Helene (Sept 2024) dominates the tails.** Excess kurtosis
  is about 7,800 and the largest move is 108 sd.
- **River: R per trade explodes.** 89% of bars are flat, so ATR14 collapses toward zero and R per trade (move / ATR)
  explodes to about +-100. This is why the Signed Sensitivity Profile scores compounded equity (Sharpe, max drawdown)
  instead of R.
- Any Hurst value outside 0-1 means a few huge moves or a zero-mean oscillation dominate the series.
"""

FP_COLS = ['bars', 'hurst', 'ac1', 'vr16', 'periodicity', 'period_bars', 'kurtosis', 'max_move', 'flat', 'volclust']


def tmpl(n, freq='4h'):
    """Neutral reference calendar (1% per-bar std): fingerprints are scale-free, so any reference gives the same numbers."""
    return pd.DataFrame({'time': pd.date_range('2020-01-01', periods=n, freq=freq), 'open': 100.0, 'volume': 1.0,
                         'close': 100.0 * np.exp(np.random.default_rng(0).standard_normal(n) * 0.01).cumprod()})


def fp_table():
    import nullmarkets as N
    rows = []
    for name, s in SOURCES.items():
        if not (CACHE / s['file']).exists(): print(f'{name}: not fetched'); continue
        c = candles(name); m = to_market(c, tmpl(len(c), s['candle']))
        rows.append(dict(market=f'alien: {name} ({s["candle"]})', intended=s['pathology'], **fingerprint(m.close.values)))
    for name, df in reference_markets().items(): rows.append(dict(market=f'real: {name}', intended='', **fingerprint(df.close.values)))
    t = tmpl(15000, '4h')
    for name, kw in (('random walk', {}), ('random walk + vol clustering', dict(garch=True)), ('persistence dial H 0.3', dict(H=0.3)),
                     ('persistence dial H 0.7', dict(H=0.7)), ('fat-tail dial df 3', dict(tail_df=3)),
                     ('periodicity dial amp 2', dict(cycle=2.0))):
        kw = dict(kw); H = kw.pop('H', 0.5)
        f = [fingerprint(N.synth(t, H, s, sig=0.01, **kw).close.values) for s in range(3)]
        rows.append(dict(market=f'synthetic: {name}', intended='(mean of 3 seeds)', **pd.DataFrame(f).mean().to_dict()))
    return pd.DataFrame(rows)[['market', 'intended'] + FP_COLS]


REAL_CACHE = HERE / 'real_cache'   # git-ignored; filled on first use from public, keyless sources
BINANCE = 'https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/{iv}/BTCUSDT-{iv}-{m}.zip'


def ohlc(d, rule=None, since=None, until=None, last=None):
    """Sort, dedupe, optionally resample (left-labelled, empty bins dropped: no interpolation) and slice."""
    d = d.sort_values('time').drop_duplicates('time')
    if rule: d = d.set_index('time')[['open', 'high', 'low', 'close', 'volume']].resample(rule, label='left', closed='left').agg(
        {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna().reset_index()
    if since: d = d[d.time >= since]
    if until: d = d[d.time < until]
    d = d[['time', 'open', 'high', 'low', 'close', 'volume']].reset_index(drop=True)
    return d.iloc[-last:].reset_index(drop=True) if last else d


def binance(iv, first, last):
    """BTCUSDT spot klines from Binance's public archive (data.binance.vision: monthly zips, no key), cached as downloaded."""
    d = REAL_CACHE / 'binance'; d.mkdir(parents=True, exist_ok=True); (REAL_CACHE / '.gitignore').write_text('*\n'); out = []
    for m in pd.period_range(first, last, freq='M').strftime('%Y-%m'):
        f = d / f'BTCUSDT-{iv}-{m}.zip'
        if not f.exists():
            u = BINANCE.format(iv=iv, m=m); f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
            print(f'fetched {f.name}', flush=True); time.sleep(0.2)
        with zipfile.ZipFile(f) as z: out.append(pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), dtype=str))
    k = pd.concat(out); k = k[k[0].str.isdigit()]   # some archive months carry a header row
    ts = k[0].astype('int64').values; ts = np.where(ts > 10 ** 14, ts // 1000, ts)   # the archive moved to microseconds in 2025
    return pd.DataFrame(dict(time=pd.to_datetime(ts, unit='ms'), **{c: k[j].astype(float).values for j, c in
                                                                     enumerate(('open', 'high', 'low', 'close', 'volume'), 1)}))


def spy_daily():
    import validate_macro as M   # Yahoo daily, ETF-adjusted, same loader as the 20-year check (imported late: it imports this module)
    M.fetch(); return ohlc(M.load('SPY'), since='2013-01-01', until='2023-01-01')


# Real reference markets: public, keyless and reproducible (fixed date ranges). No equity-index intraday source passed the
# data checks (Yahoo NQ=F hourly: quarterly roll gaps and vendor spikes; QQQ with extended hours: 58% zero-volume bars and a
# +21% print), so the intraday reference is BTC 15m.
REAL = {'BTC 4h (Binance 2019-08 to 2026-11)': lambda: ohlc(binance('1h', '2019-08', '2026-11'), '4h', '2019-08-20'),
        'BTC 15m (Binance, 20000 bars to 2026-11)': lambda: ohlc(binance('15m', '2026-04', '2026-11'), last=20000),
        'SPY daily (Yahoo 2013-22)': spy_daily}


def real(prefix):
    k = [k for k in REAL if k.startswith(prefix)]; assert len(k) == 1, f'{prefix!r} matches {k}'; return REAL[k[0]]()


def reference_markets(): return {k: f() for k, f in REAL.items()}


def fmt(t):
    cols = list(t.columns); out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for _, r in t.iterrows():
        out.append('| ' + ' | '.join(f'{v:.0f}' if c in ('bars',) else f'{v:.3g}' if isinstance(v, float) else str(v) for c, v in r.items()) + ' |')
    return '\n'.join(out)


# ------------------------------------------------------------------------------------------------------------ city mode
def city(name, pick=None, candle='4h', years=10):
    if pd.Timedelta(candle) < pd.Timedelta('4h'):
        sys.exit(f'Open-Meteo gives hourly readings: a {candle} candle would hold fewer than {MIN_READINGS} real readings, and '
                 'finer candles would need interpolation (fake straight-line trends). Use --candle 4h or 1d.')
    j = json.loads(get('https://geocoding-api.open-meteo.com/v1/search?' + urllib.parse.urlencode({'name': name, 'count': 10})))
    res = j.get('results') or []
    if not res: sys.exit(f'no place called {name!r} found')
    if len(res) > 1 and pick is None:
        print(f'{name!r} is ambiguous - rerun with --pick N:')
        for i, r in enumerate(res, 1): print(f'  {i}. {r["name"]}, {r.get("admin1", "")}, {r.get("country", "")} ({r["latitude"]:.2f}, {r["longitude"]:.2f})')
        sys.exit(2)
    r = res[(pick or 1) - 1]; tag = f'{r["name"]}_{r.get("country_code", "")}_{r["latitude"]:.2f}_{r["longitude"]:.2f}'.replace(' ', '-')
    f = CACHE / f'temperature_{tag}.csv'; y1 = pd.Timestamp.now().year - 1
    if not f.exists(): fetch_temperature(f, r['latitude'], r['longitude'], y1 - years + 1, y1)
    c = candles(f, candle); print(f'{r["name"]}, {r.get("country", "")}: {len(c)} {candle} candles cached in {f}\n{OPEN_METEO}')
    print(fmt(pd.DataFrame([fingerprint(to_market(c, tmpl(len(c), candle)).close.values)])))
    return f


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    a = sp.add_parser('fetch'); a.add_argument('which', nargs='?', default='all')
    b = sp.add_parser('city'); b.add_argument('name'); b.add_argument('--pick', type=int); b.add_argument('--candle', default='4h')
    b.add_argument('--years', type=int, default=10)
    sp.add_parser('fingerprint')
    c = sp.add_parser('real-csv', help='write a public real market to CSV (e.g. for selftest.py)')
    c.add_argument('market', help='name prefix, e.g. "BTC 15m"'); c.add_argument('out')
    g = ap.parse_args()
    if g.cmd == 'fetch':
        for k in (SOURCES if g.which == 'all' else [g.which]):
            f = CACHE / SOURCES[k]['file']; CACHE.mkdir(exist_ok=True)
            if f.exists(): print(f'{k}: cached ({f.name})'); continue
            try: SOURCES[k]['fetch'](f)
            except Exception as e: print(f'{k}: FAILED {e}', flush=True)
    elif g.cmd == 'city': city(g.name, g.pick, g.candle, g.years)
    elif g.cmd == 'real-csv': d = real(g.market); d.to_csv(g.out, index=False); print(f'{len(d)} bars -> {g.out}')
    else:
        t = hurst_domain(fp_table()); t.to_csv(HERE / 'alien_fingerprint.csv', index=False, float_format='%.4g'); t = show_hurst(t)
        md = (f'# Alien-market fingerprints (measured on per-bar log returns)\n\n{fmt(t)}\n\n{FP_CAVEATS}\nSources: {CREDITS}\n')
        (HERE / 'alien_fingerprint.md').write_text(md, encoding='utf-8'); print(md)
