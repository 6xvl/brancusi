"""blender -b --factory-startup -P broom.py -- OUTDIR      the retro (PSX) pattern: few simple shapes, detail painted

Pole, shoulder and bristles are three one-piece shapes. The bristles are ONE block: the strands are drawn in the colour, normal and
roughness maps (streaks along z that spread with the block). Hundreds of modelled sticks look worse and cost far more."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from loops import Forge, bar, loft, oval

f = Forge('broom', sys.argv[sys.argv.index('--') + 1], res=1024)
X=0; f.lathe('Pole','Pole',(X,0),[(.050,1.28),(.050,4.55),(.056,4.56),(.056,4.80),(.045,4.86),(.018,4.875),(0,4.875)],18); bar(f,'Loop','Plastic',[(X,-.012,4.84),(X-.05,0,4.97),(X,0,5.06),(X+.05,0,4.97),(X,.012,4.84)],.010,.03,3,8)
loft(f,'Shoulder','Plastic',[oval((X,0,z),(1,0,0),(0,1,0),a,b,24,p) for z,a,b,p in ((1.50,.066,.066,2),(1.49,.074,.074,2),(1.28,.078,.078,2),(1.22,.10,.086,2.2),(1.14,.22,.105,2.6),(1.04,.44,.125,3),(.97,.54,.135,3.4),(.86,.565,.140,3.6),(.845,.555,.130,3.6))]); f.more_pixels('Shoulder',1.2)
loft(f,'Tuft','Bristle',[oval((X,0,z),(1,0,0),(0,1,0),a,b,28,3.4) for z,a,b in ((.90,.535,.118),(.60,.565,.135),(.30,.60,.16),(.0,.635,.19))],.014); f.more_pixels('Tuft',1.8)
f.save('--no-bake' not in sys.argv, uneven='straw and worn wood')
