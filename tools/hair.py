"""Hair on top of forge.py, for any head (choose the look in hair.md):

cards    realistic: layers of cards with a picture of strands (paintkit.spray kind 'hair') over a dark cap
locks    cartoon: thick closed clumps that taper to a point, over the same cap
helmet   retro (PSX): ONE low closed shell, the strands are painted

Everything follows strands: they start on the scalp, lie on the head and fall down where it ends.
    h = Head(centre, (wide, deep, high), hairline)                          # radii of the skull without hair, front = -Y
    cut = lambda a: -.1 if abs(a) > 50 else .35                             # where the hair ends: height above the head's middle, by angle
"""
import math, os, random, sys
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import _apart
from loops import loft

UP = Vector((0, 0, 1))


class Head:
    """a = degrees round the head: 0 front, 90 its right side on the picture (+X), 180 back. e = degrees above its middle."""
    def __init__(self, centre, radii, hairline=lambda a: 46 if abs(a) < 45 else 46 - (abs(a) - 45) * .95 if abs(a) < 100 else -6 - (abs(a) - 100) * .35, crown=14, mesh=None):
        """mesh = the head itself (a forge part or any object at the origin): the hair then follows its real surface."""
        self.tree = BVHTree.FromPolygons([v.co for v in mesh.data.vertices], [p.vertices for p in mesh.data.polygons]) if mesh else None
        self.c, self.r, self.hairline = Vector(centre), Vector(radii), hairline
        self.crown = -math.radians(crown)
        self.lean = Matrix.Rotation(math.radians(-crown), 3, 'X')      # the crown sits a little behind the top

    def on(self, p, lift=0):
        """p moved straight out of the head to lift above the scalp"""
        q = Vector([(p[i] - self.c[i]) / (self.r[i] + lift) for i in range(3)])
        at = self.c + Vector([q[i] / max(q.length, 1e-6) * (self.r[i] + lift) for i in range(3)])
        if self.tree and p.z > self.c.z - self.r.z * .35:
            d = (at - self.c).normalized()
            hit = self.tree.ray_cast(self.c + d * self.r.length * 3, -d)[0]
            if hit and (hit - self.c).length + lift > (at - self.c).length and (hit - self.c).length < self.r.length * 1.1:
                at = hit + d * lift
        return at

    def out(self, p):
        return Vector([(p[i] - self.c[i]) / self.r[i] ** 2 for i in range(3)]).normalized()

    def root(self, a, e, lift=0):
        tilt = Matrix.Rotation(self.crown * max(0, min(1, (e - 35) / 45)), 3, 'X')      # high up, round the crown and not round the top
        a, e = math.radians(a), math.radians(e)
        d = tilt @ Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        return self.on(self.c + Vector([d[i] * self.r[i] for i in range(3)]), lift)

    def strand(self, a, e, end, lift=.05, flare=0, curl=0, sway=0, n=8):
        """n + 1 points from the scalp (at a, e) to the height end (above the head's middle). lift = distance from the scalp,
        flare = stands off more toward the tip, curl = turns in (+) or out (-) at the tip, sway = sideways drift."""
        pole, p, line = self.c + self.lean @ UP * 10, self.root(a, e, lift), []
        step, limit = self.r.length / 60, self.c.z + end
        for _ in range(600):
            line.append(p.copy())
            if p.z <= limit:
                break
            o = self.out(p)
            away = p - pole
            way = (away - o * away.dot(o)).normalized()
            way = -UP if p.z < self.c.z else way
            side = way.cross(o)
            p = p + (way + side * sway).normalized() * step
            low = self.on(p, lift)
            q = Vector([(p[i] - self.c[i]) / (self.r[i] + lift) for i in range(3)])
            if q.length < 1 or p.z > self.c.z or (low - self.c).length > (p - self.c).length:
                p = low
        total = len(line) - 1
        rows = []
        for i in range(n + 1):
            k = total * i / n
            at = line[int(k)].lerp(line[min(int(k) + 1, total)], k % 1)
            t = i / n
            flat = Vector((self.out(at).x, self.out(at).y, 0))
            rows.append(at + flat * (flare * t ** 2 - curl * max(0, t - .6) ** 2 * 6))
        return rows


def _side(head, line, i):
    way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
    o = head.out(line[i])
    o = (o - way * o.dot(way)).normalized()
    return way.cross(o), o


def shell(f, name, group, head, lines, thick=.04, bevel=0):
    """One closed mesh over lines that all start near the crown (a full circle, in order): a cap under cards and locks, a retro helmet."""
    bm, rows = bmesh.new(), []
    for back in (0, 1):
        rows.append([[bm.verts.new(p - head.out(p) * thick * back) for p in line] for line in lines])
    tops = [bm.verts.new(sum((line[0] for line in lines), Vector()) / len(lines) + UP * (thick * (.3 - back))) for back in (0, 1)]
    m, n = len(lines), len(lines[0])
    tips = [(l[-1], (l[-1] - l[-2]).normalized() * thick * .3, head.out(l[-1]) * thick) for l in lines]
    edge = [[r[-1] for r in rows[0]], [bm.verts.new(p + d - o * .3) for p, d, o in tips], [bm.verts.new(p + d - o * .7) for p, d, o in tips], [r[-1] for r in rows[1]]]
    for i in range(m):
        j = (i + 1) % m
        for back, r in enumerate(rows):
            bm.faces.new((tops[back], r[i][0], r[j][0]))
            for k in range(n - 1):
                bm.faces.new((r[i][k], r[i][k + 1], r[j][k + 1], r[j][k]))
        for a, b in zip(edge, edge[1:]):      # a rounded rim
            bm.faces.new((a[i], b[i], b[j], a[j]))
    return f.finish(bm, name, group, bevel)


def cap(f, head, name='Cap', group='Scalp', lift=.02, thick=.05, columns=36):
    """The scalp under the hair, up to the hairline. Dark: it hides every gap between cards or locks.
    thick: under locks about their own thickness, so that their insides end in it."""
    lines = []
    for k in range(columns):
        a = 360 * k / columns - 180
        line, top, low = [], head.root(a, 84, lift), head.hairline(a)
        for i in range(9):
            line.append(head.root(a, 84 + (low - 84) * i / 8, lift * (1 - .7 * (i / 8) ** 4)))
        lines.append(line)
    return shell(f, name, group, head, lines, thick)


def rows(head, cut, levels, seed=1, jitter=.5):
    """Where hair grows: (angle, height, end) for levels = [(height in degrees, how many round the head)], skipping the face."""
    rnd, out = random.Random(seed), []
    for e, count in levels:
        for k in range(count):
            a = (360 * (k + rnd.uniform(-jitter, jitter) / 2) / count + e * 1.7 + 180) % 360 - 180
            if e > head.hairline(a) + 2:
                out.append((a, e, cut(a)))
    return out


def layers(roots, low, high):
    """How far each root stands off: a layer per height, neighbours in a layer on 5 different steps, so no two pieces share a place."""
    levels = sorted({e for _, e, _ in roots})
    gap = (high - low) / len(levels)
    count, out = {}, []
    for _, e, _ in roots:
        k = count[e] = count.get(e, -1) + 1
        out.append(low + gap * (levels.index(e) + (k * 2 % 5) / 5))
    return out


def cards(f, head, roots, width, lift=(.04, .12), picture='hair', group='Hair', curl=.1, flare=.05, loose=.06, n=7, seed=1):
    """Cards from inner to outer layer: the first roots lie lowest. loose = how much length, angle and height differ."""
    rnd, strips, bend = random.Random(seed), [], 1 / (head.r.x + head.r.y)
    for (a, e, end), up in zip(roots, layers(roots, *lift)):
        line = head.strand(a, e, end + rnd.uniform(-1, 1) * loose, up, flare * rnd.uniform(.5, 1.5), curl * rnd.uniform(.6, 1.4), rnd.uniform(-1, 1) * loose * 1.2, n)
        if e > 80:      # the top layer closes the crown
            line[0] = head.root(0, 90, up)
        strip, w = [], width * rnd.uniform(.85, 1.2)
        for k, p in enumerate(line):
            side, o = _side(head, line, k)
            s = side * w / 2 * (.55 + .45 * min(1, k / (n * .4)))
            down = o * s.length_squared * bend * 1.5      # the edges bend down round the head: flat cards stick out like planks
            strip.append((p - s - down, p, p + s - down))
        strips.append(strip)
    return f.cards('Hair', group, strips, picture, centre=head.c, hollow=True)


def locks(f, head, roots, width, thick=.12, lift=.05, group='Hair', curl=.12, flare=.06, loose=.06, n=9, sides=8, tip=.04, seed=1):
    """Thick clumps, each one closed mesh: narrow at the root (inside the cap), full in the middle, pointed at the tip."""
    rnd, every = random.Random(seed), []
    for (a, e, end), up in zip(roots, layers(roots, lift, lift + thick * .5)):
        line = head.strand(a, e, end + rnd.uniform(-1, 1) * loose, up, flare * rnd.uniform(.5, 1.5), curl * rnd.uniform(.5, 1.5), rnd.uniform(-1, 1) * loose * 2.2, n)
        if e > 80:
            line[0] = head.root(0, 90, up)
        w, rings = width * rnd.uniform(.85, 1.2), []
        for k, p in enumerate(line):
            t = k / n
            full = tip + (1 - tip) * (min(1, .22 + t * 2.4) if t < .4 else 1 - ((t - .4) / .6) ** 1.9)
            side, o = _side(head, line, k)
            base = p - o * (thick * .35 if k or e > 80 else up + .03)
            rings.append([base + side * math.cos(q) * w / 2 * full - o * (math.cos(q) * w / 2 * full) ** 2 / (head.r.x + head.r.y) + o * (math.sin(q) * thick / 2 * full) * (1.35 if math.sin(q) > 0 else .6) for q in [2 * math.pi * s / sides for s in range(sides)]])
        every.append([r + r[:1] for r in rings])
    for rings in _apart(every):
        loft(f, 'Lock', group, [r[:-1] for r in rings])


def helmet(f, head, cut, columns=12, n=4, lift=.1, thick=.09, curl=.1, flare=.06, jag=.1, group='Hair'):
    """Retro hair: one low shell from the crown to the cut. jag = every second corner ends lower, for a cut that is not a pipe."""
    lines = []
    for k in range(columns):
        a = 360 * k / columns - 180
        lines.append(head.strand(a, 70, cut(a) - (jag if k % 2 else 0), lift, flare, curl, 0, n))
    return shell(f, 'Helmet', group, head, lines, thick)
