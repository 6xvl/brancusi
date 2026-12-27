# Props and furniture: shapes, paint and checks

The order of work is in `SKILL.md`. This page is what to use at each step.

`tools/forge.py` builds them, `examples/crate.py` is the smallest complete script, `examples/shelf/model.py` the largest
(written before forge.py existed; copy its construction, not its helper functions).

A person is 5 units tall, floor at z 0, front is -Y. One unit is also called a stud here (the Roblox unit).

## First question for every piece: is it one thing in real life?

This is the mistake that costs the most: a door, its frame, a window frame or a handle made of boxes pushed together. It reads as
rectangles glued together. Overlapping the boxes does not help, the corners still show.

**One thing that was cast, bent, welded, moulded or cut = ONE mesh.** Only things you could unscrew and take away are separate parts.

| Piece | Make it with (`tools/loops.py`) | Never |
|---|---|---|
| Door, window, picture or light-panel frame, rubber seal, trim that turns a corner | `run` along a path: one outline, true corners | 3 or 4 bars |
| Door leaf or panel with a window | `slab(outer, hole)`: the opening is cut through | 4 boxes around a hole, or a dark box on top |
| Handle, rail, hook, hose, cable, bent leg | `bar` through points | a grip box on two stub boxes |
| Knob, lock, button, bottle, bucket | `turned` or `f.lathe` | stacked cylinders |
| Product body, screen, panel, lid, key, printer, spout | `plate` (rounded plate) and `housing` (rounded rings) in `frame`, `flat` or `upright` | raw boxes |
| Machine body with a bay or step in it | `f.extrude` of one side profile with the bay cut in | boxes stacked around a hole |
| Drip tray, vent, floor grid | `grille`: real slots, one mesh | a row of bars, or a flat dark picture seen from close |
| Cable, hose | `tube`, both ends inside a socket | a straight cylinder |
| Housing, bag, shoulder of a broom, anything that swells or narrows | `loft` with `oval` or `rr` rings | a box with smaller boxes on it |
| Clothes, cloth | cloth simulation, `examples/shirt.py` | shapes made by hand |
| Broom, brush, mop | one block, strands painted, `examples/broom.py` | modelled sticks |
| Hinge, kick plate, screw, lock plate, shelf board, drawer | its own part, set slightly in or out from its neighbour | level with the neighbour |

`examples/door.py` is a whole door made this way; `examples/door-closeups.jpg` shows how it looks from every side.
`audit.py` fails glued bars (line `glued`). It cannot see round or slanted pieces glued together, or a strip stuck on a flat door
where a pressed panel should be: look for those yourself.

## How much detail

Ask for the game's style before the first model, and keep it for every prop in the room.

- Retro (PSX): not too blocky, not too realistic. One simple smooth shape per thing, detail in the colour, normal
  and roughness maps. No screws, bolts or nails nobody asked for.
- Finished look: the construction parts below are modelled.
- Either way the shape itself is good: rounded, right proportions, right thickness. "Simple" never means a raw box.
- A small prop nobody asked for that does not come out well after one fix: ask if it can go, do not keep polishing it.
- Doing many props at once is when quality drops. Each prop gets the same
  care and the same close look as a single one. Hold it next to the best prop made so far before showing it.

## Then build it from its real parts

A shelf is not a box with lines on it. It is uprights, feet, folded boards, ribs, brackets, a back panel, rails and end
caps. Each of those real parts is one mesh, and repeats are `f.copy`, which costs no texture.

| Rule | Number, or what happened without it |
|---|---|
| Every visible edge has a bevel | .01-.035 studs. 0 looks like nothing real, .17 looks melted |
| Separate parts run INTO each other | overlap .01-.05. Two faces that only meet show a dark line. For real separate parts only: corners of one thing are one mesh |
| Two faces never share a plane | set one back .005-.02 (doors, trim, panels). Level faces flicker |
| Whatever holds something touches it | beams follow the cloth's curve, brackets reach the wall, cables end in a socket. Otherwise it looks like floating |
| Nothing just ends | rails get caps, pipes get an outlet and brackets, legs get feet |
| Thin sheet is folded | `f.pan`: hollow underside with a rim. Players look at shelves from below |
| Nothing without a job | a ridge with no reason reads as a stray stripe, decorative squares look generated |
| Every side is finished | the back and the underside too. Things get mounted back to front when nobody looks |
| Screens and signs | the part that carries a GUI sits ON the glass and reaches the frame on all sides, checked from steep angles |

Shapes: `box`, `extrude` (brackets, rails), `pan` (folded sheet), `cyl`, `taper` (legs that narrow or lean), `lathe` (seats, knobs,
bowls). In `loops.py`: `frame`, `flat`, `upright`, `plate`, `housing`, `grille`, `tube`, `bez`, `run`, `slab`, `bar`, `turned`, `loft`, `oval`, `rr`. Something else: build a bmesh
and hand it to `f.finish`.

A copy shares its original's dirt and corner shadows. If one of them has something mounted on it, make that one its own part.
Faces buried in another part still use texture: keep the overlap short, and give the visible part `f.more_pixels`.

Holes in pegboard, slots, brushed metal, screws under .05 studs: paint them (normal + colour), do not model them.

## Exploded mode

Build and bake with the parts pulled away from each other: `f.explode()` before `f.save()`, or `-- OUT --explode`.

- **When:** the thing has parts that move, open, come off or get swapped (gun, till, drawer, toy), and whenever a detailed model is copied onto a
  light one: pulled apart, no part's picture lands on its neighbour. A crate or a shelf does not need it.
- **Each part stands alone:** one closed mesh, finished on the sides that will be covered too. Never cut one part with another and never shape it
  from its neighbour's mesh. Two parts that must match (a U in the frame, the nose that sits in it) read the same numbers from `layout.py`, with a
  small gap. Simple, clean topology: few large faces, one bevel, shallow detail in the texture.
- **You get:** `NAME.blend` assembled as always, and `NAME_exploded.blend` with every part as its own object (frame 1 together, frame 40 apart).
  Corner shade and worn edges are baked apart. The line `EXPLODE` names parts that are not closed by themselves: fix those.
- A part flies the wrong way? `f.explode({'Slide': (0, 0, 1), 'Magazine': (0, 0, -1), 'Lever': 'x'})`, by part or group. A letter means outward along that axis,
  which sends a left and right pair opposite ways.
- `audit.py` checks the assembled file. Look at both: `view.py` takes the exploded file too, with the same `--colors`.

## How fine

Clean topology is always on. How many triangles is the user's choice, not yours. No answer? Use `normal` and say the other two exist.

| `--detail` | For | What it does |
|---|---|---|
| `light` | games, phones, many copies | as few segments as look the same from `near`. `f.lean()` before `f.save()` takes off faces nobody can ever see; tell it what moves, so an open drawer is not hollow |
| `normal` | not decided yet | some room to spare, closed mesh |
| `high` | renders, film, close-ups | stays round ten times closer, closed mesh, ready for a subdivision modifier |

- Never type a segment count. Set `Forge(near=...)` to how close the eye gets and leave `segments`, `seg` and `sides` out.
- Good topology at every level: quads in rows, at most one triangle per flat face, nothing with more corners (`TOPOLOGY` line), rings only where
  something bends, no slivers. A mesh made by hand goes through `f.finish`, which does the flat faces.
- Too heavy? Read the `COST` line: it counts copies. Sixty small keys cost more than the body.
- Compare levels from the same cameras, close up. `light` may not change the look: round lights stay round.

## Colour groups

The second argument (`'Frame'`, `'Wood'`, `'Rail'`) is the group: one group = one mesh = one colour. Split by what
someone would want to recolour. `Glass` and `Led` stay untextured.

The colour map is clear where the paint is and covers only dirt, bare metal and dark holes. Check the printed "covered" number:
a few percent is right, 90 means you painted the colour in and it cannot be recoloured.

## Painting

First choose how the texture is laid out. Open the finished sheet at full size: if a stranger cannot say what each patch is, it is the wrong way.

- **Things people made** (machine, furniture, shelf, shop fitting): one small sheet laid out by hand, `tools/trimsheet.py`. One swatch per
  material that every part uses again, one strip for worn edges, one patch of beans or cloth, every label once, whole and upright.
  An automatic unwrap gives each of a thousand little faces its own scrap, cuts names in pieces and spends most of the sheet on
  faces nobody sees. Merging equal scraps afterwards does not save it: lay it out first.
  Start from `examples/coffee/`: `atlas.py` (the plan), `lay.py` (what goes where), `paint.py` (the drawing).
  - Swatch as big as the biggest part that uses it, at about 100 pixels per stud; labels 300 to 500. 1024 is usually enough.
  - The ground behind a label gets the same brushing or grain as the swatch round it, or a box shows on the panel.
  - Read the `LAY` line: `never used` and `no flat face for` must both say none.
  - Roblox: leave the paint clear, each group gives its colour. **Every other engine: paint each patch in its full colour**, one material for the
    whole model. `export.py` takes both. "It is not for Roblox" is never a reason for scraps.
  - A side full of marks (a gun's slide, a grip, a till's front) is ONE whole picture, upright, used by the left and the right. Give the right side
    a picture of its own only when there is lettering on it, or it reads backwards. A round edge is rolled out flat, so a pattern runs round it.
  - A light and a detailed version share the same sheet. Never copy the detailed one onto scraps of the light one.
  - A pattern (grip, knurling, leather) belongs in the roughness map first, shiny on dull, with a little relief under it.
  - **The tools refuse anything else.** `f.save()` stops without a hand-laid sheet, and `audit.py` fails a model with more than 40 separate
    patches (`scraps`), whatever made them.
- **Things that look different all over**, and only those (bark, leaves, loose cloth, hair, rock, worn wood): a patch per face with `tools/paintkit.py`, as
  below, and `f.save(uneven='bark')`. A machine, tool, weapon or piece of furniture is never one of them, worn or not.
- **Worn on a body** (glove, clothes, hat, mask, skin): never a patch per face. In this order:
  1. Open the sheet of a character already in the game, with its wire drawn over it. Count the pieces and see where the cuts run. A hand is
     two pieces, back and palm; a sleeve is one; eyes and teeth have no block of their own.
  2. Cut yours the same way: front, back, lining. Cuts run down the sides, where a real one is sewn. Cut the mesh along a straight line first:
     a cut that follows the triangles has teeth, and bits of seam show through.
  3. Lay every piece upright at one scale, lining smaller. Fill round the pieces, so no edge shows from far away.
  4. Paint it calm: one tone, soft folds at the joints, dark in the creases, the sewing. No cells, cracks or blotches, and no straps or buttons
     nobody asked for. A knit or weave is drawn on the flat piece, so it runs on without a break.
  5. `audit.py -- --worn` allows 12 patches at most. Then look at the sheet at full size, before the render and before the user does.

Every map and its rules are in `engines.md`.

- Wear has a cause: dirt in corners (`p.ao`), worn edges (`p.edge`), scuffs near the floor. Too much reads as smudges: white
  furniture suffers most. For new-looking goods keep corner shading only.
- Wood grain runs along each board, so it needs one mask per direction (see `crate_paint.py`). On round edges it blotches:
  fade it out there with `p.n` or the radius.
- Roughness always varies. Metalness is 1 on bare metal only.
- Glass: nearly clear, weak reflection. Too much tint turns it foggy green, too much reflection makes it a mirror.

- Lettering and labels: `u, v, n = p.plane(origin, right, up)` gives a flat panel in space, `p.decal(p.part('Panel') * (n > .9), u, v, size, sheet(size,
  900, draw, dense))` lays a drawn picture on it. `dense` = the part's pixels per stud; `f.more_pixels` raises it.
- Loose goods in a bin (beans, sweets, coins): one block with the pieces painted by nearest point, see the beans in
  `examples/coffee/paint.py` (`beans`), and a few dozen real ones on top.
- Clear tubs vanish in pictures and in the game, so the lid seems to float. Give them corner posts or a rim, and fill them up.

## Lettering: choose the font for the object

Ask what the thing is, who made it and where it stands, and look at the lettering in your photos. Then choose a font of that kind.

| Object | Kind of lettering |
|---|---|
| Appliance, till, electronics, safety label | plain sans, medium or bold |
| Receipt, meter, ticket, serial plate | monospaced or narrow sans |
| Shop sign, vending machine, price tag | heavy or rounded sans, readable from far |
| Cafe, bakery, menu board, gift shop | warm serif, script or hand lettering |
| Old, rich or official: hotel, library, museum | classic serif |
| Crate, garage, army, factory | stencil or condensed bold |
| Toy, arcade, sweets, children | fat, round and playful |
| Horror, abandoned | the normal font for that object, worn by the paint; not a "scary" font |

- `python tools/paintkit.py "TEXT" fonts.png` shows the text in the installed fonts that can write it. Add a word (`"TEXT" fonts.png serif`) to see
  only fonts with that in their name. Look once, choose, then put two or three names in `use_font(..., text="TEXT")` so it also works elsewhere.
- One font per object, at most two (`label(..., name="...")`): one for the name, one for small print. Props of the same shop share theirs.
- Nothing installed suits it? Take the closest and say so. Do not download a font without asking, and do not copy a brand's lettering.

## `audit.py`

| Line | Means | Usual fix |
|---|---|---|
| holes | open edges | a face was deleted, or a mirrored half was not welded on the middle line |
| see-through | a back face is seen first | flipped normals, or a hollow part without its inside faces |
| flicker | two faces in one place | set the smaller one back .01 |
| scraps | an automatic unwrap: hundreds of little patches | lay one sheet by hand, "Painting" above |
| razor | unbevelled outside edge | give it a bevel, or bury the edge in another part |
| glued | level bars meeting at a corner, a T or end to end | rebuild as one mesh with `run`, `slab` or `bar`. `--jointed Wood` only for things really nailed from boards: crate, pallet |
| floating | an island that touches nothing held up | extend it by .02 into its neighbour. `--hang wall` or `ceiling` for mounted things |
| fit | size or slots | `fit.json` = `{"max_size":[6.06,2.11,7.56],"slots":[{"at":[0,-.1,.54],"size":[.95,.95,1.4]}]}`, `at` = middle of the slot's bottom |

`room.py` does the same for a whole room of props, see below.

Lettering needs texture: give lettered parts `more_pixels` 2.6 and plain plastic .3-.55, and shrink the drawn text to the texture's own
pixels per stud first, or it looks jagged. Parts that move (a till, a door) get a group of their own, with nothing else in it.
`view.py --screen Screen=ui.png --floor 1c3350` shows a UI picture on a monitor and the real counter colour.

`view.py` uses one texture set per file, so a prop placed inside a building file renders plain. Render it alone for its textures.

Limits: the audit cannot see that something is ugly, the wrong way round, or that a texture is wrong. Two variants saved on top of
each other fail as flicker: audit them one at a time with `--only`.

## Fitting into the game

- Keep child names, attributes and attachments the code uses. Grep for them first.
- The pivot is the bottom middle **at floor level**. If the old template sat .2 into the floor, move the pivot of the new
  one (Roblox: `PivotOffset`), and test that the lowest visible point is at 0 for every piece. A sunk shelf is easy to miss.
- "Only the lowest point touches" is not enough for buildings: a house can float while its steps stand on the ground. Test
  every wall against the ground below it.
- Decimating a mesh whose faces are split: weld by position first, or it tears.
- One invisible box as the collider; the mesh itself has collide, touch and query off.

## Look at it the way a player does

A model that looks fine in one far picture often falls apart when the player walks up to it.

`view.py -- OUT --close` walks round the prop: 8 sides at eye height, top, underneath, and the front and back in squares from 3 studs,
all on one `close.png`. Read the whole sheet before showing anything. For each square ask: would I know what this is? does any
piece look like a box stuck on? does it float? is an edge raw, a texture smeared or empty? Then do the same in the engine after the swap.

## Props together in a room

```bash
$B -b room.blend -P $T/room.py -- --allow Mop+Bucket      # clash = pushed into each other, loose = touching nothing
```

It catches cups inside one another, a bucket through a clothes rack, bags hanging in the air. Join or parent the
pieces of each prop first. It does not know what is in the way: check by eye that nothing hangs over a door, a switch or a path, that a
door can swing open, and that things lie the way gravity leaves them.

No hand marks on frosted glass, they look generated. Frost is an even milky layer, a little thicker at the edges, hiding
what is inside. Clothes need a double-sided material (Roblox: `DoubleSided` on the part).

## Swapping a remade prop into a finished room

1. Rebuild the old merged piece without the replaced objects. If hidden faces were trimmed, rebuild the **walls** too: the wall behind a removed object has a hole.
2. Export each new piece centred, with a list of its position and size. After loading, compare every size with the list.
3. Delete by the old names, then check for leftovers: a piece that ended up empty is missing from the new export and stays in the game.
4. Roblox: a flat sign or frosted pane that shows plain grey although its picture loads: put the picture in `TextureID` and remove the `SurfaceAppearance`. This fixed it once; the cause is not known.
5. A prop resting at exactly the shelf's height can flicker. Drop the shelf .015.
6. Doors: move the hinge in every script that swings it, pose the door open in edit mode, look from both sides, then shut it.

Bake at most two props at a time (more crashed the graphics driver) and delete the raw bakes after painting; they filled the disk.
