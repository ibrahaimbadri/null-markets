"""Comparable strategy fingerprints: the Signed Sensitivity Profile (dna.profile) run on a FIXED reference template per bar
size instead of each strategy's own market, so the numbers mean the same thing for every strategy on that template.
  fingerprint  one row per strategy: z of the Sharpe change at equal doses of eight traits (mean reversion, trend
               persistence, short trends, long trends, periodicity, crash gaps, up gaps, volatility clustering) against the same-seed random walk. z > +2 = the
               trait clearly helps the strategy, z < -2 = it clearly hurts it. DIAGNOSIS ONLY: what a strategy depends on,
               not whether it makes money.
  similarity   cosine of two fingerprints over every trait except periodicity, which is shown but left
               out because it measures resonance between a strategy's window and the cycle period, and flips sign between
               near-identical strategies (MA 20/80 z -3.7, 22/88 +4.1, 18/72 -8.6). Within one template, >= 0.9 flags "the same bet in disguise". Across templates
               only the shape compares (z scales with series length and seeds, both fixed per template).
usage: python fingerprint.py ma donchian rsi2 emacross        built-ins (dna.STRATS), each on its bar size's template
       python fingerprint.py --strategy my_file.py:my_func --template 15m [--name mine]   your own strategy(df, delay=0)
       [--seeds 10] [--out dna_out]   rows are upserted into <out>/fingerprints.csv; <out>/fingerprints.md is rewritten."""
import sys, pathlib, argparse, importlib.util
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, pandas as pd
import dna, aliens as A

TEMPLATES = {'15m': (20000, '15min', 0.0025), '4h': (10000, '4h', 0.008), '1d': (2500, 'B', 0.011)}   # bars, step, per-bar std
BUILTIN = {'ma': '15m', 'emacross': '15m', 'donchian': '4h', 'rsi2': '1d'}
TRAITS = ['mean reversion', 'trend persistence', 'short trends', 'long trends', 'periodicity', 'fat tails', 'up gaps',
          'volatility clustering']
SIM_TRAITS = [t for t in TRAITS if t != 'periodicity']   # periodicity = window/period resonance, not the bet (see top)


def template(name):
    """Neutral fixed reference market: a seed-0 random walk with the template's per-bar std on a fixed calendar. Only its
    calendar, length and volatility reach the profile (every dial series is generated fresh from them)."""
    n, step, sig = TEMPLATES[name]
    return pd.DataFrame({'time': pd.date_range('2020-01-01', periods=n, freq=step), 'open': 100.0, 'volume': 1.0,
                         'close': 100.0 * np.exp(np.cumsum(np.random.default_rng(0).standard_normal(n) * sig))})


def fingerprint(strat, tmpl, name, seeds=10):
    p, meta = dna.profile(strat, template(tmpl), seeds, log=lambda x: None); p = p.set_index('trait')
    row = dict(strategy=name, template=tmpl, seeds=seeds, base_sharpe=meta['base_sharpe'],
               min_trades=int(p.trades.min()))
    for t in TRAITS: row[f'z {t}'] = p.z_sharpe[t]; row[f'dSharpe {t}'] = p.d_sharpe[t]
    return row


def similarity(lib):
    z = lib.set_index('strategy')[[f'z {t}' for t in SIM_TRAITS]].fillna(0.0).values
    u = z / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
    return pd.DataFrame(u @ u.T, index=lib.strategy, columns=lib.strategy)


def report(lib, path):
    s = similarity(lib); tm = lib.set_index('strategy').template
    zt = lib[['strategy', 'template', 'base_sharpe', 'min_trades'] + [f'z {t}' for t in TRAITS]].round(2)
    pairs = [(a, b, s.loc[a, b]) for i, a in enumerate(s.index) for b in s.index[i + 1:]]
    lines = ['# Strategy fingerprints', '', 'z = Sharpe change at equal trait doses / seed noise, against the same-seed random '
             'walk, on a fixed reference template per bar size. > +2 helps, < -2 hurts. DIAGNOSIS ONLY: what a strategy '
             'depends on, not whether it makes money.', '', A.fmt(zt), '',
             '## Similarity (cosine of the z rows, without periodicity: window/period resonance, not the bet)', '', A.fmt(s.round(2).reset_index()), '']
    for a, b, v in sorted(pairs, key=lambda x: -x[2]):
        same = tm[a] == tm[b]; flag = ' - SAME BET? check before running both' if same and v >= 0.9 else ''
        lines.append(f'- {a} vs {b}: {v:+.2f} ({"same template" if same else "different templates: shape only"}){flag}')
    lines += ['', f'Rows with fewer than {dna.MIN_TRADES} trades on some dial: ' + (', '.join(
        f'{r.strategy} ({r.min_trades})' for r in lib.itertuples() if r.min_trades < dna.MIN_TRADES) or 'none') + '.']
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def load(spec):
    f, fn = spec.rsplit(':', 1); m = importlib.util.spec_from_file_location('user_strategy', f)
    mod = importlib.util.module_from_spec(m); m.loader.exec_module(mod); return getattr(mod, fn)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('builtins', nargs='*', help=', '.join(BUILTIN))
    ap.add_argument('--strategy'); ap.add_argument('--template', choices=TEMPLATES); ap.add_argument('--name')
    ap.add_argument('--seeds', type=int, default=10); ap.add_argument('--out', default=str(HERE / 'dna_out'))
    g = ap.parse_args(); out = pathlib.Path(g.out); out.mkdir(exist_ok=True); lp = out / 'fingerprints.csv'
    bad = [b for b in g.builtins if b not in BUILTIN]
    if bad: ap.error(f'unknown built-in {bad}; choose from {list(BUILTIN)}')
    jobs = [(dna.STRATS[b][0], BUILTIN[b], b) for b in g.builtins]
    if g.strategy:
        if not g.template: ap.error('--strategy needs --template (15m, 4h or 1d: the bar size it is built for)')
        jobs.append((load(g.strategy), g.template, g.name or g.strategy.rsplit(':', 1)[1]))
    if not jobs: ap.error('name built-ins or pass --strategy')
    lib = pd.read_csv(lp) if lp.exists() else pd.DataFrame()
    for strat, tmpl, name in jobs:
        row = fingerprint(strat, tmpl, name, g.seeds); print(f'{name} on {tmpl}: ' + ', '.join(f'{t} {row[f"z {t}"]:+.1f}' for t in TRAITS), flush=True)
        lib = pd.concat([lib[lib.strategy != name] if len(lib) else lib, pd.DataFrame([row])], ignore_index=True)
    lib.to_csv(lp, index=False); report(lib, out / 'fingerprints.md'); print(f'wrote {lp} and {out / "fingerprints.md"}')


if __name__ == '__main__': main()
