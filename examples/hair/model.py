"""blender -b --factory-startup -P model.py -- OUT real|cartoon|retro [--no-bake]      one bob with a fringe, in three looks, on a shop dummy

In every photo of a bob: the hair starts at a crown a little behind the top, lies on the skull, falls straight from the widest point and turns in
at the jaw; a fringe ends at the brows; the neck stays free; the tips are never one straight line."""
import math, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
from mathutils import Vector
from forge import Forge
from loops import loft
from hair import Head, cap, cards, helmet, locks, rows
args = sys.argv[sys.argv.index('--') + 1:]
OUT, LOOK = args[0], next((a for a in args[1:] if a in ('real', 'cartoon', 'retro')), 'real')
f = Forge('hair', OUT, res=256 if LOOK == 'retro' else 2048)

# ---- shop dummy: one loft from the base up to the top of the skull. (height, middle y, half width, half depth)
n = 10 if LOOK == 'retro' else 40
steps = 1 if LOOK == 'retro' else 4
P = [(0, .05, .76, .42), (.03, .05, .80, .46), (.10, .05, .78, .45), (.28, .05, .56, .36), (.48, .05, .345, .33), (.80, .03, .33, .32), (1.0, -.10, .40, .44), (1.14, -.20, .46, .56), (1.40, -.12, .60, .74), (1.70, -.04, .70, .84), (2.0, 0, .755, .90),
     (2.3, .02, .75, .885), (2.55, .03, .66, .78), (2.72, .03, .50, .60), (2.84, .03, .28, .34), (2.88, .03, .05, .06)]
path = []
for i in range(len(P) - 1):
    a, b, c, d = [P[min(max(k, 0), len(P) - 1)] for k in (i - 1, i, i + 1, i + 2)]
    for s in range(steps):
        t = s / steps
        path.append([.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in range(4)])
path.append(list(P[-1]))
dummy = loft(f, 'Dummy', 'Head', [[(math.sin(2 * math.pi * k / n) * w, y - math.cos(2 * math.pi * k / n) * d, z) for k in range(n)] for z, y, w, d in path])
nose = [(1.52, -.80, .10, .10), (1.56, -.88, .11, .13), (1.64, -.90, .085, .10), (1.80, -.87, .05, .06), (1.92, -.86, .03, .04)]
loft(f, 'Nose', 'Head', [[(math.sin(2 * math.pi * k / 8) * w, y - math.cos(2 * math.pi * k / 8) * d, z) for k in range(8)] for z, y, w, d in nose])

h = Head((0, .02, 2.02), (.76, .90, .85), mesh=dummy)
cut = lambda a: -.04 + .03 * math.cos(math.radians(a * 4)) if abs(a) < 46 else -.06 - min(1, (abs(a) - 46) / 14) * .88      # brows, then the jaw
if LOOK == 'retro':
    helmet(f, h, cut, columns=14, n=5, lift=.085, thick=.10, curl=.16, flare=.10, jag=.07)
else:
    cap(f, h, thick=.05 if LOOK == 'real' else .22)
    if LOOK == 'real':
        cards(f, h, rows(h, cut, [(0, 26), (22, 26), (42, 26), (60, 24), (74, 20), (86, 12)]), .50, (.035, .17), curl=.16, flare=.07, loose=.05, seed=2)
    else:
        locks(f, h, rows(h, cut, [(10, 14), (64, 18), (84, 14)], jitter=.35), .62, .22, curl=.2, flare=.10, loose=.04, seed=3)
f.save(bake='--no-bake' not in args, uneven='hair')
