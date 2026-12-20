"""One small texture sheet laid out by hand: a swatch per material that every part uses again, a strip for edges, and each label whole and upright.
Use it for anything people made (machines, furniture, shop fittings). Keep paintkit.py's own patch per face for things that look different all over.

places = {name: (left, top, width, height)} in pixels from the top left, shared by both halves:
  paint:  s = Sheet(1024, places); s.flat('steel', rough=.36); s.over('steel', colour, strength); s.draw('logo', studs, function); s.save(OUT, 'name')
  model:  lay(f.parts, 1024, places, stuff={'Body': 'steel'}, dense={'steel': 106}, pictures=function); f.save(bake=False)
Clear pixels show the part's own colour, so a swatch serves every colour and the part can still be recoloured (Roblox). For every other engine
paint each patch in its full colour: s.over('steel', (.14, .14, .15), 1). Then one material does it all and export.py takes it anywhere."""
import math, os
import numpy as np


class Sheet:
    def __init__(self, size, places, seed=4):
        self.size, self.places, self.rng, s = size, places, np.random.default_rng(seed), size
        self.rgb, self.alpha, self.rough, self.metal, self.height = np.full((s, s, 3), .5), np.zeros((s, s)), np.full((s, s), .5), np.zeros((s, s)), np.zeros((s, s))
        names = list(places)
        for i, a in enumerate(names):
            x, y, w, h = places[a]
            assert x >= 0 and y >= 0 and x + w <= s and y + h <= s, f'{a} lies outside the sheet'
            for b in names[i + 1:]:
                u, v, p, q = places[b]
                assert x + w <= u or u + p <= x or y + h <= v or v + q <= y, f'{a} and {b} overlap'

    def box(self, name):
        x, y, w, h = self.places[name]
        return slice(y, y + h), slice(x, x + w)

    def noise(self, name, across, down):
        """-.5 to .5, blobs this many pixels big. Long one way and thin the other = brushed metal."""
        from PIL import Image
        _, _, w, h = self.places[name]
        grid = self.rng.random((max(2, int(h / down)) + 1, max(2, int(w / across)) + 1)).astype(np.float32)
        return np.asarray(Image.fromarray(grid).resize((w, h), Image.BICUBIC)) - .5

    def flat(self, name, rough=None, metal=None, height=None):
        for plane, value in ((self.rough, rough), (self.metal, metal), (self.height, height)):
            if value is not None:
                plane[self.box(name)] = value

    def over(self, name, colour, strength):
        """colour (0-1, or a picture) on top of what is there"""
        s = self.box(name)
        k = np.broadcast_to(np.clip(strength, 0, 1), self.alpha[s].shape)
        old = self.alpha[s]
        new = k + old * (1 - k)
        self.rgb[s] = (np.asarray(colour) * k[..., None] + self.rgb[s] * (old * (1 - k))[..., None]) / np.maximum(new, 1e-6)[..., None]
        self.alpha[s] = new

    def draw(self, name, studs, function, rough=None, fine=4):
        """function(d, at, k): d = PIL drawing, at(u, v) = pixel of a point in studs from the middle (v up), k = pixels per stud.
        Drawn several times as big and made smaller, so letters get clean edges."""
        from PIL import Image, ImageDraw
        _, _, w, h = self.places[name]
        picture, k = Image.new('RGBA', (w * fine, h * fine), (0, 0, 0, 0)), w * fine / studs
        function(ImageDraw.Draw(picture), lambda u, v: (w * fine / 2 + u * k, h * fine / 2 - v * k), k)
        p = np.asarray(picture).astype(float) / 255
        alpha = p[..., 3].reshape(h, fine, w, fine).mean((1, 3))
        colour = (p[..., :3] * p[..., 3:]).reshape(h, fine, w, fine, 3).mean((1, 3)) / np.maximum(alpha, 1e-6)[..., None]
        self.over(name, colour, alpha)
        if rough is not None:
            s = self.box(name)
            self.rough[s] = self.rough[s] * (1 - alpha) + rough * alpha

    def save(self, out, name, relief=.45):
        from PIL import Image
        n = np.dstack([-np.gradient(self.height, axis=1) * relief, np.gradient(self.height, axis=0) * relief, np.ones_like(self.height)])
        for q in self.places:      # no slope across the border of two places
            n[self.box(q)][[0, -1]] = n[self.box(q)][:, [0, -1]] = (0, 0, 1)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        used = np.zeros_like(self.alpha, bool)
        for q in self.places:
            used[self.box(q)] = True
        if self.alpha[used].min() > .99:      # every patch has its full colour: the empty ground must not count as clear
            self.alpha[:] = 1
        for kind, a in (('color', np.dstack([self.rgb, self.alpha])), ('rough', np.clip(self.rough, .05, 1)), ('metal', self.metal), ('normal', n * .5 + .5)):
            Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(out, f'{name}_{kind}.png'))
        print('SHEET', self.size, f'{sum(w * h for _, _, w, h in self.places.values()) / self.size ** 2:.0%} used,', len(self.places), 'places')


def _cut(bm, mark, number, at, right, up, w, h):
    """Cut a w x h window into the flat faces there and mark it. Returns how many faces it has."""
    import bmesh
    n, sides = right.cross(up), ((right, w / 2), (-right, w / 2), (up, h / 2), (-up, h / 2))
    flat = lambda: [f for f in bm.faces if f[mark] == 0 and f.normal.dot(n) > .98 and abs((f.calc_center_median() - at).dot(n)) < .06]
    for way, half in sides:
        near = [f for f in flat() if all(min((v.co - at).dot(d) for v in f.verts) < e + 1e-5 for d, e in sides)]
        bmesh.ops.bisect_plane(bm, geom=near + list({e for f in near for e in f.edges}) + list({v for f in near for v in f.verts}), dist=1e-5, plane_co=at + way * half, plane_no=way)
    bm.normal_update()
    inside = [f for f in flat() if all((v.co - at).dot(d) < e + 1e-3 for v in f.verts for d, e in sides)]
    for f in inside:
        f[mark] = number
    return len(inside)


def lay(parts, size, places, stuff, dense, pictures=None, special=None, edge=None, edged=(), turn=()):
    """Give every face its place on the sheet.
    stuff     {group or part name: swatch}. A part's own name wins over its group. Groups that are not in it keep what they have.
    dense     {swatch: pixels per stud}. A part bigger than its swatch gets fewer, so nothing runs off it.
    pictures  function(part name) -> [(place, middle, right, up, width, height)]: the window is cut into the flat face, so the label is exactly there.
    special   function(part name, face) -> None or (place, [(x, y) per corner, -.5 to .5]): round things, where a label goes round.
    edge      place for narrow slanted edges of the swatches named in `edged`.   turn = swatches that may lie sideways (beans yes, brushed steel no)."""
    import bmesh
    from mathutils import Vector
    used, lost = {}, []
    for o in parts:
        name = o.name.split('.')[0]
        swatch = stuff.get(name, stuff.get(o['group']))
        if not swatch:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.normal_update()
        mark, windows = bm.faces.layers.int.new('window'), list(pictures(name)) if pictures else []
        for i, (place, at, right, up, w, h) in enumerate(windows):
            if not _cut(bm, mark, i + 1, Vector(at), Vector(right), Vector(up), w, h):
                lost.append(f'{place} on {name}')
        uv = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
        low, high = (Vector([pick(v.co[i] for v in bm.verts) for i in range(3)]) for pick in (min, max))
        mid, long = (low + high) / 2, high - low

        def put(l, place, x, y):
            left, top, w, h = places[place]
            x, y = max(-.5, min(.5, x)), max(-.5, min(.5, y))
            l[uv].uv = (left + w / 2 + x * (w - 3)) / size, 1 - (top + h / 2 - y * (h - 3)) / size
        for f in bm.faces:
            n, place, own = f.normal, swatch, special(name, f) if special else None
            side = max(f.edges, key=lambda e: e.calc_length())
            run = side.calc_length()
            if f[mark]:
                place, at, right, up, w, h = windows[f[mark] - 1]
                for l in f.loops:
                    put(l, place, (l.vert.co - Vector(at)).dot(Vector(right)) / w, (l.vert.co - Vector(at)).dot(Vector(up)) / h)
            elif own:
                place = own[0]
                for l, (x, y) in zip(f.loops, own[1]):
                    put(l, place, x, y)
            elif edge and swatch in edged and run > .15 and f.calc_area() / run < .05 and max(map(abs, n)) < .985:
                place, d = edge, (side.verts[1].co - side.verts[0].co).normalized()
                s = n.cross(d)
                across = [(l.vert.co - mid).dot(s) for l in f.loops]
                a, b = min(across), max(across)
                for l, t in zip(f.loops, across):
                    put(l, place, (l.vert.co - mid).dot(d) * dense[swatch] * 2 / places[edge][2], ((t - a) / max(b - a, 1e-6) - .5) * .8)
            else:
                k = max(range(3), key=lambda i: abs(n[i]))
                a, b = ((1, 2), (0, 2), (0, 1))[k]
                flip = -1 if (n[k] < 0) != (k == 1) else 1      # never mirrored
                _, _, w, h = places[swatch]
                if swatch in turn and (w - h) * (long[a] - long[b]) < 0:
                    a, b, flip = b, a, -flip
                d = min(dense[swatch], w / max(long[a], 1e-6), h / max(long[b], 1e-6))
                for l in f.loops:
                    q = l.vert.co - mid
                    put(l, swatch, q[a] * flip * d / w, q[b] * d / h)
            used[place] = used.get(place, 0) + 1
        bm.faces.layers.int.remove(bm.faces.layers.int.get('window'))
        bm.to_mesh(o.data)
        bm.free()
    print('LAY', used, '| never used:', sorted(set(places) - set(used)) or 'none', '| no flat face for:', lost or 'none')
