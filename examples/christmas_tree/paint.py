"""python paint.py OUT"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
import numpy as np
from paintkit import Paint, spray
OUT = sys.argv[1]
p = Paint('tree', OUT)
ALL = set(p.names.values()); like = lambda *s: p.part(*[n for n in ALL if n.split('.')[0].startswith(s)]) if any(n.startswith(s) for n in ALL) else 0 * p.x
spray(f'{OUT}/tree_fir.png', 'fir')
bark = like('Trunk', 'Boughs'); grain = p.noise((16, 16, 2.2))
p.over(bark * p.ramp(grain, .5, .62), (.13, .09, .06), .75); p.height -= bark * p.ramp(grain, .5, .62) * .012; p.rough += bark * .4
p.over(p.ramp(1 - p.ao, .4, 1) * (1 - like('Ball')), (.08, .06, .05), .4)
shiny = like('Cap', 'Hook', 'Sleeve', 'Screw', 'Wing'); p.metal = shiny + like('Star', 'BallGold') * .85
p.over(shiny, (.80, .64, .34), 1); p.over(like('Star', 'BallGold'), (.86, .64, .20), 1)
p.rough = p.rough * (1 - like('Ball', 'Star')) + like('Ball', 'Star') * (.2 + .06 * p.noise(5)) + shiny * -.1
ribs = like('Cap') * (np.abs(p.noise((60, 60, 0.01), 1) - .5) < .12); p.height -= ribs * .004
if 'Tiers' in ALL:      # solid needles: strokes that run down and out, light on the rims, dark under the skirts
    t = like('Tiers')
    p.strands(t, (0, 0), ((.030, .105, .055), (.115, .29, .13), (.36, .54, .27)), repeat=9, depth=.016, rough=(.6, .92), drop=1.9)
    p.over(t * p.ramp(p.edge, .1, .5), (.46, .64, .36), .45); p.over(t * p.ramp(-p.n[:, 2], .1, .7), (.03, .10, .07), .75)
cx = like('BoxA', 'LidA'); p.over(cx * (np.abs(((p.x + p.y) * 5) % 1 - .5) < .12), (.93, .88, .78), .9)      # stripes, dots, small stars of gold
dots = lambda k, r: np.hypot(*[np.abs((q * k) % 1 - .5) for q in (p.x + p.z * .5, p.y + p.z * .5)]) < r
p.over(like('BoxB', 'LidB') * dots(6, .17), (.93, .88, .78), .9); p.over(like('BoxC', 'LidC') * dots(5, .2), (.70, .13, .17), .9)
p.rough += like('Box', 'Lid') * .05 - like('Band', 'Bow', 'Tail', 'Knot') * .12
p.height += like('Band', 'Bow', 'Tail', 'Knot') * (p.noise((4, 4, 90), 1) - .5) * .001
p.save()
