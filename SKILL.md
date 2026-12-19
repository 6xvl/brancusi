---
name: brancusi
description: "Make clean, finished-looking 3D models and UI for Roblox: furniture, shelves, machines, signs, props, shops, houses and interiors, with no visible seams, gaps, flicker or floating parts. Buildings are a snap-on kit made from a floor plan. Use whenever something must be modelled in Blender for a Roblox game, or a whole screen or HUD must be designed. Triggers: 'model this', 'make a shelf / counter / display case', 'build a house', 'make a shop', 'snap on parts', 'modular kit', 'the cuts are obvious', 'there are gaps', 'it is floating', 'rectangles glued together', 'make it one mesh', 'this looks like slop', 'model a door', 'model clothes', 'z-fighting', 'looks like AI', 'make it look clean', 'price tag', 'shop sign', 'remake this prop', 'mockup for this UI', 'fix the cut strokes'. Comes with tools: forge.py (props), snapkit.py (buildings), loops.py (one-piece frames, doors, handles), audit.py (pass/fail), room.py (props in a room), view.py (renders), paintkit.py (textures), place.luau (Studio)."
---

# Brancusi: one model at a time, finished in one go

Named after the sculptor who carved smooth, simple shapes out of one block. If there is a `local/local.md` next to this file, read it first:
it holds this computer's own paths and preferences.

Quality here is not luck and not a better prompt. Good and bad results from the same tools were compared, and the good ones all had this:

| | Good models | Bad ones |
|---|---|---|
| Shapes | about 60-70 for ONE object | 56 for a whole ROOM |
| Photo searches of the real object | 4 to 11 | none |
| Looks at own renders before showing anything | 10 or more, whole and close | mostly of the whole room from far |
| Sizes | in a file before modelling | only where each thing stands |

So: **one object, real photos, exact sizes, enough shapes, real lettering, and looking at it before anyone else does**. Follow the recipe
for every object. Open these before modelling, they are the bar: `examples/coffee-closeups.jpg`, `register-closeups.jpg`,
`furniture-closeups.jpg`, `door-closeups.jpg`.

## The recipe

**0. One object per run.** Asked for a room, shop or set? List its objects, then do this whole recipe for each of them, biggest and
most looked-at first. Never put a room's props in one script. Plain fillers (a carton, a bottle) may share one, but get the same look.

**1. Measure what is there.** Size, slots, pivots, and the names and attributes the game's code reads. Write the limits as `fit.json`.

**2. Find photos of the real thing.** At least three searches, in the language of the country it comes from, asking for different things:
   the object where it is used (편의점 원두커피 머신), the product alone from the front and side, and one detail (the spout, the hinge, the back).
   - Use any browser or image search tool you have: open `https://www.bing.com/images/search?q=...`, wait 3 seconds, take a screenshot.
     Street and building photos: Wikimedia Commons. Open the best two or three large.
   - No way to see pictures? Ask the user for two or three photos. Do not model from memory and call it finished.
   - Film stills show where things stand, not how they are built. Still search for each object.
   - Pick references of the right scale: a small side street, not the famous avenue. Copy construction, never a brand or print.

**3. Write down what you see**, at the top of `layout.py`: the 5-8 things every photo has in common ("clear hoppers on top, wide screen
   sticking out past the body, deep cup bay, slotted tray poking forward, four feet"). If one is missing from the model, people do not
   recognise it. Below that, every size and position that both the model and the paint need.

**4. Choose a shape for each piece** (table in `props.md`), then write `model.py`. One real thing = one mesh.
   - The main body is one side profile or one moulded housing with its cut-outs in it, never a stack of boxes.
   - Products look moulded because of `plate` and `housing`: rounded corners AND rounded rims. A raw box is for hidden parts only.
   - A machine or piece of furniture takes 40-70 shapes. Under 25 means you are drawing a symbol of it: go back to the photos.
   - Give it what makes it work: feet, seams, vents, a lock, a light, cables that end in sockets, a back. Add the thing it is used with
     (a cup under the spout, a receipt in the printer). That is what makes it look alive.

**5. Build without baking, run `audit.py`, render `--close`.** Put the sheet next to the photos. Fix shape and proportion NOW. Do not paint a
   wrong shape.

**6. Paint** (`paint.py`): material first (brushed, grained, glossy), then shading in corners, then sharp lettering with `p.decal` + `sheet` +
   `label`, in the right language, then seams and screws. Screens get a real drawn picture. A big surface with nothing on it looks
   unfinished: a seam, a vent, a label or a name belongs there. Clean beats dirty.

**7. Look like a stranger.** Eight views: whole from two front corners, straight front, back, the part people use from close, the top, from
   below, one side close. For each: would I know what it is? Does anything float, end in nothing, get hidden, stretch, repeat or look like
   a block? Is any text covered by another part? Write the list, fix all of it, render again. Two rounds at least, and the last
   round must find nothing.

**8. Show the user**, with what was checked. Wait for the yes, then export, import, swap in, and photograph it in Studio from 3 to 5 studs, day
   and night (the first shot after an import often misses meshes: take it twice).

Reference assets the user owns (a .blend, a texture set) count as a source: when they have better art than you would make, improve that,
sharing a few good texture sheets between all pieces.

## Where to read on

| Making | Read | Start from |
|---|---|---|
| Machine, appliance, anything with a screen or labels | `props.md` | `examples/coffee/`; a bigger one is `examples/register/` |
| Furniture | `props.md` | `examples/crate.py` + `crate_paint.py`; `examples/shelf/` for construction |
| Door, frame, window, handle | `props.md` | `examples/door.py` |
| Clothes; broom or other simple retro prop | `props.md` | `examples/shirt.py`; `examples/broom.py` |
| House, shop, room, walls, trim | `snap-kits.md` | `examples/house.json` |
| Texture maps, import into Studio, frames and tiled materials | `studio.md` | `tools/frames.luau`, `tools/place.luau` |
| Screen, HUD, sign text, price tag | `ui.md` | |

Not covered: characters, rigging, animation.

## Rules that hold for every job

1. **No upload to Roblox without an explicit yes for that item.** Show renders first. One yes covers one item, once; a fix or
   re-upload needs a new one. Upload to the group that owns the place, after checking which place is open.
2. **Never build anything visible out of Roblox parts**, not even a crack or a nail. Model it in Blender with real textures.
   Waiting for an upload yes? Leave the detail out until then. Invisible colliders may be parts.
3. **Nothing Roblox moderates**: brands, characters you do not own, nudity, QR codes, barcodes, web links, handles, phone numbers, real
   posters, shop names or addresses. Open every texture at full size and read the small text before asking for the yes.
4. **When they pick a model, use that model.** No look-alike. When they ask for a remake, make your own.
5. **One kit, not one mesh per building or per colour.** Colour comes from the part, never baked in.
6. **The user must not have to point out edges one by one.** Found one gap? Check every place like it before answering.
7. **No playtest unless asked**, and never stop theirs. Work in edit mode and say what is therefore unproven.
8. **One thing = one mesh.** A door, frame, window ring or handle is never boxes pushed together.
9. **Never judge from one far picture**, and never show the user something you have not looked at close up.
10. Keep a backup of what you replace. Deleted something you expected to find? They may have done it on purpose: ask.

## Commands

`B` = Blender 5 or newer, `T` = this skill's `tools` folder. The tools find Blender on PATH or in the `BLENDER` environment variable. `paint.py` scripts run
with normal Python and need `numpy` and `pillow`. On Windows save scripts as files: a long `bash -c` line or heredoc can be refused.
Two Blender bakes or renders at a time, not more.

```bash
$B -b --factory-startup --python-exit-code 3 -P model.py -- out --no-bake     # shape only, seconds
$B -b out/NAME.blend -P $T/audit.py -- --fit fit.json         # pass or fail. --jointed Wood for things really nailed from boards
$B -b out/NAME.blend -P $T/view.py -- out/v0 --close          # all sides and close-ups on one sheet: close.png
$B -b --factory-startup --python-exit-code 3 -P model.py -- out               # the same with the bake
python paint.py out                                           # textures (and the screen picture)
$B -b out/NAME.blend -P $T/view.py -- out/v1 --colors Dark=2a2b30,Body=c9ccd0 --screen Screen=out/screen.png --cam hero:-4.6,-9.6,5.2:0,0,2.1:52
$B -b room.blend -P $T/room.py                                # props pushed into each other, or touching nothing
$B -b out/NAME.blend -P $T/export.py -- out/NAME.fbx          # FBX with the maps inside, after the yes

$B -b --factory-startup -P $T/snapkit.py -- plan.json OUT         # a building kit; exit 1 = a seam would show
$B -b OUT/assembled.blend -P $T/audit.py -- --sheets
$B -b OUT/assembled.blend -P $T/view.py -- OUT/pink --pink --cam a:13,-7,5:0,-7,5:14      # from inside; any pink = a gap

python $T/test_tools.py                                       # after changing a tool: every line must pass
```

## Done means

- [ ] photos of the real object were found, and every feature listed in `layout.py` is on the model
- [ ] `audit.py` says all passed (`room.py` too for a room, `snapkit.py` and the pink test for a building), output read
- [ ] the eight views were read in full, and the last round found nothing
- [ ] no raw boxes, no empty big surface, no covered or jagged lettering, nothing that ends in nothing
- [ ] fits the old footprint; recolours by one `Color` per group
- [ ] textures read at full size for rule 3; triangles counted (about 5,000 for furniture, up to 20,000 for a machine people stand in front of)
- [ ] the user's yes before the upload; what was not checked is in the report
