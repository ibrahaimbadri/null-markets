"""Null-market pre-flight check for a backtest: run it where no edge can exist before spending out-of-sample data.

A strategy is a function  strat(df, delay=0) -> list of trades  (entry_i, exit_i, direction, entry_price, exit_price[, risk]).
df has columns time, open, high, low, close, volume. `delay` is optional (enter/exit one bar later); without it the delay test
is skipped. R per trade = direction * (exit - entry) / risk, risk = the trade's own risk or ATR14 at the bar before entry.

Checks (check(strat, real_df, ...)):
  1 truncation  signals/trades that closed before a cut must not change when later bars are added (lookahead in the code)
  2 fill audit  every entry/exit price inside its bar's low..high
  3 controls    negative: random entries with ATR stop/target filled by this module on the random walk and on the
                shuffled real bars -> must be ~0
                positive: the strategy's trades kept only when the bar after entry moves in their favour (planted lookahead)
                          -> must be detected, else the run lacks power
  4 null test   gross R on N seeds of three pure-chance markets -> must be ~0: a random walk, a random walk with volatility
                clustering (GARCH), and a second generator built from the REAL returns (shuffle_slots: each bar moved to
                a random day at the same clock time, drift removed). Evidence is one mean per series, not per trade. A
                positive result is rerun on fresh seeds of the same null before it counts.
  5 delay test  (if supported) the same null series entering one bar later
  6 profile     (information) R on the persistence dial H 0.3..0.7, and real data vs shuffled real days
detection_curve(strat, real_df): how weak a planted lookahead the null test still catches for this strategy and data length
(strength = share of trades that know the next bar; strength 0 = the false-alarm rate). A CLEAN verdict rules out leaks
down to that strength, not smaller ones. kind='fill' does the same for optimistic fills inside the bar (strength = share
of the way to the bar's best price), which the fill audit cannot see.
sweep(make, grid, real_df): the truncation, fill and null checks at every setting of a parameter grid (a bug that only
appears at some settings), with alpha split over the settings. Tests the code; does not pick a best setting.
Verdict: BUG (truncation/fills) | TESTER INVALID (negative control failed) | INCONCLUSIVE (no power, or a result that did
not repeat) | BUG SUSPECTED (profit on pure chance, twice) | CLEAN. CLEAN means honest code, not an edge.

Synthetic candles: K readings per candle on the real data's own calendar, scaled to its 15m volatility; each candle's high/low
are the exact extremes of a Brownian bridge between readings, so a stop filled at its level is a fair fill (taking the max of
a few readings instead makes touch-fills optimistic and shows up as fake profit on a random walk)."""
import numpy as np, pandas as pd
from scipy import stats

K = 15


# ------------------------------------------------------------------------------------------------------------ generators
def fgn(m, H, rng):
    """m samples of fractional Gaussian noise (unit variance), Davies-Harte. H = 0.5 is white noise."""
    if abs(H - 0.5) < 1e-9: return rng.standard_normal(m)
    N = 1 << int(np.ceil(np.log2(m))); k = np.arange(N + 1.0)
    g = 0.5 * (np.abs(k + 1) ** (2 * H) - 2 * k ** (2 * H) + np.abs(k - 1) ** (2 * H))
    lam = np.fft.fft(np.r_[g, g[-2:0:-1]]).real; assert lam.min() > -1e-9, 'embedding not PSD'
    w = np.sqrt(np.maximum(lam, 0) / (2 * N)) * (rng.standard_normal(2 * N) + 1j * rng.standard_normal(2 * N))
    return np.fft.fft(w).real[:m]


def synth(real, H=0.5, seed=0, garch=False, sig=None, tail_df=None, cycle=0.0, period=24, regime=None, stay=0.98, phase=0.0,
          jump_rate=0.0, jump_size=0.0, jump_sign=-1, trend_tau=0.0, trend_share=0.0):
    """Candles on `real`'s timestamps: fBm(H) log-price (H = 0.5: random walk), candle std = real 15m-return std,
    start price = real first open, volume linked to |move|. Returns a DataFrame like `real`.
    Dials (each changes ONE trait; the defaults leave the output bit-for-bit unchanged):
      tail_df  fat-tail dial: every candle's readings share one variance draw, so candle returns are Student-t(tail_df)
               with the same variance (tail_df > 2); no clustering (draws independent), price still a martingale.
      cycle    periodicity dial: a deterministic sine of amplitude `cycle` x the per-bar std and `period` bars is added to
               the log price, on top of the same random walk (same seed -> same walk). The cycle is real structure.
      regime   volatility-clustering dial: a two-state Markov volatility regime (stays with probability `stay` per bar,
               the states equally likely), high/low std ratio `regime`, scaled so the mean variance is unchanged;
               drift-free (price still a martingale), no persistence in direction.
      phase    start phase of the cycle (radians); draw it per seed so a cycle is not locked to the calendar.
      jump_*   crash/gap dial: with probability `jump_rate` per candle the open gaps DOWN by `jump_size` x the per-bar std
               (a real gap: a stop below is filled at the open, beyond its level); a small up-gap on every candle
               compensates, so the price is still a martingale; the diffusion shrinks so the total per-bar variance is
               unchanged. Fat tails WITH gaps - tail_df alone moves continuously inside candles and never jumps a stop.
               jump_sign=+1 gaps UP instead (a small down-drift compensates): a stop above, on a short, is jumped.
      trend_*  trend-duration dial: a hidden drift that follows an AR(1) with time constant `trend_tau` bars and carries
               `trend_share` of the per-bar variance (the walk shrinks so the per-bar variance is unchanged). Trends of
               a typical length, unlike H, which adds persistence at every scale. Mean price drift is removed."""
    rng = np.random.default_rng(seed); n = len(real)
    if sig is None: r = np.diff(np.log(real.close.values)); sig = np.std(r[np.isfinite(r)])   # sig given: per-bar log std
    if jump_rate: sig0 = sig; sig = sig * np.sqrt(1 - jump_rate * (1 - jump_rate) * jump_size ** 2)
    z = fgn(n * K, H, rng)
    s = z.reshape(n, K).sum(1).std(); z = z * sig / s                      # candle sums have the real std
    if garch:
        v = np.empty(n); v[0] = 1.0; e = rng.standard_normal(n)
        for t in range(1, n): v[t] = 0.02 + 0.08 * v[t - 1] * e[t - 1] ** 2 + 0.90 * v[t - 1]
        z = z * np.repeat(np.sqrt(v), K)
    s2 = (sig / np.sqrt(K)) ** 2 * (np.repeat(np.sqrt(v), K) ** 2 if garch else 1.0)
    if tail_df:
        m = np.repeat(np.sqrt((tail_df - 2) / rng.chisquare(tail_df, n)), K); z = z * m; s2 = s2 * m ** 2
    if regime:
        st = (np.cumsum(rng.random(n) > stay) + (rng.random() < 0.5)) % 2
        m = np.repeat(np.sqrt(np.where(st == 1, regime ** 2, 1.0) * 2 / (1 + regime ** 2)), K); z = z * m; s2 = s2 * m ** 2
    tc = 0.0
    if trend_share:
        from scipy.signal import lfilter
        phi = np.exp(-1.0 / trend_tau); mu = lfilter([np.sqrt(1 - phi ** 2)], [1, -phi], rng.standard_normal(n), zi=[phi * rng.standard_normal()])[0]
        z = z * np.sqrt(1 - trend_share); s2 = s2 * (1 - trend_share)          # unit-variance AR(1) drift, per bar
        z = z + np.repeat(mu * sig * np.sqrt(trend_share) / K, K); tc = trend_share * sig ** 2 / (2 * K)
    # minus s2/2 per step: the PRICE is a martingale (no drift up or down). A zero-mean log walk drifts up in price by
    # s2/2 per step, which a long-only strategy collects as fake profit (found with the Donchian port on BTC 4h volatility).
    L = np.log(real.open.values[0]) + np.r_[0.0, np.cumsum(z - s2 / 2 - tc)]
    if cycle: L = L + cycle * sig * np.sin(2 * np.pi * np.arange(n * K + 1) / (period * K) + phase)
    a, b = L[:-1], L[1:]
    d = (b - a) ** 2
    mx = (a + b + np.sqrt(d - 2 * s2 * np.log(rng.random(len(a))))) / 2   # Brownian-bridge max of each reading interval
    mn = (a + b - np.sqrt(d - 2 * s2 * np.log(rng.random(len(a))))) / 2
    o, c = np.exp(L[:-1:K]), np.exp(L[K::K]); h = np.exp(mx.reshape(n, K).max(1)); l = np.exp(mn.reshape(n, K).min(1))
    cr = np.diff(L[::K]) / sig
    if jump_rate:
        J = np.where(rng.random(n) < jump_rate, jump_sign * jump_size * sig0, 0.0) - np.log(1 - jump_rate + jump_rate * np.exp(jump_sign * jump_size * sig0))
        G = np.exp(np.cumsum(J)); o, h, l, c = o * G, h * G, l * G, c * G; cr = cr + J / sig
    vol = np.nanmedian(real.volume.values) * np.exp(0.6 * np.abs(cr) - 0.4 + 0.4 * rng.standard_normal(n))
    return pd.DataFrame({'time': real.time.values, 'open': o, 'high': h, 'low': l, 'close': c, 'volume': vol})


def shuffle_days(real, seed=0):
    """Whole real days in random order (days with the same bar count and first clock swap), prices re-chained."""
    rng = np.random.default_rng(seed); t = pd.to_datetime(real.time); day = t.dt.normalize().values
    pc = real.close.shift(1).fillna(real.open).values; lr = np.log(real[['open', 'high', 'low', 'close']].values / pc[:, None])
    g = pd.DataFrame({'day': day, 'clock': t.dt.strftime('%H:%M').values}).groupby('day').agg(size=('clock', 'size'), first=('clock', 'first'))
    order = g.index.to_numpy().copy()
    for _, idx in g.groupby(['size', 'first']).indices.items(): order[idx] = order[rng.permutation(idx)]
    start = pd.Series(np.arange(len(real))).groupby(day).first()
    pos = np.concatenate([np.arange(start[dd], start[dd] + g['size'][dd]) for dd in order]); lr = lr[pos]
    c = np.exp(np.log(real.open.values[0]) + np.cumsum(lr[:, 3])); prev = np.r_[real.open.values[0], c[:-1]]
    return pd.DataFrame({'time': real.time.values, 'open': prev * np.exp(lr[:, 0]), 'high': prev * np.exp(lr[:, 1]),
                         'low': prev * np.exp(lr[:, 2]), 'close': c, 'volume': real.volume.values[pos]})


def shuffle_slots(real, seed=0):
    """Second null generator, from the REAL returns. Each bar's OHLC (as log moves from the previous close) goes to a random
    day at the same clock time; then every clock slot is shifted so its mean close return is -var/2 (no drift: a martingale,
    as in synth). Keeps fat tails, the intraday volatility profile and real intrabar shape; breaks every link between bars,
    so no strategy can earn on it. On daily bars (one slot) it is a plain permutation of the demeaned days."""
    rng = np.random.default_rng(seed); slot = pd.to_datetime(real.time).dt.strftime('%H:%M').values
    pc = real.close.shift(1).fillna(real.open).values; lr = np.log(real[['open', 'high', 'low', 'close']].values / pc[:, None])
    groups = list(pd.Series(np.arange(len(real))).groupby(slot).indices.values()); pos = np.arange(len(real))
    for idx in groups: pos[idx] = rng.permutation(idx)
    lr = lr[pos]
    for idx in groups: c = lr[idx, 3]; lr[idx] += -c.var() / 2 - c.mean()
    c = np.exp(np.log(real.open.values[0]) + np.cumsum(lr[:, 3])); prev = np.r_[real.open.values[0], c[:-1]]
    return pd.DataFrame({'time': real.time.values, 'open': prev * np.exp(lr[:, 0]), 'high': prev * np.exp(lr[:, 1]),
                         'low': prev * np.exp(lr[:, 2]), 'close': c, 'volume': real.volume.values[pos]})


def hurst(close):
    r = np.diff(np.log(close)); qs = [q for q in (1, 2, 4, 8, 16, 32, 64) if len(r) // q >= 20]
    return np.polyfit(np.log(qs), np.log([pd.Series(r).rolling(q).sum()[q - 1::q].var() for q in qs]), 1)[0] / 2


# ------------------------------------------------------------------------------------------------------------ measuring
def atr14(df):
    h, l, c = df.high.values, df.low.values, df.close.values; pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))); return pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values


def rvals(df, trades, cost=0.0):
    """R per trade (gross, minus `cost` as a fraction of price per round trip)."""
    if not trades: return np.array([])
    a = atr14(df); out = []
    for tr in trades:
        i, j, d, ep, xp = tr[:5]; risk = tr[5] if len(tr) > 5 and tr[5] else a[max(i - 1, 0)]
        out.append((d * (xp - ep) - cost * ep) / risk)
    return np.array(out)


def random_entry(df, seed=0, rate=0.01, stop=1.0, target=2.0):
    """Negative control: random bars, coin-flip direction, entry next open, ATR stop/target touch-filled, gaps at the open."""
    rng = np.random.default_rng(seed); o, h, l, c = (df[x].values for x in ('open', 'high', 'low', 'close')); a = atr14(df); n = len(c)
    out = []; i = 20
    while i < n - 2:
        if rng.random() >= rate: i += 1; continue
        d = rng.choice([-1, 1]); k = i + 1; ep = o[k]; risk = a[i]; sl, tp = ep - d * stop * risk, ep + d * target * risk; xp = None
        for j in range(k, n):
            if j > k and d * (o[j] - sl) <= 0: xp = o[j]; break
            if j > k and d * (o[j] - tp) >= 0: xp = o[j]; break
            if (l[j] <= sl) if d > 0 else (h[j] >= sl): xp = sl; break
            if (h[j] >= tp) if d > 0 else (l[j] <= tp): xp = tp; break
        if xp is None: j = n - 1; xp = c[j]
        out.append((k, j, d, ep, xp, risk)); i = j + 1
    return out


def oracle(df, trades, bars=1):
    """Positive control: keep only trades whose close `bars` bars after the entry bar is in their favour - information not
    available at entry, whether the strategy fills at the next open or at the signal bar's close (where the entry bar's
    own close equals the fill and would drop every trade). bars > 1 for slow pipelines on fine bars: a strategy holding
    ~14 h on 1m bars can't show a one-minute peek with any feasible trade count; `bars` = its decision timeframe."""
    c = df.close.values; return [t for t in trades if t[2] * (c[min(t[0] + bars, len(c) - 1)] - t[3]) > 0]



def leak(df, trades, frac, rng, bars=1):
    """Planted lookahead at strength `frac`: each trade knows, with probability frac, whether the close `bars` bars after
    entry is in its favour, and is dropped when it is not. frac 1 = oracle(); frac 0 = no leak."""
    c = df.close.values; n = len(c)
    return [t for t in trades if not (rng.random() < frac and t[2] * (c[min(t[0] + bars, n - 1)] - t[3]) <= 0)]


def optimistic(df, trades, frac):
    """Planted optimistic fill at strength `frac`: every entry and exit moves `frac` of the way from its own price toward
    the bar's best price (a long buys toward the low and sells toward the high). Never leaves the bar, so the fill audit
    cannot see it; frac 1 = best-case fills (the 'bestfill' test case); frac 0 = unchanged."""
    h, l = df.high.values, df.low.values; out = []
    for i, j, d, ep, xp, *rest in trades:
        be, bx = (l[i], h[j]) if d > 0 else (h[i], l[j])
        out.append((i, j, d, ep + frac * (be - ep), xp + frac * (bx - xp), *rest))
    return out


PLANTS = {'lookahead': ('share of trades that know the next bar', lambda df, tr, f, rng, bars: leak(df, tr, f, rng, bars)),
          'fill': ('share of the way from each fill to the bar\'s best price', lambda df, tr, f, rng, bars: optimistic(df, tr, f))}


def detection_curve(strat, real, strengths=(1.0, 0.3, 0.1, 0.03, 0.0), reps=5, seeds=20, alpha=0.01, n_tests=1, bars=1,
                    kind='lookahead', log=print):
    """How weak a planted bug the null test still catches, for THIS strategy and data length. kind 'lookahead': leak();
    kind 'fill': optimistic() (in-bar fills the fill audit cannot see). Each of `reps`
    independent sets of `seeds` fresh random walks is scored at every strength (the strategy runs once per walk; the
    leak is applied to its trades). detected = one-sided p < alpha / n_tests on the per-series mean R, as in check().
    Strength 0 is the false-alarm rate. Returns a DataFrame: strength, detected (share of sets), R_lift (mean R gained)."""
    A = alpha / n_tests; what, plant = PLANTS[kind]; hit = {f: [] for f in strengths}; lift = {f: [] for f in strengths}
    for k in range(reps):
        runs = [(df, strat(df)) for df in (synth(real, 0.5, 20000 + k * seeds + j) for j in range(seeds))]
        base = np.array([rvals(df, tr).mean() if len(tr) else np.nan for df, tr in runs])
        for f in strengths:
            rng = np.random.default_rng(90000 + 1000 * k + int(round(f * 1000)))
            m = np.array([np.mean(r) if len(r := rvals(df, plant(df, tr, f, rng, bars))) else np.nan for df, tr in runs])
            hit[f].append(_p_pos(m) < A); lift[f].append(np.nanmean(m - base))
    t = pd.DataFrame({'strength': list(strengths), 'detected': [np.mean(hit[f]) for f in strengths],
                      'R_lift': [np.nanmean(lift[f]) for f in strengths]})
    caught = t[(t.strength > 0) & (t.detected >= 0.8)].strength; t.attrs['limit'] = caught.min() if len(caught) else np.nan
    t.attrs['kind'] = kind
    log(f'detection curve, {kind} ({reps} sets x {seeds} random walks, alpha {A:.4f}; strength = {what}): ' + ' | '.join(f'{r.strength:g}: {r.detected:.0%} (+{r.R_lift:.3f} R)' for r in t.itertuples())
        + f' -> caught in >= 80% of sets down to strength {t.attrs["limit"]:g}')
    return t



def sweep(make, grid, real, seeds=20, alpha=0.01, log=print):
    """The code checks across a parameter grid, not only at the default. make(**params) -> strat(df, delay=0); grid: dict
    name -> values (every combination is run). Per setting: truncation and fill audit on the real data, and the mean R
    on `seeds` random walks and `seeds` shuffled real bars (the same series for every setting, so settings compare
    fairly). Significance is split over settings x 2 nulls (Bonferroni); a flagged setting is rerun on fresh seeds of the
    null that fired before it counts. Tests the code at every setting; does NOT pick a best setting.
    Returns a DataFrame, one row per setting: params, status (CLEAN / BUG / BUG SUSPECTED / INCONCLUSIVE), and per null
    the mean R, its standard error and p. t.attrs['summary'] is one line."""
    import itertools
    combos = [dict(zip(grid, v)) for v in itertools.product(*grid.values())]; A = alpha / (2 * len(combos))
    nulls = {'random walk': lambda s: synth(real, 0.5, s), 'shuffled bars': lambda s: shuffle_slots(real, s)}
    series = {k: [mk(s) for s in range(seeds)] for k, mk in nulls.items()}   # built once, shared by every setting
    def mean_r(st, dfs, count=None):
        rs = [rvals(df, st(df)) for df in dfs]
        if count is not None: count.append(np.mean([len(r) for r in rs]))
        return np.array([np.mean(r) if len(r) else np.nan for r in rs])
    rows = []
    for prm in combos:
        st = make(**prm); tr = st(real); row = dict(prm, setting=', '.join(f'{k} {v:g}' for k, v in prm.items()),
                                                     truncation=bool(truncation(st, real)), fills_bad=fill_audit(real, tr))
        fired = []; cnt = []
        for k, dfs in series.items():
            m = mean_r(st, dfs, cnt if k == 'random walk' else None); f = m[np.isfinite(m)]; p = _p_pos(m)
            row.update({f'{k} R': np.nanmean(m), f'{k} se': f.std(ddof=1) / np.sqrt(len(f)) if len(f) > 2 else np.nan, f'{k} p': p})
            if p < A: fired.append(k)
        rep = [_p_pos(mean_r(st, [nulls[k](1000 + s) for s in range(seeds)])) for k in fired]; row['trades_per_market'] = cnt[0]
        row['status'] = ('BUG' if row['truncation'] or row['fills_bad'] else 'BUG SUSPECTED' if any(r < A for r in rep)
                         else 'INCONCLUSIVE' if fired else 'CLEAN')
        rows.append(row); log(f'  sweep {row["setting"]}: random walk {row["random walk R"]:+.3f} (p {row["random walk p"]:.3f}), shuffled '
                              f'{row["shuffled bars R"]:+.3f} (p {row["shuffled bars p"]:.3f}) -> {row["status"]}')
    t = pd.DataFrame(rows); bad = t[t.status != 'CLEAN']
    t.attrs['summary'] = (f'sweep: {len(t)} settings, all CLEAN' if not len(bad) else
                          f'sweep: {len(bad)} of {len(t)} settings not CLEAN: ' + '; '.join(f'{r.setting} {r.status}' for r in bad.itertuples()))
    log(t.attrs['summary']); return t


# ------------------------------------------------------------------------------------------------------------ checks
def truncation(strat, df, cuts=(0.5, 0.75)):
    """Trades that closed before a cut (2 bars of margin) must be identical with and without the bars after the cut."""
    full = [tuple(np.round(t[:5], 8)) for t in strat(df)]; bad = []
    for f in cuts:
        cut = int(len(df) * f); part = [tuple(np.round(t[:5], 8)) for t in strat(df.iloc[:cut].reset_index(drop=True))]
        a = {t for t in full if t[1] < cut - 2}; b = {t for t in part if t[1] < cut - 2}
        if a != b: bad.append((f, len(a ^ b)))
    return bad


def fill_audit(df, trades, tol=1e-9):
    h, l = df.high.values, df.low.values; bad = 0
    for t in trades:
        i, j, _, ep, xp = t[:5]
        if not (l[i] * (1 - tol) <= ep <= h[i] * (1 + tol)) or not (l[j] * (1 - tol) <= xp <= h[j] * (1 + tol)): bad += 1
    return bad


def _series_means(make, fn, seeds):
    m = []
    for s in seeds:
        r = fn(make(s), s)
        if len(r): m.append(r.mean())
    return np.array(m)


def _p_pos(m):  # one-sided p that the mean across series is > 0; series with no trades (NaN) are left out
    m = np.asarray(m, float); m = m[np.isfinite(m)]
    if len(m) < 3 or np.std(m) == 0: return 1.0
    return stats.ttest_1samp(m, 0.0, alternative='greater').pvalue


def check(strat, real, name='strategy', seeds=20, alpha=0.01, n_tests=1, cost=0.0, delay=True, dial=(0.3, 0.4, 0.5, 0.6, 0.7),
          dial_seeds=5, log=print):
    """Full pre-flight check. alpha is split over n_tests (strategies checked together). Returns a dict with the verdict."""
    A = alpha / n_tests; res = {'name': name}; S = list(range(seeds)); S2 = list(range(1000, 1000 + seeds))
    log(f'\n=== {name}: {len(real)} bars {pd.Timestamp(real.time.iloc[0])} .. {pd.Timestamp(real.time.iloc[-1])}, '
        f'{seeds} seeds per null source, alpha {alpha} / {n_tests} test(s)')
    real_tr = strat(real); res['real_trades'] = len(real_tr)
    rr = rvals(real, real_tr, cost); log(f'real data: {len(real_tr)} trades, mean R {rr.mean() if len(rr) else np.nan:+.3f} (net of cost {cost})')
    res['truncation'] = truncation(strat, real); res['fills_bad'] = fill_audit(real, real_tr)
    log(f'1 truncation test: {"PASS" if not res["truncation"] else "FAIL " + str(res["truncation"])}')
    log(f'2 fill audit: {res["fills_bad"]} of {len(real_tr)} trades with a price outside its bar')

    rw = lambda s: synth(real, 0.5, s)
    gross = lambda df, s: rvals(df, strat(df))
    neg = _series_means(rw, lambda df, s: rvals(df, random_entry(df, seed=s)), S)
    sn = lambda s: shuffle_slots(real, s); neg_sn = _series_means(sn, lambda df, s: rvals(df, random_entry(df, seed=s)), S)
    res['neg_shuffled'] = (neg_sn.mean(), stats.ttest_1samp(neg_sn, 0).pvalue if len(neg_sn) > 2 else 1.0)
    pos = _series_means(rw, lambda df, s: rvals(df, oracle(df, strat(df))), S)
    res['neg'] = (neg.mean(), stats.ttest_1samp(neg, 0).pvalue if len(neg) > 2 else 1.0); res['pos_p'] = _p_pos(pos)
    log(f'3 controls: random entries mean R {neg.mean():+.4f} (two-sided p {res["neg"][1]:.3f}, must be > 0.01) | '
        f'planted lookahead mean R {pos.mean():+.3f} (p {res["pos_p"]:.1e}, must be < {A:.4f}) | random entries on shuffled real '
        f'bars {neg_sn.mean():+.4f} (p {res["neg_shuffled"][1]:.3f})')

    m_rw = _series_means(rw, gross, S); m_h5 = _series_means(lambda s: synth(real, 0.5, s, garch=True), gross, S)
    p_rw, p_h5 = _p_pos(m_rw), _p_pos(m_h5)
    log(f'4 null test (gross R per trade, mean over series): random walk {m_rw.mean():+.4f} (p {p_rw:.3f}, {np.mean(m_rw > 0)*100:.0f}% of '
        f'series > 0) | random walk + volatility clustering {m_h5.mean():+.4f} (p {p_h5:.3f})')
    m_sn = _series_means(sn, gross, S); p_sn = _p_pos(m_sn); res['null_shuffled'] = (m_sn.mean(), p_sn)
    res['series'] = dict(random_walk=m_rw, vol_clustering=m_h5, shuffled=m_sn, random_entries=neg, random_entries_shuffled=neg_sn,
                         planted_leak=pos)   # one mean R per null series, for charts
    log(f'  second generator: shuffled real bars, drift removed {m_sn.mean():+.4f} (p {p_sn:.3f}, {np.mean(m_sn > 0)*100:.0f}% of series > 0)')
    sig = min(p_rw, p_h5) < A; rep = None; sig_sn = p_sn < A; rep_sn = None
    if sig:
        m2 = _series_means(lambda s: synth(real, 0.5, s), gross, S2); rep = _p_pos(m2)
        log(f'  rerun on {seeds} fresh seeds: mean {m2.mean():+.4f} (p {rep:.3f})')
    if sig_sn:
        m3 = _series_means(lambda s: shuffle_slots(real, s), gross, S2); rep_sn = _p_pos(m3)
        log(f'  rerun of the shuffled real bars on {seeds} fresh seeds: mean {m3.mean():+.4f} (p {rep_sn:.3f})')
    if delay:
        try:
            md = _series_means(rw, lambda df, s: rvals(df, strat(df, delay=1)), S)
            log(f'5 delay test (enter one bar later, random walk): mean R {md.mean():+.4f} (p {_p_pos(md):.3f}) vs {m_rw.mean():+.4f}')
            res['delay'] = md.mean()
        except TypeError: log('5 delay test: skipped (strategy has no delay argument)')
    prof = {}
    for H in dial:
        mh = _series_means(lambda s: synth(real, H, 500 + s), gross, range(dial_seeds)); prof[H] = mh.mean()
    sh = _series_means(lambda s: shuffle_days(real, s), lambda df, s: rvals(df, strat(df)), range(dial_seeds))
    res['profile'] = prof; res['shuffle'] = sh.mean(); res['real'] = rvals(real, real_tr).mean() if len(real_tr) else np.nan
    log('6 profile (information, gross R per trade): ' + '  '.join(f'H {H}: {v:+.3f}' for H, v in prof.items())
        + f' | shuffled real days {sh.mean():+.3f} | real {res["real"]:+.3f} (measured H of real: {hurst(real.close.values):.3f})')

    if res['truncation'] or res['fills_bad']: v = 'BUG: ' + ('lookahead (truncation test)' if res['truncation'] else 'fills outside the bar')
    elif min(res['neg'][1], res['neg_shuffled'][1]) < 0.01:
        v = 'TESTER INVALID: random entries do not come out at zero (generator or fill model biased)'
    elif res['pos_p'] >= A: v = 'INCONCLUSIVE: too few trades to detect even a planted lookahead - use more data or seeds'
    elif (sig and rep < A) or (sig_sn and rep_sn < A): v = 'BUG SUSPECTED: profit on pure chance, repeated on fresh seeds'
    elif sig or sig_sn: v = 'INCONCLUSIVE: profit on pure chance did not repeat on fresh seeds (luck)'
    else: v = 'CLEAN: no profit where none can exist (honest code - says nothing about an edge)'
    res['verdict'] = v; log(f'VERDICT: {v}'); return res
