"""Trees and plants on top of forge.py. Two ways to make leaves, choose by style (plants.md):

solid    tiers (fir) and clump (round crowns): closed meshes, for retro and cartoon looks
cards    fir and broadleaf: a real trunk and branches carrying bent cards with a cut-out picture, for realistic looks

Cards go through f.cards, so audit.py, view.py and export.py know them. The picture is drawn later in paint.py:
    from paintkit import spray;  spray(f'{OUT}/tree_fir.png', 'fir')      # tree = the Forge name, fir = picture
fir and broadleaf return the branches as lists of points, to hang things on: see spots() and along().
"""
import math, os, random, sys
import bmesh
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import Forge

UP = Vector((0, 0, 1))


def tubes(f, name, group, lines, sides=5):
    """Many tapering round branches as one part. lines = [([points], radius at the start, radius at the end)]"""
    bm = bmesh.new()
    for points, r0, r1 in lines:
        p, rings = [Vector(q) for q in points], []
        x = (p[1] - p[0]).orthogonal().normalized()
        for i, at in enumerate(p):
            way = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            x = (x - way * x.dot(way)).normalized()
            y, r = way.cross(x), r0 + (r1 - r0) * i / (len(p) - 1)
            rings.append([bm.verts.new(at + (x * math.cos(a) + y * math.sin(a)) * r) for a in [2 * math.pi * k / sides for k in range(sides)]])
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    o = f.finish(bm, name, group, 0)
    o['round'] = 1
    return o


def arc(start, way, length, rise, fall, n=3):
    """A branch: leaves along way, climbing by rise and sagging by fall (both in parts of its length)."""
    start, way = Vector(start), Vector(way).normalized()
    return [start + (way * t + UP * (rise * t - fall * t * t)) * length for t in [i / n for i in range(n + 1)]]


def along(points, t):
    """The point at t (0 start, 1 end) of a branch."""
    k = min(int(t * (len(points) - 1)), len(points) - 2)
    return points[k].lerp(points[k + 1], t * (len(points) - 1) - k)


def strip(points, width, roll=0):
    """One bent card that follows a branch: [(left, right)] rows from its foot to its tip, turned round the branch by roll."""
    rows, side = [], None
    for i, at in enumerate(points):
        way = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = way.cross(UP) if side is None and abs(way.z) < .98 else side or Vector((1, 0, 0))
        side = (side - way * side.dot(way)).normalized()
        s = (Matrix.Rotation(roll, 3, way) @ side) * width / 2
        rows.append((at - s, at + s))
    return rows


def spots(points, radius, count, lines=(), drop=0, apart=2.3, seed=3):
    """Picks places for things that hang from points: clear of each other and of the branches. Returns (point, index).
    drop = how far below the point the middle of the thing is."""
    order, taken = list(range(len(points))), []
    random.Random(seed).shuffle(order)
    for i in order:
        c = points[i] - UP * drop
        if any((c - (points[j] - UP * drop)).length < radius * apart for j in taken):
            continue
        if any((c - along(l, k / 8)).length < radius + .03 for l in lines for k in range(9)):
            continue
        taken.append(i)
        if len(taken) == count:
            break
    return [(points[i], i) for i in taken]


def fir(f, foot, top, radius, crown=1.1, levels=20, most=14, least=5, picture='fir', group='Needles', bark='Bark', trunk=.2, seed=1):
    """Fir, spruce or Christmas tree: whorls of branches on a straight trunk, hanging low at the bottom and reaching up at the top.
    foot = (x, y, z), top = z of the tip, radius = of the lowest branches, crown = how far above the foot they start.
    Returns the branches, lowest first."""
    rnd, foot, boughs, cards = random.Random(seed), Vector(foot), [], []
    z0 = foot.z + crown
    for i in range(levels):
        t = i / (levels - 1)
        z, reach = z0 + (top - .35 - z0) * t ** .92, radius * (1 - t) ** .88 + .22
        count = round(least + (most - least) * (1 - t))
        for k in range(count):
            a = 2 * math.pi * (k + rnd.uniform(-.22, .22)) / count + i * 2.4
            length = reach * rnd.uniform(.86, 1.06)
            points = arc(foot + UP * (z - foot.z + rnd.uniform(-.08, .08)), (math.cos(a), math.sin(a), 0), length, .06 + 1.5 * t ** 2, .26 * (1 - t) + .04)
            boughs.append(points)
            tip = points[-1] + (points[-1] - points[-2]) * .3
            spine, width = [p + UP * .02 for p in (along(points, .10), *points[1:-1], tip)], min(max(length * .85, .5), 1.5)
            cards += [strip(spine, width, rnd.uniform(-.2, .2)), strip([p + UP * .012 for p in spine], width * .8, rnd.choice((-1, 1)) * rnd.uniform(.9, 1.25))]
    for k in range(4):      # the leader: upright twigs round the tip
        a = math.pi * k / 4
        cards.append([(p - s, p + s) for p in (foot + UP * (top - .95 - foot.z), foot + UP * (top - foot.z)) for s in [Vector((math.cos(a), math.sin(a), 0)) * .24]])
    tubes(f, 'Trunk', bark, [([foot, foot + UP * (top - foot.z) * .5, foot + UP * (top - .1 - foot.z)], trunk, .025)], 10)
    tubes(f, 'Boughs', bark, [(b, .034 * (b[-1] - b[0]).length / radius + .012, .005) for b in boughs], 4)
    f.cards('Needles', group, cards, picture, centre=foot + UP * (crown * .4))
    return boughs


def curve(points, n=4):
    """The same line with n steps between its points and no kinks."""
    p, out = [Vector(q) for q in points], []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for t in [k / n for k in range(n)]:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-1]]


def broadleaf(f, foot, height, radius, picture='leaf', group='Leaves', bark='Bark', trunk=.28, limbs=7, clusters=80, leaf=1.0, seed=1):
    """Oak, maple, shrub (low height, thin trunk): a bent trunk that flares at the foot, limbs, and leaf clusters spread evenly over the whole
    crown, each on a twig from the nearest limb: full from every side, with a few gaps. Returns the twigs."""
    rnd, foot, limb_lines, twigs, cards = random.Random(seed), Vector(foot), [], [], []
    middle, size = foot + UP * height * .66, Vector((radius, radius, height * .34))
    j = lambda k: Vector((rnd.uniform(-k, k), rnd.uniform(-k, k), 0)) * height
    stem = curve([foot, foot + UP * height * .06, foot + UP * height * .24 + j(.02), foot + UP * height * .42 + j(.035), foot + UP * height * .62 + j(.03), foot + UP * height * .82 + j(.03)], 3)
    thick = lambda k: trunk * ((1 - .75 * k / (len(stem) - 1)) + .55 * max(0, 1 - k / 3) ** 2)      # flares at the foot
    for k in range(limbs):
        a, high = 2.4 * k + rnd.uniform(-.2, .2), (k + .5) / limbs
        start = along(stem, .42 + .5 * high)
        end = middle + Vector((math.cos(a) * size.x, math.sin(a) * size.y, size.z * (-.45 + 1.2 * high))) * (.72 - .12 * high)
        bend = start.lerp(end, .5) + UP * (end - start).length * .10 + j(.012)
        limb_lines.append(curve([start, bend, end], 3))
    for k in range(clusters):      # evenly over a ball (golden angle), every third one further in
        up = 1 - 2 * (k + .5) / clusters
        a, flat = 2.39996 * k + rnd.uniform(-.25, .25), math.sqrt(1 - up * up)
        out = Vector((math.cos(a) * flat, math.sin(a) * flat, up))
        reach = rnd.uniform(.42, .62) if k % 3 == 0 else rnd.uniform(.74, .95)
        at = middle + Vector([out[i] * size[i] for i in range(3)]) * reach
        line = min(limb_lines + [stem[len(stem) // 2:]], key=lambda l: min((q - at).length for q in l))
        start = min(line, key=lambda q: (q - at).length + .6 * max(0, q.z - at.z))
        if (start - at).length < .05 * height:      # would vanish inside the limb
            continue
        twig = curve([start, start.lerp(at, .5) + (UP + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))) * .08 * (at - start).length, at], 2)      # each bent its own way
        twigs.append(twig)
        for r in range(3):         # three cards round the end of the twig: out, and to both sides
            side = out.cross(UP).normalized() if abs(out.z) < .95 else Vector((1, 0, 0))
            way = (out * rnd.uniform(.5, 1) + side * (r - 1) * 1.1 + UP * rnd.uniform(-.45, .6)).normalized()
            long = leaf * rnd.uniform(.85, 1.2)
            cards.append(strip(arc(at - way * long * .35, way, long, .10, .28, 2), long * .95, (-1.15, 0, 1.15)[(r + k) % 3] + rnd.uniform(-.3, .3)))      # turned against each other: never all edge-on
    bm, rings = bmesh.new(), []
    for k, at in enumerate(stem):      # the trunk is not a pipe: five soft ridges that run out into the roots
        rings.append([bm.verts.new(at + Vector((math.cos(a), math.sin(a), 0)) * thick(k) * (1 + (.05 + .16 * max(0, 1 - k / 3)) * math.cos(5 * a + .4 * k))) for a in [2 * math.pi * q / 15 for q in range(15)]])
    for a, b in zip(rings, rings[1:]):
        for q in range(15):
            bm.faces.new((a[q], a[(q + 1) % 15], b[(q + 1) % 15], b[q]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    f.finish(bm, 'Trunk', bark, 0)['round'] = 1
    tubes(f, 'Limbs', bark, [(l, trunk * .40, trunk * .14) for l in limb_lines], 7)
    tubes(f, 'Twigs', bark, [(l, trunk * .10, .012) for l in twigs], 4)
    f.cards('Leaves', group, cards, picture, centre=middle - UP * size.z * .5)
    return twigs


def tiers(f, name, group, foot, top, radius, count=5, points=9, tip=.22, droop=.2, around=3, seed=1):
    """A solid fir: pointed skirts one above the other, ONE closed mesh. Returns [(middle z, [tip points])] per tier, lowest first."""
    rnd, foot, rings, out = random.Random(seed), Vector(foot), [], []
    n, high = points * 2 * around, (top - foot.z) / (count - .35)

    def ring(z, r, wave=0, drop=0, turn=0):
        row = []
        for k in range(n):
            a = 2 * math.pi * k / n
            w = (1 - abs(((a + turn) * points / math.pi) % 2 - 1)) ** 1.25      # 1 on a point, 0 between two
            row.append(foot + Vector((math.cos(a), math.sin(a), 0)) * r * (1 - wave * (1 - w)) + UP * (z - foot.z - drop * w))
        return row
    for i in range(count):
        t = i / count
        z, r = foot.z + high * i * .93, radius * (1 - t) ** .85
        inner, turn = r * .5, i * math.pi / points + rnd.uniform(-.06, .06)
        above = radius * max(1 - (i + 1) / count, 0) ** .85 * .5
        end = foot.z + high * (i + 1) * .93 + .06 if i < count - 1 else top
        rings += [ring(z + .14 * high, inner), *[ring(z + up, r - off, tip, droop, turn) for up, off in ((.010, .06), (.020, .015), (.050, 0), (.085, .012), (.110, .06))]]      # a rounded rim
        rings.append(ring(z + (end - z) * .42, r * .62, tip * .35, 0, turn))
        rings.append(ring(end - .02, max(above * .96, .03)))
        out.append((z, [foot + Vector((math.cos(a), math.sin(a), 0)) * r + UP * (z + .08 - droop - foot.z) for a in [(2 * k + 1) * math.pi / points - turn for k in range(points)]]))
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in r] for r in rings]
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    f.finish(bm, name, group, 0)
    return out


def clump(f, name, group, centre, size, lumps=.24, detail=4, heads=26, seed=1):
    """A solid crown or bush: one closed ball of soft puffs. size = (x, y, z) radii. Let three to five overlap for one tree, paint it with
    Paint.leaves: a bare green ball looks cheap. Retro: detail=2, heads=9, lumps=.2."""
    rnd, bm = random.Random(seed), bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    spots_ = [Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() for _ in range(heads)]
    for v in bm.verts:
        d = v.co.normalized()
        v.co = d * (1 - lumps + lumps * 1.6 * max(max(0, d.dot(h)) ** (12 if detail > 3 else 5) for h in spots_))
        v.co = Vector(centre) + Vector([v.co[i] * size[i] for i in range(3)])
    return f.finish(bm, name, group, 0)
