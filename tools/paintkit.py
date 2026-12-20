"""Only for things that look different all over: bark, leaves, cloth, hair, rock, worn wood. Anything people made gets trimsheet.py instead.

Paint a forge.py prop with numpy (system Python, needs Pillow). See ../examples/crate_paint.py.

    from paintkit import Paint, sheet, label, use_font
    p = Paint('crate', OUT)
    wood = p.part('Board')                                    # 1 where that part is
    p.over(p.ramp(1 - p.ao, .35, 1), (.25, .22, .19), .34)    # dirt in the corners
    use_font('Malgun Gothic Bold', 'Noto Sans CJK KR Bold', text='커피')      # one that suits the object. python paintkit.py "커피" fonts.png shows them
    u, v, n = p.plane((0, -1, 2), (1, 0, 0), (0, 0, 1))        # lettering: a panel in space, then a decal on the part
    p.decal(p.part('Panel') * (n > .9), u, v, (1, .4), sheet((1, .4), 900, lambda d, at, s: label(d, at(0, 0), '커피', (30, 30, 30, 255), .9 * s, .2 * s)))
    p.save()                                                  # crate_color / rough / metal / normal .png

Colours are 0..1. The colour map is CLEAR where only the paint is, so the part's Color shows there and the prop can be
recoloured later. Cover only what must not change: dark holes, bare metal, dirt. Everything is worked out from the real
3D position (p.x, p.y, p.z in studs), so nothing breaks at a texture seam.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---- fonts: the maker chooses one that suits the object ("Lettering" in props.md); FALLBACK is only for text nobody chose one for
FOLDERS = ['C:/Windows/Fonts', '~/AppData/Local/Microsoft/Windows/Fonts', '/System/Library/Fonts', '/Library/Fonts', '~/Library/Fonts',
           '/usr/share/fonts', '/usr/local/share/fonts', '~/.local/share/fonts', '~/.fonts']
FALLBACK = ['Malgun Gothic Bold', 'Apple SD Gothic Neo Bold', 'Noto Sans CJK KR Bold', 'Noto Sans CJK JP Bold', 'NanumGothic Bold', 'Arial Bold', 'DejaVu Sans Bold']
_fonts, _chosen = {}, []


def fonts():
    """{name: (file, index)} of every font on this computer, e.g. 'Malgun Gothic Bold'."""
    if not _fonts:
        for folder in FOLDERS:
            for path in sorted(glob.glob(os.path.expanduser(folder) + '/**/*.[toTO][tT][fcFC]', recursive=True)):
                for index in range(20 if path.lower().endswith('c') else 1):      # a .ttc holds several
                    try:
                        _fonts.setdefault(' '.join(str(s) for s in ImageFont.truetype(path, 20, index=index).getname() if s), (path, index))
                    except (OSError, ValueError):
                        break
    return _fonts


def can_write(name, text):
    """False if a letter of text is missing in that font: it would be drawn as an empty box."""
    path, index = fonts()[name]
    face = ImageFont.truetype(path, 40, index=index)
    draw = lambda c: (face.getmask(c).size, bytes(face.getmask(c)))
    try:
        blank = [draw(c) for c in '\uffff\U000e0fff']
        return all(draw(c) not in blank for c in set(text) if not c.isspace())
    except OSError:      # a broken or bitmap-only font
        return False


def use_font(*names, text=''):
    """Chooses the lettering from here on: the first of names that is installed and has every letter of text. Says which it was."""
    for name in names:
        if name in fonts() and can_write(name, text):
            _chosen[:] = [name]
            print('FONT', name)
            return name
    raise SystemExit(f'none of these fonts is installed and can write {text!r}: {names}. Look at: python paintkit.py "{text}" fonts.png')


def font(size, name=None):
    if not name and not _chosen:
        _chosen[:] = [n for n in FALLBACK if n in fonts()][:1] or sorted(fonts())[:1]
    path, index = fonts()[name or _chosen[0]]
    return ImageFont.truetype(path, int(size), index=index)


def samples(text, out, words=(), most=120):
    """A picture of text in the installed fonts that can write it, to choose from by eye. words = only names with one of these in them."""
    names = [n for n in sorted(fonts()) if (not words or any(w.lower() in n.lower() for w in words)) and can_write(n, text)]
    one = {}
    for n in names:      # one per family is enough to choose a style; its bold if there is one
        family = ImageFont.truetype(fonts()[n][0], 20, index=fonts()[n][1]).getname()[0]
        if family not in one or n == family + ' Bold':
            one[family] = n
    show = names[:most] if words else list(one.values())[:most]
    im = Image.new('RGB', (1200, 58 * -(-len(show) // 4) or 58), 'white')
    d = ImageDraw.Draw(im)
    for i, n in enumerate(show):
        x, y = 300 * (i % 4) + 8, 58 * (i // 4)
        d.text((x, y + 3), n[:36], font=font(13), fill=(110, 110, 110))
        size = 28
        while size > 12 and d.textlength(text, font=font(size, n)) > 282:
            size -= 2
        d.text((x, y + 38), text, font=font(size, n), fill='black', anchor='lm')
    im.save(out)
    print(f'{len(show)} of {len(names)} fonts that can write it are in {out}' + ('' if len(show) == len(names) else '; name a family to see its weights'))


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


def label(d, at, text, colour, width, height, name=None):
    """Text centred on at, shrunk until it fits width. name = another font than the one chosen with use_font."""
    s = height
    while s > 8 and d.textlength(text, font=font(s, name)) > width:
        s -= 2
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font(s, name))
    d.text((at[0] - (x0 + x1) / 2, at[1] - (y0 + y1) / 2), text, font=font(s, name), fill=colour)


def spray(path, kind='fir', colours=None, size=1024, seed=1):
    """Draws the cut-out picture for leaf cards (f.cards): a branch growing from the middle of the bottom edge to the top.
    kind = 'fir' (needles on side twigs), 'leaf' (broad leaves) or 'hair' (strands, the root at the bottom). colours = (wood, dark, light) as 0..255."""
    rnd, s = np.random.default_rng(seed), size * 2
    wood, dark, light = [np.array(c, float) for c in colours or (((84, 58, 38), (26, 62, 38), (96, 146, 78)) if kind == 'fir' else ((88, 66, 46), (40, 78, 30), (122, 158, 62)))]
    mean = tuple(int(v) for v in (dark + light) / 2)
    im, mask = Image.new('RGB', (s, s), mean), Image.new('L', (s, s), 0)      # green behind the holes too, or the edges turn dark
    d, m = ImageDraw.Draw(im), ImageDraw.Draw(mask)
    px = lambda p: (p[0] * s, (1 - p[1]) * s)

    def line(a, b, width, colour):
        c = tuple(int(v) for v in np.clip(colour, 0, 255))
        for q, fill in ((d, c), (m, 255)):
            q.line([px(a), px(b)], fill=fill, width=max(int(width * s), 1))

    def blade(a, way, length, wide, colour):
        way, side = np.array(way), np.array((-way[1], way[0]))
        t = np.linspace(0, 1, 12)
        half = np.sin(np.pi * t ** .8) * wide / 2
        edge = [a + way * length * u + side * h for u, h in zip(t, half)] + [a + way * length * u - side * h for u, h in zip(t[::-1], half[::-1])]
        for q, fill in ((d, tuple(int(v) for v in np.clip(colour, 0, 255))), (m, 255)):
            q.polygon([px(p) for p in edge], fill=fill)
        d.line([px(a), px(a + way * length * .92)], fill=tuple(int(v) for v in np.clip(colour * .78, 0, 255)), width=int(.003 * s))

    def needles(a, b, length):
        a, b = np.array(a), np.array(b)
        way = (b - a) / np.linalg.norm(b - a)
        count = int(np.linalg.norm(b - a) / .0030)
        line(a, b, .009, wood)
        for i in range(count):
            t = (i + rnd.random()) / count
            turn = (1 if i % 2 else -1) * np.radians(rnd.uniform(34, 62) * (1 - .55 * t ** 4))
            c, q = np.cos(turn), np.sin(turn)
            at, go = a + (b - a) * t, np.array((way[0] * c - way[1] * q, way[0] * q + way[1] * c))
            tone = np.clip(.15 + .6 * t + rnd.uniform(-.2, .25), 0, 1)
            line(at, at + go * length * rnd.uniform(.75, 1.1) * (1 - .2 * t), .0062, dark + (light - dark) * tone)

    if kind == 'hair':
        return _strands(path, d, m, im, mask, size, rnd, dark, light, colours)
    steps = 12 if kind == 'fir' else 9
    stem = lambda t: np.array((.5 + .012 * np.sin(t * 7), t * .93))
    for i in range(24):
        line(stem(i / 24), stem((i + 1) / 24), .016 * (1 - .6 * i / 24), wood)
    for i in range(steps):
        t = .05 + .83 * i / steps
        for side in (-1, 1):
            a = np.radians(rnd.uniform(44, 56))
            way = np.array((side * np.sin(a), np.cos(a)))
            if kind == 'fir':
                reach = .50 * (1 - t) ** .75 * rnd.uniform(.85, 1) + .05
                needles(stem(t), stem(t) + way * reach, .058)
            else:
                for k, far in enumerate((.30, .14)):
                    at = stem(t) + way * far * (1 - .5 * t)
                    line(stem(t), at, .006, wood)
                    tone = rnd.uniform(0, 1)
                    blade(at, way * .75 + np.array((0, .5)) * rnd.uniform(.4, 1), .20 * rnd.uniform(.85, 1.15), .115, dark + (light - dark) * tone)
    if kind == 'fir':
        needles(stem(.02), stem(1), .062)
        for k in range(5):      # and some over the stem, so it is not a bare stick
            needles(stem(.12 + .17 * k), stem(.28 + .17 * k) + np.array((rnd.uniform(-.02, .02), 0)), .05)
    else:
        blade(stem(.8), np.array((0., 1.)), .19, .11, light)
    _cut_out(path, im, mask, size)


def _cut_out(path, im, mask, size):
    out = im.convert('RGBA')
    out.putalpha(mask)
    a = np.asarray(out, np.float32)[:, :]
    a = a.reshape(size, 2, size, 2, 4).mean((1, 3))
    a[[0, -1], :, 3] = a[:, [0, -1], 3] = 0      # nothing may touch the edge, or a line shows on the card
    Image.fromarray(np.uint8(a + .5), 'RGBA').save(path)
    print('SPRAY', path, 'covered %.0f%%' % (100 * (a[..., 3] > 127).mean()))


def _strands(path, d, m, im, mask, size, rnd, dark, light, colours):
    """Hair: hundreds of strands from the root (bottom) to ragged, thinning tips (top)."""
    s = size * 2
    if not colours:
        dark, light = np.array((62, 40, 28.)), np.array((168, 120, 82.))
    clumps = np.sort(rnd.uniform(.07, .93, 15))
    order = rnd.permutation(760)
    for rank, i in enumerate(order):
        c = clumps[i % len(clumps)]
        x0 = np.clip(.5 + (rnd.random() - .5) * .93, .03, .97)
        x1 = x0 + (c - x0) * rnd.uniform(.25, .8)      # tips gather in clumps
        foot = rnd.uniform(.004, .07) if rank % 3 else .004      # no straight line where a card begins
        top = rnd.uniform(.62, .985) if rnd.random() < .6 else rnd.uniform(.86, .985)
        bend, t = rnd.uniform(-.014, .014), np.linspace(0, 1, 18)
        x = x0 + (x1 - x0) * t ** 2 + bend * np.sin(t * 5 + i)
        tone = np.clip(rank / 760 * .75 + rnd.uniform(-.18, .30), 0, 1)
        colour = dark + (light - dark) * tone
        for k in range(17):
            wide = max(int(s * .0058 * (1 - .72 * t[k] ** 2)), 1)
            shade = colour * (.72 + .28 * min(1, t[k] * 4)) * (1 + .10 * np.sin(t[k] * 9 + x0 * 3))
            q = [(x[k] * s, (1 - (foot + t[k] * (top - foot))) * s), (x[k + 1] * s, (1 - (foot + t[k + 1] * (top - foot))) * s)]
            d.line(q, fill=tuple(int(v) for v in np.clip(shade, 0, 255)), width=wide)
            m.line(q, fill=255, width=wide)
    _cut_out(path, im, mask, size)


def leaf_tile(size=1024, seed=5, count=900):
    """Grey picture of overlapping leaves like a hedge seen close, repeats both ways. Dark = deep inside."""
    rnd, s = np.random.default_rng(seed), size * 2
    im = Image.new('L', (s, s), 20)
    d = ImageDraw.Draw(im)
    for k in range(count):
        depth = k / count
        x, y, a = rnd.random(), rnd.random(), rnd.uniform(-1.1, 1.1) + np.pi / 2      # tips hang down
        long, tone = rnd.uniform(.075, .115), 40 + 150 * depth ** 1.3 + rnd.normal(0, 14)
        way, side = np.array((np.cos(a), np.sin(a))), np.array((-np.sin(a), np.cos(a)))
        t = np.linspace(0, 1, 9)
        wide = long * .30 * np.sin(np.pi * t ** .8)
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                o = np.array((x + ox, y + oy))
                if not (-.15 < o[0] < 1.15 and -.15 < o[1] < 1.15):
                    continue
                mid = [o + way * long * q for q in t]
                one, two = [m + side * w for m, w in zip(mid, wide)], [m - side * w for m, w in zip(mid, wide)]
                d.polygon([tuple(q * s) for q in one + two[::-1]], fill=int(np.clip(tone * .45, 0, 255)))      # rim: parts it from the leaf below
                small = lambda row: [tuple((m + (q - m) * .84) * s) for q, m in zip(row, mid)]
                d.polygon(small(one) + [tuple(m * s) for m in mid[::-1]], fill=int(np.clip(tone * 1.10, 0, 255)))
                d.polygon(small(two) + [tuple(m * s) for m in mid[::-1]], fill=int(np.clip(tone * .88, 0, 255)))
    return im.resize((size, size), Image.LANCZOS)


def hair_tile(size=1024, seed=4, count=2600):
    """Grey picture of overlapping strands, repeats both ways. They start and end anywhere, lie over each other in locks."""
    rnd, s = np.random.default_rng(seed), size * 2
    im = Image.new('L', (s, s), 70)
    d = ImageDraw.Draw(im)
    t = np.linspace(0, 1, 14)
    for k in range(count):
        tone = 55 + 75 * k / count + rnd.normal(0, 34)
        x0, y0, long = rnd.random(), rnd.random(), rnd.uniform(.35, .95)
        x = x0 + .012 * np.sin(2 * np.pi * (x0 * 9 + t * rnd.uniform(.3, .9))) + rnd.normal(0, .010) * t ** 2
        y = y0 + t * long
        for q in range(13):
            wide = max(int(s * .0042 * np.sin(np.pi * (.12 + .8 * t[q])) * (1.4 if k % 3 else .8)), 1)
            for ox in (-1, 0, 1):
                for oy in (-1, 0):
                    d.line([((x[q] + ox) * s, (y[q] + oy) * s), ((x[q + 1] + ox) * s, (y[q + 1] + oy) * s)], fill=int(np.clip(tone * (.80 + .35 * np.sin(np.pi * t[q])), 0, 255)), width=wide)
    g = np.asarray(im.resize((size, size), Image.LANCZOS), float)
    return Image.fromarray(np.clip(128 + (g - g.mean()) / g.std() * 46, 0, 255).astype(np.uint8))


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

    def strands(self, mask, crown, colours, shine=None, repeat=5, tones=0, depth=.006, rough=(.36, .72), drop=None):
        """Hair, fur, straw: a drawn picture of overlapping strands (hair_tile) laid round the crown (x, y) and down, as colour, relief AND
        roughness, so the light breaks up strand by strand. Never plain stripes: they look like wood. colours = dark, middle, light.
        shine = height of the bright band round the head. repeat = how often the picture goes round, drop = studs it covers downward.
        Everything else is measured from the size of the masked part.
        tones = 5 or 6 for a retro look: that few colours. Every part gets its own piece of the picture."""
        dx, dy = self.x - crown[0], self.y - crown[1]
        r, a = np.hypot(dx, dy), np.arctan2(dx, -dy) / (2 * np.pi) + .5
        size = float(np.percentile(r[mask > 0], 90))      # half the width of the head, crown or brush
        drop = drop or size * 2.6
        top = self.z[mask > 0].max()
        down = (top - self.z + r * .8) / drop                                     # goes on growing on the flat top of the head
        shift = self.table[(self.i * 331) & 4095], self.table[(self.i * 577 + 9) & 4095]
        sway = .010 * np.sin(down * 5 + a * 19) + .006 * np.sin(down * 11 + a * 41)
        wide = max(int(2 * np.pi * size * self.density() / repeat), 24)                  # the picture gets the pixels the model has: no shimmer, no blur
        tile = np.asarray(hair_tile().resize((min(wide, 1024), min(max(int(drop * self.density()), 32), 1024)), Image.LANCZOS), float) / 255
        h, w = tile.shape
        u, v = ((a + sway / repeat) * repeat + shift[0]) % 1 * w, (down + shift[1]) % 1 * h
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        at = lambda x, y: tile[y % h, x % w]
        strand = (at(i, j) * (1 - fu) + at(i + 1, j) * fu) * (1 - fv) + (at(i, j + 1) * (1 - fu) + at(i + 1, j + 1) * fu) * fv
        near = np.clip(r / (size * .35), .25, 1)      # at the crown the strands get thinner than a pixel
        relief = .5 + (strand - .5) * near
        tone = relief + .16 * (self.noise(1.7, 2) - .5) - .30 * np.clip((1 - self.ao) * 1.2 - .25, 0, 1)
        band = 0 * tone
        if shine is not None:
            band = np.exp(-(((self.z - shine) / size + .19 * (.5 - strand)) / .165) ** 2) * (.35 + .75 * strand)
            tone = tone + .36 * band
        tone = np.clip(tone, 0, 1)
        if tones:
            tone = np.round(tone * (tones - 1)) / (tones - 1)
        dark, middle, light = [np.array(c, float) for c in colours]
        t = tone[:, None]
        colour = np.where(t < .5, dark + (middle - dark) * t * 2, middle + (light - middle) * (t * 2 - 1))
        m = np.clip(mask, 0, 1)
        k = m[:, None]
        self.rgb, self.alpha = self.rgb * (1 - k) + colour * k, np.maximum(self.alpha, m)
        self.height += m * (relief - .5) * depth
        self.rough = self.rough * (1 - m) + m * np.clip(rough[1] - (rough[1] - rough[0]) * (.85 * relief + .45 * np.clip(band, 0, 1)), .2, 1)

    def leaves(self, mask, colours, size=2.4, tones=0, depth=.02, rough=(.55, .9)):
        """Leaves on a solid crown: a drawn picture of overlapping leaves (leaf_tile) from three sides, as colour, relief and roughness, darker
        low down and in the folds, warmer on top. colours = dark, middle, light. size = studs the picture covers, about 10 leaves."""
        side = min(max(int(size * self.density()), 24), 1024)
        tile = np.asarray(leaf_tile().resize((side, side), Image.LANCZOS), float) / 255

        def at(u, v):
            u, v = u / size % 1 * side, v / size % 1 * side
            i, j = np.floor(u).astype(int), np.floor(v).astype(int)
            fu, fv = u - i, v - j
            g = lambda x, y: tile[y % side, x % side]
            return (g(i, j) * (1 - fu) + g(i + 1, j) * fu) * (1 - fv) + (g(i, j + 1) * (1 - fu) + g(i + 1, j + 1) * fu) * fv
        w = np.abs(self.n) ** 6
        w = w / np.maximum(w.sum(1), 1e-9)[:, None]
        leaf = w[:, 0] * at(self.y, -self.z) + w[:, 1] * at(self.x + .4 * size, -self.z) + w[:, 2] * at(self.x, self.y)
        m = np.clip(mask, 0, 1)
        z = self.z[m > 0]
        high = np.clip((self.z - z.min()) / max(np.ptp(z), 1e-6), 0, 1)
        tone = .10 + leaf * .62 + .34 * (high - .45) + .20 * (self.noise(.9, 2) - .5) - .45 * np.clip((1 - self.ao) * 1.3 - .15, 0, 1)
        tone = np.clip(tone, 0, 1)
        if tones:
            tone = np.round(tone * (tones - 1)) / (tones - 1)
        dark, middle, light = [np.array(c, float) for c in colours]
        t, k = tone[:, None], m[:, None]
        colour = np.where(t < .5, dark + (middle - dark) * t * 2, middle + (light - middle) * (t * 2 - 1))
        self.rgb, self.alpha = self.rgb * (1 - k) + colour * k, np.maximum(self.alpha, m)
        self.height += m * leaf * depth
        self.rough = self.rough * (1 - m) + m * (rough[1] - (rough[1] - rough[0]) * leaf)

    def density(self):
        """texture pixels per stud"""
        step = np.linalg.norm(np.diff(self.pos, axis=1), axis=2)[(self.ids[:, 1:] == self.ids[:, :-1]) & self.on[:, 1:]]
        return 1 / max(float(np.median(step)), 1e-6)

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


if __name__ == '__main__':      # python paintkit.py "TEXT" fonts.png [words in the font's name]
    if len(sys.argv) < 3:
        sys.exit('python paintkit.py "TEXT" fonts.png [words in the font\'s name]')
    samples(sys.argv[1], sys.argv[2], sys.argv[3:])
