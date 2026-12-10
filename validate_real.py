"""Real-market validation of the Signed Sensitivity Profile: does the synthetic DNA predict real behaviour, and do its
actions help out of sample?

1 Regime match (prediction check). Each real series is cut into non-overlapping windows. In every window the same
  fingerprint estimators measure Hurst, ac1|r| (volatility clustering) and excess kurtosis (tails), and the strategy's
  real compounded return, Sharpe and max drawdown are taken from the same bars. Spearman rank correlation and top-minus-
  bottom-quartile differences are compared with the sign the profile predicted (dna_out/dna_<s>_profile.csv).
  Contemporaneous association only: a window's trait is measured on the bars it is scored on.
2 Blind intervention (action check). One textbook default per DNA action, fixed before any real result was looked at,
  and the inverted gate as a negative control. Scored on real data split into first and second half. No tuning.
  The gated strategies are rerun through the random-walk check() (truncation, fills, null test) for look-ahead bugs.

Gross of costs, compounded (whole account 1x per position), as in the profile.
usage: python -I validate_real.py [ma donchian rsi2 emacross] [--no-check] [--report] [--out dna_out]"""
import sys, pathlib, argparse
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, pandas as pd
from scipy import stats
import nullmarkets as N, strategies as S, aliens as A, dna

WIN = {'ma': 500, 'donchian': 500, 'rsi2': 250, 'emacross': 500}   # bars per window (SPY daily: one trading year)
TRAITS = {'hurst': 'Hurst', 'volclust': 'ac1|r| (vol clustering)', 'kurtosis': 'excess kurtosis (tails)'}
ROWS = {'hurst': [('trend persistence', 1), ('mean reversion', -1)], 'volclust': [('volatility clustering', 1)],
        'kurtosis': [('fat tails', 1)]}   # profile rows that predict each measured trait (mean reversion = low Hurst)


# ---------------------------------------------------------------- textbook gates and sizing (causal: bar i uses bars <= i)
def adx(df, n=14):
    """Wilder ADX(14)."""
    h, l, c = df.high.values, df.low.values, df.close.values; up = np.r_[0.0, np.diff(h)]; dn = np.r_[0.0, -np.diff(l)]
    rma = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().values; a = S.atr(h, l, c, n)
    with np.errstate(divide='ignore', invalid='ignore'):
        pdi = 100 * rma(np.where((up > dn) & (up > 0), up, 0.0)) / a; mdi = 100 * rma(np.where((dn > up) & (dn > 0), dn, 0.0)) / a
        x = rma(np.nan_to_num(100 * np.abs(pdi - mdi) / (pdi + mdi)))
    x = x.copy(); x[:2 * n] = np.nan; return x   # warm-up: neither gate nor its inverse is open


def shocked(df, k=3.0, bars=5, look=100):
    """True on a bar whose |log return| exceeds k x the trailing `look`-bar sd, and on the `bars` bars after it."""
    r = np.r_[np.nan, np.diff(np.log(df.close.values))]; sd = pd.Series(r).rolling(look).std().shift(1).values
    with np.errstate(invalid='ignore'): s = np.abs(r) > k * sd
    return pd.Series(s.astype(float)).rolling(bars + 1, min_periods=1).max().values > 0


def vol_weight(df, inverse=False, look=1000, cap=2.0):
    """Inverse-ATR sizing to a trailing median ATR% target (capped at 2x); inverse=True sizes UP with volatility."""
    ap = S.atr(df.high.values, df.low.values, df.close.values) / df.close.values
    tgt = pd.Series(ap).rolling(look, min_periods=100).median().values
    with np.errstate(divide='ignore', invalid='ignore'): w = ap / tgt if inverse else tgt / ap
    return np.clip(np.nan_to_num(w, nan=1.0, posinf=cap), 0, cap)


trending = lambda t: lambda df: adx(df) > t
choppy = lambda t: lambda df: adx(df) <= t
calm = lambda df: ~shocked(df)
# (variant, role, gate(df) or None, weight(df) or None)
VARIANTS = {
    'ma': [('chop filter: ADX14 > 20', 'fix', trending(20), None), ('inverted: ADX14 <= 20', 'control', choppy(20), None)],
    'donchian': [('chop filter: ADX14 > 20', 'fix', trending(20), None), ('inverted: ADX14 <= 20', 'control', choppy(20), None)],
    'rsi2': [('trend filter: ADX14 < 25', 'fix', lambda df: adx(df) < 25, None),
             ('inverted: ADX14 >= 25', 'control', lambda df: adx(df) >= 25, None),
             ('shock lockout: no entry 5 bars after |r| > 3 sd', 'fix', calm, None),
             ('inverted: entries only within 5 bars after a shock', 'control', shocked, None),
             ('both fixes', 'fix', lambda df: (adx(df) < 25) & calm(df), None)],
    'emacross': [('chop filter: ADX14 > 20', 'fix', trending(20), None), ('inverted: ADX14 <= 20', 'control', choppy(20), None),
                 ('inverse-ATR vol sizing (cap 2x)', 'fix', None, vol_weight),
                 ('inverted: ATR-proportional sizing', 'control', None, lambda df: vol_weight(df, inverse=True))]}


def gated(s, gate):
    """The strategy with entries only where gate(df) is True. MA is always in the market: a gated-off crossover closes the
    old position and stays flat until the next crossover (exactly: drop that trade)."""
    base = dna.STRATS[s][0]
    def f(df, delay=0):
        if gate is None: return base(df, delay)
        g = gate(df); o, h, l, c = (df[x].values for x in ('open', 'high', 'low', 'close'))
        if s == 'ma': return [t for t in base(df, delay) if g[t[0] - 1 - delay]]
        if s == 'donchian': return [t[:6] for t in S.donchian(o, h, l, c, delay=delay, gate=g)[0]]
        if s == 'rsi2': return S.rsi2(o, h, l, c, delay=delay, gate=g)
        return S.emacross(o, h, l, c, df.volume.values, df.time.values, delay=delay, gate=g)
    return f


def bar_returns(df, trades, w=None, lag=1):
    """Per-bar account return; with weights, each trade is sized by w at its signal bar (the bar before a next-open entry: lag=1; Donchian fills at the signal close: lag=0)."""
    if w is None: return dna.equity(df, trades)
    r = np.zeros(len(df))
    for t in trades: r += w[t[0] - lag] * dna.equity(df, [t])
    return np.maximum(r, -1.0)


def perf(r, ann):
    e = np.cumprod(np.r_[1.0, 1 + r]); sd = r.std()
    return dict(ret=e[-1] - 1, sharpe=r.mean() / sd * ann if sd > 0 else np.nan, maxdd=(1 - e / np.maximum.accumulate(e)).max())


def causal_selftest(df):
    """Gates and weights computed on a truncated series must equal the full-series values on the shared bars."""
    for cut in (len(df) // 2, len(df) - 7):
        part = df.iloc[:cut].reset_index(drop=True)
        for fn in (lambda d: adx(d), shocked, vol_weight):
            a, b = np.asarray(fn(part), float), np.asarray(fn(df)[:cut], float)
            assert np.array_equal(np.isnan(a), np.isnan(b)) and np.allclose(np.nan_to_num(a), np.nan_to_num(b), atol=1e-9), fn


# ---------------------------------------------------------------- 1 regime match
def predictions(s, out, path=None):
    """Signed prediction per (trait, metric) from the profile: sign of the row's delta where |z| >= 2, else 0."""
    p = pd.read_csv(path or HERE / 'dna_out' / f'dna_{s}_profile.csv').set_index('trait'); pred = {}
    for tr, rows in ROWS.items():
        for m in ('sharpe', 'maxdd'):
            v = [(k * np.sign(p.loc[r, f'd_{m}']), r) for r, k in rows
                 if p.loc[r, 'trades'] >= dna.MIN_TRADES and abs(p.loc[r, f'z_{m}']) >= 2]
            signs = {x for x, _ in v}
            pred[tr, m] = (0, 'conflicting rows') if len(signs) > 1 else (v[0][0], v[0][1]) if v else (0, 'neutral')
    return pred


def verdict(pred, rho, p):
    if not pred: return '— (no prediction)'
    if not np.isfinite(rho): return 'n/a'
    same = np.sign(rho) == pred
    return ('Match' if same else 'Mismatch') if p < 0.05 else ('Weak (same sign)' if same else 'Weak (opposite sign)')


def regime(s, df, trades, ann, out, noise_seeds=3):
    W = WIN[s]; r = bar_returns(df, trades); ent = np.array([t[0] for t in trades]); rows = []
    for a in range(0, len(df) - W + 1, W):
        f = A.fingerprint(df.close.values[a:a + W])
        rows.append(dict(start=df.time.iloc[a], trades=int(((ent >= a) & (ent < a + W)).sum()), **{k: f[k] for k in TRAITS},
                         **perf(r[a + 1:a + W], ann)))
    w = pd.DataFrame(rows); w = w[np.isfinite(w.sharpe)]
    # estimator noise: the same estimator on random-walk windows of the same size (no real trait variation there)
    nz = pd.DataFrame([A.fingerprint(g.close.values[a:a + W]) for g in (N.synth(df, 0.5, 6000 + k) for k in range(noise_seeds))
                       for a in range(0, len(df) - W + 1, W)])[list(TRAITS)].std()
    pred = predictions(s, out); res = []
    for tr, label in TRAITS.items():
        q1, q3 = w[tr].quantile([0.25, 0.75]); lo, hi = w[w[tr] <= q1], w[w[tr] >= q3]
        row = dict(strategy=s, trait=label, windows=len(w), window_bars=W, spread_vs_noise=w[tr].std() / nz[tr])
        for m in ('sharpe', 'maxdd'):
            rho, p = stats.spearmanr(w[tr], w[m]); sg, src = pred[tr, m]
            row.update({f'{m}_pred': {1: '+', -1: '−', 0: '0'}[int(sg)], f'{m}_pred_from': src, f'{m}_rho': rho, f'{m}_p': p,
                        f'{m}_top_minus_bottom_q': hi[m].mean() - lo[m].mean(), f'{m}_verdict': verdict(sg, rho, p)})
        res.append(row)
    return pd.DataFrame(res), w


# ---------------------------------------------------------------- 2 blind intervention
def intervention(s, df, ann, check, log):
    n = len(df); mid = n // 2; rows = []
    for name, role, gate, weight in [('baseline', 'baseline', None, None)] + VARIANTS[s]:
        fn = gated(s, gate); tr = fn(df); r = bar_returns(df, tr, weight(df) if weight else None); ent = np.array([t[0] for t in tr])
        row = dict(strategy=s, variant=name, role=role)
        for h, (a, b) in (('H1', (0, mid)), ('H2', (mid, n))):
            row.update({f'{h}_trades': int(((ent >= a) & (ent < b)).sum()), **{f'{h}_{k}': v for k, v in perf(r[a:b], ann).items()}})
        if check and gate is not None:
            res = N.check(fn, df, f'{dna.STRATS[s][2]} + {name}', log=lambda x: None); row['check'] = res['verdict']
            log(f'  check() {s} / {name}: {res["verdict"]}')
        elif check: row['check'] = 'same trades as baseline (sizing only; weights pass the causality self-test)' if weight else 'see dna report'
        rows.append(row)
    return pd.DataFrame(rows), df.time.iloc[mid]


# ---------------------------------------------------------------- report
def report(out):
    reg = pd.concat([pd.read_csv(p) for p in sorted(out.glob('validate_regime_*.csv'))])
    inv = pd.concat([pd.read_csv(p) for p in sorted(out.glob('validate_intervention_*.csv'))])
    f = lambda x, d=2: '' if pd.isna(x) else f'{x:+.{d}f}'
    L = ['# Real-market validation of the Strategy DNA', '',
         'Gross of costs, compounded (whole account 1x per position), as in the profile. Markets as in dna.py: MA and EMACross '
         'on BTC 15m (Binance, 20000 bars to 2026-11), Donchian on BTC 4h 2019-26, RSI2 on SPY daily 2013-22.', '',
         '## 1 Regime match (prediction check)', '',
         'Non-overlapping windows; traits from the same fingerprint estimators as the profile; Spearman rho over windows. '
         'Prediction = sign of the profile row with |z| >= 2 (mean reversion counts as low Hurst). Match / Mismatch need p < 0.05; '
         'otherwise Weak. "spread/noise" = sd of the trait across real windows / sd of the same estimator on random-walk windows '
         'of the same size: near 1 means the windows differ in that trait about as much as estimator noise alone would make them.', '',
         '| strategy | trait | windows (bars) | spread/noise | Sharpe: synth sign | real rho (p) | top-bottom Q | verdict | MaxDD: synth sign | real rho (p) | top-bottom Q (pp) | verdict |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for _, r in reg.iterrows():
        L.append(f'| {r.strategy} | {r.trait} | {r.windows} ({r.window_bars}) | {r.spread_vs_noise:.1f} | {r.sharpe_pred} | '
                 f'{f(r.sharpe_rho)} ({r.sharpe_p:.3f}) | {f(r.sharpe_top_minus_bottom_q)} | {r.sharpe_verdict} | {r.maxdd_pred} | '
                 f'{f(r.maxdd_rho)} ({r.maxdd_p:.3f}) | {f(100 * r.maxdd_top_minus_bottom_q, 1)} | {r.maxdd_verdict} |')
    L += ['', 'MaxDD sign: + means deeper drawdown. Contemporaneous: each window is scored on the bars its trait is measured on.', '',
          '## 2 Blind intervention (action check)', '',
          'One textbook default per DNA action, fixed before any real result; the inverted gate is the negative control. '
          'H1 / H2 = first / second half of the real bars (split date per strategy below). Sharpe annualised; MaxDD and return '
          'in % of the compounded account.', '',
          '| strategy | variant | role | H1 trades | H1 Sharpe | H1 MaxDD % | H1 return % | H2 trades | H2 Sharpe | H2 MaxDD % | H2 return % | random-walk check() |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for _, r in inv.iterrows():
        L.append(f'| {r.strategy} | {r.variant} | {r.role} | {r.H1_trades} | {f(r.H1_sharpe)} | {100 * r.H1_maxdd:.1f} | '
                 f'{f(100 * r.H1_ret, 1)} | {r.H2_trades} | {f(r.H2_sharpe)} | {100 * r.H2_maxdd:.1f} | {f(100 * r.H2_ret, 1)} | '
                 f'{str(r.get("check", "")).split(" (honest")[0] if isinstance(r.get("check", ""), str) else ""} |')
    for p in sorted(out.glob('validate_split_*.txt')):
        s = p.stem.split('_')[-1]; t = dna.STRATS[s][1]().time; yrs = (t.iloc[-1] - t.iloc[0]).days / 365.25
        L.append(f'- {p.read_text(encoding="utf-8").strip()}; each half ~{yrs / 2:.1f} years, so the Sharpe standard error per '
                 f'half is ~{np.sqrt(2 / yrs):.2f} (1/sqrt(years)): Sharpe differences smaller than ~2x that are noise.')
    (out / 'validate_real.md').write_text('\n'.join(L) + '\n', encoding='utf-8'); print(f'wrote {out / "validate_real.md"}')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('strategies', nargs='*', default=list(dna.STRATS))
    ap.add_argument('--no-check', action='store_true'); ap.add_argument('--report', action='store_true')
    ap.add_argument('--out', default=str(HERE / 'dna_out')); g = ap.parse_args(); out = pathlib.Path(g.out); out.mkdir(exist_ok=True)
    if g.report: return report(out)
    for s in g.strategies:
        df = dna.STRATS[s][1](); causal_selftest(df); print(f'{s}: gates and sizing pass the causality self-test', flush=True)
        yrs = (df.time.iloc[-1] - df.time.iloc[0]).days / 365.25; ann = np.sqrt(len(df) / yrs)
        reg, w = regime(s, df, dna.STRATS[s][0](df), ann, out)
        reg.to_csv(out / f'validate_regime_{s}.csv', index=False); w.to_csv(out / f'validate_windows_{s}.csv', index=False)
        inv, split = intervention(s, df, ann, not g.no_check, print)
        inv.to_csv(out / f'validate_intervention_{s}.csv', index=False)
        with open(out / f'validate_split_{s}.txt', 'w', encoding='utf-8') as fh: fh.write(f'{s}: halves split at {split}\n')
        print(f'{s}: done', flush=True)


if __name__ == '__main__':
    main()
