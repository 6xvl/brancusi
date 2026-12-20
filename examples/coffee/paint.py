import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
import numpy as np
from PIL import Image, ImageDraw
from paintkit import label, font, use_font
from trimsheet import Sheet
from atlas import AT, SIZE
OUT = sys.argv[1]; s = Sheet(SIZE, AT); rng = s.rng; size = lambda n: (AT[n][3], AT[n][2])
use_font('Malgun Gothic Bold', 'Apple SD Gothic Neo Bold', 'Noto Sans CJK KR Bold', 'NanumGothic Bold', text='편의점 커피')      # an appliance: plain bold sans, easy to read from a step away
def brushed(n, px, rough):      # px = pixels per stud there, so the lines are equally long and thin everywhere
    g = .6 * s.noise(n, 1.5 * px, .012 * px) + .4 * s.noise(n, .6 * px, .024 * px); s.flat(n, rough=rough + .16 * g, height=g * .10); return g
for n, px in (('steel', 106), ('logo', 331), ('plate', 400), ('vent', 267), ('screw', 800)): g = brushed(n, px, .36); s.over(n, (.30, .31, .33), np.abs(g) * .16)
s.flat('seam', rough=.5); s.over('seam', (.06, .06, .07), .9)
s.flat('plastic', rough=.46 + .10 * s.noise('plastic', 40, 40), height=s.noise('plastic', 2, 2) * .35)
g = brushed('metal', 130, .30); s.over('metal', np.array([.70, .71, .73]) + (g * .10)[..., None], 1); s.flat('metal', metal=1)
for n, r in dict(rubber=.68, gloss=.12, paper=.76, sleeve=.74, edge=.34, badge=.46, bin=.46, pull=.46, notice=.46, coffee=.10).items(): s.flat(n, rough=r)
s.over('edge', (.86, .87, .89), np.clip(.13 + .22 * s.noise('edge', 26, 30), 0, .3))
# beans: every pixel belongs to its nearest of many scattered, turned ovals
h, w = size('beans'); yy, xx = np.mgrid[0:h, 0:w]; step = 17; best = np.full((h, w), 99.); second = best.copy(); tone = np.zeros((h, w)); groove = np.zeros((h, w))
for j in range(-1, h // step + 2):
    for i in range(-1, w // step + 2):
        cx, cy = (i + .5 * (j % 2) + rng.uniform(-.25, .25)) * step, (j + rng.uniform(-.25, .25)) * step; t, q = rng.uniform(0, math.pi), rng.random(); dx, dy = xx - cx, yy - cy
        u, v = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t); dist = np.hypot(u * .78, v * 1.15); near = dist < best
        second = np.where(near, best, np.minimum(second, dist)); best = np.where(near, dist, best); tone = np.where(near, q, tone)
        groove = np.where(near, np.exp(-((v + 1.2 * np.sin(u * .35)) / 1.1) ** 2) * (np.abs(u) < 8) * (rng.random() > .4), groove)
gap = np.clip((second - best) / 4.5, 0, 1); dome = np.sqrt(np.clip(1 - (best / 12) ** 2, 0, 1))
s.over('beans', np.array([.36, .205, .11]) * ((.6 + .6 * tone) * (.16 + .84 * gap) * (.65 + .35 * dome) * (1 - .6 * groove * gap))[..., None], 1); s.flat('beans', rough=.36 + .2 * tone, height=gap * 1.6 + dome * 2 - groove)
h, w = size('coffee'); yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot(xx - w / 2, yy - h / 2) / (w / 2); s.over('coffee', (.58, .37, .20), np.clip(np.exp(-((r - .93) / .07) ** 2) + .35 * (s.noise('coffee', 14, 14) > .12) * (r > .55), 0, .85))
h, w = size('vent'); slot = ((np.abs((np.arange(h) / h * 8) % 1 - .5) < .24)[:, None] & (np.abs(np.arange(w) / w - .5) < .47)[None]).astype(float); s.over('vent', (.035, .035, .04), slot); s.flat('vent', height=-3 * slot)
rib = (np.abs((np.arange(AT['sleeve'][2]) / AT['sleeve'][2] * 24) % 1 - .5) < .14) * -.9; s.flat('sleeve', height=rib[None])
WHITE, INK, SOFT, RUST = (238, 236, 230, 255), (34, 35, 39, 255), (150, 152, 156, 255), (176, 92, 48, 255)
def logo(d, at, k): label(d, at(0, .16), '편의점', INK, 1.0 * k, .34 * k); d.rectangle([*at(-.30, -.06), *at(.30, -.075)], fill=RUST); label(d, at(0, -.20), '갓 내린 커피', INK, .9 * k, .125 * k)
def plate(d, at, k):
    d.rectangle([*at(-.39, .19), *at(.39, -.19)], fill=WHITE, outline=SOFT, width=int(.006 * k)); label(d, at(0, .12), '전자동 커피머신', INK, .7 * k, .070 * k)
    for i, t in enumerate(('전원  220V  60Hz', '물을 먼저 잠그고 여세요', '젖은 손으로 만지지 마세요')): label(d, at(0, .025 - i * .075), t, INK, .72 * k, .050 * k)
def notice(d, at, k):
    d.rounded_rectangle([*at(-.34, .19), *at(.34, -.19)], .03 * k, fill=WHITE); d.rounded_rectangle([*at(-.34, .19), *at(.34, .075)], .03 * k, fill=RUST); label(d, at(0, .133), '뜨거워요! 조심하세요', WHITE, .60 * k, .062 * k)
    for i, t in enumerate(('1. 컵을 놓아요', '2. 메뉴를 골라요', '3. 컵을 꺼내요')): d.text(at(-.29, .022 - i * .078), t, font=font(.052 * k), fill=INK, anchor='lm')
def screw(d, at, k): d.ellipse([*at(-.037, .037), *at(.037, -.037)], fill=(52, 53, 56, 255)); d.ellipse([*at(-.031, .031), *at(.031, -.031)], fill=(150, 153, 158, 255)); [d.rectangle([*at(-x, y), *at(x, -y)], fill=(38, 38, 42, 255)) for x, y in ((.019, .0045), (.0045, .019))]
s.draw('logo', 1.1, logo, .5); s.draw('plate', .8, plate, .5); s.draw('notice', .70, notice, .5); s.draw('screw', .08, screw)
s.draw('badge', .34, lambda d, at, k: label(d, at(0, 0), '커피', WHITE, .28 * k, .066 * k)); s.draw('sleeve', .672, lambda d, at, k: label(d, at(0, 0), '편의점', WHITE, .34 * k, .130 * k))
s.draw('bin', .42, lambda d, at, k: label(d, at(0, 0), '찌꺼기통', (214, 212, 206, 255), .38 * k, .090 * k)); s.draw('pull', .36, lambda d, at, k: label(d, at(0, 0), '당겨서 열기', SOFT, .32 * k, .062 * k))
s.save(OUT, 'coffee')

# ---- what the touch screen shows: own drawings, no brand
W, H = 1260, 660; im = Image.new('RGB', (W * 2, H * 2), (22, 20, 20)); d = ImageDraw.Draw(im); k = 2
T = lambda x, y, t, s, c, a='mm': d.text((x * k, y * k), t, font=font(s * k), fill=c, anchor=a)
d.rectangle([0, 0, W * k, 78 * k], fill=(38, 33, 31)); T(36, 39, '편의점 커피', 34, (255, 244, 230), 'lm'); T(W - 36, 39, '24시간', 24, (226, 160, 104), 'rm'); T(W / 2, 39, '메뉴를 골라 주세요', 26, (200, 190, 182))
MENU = [('아메리카노', '1,200원', (74, 40, 22), 0, 0), ('카페라떼', '1,800원', (196, 146, 100), 1, 0), ('카푸치노', '1,800원', (214, 176, 134), 2, 0), ('에스프레소', '1,000원', (48, 26, 16), 3, 0),
        ('아이스 커피', '1,500원', (88, 48, 26), 0, 1), ('아이스 라떼', '2,000원', (204, 160, 118), 1, 1), ('바닐라 라떼', '2,000원', (226, 196, 150), 2, 1), ('뜨거운 물', '무료', (150, 186, 204), 3, 1)]
for nme, won, c, i, j in MENU:
    x, y = 30 + i * 304, 96 + j * 276; ice = nme.startswith('아이스')
    d.rounded_rectangle([x * k, y * k, (x + 288) * k, (y + 262) * k], 20 * k, fill=(50, 45, 43) if (i, j) != (0, 0) else (120, 62, 32))
    mx, top, bot = x + 144, y + 34, y + 152
    if ice: d.polygon([((mx + a) * k, b * k) for a, b in ((-46, top - 8), (46, top - 8), (34, bot + 4), (-34, bot + 4))], fill=(212, 226, 232)); d.polygon([((mx + a) * k, b * k) for a, b in ((-40, top + 14), (40, top + 14), (30, bot - 2), (-30, bot - 2))], fill=c); [d.rounded_rectangle([(mx + a) * k, (top + b) * k, (mx + a + 24) * k, (top + b + 22) * k], 5 * k, fill=tuple(min(255, v + 52) for v in c)) for a, b in ((-30, 20), (4, 26), (-14, 50))]; d.line([(mx + 14) * k, (top + 26) * k, (mx + 30) * k, (top - 30) * k], fill=(238, 120, 90), width=7 * k)
    else:
        d.arc([(mx + 30) * k, (top + 26) * k, (mx + 78) * k, (top + 78) * k], -100, 100, fill=(242, 238, 230), width=10 * k); d.rounded_rectangle([(mx - 52) * k, (top + 4) * k, (mx + 52) * k, (bot - 8) * k], 26 * k, fill=(242, 238, 230)); d.rectangle([(mx - 52) * k, (top + 4) * k, (mx + 52) * k, (top + 40) * k], fill=(242, 238, 230))
        d.ellipse([(mx - 52) * k, (top - 10) * k, (mx + 52) * k, (top + 20) * k], fill=(250, 248, 242)); d.ellipse([(mx - 44) * k, (top - 6) * k, (mx + 44) * k, (top + 16) * k], fill=c); d.rounded_rectangle([(mx - 68) * k, (bot - 4) * k, (mx + 68) * k, (bot + 6) * k], 5 * k, fill=(226, 220, 210))
        for s in (-18, 0, 18): d.line([((mx + s + 4 * math.sin(t / 3)) * k, (top - 14 - t * 1.0) * k) for t in range(0, 14)], fill=(190, 182, 176), width=3 * k)
    T(mx, y + 192, nme, 30, (255, 250, 244)); T(mx, y + 231, won, 25, (240, 178, 120) if (i, j) != (0, 0) else (255, 222, 190))
im.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, 'screen.png'))
