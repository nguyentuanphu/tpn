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

## Paused 10 Dec 2026, about 14:35 AEDT (owner's order)

Done (local files under `D:\WorkSpace\meshy\fitted\faceuv-<id>\`, not in the repo):
- kitty, panda, calf, bunny, puppy: bake, eyes (fill, shut and happy moods), build for the near model (`bake\`,
  `creature-<id>-hd-faceuv.glb`) and the light model (`bake-far\`, `creature-<id>-faceuv.glb`). Mood pictures looked
  at full size: near lids clean for all five.
- cow: packed review GLBs and `cow-fitted.blend` copied from `origin/meshy-farm-cloud` to `faceuv-cow\src\`.

Left:
- Pack all five (never ran: the heavy queue had ~25 jobs ahead), then pictures, audit and gate page per pet, then a
  blind review of the gate pictures. Nothing has been seen in the game yet, so no pet is "clean" yet.
- Cow: `cow-fitted.blend` was saved by Blender 4.3 (only 4.2 is here: may lose data); export it to an unpacked GLB,
  then the same steps. It needs the farm branch's game code (cow is in MESHY_CREATURES only there) for its pictures:
  a read-only server of that worktree on its own port. The cow's lids have retract bones and see-through fur lids;
  abuild makes the copies solid.
- Merge `origin/meshy-sol-eyes` when the GPU change lands (none yet at 13:30 AEDT).

Resume (from `D:\WorkSpace\sv-faceuv-animals`):
1. `node tools/meshy/serve.mjs D:/WorkSpace/sv-meshy-pets 8804` (background).
2. `powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\amake.ps1 kitty+panda+calf+bunny+puppy pack+far"`
3. `powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\ashots-run.ps1 kitty+panda+calf+bunny+puppy new+old+audit+gate"`
   (try kitty alone first: ashots.mts, aaudit.py and agate.py have never run).
4. Cow export: `powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\blender.exe' -b 'D:\WorkSpace\meshy\fitted\faceuv-cow\src\cow-fitted.blend' --python 'D:\WorkSpace\sv-faceuv-animals\tools\meshy\faceuv\blend2glb.py'"`
   (writes `cow-fitted.raw.glb` beside it), then add a `cow` row to `animals.json`.

Open faults seen in the pictures (not yet in the game):
- Light models (small pictures): the filled eye shows a slightly lighter, blotchy disc (kitty far); the bunny's far
  picture keeps a lash stub by one eye.
- Near models: a faint soft disc edge round the filled eye (calf, puppy); the panda's black patch is cut straight on
  the nose side where the eye's white met white fur (the lid is the black fur; a fill across two fur colours made grey).
- The bunny's shut lines nearly meet between its close-set eyes.
