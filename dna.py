"""Strategy DNA: one strategy, unchanged, on four kinds of market, side by side.
  1 the real market                      information
  2 random walks (nullmarkets.check)     the VERDICT - logic unchanged (CLEAN / BUG SUSPECTED / BUG / INCONCLUSIVE / INVALID)
  3 alien markets (aliens.py)            DIAGNOSIS ONLY: real physical signals with real structure, so profit there is no bug
  4 the dials                            DIAGNOSIS ONLY: persistence (fBm H), crash gaps (kurtosis), periodicity (sine)
  5 Signed Sensitivity Profile           DIAGNOSIS ONLY: eight isolated dials at equal calibrated doses, scored on equity-curve
                                         Sharpe and max drawdown against the same-seed random walk -> what fuels (+) and what
                                         breaks (-) the strategy, with a mechanical note
The dials are the X-ray: each alien market sits on every dial's x axis at its MEASURED trait, so you can see which trait
explains its result (on the dial's curve = that trait explains it; far off it = something else does).

usage: python -I dna.py <ma|donchian|rsi2|emacross> [--seeds 20] [--dial-seeds 5] [--out dna_out] [--alien <city cache csv>]
Writes <out>/dna_<strategy>.md (verdict log + table) and <out>/dna_<strategy>.png."""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import argparse
import numpy as np, pandas as pd
from scipy import stats
import nullmarkets as N, strategies as S, aliens as A, report as R
from testcases import ma



def donchian(df, delay=0, **k):
    tr, _ = S.donchian(*(df[x].values for x in ('open', 'high', 'low', 'close')), delay=delay, **k); return [t[:6] for t in tr]
def emacross(df, delay=0, **k): return S.emacross(*(df[x].values for x in ('open', 'high', 'low', 'close', 'volume')), df.time.values, delay=delay, **k)
def rsi2(df, delay=0, **k): return S.rsi2(*(df[x].values for x in ('open', 'high', 'low', 'close')), delay=delay, **k)


BTC15 = lambda: A.real('BTC 15m')
STRATS = {'ma': (lambda df, delay=0: ma(df, delay), BTC15, 'MA crossover 20/80, next-open fills (testcases.ma)', 'BTC 15m, 20000 bars to 2026-11'),
          'donchian': (donchian, lambda: A.real('BTC 4h'), 'Donchian 20/10 + EMA200, long only (port)', 'BTC 4h 2019-26'),
          'rsi2': (rsi2, lambda: A.real('SPY daily'), 'RSI2 pullback (port)', 'SPY daily 2013-22'),
          'emacross': (emacross, BTC15, 'EMACross 13/26 + MACD + volume (port)', 'BTC 15m, 20000 bars to 2026-11')}
# Parameter sweeps on the null markets (nullmarkets.sweep): make(**params) -> strategy, the grid, and the default setting.
# EMACross keeps its ratios: slow = 2 x fast, target = 2 x stop. The note explains the parameters in the report.
SWEEPS = {'ma': (lambda fast, slow: (lambda df, delay=0: ma(df, delay, fast=fast, slow=slow)), {'fast': (10, 20, 30), 'slow': (50, 80, 120)}, 'fast 20, slow 80', 'fast and slow = the two moving-average lengths in bars.'),
          'donchian': (lambda entry, exit: (lambda df, delay=0: donchian(df, delay, entry=entry, exit=exit)), {'entry': (10, 20, 40), 'exit': (5, 10, 20)}, 'entry 20, exit 10', 'entry = the breakout channel length in bars, exit = the exit channel length.'),
          'emacross': (lambda fast, stop_k: (lambda df, delay=0: emacross(df, delay, fast=fast, slow=2 * fast, stop_k=stop_k, tgt_k=2 * stop_k)),
                       {'fast': (8, 13, 21), 'stop_k': (0.5, 1.0, 2.0)}, 'fast 13, stop_k 1',
                       'fast = the fast EMA (the slow one is always twice as long); stop_k = the stop distance in ATRs (the target is always twice as far).'),
          'rsi2': (lambda n, lo: (lambda df, delay=0: rsi2(df, delay, n=n, lo=lo)), {'n': (2, 3, 4), 'lo': (5, 10, 20)}, 'n 2, lo 10',
                   'n = the RSI length in bars; lo = the oversold level for longs (shorts use 100 - lo).')}
PERSIST = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7); CYCLES = (0.5, 1.0, 2.0, 4.0)
TAILS = (10, 25, 50, 75)   # crash-gap dial: excess-kurtosis targets, out to the profile's dose


def run(strat, df, ann):
    """trades, compounded Sharpe and max drawdown (the profile's metrics: they cannot explode), and gross R per trade kept
    for comparison with check(). R is NaN on ATR collapse: more than half the bars flat (|r| < 0.1 sd), or more than 10% of
    trades entered with ATR14 / close below 0.1 x the median non-zero (high - low) / close (R = move / ATR then explodes, e.g.
    the river). Relative to price, so a strongly trending series is not flagged."""
    tr = strat(df); r = N.rvals(df, tr); n, sh, dd = metrics(df, tr, ann)
    lr = np.diff(np.log(df.close.values)); flat = np.mean(np.abs(lr) < 0.1 * lr.std()) if len(lr) else 0.0
    c = df.close.values; rg = (df.high.values - df.low.values) / c; floor = 0.1 * np.median(rg[rg > 0]) if (rg > 0).any() else 0.0
    a = N.atr14(df) / c; thin = np.mean([a[max(t[0] - 1, 0)] < floor for t in tr]) if tr else 0.0; collapse = bool(flat > 0.5 or thin > 0.1)
    return dict(trades=n, sharpe=sh, maxdd=dd, R=np.nan if collapse or not len(r) else r.mean(), atr_collapse=collapse)


def dial(strat, real, seeds, ann, **kw):
    H = kw.pop('H', 0.5); out = []
    for s in range(seeds):
        g = N.synth(real, H, 3000 + s, **kw); out.append(dict(**run(strat, g, ann), **A.fingerprint(g.close.values)))
    d = pd.DataFrame(out); m = d.mean(numeric_only=True).to_dict(); m['trades'] = d.trades.sum()   # trades pooled over seeds
    m['atr_collapse'] = bool(d.atr_collapse.any()); return m


# ---------------------------------------------------------------- Signed Sensitivity Profile (isolated synthetic dials only)
# Equal, realistic stress doses anchored to real markets (measured: Hurst 0.42-0.50, excess kurtosis 13-93, ac1|r|
# 0.22-0.36). Real markets show no return periodicity above noise (<= 1%), so the cycle dose is a stated stress, not an
# anchor. Every dial keeps the per-bar return variance of the real market.
# Fat tails use the crash/gap dial: Student-t tails (tail_df) move continuously inside candles, so a stop is always filled at
# its own level and tails can never hurt a stopped strategy. JUMP_SHARE of the variance sits in the jumps, which sets the
# jump size for the kurtosis target (excess kurtosis ~ share x size^2) and keeps ~8 jumps even in a 2,500-bar series.
DOSE = dict(dH=0.05, kurtosis=75.0, volclust=0.30, cycle_share=0.05, trend_vr=0.5)
TREND_TAUS = (5, 100)   # short and long trends, in bars
JUMP_SHARE = 0.5; PERIODS = (6, 12, 24); MIN_TRADES = 30
MEASURE = {3: 'Hurst', 4: 'kurtosis', 5: 'ac1|r|', 6: 'periodicity'}   # series() columns 3..6
# Mechanical notes: what the code does on each trait, NOT a market-timing rule. Prescriptive filters (ADX chop/trend gates,
# post-shock lockouts, volatility-target sizing) failed the 20-year out-of-sample test (validate_macro.py), so none is given.
# Only two notes are engineering WARNINGS, both validated: a phase-locked clock/session artifact, and gap-through stops.
MECH = '(code mechanics, not a market-timing filter)'
NOTES = {('mean reversion', 1): f'harvests bounded oscillations: it earns when prices snap back {MECH}',
         ('mean reversion', -1): f'bleeds in chop: it loses when prices snap back {MECH}',
         ('trend persistence', 1): f'harvests directional persistence: it earns when moves keep going {MECH}',
         ('trend persistence', -1): f'bleeds in sustained trends: it fades moves that keep going {MECH}',
         ('periodicity', 1): 'information only: earns on a fixed cycle; real markets show no return periodicity above noise (<= 1%)',
         ('periodicity', -1): 'information only: oscillation hurts it; real markets show no return periodicity above noise (<= 1%)',
         ('fat tails', -1): 'WARNING crash-gap fragility: sudden down gaps hit its long trades, and any stop below is jumped (the loss '
                            'lands beyond the stop), as in the tight-stop positive control of dials_selftest.py',
         ('fat tails', 1): f'gains on crash gaps: it is positioned for large discontinuous moves {MECH}',
         ('up gaps', -1): 'WARNING up-gap fragility: sudden up gaps hit its short trades, and any stop above is jumped (the loss lands beyond the stop)',
         ('up gaps', 1): f'gains on sudden up gaps: it is positioned long for large discontinuous moves {MECH}',
         ('short trends', 1): f'catches short trends: it earns when moves keep going for a few bars {MECH}',
         ('short trends', -1): f'is whipsawed by short trends: it fades moves that keep going for a few bars {MECH}',
         ('long trends', 1): f'catches long trends: it earns when moves keep going for ~100 bars {MECH}',
         ('long trends', -1): f'bleeds in long trends: it fades moves that keep going for ~100 bars {MECH}',
         ('volatility clustering', -1): f'loses or draws down more when calm and turbulent stretches cluster {MECH}',
         ('volatility clustering', 1): f'does better when calm and turbulent stretches cluster {MECH}'}


def equity(df, trades):
    """Per-bar return of an account that puts its whole equity (1x) into each position, marked to market at closes and
    filled at the trade's own prices. Compounded by the caller, so drawdowns stay within 0-100%; price-relative, so it
    cannot blow up when ATR -> 0 (unlike R per trade)."""
    c = df.close.values; r = np.zeros(len(c))
    for i, j, d, ep, xp, *_ in trades:
        if j == i: r[i] += d * (xp / ep - 1); continue
        r[i] += d * (c[i] / ep - 1); r[i + 1:j] += d * (c[i + 1:j] / c[i:j - 1] - 1); r[j] += d * (xp / c[j - 1] - 1)
    return np.maximum(r, -1.0)   # a bar can at most wipe the account out


def metrics(df, trades, ann):
    """(trades, annualised Sharpe of the per-bar returns, max drawdown of the compounded equity, 0..1)."""
    r = equity(df, trades); e = np.cumprod(np.r_[1.0, 1 + r])
    return len(trades), (r.mean() / r.std() * ann if r.std() > 0 else np.nan), (1 - e / np.maximum.accumulate(e)).max()


def cycle_dose(sig, P, share=DOSE['cycle_share']):
    """synth() kwargs for a sine carrying `share` of the per-bar return variance (a sine of amplitude a changes by
    a * 2 sin(pi/P) * cos(.) per bar, variance 2 a^2 sin^2(pi/P)); the walk shrinks so the total variance stays sig^2."""
    sp = sig * np.sqrt(1 - share); return dict(sig=sp, period=P, cycle=np.sqrt(share / (2 * np.sin(np.pi / P) ** 2)) * sig / sp)


def trend_dose(tau, vr=DOSE['trend_vr']):
    """synth() kwargs for trends of typical length `tau` bars that raise the long-run variance by `vr` (x100%), the same
    total trend strength at every length: share x ((1 + phi) / (1 - phi) - 1) = vr for an AR(1) drift with phi = e^(-1/tau)."""
    phi = np.exp(-1.0 / tau); return dict(trend_tau=tau, trend_share=vr / ((1 + phi) / (1 - phi) - 1))


def jump_dose(kurtosis=DOSE['kurtosis'], share=JUMP_SHARE):
    """synth() kwargs for crash gaps giving ~`kurtosis` excess kurtosis with `share` of the per-bar variance in jumps."""
    size = np.sqrt(kurtosis / share); return dict(jump_size=size, jump_rate=share / size ** 2)


def calibrate(make, grid, measure, target, seeds=8, log=False):
    got = {v: np.median([measure(make(v, s)) for s in range(seeds)]) for v in grid}
    best = min(got, key=lambda v: abs(np.log(max(got[v], 1e-9) / target)) if log else abs(got[v] - target)); return best, got[best]


def profile(strat, real, seeds, log=print):
    yrs = (real.time.iloc[-1] - real.time.iloc[0]).days / 365.25; ann = np.sqrt(len(real) / yrs)
    lr = np.diff(np.log(real.close.values)); sig = np.std(lr[np.isfinite(lr)]); ret = lambda g: np.diff(np.log(g.close.values))
    df_t, k_t = calibrate(lambda v, s: N.synth(real, 0.5, 900 + s, tail_df=v), np.round(np.arange(2.1, 4.01, 0.1), 1),
                          lambda g: stats.kurtosis(ret(g)), DOSE['kurtosis'], log=True)
    reg, vc = calibrate(lambda v, s: N.synth(real, 0.5, 900 + s, regime=v), (1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8),
                        lambda g: pd.Series(np.abs(ret(g))).autocorr(1), DOSE['volclust'])

    def series(lock=False, **kw):   # one row per seed: trades, Sharpe, max DD, traits; same seeds as the baseline (paired)
        H = kw.pop('H', 0.5); out = []
        for s in range(seeds):
            k = dict(kw, phase=0.0 if lock else np.random.default_rng(7000 + s).uniform(0, 2 * np.pi)) if 'cycle' in kw else kw
            g = N.synth(real, H, 4000 + s, **k); f = A.fingerprint(g.close.values)
            out.append((*metrics(g, strat(g), ann), f['hurst'], f['kurtosis'], f['volclust'], f['periodicity']))
        return np.array(out)

    base = series(); dsh = lambda x: np.nanmean(x[:, 1] - base[:, 1])
    cyc = {P: series(**cycle_dose(sig, P)) for P in PERIODS}; Pb = max(cyc, key=lambda p: abs(dsh(cyc[p])))
    locked = {P: series(lock=True, **cycle_dose(sig, P)) for P in PERIODS}; stud = series(tail_df=df_t); jd = jump_dose()
    runs = [('mean reversion', f'H {0.5 - DOSE["dH"]:.2f}', 3, series(H=0.5 - DOSE['dH'])),
            ('trend persistence', f'H {0.5 + DOSE["dH"]:.2f}', 3, series(H=0.5 + DOSE['dH'])),
            ('periodicity', f'{DOSE["cycle_share"]:.0%} of variance, period {Pb} bars, random phase per seed (strongest; '
                            + ', '.join(f'P{p}: {dsh(x):+.2f}' for p, x in cyc.items())
                            + '; phase locked to the calendar instead: ' + ', '.join(f'P{p}: {dsh(x):+.2f}' for p, x in locked.items())
                            + ')', 6, cyc[Pb]),
            ('fat tails', f'crash gaps {jd["jump_size"]:.1f} sd at {jd["jump_rate"]:.4f}/bar (kurtosis target '
                          f'{DOSE["kurtosis"]:.0f}; continuous Student-t df {df_t}: dSharpe {dsh(stud):+.2f}, '
                          f'dMaxDD {100 * np.nanmean(stud[:, 2] - base[:, 2]):+.1f} pp)', 4, series(**jd)),
            ('up gaps', f'the crash-gap dose with every gap UP (a stop above a short is jumped)', 4, series(**jd, jump_sign=1)),
            ('short trends', f'hidden trends lasting ~{TREND_TAUS[0]} bars, long-run variance +{DOSE["trend_vr"]:.0%}', 3, series(**trend_dose(TREND_TAUS[0]))),
            ('long trends', f'hidden trends lasting ~{TREND_TAUS[1]} bars, long-run variance +{DOSE["trend_vr"]:.0%}', 3, series(**trend_dose(TREND_TAUS[1]))),
            ('volatility clustering', f'regime x{reg} (ac1|r| {vc:.2f})', 5, series(regime=reg))]
    rows = []
    for name, dose, col, a in runs:
        d = a[:, 1] - base[:, 1]; dd = a[:, 2] - base[:, 2]; nv = np.isfinite(d).sum()
        z = lambda x: np.nanmean(x) / (np.nanstd(x, ddof=1) / np.sqrt(nv)) if nv > 2 and np.nanstd(x) > 0 else np.nan
        rows.append(dict(trait=name, dose=dose, measured=f'{MEASURE[col]} {np.nanmedian(a[:, col]):.3g}', trades=int(a[:, 0].sum()),
                         trades_per_seed=a[:, 0].mean(), sharpe=np.nanmean(a[:, 1]), d_sharpe=np.nanmean(d), z_sharpe=z(d),
                         d_maxdd=np.nanmean(dd), z_maxdd=z(dd)))
    t = pd.DataFrame(rows)

    def role(r):
        if r.trades < MIN_TRADES: return 0, f'LOW CONFIDENCE: {r.trades} trades < {MIN_TRADES}; excluded from the shares'
        blow = r.d_maxdd > 0 and r.z_maxdd >= 2
        if r.z_sharpe <= -2 or blow: s = -1
        elif r.z_sharpe >= 2: s = 1
        else: return 0, 'within seed noise'
        return s, NOTES[(r.trait, s)] + (' [drawdown deepens significantly]' if blow and r.z_sharpe > -2 else '')
    rr = [role(r) for _, r in t.iterrows()]; live = np.array([s != 0 for s, _ in rr])   # neutral / low-N rows get no share
    t['impact_share_%'] = np.where(live, 100 * t.d_sharpe / (t.d_sharpe[live].abs().sum() or np.nan), np.nan)
    t['direction'] = [{1: '+ fuel', -1: '- fragility', 0: 'neutral'}[s] for s, _ in rr]; t['note'] = [a for _, a in rr]
    # WARNING (a): the cycle result depends on where the cycle sits on the clock (session/time-of-day logic), not on the cycle
    zl = {P: (lambda x: np.nanmean(x) / (np.nanstd(x, ddof=1) / np.sqrt(np.isfinite(x).sum())) if np.nanstd(x) > 0 else 0.0)
          (locked[P][:, 1] - cyc[P][:, 1]) for P in PERIODS}
    # Bonferroni over the periods (|z| >= 2.4 ~ 5% two-sided for 3 tests) and a material gap of >= 0.25 Sharpe
    clock = [P for P in PERIODS if abs(zl[P]) >= 2.4 and abs(dsh(locked[P]) - dsh(cyc[P])) >= 0.25]
    if clock:
        i = t.index[t.trait == 'periodicity'][0]
        t.loc[i, 'note'] = (('WARNING phase-locked clock/session artifact: with the cycle locked to the calendar, dSharpe differs '
                             'from random phase (' + ', '.join(f'P{P}: {dsh(locked[P]):+.2f} vs {dsh(cyc[P]):+.2f}, z {zl[P]:+.1f}'
                                                               for P in clock) + '): the result depends on where the cycle sits on the clock (session/time-of-day logic). ')
                            + t.loc[i, 'note'])
    act = live & ~t.note.str.startswith('information only').values   # dominant = the biggest trait that is not information only
    if act.any():
        dom = t.loc[act, 'impact_share_%'].abs().idxmax(); t.loc[dom, 'direction'] += ' (dominant)'
    meta = dict(base_sharpe=np.nanmean(base[:, 1]), base_maxdd=np.nanmean(base[:, 2]), base_trades=int(base[:, 0].sum()),
                seeds=seeds, ann=ann)
    return t, meta


def profile_chart(t, meta, title, path):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    INK, INK2, GRID, FUEL, FRAG, NEU = '#191919', '#666666', '#e6e6e6', '#257de0', '#f47230', '#b3b3b3'
    fig, ax = plt.subplots(figsize=(11, 0.5 * len(t) + 1.4)); y = np.arange(len(t))[::-1]
    col = [FUEL if d.startswith('+') else FRAG if d.startswith('-') else NEU for d in t.direction]
    ax.barh(y, t['impact_share_%'].fillna(0), color=col, height=0.6)
    for yi, (_, r) in zip(y, t.iterrows()):
        sh = f'{r["impact_share_%"]:+.0f}%' if np.isfinite(r['impact_share_%']) else ('— neutral' if r.direction == 'neutral' else '— low N')
        txt = f'{sh}  dSharpe {r.d_sharpe:+.2f} (z {r.z_sharpe:+.1f})  dMaxDD {100 * r.d_maxdd:+.1f} pp (z {r.z_maxdd:+.1f})'
        ax.annotate(txt, (0, yi), xytext=(6 if (r['impact_share_%'] or 0) <= 0 else -6, 0), textcoords='offset points',
                    ha='left' if (r['impact_share_%'] or 0) <= 0 else 'right', va='center', fontsize=8, color=INK)
    ax.set_yticks(y, [f'{r.trait}\n{r.direction}' + (' (information only)' if str(r.note).startswith('information only') else '')
                      for _, r in t.iterrows()], fontsize=9)
    ax.axvline(0, color=INK2, lw=0.8); ax.set_xlim(-105, 105); ax.grid(axis='x', color=GRID); ax.set_axisbelow(True)
    ax.set_xlabel('signed impact share of |dSharpe| (%):  + fuels the strategy,  - breaks it', color=INK2)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.set_title(f'Signed Sensitivity Profile: {title}' + chr(10) + f'isolated synthetic dials, {meta["seeds"]} paired seeds; '
                 f'random walk Sharpe {meta["base_sharpe"]:+.2f}', fontsize=10, color=INK, loc='left')
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def fill_line(lim):
    if not lim == lim: return 'Optimistic fills this verdict rules out: none - even best-case fills are not reliably caught here.'
    return ('Optimistic fills this verdict rules out: ' + ('only best-case fills (every fill at the bar\'s best price)' if lim == 1 else
            f'fills moved {lim:.0%} or more of the way to the bar\'s best price') + ' - caught in >= 80% of seed sets. The fill '
            'audit only sees fills outside the bar.')


def leak_line(lim):
    if not lim == lim: return 'Leak size this verdict rules out: none - even a full one-bar lookahead is not reliably caught here.'
    return ('Leak size this verdict rules out: ' + ('only a full one-bar lookahead (every trade knows the next bar)' if lim == 1 else
            f'a one-bar lookahead known on {lim:.0%} of trades or more') + ' - caught in >= 80% of seed sets, see the detection '
            'curve above. Weaker leaks can pass.')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('strategy', choices=STRATS); ap.add_argument('--seeds', type=int, default=20)
    ap.add_argument('--dial-seeds', type=int, default=5); ap.add_argument('--profile-seeds', type=int, default=10); ap.add_argument('--out', default=str(HERE / 'dna_out'))
    ap.add_argument('--alien', action='append', default=[], help='extra cached readings CSV (e.g. from aliens.py city), 4h candles')
    g = ap.parse_args(); strat, loader, title, mkt = STRATS[g.strategy]; out = pathlib.Path(g.out); out.mkdir(exist_ok=True)
    lines = []; log = lambda s: (print(s, flush=True), lines.append(s))
    real = loader()

    res = N.check(strat, real, f'{title} on {mkt}', seeds=g.seeds, dial_seeds=g.dial_seeds, log=log)   # the verdict, unchanged
    curve = N.detection_curve(strat, real, seeds=g.seeds, log=log)   # what size of leak a CLEAN verdict rules out
    fcurve = N.detection_curve(strat, real, seeds=g.seeds, kind='fill', log=log)   # and what size of optimistic fill
    mk, grid, default, note = SWEEPS[g.strategy]; sw = N.sweep(mk, grid, real, seeds=g.seeds, log=log)   # the code at every setting
    ann = np.sqrt(len(real) / ((real.time.iloc[-1] - real.time.iloc[0]).days / 365.25))
    rows = [dict(market=f'real: {mkt}', kind='information', **run(strat, real, ann), **A.fingerprint(real.close.values))]
    for H in PERSIST:
        rows.append(dict(market=('random walk' if H == 0.5 else f'persistence dial H {H}'), kind='dial', dial='persistence',
                         **dial(strat, real, g.dial_seeds, ann, H=H)))
    for k in TAILS: rows.append(dict(market=f'crash-gap dial kurtosis {k}', kind='dial', dial='tails', **dial(strat, real, g.dial_seeds, ann, **jump_dose(k))))
    for c in CYCLES: rows.append(dict(market=f'periodicity dial amp {c}', kind='dial', dial='cycle', **dial(strat, real, g.dial_seeds, ann, cycle=c)))
    for src in A.available() + g.alien:
        m = A.market(src, real, None if src in A.SOURCES else '4h')
        rows.append(dict(market=f'alien: {pathlib.Path(src).stem}', kind='diagnosis', **run(strat, m, ann), **A.fingerprint(m.close.values)))
    t = A.hurst_domain(pd.DataFrame(rows))
    t['flag'] = [', '.join(x for x in (f'low-N (n={int(r.trades)})' if r.trades < MIN_TRADES else '',
                                       'ATR collapse' if r.atr_collapse else '') if x) for _, r in t.iterrows()]
    q = t.assign(maxdd=100 * t.maxdd, R=[('N/A (ATR collapse)' if c else v) for v, c in zip(t.R, t.atr_collapse)])
    cols = ['market', 'kind', 'bars', 'trades', 'flag', 'sharpe', 'maxdd', 'R', 'hurst', 'periodicity', 'period_bars', 'kurtosis', 'volclust', 'flat']
    k = len(lines); log('\n## Strategy DNA (compounded Sharpe and max drawdown as in the profile; gross R per trade for comparison with '
                        'check(); dials: mean of %d seeds, trades pooled)\n' % g.dial_seeds)
    log(A.fmt(A.show_hurst(q[cols + ['hurst_raw']]).rename(columns={'maxdd': 'MaxDD %', 'R': 'R/trade'})))
    log(f'\nLow-N rows (< {MIN_TRADES} trades) are shown for completeness only and left out of any summary: '
        + (', '.join(f'{r.market} (n={int(r.trades)})' for _, r in t[(t.kind == 'diagnosis') & (t.trades < MIN_TRADES)].iterrows()) or 'none')
        + '. ATR collapse voids only the R/trade column (R = move / ATR explodes); the compounded Sharpe and MaxDD stand.')
    log(f'\nVERDICT (null markets only): {res["verdict"]}')
    log(leak_line(curve.attrs['limit'])); log(fill_line(fcurve.attrs['limit']))
    log('Alien markets and dials are DIAGNOSIS ONLY: they have real structure, so profit on them is not a bug, and they never '
        'feed the verdict. Alien bars are laid on the real calendar; each alien series is shorter or longer than the real one '
        '(bars column).')
    log(f'Sources: {A.CREDITS}')
    p, meta = profile(strat, real, g.profile_seeds, log)
    log(f'\n## Signed Sensitivity Profile (isolated synthetic dials only; {meta["seeds"]} paired seeds per row)\n')
    log('Each dial changes ONE trait of the random walk at an equal, realistic stress dose (per-bar variance held at the real '
        "market's) and is scored against the same-seed random walk on equity-curve metrics, not R per trade: annualised Sharpe "
        'of per-bar returns and max drawdown of the COMPOUNDED equity (whole account 1x in each position, so 0-100%), in '
        f'percentage points. Impact share = dSharpe / sum |dSharpe| over non-neutral rows with >= {MIN_TRADES} trades, sign kept. z = paired mean / its standard error over seeds; '
        '|z| < 2 is read as noise. Raw alien markets are NOT used here.')
    log(f'Baseline random walk: Sharpe {meta["base_sharpe"]:+.2f}, max drawdown {100 * meta["base_maxdd"]:.1f}%, '
        f'{meta["base_trades"]} trades\n')
    q = p.assign(d_maxdd=100 * p.d_maxdd).rename(columns={'d_maxdd': 'd_maxdd_pp'})
    q['impact_share_%'] = [f'{v:+.0f}' if np.isfinite(v) else '— (neutral)' if d == 'neutral' else '— (low N)'
                           for v, d in zip(p['impact_share_%'], p.direction)]
    log(A.fmt(q[['trait', 'dose', 'measured', 'trades', 'sharpe', 'd_sharpe', 'z_sharpe', 'd_maxdd_pp', 'z_maxdd', 'impact_share_%', 'direction']]))
    log('\nMechanical notes (what the code does, not market-timing rules: prescriptive filters failed out of sample, see '
        'validate_macro.md):'); [log(f'- {r.trait} ({r.direction}): {r.note}') for _, r in p.iterrows()]
    p.to_csv(out / f'dna_{g.strategy}_profile.csv', index=False, float_format='%.5g')
    profile_chart(p, meta, title, out / f'dna_{g.strategy}_profile.png')
    (out / f'dna_{g.strategy}.md').write_text(f'# Strategy DNA: {title}\n\n```\n' + '\n'.join(lines[:k]) + '\n```\n'
                                             + '\n'.join(lines[k:]) + '\n', encoding='utf-8')
    t.to_csv(out / f'dna_{g.strategy}.csv', index=False, float_format='%.5g'); chart(t, res, title, mkt, out / f'dna_{g.strategy}.png', g.dial_seeds)
    R.write(g.strategy, title, mkt, res, curve, fcurve, p, t, out, sw, default, note)
    print(f'wrote {out / f"dna_{g.strategy}.md"} and .png')


def chart(t, res, title, mkt, path, seeds=5):
    """All four panels on compounded Sharpe (the profile's metric). Low-N rows (< MIN_TRADES trades) are greyed; ATR collapse
    voids only the R/trade table column, not the Sharpe. Symlog only when a Sharpe is extreme (|Sharpe| > 10)."""
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    INK, INK2, GRID, DIAL, ALIEN, GREY = '#191919', '#666666', '#e6e6e6', '#257de0', '#f47230', '#b3b3b3'
    z0 = lambda v: 0.0 if abs(v) < 0.5 else v   # no "-0" in labels
    real = t[t.kind == 'information'].iloc[0]; rw = t[t.market == 'random walk'].iloc[0]; al = t[t.kind == 'diagnosis']
    lown = al.trades < MIN_TRADES; sh = t.sharpe.astype(float)
    ys = 'symlog' if np.nanmax(np.abs(sh)) > 10 else 'linear'
    fig, ax = plt.subplots(1, 4, figsize=(18, 5.4), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.15]))
    panels = (('persistence', 'hurst', 'Persistence: measured Hurst H', 'linear', 1),
              ('tails', 'kurtosis', 'Crash gaps: excess kurtosis', 'symlog', 1),
              ('cycle', 'periodicity', 'Periodicity: variance share of top peak', 'log', -1))   # -1: labels left of the points
    for a, (name, x, xl, scale, side) in zip(ax, panels):
        d = pd.concat([t[t.dial == name], rw.to_frame().T]).sort_values(x)
        a.plot(d[x].astype(float), d.sharpe.astype(float), '-o', color=DIAL, lw=2, ms=6, label=f'synthetic dial (one trait changed; mean of {seeds} seeds)', zorder=2)
        v = al[np.isfinite(al[x].astype(float)) & np.isfinite(al.sharpe.astype(float))]; lv = v.trades < MIN_TRADES
        a.scatter(v[x][~lv], v.sharpe[~lv], s=70, color=ALIEN, edgecolor='white', lw=2, zorder=3, label='alien markets')
        if lv.any(): a.scatter(v[x][lv], v.sharpe[lv], s=70, color=GREY, edgecolor='white', lw=2, zorder=3, label=f'alien, low-N (< {MIN_TRADES} trades)')
        for i, (_, r) in enumerate(v.sort_values('sharpe').iterrows()):   # alternate above/below so neighbours don't collide
            a.annotate(r.market.split(': ')[1] + (' (low-N)' if r.trades < MIN_TRADES else ''), (r[x], r.sharpe),
                       xytext=(6 * side, 7 if i % 2 else -12), textcoords='offset points', ha='left' if side > 0 else 'right',
                       fontsize=8, color=INK2 if r.trades < MIN_TRADES else INK,
                       arrowprops=dict(arrowstyle='-', color=INK2, lw=0.5, shrinkA=0, shrinkB=4))   # leader: which dot it names
        a.scatter([real[x]], [real.sharpe], marker='*', s=200, color=INK, edgecolor='white', lw=1.5, zorder=4, label=f'real ({mkt})')
        a.set_xscale(scale) if scale != 'symlog' else a.set_xscale('symlog', linthresh=1)
        a.set_yscale(ys, **(dict(linthresh=1) if ys == 'symlog' else {})); a.axhline(0, color=INK2, lw=0.8)
        a.grid(color=GRID, lw=0.8); a.set_axisbelow(True); a.margins(x=0.12, y=0.1)
        a.set_xlabel(xl, color=INK2); a.set_title(name.capitalize() + ' dial', color=INK, fontsize=11, loc='left')
        for s_ in ('top', 'right'): a.spines[s_].set_visible(False)
    ax[0].set_ylabel('compounded Sharpe' + (' (linear within +-1, log beyond)' if ys == 'symlog' else ''), color=INK2)
    h, l = ax[0].get_legend_handles_labels(); hl = dict(zip(l, h))
    for a in ax[1:3]: hl.update(dict(zip(*a.get_legend_handles_labels()[::-1])))   # low-N may appear on any panel
    fig.legend(list(hl.values()), list(hl.keys()), loc='lower left', bbox_to_anchor=(0.01, 0.03), ncol=4, frameon=False, fontsize=8)
    b = pd.concat([real.to_frame().T, rw.to_frame().T, al]); y = np.arange(len(b))[::-1]
    col = [INK] + [DIAL] + [GREY if n else ALIEN for n in lown]
    ax[3].barh(y, b.sharpe.astype(float).fillna(0), color=col, height=0.6)
    hs = lambda h: f'H {h:.2f}' if np.isfinite(h) else 'H N/A'
    lab = [f'{m}  (Sharpe {float(sv):+.2f}, {hs(float(h))}, kurt {z0(float(k)):.0f}, n {int(n)})' + (f' [low-N (n={int(n)})]' if kd == 'diagnosis' and n < MIN_TRADES else '')
           for m, sv, h, k, n, kd in zip(b.market, b.sharpe, b['hurst'], b['kurtosis'], b['trades'], b['kind'])]
    ax[3].set_yticks(y, lab, fontsize=8); ax[3].axvline(0, color=INK2, lw=0.8); ax[3].grid(axis='x', color=GRID); ax[3].set_axisbelow(True)
    if ys == 'symlog': ax[3].set_xscale('symlog', linthresh=1)
    ax[3].set_xlabel('compounded Sharpe (grey = low-N, not a result)', color=INK2)
    ax[3].set_title('Side by side', color=INK, fontsize=11, loc='left')
    ax[3].yaxis.tick_right()
    for s_ in ('top', 'left'): ax[3].spines[s_].set_visible(False)
    fig.suptitle(f'Strategy DNA: {title}   |   VERDICT (null markets only): {res["verdict"].split(":")[0]}', x=0.01, ha='left', fontsize=13, color=INK)
    fig.text(0.01, 0.01, 'Alien markets and dials are diagnosis only - they have real structure, so profit on them is not a bug. '
             'Weather data: Open-Meteo.com. Tides: NOAA CO-OPS. Grid: US EIA. River: USGS. Seismic: IU network (GSN) via EarthScope.',
             fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.09, 1, 0.94)); fig.savefig(path, dpi=130); plt.close(fig)

if __name__ == '__main__':
    main()
