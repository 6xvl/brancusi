# Examples

Every `model.py` runs in Blender and takes an output folder; every `paint.py` runs in normal Python on the same folder.

| Example | Shows |
|---|---|
| `crate.py`, `crate_paint.py` | the smallest complete prop: start here. Audit it with `--jointed Wood`, it really is nailed from boards |
| `coffee/` | a whole product made with the recipe in `SKILL.md` on one hand-laid 1024 sheet: `layout.py` sizes, `atlas.py` the sheet, `lay.py` what goes where, `model.py`, `paint.py`. Start machines from it |
| `register/` | a Korean shop register with screens, key panel, printer and sliding till. `screens.py` draws the two screens. Audit it with `--jointed Drawer`, the till has loose dividers |
| `door.py` | frame, leaf with a window, knobs: every piece one mesh |
| `shirt.py` | cloth simulation on a hanger |
| `broom.py` | simple retro (PSX) prop |
| `rug/` | a hall carpet with two doorways: `plan.json` for `tools/floor.py`, `paint.py OUT` for the two repeating pictures |
| `trees/` | one leafy tree realistic, cartoon or retro: `model.py -- OUT real\|cartoon\|retro`, then `paint.py OUT` |
| `christmas_tree/` | a decorated fir, `real` or `solid`, with baubles, lights and presents. Audit with `--show Red:.5,Gold:.5,Cream:.5`, solid also `--crisp Needles` |
| `hair/` | one haircut realistic, cartoon or retro, on a shop dummy. Audit retro with `--crisp Hair,Head` |
| `house.json` | a floor plan for `tools/snapkit.py` |
| `shelf/` | a shop shelf and a glass case (`model.py shelf OUT` or `case OUT`, then `paint.py`). Older helpers of its own: read it for construction and numbers |

The `*-closeups.jpg` pictures show what finished means.
