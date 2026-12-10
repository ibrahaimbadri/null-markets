"""Known pipelines for the self-tests: an honest MA crossover and planted bugs (see selftest.py)."""
import numpy as np, pandas as pd


def ma(df, delay=0, peek=False, centered=False, fill='open', fast=20, slow=80, long_only=False):
    c = df.close.values; o, h, l = df.open.values, df.high.values, df.low.values
    f = pd.Series(c).rolling(fast, center=centered).mean().values; s = pd.Series(c).rolling(slow, center=centered).mean().values
    side = np.sign(f - s); flip = np.r_[False, (side[1:] != side[:-1]) & (side[:-1] != 0)] & np.isfinite(s)
    if peek: flip &= np.r_[np.sign(c[1:] - c[:-1]), 0] == side          # keep crosses the next bar confirms
    out, pos, ent = [], 0, None; n = len(c)
    for i in np.flatnonzero(flip):
        k = i + 1 + delay
        if k >= n: break
        if fill == 'close': k = i + delay                                  # fill at the signal bar's own close (legal)
        px = {'open': o[k], 'close': c[k], 'best': (l[k] if side[i] > 0 else h[k]), 'outside': o[k] * (1 - 0.001 * side[i])}[fill]
        xpx = {'open': o[k], 'close': c[k], 'best': (h[k] if pos > 0 else l[k]), 'outside': o[k] * (1 + 0.001 * pos)}[fill]
        if pos and not (long_only and pos < 0): out.append((ent[0], k, pos, ent[1], xpx))
        pos, ent = int(side[i]), (k, px)
    return out
