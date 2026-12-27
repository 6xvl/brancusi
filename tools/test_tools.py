"""python test_tools.py      proves the checks still catch the mistakes they were written for. About a minute.

Run it after changing any tool here. Every bad case must FAIL for the named reason, every good one must pass.
"""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get('BLENDER') or shutil.which('blender') or sys.exit('Blender not found: put it on PATH or set BLENDER')
ROOM = {                                                    # two props in one room: name -> (second prop, wanted line)
    'stands': ('(0,0,1)', None), 'pushed in': ('(0,0,.6)', 'clash'), 'hangs in air': ('(0,0,1.2)', 'loose'), 'same place': ('(.03,0,.06)', 'clash')}
TMP = tempfile.mkdtemp(prefix='brancusi_')
HOUSE = os.path.join(HERE, '..', 'examples', 'house.json')

# each one is a small model with one mistake in it
PROPS = {
    'good':     ('', None),
    'butted':   ("f.box('Extra','A',(1,2),(-.5,.5),(0,1),0)", 'razor'),                        # raw cube, no bevel
    'floating': ("f.box('Extra','A',(1.05,1.4),(-.2,.2),(.5,.8))", 'floating'),                # .05 studs off the thing that holds it
    'flicker':  ("f.box('Extra','B',(-.5,.5),(-1,0),(.2,.6))", 'flicker'),                     # front face level with the box's front
    'hole':     ("o=f.box('Extra','A',(2,3),(-.5,.5),(0,1))\nimport bmesh\nb=bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b,geom=[max(b.faces,key=lambda q:q.calc_area())],context='FACES'); b.to_mesh(o.data)", 'holes'),
    'flipped':  ("o=f.box('Extra','A',(2,3),(-.5,.5),(0,1))\no.data.flip_normals()", 'see-through'),
    'glued frame': ("f.box('L','Trim',(2,2.3),(-.1,.1),(0,4))\nf.box('R','Trim',(4,4.3),(-.1,.1),(0,4))\nf.box('T','Trim',(2.02,4.28),(-.1,.1),(3.75,4.05))", 'glued'),      # a door frame out of three bars
    'glued handle': ("f.box('A','Trim',(-.1,.1),(-1.3,-.95),(.1,.25))\nf.box('B','Trim',(-.1,.1),(-1.3,-.95),(.75,.9))\nf.box('G','Trim',(-.1,.1),(-1.4,-1.25),(.08,.92))", 'glued'),
    'split bar': ("f.box('A','Trim',(2,4),(-.1,.1),(0,.2))\nf.box('B','Trim',(3.98,6),(-.1,.1),(0,.2))", 'glued'),
    'hinge on plate': ("f.box('Kick','Metal',(-.9,.9),(-1.03,-.98),(.1,.6),.006)\nf.box('Leaf','Metal',(-.95,-.7),(-1.036,-.97),(.3,.95),.006)", None),
    'product':  ("import loops as q\nq.plate(f,'Lid','Trim',q.flat(0,0),1.6,1.6,.2,.98,1.2,.04)\nq.grille(f,'Grille','Metal',q.flat(0,0),1.2,1.2,1.19,1.23,3,9,.06,(.8,.5),.005)\nq.housing(f,'Spout','Dark',q.upright(0,-1,0),[(0,.6,.5,.4,.08,-.02),(0,.6,.5,.4,.08,.2),(0,.6,.4,.3,.06,.24)])\nq.tube(f,'Cord','Dark',[(.5,.95,.5),(.5,1.3,.45),(.6,1.4,.1),(1,1.5,.04)],.04)", None),
    'one-piece': ("import loops\nloops.run(f,'Frame','Trim',[(2,0),(2,4),(4,4),(4,0)],[(0,-.1),(.3,-.1),(.3,.1),(0,.1)],False,.015)\nloops.slab(f,'Door','Door',loops.rr(5,7,0,4,.05),loops.rr(5.4,6.6,2,3.6,.05),(-.1,.1))\nloops.bar(f,'Handle','Metal',[(0,-.95,.2),(0,-1.3,.2),(0,-1.3,.9),(0,-.95,.9)],.05)", None),
    'round':    ("f.lathe('Extra','B',(0,0),[(0,.99),(.7,.99),(.78,1.03),(.8,1.1),(.78,1.17),(.7,1.21),(0,1.22)])\nf.taper('Leg','B',(1.5,0,.2,.2,0),(.95,0,.3,.3,.9))", None),      # turned and tapered parts come out closed
    'leaf cards': ("f.cards('Leaf','Leaves',[[((x,0,.9),(x+.4,0,.9)),((x,0,1.6),(x+.4,.2,1.6))] for x in (-.5,.1)],'leaf',(0,0,0))", None),      # open on purpose
    'loose leaf': ("f.cards('Leaf','Leaves',[[((0,0,1.3),(.4,0,1.3)),((0,0,1.9),(.4,.2,1.9))]],'leaf',(0,0,0))", 'floating'),
    'buried':   ("f.box('Extra','B',(-.2,.2),(-.2,.2),(.3,.6))", 'buried'),
    'pan':      ("f.pan('Extra','B',(-.9,.9),(-.9,.9),(.99,1.2))", None),                      # folded sheet: its rim must not be a knife edge
}


def run(script, *args, blend=None):
    cmd = [BLENDER, '-b'] + ([blend] if blend else ['--factory-startup']) + ['--python-exit-code', '3', '-P', script, '--', *args]
    done = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    return done.returncode, done.stdout + done.stderr


def prop(item):
    name, (extra, reason) = item
    script = os.path.join(TMP, name + '.py')
    open(script, 'w').write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nf = Forge({name!r}, {TMP!r})\n"
                            f"f.box('Base', 'A', (-1, 1), (-1, 1), (0, 1))\n{extra}\nf.save(bake=False)\n")
    code, text = run(script)
    if code:
        return name, False, text[-600:]
    code, text = run(os.path.join(HERE, 'audit.py'), blend=os.path.join(TMP, name + '.blend'))
    failed = [l.split()[1] for l in text.splitlines() if l.startswith('FAIL')]
    return name, (code == 0 and not failed) if reason is None else (code == 1 and reason in failed), f'wanted {reason or "pass"}, got {failed or "pass"}' + ('' if code < 2 else text[-600:])


def room(item):
    name, (move, reason) = item
    script = os.path.join(TMP, 'room ' + name + '.py')
    blend = os.path.join(TMP, 'room ' + name + '.blend')
    cup = "bpy.ops.mesh.primitive_cone_add(radius1=.4, radius2=.5, depth=1, location=(0,0,.5))\n"
    open(script, 'w').write("import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\n" + cup + "bpy.context.object['item'] = 'cup'\n" + cup + "bpy.context.object['item'] = 'cup'\n" +
                            f"bpy.context.object.location += __import__('mathutils').Vector({move})\nbpy.ops.wm.save_as_mainfile(filepath={blend!r})\n")
    code, text = run(script)
    if code:
        return 'room ' + name, False, text[-600:]
    code, text = run(os.path.join(HERE, 'room.py'), blend=blend)
    failed = [l.split()[1] for l in text.splitlines() if l.startswith('FAIL')]
    return 'room ' + name, (code, failed) == ((0, []) if reason is None else (1, [reason])), f'wanted {reason or "pass"}, got {failed or "pass"}' + ('' if code < 2 else text[-600:])


def kit(mode):
    out = os.path.join(TMP, 'kit_' + mode)
    plan = HOUSE
    if mode in ('short', 'crowded'):      # a short rest gets its own exact piece; an opening running into the corner is refused
        data = json.load(open(HOUSE))
        data['openings'][0]['x'] = 5.5 if mode == 'short' else 2.5
        plan = os.path.join(TMP, mode + '.json')
        json.dump(data, open(plan, 'w'))
    code, text = run(os.path.join(HERE, 'snapkit.py'), plan, out, *(['--sabotage', mode] if mode in ('gap', 'texture', 'shade') else []))
    wanted = {'good': 'all joints exact', 'short': 'all joints exact', 'crowded': 'too close to the corner'}.get(mode, 'SEAMS SHOW')
    return 'kit ' + mode, (code == 0) == (mode in ('good', 'short')) and wanted in text, text[-300:] if wanted not in text else wanted


def export(preset):      # the box is 2 units wide and 1 high: .7 and .35 m at --unit .35
    name = 'export ' + preset
    script, out = os.path.join(TMP, name + '.py'), os.path.join(TMP, name)
    open(script, 'w').write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nf = Forge('box', {out!r})\nf.box('Base', 'A', (-1, 1), (-1, 1), (0, 1))\nf.save(bake=False)\n")
    run(script)
    code, text = run(os.path.join(HERE, 'export.py'), out, '--preset', preset, '--unit', '.35', blend=os.path.join(out, 'box.blend'))
    if preset == 'nothing':
        return name, code != 0 and 'say which engine' in text, 'wanted a refusal'
    path = os.path.join(out, 'box.glb' if preset == 'gltf' else 'box.fbx')
    open(script, 'w').write(f"import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.import_scene.{'gltf' if preset == 'gltf' else 'fbx'}(filepath={path!r})\nbpy.context.view_layer.update()\n"
                            "p = [o.matrix_world @ v.co for o in bpy.context.scene.objects if o.type == 'MESH' for v in o.data.vertices]\n"
                            "print('SIZE', *[round(max(q[i] for q in p) - min(q[i] for q in p), 2) for i in range(3)], round(min(q[2] for q in p), 2) + 0)\n")
    code, text = run(script)
    wanted = 'SIZE 2.0 2.0 1.0 0.0' if preset == 'roblox' else 'SIZE 0.7 0.7 0.35 0.0'
    return name, wanted in text, 'wanted ' + wanted + ('' if wanted in text else text[-400:])


def lean(_):      # hidden faces go, what a moving part uncovers stays, and the closed model is what audit.py checks
    count = {}
    for name, last in (('whole', ''), ('shut', 'f.lean()'), ('opens', "f.lean({'Tray': (0, -1.4, 0)})")):
        script = os.path.join(TMP, f'lean {name}.py')
        open(script, 'w').write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nf = Forge('lean_{name}', {TMP!r})\n"
                                f"f.box('Base', 'A', (-1, 1), (-1, 1), (0, 1))\nf.box('Tray', 'Tray', (-.5, .5), (-1.05, -.1), (.3, .6))\n{last}\nf.save(bake=False)\n")
        code, text = run(script, TMP, '--detail', 'light')
        if code:
            return 'lean', False, text[-600:]
        count[name] = {k: v[1] for k, v in json.load(open(os.path.join(TMP, f'lean_{name}.json')))['parts'].items()}
    code, text = run(os.path.join(HERE, 'audit.py'), blend=os.path.join(TMP, 'lean_shut.blend'))
    tray = [count[k]['Tray'] for k in ('shut', 'opens', 'whole')]
    return 'lean', code == 0 and 'CHECKING' in text and 0 < tray[0] < tray[1] <= tray[2] and count['shut']['Base'] < count['whole']['Base'], f'tray triangles shut {tray[0]}, opens {tray[1]}, whole {tray[2]}'


def detail(_):      # the same script at three levels: finer each time, quads only, and closed when nobody asked for light
    count, script = [], os.path.join(TMP, 'detail.py')
    open(script, 'w').write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nimport loops as q\nf = Forge('detail', {TMP!r})\n"
                            "f.cyl('Post', 'A', (0, 0), .3, (0, 1))\nq.plate(f, 'Top', 'A', q.flat(0, 0), 1.6, 1.2, .2, .98, 1.1)\n"
                            "f.extrude('Arch', 'A', [(-.5, 1.05), (-.3, 1.05), (-.3, 1.5), (.3, 1.5), (.3, 1.05), (.5, 1.05), (.5, 1.7), (-.5, 1.7)], (-.2, .2))\nf.lean()\nf.save(bake=False)\n")
    for level in ('light', 'normal', 'high'):
        code, text = run(script, TMP, '--detail', level)
        larger = [l for l in text.splitlines() if l.startswith('TOPOLOGY')]
        if code or not larger or not larger[0].endswith(' 0 larger'):
            return 'detail', False, level + ' ' + (larger or [text[-600:]])[0]
        count.append(sum(json.load(open(os.path.join(TMP, 'detail.json')))['triangles'].values()))
        code, text = run(os.path.join(HERE, 'audit.py'), blend=os.path.join(TMP, 'detail.blend'))
        if code or ('CHECKING' in text) != (level == 'light'):
            return 'detail', False, level + ' ' + ' '.join(l for l in text.splitlines() if l.startswith(('FAIL', 'RESULT', 'CHECKING')))
    return 'detail', count[0] < count[1] < count[2], f'triangles light, normal, high {count}'


def exploded(_):      # pulled apart: no part touches another, the normal file stays together, and a face that was hidden in its neighbour is not shaded by it
    light = {}
    for name, last in (('whole', ''), ('apart', "f.explode({'Tray': 'x'})")):
        script = os.path.join(TMP, f'explode {name}.py')
        open(script, 'w').write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nf = Forge('explode_{name}', {TMP!r}, res=128)\n"
                                f"f.box('Base', 'A', (-1, 1), (-1, 1), (0, 1))\nt = f.box('Tray', 'Tray', (.5, 1.2), (-.3, .3), (.3, .6))\nf.copy(t, mirror=True)\n{last}\nf.save(uneven='test')\n"
                                "import numpy as np, json\nids = np.rint(np.load(f'{f.out}/{f.name}_id.npy')[..., 0])\nprint('AO', np.load(f'{f.out}/{f.name}_ao.npy')[..., 0][ids == 2].mean())\n"
                                "pos = np.load(f'{f.out}/{f.name}_pos.npy')[ids == 2]\nprint('HOME', round(float(pos[:, 0].max()), 1))\n")
        code, text = run(script)
        if code or 'HOME 1.2' not in text:
            return 'exploded', False, text[-600:]
        light[name] = float(next(l for l in text.splitlines() if l.startswith('AO ')).split()[1])
    script = os.path.join(TMP, 'explode look.py')
    open(script, 'w').write("import bpy\nfrom mathutils import Vector\nb = []\nfor o in bpy.context.scene.objects:\n    p = [o.matrix_world @ v.co for v in o.data.vertices]\n    b.append([(min(q[i] for q in p), max(q[i] for q in p)) for i in range(3)])\n"
                            "print('PARTS', len(b), 'touching', sum(all(m[i][0] < n[i][1] and m[i][1] > n[i][0] for i in range(3)) for k, m in enumerate(b) for n in b[:k]))\n")
    _, text = run(script, blend=os.path.join(TMP, 'explode_apart_exploded.blend'))
    code, report = run(os.path.join(HERE, 'audit.py'), blend=os.path.join(TMP, 'explode_apart.blend'))
    return 'exploded', 'PARTS 3 touching 0' in text and code == 0 and light['apart'] > light['whole'] + .1, f"tray light together {light['whole']:.2f}, apart {light['apart']:.2f}"


def trim(_):      # labels land whole in their own place, a label beside the part is reported, overlapping places are refused, other engines say no
    script, out = os.path.join(TMP, 'trim.py'), os.path.join(TMP, 'trim')
    places = dict(steel=(0, 0, 128, 128), name=(132, 0, 64, 32), edge=(0, 132, 256, 8))
    open(script, 'w').write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nimport trimsheet\nf = Forge('trim', {out!r})\nf.box('Base', 'A', (-1, 1), (-1, 1), (0, 1))\n"
                            f"trimsheet.lay(f.parts, 256, {places}, dict(A='steel'), dict(steel=60), lambda n: [('name', (0, -1, .5), (1, 0, 0), (0, 0, 1), .8, .4), ('name', (0, -3, .5), (1, 0, 0), (0, 0, 1), .8, .4)], edge='edge', edged=('steel',))\nf.save(bake=False)\n"
                            "import bpy\no = bpy.data.objects['A']\nuv = o.data.uv_layers[0].data\nq = [p for p in o.data.polygons if all(uv[i].uv.x * 256 > 131 and uv[i].uv.y * 256 > 223 for i in p.loop_indices)]\n"
                            "v = [o.data.vertices[i].co for p in q for i in p.vertices]\nprint('WINDOW', *[round(max(c[i] for c in v) - min(c[i] for c in v), 2) + 0 for i in (0, 2)], 'mirrored', any(p.normal.y > -.9 for p in q))\n")
    code, text = run(script)
    if code or 'WINDOW 0.8 0.4 mirrored False' not in text or "no flat face for: ['name on Base']" not in text:
        return 'trim sheet', False, text[-500:]
    draw = f"import sys; sys.path.insert(0, {HERE!r}); from trimsheet import Sheet; s = Sheet(256, %s); s.flat('steel', rough=.3); s.save({out!r}, 'trim')"
    good = subprocess.run([sys.executable, '-c', draw % places], capture_output=True, text=True)
    bad = subprocess.run([sys.executable, '-c', draw % dict(places, name=(100, 0, 64, 32))], capture_output=True, text=True)
    codes = [run(os.path.join(HERE, 'export.py'), out + '_' + p, '--preset', p, blend=os.path.join(out, 'trim.blend')) for p in ('roblox', 'unity')]
    ok = good.returncode == 0 and 'overlap' in bad.stderr and codes[0][0] == 0 and codes[1][0] != 0 and 'hand-laid sheet' in codes[1][1]
    return 'trim sheet', ok, 'label whole, strays reported, overlap and other engines refused' if ok else (good.stderr + bad.stderr + codes[0][1] + codes[1][1])[-500:]


def scraps(_):      # an automatic unwrap is refused when saving, and found by the audit when somebody made it another way; a sheet in full colours goes to every engine
    script, out = os.path.join(TMP, 'scraps.py'), os.path.join(TMP, 'scraps')
    head = f"import sys\nsys.path.insert(0, {HERE!r})\nfrom forge import Forge\nimport bpy\nf = Forge('scraps', {out!r})\nfor i in range(12):\n    f.box('Base', 'A', (i * 1.5, i * 1.5 + 1), (-.5, .5), (0, 1))\n"
    unwrap = "f.save(bake=False)\no = bpy.data.objects['A']\nbpy.context.view_layer.objects.active = o\no.select_set(True)\nbpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.mesh.select_all(action='SELECT')\nbpy.ops.uv.smart_project(island_margin=.002)\nbpy.ops.object.mode_set(mode='OBJECT')\nbpy.ops.wm.save_mainfile()\n"
    open(script, 'w').write(head + 'f.save()\n')
    code, text = run(script)
    if not code or 'NO SCRAPS' not in text:
        return 'scraps', False, 'save() did not refuse'
    for extra, wanted in (('', True), ("bpy.context.scene['uneven'] = 'bark'\nbpy.ops.wm.save_mainfile()\n", False)):
        open(script, 'w').write(head + unwrap + extra)
        run(script)
        _, text = run(os.path.join(HERE, 'audit.py'), '--hang', 'floor', blend=os.path.join(out, 'scraps.blend'))
        if ('FAIL scraps' in text) != wanted:
            return 'scraps', False, text[-500:]
    _, text = run(os.path.join(HERE, 'audit.py'), '--worn', blend=os.path.join(out, 'scraps.blend'))
    if 'FAIL scraps' not in text:      # 'bark' is no excuse for something worn on a body
        return 'scraps', False, text[-500:]
    places = dict(steel=(0, 0, 200, 200))
    open(script, 'w').write(head + f"import trimsheet\ntrimsheet.lay(f.parts, 256, {places}, dict(A='steel'), dict(steel=100))\nf.save(bake=False)\n")
    run(script)
    _, text = run(os.path.join(HERE, 'audit.py'), blend=os.path.join(out, 'scraps.blend'))
    subprocess.run([sys.executable, '-c', f"import sys; sys.path.insert(0, {HERE!r}); from trimsheet import Sheet; s = Sheet(256, {places}); s.over('steel', (.2, .2, .2), 1); s.save({out!r}, 'scraps')"])
    codes = [run(os.path.join(HERE, 'export.py'), out + '_' + p, '--preset', p, blend=os.path.join(out, 'scraps.blend'))[0] for p in ('unity', 'unreal', 'gltf')]
    return 'scraps', 'PASS scraps 1 patches' in text and codes == [0, 0, 0], f'refused when saving, found by the audit, full colour sheet exported {codes}'


def floor(item):      # a carpet with doorways comes out flat and whole; a thin arm and a squeezed motif are refused; the corner order does not matter
    name, change, wanted = item
    plan = json.load(open(os.path.join(HERE, '..', 'examples', 'rug', 'plan.json')))
    change(plan)
    out = os.path.join(TMP, 'floor ' + name)
    open(out + '.json', 'w').write(json.dumps(plan))
    code, text = run(os.path.join(HERE, 'floor.py'), out + '.json', out)
    made = os.path.exists(os.path.join(out, 'floor.fbx'))
    ok = code == 0 and made and 'Field 10 triangles' in text and 'Border 20 triangles' in text if wanted is None else code == 1 and not made and wanted in text
    return 'floor ' + name, ok, f'wanted {wanted or "pass"}' if ok else text[-500:]


def mirrored(plan):      # the same carpet with its corners listed the other way round
    plan['outline'].reverse()
    plan['open'] = [(len(plan['outline']) - 2 - i) % len(plan['outline']) for i in plan['open']]


FLOORS = [('good', lambda p: None, None), ('other way round', mirrored, None),
          ('thin arm', lambda p: p.update(outline=[[0, 0], [2.5, 0], [2.5, 20], [0, 20]], open=[]), 'folds cross'),
          ('squeezed motif', lambda p: p.update(outline=[[0, 0], [3.3, 0], [3.3, 20], [0, 20]], open=[], motif=1.25), 'stretches the motif')]


def look(item):      # the example trees and haircuts still build and pass
    folder, kind, options = item
    out, name = os.path.join(TMP, folder + '_' + kind), dict(trees='oak', hair='hair', christmas_tree='tree')[folder]
    code, text = run(os.path.join(HERE, '..', 'examples', folder, 'model.py'), out, kind, '--no-bake')
    if not code:
        code, text = run(os.path.join(HERE, 'audit.py'), *options, blend=os.path.join(out, name + '.blend'))
    return f'{folder} {kind}', code == 0, 'wanted pass' if code == 0 else ' '.join(l for l in text.splitlines() if l.startswith(('FAIL', 'Error')))[:400]


SHOW = ['--show', 'Red:.5,Gold:.5,Cream:.5']
LOOKS = [('trees', 'real', []), ('trees', 'cartoon', []), ('trees', 'retro', ['--crisp', 'Leaves,Bark']), ('hair', 'real', []), ('hair', 'cartoon', []), ('hair', 'retro', ['--crisp', 'Hair,Head']),
         ('christmas_tree', 'real', SHOW), ('christmas_tree', 'solid', SHOW + ['--crisp', 'Needles'])]
with ThreadPoolExecutor(3) as pool:      # three Blenders at a time keeps the PC usable
    results = list(pool.map(lambda job: job[0](job[1]), [(prop, i) for i in PROPS.items()] + [(lean, 0), (detail, 0), (exploded, 0), (scraps, 0), (trim, 0)] + [(room, i) for i in ROOM.items()] + [(look, i) for i in LOOKS] + [(floor, i) for i in FLOORS] + [(kit, m) for m in ('good', 'gap', 'texture', 'shade', 'short', 'crowded')] + [(export, p) for p in ('roblox', 'unity', 'unreal', 'gltf', 'nothing')]))
for name, ok, detail in results:
    print('PASS' if ok else 'FAIL', name, '-', detail)
bad = sum(not ok for _, ok, _ in results)
print(f'{len(results) - bad} of {len(results)} passed')
sys.exit(1 if bad else 0)
