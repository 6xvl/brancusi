"""blender -b --factory-startup -P model.py -- shelf|case OUTDIR
Builds one piece of shop furniture, 1 unit = 1 stud, front = -Y, floor z = 0. Unique pieces are unwrapped and baked
once; copies share their UVs. Saves NAME.blend and the raw bakes (pos, id, edge, ao) for paint.py."""
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Matrix, Vector
KIND, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
OUT = os.path.abspath(OUT); os.makedirs(OUT, exist_ok=True)
RES = 2048
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
pieces, copies = [], []          # (obj, group, paint id)

def finish(bm, name, group, bevel, seg=2):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(25)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 100
    bpy.ops.object.modifier_apply(modifier='wn')
    ob['group'] = group; ob['pid'] = len(pieces) + 1
    pieces.append(ob); return ob

def cube(bm, x0, x1, y0, y1, z0, z1):
    v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for f in ((0,1,3,2), (4,6,7,5), (0,4,5,1), (2,3,7,6), (0,2,6,4), (1,5,7,3)): bm.faces.new([v[i] for i in f])
    return v

def box(name, group, x, y, z, bevel=.02):
    bm = bmesh.new(); cube(bm, *x, *y, *z); return finish(bm, name, group, bevel)

def extrude(name, group, prof, x, bevel=.01):
    """prof = closed (y,z) outline, swept along x"""
    bm = bmesh.new(); a = [bm.verts.new((x[0], *p)) for p in prof]; b = [bm.verts.new((x[1], *p)) for p in prof]
    n = len(prof); bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i+1) % n], a[(i+1) % n]))
    return finish(bm, name, group, bevel)

def pan(name, group, x, y, z, wall=.05, up=.12, bevel=.015):
    """folded sheet: a box whose underside is hollow"""
    bm = bmesh.new(); cube(bm, *x, *y, *z); bm.faces.ensure_lookup_table()
    bm.normal_update(); f = min(bm.faces, key=lambda f: f.calc_center_median().z)
    bmesh.ops.inset_region(bm, faces=[f], thickness=wall, use_even_offset=True)
    for v in f.verts: v.co.z += up
    return finish(bm, name, group, bevel)

def cyl(name, group, c, r, z, n=20, bevel=.008, axis='z'):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=z[1]-z[0])
    if axis == 'y': bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi/2, 3, 'X'))
    off = Vector((c[0], c[1], (z[0]+z[1])/2)) if axis == 'z' else Vector((c[0], (z[0]+z[1])/2, c[1]))
    bmesh.ops.translate(bm, verts=bm.verts, vec=off); return finish(bm, name, group, bevel)

def copy(ob, loc=(0, 0, 0), mirror=False):
    o = ob.copy(); o.matrix_world = Matrix.Translation(loc) @ (Matrix.Scale(-1, 4, (1, 0, 0)) if mirror else Matrix())
    SC.collection.objects.link(o); copies.append(o); return o

def rail(half, name='Rail'):
    # label channel: the price tag sits between the two lips. z 0 = board top, y 0 = channel face
    p = [(.12,.005),(.12,-.16),(.05,-.16),(.05,-.43),(-.04,-.43),(-.04,-.395),(0,-.395),(0,-.005),(-.04,-.005),(-.04,.03),(.05,.03),(.05,.005)]
    return extrude(name, 'Rail', p, (-half, half), .006)

def railcap(half, at):
    c = box('RailCap', 'Rail', (half-.012, half+.035), (-.05, .13), (-.44, .04), .014)
    c.data.transform(Matrix.Translation(at)); copy(c, mirror=True); return c

if KIND == 'shelf':
    TOPS = [.54, 2.26, 4.01, 5.76]     # board tops
    up = box('Upright', 'Frame', (2.84, 3.03), (.68, .98), (.06, 7.50), .02); copy(up, mirror=True)
    leg = extrude('Leg', 'Frame', [(.675,.09),(.675,.50),(-.60,.50),(-.82,.34),(-.82,.09)], (2.85, 3.02), .018); copy(leg, mirror=True)
    for y in (-.66, .82):
        f = cyl('Foot', 'Dark', (2.935, y), .075, (0, .09)); copy(f, mirror=True)
    cap = box('TopBar', 'Frame', (-2.835, 2.835), (.72, .94), (7.285, 7.48), .03)
    pn = box('Panel', 'Panels', (0, 2.835), (.80, .865), (.54, 2.225), .016)
    bm = bmesh.new(); bm.from_mesh(pn.data)      # open at x 0, welds to its mirror copy
    for v in bm.verts:
        if v.co.x < .03: v.co.x = 0
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.x) < 1e-5 for v in f.verts)], context='FACES')
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5); bm.to_mesh(pn.data); bm.free()
    copy(pn, mirror=True)
    for i in range(1, 4): copy(pn, (0, 0, 1.685*i)); copy(pn, (0, 0, 1.685*i), True)
    bd = pan('Board', 'Boards', (-2.80, 2.80), (-.74, .785), (TOPS[1]-.17, TOPS[1]))
    rib = box('Rib', 'Boards', (-2.70, 2.70), (-.08, .16), (TOPS[1]-.10, TOPS[1]-.045), .012)
    br = extrude('Bracket', 'Frame', [(.69,.0),(-.58,.0),(-.72,-.03),(-.72,-.13),(-.40,-.17),(.50,-.36),(.69,-.36)], (2.806, 2.862), .01)
    br.data.transform(Matrix.Translation((0, 0, TOPS[1]-.012))); copy(br, mirror=True)
    rl = rail(2.87); rl.data.transform(Matrix.Translation((0, -.86, TOPS[1])))
    rc = railcap(2.87, (0, -.86, TOPS[1]))
    for t in TOPS[2:]:
        d = (0, 0, t-TOPS[1])
        copy(bd, d); copy(rib, d); copy(br, d); copy(br, d, True); copy(rl, d); copy(rc, d); copy(rc, d, True)
    d = (0, -.19, TOPS[0]-TOPS[1]); copy(rl, d); copy(rc, d); copy(rc, d, True)
    pan('Deck', 'Boards', (-2.83, 2.83), (-.93, .785), (TOPS[0]-.17, TOPS[0]))
    box('Kick', 'Dark', (-2.83, 2.83), (-.80, -.74), (.015, .40), .012)
else:
    W, D, FL = 1.93, .93, 2.66          # half width, half depth, height of the display floor
    box('Plinth', 'Dark', (-1.82, 1.82), (-.84, .88), (0, .19), .015)
    box('Cabinet', 'Body', (-W, W), (-.840, D), (.18, 2.235), .03)
    dr = box('Door', 'Body', (.012, 1.90), (-.890, -.835), (.215, 2.19), .018); copy(dr, mirror=True)
    tray = box('Tray', 'Body', (-W, W), (-.86, D), (2.245, FL), .02)
    rl = rail(W-.02); rl.data.transform(Matrix.Translation((0, -.90, FL-.02))); railcap(W-.02, (0, -.90, FL-.02))
    pu = box('Pull', 'Metal', (.10, .15), (-.949, -.914), (1.35, 1.95), .012); copy(pu, mirror=True)
    for z in (1.43, 1.87):
        s = cyl('PullPost', 'Metal', (.125, z), .018, (-.919, -.885), 12, .003, 'y'); copy(s, mirror=True)
    TOP = 4.82
    po = box('Post', 'Metal', (W-.085, W), (-D, -D+.085), (FL-.002, TOP), .014); copy(po, mirror=True)
    copy(po, (0, 2*D-.085, 0)); copy(po, (0, 2*D-.085, 0), True)
    sill = box('SillFront', 'Metal', (-W+.084, W-.084), (-D+.008, -D+.077), (FL-.002, FL+.07), .01)
    copy(sill, (0, 2*D-.085, 0)); copy(sill, (0, 0, TOP-FL-.07)); copy(sill, (0, 2*D-.085, TOP-FL-.07))
    ss = box('SillSide', 'Metal', (W-.077, W-.008), (-D+.084, D-.084), (FL-.002, FL+.07), .01); copy(ss, mirror=True)
    copy(ss, (0, 0, TOP-FL-.07)); copy(ss, (0, 0, TOP-FL-.07), True)
    box('Cap', 'Body', (-W-.015, W+.015), (-D-.015, D+.015), (TOP-.003, TOP+.20), .035)
    cyl('Lock', 'Metal', (0, FL+.30), .052, (-.935, -.875), 20, .008, 'y')
    ped = [box('Stand', 'Body', (.47-.40, .47+.40), (-.40, .40), (FL-.003, FL+.08), .02)]
    for x in (-1.42, -.47, 1.42): copy(ped[0], (x-.47, 0, 0))
    led = box('Led', 'Led', (-W+.12, W-.12), (-D+.10, -D+.15), (TOP-.035, TOP+.002), .008); copy(led, (0, 2*D-.25, 0))
    lv = box('LedSide', 'Led', (W-.135, W-.095), (-D+.10, -D+.14), (FL+.08, TOP-.08), .008); copy(lv, mirror=True)
    gl = box('GlassSide', 'Glass', (W-.055, W-.03), (-D+.06, D-.06), (FL+.05, TOP-.05), .004); copy(gl, mirror=True)
    box('GlassBack', 'Glass', (-W+.06, W-.06), (D-.055, D-.03), (FL+.05, TOP-.05), .004)
    box('GlassFrontL', 'Glass', (-W+.06, .06), (-D+.046, -D+.071), (FL+.05, TOP-.05), .004)
    box('GlassFrontR', 'Glass', (-.06, W-.06), (-D+.014, -D+.039), (FL+.05, TOP-.05), .004)

# ---- unwrap: one atlas for every piece
bpy.ops.object.select_all(action='DESELECT')
tex = [o for o in pieces if o['group'] not in ('Glass', 'Led')]
for o in tex:
    o.select_set(True); bpy.context.view_layer.objects.active = o
    o.data.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); 
bpy.ops.object.mode_set(mode='OBJECT')
for o in tex:                            # holes need pixels
    k = 1.7 if o.name == 'Panel' else 1
    uv = o.data.uv_layers[0].data
    for l in uv: l.uv *= k
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0035)
bpy.ops.object.mode_set(mode='OBJECT')

# ---- bakes
SC.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; break
    except TypeError: pass
pr.get_devices()
for d in pr.devices: d.use = d.type != 'CPU'
SC.cycles.device = 'GPU'
SC.render.bake.margin = 6; SC.render.bake.use_selected_to_active = False
def bake(name, kind, samples):
    img = bpy.data.images.new(name, RES, RES, float_buffer=True, alpha=True); img.colorspace_settings.name = 'Non-Color'
    img.generated_color = (0, 0, 0, 0)
    for o in tex:
        m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
        out = n.new('ShaderNodeOutputMaterial')
        if kind == 'ao':
            e = n.new('ShaderNodeBsdfDiffuse')
        else:
            e = n.new('ShaderNodeEmission'); g = n.new('ShaderNodeNewGeometry')
            if kind == 'pos': l.new(g.outputs['Position'], e.inputs[0])
            if kind == 'nrm': l.new(g.outputs['True Normal'], e.inputs[0])
            if kind == 'id': e.inputs[0].default_value = (o['pid']/64, 0, 0, 1)
            if kind == 'edge':
                b = n.new('ShaderNodeBevel'); b.samples = 8; b.inputs[0].default_value = .05
                v = n.new('ShaderNodeVectorMath'); v.operation = 'DOT_PRODUCT'
                l.new(b.outputs[0], v.inputs[0]); l.new(g.outputs['Normal'], v.inputs[1]); l.new(v.outputs['Value'], e.inputs[0])
        l.new(e.outputs[0], out.inputs[0])
        t = n.new('ShaderNodeTexImage'); t.image = img; n.active = t
        o.data.materials.clear(); o.data.materials.append(m)
    SC.cycles.samples = samples
    bpy.ops.object.select_all(action='DESELECT')
    for o in tex: o.select_set(True)
    bpy.context.view_layer.objects.active = tex[0]
    bpy.ops.object.bake(type='AO' if kind == 'ao' else 'EMIT', use_clear=True)
    a = np.empty(RES*RES*4, np.float32); img.pixels.foreach_get(a)
    np.save(os.path.join(OUT, f'{KIND}_{name}.npy'), a.reshape(RES, RES, 4)[:, :, :3 if kind in ('pos', 'nrm') else 1])
for o in pieces + copies:                # glass must not darken what is behind it
    if o['group'] in ('Glass', 'Led'): o.hide_render = True
bake('pos', 'pos', 1); bake('nrm', 'nrm', 1); bake('id', 'id', 1); bake('edge', 'edge', 16)
w = bpy.data.worlds.new('w'); SC.world = w; w.light_settings.distance = 1.2
bake('ao', 'ao', 64)
for o in pieces + copies: o.hide_render = False

# ---- one mesh per colour group
names = {o['pid']: o.name for o in pieces}; groups = {}
for o in pieces + copies:
    groups.setdefault(o['group'], []).append(o)
report = {}
for g, obs in groups.items():
    bm = bmesh.new()
    for o in obs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0: bmesh.ops.reverse_faces(t, faces=t.faces)
        me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); bm.from_mesh(me)
    if g == 'Panels': bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-4], dist=1e-4)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    me = bpy.data.meshes.new(g); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(f'{KIND}_{g}', me); SC.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.weight = 100; bpy.ops.object.modifier_apply(modifier='wn')
    me.calc_loop_triangles(); vs = [v.co for v in me.vertices]
    report[g] = dict(tris=len(me.loop_triangles), open_edges=open_e, lo=[round(min(v[i] for v in vs), 3) for i in range(3)], hi=[round(max(v[i] for v in vs), 3) for i in range(3)])
for o in pieces + copies: bpy.data.objects.remove(o)
json.dump(dict(ids=names, report=report), open(os.path.join(OUT, f'{KIND}.json'), 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'{KIND}.blend'))
for g, r in report.items(): print('GROUP', g, r)
print('TOTAL', sum(r['tris'] for r in report.values()))
