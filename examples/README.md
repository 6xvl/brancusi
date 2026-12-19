# Examples

Every `model.py` runs in Blender and takes an output folder; every `paint.py` runs in normal Python on the same folder.

| Example | Shows |
|---|---|
| `crate.py`, `crate_paint.py` | the smallest complete prop: start here. Audit it with `--jointed Wood`, it really is nailed from boards |
| `coffee/` | a whole product made with the recipe in `SKILL.md` (`layout.py`, `model.py`, `paint.py`). Start machines from it |
| `register/` | a Korean shop register with screens, key panel, printer and sliding till. `screens.py` draws the two screens. Audit it with `--jointed Drawer`, the till has loose dividers |
| `door.py` | frame, leaf with a window, knobs: every piece one mesh |
| `shirt.py` | cloth simulation on a hanger |
| `broom.py` | simple retro (PSX) prop |
| `house.json` | a floor plan for `tools/snapkit.py` |
| `shelf/` | a shop shelf and a glass case (`model.py shelf OUT` or `case OUT`, then `paint.py`). Older helpers of its own: read it for construction and numbers |

The `*-closeups.jpg` pictures show what finished means.
