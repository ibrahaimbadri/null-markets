"""Self-test for the two new dials of nullmarkets.synth and the alien-market candle builder (aliens.py). Every dial must change
ONE trait and hold the rest; the builder must never invent readings.
  defaults   synth() with no dial = bit-for-bit the output recorded before the dials were added
  fat tails  kurtosis rises as tail_df falls; per-bar std, Hurst 0.5, no clustering, martingale price, random entries ~0 kept
  regime     vol clustering (ac1|r|) rises with the regime ratio; per-bar std, Hurst 0.5, martingale, random entries ~0 kept
  profile    dna.equity compounds to each trade's own return (drawdowns 0..1); the cycle dose keeps total variance and puts
             ~5% at the period; the cycle phase only shifts the sine
  jumps      crash gaps: same variance, real down-gaps, kurtosis near target, martingale. POSITIVE CONTROL: a tight-stop
             strategy must show deeper drawdown (z >= 2) on gaps; continuous Student-t never gets past its stop
  cycle      cycle=0 is the plain walk; the log-price difference is exactly the sine; measured periodicity rises, at the period
  null 2     shuffle_slots keeps each clock slot's real returns, removes drift (no false alarm on a drifting market),
             and a planted lookahead still earns on it
  curve      graded planted lookahead: full leak always caught, none at strength 0, detection falls with strength
  fills      the fill audit trips on one fill 0.001% outside its bar; optimistic in-bar fills (audit-blind) get their own curve
  trends     trend-duration dial: per-bar std kept, variance ratio up at its own length, no drift; up gaps mirror crash gaps
  sweep      a bug planted at one parameter setting is flagged at that setting only
  builder    highs/lows = actual extreme readings; too few readings per candle refused (no interpolation); gaps dropped;
             price = level (not cumulative changes), positive, per-bar std = the reference market's
usage: python dials_selftest.py"""
import hashlib, numpy as np, pandas as pd
from scipy import stats
import nullmarkets as N, aliens as A

ok = True


def expect(name, cond, info=''):
    global ok; ok &= bool(cond); print(f'{"PASS" if cond else "FAIL"}  {name}  {info}', flush=True)


hsh = lambda d: hashlib.sha256(d[['open', 'high', 'low', 'close', 'volume']].values.tobytes()).hexdigest()
t3 = A.tmpl(3000)
expect('defaults unchanged (random walk, + GARCH, H 0.7)',
       [hsh(N.synth(t3, 0.5, 3)), hsh(N.synth(t3, 0.5, 3, garch=True)), hsh(N.synth(t3, 0.7, 3))] ==
       ['0759f4bd5be9fe1f92e51b6ac35ec376a8cd5721cc8c597c2c35e11b725b57ee',
        'dd1ae66b8f7d6551fea9a521bcbd8e32947c529d6d225c715c6c4ae8de168b44',
        'fa3698e71b817fe71bb6efbed542c495b0388dcdc5c5310e9c1ac78e461e8007'])

SIG = 0.01; t = A.tmpl(6000); S = range(20)
consistent = lambda g: (g.low <= np.minimum(g.open, g.close) * (1 + 1e-12)).all() and (g.high >= np.maximum(g.open, g.close) * (1 - 1e-12)).all()

# ---------------------------------------------------------------- fat-tail dial
kurt = {}
for df in (None, 10, 5, 3):
    gs = [N.synth(t, 0.5, s, sig=SIG, tail_df=df) for s in S]; r = [np.diff(np.log(g.close.values)) for g in gs]
    sd = np.sqrt(np.mean(np.concatenate(r) ** 2)) / SIG; kurt[df] = np.median([stats.kurtosis(x) for x in r])
    H = np.mean([N.hurst(g.close.values) for g in gs[:5]]); vc = np.mean([pd.Series(np.abs(x)).autocorr(1) for x in r])
    sr = np.concatenate([np.diff(g.close.values) / g.close.values[:-1] for g in gs]); tm = sr.mean() / sr.std() * np.sqrt(len(sr))
    neg = np.array([N.rvals(g, N.random_entry(g, seed=s)).mean() for s, g in enumerate(gs)]); pneg = stats.ttest_1samp(neg, 0).pvalue
    expect(f'tail_df {df}: same per-bar std, H 0.5, no clustering, martingale, random entries ~0, candles consistent',
           abs(sd - 1) < 0.1 and abs(H - 0.5) < 0.05 and abs(vc) < 0.05 and abs(tm) < 3 and pneg > 0.01 and all(map(consistent, gs)),
           f'std x{sd:.3f}  excess kurtosis {kurt[df]:.2f}  H {H:.3f}  ac1|r| {vc:+.3f}  mean simple return t {tm:+.2f}  random entries {neg.mean():+.4f} (p {pneg:.2f})')
expect('fat-tail dial is monotone in kurtosis', kurt[None] < kurt[10] < kurt[5] < kurt[3], str({k: round(v, 2) for k, v in kurt.items()}))

# ---------------------------------------------------------------- periodicity dial
base = N.synth(t, 0.5, 7, sig=SIG); per = []
expect('cycle=0 is the plain random walk', hsh(N.synth(t, 0.5, 7, sig=SIG, cycle=0.0)) == hsh(base))
for amp in (0.5, 1.0, 2.0, 4.0):
    g = N.synth(t, 0.5, 7, sig=SIG, cycle=amp); i = np.arange(1, len(t) + 1) * N.K
    exact = np.allclose(np.log(g.close.values) - np.log(base.close.values), amp * SIG * np.sin(2 * np.pi * i / (24 * N.K)), atol=1e-9)
    f = A.fingerprint(g.close.values); per.append(f['periodicity'])
    expect(f'cycle {amp}: log price = same walk + exact sine, peak at 24 bars, candles consistent',
           exact and abs(f['period_bars'] - 24) < 0.5 and consistent(g), f'periodicity {f["periodicity"]:.3f} at {f["period_bars"]:.1f} bars')
p0 = A.fingerprint(base.close.values)['periodicity']
expect('periodicity dial is monotone', p0 < per[0] < per[1] < per[2] < per[3], f'{p0:.4f} -> ' + ' -> '.join(f'{p:.3f}' for p in per))

# ---------------------------------------------------------------- volatility-clustering dial (regime switching)
vcs, kus = {}, {}
for k in (None, 2, 4, 6):
    gs = [N.synth(t, 0.5, s, sig=SIG, regime=k) for s in S]; r = [np.diff(np.log(g.close.values)) for g in gs]
    sd = np.sqrt(np.mean(np.concatenate(r) ** 2)) / SIG; vcs[k] = np.mean([pd.Series(np.abs(x)).autocorr(1) for x in r])
    kus[k] = np.median([stats.kurtosis(x) for x in r]); H = np.mean([N.hurst(g.close.values) for g in gs[:5]])
    sr = np.concatenate([np.diff(g.close.values) / g.close.values[:-1] for g in gs]); tm = sr.mean() / sr.std() * np.sqrt(len(sr))
    neg = np.array([N.rvals(g, N.random_entry(g, seed=s)).mean() for s, g in enumerate(gs)]); pneg = stats.ttest_1samp(neg, 0).pvalue
    expect(f'regime {k}: same per-bar std, H 0.5, martingale, random entries ~0, mild kurtosis, candles consistent',
           abs(sd - 1) < 0.05 and abs(H - 0.5) < 0.05 and abs(tm) < 3 and pneg > 0.01 and kus[k] < 5 and all(map(consistent, gs)),
           f'std x{sd:.3f}  ac1|r| {vcs[k]:+.3f}  kurtosis {kus[k]:.2f}  H {H:.3f}  t {tm:+.2f}  random entries {neg.mean():+.4f} (p {pneg:.2f})')
expect('volatility-clustering dial is monotone in ac1|r|', vcs[None] < vcs[2] < vcs[4] < vcs[6], str({k: round(v, 3) for k, v in vcs.items()}))

# ---------------------------------------------------------------- Signed Sensitivity Profile plumbing (dna.py)
import dna
g = N.synth(t, 0.5, 11, sig=SIG); tr = __import__('testcases').ma(g)
longs = [x for x in tr if x[2] > 0]; e = dna.equity(g, longs)
expect('equity(): compounded per-bar returns reproduce each long trade (prod = exit/entry), same-bar short, DD within 0..1',
       np.isclose(np.prod(1 + e), np.prod([xp / ep for _, _, _, ep, xp in longs]), rtol=1e-10)
       and np.isclose(dna.equity(g, [(5, 5, -1, 100.0, 99.0)]).sum(), 0.01)
       and 0 <= dna.metrics(g, tr, 1.0)[2] <= 1 and dna.metrics(g, [(5, 6, -1, 1.0, 1e6)], 1.0)[2] == 1.0)
for P in dna.PERIODS:
    gs = [N.synth(t, 0.5, s, **dna.cycle_dose(SIG, P)) for s in range(5)]; f = [A.fingerprint(x.close.values) for x in gs]
    sd = np.sqrt(np.mean(np.concatenate([np.diff(np.log(x.close.values)) for x in gs]) ** 2)) / SIG
    share = np.mean([x['periodicity'] for x in f]); per = np.median([x['period_bars'] for x in f])
    expect(f'cycle dose P{P}: total per-bar std unchanged, ~{dna.DOSE["cycle_share"]:.0%} of variance at the period',
           abs(sd - 1) < 0.03 and 0.035 < share < 0.08 and abs(per - P) < 0.5, f'std x{sd:.3f}  share {share:.3f}  at {per:.1f} bars')

g0 = N.synth(t, 0.5, 7, sig=SIG, cycle=2.0); g1 = N.synth(t, 0.5, 7, sig=SIG, cycle=2.0, phase=1.0)
expect('cycle phase: shifts only the sine (same walk), default phase 0 unchanged',
       np.allclose(np.log(g1.close.values) - np.log(g0.close.values), 2 * SIG * (np.sin(2 * np.pi * np.arange(1, len(t) + 1) / 24 + 1)
                   - np.sin(2 * np.pi * np.arange(1, len(t) + 1) / 24)), atol=1e-9))

# ---------------------------------------------------------------- crash/gap jump dial + fat-tail POSITIVE CONTROL
jd = dna.jump_dose(); gs = [N.synth(t, 0.5, s, sig=SIG, **jd) for s in S]; r = [np.diff(np.log(g.close.values)) for g in gs]
sd = np.sqrt(np.mean(np.concatenate(r) ** 2)) / SIG; ku = np.median([stats.kurtosis(x) for x in r])
gap = min((g.open.values[1:] / g.close.values[:-1]).min() for g in gs) - 1
sr = np.concatenate([np.diff(g.close.values) / g.close.values[:-1] for g in gs]); tm = sr.mean() / sr.std() * np.sqrt(len(sr))
expect('jump dial: same per-bar std, real down-gaps at the open, kurtosis near the target, martingale, candles consistent',
       abs(sd - 1) < 0.05 and gap < -0.8 * jd['jump_size'] * SIG and 30 < ku < 200 and abs(tm) < 3 and all(map(consistent, gs)),
       f'std x{sd:.3f}  largest gap {gap:+.3f}  median kurtosis {ku:.0f}  mean simple return t {tm:+.2f}')
import strategies as ST
def tight(df):   # tail-fragile strategy: long every 10 bars, stop 0.5 ATR, target 3 ATR; a stop gapped through fills at the open
    o, h, l, c = (df[x].values for x in ('open', 'high', 'low', 'close')); sg = np.zeros(len(c), int); sg[200::10] = 1
    return ST._run(sg, lambda j, d: False, o, h, l, c, ST.atr(h, l, c), stop_k=0.5, tgt_k=3.0)
tp = A.tmpl(5000); ann = np.sqrt(6 * 365)
run_pc = lambda **kw: np.array([(*dna.metrics(g, tight(g), ann)[1:], N.rvals(g, tight(g)).min())
                                for g in (N.synth(tp, 0.5, 4000 + s, sig=SIG, **kw) for s in S)])
b0, st_, jp = run_pc(), run_pc(tail_df=2.5), run_pc(**jd); zf = lambda x: x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
expect('positive control: crash gaps make the tight-stop strategy tail-fragile (stops gapped through, drawdown deeper, z >= 2)',
       jp[:, 2].min() < -3 and zf(jp[:, 1] - b0[:, 1]) >= 2,
       f'worst R {jp[:, 2].min():.1f}  dMaxDD {100 * (jp[:, 1] - b0[:, 1]).mean():+.1f} pp (z {zf(jp[:, 1] - b0[:, 1]):+.1f})  '
       f'dSharpe {(jp[:, 0] - b0[:, 0]).mean():+.2f} (z {zf(jp[:, 0] - b0[:, 0]):+.1f})')
expect('limit documented: continuous Student-t tails never jump a stop (worst loss = the stop), so they cannot show tail fragility',
       st_[:, 2].min() >= -0.5 - 1e-9, f'worst R {st_[:, 2].min():.2f}  dMaxDD {100 * (st_[:, 1] - b0[:, 1]).mean():+.1f} pp')

# ---------------------------------------------------------------- alien candle builder
rng = np.random.default_rng(1); tt = pd.date_range('2024-01-01', periods=4 * 24 * 30, freq='15min')
x = pd.DataFrame({'time': tt, 'value': 10 + np.sin(np.arange(len(tt)) / 20) + 0.1 * rng.standard_normal(len(tt))})
x = x.drop(index=range(400, 402))                                        # a gap: candle 100 keeps only 2 readings
rd = x.assign(open=x.value, high=x.value, low=x.value, close=x.value, n=1)
c = A.candles('test', '1h', x=rd); g = x.groupby(x.time.dt.floor('1h')).value
want = g.agg(['first', 'max', 'min', 'last'])[g.size() >= A.MIN_READINGS]
expect('builder: OHLC = first/max/min/last actual reading, short candle dropped',
       np.array_equal(c[['open', 'high', 'low', 'close']].values, want.values) and len(c) == len(g.size()) - 1)
refused = lambda freq, data: (lambda: A.candles('test', freq, x=data))
def raises(f):
    try: f(); return False
    except ValueError: return True
hourly = rd.iloc[::4].assign(n=1)
agg = c.assign(n=360)                                                    # pre-aggregated hourly rows (as the seismic cache)
expect('builder refuses under-resolved candles (15-min data -> 30min, hourly -> 1h, hourly rows -> 15min)',
       raises(refused('30min', rd)) and raises(refused('1h', hourly)) and not raises(refused('4h', hourly))
       and raises(refused('15min', agg)) and not raises(refused('1h', agg)))
real = N.synth(A.tmpl(500), 0.5, 1, sig=0.004); m = A.to_market(c, real)
lr = np.diff(np.log(m.close.values)); tgt = np.std(np.diff(np.log(real.close.values)))
expect('to_market: positive, consistent, per-bar std = reference, log price linear in the LEVEL',
       (m[['open', 'high', 'low', 'close']] > 0).all().all() and consistent(m) and abs(lr.std() / tgt - 1) < 1e-9
       and np.corrcoef(np.log(m.close.values), c.close.values[-len(m):])[0, 1] > 1 - 1e-12 and (m.time.values == real.time.values[-len(m):]).all())

# ---------------------------------------------------------------- second null generator: shuffled real bars (shuffle_slots)
dr = N.synth(A.tmpl(2400, '1h'), 0.5, 4, sig=0.004); k = np.exp(0.0008 * np.arange(len(dr)))   # strong drift, ~+0.08% per bar
for col in ('open', 'high', 'low', 'close'): dr[col] = dr[col] * k
sh = N.shuffle_slots(dr, 1); slot = pd.to_datetime(dr.time).dt.strftime('%H').values
lro, lrs = np.diff(np.log(np.r_[dr.open.values[0], dr.close.values])), np.diff(np.log(np.r_[dr.open.values[0], sh.close.values]))
same = all(np.allclose(np.sort(lro[slot == q] - lro[slot == q].mean() - lro[slot == q].var() / 2), np.sort(lrs[slot == q]))
           for q in np.unique(slot))
expect('shuffle_slots: real timestamps, consistent bars, each clock slot keeps its own returns, mean = -var/2 (no drift)',
       (sh.time.values == dr.time.values).all() and consistent(sh) and same
       and all(abs(lrs[slot == q].mean() + lrs[slot == q].var() / 2) < 1e-12 for q in np.unique(slot)))
longish = lambda df, delay=0: [(i + 1 + delay, i + 6 + delay, 1, df.open.values[i + 1 + delay], df.open.values[i + 6 + delay])
                               for i in range(50, len(df) - 7 - delay, 10)]   # honest long-only: earns the drift on the real series
r = N.check(longish, dr, 'long-only on a drifting market', log=lambda x: None)
expect('second null: long-only on a strongly drifting market earns on it but not on the shuffled bars (no false alarm)',
       N.rvals(dr, longish(dr)).mean() > 0.2 and r['null_shuffled'][1] > 0.01 and r['neg_shuffled'][1] > 0.01
       and r['verdict'].startswith('CLEAN'), f"real {N.rvals(dr, longish(dr)).mean():+.2f} R | shuffled {r['null_shuffled'][0]:+.3f} "
       f"(p {r['null_shuffled'][1]:.2f}) | {r['verdict'].split(':')[0]}")
peeky = lambda df, delay=0: [(i + 1 + delay, i + 2 + delay, int(np.sign(df.close.values[i + 1] - df.close.values[i]) or 1),
                              df.open.values[i + 1 + delay], df.open.values[i + 2 + delay]) for i in range(50, len(df) - 3 - delay, 5)]
r = N.check(peeky, dr, 'planted lookahead', log=lambda x: None)   # direction from the NEXT bar's close: a one-bar peek
expect('second null: a planted lookahead earns on the shuffled real bars (p < 0.001)', r['null_shuffled'][1] < 1e-3,
       f"{r['null_shuffled'][0]:+.3f} R (p {r['null_shuffled'][1]:.1e})")

# ---------------------------------------------------------------- detection curve (graded planted lookahead)
alt = lambda df, delay=0: [(i + 1 + delay, i + 3 + delay, 1 if (i // 5) % 2 else -1, df.open.values[i + 1 + delay],
                            df.open.values[i + 3 + delay]) for i in range(50, len(df) - 4 - delay, 4)]   # honest, no edge
cv = N.detection_curve(alt, N.synth(A.tmpl(3000, '1h'), 0.5, 4, sig=0.004), reps=4, log=lambda x: None).set_index('strength')
expect('detection curve: full leak always caught, no false alarms at strength 0, detection and R lift fall with strength',
       cv.detected[1.0] == 1 and cv.detected[0.0] == 0
       and (cv.sort_index().detected.diff().dropna() >= 0).all() and (cv.sort_index().R_lift.diff().dropna() > 0).all()
       and cv.attrs['limit'] < 1, ' | '.join(f'{f:g}: {r.detected:.0%}' for f, r in cv.iterrows()))

# ---------------------------------------------------------------- graded fill controls
cr = N.synth(A.tmpl(3000, '1h'), 0.5, 4, sig=0.004); tr = alt(cr)
nudge = [(i, j, d, ep * (1 + 1e-5) if k == 0 else ep, xp) for k, (i, j, d, ep, xp) in enumerate(
    [(i, j, d, cr.high.values[i], xp) for i, j, d, ep, xp in tr])]          # one entry 0.001% above its bar's high
expect('fill audit: a single fill 0.001% outside its bar trips it; fills at the exact high/low do not',
       N.fill_audit(cr, nudge) == 1 and N.fill_audit(cr, [(i, j, d, cr.high.values[i], xp) for i, j, d, ep, xp in tr]) == 0)
op = N.optimistic(cr, tr, 0.5)
expect('optimistic fills stay inside the bar (fill audit blind) and move halfway to the best price',
       N.fill_audit(cr, op) == 0 and all(np.isclose(o[3], t[3] + 0.5 * ((cr.low.values[t[0]] if t[2] > 0 else cr.high.values[t[0]]) - t[3]))
                                         for o, t in zip(op, tr)))
cf = N.detection_curve(alt, cr, reps=4, kind='fill', log=lambda x: None).set_index('strength')
expect('fill curve: best-case fills always caught, no false alarms at 0, detection and R lift fall with strength',
       cf.detected[1.0] == 1 and cf.detected[0.0] == 0 and (cf.sort_index().detected.diff().dropna() >= 0).all()
       and (cf.sort_index().R_lift.diff().dropna() > 0).all(), ' | '.join(f'{f:g}: {r.detected:.0%}' for f, r in cf.iterrows()))

# ---------------------------------------------------------------- trend-duration and up-gap dials (sharper fingerprints)
import dna
td = A.tmpl(4000, '15min'); lr = lambda g: np.diff(np.log(g.close.values))
def flat(gs):   # martingale: per-bar simple return averages zero (one mean per series, |t| < 3)
    m = np.array([np.mean(np.exp(lr(g)) - 1) for g in gs]); return abs(m.mean()) < 3 * m.std(ddof=1) / np.sqrt(len(m)), m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))
vr = lambda r, k: pd.Series(r).rolling(k).sum()[k - 1::k].var() / (k * r.var())
for tau in dna.TREND_TAUS:
    gs = [N.synth(td, 0.5, s, sig=SIG, **dna.trend_dose(tau)) for s in range(40)]
    sd = np.mean([lr(g).std() for g in gs]) / SIG; drift = flat(gs)
    v_short, v_long = np.mean([vr(lr(g), 10) for g in gs]), np.mean([vr(lr(g), 200) for g in gs])
    expect(f'trend dial tau {tau}: per-bar std kept, long-run variance up, no mean price drift, consistent bars',
           abs(sd - 1) < 0.02 and v_long > 1.1 and drift[0] and all(consistent(g) for g in gs[:5]),
           f'std {sd:.3f}x | VR10 {v_short:.2f} VR200 {v_long:.2f} | drift t {drift[1]:+.1f}')
    if tau == min(dna.TREND_TAUS): short_vr10 = v_short
    else: expect('trend dials differ in LENGTH: short trends lift the 10-bar variance ratio far more than long ones',
                 short_vr10 > v_short + 0.15, f'{short_vr10:.2f} vs {v_short:.2f}')
up = [N.synth(td, 0.5, s, sig=SIG, **dna.jump_dose(), jump_sign=1) for s in range(40)]; dn = [N.synth(td, 0.5, s, sig=SIG, **dna.jump_dose()) for s in range(40)]
sk = lambda gs: np.mean([stats.skew(lr(g)) for g in gs])
expect('up-gap dial: mirror of the crash dial (skew flips sign), same variance, martingale',
       sk(up) > 2 and sk(dn) < -2 and abs(np.mean([lr(g).std() for g in up]) / np.mean([lr(g).std() for g in dn]) - 1) < 0.02
       and flat(up)[0], f'skew up {sk(up):+.1f} down {sk(dn):+.1f} | drift t {flat(up)[1]:+.1f}')

# ---------------------------------------------------------------- parameter sweep: bugs that only appear at some settings
from testcases import ma
sw = N.sweep(lambda fast, slow: (lambda df, delay=0: ma(df, delay, fast=fast, slow=slow, fill='best' if (fast, slow) == (10, 80) else 'open', centered=(fast, slow) == (20, 120))),
             {'fast': (10, 20), 'slow': (80, 120)}, N.synth(A.tmpl(20000, '1h'), 0.5, 5, sig=0.004), log=lambda x: None).set_index('setting')
expect('sweep: best-case fills planted only at 10/80 and a centred average only at 20/120 are flagged exactly there',
       sw.status.to_dict() == {'fast 10, slow 80': 'BUG SUSPECTED', 'fast 10, slow 120': 'CLEAN', 'fast 20, slow 80': 'CLEAN',
                               'fast 20, slow 120': 'BUG'}, str(sw.status.to_dict()))

print('\nDIALS SELFTEST', 'PASSED' if ok else 'FAILED'); raise SystemExit(0 if ok else 1)
