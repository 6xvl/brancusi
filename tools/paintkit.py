"""Paint a forge.py prop with numpy (system Python, needs Pillow). See ../examples/crate_paint.py.

    from paintkit import Paint
    p = Paint('crate', OUT)
    wood = p.part('Board')                                    # 1 where that part is
    p.over(p.ramp(1 - p.ao, .35, 1), (.25, .22, .19), .34)    # dirt in the corners
    u, v, n = p.plane((0, -1, 2), (1, 0, 0), (0, 0, 1))        # lettering: a panel in space, then a decal on the part
    p.decal(p.part('Panel') * (n > .9), u, v, (1, .4), sheet((1, .4), 900, lambda d, at, s: label(d, at(0, 0), '커피', (30, 30, 30, 255), .9 * s, .2 * s)))
    p.save()                                                  # crate_color / rough / metal / normal .png

Colours are 0..1. The colour map is CLEAR where only the paint is, so the part's Color shows there and the prop can be
recoloured in Studio. Cover only what must not change: dark holes, bare metal, dirt. Everything is worked out from the real
3D position (p.x, p.y, p.z in studs), so nothing breaks at a texture seam.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# the first font found is used; set BRANCUSI_FONT to your own file for other looks or languages. These all have Korean.
BOLD = ['C:/Windows/Fonts/malgunbd.ttf', '/System/Library/Fonts/AppleSDGothicNeo.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
        '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc', '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf']
PLAIN = ['C:/Windows/Fonts/malgun.ttf'] + [f.replace('Bold', 'Regular') for f in BOLD[1:4]] + ['/usr/share/fonts/truetype/nanum/NanumGothic.ttf']


def font(size, bold=True):
    for path in [os.environ.get('BRANCUSI_FONT', '')] + (BOLD if bold else PLAIN):
        if os.path.isfile(path):
            return ImageFont.truetype(path, int(size))
    raise SystemExit('no font found: set BRANCUSI_FONT to a .ttf or .ttc file that has the letters you need')


def sheet(size, scale, draw, dense=560):
    """A picture for p.decal: draw(d, at, s) with at(x, y) in studs from the middle. dense = the texture's own pixels per stud
    (PAINT prints it); drawing sharper than that looks jagged."""
    scale *= 2
    im = Image.new('RGBA', (int(size[0] * scale), int(size[1] * scale)), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), lambda x, y: ((x + size[0] / 2) * scale, (size[1] / 2 - y) * scale), scale)
    a = np.asarray(im, np.float32) / 255      # shrink to the texture's own sharpness, or it samples jagged
    a[..., :3] *= a[..., 3:]
    h, w = max(int(size[1] * dense), 8), max(int(size[0] * dense), 8)
    b = np.dstack([np.asarray(Image.fromarray(a[..., c]).resize((w, h), Image.BOX)) for c in range(4)])
    b[..., :3] /= np.maximum(b[..., 3:], 1e-6)
    return Image.fromarray(np.uint8(np.clip(b, 0, 1) * 255 + .5), 'RGBA')


def label(d, at, text, colour, width, height):
    """Text centred on at, shrunk until it fits width. Any language the font has, see BRANCUSI_FONT."""
    s = height
    while s > 8 and d.textlength(text, font=font(s)) > width:
        s -= 2
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font(s))
    d.text((at[0] - (x0 + x1) / 2, at[1] - (y0 + y1) / 2), text, font=font(s), fill=colour)


class Paint:
    def __init__(self, name, out, seed=7):
        self.name, self.out = name, out
        load = lambda n: np.load(f'{out}/{name}_{n}.npy')
        self.pos, self.ids = load('pos'), np.rint(load('id')[..., 0]).astype(int)
        self.on = self.ids > 0
        self.names = {int(k): v for k, v in json.load(open(f'{out}/{name}.json'))['ids'].items()}
        self.p, self.n, self.i = self.pos[self.on], load('nrm')[self.on], self.ids[self.on]
        self.x, self.y, self.z = self.p.T
        self.ao, self.edge = np.clip(load('ao')[..., 0][self.on], 0, 1), np.clip(1 - load('edge')[..., 0][self.on], 0, 1)
        count = len(self.p)
        self.table = np.random.default_rng(seed).random(4096, np.float32)
        self.rgb, self.alpha, self.height = np.tile(np.array([.23, .20, .17]), (count, 1)), np.zeros(count), np.zeros(count)
        self.rough = .42 + .10 * (self.noise(1.3) - .5) + .06 * (self.noise(38, 2) - .5)      # never one flat value
        self.metal = np.zeros(count)                                                           # 1 on bare metal only

    def part(self, *names):
        known = set(self.names.values())
        assert set(names) <= known, f'no such part: {set(names) - known}, there is {sorted(known)}'
        return np.isin(self.i, [k for k, v in self.names.items() if v in names]).astype(float)

    @staticmethod
    def ramp(x, a, b):
        return np.clip((x - a) / (b - a), 0, 1)

    def noise(self, scale, octaves=3):
        """scale = features per stud; an (x, y, z) triple stretches it, e.g. (60, 60, 3) = brushed along z."""
        total = weight = 0
        for o in range(octaves):
            q = self.p * np.broadcast_to(np.asarray(scale, float), 3) * 2 ** o + 31.7 * o
            i = np.floor(q).astype(np.int64)
            t = q - i
            t, v = t * t * (3 - 2 * t), 0
            for c in range(8):
                d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
                j = i + d
                h = self.table[((j[:, 0] * 73856093) ^ (j[:, 1] * 19349663) ^ (j[:, 2] * 83492791)) & 4095]
                v = v + h * np.prod(np.where(d, t, 1 - t), axis=1)
            total, weight = total + v / 2 ** o, weight + 1 / 2 ** o
        return total / weight

    def over(self, mask, colour, strength=1.):
        a = np.clip(mask * strength, 0, 1)
        new = a + self.alpha * (1 - a)
        k = np.where(new > 1e-6, a / np.maximum(new, 1e-6), 0)[:, None]
        self.rgb, self.alpha = self.rgb * (1 - k) + np.array(colour) * k, new

    def plane(self, origin, right, up):
        """(u, v, n) of every texel seen from a panel: studs right, studs up, and how much it faces the panel (1 = straight)."""
        o, r, u = [np.array(q, float) for q in (origin, right, up)]
        q = self.p - o
        return q @ (r / np.linalg.norm(r)), q @ (u / np.linalg.norm(u)), self.n @ (np.cross(r, u) / np.linalg.norm(np.cross(r, u)))

    def decal(self, mask, u, v, size, image, strength=1.):
        """Lays a picture (RGBA, size in studs, centred on 0, 0) on the masked surface."""
        a = np.asarray(image.convert('RGBA'), float) / 255
        h, w = a.shape[:2]
        i, j = (u / size[0] + .5) * w, (.5 - v / size[1]) * h
        ok = (i >= 0) & (i < w) & (j >= 0) & (j < h)
        i, j = np.clip(i - .5, 0, w - 1.001), np.clip(j - .5, 0, h - 1.001)
        i0, j0 = i.astype(int), j.astype(int)
        fi, fj = (i - i0)[:, None], (j - j0)[:, None]
        soft = a.copy()
        soft[..., :3] *= a[..., 3:]      # blend colour by its own cover, or letters get dark rims
        s = (soft[j0, i0] * (1 - fi) + soft[j0, i0 + 1] * fi) * (1 - fj) + (soft[j0 + 1, i0] * (1 - fi) + soft[j0 + 1, i0 + 1] * fi) * fj
        s[:, :3] /= np.maximum(s[:, 3:], 1e-6)
        m = np.clip(mask * ok * s[:, 3] * strength, 0, 1)
        new = m + self.alpha * (1 - m)
        k = np.where(new > 1e-6, m / np.maximum(new, 1e-6), 0)[:, None]
        self.rgb, self.alpha = self.rgb * (1 - k) + s[:, :3] * k, new
        return m

    def save(self):
        r = self.pos.shape[0]

        def full(a, background):
            a = np.asarray(a, np.float32)
            f = np.full((r, r) + a.shape[1:], background, np.float32)
            f[self.on] = a
            return f

        same_x, same_y = self.ids[:, 1:] == self.ids[:, :-1], self.ids[1:] == self.ids[:-1]
        step = np.linalg.norm(np.diff(self.pos, axis=1), axis=2)[self.on[:, 1:] & self.on[:, :-1] & same_x]
        density = 1 / np.median(step[step > 1e-6])
        inside = self.on.copy()
        inside[1:] &= same_y
        inside[:-1] &= same_y
        inside[:, 1:] &= same_x
        inside[:, :-1] &= same_x
        dy, dx = np.gradient(full(self.height, 0))
        normal = np.dstack([-np.where(inside, dx, 0) * density, -np.where(inside, dy, 0) * density, np.ones((r, r))])
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        maps = dict(color=np.dstack([full(self.rgb, .23), full(self.alpha, 0)]), rough=full(np.clip(self.rough, .05, 1), .45),
                    metal=full(np.clip(self.metal, 0, 1), 0), normal=normal * .5 + .5)
        for kind, a in maps.items():
            Image.fromarray(np.uint8(np.clip(a[::-1], 0, 1) * 255 + .5)).save(f'{self.out}/{self.name}_{kind}.png')
        print('PAINT', self.name, 'pixels per stud', round(density), 'covered %.0f%%' % (100 * (self.alpha > .5).mean()))
