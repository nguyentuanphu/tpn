# World bushes and overlaps, 10 Dec 2026 (AEDT)

Branch fix/world-bushes. Owner report: bushes still block the child and do not fade;
objects sit on top of or into other objects.

## Cause

- The scatter bush tiles (world.ts) were InstancedMesh copies taller than 1.4 m, so
  solids.ts stamped them into the solid map. Nothing marked them as soft plants.
- Roadside bougainvillea (roads.ts) had a hard collider and was not in `world.plants`,
  so seethrough.ts never faded it. Fruit bushes (gather.ts) had a hard collider too.
- seethrough.ts tested the camera line at the bush middle height only, so from the
  normal high camera the line passed over the bush and nothing faded. Close-up nature
  models (world-nature.ts) were drawn over the faded copy, so even a faded copy stayed
  visible.
- Scatter trees and rocks were placed with no spacing, and bushes could land inside a
  house, a stall or a road.

## What changed

- Soft plants: `userData.softPlant` on scatter bushes, bougainvillea, fruit bushes,
  flower patches and crop beds. solids.ts skips them; their colliders carry `soft` and
  `W.collide` skips those. House front bushes (villa, cottage) are `softSpots` holes in
  the house solid, and town.ts uses the house `feet` boxes instead of one big box.
- Fade: seethrough.ts tests the lowest point of the bush edge on the camera line and
  also raycasts nearby plant copies, including the close-up models (hooks in
  nature-tag.ts: `ghosted`, `natureCopies`). A faded copy is hidden in the tile and in
  the close-up overlay while its ghost is shown.
- Spacing: world.ts steps scatter trunks and rocks apart (at most two small nudges;
  dropped if no free spot). Bamboo clumps may still touch each other.
- softplants.ts: after every solid map, every soft plant copy is worked out again from
  its first place. One that sits in a wall, a solid box, a hard collider, a road, water or
  a pickup spot (the things to pick up and the hidden Leafies) steps to the nearest free
  spot (0.25 m rings, up to 4 m) that is also clear of the landmark and town ground
  world.ts keeps trees out of (`W.nearPOI`). Faded copies are moved too (their ghost
  moves with them), and so is a copy drawn close up (its close-up mesh slot).
- Same map, same moves (review fix, 10 Dec 2026 AEDT, evening): the result depends only
  on the first places and on what stands on the map, not on the child's start, the order
  the parts of the valley were built in, the camera or which bush is faded. With every
  part built, the bushes stand in the same places on every load and device.
- Scatter trunk spacing looks only at the trunks in the 3 x 3 cells of 5 m round a spot
  (the same first-placed trunk as the old full list, so the same trees: checked by the
  tree lists' hash, HEAD and new world.ts identical).
- Fruit bushes and crop beds (soft plants of their own, not instanced) also fade when
  they hide the child's body or legs (seethrough.ts: lines to the body and knees).
- Nothing with a name or a place on the map was moved.

## Checks

- tests/world-overlap.mts (check `worldoverlap`, the --strict run): footprints on a
  0.5 m grid, read once every part is built and the bushes are settled for the last
  time, with the child at home; animated things (looked at twice, 0.8 s apart),
  festival decorations (they come and go with the dates) and walking sellers are left
  out. Fails on any pair or road item not in known.json. `SV_START=x,z` starts the
  child elsewhere: from home and from -186,0 the list is identical, line for line.
- tests/world-bushes.mts (check `worldbushes`): walks through a bush, a bougainvillea
  and a fruit bush and checks each one fades, on phone, tablet and computer sizes; fails
  when any is missing, blocks or stays solid. Alone it draws on the GPU.
- Full list: overlaps-20261210.txt (D3 map, 1428 objects, 107 pairs, 13 road items).
  The first list (131 pairs) also had festival decorations and animated things in it.
  Before the fix there were about 191 pairs and 14 road items.

## Left for the owner (places on the map, not moved)

Buildings and stalls that overlap each other:
- thing near sh_memory @-104,24 x thing @-99,20 (29 m2), both also on asphalt link_au
- house villa @9,-42 x thing near drive_75 @15,-29
- house village @227,-46 x statue @222,-44
- house tube on Two Homes Street: -3,-42 x 2,-42 and x -8,-40
- house raised @-9,-16 x house home8 @-3,-17
- house china x fs4 and sing4
- stall nuocmia x bike_81 and drive_75; busstop_4 parts
- lv area things around 194,-38

On roads or footpaths:
- dirt uluru_track: thing @-197,63 (21 m2)
- asphalt vn_south: thing @153,38 (19 m2)
- asphalt mountain: things @114,-174 and @-87,-174 (6.5 m2 each), pine @73,-176
- asphalt ring: bush @83,67 (0.25 m2, soft, walk-through)
- footpath quay_melbourne: Nana Joan's footy house @-114,135 (7.5 m2), thing @-123,130
- footpath lv_pond: thing @199,-36; footpath sg_quay: thing @139,156
- dirt village_lane: thing near v_k_trongnuoc @174,-42 (5 m2)

Trees and rocks touching structures (small, kept for the owner's call):
round @184,96, round @202,4, round @21,-48 x house brick, rock @7,-48 x villa,
rock @187,137, rock @-67,-208.

Soft plants that still touch a structure footprint (they are walk-through and fade,
so they do not block): bush @163,-116, bush @-165,-52, bush @-106,-147,
softplant @-113,-223, softplant @170,-17, softplant @91,-105 (see overlaps-20261210.txt
for the current list).

Scatter pines and bamboo that still touch each other (31 small pairs, mostly under
3 m2) are in the list; they are the same seeded spots and only their canopies meet.
