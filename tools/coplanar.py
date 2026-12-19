"""Find surfaces that will flicker (z-fight): two faces of a model in the same place, facing the same way.

    blender -b FILE.blend -P coplanar.py -- [object names]        no names = every mesh, each against itself
    blender -b FILE.blend -P coplanar.py -- --gap 0.004 NAME      how close counts as the same place (default .001)

Samples every face, drops a ray onto it and looks for a second surface within the gap.
Faces smaller than .001 square units (3 x 3 cm on a person-sized scale of 5) are left out: nobody sees those.
Prints the worst spots as (x, up, out) and exits 1 if there are any.
"""
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
gap = .001
if '--gap' in args:
    i = args.index('--gap')
    gap = float(args[i + 1])
    del args[i:i + 2]
objects = [bpy.data.objects[n] for n in args] or [o for o in bpy.data.objects if o.type == 'MESH']
found = 0
for obj in objects:
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    tris = [t for t in mesh.loop_triangles if t.area > 1e-7]
    tree = BVHTree.FromPolygons(points, [t.vertices for t in tris])
    spots = {}
    for index, tri in enumerate(tris):
        a, b, c = (points[i] for i in tri.vertices)
        normal = (b - a).cross(c - a).normalized()
        for u, v in ((1 / 3, 1 / 3), (.1, .1), (.8, .1), (.1, .8), (.45, .45), (.05, .45), (.45, .05)):
            spot = a + (b - a) * u + (c - a) * v
            for _, n, other, _ in tree.find_nearest_range(spot, gap):
                if other != index and n and n.dot(normal) > .999:
                    key = tuple(sorted((index, other)))
                    q = tris[other]
                    if set(q.vertices) & set(tri.vertices):
                        continue      # neighbours in one flat surface
                    o = points[q.vertices[0]], points[q.vertices[1]], points[q.vertices[2]]
                    flat = spot - n * (spot - o[0]).dot(n)
                    inside = all((o[(i + 1) % 3] - o[i]).cross(flat - o[i]).dot(n) > 1e-6 for i in range(3))
                    small, big = (tri, o) if tri.area < q.area else (q, (a, b, c))      # surfaces that only cross at a small angle do not flicker
                    flush = (big[1] - big[0]).cross(big[2] - big[0]).normalized()
                    if inside and min(tri.area, q.area) > .001 and max(abs((points[i] - big[0]).dot(flush)) for i in small.vertices) < gap * 2:
                        spots.setdefault(key, (spot, min(tri.area, q.area)))
    found += len(spots)
    print('COPLANAR', obj.name, len(spots))
    for spot, area in sorted(spots.values(), key=lambda s: -s[1])[:12]:
        print('   at', [round(v, 3) for v in (spot.x, spot.z, -spot.y)], 'area', round(area, 4))
sys.exit(1 if found else 0)
