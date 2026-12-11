# Bug hunt 12 Dec 2026 (AEDT), part 2a: every game, five screens

Read-only sweep, no game file changed. Game served at http://localhost:8821/ (sv-release-check). Script:
`D:\WorkSpace\sv-bug-hunt\out\games-sweep.mts` (harness.mts open/seed/noWelcome, the gamefit-browser measuring approach,
plus extra checks), summary script `D:\WorkSpace\sv-bug-hunt\out\games-analyse.mjs`. Raw rows:
`out\games\results-en-all.jsonl`, `results-vi-subset.jsonl`, `results-en-late.jsonl`.

Coverage:
- **327 games** (every id in `js/games/frame.ts` GAMES not hidden by `gameInfo(id).hidden`, with the harness's release
  route: new games and Fruit Parade on), in English, at **5 sizes** (phone upright 390x844, phone sideways 844x390,
  tablet upright 820x1180, tablet sideways 1180x820, computer 1440x900), each at the first question (`-q1.png`) and
  1.4 s after one real tap on the first answer (`-a1.png`): 1635 game opens, 3270 screenshots.
- **32 games in Vietnamese** at phone upright, phone sideways and tablet upright (96 opens).
- **Retest** of the after-answer faults with a 4.5 s wait (`out\games\en-late\`), 11 games x 5 sizes: every
  after-answer fault below that was retested is still there after 4.5 s, so they are not a mid-animation moment.
  Some rounds are random, so a fault after an answer shows only on rounds with that many or that long answers.

Screenshot paths below are relative to `D:\WorkSpace\sv-bug-hunt\out\games\`.

## Findings

| # | Game id | Screen size | Lang | What is wrong | How sure | Screenshot |
|---|---|---|---|---|---|---|
| 1 | position | phone sideways | en | First question: the picture (bird on the chair) is cut off at the top of its card and the In/On/Under answers are cut in half by the card's bottom edge. The card uses about 190 px of the 390 px height. | sure | en/phoneland/position-q1.png |
| 2 | guesswhat | phone sideways | en | The riddle line is cut at the top of the card and the third answer (Rabbit) is cut by the card's bottom edge; the answers wrap to two rows although there is room beside them. | sure | en/phoneland/guesswhat-q1.png |
| 3 | actions | phone sideways | en | Same card fault: third answer (Tree) cut by the card's bottom edge, title "Find the action!" touching the top. | sure | en/phoneland/actions-q1.png |
| 4 | whichgroup | phone sideways | en | Same card: the bottoms of the three answers are cut off by the card (content 178 px in a 164 px box). | likely | en/phoneland/whichgroup-q1.png |
| 5 | fruitparade | phone sideways | en, vi | After pressing "Make the pictures still" the three STOP buttons sit below the screen (y 536-600 on a 390 px screen); the page scrolls 275 px. A child cannot see or press STOP. | sure | en/phoneland/fruitparade-a1.png, vi/phoneland/fruitparade-a1.png |
| 6 | fruitparade | computer | en | After starting: the keyboard hint line ("Keys 1 2 3 - Second player ...") is cut by the bottom edge; scrolls 30 px. | sure | en/computer/fruitparade-a1.png |
| 7 | cacuangua | phone sideways | en, vi | Known fault confirmed and worse sideways: after rolling, the two "Out of the stable" / "Ra khoi chuong" buttons are narrow and tall, the label is written one letter per line, and both buttons run off the bottom (scroll 150-190 px). | sure | en/phoneland/cacuangua-a1.png, vi/phoneland/cacuangua-a1.png |
| 8 | card | phone upright | en | After the first tap: the colour row and the sticker buttons drop below the screen (scroll 73 px) while a large empty band of sky stays above the card. | sure | en/phoneport/card-a1.png |
| 9 | card | phone sideways | en, vi | After the first tap the card fills the screen and every colour and sticker button is below the screen (scroll 178-190 px). | sure | en/phoneland/card-a1.png |
| 10 | rangoli | phone sideways | en, vi | After one tap: the bottom row of the pattern grid is below the screen (scroll 13 px). | sure | en/phoneland/rangoli-a1.png |
| 11 | firstwords | tablet sideways, computer | en | First question: the three answer cards are below the screen (tablet: scroll 318 px, answers start at y 782 of 820; computer: scroll 120 px). | sure | en/tabletland/firstwords-q1.png, en/computer/firstwords-q1.png |
| 12 | firstwords | tablet upright | vi | First question: the answers stand in one column and all three are below the screen (scroll 388 px). The long Vietnamese title also wraps to two lines. | sure | vi/tabletport/firstwords-q1.png |
| 13 | rd_book | phone sideways, tablet sideways, computer | en | After one answer: the next three choices stand in a column (not side by side on a wide screen) and the third is below the screen (scroll 62-66 px). | sure | en/phoneland/rd_book-a1.png, en/computer/rd_book-a1.png |
| 14 | en_count | tablet upright | en | Known fault confirmed: about 290 px of empty sky between the guide and the picture card. After one answer the big card pushes the number-word answers below the screen (scroll 136 px). Retest also showed it on phone sideways (93 px) and computer (112 px). | sure | en/tabletport/en_count-q1.png, en/tabletport/en_count-a1.png, en-late/computer/en_count-a1.png |
| 15 | en_say | tablet upright, tablet sideways | en, vi | After one answer: third picture answer below the screen (tablet upright scroll 61-70 px; sideways 9 px); same empty band above as en_count. | sure | en/tabletport/en_say-a1.png |
| 16 | me_table | tablet sideways | en | After one answer: third answer cut by the bottom edge (scroll 99 px), answers wrap to two rows. | sure | en/tabletland/me_table-a1.png |
| 17 | me_help | phone sideways | en | After one answer: third answer below the screen (scroll 78 px). | sure | en/phoneland/me_help-a1.png |
| 18 | vi_riddle | phone sideways | en | After one answer: the answer cards are cut at the bottom; their English sub-labels are off-screen (scroll 19-39 px). | sure | en/phoneland/vi_riddle-a1.png |
| 19 | vi_cadao | tablet sideways | en | After one answer: answer cards cut by the bottom edge (labels just visible). | sure | en/tabletland/vi_cadao-a1.png |
| 20 | 44 games (list in notes) | phone upright | en | Game title cut with "..." after two lines in the title row (e.g. "What Comes...", "Horse Racing...", "Hop the Number...", "Tien Len, northern..."). Same for long Vietnamese titles (e.g. "Dieu hanh trai cay lap lanh", "Tu dau tien: tieng Trung va tieng Hindi", "Lam Banh Chung Ngay Tet"). | sure | en/phoneport/pattern-q1.png, en/phoneport/tienlenbac-q1.png |
| 21 | tienlen, tienlenbac | all | en | The computer opponent is called "Con Vat" in English mode (Vietnamese, untranslated) next to "Big Brother Ba". | likely | en/phoneport/tienlenbac-q1.png |
| 22 | en_say, en_count (English-learning games) | all tried | vi | In Vietnamese mode the level button says "Easy" and the buttons say "I said it!" in English. May be the English-immersion design; flagged in case the level button should follow the child's language. | unsure | vi/phoneport/en_say-q1.png |
| 23 | fruitparade vs cacuangua | all | en | The seeded child "Be Na" is shown as "Be Na" in Fruit Parade but as "Little Na" in Horse Racing Chess in the same English game. | unsure | en/computer/fruitparade-a1.png, en/tabletland/cacuangua-q1.png |
| 24 | me_table | tablet sideways | en | The answer pictures for "Shout." and "Watch TV." reuse the speaker (sound button) and TV (guide film button) icons, so an answer looks like a frame control. | unsure | en/tabletland/me_table-a1.png |
| 25 | card | all | en | The greeting written on the card ("Happy Lunar New Year / Chuc Mung Nam Moi") is drawn in a plain system font, not the game's font. | unsure | en/phoneport/card-a1.png |

Fault count: 19 sure, 2 likely, 4 unsure (25 rows; row 20 alone covers 44 games).

## Notes

- **JS errors and console errors:** none in any of the 1786 game opens (page errors, console errors and dialogs
  recorded per game; the harness filters only network/peer noise). No game failed to open.
- **Pattern in rows 1-4:** the phone-sideways "w2" card games (position, guesswhat, actions, whichgroup) draw their
  card at a fixed height of about 164-190 px with overflow hidden, so content is clipped inside the card rather than
  shrunk. Probably one shared style (`div.w2-stage`).
- **Pattern in rows 13-19:** the frame fits the first round, but after an answer the next round brings a different
  number or length of answers, they wrap into a column, and the stage is not fitted again. Still there after 4.5 s.
  The existing gamefit/fivescreens checks only measure the first round, which is why they pass.
- **Known faults:** "Out of the stable" confirmed (row 7, worst sideways). Horse stable names: the player cards
  ("Little Na / Home 0/2", "Blue") did not wrap at 390 px in my shots. "Count With Me" title: present in the game
  frame on phone (en/phoneport/counting-q1.png); the missing title and cut quest text are probably the valley quest
  bar, which this game sweep does not cover. en_count top band on tablet: confirmed (row 14).
- **Checked and clean:** no text under 16 px, no touch target under 44 px, no overlapping controls, level and stars
  on the title row in every game and size, no broken images, no empty picture boxes, no phone emoji found as text
  (the frame's star, TV and owl are drawn), no black or blank canvas (fireworks is a dark night sky by design).
- **Not counted as faults (by design or measuring noise):** the guide line is cut to two lines with "..." (owner's
  30 Oct rule: two short lines, tap for the rest); Vietnamese names inside English titles and lines (Tet, Banh Chung,
  O An Quan, Dan bau, the Chi Chi Chanh Chanh and ca dao verses, the vi_ reading games); the Vietnamese hint line
  under English-learning games; Vietnamese titles on tablet measure 37 px of text in a 31 px box but look fine
  (accents only); text inside closed "The folk game behind this play" folds that measured as off-screen.
- **Truncated titles on phone upright (row 20):** pattern, fruitparade, cacuangua, oanquan, caro, banhchung,
  denongsao, trongnu, mrwolf, chuyen, dragon, chichi, tienlenbac, firstwords, dragonfire, traffic, lixi, shopkeep,
  catchfish, reefclean, tracks, cotuong, numline, townshapes, reunification, operaseats, duckgoose, redgreen,
  eggspoon, pocketweek, shades, masks, en_colshape, mx_bigger, mx_sprint, vi_tonemean, en_weather, en_wh,
  fg_christmas, fg_newyear, givechange, needsfirst, rd_questions, rd_caps.
- Vietnamese subset (32): cacuangua, counting, en_count, pattern, fruitparade, oanquan, caro, banhchung, tienlenbac,
  firstwords, traffic, rangoli, dragon, mrwolf, chichi, clock, snakes, music, kite, parcel, card, vi_riddle,
  me_help, rd_book, en_say, goat, denongsao, trongnu, dragonfire, tug, colors, shapes.
- Limits: one tap per game, on the first answer-like control (sometimes a non-answer button such as a colour); the
  later rounds, the win card and the level picker are not covered. Everything played as an older child ("big"), not
  under-5. Tablet sideways was 1180x820 as asked (the repo checks use 1280x800).
