"""Turn a floor plan into a snap kit: few reusable pieces plus a list of where each one goes.

    blender -b --factory-startup -P snapkit.py -- PLAN.json OUTDIR

Writes Kit.fbx (the pieces, once each), kit.blend, assembled.blend (to render and audit), place.json (for place.luau).
Exits 1 if two neighbours do not meet exactly: same outline, same shading, same texture column.

Axes are Roblox's: x along the wall, y up, z out of the wall toward the viewer. 1 unit = 1 stud. Plan format: snap-kits.md.

Why joints cannot show: every piece starts and ends on the same outline, the same normals and texture column 0.
An 8 stud piece shows one whole tile. All others run the texture out and back (0..half..0). Any piece fits any other.
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bars as barkit     # frame bars and one-piece frame corners

PLAN, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
SABOTAGE = sys.argv[sys.argv.index('--sabotage') + 1] if '--sabotage' in sys.argv else None      # for test_tools.py
OUT = os.path.abspath(OUT)
os.makedirs(OUT, exist_ok=True)
plan = json.load(open(PLAN, encoding='utf8'))
H = plan['height']
TILE = plan.get('tile', 8)                  # studs the wall texture covers along the wall
R_IN, R_OUT = plan.get('radius_in', .15), plan.get('radius_out', .25)
LEG = 1                                     # length of a corner's legs
HIDE = .02                                  # walls run this far into the floor and ceiling
FRAME = plan.get('frame', {'thickness': .4, 'lip': .25, 'bevel': .025})
THICK = plan.get('wall_thickness', 1)       # between the inside face and the outside face
PAD = plan.get('pad', 1)                    # wall on each side of an opening, inside the opening's piece
PROFILES = plan.get('profiles', {})         # name -> [[depth, height], ...], walked with the room on the outside
PALETTE = plan.get('colors', {})
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
pieces, places, problems = {}, [], []


# ---- frames: where depth d lands on the floor plan, which way the wall faces there, how far along we are
def straight(a, b):
    return [(lambda d, x=x: (x, d), (0, 1), x) for x in (a, b)]


def there_and_back(frames):
    end = frames[-1][2]
    return [(f, n, min(u, end - u)) for f, n, u in frames]


def mirrored(length):
    return there_and_back(straight(0, length / 2) + straight(length / 2, length)[1:])


def inner(steps=6):
    out, r = [(lambda d: (LEG, d), (0, 1), 0)], R_IN
    for i in range(steps + 1):
        t = math.radians(270 - 90 * i / steps)
        def at(d, t=t):
            m = max(r, d)
            return m + (m - d) * math.cos(t), m + (m - d) * math.sin(t)
        out.append((at, (-math.cos(t), -math.sin(t)), LEG - r + r * math.pi / 2 * i / steps))
    return there_and_back(out + [(lambda d: (d, LEG), (1, 0), 2 * LEG - .43 * r)])


def outer(steps=10):
    out, r = [(lambda d: (-LEG, d), (0, 1), 0)], R_OUT
    for i in range(steps + 1):
        t = math.radians(90 - 90 * i / steps)
        out.append((lambda d, t=t: (-r + (r + d) * math.cos(t), -r + (r + d) * math.sin(t)),
                    (math.cos(t), math.sin(t)), LEG - r + r * math.pi / 2 * i / steps))
    return there_and_back(out + [(lambda d: (d, -LEG), (1, 0), 2 * LEG - .43 * r)])


class Piece:
    def __init__(self, name):
        self.name, self.v, self.f, self.uv, self.n, self.ends = name, [], [], [], [], ([], [])

    def face(self, points, normals, uvs, marks=None):
        keep = [i for i in range(len(points)) if math.dist(points[i], points[i - 1]) > 1e-5]
        if len(keep) < 3:
            return
        points, normals, uvs = [[l[i] for i in keep] for l in (points, normals, uvs)]
        marks = [marks[i] for i in keep] if marks else [None] * len(points)
        area = Vector()
        for i, p in enumerate(points):
            area += Vector(p).cross(Vector(points[(i + 1) % len(points)]))
        if area.length < 1e-7:
            return
        if area.dot(sum((Vector(n) for n in normals), Vector())) < 0:
            points, normals, uvs, marks = points[::-1], normals[::-1], uvs[::-1], marks[::-1]
        base = len(self.v)
        self.v += points
        self.n += normals
        self.uv += uvs
        self.f.append(tuple(range(base, base + len(points))))
        for i, mark in enumerate(marks):
            if mark is not None:
                self.ends[mark].append(base + i)

    def done(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x, -z, y) for x, y, z in self.v], [], self.f)
        layer = mesh.uv_layers.new(name='UVMap')
        for p in mesh.polygons:
            p.use_smooth = True
        for i, uv in enumerate(self.uv):
            layer.data[i].uv = uv
        mesh.normals_split_custom_set([Vector((x, -z, y)).normalized() for x, y, z in self.n])
        flipped = sum(p.normal.dot(sum((Vector(mesh.corner_normals[j].vector) for j in p.loop_indices), Vector())) <= 0 for p in mesh.polygons)
        assert not flipped, f'{self.name}: {flipped} faces point into the wall'
        low, high = [[f(v[i] for v in self.v) for i in range(3)] for f in (min, max)]
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        pieces[self.name] = dict(obj=obj, ends=self.ends, size=[b - a for a, b in zip(low, high)], mid=[(a + b) / 2 for a, b in zip(low, high)])


def profile_normals(profile):
    """Curves shade smooth, real corners of the outline stay crisp."""
    segs = []
    up = 1 if profile[-1][1] > profile[0][1] else -1
    for a, b in zip(profile, profile[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy)
        segs.append((dy / l * up, -dx / l * up))
    def at(point, seg):
        other = point - 1 if point == seg else point + 1
        if 0 <= other < len(segs) and segs[seg][0] * segs[other][0] + segs[seg][1] * segs[other][1] > .62:
            x, y = segs[seg][0] + segs[other][0], segs[seg][1] + segs[other][1]
            return x / math.hypot(x, y), y / math.hypot(x, y)
        return segs[seg]
    return at


def sweep(piece, profile, frames, first=None, last=None):
    """first / last: which end of the piece (0, 1) the first / last frame is; None = not a joint."""
    normal, girth = profile_normals(profile), [0.]
    for a, b in zip(profile, profile[1:]):
        girth.append(girth[-1] + math.dist(a, b))
    for k, (A, B) in enumerate(zip(frames, frames[1:])):
        for s in range(len(profile) - 1):
            pts, nrm, uvs, marks = [], [], [], []
            for i, f, end in ((s, A, 0), (s + 1, A, 0), (s + 1, B, 1), (s, B, 1)):
                (d, y), w = profile[i], normal(i, s)
                x, z = f[0](d)
                pts.append((x, y, z))
                nrm.append((f[1][0] * w[0], w[1], f[1][1] * w[0]))
                uvs.append((f[2] / TILE, girth[i] / girth[-1]))
                marks.append(first if k == 0 and end == 0 else last if k == len(frames) - 2 and end == 1 else None)
            piece.face(pts, nrm, uvs, marks)


WALL = [(0, -HIDE), (0, H + HIDE)]


def outline(kind):
    return WALL if kind == 'Wall' else [tuple(p) for p in PROFILES[kind]]


def basic(kind):
    """The whole kit for one outline: 8, 4, inside corner, outside corner."""
    for name, frames in (('8', straight(0, TILE)), ('4', mirrored(TILE / 2)), ('Inner', inner()), ('Outer', outer())):
        if kind + name not in pieces:
            p = Piece(kind + name)
            sweep(p, outline(kind), frames, *((1, 0) if name == 'Inner' else (0, 1)))      # an inside corner is built from its far leg
            p.done()


def wall_uv(x, y, width):
    return min(x, width - x) / TILE, min(1, max(0, y / H))


def opening_piece(kind, o):
    """One piece as wide as the opening plus PAD on both sides. Returns its name."""
    w, t = o['width'], FRAME['thickness']
    width = w + 2 * PAD
    low, high = o.get('bottom', 0), o['top']
    tag = f"{w:g}x{low:g}-{high:g}"
    a = PAD - t / 2                          # the cut edge sits in the middle of the frame, where nobody sees it
    if kind == 'Wall':
        name = 'WallOpen' + tag
        if name in pieces:
            return name, width
        p, n = Piece(name), (0, 0, 1)
        bottom, top, y0, y1 = (low - t / 2 if low > 0 else -HIDE), high + t / 2, -HIDE, H + HIDE
        def add(points, marks=None):
            p.face([(x, y, 0) for x, y in points], [n] * len(points), [wall_uv(x, y, width) for x, y in points], marks)
        side = [(0, y0), (a, y0)] + ([(a, bottom)] if low > 0 else []) + [(a, top), (a, y1), (0, y1)]
        marks = [0] + [None] * (len(side) - 2) + [0]
        add(side, marks)
        add([(width - x, y) for x, y in side], [1 if m == 0 else None for m in marks])
        for x0, x1 in ((a, width / 2), (width / 2, width - a)):
            add([(x0, top), (x1, top), (x1, y1), (x0, y1)])
            if low > 0:
                add([(x0, y0), (x1, y0), (x1, bottom), (x0, bottom)])
        p.done()
        return name, width
    ys = [y for _, y in outline(kind)]
    if min(ys) >= high + t or max(ys) <= low - t:
        return None, width                  # passes above or below the opening untouched
    deepest = max(d for d, _ in outline(kind))
    assert deepest < FRAME['lip'], f'{kind} is {deepest} deep but the frame only stands {FRAME["lip"]} out: its cut end would show. Make the frame lip deeper.'
    name = f'{kind}Open{tag}'
    if name not in pieces:
        p = Piece(name)
        sweep(p, outline(kind), straight(0, a), 0, None)
        sweep(p, outline(kind), [(f, n, width - u) for f, n, u in straight(width - a, width)], None, 1)
        p.done()
    return name, width


# ---- layout
def put(piece, role, x, y, z, turn=0, roll=0, length=1, joint=True):
    places.append(dict(piece=piece, role=role, x=round(x, 5), y=round(y, 5), z=round(z, 5), turn=turn, roll=roll, length=round(length, 6)))
    return places[-1]


def fill(kind, role, start, d, length, turn, where):
    """Whole pieces, stretched a little. A short rest gets its own unstretched piece, same ends as all others."""
    if length < 1e-4:
        return []
    half = TILE / 2
    count = max(1, round(length / half))
    stretch = length / (count * half)
    if stretch < .7:
        if length < .25:
            sys.exit(f'PLAN {where}: only {length:.2f} studs are left over. Move the opening so the rest is 0 or at least .25.')
        name = f'{kind}{length:.2f}'.rstrip('0').rstrip('.')
        if name not in pieces:
            p = Piece(name)
            sweep(p, outline(kind), mirrored(length), 0, 1)
            p.done()
        return [put(name, role, start[0], 0, start[1], turn)]
    out, s = [], 0
    for p in ['8'] * (count // 2) + ['4'] * (count % 2):
        out.append(put(kind + p, role, start[0] + d[0] * s, 0, start[1] + d[1] * s, turn, 0, stretch))
        s += (TILE if p == '8' else half) * stretch
    return out


used = set()
for loop in plan['loops']:
    pts = [tuple(p) for p in loop['points']]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2
    if (area > 0) != (loop['side'] == 'in'):
        pts = pts[::-1]
    n = len(pts)
    dirs = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        l = math.dist(a, b)
        dirs.append(((b[0] - a[0]) / l, (b[1] - a[1]) / l, l))
        assert min(abs(dirs[-1][0]), abs(dirs[-1][1])) < 1e-6, f'{loop["name"]}: wall {a} to {b} is not straight along x or z'
    for kind in loop.get('kinds', ['Wall']):
        basic(kind)
        role, ring = f'{loop["name"]}_{kind}', []
        for i in range(n):
            d0, d1, start = dirs[i - 1], dirs[i], pts[i]
            turn = lambda d: round(math.degrees(math.atan2(-d[1], d[0])))
            cross = d0[0] * d1[1] - d0[1] * d1[0]
            assert abs(cross) > .5, f'{loop["name"]}: point {start} is not a corner, remove it'
            ring.append(put(kind + ('Inner' if cross > 0 else 'Outer'), role, start[0], 0, start[1], turn(d1 if cross > 0 else d0)))
            holes = []
            for k, o in enumerate(plan.get('openings', [])):
                dx, dz = o['x'] - start[0], o['z'] - start[1]
                along, away = dx * d1[0] + dz * d1[1], abs(dx * -d1[1] + dz * d1[0])
                if away <= THICK / 2 + .01 and 0 < along < d1[2]:
                    holes.append((along, k, o))
            at = LEG
            for along, k, o in sorted(holes, key=lambda h: h[0]):
                used.add(k)
                name, width = opening_piece(kind, o)
                where = f'{loop["name"]} wall from {start}, before the opening at x {o["x"]} z {o["z"]}'
                if name is None:
                    continue
                first = along - width / 2
                assert first > at - 1e-4, where + ': the opening is too close to the corner or to its neighbour'
                ring += fill(kind, role, (start[0] + d1[0] * at, start[1] + d1[1] * at), d1, first - at, turn(d1), where)
                ring.append(put(name, role, start[0] + d1[0] * first, 0, start[1] + d1[1] * first, turn(d1)))
                at = first + width
            end = d1[2] - LEG
            assert end > at - 1e-4, f'{loop["name"]}: an opening is too close to the corner after {start}'
            ring += fill(kind, role, (start[0] + d1[0] * at, start[1] + d1[1] * at), d1, end - at, turn(d1), f'{loop["name"]} wall from {start}, its end')
        loop.setdefault('rings', []).append((role, ring))
assert len(used) == len(plan.get('openings', [])), 'an opening is not on any wall: ' + str([o for k, o in enumerate(plan['openings']) if k not in used])

t, depth = FRAME['thickness'], THICK + 2 * FRAME['lip']
if plan.get('openings'):
    barkit.PIECES['FrameCorner'] = ('frame_corner', t, depth, FRAME['bevel'], 2 * t)
    barkit.PIECES['FrameStraight'] = ('frame', t, depth, FRAME['bevel'])
    for name in ('FrameCorner', 'FrameStraight'):
        obj, info = barkit.build(name)
        pieces[name] = dict(obj=obj, ends=None, size=info['s'], mid=[0, 0, 0])
    for o in plan['openings']:      # one frame goes through the whole wall and covers both cut edges
        w, low, high = o['width'], o.get('bottom', 0), o['top']
        turn = 90 if o.get('along', 'x') == 'z' else 0
        role = o.get('role', 'Window' if low > 0 else 'Door') + '_Frame'
        def bar(piece, x, y, roll, length=1):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            put(piece, role, o['x'] + x * c, y, o['z'] - x * s, turn, roll, length)
        x, floor = w / 2 - t / 2, low + 2 * t if low > 0 else -HIDE
        assert w > 4 * t and high - 2 * t > floor, f'opening {o} is too small for its frame corners'
        bar('FrameCorner', x, high - t / 2, 0)
        bar('FrameCorner', -x, high - t / 2, 90)
        bar('FrameStraight', 0, high + t / 2, 0, (w - 4 * t) / 4)
        tall = high - 2 * t - floor
        bar('FrameStraight', -(w + t) / 2, floor + tall / 2, 90, tall / 4)
        bar('FrameStraight', (w + t) / 2, floor + tall / 2, -90, tall / 4)
        if low > 0:
            bar('FrameCorner', -x, low + t / 2, 180)
            bar('FrameCorner', x, low + t / 2, 270)
            bar('FrameStraight', 0, low - t / 2, 180, (w - 4 * t) / 4)

# ---- every joint, measured on the finished meshes
TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def matrix(p):
    m = Matrix.Translation((p['x'], p['y'], p['z'])) @ Matrix.Rotation(math.radians(p['turn']), 4, 'Y')
    m = m @ Matrix.Rotation(math.radians(p['roll']), 4, 'Z') @ Matrix.Diagonal((p['length'], 1, 1, 1))
    return TO_BLENDER @ m @ TO_BLENDER.inverted()


if SABOTAGE == 'gap':
    places[3]['x'] += .01
elif SABOTAGE == 'texture':
    for l in pieces['Wall4']['obj'].data.uv_layers[0].data:
        l.uv.x += .3
elif SABOTAGE == 'shade':
    mesh = pieces['Wall8']['obj'].data
    mesh.normals_split_custom_set([(Vector(c.vector) + Vector((.1, 0, 0))).normalized() for c in mesh.corner_normals])


def end(p, which):
    """height -> (position, normal, texture column) at one end of a placed piece"""
    data, m = pieces[p['piece']], matrix(p)
    mesh, spin = data['obj'].data, m.to_3x3().inverted().transposed()
    return [(m @ mesh.vertices[mesh.loops[i].vertex_index].co, (spin @ Vector(mesh.corner_normals[i].vector)).normalized(), mesh.uv_layers[0].data[i].uv.x) for i in data['ends'][which]]


joints = 0
for loop in plan['loops']:
    for role, ring in loop['rings']:
        for a, b in zip(ring, ring[1:] + ring[:1]):
            joints += 1
            left, right = end(a, 1), end(b, 0)
            step = shade = tex = 0
            for pa, na, ua in left:
                near = min((pb - pa).length for pb, _, _ in right)
                step = max(step, near)
                same = [(na.angle(nb), abs((ua - ub + .5) % 1 - .5)) for pb, nb, ub in right if (pb - pa).length < near + 1e-4]
                shade, tex = max(shade, math.degrees(min(s[0] for s in same))), max(tex, min(s[1] for s in same))
            if step > .001 or shade > 1 or tex > .002:
                problems.append(f'{role}: {a["piece"]} to {b["piece"]} at x {b["x"]} z {b["z"]}: gap {step:.4f}, shading {shade:.1f} deg, texture off {tex:.3f}')

# ---- files
json.dump(dict(pieces={k: dict(size=[round(x, 5) for x in v['size']], mid=[round(x, 5) for x in v['mid']]) for k, v in pieces.items()}, place=places),
          open(os.path.join(OUT, 'place.json'), 'w'))
bpy.ops.object.select_all(action='DESELECT')
for k, data in pieces.items():
    data['obj'].select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'Kit.fbx'), use_selection=True, object_types={'MESH'}, apply_scale_options='FBX_SCALE_UNITS')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'kit.blend'))


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c] + [1]


default, mats = {'Wall': '9eb8c8', 'Frame': '52555b'}, {}
for p in places:
    role = p['role']
    if role not in mats:
        mats[role] = m = bpy.data.materials.new(role)
        m.use_nodes = m.use_backface_culling = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = linear(PALETTE.get(role, default.get(role.split('_')[-1], 'e2ddd2')))
    obj = bpy.data.objects.new(role, pieces[p['piece']]['obj'].data)
    if not obj.data.materials:
        obj.data.materials.append(None)
    scene.collection.objects.link(obj)
    obj.matrix_world = matrix(p)
    obj.material_slots[0].link = 'OBJECT'
    obj.material_slots[0].material = mats[role]
for data in pieces.values():
    bpy.data.objects.remove(data['obj'])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'assembled.blend'))
print(f'KIT {len(pieces)} pieces, placed {len(places)} times, {joints} joints')
for p in problems:
    print('SEAM', p)
print('RESULT', f'{len(problems)} SEAMS SHOW' if problems else 'all joints exact')
sys.exit(1 if problems else 0)
