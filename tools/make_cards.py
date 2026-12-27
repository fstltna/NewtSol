"""Draws the ranks and suits on the cards and writes src/cards.ns.

    python3 tools/make_cards.py [preview.png]

Black suits are solid.  Red suits are light with a dark outline, and their
ranks are gray, so the two colors stay apart on a gray screen."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 16
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s-Bold.ttf'

def rank(t, ink):
    """12 x 12"""
    im = Image.new('L', (12 * S, 12 * S), 0)
    f = ImageFont.truetype(FONT % ('Condensed' if t == '10' else ''), (13 if t == '10' else 14) * S)
    l, tp, r, b = f.getbbox(t); g = Image.new('L', (r - l, b - tp), 0)
    ImageDraw.Draw(g).text((-l, -tp), t, font=f, fill=255)
    w = min(g.width, 12 * S if t == '10' else 11 * S); g = g.resize((w, 11 * S))
    im.paste(g, (0, 0))
    return im.resize((12, 12), Image.BOX).point(lambda v: round(v / 255 * ink))

def shape(d, s, w, h, inset, fill):
    """one suit, w x h, drawn `inset` smaller all round"""
    k = lambda x, y: (inset + x * (w - 2 * inset), inset + y * (h - 2 * inset))
    P = lambda *q: d.polygon([k(*a) for a in q], fill=fill)
    O = lambda x, y, r: d.ellipse([*k(x - r, y - r), *k(x + r, y + r)], fill=fill)
    if s == 1: P((.5, 0), (.92, .5), (.5, 1), (.08, .5))
    if s == 3: O(.27, .29, .27); O(.73, .29, .27); P((.045, .43), (.5, .32), (.955, .43), (.5, 1))
    if s == 2: O(.26, .55, .26); O(.74, .55, .26); P((.04, .43), (.5, 0), (.96, .43), (.5, .7)); P((.5, .5), (.7, 1), (.3, 1))
    if s == 0: O(.5, .24, .24); O(.24, .59, .24); O(.76, .59, .24); P((.5, .3), (.7, 1), (.3, 1)); P((.35, .4), (.65, .4), (.65, .65), (.35, .65))

def suit(s, w, h, line):
    im = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(im)
    shape(d, s, w * S, h * S, 0, 255)
    if s % 2: shape(d, s, w * S, h * S, line * S, 60)
    return im.resize((w, h), Image.BOX).point(lambda v: round(v / 255 * 15))

pics, names = [], []
for ink in (15, 9):
    for t in 'A 2 3 4 5 6 7 8 9 10 J Q K'.split(): pics.append(rank(t, ink)); names.append(t)
for s in range(4): pics.append(suit(s, 10, 11, 1.6)); names.append('small ' + 'club diamond spade heart'.split()[s])
for s in range(4): pics.append(suit(s, 20, 22, 2.2)); names.append('large ' + 'club diamond spade heart'.split()[s])

out = '// The ranks and suits on the cards, made by tools/make_cards.py\n\n'
for i, im in enumerate(pics):
    w, h = im.size; rb = (w + 1) // 2 + 3 & ~3
    b = bytes([0, 0, 0, 0, 0, rb, 0, 0, 0, 0, 0, 0, 0, h, 0, w])
    for y in range(h):
        r = [im.getpixel((x, y)) for x in range(w)] + [0] * (rb * 2 - w)
        b += bytes(r[x] << 4 | r[x + 1] for x in range(0, rb * 2, 2))
    x = b.hex().upper(); hexs = '\n'.join('        "%s"' % x[j:j + 80] for j in range(0, len(x), 80))
    out += "DefConst('kSlPic%d, {      // %s\n    bounds: {left: 0, top: 0, right: %d, bottom: %d},\n    colorData: {bitdepth: 4, cbits: MakeBinaryFromHex(\n%s, 'cbits)}});\n" % (i, names[i], w, h, hexs)
row = lambda a, n: '[' + ', '.join('kSlPic%d' % (a + i) for i in range(n)) + ']'
out += "\n// by color (0 black, 1 red), then rank - 1\nDefConst('kSlRankPics, [%s,\n    %s]);\n" % (row(0, 13), row(13, 13))
out += "// by suit: 0 clubs, 1 diamonds, 2 spades, 3 hearts\nDefConst('kSlSmallPics, %s);\nDefConst('kSlBigPics, %s);\n" % (row(26, 4), row(30, 4))
open(root + '/src/cards.ns', 'w').write(out)
if len(sys.argv) > 1:
    v = Image.new('L', (13 * 14, 52), 255)
    for i, im in enumerate(pics):
        x, y = (i % 13 * 14, i // 13 * 13) if i < 26 else ((i - 26) * 22, 27)
        v.paste(im.point(lambda q: 255 - q * 17), (x, y))
    v.resize((v.width * 5, v.height * 5), Image.NEAREST).save(sys.argv[1])
