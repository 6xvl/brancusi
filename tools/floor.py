"""Lay a patterned floor piece (carpet, path, tiled area) as two flat meshes: one field, one border traced round it.

    blender -b --python-exit-code 3 -P floor.py -- plan.json OUT [--look TEXTURES]

plan.json, sizes in studs, seen from above (x right, y away from the front):
    outline  corners in order. Run it under whatever it meets (door, skirting, counter), never up to it
    open     numbers of the outline edges that get no border (0 = first corner to second), such as the line under a door
    border   width of the border strip          centre  how far its motif's middle lies from the inner edge
    motif    length of one motif                strip   length of border shown by one height of the border picture
    tile     [w, h] of floor shown by one field picture, minus h = upside down          origin  [x, y] where a tile starts

The field gets one pattern in floor coordinates, so it cannot break where two arms meet. The border is folded at every corner with a
motif exactly on the fold. Exits 1, without a file, when an arm is too thin or a motif would be stretched more than 12%.
Border picture: across = inner edge to outer edge, up = along, first motif centred on the picture's edge.
--look DIR also renders look.png with DIR/field_*.png and DIR/border_*.png (color, normal, rough).
"""
import json, math, os, sys
import bpy, bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

args = sys.argv[sys.argv.index('--') + 1:]
plan, out = json.load(open(args[0])), args[1]
B, MOTIF, STRIP = plan['border'], plan['motif'], plan['strip']
TILE, ORIGIN, CENTRE = plan['tile'], plan.get('origin', [0, 0]), plan.get('centre', B / 2)
corners = [Vector(p) for p in plan['outline']]
count, bare = len(corners), set(plan.get('open', []))
problems = []


def area(points):
    return sum(a.x * b.y - b.x * a.y for a, b in zip(points, points[1:] + points[:1])) / 2


if area(corners) < 0:                                       # work anticlockwise, so inward is always to the left
    corners.reverse()
    bare = {(count - 2 - i) % count for i in bare}
along = [(corners[(i + 1) % count] - corners[i]).normalized() for i in range(count)]
inward = [Vector((-d.y, d.x)) for d in along]


def moved(i, depth):
    """Corner i with both of its edges pushed inward; a bare edge stays where it is."""
    before = (i - 1) % count
    a, b = (0 if before in bare else depth), (0 if i in bare else depth)
    turn = along[before].cross(along[i])
    if abs(turn) < 1e-6:
        return corners[i] + inward[i] * b
    return corners[i] + (along[i] * a - along[before] * b) / turn


inner, middle = [moved(i, B) for i in range(count)], [moved(i, B - CENTRE) for i in range(count)]
strips = []
for i in range(count):
    k = (i + 1) % count
    if (inner[k] - inner[i]).dot(along[i]) <= 0:
        problems.append(f'edge {i} is too short for a {B} border: the two folds cross')
    if i in bare:
        continue
    at = lambda p: (p - corners[i]).dot(along[i])
    first, last = at(middle[i]), at(middle[k])
    loose = (i - 1) % count in bare or k in bare            # runs under something: keep the true motif length
    step = MOTIF if loose else (last - first) / max(1, round((last - first) / MOTIF))
    if abs(step / MOTIF - 1) > .12:
        problems.append(f'edge {i} stretches the motif to {step / MOTIF:.0%}: make it {round((last - first) / MOTIF) * MOTIF - (last - first):+.2f} longer')
    start = last if (i - 1) % count in bare else first
    strips.append([(p, (side, (at(p) - start) / step * MOTIF / STRIP)) for p, side in
                   ((corners[i], 1), (corners[k], 1), (inner[k], 0), (inner[i], 0))])
field = [[(p, ((p.x - ORIGIN[0]) / TILE[0], (p.y - ORIGIN[1]) / TILE[1])) for p in inner]]
if not problems and abs(area(inner) + sum(area([p for p, _ in s]) for s in strips) - area(corners)) > .001:
    problems.append('field and border do not add up to the outline: an arm is thinner than two borders')
if problems:
    print('\n'.join('FLOOR FAIL ' + p for p in problems))
    sys.exit(1)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def mesh(name, faces):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    for face in faces:
        spots, uvs = [p for p, _ in face], [c for _, c in face]
        # Delaunay, because bmesh's own triangulation folds faces over on outlines with inner corners in one line
        _, _, triangles, came_from, _, _ = delaunay_2d_cdt(spots, [], [list(range(len(spots)))], 1, 1e-6)
        verts = [bm.verts.new((*p, 0)) for p in spots]
        for triangle in triangles:
            ids = [came_from[v][0] for v in triangle]
            for loop, n in zip(bm.faces.new([verts[n] for n in ids]).loops, ids):
                loop[uv].uv = uvs[n]
    bm.normal_update()
    whole = sum(area([p for p, _ in face]) for face in faces)
    if any(f.normal.z < .99 for f in bm.faces) or abs(sum(f.calc_area() for f in bm.faces) - whole) > .001:
        print('FLOOR FAIL faces overlap or look down')
        sys.exit(1)
    print('FLOOR', name, len(bm.faces), 'triangles')
    bm.to_mesh(me)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


parts = [mesh('Field', field), mesh('Border', strips)]
xs, ys = [p.x for p in corners], [p.y for p in corners]
print(f'FLOOR middle {(min(xs) + max(xs)) / 2:.3f} {(min(ys) + max(ys)) / 2:.3f} size {max(xs) - min(xs):.3f} {max(ys) - min(ys):.3f}')
os.makedirs(out, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=os.path.join(out, 'floor.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_UNITS')

if '--look' in args:
    maps = args[args.index('--look') + 1]
    for ob in parts:
        m = bpy.data.materials.new(ob.name)
        m.use_nodes = True
        t, shader = m.node_tree, m.node_tree.nodes['Principled BSDF']
        for kind, socket in (('color', 'Base Color'), ('rough', 'Roughness'), ('normal', 'Normal')):
            n = t.nodes.new('ShaderNodeTexImage')
            n.image = bpy.data.images.load(os.path.abspath(os.path.join(maps, f'{ob.name.lower()}_{kind}.png')))
            source = n.outputs[0]
            if kind != 'color':
                n.image.colorspace_settings.name = 'Non-Color'
            if kind == 'normal':
                bump = t.nodes.new('ShaderNodeNormalMap')
                t.links.new(source, bump.inputs['Color'])
                source = bump.outputs[0]
            t.links.new(source, shader.inputs[socket])
        ob.data.materials.append(m)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    scene.world = scene.world or bpy.data.worlds.new('World')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .5, 1)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy, sun.rotation_euler = 2, (.9, 0, .6)
    camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(sun)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type, camera.data.ortho_scale = 'ORTHO', max(max(xs) - min(xs), max(ys) - min(ys)) * 1.05
    camera.location = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 50)
    scene.render.resolution_x = scene.render.resolution_y = 1600
    scene.render.filepath = os.path.abspath(os.path.join(out, 'look.png'))
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, 'floor.blend')))
