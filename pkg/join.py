#!/usr/bin/env python3
"""Puts the sources together, with Unix line ends (.ns) and Mac line ends (.f, for NTK):
NewtSol from src/, and each game package from plugins/ into games/."""
import glob, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def save(name, t):
    assert t.isascii() and '\r' not in t and '\t' not in t, name
    open(root + '/' + name + '.ns', 'w').write(t); open(root + '/' + name + '.f', 'w', newline='').write(t.replace('\n', '\r'))
read = lambda f: open(root + '/' + f).read().rstrip('\n') + '\n\n'
save('NewtSol', ''.join(read('src/%s.ns' % f) for f in 'views cards games engine'.split()))
os.makedirs(root + '/games', exist_ok=True)
for f in sorted(glob.glob(root + '/plugins/*.ns')):
    n = os.path.basename(f)[:-3]
    if n != 'register': save('games/NewtSol' + n, read('plugins/%s.ns' % n) + read('plugins/register.ns'))
