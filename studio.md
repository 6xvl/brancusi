# Textures, and getting a model into Roblox Studio

The import facts below were measured in Studio. Roblox changes, so check them again when something looks different.

## One-sided faces

Roblox draws only the front of a face. Hollow parts (spout, hopper, box interior) need their inside faces, or the hole looks
see-through. Blender hides this by default; `forge.py` and `view.py` already turn backface culling on.

## The four maps

One UV set, 1024 px for a small prop, 2048 for something people stand in front of. `paintkit.py` writes all four.

| Map | Rule |
|---|---|
| Colour (RGBA, sRGB) | **alpha 0 where the paint is**, so the part's `Color` shows and the prop can be recoloured. Alpha 1 only for bare metal, rust, dark insides. Dirt is partly clear, so it darkens any colour |
| Roughness (grey, Non-Color) | never one flat value. Paint about .46 with small noise, bolts .38, rust and dirt rougher, insides .95 |
| Metalness (grey, Non-Color) | 1 on bare metal (bolts, chips), 0 everywhere else. Painted metal is 0 |
| Normal (Non-Color) | fine orange peel and soft dents; chips sit lower. Keep it weak |

- Noise runs on the model's real 3D position (baked), never on UVs, so it does not break at a seam.
- Wear has a cause: streaks run down from bolts, chips on exposed edges, dirt in corners and at the foot.
- Repeated parts share one unwrapped copy: more pixels, same texture.
- Make it from scratch or from a licence that allows it.

## Importing

`tools/export.py` writes an FBX with the maps inside, 1 unit = 1 stud.

- The import turns meshes 180 degrees about Y. Place with `cf * CFrame.Angles(0, math.pi, 0)` and store the same turn in
  `PivotOffset`, so `PivotTo` works afterwards. Corners that look inside out, or a pipe facing the wall, are this.
- Check the `SurfaceAppearance`: AlphaMode `Overlay` lets clear areas of the colour map show `part.Color`, which is the whole
  recolour feature. If it came in as `Transparency`, set `Overlay`. Keep `Transparency` for glass only.
- See-through glass: at part Transparency 0 the soft parts render as a jagged cut-out. Set the part's Transparency to .02.
- Fixing a mesh that is already placed: `part:ApplyMesh(newPart)`, then restore `Size` and `CFrame`. The SurfaceAppearance stays.
- Keep untouched originals in `ServerStorage`, anchored, with collide, touch and query off. Trim never collides; plain parts do.

## Which surface for what

| Surface | Use |
|---|---|
| Plain kit mesh | built-in `Material` + `Color`; those already have roughness maps |
| Painted trim, frames | SmoothPlastic, or Metal for steel |
| Wood | not on one-piece corners: the grain does not turn with the corner. Paint it, or use separate boards |
| Own roughness or metalness on plain parts | a `MaterialVariant` |
| Props | `SurfaceAppearance` with four maps |

## Straight bars and corners

`python tools/bars.py pieces --out DIR --render` builds stretchable straights and one-piece corners for frames, skirting, stripes and
copings. Straights are bevelled only on their long edges, so stretching x never deforms them. Add a line to `PIECES` for a new one.
Bars inside a frame sit BACK from it (frame depth .56, posts .46, cross bars .36), or they poke out at every joint.

`tools/frames.luau` puts a door or window frame together from `FrameStraight` and `FrameCorner`. The maths, for an opening `w` wide with
its top at `y1`, frame thickness `t`, depth `d`, origin on the floor in the middle, +Z out:

- corner: size `(3t, 3t, d)`, centre `(+-(w/2 - t/2), y1 - t/2)`
- top bar: length `w - 4t`, centre `(0, y1 + t/2)`
- side bar: from the floor to `y1 - 2t`, centre x `+-(w/2 + t/2)`, turned +-90 degrees
- closed frame: the same mirrored at the bottom. Needs `w > 4t`
- scale a corner's width and height together, or its bevel and legs go out of shape; depth is free

## Brick and other tiled materials

Measured on Brick: the pattern repeats every **8 studs** and starts at the part's **top left corner as seen from outside**.

- Bricks run on across parts only when their left edges are a multiple of 8 studs apart and their tops a multiple of 8.
- Build sections 8 wide. A 4 wide one shows a cut line next to its neighbour.
- Over a door: one piece across the whole section, the side pieces .005 behind it.
- Cover what cannot line up with a post or a frame.

## Signs

- Light box: one-piece frame, a face part recessed .07 behind it, SurfaceGui on the face with `LightInfluence = 0`.
- Recolour by the face's `Color` alone: every decoration on the gui is white at some transparency, the text has a thin dark stroke.
- `TextScaled` wraps a long name onto two lines. Write the name with non-breaking spaces: `text:gsub(" ", utf8.char(160))`.
- Read the code that uses a sign before rebuilding it.

## Check every joint before showing

1. Run `scan` from `tools/frames.luau`. `FLUSH` with two colours or a patterned material flickers: fix it. `lip` under .035 is one part
   poking out a little past another: make it clearly deeper or clearly set back. It uses bounding boxes, so an L-shaped corner can give
   a false hit; look at the spot.
2. Meshes flickering inside themselves are not seen by it: that is `audit.py` (or `tools/coplanar.py` alone) on the .blend.
3. Screenshot each corner, door, window and end from 3 to 5 studs, inside and out. Take the first shot after an import twice.
4. Keep a backup copy before replacing anything.
