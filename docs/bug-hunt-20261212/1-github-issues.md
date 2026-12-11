# Bug hunt 12 Dec 2026: open GitHub issues

Read-only triage of every open issue on `nguyentuanphu/tpn`, done 12 Dec 2026 (AEDT). Nothing on GitHub was changed.
Code read on `D:\WorkSpace\sv-bug-hunt` at main `e71d0976d` (merge of PR #942, 12 Dec 2026 5:07 am AEDT).

## Numbers

- Open issues: **115**.
- Two are not bugs: #73 (tester daily summary, a bot-updated note) and #135 (clash watch, a bot-updated note).
- The other 113 group into **15 distinct bugs**.
- 9 of the 15 have a fix on main already (merged in PR #942, 12 Dec). They say "probably fixed, needs re-check".
- 5 are still open on main: slow start-up (#36), festival talk-box freezes (#885-#888), theatre slow frames on one Windows PC, roads look (#34, on hold), and the two old-build reports.
- Newest open report: #939, 18 Nov 2026 12:25 am AEDT. **No open issue is dated after the 12 Dec deploy** (12 Dec 5:07 am AEDT). The #73 summary of 12 Dec 7:55 am AEDT says "New today: 0". It also says Studio holds 685 open tester reports, so GitHub has only some of them.

Important for every "probably fixed" line: the 12 Dec deploy kept `sw.ts` VERSION at `sv-2026-11-08-v1.08` (sw.ts line 10). A device that played before keeps the cache of that name, so it may still run old files. A re-check must be done on a fresh device, or after clearing site data, or after Release bumps the version. Reports from old devices after 12 Dec 5:07 am AEDT may still show bugs that are already fixed.

## Ranked list

Severity order: crash, white screen or lost save > stuck or cannot continue > wrong content > slow > looks wrong. Inside a level, more players or reports come first. "Tester only" means only the tester's auto play or report window meets it, not a child.

| Rank | Bug | Severity | Issues | Reports | Status on main |
|---|---|---|---|---|---|
| 1 | Game restarts or goes white while playing (iPhone, computer) | Crash / white screen | #355 (#86, #336 closed into it) | owner, several times | Probably fixed, needs re-check on iPhone: 56a278f9a, ada3bcb0c |
| 2 | "Failed to fetch dynamically imported module": a part of the game gone after a deploy | Error, Play list could hang | #866 | 1 (Android tablet) | Probably fixed: 00437f08d. Risk is higher now because VERSION was not bumped |
| 3 | Child or auto play stuck on the way to a game (Dawn Plateau shrine, market, town bus stop, meadow) | Stuck | #830 #835 #836 #837 #839 #840 #841 #842 #884 #889 | 10 issues, up to 33 times each, 1 Windows PC | Probably fixed: 8ed3c1acd, 7c0d99de7 |
| 4 | Stories: did not open, stopped on page 0, Next/Close covered, did not close (a slow story opens on top of the next) | Stuck | 34 issues, #867-#931 (list below) | 34, 1 Windows PC | Probably fixed: f0b09731e |
| 5 | Opera House sits on the Memory shrine; Opera House roof wrong colour | Wrong content | #838 (and #837) | 1-2 | Probably fixed: 8ed3c1acd (roof, walk block), a3a3ee7f1 (shrine moved 10 m) |
| 6 | Slow start-up (10-22 s computer, up to 1 min tablet; freeze just after "Let's go!") | Slow, every player, every start | #36, #828 | owner + 1 iPhone | Open. Improved in v1.04-v1.07, not fixed |
| 7 | Freeze 2-16 s opening or closing a game from the Play hub | Slow / freeze | 25 issues: #843-#854, #856-#865, #939, plus #780 #781 (older build) | 25, Android tablet (Mali-G57) and 1 iPhone | Probably fixed: 2daa1f807 |
| 8 | Freeze 2-3 s when a festival talk box opens | Slow / freeze | #885 #886 #887 #888 | 4, 1 Windows PC | **Open on main** |
| 9 | 1-6 frames a second in the story theatre (and the whole session) on one Windows PC | Slow | #870 #871 #878 #879 #881 #882 #913 #916 #926, #897 | 10, 1 Windows PC | Open, cause not found |
| 10 | Tester: game "did not open" (noopen) | Tester only, mostly false alarms | #855 #892-#896 #898-#904 #906 | 14, Windows PCs, 1 Android tablet | Probably fixed: 00437f08d, efe1b9b9e |
| 11 | Auto play cannot play Tug of War, Hopscotch, the four-towers quest | Tester only | #829 #831 #832 #833 #834 | 5, up to 33 times each | Probably fixed: 7661d197e |
| 12 | Report window: "Đến đó" (Go there) buttons cut off | Tester only, looks wrong | #824 #826 | 2, Android tablet | Probably fixed (owner comment 10 Dec: report window scrolls on v1.08); check gamesopen |
| 13 | Freeze 2.3 s making a Friends room (iPhone, v1.05) | Slow, old build | #739 | 1 | Not reproduced in v1.06; probably stale |
| 14 | Old slow-frame reports (r82 Mac 3 fps; v1.05 Windows 16 fps during auto play) | Slow, old builds | #341 #746 | 2 | Old builds; probably stale |
| 15 | Roads and dirt roads look poor, not like the Concept D drawings | Looks wrong | #34 | owner | On hold for Round T; partly done in v1.04 (2c303c24b, 0488092b8) |

Not bugs: #73 (tester daily summary), #135 (clash watch).

## Details per bug

### 1. Game restarts or goes white while playing

- Issues: #355 (owner's report 17 Oct 2026; #86 and #336 were closed into it).
- Version and device: r82 onwards; owner's iPhone (Safari, home-screen app) and a computer.
- What the player sees: in the middle of play the screen goes white, or the game starts again from the title.
- Error text: none. Since r84/r87 the game leaves an "alive" note and the next start reports "ended by the browser while playing in <area>" or "reloaded: 3D picture lost" (`js/players.ts` `watchEnds`, checks `gameends`, `longplaymem`).
- Where in the code: most likely memory on iPhone (WebGL context lost, or iOS killing the page). `js/render-recovery.ts`, `js/main.ts` (context-lost reload), the world graphics held for far places.
- Status: **probably fixed, needs re-check.** 56a278f9a (far places' shapes and pictures let go, iPhone pictures at most 512 px, check `gpumemory`) and ada3bcb0c (nothing drawn while the 3D picture is lost) are on main. Needs a long play on the owner's iPhone with fresh files, and a look at Studio for "ended by the browser" reports after 12 Dec.

### 2. A part of the game is gone after a deploy

- Issues: #866.
- Version and device: page on v1.07, Android Chrome 960x1600 (Mali-G57), 10 Nov 9:44 am AEDT.
- What the player sees: a game or the Play list does not open, or the Play list hangs.
- Error text: `Failed to fetch dynamically imported module: https://sparklevalley.netlify.app/bundle/c-LYN2TEGY.js @ promise.js:0`.
- Where in the code: an old page asks for a bundle chunk that the new deploy removed. `js/launch.ts` line 103 (`svModuleGone`, offers the update), `js/art.ts` line 27 (`moreArt` late game pictures), `sw.ts` line 165 (bundle requests: cache first, then network).
- Status: **probably fixed, needs re-check** (00437f08d: filed only on the live version, late pictures retry, Play list no longer hangs). Watch closely after 12 Dec: with VERSION still `v1.08`, devices keep an old cache, so old pages asking for removed chunks are more likely than usual. The update offer from `svModuleGone` is the safety net.

### 3. Stuck on the way to a game

- Issues: #830 #835 #836 (Dawn Plateau, -2,-83: "Tiếp Theo Là Gì?" pattern game), #837 (meadow -101,29: Memory shrine under the Opera House walk block), #839 #841 (Trồng Cây), #840 #842 (Thả Diều, market 193,121), #884 #889 (Nghe và Chạm, town 27,-21, behind the bus stop).
- Version and device: v1.08, one Windows Chrome PC (RTX 3060 Ti, 933x1134), 9-12 Nov AEDT. #830 seen 33 times, #840 25 times, #839 15 times, #884 9 times.
- What the player sees: auto play reports "bị kẹt ở x, z" (stuck at) and "vẫn bị kẹt" (still stuck). For a child: the Dawn Plateau shrine could not be reached on foot (its steps were not walkable), and the Memory shrine was blocked by the Opera House.
- Where in the code: walk blocks and shrine step platforms in the world builders and the solid map; auto play paths in `js/autoplay.ts` (stuck rule).
- Status: **probably fixed, needs re-check** (8ed3c1acd: shrine steps walkable, Opera House block off the Memory shrine, auto play avoids the bus-stop stall; 7c0d99de7: stuck rule counts the valley's own time; check `worldstuck`).

### 4. Stories do not open, stop on page 0, or do not close

- Issues (34): #867 #868 #869 #872 #873 #874 #875 #876 #877 #880 #883 #905 #907 #908 #909 #910 #911 #912 #914 #915 #917 #918 #919 #920 #921 #922 #923 #924 #925 #927 #928 #929 #930 #931.
- Stories: Chú Cuội cung trăng, Thạch Sanh, Sọ Dừa, Tấm Cám, Cây khế, Vì sao chim Đà Điểu Emu không bay, Đeo nhạc cho mèo, Cóc kiện trời, Thầy bói xem voi, Chuyện quả bầu, Ba lưỡi rìu, Sự tích cây vú sữa.
- Version and device: v1.08, one Windows Chrome PC (RTX 3060 Ti, 933x1134 and 1137x1111), running at 1-7 frames a second, 10-12 Nov AEDT.
- What the player sees: "không mở được" (did not open), "truyện dừng ở trang 0" (stopped on page 0), "một nút bị che: Trang sau / Đóng" (Next / Close covered), "không đóng được" (did not close). On a slow device a story that took more than 5.5 s to come was counted as not opened and then opened on top of the next story.
- Where in the code: `js/autoplay.ts` `doTale` (line 558 on, `AP_OPEN_WAIT`, `G.taleComing`), `js/tales.ts` (one theatre at a time per child).
- Status: **probably fixed, needs re-check** (f0b09731e: one story at a time per child, auto play waits for a story on its way). Tied to bug 9: the same PC was very slow.

### 5. Opera House over the Memory shrine, roof colour wrong

- Issues: #838 (tester's own note: "opera house đè lên chỗ khác, và màu của mái opera house cũng không đúng", the Opera House covers another place and its roof colour is wrong), linked to #837.
- Version and device: v1.08, Windows PC, meadow -101,29, 9 Nov AEDT.
- Where in the code: Opera House model and walk block, Memory shrine position in the map files. Notes in `docs/world-stuck-20261210/README.md`.
- Status: **probably fixed, needs re-check** (8ed3c1acd: white roof, walk block off the shrine; a3a3ee7f1: Memory shrine moved 10 m west, owner 10 Dec).

### 6. Slow start-up

- Issues: #36 (owner, 10 Oct: 10-20 s computer, about 1 min tablet, 22 s on r56), #828 (iPhone Safari 430x873, v1.08, 8 Nov 7:14 pm AEDT: freeze 2.6 s about 4 s after "Let's go!", "can play" 19 s after the tap). The 101 older slow/freeze reports from 17-29 Oct were closed into #36.
- What the player sees: a long wait on the green and blue loading screens, then a short freeze as the valley appears.
- Where in the code: building the valley in a few long steps that cannot be paused (`createWorld`, things, roads, cities in `js/main.ts` boot order, `js/world.ts` and builders). The download is not the cause: a second start downloads nothing and is just as slow (measured 11 Oct).
- Status: **open**. Improved by 8374fad0c, 91e952a4b (heights and colours kept on the device) and later, but there is no fix that builds in small pieces or keeps the built valley. Affects every player on every start.

### 7. Freeze opening or closing a game from the Play hub

- Issues (25): #843-#854, #856-#865 (shrine games on the Dawn Plateau: Bữa Cơm Gia Đình, Chữ Cái Việt, Nghe Và Viết and others), #939 (iPhone, Play hub "Vui chơi"), and #780 #781 (same Android tablet on v1.05/v1.07, shrine games in the meadow).
- Version and device: v1.08 (v1.05/v1.07 for #780 #781); Android Chrome 960x1600 and 1600x960 with Mali-G57 (one tablet, perf group A), one iPhone 430x873. 10 Nov and 18 Nov AEDT.
- What the player sees: the screen stands still for 2-4 s (16.3 s once, #865), or 2-16 frames a second, when a game opens or closes back to the hub.
- Error text: "longest script 3000-3500 ms" in the report timeline.
- Where in the code: the Play hub and Simple screen worked out today's learning step once per game card.
- Status: **probably fixed, needs re-check** (2daa1f807: once per list; hub 540 to 55 ms, closing a game 727 to 170 ms). #780 #781 come from older builds and were not listed in that fix, but they show the same pattern (freeze when a shrine game opens from the list).

### 8. Freeze when a festival talk box opens

- Issues: #885 (Halloween, Aussie Corner, 3.0 s), #886 (Ngày của Bố, home, 2.2 s), #887 (Lễ Vu Lan, village, 2.6 s), #888 (Giỗ Tổ Hùng Vương, 18 frames a second).
- Version and device: v1.08, the same Windows PC, 10 Nov 7:45 am AEDT.
- What the player sees: a tap on a festival table, then a 2-3 s freeze before the talk box shows.
- Where in the code: the festival decorations are rebuilt in one long block.
  - `js/autoplay.ts` lines 551 and 556: `doFestival` calls `G.festivals.rebuild()` once before and once after every festival step (two full rebuilds per festival). This is perf group C and is **still on main**.
  - `js/festivals.ts` line 319: `refresh` (public festival list or a Studio live change) calls `build()` straight away, not `buildFree()`.
  - `js/festivals.ts` line 133: `busy()` only waits for games and stories (`.gl`, `.theatre`), not an open festival dialog.
- Status: **open, not fixed on main.** The auto play part is tester only; the `refresh` part can reach a child when Studio changes a festival.

### 9. Very slow frames in the story theatre on one Windows PC

- Issues: #870 #871 #878 #879 #881 #882 #913 #916 #926 (theatre: Chú Cuội, Thạch Sanh, Sọ Dừa, Cây khế, Thầy bói xem voi, Ba lưỡi rìu), and #897 (Tower Stack, 13 frames a second, same PC type, 1601x773).
- Version and device: v1.08, Windows Chrome with RTX 3060 Ti, 10-12 Nov AEDT. Readings of 1-6 frames a second, freezes 2.0-8.1 s.
- What the player sees: the story film stutters or stands still.
- Where in the code: unknown. The whole session on that PC was slow ("can play" 51.9 s after the tap, 4 fps at start), so the most likely cause is that machine (software drawing or throttling), not the theatre. The film player is `js/blenderfilm.ts` and `js/tales.ts`; the slow counter is `js/tester.ts`. Perf group B.
- Status: **open, cause not found.** The robot's plans (#870, #913) suggest: measure the theatre with a 4x slower processor; let auto play stretch its waits under about 5 fps; mark reports from an already slow device as "slow device".

### 10. Tester: game "did not open"

- Issues (14): #855 (oddone), #892 nemcon, #893 meochuot, #894 banhchung, #895 cacuangua, #896 blindtag, #898 #899 robot, #900 fruitparade, #901 sparklefruitbar, #902 memory, #903 sparkleorchard, #904 counting, #906 pattern.
- Version and device: v1.08, Windows PCs (several window sizes) and the Android tablet, 10-12 Nov AEDT.
- What the player sees: nothing for a child. The tester reported games it refuses on purpose for that child (not unlocked, held, tester game not open here), or asked too early while late game pictures were loading.
- Status: **probably fixed, needs re-check** (00437f08d, efe1b9b9e, c0d79461a; check `gamesopen`).

### 11. Auto play cannot play Tug of War, Hopscotch, the four towers

- Issues: #829 #832 (Kéo Co), #833 #834 (Nhảy Lò Cò), #831 (Thắp sáng cả 4 tháp quest).
- Version and device: v1.08, Windows PC; #829 seen 28 times, #831 33 times, #833 29 times.
- What the player sees: "cần giúp: tự chơi chưa biết chơi trò này" (help: auto play could not work out how to play it). Tester only.
- Status: **probably fixed, needs re-check** (7661d197e).

### 12. Report window: "Đến đó" buttons cut off

- Issues: #824, #826.
- Version and device: v1.07, Android Chrome 1600x960 (Mali-G57), 6-7 Nov AEDT.
- What the player sees: in the tester's "Báo lỗi" (report) window the last "Đến đó" (Go there) buttons of the "New to test" list fall below the window edge. Tester only.
- Status: **probably fixed, needs re-check** (owner comment 10 Dec on #824: no longer happens on main v1.08, the report window scrolls; robot branch `bugfix/play-824` not needed; check `gamesopen`). #826 has no comment but is the same problem.

### 13. Freeze making a Friends room

- Issues: #739. iPhone Safari 430x873, v1.05, 31 Oct 9:29 pm AEDT. Freeze 2.3 s in "1. Tạo phòng" (make a room).
- Status: not reproduced on v1.06 at 6x slower CPU (comment 2 Nov). Old build. Since v1.06 the room steps write timing lines. Probably stale; close if no new report.

### 14. Old slow-frame reports

- Issues: #341 (r82, macOS Chrome 1870x940, 3-17 frames a second while auto play and the report window ran, 17 Oct), #746 (v1.05, Windows Chrome 929x1129, 16 frames a second in Brisbane after a burst of auto play, 1 Nov).
- Status: old builds (perf group D). Draw-call work since then. Probably stale; check whether any v1.08 device still reports the same.

### 15. Roads look poor

- Issues: #34 (owner, 10 Oct, iPhone). Roads, dirt roads and paths do not look like the Concept D drawings (region colours).
- Where in the code: `js/roads.ts` (one shared look for every road).
- Status: on hold for Round T stage T2 (road colours). v1.04 added lamp posts, bougainvillea, gum trees and outback-orange dirt roads (2c303c24b) and rice-field dikes (0488092b8). Region colours per road are still not built.

## Suggested order for tomorrow

1. Re-check the 9 "probably fixed" bugs on a device with fresh files (clear site data, or after a VERSION bump), starting with #355 on the owner's iPhone, then the Dawn Plateau shrine and the stories. If they pass, those 93 issues can be closed in one go.
2. Fix bug 8 (festival rebuilds): one rebuild per auto play festival step, `refresh` through `buildFree`, `busy()` also counting an open dialog. Small, one or two files.
3. Decide on the version bump, so old devices get the 12 Dec files (this also lowers the risk in bug 2).
4. Bug 6 (start-up) stays the biggest open problem for every child, but it is a large World job.
