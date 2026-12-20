"""Pictures the way a game engine draws: only the front of each face.

    blender -b FILE.blend -P view.py -- OUTDIR [--shots front,side,back,under,corner] [--colors Frame=e9dfc9,Rail=228c84]
            [--cam NAME:x,y,z:tx,ty,tz[:lens]]... [--person] [--close] [--pink] [--screen Screen=ui.png,...] [--floor 1b2c44]

Cameras use the .blend's axes: front is -Y, up is Z (a plan's x, y up, z is written x, -z, y here). --person adds a 5 stud body.
Maps made by paintkit.py (NAME_color.png ... beside the .blend) are used when they are there.
--screen shows a picture on a group whose faces have their own 0..1 UV (monitors, signs). --floor colours the ground.
--close: the way a player walks round it: 8 sides at eye height, top and underneath, and the front and back cut into squares seen
from 3 studs. Everything lands on close.png in one sheet; open the single pictures of anything that looks odd.
--pink: everything behind the model glows pink and nothing is lit. Use it from INSIDE a closed room with --cam: pink = a gap.
For a snap kit the floor, ceiling and openings are closed for you. Prints the pixel count and exits 1 if there is any.
"""
import json, math, os, sys, warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)      # keeps the log short
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import use_gpu

args = sys.argv[sys.argv.index('--') + 1:]
out = os.path.abspath(args[0])
os.makedirs(out, exist_ok=True)


def option(name, default=''):
    return args[args.index(name) + 1] if name in args else default


pink = '--pink' in args
colours = dict(c.split('=') for c in option('--colors').split(',') if c)
pictures = dict(c.split('=', 1) for c in option('--screen').split(',') if c)
scene = bpy.context.scene
base = os.path.join(os.path.dirname(bpy.data.filepath), scene.get('maps') or os.path.splitext(os.path.basename(bpy.data.filepath))[0])      # an exploded file uses the maps of its model
PALETTE = ['e9e5da', '228c84', '9a9ca2', '2f3036', 'd9a441', 'b8604d']


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c] + [1]


def leaf(name, path):
    """A leaf or hair card as an engine draws it: fronts only (f.cards gives every card two), cut out at half cover."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    shader = n['Principled BSDF']
    shader.inputs['Roughness'].default_value, shader.inputs['Base Color'].default_value = .75, linear('3f6b3a')
    if os.path.exists(path):
        t, cut = n.new('ShaderNodeTexImage'), n.new('ShaderNodeMath')
        t.image, cut.operation = bpy.data.images.load(path, check_existing=True), 'GREATER_THAN'
        t.image.alpha_mode = 'CHANNEL_PACKED'
        l.new(t.outputs['Color'], shader.inputs['Base Color'])
        l.new(t.outputs['Alpha'], cut.inputs[0])
        l.new(cut.outputs[0], shader.inputs['Alpha'])
    side, geo, nothing = n.new('ShaderNodeMixShader'), n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeBsdfTransparent')
    l.new(geo.outputs['Backfacing'], side.inputs[0])
    l.new(shader.outputs[0], side.inputs[1])
    l.new(nothing.outputs[0], side.inputs[2])
    l.new(side.outputs[0], n['Material Output'].inputs[0])
    return mat


def material(name, colour, textured=False, glass=False, glow=False, picture=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    shader, end = n['Principled BSDF'], n['Material Output']
    shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = colour, .5
    if glow:
        shader.inputs['Emission Color'].default_value, shader.inputs['Emission Strength'].default_value = colour, 4
    if picture:
        shown = n.new('ShaderNodeTexImage')
        shown.image = bpy.data.images.load(os.path.abspath(picture))
        l.new(shown.outputs[0], shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value, shader.inputs['Base Color'].default_value = .85, (.01, .01, .01, 1)
        shader.inputs['Roughness'].default_value = .25
    if textured:
        def image(kind):
            t = n.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(f'{base}_{kind}.png', check_existing=True)
            if kind == 'color':
                t.image.alpha_mode = 'CHANNEL_PACKED'
            else:
                t.image.colorspace_settings.name = 'Non-Color'
            return t
        c, mix = image('color'), n.new('ShaderNodeMix')      # what SurfaceAppearance does in Overlay mode
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value = colour
        l.new(c.outputs['Alpha'], mix.inputs[0])
        l.new(c.outputs['Color'], mix.inputs[7])
        l.new(mix.outputs[2], shader.inputs['Base Color'])
        l.new(image('rough').outputs[0], shader.inputs['Roughness'])
        l.new(image('metal').outputs[0], shader.inputs['Metallic'])
        bump = n.new('ShaderNodeNormalMap')
        l.new(image('normal').outputs[0], bump.inputs['Color'])
        l.new(bump.outputs[0], shader.inputs['Normal'])
    surface = shader.outputs[0]
    if pink:
        flat = n.new('ShaderNodeEmission')
        flat.inputs[0].default_value = (.2, .2, .2, 1)
        surface = flat.outputs[0]
    elif glass:
        shine, tint, mix = n.new('ShaderNodeBsdfGlossy'), n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeMixShader')
        shine.inputs['Roughness'].default_value, mix.inputs[0].default_value = .02, .04
        l.new(tint.outputs[0], mix.inputs[1])
        l.new(shine.outputs[0], mix.inputs[2])
        surface = mix.outputs[0]
    side, geo, nothing = n.new('ShaderNodeMixShader'), n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeBsdfTransparent')
    ray, both = n.new('ShaderNodeLightPath'), n.new('ShaderNodeMath')      # back faces are missing for the eye only: they still hold the light back
    both.operation = 'MULTIPLY'
    l.new(geo.outputs['Backfacing'], both.inputs[0])
    l.new(ray.outputs['Is Camera Ray'], both.inputs[1])
    l.new(both.outputs[0], side.inputs[0])
    l.new(surface, side.inputs[1])
    l.new(nothing.outputs[0], side.inputs[2])
    l.new(side.outputs[0], end.inputs[0])
    return mat


objects = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
role_of = {o: o.get('group') or o.name.split('.')[0] for o in objects}
roles, mats = sorted(set(role_of.values())), {}
for o, role in role_of.items():
    if role not in mats:
        old = o.material_slots[0].material if o.material_slots else None
        shown = old.node_tree.nodes.get('Principled BSDF') if old and old.node_tree else None
        own = list(shown.inputs['Base Color'].default_value) if shown and '_' in role else linear(PALETTE[roles.index(role) % len(PALETTE)])
        plain = role in ('Glass', 'Led')
        mats[role] = leaf(role, os.path.join(os.path.dirname(bpy.data.filepath), o['cards'])) if 'cards' in o else material(role, linear(colours[role]) if role in colours else own, os.path.exists(base + '_color.png') and not plain and role not in pictures, role == 'Glass', role == 'Led', pictures.get(role))
    if not o.material_slots:
        o.data.materials.append(None)
    for s in o.material_slots:
        s.link = 'OBJECT'
        s.material = mats[role]
unknown = set(colours) - set(roles)
assert not unknown, f'no such colour group: {unknown}, there is {roles}'
assert not any(role_of[o] in colours for o in objects if 'cards' in o), 'leaf cards get their colours from spray() in paint.py, not from --colors'
corners = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
low, high = [Vector([f(c[i] for c in corners) for i in range(3)]) for f in (min, max)]
mid, size = (low + high) / 2, high - low


def slab(x, y, z, colour=option('--floor', 'b98f62')):
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in (x, y, z)])
    o = bpy.context.object
    o.scale = [b - a for a, b in (x, y, z)]
    o.data.materials.append(material('slab', linear(colour)))
    return o


scene.world = bpy.data.worlds.new('view')
scene.world.use_nodes = True
sky = scene.world.node_tree.nodes['Background']
place = os.path.join(os.path.dirname(bpy.data.filepath), 'place.json')
reach = max(size) * 3
if pink:
    sky.inputs[0].default_value, sky.inputs[1].default_value = (1, 0, 1, 1), 1
    if os.path.exists(place):
        slab((low.x - 1, high.x + 1), (low.y - 1, high.y + 1), (-.4, 0))
        slab((low.x - 1, high.x + 1), (low.y - 1, high.y + 1), (high.z - .02, high.z + .4))
        kit = json.load(open(place))
        t = kit['pieces'].get('FrameStraight', dict(size=[4, .4, 1]))['size'][1]
        for p in kit['place']:      # plug each opening in the middle of its frame, up to the frame's inner faces only
            if p['piece'] == 'FrameStraight' and p['roll'] == 0:
                wide, deep = p['length'] * 2 + 2 * t + .01, .05
                x, y = (wide, deep) if p['turn'] % 180 == 0 else (deep, wide)
                slab((p['x'] - x, p['x'] + x), (-p['z'] - y, -p['z'] + y), (-.1, p['y'] - t / 2 + .01))
else:
    sky.inputs[0].default_value, sky.inputs[1].default_value = (.75, .82, .9, 1), .5
    ground = slab((mid.x - reach, mid.x + reach), (mid.y - reach, mid.y + reach), (low.z - .1, low.z))
    if '--person' in args:
        x, y = high.x + 2.6, mid.y
        for a in (((x - 1, x + 1), (y - .5, y + .5), (2, 4)), ((x - 2, x - 1.03), (y - .5, y + .5), (2, 4)), ((x + 1.03, x + 2), (y - .5, y + .5), (2, 4)),
                  ((x - 1, x - .03), (y - .5, y + .5), (0, 2)), ((x + .03, x + 1), (y - .5, y + .5), (0, 2)), ((x - .6, x + .6), (y - .6, y + .6), (4.05, 5.2))):
            slab(*a, colour='b0b4ba')
    span = max(size.length, 3)
    for at, power in (((-.6, -1.4, 1.5), 13), ((1.2, -.8, 1.2), 8), ((.2, 1.5, 1.2), 6)):
        lamp = bpy.data.lights.new('a', 'AREA')
        lamp.energy, lamp.size, lamp.color = power * span * span, span * .6, (1, .97, .92)
        o = bpy.data.objects.new('a', lamp)
        o.location = mid + Vector(at) * span
        o.rotation_euler = (mid - o.location).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(o)

camera = bpy.data.objects.new('view', bpy.data.cameras.new('view'))
scene.collection.objects.link(camera)
scene.camera = camera
use_gpu(scene)
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.transparent_max_bounces = (1, False, 24) if pink else (64, True, 96 if any('cards' in o for o in objects) else 24)
scene.view_settings.view_transform = 'Raw' if pink else 'Standard'
scene.render.resolution_x, scene.render.resolution_y = 1400, 900
camera.data.clip_start, camera.data.clip_end = .02, reach * 10
WAYS = {'front': (-.45, -1, .3), 'side': (1, -.5, .25), 'back': (.5, 1, .35), 'under': (-.6, -1, -.25), 'corner': (-.6, -.75, .5)}
shots, bad = [], 0
for name in filter(None, option('--shots', '' if '--cam' in args else 'front,side,back,under,corner').split(',')):
    way = Vector(WAYS[name]).normalized()
    if name == 'corner':
        target = Vector((low.x, low.y, high.z)) + Vector((size.x, size.y, -size.z)) * .12
        shots.append((name, target + way * max(size.length * .4, 1), target, 45))
    else:
        eye = mid + way * size.length * 1.75
        eye.z = max(eye.z, low.z + .12)
        shots.append((name, eye, mid, 42))
for i, a in enumerate(args):
    if a == '--cam':
        name, eye, target, *lens = args[i + 1].split(':')
        shots.append((name, Vector(map(float, eye.split(','))), Vector(map(float, target.split(','))), float(lens[0]) if lens else 24))
sheet = []
if '--close' in args:
    shots = []
    for i, word in enumerate(('front', 'frontright', 'right', 'backright', 'back', 'backleft', 'left', 'frontleft')):
        a = math.radians(45 * i)
        eye = mid + Vector((math.sin(a), -math.cos(a), 0)) * size.length * 1.6
        eye.z = min(low.z + 4.5, high.z + size.length * .6)      # a character's eyes
        shots.append((word, eye, mid, 42))
    shots.append(('top', mid + Vector((.01, -.3, 1)) * size.length * 1.6, mid, 42))
    shots.append(('under', mid + Vector((.3, -.6, -1)) * size.length * 1.6, mid, 42))
    wide, tall = [max(1, min(3, math.ceil(s / 2.4))) for s in (size.x, size.z)]
    for word, sign, edge in (('near', -1, low.y), ('rear', 1, high.y)):
        for row in range(tall):
            for col in range(wide):
                at = Vector((low.x + size.x * (col + .5) / wide, edge, high.z - size.z * (row + .5) / tall))
                shots.append((f'{word}{row}{col}', at + Vector((.5 * (-1 if col % 2 else 1), sign * 3, .5)), at, 36))
inside_lamp = None
if not pink:      # a roofed room would be black: a soft lamp goes where the camera stands
    data = bpy.data.lights.new('room', 'POINT')
    data.shadow_soft_size, data.color = 1, (1, .95, .88)
    inside_lamp = bpy.data.objects.new('room', data)
    scene.collection.objects.link(inside_lamp)
for name, eye, target, lens in shots:
    if inside_lamp:
        indoors = all(low[i] < eye[i] < high[i] for i in range(3))
        inside_lamp.location = Vector(eye) + Vector((0, 0, min(1, (high.z - eye[2]) / 2)))
        inside_lamp.data.energy = 7 * (Vector(target) - Vector(eye)).length ** 2 if indoors else 0
    camera.location, camera.data.lens = eye, lens
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(out, name + '.png')
    if '--close' in args:
        ground.hide_render = name == 'under'
    bpy.ops.render.render(write_still=True)
    if pink:
        image = bpy.data.images.load(scene.render.filepath)
        a = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(a)
        a = a.reshape(-1, 4)
        count = int(((a[:, 0] > .5) & (a[:, 1] < .15)).sum())
        bad += count
        print('PINK', name, count, 'pixels')
    else:
        print('VIEW', scene.render.filepath)
        if '--close' in args:
            image = bpy.data.images.load(scene.render.filepath)
            a = np.empty(len(image.pixels), np.float32)
            image.pixels.foreach_get(a)
            sheet.append(a.reshape(900, 1400, 4)[::2, ::2])
            bpy.data.images.remove(image)
if sheet:
    sheet += [np.ones_like(sheet[0])] * (-len(sheet) % 4)
    rows = [np.concatenate(sheet[i:i + 4], 1) for i in range(0, len(sheet), 4)]
    whole = np.concatenate(rows[::-1], 0)      # pictures start at the bottom row
    image = bpy.data.images.new('close', whole.shape[1], whole.shape[0])
    image.pixels.foreach_set(whole.ravel())
    image.filepath_raw, image.file_format = os.path.join(out, 'close.png'), 'PNG'
    image.save()
    print('SHEET', image.filepath_raw)
sys.exit(1 if bad else 0)
