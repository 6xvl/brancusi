# Brancusi

**A skill for AI agents that makes clean 3D models in Blender, for any game engine.** One smooth mesh per thing, not boxes glued together.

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

It also makes buildings as a snap-on kit from a floor plan, with joints that do not show, and has rules for whole places: rooms, stations, shops and
vehicles, their doors, floors and textures, and sets of variants that share one template.

Trees, plants and hair come in three looks. You do not need to know any modelling words: it picks the look that fits your game, or asks you
"realistic, cartoon or retro?".

![The same tree realistic, cartoon and retro](examples/tree-looks.jpg)
![The same haircut realistic, cartoon and retro](examples/hair-looks.jpg)
![A decorated Christmas tree, whole and close](examples/christmas-tree.jpg)

| | |
|---|---|
| ![Shop register](examples/register-closeups.jpg) | ![Shelf and glass case](examples/furniture-closeups.jpg) |

## Engines

| Preset | You get |
|---|---|
| `roblox` | FBX in studs with the textures inside, colours stay changeable in Studio |
| `unity` | FBX in metres, with textures packed for Unity |
| `unreal` | FBX in metres, with textures packed for Unreal |
| `gltf` | one GLB file for Godot, Blender, three.js and the web |

The Roblox preset has been used in Studio. The others were checked by loading the files back into Blender, not yet inside those engines.

## Install

You need [Blender](https://www.blender.org) 5 or newer, Python 3 with `numpy` and `pillow`, and an AI agent that can run commands on your computer.

```bash
pip install numpy pillow
git clone https://github.com/6xvl/brancusi
```

Then give it to your agent. It uses the open [Agent Skills](https://agentskills.io) format, so there is no special version per product:

- **Claude Code:** put the `brancusi` folder in `~/.claude/skills/`
- **Other agents with skills** (Codex, Cursor, Gemini CLI, Copilot and more): put it in your agent's skills folder. Many read `.agents/skills/`; check your agent's docs
- **Any other agent or model:** open the folder with it, or say: *Read SKILL.md in the brancusi folder and follow it.* `AGENTS.md` points there too

Put Blender on your PATH, or set the `BLENDER` environment variable to the program file. Then test it:

```bash
python tools/test_tools.py
```

The last line should say that all of them passed.

## Use

```
Use brancusi to make a ramen cooker for Unity
```

In Claude Code you can also type `/brancusi ramen cooker`. Nothing is uploaded anywhere unless you say yes.

## Good to know

- It works best with a model that can see pictures. Others can build and run the checks, but you have to look at the renders for them.
- It needs a way to find photos, such as a browser or web search. Without one it asks you for pictures.
- The agent picks the lettering to suit the object, from the fonts on your computer. The Korean examples need a font with Korean letters.
- It does not make characters, rigs or animations. It does make hair, but hair that stays still.
- Made and tested with Claude Code on Windows. Other agents, Mac and Linux should work but have not been tested.

Your own paths and preferences can go in `local/local.md`. Git ignores that folder.

## Licence

What you make with it is yours. The skill itself is not yours to republish.

- **Yes:** use it, change it for yourself, and publish or sell the models you make, also in games that earn money.
- **No:** republish, share or sell the skill or a changed version of it, under your name or any other.

[LICENSE](LICENSE) is the PolyForm Strict License 1.0.0 with extra permissions for what you make, and it is what counts. Not made or endorsed
by Anthropic, Roblox or Blender.

## Star History

<a href="https://www.star-history.com/?repos=6xvl%2Fbrancusi&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=6xvl/brancusi&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=6xvl/brancusi&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=6xvl/brancusi&type=date&legend=top-left" />
 </picture>
</a>
