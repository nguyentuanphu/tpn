# Tester "stuck at" spots, the Opera House and auto play's unknown games, 10 Dec 2026 (AEDT)

Branch fix/world-stuck, built on fix/world-bushes. Owner, 10 Dec 2026: "read the board and GitHub and fix the bugs".

## Stuck spots (check `worldstuck`, tests/world-stuck.mts)

From each reported spot the child walks to the game's place with auto play's own walking (Watch speed, nothing flown)
and must arrive with no stuck, jump or fly. Before the fix (the same check on the bushes branch): town, plateau and
meadow failed; after: all five pass.

| Spot | Issues | Cause | Fix |
|---|---|---|---|
| Town 27,-21 (bus stop by the school road) | #884 #889 | Tester pathing: the Tây Nguyên games' place is the bus stop (busstop_1); the child stands in the narrow pocket between the shelter's glass and the stall behind it. The path finder lets every cell within 2.2 m of the start count as open, so the path went straight into the stall's wall and the child pushed against it. A child can walk out the open side. | js/autoplay.ts findPath: the start zone never includes a solid cell. |
| Market 193,121 | #840 #842 | Walks on fix/world-bushes (5 waypoints, no stuck); not reproduced. | none needed |
| Dawn Plateau -2,-83 | #830 #835 #836 | The shrine's two round stone steps (0.6 m and 1.0 m) were marked solid in the solid map, so the child could not come closer than their edge, about 5 m from the middle; the path finder then found "no way on foot". | js/world.ts: the shrine steps are platforms (walked onto, like a stage); the four pillars stay solid. Solid map key `shrinesteps1` so saved maps are made again. All 12 shrines. |
| Home garden (Trồng Cây) | #839 #841 | Walks on fix/world-bushes (the crop beds are soft plants there). | none needed |
| Meadow -102,29 | #837 | The Opera House's walk block (js/regions.ts) reached 2 m past its podium wall over the promenade and swallowed the Memory shrine (sh_memory, -104,24), which stands on that promenade: nobody could reach it. | js/regions.ts: the block stops at the podium wall (ox - 5); the 30 cm promenade is walked on. Then, by the owner's decision, the shrine moved to -114,24 (below). |

## Opera House (#838)

- Roof colour: the shells' glass walls stood at the very mouth of each shell and filled it with dark grey (#7d8f96)
  and dark brown mullions; the mouths face the road, so from where children come the roof read as grey. The glass now
  stands back under the shell (0.3 of its length, up to 1.2 m), lower (86 percent), pale (#b4bcb8), with lighter
  mullions, and the inside of the shells is cream (#ece4d2): white shells with cream rims (tools/blender/world-places.py,
  models/world/lm-opera.glb rebuilt with Blender 4.2 and gltfpack 0.20).
- Chapter 3's mist (pale spheres) stood over the roof for every child from chapter 2 on, and after chapter 3 the
  coloured sail lights glowed over it all day. Now the mist shows only while a child is in chapter 3, and the light show
  plays only at night (js/content/chapter3sydney.ts).
- Overlap: the Memory shrine stood on the Opera House promenade, against its podium
  (memory-shrine-on-opera-promenade.png); moved by the owner's decision below.

## Owner's decision (pop-up, 10 Dec 2026 AEDT)

The Memory shrine (sh_memory) stood on the Opera House promenade against its podium
(memory-shrine-on-opera-promenade.png). The owner chose the proposal: it moves 10 m west, -104,24 to -114,24, onto open
grass by the Sydney ferry pier (js/content/map.ts; the spot checked first: no solid, no water within 5 m, 6 m south of
the link_au road). The solid map key gains `memshrine1`. Markers, the map and quests find shrines by id, so they follow.
Also in docs/cores/world.md under "Owner's decisions to keep".

The other pairs in docs/world-overlap-20261210/README.md are unchanged.

## Auto play's games

- Nhảy Lò Cò (#833 #834): it tapped 6 to 10 squares at random and ran out of time; the game now tells auto play which
  square is next (playWatch.ask), mostly right like a child.
- Kéo Co (#829 #832): a think before each Pull! could never beat the village kids; Pull! is a mash plan, tapped about
  four times a second.
- Thắp sáng cả 4 tháp (#831): the quest loop now counts progress from the profile (towers, shrines, Leafies, postcards,
  orbs, quests), so the fourth tower is tried.

Pictures (phone, tablet, computer, before and after): D:\WorkSpace\meshy\review\world-stuck\ (not in the repo).
