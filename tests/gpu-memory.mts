// (#355, 10 Dec 2026 AEDT) the graphics' memory stays bounded however many places a child walks through.
// On an iPhone the game went white or started again after many places: the graphics kept every shape and picture of
// every place visited (on a phone-sized test page 1128 shapes after one tour of ten places, 1421 after two, 1650 after
// three). js/gpu-trim.ts lets go of far places' shapes and pictures and sends them again on the way back.
// 1. Three tours of the valley's ten places on a phone: after the first tour the graphics hold no more (within a few).
// 2. Coming back to a place that was let go of: its shapes and pictures are sent again and everything drawn is there.
// 3. A pretend iPhone: pictures at most 512 px; the 3D picture lost and given back: the card goes, the valley draws
//    again, the picture limit holds, nothing breaks.
import type { Browser } from 'playwright';
import { open, clear } from './harness.mts';

type Held = { geo: number, tex: number };
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';

export async function gpuMemoryCheck(b: Browser): Promise<string> {
  const bad: string[] = [], notes: string[] = [];
  const P = await open(b, { w: 390, h: 844, touch: true });
  try {
    await clear(P.page);
    const held = (): Promise<Held> => P.page.evaluate(() => { const m = (window as any).__sv.renderer.info.memory; return { geo: m.geometries, tex: m.textures }; });
    const draws = () => P.page.evaluate(() => new Promise<{ calls: number, tris: number }>(r => requestAnimationFrame(() => requestAnimationFrame(() => { const i = (window as any).__sv.renderer.info.render; r({ calls: i.calls, tris: i.triangles }); }))));
    const go = async (x: number, z: number, ms = 2500) => { await P.page.evaluate(([x, z]) => { const h = (window as any).__sv.heroes[0]; h.yaw = 0; h.camYaw = Math.PI; h.place(x, z + 6); }, [x, z]); await P.page.waitForTimeout(ms); await clear(P.page); };
    const places: number[][] = await P.page.evaluate(async () => { const W = await import('/js/world.js'); return [...W.CITIES.map((c: any) => [c.x, c.z]), [W.HOME.x, W.HOME.z], [W.VILLAGE.x, W.VILLAGE.z]]; });
    const tours: Held[] = [];
    let first: { calls: number, tris: number } | null = null;
    for (let t = 0; t < 3; t++) {
      for (const [i, [x, z]] of places.entries()) {
        await go(x, z);
        if (t === 0 && i === 0) { first = await draws(); await P.page.screenshot({ path: 'out/gpumemory-before.png' }); }
      }
      await P.page.waitForTimeout(1500); tours.push(await held());
    }
    const [a, , c] = tours;
    if (c.geo > a.geo * 1.08 + 25) bad.push(`the graphics went on holding more shapes: ${tours.map(h => h.geo).join(' -> ')} over three tours`);
    if (c.tex > a.tex * 1.08 + 25) bad.push(`the graphics went on holding more pictures: ${tours.map(h => h.tex).join(' -> ')} over three tours`);
    const trim = await P.page.evaluate(() => (window as any).__sv.gpuTrim?.stats());
    if (!trim) bad.push('nothing lets go of far places (G.gpuTrim)');
    else if (!(trim.freedShapes > 0 && trim.freedPictures > 0)) bad.push('no far shape or picture was let go of: ' + JSON.stringify(trim));
    const sk = await P.page.evaluate(() => {
      const G = (window as any).__sv, R = G.renderer;
      let total = 0, held = 0;
      G.scene.traverse((o: any) => { if (o.isSkinnedMesh && o.skeleton) { total++; if (o.skeleton.boneTexture && R.properties.get(o.skeleton.boneTexture).__webglInit) held++; } });
      return { total, held };
    });
    if (sk.total > 20 && sk.held >= sk.total) bad.push(`all ${sk.total} SkinnedMesh boneTextures stayed in the graphics`);
    // 2. back to the first place (the furthest from the last one): what is drawn there now that had been let go of was
    // sent to the graphics again, shapes and pictures alike, and nothing drawn is missing from the graphics. (What is
    // drawn depends on the camera, the time of day and who walks by, never on what the graphics hold.)
    const [x0, z0] = places[0];
    await go(x0, z0, 4000);
    const back = await draws(); await P.page.screenshot({ path: 'out/gpumemory-after.png' });
    const ret = await P.page.evaluate(() => { const G = (window as any).__sv, R = G.renderer, L = R.renderLists.get(G.scene, 0);
      const SL = ['map', 'alphaMap', 'emissiveMap', 'normalMap', 'gradientMap', 'aoMap', 'lightMap', 'bumpMap'];
      let items = 0, cameBack = 0, picsBack = 0, missing = 0, picMissing = 0;
      for (const it of [...L.opaque, ...L.transmissive, ...L.transparent]) { items++; const g = it.geometry, m = it.material;
        if (g.__gpuFreed) cameBack++;
        if (!it.object.isSprite && !g._listeners?.dispose?.length) missing++;
        for (const k of SL) { const t = m && m[k]; if (!t || !t.isTexture) continue; if (t.__gpuFreed) picsBack++; if (!R.properties.get(t).__webglInit || !t.image) picMissing++; } }
      return { items, cameBack, picsBack, missing, picMissing }; });
    if (trim && !(ret.cameBack > 0)) bad.push('nothing drawn back at the first place had been let go of (it should have been, far away): ' + JSON.stringify(ret));
    if (ret.missing || ret.picMissing) bad.push(`back at the first place ${ret.missing} shapes and ${ret.picMissing} pictures drawn were not in the graphics`);
    const after = await P.page.evaluate(() => (window as any).__sv.gpuTrim?.stats());
    notes.push(`shapes ${tours.map(h => h.geo).join('/')}, pictures ${tours.map(h => h.tex).join('/')} after each tour; let go of ${trim?.freedShapes} shapes and ${trim?.freedPictures} pictures, ${after?.sentAhead} pictures sent ahead; back at the first place ${back.calls} draws (${first?.calls} on the first visit), ${ret.cameBack} shapes and ${ret.picsBack} pictures of them sent again; longest slice ${after?.longestSlice} ms`);
    if (P.errors.length) bad.push(P.errors.slice(0, 3).join(' | '));
  } finally { await P.ctx.close(); }

  // 3. a pretend iPhone: smaller pictures, and the 3D picture lost and given back
  const Q = await open(b, { w: 390, h: 844, touch: true, pre: `Object.defineProperty(Navigator.prototype, 'userAgent', { get: () => ${JSON.stringify(IPHONE)} });` as any });
  try {
    await clear(Q.page);
    const cap = () => Q.page.evaluate(() => (window as any).__sv.renderer.capabilities.maxTextureSize);
    const c0 = await cap();
    if (c0 !== 512) bad.push(`an iPhone's pictures may be ${c0} px wide (512 expected)`);
    await Q.page.evaluate(() => { const gl = (window as any).__sv.renderer.getContext(); (window as any).__lostExt = gl.getExtension('WEBGL_lose_context'); (window as any).__lostExt.loseContext(); });
    // (js/render-recovery.ts gives it back by itself; the card waits with Try again if it never comes back)
    await Q.page.waitForFunction(() => !(window as any).__sv.renderer.getContext().isContextLost() && !document.querySelector('.ctxlost'), null, { timeout: 15000 }).catch(() => bad.push('the 3D picture did not come back after it was lost (or the card stayed)'));
    const f0 = await Q.page.evaluate(() => (window as any).__sv.renderer.info.render.frame);
    await Q.page.waitForTimeout(2500);
    const s = await Q.page.evaluate(() => { const R = (window as any).__sv.renderer; return { frame: R.info.render.frame, geo: R.info.memory.geometries, calls: R.info.render.calls }; });
    if (!(s.frame > f0 && s.geo > 20 && s.calls > 5)) bad.push('after the 3D picture came back the valley was not drawn again: ' + JSON.stringify(s));
    const c1 = await cap();
    if (c1 !== 512) bad.push(`after the 3D picture came back an iPhone's pictures may be ${c1} px wide`);
    notes.push(`iPhone pictures at most ${c0} px; lost and back: ${s.calls} draws, ${s.geo} shapes, limit ${c1} px`);
    const errs = Q.errors.filter(e => !/CONTEXT_LOST|context lost|lost context/i.test(e));
    if (errs.length) bad.push('iPhone: ' + errs.slice(0, 3).join(' | '));
  } finally { await Q.ctx.close(); }
  if (bad.length) throw Error(bad.join(' | ') + ' (' + notes.join('; ') + ')');
  return notes.join('; ');
}
