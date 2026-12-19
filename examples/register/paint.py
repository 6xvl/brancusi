"""python paint.py OUT"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
import layout as L
from paintkit import Paint, font, use_font
p = Paint('pos', sys.argv[1])
use_font('Malgun Gothic Bold', 'Apple SD Gothic Neo Bold', 'Noto Sans CJK KR Bold', 'NanumGothic Bold', text='편의점 커피')      # office machine: plain bold sans on keys and labels
DENSE = 560      # texture pixels per stud on the lettered parts
ALL = sorted(set(p.names.values()))
like = lambda *s: p.part(*[n for n in ALL if n.startswith(s)])
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def plane(origin, right, up):
    o, r, u = [np.array(q, float) for q in (origin, right, up)]
    q = p.p - o
    return q @ (r / np.linalg.norm(r)), q @ (u / np.linalg.norm(u)), p.n @ (np.cross(r, u) / np.linalg.norm(np.cross(r, u)))


def decal(mask, u, v, size, image, strength=1.):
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
    new = m + p.alpha * (1 - m)
    k = np.where(new > 1e-6, m / np.maximum(new, 1e-6), 0)[:, None]
    p.rgb, p.alpha = p.rgb * (1 - k) + s[:, :3] * k, new
    return m


def sheet(size, scale, draw):
    scale *= 2
    im = Image.new('RGBA', (int(size[0] * scale), int(size[1] * scale)), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), lambda x, y: ((x + size[0] / 2) * scale, (size[1] / 2 - y) * scale), scale)
    a = np.asarray(im, np.float32) / 255      # shrink to the texture's own sharpness, or it samples jagged
    a[..., :3] *= a[..., 3:]
    h, w = max(int(size[1] * DENSE), 8), max(int(size[0] * DENSE), 8)
    b = np.dstack([np.asarray(Image.fromarray(a[..., c]).resize((w, h), Image.BOX)) for c in range(4)])
    b[..., :3] /= np.maximum(b[..., 3:], 1e-6)
    return Image.fromarray(np.uint8(np.clip(b, 0, 1) * 255 + .5), 'RGBA')


def label(d, at, text, colour, width, height):
    s = height
    while s > 8 and d.textlength(text, font=font(s)) > width:
        s -= 2
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font(s))
    d.text((at[0] - (x0 + x1) / 2, at[1] - (y0 + y1) / 2), text, font=font(s), fill=colour)


# ---- surfaces: plastic with a fine grain, nothing dirty
plastic = like('Shell', 'Hump', 'Arm', 'Foot', 'Board', 'PrintBody', 'PrintLid', 'PadBody', 'Head', 'FeedKey')
grain = p.noise(95, 2) - .5
p.rough = p.rough * 0 + .44 + .05 * (p.noise(1.5) - .5)
p.height += (plastic + like('Safe', 'Tray', 'Swipe', 'BoardBase', 'ArmCore', 'Grip')) * grain * .00008
p.rough += like('Bezel', 'PadGlass') * -.30 + like('Cable', 'SafeFoot', 'BoardFoot') * .25 + like('Receipt', 'Notes') * .35 + like('Safe', 'Tray') * .05
p.over(p.ramp(1 - p.ao, .55, 1) * (1 - like('Notes', 'Receipt')), (.10, .10, .11), .30)
bare = like('Cutter', 'Lock', 'NoteClip', 'PenTip', 'Coin')
p.over(bare, (.66, .67, .69), 1)
p.metal = bare
p.rough = p.rough * (1 - bare) + bare * (.30 + .10 * p.noise((60, 4, 60)))

# ---- vents on the backs of both screens, and the slot of the card swipe
for side, o, sy in (('S', L.STAFF, 1), ('C', L.CUSTOMER, -1)):
    u, v, n = plane(o, (-sy, 0, 0), (0, sy * L.S, L.C))
    wide, top = (.62, .10) if side == 'S' else (.40, .04)
    rows = np.abs((v / .052) % 1 - .5) < .20
    slot = like('Hump' + side) * (n > .9) * (np.abs(u) > .28) * (np.abs(u) < wide) * rows * (v > top - .20) * (v < top + .21)
    p.over(slot, (.07, .07, .08), .95)
    p.height -= slot * .006
u, v, n = plane(L.STAFF, (1, 0, 0), (0, L.S, L.C))
slit = like('Swipe') * (n > .7) * (np.abs(u - 1.153) < .0085)
p.over(slit, (.01, .01, .01), 1)
p.height -= slit * .010

# ---- keys
u, v, n = plane(L.KEYS_AT, (1, 0, 0), (0, math.cos(L.KEYS_LEAN), math.sin(L.KEYS_LEAN)))
key = p.part(*[q for q in ALL if q.startswith('Key')])


def caps(d, at, s):
    for x, y, w, text, tone in L.keys():
        (x0, y0), (x1, y1) = at(x - w / 2 - .007, y + L.PITCH / 2), at(x + w / 2 + .007, y - L.PITCH / 2)
        if tone != L.W:
            d.rectangle([x0, y0, x1, y1], fill=rgb(tone) + (255,))


def letters(d, at, s):
    for x, y, w, text, tone in L.keys():
        label(d, at(x, y + .004), text, (250, 250, 248, 255) if tone in (L.D, L.R) else (32, 38, 44, 255), (w - .034) * s, (.054 if text.isdigit() else .036) * s)


decal(key, u, v, L.KEYS_SIZE, sheet(L.KEYS_SIZE, 900, caps))
decal(key * (n > .95), u, v, L.KEYS_SIZE, sheet(L.KEYS_SIZE, 900, letters))

# ---- card pad
(ly, lz), (hy, hz) = L.PAD_LOW, L.PAD_HIGH
u, v, n = plane((L.PAD_X, (ly + hy) / 2, (lz + hz) / 2), (-1, 0, 0), (0, -math.cos(L.PAD_LEAN), math.sin(L.PAD_LEAN)))
size = (L.PAD_W, L.PAD_LEN)


def pad_caps(d, at, s):
    for x, y, w, text, tone in L.pad_keys():
        h = .062 if w < .12 else .078
        if tone != 'f4f3ee':
            d.rectangle([*at(x - w / 2 - .004, y + h / 2), *at(x + w / 2 + .004, y - h / 2)], fill=rgb(tone) + (255,))


def pad_letters(d, at, s):
    for x, y, w, text, tone in L.pad_keys():
        label(d, at(x, y), text, (32, 38, 44, 255) if tone in ('f4f3ee', L.Y) else (250, 250, 248, 255), (w - .03) * s, (.040 if len(text) == 1 else .034) * s)


def lcd(d, at, s):
    d.rounded_rectangle([*at(-.232, .285), *at(.232, .045)], .012 * s, fill=(214, 236, 232, 255))
    d.rectangle([*at(-.232, .273), *at(.232, .233)], fill=(31, 122, 114, 255))
    label(d, at(0, .253), '편의점', (255, 255, 255, 255), .3 * s, .028 * s)
    label(d, at(0, .188), '카드를 넣어 주세요', (29, 43, 42, 255), .40 * s, .042 * s)
    d.rounded_rectangle([*at(-.20, .148), *at(.20, .066)], .010 * s, fill=(255, 255, 255, 255), outline=(150, 180, 175, 255), width=3)
    label(d, at(-.155, .107), '서명', (120, 140, 136, 255), .1 * s, .026 * s)


pad = p.part(*[q for q in ALL if q.startswith('PadKey')])
decal(pad, u, v, size, sheet(size, 1200, pad_caps))
decal(pad * (n > .9), u, v, size, sheet(size, 1200, pad_letters))
decal(like('PadGlass') * (n > .9), u, v, size, sheet(size, 1200, lcd))

# ---- printer panel and the receipt
u, v, n = plane((1.66, -.44, .235), (1, 0, 0), (0, 0, 1))
decal(like('FeedKey') * (n > .9), u, v, (.62, .17), sheet((.62, .17), 1200, lambda d, at, s: label(d, at(-.19, 0), '급지', (50, 56, 62, 255), .11 * s, .040 * s)))


def receipt(d, at, s):
    ink, y = (44, 46, 52, 255), .165
    label(d, at(0, y), '편의점', ink, .3 * s, .058 * s)
    rule = lambda y: d.line([*at(-.20, y), *at(.20, y)], fill=ink, width=3)
    rule(.112)
    for i, (a, b) in enumerate((('참치 김밥', '2,200'), ('까르보나라', '1,600'), ('감자칩', '1,100'))):
        d.text(at(-.20, .082 - i * .042), a, font=font(.029 * s), fill=ink, anchor='lm')
        d.text(at(.20, .082 - i * .042), b, font=font(.029 * s), fill=ink, anchor='rm')
    rule(-.036)
    d.text(at(-.20, -.066), '합계', font=font(.036 * s), fill=ink, anchor='lm')
    d.text(at(.20, -.066), '4,900원', font=font(.036 * s), fill=ink, anchor='rm')
    rule(-.098)
    label(d, at(0, -.130), '감사합니다', ink, .3 * s, .030 * s)


u, v, n = plane((1.66, -.27, .835), (1, 0, 0), (0, 0, 1))
decal(like('Receipt') * (n > .15), u, v, (.5, .46), sheet((.5, .46), 1400, receipt))
# ---- notes: a band and an edge, no real money
for i in range(4):
    m = like(f'Notes{i}')
    p.over(m, [(.80, .66, .42), (.46, .62, .50), (.45, .54, .68), (.74, .52, .47)][i], 1)
    p.over(m * (np.abs(p.y + .10) < .035) * (p.n[:, 2] > .5), (.93, .91, .85), 1)
pads = p.part(*[q for q in ALL if q.startswith('Key')]) > 0
same = (p.ids[:, 1:] == p.ids[:, :-1]) & p.on[:, 1:] & p.on[:, :-1]
names = np.vectorize(lambda i: p.names.get(i, '').startswith('Key'))(p.ids[:, 1:])
step = np.linalg.norm(np.diff(p.pos, axis=1), axis=2)[same & names]
print('keys: texture pixels per stud', round(1 / np.median(step[step > 1e-6])))
p.save()
