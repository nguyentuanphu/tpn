// (owner, 10 Dec 2026 AEDT: "check whether objects overlap or intrude on other objects") Every object placed in the valley
// (every region and every part built after the start: they are all one map, js/content/map.ts), each tree, bush and rock
// copy, and every house, landmark, stall, fence and prop: its footprint is what it has between 25 cm and 2 m above the
// ground under it (so a tree's trunk, not its leaves, and not flat paths, mats or decks), on a 0.5 m grid, with what its
// walls close in counted as inside it. Two objects sharing ground are listed (map, ids, positions, how much), and every
// object standing on a road or footpath. Left out: things that move (people, animals, cars, boats, and anything that bobs, turns or swings: it is looked at twice, a
// moment apart, as js/solids.ts does), the roads themselves,
// Blender models standing in for a code shape (the code shape is counted), and things lifted off the ground (a pot on a
// table, a lantern over a street: they rest on or hang from something on purpose).
// It is read once every part of the valley is built and the bushes have stepped out of walls for the last time
// (js/softplants.ts), so the list is the same whatever the child's start (SV_START=x,z puts the first child there).
// Usage (the page server on SV_URL): node world-overlap.mts [out.json]. Prints the list; with --strict, exits 1 when a
// pair is not in docs/world-overlap-20261210/known.json (the ones left for the owner). Check `worldoverlap` (tests/run.mts)
// is the --strict run.
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
import { chromium, type Browser } from 'playwright';
import { open, clear } from './harness.mts';
type Obj = { id: string, kind: string, x: number, z: number, w: number, d: number, h: number, lift: number, cells: number };
type Pair = { a: string, b: string, kindA: string, kindB: string, cells: number, share: number, at: [number, number], ax: [number, number], bx: [number, number] };
type Road = { id: string, kind: string, road: string, roadKind: string, cells: number, at: [number, number] };
export async function worldOverlap(b: Browser, { url = undefined as string | undefined, start = '' } = {}) {
  let res: { objects: Obj[], pairs: Pair[], roads: Road[], ms: number, map: string, settled?: unknown };
  // (the first child starts at x,z: the parts of the valley are built nearest that spot first)
  const pre = start ? new Function(`try { const p = JSON.parse(localStorage.getItem('sv2_profiles') || '[]'); if (p[0]) { p[0].pos = { x: ${+start.split(',')[0]}, z: ${+start.split(',')[1]} }; localStorage.setItem('sv2_profiles', JSON.stringify(p)); } } catch (e) { }`) as () => void : null;
  const P = await open(b, { w: 800, h: 600, ...(url ? { url } : {}), pre });
  try {
  await clear(P.page);
  // every part built (tests/harness.mts start), then the solid map made with all of them and the bushes settled on it
  await P.page.waitForFunction(async () => { const S = await import(String('/js/softplants.js')) as any; return S.softPlantStats.full; }, null, { timeout: 180000, polling: 1000 });
  // and the child at the same spot every time (home on the plateau, looking north), so what turns to face the child or the
  // camera (a postcard stand) is measured the same way whatever the start
  await P.page.evaluate(async () => { const G = (window as any).__sv, WM = await import(String('/js/world.js')) as any, h = G.heroes[0]; h.goal = null; h.place(WM.PLATEAU.x - 3, WM.PLATEAU.z - 4); h.camYaw = 0; h.manualCamT = 1e3; });
  await P.page.waitForTimeout(2500);
  res = await P.page.evaluate(async () => {
    const G = (window as any).__sv, W = G.world, t0 = performance.now(); await G.solidsReady;
    const { THREE, WORLD_TAGS } = await import(String('/js/gfx.js')) as any, M = await import(String('/js/content/map.js')) as any, WM = await import(String('/js/world.js')) as any;
    const scene = G.scene, CELL = .5, HALF = M.WORLD.size / 2, N = Math.round(HALF * 2 / CELL), LO = .25, HI = 2;
    const tagOf = new Map<any, string>(); for (const [o, name] of WORLD_TAGS) tagOf.set(o, name);
    const gcache = new Float32Array(N * N).fill(NaN), ground = (x: number, z: number) => { const i = Math.floor((x + HALF) / CELL), j = Math.floor((z + HALF) / CELL); if (i < 0 || j < 0 || i >= N || j >= N) return W.groundAt(x, z); const k = j * N + i; let g = gcache[k]; if (g !== g) g = gcache[k] = W.groundAt(i * CELL - HALF + CELL / 2, j * CELL - HALF + CELL / 2); return g; };
    const boats = new Set<any>(); ((G.ferries && G.ferries.ferries) || []).forEach((F: any) => F.model.traverse((o: any) => boats.add(o)));
    const skip = (o: any) => { for (let p = o; p && p !== scene; p = p.parent) { const u = p.userData || {}; if (u.avatar || u.road || u.walk || u.moving || u.outline || u.natureClose || u.fallback || u.critter || u.rig || u.festDecor || boats.has(p)) return true; } return false; };
    // the objects: each top-level thing in the scene (a house and all its parts), and each copy of a tree, bush or rock
    type Item = { id: string, kind: string, meshes: { o: any, m?: any }[] };
    const items: Item[] = [], byRoot = new Map<any, Item>(), named = (o: any) => { for (let p = o; p && p !== scene; p = p.parent) { const t = tagOf.get(p); if (t) return t; } return ''; };
    const m4 = new THREE.Matrix4(), mi = new THREE.Matrix4();
    scene.updateMatrixWorld(true);
    const was = new Map<any, any>(); scene.traverse((o: any) => { if (o.isMesh) was.set(o, o.matrixWorld.clone()); });
    await new Promise(r => setTimeout(r, 800)); scene.updateMatrixWorld(true);
    scene.traverse((o: any) => {
      if (!o.isMesh || o === W.terrain || skip(o) || !was.has(o) || !was.get(o).equals(o.matrixWorld)) return;
      const mt = o.material; if (!mt || (Array.isArray(mt) ? mt.every((x: any) => x.transparent) : mt.transparent)) return; // water, glass, verges
      const g = o.userData.codeGeo || o.geometry; if (!g || !g.attributes.position) return;
      if (o.isInstancedMesh) {
        const list = o.userData.list, kind = o.userData.kind || o.userData.natureModel || 'instanced';
        if (!list) { if (!g.boundingBox) g.computeBoundingBox(); if (g.boundingBox.max.y - g.boundingBox.min.y < 1.4) return; } // grass, flowers, reeds
        const n = list ? list.length : o.count;
        for (let i = 0; i < n; i++) { if (o.userData.codeMatrices) mi.fromArray(o.userData.codeMatrices, i * 16); else o.getMatrixAt(i, mi); const m = new THREE.Matrix4().multiplyMatrices(o.matrixWorld, mi); if (Math.hypot(m.elements[0], m.elements[1], m.elements[2]) < 1e-3) continue; items.push({ id: kind, kind: (o.userData.softPlant ? 'soft:' : 'plant:') + kind, meshes: [{ o, m }] }); }
        return;
      }
      let r = o; while (r.parent && r.parent !== scene) r = r.parent;
      let it = byRoot.get(r);
      if (!it) { const t = named(o) || r.name || o.userData.natureModel || (r.userData.softPlant ? 'softplant' : '') || ''; it = { id: t || 'thing', kind: r.userData.softPlant ? 'soft:' + (t || 'plant') : (t ? t.split('-')[0] : 'thing'), meshes: [] }; byRoot.set(r, it); items.push(it); }
      it.meshes.push({ o });
    });
    // stamp each item's footprint
    const owner = new Int32Array(N * N).fill(-1), more = new Map<number, number[]>(), seen = new Int32Array(N * N).fill(-1);
    const a = new THREE.Vector3(), bb = new THREE.Vector3(), c = new THREE.Vector3();
    const objs: any[] = [], cellsOf: number[][] = [];
    items.forEach((it, idx) => {
      // a tree's trunk (below its lowest branches), not its crown; everything else up to 2 m
      const HI = /^plant:(round|apple|pine|snowpine|palm|bamboo|tree)/.test(it.kind) ? 1.2 : 2;
      const mine: number[] = []; let minY = 1e9, maxY = -1e9, x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
      for (const { o, m } of it.meshes) {
        const g = o.userData.codeGeo || o.geometry, pos = g.attributes.position, ix = g.index, count = ix ? ix.count : pos.count;
        m4.copy(m || o.matrixWorld);
        for (let t = 0; t < count; t += 3) {
          a.fromBufferAttribute(pos, ix ? ix.getX(t) : t).applyMatrix4(m4); bb.fromBufferAttribute(pos, ix ? ix.getX(t + 1) : t + 1).applyMatrix4(m4); c.fromBufferAttribute(pos, ix ? ix.getX(t + 2) : t + 2).applyMatrix4(m4);
          const gx = (a.x + bb.x + c.x) / 3, gz = (a.z + bb.z + c.z) / 3, g0 = ground(gx, gz), ymin = Math.min(a.y, bb.y, c.y), ymax = Math.max(a.y, bb.y, c.y);
          minY = Math.min(minY, ymin - g0); maxY = Math.max(maxY, ymax - g0);
          if (ymax < g0 + LO - 1 || ymin > g0 + HI + 1) continue;
          const e1 = Math.hypot(bb.x - a.x, bb.y - a.y, bb.z - a.z), e2 = Math.hypot(c.x - a.x, c.y - a.y, c.z - a.z), n = Math.min(80, Math.ceil(Math.max(e1, e2) / .25));
          for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) {
            const u = i / n, v = j / n, x = a.x + (bb.x - a.x) * u + (c.x - a.x) * v, y = a.y + (bb.y - a.y) * u + (c.y - a.y) * v, z = a.z + (bb.z - a.z) * u + (c.z - a.z) * v;
            const ci = Math.floor((x + HALF) / CELL), cj = Math.floor((z + HALF) / CELL); if (!(ci >= 0 && cj >= 0 && ci < N && cj < N)) continue; // (also NaN: a broken vertex)
            const k = cj * N + ci; if (seen[k] === idx) continue;
            const gg = ground(x, z); if (y < gg + LO || y > gg + HI) continue;
            seen[k] = idx; mine.push(k); x0 = Math.min(x0, ci); x1 = Math.max(x1, ci); z0 = Math.min(z0, cj); z1 = Math.max(z1, cj);
          }
        }
      }
      // what its walls close in is inside it too (flood the free cells from the edge of its box)
      if (mine.length && (x1 - x0 + 3) * (z1 - z0 + 3) < 40000) {
        const W2 = x1 - x0 + 3, H2 = z1 - z0 + 3, box = new Uint8Array(W2 * H2), q: number[] = [];
        for (const k of mine) box[((Math.floor(k / N) - z0 + 1) * W2) + (k % N) - x0 + 1] = 1;
        const push = (p: number) => { if (!box[p]) { box[p] = 2; q.push(p); } };
        push(0); while (q.length) { const p = q.pop(), px = p % W2, pz = (p - px) / W2; if (px > 0) push(p - 1); if (px < W2 - 1) push(p + 1); if (pz > 0) push(p - W2); if (pz < H2 - 1) push(p + W2); }
        for (let p = 0; p < box.length; p++) if (!box[p]) { const px = p % W2, pz = (p - px) / W2, ci = px + x0 - 1, cj = pz + z0 - 1, k = cj * N + ci; if (ci >= 0 && cj >= 0 && ci < N && cj < N && seen[k] !== idx) { seen[k] = idx; mine.push(k); } }
      }
      const cx = ((x0 + x1) / 2 + .5) * CELL - HALF, cz = ((z0 + z1) / 2 + .5) * CELL - HALF;
      if (it.id === 'thing') { const hs = (W.houses || []).find((q: any) => Math.hypot(q.x - cx, q.z - cz) < 3); if (hs) it.id = 'house ' + (hs.kind || '') + (hs.info && hs.info.name ? ' ' + hs.info.name[0] : ''); }
      if (it.id === 'thing') { const u = it.meshes[0].o; let r = u; while (r.parent && r.parent !== scene) r = r.parent; const keys = Object.keys(r.userData || {}).concat(Object.keys(u.userData || {})).filter(k => !/^(outline|codeGeo|natureOn)$/.test(k)); if (keys.length) it.id = 'thing[' + [...new Set(keys)].slice(0, 3).join(',') + ']'; else if (u.geometry && u.geometry.name) it.id = 'thing[' + u.geometry.name + ']'; }
      if ((x1 - x0) * CELL > 60 || (z1 - z0) * CELL > 60) it.id = 'merged ' + it.id + ' (' + ((x1 - x0) * CELL).toFixed(0) + 'x' + ((z1 - z0) * CELL).toFixed(0) + ' m)';
      if (it.id.startsWith('thing')) { let best = 4, nm = ''; for (const q of G.interactables) { if (!Number.isFinite(q.x) || q.walks) continue; const dd = Math.hypot(q.x - cx, q.z - cz); if (dd < best) { best = dd; nm = q.id; } } for (const s of W.stalls || []) { const dd = Math.hypot(s.x - cx, s.z - cz); if (dd < Math.min(best, 2.5)) { best = dd; nm = 'stall ' + s.id; } } if (nm) it.id = it.id + ' near ' + nm; }
      objs.push({ id: it.id + '@' + Math.round(cx) + ',' + Math.round(cz), kind: it.kind, x: +cx.toFixed(1), z: +cz.toFixed(1), w: +((x1 - x0 + 1) * CELL).toFixed(1), d: +((z1 - z0 + 1) * CELL).toFixed(1), h: +maxY.toFixed(2), lift: +minY.toFixed(2), cells: mine.length });
      cellsOf.push(mine);
      for (const k of mine) { if (owner[k] < 0) owner[k] = idx; else { let l = more.get(k); if (!l) more.set(k, l = [owner[k]]); l.push(idx); } }
    });
    // pairs that share ground
    const pairs = new Map<string, { a: number, b: number, n: number, sx: number, sz: number }>();
    for (const [k, l] of more) for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) {
      const A = Math.min(l[i], l[j]), B = Math.max(l[i], l[j]), key = A + ',' + B; let p = pairs.get(key); if (!p) pairs.set(key, p = { a: A, b: B, n: 0, sx: 0, sz: 0 });
      p.n++; p.sx += (k % N + .5) * CELL - HALF; p.sz += (Math.floor(k / N) + .5) * CELL - HALF;
    }
    const broken = [...pairs.values()].filter(p => !objs[p.a] || !objs[p.b]).slice(0, 5).map(p => [p.a, p.b, p.n]);
    if (broken.length) return { broken, nObjs: objs.length, nItems: items.length } as any;
    const out = [...pairs.values()].map(p => ({ a: objs[p.a].id, b: objs[p.b].id, kindA: objs[p.a].kind, kindB: objs[p.b].kind, cells: p.n, share: +(p.n / Math.max(1, Math.min(objs[p.a].cells, objs[p.b].cells))).toFixed(2), at: [+(p.sx / p.n).toFixed(1), +(p.sz / p.n).toFixed(1)], ax: [objs[p.a].x, objs[p.a].z], bx: [objs[p.b].x, objs[p.b].z], liftA: objs[p.a].lift, liftB: objs[p.b].lift }));
    // on a road or footpath (the middle of a cell inside the road's width, short of its edge by 20 cm)
    const roads: any[] = [];
    objs.forEach((o, i) => {
      if (o.lift > .3) return;
      let n = 0, sx = 0, sz = 0, road = null;
      for (const k of cellsOf[i]) { const x = (k % N + .5) * CELL - HALF, z = (Math.floor(k / N) + .5) * CELL - HALF, rd = WM.roadDist(x, z); if (rd && rd.road && rd.d < rd.road.w / 2 - .2) { n++; sx += x; sz += z; road = rd.road; } }
      if (n) roads.push({ id: o.id, kind: o.kind, road: road.id, roadKind: road.kind, cells: n, at: [+(sx / n).toFixed(1), +(sz / n).toFixed(1)] });
    });
    const S = await import(String('/js/softplants.js')) as any;
    // every soft plant copy where it stands now (to the centimetre), as one line per copy sorted, and a short hash of it all
    const spots: string[] = []; for (const im of W.plants) if (im.userData.softPlant && im.userData.list && !im.userData.natureClose) for (const q of im.userData.list) spots.push(q[0].toFixed(2) + ',' + q[2].toFixed(2));
    spots.sort(); let hash = 0; const txt = spots.join(';'); for (let i = 0; i < txt.length; i++) hash = (hash * 31 + txt.charCodeAt(i)) | 0;
    return { objects: objs, pairs: out, roads, ms: Math.round(performance.now() - t0), map: M.MAP_VERSION, settled: { ...S.softPlantStats, copies: spots.length, hash: (hash >>> 0).toString(36) } };
  });
  } finally { await P.ctx.close(); }
  if ((res as any).broken) throw new Error('BROKEN ' + JSON.stringify(res));
  // intended combinations: something lifted off the ground rests on or hangs from the other; bushes and flowers among
  // other plants (a meadow is like that)
  const soft = (k: string) => k.startsWith('soft:') || /^plant:(bush|flower|grass)/.test(k);
  const plant = (k: string) => k.startsWith('plant:') || k.startsWith('soft:');
  const pairs = res.pairs.filter(p => (p as any).liftA <= .3 && (p as any).liftB <= .3 && !(plant(p.kindA) && plant(p.kindB) && (soft(p.kindA) || soft(p.kindB))));
  pairs.sort((p, q) => q.cells - p.cells);
  return { map: res.map, objects: res.objects.length, ms: res.ms, settled: res.settled, pairs, roads: res.roads };
}
// the pairs and road items not in docs/world-overlap-20261210/known.json (the ones left for the owner)
export function newOverlaps(report: Awaited<ReturnType<typeof worldOverlap>>) {
  const known = JSON.parse(fs.readFileSync(new globalThis.URL('../docs/world-overlap-20261210/known.json', import.meta.url), 'utf8')) as { pairs: string[], roads: string[] };
  const newPairs = report.pairs.filter(p => !known.pairs.includes(p.a + ' x ' + p.b) && !known.pairs.includes(p.b + ' x ' + p.a));
  const newRoads = report.roads.filter(r => !known.roads.includes(r.id + ' on ' + r.road));
  return { newPairs, newRoads };
}
/** check `worldoverlap`: nothing overlaps or stands on a road beyond the owner's known list */
export async function worldOverlapCheck(b: Browser) {
  const report = await worldOverlap(b);
  fs.mkdirSync('out', { recursive: true }); fs.writeFileSync('out/world-overlap.json', JSON.stringify(report, null, 1) + '\n');
  const { newPairs, newRoads } = newOverlaps(report);
  if (newPairs.length || newRoads.length) throw new Error(`not in docs/world-overlap-20261210/known.json: ${[...newPairs.map(p => `${p.a} x ${p.b} (${p.cells * .25} m2 at ${p.at})`), ...newRoads.map(r => `${r.id} on ${r.road}`)].slice(0, 12).join('; ')}${newPairs.length + newRoads.length > 12 ? ' ...' : ''} (out/world-overlap.json)`);
  return `${report.objects} objects: ${report.pairs.length} overlapping pairs and ${report.roads.length} on roads, all on the owner's known list`;
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const args = process.argv.slice(2), strict = args.includes('--strict'), outFile = args.find(a => !a.startsWith('--')) || 'out/world-overlap.json';
  const gpu = process.env.SV_GPU !== '0';
  const b = await chromium.launch({ args: gpu ? ['--use-angle=d3d11'] : ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  let report: Awaited<ReturnType<typeof worldOverlap>>;
  try { report = await worldOverlap(b, { url: process.env.SV_URL || 'http://localhost:8805/', start: process.env.SV_START || '' }); }
  catch (e) { console.log(String((e as Error).message || e)); process.exit(2); }
  finally { await b.close(); }
  fs.mkdirSync(outFile.replace(/[\\/][^\\/]*$/, '') || '.', { recursive: true });
  fs.writeFileSync(outFile, JSON.stringify(report, null, 1) + '\n');
  console.log(`map ${report.map}: ${report.objects} objects, ${report.pairs.length} overlapping pairs, ${report.roads.length} on roads/footpaths (bushes: ${JSON.stringify(report.settled)})`);
  for (const p of report.pairs) console.log(`  overlap ${p.cells * .25} m2 (${Math.round(p.share * 100)}%) at ${p.at}: ${p.a} [${p.ax}] x ${p.b} [${p.bx}]`);
  for (const r of report.roads) console.log(`  on ${r.roadKind} ${r.road}: ${r.id} ${r.cells * .25} m2 at ${r.at}`);
  if (strict) { const n = newOverlaps(report); if (n.newPairs.length || n.newRoads.length) { console.log('NEW:', JSON.stringify(n, null, 1)); process.exit(1); } }
}
