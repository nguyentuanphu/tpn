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

export function settleSoftPlants(world: W, full = false) {
  const onPickup = (x: number, z: number, r: number) => PICKUPS.some(([px, pz]) => Math.hypot(px - x, pz - z) < PICK_R + r);
  const blocked = (x: number, z: number, r: number) => solidCircleHit(world, x, z, r)
    || world.boxes.some(b => !b.room && b.bottom == null && x > b.x0 - r && x < b.x1 + r && z > b.z0 - r && z < b.z1 + r)
    || world.colliders.some(c => !c.soft && c.r > 0 && c.top == null && Math.hypot(c.x - x, c.z - z) < c.r + r)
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
