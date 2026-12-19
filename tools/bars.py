"""Reusable building pieces for Roblox: straight bars that stretch, one-piece corners that snap on.

    python bars.py pieces --out DIR            every piece in PIECES, as Kit.fbx + kit.json
    python bars.py pieces --out DIR --only FrameStraight,FrameCorner
    python bars.py pieces --out DIR --render   also kit.png, the pieces laid out on the floor
    python bars.py list                        names, sizes and bevels

Axes are the Roblox ones: x = length, y = up, z = out. The good side of a piece faces +z (corners: +x and +z).
Straights are 4 studs long along x and only their long edges are bevelled, so stretching x never deforms them.
Each mesh is centred on its own box. Edit PIECES to add one. Needs Blender 5.x (--blender or BLENDER).
"""
import argparse, json, math, os, shutil, subprocess, sys

LENGTH = 4
# name: (shape, sizes in studs, bevel)
PIECES = {
    # slab: depth, height, bevel at the top outside edge, bevel at the bottom outside edge
    'BaseStraight':   ('slab', (.36, 1.15, .03, 0)),
    'BaseCorner':     ('slab_corner', (.36, 1.15, .03, 0), 1.5, .03),      # leg length, corner radius
    'StripeStraight': ('slab', (.12, .4, .015, .015)),
    'StripeCorner':   ('slab_corner', (.12, .4, .015, .015), 1, .02),
    'CopingStraight': ('slab', (.74, .2, .025, .025)),
    'CopingCorner':   ('slab_corner', (.74, .2, .025, .025), 1.5, .03),
    'BandCorner':     ('slab_corner', (.5, 3.54, 0, 0), 1, .03),
    # bar: width, depth, bevel on all four long edges
    'FrameBar':       ('bar', .22, .54, .018),
    'PostBar':        ('bar', 1.15, 1.15, .028),
    # block: length, height, depth, bevel on every edge (so its length should not be stretched far)
    'StepBlock':      ('block', 6, .42, .45, .03),
    'Slab':           ('block', 6, .15, 1, .025),
    # frame: thickness, depth, bevel, leg past the opening corner. The corner is one solid piece.
    'FrameStraight':  ('frame', .5, 1, .03),
    'FrameCorner':    ('frame_corner', .5, 1, .03, 1),
}


def rounded(points, radius, which, steps=2):
    """Replace the chosen corners of a polygon by small arcs."""
    from mathutils import Vector
    out = []
    for i, point in enumerate(points):
        if i not in which:
            out.append(point)
            continue
        here = Vector(point)
        back = (Vector(points[i - 1]) - here).normalized()
        ahead = (Vector(points[(i + 1) % len(points)]) - here).normalized()
        for k in range(steps + 1):
            t = k / steps * math.pi / 2
            p = here + back * radius * (1 - math.sin(t)) + ahead * radius * (1 - math.cos(t))
            out.append((p.x, p.y))
    return out


def slab_profile(depth, height, top, bottom):
    """(z, y) outline. z = 0 is the outside face, negative goes into the wall."""
    box = [(-depth, 0), (0, 0), (0, height), (-depth, height)]
    out = [(-depth, 0)]
    out += rounded(box, bottom, {1})[1:-2] if bottom else [(0, 0)]
    out += rounded(box, top, {2})[2:-1] if top else [(0, height)]
    return out + [(-depth, height)]


def sweep(rings):
    """Join equal outlines into a closed solid."""
    k, n = len(rings[0]), len(rings)
    faces = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
             for i in range(n - 1) for j in range(k)]
    faces += [tuple(range(k)), tuple(range((n - 1) * k, n * k))]
    return [p for ring in rings for p in ring], faces


def slab_corner(profile, leg, radius, steps=2):
    """The slab's outline carried round a nearly sharp outside corner."""
    rows = []
    for z, y in profile:
        inset = -z
        r = max(radius - inset, 0)
        arc = [i / steps * math.pi / 2 for i in range(steps + 1)]
        row = [(-leg, -inset)]
        row += [(-inset - r + r * math.sin(t), -inset - r + r * math.cos(t)) for t in arc]
        row += [(-inset, -leg)]
        rows.append([(x, y, zz) for x, zz in row])
    k, m = len(rows), len(rows[0])
    faces = [(i * m + j, i * m + j + 1, ((i + 1) % k) * m + j + 1, ((i + 1) % k) * m + j)
             for i in range(k) for j in range(m - 1)]
    faces += [tuple(i * m for i in range(k)), tuple(i * m + m - 1 for i in range(k))]
    return [p for row in rows for p in row], faces


def shape(kind, *a):
    ends = (-LENGTH / 2, LENGTH / 2)
    if kind == 'slab':
        return sweep([[(x, y, z) for z, y in slab_profile(*a[0])] for x in ends])
    if kind == 'slab_corner':
        return slab_corner(slab_profile(*a[0]), a[1], a[2])
    if kind == 'bar':
        w, d, bevel = a
        outline = rounded([(-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2)], bevel, {0, 1, 2, 3})
        return sweep([[(x, y, z) for z, y in outline] for x in ends])
    if kind in ('frame', 'frame_corner'):
        t, d, bevel = a[:3]
        # (away from the opening, depth); the opening's corner sits at the origin
        outline = rounded([(0, -d / 2), (0, d / 2), (t, d / 2), (t, -d / 2)], bevel, {0, 1, 2, 3})
        if kind == 'frame':
            return sweep([[(x, u, v) for u, v in outline] for x in ends])
        leg = a[3]
        return sweep([[(-leg, u, v) for u, v in outline], [(u, u, v) for u, v in outline], [(u, -leg, v) for u, v in outline]])
    x, y, z = a[:3]      # block
    points = [(i * x / 2, j * y / 2, k * z / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    return points, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]


def build(name):
    import bmesh, bpy
    from mathutils import Matrix, Vector
    spec = PIECES[name]
    points, faces = shape(*spec)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -z, y) for x, y, z in points], [], faces)      # Roblox axes to Blender's
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(mesh)
    bm.free()
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if spec[0] == 'block':
        mod = obj.modifiers.new('bevel', 'BEVEL')
        mod.width, mod.segments = spec[4], 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    mod = obj.modifiers.new('normals', 'WEIGHTED_NORMAL')      # flat faces stay flat, bevels catch the light
    mod.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    uv = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(poly.normal[i]))
        i, j = [(1, 2), (0, 2), (0, 1)][axis]
        for loop in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.data[loop].uv = (co[i] / 4, co[j] / 4)
    low = [min(v.co[i] for v in mesh.vertices) for i in range(3)]
    high = [max(v.co[i] for v in mesh.vertices) for i in range(3)]
    centre = Vector([(a + b) / 2 for a, b in zip(low, high)])
    mesh.transform(Matrix.Translation(-centre))
    size = [high[i] - low[i] for i in range(3)]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    open_edges = sum(len(e.link_faces) != 2 for e in bm.edges)
    bm.free()
    info = {'c': [round(v, 4) for v in (centre.x, centre.z, -centre.y)], 's': [round(v, 4) for v in (size[0], size[2], size[1])]}
    print('PIECE', name, sum(len(p.vertices) - 2 for p in mesh.polygons), info, 'open', open_edges)
    assert open_edges == 0, name + ' has holes'
    return obj, info


def render(objects, path):
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    mat = bpy.data.materials.new('grey')
    mat.use_nodes = True
    mat.use_backface_culling = True      # Roblox draws one side only
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.35, .36, .38, 1)
    x = z = row = 0
    for obj in objects:
        obj.data.materials.append(mat)
        if x + obj.dimensions.x > 16:
            x, z, row = 0, z + row + 1.5, 0
        obj.location = (x + obj.dimensions.x / 2, z + obj.dimensions.y / 2, obj.dimensions.z / 2)
        x, row = x + obj.dimensions.x + 1, max(row, obj.dimensions.y)
    scene.world = bpy.data.worlds.new('w')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.8, .85, .95, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .5
    scene.view_settings.view_transform = 'Standard'
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.rotation_euler = 3, (math.radians(50), 0, math.radians(-50))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    for o in (sun, cam):
        scene.collection.objects.link(o)
    cam.location, target, cam.data.lens = Vector((8, -17, 15)), Vector((8, (z + row) / 2, 1)), 40
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera, scene.render.engine = cam, 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y, scene.render.filepath = 1500, 900, path
    bpy.ops.render.render(write_still=True)


def in_blender(out, names, draw):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    built = [build(n) for n in names]
    with open(os.path.join(out, 'kit.json'), 'w') as f:
        json.dump({o.name: i for o, i in built}, f, indent=1)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, 'Kit.fbx'), use_selection=True, object_types={'MESH'},
                             apply_scale_options='FBX_SCALE_UNITS')
    if draw:
        render([o for o, _ in built], os.path.join(out, 'kit.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list', help='names, sizes and bevels')
    p = sub.add_parser('pieces', help='build the pieces and export one FBX')
    p.add_argument('--out', required=True)
    p.add_argument('--only', help='comma separated piece names')
    p.add_argument('--render', action='store_true', help='also draw kit.png')
    p.add_argument('--blender', default=os.environ.get('BLENDER') or shutil.which('blender'))
    a = ap.parse_args()
    if a.cmd == 'list':
        for name, spec in PIECES.items():
            print(f'{name:16}', *spec)
        return
    if not a.blender:
        sys.exit('Blender not found: put it on PATH, set BLENDER or pass --blender')
    names = a.only.split(',') if a.only else list(PIECES)
    unknown = [n for n in names if n not in PIECES]
    if unknown:
        sys.exit('unknown piece: ' + ', '.join(unknown))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    run = subprocess.run([a.blender, '-b', '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', out, ','.join(names), str(int(a.render))],
                         capture_output=True, text=True)
    print('\n'.join(l for l in run.stdout.splitlines() if l.startswith('PIECE')))
    if run.returncode:
        sys.exit(run.stdout[-1500:] + run.stderr[-1500:])


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        out, names, draw = sys.argv[sys.argv.index('--') + 1:]
        in_blender(out, names.split(','), draw == '1')
    else:
        main()
