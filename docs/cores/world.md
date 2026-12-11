# World core

**You build the 3D valley:** the land and water, the roads, the buildings and villages, the real landmarks, the
people, animals and vehicles standing in it, what is solid, and how fast it draws.

## You own
- Land and water: `js/world.js`, `js/worldcache.js`, `js/worldedit.js`, `js/gfx.js`, `js/weather.js`, `js/ferry.js`, `js/kite.js`
- Roads: `js/roads.js`
- Places and buildings: `js/regions.js`, `js/regionsites.js`, `js/cities.js`, `js/town.js`, `js/suburbs.js`, `js/lotus.js`, `js/heritage.js`, `js/asia.js`, `js/houses.js`, `js/homes.js`, `js/myhouse.js`, `js/places.js`, `js/showcase.js`
- People, animals and things in the world: `js/chatter.js`, `js/hawkers.js`, `js/vendors.js`, `js/animals.js`, `js/pets.js`, `js/farm.js`, `js/gather.js`, `js/snacks.js`, `js/folkshow.js` (where the folk shows stand; what they play belongs to Play)
- Moving about: `js/player.js`, `js/input.js`, `js/solids.js`, the camera code in `js/main.js` (`cycleView`, `zoomBy`, its block)
- Checks on the world: `js/validate.js`, `tests/world-audit.mjs`
- The real landmarks' data: `js/realworld.js` `REAL` (where each landmark is); the photo viewer itself is Kid UI's
- Traffic and wires: `js/traffic.js` (cars, buses and bikes on the roads), `js/powerlines.js`

## Hard rules (docs/ARCHITECTURE.md §9.3 to §9.5)
WORLD-001…012, ROAD-001…013 (roads ≤ 8 % asphalt and 12 % dirt, smooth, junctions 60–120°, gates on road ends,
nothing standing on a road), BUILDING-001…005 (level ground under every building, roofs aligned, doors reachable),
NPC-001…002, ANIMAL-001, VEH-001, RIVER-001…003, PERF-001…005 (draw-call budget, world caching and the other speed rules).
Read the full wording in §9 before changing anything they cover.

## Checks you run
`boot spill features camera roads flat roadshape solid ground resume migrate village validate walkaway mapcoords unit perf phone`
Plus `node tests/world-audit.mjs` after moving buildings, land or roads.

**Round T: the map file.** Every world position lives in `js/content/map.js` (places with anchors, roads, bridges, waters,
landmarks, shrines, towers, Leafies, boats). A builder places its things as an offset from its place's anchor
(`TOWN.x + 4`, `landmarkAt('opera')`), never at a position written as plain numbers (`mapcoords`). Bridges run along x or
z; `bridgeAt`, `bridgeBox`, `waterAt`, `waterDist` in `js/world.js` work for any of them. A new layout gets a new
`MAP_VERSION` (saved spots and Studio content follow it: `migrate`).

## Talks to
- **Play**: where each game's host and each festival stands (`js/content/activities.js` is Play's; positions are yours).
- **Kid UI**: the map in the Pad, the region name banner, the Simple screen's places list (`PLACE_AREAS`).
- **Voice & Audio**: which music plays in which area (`VN_AREAS` in `js/content/songs.js`): tell them when an area is renamed.
- **Studio**: the Map and building page edits `content/custom.json` "world" through `js/worldedit.js`: keep its format.

## Owner's decisions to keep
- Flat villages; roads never steeper than 8 % (dirt 12 %); the reef and Hạ Long sit inside the lake on ground under the water (round N).
- Houses and objects are solid; the camera stays calm near houses and trees.
- Phones draw the valley 30 times a second and nothing behind full-screen pages (round O, battery).
- Hội làng (round S, `js/hoilang.js`): a festival pole (cây nêu with flags, one merged mesh and a 0.4 m collider) on clear
  ground off the roads 4–14 m from each games board. The parade walks the nearest non-footpath road within 30 m of the
  singer's stage, 3.4 m to one side of its middle (on the verge, out of the traffic), up to 20 m each way; with no road
  it circles the stage. The 9 people are built once and reused, visible only at the village nearest a child while an
  event is on.
- Surprises (round S, `js/surprises.js`): placed with `G.clearSpot` off the roads (`w/2 + 1.5 m`, G5) and off the water;
  the rainbow lotus floats on Lotus Village's lotus pond; at most one in the valley at a time, removed when found.
- (owner, 10 Oct AEST) Asphalt roads are 6.4 m wide (rule R1 / ROAD-001, was 5.2 m), from the Concept D drawings; `ROAD_WIDTH` in `js/content/map.js`.
- (owner, 10 Oct AEST) The Concept D map in `docs/concept-d/index.html` is the approved valley; Round T places every town, river, bridge and road where it shows them.
- (owner, 19 Oct AEDT) Work for #369 gate view occlusion and streaming proceeds on branch `core/world` (worktree `D:\WorkSpace\Sparkle-Valley.worktrees\world`), preserving world coordinates, colliders, and camera restoration.
- (owner, 10 Dec 2026 AEDT, pop-up, #837 #838) The Memory shrine (sh_memory) moves about 10 m west off the Opera House
  promenade, onto open grass by the Sydney ferry pier: -104, 24 to -114, 24 (`js/content/map.ts` SHRINES; branch
  fix/world-stuck, docs/world-stuck-20261210/).
- (owner, 19 Oct AEDT) Allowed minimal Windows runner fix in `tests/suite.mjs` using `fileURLToPath` for absolute path resolution.

## Progress notes
- **20 Oct 2026 AEDT (Single Unified Round):**
  - **Gate #369 Camera Occlusion:** Hanoi gate view obstruction resolved. Gate signs tagged with `userData.camOccluder = true` in `js/roads.ts`, and `js/seethrough.ts` updated to track active original materials in an `originals` WeakMap so raycast-faded meshes are correctly refreshed and restored without collider or geometry degradation.
  - **Checks:** `gateview` (pass, 53s), `camera` (pass, 77s, 215/220 clear), `phone` (pass, 188s across phone, tablet, computer).
  - **Bug #86 (Village Well):** Completed architectural audit of village well mesh, interaction triggers, and memory spikes for Core-Play. The well 3D geometry in `js/lotus.js` is static and merged with zero runtime heap growth. The reported iOS Safari reload is a WebKit Jetsam/OOM crash caused by simultaneous Web Audio buffer decoding, speech synthesis, modal DOM storybook layout (`showQuestTale()`), and camera transitions during the `c1_well` quest step. Detailed guidance documented for Core-Play.
