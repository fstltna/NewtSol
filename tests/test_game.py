"""Plays NewtSol on the simulated Newton.

    python3 tests/test_game.py [-p] [deals of each game] [-s folder for screenshots]

-p tests the compiled packages instead of the source."""
import os, random, sys, re
import newton
from newton import *
ROOT = os.path.dirname(HERE); args = sys.argv[1:]
PACKED = '-p' in args
if PACKED: newton.PKG = ROOT + '/NewtSol.pkg'; args.remove('-p')
SHOTS = None
if '-s' in args: i = args.index('-s'); SHOTS = args[i + 1]; del args[i:i + 2]
DEALS = int(args[0]) if args else 6

def install(n, name='NewtSolYukon'):
    """installs a game package, as the Newton would; gives back how to remove it"""
    # The Newton gives InstallScript only the part frame, gets a frame back and calls its removeScript later
    if PACKED:
        pk = newton.Package('%s/games/%s.pkg' % (ROOT, name), {}); part = pk.part; n.theirs = {id(v): v for v in pk.seen.values()}
    else:
        ip = n.ip; part = F(); old = dict(ip.fn)
        ip.fn['setpartframeslot'] = lambda k, v: part.__setitem__(k, v)
        src = open('%s/games/%s.ns' % (ROOT, name)).read()
        ip.g['installscript'] = ip.g['removescript'] = None
        holder = F(installscript=None, removescript=None)
        for e in Parser(src).program(): ip.ev(e, Env(), (holder, holder))
        part.update(holder)
        # what NTK puts around the two scripts
        rem = F(removescript=part[sym('removescript')]); n.ip.call(part[sym('installscript')], [part, rem])
        return lambda: n.ip.call(rem[sym('removescript')], [rem])
    assert set(part) >= {'installscript', 'devinstallscript', 'devremovescript', 'game'} and 'removescript' not in part, list(part)
    rem = n.ip.send(part, 'InstallScript', [part]); assert isinstance(rem, Frame) and rem.get(sym('gameid'))
    return lambda: n.ip.call(rem[sym('removescript')], [rem])

def left_behind(n):
    """anything in the Newton's memory that belongs to a removed package; the real one would ask for it back"""
    seen, found = set(), []
    def walk(v, path):
        if id(v) in seen or isinstance(v, Sym): return
        seen.add(id(v))
        if id(v) in getattr(n, 'theirs', {}) and v not in ('',): found.append(path)
        for k, x in (list(v.items()) if isinstance(v, Frame) else enumerate(v) if isinstance(v, Arr) else ()): walk(x, path + '.' + str(k))
    walk(n.base, 'app'); walk(n.globals, 'globals'); return found

def state(n): return n.v('gS')
def piles(n): return [list(p) for p in state(n)[sym('piles')]]
def snap(n): s = state(n); return piles(n), s[sym('score')], list(s[sym('numbers')]), s[sym('moves')]
def call(n, m, *a): return n.ip.send(n.base, m, list(a))
def check(n):
    cards = sorted(c % 64 for p in piles(n) for c in p); assert cards == sorted(state(n)[sym('deck')]), 'cards went missing'
    assert len(cards) == 104 or cards == list(range(52))
    assert state(n)[sym('score')] >= 0
    if n.live:      # what was drawn bit by bit must equal the whole board drawn anew
        sel = n.live.copy(); assert sel.tobytes() == n.paint().tobytes(), 'the board is not drawn right'
def pick(n, name):
    """chooses a game from the list, turning the page if needed; gives back all its lines"""
    n.click('Games'); slip = n.slips[-1]; rows = []
    page = lambda: [n.ip.get(k, sym('text')) for k in slip[sym('kids')] if n.ip.lookup(k, sym('row'), False)[1]]
    for _ in range(3):
        rows += page()
        at = [i for i, x in enumerate(page()) if x.startswith(name)]
        if at: n.row(at[0]); assert not n.slips; return rows
        n.click('More', slip)
    raise AssertionError(name + ' is not in the list')
def new(n, item='New'): n.click('New'); n.pick(item); check(n)

def play(n, rng, limit=160):
    """follows the hints, now and then something else; returns whether it won"""
    trail = [snap(n)]; seen = 0
    for _ in range(limit):
        if state(n)[sym('over')]: break
        m = call(n, 'FindMove', None); deal = n.ip.send(n.v('gGame'), 'CanDeal', [])
        if not m and not deal: n.click('Hint'); assert 'No more' in n.v('gMessage'), n.v('gMessage'); break
        before = snap(n); w = m[sym('worth')] if m else 0
        if m and (w > 10 or not deal) and (w > 10 or rng.random() < .8):
            p, i, t = (m[sym(k)] for k in ('from', 'i', 'dest')); a = n.center(p, i)
            q = n.v('gPiles')[t]; b = q[sym('px')] + 12, q[sym('py')] + 9
            how = rng.randrange(3)
            if n.ip.send(n.v('gGame'), 'TapPlays', [p, i]): n.stroke(a)
            elif how == 0: n.stroke(a, (a[0] + 9, a[1] + 9), b, b)       # drag
            elif how == 1: n.stroke(a); check(n); n.stroke(b)            # tap, tap
            else: n.stroke(a); n.stroke(a)                               # tap twice
            assert snap(n) != before, 'the hinted move did nothing'
        elif deal:
            q = n.v('gPiles')[call(n, 'Find', sym('stock'))]; n.stroke((q[sym('px')] + 20, q[sym('py')] + 20)); assert snap(n) != before
        else: n.click('Collect') if rng.random() < .3 and 'Collect' in n.buttons() else None; break
        check(n); trail.append(snap(n))
        r = rng.random()
        if r < .06: n.click('Hint'); check(n)
        elif r < .1 and not state(n)[sym('over')]:
            n.click('Undo'); check(n); trail.pop(); assert snap(n) == trail[-1], 'undo differs'
        elif r < .13:                                                    # scribbles must be harmless
            for _ in range(4): n.stroke((rng.randrange(310), rng.randrange(380)), (rng.randrange(310), rng.randrange(380))); check(n)
            trail = [snap(n)] if snap(n) != trail[-1] else trail
    won = bool(n.ip.send(n.v('gGame'), 'Won', [])); assert won == bool(state(n)[sym('over')])
    if not won:
        while state(n)[sym('undo')]:
            n.click('Undo')
        first = state(n); assert first[sym('score')] == 0 and first[sym('moves')] == 0, 'undo to the start: score %r' % first[sym('score')]
        assert not any(first[sym('numbers')]); check(n)
    n.run(1000)
    if won: assert len(n.slips) == 1; n.click('OK', n.slips[0])
    return won

def install_all(n):
    for g in ADDED: install(n, 'NewtSol' + g.replace(' ', ''))
ADDED = ['Yukon', 'Spider', 'Pyramid', 'Aces Up', 'Scorpion']
rng = random.Random(5); GAMES = ['Klondike', 'FreeCell', 'Golf', 'TriPeaks'] + ADDED
OPTS = {'Klondike': ['Draw 1', 'Draw 3'], 'Golf': ['No', 'King'], 'Spider': ['1', '1', '2', '4'], 'Pyramid': ['3', 'Once'],
        'FreeCell': ['FreeCell', 'Baker'], 'Yukon': ['Yukon', 'Russian']}
SIZE = {'Klondike': [24, 0, 0, 0, 0, 0] + list(range(1, 8)), 'FreeCell': [0] * 8 + [7] * 4 + [6] * 4,
        'Golf': [5] * 7 + [16, 1], 'TriPeaks': [1] * 28 + [23, 1], 'Yukon': [1, 6, 7, 8, 9, 10, 11] + [0] * 4,
        'Spider': [50] + [0] * 8 + [6] * 4 + [5] * 6, 'Pyramid': [1] * 28 + [24, 0, 0],
        'Aces Up': [48, 1, 1, 1, 1, 0], 'Scorpion': [3, 0, 0, 0, 0] + [7] * 7}
for size in ((320, 434), (434, 320), (480, 276)):
    n = Newton(*size); install_all(n)
    for g in GAMES:
        pick(n, g); assert [len(p) for p in piles(n)] == SIZE[g], (g, [len(p) for p in piles(n)])
        b = n.gbox(n.v('views')[sym('board')]); W, H = b[sym('right')] - b[sym('left')], b[sym('bottom')] - b[sym('top')]
        for q in n.v('gPiles'):
            x, y = q[sym('px')], q[sym('py')]; assert x >= 1 and y >= 1 and x + n.v('gCw') <= W - 1 and y + n.v('gCh') <= H - 1, (g, size, x, y)
        # no two piles touch unless one covers the other
        spots = [(q[sym('px')], q[sym('py')], q.get(sym('kind'))) for q in n.v('gPiles')]
        if g not in ('TriPeaks', 'Pyramid'):
            for i, a in enumerate(spots):
                for c in spots[:i]: assert abs(a[0] - c[0]) >= n.v('gCw') or abs(a[1] - c[1]) >= n.v('gCh'), (g, size, a, c)
        check(n)
print('layouts right')

wins = {}
for g in GAMES:
    n = Newton(seed=rng.randrange(9999)); install_all(n); pick(n, g); n.paint(); wins[g] = 0
    for d in range(DEALS):
        new(n) if d else None
        if d and g in OPTS: new(n, 'New: ' + OPTS[g][d % len(OPTS[g])])
        n.live = None if d > 1 else n.paint()                            # comparing pictures is slow, so not always
        if n.live is None and hasattr(n, 'cv'): del n.cv
        wins[g] += play(n, rng)
    deck = list(state(n)[sym('deck')]); new(n, 'Same'); assert list(state(n)[sym('deck')]) == deck
    s = n.v('gStats').get(sym(g.lower().replace(' ', ''))); assert (s[sym('won')] if s else 0) == wins[g], (s, wins)
print('robot wins of', DEALS, wins)

# a nearly finished Klondike: collect, win, statistics
n = Newton(seed=3); s = state(n)
def lay(n, **p):
    q = state(n)[sym('piles')]
    for i in range(len(q)): q[i][:] = p.get('p%d' % i, [])
up = lambda s, a, b: [64 + s * 13 + r for r in range(a, b)]
lay(n, p2=up(0, 0, 12), p3=up(1, 0, 13), p4=up(2, 0, 13), p5=up(3, 0, 12), p6=[3 * 13 + 12] + up(0, 12, 13))
n.click('Collect'); check(n); assert state(n)[sym('over')] and n.v('gMessage') == 'You won!'
n.run(1000); t = n.ip.get(n.slips[0][sym('kids')][1], sym('text')); assert 'Won 1 of 1' in t and '1 move' in t, t
n.click('OK', n.slips[0]); n.click('Undo'); assert 'won' in n.v('gMessage'); n.click('Hint')
new(n); assert n.v('gStats')[sym('klondike')][sym('played')] == 1
# rules worth checking one by one
new(n); lay(n, p0=[1, 2, 3], p6=up(0, 12, 13), p7=[5] + up(1, 11, 12), p8=up(0, 11, 12), p9=up(3, 0, 1), p1=up(2, 5, 6), p10=[], p11=up(2, 10, 11))
ok = lambda a, i, b: bool(n.ip.send(n.v('gGame'), 'CanDrop', [a, i, b]))
assert ok(7, 1, 6) and not ok(8, 0, 6) and ok(6, 0, 10) and not ok(7, 1, 10) and ok(9, 0, 2) and not ok(1, 0, 2) and ok(11, 0, 7)
call(n, 'MoveCards', 7, 1, 6); assert piles(n)[7] == [5 + 64] and state(n)[sym('score')] == 5
assert ok(6, 1, 10) == False and bool(n.ip.send(n.v('gGame'), 'CanPick', [6, 0]))
pick(n, 'FreeCell'); lay(n, p8=up(0, 5, 6) + up(1, 4, 5) + up(0, 3, 4) + up(1, 2, 3), p9=up(1, 6, 7), p10=[64 + 40], p11=[64 + 41], p12=[64 + 42], p13=[64 + 43], p14=[64 + 44], p15=[64 + 45], p0=[64 + 30], p1=[64 + 31])
mr = lambda a, b: n.ip.send(n.v('gGame'), 'MaxRun', [a, b])
assert mr(8, 9) == 3 and not ok(8, 0, 9) and ok(8, 3, 2); state(n)[sym('piles')][1][:] = []; assert mr(8, 9) == 4 and ok(8, 0, 9)
state(n)[sym('piles')][15][:] = []; assert mr(8, 9) == 8 and mr(8, 15) == 4
pick(n, 'Golf'); new(n, 'New: No'); lay(n, p0=up(0, 12, 13), p1=up(1, 1, 2), p2=up(1, 11, 12), p8=up(2, 0, 1)); assert not ok(0, 0, 8) and ok(1, 0, 8)
pick(n, 'Klondike'); install(n, 'NewtSolSpider'); pick(n, 'Spider')
for o, k in (('1', 1), ('2', 2), ('4', 4)): new(n, 'New: ' + o); assert len({c // 13 for c in state(n)[sym('deck')]}) == k
down = lambda s, a, b: [64 + s * 13 + r for r in range(a, b, -1)]
full = {'p%d' % i: [64 + 12] for i in range(9, 19)}
lay(n, **{**full, 'p0': [5] * 20, 'p9': [7] + down(2, 12, 0), 'p10': down(2, 0, -1), 'p11': down(1, 8, 6) + down(2, 6, 4)})
can = lambda p, i: bool(n.ip.send(n.v('gGame'), 'CanPick', [p, i]))
assert 'Collect' not in n.buttons(); assert can(11, 2) and can(11, 3) and not can(11, 1) and not can(9, 0) and ok(11, 2, 10) == False and ok(10, 0, 9)
q = n.center(10, 0); n.stroke(q); n.stroke(q); assert len(piles(n)[1]) == 13 and piles(n)[9] == [7 + 64] and state(n)[sym('score')] == 100
z = n.v('gPiles')[0]; z = z[sym('px')] + 9, z[sym('py')] + 9; was = snap(n)
n.stroke(z); assert snap(n) == was and 'Fill' in n.v('gMessage'), n.v('gMessage')
n.click('Undo'); assert piles(n)[1] == [] and len(piles(n)[9]) == 13 and state(n)[sym('score')] == 0
n.stroke(z); assert len(piles(n)[0]) == 10 and all(p[-1] == 69 for p in piles(n)[9:]); n.click('Undo'); assert len(piles(n)[0]) == 20
# the last suit home wins
lay(n, **{'p%d' % i: down(2, 12, -1) for i in range(1, 8)}, p9=down(2, 12, 0), p10=down(2, 0, -1)); q = n.center(10, 0); n.stroke(q); n.stroke(q)
assert state(n)[sym('over')] and state(n)[sym('score')] >= 590, state(n)[sym('score')]; n.run(1000); n.click('OK', n.slips[0])
install(n, 'NewtSolPyramid'); pick(n, 'Pyramid'); r = lambda x, s=0: [64 + s * 13 + x - 1]
lay(n, p0=r(5), p1=r(8), p3=r(13), p4=r(6), p5=r(7), p28=[1, 2], p29=r(9) + r(7)); tap = lambda p: n.stroke(n.center(p, 0))
assert not ok(0, 0, 1) and ok(4, 0, 5) and ok(4, 0, 29) and not ok(4, 0, 3) and not ok(3, 0, 4) and ok(3, 0, 30) and not ok(4, 0, 30)
n.click('Hint'); assert n.v('gMessage') == 'Remove the king of clubs.', n.v('gMessage')
tap(3); assert piles(n)[3] == [] and piles(n)[30] == r(13)                      # a king with one tap
n.click('Hint'); assert n.v('gMessage').startswith('Pair the 6 of clubs with the 7'), n.v('gMessage')
tap(4); tap(5); assert piles(n)[4] == piles(n)[5] == [] and len(piles(n)[30]) == 3 and piles(n)[29] == r(9) + r(7)   # tap, tap
n.click('Undo'); assert piles(n)[4] == r(6) and piles(n)[5] == r(7) and len(piles(n)[30]) == 1
a = n.center(4, 0); b = n.center(29, 1); n.stroke(a, (a[0] + 9, a[1]), b, b); assert piles(n)[29] == r(9) and piles(n)[4] == []        # drag
lay(n, p0=r(4), p28=[], p29=r(9)); n.stroke(n.center(0, 0)); n.stroke(n.center(0, 0)); assert state(n)[sym('over')]; n.run(1000); n.click('OK', n.slips[0])
assert n.v('gStats')[sym('pyramid')][sym('best')] == 0
new(n, 'New: 3'); z = n.v('gPiles')[28]; z = z[sym('px')] + 9, z[sym('py')] + 9
for k in range(24 * 3 + 2): n.stroke(z)
assert piles(n)[28] == [] and len(piles(n)[29]) == 24; was = snap(n); n.stroke(z); assert snap(n) == was and 'used up' in n.v('gMessage')
install(n, 'NewtSolAcesUp'); pick(n, 'Aces Up')
lay(n, p0=[4] * 8, p1=r(5), p2=r(9, 1) + r(9), p3=r(1), p4=r(13, 2)); w = [n.center(p, len(piles(n)[p]) - 1) for p in range(5)]
assert ok(1, 0, 5) and ok(2, 1, 5) and not ok(3, 0, 5) and not ok(4, 0, 5) and not ok(1, 0, 3)
n.click('Hint'); assert n.v('gMessage').startswith('Discard the'), n.v('gMessage')
n.stroke(w[1]); assert piles(n)[1] == [] and piles(n)[5] == r(5)                 # the only card of a column, with one tap
assert ok(2, 1, 1); n.stroke(w[2]); assert piles(n)[2] == r(9, 1); n.stroke(w[4]); n.stroke(w[1]); assert piles(n)[1] == r(13, 2)
n.stroke(w[0]); assert len(piles(n)[0]) == 4 and [p[-1] for p in piles(n)[1:5]] == [68] * 4
lay(n, p1=r(1), p2=r(1, 1), p3=r(1, 2), p4=r(1, 3) + r(2), p5=[7] * 47); n.stroke(n.center(4, 1)); assert state(n)[sym('over')]
n.run(1000); n.click('OK', n.slips[0]); assert n.v('gStats')[sym('acesup')][sym('best')] == 4
install(n, 'NewtSolScorpion'); pick(n, 'Scorpion')
lay(n, p0=[4, 5, 6], p5=r(9, 3), p6=[1] + r(8, 3) + r(2), p7=r(8, 1), p8=down(1, 12, 0), p9=r(1, 1), p10=r(13))
assert ok(6, 1, 5) and not ok(7, 0, 5) and not ok(6, 0, 5); call(n, 'MoveCards', 6, 1, 5); assert piles(n)[5] == r(9, 3) + r(8, 3) + r(2) and piles(n)[6] == [65]
call(n, 'MoveCards', 9, 0, 8); assert len(piles(n)[1]) == 13 and piles(n)[8] == [] and ok(10, 0, 8) and not ok(7, 0, 8)
call(n, 'Tapped', F(p=0, i=0)); assert piles(n)[0] == [] and [piles(n)[p][-1] for p in (5, 6, 7)] == [70, 69, 68]
lay(n, **{'p%d' % i: down(i, 12, -1) for i in range(1, 4)}, p5=down(0, 12, 0), p6=r(1)); call(n, 'MoveCards', 6, 0, 5); assert state(n)[sym('over')]
n.run(1000); n.click('OK', n.slips[0])
install(n)
for g, o, a in (('FreeCell', 'Baker', 8), ('Yukon', 'Russian', 0)):             # the same-suit variants
    pick(n, g); new(n, 'New: ' + g); e = {'p%d' % a: r(6), 'p%d' % (a + 1): r(5, 1), 'p%d' % (a + 2): r(5)}
    lay(n, **e); assert ok(a + 1, 0, a) and not ok(a + 2, 0, a)
    new(n, 'New: ' + o); lay(n, **e); assert ok(a + 2, 0, a) and not ok(a + 1, 0, a)
b = call(n, 'Layout')[sym('btns')]; assert all(y[sym('left')] - x[sym('right')] >= 7 for x, y in zip(b, b[1:])) and b[5][sym('right')] <= 293 and b[0][sym('left')] >= 28
pick(n, 'Klondike'); print('rules right')

# saving, coming back, and game packages coming and going
prefs = F(); n = Newton(prefs=prefs); gone = install(n); pick(n, 'Yukon'); play(n, random.Random(1), 6)
m = call(n, 'FindMove', True); call(n, 'MoveCards', m[sym('from')], m[sym('i')], m[sym('dest')]); was = snap(n)
assert any('Game waiting' in r for r in pick(n, 'Klondike')); pick(n, 'Yukon'); assert snap(n) == was
n.close(n.base); assert n.v('gGame') is None and n.v('gPiles') is None
n2 = Newton(prefs=prefs); assert state(n2)[sym('id')] == 'klondike', 'opens without the missing package'
gone = install(n2); rows = pick(n2, 'Yukon'); assert snap(n2) == was and any(r.startswith('Yukon') for r in rows)
n2.click('Undo'); n2.click('Hint'); assert left_behind(n2) or not PACKED
n2.click('Games'); gone(); assert not left_behind(n2), left_behind(n2); assert not n2.slips and state(n2)[sym('id')] == 'klondike' and n2.v('gGame')[P][sym('id')] == 'klondike'
n2.click('Games'); assert not any(n2.ip.get(k, sym('text')).startswith('Yukon') for k in n2.slips[0][sym('kids')] if n2.ip.lookup(k, sym('row'), False)[1])
n2.click('Cancel', n2.slips[0]); gone2 = install(n2); pick(n2, 'Yukon'); n2.click('New'); n2.popup = None; n2.close(n2.base); gone2(); assert not left_behind(n2), left_behind(n2)
n3 = Newton(prefs=F(states='rubbish'), seed=2); check(n3)
if PACKED: assert not getattr(n.ip, 'noframe', 0)
print('saving and packages right')

# the windows
n = Newton(); info = next(k for k in n.base[sym('kids')] if n.ip.lookup(k, sym('DoInfoHelp'), False)[1])
n.ip.send(info, 'DoInfoHelp', []); n.click('Next', n.slips[0]); n.click('OK', n.slips[0]); assert not n.slips
install_all(n)
squash = lambda t: ' '.join(t.split())
for g in GAMES:                                                          # each game's own rules, all of them
    pick(n, g); n.click('Rules'); s = n.slips[0]; full = ''; pages = 0
    assert n.ip.get(s[sym('kids')][0], sym('text')) == g + ' rules'
    while n.slips:
        t = n.ip.get(s[sym('kids')][1], sym('text')); full += ' ' + t; pages += 1
        assert sum(len(l) // 44 + 1 for l in t.replace('\r', '\n').split('\n')) <= 13, (g, t)
        n.click('Next' if any(n.ip.get(k, sym('text')) == 'Next' for k in s[sym('kids')]) else 'OK', s)
    assert squash(full) == squash(n.v('gGame')[P][sym('help')]), g
    print(' ', g, pages, 'page(s) of rules')
n.ip.send(info, 'DoInfoAbout', []); n.click('OK', n.slips[0]); assert not n.slips
n = Newton(); install(n); n.click('Games')
try: n.kid(n.slips[0], 'More')
except AssertionError: pass
else: raise AssertionError('More shows with one page of games')
n.click('Cancel', n.slips[0])
# with nine more games there is a second page
reg = n.globals.setdefault(sym('NewtSolGames:fstltna'), F())
for i in range(9): reg[sym('extra%d' % i)] = Frame({**n.ip.get(n.v('gGame'), P), sym('id'): sym('extra%d' % i), sym('name'): 'Extra %d' % i})
n.click('Games'); n.click('More', n.slips[0]); n.row(1); assert n.v('gGame')[P][sym('name')] == 'Extra 4', n.v('gGame')[P][sym('name')]

if SHOTS:
    os.makedirs(SHOTS, exist_ok=True)
    for size, tag in (((320, 434), ''), ((434, 320), '-wide')):
        n = Newton(*size, seed=11); install_all(n)
        for g in GAMES:
            pick(n, g); r = random.Random(4)
            for _ in range(14):
                m = call(n, 'FindMove', None); deal = n.ip.send(n.v('gGame'), 'CanDeal', [])
                if m and (m[sym('worth')] > 10 or not deal): call(n, 'MoveCards', m[sym('from')], m[sym('i')], m[sym('dest')])
                elif deal: call(n, 'Tapped', F(p=call(n, 'Find', sym('stock')), i=0))
            n.click('Hint'); n.shot('%s/%s%s.png' % (SHOTS, g, tag))
        n.click('Games'); n.shot('%s/list%s.png' % (SHOTS, tag)); n.click('Cancel', n.slips[0])
        n.ip.send(next(k for k in n.base[sym('kids')] if n.ip.lookup(k, sym('DoInfoHelp'), False)[1]), 'DoInfoHelp', []); n.shot('%s/help%s.png' % (SHOTS, tag)); n.click('Rules'); n.shot('%s/rules%s.png' % (SHOTS, tag))
print('all passed')
