"""Self-test for fingerprint.py on the library's own 15m template and seed count (as fingerprints.csv is built):
  clone      MA 20/80 and MA 22/88 (similarity without periodicity, as in the library) (near-identical code paths, same bet) must be more similar to each other than to RSI2
  length     a fast MA leans on short trends, a slow MA on long ones (the axis the first version lacked)
  opposite   a trend follower (MA) and a mean reverter (RSI2) must sit on opposite sides of the trend-persistence trait
usage: python fingerprint_selftest.py"""
import pandas as pd
import fingerprint as F, dna
from testcases import ma

ok = True
def expect(name, cond, info=''):
    global ok; ok &= bool(cond); print(f'{"PASS" if cond else "FAIL"}  {name}  {info}', flush=True)
S = {'ma 20/80': lambda df, delay=0: ma(df, delay), 'ma 22/88': lambda df, delay=0: ma(df, delay, fast=22, slow=88),
     'rsi2': dna.rsi2}
lib = pd.DataFrame([F.fingerprint(f, '15m', n) for n, f in S.items()]); sim = F.similarity(lib)
z = lib.set_index('strategy')['z trend persistence']
expect('clone: MA 20/80 ~ MA 22/88 more than either ~ RSI2', sim.loc['ma 20/80', 'ma 22/88'] > max(sim.loc['ma 20/80', 'rsi2'], sim.loc['ma 22/88', 'rsi2'])
       and sim.loc['ma 20/80', 'ma 22/88'] >= 0.9, f"{sim.loc['ma 20/80', 'ma 22/88']:+.2f} vs {sim.loc['ma 20/80', 'rsi2']:+.2f}")
expect('opposite bets: MA 20/80 vs RSI2 similarity below zero', sim.loc['ma 20/80', 'rsi2'] < 0, f"{sim.loc['ma 20/80', 'rsi2']:+.2f}")
expect('opposite: trend follower gains on trend persistence, mean reverter loses', z['ma 20/80'] > 2 and z['rsi2'] < -2,
       f"MA {z['ma 20/80']:+.1f}, RSI2 {z['rsi2']:+.1f}")
fast, slow = (F.fingerprint(lambda df, delay=0, f=f: ma(df, delay, fast=f, slow=4 * f), '15m', n) for f, n in ((10, 'ma 10/40'), (40, 'ma 40/160')))
expect('trend length: a fast MA leans on short trends, a slow MA on long ones', fast['z short trends'] > fast['z long trends']
       and slow['z long trends'] > slow['z short trends'] and fast['z short trends'] > slow['z short trends'] + 2,
       f"10/40 short {fast['z short trends']:+.1f} long {fast['z long trends']:+.1f} | 40/160 short {slow['z short trends']:+.1f} long {slow['z long trends']:+.1f}")
print('\nFINGERPRINT SELFTEST', 'PASSED' if ok else 'FAILED'); raise SystemExit(0 if ok else 1)
