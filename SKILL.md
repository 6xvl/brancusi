---
name: brancusi
description: "Make clean, finished-looking 3D models in Blender for any game engine (Roblox, Unity, Unreal, Godot, web): furniture, machines, signs, props, shops, houses, whole rooms, stations and vehicles, floors, trees, plants and hair (realistic, cartoon, PSX), with no visible seams, gaps, flicker or floating parts, exported with a preset per engine. Buildings are a snap-on kit made from a floor plan. Also designs game screens and HUDs. Use whenever something must be modelled, remade, fixed or exported for a game. Triggers: 'model this', 'make a shelf', 'make a tree', 'make hair', 'build a house', 'make a shop', 'modular kit', 'the cuts are obvious', 'redo this lobby', 'make a train', 'the doors look off', 'the pattern does not line up', 'there are gaps', 'it is floating', 'make it one mesh', 'this looks like slop', 'looks like AI', 'z-fighting', 'remake this prop', 'export to Unity', 'mockup for this UI'. Has tools for shapes, buildings, plants, hair, pass/fail checks, renders, textures and export."
license: PolyForm Strict 1.0.0 with extra permissions, see LICENSE
compatibility: Needs shell access, Blender 5 or newer, Python 3 with numpy and pillow. Works best with a model that can see pictures.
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
for every object. Before modelling, open the ONE picture closest to your object, it is the bar: `examples/coffee-closeups.jpg` (machine),
`register-closeups.jpg` (many small parts), `furniture-closeups.jpg` or `door-closeups.jpg`.

## What your agent needs

Nothing here belongs to one AI product. Use your own tools for each job: run commands, write files, open a picture, search the web.

- **You cannot see pictures?** You can still build and run the checks, but steps 2 and 7 need eyes: ask the user to look at `close.png` and tell you
  what is wrong. Never report a model as looking good when nobody looked.
- **No web access?** Ask the user for photos.
- **Short on context?** Read this file and one example, and open `close.png` instead of many single pictures.

## The recipe

**0. One object per run.** Asked for a room, shop or set? List its objects, then do this whole recipe for each of them, biggest and
most looked-at first. Never put a room's props in one script. Plain fillers (a carton, a bottle) may share one, but get the same look.

**1. Find out the target and measure what is there.** Choose techniques yourself; ask the user only in everyday words, with a picture if you can. Which engine (presets in `engines.md`), which style, and what for: a game that must run light, or close-up pictures? That last answer is `--detail` ("How fine" in `props.md`). Look at the project, ask if it does not say, and never thin a model out on your own. Size, slots, pivots, and the names and attributes the game's code reads. Write the limits as `fit.json`.

**2. Find photos of the real thing.** At least three searches, in the language of the country it comes from, asking for different things:
   the object where it is used (편의점 원두커피 머신), the product alone from the front and side, and one detail (the spout, the hinge, the back).
   - Use any browser or image search you have: open `https://www.bing.com/images/search?q=...`, wait 3 seconds, take a screenshot.
     Street and building photos: Wikimedia Commons. Open the best two or three large.
   - No way to see pictures? Ask the user for two or three photos. Do not model from memory and call it finished.
   - Film stills show where things stand, not how they are built. Still search for each object.
   - Pick references of the right scale: a small side street, not the famous avenue. Copy construction, never a brand or print.

**3. Write down what you see**, at the top of `layout.py`: the 5-8 things every photo has in common ("clear hoppers on top, wide screen
   sticking out past the body, deep cup bay, slotted tray poking forward, four feet"). If one is missing from the model, people do not
   recognise it. Below that, every size and position that both the model and the paint need.

**4. Choose a shape for each piece** (table in `props.md`), then write `model.py`. One real thing = one mesh.
   - Parts that move or come off? Build in exploded mode: every part closed and independent of its neighbours (`props.md`).
   - The main body is one side profile or one moulded housing with its cut-outs in it, never a stack of boxes.
   - Products look moulded because of `plate` and `housing`: rounded corners AND rounded rims. A raw box is for hidden parts only.
   - A machine or piece of furniture takes 40-70 shapes. Under 25 means you are drawing a symbol of it: go back to the photos.
   - Give it what makes it work: feet, seams, vents, a lock, a light, cables that end in sockets, a back. Add the thing it is used with
     (a cup under the spout, a receipt in the printer). That is what makes it look alive.

**5. Build without baking, run `audit.py`, render `--close`.** Put the sheet next to the photos. Fix shape and proportion NOW. Do not paint a
   wrong shape.

**6. Paint** (`paint.py`; read the example's `paint.py` now, not earlier). Choose the layout first ("Painting" in `props.md`): machines and
   furniture get one small hand-laid sheet that uses its swatches again (`trimsheet.py`), not a scrap per face. Then material first (brushed, grained, glossy), then shading in corners, then
   sharp lettering with `p.decal` + `sheet` + `label`, in the right language and in a font you chose for this object ("Lettering" in
   `props.md`), then seams and screws. Screens get a real drawn picture. A big surface with nothing on it looks unfinished: a seam, a vent, a label or a name belongs there. Clean beats dirty.

**7. Look like a stranger.** Eight views: whole from two front corners, straight front, back, the part people use from close, the top, from
   below, one side close. For each: would I know what it is? Does anything float, end in nothing, get hidden, stretch, repeat or look like
   a block? Is any text covered by another part? Write the list, fix all of it, render again. Two rounds at least, and the last
   round must find nothing.

**8. Show the user**, with what was checked. Wait for the yes, then run `export.py` with the preset of their engine, import, swap in, and look
   at it there from a player's distance, day and night. No access to the engine? Hand over the files with the import steps from `engines.md`.

Reference assets the user owns (a .blend, a texture set) count as a source: when they have better art than you would make, improve that,
sharing a few good texture sheets between all pieces.

## Where to read on

| Making | Read | Start from |
|---|---|---|
| Machine, appliance, anything with a screen or labels | `props.md` | `layout.py`, `atlas.py` and `model.py` in `examples/coffee/`; only for many small parts `examples/register/` |
| Furniture | `props.md` | `examples/crate.py` + `crate_paint.py`; `examples/shelf/` for construction |
| Door, frame, window, handle | `props.md` | `examples/door.py` |
| Glove, clothes, hat, mask, anything on a body | "Worn on a body" in `props.md` | the game's own character sheet |
| Loose clothes; broom or other simple retro prop | `props.md` | `examples/shirt.py`; `examples/broom.py` |
| Tree, bush, plant, hair, fur | `plants-and-hair.md`: it tells you how to pick the look, the user never has to know the technique | `examples/trees/`, `christmas_tree/`, `hair/` |
| House, shop, room, walls, trim | `snap-kits.md` | `examples/house.json` |
| A whole place or vehicle, a set of variants, or a finished place that looks off | `places.md`, before the recipe | its template and list of joins |
| Carpet, path, patterned or tiled floor, border strip | `floors.md` | `examples/rug/` |
| Texture maps, sizes, export for an engine | `engines.md` | `tools/export.py` |
| Anything for Roblox | also `roblox.md` | `tools/frames.luau`, `tools/place.luau` |
| Screen, HUD, sign text, price tag | `ui.md` | |

Not covered: characters (only their hair), rigging, animation.

## Rules that hold for every job

1. **No upload or publishing without an explicit yes for that item.** Show renders first. One yes covers one item, once; a fix or
   re-upload needs a new one.
2. **Never build anything visible out of the engine's basic blocks** (Roblox parts, Unity cubes), not even a crack or a nail. Model it in
   Blender with real textures. Invisible colliders may be blocks.
3. **Nothing that gets a game taken down**: brands, characters you do not own, nudity, QR codes, barcodes, web links, handles, phone numbers, real
   posters, shop names or addresses. Open every texture at full size and read the small text before asking for the yes.
4. **When they pick a model, use that model.** No look-alike. When they ask for a remake, make your own.
5. **One kit, not one mesh per building or per colour.** Keep colours as groups until the export.
6. **The user must not have to point out edges one by one.** Found one gap? Check every place like it before answering.
7. **No playtest unless asked**, and never stop theirs. Work in the editor and say what is therefore unproven.
8. **One thing = one mesh.** A door, frame, window ring or handle is never boxes pushed together.
9. **Never judge from one far picture**, and never show the user something you have not looked at close up.
10. **No scrap textures, ever.** Anything people made gets one small sheet laid out by hand that uses its patches again (`trimsheet.py`), in every
    engine, at every level of detail. No `smart_project`, no baking onto an automatic unwrap. `f.save()` and `audit.py` refuse it.
    Gloves, clothes, hats, masks, skin: open the game's own character sheet first and cut yours the same way, a few whole pieces
    ("Worn on a body" in `props.md`). The same goes for scripts that do not use these tools.
11. **Outline in the mesh, surface in the maps.** Joints, weave, grain, bindings and shallow relief are normal and roughness, not triangles.
12. Keep a backup of what you replace. Deleted something you expected to find? They may have done it on purpose: ask.

## Commands

`B` = `blender -q --factory-startup` (Blender 5 or newer; `-q` keeps its long log out of your context), `T` = this skill's `tools` folder.
The tools find Blender on PATH or in the `BLENDER` environment variable. `paint.py` scripts run with normal Python and need `numpy` and `pillow`. On Windows save scripts as files: a long `bash -c` line or heredoc can be refused.
Two Blender bakes or renders at a time, not more.

```bash
$B -b --python-exit-code 3 -P model.py -- out --no-bake     # shape only, seconds. --detail light | normal | high = the user's choice
$B -b --python-exit-code 3 -P model.py -- out --explode     # parts pulled apart: for things that move or come apart ("Exploded mode" in props.md)
$B -b out/NAME.blend -P $T/audit.py -- --fit fit.json         # pass or fail. --jointed Wood for things really nailed from boards, --show Ball:.5 for decoration that must be seen
$B -b out/NAME.blend -P $T/view.py -- out/v0 --close          # all sides and close-ups on one sheet: close.png
$B -b --python-exit-code 3 -P model.py -- out               # the same with the bake
python paint.py out                                           # textures (and the screen picture)
python $T/paintkit.py "TEXT" fonts.png                        # that text in the installed fonts that can write it
$B -b out/NAME.blend -P $T/view.py -- out/v1 --colors Dark=2a2b30,Body=c9ccd0 --screen Screen=out/screen.png --cam hero:-4.6,-9.6,5.2:0,0,2.1:52
$B -b room.blend -P $T/room.py                                # props pushed into each other, or touching nothing
$B -b out/NAME.blend -P $T/export.py -- out/unity --preset unity --colors Dark=2a2b30,Body=c9ccd0     # after the yes: roblox, unity, unreal or gltf

$B -b -P $T/snapkit.py -- plan.json OUT         # a building kit; exit 1 = a seam would show
$B -b OUT/assembled.blend -P $T/audit.py -- --sheets
$B -b OUT/assembled.blend -P $T/view.py -- OUT/pink --pink --cam a:13,-7,5:0,-7,5:14      # from inside; any pink = a gap

$B -b --python-exit-code 3 -P $T/floor.py -- plan.json OUT --look OUT/maps   # a carpet or path: one pattern, border folded at the corners

python $T/test_tools.py                                       # after changing a tool: every line must pass
```

## Done means

- [ ] photos of the real object were found, and every feature listed in `layout.py` is on the model
- [ ] `audit.py` says all passed (`room.py` too for a room, `snapkit.py` and the pink test for a building), output read
- [ ] the eight views were read in full, and the last round found nothing
- [ ] no raw boxes, no empty big surface, no covered or jagged lettering, a font that suits the object, nothing that ends in nothing
- [ ] fits the old footprint; recolours by one colour per group
- [ ] the texture is one hand-laid sheet: opened at full size, a stranger can say what every patch is (`scraps` passes)
- [ ] worn on a body: `audit.py -- --worn` passes, and the sheet was laid next to the character's own
- [ ] textures read at full size for rule 3; the `TOPOLOGY` line says 0 larger, the triangles fit the detail the user chose
- [ ] exported with the preset of their engine, the printed size compared with the real object
- [ ] the user's yes before any upload; what was not checked is in the report
