"""Pass or fail for a model, before anyone is shown a picture of it.

    blender -b FILE.blend -P audit.py -- [--only NAME,NAME] [--skip NAME,NAME] [--hang floor|wall|ceiling] [--sheets] [--fit FIT.json] [--jointed NAME,NAME] [--show NAME:SHARE,...] [--crisp NAME,NAME] [--worn]

holes      open edges, after welding by position (--sheets: the model is made of open sheets, e.g. a snap kit)
see-through  rays from 26 sides; engines draw only fronts, so a back seen first is a hole or a flipped face
flicker    two surfaces in the same place facing the same way, also between different objects
razor      outside edges with no bevel. --crisp Hair = that group has hard edges on purpose (retro, PSX)
floating   parts that touch nothing which leads to the floor (or wall, or ceiling). Front is -Y, up is Z
glued      bars butted into a frame, door or handle that should be ONE mesh: flush on both sides and meeting at a corner, a T or
           end to end. --jointed Wood = that group really is made of separate boards (a crate, a pallet). Straight to the axes only
buried     a part that nobody can see because it sits inside others (not glass, not a pile of the same group). --show Bauble:.6 = every loose piece of the group Bauble must be at least
           60% outside the solid parts: use it for decoration, buttons, labels, fruit
scraps     the texture is one hand-laid sheet that uses its patches again (trimsheet.py), not a scrap per face. More than 40 separate patches that
           are hardly used twice fail, whatever made them. Only models saved with f.save(uneven='bark') may have more
exploded   check the assembled NAME.blend, never NAME_exploded.blend: pulled apart, every part floats
cards      leaf cards (f.cards) are open on purpose: only flicker and floating look at them
fit        FIT.json: {"max_size": [w, d, h], "slots": [{"at": [x, y, z], "size": [w, d, h]}]}; at = middle of the slot's bottom
Put glass and light panels in --skip only if they are meant to be open. Exits 1 on any FAIL.
"""
import contextlib, io, json, math, os, runpy, sys
import bmesh, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def option(name, default=None):
    return args[args.index(name) + 1] if name in args else default


if 'full' in bpy.context.scene:      # lean() took the hidden faces off: check the closed model it came from
    whole = os.path.join(os.path.dirname(bpy.data.filepath), bpy.context.scene['full'])
    bpy.ops.wm.open_mainfile(filepath=whole)
    print('CHECKING', os.path.basename(whole))
only, skip = [set(filter(None, option(o, '').split(','))) for o in ('--only', '--skip')]
objects = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and (not only or o.name in only) and o.name.split('.')[0] not in skip and o.name not in skip]
assert objects, 'no meshes to check'
failed, crisp = [], set(option('--crisp', '').split(','))


def result(name, bad, detail=''):
    print('FAIL' if bad else 'PASS', name, detail)
    if bad:
        failed.append(name)


whole, owner = bmesh.new(), []
leaves = [o for o in objects if 'cards' in o]
objects = [o for o in objects if 'cards' not in o] + leaves      # solid parts first
edge_len = holes = 0
sharp = []
hole_names = []
for o in objects:
    bm = bmesh.new()
    bm.from_mesh(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    bm.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    n = 0 if o in leaves else sum(len(e.link_faces) == 1 for e in bm.edges)
    if n:
        holes += n
        hole_names.append(f'{o.name}:{n}')
    for e in bm.edges:
        if len(e.link_faces) == 2:
            l = e.calc_length()
            edge_len += l
            if 'round' not in o and o.name.split('.')[0] not in crisp and e.is_convex and e.calc_face_angle(0) > math.radians(60) and min(f.calc_area() for f in e.link_faces) > 1e-4 and min(f.calc_area() for f in e.link_faces) > .021 * l:      # on a part thinner than that nobody sees a bevel
                sharp.append(((e.verts[0].co + e.verts[1].co) / 2, sum((f.normal for f in e.link_faces), Vector()).normalized(), l, o.name))
    mesh = bpy.data.meshes.new('part')
    bm.to_mesh(mesh)
    whole.from_mesh(mesh)
    owner += [o.name] * len(mesh.polygons)
    bm.free()
mesh = bpy.data.meshes.new('AUDIT')
whole.to_mesh(mesh)
verts = [v.co.copy() for v in mesh.vertices]
faces = [tuple(p.vertices) for p in mesh.polygons]
leaf_names = {o.name for o in leaves}
tree = BVHTree.FromPolygons(verts, [p for p, n in zip(faces, owner) if n not in leaf_names] or faces)      # the solid parts only
low, high = [Vector([f(v[i] for v in verts) for i in range(3)]) for f in (min, max)]
size = high - low
for o in leaves:
    picture = os.path.join(os.path.dirname(bpy.data.filepath), o['cards'])
    print('CARDS', o.name, len(o.data.polygons), 'faces, picture', o['cards'], '' if os.path.exists(picture) else 'NOT DRAWN YET')
def patches():
    """how many separate places of the sheet the model uses: pieces that lie on each other count once"""
    boxes = []
    for o in objects:
        if not o.data.uv_layers or o in leaves:
            continue
        uv, top = o.data.uv_layers[0].data, {}

        def root(k):
            while top.setdefault(k, k) != k:
                k = top[k]
            return k
        ties = {}
        for p in o.data.polygons:
            keys = [(round(uv[i].uv.x, 4), round(uv[i].uv.y, 4)) for i in p.loop_indices]
            for k in keys[1:]:
                top[root(k)] = root(keys[0])
            ties[p.index] = keys
        own = {}
        for keys in ties.values():
            b = own.setdefault(root(keys[0]), [9e9, 9e9, -9e9, -9e9])
            for x, y in keys:
                b[:] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)
        boxes += [b for b in own.values() if (b[2] - b[0]) * (b[3] - b[1]) < .9]      # a screen has a picture of its own
    found = []
    for b in sorted(boxes, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1])):      # biggest first: whatever lies inside it is the same patch
        if not any(b[0] < q[2] and b[2] > q[0] and b[1] < q[3] and b[3] > q[1] or (q[0] - 1e-4 <= b[0] and b[2] <= q[2] + 1e-4 and q[1] - 1e-4 <= b[1] and b[3] <= q[3] + 1e-4) for q in found):
            found.append(b)
    return len(found), len(boxes)


(count, pieces), why = patches(), bpy.context.scene.get('uneven')
scrappy = count > 40 and (count > 120 or count > .25 * pieces)      # on a good sheet hundreds of faces lie on the same few patches
advice = ': lay one sheet by hand with trimsheet.py'
if '--worn' in args:      # glove, clothes, mask: a few whole pieces like the character's own sheet, no exceptions
    scrappy, why, advice = count > 12, None, ': cut it like the character\'s own sheet, props.md "Worn on a body"'
result('scraps', scrappy and not why, f'{count} patches' + (f', allowed for {why}' if why else '') + (advice if scrappy and not why else ''))
print('SIZE', [round(x, 3) for x in size], 'triangles', sum(len(f) - 2 for f in faces), 'objects', len(objects))

if '--sheets' in args:
    print('SKIP holes, see-through, razor, floating: open sheets. Use snapkit.py and view.py --pink for those; audit solid parts in a file of their own')
else:
    result('holes', holes, f'{holes} open edges ' + ' '.join(hole_names[:8]))
    middle, radius, seen, folds = (low + high) / 2, size.length, {}, 0
    for d in [Vector((x, y, z)).normalized() for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z]:
        u = d.orthogonal().normalized()
        v = d.cross(u)
        for i in range(48):
            for j in range(48):
                start = middle - d * radius + u * radius * (i / 47 - .5) + v * radius * (j / 47 - .5)
                hit, normal, index, _ = tree.ray_cast(start, d)
                if hit and normal.dot(d) > .05:
                    if tree.ray_cast(hit + d * 1e-4, d, .04)[0] and folds < 5:
                        folds += 1      # a few rays on the inner side of a bend in a thin wire: nobody can see that
                        continue
                    seen.setdefault(owner[index], [0, hit])[0] += 1
    result('see-through', seen, ' '.join(f'{k}:{v[0]} rays near ({v[1].x:.2f}, {v[1].y:.2f}, {v[1].z:.2f})' for k, v in list(seen.items())[:6]))

    def buried(at, way):
        """Inside another part: going outward, more surfaces are left than entered."""
        at, d, depth = at + way * .002, Vector((.137, .211, .968)).normalized(), 0
        for _ in range(80):
            hit, normal, _, _ = tree.ray_cast(at, d)
            if not hit:
                break
            depth += 1 if normal.dot(d) > 0 else -1
            at = hit + d * 1e-4
        return depth > 0

    razors = {}
    for at, way, length, name in sharp:
        if not buried(at, way):
            razors[name] = razors.get(name, 0) + length
    share = sum(razors.values()) / max(edge_len, 1e-9)
    result('razor', share > .02, f'{share:.1%} of all edge length is a sharp outside edge ' + ' '.join(f'{k}:{v:.1f}' for k, v in sorted(razors.items(), key=lambda q: -q[1])[:5]))

test = bpy.data.objects.new('AUDIT', mesh)
bpy.context.scene.collection.objects.link(test)
bpy.context.view_layer.update()
found, code, keep = io.StringIO(), 0, sys.argv
sys.argv = keep[:1] + ['--', 'AUDIT']
try:
    with contextlib.redirect_stdout(found):
        runpy.run_path(os.path.join(HERE, 'coplanar.py'))
except SystemExit as stop:
    code = stop.code
sys.argv = keep
lines = [l for l in found.getvalue().splitlines() if l.strip()]
result('flicker', code, '\n     '.join(lines[:8]) if code else '')

if '--sheets' not in args:
    part = list(range(len(verts)))

    def root(i):
        while part[i] != i:
            part[i] = part[part[i]]
            i = part[i]
        return i

    for f in faces:
        for i in f[1:]:
            part[root(i)] = root(f[0])
    groups = {}
    for i in range(len(verts)):
        groups.setdefault(root(i), [[], []])[0].append(i)
    for k, f in enumerate(faces):
        groups[root(f[0])][1].append(k)
    isles = []
    for vs, fs in groups.values():
        if not fs:
            continue
        index = {v: i for i, v in enumerate(vs)}
        pts = [verts[i] for i in vs]
        isles.append(dict(leaf=owner[fs[0]] in leaf_names, tree=BVHTree.FromPolygons(pts, [[index[i] for i in faces[k]] for k in fs]), faces=[[index[i] for i in faces[k]] for k in fs], pts=pts, name=owner[fs[0]],
                          low=[min(p[i] for p in pts) for i in range(3)], high=[max(p[i] for p in pts) for i in range(3)]))
    TOUCH = .01

    def touching(a, b):
        if any(a['low'][i] > b['high'][i] + TOUCH or b['low'][i] > a['high'][i] + TOUCH for i in range(3)):
            return False
        if a['tree'].overlap(b['tree']):
            return True
        for p, q in ((a, b), (b, a)):
            for point in p['pts'][::max(1, len(p['pts']) // 400)]:
                near, normal, _, dist = q['tree'].find_nearest(point)
                if dist < TOUCH or not q['leaf'] and (point - near).dot(normal) < 0 and all(q['low'][i] < point[i] < q['high'][i] for i in range(3)):
                    return True
        return False

    def glued(a, b):
        """Two bars level with each other front and back, meeting in a corner or T, or carrying on from each other."""
        size = [[s['high'][i] - s['low'][i] for i in range(3)] for s in (a, b)]
        slack = [min(.012, .1 * min(size[0][i], size[1][i])) for i in range(3)]      # a thin hinge leaf lying over a thin plate is not a frame
        flush = [abs(a['low'][i] - b['low'][i]) < slack[i] and abs(a['high'][i] - b['high'][i]) < slack[i] for i in range(3)]
        for t in range(3):
            u, v = [i for i in range(3) if i != t]
            if not flush[t]:
                continue
            for u, v in ((u, v), (v, u)):
                if size[0][u] > 1.3 * size[0][v] and size[1][v] > 1.3 * size[1][u] and size[0][t] < size[0][u] and size[1][t] < size[1][v]:
                    return True
                shared = min(a['high'][u], b['high'][u]) - max(a['low'][u], b['low'][u])
                if flush[v] and min(size[0][u], size[1][u]) > 1.3 * max(size[0][v], size[0][t]) and shared < .5 * min(size[0][u], size[1][u]):
                    return True
        return False

    skin = {o.name: next((m.material.name for m in o.material_slots if m.material), o.name) for o in objects}      # also between objects
    jointed = set(option('--jointed', '').split(','))
    for s in isles:      # only bars and plates: a shape that fills most of its own box
        bm = bmesh.new()
        points = [bm.verts.new(p) for p in s['pts']]
        for k in s['faces']:
            bm.faces.new([points[i] for i in k])
        box = math.prod(max(s['high'][i] - s['low'][i], 1e-6) for i in range(3))
        s['bar'] = not s['leaf'] and abs(bm.calc_volume()) > .7 * box and s['name'].split('.')[0] not in jointed and skin[s['name']] not in jointed
        bm.free()
    bars = [s for s in isles if s['bar']]
    joints = [(a, b) for i, a in enumerate(bars) for b in bars[i + 1:] if skin[a['name']] == skin[b['name']] and glued(a, b) and touching(a, b)]
    result('glued', joints, f'{len(joints)} joints ' + ' '.join(f"{a['name']} near ({', '.join(f'{(max(a['low'][i], b['low'][i]) + min(a['high'][i], b['high'][i])) / 2:.2f}' for i in range(3))})" for a, b in joints[:6]) if joints else '')

    solid = [s for s in isles if not s['leaf']]

    def inside(s, at):
        """odd number of walls on the way out"""
        d, count = Vector((.137, .211, .968)).normalized(), 0
        for _ in range(60):
            hit = s['tree'].ray_cast(at, d)[0]
            if not hit:
                break
            count, at = count + 1, hit + d * 1e-4
        return count % 2

    must, hidden = {k: float(v) for k, v in (q.split(':') for q in option('--show', '').split(',') if q)}, []
    unknown = set(must) - {s['name'].split('.')[0] for s in solid}
    assert not unknown, f'--show: no such group {unknown}'
    for s in solid:
        group = s['name'].split('.')[0]      # glass hides nothing, and in a pile (beans, hair) some always lie under others
        near = [q for q in solid if q is not s and 'Glass' not in q['name'] and (group in must or q['name'].split('.')[0] != group) and all(q['low'][i] < s['high'][i] and s['low'][i] < q['high'][i] for i in range(3))]
        middles = [sum((s['pts'][i] for i in k), Vector()) / len(k) for k in s['faces'][::max(1, len(s['faces']) // 60)]]
        out = 1 - sum(any(all(q['low'][i] < m[i] < q['high'][i] for i in range(3)) and inside(q, m) for q in near) for m in middles) / len(middles)
        if out < must.get(s['name'].split('.')[0], .02):
            hidden.append(f"{s['name']} at ({', '.join(f'{(a + b) / 2:.2f}' for a, b in zip(s['low'], s['high']))}) {out:.0%} outside")
    result('buried', hidden, f'{len(hidden)} parts: ' + ' '.join(hidden[:6]) if hidden else '')

    hang = option('--hang', 'floor')
    held = [i for i, s in enumerate(isles) if (s['low'][2] < low.z + .03 if hang == 'floor' else s['high'][1] > high.y - .03 if hang == 'wall' else s['high'][2] > high.z - .03)]
    loose, queue = set(range(len(isles))) - set(held), list(held)
    while queue:
        i = queue.pop()
        for j in [j for j in loose if touching(isles[i], isles[j])]:
            loose.discard(j)
            queue.append(j)
    result('floating', loose, ' '.join(f"{isles[i]['name']} at ({', '.join(f'{(a + b) / 2:.2f}' for a, b in zip(isles[i]['low'], isles[i]['high']))})" for i in sorted(loose)[:8]))

if option('--fit'):
    fit = json.load(open(option('--fit')))
    if 'max_size' in fit:
        result('fit size', any(a > b + .005 for a, b in zip(size, fit['max_size'])), f'{[round(x, 3) for x in size]} allowed {fit["max_size"]}')
    bad = []
    for s in fit.get('slots', []):
        at, box = Vector(s['at']), s['size']
        hit = tree.ray_cast(at + Vector((0, 0, box[2] / 2)), Vector((0, 0, -1)))[0]
        if not hit or abs(hit.z - at.z) > .02:
            bad.append(f'{s["at"]} stands {at.z - hit.z:.3f} off the surface' if hit else f'{s["at"]} has nothing under it')
        q = [at + Vector((i * box[0] / 2, j * box[1] / 2, .02 if k < 0 else box[2])) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        if tree.overlap(BVHTree.FromPolygons(q, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])):
            bad.append(f'{s["at"]} cuts into the model')
    result('fit slots', bad, '; '.join(bad[:6]) or f'{len(fit.get("slots", []))} slots')
print('RESULT', 'FAILED: ' + ', '.join(failed) if failed else 'all passed' + (' (flicker and fit only)' if '--sheets' in args else ''))
sys.exit(1 if failed else 0)
