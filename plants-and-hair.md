# Trees, plants and hair

**You choose the technique, never the user.** Do not ask about cards, meshes or alpha. Look at the game: its models, textures, camera distance.
Still unclear? One question in everyday words, "realistic, cartoon or retro?", with `examples/tree-looks.jpg` or `hair-looks.jpg`.
No answer? Take what fits the rest of the game and say in one plain sentence what you picked.

| The game looks | Tree or plant (`tools/plants.py`) | Hair (`tools/hair.py`) |
|---|---|---|
| realistic, or seen close | real branches with thin leaf sheets: `fir`, `broadleaf`, `strip` | thin strand sheets over a dark cap: `cap`, `cards` |
| cartoon | solid crowns: `clump`, `tiers` | fat pointed locks: `cap`, `locks` |
| retro, or far away | the same solids, few corners, few pixels and `tones` | one low shell: `helmet` |

The functions are building blocks and the examples show one result, not the answer. Take shape, size, colour and amount from photos of the
thing that was asked for, and the budget from the game. Mix looks, or write your own lines for what has no function (braid, palm, vine, beard).

**Both**
- Full from every side, dark inside, lighter at the tips. No bare spots, nothing seen edge-on only, no two pieces the same.
- Never one flat colour and never plain stripes: use a drawn picture, with a roughness map so the shine breaks up (`p.leaves`, `p.strands`,
  `spray`). Keep its colours close together. Flat colour is right only when the whole game is flat.
- The checker cannot see ugly. Look from the front, side, back, above and inside, next to the photos.

**Trees:** the trunk bends, thins upward and flares at the foot. Branches grow the way that species does. Whatever hangs on it hangs from a real branch.

**Hair:** give `Head` the real head mesh. Hair starts at the crown, lies on the skull, then falls. No skin shows through, tips are uneven, the texture
runs along the hair. It does not move: that needs bones. Never copy a character's hair that belongs to someone else.

**Sheets:** `f.cards` makes them, with their own backs and soft light (`hollow=True` if people can look inside). `spray` draws the picture. They are not
in the atlas and not in `--colors`. Show them as cut-out in the engine: "Leaves and hair" in `engines.md`. Checks: `--show NAME:.5` for
decoration that must be seen, `--crisp NAME` for edges that are hard on purpose.
