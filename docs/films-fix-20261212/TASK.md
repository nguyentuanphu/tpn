# Blender films: fix the pictures, drop the four friends, make them lighter (task for later)

Written 12 Dec 2026 AEDT by Release, from the owner's words in chat. Waiting: the owner will say when to start.

## What the owner asked

1. **Lighter films, 540p.** Owner chose the 540p version (12 Dec 2026 AEDT) after comparing four versions of Tấm Cám:

   | Version | Size |
   |---|---|
   | 720p as now (x264, CRF 30) | 3.58 MB |
   | 720p, CRF 34 | 1.92 MB |
   | **540p (960x540), CRF 30 (chosen)** | **1.78 MB** |
   | 540p, CRF 33 | 1.35 MB |

   All 38 films are now 94.5 MB together (2.5 MB average, 4.7 MB the largest). 540p should halve that.

   Make the new videos from the Blender pictures, not by squeezing the existing mp4 files again: re-encoding an mp4 loses a little more each time. In `tools/blender/make-film.py`, change `W, H` to 960x540 and keep CRF 30. Each film gets a new version (`-v2.mp4`) and its new `bytes` in `js/content/blenderfilms.ts`, so devices that kept the old film fetch the new one.

2. **Remove the four friends at the start and the end of every film.** Today `make-film.py` adds 3.5 s of Finn, Clara, Sol and Lumi with the title at the start (`<id>-intro.png`) and 3.5 s waving goodbye with "The end / Hết" at the end (`<id>-outro.png`), both made by `tools/blender/storyteller.py`.
   - Without them, put the title over the first page's first picture, and "The end / Hết" over the last page's last picture.
   - The page times (`pages[].s`, `e`, `help.t`) that make-film.py prints all move by 3.5 s. Copy the new JSON into `js/content/blenderfilms.ts`, or the game's narration and tap rings will be out of step.
   - Check `js/blenderfilm.ts`, and the voice it plays at the start and the end, for anything that waits on the friends' part.

3. **Check every film for picture faults and fix them.** The owner found two:
   - Bird Colours: the birds lie flat on the ground.
   - Chú Cuội: Cuội's head is hidden inside the tree.

   The review below found a fault in every one of the 38 films.

## How the review was done (12 Dec 2026 AEDT)

- Each film became one sheet of 16 moments spread evenly through it. The tool is `docs/films-fix-20261212/make-sheets.mjs`. It needs Microsoft Edge (for H.264) and the tests' Playwright: `node make-sheets.mjs <films dir> <out dir>`.
- Three reviewers looked at every sheet. Release checked emu and chucuoi again at full size, and every fault listed for those two is real.
- The sheets (145 MB, too large for the repo) are on the Release PC: `D:\WorkSpace\sv-film-size\film-thu\sheets\`.
- Times are seconds into the current video, including the 3.5 s intro.
- "sure" means seen clearly; "likely" and "unsure" need a look at the video itself first.

## Faults that repeat across many films

Fix these in the scene export or `storypage.py`, not film by film.

- **A. Birds and winged animals lie flat, or their wings are loose slabs.** Seen in birdcolours, duahau 23.0, tamcam 27.2, emu (the crow lies flat at 17-40 s, the emu's wings lie on the ground at 28-32 s), and crow 20-23 (the wings are long sticks reaching the ground). The flying or standing pose is probably not reaching Blender.
- **B. Animals floating in the air.** emu 5.7-13.3 (the emu high above the trees), monkey 5-12 and 41-48, ganesha 29.8 (the peacock), nhacmeo 14-21 (a ball).
- **C. White discs under animals,** like a shadow plate or a base left in the scene. Seen in bluejackal, cockien, dotkangaroo, emu, rainbowserpent, sodua, sontinh, tamcam, thayboi, tiddalik and weaver.
- **D. The camera inside or behind something.**
  - Camera inside a tree, bamboo or a big object: baluoiriu 5.6, banhchung 22.5, caykhe 66.4, monkey 1.7 and 51.5, thanhgiong 61.9.
  - Camera behind heads or backs: change 25-28, kongrong 31-37, lionrabbit 41-45, sodua 51.1, tamcam 43.9, thachsanh 41.9.
  - A big animal or tree trunk right in front of the camera: tiddalik 27-35, sodua 28.4, quabau 29.1.
- **E. Heads inside tree tops.** chucuoi 23-27 (owner), birdcolours 34.7 and 38.0 (birds in the canopy), tamcam 60.6, vusua 30-52 (41.4 shows only the body).
- **F. Black or almost black frames.** chucuoi 30.9 (fully black), kongrong 27.7 (fully black), emu 43.5, hoguom 16.8, cockien 13.2, quabau 32.9, change 22.4. Night scenes are too dark: weaver 30-40, ongtao 45-49.
- **G. Empty frames with nobody in them.** baluoiriu 9.3 and 54.1, banhchung 27.5, rainbowserpent 5.5-12.8 and 45.7-53.0, nian 18.0, weaver 4.9, cachep 29.4 and 43.2.
- **H. People or animals cut off at the frame edge.**
  - Heads cut off at the top: caykhe 71.3, dotkangaroo 27-53, magicpudding 18.6 and 25.3, maliang 9-28, thayboi 15-33 (perhaps meant, for the blind men), elephantmice 22.7.
  - Cut off at the side or bottom: crow 29-33, bluejackal 22-26, nian 24-28, quabau 36-41, banhchung 52.4, dotkangaroo 38.3.
- **I. Sunk into the ground or water, or standing on water.** duahau 28.1 (sunk to the waist), change 30-38 (the rabbit's lower half), monkey 14.9 and 31.5 (the crocodile), sontinh 22.9-25.6 (only a hat shows).
  - Standing on water: baluoiriu (on the river), rongtien 26-40 (on the sea), tiddalik 53.1 (the koala).
- **J. Two things in the same place** (overlapping or merged):
  - Animals or people into each other: caykhe 51-57 (the boy and the jar), cockien 24.5, elephantmice 5.2 and 26-33, hoguom 55-60 (the turtle and the king), lionrabbit 52.6, magicpudding 31-49, nhacmeo 30.4, weaver 17.8 (the man and the buffalo), thachsanh 12.8 (a hat through a man), thanhgiong 47-57 (the horse and the bamboo), rongtien 12.3 (the dragon through bamboo).
  - Duplicated or giant: weaver 43.7-46.9 (two identical girls), maliang 50.6, ganesha 33-37 (a giant mouse).

## Faults in single films

| Film | Time (s) | Fault | How sure |
|---|---|---|---|
| banhchung | 32.4 | a blue-robed man looks broken or see-through | likely |
| bluejackal | 49.5 | the jackals look see-through | likely |
| bluejackal | 18.8 | the jackal sits inside the dye tub | unsure |
| cachep | whole film | the carp are tiny specks | sure |
| cachep | whole film | the waterfall is a flat white rectangle | likely |
| caykhe | 36.9 | the subject is tiny and far away | likely |
| caytre | 29.0 | the boy looks smeared (maybe a magic effect) | likely |
| caytre | 56.0 | a figure looks like a brown cylinder with a face | likely |
| change | 6.6 | the girl is a speck | likely |
| chucuoi | 41.8-52.7 | Cuội is a speck on the moon | likely |
| dotkangaroo | 34.7 | a giant owl body is cut off | sure |
| dotkangaroo | 45.6 | the kangaroo is a broken shape behind a rock | likely |
| duahau | 53.6 | big plain white spheres block the people | likely |
| emu | 24.6 | the emu's head is missing | likely |
| ganesha | whole film | no Ganesha (elephant-headed figure) is seen | unsure |
| greatrace | 20.7 | the animals are hidden behind the finish gate | likely |
| greatrace | 47.0 | the tiger is tipped on its side | unsure |
| hoguom | 12.0 | the net pokes through the boat | unsure |
| hoguom | 69.6 | people face away with their heads cut off | likely |
| magicpudding | 11.8 | very dark | unsure |
| maliang | 43-47 | a head of hair pokes up from the bottom edge | likely |
| nian | 37-41 | it turns daytime in a night story | unsure |
| nian | 44-47 | the children face away | unsure |
| ongtao | 5-25 | the woman's hat floats above her head | likely |
| ongtao | 8.5 | a cut-off head pokes in from the right | likely |
| ongtao | 28.7 | the carp float above the pond (maybe jumping) | unsure |
| rainbowserpent | 31-35 | an extra rainbow ball and ring on the snake's head | likely |
| sodua | 13-17 | the man's raised arms look broken and spiky | likely |
| sontinh | 39.0 | bamboo covers a third of the frame | likely |
| tamcam | 48.1 | a stretched black shape spreads from a skirt | likely |
| tiddalik | 31-53 | the kangaroo has a log-like tail and stands on boards | unsure |
| weaver | 8.1 | a lone head floats above the sign | likely |

## Done when

- All 38 films are rebuilt at 540p, without the friends, and every fault above is fixed or explained.
- New contact sheets of every film have been looked at in full, and each film has been watched once through at full size in the game with the narration.
- `js/content/blenderfilms.ts` has the new versions, page times and byte counts.
- The `films` and `blenderfilms` checks pass. Release runs the full suite on GitHub, then asks the owner "yes, deploy". The five films for everyone (banhchung, chucuoi, tamcam, thanhgiong, rainbowserpent) are looked at first.
- The films are rendered in Blender on the GPU, per `docs/cores/tasks/v108c/blender-films-gpu.md`. That is heavy work, so it goes to the cloud or to a queued job (`heavy.ps1`), not the Release PC.
