"""Third-party strategies ported to Python for the null-market prototype (ported from source, not the authors' code run as-is).

Copyright notices: donchian (c) 2026 Ousnik-Pradhan; emacross and rsi2 (c) 2025-2026 Ben Becker. Both are MIT licensed;
the full licence texts are in THIRD_PARTY_NOTICES.md.

donchian : Ousnik-Pradhan/btc-donchian-breakout-strategy (MIT), strategy_V2.py / original_strategy.txt. Long only, 4h:
           close > previous 20-bar highest close and > EMA200 -> buy at that close; exit at close when close <= lowest close
           of the last 10 bars (incl. current) or close <= 0.92 x highest close since entry; size min(1, 1% / (ATR14/close)),
           fee 0.1% per side; 15% equity circuit breaker, re-armed after a close below then above EMA200.
emacross : beckerben/NinjaTrader (MIT), Strategies/EMACross.cs. On bar close, flat only: EMA13 crosses EMA26, MACD(12,26)
           line on the same side of 0, volume > SMA20(volume), 09:30-16:00 New York -> market order (next bar's open).
           Exits: stop 10 ticks / target 20 ticks in the original (NQ futures); ported as 1 x ATR14 / 2 x ATR14 (same 1:2).
           Exit on session close: flat at the first bar at or after 16:00 New York.
rsi2     : beckerben/NinjaTrader (MIT), Strategies/RSI2.cs. Long: close > SMA200, close < SMA5, RSI(2) < 10; short mirrored
           (RSI > 90); exit when close crosses back over SMA5; orders fill at the next bar's open. Original stop/target of
           1000 ticks is effectively off and is left out.
gate (optional bool array, one per bar, known at that bar's close): entries only on bars where it is True; None = unchanged.
Each trade function returns a list of (entry_index, exit_index, direction, entry_price, exit_price, risk) with risk = ATR14 at
entry (price units), so R = direction * (exit - entry) / risk is comparable across strategies."""
import numpy as np, pandas as pd


def atr(h, l, c, n=14):  # Wilder RMA of true range, first TR = H - L
    pc = np.r_[np.nan, c[:-1]]; tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values


def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().values


def ny_minutes(t):
    t = pd.DatetimeIndex(t); t = t.tz_localize('UTC') if t.tz is None else t
    ny = t.tz_convert('America/New_York'); return (ny.hour * 60 + ny.minute).values


# ---------------------------------------------------------------- Donchian (equity simulation, as the author's run_backtest)
def donchian(o, h, l, c, t=None, fee=0.001, capital=10_000.0, start=0, breaker=True, delay=0, peek=False, gate=None, entry=20, exit=10):
    """Returns (trades, equity). trades: (entry_i, exit_i, +1, entry_px, exit_px, atr_at_entry, net_return_pct).
    delay=1 enters/exits one bar later at that bar's close (delay test); peek=True plants a lookahead (enters only if the
    NEXT close is higher) - a positive control that the tester must flag."""
    n = len(c); e200 = ema(c, 200); ent = pd.Series(c).rolling(entry, min_periods=entry).max().shift(1).values
    exi = pd.Series(c).rolling(exit, min_periods=exit).min().values; a = atr(h, l, c, 14)
    cash, qty, inpos, peak, paused, seen_below = capital, 0.0, False, capital, False, False
    out, eq = [], np.empty(n); hc = 0.0; pend = None
    for i in range(n):
        x = c[i]
        if pend is not None and i >= pend[1]:  # delayed order executes at this close
            kind = pend[0]; pend = None
            if kind == 'buy' and not inpos:
                frac = min(1.0, 0.01 / (a[i] / x)) if a[i] > 0 else 1.0; notional = min(frac * cash, cash / (1 + fee))
                cash -= notional * (1 + fee); qty = notional / x; inpos = True; ein, epx, eatr, enot = i, x, a[i], notional; hc = x
            elif kind == 'sell' and inpos:
                cash += qty * x * (1 - fee); out.append((ein, i, 1, epx, x, eatr, 100 * (qty * x * (1 - fee) - enot * (1 + fee)) / enot)); qty = 0.0; inpos = False
        if i < start: eq[i] = cash + qty * x; continue
        if breaker and paused:
            if x < e200[i]: seen_below = True
            elif seen_below and x > e200[i]: paused = False; seen_below = False; peak = cash + qty * x
        m = cash + qty * x; peak = max(peak, m); hit = breaker and (not paused) and m <= 0.85 * peak
        if inpos:
            hc = max(hc, x)
            if hit or x <= exi[i] or x <= 0.92 * hc:
                if delay: pend = ('sell', i + delay) if pend is None else pend
                else:
                    cash += qty * x * (1 - fee); out.append((ein, i, 1, epx, x, eatr, 100 * (qty * x * (1 - fee) - enot * (1 + fee)) / enot)); qty = 0.0; inpos = False
        elif (not paused) and pend is None and np.isfinite(a[i]) and a[i] > 0 and x > ent[i] and x > e200[i] \
                and (gate is None or gate[i]) and (not peek or (i + 1 < n and c[i + 1] > x)):
            if delay: pend = ('buy', i + delay)
            else:
                frac = min(1.0, 0.01 / (a[i] / x)); notional = min(frac * cash, cash / (1 + fee))
                cash -= notional * (1 + fee); qty = notional / x; inpos = True; ein, epx, eatr, enot = i, x, a[i], notional; hc = x
        end = cash + qty * x
        if breaker and (not paused) and (hit or end <= 0.85 * peak): paused = True; seen_below = False
        eq[i] = end
    return out, eq


# ---------------------------------------------------------------- bar-close signal strategies, filled at the next open
def _run(sig, exit_fn, o, h, l, c, a, stop_k=None, tgt_k=None, delay=0, flat_at=None):
    """sig[i] in {-1,0,1} known at bar i's close -> enter at open[i+1+delay] when flat. Stop/target in ATR at entry, checked
    intrabar (stop first when both touch; a gap through either fills at the open). exit_fn(i, d) True -> exit at next open."""
    n = len(c); out = []; i = 0
    while i < n - 2 - delay:
        d = sig[i]
        if d == 0 or not np.isfinite(a[i]) or a[i] <= 0: i += 1; continue
        k = i + 1 + delay; ep = o[k]; risk = a[i]; sl = ep - d * stop_k * risk if stop_k else None; tp = ep + d * tgt_k * risk if tgt_k else None
        j = k; xp = None
        while j < n:
            if sl is not None:
                if d * (o[j] - sl) <= 0 and j > k: xp = o[j]; break
                if (l[j] <= sl if d > 0 else h[j] >= sl): xp = sl; break
            if tp is not None:
                if d * (o[j] - tp) >= 0 and j > k: xp = o[j]; break
                if (h[j] >= tp if d > 0 else l[j] <= tp): xp = tp; break
            if (flat_at is not None and flat_at[j]) or exit_fn(j, d):
                if j + 1 < n: j += 1; xp = o[j]
                else: xp = c[j]
                break
            j += 1
        if xp is None: j = n - 1; xp = c[j]
        out.append((k, j, d, ep, xp, risk)); i = j + 1  # one position at a time; next signal from the bar after the exit
    return out


def emacross(o, h, l, c, v, t, delay=0, peek=False, gate=None, fast=13, slow=26, stop_k=1.0, tgt_k=2.0):
    f, s = ema(c, fast), ema(c, slow); macd = ema(c, 12) - ema(c, 26); vs = pd.Series(v).rolling(20).mean().values
    up = (f > s) & (np.r_[False, f[:-1] <= s[:-1]]); dn = (f < s) & (np.r_[False, f[:-1] >= s[:-1]])
    m = ny_minutes(t); sess = (m >= 570) & (m < 960); a = atr(h, l, c)
    sig = np.where(up & (macd > 0) & (v > vs) & sess, 1, np.where(dn & (macd < 0) & (v > vs) & sess, -1, 0)); sig[:50] = 0
    if peek: sig = _peek(sig, o, c)
    if gate is not None: sig = np.where(gate, sig, 0)
    flat = m >= 960
    return _run(sig, lambda j, d: False, o, h, l, c, a, stop_k=stop_k, tgt_k=tgt_k, delay=delay, flat_at=flat)


def rsi(c, n=2):  # NinjaTrader RSI(period, smooth=1): Wilder average of up/down moves
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide='ignore', invalid='ignore'): return np.where(dn == 0, 100.0, 100 - 100 / (1 + up / dn))


def rsi2(o, h, l, c, v=None, t=None, delay=0, peek=False, gate=None, n=2, lo=10, exit_ma=5):
    s5 = pd.Series(c).rolling(exit_ma).mean().values; s200 = pd.Series(c).rolling(200).mean().values; r = rsi(c, n); a = atr(h, l, c)
    sig = np.where((c > s200) & (c < s5) & (r < lo), 1, np.where((c < s200) & (c > s5) & (r > 100 - lo), -1, 0)); sig[:200] = 0
    if peek: sig = _peek(sig, o, c)
    if gate is not None: sig = np.where(gate, sig, 0)
    ex = lambda j, d: (c[j] > s5[j]) if d > 0 else (c[j] < s5[j])
    return _run(sig, ex, o, h, l, c, a, delay=delay)


def random_entry(o, h, l, c, v=None, t=None, delay=0, peek=False, rate=0.01, seed=0, like='emacross'):
    """Negative control: random bars and coin-flip directions, same exits as the strategy named in `like`. Must earn ~0."""
    rng = np.random.default_rng(seed); n = len(c); a = atr(h, l, c)
    sig = np.where(rng.random(n) < rate, rng.choice([-1, 1], n), 0); sig[:200] = 0
    if like == 'rsi2':
        s5 = pd.Series(c).rolling(5).mean().values
        return _run(sig, lambda j, d: (c[j] > s5[j]) if d > 0 else (c[j] < s5[j]), o, h, l, c, a, delay=delay)
    m = ny_minutes(t); return _run(sig, lambda j, d: False, o, h, l, c, a, stop_k=1.0, tgt_k=2.0, delay=delay, flat_at=m >= 960)


def _peek(sig, o, c):
    """Planted lookahead (positive control): keep a signal only if the next bar closes in its favour - information the
    strategy cannot have at the signal bar's close."""
    nxt = np.r_[c[1:], c[-1]]; return np.where(sig * (nxt - c) > 0, sig, 0)
