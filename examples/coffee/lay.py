"""Puts every face of the machine on its hand-laid sheet (atlas.py)."""
import math
from mathutils import Vector
from atlas import AT, SIZE
import layout as L, trimsheet
STUFF = dict(Body='steel', Dark='plastic', Metal='metal', Rubber='rubber', Beans='beans', Paper='paper', Coffee='paper', Sleeve='paper', Bezel='gloss')
DENSE = dict(steel=106, plastic=106, metal=130, beans=215, paper=200, rubber=90, gloss=60)
V = Vector
def spots(name):      # whole pictures: (patch, middle, right, up, width, height)
    X, Z = V((1, 0, 0)), V((0, 0, 1))
    if name.startswith('Cheek'):
        s = 1 if name.startswith('CheekR') else -1; at = lambda u, v: V((s * (L.W + .07), .42 + u, 1.55 + v)); R = V((0, s, 0))
        yield 'seam', at(0, -.93), R, Z, 5, .016
        yield 'logo', V((s * (L.W + .07), .42, 1.55)), R, Z, 1.1, .9
        for a, b in ((-.85, -1.14), (.85, -1.14), (.85, 1.72)): yield 'screw', V((s * (L.W + .07), .42 + s * a, 1.55 + b)), R, Z, .08, .08
    if name == 'Chassis': yield 'notice', V(L.NOTE), X, Z, *L.NOTE_SIZE
    if name == 'SpoutBadge': yield 'badge', V((0, -1.262 - .012, 1.945)), X, Z, .34, .10
    if name == 'BinFront':
        x, y, z = L.BIN; yield 'bin', V((x - .62, y, z + .03)), X, Z, .42, .13; yield 'pull', V((x + .60, y, z + .03)), X, Z, .36, .10
    if name == 'BackPanel':
        at = lambda u, v: V((-u, L.D1 + .022, 1.95 + v))
        yield 'plate', at(0, -.35), -X, Z, .8, .4
        for s in (-1, 1): yield 'vent', at(s * .42, .80), -X, Z, .6, .6
        for a in (-.82, .82):
            for b in (-1.22, 1.22): yield 'screw', at(a, b), -X, Z, .08, .08
def special(name, f):
    cup = V(L.CUP); c = f.calc_center_median() - cup
    if name == 'Coffee' and f.normal.z > .3: return 'coffee', [((l.vert.co.x - cup.x) / .44, (l.vert.co.y - cup.y) / .44) for l in f.loops]
    if name == 'Sleeve' and abs(f.normal.z) < .5 and f.normal.dot(V((c.x, c.y, 0))) > 0:      # half way round = once the name
        s = -1 if c.y > 0 else 1; return 'sleeve', [(math.atan2(s * (l.vert.co.x - cup.x), -s * (l.vert.co.y - cup.y)) / math.pi, (l.vert.co.z - cup.z - .2565) / .242) for l in f.loops]
def lay(parts): trimsheet.lay(parts, SIZE, AT, STUFF, DENSE, spots, special, 'edge', ('steel', 'plastic'), ('beans',))
