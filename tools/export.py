"""blender -b OUT/NAME.blend -P export.py -- FILE.fbx      forge.py prop -> FBX with its four maps inside. 1 unit = 1 stud."""
import os, sys
import bpy

target = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
base = os.path.splitext(bpy.data.filepath)[0]
bpy.ops.object.select_all(action='DESELECT')
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    o.select_set(True)
    mat = bpy.data.materials.new(o.name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    shader = n['Principled BSDF']
    if os.path.exists(base + '_color.png') and o.name not in ('Glass', 'Led'):
        for kind, socket in (('color', 'Base Color'), ('rough', 'Roughness'), ('metal', 'Metallic'), ('normal', None)):
            t = n.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(f'{base}_{kind}.png', check_existing=True)
            if kind != 'color':
                t.image.colorspace_settings.name = 'Non-Color'
            if socket:
                l.new(t.outputs['Color'], shader.inputs[socket])
            else:
                bump = n.new('ShaderNodeNormalMap')
                l.new(t.outputs['Color'], bump.inputs['Color'])
                l.new(bump.outputs[0], shader.inputs['Normal'])
            if kind == 'color':
                l.new(t.outputs['Alpha'], shader.inputs['Alpha'])
    o.data.materials.clear()
    o.data.materials.append(mat)
bpy.ops.export_scene.fbx(filepath=target, use_selection=True, object_types={'MESH'}, apply_scale_options='FBX_SCALE_UNITS',
                         path_mode='COPY', embed_textures=True, use_tspace=True, use_mesh_modifiers=True)
print('EXPORT', target, os.path.getsize(target) // 1024, 'KB')
