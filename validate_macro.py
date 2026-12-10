"""High-power real-market validation of the Strategy DNA on ~20 years of daily bars from 5 asset classes.
Same compounded, gross-of-costs accounting as the profile; same gates, sizing and estimators as validate_real.py; no tuning.

  1 pooled regime match: 500-bar windows pooled over SPY, GLD, TLT, EURUSD, BTC; Spearman rho and quartile spreads, raw
    and within-asset demeaned; spread/noise against random-walk windows; the MA vol-clustering effect against skew/leverage.
  2 blind intervention on 10-year halves (BTC ~6), per asset and as a pooled win-rate over the 10 asset-halves.
Predictions are locked first: daily profiles on the SPY 20-year template (python -I validate_macro.py --profile <s>).
EMACross is skipped: its 09:30-16:00 New York session filter needs intraday timestamps, so on daily bars it never trades.

usage: python -I validate_macro.py --fetch | --profile <ma|donchian|rsi2> | [--run] | --report
Data cache: real_cache/ (git-ignored; raw market data is never committed)."""
import sys, pathlib, argparse, json, time, urllib.request
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, pandas as pd
from scipy import stats
import nullmarkets as N, aliens as A, dna, validate_real as V

CACHE = HERE / 'real_cache'; OUT = HERE / 'dna_out'
ASSETS = {'SPY': True, 'GLD': True, 'TLT': True, 'EURUSD=X': False, 'BTC-USD': False}   # True = ETF: adjust for dividends/splits
STRATS = ('ma', 'donchian', 'rsi2'); W = 500; TRAITS = V.TRAITS
LAG = {'ma': 1, 'donchian': 0, 'rsi2': 1}   # signal bar = entry - LAG (Donchian fills at its signal close)


# ---------------------------------------------------------------- data
def fetch():
    CACHE.mkdir(exist_ok=True); (CACHE / '.gitignore').write_text('*\n')
    for sym in ASSETS:
        f = CACHE / f'{sym}.json'
        if f.exists(): continue
        u = f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1136073600&period2={int(time.time())}'
        f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        print(f'fetched {sym}: {f.stat().st_size // 1024} KB', flush=True); time.sleep(1)


def load(sym):
    """Daily OHLC; ETFs scaled by adjclose/close; null bars dropped; the last (possibly unfinished) bar dropped;
    high/low widened to contain open/close where the vendor's bar is inconsistent (counted in the report)."""
    j = json.loads((CACHE / f'{sym}.json').read_text())['chart']['result'][0]; q = j['indicators']['quote'][0]
    df = pd.DataFrame(dict(time=pd.to_datetime(j['timestamp'], unit='s').normalize(), open=q['open'], high=q['high'], low=q['low'],
                           close=q['close'], volume=q['volume'], adj=j['indicators']['adjclose'][0]['adjclose']))
    df = df.dropna(subset=['open', 'high', 'low', 'close']); df = df[(df[['open', 'high', 'low', 'close']] > 0).all(axis=1)]
    df = df.drop_duplicates('time', keep='last').iloc[:-1].reset_index(drop=True)
    if ASSETS[sym]:
        k = df.adj / df.close
        for c in ('open', 'high', 'low', 'close'): df[c] = df[c] * k
    # vendor spikes: a bar that OPENS > 3 trailing sd away, closes > 5 sd away and fully reverses on the next bar
    # (e.g. EURUSD 2008-12-08 +16% then -14%)
    for _ in range(3):
        r = np.log(df.close).diff(); sd = r.rolling(20, min_periods=10).std().shift(1); nx = r.shift(-1)
        gap = np.log(df.open / df.close.shift(1))   # a vendor spike already opens there; a real crash starts at the last close
        spike = (r.abs() > 5 * sd) & (np.sign(nx) == -np.sign(r)) & ((r + nx).abs() < 0.25 * r.abs()) & (gap * np.sign(r) > 3 * sd)
        df.attrs['spikes'] = df.attrs.get('spikes', 0) + int(spike.sum()); df = df[~spike].reset_index(drop=True)
    bad = int(((df.high < df[['open', 'close']].max(axis=1)) | (df.low > df[['open', 'close']].min(axis=1))).sum())
    df['high'] = df[['high', 'open', 'close']].max(axis=1); df['low'] = df[['low', 'open', 'close']].min(axis=1)
    df['volume'] = df.volume.fillna(0.0); df.attrs['fixed_bars'] = bad
    return df[['time', 'open', 'high', 'low', 'close', 'volume']]


def ann_of(df): return np.sqrt(len(df) / ((df.time.iloc[-1] - df.time.iloc[0]).days / 365.25))


# ---------------------------------------------------------------- 1 pooled regime match
def win_traits(c):
    r = np.diff(np.log(c)); f = A.fingerprint(c)
    return dict(**{k: f[k] for k in TRAITS}, skew=stats.skew(r), leverage=stats.spearmanr(r[:-1], np.abs(r[1:]))[0],
                vol=r.std() * np.sqrt(252))


def windows(s, data):
    rows = []
    for a, df in data.items():
        tr = dna.STRATS[s][0](df); r = V.bar_returns(df, tr); ent = np.array([t[0] for t in tr]); ann = ann_of(df)
        for i in range(0, len(df) - W + 1, W):
            rows.append(dict(asset=a, start=df.time.iloc[i], trades=int(((ent >= i) & (ent < i + W)).sum()),
                             **win_traits(df.close.values[i:i + W]), **V.perf(r[i + 1:i + W], ann)))
    w = pd.DataFrame(rows); return w[np.isfinite(w.sharpe)].reset_index(drop=True)


def noise(data, seeds=3):
    """The same estimators on random-walk windows of the same size, built on each asset's calendar and volatility."""
    rows = [dict(asset=a, **win_traits(g.close.values[i:i + W])) for a, df in data.items()
            for g in (N.synth(df, 0.5, 6000 + k) for k in range(seeds)) for i in range(0, len(df) - W + 1, W)]
    return pd.DataFrame(rows)


demean = lambda w, cols: w[cols] - w.groupby('asset')[cols].transform('mean')


def partial_rho(w, x, y, ctrl):
    """Spearman partial correlation: Pearson on residuals of ranks after OLS on the control ranks."""
    R = w[[x, y] + ctrl].rank(); Z = np.c_[np.ones(len(R)), R[ctrl].values]
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return stats.pearsonr(res(R[x].values), res(R[y].values))


def regime(data, nz):
    out, extra = [], []
    nd = demean(nz, list(TRAITS))
    for s in STRATS:
        w = windows(s, data); w.to_csv(OUT / f'macro_windows_{s}.csv', index=False)
        pred = V.predictions(s, OUT, OUT / f'macro_profile_{s}.csv'); dm = demean(w, list(TRAITS) + ['sharpe', 'maxdd'])
        for tr, label in TRAITS.items():
            q1, q3 = w[tr].quantile([0.25, 0.75]); lo, hi = w[w[tr] <= q1], w[w[tr] >= q3]
            row = dict(strategy=s, trait=label, windows=len(w), assets=w.asset.nunique(),
                       spread_noise_pooled=w[tr].std() / nz[tr].std(), spread_noise_within=dm[tr].std() / nd[tr].std())
            for m in ('sharpe', 'maxdd'):
                sg, src = pred[tr, m]; rho, p = stats.spearmanr(w[tr], w[m]); rd, pd_ = stats.spearmanr(dm[tr], dm[m])
                row.update({f'{m}_pred': {1: '+', -1: '−', 0: '0'}[int(sg)], f'{m}_rho': rho, f'{m}_p': p,
                            f'{m}_q': hi[m].mean() - lo[m].mean(), f'{m}_verdict': V.verdict(sg, rho, p),
                            f'{m}_rho_within': rd, f'{m}_p_within': pd_, f'{m}_verdict_within': V.verdict(sg, rd, pd_)})
            out.append(row)
        if s == 'ma':   # does the intraday (BTC 15m) vol-clustering result replicate, and is it skew / leverage?
            for lab, ww in (('pooled', w), ('within-asset', pd.concat([w[['asset']], demean(w, ['volclust', 'skew', 'leverage', 'vol', 'sharpe'])], axis=1))):
                e = dict(sample=lab)
                for x in ('volclust', 'skew', 'leverage', 'vol'): e[f'rho({x},Sharpe)'] = stats.spearmanr(ww[x], ww.sharpe)
                for x in ('skew', 'leverage', 'vol'): e[f'rho(volclust,{x})'] = stats.spearmanr(ww.volclust, ww[x])
                e['partial rho(volclust,Sharpe | skew, leverage)'] = partial_rho(ww, 'volclust', 'sharpe', ['skew', 'leverage'])
                e['partial rho(volclust,Sharpe | skew, leverage, vol)'] = partial_rho(ww, 'volclust', 'sharpe', ['skew', 'leverage', 'vol'])
                extra.append({k: (f'{v[0]:+.2f} (p {v[1]:.3f})' if isinstance(v, tuple) or hasattr(v, 'pvalue') else v) for k, v in e.items()})
    return pd.DataFrame(out), pd.DataFrame(extra)



def intraday_volclust():
    """The intraday MA vol-clustering result this section tries to replicate, read from validate_real.py's output."""
    f = OUT / 'validate_regime_ma.csv'
    if not f.exists(): return 'run validate_real.py first'
    r = pd.read_csv(f); r = r[r.trait.str.startswith('ac1')].iloc[0]; return f'rho {r.sharpe_rho:+.2f}, p {r.sharpe_p:.2f}'


# ---------------------------------------------------------------- 2 blind intervention on halves
SIZE = [('inverse-ATR vol sizing (cap 2x)', 'fix', None, V.vol_weight, 'sizing'),
        ('inverted: ATR-proportional sizing', 'control', None, lambda df: V.vol_weight(df, inverse=True), 'sizing')]
GATE = {s: [(n, r, g, w, 'chop filter') for n, r, g, w in V.VARIANTS['ma']] for s in ('ma', 'donchian')}
GATE['rsi2'] = [(n, r, g, w, 'trend filter' if 'ADX' in n else 'shock lockout') for n, r, g, w in V.VARIANTS['rsi2'][:4]]


def intervention(data):
    rows = []
    for s in STRATS:
        for a, df in data.items():
            n = len(df); mid = n // 2; ann = ann_of(df); yrs = (df.time.iloc[-1] - df.time.iloc[0]).days / 365.25
            for name, role, gate, weight, fam in [('baseline', 'baseline', None, None, '')] + GATE[s] + SIZE:
                tr = V.gated(s, gate)(df); wt = weight(df) if weight else None
                r = V.bar_returns(df, tr, wt, LAG[s]); ent = np.array([t[0] for t in tr], int)
                row = dict(strategy=s, asset=a, variant=name, role=role, family=fam, se_half=np.sqrt(2 / yrs))
                for h, (lo, hi) in (('H1', (0, mid)), ('H2', (mid, n))):
                    k = (ent >= lo) & (ent < hi)
                    row.update({f'{h}_trades': int(k.sum()), **{f'{h}_{m}': v for m, v in V.perf(r[lo:hi], ann).items()},
                                f'{h}_weight': float(np.mean(wt[ent[k] - LAG[s]])) if wt is not None and k.any() else 1.0,
                                f'{h}_start': df.time.iloc[lo].date(), f'{h}_years': (df.time.iloc[hi - 1] - df.time.iloc[lo]).days / 365.25})
                rows.append(row)
    return pd.DataFrame(rows)


def winrates(iv):
    out = []
    for (s, fam), g in iv[iv.role == 'fix'].groupby(['strategy', 'family']):
        for _, fx in g.drop_duplicates('variant').iterrows():
            row = dict(strategy=s, fix=fx.variant); k = {}
            for a in iv.asset.unique():
                b = iv[(iv.strategy == s) & (iv.asset == a)]; fa = b[b.variant == fx.variant].iloc[0]
                base = b[b.role == 'baseline'].iloc[0]; ctl = b[(b.role == 'control') & (b.family == fam)].iloc[0]
                for h in ('H1', 'H2'):
                    for ref, rr in (('baseline', base), ('control', ctl)):
                        k.setdefault(f'Sharpe > {ref}', []).append(fa[f'{h}_sharpe'] > rr[f'{h}_sharpe'])
                        k.setdefault(f'MaxDD < {ref}', []).append(fa[f'{h}_maxdd'] < rr[f'{h}_maxdd'])
            for c, v in k.items():
                v = np.array(v, bool); row[c] = f'{v.sum()}/{len(v)} (p {stats.binomtest(int(v.sum()), len(v)).pvalue:.2f})'
            out.append(row)
    return pd.DataFrame(out)


# ---------------------------------------------------------------- report
def report():
    reg = pd.read_csv(OUT / 'macro_regime.csv'); ma = pd.read_csv(OUT / 'macro_ma_volclust.csv')
    iv = pd.read_csv(OUT / 'macro_intervention.csv'); wr = pd.read_csv(OUT / 'macro_winrates.csv')
    meta = json.loads((OUT / 'macro_meta.json').read_text())
    f = lambda x, d=2: '' if pd.isna(x) else f'{x:+.{d}f}'
    L = ['# High-power real-market validation of the Strategy DNA (daily, 5 asset classes)', '',
         'Gross of costs, compounded (whole account 1x per position), as in the profile. Same gates, sizing and estimators as '
         'validate_real.py; nothing tuned. Data: Yahoo Finance daily (ETFs scaled by adjclose/close). EMACross skipped: its '
         'New York 09:30-16:00 session filter needs intraday timestamps, so it never trades on daily bars.', '',
         '| asset | bars | from | to | 500-bar windows | vendor spikes dropped | inconsistent bars widened |', '|---|---|---|---|---|---|---|']
    L += [f'| {a} | {m["bars"]} | {m["from"]} | {m["to"]} | {m["bars"] // W} | {m["spikes"]} | {m["fixed"]} |' for a, m in meta.items()]
    L += ['', '## 1 Pooled regime match (prediction check)', '',
          'Predictions locked before the real run: daily Signed Sensitivity Profiles on the SPY 20-year template '
          '(dna_out/macro_profile_<s>.csv; sign of each row with |z| >= 2, mean reversion = low Hurst). Primary test: Spearman '
          'rho over all pooled 500-bar windows. Within-asset: trait and metric demeaned per asset, so only regimes that vary in time '
          'inside an asset count. Match / Mismatch need p < 0.05. spread/noise = sd of the trait across windows / sd of the same '
          'estimator on random-walk windows of the same size (pooled, and within-asset demeaned).', '',
          '| strategy | trait | windows | spread/noise pooled | within | Sharpe pred | rho pooled (p) | verdict | rho within (p) | verdict | top-bottom Q Sharpe | MaxDD pred | rho pooled (p) | verdict | rho within (p) | verdict | top-bottom Q MaxDD (pp) |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for _, r in reg.iterrows():
        L.append(f'| {r.strategy} | {r.trait} | {r.windows} | {r.spread_noise_pooled:.1f} | {r.spread_noise_within:.1f} | {r.sharpe_pred} | '
                 f'{f(r.sharpe_rho)} ({r.sharpe_p:.3f}) | {r.sharpe_verdict} | {f(r.sharpe_rho_within)} ({r.sharpe_p_within:.3f}) | '
                 f'{r.sharpe_verdict_within} | {f(r.sharpe_q)} | {r.maxdd_pred} | {f(r.maxdd_rho)} ({r.maxdd_p:.3f}) | {r.maxdd_verdict} | '
                 f'{f(r.maxdd_rho_within)} ({r.maxdd_p_within:.3f}) | {r.maxdd_verdict_within} | {f(100 * r.maxdd_q, 1)} |')
    L += ['', 'MaxDD sign: + means deeper drawdown. Contemporaneous: each window is scored on the bars its trait is measured on. '
          '24 tests per column: about one p < 0.05 is expected by chance.', '',
          f'### Does the MA vol-clustering result on BTC 15m replicate ({intraday_volclust()})? Skew / leverage?', '',
          'leverage = Spearman rho of r(t) with |r(t+1)| inside the window (negative = falls raise volatility); vol = annualised sd.', '',
          '| sample | ' + ' | '.join(c for c in ma.columns if c != 'sample') + ' |', '|' + '---|' * len(ma.columns)]
    L += ['| ' + ' | '.join(str(v) for v in r.values) + ' |' for _, r in ma.iterrows()]
    L += ['', '## 2 Blind intervention on chronological halves', '',
          'Same textbook defaults as validate_real.py, inverted gate / inverted sizing as negative control. Sizing: inverse ATR% '
          'to a trailing 1000-bar median ATR% target (cap 2x), so the average weight stays near 1x (column w) and a drawdown cut '
          'is not just lower leverage. Sharpe standard error per half ~ 1/sqrt(years) (column SE).', '',
          '### Pooled win rate over the 10 asset-halves (binomial two-sided p against a coin flip)', '',
          '| strategy | fix | ' + ' | '.join(c for c in wr.columns if c not in ('strategy', 'fix')) + ' |', '|' + '---|' * len(wr.columns)]
    L += ['| ' + ' | '.join(str(v) for v in r.values) + ' |' for _, r in wr.iterrows()]
    L += ['', '### Per asset', '',
          '| strategy | asset | variant | role | SE | H1 trades | H1 Sharpe | H1 MaxDD % | H1 w | H2 trades | H2 Sharpe | H2 MaxDD % | H2 w |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for _, r in iv.iterrows():
        L.append(f'| {r.strategy} | {r.asset} | {r.variant} | {r.role} | {r.se_half:.2f} | {r.H1_trades} | {f(r.H1_sharpe)} | '
                 f'{100 * r.H1_maxdd:.1f} | {r.H1_weight:.2f} | {r.H2_trades} | {f(r.H2_sharpe)} | {100 * r.H2_maxdd:.1f} | {r.H2_weight:.2f} |')
    L += ['', 'Halves: ' + '; '.join(f'{a} {g.H1_start.iloc[0]} ({g.H1_years.iloc[0]:.1f}y) / {g.H2_start.iloc[0]} ({g.H2_years.iloc[0]:.1f}y)'
                                     for a, g in iv[iv.variant == 'baseline'].groupby('asset', sort=False) if True)]
    (OUT / 'validate_macro.md').write_text('\n'.join(L) + '\n', encoding='utf-8'); print(f'wrote {OUT / "validate_macro.md"}')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--fetch', action='store_true'); ap.add_argument('--profile', choices=STRATS)
    ap.add_argument('--report', action='store_true'); ap.add_argument('--profile-seeds', type=int, default=10); g = ap.parse_args()
    if g.fetch: return fetch()
    if g.report: return report()
    if g.profile:
        t, meta = dna.profile(dna.STRATS[g.profile][0], load('SPY'), g.profile_seeds, log=lambda x: None)
        t.to_csv(OUT / f'macro_profile_{g.profile}.csv', index=False, float_format='%.5g')
        print(t[['trait', 'd_sharpe', 'z_sharpe', 'd_maxdd', 'z_maxdd', 'direction']].to_string()); return
    missing = [s for s in STRATS if not (OUT / f'macro_profile_{s}.csv').exists()]
    if missing: sys.exit(f'lock the predictions first: --profile {missing[0]}')
    data = {a: load(a) for a in ASSETS}
    for df in data.values(): V.causal_selftest(df)
    (OUT / 'macro_meta.json').write_text(json.dumps({a: dict(bars=len(d), fixed=d.attrs['fixed_bars'], spikes=d.attrs.get('spikes', 0), **{
        'from': str(d.time.iloc[0].date()), 'to': str(d.time.iloc[-1].date())}) for a, d in data.items()}))
    reg, ma = regime(data, noise(data)); reg.to_csv(OUT / 'macro_regime.csv', index=False); ma.to_csv(OUT / 'macro_ma_volclust.csv', index=False)
    iv = intervention(data); iv.to_csv(OUT / 'macro_intervention.csv', index=False); winrates(iv).to_csv(OUT / 'macro_winrates.csv', index=False)
    report()


if __name__ == '__main__':
    main()
