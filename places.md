# Whole places: rooms, stations, shops, vehicles inside and out

`SKILL.md` makes one object at a time. This page is what comes before and after that, when the objects have to become one place, or when someone says a
finished place "looks off" or "looks like AI". Walls and joints: `snap-kits.md`. Floors and carpets: `floors.md`. Maps: `engines.md`.

## Why a place looks generated

Name what is wrong before replacing anything, and keep what the user likes.

| What you see | What to do |
|---|---|
| Rectangles pushed together: frames, benches, counters, vehicle sides | remodel from the real thing's profile, one mesh per thing |
| Every surface one flat colour, all equally shiny | colour, roughness and normal per material. Stone, wood, enamel, brass and cloth must differ in shine, not only in colour |
| Detail only near the camera that made it, bare elsewhere | walk the whole route a player takes, both ways |
| Trees, signs or people as flat cards | real volume close by, a lighter version far away |
| Things standing on the ground instead of in it | plinths, kerbs, skirting, feet, a joint where materials change |
| Nothing says which place this is | one large thing you recognise from far: a roof, a sign, a tower, a colour |

## 1. References, then a template

1. Collect pictures of several real places of that kind, and of games that do it well. Look at the pictures, not only at their names.
2. Write down what **all** of them share. That is the template: for a room its floor, base, wall, cornice, ceiling, light, way in and counter, for a
   vehicle its doors, windows, seats, rails, notices and lamps.
3. Write down what makes each **one** different: outline, material, main colour, light, one odd detail. A set of places is one template with a
   different answer per place. Settle the template before modelling the first of them.
4. Sketch or plan all variants side by side. If two could be swapped without anyone noticing, change one.

## 2. A few pieces, used often

- Split the place into pieces that repeat: a bay of wall, a column, a lamp, a bench, a stretch of fence. Place them from a list of positions in a
  file, so the render and the engine read the same list.
- One set of textures for all pieces, at one scale. The same stone on a wall and on a kerb is the same picture at the same size.
- Move what repeats a little (angle, spacing, which windows are lit) so the repeat does not show.
- Things nobody comes near (houses on a hill, a town, trees) keep their outline and lose the rest.

## 3. Shape or picture

Ask whether it changes the **outline** from where the player stands.

| It does: model it | It does not: put it in the maps |
|---|---|
| arches, columns, cornices, roof edges, brackets, railings | joints between stones, boards and tiles |
| window and door openings, with real depth | weave, brushing, grain, worn threads |
| a rounded vehicle side, a seat cushion | rivets, small screws, shallow panel lines |
| the edge of a step or platform | a thin binding, a painted line, small lettering |

More triangles do not repair a flat material. When something looks raw, look at its roughness and normal map first.

## 4. Where two things meet

Most complaints are about a join, not about an object. Go to each one: floor and wall, floor and door, frame and wall, glass and frame, vehicle and
platform, roof and wall.

- One runs under or into the other. Two edges that only touch show a gap or a dark line.
- Measure the opening from the mesh, not from its box: mouldings and plinths make it narrower.
- A pattern or a line that crosses a join goes on, or ends on purpose at a border.
- Found one bad join? Its siblings have it too: fix all of them in the same go.

## 5. Doors, lids and other moving parts

- A leaf needs somewhere to go: a pocket in the wall, or room to swing. Look at it closed, halfway and open, from both sides.
- Behind and beside a moving leaf nothing may lie in the plane it moves in, its glass included. It is clean when shut and flickers while it opens.
- Handles, seals, stripes and windows move with the leaf. Nothing that belongs to the wall does.
- Buttons, lamps and sounds sit where the real ones are. Sound comes from the part that makes it and follows its state (starts, moves, stops), not a timer
  of its own.

## 6. Cameras and people

Before placing pillars, lamps and signs, list every fixed camera with its whole path, and every line people walk. Those are no-build zones.

- Fly each camera path in the finished place, a picture at the start, middle and end. A post that stands well in a plan can cross the frame.
- Frame the main thing from where the player really stands: through the open door, from the seat, from the counter.
- Look at faces in the new light. A pretty wall with black silhouettes in front of it needs another lamp.
- Put the scale figure in every doorway and next to every seat.

## 7. Places that change while the game runs

Several looks for one spot (a stop, a season, a damaged room):

- Same origin, same floor height, same edge where it meets what stays. Only the look is swapped, never the thing the player stands on.
- Swap where nobody can see it: beyond solid fog, behind a closed door, during a black frame. Tie it to **position**, not to a timer, and measure the
  distance from the player to the nearest swapped piece at that moment.
- Load all of them before play starts. Nearby scenery that would cut through a look belongs to the other look and leaves with it.
- Unknown name? Show the plain look, not an empty spot.
- Test the choice over many runs by script: how often each comes up, never the same twice in a row, never swapped in view.

## 8. Before you say it is done

- [ ] list every state first: each door shut, moving and open, each look, day, night and lights out, empty and full, start and ending
- [ ] a picture of each from where the player stands, and every join from close
- [ ] compared with the references next to it, not from memory
- [ ] pieces and triangles counted for the whole place, copies included
- [ ] what was only rendered, only photographed in the editor, or never run is said in the report
