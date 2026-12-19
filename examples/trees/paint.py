"""python paint.py OUT"""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
import numpy as np
from paintkit import Paint, spray
OUT = sys.argv[1]
p = Paint('oak', OUT)
names = set(p.names.values())
bark = p.part(*[n for n in names if n.startswith(('Trunk', 'Limbs', 'Twigs'))])
grain = p.noise((7, 7, .9), 3)      # furrows run up the trunk
p.over(bark, (.20, .135, .09)); p.over(bark * p.ramp(grain, .50, .62), (.36, .26, .18), .8); p.over(bark * p.ramp(.46 - grain, 0, .08), (.09, .06, .045), .7)
p.over(bark * p.ramp(.9 - p.z, 0, .9) * p.ramp(p.noise(2.2), .4, .6), (.17, .23, .09), .6)      # moss at the foot
p.height += bark * p.ramp(grain, .42, .60) * .03
p.rough = p.rough * (1 - bark) + bark * (.95 - .22 * p.ramp(grain, .5, .65))
if 'Crown' in names:
    t = p.part(*[n for n in names if n.startswith('Crown')])
    retro = p.pos.shape[0] <= 256
    p.leaves(t, ((.035, .095, .045), (.19, .37, .11), (.52, .66, .24)), size=3.2 if retro else 2.4, tones=6 if retro else 0)
else:
    spray(f'{OUT}/oak_leaf.png', 'leaf')
p.save()
