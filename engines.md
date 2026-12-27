# Textures, and getting a model into an engine

## Which preset

`$B -b out/NAME.blend -P $T/export.py -- DIR --preset NAME --colors ... --screen ...` (same colours and screen as for `view.py`)

| Preset | For | Writes |
|---|---|---|
| `roblox` | Roblox Studio | `.fbx` with the maps inside, in studs; colours stay changeable. Read `roblox.md` |
| `unity` | Unity | `.fbx` in metres, BaseColor, Normal (OpenGL), MetallicSmoothness, Occlusion |
| `unreal` | Unreal Engine | `.fbx` in metres, BaseColor, Normal (DirectX), ORM |
| `gltf` | Godot, Blender, three.js, the web, most other tools | one `.glb` with everything inside |

Find out the target before modelling: look at the project's files, or ask. Nothing known? Model first, use `gltf`. The model itself is the
same for all of them, so another preset later costs one command.

Checked so far: Roblox in Studio; the other three by loading the files back into Blender (size, triangles, shading, pictures). Not yet inside
Unity, Unreal or Godot: look at the first import there closely, and tell the user so.

## Size

Model so that a person is **5 units tall**, floor at 0, front to -Y. All numbers in the guides and the checks (bevel .01-.035, gaps) are meant for
that size. The exporter turns units into metres with `--unit`: `.28` by default (Roblox size), **`.35` when people in the game are about
1.75 m tall**. A model drawn bigger or smaller than that, such as `examples/coffee`, gets its own number. Read the size in metres that it prints
and compare it with the real object.

## After the import

- **Unity:** put the pictures next to the `.fbx`. Set the Normal picture's type to Normal map, and switch sRGB off for MetallicSmoothness and
  Occlusion. Put them in the Lit or Standard material by hand. `Glass` needs a transparent material, `Led` and screens an emissive one.
- **Unreal:** import with Nanite or not as the project does. ORM: sRGB off, compression Masks; red to Ambient Occlusion, green to Roughness,
  blue to Metallic. The Normal picture is already DirectX, so do not flip green. `Glass` needs a translucent material, `Led` and screens an emissive one.
- **Godot, web:** drop the `.glb` in. Materials come along.
- **All:** pivot = bottom middle. Every colour group is its own mesh, so lids, tills and doors can move. Colliders are simple boxes you add in the engine.
  To change a colour, run the export again with other `--colors`.

## One-sided faces

Game engines draw only the front of a face. Hollow parts (spout, hopper, box interior) need their inside faces, or the hole looks see-through.
Blender hides this by default; `forge.py` and `view.py` already turn backface culling on.

## Leaves and hair

Groups made with `f.cards` have a picture with holes. They must be shown as **cut-out**, not as see-through glass, or they sort wrongly and flicker.
Every sheet already has its own back, so leave two-sided off.

- **Roblox:** a `SurfaceAppearance` with the picture as ColorMap and AlphaMode `Transparency` on those meshes only. Its Transparency stays 0.
- **Unity:** Lit or Standard material, Alpha Clipping (Cutout) on, threshold .5.
- **Unreal:** blend mode Masked, clip value .5, picture alpha to Opacity Mask.
- **glTF:** already set (alpha mode MASK).

Keep the normals that come with the file. If the engine calculates new ones, every sheet gets its own light and the crown looks like paper scraps.

## The four maps

One UV set, 1024 px for a small prop, 2048 for something people stand in front of. `paintkit.py` writes these, the exporter repacks them.

| Map | Rule |
|---|---|
| Colour (RGBA, sRGB) | **alpha 0 where the paint is**, so the group's colour shows through and can be changed. Alpha 1 only for bare metal, rust, lettering, dark insides. Dirt is partly clear, so it darkens any colour |
| Roughness (grey) | never one flat value. Paint about .46 with small noise, bolts .38, rust and dirt rougher, insides .95 |
| Metalness (grey) | 1 on bare metal (bolts, chips), 0 everywhere else. Painted metal is 0 |
| Normal (OpenGL) | fine orange peel and soft dents; chips sit lower. Keep it weak |

- Noise runs on the model's real 3D position (baked), never on UVs, so it does not break at a seam.
- Draw the height first and make the normal map from it, then let roughness follow the same drawing: joints rougher, worn tops smoother. Three maps
  drawn apart do not line up.
- On anything that repeats, keep large stains weak. One dark blotch per tile becomes a pattern over a whole floor or wall. Look at four by four tiles.
- Different materials need clearly different roughness, or everything looks like the same plastic in another colour.
- Wear has a cause: streaks run down from bolts, chips on exposed edges, dirt in corners and at the foot.
- Repeated parts share one unwrapped copy: more pixels, same texture.
- Make it from scratch or from a licence that allows it.

## Buildings

`snapkit.py` writes the pieces (`kit.blend`), where each goes (`place.json`) and the finished building (`assembled.blend`). Roblox puts the pieces
together with `tools/place.luau`. For other engines run the exporter on `assembled.blend` (whole building) or on `kit.blend` (loose pieces).
