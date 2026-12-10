// (owner, 10 Dec 2026 AEDT: "check whether objects overlap or intrude on other objects") The valley's bushes are scattered
// when the land is made (js/world.ts), before the houses, landmarks and stalls of the parts built later stand. Once the
// solid map is made (js/solids.ts: after the start and again after the later parts), a bush whose leaves reach into a
// wall, a box collider, something solid or a road steps aside by the least it needs (in 25 cm rings, at most 4 m); one
// with no open ground near is left where it is (tests/world-overlap.mts lists it). Bushes are soft plants, not in the
// solid map, so moving one changes nothing there. Same map, same moves, on every device.
import { THREE } from './gfx.js';
import { solidCircleHit } from './solids.js';
import { roadDist, heightAt, WATER } from './world.js';
import { ghosted } from './nature-tag.js';

type Plant = THREE.InstancedMesh & { userData: { softPlant?: boolean, list?: number[][], natureClose?: string, codeMatrices?: Float32Array, codeGeo?: THREE.BufferGeometry } };
type W = { plants: Plant[], solid?: Uint8Array, boxes: { x0: number, x1: number, z0: number, z1: number, room?: boolean, bottom?: number }[], colliders: { x: number, z: number, r: number, soft?: boolean, top?: number }[] };
const m = new THREE.Matrix4(), q = new THREE.Matrix4();
export const softPlantStats = { checked: 0, moved: 0, stuck: 0 };

export function settleSoftPlants(world: W) {
  const blocked = (x: number, z: number, r: number) => solidCircleHit(world, x, z, r)
    || world.boxes.some(b => !b.room && b.bottom == null && x > b.x0 - r && x < b.x1 + r && z > b.z0 - r && z < b.z1 + r)
    || world.colliders.some(c => !c.soft && c.r > 0 && c.top == null && Math.hypot(c.x - x, c.z - z) < c.r + r)
    || (() => { const d = roadDist(x, z); return !!d.road && d.d < d.road.w / 2 + r; })()
    || heightAt(x, z) < WATER + .3;
  let checked = 0, moved = 0, stuck = 0;
  for (const im of world.plants) {
    if (!im.userData.softPlant || !im.userData.list || im.userData.natureClose || !im.isInstancedMesh) continue;
    const g = im.userData.codeGeo || im.geometry; if (!g.boundingBox) g.computeBoundingBox();
    const half = Math.max(g.boundingBox.max.x - g.boundingBox.min.x, g.boundingBox.max.z - g.boundingBox.min.z) / 2;
    im.userData.list.forEach((s, i) => {
      checked++;
      const r = half * (s[4] || 1) * .7, x = s[0], z = s[2];
      if (ghosted.has(im.id + ':' + i) || !blocked(x, z, r)) return; // (a see-through copy keeps its place until it is solid again)
      let to: number[] = null;
      for (let d = .25; d <= 4 && !to; d += .25) for (let k = 0; k < 24; k++) { const a = k / 24 * Math.PI * 2, nx = x + Math.cos(a) * d, nz = z + Math.sin(a) * d; if (Math.abs(heightAt(nx, nz) - heightAt(x, z)) < .8 && !blocked(nx, nz, r)) { to = [nx, nz]; break; } }
      if (!to) { stuck++; return; }
      const dy = heightAt(to[0], to[1]) - .1 - s[1]; s[0] = to[0]; s[2] = to[1]; s[1] += dy; moved++;
      // its place in the tile (unless it is shrunk to a point there: drawn close up or see-through), and its first place
      q.makeTranslation(to[0] - x, dy, to[1] - z);
      im.getMatrixAt(i, m); if (Math.hypot(m.elements[4], m.elements[5], m.elements[6]) > 1e-3) { m.premultiply(q); im.setMatrixAt(i, m); im.instanceMatrix.needsUpdate = true; }
      const cm = im.userData.codeMatrices; if (cm) { m.fromArray(cm, i * 16); m.premultiply(q); m.toArray(cm, i * 16); }
    });
    im.computeBoundingSphere();
  }
  Object.assign(softPlantStats, { checked, moved, stuck });
  return softPlantStats;
}
