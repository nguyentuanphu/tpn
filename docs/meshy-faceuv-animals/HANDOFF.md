# Face UV for animals (branch faceuv-animals)

Cut from `origin/meshy-sol-eyes` (62242012e), worktree `D:\WorkSpace\sv-faceuv-animals`, 10 Dec 2026 AEDT. Extends the
face-UV way of the people (`docs/meshy-sol-eyes/HANDOFF.md`) to the animals fitted by `tools/meshy/fit_animal.py` (pets,
companions, valley animals): clean shut and happy eyes drawn on the head's own surface, no separate lid pieces laid in
front of the face. **No game code changed.** Page server: the pets worktree's game code, read only, port 8804
(`node tools/meshy/serve.mjs D:/WorkSpace/sv-meshy-pets 8804`).

## How it works (tools/meshy/faceuv/a*.py)

1. **abake.py: the frame and the bake** (no eye boxes needed). The head is the corners weighted more than .5 to the
   `head` bone. A cylinder round the head bone's x axis, centred on the middle of the head's z range, ±1.5 rad round
   it, the head's height (0.5-99.5 percentile) along it; snouts face glTF +z. The picture has 2x the body texture's
   texel density (at most 1024 wide). Each texel takes the colour of the outermost head triangle at that point (a
   z-buffer on radius, barycentric copy from the original UVs). Writes `face-bake.png`, `cfg.json`, `band.npz`.
2. **aeyes.py: the eyes, the fill, the moods**, all from the picture, general rules only:
   - pupils: dark (L < .25) round patches with a highlight near them; each patch is first opened (eroded and grown
     back) so a lash line joined to it falls away; the pupil is its largest inscribed disc. The pair is the best
     mirrored pair across the face's middle.
   - the eye's opening is built from the eye's parts, not from "unlike the fur" (the fur round an animal's eye often
     has two colours): the iris (the colour just outside the pupil, its radius the median over 64 rays), the white
     (nearly colourless: saturation under .6 of the fur round the eye and .8 of the light fur near it, .13-.25), joined
     to the iris; in an oval 3.8 x 2.1 pupil radii on its own half of the face; then on light fur the dark outline and
     lashes touching it.
   - the hole is the eye's convex hull, grown, then through the rim (anything within .6 pupil radii unlike the fur
     beyond it), rounded.
   - **fur fill** (`furfill.py`): a smooth layer (the fur's own colour over a few texels, carried across the hole by a
     Laplace fill) plus grain copied patch by patch from the fur beside the eye (image quilting, onion-peel order, 9 px
     patches, at half size, 4000 sources at most, only fur texels; non-fur detail zeroed and the made grain kept within
     the fur's range). About 3-30 s an animal.
   - moods: a shut arc and a happy arc across each eye's box; the lash is dark on light fur, the fur lightened by .38 on
     dark fur (the panda's black patch; the owner's cow fault: a shut eye on black fur vanished).
3. **abuild.py: the mood meshes.** The old lid pieces (`meshy-<id>-shut0/1`, `-joy0/1`) keep their names, materials
   and nodes (so the game's polygon offset and bone scale still work), but their triangles become exact copies of the
   head's own triangles round each eye (positions and normals as the body, every layer, only triangles wholly on the
   head), weighted wholly to `shut<i>` / `joy<i>`, with UVs into a small mood atlas (shut tile above, happy tile below).
4. **ashots.mts / aaudit.py / agate.py**: the pictures through the game's own code (close, device, audit), the audit
   face pass, and the gate page `D:\WorkSpace\meshy\fitted\gate\<id>\index.html`.

## How to run it on a fitted animal (for the animals-fit stream)

The animal must be fitted by `fit_animal.py` (bones `head`, `shut0/1`, `joy0/1`; lid pieces `meshy-<id>-shut0/1`,
`-joy0/1`). Nothing else is needed: no eye boxes, no numbers per animal.

1. Add a row to `tools/meshy/faceuv/animals.json` if the fitted model is not at
   `D:/WorkSpace/meshy/animals/<id>/creature-<id>-hd.glb`: `src` (unpacked near model), `far` (unpacked light model),
   `old`/`oldfar` (today's packed models, for the old-vs-new pictures).
2. Make it (one heavy job; ids joined by +):
   `powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\amake.ps1 <id> all"`
   Output `D:\WorkSpace\meshy\fitted\faceuv-<id>\`: `creature-<id>-hd-faceuv-packed.glb` and
   `creature-<id>-faceuv-packed.glb` (the files to install), `bake\` and `bake-far\` with the pictures.
3. Look at `bake\eyes-found.png` (red = the eye found, green = its outline, blue = the hole) and `bake\moods-sheet.png`
   at full size. `bake\eyes.json` lists warnings.
4. Pictures, audit and gate page (one heavy job; the page server of the game code that draws the animal must run):
   `powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\ashots-run.ps1 <id> new+old+audit+gate"`
   Then open `D:\WorkSpace\meshy\fitted\gate\<id>\index.html`.

## Learned (10 Dec 2026 AEDT)

- Pixel-by-pixel texture synthesis was far too slow in numpy (kitty > 3 min); block quilting at half size: 3-30 s.
- "Unlike the fur" floods ran into a second fur colour (the calf's blaze, the kitty's cream brow fur, the panda's white
  fur by the nose). The eye is found from its own parts instead.
- Copying mid-sized detail made patchy fills (calf); only stroke-sized grain is copied now.
- A sideways iris leaves a wide ring between iris and white (kitty): the convex hull closes it.

(Results per pet and what is left: below, as they come.)
