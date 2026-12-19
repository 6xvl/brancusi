"""python crate_paint.py OUTDIR"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from paintkit import Paint

p = Paint('crate', sys.argv[1])
along_x, along_y, along_z = p.part('Board', 'Floor'), p.part('EndBoard'), p.part('Post')
grain = along_x * p.noise((1.2, 40, 26)) + along_y * p.noise((40, 1.2, 26)) + along_z * p.noise((34, 34, 1.2))      # grain runs along each board
wood = along_x + along_y + along_z
p.over(wood * p.ramp(grain, .52, .72), (.30, .19, .10), .42)                                     # darker lines, clear between them
p.over(p.ramp(1 - p.ao, .35, 1), (.22, .17, .13), .40)                                           # dirt sits in the corners
p.over(wood * p.ramp(p.edge, .12, .35) * p.ramp(p.noise(5), .5, .7), (.86, .74, .56), .35)       # worn edges
p.rough = p.rough + wood * (.20 + .12 * (grain - .5))
p.height += wood * (grain - .5) * .004
p.metal = p.part('Nail')
p.rough = p.rough * (1 - p.metal) + p.metal * (.35 + .1 * p.noise(20))
p.save()
