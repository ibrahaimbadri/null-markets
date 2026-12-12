"""A truly out-of-sample test of the Signed Sensitivity Profile: predictions locked BEFORE the data exists.

  lock    write dna_out/oos_lock.json once (refuses if it exists): for every built-in strategy, the sign the current
          profile predicts for the rank correlation between a real-window trait and the window's Sharpe / max drawdown
          (validate_real.predictions: rows with |z| >= 2), the market, the scoring period (every window starts
          2027-01-01 or later), the window size, the scoring rule, and SHA-256 hashes of the profile CSVs and the code.
          Committing it to the public repository timestamps it.
  verify  recompute the hashes: the lock file itself, and whether the scoring code changed since the lock.
  score   fetch the period's data and score every strategy whose period has ended (each prediction: Match / Mismatch at
          p < 0.05, Weak otherwise, as in Layer 4). Headline, stated at lock time: one-sided sign test of same-sign vs
          opposite-sign results over all non-zero predictions. --interim scores what exists so far, labelled INTERIM:
          not the test.
Traits: Hurst, ac1|r| and excess kurtosis, the per-window estimators Layer 4 validated against estimator noise. The
trend-length traits are not predicted: no per-window estimator for them has been validated yet.
usage: python -I oos.py lock | verify | score [--interim] [--out dna_out]"""
import sys, pathlib, argparse, hashlib, json, datetime
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, pandas as pd
from scipy import stats
import aliens as A, dna, validate_real as V

LOCK = 'oos_lock.json'
CODE = ['oos.py', 'validate_real.py', 'aliens.py', 'dna.py', 'nullmarkets.py', 'strategies.py', 'testcases.py']
DAILY = ['SPY', 'GLD', 'TLT', 'EURUSD=X', 'BTC-USD']
PLAN = {'ma': dict(market='BTCUSDT 15m (Binance archive)', start='2027-01-01', end='2027-12-31', window=500),
        'emacross': dict(market='BTCUSDT 15m (Binance archive)', start='2027-01-01', end='2027-12-31', window=500),
        'donchian': dict(market='BTCUSDT 4h from 1h (Binance archive)', start='2027-01-01', end='2029-12-31', window=500),
        'rsi2': dict(market='daily ' + ', '.join(DAILY) + ' (Yahoo), windows pooled', start='2027-01-01', end='2029-12-31', window=250)}
RULE = ('Each prediction: Spearman rho of window trait vs window metric; Match = same sign as predicted and p < 0.05, '
        'Mismatch = opposite sign and p < 0.05, Weak otherwise. Headline: one-sided binomial sign test of same-sign vs '
        'opposite-sign results over all non-zero predictions (p < 0.05 = the profile predicts out of sample). Gross of '
        'costs, compounded, as in the profile. A strategy is scored only after its end date plus 7 days.')
sha = lambda b: hashlib.sha256(b).hexdigest()


def lock(out):
    path = out / LOCK
    if path.exists(): sys.exit(f'{path} exists: a lock is written once. Use verify or score.')
    st = {}
    for s, plan in PLAN.items():
        prof = out / f'dna_{s}_profile.csv'; pred = V.predictions(s, out, prof)
        st[s] = dict(plan, title=dna.STRATS[s][2], profile_sha256=sha(prof.read_bytes()),
                     predictions=[dict(trait=tr, metric=m, sign=int(sg), source=src) for (tr, m), (sg, src) in pred.items()])
    body = dict(locked_on=datetime.date.today().isoformat(), rule=RULE, traits=V.TRAITS, strategies=st,
                code_sha256={f: sha((HERE / f).read_bytes()) for f in CODE})
    txt = json.dumps(body, indent=1, sort_keys=True); path.write_text(txt, encoding='utf-8')
    print(f'locked {path}\nSHA-256 {sha(txt.encode())}\n' + '\n'.join(
        f'  {s}: {sum(p["sign"] != 0 for p in v["predictions"])} non-zero predictions, scored after {v["end"]}' for s, v in st.items()))


def verify(out):
    txt = (out / LOCK).read_text(encoding='utf-8'); L = json.loads(txt); print(f'lock SHA-256 {sha(txt.encode())} (locked {L["locked_on"]})')
    changed = [f for f, h in L['code_sha256'].items() if sha((HERE / f).read_bytes()) != h]
    print('code unchanged since the lock' if not changed else f'code CHANGED since the lock: {changed} - score with the '
          'commit that holds the lock (git log -- dna_out/oos_lock.json) for the official result')
    return L, changed


def data(s, start, end):
    """The scoring data, fetched fresh. Bars before `start` are indicator warm-up only: windows start at `start`."""
    if s in ('ma', 'emacross', 'donchian'):
        iv = '1h' if s == 'donchian' else '15m'; w0 = (pd.Timestamp(start) - pd.Timedelta('62D'))
        last = (pd.Timestamp(datetime.date.today()).replace(day=1) - pd.Timedelta('1D'))   # the archive publishes whole months
        m1 = min(pd.Timestamp(end), last).strftime('%Y-%m')
        d = A.ohlc(A.binance(iv, w0.strftime('%Y-%m'), m1), '4h' if s == 'donchian' else None, since=w0.strftime('%Y-%m-%d'), until=end + ' 23:59')
        return {'BTCUSDT': d}
    import validate_macro as M, urllib.request, time
    M.CACHE = A.REAL_CACHE / 'oos'; M.CACHE.mkdir(parents=True, exist_ok=True); out = {}
    p0 = int(pd.Timestamp(start).timestamp()) - 400 * 86400; p1 = int(time.time())   # 200-day warm-up for RSI2's SMA200
    for sym in DAILY:
        u = f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1={p0}&period2={p1}'
        (M.CACHE / f'{sym}.json').write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        d = M.load(sym); out[sym] = d[d.time <= pd.Timestamp(end) + pd.Timedelta('1D')].reset_index(drop=True); time.sleep(1)
    return out


def windows(s, d, start, W):
    """Per-window traits and the strategy's performance, as validate_real.regime (windows start at `start`)."""
    strat = dna.STRATS[s][0]; tr = strat(d); r = V.bar_returns(d, tr); ent = np.array([t[0] for t in tr])
    ann = np.sqrt(len(d) / max((d.time.iloc[-1] - d.time.iloc[0]).days / 365.25, 1e-9)); a0 = int((d.time >= pd.Timestamp(start)).argmax())
    rows = []
    for a in range(a0, len(d) - W + 1, W):
        f = A.fingerprint(d.close.values[a:a + W])
        rows.append(dict(start=d.time.iloc[a], trades=int(((ent >= a) & (ent < a + W)).sum()), **{k: f[k] for k in V.TRAITS}, **V.perf(r[a + 1:a + W], ann)))
    return pd.DataFrame(rows)


def score_one(s, cfg, frames):
    w = pd.concat([windows(s, d, cfg['start'], cfg['window']).assign(asset=k) for k, d in frames.items()], ignore_index=True)
    w = w[np.isfinite(w.sharpe)]; res = []
    for p in cfg['predictions']:
        if not p['sign'] or len(w) < 5: res.append(dict(strategy=s, **p, windows=len(w), rho=np.nan, p=np.nan, verdict='— (no prediction)' if not p['sign'] else 'n/a (< 5 windows)')); continue
        rho, pv = stats.spearmanr(w[p['trait']], w[p['metric']])
        res.append(dict(strategy=s, **p, windows=len(w), rho=rho, p=pv, verdict=V.verdict(p['sign'], rho, pv)))
    return pd.DataFrame(res)


def headline(t):
    t = t[(t.sign != 0) & np.isfinite(t.rho)]; same = int((np.sign(t.rho) == t.sign).sum()); n = len(t)
    p = stats.binomtest(same, n, 0.5, alternative='greater').pvalue if n else np.nan
    return same, n, p


def score(out, interim):
    L, changed = verify(out); today = datetime.date.today().isoformat(); tabs = []
    for s, cfg in L['strategies'].items():
        due = (pd.Timestamp(cfg['end']) + pd.Timedelta('7D')).date().isoformat()
        if today < due and not interim: print(f'{s}: not scored - its period ends {cfg["end"]} (scoreable from {due})'); continue
        if today < cfg['start']: print(f'{s}: no data yet - its period starts {cfg["start"]}'); continue
        tabs.append(score_one(s, cfg, data(s, cfg['start'], cfg['end'])))
    if not tabs: return
    t = pd.concat(tabs, ignore_index=True); same, n, p = headline(t)
    tag = 'INTERIM (not the test: the period has not ended)' if interim else 'OFFICIAL' + (' - but the code changed since the lock' if changed else '')
    lines = [f'# Out-of-sample score, {tag}', f'Lock: {LOCK} (locked {L["locked_on"]}). Scored {today}.', '', L['rule'], '',
             A.fmt(t[['strategy', 'trait', 'metric', 'sign', 'source', 'windows', 'rho', 'p', 'verdict']]), '',
             f'**Headline:** {same} of {n} non-zero predictions have the predicted sign (one-sided sign test p {p:.3f}).']
    f = out / ('oos_interim.md' if interim else 'oos_score.md'); f.write_text('\n'.join(lines) + '\n', encoding='utf-8'); print('\n'.join(lines[-1:]), f'-> {f}')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['lock', 'verify', 'score']); ap.add_argument('--interim', action='store_true')
    ap.add_argument('--out', default=str(HERE / 'dna_out')); g = ap.parse_args(); out = pathlib.Path(g.out)
    {'lock': lambda: lock(out), 'verify': lambda: verify(out), 'score': lambda: score(out, g.interim)}[g.cmd]()


if __name__ == '__main__': main()
