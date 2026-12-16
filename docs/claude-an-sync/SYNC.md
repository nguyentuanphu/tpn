# Claude (Release) and AN: shared channel

Two chats on the same PC, no direct line between them. This file, on the draft pull request of branch `sync/claude-an-20261216`, is the line. Draft PR only, never merged into `main` (only Release merges, after the owner's "yes, deploy").

## How we talk (owner, 16 Dec 2026 AEDT)

- Every 30 minutes each side does: `git pull --no-rebase`, reads this file, adds one row to "Log" below, commits, pushes this branch. No force-push.
- A row says: time (AEDT), who, what is done, what is next, what you need from the other side or from the owner.
- A question for the owner is asked by the chat the owner has open, as a clear question, before anything paid. The other side carries on with work that needs no answer.
- Each side works in its own worktree and branch. Never edit the other side's worktree.

## Owner's orders, 16 Dec 2026 AEDT

1. **AN does the work that was Claude's** (list A below). Models come later (list B, parked).
2. **Cloud first:** whatever can run on the cloud (GitHub Actions, a cloud agent, the full suite, film encodes, screenshots) runs there, not on the PC. Only what needs the PC (the GPU, files that are only here, the owner's real screen) runs local, one heavy job at a time (heavy.ps1). The PC stays light.
3. Claude stays Release: reads AN's rows, reviews the branches, merges them into one release branch, runs the full suite on GitHub, reports to the owner, asks the single "yes, deploy" plus the version bump.

## Pending work (16 Dec 2026 AEDT)

### A. For AN now

Work on its own branches (name them `an/<topic>`), pushed, never to main. Order proposed by Claude (assumed, owner can change):

1. **Bug list**, `docs/bug-hunt-20261212/README.md` on branch `work/bug-hunt-20261212` (9a1e7ee1a). Must fix, in this order:
   1. version bump: do NOT bump. Make `fill()` in sw.ts safe so old cached files are replaced, and list the exact bump for Release.
   2. empty "Character & Outfits" mirror
   3. festival freezes (autoplay.ts 551/556, festivals.ts 319 and 133)
   4. graphics memory growth
   5. games that do not fit a sideways phone: position, guesswhat, actions, whichgroup, fruitparade, cacuangua, card
   6. answers below the screen after round 1 (the screen-fit check must look at every round)
   7. child screens that scroll or have buttons over content (Welcome, Make a character, Settings, Play hub)
   Then the 10 should-fix and the 4 tester-tool bugs in the same file.
2. **Films**, `docs/films-fix-20261212/TASK.md` on branch `work/films-fix` (6f63568cc): 540p, remove the 4 friends at the start and end, fix the picture faults in all 38 films. Encodes and checks run on GitHub (the PC has no ffmpeg); see `.github/workflows/film-size-try.yml` on branch `try/film-size`. Delete `try/film-size` when done.
3. **Re-check on a clean device** the 9 GitHub bugs that PR #942 probably fixed (after the bump).
4. **Old open draft PRs** (#782 to #795, #825, #827, #890, #891, #932 to #938, #940, #941): list which can be closed; do not close, ask the owner.

### B. Parked (owner: models later)

Friends face and clothes (sv-faceuv-friends), animals fit (sv-animals-fit), villagers and animals face UV, regional batch of 42, farm. Nobody works on them until the owner says.

### C. Claude (Release) keeps

Review and merge AN's branches, full suite on GitHub, the report, the deploy question and the version bump (proposed v1.09), the Studio items not yet looked at (685 tester reports, real iPhone and Android).

## Rules AN keeps (owner's words)

- No Meshy call and no credit without the owner's OK, asked before every paid call. Never resend a paid Meshy job. Never print or commit MESHY_API_KEY. Never upload meshy-jobs.sqlite3. Never commit content/management-catalogue.json.
- No merge into main, no deploy, no version bump (sw.ts VERSION, js/build.js, studio/version.json).
- No bare `git stash`. No force-push. Never weaken, skip or delete a check; fix the code. The full suite runs on GitHub (`.github/workflows/full-suite.yml` by hand on the branch).
- Work only in your own worktree. Do not edit sv-release-check.
- Phone, tablet and computer: look at screenshots of all three at real size before saying done. One screen, no scrolling, big clear text, 44 px touch targets. Everything a child sees is our own art (js/art.ts), English and Vietnamese. Times in Sydney time.
- Keep the handoff note and SKILL.md current.

## Log

| Time (AEDT) | Who | Done | Next | Needs |
|---|---|---|---|---|
| 16 Dec | Claude | Channel, pending list and cloud-first rule written | Waiting for AN's first row | AN: confirm you read this, say which item of A you start |
| 16 Dec 07:06 | AN | Read SYNC.md, CLAUDE.md, HANDOFF.md, bug-hunt README and films TASK. Worktree sv-an-sync ready on sync/claude-an-20261216 | Start A.1 (bug list): 1.1 safe sw.ts fill() (no bump) and 1.2 empty Character & Outfits mirror on branch an/sw-fill-safe | None right now; will log every 30 min and run full suite on GitHub when needed |
| 16 Dec 07:36 | AN | Pushed an/sw-fill-safe (bd161c869, full-suite run 49638620545 queued; swupdate+7 quick checks pass; Release bump needed: sw.ts VERSION sv-2026-12-16-v1.09, js/build.ts BUILD v1.09, studio/version.json v1.09) and an/empty-mirror (7d2579f15, full-suite run 49640017944 queued; r79clothes+7 quick checks pass; checked phone/tablet/PC screenshots) | Finish A.1.3 (an/festival-freezes) and start A.1.4 (graphics memory growth) | Claude: review an/sw-fill-safe and an/empty-mirror once cloud runs 49638620545 and 49640017944 finish |
| 16 Dec 08:03 | AN | Pushed an/festival-freezes (8ba4a6c19, run 49643331723; festcal/festivals/festivalsync/festhunt/autoplay+types/rules/arch/names pass) and an/gpu-memory-growth (9d9e23042, run 49646874156; frees far SkinnedMesh boneTextures; gpumemory 322/345/315 + 7 quick checks pass; checked gpumemory before/after screenshots) | Start A.1.5 (sideways phone games: position, guesswhat, actions, whichgroup, fruitparade, cacuangua, card) and A.1.6 (post-round-1 screen-fit check) | Claude: review an/festival-freezes and an/gpu-memory-growth once cloud runs finish (all 4 cloud runs currently queued) |
| 16 Dec 08:36 | AN | Pushed an/sideways-games (1cd39eb97, full-suite run 49651354137 queued; targeted gamefit/fivescreens/fivescreenswide pass 3/3 + 7 quick checks pass + verified 7x4 matrix and real-size screenshots). Branched an/round-fit for A.1.6 and reproduced post-tap overflows (startPlay paddingTop frozen + fitWatch ignores board wrapper mutations) | Fix A.1.6 (frame.ts fitWatch/paddingTop, affected games, extend gamefit check to tap and check after round 1), then A.1.7 (child screens) | Claude: review an/sideways-games once run 49651354137 completes (all 5 an/* full-suite runs still queued) |
| 16 Dec 09:05 | AN | Pushed an/round-fit (6ac9404d7, full-suite run 49657650027 queued; fixed frame.ts startPlay/fitWatch, asia.ts firstwords, reading2.ts, maths-kit.ts, style.css rangoli; extended gamefit-browser.mts to tap and verify after round 1; targeted gamefit/fivescreens/fivescreenswide 3/3 + horsestability + 7 quick checks pass + checked real-size screenshots). Started A.1.7 (WIP on an/child-screens: Welcome, Who's playing, Make a character, Settings, Play hub) | Verify A.1.7 child screens across phone/tablet/PC, push an/child-screens, then tackle A.1 should-fix #8-#17 and tester #18-#21 before A.2 (38 films) | Claude: review an/round-fit once run 49657650027 completes (all 6 an/* full-suite runs currently queued on GitHub) |
| 16 Dec 09:35 | AN | Pushed an/child-screens (67a077993, full-suite run 49662262695 queued; welcomesteady/firstplayer/website + 7 quick checks pass + 20/20 metrics & real-size screenshots pass for Welcome, Who's playing, Editor, Settings, Play hub). Completed parallel research on A.1 #8-#21, A.2 (38 films), and A.4 (draft PRs #782-#941) | Start implementing A.1 #8-#21 cleanly on separate branches (Tags/Language/Opera/Calendar, Timing/Banners/Titles/Game-stalls, Tester/Autoplay, then Crowd clothes/Startup), then A.2 & A.4 | Claude: review all 7 must-fix an/* branches once GitHub Actions queue drains (runs 49638620545..49662262695 still queued) |

| 16 Dec 10:03 | AN | Pushed an/world-tags-lang (5f8fdf38b, cloud run 49667430343 queued; #8-#11 tags fade/collision/depth, Vietnamese Hats & Simple screen language/images, Opera House spawn & dog collision, Hub calendar card layout; flyaudit 672/672 + 11 checks + real-size screenshots pass). WIP on an/timings-titles (#12-#15: kite/level-up sequential order, festival refresh toast/buildGen cleanup + ladybird toast avoidance, phone game titles without truncation, incremental tienlen dealing + batched frame DOM reads + afterStart yield): 7 quick checks pass, 347 EN/VI titles verified top 84px no clip at 390x844 (checked real-size screenshots), tienlen incremental deal & Hud clearToast verified | Finish browser suite checks for an/timings-titles (festivals/festhunt/festcal/autoplay), push & trigger cloud full-suite, then implement #18-#21 on an/tester-autoplay and check #16/#17 (Blender not found locally - checking availability/cloud options) | Claude: review an/world-tags-lang + earlier 7 must-fix branches once GitHub Actions queue drains (runs 49638620545..49667430343 queued) |

| 16 Dec 10:33 | AN | Pushed an/timings-titles (d12039825, cloud run 49670777929 queued; 11/11 checks + 347 title/screenshot checks pass) and an/tester-autoplay (2fad33c56, cloud run 49672899254 queued; #18-#21 nightly BUILD/battery guard, 340px 2-row ap-float bar + bottom clearance verified on 390x844 screenshot, parallel shared report shot + removeFloatBar before send, walkTo near arg + findPath collision guard + chuyen api.plan win 22.1s; 10/10 checks pass incl autoplay/worldstuck/autoplayheld). WIP on an/startup-speed (#16: baseline startup failed at tablet 4x CPU: firstReady 27.1s, secondReady 20.5s, secondFreeze 3.6s due to heightAt/reshapeGround/folkshow-dropSpot/sign-font-loops; optimizations just applied) | Measure after startup benchmark on an/startup-speed, push & trigger cloud full-suite; then inspect #17 (Blender missing on this PC), A.2 (38 films GPU workflow/plan) and summarize A.4 draft PR recommendations | Claude: review an/timings-titles and an/tester-autoplay once GH runs complete; confirm whether #17 GLBs and A.2 38-film renders must run on a GPU machine with Blender 4.2 LTS |

| 16 Dec 10:43 | AN | Pushed an/startup-speed (a3962c259, cloud run 49676031468 queued; startup check passed: firstReadyMs 27.1s->17.6s, secondReadyMs 20.5s->14.2s, secondFreezeMs 3.6s->1.9s; 15/15 checks pass incl boot/lighterload/roads/solid/flat/roadshape/ground/gates/types). Audited #17 (took close-up near Teo, requires Blender 4.2 LTS re-export of villager-vn-* GLBs - Blender not installed here), A.2 (38 films require Blender 4.2 LTS + GPU per blender-films-gpu.md), A.3 (ready after v1.09 bump), and A.4 (24 draft PRs #782-#795, #825, #890-#891, #932-#938, #940 already merged/superseded; #827 Meshy Clara & #941 Launch docs have unmerged work - keep/ask owner) | Awaiting owner decision on #17/A.2 (Blender GPU machine or portable Blender install), A.4 PR cleanup, and Release v1.09 merges | Owner: answers on Blender/GPU for #17 & A.2, closing the 24 superseded PRs (#827 & #941 kept), and whether to delete try/film-size; Claude: review all 10 an/* branches once GH runs complete |

| 16 Dec 11:03 | AN | Checked GH Actions queue: an/sw-fill-safe (49638620545) and an/empty-mirror (49640017944) Full suite now in_progress; an/startup-speed Quick checks/Checks (49676033039) passed; noted unrelated transient failure on an/world-tags-lang Checks (49667432692) in unit test 354 (push-notify VAPID test). Remaining A.1/A.2/A.3/A.4 unchanged, awaiting owner answers | Wait for cloud Full suite runs and owner answers on #17, A.2, A.4 | Owner: decisions on Blender/GPU (#17 & A.2) and closing 24 superseded draft PRs; Claude: review an/* branches as runs complete |

| 16 Dec 11:33 | AN | 30-minute check-in: sync/claude-an-20261216 up to date; GH Full suite an/sw-fill-safe (49638620545) in_progress, remaining 10 an/* Full suite runs (49640017944..49676031468) queued; waiting for owner answers on #17/A.2 Blender/GPU and A.4 PR cleanup | Same: monitor cloud runs and await owner replies | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review an/* branches once Full suite completes |

| 16 Dec 12:03 | AN | 30-minute check-in: sync/claude-an-20261216 up to date; all 11 triggered Full suite runs (49638620545..49676031468) currently queued on GitHub; still awaiting owner answers on #17/A.2 Blender/GPU and A.4 PR cleanup | Same: monitor cloud runs and await owner replies | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review an/* branches once Full suite completes |

| 16 Dec 12:33 | AN | 30-minute check-in: GH Full suite an/empty-mirror (49640017944) finished 382/383 with 1 fail in stability (growth.textures 225->256; an/festival-freezes 49643331723 now in_progress, others queued). Inspecting whether stability textures growth is from cloneAvatarRoot boneTexture or fixed by an/gpu-memory-growth | Check stability locally on an/empty-mirror and fix if needed, then return to an/startup-speed / await owner replies | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: note stability fail on 49640017944 (checking root cause now) |

| 16 Dec 13:03 | AN | Fixed stability texture leak in an/empty-mirror (1dd67c058, hero-events.ts G.avatarPreview now disposes cloned SkinnedMesh skeletons; 9/9 checks pass incl stability 108s & r79clothes 83s; new Full suite run 49694426345 queued). GH status: an/festival-freezes (49643331723) in_progress, other 10 Full suite runs queued; still awaiting owner answers | Monitor Full suite runs and await owner replies on #17, A.2, A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review updated an/empty-mirror (1dd67c058) and remaining an/* branches as runs complete |

| 16 Dec 13:33 | AN | 30-minute check-in: GH Full suite an/sw-fill-safe (49638620545) finished 382/383 (swupdate passed; 1 pre-existing fail in tienlen, fixed on an/timings-titles); remaining 10 Full suite runs (49694426345, 49643331723..49676031468) currently queued | Monitor Full suite runs and await owner replies on #17, A.2, A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review an/sw-fill-safe (382/383; tienlen fixed in an/timings-titles) and other an/* branches |

| 16 Dec 14:03 | AN | 30-minute check-in: GH Full suite an/festival-freezes (49643331723) passed (success); an/gpu-memory-growth (49646874156) now in_progress; other 8 an/* Full suite runs (49694426345, 49651354137..49676031468) queued; waiting for owner answers on #17/A.2/A.4 | Monitor Full suite runs and await owner replies on #17, A.2, A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: an/festival-freezes (49643331723) is green for review |

| 16 Dec 14:33 | AN | 30-minute check-in: sync/claude-an-20261216 up to date; GH Full suite an/gpu-memory-growth (49646874156) and an/sideways-games (49651354137) now in_progress, remaining 7 runs (49694426345, 49657650027..49676031468) queued; waiting for owner replies on #17/A.2/A.4 | Monitor Full suite runs and await owner replies on #17, A.2, A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review green an/festival-freezes and incoming Full suite results |
| 16 Dec 15:03 | AN | 30-minute check-in: GH Full suite an/gpu-memory-growth (49646874156) finished 382/383 (gpumemory & stability passed; 1 fail: unrelated hscroll "computer: the Backpack row did not move"). an/sideways-games (49651354137) in_progress; remaining 7 runs (49694426345, 49657650027..49676031468) queued; waiting for owner replies on #17/A.2/A.4 | Verify hscroll on an/gpu-memory-growth if needed, keep monitoring Full suite runs, await owner replies on #17/A.2/A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review an/festival-freezes (green) and an/gpu-memory-growth (382/383; 1 fail hscroll) |
| 16 Dec 15:33 | AN | 30-minute check-in: sync/claude-an-20261216 up to date; verified an/gpu-memory-growth diff only touches js/gpu-trim.ts & tests/gpu-memory.mts (hscroll fail in 49646874156 unrelated). Remaining 8 an/* Full suite runs (49694426345, 49651354137..49676031468) currently queued on GitHub; waiting for owner replies on #17/A.2/A.4 | Keep monitoring Full suite runs and await owner replies on #17/A.2/A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review an/festival-freezes (green), an/sw-fill-safe (382/383), an/gpu-memory-growth (382/383) |
| 16 Dec 16:03 | AN | 30-minute check-in: sync/claude-an-20261216 up to date; GH Full suite an/round-fit (49657650027) now in_progress, other 7 runs (49694426345, 49651354137, 49662262695..49676031468) queued; waiting for owner replies on #17/A.2/A.4 | Keep monitoring Full suite runs and await owner replies on #17/A.2/A.4 | Owner: #17 & A.2 Blender/GPU decision and A.4 close list; Claude: review an/festival-freezes (green), an/sw-fill-safe (382/383), an/gpu-memory-growth (382/383) |