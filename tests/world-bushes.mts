// (owner, 10 Dec 2026 AEDT: "bushes still cannot be walked through and do not fade") Proof in a real browser drawing on the
// GPU: on a phone, a tablet and a computer, the child walks straight through a valley bush, a roadside bougainvillea and
// a fruit bush, and stands behind a bush with the camera on its far side (the bush fades). With SV_BEFORE=<folder>, the
// game's js files found in that folder are served instead (the code before the fix), for the before pictures.
// Usage (the page server on SV_URL): node world-bushes.mts [outFolder]
import fs from 'node:fs';
import path from 'node:path';
import { chromium, type BrowserContext } from 'playwright';
import { open, clear } from './harness.mts';
const URL = process.env.SV_URL || 'http://localhost:8805/', BEFORE = process.env.SV_BEFORE || '';
const OUT = process.argv[2] || 'out/world-bushes', tag = BEFORE ? 'before' : 'after';
fs.mkdirSync(OUT, { recursive: true });
const route = BEFORE ? async (ctx: BrowserContext) => {
  for (const f of fs.readdirSync(BEFORE).filter(f => f.endsWith('.js'))) await ctx.route('**/js/' + f, r => r.fulfill({ path: path.join(BEFORE, f), contentType: 'text/javascript' }));
} : null;
const b = await chromium.launch({ args: ['--use-angle=d3d11', '--autoplay-policy=no-user-gesture-required'] });
const results: Record<string, unknown> = {};
try {
  for (const [name, w, h, touch] of [['phone', 390, 844, true], ['tablet', 820, 1180, true], ['computer', 1280, 800, false]] as [string, number, number, boolean][]) {
    const P = await open(b, { w, h, url: URL, fast: false, touch, route });
    await clear(P.page);
    // the bushes to try: the same ones before and after (chosen without the solid map)
    const pick = await P.page.evaluate(async () => {
      const G = (window as any).__sv, W = G.world; await G.solidsReady; const WM = await import(String('/js/world.js')) as any;
      const h = G.heroes[0], hard = W.colliders.filter((c: any) => !c.soft);
      const open = (x: number, z: number, r: number) => !hard.some((c: any) => Math.hypot(c.x - x, c.z - z) < c.r + r) && !W.boxes.some((q: any) => x > q.x0 - r && x < q.x1 + r && z > q.z0 - r && z < q.z1 + r);
      const flat = (x: number, z: number) => { const g = W.groundAt(x, z); return [[4, 0], [-4, 0], [0, 4], [0, -4]].every(([dx, dz]) => Math.abs(W.groundAt(x + dx, z + dz) - g) < .6); };
      const copies = (kind: string, nature?: string) => W.plants.filter((im: any) => im.userData.kind === kind && !im.userData.natureClose && (!nature || im.userData.natureModel === nature)).flatMap((im: any) => im.userData.list.map((s: number[]) => ({ x: s[0], z: s[2], s: s[4] })));
      const others = W.plants.filter((im: any) => im.userData.list && !im.userData.natureClose).flatMap((im: any) => im.userData.list.map((s: number[]) => [s[0], s[2]]));
      const good = (c: { x: number, z: number }) => open(c.x, c.z, 5) && flat(c.x, c.z) && WM.roadDist(c.x, c.z).d > 7 && !others.some(([x, z]: number[]) => (x !== c.x || z !== c.z) && Math.hypot(x - c.x, z - c.z) < 5);
      const near = (list: any[]) => list.filter(good).sort((p: any, q: any) => Math.hypot(p.x - h.pos.x, p.z - h.pos.z) - Math.hypot(q.x - h.pos.x, q.z - h.pos.z))[0] || null;
      const roadOk = (c: { x: number, z: number }) => open(c.x, c.z, 2.5) && flat(c.x, c.z);
      const boug = copies('bush', 'bush-bougainvillea').filter(roadOk)[0] || null;
      let fruit = null; G.scene.traverse((o: any) => { if (!fruit && o.userData.softPlant && o.isGroup) { const it = G.interactables.find((i: any) => /^wf/.test(i.id) && Math.hypot(i.x - o.position.x, i.z - o.position.z) < .1); if (it && open(o.position.x, o.position.z, 2.5)) fruit = { x: o.position.x, z: o.position.z }; } });
      if (!fruit) { const it = G.interactables.find((i: any) => /^wf/.test(i.id) && open(i.x, i.z, 2.5)); if (it) fruit = { x: it.x, z: it.z }; }
      return { bush: near(copies('bush', 'bush')), boug, fruit };
    });
    const out: Record<string, unknown> = { pick };
    // walk straight through: from 4 m west to 4 m east, by tapping the far side (the child's own walking, the real colliders)
    const walk = async (key: string, c: { x: number, z: number } | null, shot: boolean) => {
      if (!c) { out[key] = 'none found'; return; }
      await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; h.place(x - 4, z); h.camYaw = 0; h.manualCamT = 1e3; h.goal = { x: x + 4, z }; }, c);
      const track: number[] = [];
      for (let k = 0; k < 18; k++) {
        await P.page.waitForTimeout(250);
        const r = await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; h.camYaw = 0; return [h.pos.x - x, h.pos.z - z]; }, c);
        track.push(+r[0].toFixed(2)); if (shot && k === 5) await P.page.screenshot({ path: `${OUT}/${name}-${tag}-walk-${key}.png` });
      }
      const end = await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; return { dx: +(h.pos.x - x).toFixed(2), dz: +(h.pos.z - z).toFixed(2), solid: G.world.solidAt(x, z) }; }, c);
      out[key] = { ...end, through: end.dx > 2.5, minDx: Math.min(...track), maxDx: Math.max(...track) };
    };
    await walk('bush', pick.bush, true);
    await walk('bougainvillea', pick.boug, true);
    await walk('fruitbush', pick.fruit, false);
    // the fade: the child stands 2 m east of the bush, the camera looks from the west (the bush between them)
    for (const [key, c] of [['bush', pick.bush], ['bougainvillea', pick.boug]] as [string, { x: number, z: number } | null][]) {
      if (!c) continue;
      await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; h.goal = null; h.place(x + 2, z); h.camYaw = -Math.PI / 2; h.manualCamT = 1e3; }, c);
      await P.page.waitForTimeout(1500);
      const f = await P.page.evaluate(({ x, z }) => {
        const G = (window as any).__sv, h = G.heroes[0]; h.camYaw = -Math.PI / 2;
        let ghost = 0, op = 1; G.scene.traverse((o: any) => { if (o.isMesh && !o.isInstancedMesh && o.userData.noCam && o.material && o.material.transparent && Math.hypot(o.matrixWorld.elements[12] - x, o.matrixWorld.elements[14] - z) < .2) { ghost++; op = Math.min(op, o.material.opacity); } });
        return { active: G.seeThrough.active(), ghost, opacity: +op.toFixed(2), cam: [+(h.camPos.x - x).toFixed(1), +(h.camPos.y - G.world.groundAt(x, z)).toFixed(1), +(h.camPos.z - z).toFixed(1)], view: h.view, closeUp: G.closeUp };
      }, c);
      await P.page.screenshot({ path: `${OUT}/${name}-${tag}-fade-${key}.png` });
      out['fade-' + key] = { ...f, faded: f.ghost > 0 && f.opacity < .5 };
    }
    out.errors = P.errors;
    results[name] = out; console.log(name, JSON.stringify(out));
    await P.ctx.close();
  }
} finally { await b.close(); fs.writeFileSync(`${OUT}/${tag}.json`, JSON.stringify(results, null, 1) + '\n'); }
