// (owner, 10 Dec 2026 AEDT: "check whether objects overlap or intrude on other objects") The valley's bushes are scattered
// when the land is made (js/world.ts), before the houses, landmarks and stalls of the parts built later stand. Each time
// the solid map is made (js/solids.ts: after the start and again after the later parts), every bush is worked out again
// from its FIRST place: one whose leaves reach into a wall, a box collider, something solid, a road, water or a pickup
// spot steps aside by the least it needs (in 25 cm rings, at most 4 m, never into a landmark's or a town's open ground,
// js/world.ts nearPOI); one with no open ground near is left at its first place (tests/world-overlap.mts lists it).
// Bushes are soft plants, not in the solid map, so moving one changes nothing there.
// Same map, same moves: where a bush ends up depends only on its first place and on what stands on the map, never on
// where the child started, which parts were built first, where the camera is or whether the bush is faded just then. With
// every part of the valley built (js/areas.ts) the bushes stand in the same places on every load and every device.
import { THREE } from './gfx.js';
import { solidCircleHit } from './solids.js';
import { roadDist, heightAt, WATER, LEAFIES } from './world.js';
import { GATHER } from './data.js';
import { ghosted, natureCopies } from './nature-tag.js';

type Plant = THREE.InstancedMesh & { userData: { softPlant?: boolean, list?: number[][], natureClose?: string, codeMatrices?: Float32Array, codeGeo?: THREE.BufferGeometry, softFrom?: number[][] } };
type W = { plants: Plant[], solid?: Uint8Array, nearPOI?: (x: number, z: number) => boolean, boxes: { x0: number, x1: number, z0: number, z1: number, room?: boolean, bottom?: number }[], colliders: { x: number, z: number, r: number, soft?: boolean, top?: number }[] };
type Ghost = { m: THREE.Matrix4, mesh: THREE.Mesh };
const m = new THREE.Matrix4(), q = new THREE.Matrix4();
// the pickup spots a bush never stands on: the things to pick up (js/data.ts GATHER) and the hidden Leafies
const PICKUPS = [...GATHER.map(([, x, z]) => [x as number, z as number]), ...LEAFIES.map(l => [l.x, l.z])], PICK_R = 1.2;
/** the last pass: how many copies were looked at, moved, left stuck; full = made with every part of the valley built */
export const softPlantStats = { checked: 0, moved: 0, stuck: 0, passes: 0, full: false };

// (review, 11 Dec 2026) the boxes and colliders a bush can bump into, sorted once per pass into 4 m squares: a bush looks
// only at those in the squares it covers, not at every one on the map for each of its up to 384 places to try (a node
// measure with 3000 colliders and 600 boxes: about 70 microseconds a look, some 200 ms a pass). Each is kept in every
// square its own outline touches (a hair wider), so everything that could touch a bush is in a square the bush covers:
// the same test as before on fewer things, the same answer, the bushes in the same places.
const CELL = 4, PAD = 1e-6, BIG = 64; // (BIG: one wider than 64 squares a side is simply looked at every time)
type Box = W['boxes'][number]; type Col = W['colliders'][number];
export function solidLookup(world: Pick<W, 'boxes' | 'colliders'>) {
  const cells = new Map<number, { boxes: Box[], cols: Col[] }>(), wide = { boxes: [] as Box[], cols: [] as Col[] };
  const key = (i: number, j: number) => (i + 1e6) * 2e6 + (j + 1e6);
  const add = (x0: number, x1: number, z0: number, z1: number, put: (c: { boxes: Box[], cols: Col[] }) => void) => {
    const i0 = Math.floor((x0 - PAD) / CELL), i1 = Math.floor((x1 + PAD) / CELL), j0 = Math.floor((z0 - PAD) / CELL), j1 = Math.floor((z1 + PAD) / CELL);
    if (!(i1 - i0 < BIG && j1 - j0 < BIG)) { put(wide); return; } // (also NaN or endless outlines: looked at every time, as before)
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const k = key(i, j); let c = cells.get(k); if (!c) cells.set(k, c = { boxes: [], cols: [] }); put(c); }
  };
  for (const b of world.boxes) if (!b.room && b.bottom == null) add(b.x0, b.x1, b.z0, b.z1, c => c.boxes.push(b));
  for (const c of world.colliders) if (!c.soft && c.r > 0 && c.top == null) add(c.x - c.r, c.x + c.r, c.z - c.r, c.z + c.r, s => s.cols.push(c));
  const boxHit = (b: Box, x: number, z: number, r: number) => x > b.x0 - r && x < b.x1 + r && z > b.z0 - r && z < b.z1 + r;
  const colHit = (c: Col, x: number, z: number, r: number) => Math.hypot(c.x - x, c.z - z) < c.r + r;
  return (x: number, z: number, r: number) => {
    if (wide.boxes.some(b => boxHit(b, x, z, r)) || wide.cols.some(c => colHit(c, x, z, r))) return true;
    const i0 = Math.floor((x - r) / CELL), i1 = Math.floor((x + r) / CELL), j0 = Math.floor((z - r) / CELL), j1 = Math.floor((z + r) / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const c = cells.get(key(i, j)); if (!c) continue;
      if (c.boxes.some(b => boxHit(b, x, z, r)) || c.cols.some(o => colHit(o, x, z, r))) return true;
    }
    return false;
  };
}

export function settleSoftPlants(world: W, full = false) {
  const onPickup = (x: number, z: number, r: number) => PICKUPS.some(([px, pz]) => Math.hypot(px - x, pz - z) < PICK_R + r);
  const near = solidLookup(world);
  const blocked = (x: number, z: number, r: number) => solidCircleHit(world, x, z, r)
    || near(x, z, r)
    || (() => { const d = roadDist(x, z); return !!d.road && d.d < d.road.w / 2 + r; })()
    || heightAt(x, z) < WATER + .3
    || onPickup(x, z, r);
  // (a place it steps to is also clear of the open ground js/world.ts keeps for landmarks, towns and clearings; its first
  // place may be there on purpose, a roadside bougainvillea in a town)
  const poi = world.nearPOI || (() => false);
  let checked = 0, moved = 0, stuck = 0;
  for (const im of world.plants) {
    if (!im.userData.softPlant || !im.userData.list || im.userData.natureClose || !im.isInstancedMesh) continue;
    const g = im.userData.codeGeo || im.geometry; if (!g.boundingBox) g.computeBoundingBox();
    const half = Math.max(g.boundingBox.max.x - g.boundingBox.min.x, g.boundingBox.max.z - g.boundingBox.min.z) / 2;
    const list = im.userData.list, from = im.userData.softFrom || (im.userData.softFrom = list.map(s => [s[0], s[1], s[2]]));
    // every copy's place as first made, kept apart from what is drawn now (a copy drawn close up or faded is a point in its
    // tile: js/world-nature.ts and js/seethrough.ts read their places from here)
    const cm = im.userData.codeMatrices || (im.userData.codeMatrices = (() => {
      const a = new Float32Array(im.instanceMatrix.array as Float32Array);
      list.forEach((_, i) => { const gh = ghosted.get(im.id + ':' + i) as Ghost | undefined; if (gh) gh.m.toArray(a, i * 16); });
      return a;
    })());
    let any = false;
    list.forEach((s, i) => {
      checked++;
      const r = half * (s[4] || 1) * .7, [x, y, z] = from[i];
      let to: number[] = [x, y, z];
      if (blocked(x, z, r)) {
        let at: number[] = null;
        for (let d = .25; d <= 4 && !at; d += .25) for (let k = 0; k < 24; k++) { const a = k / 24 * Math.PI * 2, nx = x + Math.cos(a) * d, nz = z + Math.sin(a) * d; if (Math.abs(heightAt(nx, nz) - heightAt(x, z)) < .8 && !blocked(nx, nz, r) && !poi(nx, nz)) { at = [nx, nz]; break; } }
        if (at) { to = [at[0], heightAt(at[0], at[1]) - .1, at[1]]; moved++; } else stuck++;
      }
      if (to[0] === s[0] && to[1] === s[1] && to[2] === s[2]) return;
      // from where it is drawn now to its new place: its tile (also the point it is shrunk to while drawn close up), its
      // first place, the close-up mesh drawing it, and its see-through ghost
      q.makeTranslation(to[0] - s[0], to[1] - s[1], to[2] - s[2]); s[0] = to[0]; s[1] = to[1]; s[2] = to[2]; any = true;
      const key = im.id + ':' + i, gh = ghosted.get(key) as Ghost | undefined;
      im.getMatrixAt(i, m); if (Math.hypot(m.elements[0], m.elements[1], m.elements[2]) > 0) { m.premultiply(q); im.setMatrixAt(i, m); im.instanceMatrix.needsUpdate = true; }
      m.fromArray(cm, i * 16); m.premultiply(q); m.toArray(cm, i * 16);
      if (gh) { gh.m.premultiply(q); gh.mesh.matrix.copy(gh.m); gh.mesh.matrixWorld.copy(gh.m); }
      const c = natureCopies.at ? natureCopies.at(im, i) as { mesh: THREE.InstancedMesh, j: number } | null : null;
      if (c && !gh) { c.mesh.setMatrixAt(c.j, m); c.mesh.instanceMatrix.needsUpdate = true; c.mesh.computeBoundingSphere(); }
    });
    if (any) im.computeBoundingSphere();
  }
  Object.assign(softPlantStats, { checked, moved, stuck, passes: softPlantStats.passes + 1, full });
  return softPlantStats;
}
