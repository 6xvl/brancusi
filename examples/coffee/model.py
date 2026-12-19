import math, os, random, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
from loops import *
import layout as L
f = Forge('coffee', sys.argv[sys.argv.index('--') + 1], clear=('Screen', 'Led', 'Glass'), res=2048)
random.seed(8)
W, D0, D1, H = L.W, L.D0, L.D1, L.H

def arc(cx, cy, r, a0, a1, n=5):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ---- body: ONE side profile with the cup bay cut into it, carried across. Silver cheeks are the same profile, a little proud
def profile(g):      # g = how far the cheek stands out past the black body
    lo, fl, ro, ba = .16 - g * .6, L.FLOOR + g, L.ROOF - g, L.BAY - g
    return ([(D1 + g, lo + .05)] + arc(D1 + g - .16, H + g - .16, .16, 0, 90) + arc(-1.02, H + g - .12, .12, 90, 168) +
            [(-1.46 - g, 2.30)] + arc(-1.40 - g, ro + .06, .06, 168, 270, 4) + arc(ba - .10, ro - .10, -.10, 270, 180, 5)[::1] +
            arc(ba - .12, fl + .12, .12, 0, -90, 5) + arc(D0 - g + .06, fl - .06, .06, 90, 180, 4) + [(D0 - g, lo + .05), (D0 - g + .05, lo), (D1 + g - .05, lo)])
def clean(p):
    out = []
    for q in p:
        if not out or math.dist(q, out[-1]) > 1e-4: out.append(q)
    return out
bay = profile(0)
f.extrude('Chassis', 'Dark', clean(bay), (-W + .05, W - .05), .012)
f.extrude('CheekR', 'Body', clean(profile(.035)), (W - .07, W + .07), .026)
f.extrude('CheekL', 'Body', clean(profile(.035)), (-W - .07, -W + .07), .026)
foot = f.lathe('Foot', 'Dark', (W - .16, -1.12), [(0, 0), (.125, 0), (.135, .012), (.135, .05), (.12, .065), (.085, .075), (.085, .20), (0, .20)], 24)
f.copy(foot, mirror=True); f.copy(foot, (0, 2.30, 0)); f.copy(foot, (0, 2.30, 0), mirror=True)

# ---- touch screen: moulded shell, dark bezel, glass, and the neck that carries it
S = upright(*L.SCREEN, L.LEAN); gw, gh = L.GLASS
housing(f, 'ScreenShell', 'Dark', S, [(0, 0, 1.9, .95, .10, -.40), (0, 0, 2.2, 1.18, .12, -.30), (0, 0, gw + .30, gh + .28, .12, -.17), (0, 0, gw + .33, gh + .31, .13, -.14), (0, 0, gw + .33, gh + .31, .13, -.06), (0, 0, gw + .29, gh + .27, .11, -.025)], 6)
plate(f, 'Bezel', 'Dark', S, gw + .24, gh + .22, .085, -.06, -.004, .012)
plate(f, 'LightBar', 'Led', S, 1.5, .030, .014, -.04, .000, .004, at=(0, -gh / 2 - .073), seg=3)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
q = [bm.verts.new(S @ Vector((x * gw / 2, y * gh / 2, .006))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
r_ = [bm.verts.new(S @ Vector((x * gw / 2, y * gh / 2, -.02))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
for l, c in zip(bm.faces.new(q).loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
for face in [bm.faces.new(r_[::-1])] + [bm.faces.new((r_[i], r_[(i + 1) % 4], q[(i + 1) % 4], q[i])) for i in range(4)]:
    for l in face.loops: l[uv].uv = (.004, .004)
f.finish(bm, 'Touch', 'Screen', 0)

# ---- spout block: hangs from the bay's ceiling, slides up and down on two rods
SP = flat(0, -.98)
housing(f, 'SpoutBack', 'Dark', SP, [(0, .10, .50, .46, .06, 1.80), (0, .10, .54, .50, .07, 1.83), (0, .10, .54, .50, .07, 2.22)], 4)
housing(f, 'Spout', 'Body', SP, [(0, -.02, .40, .34, .06, 1.665), (0, -.02, .47, .41, .08, 1.69), (0, -.02, .60, .50, .10, 1.80), (0, -.02, .62, .52, .10, 1.86), (0, -.02, .62, .52, .10, 2.03), (0, -.02, .58, .48, .08, 2.06)], 5)
tip = f.lathe('Nozzle', 'Metal', (.095, -1.00), [(.030, 1.60), (.044, 1.55), (.050, 1.55), (.056, 1.57), (.062, 1.62), (.066, 1.70), (0, 1.72)][::1], 20)
f.copy(tip, (-.19, 0, 0))
plate(f, 'SpoutBadge', 'Dark', upright(0, -1.262, 1.945), .34, .10, .03, -.03, .012, .006, seg=4)
# hot water tap on the left
bar(f, 'Tap', 'Metal', [(-.72, -.36, 1.96), (-.72, -.86, 1.96), (-.72, -.90, 1.60)], .045, .12, 6, 16)
f.lathe('TapRing', 'Dark', (-.72, -.895), [(0, 1.60), (.058, 1.60), (.066, 1.61), (.066, 1.70), (.058, 1.715), (0, 1.715)], 20)
turned(f, 'TapFlange', 'Metal', (-.72, L.BAY, 1.96), [(.10, -.02), (.10, .015), (.085, .035), (.05, .04), (0, .04)], segments=24)
# cup sensor eye on the bay's back wall
turned(f, 'Eye', 'Dark', (.72, L.BAY, 1.22), [(.075, -.02), (.075, .012), (.062, .024), (.045, .024), (.038, .012), (0, .012)], segments=24)

# ---- drip tray: a real tub with a slotted steel grille dropped in, sticking out of the front
TY0, TY1, TZ0, TZ1 = -2.02, -.50, L.FLOOR - .10, L.FLOOR + .055
bm = bmesh.new(); T = flat(0, (TY0 + TY1) / 2); tw, td = 2.0, TY1 - TY0
def ring(w, d, r, z): return [bm.verts.new(T @ Vector((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), z))) for cx, cy, s in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)) for a in [s + 15 * i for i in range(7)]]
R = [ring(*a) for a in ((tw - .16, td - .16, .10, TZ0), (tw - .05, td - .05, .13, TZ0 + .02), (tw, td, .15, TZ0 + .07), (tw, td, .15, TZ1 - .015), (tw - .03, td - .03, .135, TZ1), (tw - .09, td - .09, .105, TZ1), (tw - .12, td - .12, .09, TZ1 - .015), (tw - .12, td - .12, .09, TZ0 + .05))]
for a, b in zip(R, R[1:]):
    for i in range(len(a)): bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i]))
bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); f.finish(bm, 'Tray', 'Dark', 0)
grille(f, 'Grille', 'Metal', T, tw - .10, td - .10, TZ1 - .035, TZ1 - .008, 3, 13, .09, .52, .006)

# ---- grounds bin below the tray: one front with a rounded grip pocket cut right through it, a dark pocket behind
bx, by, bz = L.BIN; bw, bh = L.BIN_SIZE
slab(f, 'BinFront', 'Dark', rr(-bw / 2, bw / 2, bz - bh / 2, bz + bh / 2 - .12, .05), rr(-.34, .34, bz + .02 - .075, bz + .02 + .045, .05), (by - .045, by + .03), .014)
housing(f, 'BinGrip', 'Rubber', upright(0, by - .012, bz + .005), [(0, 0, .74, .16, .05, -.02), (0, 0, .74, .16, .05, .006)], 4)
turned(f, 'Lock', 'Metal', (.74, D0 - .03, .30), [(.052, -.01), (.052, .035), (.045, .045), (.020, .045), (.018, .035), (0, .035)], segments=24)

def taper(f, name, P, x, y):
    """a slim corner post that follows the tub's curved corner from collar to lid"""
    rings = []
    for w, d, r, z in ((.80, 1.16, .12, H + .07), (.86, 1.24, .145, H + .40), (.88, 1.26, .15, H + .70)):
        c, out = Vector((x * (w / 2 - r), y * (d / 2 - r), z)), []
        for rad, span in ((r + .014, (12, 45, 78)), (r - .012, (78, 45, 12))):
            for a in span: out.append(P @ (c + Vector((x * rad * math.cos(math.radians(a)), y * rad * math.sin(math.radians(a)), 0))))
        rings.append(out)
    return loft(f, name, 'Dark', rings, .004)

# ---- bean hoppers: thick clear tubs on a black collar, full of beans, one lid each
for s, nm in ((-1, 'L'), (1, 'R')):
    P = flat(s * .52, .52)
    housing(f, 'Collar' + nm, 'Dark', P, [(0, 0, .92, 1.30, .14, H - .03), (0, 0, .92, 1.30, .14, H + .07), (0, 0, .88, 1.26, .12, H + .10)], 6)
    housing(f, 'Tub' + nm, 'Glass', P, [(0, 0, .80, 1.16, .12, H + .08), (0, 0, .86, 1.24, .145, H + .40), (0, 0, .88, 1.26, .15, H + .68)], 6)
    for x in (-1, 1):
        for y in (-1, 1): taper(f, 'TubPost' + nm, P, x, y)
    housing(f, 'Lid' + nm, 'Dark', P, [(0, 0, .91, 1.29, .16, H + .665), (0, 0, .96, 1.34, .18, H + .675), (0, 0, .96, 1.34, .18, H + .735), (0, 0, .92, 1.30, .16, H + .76), (0, 0, .90, 1.28, .15, H + .762), (0, 0, .67, 1.05, .105, H + .762), (0, 0, .66, 1.04, .10, H + .760), (0, 0, .64, 1.02, .09, H + .745)], 6)
    housing(f, 'LidGrip' + nm, 'Dark', P, [(0, 0, .13, .44, .06, H + .73), (0, 0, .13, .44, .06, H + .805), (0, 0, .10, .41, .045, H + .82)], 5)
    housing(f, 'Heap' + nm, 'Beans', P, [(0, 0, .75, 1.10, .10, H + .09), (0, 0, .79, 1.17, .12, H + .40), (0, 0, .795, 1.175, .12, H + .52), (0, .02, .52, .80, .12, H + .57), (0, .04, .20, .34, .09, H + .59)], 5)
bean = f.lathe('Bean', 'Beans', (0, 0), [(0, -.030), (.022, -.022), (.034, 0), (.022, .022), (0, .030)], 7)
first = True
for s in (-1, 1):
    for i in range(34):
        u, v = random.uniform(-.33, .33), random.uniform(-.50, .50); e = max(abs(u) / .40, abs(v) / .58)
        z = H + .525 + .065 * max(0, 1 - e) ** .8
        m = Matrix.Translation((s * .52 + u, .52 + v, z + .006)) @ Matrix.Rotation(random.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(1.5708 + random.uniform(-.3, .3), 4, 'X') @ Matrix.Diagonal((1, .72, 1.35, 1))
        if first: bean.data.transform(m); base = m.inverted(); first = False
        else: o = f.copy(bean); o.matrix_world = m @ base

# ---- side vents, back panel, water hose and mains cable going into real sockets
for s in (-1, 1):
    grille(f, 'SideVent', 'Dark', frame((s * (W + .068), .95, 2.55), (0, s, 0), (0, 0, 1)), .62, .80, -.01, .014, 1, 9, .06, (1, .5), .005)
plate(f, 'VentBack', 'Rubber', frame((W + .060, .95, 2.55), (0, 1, 0), (0, 0, 1)), .58, .76, .02, -.01, .011, .002); plate(f, 'VentBack', 'Rubber', frame((-W - .060, .95, 2.55), (0, -1, 0), (0, 0, 1)), .58, .76, .02, -.01, .011, .002)
BK = frame((0, D1, 1.95), (-1, 0, 0), (0, 0, 1))
plate(f, 'BackPanel', 'Body', BK, 1.80, 2.60, .07, -.02, .022, .010)
for x, z in ((-.55, .46), (.45, .46)): turned(f, 'Socket', 'Dark', (x, D1 + .02, z), [(.11, -.03), (.11, .03), (.095, .045), (.06, .05), (.055, .10), (0, .10)], '+y', 20)
tube(f, 'Hose', 'Rubber', [(-.55, 1.50, .46), (-.55, 1.66, .45), (-.56, 1.76, .30), (-.62, 1.80, .10), (-.80, 1.86, .045), (-1.2, 1.95, .04)], .038, 10)
tube(f, 'Cord', 'Rubber', [(.45, 1.50, .46), (.45, 1.64, .45), (.46, 1.72, .30), (.50, 1.76, .08), (.66, 1.82, .035), (1.1, 1.92, .03)], .026, 8)

# ---- a paper cup under the spout: hollow, rolled rim, printed sleeve
cx, cy, cz = L.CUP
f.lathe('Cup', 'Paper', (cx, cy), [(0, cz + .0), (.17, cz), (.175, cz + .004), (.232, cz + .50), (.240, cz + .505), (.244, cz + .515), (.240, cz + .526), (.230, cz + .528), (.222, cz + .515), (.214, cz + .44)], 40)
f.lathe('Coffee', 'Coffee', (cx, cy), [(0, cz + .40), (.212, cz + .405), (.2165, cz + .44), (.20, cz + .443), (0, cz + .441)], 40)
f.lathe('Sleeve', 'Sleeve', (cx, cy), [(.15, cz + .13), (.1945, cz + .13), (.199, cz + .134), (.2285, cz + .375), (.2245, cz + .38), (.18, cz + .38)], 40)

for o in f.parts:
    n = o.name.split('.')[0]
    f.more_pixels(o.name, 2.4 if n in ('SpoutBadge', 'Sleeve') else 1.5 if n in ('HeapL', 'HeapR', 'BinFront', 'BackPanel') else 1.15 if n in ('Chassis', 'CheekL', 'CheekR', 'Grille', 'Spout') else .6)
f.save('--no-bake' not in sys.argv)
