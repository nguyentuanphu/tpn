# Bug hunt, 12 Dec 2026 AEDT: what to fix next

The owner asked, on 12 Dec 2026 AEDT, to look for bugs three ways, write down what is found, and fix it in the next round. Nothing in the game was changed. The game checked is main after PR #942 (merge e71d0976d), served locally.

| Sweep | Report |
|---|---|
| 1. Open GitHub bug reports: 115 issues, 15 real bugs | [1-github-issues.md](1-github-issues.md) |
| 2a. Every game (327) at 5 screen sizes, first question and after one answer, plus 32 in Vietnamese: 25 faults | [2a-games.md](2a-games.md) |
| 2b. Every child screen and the 25 valley places at 5 sizes, English and Vietnamese: 33 faults | [2b-screens-valley.md](2b-screens-valley.md) |
| 3. The tester's own autoplay for 112 minutes, on a computer and on a slowed iPhone: no crash and no JS error, but freezes and growing memory | [3-autoplay.md](3-autoplay.md) |
| Films: all 38 Blender films, with faults in every one | [../films-fix-20261212/TASK.md](../films-fix-20261212/TASK.md) on branch `work/films-fix` |

Release checked these at full size: the empty mirror (2b #1) and position on a sideways phone (2a #1). Both are real.

The screenshots and scripts are on the Release PC under `D:\WorkSpace\sv-bug-hunt\out\`. They are too large for the repo.

## Must fix first (the game is wrong or stuck for every child)

1. **Deploys do not reach devices that played before.** `sw.ts` `fill()` only fetches files missing from the cache named by `VERSION`. The 12 Dec deploy kept `sv-2026-11-08-v1.08`, so the owner's phone still runs old files. For example, "Choose your friend" shows the light models, with hair as loose shards and broken clothes. The next deploy must bump the version, and the owner decides the number (proposed v1.09). Consider making `fill()` notice changed files too.
2. **The Character and Outfits mirror is empty.** Only the hair bow and wings float there, and the child's friend is missing, in both languages at every size (2b #1).
3. **Festival steps freeze**: 8 to 28 s on a slowed iPhone, 1.4 to 2.9 s on a computer.
   - `js/autoplay.ts` 551 and 556 call `G.festivals.rebuild()` twice.
   - `js/festivals.ts` 319: a Studio festival change calls `build()` at once, which can freeze a child's game.
   - `js/festivals.ts` 133: `busy()` ignores an open festival dialog.
   - GitHub #885 to #888. (3 #1, 1 #8)
4. **Graphics memory keeps growing.** Pictures held went 267 to 778 on the iPhone run, and scene objects only go up (`js/areas.ts`). This is the #355 white-screen risk; the far-places trim bounds shapes but not pictures. (3 #3 and #5)
5. **Games that do not fit a sideways phone** (one-screen rule):
   - position, guesswhat, actions and whichgroup share one fixed-height card that clips the picture and the answers.
   - fruitparade: the STOP buttons are 275 px below the screen.
   - cacuangua: "Out of the stable" is written one letter per line.
   - card: the colour buttons drop below the screen after the first tap.
   - (2a #1 to #5)
6. **Answers below the screen after the first round.** firstwords, rd_book, en_count and en_say (the big top band), me_table, me_help, vi_riddle, vi_cadao and rangoli. The repo's screen-fit check only measures the first round, so it should also measure after an answer. (2a #6 to #9)
7. **Child screens that need scrolling or have buttons over content:**
   - Welcome on a sideways phone: "Tap to start" is below the fold.
   - "Make a character" is about 1,500 px tall, with Cancel and Save floating over the options.
   - Settings "Done" floats over the options.
   - The Play hub shows only 124 px of list on a sideways phone.
   - Who's playing faces are below the fold on a sideways phone.
   - (2b)

## Should fix (looks wrong or confuses)

8. **Name tags:**
   - Stall villagers have two name tags each, piled up with floating fact bubbles.
   - Tags of far villagers are drawn over the child's friend.
   - Huge floating bubbles (the job board, "i") cover Run and Jump and spill off the screen. (2b)
9. **Mixed languages:**
   - "Hats and nón" and "Bé Na" in English.
   - Villagers keep Bà and Chú in English.
   - "Uncle Raj" and "Aunty Sue" in Vietnamese.
   - The page shows both "Sydney Opera House" and "Opera House". (2b)
10. **Flying to the Opera House** lands the child against a huge pillar, and the puppy goes into it. (2b)
11. **The calendar squeezes names to one word per line.** (2b)
12. **A reward card turns up 3.6 s late over the next game.** Winning Kite Flying then covered Sack Race's Hop button (`js/main.ts` 542 to 544). (3 #2)
13. **The previous festival's banner and hunt bubble** stay up over the next festival. (3 #9)
14. **Titles cut with "..." on an upright phone** in 44 games, and long Vietnamese titles too. (2a #10)
15. **Some games stall 2 to 8 s when they open:** My Body, Caro, Tiến Lên. (3 #8)
16. **Slow start-up** (GitHub #36 and #828), for every player.
17. **A crowd villager near Tèo** has broken, shard-like clothes. (2b, likely)

## Tester tools (only testers see these)

18. **The nightly autoplay starts again the moment a run ends**, because a computer always reports "charging", and it overwrites the last report (`js/tester.ts` 666 to 679).
19. **The autoplay bar is wider than a phone.** It cuts off "Report bug" and covers the bottom buttons (`js/autoplay.ts` 733).
20. **Autoplay sits at its last step** for over 60 s, still saying it is running (`js/autoplay.ts` 677 to 689).
21. **Autoplay gets stuck** on the way to Kite Flying and cannot play Knucklebones.

## Probably fixed by the 12 Dec deploy, check again on a clean device

These cover 93 of the 115 open GitHub issues. Check each again on a clean device after the version bump:
- the white screen and restarts (#355)
- "Failed to fetch dynamically imported module" (#866)
- getting stuck on the way to a game (#830 and others)
- stories that do not open or stop on page 0 (34 issues; none stopped in the autoplay run)
- the Opera House covering the Memory shrine (#838)
- the Play hub freezing (25 issues)
- games reported as "did not open"

## Not yet looked at

- **Tester reports in Studio.** Studio holds 685 open tester reports; GitHub only has some of them.
- **Real devices.** Nothing was checked on a real iPhone or Android. The owner's phone shows what simulators miss, like the friend models today.
- **The theatre on one tester's Windows PC** runs at 1 to 6 frames a second (GitHub #870 and others). The cause is not found; it is most likely that machine.
