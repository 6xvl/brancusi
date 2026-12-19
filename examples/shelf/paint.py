"""py paint.py shelf|case OUTDIR : bakes -> color (RGBA, clear where the paint is), rough, metal, normal PNGs"""
import sys, os, json, numpy as np
from PIL import Image
K, O = sys.argv[1:3]; L = lambda n: np.load(f'{O}/{K}_{n}.npy')
pos, nrm, ids, edge, ao = L('pos'), L('nrm'), L('id')[..., 0], L('edge')[..., 0], L('ao')[..., 0]
names = {int(k): v for k, v in json.load(open(f'{O}/{K}.json'))['ids'].items()}
pid = np.rint(ids*64).astype(int); on = pid > 0
P = pos[on]; N = nrm[on]; I = pid[on]; AO = np.clip(ao[on], 0, 1); E = np.clip(1-edge[on], 0, 1)
def isp(*n): return np.isin(I, [k for k, v in names.items() if v in n])
rng = np.random.default_rng(7); T = rng.random(4096, np.float32)
def noise(p, f, oct=3):                      # value noise on the real 3D position, so seams do not show
    r, a, tot = 0, 1, 0
    for o in range(oct):
        q = p*np.asarray(f)*2**o + 31.7*o; i = np.floor(q).astype(np.int64); t = q-i; t = t*t*(3-2*t); v = 0
        for c in range(8):
            d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); j = i+d
            h = T[((j[:, 0]*73856093) ^ (j[:, 1]*19349663) ^ (j[:, 2]*83492791)) & 4095]
            v = v + h*np.prod(np.where(d, t, 1-t), axis=1)
        r, tot, a = r+v*a, tot+a, a/2
    return r/tot
S = lambda x, a, b: np.clip((x-a)/(b-a), 0, 1)
n1, n2, fine = noise(P, (1.3,)*3), noise(P, (5,)*3), noise(P, (38,)*3, 2)
x, y, z = P.T
metal_p = isp('Post', 'SillFront', 'SillSide', 'Pull', 'PullPost', 'Lock'); dark = isp('Kick', 'Plinth', 'Foot')
rgb = np.tile(np.array([.23, .20, .17]), (len(P), 1)); al = np.zeros(len(P)); h = np.zeros(len(P))
ro = .42+.10*(n1-.5)+.06*(fine-.5); me = np.zeros(len(P))
def over(mask, col, a):                      # paint col over what is there
    global al, rgb
    a = mask*a; na = a+al*(1-a); k = np.where(na > 1e-6, a/np.maximum(na, 1e-6), 0)[:, None]
    rgb = rgb*(1-k)+np.array(col)*k; al = na
# dust and grime where shop fixtures really get it: corners, and the bottom by the floor
over(S(1-AO, .35, 1)*(.45+.55*n2 if K == 'shelf' else .7), (.25, .22, .19), .34)
low = S(.75-z, 0, .75)*S(n2, .35, .75)*(K == 'shelf'); over(low, (.27, .23, .19), .30); ro = ro+.12*low
h += (fine-.5)*.0012                          # powder coat
ro = np.where(metal_p, .30+.10*(noise(P, (60, 60, 3), 2)-.5)+.05*n1, ro); me = np.where(metal_p, 1., me)
h = np.where(metal_p, (noise(P, (70, 70, 2.5), 2)-.5)*.0010, h)
ro = np.where(dark, .62+.12*(n2-.5), ro)
scuff = dark*S(noise(P, (2.2, 2.2, 26)), .60, .72)*S(n1, .4, .6); over(scuff, (.55, .53, .50), .35)
if K == 'shelf':
    pn = isp('Panel') & (np.abs(N[:, 1]) > .9); sx, sz = 2.835/20, 1.685/12
    gx = (np.abs(x)/sx) % 1-.5; gz = ((z-.54)/sz) % 1-.5; d = np.hypot(gx*sx, gz*sz)
    inside = (np.abs(x) < 2.70) & (z > .64) & (z < 2.10); hole = pn*inside*S(.030-d, 0, .007); rim = pn*inside*S(.040-d, 0, .010)
    h -= rim*.006+hole*.02; over(hole, (.16, .155, .15), .90); ro = ro+hole*.4
    up = isp('Upright') & (N[:, 1] < -.9); pz = .175; w = np.abs(x-2.935); v = ((z-.2) % pz)-pz/2
    key = np.maximum((w < .018)*(np.abs(v) < .05), (w < .036)*(np.abs(v-.032) < .018))*(z > .62)*(z < 7.35)*up
    h -= key*.02; over(key, (.04, .04, .04), .95); ro = ro+key*.4
    wear = S(E, .12, .35)*S(n2, .62, .78)*isp('Bracket', 'Leg', 'Upright'); over(wear, (.60, .60, .59), .75); me = np.maximum(me, wear*.9)
else:
    lk = isp('Lock') & (N[:, 1] < -.9); slot = lk*(np.abs(x) < .009)*(np.abs(z-2.96) < .026); over(slot, (.03, .03, .03), .95); h -= slot*.02; me = me*(1-slot)
    touch = isp('Door')*S(.34-np.hypot(np.abs(x)-.2, (z-1.65)*.6), 0, .3)*S(n2, .3, .7); ro = ro-.08*touch
R = pos.shape[0]
def full(a, bg):
    a = np.asarray(a, np.float32); f = np.full((R, R)+a.shape[1:], bg, np.float32); f[on] = a; return f
H = full(h, 0); px = []
gx = np.linalg.norm(np.diff(pos, axis=1), axis=2)[:, :][on[:, 1:] & on[:, :-1] & (pid[:, 1:] == pid[:, :-1])]; px = 1/np.median(gx[gx > 1e-6])
ok = on.copy(); ok[1:] &= pid[1:] == pid[:-1]; ok[:-1] &= pid[1:] == pid[:-1]; ok[:, 1:] &= pid[:, 1:] == pid[:, :-1]; ok[:, :-1] &= pid[:, 1:] == pid[:, :-1]
dy, dx = np.gradient(H); dx, dy = np.where(ok, dx, 0)*px, np.where(ok, dy, 0)*px
nv = np.dstack([-dx, -dy, np.ones_like(H)]); nv /= np.linalg.norm(nv, axis=2, keepdims=True)
def save(n, a, mode=None): Image.fromarray(np.uint8(np.clip(a[::-1], 0, 1)*255+.5), mode).save(f'{O}/{K}_{n}.png')
save('color', np.dstack([full(rgb, .23), full(al, 0)]), 'RGBA'); save('rough', full(np.clip(ro, .05, 1), .45)); save('metal', full(me, 0)); save('normal', nv*.5+.5)
print(K, 'px per stud', round(px), 'painted over %.1f%%' % (100*(al > .5).mean()), 'atlas used %.0f%%' % (100*on.mean()))
