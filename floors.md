# Floors: carpets, paths, tiled areas and their borders

A floor is seen from standing height all the time, so a cut pattern shows at once. `tools/floor.py` lays one from an outline;
`examples/rug/` is a hall carpet with two doorways (`examples/rug-look.jpg`).

## Detail goes in the pictures, not in the mesh

- The mesh is flat: a field and a border. The example is 30 triangles. No modelled rim, no strip per side.
- Two small pictures that repeat beat one big one: a field tile, and a border strip that only repeats along its length.
- **Normal map:** the rolled edge, raised threads, joints between tiles. **Roughness map:** what makes materials differ. In the example the pile is .93
  and the gold thread .58. One flat grey is a missing map.
- Darken the colour a little toward the outer edge, so a flat piece looks as if it bends down to the floor.
- Draw shapes at three times the size and average down. Drawing them knot by knot gave stair steps that people read as "rough cut".

## One pattern, never cut

| Mistake | Do this |
|---|---|
| Each arm has its own pattern direction or start, so shapes are chopped where arms meet | the field takes its UVs from floor coordinates, over the whole piece |
| Border motifs doubled or sliced at corners | one motif sits exactly on every fold, and the ones between are spread evenly. The motif must look the same mirrored over 45 degrees |
| Half shapes at a doorway | choose the tile from the room: doors 12 apart and a fan 3 wide puts every door on the middle of a fan |
| Pattern stretched to fit | under 2% is not seen on a field, up to 12% on small border motifs. More than that: change the outline |
| A gold line, joint or band between field and border | keep it: it is what makes the last shape look finished instead of cut |

## No gap where it meets something

- Run the piece **under** doors, skirting, counters and walls (.05 is enough at stone, .3 under a door). Stopping in front leaves a strip of bare floor.
- At a doorway the outline turns in along the side of the opening and the edge under the door gets no border (`open` in the plan).
- Measure the opening from the real mesh corners near the floor, not from boxes or colliders: a door surround is narrower at its foot.
- Check **every** end in one go. When one end has a gap, the others usually have it too.

## Height

Two floors at one height tear into big pieces that change as the camera moves. It looks like a broken mesh and is not.
Find the highest **visible** surface there first and lay the piece .07 above it. A ray is not enough: it goes through meshes that cannot be hit
(Roblox `CanQuery` off) and reports the slab underneath.

## Steps

1. Write `plan.json` (all fields are explained at the top of `floor.py`), with everything it meets already measured.
2. `$B -b --python-exit-code 3 -P $T/floor.py -- plan.json OUT`. It refuses arms that are too thin and motifs that stretch too far, and says by how much.
   Use this check instead of `audit.py`, which is for closed models.
3. Paint `field_` and `border_` pictures (`python examples/rug/paint.py OUT/maps`), then add `--look OUT/maps` and look at every corner in `look.png`.
4. After the yes: import, place, and photograph from standing height each doorway from close, each inner and outer corner, every end, and the whole from far.
