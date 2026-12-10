# Hand-over: the 26 Meshy animals of 28 Nov 2026 made into game animals (branch animals-fit)

Worktree `D:\WorkSpace\sv-animals-fit`, branch `animals-fit` (from `origin/meshy-animals`). Page server port 8803
(`node tools/meshy/serve.mjs D:/WorkSpace/sv-animals-fit 8803`). Never call Meshy: every raw file is already paid and
downloaded. Heavy work goes through `D:\WorkSpace\meshy\tools\heavy.ps1`, one job at a time; output under
`D:\WorkSpace\meshy\fitted\animals-fit\`. Times AEDT.

## The animals

| Group | Ids | Game slot |
|---|---|---|
| Regional (R) | r088 kangaroo, r089 wombat, r090 kookaburra, r091 cockatoo, r092 echidna, r093 quokka, r094 dingo, r095 duck, r096 goose, r097 goat, r100 kingfisher | none yet (no code shape, no `creature-<id>`) |
| Farm (E) | chicken, sheep, pig, buffalo, bull | `creature-<kind>` (Blender model today) |
| Wild (F) | bear, unicorn, koala, emu, platypus, elephant, penguin, turtle, peacock, crane | `creature-<kind>` (Blender model today) |

The game loads `models/world/creature-<kind>.glb` for an animal made by `animalModel(kind)` (js/animals.ts; the symbols of
js/symbols.ts, the farm, films). A kind in `MESHY_CREATURES` (js/creatures.ts) also has `creature-<kind>-hd.glb`, used
within 16 m. Clips are optional: the game plays a clip only if the model has it (`can()` in js/creatures.ts).

What blocks putting them in the game (10 Dec 2026):
- `tests/world-creatures.mts` checks a Meshy kind (one whose `-hd` model is installed) for lid bones `shut0/shut1/joy0`
  that blink and shut asleep. Our fits are `no_face` (for the face-UV tool), so none can be installed on the branch
  before that tool has given them eyes. The new kinds must also join `MESHY` there and `MESHY_CREATURES` in
  js/creatures.ts in the same change. Until then the fitted models stay in `D:\WorkSpace\meshy\fitted\animals-fit\`
  (make_animal.ps1 copies them into the working copy's `models/world` for the shots: never commit those).
- A non-companion animal must keep the code shape's height (12 %) and width and length (30 %). The Meshy bear stands
  upright in an apron; the code shape's bear walks on four legs: its length will not match (owner's choice: change
  the code shape, or accept a standing bear).
- The regional animals have no code shape, no `creature-<id>` slot and no place in the valley yet.

## How to run (one animal = one heavy job)

```
powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\fit_job.ps1 <kind> [quick|full|fit]"
```
`fit_job.ps1` (positional arguments only) runs `make_animal.ps1` (fit_animal.py near + far, gltfpack, install in the
working copy's `models/world`, `pet_shots.mts close`, `audit_pets.mts`; `fit` stops after packing) and logs to
`D:\WorkSpace\meshy\fitted\animals-fit\<kind>\job.log`. Lessons: heavy.ps1 swallows `-flags` and `--` written after
it, and `cmd` started by it answers "Access is denied": start a `.ps1` with `powershell -NoProfile -File` instead.

Raw checks: `tools/meshy/raw_check.py` (GLB opens, triangles, points, pictures; no Blender),
`render_check.py` (Blender, workbench, four views), `check_sheet.py` (reference views above, Meshy below).

### Raw check (10 Dec 2026, 13:00 AEDT)

All 26 open; raw, 30k and 9k files each have three 2048 px pictures and a base-colour texture; 30k files 30.7-31.4k
triangles, 9k files 9.07-9.43k. Every look sheet (`D:\WorkSpace\meshy\fitted\animals-fit\sheets\<id>-check.png`,
reference views above, 30k model below) matches its reference: no broken model. The workbench light makes white and
orange look grey or brown (chicken, ducks, goose, kangaroo, cockatoo): compare colours in the game, not there.
Many points in some 30k files (near-model size risk, see the calf's 24k decimation): r089 65k, r092 60k, r097 56k,
peacock 47k, r093 46k, r094 45k, r095 43k, emu 42.5k, koala 41.7k, platypus 39k.

## Tool changes (fit_animal.py)

- `base` in `animal_joints/<id>.json`: an animal with no code shape takes another kind's skeleton, box and moves.
- Two-legged animals (the spec's birds): leg0/leg1 one each side, no ears (an ear bone that never moves took the cheeks).
  `measures` (belly, back, hip) can be set by hand.
- `no_face`: Meshy's painted face is left as it is, no lid or mouth pieces; the face bones still exist so every clip plays.
  The face-UV tool (another agent) needs exactly this: its notes say separate lid meshes from `face_pieces` block it.
  The finder's eye and nose guess is written to `<out>/<kind>-face.json` for that tool (`found` false when it failed).
- `extra_move_names`: valley animals keep only `run` and `jump` of the pets' own moves; birds none (`[]`).

## State per animal

(filled in below as each is done)
