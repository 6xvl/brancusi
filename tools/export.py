"""Turn a finished model into files for an engine. Presets: roblox, unity, unreal, gltf (Godot, Blender, web, three.js).

    blender -b OUT/NAME.blend -P export.py -- DIR --preset unity [--colors Body=c9ccd0,Dark=2a2b30] [--screen Screen=ui.png] [--unit .28]

roblox   DIR/NAME.fbx, maps inside. Keeps 1 unit = 1 stud. Colours stay changeable in Studio, so --colors is not used. See roblox.md.
unity    DIR/NAME.fbx in metres + NAME_BaseColor, _Normal (OpenGL), _MetallicSmoothness, _Occlusion .png
unreal   DIR/NAME.fbx in metres + NAME_BaseColor, _Normal (DirectX), _ORM .png (red occlusion, green roughness, blue metal)
gltf     DIR/NAME.glb in metres, everything inside

All but roblox paint the --colors into the texture, so give the same list as to view.py. --unit = how many metres one model unit is
(.28 = people 1.4 m to 1.5 m tall at 5 units, the size of a Roblox character; .35 = people 1.75 m tall). Engine steps: engines.md.
"""
import json, os, shutil, sys, warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
import bpy
import numpy as np
from mathutils import Matrix

args = sys.argv[sys.argv.index('--') + 1:]


def option(name, default=''):
    return args[args.index(name) + 1] if name in args else default


preset, unit = option('--preset'), float(option('--unit', '.28'))
if preset not in ('roblox', 'unity', 'unreal', 'gltf'):
    sys.exit('say which engine: --preset roblox, unity, unreal or gltf')
folder, base = os.path.abspath(args[0]), os.path.splitext(bpy.data.filepath)[0]
name = os.path.basename(base)
os.makedirs(folder, exist_ok=True)
colours = dict(c.split('=') for c in option('--colors').split(',') if c)
pictures = dict(c.split('=', 1) for c in option('--screen').split(',') if c)
objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
role = {o: o.name.split('.')[0] for o in objects}
unknown = (set(colours) | set(pictures)) - set(role.values())
if unknown:
    sys.exit(f'no such colour group: {sorted(unknown)}, there is {sorted(set(role.values()))}')
leafy = {role[o]: os.path.join(os.path.dirname(bpy.data.filepath), o['cards']) for o in objects if 'cards' in o}
for group, path in leafy.items():
    if group in colours:
        sys.exit(f'{group}: leaf cards get their colours from spray() in paint.py, not from --colors')
    if not os.path.exists(path):
        sys.exit(f'{path} is missing: draw it with spray() in paint.py first')
    if preset in ('unity', 'unreal'):
        shutil.copy(path, folder)
painted = os.path.exists(base + '_color.png')


def to_linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def to_srgb(c):
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def read(kind):
    """the file's own numbers, first row at the bottom"""
    image = bpy.data.images.load(f'{base}_{kind}.png', check_existing=True)
    image.colorspace_settings.name, image.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)


def write(kind, a):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones((h, w), np.float32)])
    image = bpy.data.images.new(f'{name}_{kind}', w, h, alpha=True)
    image.colorspace_settings.name, image.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    image.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    image.filepath_raw, image.file_format = os.path.join(folder, f'{name}_{kind}.png'), 'PNG'
    image.save()
    return image.filepath_raw


files, textured = {}, set()
if painted and preset != 'roblox':
    info = json.load(open(base + '.json'))
    if 'groups' not in info:
        sys.exit('this model was saved by an older forge.py: run its model.py and paint.py again')
    sheet = not os.path.exists(base + '_id.npy')      # laid out by hand with trimsheet.py
    if sheet and read('color')[..., 3].min() < .99:
        sys.exit('this hand-laid sheet has clear parts, which only --preset roblox can fill. Paint every patch in its full colour (trimsheet.py, top) and export again')
    ids = np.zeros(read('color').shape[:2], int) if sheet else np.rint(np.load(base + '_id.npy')[..., 0]).astype(int)
    textured = set(info['groups'].values())
    missing = set() if sheet else textured - set(colours)
    if missing:
        sys.exit(f'this preset paints the colours into the texture: --colors needs {sorted(missing)} too')
    colour, rough, metal = read('color'), read('rough')[..., :1], read('metal')[..., :1]
    paint = np.full(ids.shape + (3,), .5)
    for pid, g in info['groups'].items():
        if not sheet:
            paint[ids == int(pid)] = rgb(colours[g])
    cover = colour[..., 3:]      # clear = the paint shows: what Roblox does live, done here once
    files['BaseColor'] = write('BaseColor', to_srgb(to_linear(colour[..., :3]) * cover + to_linear(paint) * (1 - cover)))
    normal = read('normal')[..., :3].copy()
    if preset == 'unreal':
        normal[..., 1] = 1 - normal[..., 1]      # DirectX: green points down
    files['Normal'] = write('Normal', normal)
    shade = np.ones(ids.shape + (1,)) if sheet else np.where(ids[..., None] > 0, np.load(base + '_ao.npy')[..., :1], 1)
    if preset == 'unity':
        files['MetallicSmoothness'] = write('MetallicSmoothness', np.dstack([metal, metal, metal, 1 - rough]))
        files['Occlusion'] = write('Occlusion', np.dstack([shade] * 3))
    else:
        files['ORM'] = write('ORM', np.dstack([shade, rough, metal]))


def picture(nodes, path, data=False):
    t = nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    if data:
        t.image.colorspace_settings.name = 'Non-Color'
    return t


def material(group):
    old = next((m for o in objects if role[o] == group for m in o.data.materials if m), None)
    known = old.node_tree.nodes.get('Principled BSDF') if old and old.node_tree else None
    flat = list(known.inputs['Base Color'].default_value) if known else [.8, .8, .8, 1]
    mat = bpy.data.materials.new(name if group in textured else group)
    mat.use_nodes, mat.use_backface_culling = True, True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    shader = n['Principled BSDF']
    plug = lambda out, into: l.new(out, shader.inputs[into])
    maps = None
    if group in leafy:
        shown = picture(n, os.path.join(folder, os.path.basename(leafy[group])) if preset in ('unity', 'unreal') else leafy[group])
        plug(shown.outputs[0], 'Base Color')
        if preset == 'gltf':      # rounded alpha = the exporter writes a cut-out, not slow blended glass
            cut = n.new('ShaderNodeMath')
            cut.operation = 'ROUND'
            l.new(shown.outputs['Alpha'], cut.inputs[0])
            plug(cut.outputs[0], 'Alpha')
        else:
            plug(shown.outputs['Alpha'], 'Alpha')
        shader.inputs['Roughness'].default_value = .75
    elif group in pictures:
        shown = picture(n, pictures[group])
        plug(shown.outputs[0], 'Base Color')
        plug(shown.outputs[0], 'Emission Color')
        shader.inputs['Emission Strength'].default_value = 1
    elif preset == 'roblox' and painted and group not in ('Glass', 'Led'):
        maps = {k: f'{base}_{k}.png' for k in ('color', 'rough', 'metal', 'normal')}
        c = picture(n, maps['color'])
        plug(c.outputs['Color'], 'Base Color')
        plug(c.outputs['Alpha'], 'Alpha')
        plug(picture(n, maps['rough'], True).outputs[0], 'Roughness')
        plug(picture(n, maps['metal'], True).outputs[0], 'Metallic')
    elif group in textured:
        maps = dict(normal=files['Normal'])
        plug(picture(n, files['BaseColor']).outputs[0], 'Base Color')
        if preset == 'gltf':
            split = n.new('ShaderNodeSeparateColor')
            l.new(picture(n, files['ORM'], True).outputs[0], split.inputs[0])
            plug(split.outputs[1], 'Roughness')
            plug(split.outputs[2], 'Metallic')
    else:
        if group in colours:
            flat = list(to_linear(rgb(colours[group]))) + [1]
        shader.inputs['Base Color'].default_value, shader.inputs['Roughness'].default_value = flat, .5
        if group == 'Glass':
            shader.inputs['Alpha'].default_value, shader.inputs['Roughness'].default_value = .15, .05
        if group == 'Led':
            shader.inputs['Emission Color'].default_value, shader.inputs['Emission Strength'].default_value = flat, 1
    if maps:
        bump = n.new('ShaderNodeNormalMap')
        l.new(picture(n, maps['normal'], True).outputs[0], bump.inputs['Color'])
        plug(bump.outputs[0], 'Normal')
    return mat


made = {}
for o in objects:
    key = name if role[o] in textured else role[o]      # every painted group shares one texture set, so one material is enough
    made[key] = made.get(key) or material(role[o])
for mesh in {o.data for o in objects}:
    group = next(role[o] for o in objects if o.data == mesh)
    mesh.materials.clear()
    mesh.materials.append(made[name if group in textured else group])
    if preset != 'roblox':
        mesh.transform(Matrix.Scale(unit, 4))
if preset in ('unity', 'unreal'):      # the FBX exporter's own triangles lose the normals: flat panels would show creases
    for mesh in {o.data for o in objects}:
        stand = bpy.data.objects.new('stand', mesh)
        bpy.context.scene.collection.objects.link(stand)
        cut = stand.modifiers.new('cut', 'TRIANGULATE')
        cut.keep_custom_normals = True
        done = bpy.data.meshes.new_from_object(stand.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for o in objects:
            if o.data == mesh:
                o.data = done
        bpy.data.objects.remove(stand)
bpy.ops.object.select_all(action='DESELECT')
for o in objects:
    for s in o.material_slots:
        s.link = 'DATA'
    if preset != 'roblox':
        o.matrix_world = Matrix.Translation(o.matrix_world.translation * (unit - 1)) @ o.matrix_world
    o.select_set(True)
target = os.path.join(folder, name + ('.glb' if preset == 'gltf' else '.fbx'))
if preset == 'gltf':
    bpy.ops.export_scene.gltf(filepath=target, export_format='GLB', use_selection=True, export_apply=True)
    for path in files.values():      # they are inside the .glb
        os.remove(path)
else:
    how = dict(roblox=dict(apply_scale_options='FBX_SCALE_UNITS', path_mode='COPY', embed_textures=True),
               unity=dict(apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, path_mode='RELATIVE'),
               unreal=dict(apply_scale_options='FBX_SCALE_NONE', path_mode='RELATIVE'))[preset]
    bpy.ops.export_scene.fbx(filepath=target, use_selection=True, object_types={'MESH'}, use_tspace=True, use_mesh_modifiers=True, **how)
corners = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
size = [max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3)]
if preset != 'roblox':
    size = [round(s, 3) for s in size]
print('EXPORT', preset, target, os.path.getsize(target) // 1024, 'KB, wide/deep/high', [round(s, 3) for s in size], 'studs' if preset == 'roblox' else 'metres')
if preset in ('unity', 'unreal'):
    print('MAPS', ', '.join(os.path.basename(f) for f in leafy.values()) + ' (cut-out),' if leafy else '', ', '.join(os.path.basename(f) for f in files.values()) or 'none')
