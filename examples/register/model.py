"""blender -b --factory-startup -P model.py -- OUT      Korean convenience store register, one set."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'tools')]
import bmesh, bpy
from mathutils import Matrix, Vector
from forge import Forge
import layout as L

OUT = sys.argv[sys.argv.index('--') + 1]
f = Forge('pos', OUT, clear=('Screen', 'ScreenC', 'Led', 'Glass'), res=2048)


def frame(origin, right, up):
    r, u = Vector(right).normalized(), Vector(up).normalized()
    n = r.cross(u)
    return Matrix.Translation(origin) @ Matrix((r, u, n)).transposed().to_4x4()


FLAT = lambda x, y, z=0: frame((x, y, z), (1, 0, 0), (0, 1, 0))
STAFF = frame(L.STAFF, (1, 0, 0), (0, L.S, L.C))
CUST = frame(L.CUSTOMER, (-1, 0, 0), (0, -L.S, L.C))


def corner(r, error=.0025):
    """Segments for a quarter circle of radius r, so that it is nowhere further than error from round. Big corners get more, small ones less."""
    return max(1, math.ceil(math.pi / (4 * math.acos(1 - min(error / max(r, 1e-6), .99)))))


def loft(name, group, m, rings, seg=None, hidden=False):
    """rings = (centre u, centre v, width, height, corner radius, height along the axis). Both ends closed with rows of quads, not with a fan."""
    seg = seg or corner(max(q[4] for q in rings))
    bm, all_rings = bmesh.new(), []
    for cu, cv, w, h, r, d in rings:
        r = max(min(r, w / 2 - 1e-4, h / 2 - 1e-4), 1e-4)
        ring = []
        for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(seg + 1):
                a = math.radians(start + 90 * i / seg)
                ring.append(bm.verts.new(m @ Vector((cu + sx * (w / 2 - r) + r * math.cos(a), cv + sy * (h / 2 - r) + r * math.sin(a), d))))
        all_rings.append(ring)
    n = len(all_rings[0])
    for a, b in zip(all_rings, all_rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if hidden:      # the edge to a face inside something is sharp, or its shade would leak onto the visible side
        for i in range(n):
            bm.edges.get((all_rings[0][i], all_rings[0][(i + 1) % n])).smooth = False
    for ring, way in ((all_rings[0], -1), (all_rings[-1], 1)):
        for i in range(n // 2 - 1):
            bm.faces.new((ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i])[::way])
    return f.finish(bm, name, group, 0)


def slab(name, group, m, w, h, r, d0, d1, b=.02, at=(0, 0), seg=None, back=None):
    """Rounded plate with rounded rims. back=0: its back lies inside something, so it gets no rounding there."""
    back = b if back is None else back
    rings = [(*at, w - 2 * back * k, h - 2 * back * k, r - back * k, d0 + back * q) for k, q in (((1, 0), (.3, .3), (0, 1)) if back else ((0, 0),))]
    rings += [(*at, w - 2 * b * k, h - 2 * b * k, r - b * k, d1 - b * q) for k, q in ((0, 1), (.3, .3), (1, 0))]
    return loft(name, group, m, rings, seg, hidden=not back)


def thin_out(line, error):
    """Leaves out the points a straight piece does not need (Douglas-Peucker)."""
    a, b = line[0], line[-1]
    way = (b - a).normalized()
    far, i = max(((q - a - way * (q - a).dot(way)).length, i) for i, q in enumerate(line))
    return [a, b] if far < error else thin_out(line[:i + 1], error)[:-1] + thin_out(line[i:], error)


def blade(name, group, x, y, z, edge=.004):
    """Thin upright divider: its foot and ends are inside the tray, so only the top edge is rounded."""
    bm, flat = bmesh.new(), x[1] - x[0] > y[1] - y[0]
    (a0, a1), (t0, t1) = (x, y) if flat else (y, x)
    outline = [(t0, z[0]), (t1, z[0]), (t1, z[1] - edge), (t1 - edge, z[1]), (t0 + edge, z[1]), (t0, z[1] - edge)]
    one, two = [[bm.verts.new((a, q, h) if flat else (q, a, h)) for q, h in outline] for a in (a0, a1)]
    for ring in (one, two):
        bm.faces.new((ring[0], ring[1], ring[2], ring[5]))
        bm.faces.new((ring[2], ring[3], ring[4], ring[5]))
    for i in range(6):
        bm.faces.new((one[i], two[i], two[(i + 1) % 6], one[(i + 1) % 6]))
    return f.finish(bm, name, group, 0)


def tube(name, group, points, radius, sides=6, steps=6):
    """A cable through the points (Catmull-Rom), with rings only where it bends. Both ends must end inside something."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    line = []
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            line.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    line = thin_out(line + [p[-2]], radius * .12)
    bm, rings, side = bmesh.new(), [], Vector((0, 0, 1))
    for i, at in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        u = way.cross(side).normalized() if abs(way.dot(side)) < .97 else way.cross(Vector((1, 0, 0))).normalized()
        v = u.cross(way)
        side = v if v.z >= 0 else -v
        rings.append([bm.verts.new(at + radius * (u * math.cos(a) + v * math.sin(a))) for a in [2 * math.pi * k / sides for k in range(sides)]])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    o = f.finish(bm, name, group, 0)
    o['round'] = 1
    return o


def bez(*c, n=7):
    a, b, d = [Vector(q) for q in c]
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * d) for t in [i / n for i in range(n + 1)]]


# ---------------------------------------------------------------- the two screens
def monitor(side, m, glass, rim, bulge):
    w, h = glass[0] + 2 * rim, glass[1] + 2 * rim
    slab('Shell' + side, 'Body', m, w, h, .085, -.150, -.022, .028)
    slab('Bezel' + side, 'Dark', m, w - .05, h - .05, .062, -.06, -.004, .010, back=0)
    loft('Hump' + side, 'Body', m, [(0, 0, bulge[0], bulge[1], .10, -.12), (0, 0, bulge[0], bulge[1], .10, -.16), (0, 0, bulge[0] - .05, bulge[1] - .05, .08, -.205),
                                    (0, 0, bulge[0] - .11, bulge[1] - .11, .06, -.228)])
    slab('Light' + side, 'Led', m, .05, .014, .006, -.02, .000, .003, at=(w / 2 - .16, -h / 2 + .055), seg=2, back=0)


monitor('S', STAFF, L.STAFF_GLASS, .105, (1.55, .90))
monitor('C', CUST, L.CUSTOMER_GLASS, .085, (1.05, .56))
# card swipe on the clerk's right edge of the screen, with the slot painted in
slab('Swipe', 'Dark', STAFF, .105, .62, .03, -.135, .030, .014, at=(L.STAFF_GLASS[0] / 2 + .105 + .030, -.08))

# the arm: one sheet-metal-and-plastic Y that runs into both screens
right = [(.40, .40)] + bez((.36, .46), (.27, .74), (.40, .88)) + bez((.45, .93), (.60, 1.0), (.69, 1.08), n=4) + [(.485, 1.68)] + bez((.46, 1.735), (.43, 1.77), (.36, 1.775), n=3)
f.extrude('Arm', 'Body', right + [(-y, z) for y, z in right[::-1]], (-.215, .215), .028)
f.extrude('ArmCore', 'Dark', [(.31, .42), (.215, .78), (.40, .99), (.37, 1.60), (-.37, 1.60), (-.40, .99), (-.215, .78), (-.31, .42)], (-.232, .232), .012)
slab('Foot', 'Body', FLAT(0, -.05), 1.02, .98, .12, .335, .425, .026, back=0)

# ---------------------------------------------------------------- cash drawer: a shell that is open in front, and a tray that slides 0.93 out
DX, Y0, Y1, TOP = .97, -.86, .68, .355
bm = bmesh.new()
f._cube(bm, (-DX, DX), (Y0, Y1), (.03, TOP))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mouth = min(bm.faces, key=lambda q: q.calc_center_median().y)
bmesh.ops.inset_region(bm, faces=[mouth], thickness=.035, use_even_offset=True)
rim = list(mouth.verts)
deep = [bm.verts.new((v.co.x, v.co.y + 1.36, v.co.z)) for v in rim]
bm.faces.remove(mouth)
for i in range(4):
    bm.faces.new((rim[i], rim[(i + 1) % 4], deep[(i + 1) % 4], deep[i]))
bm.faces.new(deep)
f.finish(bm, 'Safe', 'Dark', .012)
for x in (-.84, .84):
    for y in (-.72, .54):
        f.cyl('SafeFoot', 'Rubber', (x, y), .06, (0, .045), segments=10, bevel=0)['round'] = 1
T0, T1 = .075, .315
f.box('TrayFront', 'Drawer', (-DX + .046, DX - .046), (Y0 - .012, Y0 + .035), (T0 - .003, T1 - .002), .010)
f.extrude('TrayGrip', 'Drawer', [(Y0 - .052, .100), (Y0 + .004, .088), (Y0 + .004, .128), (Y0 - .040, .120)], (-.34, .34), .006)
f.box('TrayFloor', 'Drawer', (-DX + .053, DX - .053), (Y0 + .015, Y0 + 1.113), (T0 + .001, T0 + .022), .004)
for x in (-DX + .058, DX - .058):
    blade('TraySide', 'Drawer', (x - .010, x + .010), (Y0 + .020, Y0 + 1.119), (T0 + .006, .265))
blade('TrayBack', 'Drawer', (-DX + .0505, DX - .0505), (Y0 + 1.105, Y0 + 1.127), (T0 + .0085, .271))
blade('TrayMid', 'Drawer', (-DX + .0575, DX - .0575), (Y0 + .40, Y0 + .416), (T0 + .0115, .225))
for i in range(1, 4):
    blade('TrayDiv', 'Drawer', (i * .448 - .896 - .007, i * .448 - .896 + .007), (Y0 + .408, Y0 + 1.1155), (T0 + .0135, .235))
for i in range(1, 5):
    blade('CoinDiv', 'Drawer', (i * .358 - .896 - .007, i * .358 - .896 + .007), (Y0 + .025, Y0 + .4075), (T0 + .0155, .205))
coin = f.cyl('Coin', 'Drawer', (0, 0), .044, (T0 + .018, T0 + .034), segments=10, bevel=0)
first = True
for i in range(5):      # loose change; no two overlap
    for dx, dy, up in ((-.07, .12, 0), (.06, .10, .0012), (-.02, .24, .0024), (.10, .22, .0036))[:4 - i % 2]:
        at = (i * .358 - .716 + dx, Y0 + .03 + dy, up)
        if first:
            coin.location, first = at, False
            bpy.context.view_layer.update()
            coin.data.transform(coin.matrix_world); coin.location = (0, 0, 0); origin = Vector(at)
        else:
            f.copy(coin, Vector(at) - origin)
for i in range(4):
    x = i * .448 - .672
    f.box(f'Notes{i}', 'Notes', (x - .165, x + .165), (Y0 + .46, Y0 + 1.06), (T0 + .016, .135), .006)
    f.extrude('NoteClip', 'Drawer', [(Y0 + 1.108, .200), (Y0 + 1.108, .212), (Y0 + .80, .146), (Y0 + .74, .146), (Y0 + .74, .132), (Y0 + .80, .132)], (x - .022, x + .022), 0)
f.cyl('Lock', 'Drawer', (.62, .20), .038, (Y0 - .030, Y0 + .01), 'y', 20, .005)

# ---------------------------------------------------------------- key panel
KEYS = frame(L.KEYS_AT, (1, 0, 0), (0, math.cos(L.KEYS_LEAN), math.sin(L.KEYS_LEAN)))
kw, kh = L.KEYS_SIZE
slab('Board', 'Body', KEYS, kw, kh, .05, -.052, 0, .016, back=0)
front, back = L.KEYS_AT[1] - kh / 2, L.KEYS_AT[1] + kh / 2
f.extrude('BoardBase', 'Dark', [(front + .05, .012), (back - .05, .012), (back - .05, .178), (front + .05, .064)], (L.KEYS_AT[0] - kw / 2 + .05, L.KEYS_AT[0] + kw / 2 - .05), .008)
slab('Well', 'Dark', KEYS, 12 * L.PITCH + .065, 5 * L.PITCH * 1.04 + .030, .02, -.02, .006, .004, at=(.005, -.012), back=0)
for x, y, w, text, tone in L.keys():
    d = L.PITCH - .014
    loft('Key', 'Keys', KEYS, [(x, y, w, d, .014, -.004), (x, y + .004, w - .022, d - .024, .012, .049), (x, y + .004, w - .034, d - .036, .010, .055)], seg=1, hidden=True)
for x in (-.62, .62):
    f.cyl('BoardFoot', 'Rubber', (L.KEYS_AT[0] + x, back - .12), .035, (0, .03), segments=8, bevel=0)['round'] = 1
    f.cyl('BoardFoot', 'Rubber', (L.KEYS_AT[0] + x, front + .12), .035, (0, .03), segments=8, bevel=0)['round'] = 1

# ---------------------------------------------------------------- receipt printer
PX, PY = 1.66, -.06
P = FLAT(PX, PY)
slab('PrintBase', 'Dark', P, .74, .70, .07, .0, .05, .010, back=0)
slab('PrintBody', 'Body', P, .80, .76, .085, .035, .375, .026, back=.016)
slab('PrintLid', 'Body', P, .80, .76, .085, .383, .600, .050, back=.010)
slab('PrintSeam', 'Dark', P, .765, .725, .075, .34, .41, .004, back=0)
slab('PrintPanel', 'Dark', frame((PX, PY - .38, .235), (1, 0, 0), (0, 0, 1)), .62, .17, .03, -.02, .012, .008, back=0)
slab('FeedKey', 'Body', frame((PX, PY - .38, .235), (1, 0, 0), (0, 0, 1)), .15, .075, .02, .0, .026, .008, at=(-.19, 0), back=0)
for i in range(3):
    slab('PrintLed', 'Led', frame((PX, PY - .38, .235), (1, 0, 0), (0, 0, 1)), .026, .026, .012, .0, .016, .003, at=(.10 + i * .07, 0), seg=2, back=0)
slab('Mouth', 'Dark', P, .60, .115, .022, .56, .612, .006, at=(0, -.205), back=0)
f.box('Cutter', 'Metal', (PX - .27, PX + .27), (PY - .252, PY - .240), (.59, .634), 0)
sheet = [(0, .56), (.002, .70)] + bez((.004, .74), (.012, .90), (.075, 1.00), n=8) + bez((.085, 1.015), (.12, 1.07), (.185, 1.085), n=4)
left = [(PY - .215 + y, z) for y, z in sheet]
f.extrude('Receipt', 'Paper', left + [(y - .008, z + .005) for y, z in left[::-1]], (PX - .25, PX + .25), 0)

# ---------------------------------------------------------------- card and signature pad
(ly, lz), (hy, hz) = L.PAD_LOW, L.PAD_HIGH
x0, x1 = L.PAD_X - L.PAD_W / 2, L.PAD_X + L.PAD_W / 2
f.extrude('PadBody', 'Body', [(hy - .06, .035), (ly + .04, .035), (ly + .045, .09), (ly, lz), (hy, hz), (hy - .075, hz - .03)], (x0, x1), .022)
f.extrude('PadBase', 'Dark', [(hy - .03, .0), (ly + .01, .0), (ly + .01, .05), (hy - .03, .05)], (x0 + .03, x1 - .03), .006)
PAD = frame((L.PAD_X, (ly + hy) / 2, (lz + hz) / 2), (-1, 0, 0), (0, -math.cos(L.PAD_LEAN), math.sin(L.PAD_LEAN)))
slab('PadFace', 'Dark', PAD, L.PAD_W - .07, L.PAD_LEN - .07, .035, -.02, .010, .006, back=0)
slab('PadGlass', 'Dark', PAD, .50, .275, .02, .0, .016, .004, at=(0, .165), back=0)
for x, y, w, text, tone in L.pad_keys():
    h = .050 if w < .12 else .064
    loft('PadKey', 'Keys', PAD, [(x, y, w, h, .012, .004), (x, y, w - .004, h - .004, .012, .023), (x, y, w - .016, h - .016, .008, .030)], seg=1, hidden=True)
f.box('CardSlot', 'Dark', (L.PAD_X - .20, L.PAD_X + .20), (ly + .02, ly + .056), (.058, .082), .004)
# pen in its holder on the pad's right side
for y in (1.22, 1.62):
    f.box('PenClip', 'Dark', (x0 - .075, x0 + .02), (y - .03, y + .03), (.06, .135), .012)
f.cyl('Pen', 'Dark', (x0 - .042, .145), .026, (1.10, 1.70), 'y', 12, 0)
f.cyl('PenTip', 'Metal', (x0 - .042, .145), .012, (1.69, 1.755), 'y', 8, 0)

# ---------------------------------------------------------------- hand scanner in its cup
SX, SY = 2.56, -.10
f.lathe('CupFoot', 'Dark', (SX, SY), [(0, 0), (.225, 0), (.24, .012), (.24, .035), (.225, .05), (.15, .062), (.135, .09), (.135, .25), (.128, .262), (.112, .262), (.105, .25), (.105, .10), (0, .10)], 24)
lean = math.radians(13)
GRIP = frame((SX, SY, .10), (1, 0, 0), (0, math.cos(lean), math.sin(lean)))      # its axis goes up and leans toward the clerk
loft('Grip', 'Dark', GRIP, [(0, 0, .12, .13, .05, .0), (0, 0, .135, .145, .055, .03), (0, 0, .145, .165, .06, .25), (0, .005, .16, .20, .065, .46), (0, .01, .17, .23, .07, .58)])
top = GRIP @ Vector((0, 0, .60))
aim = math.radians(16)
HEAD = frame(top, (1, 0, 0), (0, -math.sin(aim), math.cos(aim)))      # axis = out of the window, toward the clerk and a little down
loft('Head', 'Body', HEAD, [(0, 0, .12, .10, .04, -.215), (0, 0, .18, .16, .06, -.20), (0, 0, .225, .20, .075, -.12), (0, 0, .25, .215, .075, .06), (0, .004, .31, .225, .07, .20), (0, .004, .325, .225, .065, .262), (0, .004, .310, .210, .055, .276)])
slab('Nose', 'Dark', HEAD, .285, .180, .045, .20, .284, .006, at=(0, .004), back=0)
slab('Window', 'Glass', HEAD, .235, .125, .02, .27, .290, .003, at=(0, .004), back=0)
slab('Trigger', 'Keys', frame(GRIP @ Vector((0, -.095, .40)), (1, 0, 0), (0, math.sin(lean), math.cos(lean))), .075, .16, .03, -.04, .028, .012, back=0)
slab('ScanLed', 'Led', frame(HEAD @ Vector((0, .1075, -.02)), (1, 0, 0), HEAD.to_3x3() @ Vector((0, 0, -1))), .05, .026, .012, -.01, .006, .003, seg=2, back=0)

# ---------------------------------------------------------------- cables, every end inside something
tube('Cable', 'Rubber', [(1.60, .30, .13), (1.60, .36, .09), (1.45, .385, .030), (1.15, .37, .026), (1.02, .36, .07), (.94, .36, .11)], .022)
tube('Cable', 'Rubber', [(SX, SY + .20, .035), (SX, SY + .30, .026), (2.36, .385, .026), (1.9, .425, .026), (1.4, .455, .026), (1.12, .47, .030), (1.01, .47, .085), (.94, .47, .12)], .020)
tube('Cable', 'Rubber', [(1.27, -.66, .07), (1.19, -.63, .06), (1.10, -.50, .026), (1.04, -.36, .040), (.94, -.32, .10)], .020)
tube('Cable', 'Rubber', [(-1.04, 1.08, .12), (-1.03, 1.00, .10), (-.95, .88, .026), (-.78, .80, .026), (-.66, .73, .06), (-.62, .64, .11)], .022)

for side, m, (w, h), group in (('S', STAFF, L.STAFF_GLASS, 'Screen'), ('C', CUST, L.CUSTOMER_GLASS, 'ScreenC')):      # plain panes that carry the picture or a SurfaceGui
    bm = bmesh.new()
    quad = [bm.verts.new(m @ Vector((x * w / 2, y * h / 2, .010))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    low = [bm.verts.new(m @ Vector((x * w / 2, y * h / 2, -.010))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    uv = bm.loops.layers.uv.new('UVMap')
    face = bm.faces.new(quad)
    for loop, c in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = c
    for side_face in [bm.faces.new(low[::-1])] + [bm.faces.new((low[i], low[(i + 1) % 4], quad[(i + 1) % 4], quad[i])) for i in range(4)]:
        for loop in side_face.loops:
            loop[uv].uv = (.645, .25)      # the dark box in the picture
    f.finish(bm, 'Glass' + side, group, 0)

for o in f.parts:      # plain plastic needs little texture, lettering needs a lot
    small = o.name.startswith(('Key', 'PadKey')) or o.name in ('PadGlass', 'Receipt', 'FeedKey')
    f.more_pixels(o.name, 2.6 if small else .28 if o.name.startswith(('Tray', 'CoinDiv', 'Safe', 'PadBase', 'BoardBase', 'Cable', 'BoardFoot', 'Cup')) else .55)
f.save(bake='--nobake' not in sys.argv)
