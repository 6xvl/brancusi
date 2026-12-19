"""python paint.py OUT"""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')]
from paintkit import Paint, spray
OUT = sys.argv[1]
p = Paint('hair', OUT)
ALL = set(p.names.values()); like = lambda s: p.part(*[n for n in ALL if n.startswith(s)]) if any(n.startswith(s) for n in ALL) else 0 * p.x
spray(f'{OUT}/hair_hair.png', 'hair')      # only the realistic look uses it
p.rough = p.rough * 0 + .62 + .05 * p.noise(3)
p.over(p.ramp(1 - p.ao, .45, 1) * like('Dummy'), (.30, .22, .18), .30)
BROWN = (.15, .085, .055), (.31, .18, .108), (.56, .36, .22)
if 'Helmet' in ALL:      # retro: the same strands in few pixels and few colours
    t = like('Helmet')
    p.strands(t, (0, .23), BROWN, shine=2.5, repeat=3, tones=6, depth=0, rough=(.5, .85))
    p.over(t * p.ramp(1.62 - p.z, 0, .5), (.08, .05, .04), .35)
elif like('Lock').any():
    t = like('Lock')
    p.strands(t, (0, .23), BROWN, shine=2.5, repeat=5)
    p.over(t * p.ramp(p.edge, .08, .5), BROWN[2], .25)
p.save()
