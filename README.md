# Brancusi

**A Claude Code skill that makes clean 3D models in Blender for Roblox.** One smooth mesh per thing, not boxes glued together.

![A coffee machine made with this skill](examples/coffee-closeups.jpg)

Named after Constantin Brâncuși, the sculptor known for smooth, simple shapes.

## What it does

Ask for a model and it works like a careful modeller:

1. finds photos of the real object
2. writes down the sizes and what every photo has in common
3. models it in Blender with scripts, one mesh per real thing
4. runs a pass or fail check for holes, flicker, floating parts, raw edges and glued boxes
5. paints colour, roughness, metal and normal maps, with sharp lettering
6. looks at it from all sides, close up, and fixes what it finds before showing you

It also makes buildings as a snap-on kit from a floor plan, with joints that do not show.

| | |
|---|---|
| ![Shop register](examples/register-closeups.jpg) | ![Shelf and glass case](examples/furniture-closeups.jpg) |

## Install

You need [Claude Code](https://code.claude.com), [Blender](https://www.blender.org) 5 or newer, and Python 3 with `numpy` and `pillow`.

Copy this folder into your skills folder and keep the name `brancusi`:

- Windows: `%USERPROFILE%\.claude\skills\brancusi`
- Mac and Linux: `~/.claude/skills/brancusi`

```bash
pip install numpy pillow
```

Put Blender on your PATH, or set the `BLENDER` environment variable to the program file. Then test it:

```bash
python tools/test_tools.py
```

It should end with `24 of 24 passed`.

## Use

```
/brancusi ramen cooker
```

Or just ask for a model. Nothing is uploaded to Roblox unless you say yes.

## Good to know

- It needs a way to see photos, such as a browser tool. Without one it asks you for pictures.
- Lettering uses a font from your computer. Set `BRANCUSI_FONT` to a font file to choose another. The examples need one with Korean letters.
- Putting models into Studio needs a Roblox Studio tool for Claude, or you can import the FBX by hand.
- It does not make characters, rigs or animations.
- Tested on Windows with Blender 5. Mac and Linux have not been tested.

Your own paths and preferences can go in `local/local.md`. Git ignores that folder.

## Licence

Free for personal, non-commercial use under the [PolyForm Strict License 1.0.0](LICENSE). In short:

- You may download it and use it yourself, for hobby projects and learning.
- You may not republish it, share copies, sell it, or release changed versions.
- You may not use it for commercial work. Ask first if you want to.

The LICENSE file is what counts. Not made or endorsed by Anthropic, Roblox or Blender.
