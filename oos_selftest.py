"""Self-test for oos.py, on PAST data only (never touches dna_out/oos_lock.json):
  pipeline  the MA predictions scored on BTC 15m 2025-06..2026-05 give a verdict per prediction
  flip      flipping every predicted sign flips every verdict (Match <-> Mismatch, Weak same <-> Weak opposite) and the
            same-sign count becomes n - same
  lock      a lock is written once (a second lock refuses), verify finds no change, and a one-character edit to the lock
            changes its SHA-256
  embargo   score refuses a strategy whose period has not ended, unless --interim
usage: python oos_selftest.py"""
import sys, json, pathlib, tempfile, shutil, contextlib, io
import numpy as np
import oos as O, validate_real as V

ok = True
def expect(name, cond, info=''):
    global ok; ok &= bool(cond); print(f'{"PASS" if cond else "FAIL"}  {name}  {info}', flush=True)

out = O.HERE / 'dna_out'; pred = V.predictions('ma', out)
cfg = dict(start='2025-06-01', end='2026-05-31', window=500,
           predictions=[dict(trait=tr, metric=m, sign=int(sg), source=src) for (tr, m), (sg, src) in pred.items()])
frames = O.data('ma', cfg['start'], cfg['end']); t = O.score_one('ma', cfg, frames)
expect('pipeline: past BTC 15m scored, a verdict per prediction', len(t) == len(cfg['predictions']) and t.windows.iloc[0] >= 30
       and t.verdict.notna().all(), f"{t.windows.iloc[0]} windows | " + ', '.join(f'{r.trait}/{r.metric}: {r.verdict}' for r in t.itertuples()))
flip = dict(cfg, predictions=[dict(p, sign=-p['sign']) for p in cfg['predictions']]); tf = O.score_one('ma', flip, frames)
swap = {'Match': 'Mismatch', 'Mismatch': 'Match', 'Weak (same sign)': 'Weak (opposite sign)', 'Weak (opposite sign)': 'Weak (same sign)'}
(s1, n1, _), (s2, n2, _) = O.headline(t), O.headline(tf)
expect('flip: every verdict flips and the same-sign count becomes n - same', all(swap.get(a, a) == b for a, b in zip(t.verdict, tf.verdict))
       and n1 == n2 and s2 == n1 - s1, f'{s1}/{n1} -> {s2}/{n2}')

tmp = pathlib.Path(tempfile.mkdtemp())
try:
    for f in out.glob('dna_*_profile.csv'): shutil.copy(f, tmp)
    with contextlib.redirect_stdout(io.StringIO()): O.lock(tmp)
    try:
        with contextlib.redirect_stdout(io.StringIO()): O.lock(tmp)
        twice = True
    except SystemExit: twice = False
    with contextlib.redirect_stdout(io.StringIO()): L, changed = O.verify(tmp)
    txt = (tmp / O.LOCK).read_text(encoding='utf-8'); h0 = O.sha(txt.encode()); h1 = O.sha(txt.replace('"sign": 1', '"sign": -1', 1).encode())
    expect('lock: written once, verify clean, any edit changes the hash', not twice and not changed and h0 != h1
           and all(v['start'] >= '2027-01-01' for v in L['strategies'].values()))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): O.score(tmp, interim=False)
    expect('embargo: nothing is scored before its period ends', 'not scored' in buf.getvalue() and not (tmp / 'oos_score.md').exists())
finally: shutil.rmtree(tmp)
print('\nOOS SELFTEST', 'PASSED' if ok else 'FAILED'); raise SystemExit(0 if ok else 1)
