// (owner, 10 Dec 2026 AEDT: "bushes still cannot be walked through and do not fade") On a phone, a tablet and a computer
// the child walks straight through a valley bush, a roadside bougainvillea and a fruit bush (the child's own walking and
// the real colliders), and stands behind each with the camera on its far side: the bush in the way fades. The check fails
// when any of them is missing, blocks the child or stays solid in the camera's way. Check `worldbushes` (tests/run.mts).
// Alone (the page server on SV_URL, drawn on the GPU): node world-bushes.mts [outFolder]. With SV_BEFORE=<folder>, the
// game's js files found in that folder are served instead (the code before the fix), for the before pictures (those
// runs only print, they are expected to fail).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium, type Browser, type BrowserContext } from 'playwright';
import { open, clear } from './harness.mts';

type Spot = { x: number, z: number } | null;
const DEVICES: [string, number, number, boolean][] = [['phone', 390, 844, true], ['tablet', 820, 1180, true], ['computer', 1280, 800, false]];

export async function worldBushesCheck(b: Browser, { out = 'out/worldbushes', before = '', url = undefined as string | undefined } = {}) {
  fs.mkdirSync(out, { recursive: true });
  const tag = before ? 'before' : 'after';
  const route = before ? async (ctx: BrowserContext) => {
    for (const f of fs.readdirSync(before).filter(f => f.endsWith('.js'))) await ctx.route('**/js/' + f, r => r.fulfill({ path: path.join(before, f), contentType: 'text/javascript' }));
  } : null;
  const results: Record<string, Record<string, unknown>> = {}, bad: string[] = [];
  try {
    for (const [name, w, h, touch] of DEVICES) {
      const P = await open(b, { w, h, fast: false, touch, route, ...(url ? { url } : {}) });
      try {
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
          let fruit = null; G.scene.traverse((o: any) => { if (!fruit && o.userData.softPlant && o.isGroup) { const it = G.interactables.find((i: any) => /^wf/.test(i.id) && Math.hypot(i.x - o.position.x, i.z - o.position.z) < .1); if (it && open(o.position.x, o.position.z, 2.5) && flat(o.position.x, o.position.z)) fruit = { x: o.position.x, z: o.position.z }; } });
          return { bush: near(copies('bush', 'bush')), bougainvillea: boug, fruitbush: fruit };
        });
        const res: Record<string, unknown> = { pick };
        // walk straight through: from 4 m west to 4 m east, by tapping the far side
        const walk = async (key: string, c: Spot) => {
          if (!c) { bad.push(`${name}: no ${key} found to walk through`); return; }
          await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; h.place(x - 4, z); h.camYaw = 0; h.manualCamT = 1e3; h.goal = { x: x + 4, z }; }, c);
          const track: number[] = [];
          // (a quarter second at a time until the child is there or has stopped for a second: up to 12 s, for software drawing)
          for (let k = 0; k < 48; k++) {
            await P.page.waitForTimeout(250);
            const r = await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; h.camYaw = 0; return [h.pos.x - x, h.pos.z - z]; }, c);
            track.push(+r[0].toFixed(2)); if (k === 5) await P.page.screenshot({ path: `${out}/${name}-${tag}-walk-${key}.png` });
            if (k >= 17 && (r[0] > 3.3 || Math.abs(r[0] - track[track.length - 5]) < .02)) break;
          }
          const end = await P.page.evaluate(({ x, z }) => { const G = (window as any).__sv, h = G.heroes[0]; return { dx: +(h.pos.x - x).toFixed(2), dz: +(h.pos.z - z).toFixed(2), solid: G.world.solidAt(x, z) }; }, c);
          const through = end.dx > 2.5 && Math.abs(end.dz) < 1;
          res[key] = { ...end, through, minDx: Math.min(...track), maxDx: Math.max(...track) };
          if (!through) bad.push(`${name}: the child did not walk through the ${key} (ended ${end.dx} m east, ${end.dz} m south of it${end.solid ? ', its middle is solid' : ''})`);
        };
        for (const key of ['bush', 'bougainvillea', 'fruitbush']) await walk(key, (pick as Record<string, Spot>)[key]);
        // the fade: the child stands 2 m east of the bush (1.5 m of the smaller fruit bush), the camera looks from the west (the
        // bush between them, hiding the child's legs and body)
        for (const key of ['bush', 'bougainvillea', 'fruitbush']) {
          const c = (pick as Record<string, Spot>)[key]; if (!c) continue;
          await P.page.evaluate(({ x, z, d }) => { const G = (window as any).__sv, h = G.heroes[0]; h.goal = null; h.place(x + d, z); h.camYaw = -Math.PI / 2; h.manualCamT = 1e3; }, { ...c, d: key === 'fruitbush' ? 1.5 : 2 });
          // (looked at every half second, up to 8 s: with software drawing a frame can take half a second, and the fade is per frame)
          let f: any = null;
          for (let k = 0; k < 16 && !(f && f.ghost > 0 && f.opacity < .5); k++) { await P.page.waitForTimeout(500); f = await P.page.evaluate(({ x, z }) => {
            const G = (window as any).__sv, h = G.heroes[0]; h.camYaw = -Math.PI / 2;
            const at = (o: any) => Math.hypot(o.matrixWorld.elements[12] - x, o.matrixWorld.elements[14] - z) < .2;
            // a copy of a bush (instanced): its see-through ghost; a bush of its own (a fruit bush): its own faded meshes
            let ghost = 0, op = 1; G.scene.traverse((o: any) => {
              if (o.isMesh && !o.isInstancedMesh && o.userData.noCam && o.material && o.material.transparent && at(o)) { ghost++; op = Math.min(op, o.material.opacity); }
              if (o.isGroup && o.userData.softPlant && at(o)) o.traverse((m: any) => { if (m.isMesh && m.visible && m.material && !Array.isArray(m.material) && m.material.transparent) { ghost++; op = Math.min(op, m.material.opacity); } });
            });
            return { active: G.seeThrough.active(), ghost, opacity: +op.toFixed(2), cam: [+(h.camPos.x - x).toFixed(1), +(h.camPos.y - G.world.groundAt(x, z)).toFixed(1), +(h.camPos.z - z).toFixed(1)], view: h.view, closeUp: G.closeUp };
          }, c); }
          await P.page.screenshot({ path: `${out}/${name}-${tag}-fade-${key}.png` });
          const faded = f.ghost > 0 && f.opacity < .5;
          res['fade-' + key] = { ...f, faded };
          if (!faded) bad.push(`${name}: the ${key} between the camera and the child did not fade (${f.ghost} faded parts, opacity ${f.opacity})`);
        }
        if (P.errors.length) bad.push(`${name}: page errors: ${P.errors.slice(0, 3).join(' | ')}`);
        res.errors = P.errors; results[name] = res;
      } finally { await P.ctx.close(); }
    }
  } finally { fs.writeFileSync(`${out}/${tag}.json`, JSON.stringify(results, null, 1) + '\n'); }
  if (bad.length) throw new Error(bad.join('; '));
  return `bush, bougainvillea and fruit bush walked through and faded on phone, tablet and computer (pictures in ${out})`;
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const b = await chromium.launch({ args: ['--use-angle=d3d11', '--autoplay-policy=no-user-gesture-required'] });
  let code = 0;
  try { console.log('PASS', await worldBushesCheck(b, { out: process.argv[2] || 'out/world-bushes', before: process.env.SV_BEFORE || '', url: process.env.SV_URL || 'http://localhost:8805/' })); }
  catch (e) { console.log('FAIL', String((e as Error).message || e)); code = 1; }
  finally { await b.close(); }
  process.exit(code);
}
