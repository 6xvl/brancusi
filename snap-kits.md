# Buildings as a snap-on kit

Any house, shop or room is a floor plan plus a small set of pieces. `tools/snapkit.py` makes both. The example L-shaped house
is 129 placements of only 23 pieces, with 100 joints, none visible.

## Why the joints do not show

Exact geometry is not enough. In the first version every cut was obvious, because a decorative groove was modelled at each joint
and the wall texture jumped there. So a joint needs four things:

1. **Same outline**: both ends use the same profile, on the same points.
2. **Same shading**: normals at an end point straight out of the wall. Nothing bends toward the joint.
3. **Same texture column**: every piece starts and ends on column 0. An 8 stud piece shows the whole tile; all others run the
   texture out and back (0, half, 0). Any piece then fits any other, in any order. The tile must wrap left to right.
4. **Nothing drawn at the joint**: no groove, no bevel, no end line, no short filler piece.

`snapkit.py` measures 1-3 on the finished meshes for every pair of neighbours and exits 1 on a miss.

Corners are always **one mesh**, rounded a little (.15 inside, .25 outside). Two bars butted at a corner show a crack.

## The plan

See `examples/house.json`. Coordinates are x and z with y up, in units (a person is 5 tall); the plan's 0, 0 is the building's origin.

| Key | Meaning |
|---|---|
| `height`, `wall_thickness` | 10 and 1. The inside and outside are separate skins, so they get separate colours and textures |
| `profiles` | one outline per trim: `[[depth, height], ...]`, depth = out from the wall. Start and end slightly behind the wall (-.02), and below the floor or above the ceiling, so no edge is seen. Walk it so that the visible side is outside |
| `loops` | one ring of wall. `points` = corners in order, `side` = `in` (a room) or `out` (the shell), `kinds` = `Wall` and profiles |
| `openings` | doors and windows, once: `x`, `z` in the middle of the wall's thickness, `width`, `top`, `bottom` for a window, `"along": "z"` when the wall runs along z. One entry cuts every skin it passes and gets one frame through the wall |
| `frame` | `thickness` .4, `lip` .25 (how far it stands out: must be deeper than the skirting), `bevel` |
| `colors` | for previews only: role to hex, role = loop + `_` + kind, and `Door_Frame`, `Window_Frame` (or `role` on an opening) |

Each room is its own `in` loop. Two rooms share a wall by having points 1 stud apart; a door between them is one opening in
the middle of that wall.

Trim that would cross a door stops inside the frame by itself; trim above or below a window runs on.

Optional keys: `tile` (8, studs per texture), `pad` (1, wall inside an opening's piece on each side; more than the frame
thickness), `radius_in`, `radius_out`.

**Room an opening needs:** from a corner to the edge of a door or window at least 2 studs (1 for the corner, 1 `pad`), between two
openings at least 2. Rests under 2.8 studs get their own short piece. That is one more mesh to upload, and the outside wall is a
stud longer than the inside, so the two can differ: if the piece count goes up, try moving the opening by half a stud.

**Floor and ceiling** are yours to add (`forge.py` `box`, one per room, or plain invisible-collider floors with a built-in material
in the engine). Top of the floor at 0, underside at -.3, edges to the middle of the walls and through the doorway. Never end it at
-.02: walls and frames end there and it flickers. Same for the ceiling, from 10 up. Audit these solids in their own file,
because `--sheets` skips the checks for solids.

## What each kind gives you

`Wall8`, `Wall4`, `WallInner`, `WallOuter`, one `WallOpen...` per opening size, the same set for each profile
(`Crown8`, `CrownInner` ...), and `FrameStraight` + `FrameCorner`. A second house with the same profiles needs **no new upload**
unless it has a new opening size.

Not covered: roofs, stairs, round or slanted walls. Build those with `forge.py` and the same four rules: one ridge, one eave and
one end piece per roof, every end on the same outline and texture column. The gap on top between the two skins needs a roof or a
coping over it.

## Check

```bash
$B -b -P $T/snapkit.py -- plan.json OUT                    # all joints exact
$B -b OUT/assembled.blend -P $T/audit.py -- --sheets                         # flicker
$B -b OUT/assembled.blend -P $T/view.py -- OUT/pink --pink --cam ROOM:eye:target:14     # stand in each room, look all 4 ways
$B -b OUT/assembled.blend -P $T/view.py -- OUT/shots --cam out:-14,-42,14:12,-10,3:30 --cam room:22,-3,5.5:4,-20,4.5:20
```

Cameras use Blender axes: the plan's (x, y, z) is written x, -z, y. Look at one inside corner, one outside corner, one door foot and
one window from close by as well.

## Wall texture

Plain walls: a material of the engine (Roblox: built-in `Material` + `Color`, or a `MaterialVariant`). An own texture is one 8 stud tile that wraps left to right,
0 to 1 from floor to ceiling, with the colour map clear so it can be recoloured. Make its noise wrap: the left edge has to carry
on into the right one. Trim textures run along the outline the same way.
Wood grain does not turn on a one-piece corner: use paint there. Roblox's built-in Brick repeats every 8 studs from the top left corner
of each part, see `roblox.md`.

## Into the engine, and changing it later

Unity, Unreal, Godot: see "Buildings" in `engines.md`. The rest of this section is Roblox.

1. The user's yes, then upload `Kit.fbx`. Put the meshes in one folder in `ServerStorage`, named as in the kit.
2. Paste `tools/place.luau` into `execute_luau` and call `Kit.build(json, folder, origin, looks)`. It returns the model
   unparented. Parts are grouped by role, so the house stays editable:
   - `Kit.recolor(house, "Outside_Wall", { color = ... })` repaints a whole skin
   - `Kit.swap(part, json, folder, "WallOpen4x0-7.5")` turns a window into a door of the same width; it refuses a wrong width
   - a wall gets longer by changing the plan and rebuilding, or by hand: each pivot is the piece's start at floor level on the
     wall line, so the next piece goes at `pivot * CFrame.new(length, 0, 0)`
   - stretch along x only, .7 to 1.4. Corners and openings are never stretched
3. One plain invisible part per wall as the collider.
4. Run `scan` from `tools/frames.luau`, then photograph each joint from 3 to 5 studs.
