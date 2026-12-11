# Bug hunt 12 Dec 2026: long play with the tester auto play

Read-only. No game file was changed. The game was served at http://localhost:8821/ from `D:\WorkSpace\sv-release-check`.
Scripts and raw output are in `D:\WorkSpace\sv-bug-hunt\out\autoplay\`:

- `longplay.mts` is the runner. It uses the repo's `tests/harness.mts` `open()` plus a Chromium on the real graphics card (RTX 3060 Ti, ANGLE D3D11). The harness's software drawing gave only 1 to 15 frames a second on this busy PC.
- `summarise.mjs` builds the summaries.
- `<run>/result.json` holds the data, `<run>/log.txt` the log and `<run>/shots/` the screenshots. Screenshot names start with the seconds since the run began.

## The runs (times AEDT, 12 Dec 2026)

| Run | When | Length | Device | What auto play did |
|---|---|---|---|---|
| desktop | 08:33 to 09:18 | 45 min | 1440x900, dpr 1, auto play speed 3x | all groups except quests. Games come first in the list: 62 of about 1100 steps were done (games only) |
| iphone | 09:18 to 10:03 | 45 min | 390x844, isMobile, hasTouch, dpr 3 (the game picked a pixel ratio of 1.25), iPhone user agent (textures capped at 512 px), CPU slowed 4x through CDP, speed "fast" | stories, festivals and places first (141 steps): all 24 festivals, about 16 stories, then the places tour. Then the tester's own nightly run took over (see #6): 17 games |
| desktopfocus | 10:04 to 10:26 | 22 min | same as desktop | stories, festivals and places, to get the per-step report the iPhone run lost: 24 festivals and 9 stories, all with 0 problems |

Set-up notes:
- Everything ran from the harness, so settings were quality low with voice, sound and music off.
- The live config and the tester API were stubbed locally, so nothing was sent to the real server.
- The village festival, surprises and the dance break were switched back on to match real play. The harness switches them off.
- Other sweeps were taking screenshots on this PC at the same time, so the desktop frame rates are rough.
- The "fps" in the memory log counts the valley's frames only. The valley stops drawing under a game or a story, so 0 there is normal. Auto play's own frame counter reported 40 to 60 frames a second during the desktop festivals and stories.

## Ranked findings

| # | What | How often | Where | Device | How sure | Screenshot | Likely source |
|---|---|---|---|---|---|---|---|
| 1 | Each festival step freezes the game. On the iPhone the freeze lasts **8 to 28 s** (it often shows while the festival talk box is open). On the desktop it lasts 1.4 to 2.9 s. This is the known double `G.festivals.rebuild()`, and the logs confirm it | every festival: 24/24 on the iPhone, 24/24 on the desktop | Village festival stage, Aussie Corner, Sunny Farm, Sydney, Hà Nội, India Village | iPhone, and desktop | high (the cause comes from the code and the known issue) | `iphone/shots/00195-stall.png` (28.4 s, Tết), `00328-stall.png` (13 s, Hùng Kings' Day talk box), `00406-stall.png` (20 s, Vu Lan); `desktopfocus/shots/00437-stall.png` | `js/autoplay.ts:551` and `:556` call `G.festivals.rebuild()` at the start of each festival step and again in its `finally`. `js/festivals.ts:162-` `build()` throws away and builds every decoration in one go |
| 2 | Winning Kite Flying puts the "A whistling kite!" reward card on top of the **next** game 3.6 s later. In this run it covered Sack Race's "Hop!" button. A child who picks "next game" gets the same card | 1 (the first kite win) | Three Regions Market, then Sack Race | desktop | high (seen, and the code matches) | none (auto play note: "a button covered by something: Hop! (A whistling kite!...)") | `js/main.ts:542-544`: the `setTimeout(... reward('🪁' ...), 3600)` fires whatever is on screen by then. `then()` on line 540 has already opened the next game |
| 3 | The textures held by the graphics card keep climbing over the run. The far-places trim keeps geometries bounded but not textures. This matters for #355 (iPhone white screen) | steady over both runs | the whole valley | both | medium (the count was flat while standing still, so it could level off once every area has been seen) | the memory tables below | `js/gpu-trim.ts` freed 2,461 pictures on the desktop and 2,647 on the iPhone, yet textures went 314 to 703 (desktop) and 267 to 778 (iPhone, 512 px cap) |
| 4 | The scene object count only goes up: 14.5k to 19.4k on the desktop, 15.7k to 20.4k on the iPhone. It never fell, and it stayed flat while the child stood still | steady | wherever the child walks | both | medium-low as a leak. It is most likely areas that are built on approach and never taken down | the memory tables | `js/areas.ts`, where areas are built near the child (`G.areas.near` in `js/main/hero-events.ts:67`) |
| 5 | The tester's **nightly auto play started by itself** the moment a run ended. It began a full 1,107-step run at "fast" speed and overwrote `sv2_autoplay_report`, which lost the iPhone run's own report. On any computer without a battery, or one that is charging, it starts after 2 minutes with no input, at any hour | 1 (each time a run ends, once per build) | the end of the iPhone stories/festivals run (about 35 min in) | iPhone emulation (a Chromium desktop always says "charging") | high (seen: a report nobody started, with total 1107, speed fast) | none | `js/tester.ts:666-679`. `nightly()` checks `charging \|\| 0-6 h`, and `navigator.getBattery()` is `charging: true` on a desktop |
| 6 | At the end of the iPhone run, auto play kept saying it was running for over 60 s with nothing new on screen. This was after its last place step (Memory Village west, last trail line `fly:-122,44`) | 1 | Memory Village (west) (-120, 45) | iPhone | low-medium (the slow CPU may explain it) | `iphone/shots/02147-stuck.png` | the end of `start()` in `js/autoplay.ts:677-689`: `closeAll` and `sendAutoplayReport`, which sends one `autoReport` per problem in `js/tester.ts:149-157`. `running()` stays true until that finishes |
| 7 | On a 390 px phone the auto play control bar is wider than the screen. "Report bug" is cut off at the right, and the bar covers the bottom HUD (Play, Map, Bag) and the bottom of festival talk boxes | always while auto play runs (testers only) | everywhere | iPhone | high (seen) | `iphone/shots/00195-stall.png`, `00328-stall.png`, `02147-stuck.png` | the `.ap-float` CSS in `js/autoplay.ts:733` (`@media (max-width:480px)`): five buttons of at least 64 px plus "Gentle explorer" |
| 8 | Opening some games stalls the page for 1 to 8 s. The worst were What Comes Next? at 8.0 s (the first game after loading, 3 stalls), My Body (7 stalls, up to 2.75 s), Caro 2.2 s, Tiến Lên 2.2 s, Can Knock-Down 2.0 s, More or Less? 2.0 s and Tug of War (4 stalls, about 2 s) | 45 merged stalls over 1 s in 45 min | Dawn Plateau, Fun Learning School, Lotus Village, Hồ Chí Minh City | desktop | medium (the PC was busy, so treat the numbers as rough) | `desktop/shots/00075-stall.png`, `01954-stall.png`, `00619-stall.png`, `01792-stall.png` | the first open of each game module (`js/games/catalog.ts` lazy `load()`). Not dug into further |
| 9 | A festival's banner and hunt bubble stay up into the next festival's step. During Hùng Kings' Day, "Mid-Year Festival (Đoan Ngọ)" and "Five rice dumplings are hidden for Đoan Ngọ" were showing. The hunt bubble's text is also clipped under the ladybird button | seen once in screenshots | Village festival stage | iPhone | low-medium (the step label can lag by a second) | `iphone/shots/00328-stall.png` | `js/festivals.ts` hunt toast and banner, which `build()` does not clear |
| 10 | Kite Flying: auto play was "stuck at 193, 121 (market)" on the way to the game, and the step took 118 s | 1 | Three Regions Market | desktop | low-medium | none | `go()` and `stuck()` in `js/autoplay.ts:333-349`, and the kite game spot |
| 11 | Knucklebones (Chuyền): "auto play could not work out how to play it". This is an auto play limit, not a game bug | 1 | Village | desktop | high (that it happened) | none | `js/games/folk.ts:111`, and `playGame` in `js/autoplay.ts` |
| 12 | Console error every 60 s: `GET /api/festivals 404`. This only happens on the local static server, which has no Netlify functions | 44 per run | everywhere | both | high (not a game bug) | `desktopfocus/shots/00064-err_console_error.png` | `js/festival-live.ts:16` (polled every minute from line 28) |

### Not seen

- **0 page errors** and **0 other console errors** in 112 minutes over three runs. No lost graphics, no white screen and no crash, even on the throttled iPhone with textures capped at 512 px.
- **Stories:** 25 stories were read (9 on the desktop with 0 problems, about 16 on the iPhone). None failed to open, none stopped on page 0 and none failed to close. The longest stall in a story was 4.2 s, on page 1 of The Square Cake and the Round Cake on the iPhone (`iphone/shots/01024-stall.png`). On the tester strings:
  - "open: theatre undefined" is only the tester's step log. `js/tester.ts:269` labels a new window with its `h2`, `.dname` or `.gl-title`. A theatre has `.th-title`, so the label prints `undefined`. This is cosmetic.
  - "truyện dừng ở trang 0" means `.th-dots` was never filled. `readTale` in `js/autoplay.ts:517` and `:527` then reads page -1 for 45 s. So `draw()` in `js/tales.ts` never reached line 149 or 166. It waits up to 10 s for the film in `readyOr` (lines 115-118), and an exception thrown inside `draw()` is never caught, so an exception is the likely cause. It did not happen here.
- **Games** all closed. Auto play never failed to start or crash.

## Memory, one row about every 5 minutes

The memory log was read every minute: `performance.memory`, `renderer.info.memory`, `renderer.info.programs`, `scene.traverse` and the `G.gpuTrim.stats()` counters.

### desktop (1440x900)

| min | JS heap MB | geometries | textures | shader programs | scene objects | DOM nodes | freed shapes/pictures (total) | doing |
|---|---|---|---|---|---|---|---|---|
| 1 | 434.5 | 758 | 314 | 51 | 14541 | 794 | 0/0 | What Comes Next? @ Dawn Plateau |
| 5 | 443.8 | 877 | 315 | 58 | 16913 | 823 | 1058/360 | Robot Planner @ Memory Village (east) |
| 10 | 448.6 | 1006 | 401 | 58 | 17245 | 809 | 1166/401 | game @ Village festival stage |
| 15 | 456.2 | 763 | 438 | 59 | 17392 | 778 | 1988/604 | Odd One Out @ Lotus Village |
| 20 | 454.4 | 877 | 453 | 59 | 17493 | 843 | 2321/832 | game @ Two Homes Street |
| 25 | 466.5 | 1183 | 534 | 61 | 17912 | 696 | 2474/957 | Kite Flying @ Three Regions Market |
| 30 | 470.8 | 1153 | 643 | 61 | 18412 | 859 | 3444/1458 | game @ Fun Learning School |
| 35 | 473.1 | 1287 | 620 | 61 | 18406 | 915 | 3788/1640 | Egg Hunt @ Sunny Farm |
| 40 | 473.1 | 1144 | 651 | 61 | 18635 | 772 | 4148/1820 | Tangram Shapes @ China Town |
| 45 | 478.2 | 991 | 703 | 61 | 19390 | 835 | 5311/2461 | Harbour Ferries @ Sydney |

Trend:
- The JS heap rose slowly, about 1 MB a minute (+44 MB).
- **Textures went 314 to 703 (more than double)** and did not level off.
- Geometries stayed bounded (460 to 1290, the trim works).
- Scene objects went up 33%.
- Shader programs went 51 to 61.

### iphone (390x844, dpr 3, CPU 4x)

| min | JS heap MB | geometries | textures | shader programs | scene objects | DOM nodes | freed shapes/pictures (total) | doing |
|---|---|---|---|---|---|---|---|---|
| 1 | 699.2 | 452 | 267 | 47 | 15705 | 780 | 0/0 | Tết @ Lotus Village |
| 5 | 447.9 | 598 | 355 | 57 | 17202 | 683 | 459/131 | Hùng Kings' Day @ Hà Nội |
| 9 | 527.3 | 716 | 485 | 58 | 18197 | 824 | 1044/276 | Children's Day @ Village festival stage |
| 15 | 664.3 | 1095 | 661 | 60 | 19118 | 695 | 2413/840 | Harmony Day @ Aussie Corner |
| 20 | 598.1 | 364 | 554 | 60 | 19046 | 693 | 3498/1341 | story: Coconut-Shell Boy |
| 25 | 611.1 | 365 | 555 | 61 | 19051 | 743 | 3498/1342 | story: The Kitchen Gods Ride to Heaven |
| 30 | 625.6 | 378 | 554 | 62 | 19066 | 692 | 3498/1343 | story: The Jade Rabbit |
| 35 | 670.9 | 504 | 735 | 63 | 19875 | 716 | 4823/2227 | place: Memory Village (west) |
| 40 | 637.5 | 748 | 743 | 63 | 19935 | 711 | 5027/2565 | Mountain Maze (nightly run) |
| 44 | 643.1 | 958 | 778 | 63 | 20352 | 827 | 5035/2647 | game @ Village festival stage |

Trend:
- The JS heap swung between 448 and 801 MB through the festivals (garbage collection under the slow CPU) and settled near 640 MB.
- **Textures went 267 to 778** with the 512 px cap. They stayed flat during the 16 stories and climbed again in the places tour and the games.
- Scene objects went up 30%.
- Geometries stayed bounded.

### desktopfocus (festivals, then stories)

| min | JS heap MB | geometries | textures | shader programs | scene objects | DOM nodes | freed shapes/pictures (total) | doing |
|---|---|---|---|---|---|---|---|---|
| 0 | 539.2 | 1032 | 425 | 56 | 16651 | 760 | 0/0 | Tết @ China Town |
| 5 | 694.5 | 1129 | 631 | 62 | 19388 | 833 | 5819/2056 | Father's Day @ Sunny Farm |
| 10 | 637.4 | 1130 | 663 | 65 | 19881 | 766 | 8984/3459 | story: The Square Cake and the Round Cake |
| 15 | 510.5 | 574 | 618 | 65 | 19881 | 757 | 9549/3600 | story: Children of the Dragon and the Fairy |
| 20 | 547.7 | 568 | 618 | 65 | 19881 | 757 | 9556/3600 | story: The Hundred-Knot Bamboo |
| 22 | 558.3 | 568 | 618 | 65 | 19881 | 767 | 9556/3600 | story: The First Watermelon |

Eight minutes of festivals touring the valley took textures from 425 to 691 and objects from 16.7k to 19.9k. During the stories (the child standing still) everything stayed flat and the heap fell back.

## Stalls over 1 s (long tasks and frame gaps merged)

| Run | Merged stalls over 1 s | over 3 s | over 5 s | Worst |
|---|---|---|---|---|
| desktop | 45 | 2 | 2 | 8.0 s opening What Comes Next? (the first game after loading) |
| iphone | 36 | 26 | 24 | 28.4 s, 20.1 s, 15.2 s, 14.1 s and 13.1 s, all in festival steps (#1) |
| desktopfocus | 25 | 0 | 0 | 2.9 s in festival steps (Holi, Harmony Day, Anzac Day, Vu Lan) |

There were no "same screen for over 60 s" events except #6.
