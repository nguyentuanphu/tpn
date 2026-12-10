# Sol's eyes on a clean face UV (branch meshy-sol-eyes)

Prototype of a new way to make shut eyes for the Meshy characters, on one model: Sol (high-detail model `models/sol-hd.glb`).
Cut from `meshy-production-20261107` (9396d9408). Worktree `D:\WorkSpace\sv-meshy-sol-eyes`, server port 8797.

## Why

The old way laid flat "face pieces" (cards) in front of the face, cut from a front photo, and the shader repainted the eyes
under them. Cards never match the curved head at turned views: pale rims, flat patches, inner-corner arcs. See the brief
in the facekit hand-over (`D:\WorkSpace\sv-meshy-facekit\docs\meshy-facekit\HANDOFF.md`).

## The new way

1. **Clean face UV, baked once** (`tools/meshy/soleyes/bake.py`). The front of the head (the face to near the ears, chin
   to hairline) of the skin mesh (`cloth-body` and `skin-tex` primitives, both on Meshy's 2048 atlas) gets one island in a
   cylindrical projection about the head's vertical axis (radius .2 m, +-1.2 rad, y 1.14 to 1.52 m, 1024 x 811 px, about
   2.1 px/mm; Meshy's atlas is about 1 px/mm here). Only the outermost surface is taken (a z-buffer on the radius), and
   only triangles with every corner inside the picture. The colour is copied texel by texel through each triangle's own
   barycentric coordinates from the original UVs: exact, no ray casting, no misses. Output `face-bake.png`: a portrait.
   (Pure numpy in Blender's bundled Python, not a Blender bake: same result, no ray misses, and the game model's
   attributes stay untouched.)
2. **Eye-free skin, made once** (`eyes.py`). Each eye = everything not skin connected to its white (white, iris, pupil,
   lashes, outline), its holes, its pale halo, stray lash flicks and the faint lid crease above it. The hole is rounded off
   (a ragged hole showed as a ragged pale shape), filled by a coarse-to-fine Laplace fill from the skin round it, plus the
   skin's measured grain, and faded into the painted skin over the hole's outer part. Output `face-noeyes.png`.
   LaMa was not used: there is no pyenv on this PC, and torch is a multi-GB install (the owner wants the PC light);
   the Laplace fill already gives clean closed-eye skin on this painted face.
3. **Moods drawn on that picture** (`eyes.py`, `mood-<k>.png`):
   - smile, sad, surprised (o): the eyes as painted;
   - lookL, lookR: inside the eye's opening (white and iris inside the painted outline, filled row and column) the iris
     slides by .16 of the eye's width, the rest takes the white's own shade per row;
   - blink: lash arc U (as the old pieces: y .62, bend .16), happy and excited: ^ (y .70, bend -.32), on the eye-free skin;
     dark brown (.20, .11, .07), 4.1 mm half-width like the old pieces;
   - half: the upper lid (eye-free skin) down to the middle of the opening, its edge a lash line.
   - mouths: unchanged, still the old pieces (their eye part made see-through, `old-pieces-mouth.png`).
4. **Game model** (`build.py`, then `pack.ps1`). The baked triangles leave the body and become one mesh per mood
   (`sol-face-<mood>`, material `face-<mood>`), all sharing the same corners (position, normal, skin mark colour, joints,
   weights) and each with its own UVs into one 2048 mood atlas (3 x 3 tiles of 682, 8 px gutters, jpg). js/friend-model.ts
   already shows the meshes whose material is `face-<mood>` for the mood, so **no game code changed**. The materials carry
   `skin_mark` (so they get the same skinTint shader as the body, drawn exactly like it) and no `skin_ref` / `own_face`.
   The old eye pieces (smile, blink, half, happy, lookL, lookR) are removed; surprised, sad, excited keep their mouths.
   **The flag**: the body materials lose `eye_boxes` (and get `face_uv: "soleyes"`): the shader's old eye repaint
   (skinTint, uEyeA/uEyeB, uShut) then never fires on this model. Every other model keeps its eye_boxes, its pieces and
   the old path.

## Commands (every heavy job through heavy.ps1)

```
PY='C:\Users\nguye\tools\blender-4.2.23-windows-x64\4.2\python\bin\python.exe'
SRC='D:\WorkSpace\meshy\fitted\sol-own\sol-dressed-hd.glb'   # the dressed, unpacked HD model behind models/sol-hd.glb
D='D:\WorkSpace\meshy\fitted\soleyes-bake'
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' '$PY' 'tools\meshy\soleyes\bake.py' '$SRC' '$D'"
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' '$PY' 'tools\meshy\soleyes\eyes.py' '$D'"
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' '$PY' 'tools\meshy\soleyes\build.py' '$SRC' '$D' '$D\sol-hd-faceuv.glb'"
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\soleyes\pack.ps1 '$D\sol-hd-faceuv.glb' '$D\sol-hd-faceuv-packed.glb'"
copy $D\sol-hd-faceuv-packed.glb models\sol-hd.glb
node tools/build.mts                       # the .js beside each .ts (never committed)
node tools/meshy/serve.mjs D:\WorkSpace\sv-meshy-sol-eyes 8797    (background)
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\soleyes\shots.ps1 D:\WorkSpace\meshy\fitted\soleyes-shots-new new both"
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\soleyes\shots.ps1 D:\WorkSpace\meshy\fitted\soleyes-shots-old old both"
$PY tools\meshy\soleyes\sheets.py D:\WorkSpace\meshy\fitted\soleyes-shots-old D:\WorkSpace\meshy\fitted\soleyes-shots-new D:\WorkSpace\meshy\fitted\soleyes-sheets
```

`shots.mts`: `old` answers `models/sol-hd.glb` with the production model (`OLD_GLB`, default
`D:\WorkSpace\meshy\fitted\sol-own\sol-dressed-hd-packed.glb`), same game code. `device`: the game's own camera on a
phone 390x844, tablet 820x1180, computer 1280x800 (the sizes of tests/festival-models.mts), Sol where the child stands,
turned to the camera by yaw 0, +-.4, +-.7, every mood; the head cut out at its real pixels. `close`: 1024 px head
close-ups, every mood, yaw -1.2 .. 1.2.

## Traps

- heavy.ps1 takes PowerShell's common parameters: any `-i`, `-o`, `-Out` after it is ambiguous or swallowed. Call scripts
  with positional arguments only (that is why `pack.ps1` and `shots.ps1` exist).
- A new worktree has no `tests/node_modules` and no built `.js`: a junction to `sv-meshy-prod\tests\node_modules` (not
  committed) and `node tools/build.mts`. build.mts touches `content/management-catalogue.json`: never commit it.
- Bash heredocs with long Python lines were cut short once (the rest of the command went into the file): check the tail.
- In game, at the play camera (about 9 to 11 m), Sol's head is only 17 px (phone) to 22 px (tablet) tall.
- A triangle with a corner outside the face picture would look into the next mood tile: bake.py keeps only triangles
  wholly inside.

- Meshy's surface is doubled and folded round the eyes. Body triangles under or beside the face's own surface there
  kept the painted open eye and showed past it at turned views (dark ticks, pale flecks, arcs). Dropping them left holes
  (a dark ring round the open eye at three-quarters). build.py now gives each such triangle in the eye holes (grown 24 px;
  163 on Sol) a 32 px cell of its own in a strip under the face picture: its original colour, replaced by the mood
  picture's colour at its projected place where the mood changed it (and the whole hole on blink, happy, excited).
- OpenImageIO reads PNG premultiplied: the see-through texels' skin colour became black, and the old mouth pieces got a
  grey patch round them far away. `img.load_ua` / `save_ua` keep the stored colours.
- The facekit auditor hides every `face-` material to see the body under the pieces; here that hides the face itself, and
  its name-tag background counts as "eyes". Its eyes, lid, stray and mouth counts are not meaningful on this model
  without a change to the auditor (reference = the smile mood, not the hidden pieces). `patch` and `vlid` still read.
- `make.ps1` runs bake, eyes, build, pack and installs `models/sol-hd.glb` in one heavy job.

## Results (15 Nov 2026 AEDT)

- Sheets, old Sol above or left, new Sol below or right, same moods and views: `D:\WorkSpace\meshyitted\soleyes-sheets`
  (`close-<mood>.png`: 1024 px close-ups at yaw -1.2 .. 1.2; `close-all.jpg`; `game-phone|tablet|computer.png`: the head at
  the game's own camera, about 11.4 m, 16 to 22 px tall on screen, enlarged). Single pictures: `soleyes-shots-old`,
  `soleyes-shots-final`. The baked pictures: `soleyes-bake` (`face-bake.png`, `face-noeyes.png`, `moods-sheet.png`,
  `mood-atlas.jpg`).
- Shut moods (blink, happy, excited, half): no flat patch, no pale rim, no inner-corner arc, no tick, at any yaw from
  -1.2 to 1.2, close up and at the game distance. A soft lighter lid tone stays where the eye was (Meshy's own painted
  socket shading), with no edge.
- Model size: sol-hd.glb 1651 KB -> about 2540 KB (the 2048 mood atlas jpg, about 600 KB, and 9 face meshes).
- No game code changed; `node tools/build.mts --check` clean apart from .gitignore upkeep.

## Remaining faults

- lookL / lookR: on the right eye the painted pale rim at the open inner corner stays beside the new even white, and a
  faint arc of the old iris rim can show at the iris's lower edge. Close up only.
- half: the lid line runs from corner to corner of the painted outline; a little long at the outer corner.
- The lash arcs draw near black in the game's light (as the old pieces did).
- The light model `models/sol.glb` (far away, other children) is unchanged: old pieces. make.ps1 takes the light dressed
  model as `Src` and `Model = sol`, but the atlas size (2048) should be made smaller for it first (T_ in build.py).
- Mouth moods still use the old floating pieces (unchanged).
- Skin tones (MESHY_TONES, hidden now): the face meshes use the same skinTint shader and skin mark as the body, but the
  lash strokes and eye whites on them were not checked under a dark tone.

## To apply to all humans and to animals

- Humans (Finn, Clara, Lumi, villagers): run make.ps1 on each dressed HD model. Per model: the head axis (ZC, x 0), the
  y range and radius in bake.py's CFG (now Sol's numbers; derive them from the head bone and the eye_boxes); the eye
  finder's thresholds in eyes.py (white V > .82, S < .22; skin distance .10) on darker skins and on Clara's dark irises;
  fringes over the eyes (Finn, Lumi): hair in the eye hole must stay hair (mask by the skin mark's hair bit before filling).
  Then move the step into the pipeline after dress_own.ps1 (it works on the dressed, unpacked GLB), and teach the auditor
  the new layout.
- Animals: the same bake works on any head (it needs only the mesh, its UVs and its picture). Fur needs a texture-aware
  fill (the Laplace fill is smooth: fine for painted skin, flat on fur): copy fur from beside the eye (patch-based) or
  LaMa on a machine with torch. Kitty's separate lid mesh (fit_animal.py face_pieces) would go, as Sol's eye pieces did.

## The general tool (second agent, 15 Nov 2026 evening AEDT): steps 1 to 4 of the coordinator's order

Everything above describes the Sol prototype and still holds for how the face is made. `tools/meshy/soleyes` is now
`tools/meshy/faceuv` and takes any model id. No game code changed. Nothing is installed into `models/` by the tool: the
pictures answer the model's URL with the old or the new file. (`models/sol-hd.glb` on this branch is still the prototype's.)

### Commands (each is ONE heavy job)

```
H="powershell -NoProfile -Command \"& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\..."
make.ps1  <id> [steps]        bake, eyes, build, pack, shots (old and new), sheets, report   (about 12 min a model)
batch.ps1 <id,id,...> [steps] make.ps1 for several models in one job; log in fitted/faceuv-<id>/make.log
gate.ps1  <id,id,...> [steps] steps make,audit,page (default audit,page): the auditor on friends (old, new), then the page
```

- Output: `D:\WorkSpace\meshy\fitted\faceuv-<id>\` (`bake\` pictures, `shots-old\`, `shots-new\`, `sheets\`,
  `<model>-faceuv[-packed].glb`, `model.json`, `report.json`, `audit-old\`, `audit-new\`).
- Gate pages: `D:\WorkSpace\meshy\fitted\gate\<id>\index.html` (plain HTML, relative pictures in `img\`, about 11 MB a model).
- `models.json`: one row per model (source, old model, game file name, kind, the page server that draws it, per-model
  numbers with their reason). An id not listed is looked up in the usual places (`model.py`).
- Page servers: this worktree 8797 (friends). Villagers are drawn by the villagers worktree's server (8793, was already
  running), regional villagers by a read-only server on the regional worktree, port 8794, started by this agent:
  `node tools/meshy/serve.mjs D:\WorkSpace\sv-meshy-regional 8794`. Reason: this branch's game code cannot wear a Meshy
  villager at all, old model or new (`dress()` without garments in js/friend-model.ts); their branches' code can.

### What is derived from the model (no hand tuning; no model has a per-model number)

- **Frame (bake.py)**: axis = the head bone's x and z; eye height = the middle of the body materials' `eye_boxes`; head
  size = the median radius of the outward surface at eye height, s = radius / .15 (Sol's); R = .2 s, y from the eyes'
  middle - .21 s (never below the head bone) to + .17 s. The eye box's height is NOT a usable size (Lumi's is 1.7 x Sol's,
  Mai's .8 x). Every face comes out laid alike (eyes and mouth at about the same pixels), so eyes.py's pixel sizes hold
  for all, times W / 1024. W = 1024 for a 2048 atlas (friends), 512 for 1024 (villagers); the mood atlas is 2 W.
- A triangle joins the face only if 90% of its texels are the outermost surface (at 50%, a braid's triangle half behind
  r045's fur collar came in and showed the collar's white).
- Beside the colour, bake.py bakes the skin mark (`face-mark.png`) and each texel's model x (`band.npz` xm).
- **Eye finder (eyes.py)**: inside each eye_box (through the model-x picture); skin = the median colour beside it; every
  test is relative to that skin (white: saturation under half the skin's and brightness over .75 of it; dark: under .45;
  not skin: .10 from it, or under .72 of its brightness). The eye is the not-skin patch with the most white, grown through
  what is not skin, never beyond its eye_box.
- **Hair stays hair**: hair = the mark's hair (red 0), the mark's mixed border triangles by colour, and (Finn) whatever
  hangs together with the mark's hair or comes down from above the eye_box, above the eye's middle and more than 16 px
  from the box round the eye's white (widened by .6 of its height at each end: an iris at the eye's corner). Hair is never
  in the hole and never a source of the fill; nothing dark beside the hole is a source either (Mai). The surface under a
  lock (build.py's under-layer cells) takes `face-underskin.png`, the skin as it would be without the lock.
- **Old mouth pieces**: each piece's rows above the eye_box's lower edge are made see-through (found through the piece's
  own corners), not a fixed .635 of a tile.
- WebP models (villagers) get their mood atlas and mouth pieces as WebP (Mai's atlas 93 KB against 239 as JPEG); packed
  with gltfpack 0.24.0 as fit_person.ps1 does.
- **report.json**: sizes, the frame, eyes found, per-eye numbers, shots count, warnings ("eye not found", "hair over eye",
  "almost no eye white", "the eye patch is very large", "iris not found", villager over 500 KB, shots missing).

### The auditor (tools/meshy/faceuv/audit.mts)

A copy of sv-meshy-facekit's `tools/meshy/audit.mts` (277acf619) taught the layout: a face-UV mesh (`<id>-face-<mood>`)
is part of the head wherever the body alone is drawn (it was hidden with the pieces, which hid the whole face); as a
mood's picture it is read like a piece. `AUDIT_ROUTE="sol-hd=<glb>"` answers a model's URL with a file. Friends only (it
builds friends with outfits): there is no villager pass. On a face-UV model `eyes`, `lid`, `patch`, `vlid` mean what they
say; `face` is always 0; `mouth` and `stray` on sad, surprised, excited judge the old mouth piece.
(`tools/meshy/audit-facekit.mts`, the unpatched local copy, is not committed and no longer used.)

### Traps found

- Git Bash heredocs lose backslashes and choke on some quotes: write PowerShell and edit scripts with the Write tool.
- The scratchpad may hold another session's `bisect.py`: keep Python scripts in a folder of their own.
- `"$i: text"` in PowerShell is a parse error (`${i}:`).
- A full model takes about 12 minutes of heavy job, mostly the device shots (three turns now, not five).
- Gaps in the island (a lock folded over itself) part a lock in two: floods through hair pass over them.
- An open inner eye corner (no outline) lets any flood from the white run round the outside of the outline: the eye's
  protected core is the box round its large white patches, not a flood.

### Hairline fix (coordinator's review of the first run, 15 Nov 2026 evening AEDT)

The first full run's Mai had new faults at her right hairline: jagged black hair triangles cut into the forehead, and a
dark smudge by the temple beside the shut eye; her beauty mark under the eye was wiped. Fixed in the general rule:
- **bake.py**: a triangle of hair or hat (any corner with the skin mark's red under .5), or one across the hairline, never
  joins the face: it stays on the body with its own picture, drawn as before. It still counts in the z-buffer. A face
  triangle paints only the texels where it is itself the outermost surface (it had painted over a neighbour in front).
  The hair triangles' median colour goes to `cfg.json` (`hair_colour`) for eyes.py.
- **eyes.py**: the lid's fill (`face-underskin.png`) takes skin only: hair, the mark's hair, anything dark and everything
  beyond the island are never a source, anywhere (limited to 30 or 90 px round the hole, the black beyond Mai's hairline
  still darkened her lid). Hair seeds also come from beyond the island. A small round dark mark below the eye's middle,
  not touching the eye (a mole, a beauty mark), is kept as painted.
- A run is stopped partway: check `faceuv-<id>/bake/cfg.json` and `report.json` times; rerun with batch.ps1. The regional
  page server (8794) does not survive a restart of the session: start it again before shooting r045.
- Second round of the same fix (the first broke Sol and Lumi): Sol's painted lash bits at the inner corners and his
  outer-corner lash flicks are hair in the fit's mark (the fit marks a ring round each painted eye as hair, joined to his
  real hair), and Lumi's lash flick was kept by a "beauty mark" rule. So now: inside the eye_boxes every triangle may
  join the face; there, a texel is hair only if it has the hair's own colour (within .2 of `hair_colour`) AND hangs
  together with hair outside the box. Finn's black lock and Mai's black temple hair pass; Sol's lash bits do not. The
  beauty-mark rule is gone (no model has a painted mole: the dark dot under the old Mai's shut eye was a speck the old lid
  piece left). Hair triangles under the eyes get under-layer cells again (as in the prototype). Any dark texel in the
  hole takes the fill fully.
- Trap (cost a round): a `# comment` appended after a closing bracket in the middle of a Python expression swallowed the
  rest of the line; bake.py failed and the next shots silently used the old model. After an edit, `ast.parse` the file,
  and check `make.log` for "failed" before looking at pictures.
- `try.ps1 <id,...>`: close-ups of the new model only (faceuv-<id>\shots-try), one heavy job, for quick looks while tuning.

## Villagers (branch faceuv-villagers, worktree D:\WorkSpace\sv-faceuv-villagers, 10 Dec 2026 AEDT)

The eleven named villagers (mai, ba, teo, ti, bong, su, jack, mit, bom, ruby, lan), from `fitted\<id>\<id>-mid.glb`, drawn
by the villagers worktree's page server (8793, read only: `node tools/meshy/serve.mjs D:\WorkSpace\sv-meshy-villagers 8793`).
`model.py` now gives every villager not listed in models.json that server.

### Commands

```
vgate.ps1 <id,...> [make steps] [gate steps]   make.ps1 then gate.ps1 (auditor old and new, then the page), ONE heavy job
                                              (about 25 minutes a villager; one or two a job)
make.ps1 <id> bake,eyes,build,pack,shotsnew,sheets,report    after a change to the face: the old model's shots stay
```

### The auditor's villager pass (`audit.mts`, token `villager`)

`audit.ps1 <out> <id> <model=glb> poses:face,pics,kitviews,villager <server>` (gate.ps1 does this for kind villager). The
villager wears its model as in the valley (`wearVillagerModel`, as shots.mts), is then taken out of the valley's care (no
idle turns, no swap back, no far still copy), put where a friend is put, and gets the friends' fixed pose (idle, seed 0,
t 1), light (.42) and nine views. The camera is framed by the head's own size (head bone to the model's top, as Sol's .52 m
head 1.24 m away), so the pixel limits mean what they mean on friends. The body passes (outfits, tones) do not run.
Every other name label in the valley is hidden (a label behind Mai, drawn over everything, was counted as eye white).

### Size: the `eyes` layout (build.py; villagers' default, `layout` in models.json or `FACEUV_LAYOUT`)

Mai's first face-UV model was 543 KB against 424: the 1024 atlas (66 KB) and nine copies of the face's 615 corners (gltfpack
gives every mesh its own vertex streams, about 50 KB). Now:
- only the face triangles touching what a mood changes (every mood picture against the baked face, the eye holes grown for
  the under-layer cells, a 16 px margin at 1024) leave the body; the rest of the face stays on the body as Meshy painted it
  (Mai: 110 of 405 triangles);
- the mood pictures are cut to that region and moods with the same picture share one tile (smile = sad = surprised: the
  eyes as painted; happy = excited): 6 tiles, Mai's atlas 43 KB;
- the six removed old eye pieces were only taken out of the scene: gltfpack -kn kept their nodes and meshes in the file.
  Their nodes lose mesh and skin now, and their part of the old pieces' picture is one flat colour (only outside the kept
  mouth pieces' rectangles: flattening see-through texels inside a kept piece drew a grey ring round the sad mouth).
- Mai: 424 KB today, 430 KB with the face UV.

### Faults found and fixed in the general rules

- Glances (eyes.py `look`): Mai's iris is larger than the dark disc found and runs into her outline on one side; moving the
  disc left its outer ring behind, a white crescent between two irises. Now the whole inside of the eye (within the painted
  outline, less the outline's own thickness above and below, measured per column where there is white and carried across
  the iris) turns to the white's shade of each row, and the painted iris's circle (fitted to the points where the white
  meets it, its middle at the dark disc's height) is drawn on it, moved.
- Thin hair strands in the eye area (under 8 px across at 1024) go with the eye: Mai's lash flick touches her black hair
  and stayed as dark scratches beside the shut eye.
- A grey ring round Mai's sad, O and excited mouths (the three old mouth pieces kept): OpenImageIO reads a WebP with alpha
  premultiplied whatever it is told, so the pieces' soft edges came back dark. `img.py` load_ua/save_ua now send a WebP
  through ffmpeg's libwebp (a PNG in between; `FFMPEG` env or the copy in C:\Users\nguye\tools\ffmpeg).

### PAUSED 10 Dec 2026, 4:00 pm AEDT (owner's order): resume here

- Done: the auditor's villager pass works (Mai, old and new, 81 cases each); the eyes layout (Mai 428 KB packed, was 543,
  old model 424); glances, thin strands, label hiding, WebP alpha fix. Mai's gate page
  D:\WorkSpace\meshy\fitted\gate\mai\index.html was made BEFORE the WebP fix (it still shows the grey ring round the sad,
  O and excited mouths).
- Left: Mai rebuild (the ring), then all 10 others never made: ba, teo, ti, bong, su, jack, mit, bom, ruby, lan. Then
  look at every gate picture at full size, a blind second look (subagent given only the pictures), and per villager sizes.
- Resume (page server first: `node tools/meshy/serve.mjs D:\WorkSpace\sv-meshy-villagers 8793`, read only), each line ONE
  heavy job, from D:\WorkSpace\sv-faceuv-villagers:
  ```
  powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\vgate.ps1 mai 'build,pack,shotsnew,sheets,report' 'audit,page'"
  powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\vgate.ps1 'ba,teo' 'all' 'audit,page'"
  ... then 'ti,bong', 'su,jack', 'mit,bom', 'ruby,lan' the same way
  ```
- Open faults on Mai (new model): half mood leaves a white wedge under the lid line at the outer corner and a few dark
  strokes of the painted lash flick above it (hair kept as painted: eyes.json warns 4%); the auditor's patch counts on
  half went up against the old model (half/-0.4 346 against 66). Stray at yaw .7 is her long hair beside the far eye (the
  old model has it too). Mit (old 486 KB) is the one most likely to pass 500 KB: if so set `scale` .8 in models.json.
- Merge `origin/meshy-sol-eyes` when the GPU agent pushes (nothing new at the pause).

### Traps

- In the heavy queue command, quote every comma list in single quotes (`vgate.ps1 'ba,teo' 'all' 'audit,page'`): inside
  `-Command` an unquoted a,b,c is an array and arrives as three arguments (Mai's first rerun ran only `bake`).
- The heavy queue is not first come first served: a job queued later can run first.
- The auditor's pixel limits are the friends'. On villagers the OLD model already fails many cases (Mai's old model: 42 of
  81, long black hair beside the far eye counted as stray, the painted lash flick as patch); read a villager's numbers
  against its old model's, case by case, and look at every flagged picture.

## Next (after this run)

1. **GPU rendering for shots and audits (coordinator, 15 Nov 2026, the owner saw headless_shell.exe at 66% CPU).**
   shots.mts, audit.mts and game_shots.mts launch Chromium with `--use-angle=swiftshader --enable-unsafe-swiftshader`:
   software WebGL, every frame on the CPU. Try hardware rendering: launch args `--use-angle=d3d11` (or `--use-gl=angle`
   without swiftshader) and `headless: 'new'` / channel chromium. Prove it before switching: render the same pictures
   both ways (one model's close and device shots, one audit) and compare pixel differences (a per-picture max and mean,
   and a diff picture); the auditor's counts must not move beyond their usual run-to-run swing. Do not switch mid-proof.
2. Sol's leftovers (step 5 of the coordinator's order, not started): lookL/lookR inner-corner rim; half lid length; the
   light model `sol.glb` with a smaller atlas (`FACEUV_ATLAS`); a lash colour that is not near black in game light
   (`eyes.lash` in models.json, per model, or the default); mouth moods on the same face UV (then the last three old pieces
   go); a check under the darkest skin tone; the size (+900 KB on friends, villagers over 500 KB: Mai 543, r045 745 KB).
3. Glances on small eyes: r045's lookR at yaw .7 shows a squared-off white at the near eye's outer corner.
4. Villagers have no auditor pass (the auditor builds friends): a villager face pass is needed before villagers can be gated
   by numbers.
5. Animals: the bake works on any head with a skin mark; blocked by (a) fur needs a texture-aware fill, not the smooth
   Laplace fill; (b) animals have no `eye_boxes` (the finder and the frame start from them) and no hair/skin mark of this
   kind; (c) Kitty's separate lid mesh (fit_animal.py face_pieces); (d) no auditor face pass for animals.
