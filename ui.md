# UI that matches the models

The order of work and the design rules fit any engine. Names such as `UIStroke`, `ScreenGui` and `ImageLabel` are Roblox; in other engines use
the nearest thing (9-slice sprite, anchored canvas, outline).

How to design a screen or HUD so it fits the models, and the mistakes worth avoiding.

## Order of work

1. **Look at how the reference games do that screen**, from screenshots. Put them side by side.
2. **Mockup first, as a picture**, at real size for PC, phone and controller: an HTML page rendered headless.
   Use the game's real items in it, not grey boxes.
3. After the yes, build to the mockup's **exact pixels**. A loose version shows at once: tabs that do not
   merge with their page, scaling that is off.
4. Preview in edit mode with made-up data (full lists, long names, large sums), at PC and phone size. No playtest.
5. Hand over with a picture. Remove every temporary GUI.

## Structure

- One ScreenGui per system, **instances authored in StarterGui, not built in code**.
- Pieces carry a `Slot` attribute, repeated pieces live in a `Templates` folder, texts and layouts are a data table. A phone layout
  is a list of overrides on the same instances. A small test that lists missing slots catches a renamed one.
- Look for an existing package first (springs, lists, device, controls). Keybinds go through the one place that defines them.

## Placement

- Roblox: **top left belongs to Roblox itself** (menu, chat, top bar icons). HUD starts below it, on every device.
- A phone gets its own layout with fewer things, not a smaller window. Bottom right is the jump button.
- Same corner, same distance on every screen: one UIScale per group, fitted to the screen, never one per element.
- Hints about what you are doing sit at the right side of the screen; a prompt sits on the thing it acts on, slightly below centre.
- One message, one place. Two stacked cards saying the same thing look like a bug.
- No control whose purpose the player cannot guess.
- Empty is empty: no label where nothing was ever placed, SOLD OUT only where something sold out.

## Drawing

| Rule | Why |
|---|---|
| Art is one 9-slice sheet, white and grey, tinted with `ImageColor3` | one upload serves every colour. Draw it at 2x and set `SliceScale` .5 |
| Nothing but straight lines in the stretching middle of a slice | Dots and ornaments stay in the corners |
| Patterns are a seamless image with `ScaleType.Tile` | Tile is ignored when `ImageRectSize` is set, so a pattern cannot come from a sheet |
| Cut strokes: make room for them | `UIStroke` draws outside its frame and a ScrollingFrame cuts it off: pad the list by the stroke (5 px) and give the scroll bar its own gutter. For icon sheets widen the crop by 3 px |
| Rounded corners do not clip children | inset the child or give it its own `UICorner` |
| Open tab and page are one surface | no line between them, above or below. The open tab's image ends without its bottom border |
| Text | white with a black stroke on anything coloured. Status words keep their own colour and still get the stroke |
| `TextScaled` with a stroke | pad the label, or the outline touches the border. Long names: one line that shrinks, never wraps |
| Patterns stay quiet | checker at transparency .55. Squares and sparkles with no reason look generated |
| Motion | fade and small pop in, quicker out, a visible hold state. Nothing flickers when two things want to show: decide one owner |

## Text and screens on models

- The frame around a price or sign is a 9-slice `ImageLabel` over a Blender-made card, not baked into the texture. Card, holder and
  text are separate, so colour and text can change.
- A SurfaceGui gets `LightInfluence = 0` if it must be readable at night. Its canvas keeps the same proportions as the part's face.
- A `ViewportFrame` inside a SurfaceGui stays empty in Workspace; it works from PlayerGui or StarterGui with `Adornee`.

## Arrows and guides on the floor

A straight beam goes through walls. Use the game's own walking route, chevrons laid from the goal back so they stand still while
the player walks, flat on the floor, yellow with a black outline (the colour needs `ZOffset` about .15 above the outline's 0, or the
black is drawn on top). Reduced motion: lit, not moving.
