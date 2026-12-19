import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
import numpy as np
from PIL import Image, ImageDraw
from paintkit import Paint, sheet, label, font, use_font
import layout as L
OUT = sys.argv[1]
use_font('Malgun Gothic Bold', 'Apple SD Gothic Neo Bold', 'Noto Sans CJK KR Bold', 'NanumGothic Bold', text='편의점 커피')      # an appliance: plain bold sans, easy to read from a step away
p = Paint('coffee', OUT)
ALL = sorted(set(p.names.values())); like = lambda *s: p.part(*[n for n in ALL if n.startswith(s)])
WHITE, DARK, GREY = (238, 236, 230, 255), (34, 35, 39, 255), (120, 124, 130, 255)
# plastic grain, brushed steel sides, dirt only in the corners
black = like('Chassis', 'ScreenShell', 'Tray', 'Lid', 'Collar', 'BinFront', 'SpoutBack', 'Foot')
p.rough = p.rough * 0 + .46 + .06 * (p.noise(1.6) - .5)
p.height += black * (p.noise(90, 2) - .5) * .00012
steel = like('Cheek', 'BackPanel', 'Spout') * (1 - like('SpoutBack', 'SpoutBadge')); brush = p.noise((5, 5, 150), 2) - .5
p.rough += steel * (-.10 + .16 * brush); p.height += steel * brush * .00006
p.over(steel * np.abs(brush), (.35, .36, .38), .10)
p.over(p.ramp(1 - p.ao, .55, 1) * (1 - like('Cup', 'Heap', 'Bean')), (.08, .08, .09), .32)
metal = like('Nozzle', 'Grille', 'Tap', 'TapFlange', 'Lock') * (1 - like('TapRing'))
p.over(metal, (.70, .71, .73), 1); p.metal = metal.copy()
p.rough = p.rough * (1 - metal) + metal * (.26 + .14 * p.noise((4, 70, 40)))
p.rough += like('Bezel') * -.34 + like('Hose', 'Cord') * .2 + like('Cup', 'Sleeve') * .3
# beans: every texel belongs to its nearest of many scattered beans
heap = like('Heap') > 0
q = p.p[heap]; cell = np.array([.074, .074, .056]); base = np.floor(q / cell); best = np.full(len(q), 9.); second = best.copy(); tone = np.zeros(len(q)); groove = np.zeros(len(q))
for d in np.ndindex(3, 3, 3):
    c = base + np.array(d) - 1
    h = lambda k: (np.abs(np.sin(c @ np.array([12.9898, 78.233, 37.719]) + k * 4.1) * 43758.5453) % 1)
    at = (c + np.stack([h(1), h(2), h(3)], 1) * .8 + .1) * cell; v = q - at
    ang = h(4) * 6.28; ax = np.stack([h(7) - .5, h(8) - .5, h(9) - .5], 1) + 1e-4; ax /= np.linalg.norm(ax, axis=1, keepdims=True); al = (v * ax).sum(1)
    dist = np.sqrt(np.maximum((v ** 2).sum(1) - .45 * al ** 2, 0)); near = dist < best
    second = np.where(near, best, np.minimum(second, dist)); best = np.where(near, dist, best); tone = np.where(near, h(5), tone)
    groove = np.where(near, np.exp(-((np.abs(np.cross(v, ax)[:, 1]) / .006) ** 2)) * (h(6) > .45), groove)
gap = np.clip((second - best) / .016, 0, 1); col = np.array([.33, .19, .105]) * (.62 + .62 * tone)[:, None] * (.22 + .78 * gap)[:, None] * (1 - .55 * groove * gap)[:, None]
p.rgb[heap], p.alpha[heap] = col, 1; p.height[heap] = gap * .010 - groove * .004; p.rough[heap] = .34 + .2 * tone
loose = like('Bean'); p.over(loose, (.32, .185, .10), 1); p.over(loose * (np.abs(p.noise(30, 1) - .5) < .05), (.12, .06, .03), .7); p.rough += loose * -.10
# seams and screws on the steel sides, name on the cheek
for s, part in ((1, 'CheekR'), (-1, 'CheekL')):
    u, v, n = p.plane((s * L.W, .42, 1.55), (0, s, 0), (0, 0, 1)); m = like(part) * (n > .9)
    line = m * (np.abs(v + .93) < .006) ; p.over(line, (.10, .10, .11), .9); p.height -= line * .006
    for a, b in ((-.85, -1.14), (.85, -1.14), (.85, 1.72)):
        r = np.hypot(u - a, v - b); p.over(m * (r < .034), (.52, .53, .55), 1); p.over(m * (np.abs(r - .036) < .005), (.15, .15, .16), .9); p.over(m * (r < .020) * ((np.abs(u - a) < .0045) | (np.abs(v - b) < .0045)), (.08, .08, .09), 1)
    size = (1.1, .9)
    def name(d, at, k):
        label(d, at(0, .16), '편의점', DARK, 1.0 * k, .34 * k); d.rectangle([*at(-.30, -.06), *at(.30, -.075)], fill=(176, 92, 48, 255)); label(d, at(0, -.20), '갓 내린 커피', DARK, .9 * k, .125 * k)
    p.decal(m, u, v, size, sheet(size, 700, name, 330))
# notice on the bay's back wall
u, v, n = p.plane(L.NOTE, (1, 0, 0), (0, 0, 1))
def notice(d, at, k):
    d.rounded_rectangle([*at(-.34, .19), *at(.34, -.19)], .03 * k, fill=WHITE); d.rounded_rectangle([*at(-.34, .19), *at(.34, .075)], .03 * k, fill=(176, 92, 48, 255))
    label(d, at(0, .133), '뜨거워요! 조심하세요', WHITE, .60 * k, .060 * k)
    for i, t in enumerate(('1. 컵을 놓아요', '2. 메뉴를 골라요', '3. 컵을 꺼내요')): d.text(at(-.30, .022 - i * .078), t, font=font(.046 * k), fill=DARK, anchor='lm')
p.decal(like('Chassis') * (n > .95) * (np.abs(p.y - L.BAY) < .03), u, v, L.NOTE_SIZE, sheet(L.NOTE_SIZE, 1100, notice, 330))
u, v, n = p.plane(L.BIN, (1, 0, 0), (0, 0, 1))
p.decal(like('BinFront') * (n > .95), u, v, (1.8, .44), sheet((1.8, .44), 900, lambda d, at, k: (label(d, at(-.62, .03), '찌꺼기통', (214, 212, 206, 255), .36 * k, .085 * k), label(d, at(.60, .03), '당겨서 열기', (150, 150, 150, 255), .36 * k, .060 * k)), 430))
u, v, n = p.plane((0, -1.262, 1.945), (1, 0, 0), (0, 0, 1))
p.decal(like('SpoutBadge') * (n > .9), u, v, (.34, .10), sheet((.34, .10), 1600, lambda d, at, k: label(d, at(0, 0), '커피', WHITE, .28 * k, .066 * k), 650))
# back panel: two vent fields and a plate that says what it is
u, v, n = p.plane((0, L.D1, 1.95), (-1, 0, 0), (0, 0, 1)); m = like('BackPanel') * (n > .9)
slots = m * (np.abs(v - .80) < .30) * (np.abs(np.abs(u) - .42) < .30) * (np.abs((v / .075) % 1 - .5) < .22); p.over(slots, (.04, .04, .045), 1); p.height -= slots * .012
def plate_(d, at, k):
    d.rectangle([*at(-.40, .20), *at(.40, -.20)], fill=WHITE, outline=GREY, width=int(.006 * k)); label(d, at(0, .13), '전자동 커피머신', DARK, .7 * k, .066 * k)
    for i, t in enumerate(('전원  220V  60Hz', '물을 먼저 잠그고 여세요', '젖은 손으로 만지지 마세요')): label(d, at(0, .035 - i * .075), t, DARK, .72 * k, .046 * k)
p.decal(m, u + 0, v + .35, (.8, .4), sheet((.8, .4), 1100, plate_, 330))
for a in (-.82, .82):
    for b in (-1.22, 1.22):
        r = np.hypot(u - a, v - b); p.over(m * (r < .032), (.45, .46, .48), 1); p.over(m * (r < .02) * ((np.abs(u - a) < .0045) | (np.abs(v - b) < .0045)), (.07, .07, .08), 1)
# paper cup sleeve: name wrapped round it
cx, cy, cz = L.CUP; m = like('Sleeve'); a = np.arctan2(p.x - cx, -(p.y - cy)); u = a * .215; v = p.z - cz - .255
rib = m * (np.abs((a * 24 / math.pi) % 1 - .5) < .12); p.height -= rib * .0015; p.over(rib, (.2, .12, .07), .10)
for o in (0, math.pi):
    uu = ((a - o + math.pi) % (2 * math.pi) - math.pi) * .215
    p.decal(m, uu, v, (.36, .20), sheet((.36, .20), 1600, lambda d, at, k: label(d, at(0, 0), '편의점', WHITE, .30 * k, .115 * k), 650))
p.over(like('Coffee') * (p.noise(14, 2) > .55), (.55, .36, .20), .5); p.rough += like('Coffee') * -.3
p.save()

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
