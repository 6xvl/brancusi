"""Build a hard-surface prop from real construction parts, unwrap it, bake it, join it by colour.

Import it from a model script started with Blender (see ../examples/crate.py):
    import sys; sys.path.insert(0, TOOLS); from forge import Forge
    f = Forge('crate', OUT)
    f.box('Post', 'Frame', (x0, x1), (y0, y1), (z0, z1))      # name = paint id, group = one colour = one mesh
    trimsheet.lay(f.parts, ...); f.save(bake=False)            # OUT/crate.blend, crate.json, on one hand-laid sheet

A person is 5 units tall (1 unit = 1 Roblox stud; export.py turns it into metres), floor z = 0, front = -Y. Groups named in `clear` (Glass, Led)
get no texture. copy() repeats a part without using more texture: every bolt, board and rail shares one painted original.
"""
import json, math, os, sys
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


def thin_out(line, error):
    """Leaves out the points of a curve that a straight piece passes closer than error (Douglas-Peucker)."""
    a, b = Vector(line[0]), Vector(line[-1])
    way = (b - a).normalized()
    far, i = max((((Vector(q) - a) - way * (Vector(q) - a).dot(way)).length, i) for i, q in enumerate(line))
    return [line[0], line[-1]] if far < error or len(line) < 3 else thin_out(line[:i + 1], error)[:-1] + thin_out(line[i:], error)


def quads(bm):
    """Every flat face with more than four corners becomes rows of quads, at most one triangle left over. Same outline, same triangle count,
    but it bevels, subdivides and unwraps cleanly."""
    odd = []
    for f in [f for f in bm.faces if len(f.verts) > 4]:
        v, n = list(f.verts), len(f.verts)
        turns = [(v[i].co - v[i - 1].co).cross(v[(i + 1) % n].co - v[i].co).dot(f.normal) for i in range(n)]
        if min(turns) < -1e-9:
            odd.append(f)
            continue
        rows = lambda s: [(s + 1 + k, s + n - 2 - k) for k in range((n - 3) // 2)]
        s = min(range(n), key=lambda s: sum((v[a % n].co - v[b % n].co).length for a, b in rows(s)))
        for k in range((n - 1) // 2):
            a, b, c, d = s + k, s + k + 1, s + n - 2 - k, s + n - 1 - k
            bm.faces.new([v[i % n] for i in ((a, b, c, d) if b != c else (a, b, d))])
        bm.faces.remove(f)
    if odd:
        made = bmesh.ops.triangulate(bm, faces=odd, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
        bmesh.ops.join_triangles(bm, faces=made, angle_face_threshold=.02, angle_shape_threshold=3.1)


DETAIL = dict(light=1, normal=.5, high=.1)      # how many screen pixels a curve may miss


class Forge:
    """Curves get their segments from two things, so no shape asks for a number:
    near = how close the eye gets, in units: big for a building across the street, small for a thing held in the hand.
    detail = the user's choice, or `-- OUT --detail ...` on the command line. light: for games, nobody sees a difference at that distance and
    lean() may work. normal: room to spare. high: close-up renders, stays smooth ten times closer. Clean quads in all three."""

    def __init__(self, name, out, clear=('Glass', 'Led'), res=2048, near=3, detail='normal'):
        self.detail_level = sys.argv[sys.argv.index('--detail') + 1] if '--detail' in sys.argv else detail
        assert self.detail_level in DETAIL, f'--detail is one of {list(DETAIL)}'
        self.near, self.poses = near, None
        self.apart = {} if '--explode' in sys.argv else None
        self.pixel = DETAIL[self.detail_level] * near * 2 * math.tan(math.radians(35)) / 1080      # size of one screen pixel there
        self.name, self.out, self.clear, self.res = name, os.path.abspath(out), clear, res
        self.parts, self.copies, self.detail, self.leafy = [], [], {}, {}
        os.makedirs(self.out, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene

    def steps(self, radius, turn=1, pixels=.6):
        """Segments for this part of a circle, so that it is nowhere further than so many pixels from round."""
        if turn < 1 and radius * (1 - math.cos(turn * math.pi)) < 1.1 * self.pixel:
            return 1      # a small corner: one slanted face looks the same
        count = turn * math.pi / math.acos(1 - min(pixels * self.pixel / max(radius, 1e-6), .99))
        return max(6 if turn == 1 else 1, math.ceil(count - 1e-6))

    # ---- shapes. bevel .01-.035, smaller on small parts; 0 only where the edge is buried in another part
    def finish(self, bm, name, group, bevel, segments=None):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel:
            edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(25)]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments or self.steps(bevel, .25, 1), profile=.5, affect='EDGES', clamp_overlap=True)
        quads(bm)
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
        if len(outline) > 8:      # a drawn curve: keep the points that can be seen
            half = max(range(len(outline)), key=lambda i: math.dist(outline[0], outline[i]))
            two = lambda line: [tuple(q)[:2] for q in thin_out([Vector((*q, 0)) for q in line], self.pixel * .5)]
            outline = two(outline[:half + 1])[:-1] + two(outline[half:] + outline[:1])[:-1]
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

    def cyl(self, name, group, centre, radius, span, axis='z', segments=None, bevel=.008):
        """centre = the two coordinates across the axis, in x, y, z order; span = from, to along it."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments or self.steps(radius), radius1=radius, radius2=radius, depth=span[1] - span[0])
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

    def lathe(self, name, group, centre, profile, segments=None, smooth=50):
        """A round part turned about z: seat, cushion, knob, bowl. profile = (radius, z) list from bottom to top, with its
        curves already in it."""
        segments = segments or self.steps(max(r for r, _ in profile))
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

    def lean(self, *poses, floor=True):
        """Right before save(), and only with detail 'light': every face nobody can ever see comes off (undersides, backs, whatever is inside something else), and its texture
        goes to the faces that show. poses = one dict per way it can move, group -> how far: lean({'Drawer': (0, -.9, 0)}). What shows in any
        of them stays. floor=False for things that are picked up or hang free. audit.py still checks the closed model, NAME_full.blend."""
        if self.detail_level == 'light':
            self.poses, self.floor = ({},) + poses, floor

    def explode(self, ways=None, gap=.25):
        """Every part is a closed mesh of its own and gets its edges and corner shade with the parts pulled away from each other, so none carries marks of its
        neighbour: for things that move, open or get swapped. Also writes NAME_exploded.blend (frame 1 together, frame 40 apart). The normal file
        stays assembled. `-- OUT --explode` does the same. ways = part or group -> direction, only where the automatic one is wrong: a vector, or
        'x', 'y', 'z' = outward along that axis, so the left and the right one of a pair go opposite ways."""
        self.apart, self.gap = dict(ways or {}), gap

    def _spread(self):
        """how far each part moves: biggest stays, every other one slides out along its own main axis until its box is free"""
        bpy.context.view_layer.update()
        boxes = {}
        for o in self.parts + self.copies:
            p = [o.matrix_world @ v.co for v in o.data.vertices]
            boxes[o] = [Vector([pick(q[i] for q in p) for i in range(3)]) for pick in (min, max)]
        size = lambda b: (b[1] - b[0]).length
        order, gap, moves, placed = sorted(boxes, key=lambda o: -size(boxes[o])), getattr(self, 'gap', .25), {}, []
        middle = sum(boxes[order[0]], Vector()) / 2
        for o in order:
            low, high = boxes[o]
            way = self.apart.get(o.name.split('.')[0], self.apart.get(o['group'], (0, 0, 0)))
            if isinstance(way, str):
                k = 'xyz'.index(way)
                way = [(1 if (low + high)[k] / 2 >= middle[k] else -1) * (i == k) for i in range(3)]
            way = Vector(way)
            if not way.length:
                off = (low + high) / 2 - middle
                off = Vector([off[i] / max(boxes[order[0]][1][i] - boxes[order[0]][0][i], 1e-6) for i in range(3)])
                axis = max(range(3), key=lambda i: abs(off[i]))
                way = Vector([(1 if off[i] >= 0 else -1) * (i == axis) for i in range(3)]) if off.length > 1e-4 else Vector((0, 0, 1))
            way, move = way.normalized(), Vector()
            for _ in range(2000):
                hit = [b for b in placed if all(low[i] + move[i] < b[1][i] + gap and high[i] + move[i] > b[0][i] - gap for i in range(3))]
                if not hit:
                    break
                move += way * gap * .5
            moves[o] = move
            placed.append((low + move, high + move))
        return moves

    def _write_exploded(self):
        moves, mats, loose = self._spread(), {}, []
        for o, move in moves.items():
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            if any(len(e.link_faces) == 1 for e in bm.edges) and o['group'] not in self.leafy:
                loose.append(o.name)
            bm.free()
            group = o['group']
            mats.setdefault(group, bpy.data.materials.new(group))
            if not o.data.materials:
                o.data.materials.append(mats[group])
            o['home'] = list(o.location)
            for frame, at in ((1, o.location.copy()), (40, o.location + move)):
                o.location = at
                o.keyframe_insert('location', frame=frame)
        self.scene['maps'], self.scene.frame_start, self.scene.frame_end = self.name, 1, 60
        self.scene.frame_set(40)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.out, self.name + '_exploded.blend'), copy=True)
        for o in moves:
            o.animation_data_clear()
            o.location = o['home']
            o.data.materials.clear()
        for mat in mats.values():
            bpy.data.materials.remove(mat)
        del self.scene['maps']
        self.scene.frame_set(1)
        bpy.context.view_layer.update()
        print('EXPLODE', self.name, len(moves), 'parts apart, not closed by themselves:', ', '.join(sorted(set(loose))) or 'none')

    def _strip(self):
        users, solid = {}, []
        for o in self.parts + self.copies:
            o.data.calc_loop_triangles()
            users.setdefault(o.data, []).append(o)
            if o['group'] not in self.clear:
                solid.append(o)
        bpy.context.view_layer.update()
        seen = {mesh: set() for mesh in users}
        turn = math.pi * (3 - math.sqrt(5))
        ball = [Vector((math.sqrt(1 - z * z) * math.cos(i * turn), math.sqrt(1 - z * z) * math.sin(i * turn), z)) for i in range(128) for z in [1 - (2 * i + 1) / 128]]
        for pose in self.poses:
            put = lambda o: Matrix.Translation(pose.get(o['group'], (0, 0, 0))) @ o.matrix_world
            points, faces, whose = [], [], []
            for o in solid:
                base, m = len(points), put(o)
                points += [m @ v.co for v in o.data.vertices]
                for p in o.data.polygons:
                    faces.append([base + i for i in p.vertices])
                    whose.append((o.data, p.index))
            tree = BVHTree.FromPolygons(points, faces)
            low, high = [Vector([pick(p[i] for p in points) for i in range(3)]) for pick in (min, max)]
            middle, far = (low + high) / 2, (high - low).length
            # what a ring of cameras sees first stays in any case
            for d in [Vector((x, y, z)).normalized() for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, -.4, 0) if x or y or z] + ([] if self.floor else [Vector((0, 0, 1))]):
                u = d.orthogonal().normalized()
                v = d.cross(u)
                for i in range(90):
                    for j in range(90):
                        k = tree.ray_cast(middle - d * far + (u * (i / 89 - .5) + v * (j / 89 - .5)) * far, d)[2]
                        if k is not None:
                            seen[whose[k][0]].add(whose[k][1])
            # and what people see who walk round it, also at a steep angle into a seam
            for i in range(24):
                for height in (.1, .6, 1.3) + (() if self.floor else (-.6, -1.3)):
                    eye = middle + Vector((math.cos(i * math.pi / 12), math.sin(i * math.pi / 12), height)).normalized() * (far / 2 + self.near / 3)
                    to = (middle - eye).normalized()
                    u = to.orthogonal().normalized()
                    v = u.cross(to)
                    wide = far / 2 / (middle - eye).length
                    for a in range(120):
                        for b in range(120):
                            k = tree.ray_cast(eye, (to + (u * ((a + .5) / 60 - 1) + v * ((b + .5) / 60 - 1)) * wide).normalized())[2]
                            if k is not None:
                                seen[whose[k][0]].add(whose[k][1])
            # any other face stays if one spot on it can see out
            for mesh, objects in users.items():
                for o in objects:
                    m = put(o)
                    turned = m.to_3x3().inverted().transposed()
                    for t in mesh.loop_triangles:
                        if t.polygon_index in seen[mesh]:
                            continue
                        a, b, c = [m @ mesh.vertices[i].co for i in t.vertices]
                        n = (turned @ mesh.polygons[t.polygon_index].normal).normalized()
                        cuts = min(24, max(2, math.ceil(max((b - a).length, (c - a).length, (c - b).length) / (self.near * .012))))
                        spots = [a + (b - a) * ((i + 1 / 3) / cuts) + (c - a) * ((j + 1 / 3) / cuts) + n * 1e-3 for i in range(cuts) for j in range(cuts - i)]
                        ways = [d for d in ball if d.dot(n) > .03]
                        if any(self._free(tree, at, d, far, low.z) for at in spots for d in ways):
                            seen[mesh].add(t.polygon_index)
        gone = []
        for mesh, objects in users.items():
            if len(seen[mesh]) < len(mesh.polygons):
                bm = bmesh.new()
                bm.from_mesh(mesh)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in seen[mesh]], context='FACES')
                if bm.faces:
                    bm.to_mesh(mesh)
                else:
                    gone += objects
                bm.free()
        for o in gone:
            (self.parts if o in self.parts else self.copies).remove(o)
            bpy.data.objects.remove(o)

    def _free(self, tree, at, d, far, ground):
        if self.floor and d.z < 0 and (ground - at.z) / d.z < far:
            return False
        return tree.ray_cast(at, d, far)[0] is None

    # ---- one atlas, the bakes paintkit.py needs, one mesh per colour
    def save(self, bake=True, uneven=None):
        """bake=False: the faces already lie on a hand-laid sheet (trimsheet.py), or there is no texture yet. The way for everything people made.
        uneven='why': an automatic patch per face, only for what looks different all over: bark, leaves, cloth, hair, rock, worn wood."""
        if bake and not uneven:
            sys.exit('NO SCRAPS: an automatic unwrap cuts the texture into hundreds of scraps. Lay one small sheet by hand with trimsheet.py (props.md, "Painting"), then f.save(bake=False). '
                     "Only for bark, leaves, cloth, hair, rock or worn wood: f.save(uneven='what it is').")
        if uneven:
            self.scene['uneven'] = str(uneven)
        full = None
        if self.apart is not None:      # pulled apart nothing is hidden
            self.poses = None
        if self.poses:
            full = self.name + '_full.blend'
            groups, _ = self._join()
            for o in self.parts + self.copies:
                self.scene.collection.objects.unlink(o)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.out, full), copy=True)
            for o in groups:
                mesh, mat = o.data, o.data.materials[0]
                bpy.data.objects.remove(o)
                bpy.data.meshes.remove(mesh)
                bpy.data.materials.remove(mat)
            for o in self.parts + self.copies:
                self.scene.collection.objects.link(o)
            self._strip()
        painted = [o for o in self.parts if o['group'] not in self.clear]
        if bake and painted:
            self._unwrap(painted)
            self._bake(painted)
        names, kinds, cost = {o['pid']: o.name for o in self.parts}, {o['pid']: o['group'] for o in painted}, {}
        for o in self.parts + self.copies:
            count = cost.setdefault(o.name.split('.')[0], [0, 0])
            count[0] += 1
            count[1] += sum(len(p.vertices) - 2 for p in o.data.polygons)
        sides = [len(p.vertices) for o in self.parts + self.copies for p in o.data.polygons]
        cost = dict(sorted(cost.items(), key=lambda q: -q[1][1]))
        if self.apart is not None:
            self._write_exploded()
        made, report = self._join()
        for o in self.parts + self.copies:
            bpy.data.objects.remove(o)
        for o in made:      # a part with the name of its group had taken it
            o.name = o.data.name = o.name.split('.')[0]
        if full:
            self.scene['full'] = full
        json.dump(dict(ids=names, groups=kinds, triangles=report, parts=cost), open(os.path.join(self.out, self.name + '.json'), 'w'), indent=1)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.out, self.name + '.blend'))
        print('FORGE', self.name, 'triangles', sum(report.values()), report)
        print('TOPOLOGY', self.detail_level, f'{sum(s == 4 for s in sides) / max(len(sides), 1):.0%} quads, {sum(s == 3 for s in sides)} triangles, {sum(s > 4 for s in sides)} larger')
        print('COST', ', '.join(f'{k} {n}x {t}' for k, (n, t) in list(cost.items())[:8]))

    def _join(self):
        """one mesh per group"""
        groups, report, made = {}, {}, []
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
            made.append(obj)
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
        return made, report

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
        twins, moves = [], self._spread() if self.apart is not None else {}
        for o in painted:
            twin = o.copy()
            twin.data = o.data.copy()
            twin.data.attributes.new('pid', 'FLOAT', 'FACE').data.foreach_set('value', [float(o['pid'])] * len(o.data.polygons))
            twin.data.attributes.new('apart', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', [c for _ in twin.data.vertices for c in moves.get(o, (0, 0, 0))])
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
            if kind == 'edge' and moves:      # positions are the assembled ones, edges and corner shade are taken apart
                for v, a in zip(whole.data.vertices, whole.data.attributes['apart'].data):
                    v.co += Vector(a.vector)
                for o in self.copies:
                    o.location += moves[o]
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
        for o in self.copies:
            o.location -= moves.get(o, Vector())
