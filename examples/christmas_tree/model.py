"""blender -b --factory-startup -P model.py -- OUT real|solid [--no-bake]"""
import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
import bmesh
from mathutils import Matrix, Vector
from loops import *
from plants import UP, along, fir, spots, tiers
import layout as L
args = sys.argv[sys.argv.index('--') + 1:]
OUT, REAL = args[0], 'solid' not in args
f = Forge('tree', OUT)

# ---- the tree, and where things can hang: (point, which way is out)
if REAL:
    boughs = fir(f, L.FOOT, L.TOP, L.RADIUS, L.CROWN)
    ends = [along(b, .97) for b in boughs[:-14]]
else:
    f.lathe('Trunk', 'Bark', (0, 0), [(0, L.FOOT[2]), (.24, L.FOOT[2]), (.21, .8), (.2, 1.8), (0, 1.8)], 14)
    skirts = tiers(f, 'Tiers', 'Needles', (0, 0, 1.25), L.TOP, L.RADIUS)
    boughs, ends = [], [p - Vector((p.x, p.y, 0)).normalized() * .07 for _, tips in skirts for p in tips]

# ---- baubles: a ball, a ribbed cap, a wire ring and a hook that goes into the branch
low = sorted(ends, key=lambda p: p.z)
used = []
for group, r, count in L.BAUBLES if REAL else [(g, r * 1.12, c // 3 + 2) for g, r, c in L.BAUBLES]:
    drop = r + .15
    free = [p for p in low if all((p - UP * drop - q).length > r + s + .08 for q, s in used) and p.z > 1.1 + r]
    free = [p for p in free if p.z < (4.6 if REAL and r > .2 else 9 if REAL else 6.1 if r < .2 else 5)]      # big ones low, none where the tree is thin
    first = None
    for at, _ in spots(free, r, count, boughs, drop, 5.5 if REAL else 2.4, seed=len(used) + 2):
        used.append((at - UP * drop, r))
        if first:
            for o in parts:
                f.copy(o, at - first)
            continue
        first, c = at.copy(), at - UP * drop
        ball = [(r * math.sin(math.pi * k / 9), c.z - r * math.cos(math.pi * k / 9)) for k in range(9)] + [(0, c.z + r)]
        ball[0] = (0, c.z - r)
        parts = [f.lathe('Ball' + group, group, (c.x, c.y), ball, 14 if REAL else 18),
                 f.lathe('Cap' + group, 'Metal', (c.x, c.y), [(0, c.z + r - .03), (r * .30, c.z + r - .03), (r * .31, c.z + r + .035), (r * .24, c.z + r + .05), (0, c.z + r + .05)], 8),
                 tube(f, 'Hook' + group, 'Metal', [(c.x, c.y, c.z + r + .03), (c.x + .025, c.y, c.z + r + .07), (c.x, c.y, c.z + r + .11), (at.x, at.y, at.z + .004)], .009, 4, 1)]

# ---- lights
if REAL:      # a wire that winds down from branch to branch, a bulb at every branch it lies on
    path, turns = [], 6.5
    for i in range(104):
        t = i / 103
        a, z = t * turns * 2 * math.pi, L.TOP - 1.0 - (L.TOP - 1.0 - L.CROWN - .75) * t ** .8
        way = Vector((math.cos(a), math.sin(a), 0))
        b = min(boughs, key=lambda b: abs(along(b, .8).z - z) * 1.4 + (Vector((along(b, .8).x, along(b, .8).y, 0)).normalized() - way).length * 1.2)
        p = along(b, .80) + UP * .02
        if not path or .12 < (p - path[-1]).length < 1.1:      # a longer jump would cut straight through the air
            path.append(p)
    wire = tube(f, 'Wire', 'Wire', path, .014, 4, 2)
    for p in path[::1]:
        out = (Vector((p.x, p.y, 0)).normalized() + UP * .9).normalized()
        m = Matrix.Translation(p) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for name, group, prof in (('Socket', 'Wire', [(0, -.01), (.022, -.01), (.024, .05), (0, .05)]), ('Bulb', 'Led', [(0, .04), (.024, .04), (.034, .075), (.026, .115), (0, .14)])):
            o = f.lathe(name, group, (0, 0), prof, 6)
            o.data.transform(m)
            o['round'] = 1
else:         # big bulbs sunk a third into the slope of every tier
    for i, (z, tips) in enumerate(skirts):
        for k in range(len(tips) if i < 4 else 5):
            a = math.atan2(tips[0].y, tips[0].x) + 2 * math.pi * (k + .5) / (len(tips) if i < 4 else 5)
            way = Vector((math.cos(a), math.sin(a), 0))
            tree = next(o for o in f.parts if o.name == 'Tiers')
            hit, at, n, _ = tree.ray_cast(way * 6 + UP * (z + .50), -way)
            f.lathe('Bulb', 'Led', (at.x + n.x * .03, at.y + n.y * .03), [(.075 * math.sin(math.pi * q / 6), at.z + n.z * .03 - .075 * math.cos(math.pi * q / 6)) for q in range(7)], 10)

# ---- star: one faceted solid on a short sleeve over the tip
z, s = L.STAR
bm = bmesh.new()
rim = [bm.verts.new((math.sin(math.pi * k / 5) * (s if k % 2 == 0 else s * .42), 0, z + math.cos(math.pi * k / 5) * (s if k % 2 == 0 else s * .42))) for k in range(10)]
for y in (-.13, .13):
    mid = bm.verts.new((0, y, z))
    for k in range(10):
        bm.faces.new((rim[k], rim[(k + 1) % 10], mid))
f.finish(bm, 'Star', 'Gold', .012)
f.lathe('Sleeve', 'Metal', (0, 0), [(0, L.TOP - .34), (.075, L.TOP - .34), (.055, L.TOP + .02), (0, L.TOP + .02)], 14)

# ---- stand: a bowl, four bent legs under it, three screws that hold the trunk
f.lathe('Bowl', 'Stand', (0, 0), [(0, .22), (.30, .22), (.40, .27), (.44, .38), (.45, .66), (.475, .69), (.47, .72), (.43, .72), (.41, .66), (.39, .40), (0, .36)], 36)
leg = bar(f, 'Leg', 'Stand', [(.20, 0, .25), (.62, 0, .25), (.98, 0, .035)], .05, .12, 4, 10)
pad = f.lathe('Pad', 'Stand', (.98, 0), [(0, 0), (.085, 0), (.09, .02), (.08, .05), (0, .055)], 18)
for k in range(1, 4):
    for o in (leg, pad):
        c = f.copy(o)
        c.matrix_world = Matrix.Rotation(math.pi / 2 * k, 4, 'Z')
for o in (leg, pad):
    o.data.transform(Matrix.Rotation(math.radians(45), 4, 'Z'))
for k in range(3):
    a = 2 * math.pi * k / 3 + .5
    w = Vector((math.cos(a), math.sin(a), 0))
    tube(f, 'Screw', 'Metal', [w * .16 + UP * .58, w * .4 + UP * .58, w * .58 + UP * .58], .02, 8, 1)
    plate(f, 'Wing', 'Metal', frame(w * .57 + UP * .58, UP.cross(w), UP), .13, .07, .03, -.012, .012, .006)

# ---- presents: box, lid, ribbon both ways, bow
for i, (x, y, w, d, h, turn, paper) in enumerate(L.GIFTS):
    m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(turn, 4, 'Z')
    new = [f.box('Box' + paper, 'Paper' + paper, (-w / 2, w / 2), (-d / 2, d / 2), (0, h * .8), .02),
           f.box('Lid' + paper, 'Paper' + paper, (-w / 2 - .03, w / 2 + .03), (-d / 2 - .03, d / 2 + .03), (h * .74, h), .025)]
    for across in (0, 1):      # one band: up the side, over the lid, down again
        a, r = (d if across else w) / 2, .075
        o = [(-a - .012, .006 + .004 * across), (-a - .012, h * .74 - .012), (-a - .045, h * .74 - .012), (-a - .045, h + .014 + across * .006), (a + .045, h + .014 + across * .006), (a + .045, h * .74 - .012), (a + .012, h * .74 - .012), (a + .012, .006 + .004 * across),
             (a - .03, .006 + .004 * across), (a - .03, h * (.9 - .03 * across)), (-a + .03, h * (.9 - .03 * across)), (-a + .03, .006 + .004 * across)]
        b = f.extrude('Band', 'Ribbon', o, (-r, r), .006)
        if not across:
            b.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
        new.append(b)
    for s in (-1, 1):
        loop = [(s * .02, 0, h + .05), (s * .14, -.02, h + .17), (s * .30, 0, h + .17), (s * .27, .02, h + .06), (s * .02, 0, h + .045)]
        new.append(bar(f, 'Bow', 'Ribbon', loop, .05, .05, 2, 6, .28))
        new.append(bar(f, 'Tail', 'Ribbon', [(0, 0, h + .05), (s * .10, -.12, h + .05), (s * .20, -.27, h + .03)], .045, .05, 2, 6, .28))
    new.append(f.lathe('Knot', 'Ribbon', (0, 0), [(0, h), (.05, h + .005), (.07, h + .05), (.05, h + .09), (0, h + .1)], 14))
    for o in new:
        o.data.transform(m)
f.more_pixels('Boughs', .2)
f.more_pixels('Trunk', .5)
f.save(bake='--no-bake' not in args, uneven='a tree')
