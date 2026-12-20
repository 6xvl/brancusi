"""blender -b --factory-startup -P model.py -- OUT real|cartoon|retro [--no-bake]      one leafy tree in three looks"""
import math, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
from mathutils import Vector
from forge import Forge
from plants import UP, arc, broadleaf, clump, curve, tubes
args = sys.argv[sys.argv.index('--') + 1:]
OUT, LOOK = args[0], next((a for a in args[1:] if a in ('real', 'cartoon', 'retro')), 'real')
f = Forge('oak', OUT, res=256 if LOOK == 'retro' else 2048)
if LOOK == 'real':
    broadleaf(f, (0, 0, 0), 11, 3.7, trunk=.40, limbs=8, clusters=100, leaf=1.75)
elif LOOK == 'cartoon':      # four soft balls that overlap, on a trunk that flares at the foot and forks into them
    fork = Vector((.1, 0, 4.2))
    tubes(f, 'Trunk', 'Bark', [(curve([(0, 0, 0), (.05, 0, 1.2), (-.08, 0, 2.8), fork], 4), .60, .34)], 14)
    tubes(f, 'Limbs', 'Bark', [(arc(fork - UP * .3, w, 2.4, .55, 0), .26, .12) for w in ((1, .2, .5), (-1, .1, .6), (.1, -1, .8), (0, 1, .6))], 10)
    for i, (at, size) in enumerate((((0, 0, 7.4), (2.5, 2.4, 2.2)), ((1.9, .3, 6.0), (1.9, 1.8, 1.6)), ((-1.9, .2, 6.2), (1.9, 1.9, 1.7)), ((.1, -1.6, 5.8), (1.7, 1.6, 1.4)), ((0, 1.7, 6.0), (1.8, 1.6, 1.5)))):
        clump(f, 'Crown', 'Leaves', at, size, seed=i + 1)
else:                        # two low balls, the leaves are painted
    tubes(f, 'Trunk', 'Bark', [([(0, 0, 0), (.05, 0, 2.2), (.1, 0, 5)], .42, .26)], 6)
    for i, (at, size) in enumerate((((0, .1, 7.3), (2.1, 2.1, 1.9)), ((1.4, -.4, 5.9), (1.9, 1.8, 1.5)), ((-1.4, -.2, 6.1), (1.9, 1.9, 1.6)))):
        clump(f, 'Crown', 'Leaves', at, size, lumps=.2, detail=2, heads=9, seed=i + 1)
f.save(bake='--no-bake' not in args, uneven='a tree')
