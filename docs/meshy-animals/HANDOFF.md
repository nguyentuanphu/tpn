# Hand-over: the 26 Meshy animals of 28 Nov 2026 made into game animals (branch animals-fit)

Worktree `D:\WorkSpace\sv-animals-fit`, branch `animals-fit` (from `origin/meshy-animals`). Page server port 8803
(`node tools/meshy/serve.mjs D:/WorkSpace/sv-animals-fit 8803`). Never call Meshy: every raw file is already paid and
downloaded. Heavy work goes through `D:\WorkSpace\meshy\tools\heavy.ps1`, one job at a time; output under
`D:\WorkSpace\meshy\fitted\animals-fit\`. Times AEDT.

## PAUSED 10 Dec 2026, about 3:55 pm AEDT (owner's order): resume here

Nothing was running at the pause; the 18 waiting heavy jobs of this stream were taken out of the queue, the page
server and watchers stopped. Every joints file below already holds the next round's values (committed), so resuming
is only re-queuing. Earlier rounds stay in `<kind>-rN` folders.

- **OK (fitted, looked at in full):** penguin, sheep (r4), pig (r2), platypus, crane, emu (r3), bear (r2), turtle,
  chicken. (Device shots phone/tablet/computer still to take for all of them: `tools\meshy\device_job.ps1`.)
- **Next round written, not run (re-queue):** r092 (r3), buffalo (r2), r091 (r4), r094 (r3, sphinx sleep trial), r090
  (r2), r089 (r2), elephant (r3), koala (r2), peacock (r3), r088 (r2), unicorn (r2), r095 (r2).
- **First fit not run yet:** r093, bull, r096, r100, r098 (joints written from the unicorn's).
- **Raw check not run:** r098 + r099 (rawcheck_job.ps1). r099 douc langur has no joints file yet: it is modelled
  sitting (arms down, tail on the ground); decide upright (joey) or other after its raw sheets.
- **r097 goat:** fitted (798/238 KB) but its sleep is a leap; give it the r094 sleep values if r094 r3 proves right
  (also buffalo, bull).

Resume, one job each, from Git Bash (queue them all; heavy.ps1 runs one at a time):

```
cd /d/WorkSpace/meshy/fitted/animals-fit
for k in r092 buffalo r091 r094 r090 r089 elephant koala peacock r088 unicorn r095 r093 bull r096 r100 r098; do
  (powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\fit_job.ps1 $k quick" > jobs/$k.queue.log 2>&1 &)
done
(powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\rawcheck_job.ps1 r098,r099" > jobs/rawcheck.queue.log 2>&1 &)
```

Then for each finished `<kind>`: `grep -a "near\|far\|failing\|cases over" <kind>/audit/summary.txt`,
`python shot_sheet.py D:/WorkSpace/meshy/fitted/animals-fit/<kind> <kind> hd` (and `far`), look at every sheet and audit
picture at full size, fix the joints file, `mv <kind> <kind>-rN`, re-queue. Open faults per animal are in the rounds
below (r091 crest/wing tear specks are mesh, not texture; r088 may need roll/swim/sleep work as the joey did).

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

Other jobs (same form): `grid_job.ps1 <kind>` (front and side views placed as the fit places them, with a 5 cm grid,
for joints by hand: `grid_views.py` + `grid_draw.py`, which also draws a joints file's points to check them);
`device_job.ps1 <kinds> <tag>` (`device_shots.mts`: the game's own screen on phone 390x844, tablet 820x1180 and
computer 1280x800, the animal in front of the child, near and far model, idle and walk). Light, no queue:
`shot_sheet.py <dir> <kind> hd|far` tiles pet_shots pictures at their own size.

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

Pictures: `D:\WorkSpace\meshy\fitted\animals-fit\<kind>\` (`shots\`, `audit\`, `sheet-<kind>-hd-<n>.png` and
`sheet-<kind>-far-<n>.png` from `tools/meshy/shot_sheet.py`: every shot at its own size, a row per clip). Earlier
rounds are kept as `<kind>-r1` etc. Eyes never close in any of them (`no_face`): that is for the face-UV tool.

- **penguin** (upright, flippers leg0/1): near 416 KB, far 200 KB, quick audit 48 cases, 0 over (stretch worst 280).
  Looked at every hd and far shot: flippers, feet and tail move right, feet on the ground, no holes. Its happy clip
  `flap` is in the model but was not shot (pet_shots did not know valley animals' happy clips: added since).
- **sheep** round 1: near 472 KB, far 243 KB, quick audit 5 of 60 over: the sleep pose folded the short legs into a
  stretched black mass, and the pets' run swung the hind legs out long. Round 2 (`run_legs` 0.6, `jump_legs` 0.55,
  asleep the legs straight out: front -1.4, back 1.2): run and jump right, sleep still stretched (1186) where the
  leg turned 90 degrees met the wool. **Round 3 OK**: asleep the legs only half out (`lie_front` -0.8, `lie_back` 0.7,
  `lie_drop` 0.85); quick audit 0 of 60 over; near 478 KB, far 247 KB; every hd and far sheet looked at
  (`sheep\sheet-sheep-{hd,far}-{0,1,2}.png`). Far model close up: thin brown seam lines on the black face from the
  512 px picture (only drawn far away, so left).
- **pig** round 1: near 428 KB, far 213 KB, 60 of 60 over: tear in every case is the corkscrew tail's open loops
  (all 60 marked pictures looked at; own tear allowance 130 with the reason in pig.json); real faults: the snout's
  underside and the backs of the ears stretched in idle (head joint too high), the sleep pose poked the legs out as
  an X. **Round 2 OK**: 0 of 60 over (tail allowance 130); near 424 KB, far 212 KB; every hd and far sheet looked
  at: snout and mouth clean in idle, sad and sleep; asleep the legs lie half out.
- **r094 dingo** round 1 (`r094-r1`): near 716 KB, far 245 KB, 12 of 60 over: the pets' run swung a front leg up and
  dragged the chest fur over the face (1364), jump curled a hind paw up into a hook, sad stretched the neck's sides,
  asleep it crouched with the hind paws flipped up (that run had the cow's fold). Round 2: none of the pets' moves
  (the game plays `follow` when a model has no `run`), `neck_soft` .07, half-out sleep.
- **platypus OK** (defaults plus the valley lie/run settings): quick audit 0 of 60 over; near 583 KB, far 245 KB; every
  hd and far sheet looked at: the bill opens cleanly, webbed feet on the ground, flat sleep, tail swings.
- **emu** round 1 (`emu-r1`): near 595 KB, far 240 KB, 7 of 48 over. Sleep (1450): the default fold swung the thigh
  forward and left the long shanks pointing down through the ground as spikes (`emu-r1\sheet-emu-hd-1.png`, sleep row).
  Cheer 602 / idle 358: stretch marks where the neck meets the chest feathers and on the lowest belly feathers.
  Walk, follow and flap look right. Round 2: a resting bird's fold (`lie_back` 1.3, `lie_back_knee` -2.6; also set
  for the crane). Round 2 (`emu-r2`) was no better: still spikes and the body hardly dropped; the found knee joint
  is at mid-shank, below the real bend where the leg leaves the feathers (`emu-r2\emu-joints-side.png`). Round 3:
  sleeps standing (no drop, no fold) until the leg joints are placed by hand with `grid_job.ps1`.
- **crane OK** (sleeps standing like the emu): near 434 KB, far 209 KB; 27 of 48 over in round 1, all looked at: every
  tear mark (up to 453) is the strip of background between the two thin legs seen from the front, and the stretch
  marks (458, 506) are on one thin shin mid-stride, normal in the walk and follow sheets; own allowance (tear 460,
  stretch 520, reason in crane.json), set after that run, so no new audit run was needed for it.
- **elephant** round 1 (`elephant-r1`): near 411 KB, far 210 KB, 36 of 60 over. The hanging trunk was partly body
  (stretch up to 1100, a crease across it as the head moved), ear rims split between ear and head (stretch, and a grey
  patch of rim pulled over the pink inside, `elephant-r1\sheet-elephant-hd-0.png`); tears all inside the trunk tip's
  curl. Round 2: `neck_tilt` 2.0, `neck_soft` .07, `ear_amp` 0.
  Round 2 (`elephant-r2`): near 403 KB, far 203 KB; trunk and ear rims right (tears only inside the trunk tip's
  curl, up to 144); left: the big ears reach behind the head weight's back limit (`head_back` .25), so the grey
  back of the ear poked through the pink front at the top rim (`elephant-r2\sheet-elephant-hd-0.png`, idle tq and
  back), and asleep the folded hind legs stretched the thighs (1135). Round 3: `head_back` .45, sleeps standing.
- **emu OK** round 3 (sleeps standing): 4 of 48 over, stretch 331-602 on the feather fringe at the neck's base and
  the lowest belly feathers, normal in the sheets: own allowance stretch 610 (reason in emu.json). Near 595 KB, far
  240 KB. A sitting sleep needs hand-placed leg joints (left).
- **r097 goat** round 1 (`r097-r1`): 0 of 60 over but near 816 KB (limit 800), and asleep the legs stuck out stiffly
  with the hooves out (`r097-r1\sheet-r097-hd-1.png`). Round 2: JPEG 70 for the near picture and the sheep's half-out
  sleep, which is now also set for every four-legged animal not fitted yet. Round 2 (`r097-r2`): sleep right, every
  clip right, but still 816 KB: **Blender 4.2's glTF exporter ignores `export_jpeg_quality`**, so `jpeg`/`jpeg_near`/
  `jpeg_far` in a joints file never took effect (only the cow's own body picture path used them). `fit_animal.py`
  now also passes `export_image_quality` (`JPEG_Q()`), only when the joints file sets one, so no other animal changes.
  Note: cow.json and calf.json set `jpeg` 70, so a refit of those would now really use 70. Round 3 queued.
- **bear** round 1 (`bear-r1`, upright): near 492 KB, far 243 KB, 12 of 60 over: the pets' run and jump swung the
  arms up and flattened forearms and paws into slabs (`bear-r1\sheet-bear-hd-1.png`). Idle, walk, cheer, follow,
  hop, sad, surprised right. Round 2: none of the pets' moves (happy is `hop`). Raw fault: the glasses' arms stick
  out from the sides of the head (already so in `sheets\bear-check.png`, three-quarter).
  **Round 2 OK** (fit): near 483 KB, far 234 KB, 2 of 48 over (walk/follow stretch 349-369: the paw pads brushing
  the apron mid-swing, not visible in the sheets; own allowance 380 with the reason). Every hd sheet looked at: arms
  swing, hop, sad, surprised right; asleep it stands (upright kind). Left: the raw glasses' arms (a Meshy fault).
- **koala** round 1 (`koala-r1`): near 644 KB, far 257 KB; the fluffy ear rims stretched (up to 998) as the ears
  moved, and sad stretched the neck (522). Round 2: `ear_amp` 0, `neck_soft` .07.
- **r092 echidna** round 1 (`r092-r1`): fitted facing backwards (the facing guess took the spiny hump for the head).
  Round 2 (`flip`): facing right, 0 of 60 over, every hd sheet looked at (snout, feet, low sphinx-like sleep right),
  but near 832 KB: the dense spines. Round 3: near picture 768 px.
- **buffalo** round 1 (`buffalo-r1`): near 529 KB, far 231 KB, 3 of 60 over (stretch 311-338), but walk, follow, run,
  jump and sleep bent every hoof into a long flat spike (`buffalo-r1\sheet-buffalo-hd-1.png`): the found knee sat
  just above the hoof (belly x .45) so the knee's blend ran through the hoof itself. New `knee_h` (default .45, so
  no other animal changes); buffalo .65 (mid-shank). Round 2 queued.
- **r091 cockatoo** round 1 (`r091-r1`): near 492 KB, far 237 KB, 13 of 48 over, all tear specks of up to 25 px at a
  wing's edge and between crest feathers (marked pictures looked at, not visible in the game shots). Faults: asleep
  the legs folded up through the belly, claws poking out in front (`r091-r1\sheet-r091-hd-1.png`, sleep row), and
  thin yellow cracks across the black beak in every face shot. Cause of the cracks (`tools/meshy/uv_gutter.py`
  shows a model's gutters in magenta): Meshy padded the beak's UV islands with the neighbouring crest islands'
  yellow. New `tools/meshy/uv_pad.py`, run by make_animal.ps1 between fit and pack only when the joints file sets
  `uv_pad`: every gutter pixel and a 1-pixel ring inside each island takes the nearest inner colour of its own
  island. Round 2: `uv_pad`, sleeps standing. The sheep's far-model face seam lines are likely the same cause
  (its black face islands sit among cream ones at 512 px): sheep round 4 with `uv_pad` only.
- **r094 dingo** round 2 (`r094-r2`): near 707 KB, far 236 KB, 3 of 48 over (sad stretch 404-410 on the cheek fur,
  not visible in the sad face shots); every clip right except sleep: the half-out legs held the long-legged body up
  as if leaping (`r094-r2\sheet-r094-hd-1.png`). Round 3: the puppy's own sphinx values (its base).
- **r091 cockatoo** round 2 (`r091-r2`): sleeps standing, right; the beak cracks stayed with `uv_pad` alone. The raw
  picture's beak islands are clean (gutters pure black), the UVs and normals match the raw model, the mesh is closed
  (5 open edges on the beak of 31k triangles). Two causes left: beak islands that touch crest islands with no gutter
  after the 2048 -> 1024 scale (bilinear sampling at the shared edge texel mixes in yellow), and gltfpack `-vt 10`,
  which rounds UVs to 1/1024 of the atlas, a whole texel. Round 3: `uv_inset` 1 (uv_pad.py shrinks each UV island
  about its centre so the edges move one texel in) and `pack_vt` 12 (make_animal.ps1 reads it from the joints file).
- **r091 cockatoo** round 3 (`r091-r3`): near 481 KB, far 227 KB. The near beak is much better, with one faint light
  line left on its right edge (`r091-r3\sheet-r091-hd-1.png`, sad face). The 13 tear cases are identical in all three
  rounds (tiny specks at the crest roots and on a wing, `r091-r3\audit\r091-far-idle-0.15-none-tear-tq.png`), so they
  come from the mesh, not the texture. Far face patchy at 512 px: light patch by the left eye, broken brow
  (`r091-r3\sheet-r091-far-1.png`). Round 4: `uv_inset` 2, `tex_far` 768.
- **peacock** round 1 (`peacock-r1`): near 702 KB, far 253 KB, 15 of 48 over. Tears (up to 73) are the gaps between
  the thin crest stalks. Real fault: the leg finder took the train, which hangs to the ground, for the legs
  (`peacock-r1\peacock-joints-side.png`: both leg joints in the train, the head joint behind the body), so a
  lifted foot dragged the train and stretched the lower belly (walk/follow 521-589, cheer 668;
  `peacock-r1\sheet-peacock-hd-1.png`, follow side). Round 2: joints by hand (`joints` in peacock.json, read from
  the raw model's peach shins and the neck), new `leg_r` 0.28 (a cap on how far a leg's weights reach).
  Round 2 (`peacock-r2`): near 617 KB, far 225 KB, 5 of 48 over, stretch worst 69; legs step cleanly and the
  train stays put (`peacock-r2\sheet-peacock-hd-1.png`). The 5 tears (up to 126, surprised/cheer/walk) are all at
  the crest's base (`peacock-r2\audit\peacock-near-surprised-0.5-none-tear-front.png`): the outer crest stalks
  were found as ears and the ear perks pulled them off the head. Round 3: `no_ears`.
- **r088 kangaroo** round 1 (`r088-r1`, joey skeleton, upright): near 496 KB, far 260 KB, 97 of 108 over. The claws
  curl down and in against the belly about 9 cm from the paw points, so they stayed with the body and drew out into
  long brown strands whenever the arms rose (`r088-r1\sheet-r088-hd-0.png` beg, `-hd-2.png` jump/roll; stretch up to
  2643). Same fault the joey had on 13 Nov. Walk/follow float up to 208: the joey hop, by design. Round 2: paw points
  at the claw tips (measured from the dark texture's vertices), `arm_r` 0.045, `audit.float` 210 with reason. Note the
  joey itself was left unfinished (62 of 124 over, docs/meshy-pets-20261110/HANDOFF.md), so roll/swim/sleep may need
  their own work.
- **unicorn** round 1 (`unicorn-r1`): near 470 KB, far 250 KB, 6 of 60 over. Sad/cheer/follow stretch 350-430 round
  the forelock (`unicorn-r1\audit\unicorn-near-sad-0.15-none-stretch.png`): the ear weights reach into the mane. Asleep
  the long legs stay up as in a leap and the front hooves draw out (864, `unicorn-r1\sheet-unicorn-hd-1.png`); a thin
  gold hoof sliver in walk/follow/sleep side as on the buffalo. Round 2: `ear_amp` 0, `knee_h` .65, puppy sphinx sleep.
- **r095 duck** round 1 (`r095-r1`): near 547 KB, far 223 KB, 0 of 48 over; near right in every clip, sleeps standing
  (`r095-r1\sheet-r095-hd-1.png`). The far model has small orange flecks on the neck and chest, the bill's colour in
  the UV gutters (`r095-r1\sheet-r095-far-1.png`, face). Round 2: `uv_pad`.
- **chicken** round 1: OK. Near 392 KB, far 202 KB, 0 of 48 over (stretch worst 214); legs step, comb and wattles
  hold, sleeps standing, far model clean (`chicken\sheet-chicken-hd-1.png`, `chicken\sheet-chicken-far-1.png`).
  The flap clip barely moves (a hen's wings are part of the body shell).
- **r097 goat** round 3: near 798 KB, far 238 KB, 0 of 60 over; every clip right except sleep, which I passed too
  quickly in round 2: the half-out legs leave a long-legged body up as if leaping (`r097\sheet-r097-hd-1.png`,
  sleep side), as on the dingo and the buffalo. Waiting on the dingo's round 3 (the puppy's sphinx) before the
  same change for the goat, buffalo, bull, unicorn and pony.
- **sheep** round 4 (`uv_pad`): 0 of 60 over, near 442 KB, far 234 KB, every clip as round 3; the far model's thin
  light face lines are still there (`sheep\sheet-sheep-far-0.png`, face shots): the cockatoo's round 3
  (`uv_inset`, `pack_vt`) decides the next step. The far model is only drawn at a distance.
- **turtle OK** (round 1, half-out sleep from the start): 0 of 60 over (stretch worst 2: the shell is rigid), near
  492 KB, far 238 KB; every hd sheet looked at: faces the right way, flippers and head move in every clip, sad and
  sleep tuck the head, it stands on its flippers.
- **rawcheck_job.ps1** fixed: heavy.ps1 hands `r098,r099` on as an array, so the job looked for
  `remesh\r098 r099.glb` and rendered nothing; now split on commas or spaces. Re-queued.
- **r089 wombat** round 1 (`r089-r1`): faces the right way, 0 of 60 over, every hd sheet looked at (walk, hop, run,
  jump, sad, surprised and a flat sleep right), but near 923 KB. Round 2: near picture 768 px, JPEG 70.
- **r090 kookaburra** round 1 (`r090-r1`): near 569 KB, far 252 KB; fitted facing backwards (face in the back
  shot, `r090-r1\sheet-r090-hd-0.png`) and asleep the legs folded up through the belly. Round 2: `flip`, sleeps
  standing. Every bird not fitted yet (chicken, peacock, r095, r096, r100) now sleeps standing from the start.
