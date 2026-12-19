"""Pass or fail for props placed together in one room. audit.py checks one prop, this checks them against each other.

    blender -b ROOM.blend -P room.py -- [--only NAME,NAME] [--skip NAME,NAME] [--allow A+B,C+D]

clash    one prop pushed into another (a bucket through the clothes rack, clothes over the door, cups in one another)
loose    a prop that touches nothing: not the floor, a shelf, a hook or a wall (floating bags)

A prop = everything under one parent, or every object with the same custom property `prop`, or else a single object. Join or parent the
pieces of each prop first, or its own parts are reported against each other. A custom property `item` (what kind of thing it is, the
same on all forty cups), or else its first material, is shown in the report and can be used in --only, --skip and --allow.
Each prop is shrunk 5% about its middle before testing, so standing on a shelf or leaning on a wall is fine. Names match from
their start. --allow lists pairs that belong together (a mop in its bucket). Things lying inside an open box are not a clash.
"""
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def option(name):
    return [p for p in (args[args.index(name) + 1].split(',') if name in args else []) if p]


only, skip, allow = option('--only'), option('--skip'), [a.split('+') for a in option('--allow')]
assert all(len(a) == 2 for a in allow), '--allow wants pairs: A+B'
NEAR = .02                                  # studs; more than this reads as floating
kinds = {}
named = lambda name, start: name.startswith(start) or kinds[name].startswith(start)
shown = lambda name: name if kinds[name] == name else f'{kinds[name]} ({name})'
props, deps = {}, bpy.context.evaluated_depsgraph_get()
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or o.hide_render or not o.data.polygons:
        continue
    top = o
    while top.parent:
        top = top.parent
    name = str(o.get('prop') or top.name)
    paint = next((m.material.name for m in o.material_slots if m.material), name)
    kinds.setdefault(name, str(o.get('item') or top.get('item') or paint))
    if any(named(name, s) for s in skip):
        continue
    points, faces = props.setdefault(name, ([], []))
    mesh, start = o.evaluated_get(deps).to_mesh(), len(points)
    points += [o.matrix_world @ v.co for v in mesh.vertices]
    faces += [[start + i for i in p.vertices] for p in mesh.polygons]
assert props, 'no meshes to check'


class Prop:
    def __init__(self, name, points, faces):
        self.name, self.points, self.faces = name, points, faces
        self.low, self.high = [Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max)]
        self.size, self.middle = self.high - self.low, (self.low + self.high) / 2
        self.tree, self._small = BVHTree.FromPolygons(points, faces), None

    @property
    def small(self):
        if not self._small:
            self._small = BVHTree.FromPolygons([self.middle + (p - self.middle) * .95 for p in self.points], self.faces)
        return self._small


things = [Prop(n, *p) for n, p in props.items()]
floor = min(t.low.z for t in things)
clashes, links = [], {t.name: set() for t in things}


def same_place(a, b):
    """Nested copies (cup in cup): the surfaces never cross, but they are alike in size and share most of their space."""
    shared = 1
    for i in range(3):
        shared *= max(0, min(a.high[i], b.high[i]) - max(a.low[i], b.low[i]))
    volumes = sorted(max(t.size.x * t.size.y * t.size.z, 1e-9) for t in (a, b))
    return shared > .5 * volumes[0] and volumes[1] < 1.6 * volumes[0] and min(min(t.size) for t in (a, b)) > .02


def touch(a, b):
    if a.tree.overlap(b.tree):
        return True
    return any(q.tree.find_nearest(v, NEAR)[0] for p, q in ((a, b), (b, a)) for v in p.points)


for i, a in enumerate(things):
    for b in things[i + 1:]:
        if any(a.low[k] > b.high[k] + NEAR or b.low[k] > a.high[k] + NEAR for k in range(3)):
            continue
        if touch(a, b):
            links[a.name].add(b.name)
            links[b.name].add(a.name)
        if any(named(a.name, x) and named(b.name, y) or named(a.name, y) and named(b.name, x) for x, y in allow):
            continue
        # both ways, because shrinking a wall or a long shelf moves it off the thing that rests on it
        if a.tree.overlap(b.tree) and a.small.overlap(b.tree) and b.small.overlap(a.tree) or same_place(a, b):
            clashes.append((a, b))

queue = [t.name for t in things if t.low.z < floor + NEAR]      # held = leads to the floor, so two bags floating together still fail
held = set(queue)
while queue:
    new = links[queue.pop()] - held
    held |= new
    queue += new

wanted = lambda n: not only or any(named(n, o) for o in only)
clashes = [c for c in clashes if wanted(c[0].name) or wanted(c[1].name)]
loose = [t for t in things if t.name not in held and wanted(t.name)]
spot = lambda low, high: '(' + ', '.join(f'{(low[i] + high[i]) / 2:.2f}' for i in range(3)) + ')'
print('ROOM', len(things), 'props')
print('FAIL' if clashes else 'PASS', 'clash', len(clashes))
for a, b in clashes[:30]:
    print('    ', shown(a.name), '+', shown(b.name), 'near', spot([max(x, y) for x, y in zip(a.low, b.low)], [min(x, y) for x, y in zip(a.high, b.high)]))
if len(clashes) > 30:
    print('     ... and', len(clashes) - 30, 'more: use --only to see them by kind')
print('FAIL' if loose else 'PASS', 'loose', len(loose))
for t in loose[:30]:
    print('    ', shown(t.name), 'near', spot(t.low, t.high))
sys.exit(1 if clashes or loose else 0)
