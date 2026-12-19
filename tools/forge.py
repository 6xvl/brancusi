"""Build a hard-surface prop from real construction parts, unwrap it, bake it, join it by colour.

Import it from a model script started with Blender (see ../examples/crate.py):
    import sys; sys.path.insert(0, TOOLS); from forge import Forge
    f = Forge('crate', OUT)
    f.box('Post', 'Frame', (x0, x1), (y0, y1), (z0, z1))      # name = paint id, group = one colour = one mesh
    f.save()                                                   # OUT/crate.blend, crate.json, baked crate_*.npy for painting

A person is 5 units tall (1 unit = 1 Roblox stud; export.py turns it into metres), floor z = 0, front = -Y. Groups named in `clear` (Glass, Led)
get no texture. copy() repeats a part without using more texture: every bolt, board and rail shares one painted original.
"""
import json, math, os
import bmesh, bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Matrix, Vector


def use_gpu(scene):
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            break
        except TypeError:
            continue
    cards = [d for d in prefs.devices if d.type != 'CPU']
    for d in prefs.devices:
        d.use = d.type != 'CPU' or not cards
    scene.cycles.device = 'GPU' if cards else 'CPU'


def _apart(strips, gap=.004, rounds=24):
    """Moves sheets that lie in one and the same place away from each other: they would flicker."""
    for turn in range(rounds):
        points, tris, owner = [], [], []
        for k, s in enumerate(strips):
            base, wide = len(points), len(s[0])
            points += [p for r in s for p in r]
            for i in range(len(s) - 1):
                for j in range(wide - 1):
                    a = base + i * wide + j
                    tris += [(a, a + 1, a + wide + 1), (a, a + wide + 1, a + wide)]
                    owner += [k, k]
        tree, move = BVHTree.FromPolygons(points, tris), {}
        for (a, b, c), k in zip(tris, owner):
            a, b, c = points[a], points[b], points[c]
            n = (b - a).cross(c - a).normalized()
            for u, v in ((1 / 3, 1 / 3), (.1, .1), (.8, .1), (.1, .8), (.45, .45), (.05, .45), (.45, .05)):
                for _, m, other, _ in tree.find_nearest_range(a + (b - a) * u + (c - a) * v, .0013):
                    if owner[other] < k and abs(m.dot(n)) > .998:
                        move[k] = n * gap * (1 + .37 * (turn % 5)) * (-1 if turn % 2 else 1)
        if not move:
            break
        strips = [[[p + move[k] for p in r] for r in s] if k in move else s for k, s in enumerate(strips)]
    return strips


class Forge:
    def __init__(self, name, out, clear=('Glass', 'Led'), res=2048):
        self.name, self.out, self.clear, self.res = name, os.path.abspath(out), clear, res
        self.parts, self.copies, self.detail, self.leafy = [], [], {}, {}
        os.makedirs(self.out, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene

    # ---- shapes. bevel .01-.035, smaller on small parts; 0 only where the edge is buried in another part
    def finish(self, bm, name, group, bevel, segments=2):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel:
            edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(25)]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments, profile=.5, affect='EDGES', clamp_overlap=True)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new('normals', 'WEIGHTED_NORMAL')      # flat stays flat, the bevel catches the light
        mod.keep_sharp, mod.weight = True, 100
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj['group'], obj['pid'] = group, len(self.parts) + 1
        self.parts.append(obj)
        return obj

    @staticmethod
    def _cube(bm, x, y, z):
        v = [bm.verts.new((i, j, k)) for i in x for j in y for k in z]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([v[i] for i in f])

    def box(self, name, group, x, y, z, bevel=.02):
        bm = bmesh.new()
        self._cube(bm, x, y, z)
        return self.finish(bm, name, group, bevel)

    def extrude(self, name, group, outline, x, bevel=.01):
        """outline = closed (y, z) list, carried along x. Brackets, rails, legs, folded metal."""
        bm = bmesh.new()
        a, b = [[bm.verts.new((i, *p)) for p in outline] for i in x]
        bm.faces.new(a)
        bm.faces.new(b[::-1])
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((a[i], b[i], b[j], a[j]))
        return self.finish(bm, name, group, bevel)

    def pan(self, name, group, x, y, z, wall=.05, up=.12, bevel=.015):
        """A folded sheet: a box with a hollow underside and a flat rim. Shelf boards, trays, lids."""
        bm = bmesh.new()
        self._cube(bm, x, y, z)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        floor = min(bm.faces, key=lambda f: f.calc_center_median().z)
        bmesh.ops.inset_region(bm, faces=[floor], thickness=wall, use_even_offset=True)
        rim = list(floor.verts)
        top = [bm.verts.new((v.co.x, v.co.y, v.co.z + up)) for v in rim]      # moving the inset face alone leaves a knife edge
        bm.faces.remove(floor)
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            bm.faces.new((rim[i], rim[j], top[j], top[i]))
        bm.faces.new(top)
        return self.finish(bm, name, group, bevel)

    def cyl(self, name, group, centre, radius, span, axis='z', segments=20, bevel=.008):
        """centre = the two coordinates across the axis, in x, y, z order; span = from, to along it."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=span[1] - span[0])
        if axis != 'z':
            bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X' if axis == 'y' else 'Y'))
        mid = list(centre)
        mid.insert('xyz'.index(axis), sum(span) / 2)
        bmesh.ops.translate(bm, verts=bm.verts, vec=mid)
        return self.finish(bm, name, group, bevel)

    def taper(self, name, group, bottom, top, bevel=.015):
        """A leg that narrows or leans. bottom, top = (centre x, centre y, width x, width y, z)."""
        bm, rings = bmesh.new(), []
        for x, y, w, d, z in (bottom, top):
            rings.append([bm.verts.new((x + i * w / 2, y + j * d / 2, z)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[1])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
        return self.finish(bm, name, group, bevel)

    def lathe(self, name, group, centre, profile, segments=40, smooth=50):
        """A round part turned about z: seat, cushion, knob, bowl. profile = (radius, z) list from bottom to top, with its
        curves already in it. Under 32 segments the outline looks cut on anything wider than half a stud."""
        bm = bmesh.new()
        rings = []
        for radius, z in profile:
            count = segments if radius > 1e-6 else 1
            rings.append([bm.verts.new((centre[0] + radius * math.cos(2 * math.pi * i / count), centre[1] + radius * math.sin(2 * math.pi * i / count), z)) for i in range(count)])
        for a, b in zip(rings, rings[1:]):
            for i in range(segments):
                j = (i + 1) % segments
                corners = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                bm.faces.new(list(dict.fromkeys(corners)))
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if len(ring) > 1:
                bm.faces.new(ring[::-1] if flip else ring)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for e in bm.edges:
            e.smooth = e.calc_face_angle(0) < math.radians(smooth)
        return self.finish(bm, name, group, 0)

    def cards(self, name, group, strips, picture, centre, hollow=False):
        """Leaf or hair cards: strips = lists of rows from foot to tip, a row = (left, right) or (left, middle, right) for a card that curves. Every card gets a back of its own with the same
        lighting (engines light the back of a two-sided card from the wrong side: black patches). Cut out by the picture OUT/NAME_picture.png
        (foot = its bottom edge, see spray in paintkit.py). centre = where the light seems to come out of the crown from: all normals
        point away from it, so hundreds of flat cards shade like one soft volume. One centre and one picture per group.
        hollow = people can look inside (hair seen from below or past the face): the insides are lit as insides."""
        if group not in self.clear:
            self.clear = (*self.clear, group)
        self.leafy[group] = (f'{self.name}_{picture}.png', Vector(centre))
        bm = bmesh.new()
        uv, inner = bm.loops.layers.uv.new('UVMap'), bm.verts.layers.float.new('inner')
        sides, strips = [], _apart([[[Vector(p) for p in r] for r in s] for s in strips])
        for s in strips:      # the back sits a hair behind the front: in one and the same place they would hide each other
            gaps = [(s[i][-1] - s[i][0]).cross(s[min(i + 1, len(s) - 1)][0] - s[max(i - 1, 0)][0]).normalized() * .003 for i in range(len(s))]
            sides += [(s, 1), ([[p - g for p in r] for r, g in zip(s, gaps)], -1)]
        for rows, way in sides:
            v = [[bm.verts.new(p) for p in r] for r in rows]
            for p in [p for r in v for p in r]:
                p[inner] = hollow and way < 0
            last = len(v[0]) - 1
            for i, j in [(i, j) for i in range(len(v) - 1) for j in range(last)]:
                for corners in (((j, i), (j + 1, i), (j + 1, i + 1)), ((j, i), (j + 1, i + 1), (j, i + 1))):      # both sides cut along the SAME diagonal, or the back pokes through the front
                    for loop, at in zip(bm.faces.new([v[k][side] for side, k in corners[::way]]).loops, corners[::way]):
                        loop[uv].uv = (at[0] / last, at[1] / (len(v) - 1))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        obj['group'], obj['pid'] = group, len(self.parts) + 1
        self.parts.append(obj)
        return obj

    def copy(self, obj, move=(0, 0, 0), mirror=False):
        """mirror = mirrored across x = 0 first, then moved."""
        o = obj.copy()
        o.matrix_world = Matrix.Translation(move) @ (Matrix.Scale(-1, 4, (1, 0, 0)) if mirror else Matrix())
        self.scene.collection.objects.link(o)
        self.copies.append(o)
        return o

    def more_pixels(self, name, factor):
        """Give a part with painted holes or lettering more of the texture, e.g. 1.7."""
        self.detail[name] = factor

    # ---- one atlas, the bakes paintkit.py needs, one mesh per colour
    def save(self, bake=True):
        painted = [o for o in self.parts if o['group'] not in self.clear]
        if bake and painted:
            self._unwrap(painted)
            self._bake(painted)
        names, kinds, groups, report = {o['pid']: o.name for o in self.parts}, {o['pid']: o['group'] for o in painted}, {}, {}
        for o in self.parts + self.copies:
            groups.setdefault(o['group'], []).append(o)
        for group, objects in groups.items():
            bm = bmesh.new()
            for o in objects:
                part = bmesh.new()
                part.from_mesh(o.data)
                part.transform(o.matrix_world)
                if o.matrix_world.determinant() < 0:
                    bmesh.ops.reverse_faces(part, faces=part.faces)
                mesh = bpy.data.meshes.new('t')
                part.to_mesh(mesh)
                part.free()
                bm.from_mesh(mesh)
            mesh = bpy.data.meshes.new(group)
            bm.to_mesh(mesh)
            bm.free()
            mat = bpy.data.materials.new(group)
            mat.use_backface_culling = True      # game engines draw one side only
            mesh.materials.clear()
            mesh.materials.append(mat)
            for p in mesh.polygons:
                p.use_smooth, p.material_index = True, 0
            obj = bpy.data.objects.new(group, mesh)
            self.scene.collection.objects.link(obj)
            bpy.context.view_layer.objects.active = obj
            if group in self.leafy:
                obj['cards'], centre = self.leafy[group]
                mesh.normals_split_custom_set_from_vertices([(v.co - centre).normalized() * (-1 if i.value else 1) for v, i in zip(mesh.vertices, mesh.attributes['inner'].data)])
            else:
                if all('round' in o for o in objects):
                    obj['round'] = 1      # thin twigs and wires with few sides: audit.py does not ask them for bevels
                mod = obj.modifiers.new('normals', 'WEIGHTED_NORMAL')
                mod.weight, mod.keep_sharp = 100, True      # edges marked sharp (bmesh: edge.smooth = False) keep their own light
                bpy.ops.object.modifier_apply(modifier=mod.name)
            mesh.calc_loop_triangles()
            report[group] = len(mesh.loop_triangles)
        for o in self.parts + self.copies:
            bpy.data.objects.remove(o)
        json.dump(dict(ids=names, groups=kinds, triangles=report), open(os.path.join(self.out, self.name + '.json'), 'w'), indent=1)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.out, self.name + '.blend'))
        print('FORGE', self.name, 'triangles', sum(report.values()), report)

    def _unwrap(self, painted):
        def edit():
            bpy.ops.object.select_all(action='DESELECT')
            for o in painted:
                o.select_set(True)
            bpy.context.view_layer.objects.active = painted[0]
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.select_all(action='SELECT')
        for o in painted:
            o.data.uv_layers.new(name='UVMap')
        edit()
        bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in painted:
            for l in o.data.uv_layers[0].data:
                l.uv *= self.detail.get(o.name, 1)
        edit()
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0035)
        bpy.ops.object.mode_set(mode='OBJECT')

    def _bake(self, painted):
        use_gpu(self.scene)
        self.scene.render.bake.margin = 6
        for o in self.parts + self.copies:
            o.hide_render = o['group'] in self.clear      # glass must not darken what is behind it
        # one joined stand-in: baking hundreds of small parts one after the other takes minutes, this takes seconds
        bpy.ops.object.select_all(action='DESELECT')
        twins = []
        for o in painted:
            twin = o.copy()
            twin.data = o.data.copy()
            twin.data.attributes.new('pid', 'FLOAT', 'FACE').data.foreach_set('value', [float(o['pid'])] * len(o.data.polygons))
            self.scene.collection.objects.link(twin)
            twin.select_set(True)
            twins.append(twin)
            o.hide_render = True
        bpy.context.view_layer.objects.active = twins[0]
        bpy.ops.object.join()
        whole = twins[0]
        self.scene.world = bpy.data.worlds.new('w')
        self.scene.world.light_settings.distance = 1.2
        for kind, samples in (('pos', 1), ('nrm', 1), ('id', 1), ('edge', 16), ('ao', 64)):
            image = bpy.data.images.new(kind, self.res, self.res, float_buffer=True, alpha=True)
            image.colorspace_settings.name = 'Non-Color'
            image.generated_color = (0, 0, 0, 0)
            for o in (whole,):
                mat = bpy.data.materials.new(kind)
                mat.use_nodes = True
                n, l = mat.node_tree.nodes, mat.node_tree.links
                n.clear()
                out, geo = n.new('ShaderNodeOutputMaterial'), n.new('ShaderNodeNewGeometry')
                shade = n.new('ShaderNodeBsdfDiffuse' if kind == 'ao' else 'ShaderNodeEmission')
                if kind == 'pos':
                    l.new(geo.outputs['Position'], shade.inputs[0])
                if kind == 'nrm':
                    l.new(geo.outputs['True Normal'], shade.inputs[0])
                if kind == 'id':
                    number = n.new('ShaderNodeAttribute')
                    number.attribute_name = 'pid'
                    l.new(number.outputs['Fac'], shade.inputs[1])
                    shade.inputs[0].default_value = (1, 1, 1, 1)
                if kind == 'edge':
                    bevel, dot = n.new('ShaderNodeBevel'), n.new('ShaderNodeVectorMath')
                    bevel.samples, bevel.inputs[0].default_value, dot.operation = 8, .05, 'DOT_PRODUCT'
                    l.new(bevel.outputs[0], dot.inputs[0])
                    l.new(geo.outputs['Normal'], dot.inputs[1])
                    l.new(dot.outputs['Value'], shade.inputs[0])
                l.new(shade.outputs[0], out.inputs[0])
                target = n.new('ShaderNodeTexImage')
                target.image = image
                n.active = target
                o.data.materials.clear()
                o.data.materials.append(mat)
            self.scene.cycles.samples = samples
            bpy.ops.object.select_all(action='DESELECT')
            whole.select_set(True)
            bpy.context.view_layer.objects.active = whole
            bpy.ops.object.bake(type='AO' if kind == 'ao' else 'EMIT', use_clear=True)
            a = np.empty(self.res * self.res * 4, np.float32)
            image.pixels.foreach_get(a)
            np.save(os.path.join(self.out, f'{self.name}_{kind}.npy'), a.reshape(self.res, self.res, 4)[:, :, :3 if kind in ('pos', 'nrm') else 1])
        bpy.data.objects.remove(whole)
        for o in self.parts + self.copies:
            o.hide_render = False
