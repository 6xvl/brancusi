"""blender -b --factory-startup -P crate.py -- OUTDIR      a small wooden stock crate: the pattern for any prop script"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from forge import Forge

f = Forge('crate', sys.argv[sys.argv.index('--') + 1], res=1024)
W, D, H = 1.5, 1.0, 1.6                                    # half width, half depth, height

post = f.box('Post', 'Frame', (W - .16, W), (-D, -D + .16), (0, H), .015)
f.copy(post, mirror=True)
f.copy(post, (0, 2 * D - .16, 0))
f.copy(post, (0, 2 * D - .16, 0), mirror=True)

# boards run INTO the posts and sit back from their face: no butt joint, no shared surface
board = f.box('Board', 'Wood', (-W + .05, W - .05), (-D + .03, -D + .11), (.10, .50), .012)
end = f.box('EndBoard', 'Wood', (W - .11, W - .03), (-D + .05, D - .05), (.10, .50), .012)
nail = f.cyl('Nail', 'Metal', (W - .08, .30), .03, (-D - .012, -D + .03), 'y', 12, .006)
for row in range(3):
    up = .48 * row
    if row:
        f.copy(board, (0, 0, up))
        f.copy(end, (0, 0, up))
        f.copy(nail, (0, 0, up))
    f.copy(board, (0, 2 * D - .14, up))
    f.copy(end, (0, 0, up), mirror=True)
    f.copy(nail, (0, 0, up), mirror=True)
f.box('Floor', 'Wood', (-W + .05, W - .05), (-D + .05, D - .05), (.06, .14), .01)
f.save(uneven='worn wood')
