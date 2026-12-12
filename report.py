"""One-page, plain-English report per strategy (dna_out/report_<strategy>.md), written by dna.py. Four questions, top to
bottom, each with one chart, a "how to read it" line and a sentence generated from the numbers:
  1 Is the code honest?               null markets + controls (the verdict)
  2 How small a bug would this catch? detection curve
  3 What does the strategy depend on? fingerprint (trait z) + nearest strategies in the library
  4 How does it behave on strange markets?  the existing dial / alien chart (dna_<strategy>.png)
The detailed numbers stay in dna_<strategy>.md."""
import pathlib
import numpy as np, pandas as pd
import aliens as A

INK, INK2, GRID, BLUE, ORANGE, GREY = '#191919', '#666666', '#e6e6e6', '#257de0', '#f47230', '#b3b3b3'
PLAIN = {'mean reversion': 'prices snapping back', 'trend persistence': 'moves that keep going',
         'short trends': 'trends lasting ~5 bars', 'long trends': 'trends lasting ~100 bars', 'periodicity': 'regular cycles',
         'fat tails': 'sudden crash gaps', 'up gaps': 'sudden up gaps', 'volatility clustering': 'calm and wild stretches'}


def _plt():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; return plt


def _style(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis='x', color=GRID); ax.set_axisbelow(True); ax.tick_params(colors=INK2)


def honest_chart(res, path):
    plt = _plt(); s = res['series']
    rows = [('Random walk', s['random_walk'], BLUE), ('Random walk with calm/wild stretches', s['vol_clustering'], BLUE),
            ('Your own bars, shuffled', s['shuffled'], BLUE),
            ('Control: random entries (must be 0)', np.r_[s['random_entries'], s['random_entries_shuffled']], GREY),
            ('Control: planted leak (must stand out)', s['planted_leak'], ORANGE)]
    fig, ax = plt.subplots(figsize=(10, 3.6)); rng = np.random.default_rng(0)
    for k, (lab, v, c) in enumerate(rows):
        y = len(rows) - 1 - k; v = np.asarray(v, float); v = v[np.isfinite(v)]
        ax.scatter(v, y + rng.uniform(-0.15, 0.15, len(v)), s=22, color=c, alpha=0.75, edgecolor='white', lw=0.6, zorder=3)
        ax.plot([v.mean()] * 2, [y - 0.3, y + 0.3], color=INK, lw=2, zorder=4)
    ax.axvline(0, color=INK2, lw=1, ls='--', zorder=1)
    ax.set_yticks(range(len(rows))[::-1], [r[0] for r in rows], fontsize=9, color=INK)
    ax.set_xlabel('average profit per trade on one market (R = multiples of the risk taken)', color=INK2); _style(ax)
    ax.scatter([], [], color=BLUE, s=22, label='your strategy, one dot per market'); ax.scatter([], [], color=GREY, s=22, label='random entries')
    ax.scatter([], [], color=ORANGE, s=22, label='your strategy + a planted leak'); ax.plot([], [], color=INK, lw=2, label='average')
    fig.legend(loc='lower center', ncol=4, frameon=False, fontsize=8)
    v = res['verdict'].split(':')[0]
    ax.set_title(f'1  Is the code honest?   {v} on null markets' + ('  (for bugs of the sizes in section 2)' if v == 'CLEAN' else ''),
                 loc='left', fontsize=12, color=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(path, dpi=130); plt.close(fig)


def honest_text(res):
    v = res['verdict']; s = res['series']; nulls = np.r_[s['random_walk'], s['vol_clustering'], s['shuffled']]
    if v.startswith('CLEAN'):
        return (f'**No sign of a bug.** On markets where profit is impossible, your strategy averaged {np.nanmean(nulls):+.3f} R '
                f'per trade, close to zero like random entries. The same strategy with a planted leak averaged '
                f'{np.nanmean(s["planted_leak"]):+.2f} R and was caught, so the test works. This says the code is honest, '
                'not that the strategy makes money.')
    if v.startswith('BUG SUSPECTED'):
        return ('**Probably a bug.** The strategy made money on markets where that is impossible, twice, on fresh markets. '
                'Look for code that uses information from the future (a later bar, a centred average, a best-case fill).')
    if v.startswith('BUG'): return f'**Bug found:** {v.split(": ", 1)[1]}. Fix it before reading anything else in this report.'
    if v.startswith('TESTER INVALID'): return '**The test itself failed:** random entries did not average zero, so no verdict can be given.'
    return f'**No verdict:** {v.split(": ", 1)[1]}.'


def sensitivity_chart(curve, fcurve, path):
    plt = _plt(); c, f = curve.sort_values('strength'), fcurve.sort_values('strength')
    assert list(c.strength) == list(f.strength); lab = ['none' if v == 0 else f'{v:.0%}' for v in c.strength]
    x = np.arange(len(lab)); w = 0.36; fig, ax = plt.subplots(figsize=(9, 3.6))
    for off, d, col, name in ((-w / 2, c, BLUE, 'peeking at the next bar (share of trades)'),
                              (w / 2, f, ORANGE, 'optimistic fills (share of the way to the bar\'s best price)')):
        ax.bar(x + off, 100 * d.detected, width=w - 0.04, color=col, label=name)
        for xi, v in zip(x + off, d.detected):
            ax.annotate(f'{v:.0%}', (xi, 100 * v), xytext=(0, 3), textcoords='offset points', ha='center', fontsize=8, color=INK)
    ax.axhline(80, color=INK2, lw=1, ls='--'); ax.annotate('reliable (80%)', (-0.5, 80), xytext=(2, 3), textcoords='offset points', ha='left', fontsize=8, color=INK2)
    ax.set_xticks(x, lab); ax.set_ylim(0, 115); ax.set_ylabel('caught in % of tests', color=INK2)
    ax.set_xlabel('size of the planted bug ("none" = false-alarm rate)', color=INK2); _style(ax); ax.grid(False)
    fig.legend(loc='lower center', ncol=2, frameon=False, fontsize=8)
    ax.set_title('2  How small a bug would this catch?', loc='left', fontsize=12, color=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(path, dpi=130); plt.close(fig)


def _limit(lim, what, full):
    return (f'only {full}' if lim == 1 else f'none: even {full} is not caught reliably' if not lim == lim else f'{what} of {lim:.0%} or more')


def sensitivity_text(curve, fcurve):
    c, f = curve.set_index('strength'), fcurve.set_index('strength')
    return (f'- **Peeking at the next bar:** caught reliably for {_limit(curve.attrs["limit"], "a leak on a share of trades", "a leak on every trade")}; '
            f'a leak on 10% of trades is caught {c.detected.get(0.1, np.nan):.0%} of the time.\n'
            f'- **Optimistic fills inside the bar** (the fill audit only sees fills outside it): caught reliably for '
            f'{_limit(fcurve.attrs["limit"], "fills moved toward the bar\'s best price by", "best-case fills (every fill at the best price)")}; '
            f'fills moved 10% of the way are caught {f.detected.get(0.1, np.nan):.0%} of the time.\n'
            f'- **False alarms** with nothing planted: {c.detected.get(0.0, 0):.0%} and {f.detected.get(0.0, 0):.0%}.\n\n'
            'So a clean verdict in section 1 rules out bugs of these sizes and larger. Smaller ones could still be hiding.')


def fingerprint_chart(p, mkt, path):
    plt = _plt(); t = p.set_index('trait'); traits = list(PLAIN)[::-1]; z = t.z_sharpe.reindex(traits).astype(float)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.axvspan(-2, 2, color=GRID, zorder=0); ax.annotate('within noise', (0, -0.62), ha='center', va='center', fontsize=8, color=INK2); ax.set_ylim(-0.8, len(traits) - 0.5)
    ax.barh(range(len(traits)), z.fillna(0), height=0.55, zorder=2,
            color=[BLUE if v >= 2 else ORANGE if v <= -2 else GREY for v in z.fillna(0)])
    for y, v in enumerate(z.fillna(0)):
        ax.annotate(f'{v:+.1f}', (v, y), xytext=(4 if v >= 0 else -4, 0), textcoords='offset points', ha='left' if v >= 0 else 'right', va='center', fontsize=9, color=INK)
    ax.set_yticks(range(len(traits)), [f'{tr}\n({PLAIN[tr]})' for tr in traits], fontsize=9, color=INK)
    lim = max(4, np.nanmax(np.abs(z)) * 1.25); ax.set_xlim(-lim, lim); ax.axvline(0, color=INK2, lw=0.8)
    ax.set_xlabel('effect on Sharpe when the trait is turned up (z; beyond ±2 = unlikely to be noise)    ← hurts      helps →', color=INK2); _style(ax)
    ax.set_title(f'3  What does the strategy depend on?   (synthetic copies of {mkt})', loc='left', fontsize=12, color=INK)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def fingerprint_text(p, name, lib):
    z = p.set_index('trait').z_sharpe.astype(float)
    helps = [f'{t} ({PLAIN[t]})' for t in PLAIN if z.get(t, 0) >= 2]; hurts = [f'{t} ({PLAIN[t]})' for t in PLAIN if z.get(t, 0) <= -2]
    calm = [PLAIN[t] for t in PLAIN if abs(z.get(t, 0)) < 2]
    kind = ('a **trend follower**' if z.get('trend persistence', 0) >= 2 and z.get('mean reversion', 0) <= -2 else
            'a **mean reverter**' if z.get('mean reversion', 0) >= 2 and z.get('trend persistence', 0) <= -2 else 'not clearly either type')
    out = [f'In short, this strategy is {kind}.', f'- Helped by: {", ".join(helps) or "nothing above noise"}.',
           f'- Hurt by: {", ".join(hurts) or "nothing above noise"}.', f'- Not affected: {", ".join(calm) or "-"}.']
    eff = lambda v: 'help it' if v >= 2 else 'hurt it' if v <= -2 else 'do little for it'
    st, lt = z.get('short trends', 0), z.get('long trends', 0)
    if max(abs(st), abs(lt)) >= 2: out.append(f'- Trend length: short trends (~5 bars) {eff(st)}; long trends (~100 bars) {eff(lt)}.')
    if 'periodicity' in [h.split(' (')[0] for h in helps + hurts]:
        out.append('- Cycles: real markets show none above noise, so read that row as a quirk of the code\'s window length, not a risk.')
    if lib is not None and name in set(lib.strategy):
        import fingerprint as F
        s = F.similarity(lib)[name].drop(name).sort_values(ascending=False); tm = lib.set_index('strategy').template
        out.append('- Closest strategies in the library (similarity from +1 = same bet to −1 = opposite bet): ' + ', '.join(
            f'{k} {v:+.2f}' + ('' if tm[k] == tm[name] else ' (other bar size: rough)') for k, v in s.items()) + '. The library scores '
            'every strategy on a fixed reference market, so its numbers can differ a little from the bars above.')
    return '\n'.join(out)


def sweep_chart(sw, default, path):
    plt = _plt(); t = sw.reset_index(drop=True); y = np.arange(len(t))[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(t) + 1.8))
    for k, mk, off in (('random walk', 'o', 0.12), ('shuffled bars', 's', -0.12)):
        bad = (t.status != 'CLEAN').values
        for sel, col in ((~bad, BLUE), (bad, ORANGE)):
            if sel.any():
                ax.errorbar(t[f'{k} R'][sel], y[sel] + off, xerr=2 * t[f'{k} se'][sel], fmt=mk, color=col, ms=6, lw=1, capsize=0,
                            mfc=col if mk == 'o' else 'white', mec=col, mew=1.5, zorder=3)
    ax.axvline(0, color=INK2, lw=1, ls='--', zorder=1)
    ax.set_yticks(y, [f'{r.setting}' + ('  (default)' if r.setting == default else '') + f'  [{r.trades_per_market:.0f} trades/market]' + ('' if r.status == 'CLEAN' else f'  - {r.status}')
                      for r in t.itertuples()], fontsize=9, color=INK)
    for lbl in ax.get_yticklabels():
        if '(default)' in lbl.get_text(): lbl.set_fontweight('bold')
    ax.set_xlabel('average profit per trade on impossible markets (R)\nbars = ±2 standard errors', color=INK2); _style(ax)
    ax.errorbar([], [], xerr=[], fmt='o', color=BLUE, label='random walks'); ax.errorbar([], [], xerr=[], fmt='s', color=BLUE, mfc='white', mew=1.5, label='your bars, shuffled')
    if (t.status != 'CLEAN').any(): ax.scatter([], [], color=ORANGE, label='setting not CLEAN')
    fig.legend(loc='lower center', ncol=3, frameon=False, fontsize=8)
    n_ok = (t.status == 'CLEAN').sum()
    ax.set_title(f'5  Does it stay honest at other settings?   {n_ok} of {len(t)} CLEAN', loc='left', fontsize=12, color=INK)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(path, dpi=130); plt.close(fig)


def sweep_text(sw):
    bad = sw[sw.status != 'CLEAN']
    if not len(bad):
        return (f'**No setting-specific bug.** All {len(sw)} settings passed the truncation test and the fill audit and earned about '
                'zero on both null markets. This tests the code at each setting; it says nothing about which setting trades best.')
    return ('**Some settings need a look:** ' + '; '.join(f'{r.setting}: {r.status}' for r in bad.itertuples()) +
            '. BUG = look-ahead or impossible fills at that setting; BUG SUSPECTED = profit on impossible markets, twice; '
            'INCONCLUSIVE = profit once that did not repeat on fresh markets (most likely luck).')


def strange_text(t):
    al = t[(t.kind == 'diagnosis') & (t.trades >= 30)].dropna(subset=['sharpe'])
    if not len(al): return 'No natural-signal markets were available for this run (run `python -I aliens.py fetch`).'
    b, w = al.loc[al.sharpe.idxmax()], al.loc[al.sharpe.idxmin()]
    return (f'Highest Sharpe on a natural signal: {b.market.replace("alien: ", "")} ({b.sharpe:+.2f}); lowest: '
            f'{w.market.replace("alien: ", "")} ({w.sharpe:+.2f}). Profit or loss here is not a bug: these signals '
            'have real structure. They show where the strategy could break that the dials don\'t cover.')


def write(key, title, mkt, res, curve, fcurve, p, t, out, sw=None, default=None, sweep_note=''):
    out = pathlib.Path(out); lp = out / 'fingerprints.csv'; lib = pd.read_csv(lp) if lp.exists() else None
    honest_chart(res, out / f'report_{key}_1_honest.png'); sensitivity_chart(curve, fcurve, out / f'report_{key}_2_sensitivity.png')
    fingerprint_chart(p, mkt, out / f'report_{key}_3_fingerprint.png')
    if sw is not None: sweep_chart(sw, default, out / f'report_{key}_5_sweep.png')
    md = [f'# {title}', f'Tested on {mkt}. Detailed numbers: [dna_{key}.md](dna_{key}.md).', '',
          '## 1  Is the code honest?', f'![honest](report_{key}_1_honest.png)', '',
          '*How to read it:* each dot is one market where profit is impossible (a random walk, or your own bars shuffled). '
          'An honest strategy\'s dots sit around the dashed zero line, like random entries. The orange dots are the same '
          'strategy with a leak planted on purpose: they should stand far to the right. Your strategy\'s dots can spread wider than random entries (it holds trades longer); what matters is that its averages (black lines) sit at zero.', '', honest_text(res), '',
          '## 2  How small a bug would this catch?', f'![sensitivity](report_{key}_2_sensitivity.png)', '',
          '*How to read it:* two kinds of bug are planted on purpose at five sizes, on fresh random walks, and each bar shows '
          'how often the null test caught it. Bars above the dashed line are caught reliably. The "none" bars are the false-alarm rate.', '', sensitivity_text(curve, fcurve), '',
          '## 3  What does the strategy depend on?', f'![fingerprint](report_{key}_3_fingerprint.png)', '',
          '*How to read it:* each bar turns up one market trait in a synthetic copy of the test market (same calendar and '
          'volatility) and measures the change in Sharpe against the plain random walk. '
          'Blue = the trait helps, orange = it hurts, grey (inside the shaded band) = noise. This shows what the strategy '
          'needs from a market, not whether real markets will give it that.', '', fingerprint_text(p, key, lib), '',
          '## 4  How does it behave on strange markets?', f'![dials and natural signals](dna_{key}.png)', '',
          '*How to read it:* the blue line is a synthetic market with one trait turned up step by step; the orange dots are '
          'natural signals (weather, tides, rivers, earthquakes) placed at their measured trait. A dot on the line means '
          'that trait explains its result; a dot far off it means something else does.', '', strange_text(t), '',
          *(['## 5  Does it stay honest at other settings?', f'![sweep](report_{key}_5_sweep.png)', '',
             '*How to read it:* each row is one parameter setting, run on the same impossible markets as section 1 (circles: '
             'random walks; squares: your bars shuffled). An honest setting sits on the dashed zero line within its error bars. '
             'The test is stricter per setting because it checks many settings at once. A setting with few trades per market '
             'has wide error bars: its CLEAN is weak evidence.' + (f' {sweep_note}' if sweep_note else ''), '', sweep_text(sw), ''] if sw is not None else []),
          '---', 'Sections 3 and 4 are diagnosis only and never change the verdict in section 1.', f'Sources: {A.CREDITS}']
    (out / f'report_{key}.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
