// (animals-fit, 10 Dec 2026) The game's own screen on a phone, a tablet and a computer, with a fitted animal standing in
// front of the child (between the child and Ông Cú at spawn, turned three-quarters to the camera), near model (-hd) and
// far model, playing idle and walk. The animal is placed by the page (the valley's own animals of that kind keep their
// places), so it works for kinds with no place in the valley yet (the regional animals).
//   cd tests; SV_URL=http://localhost:8803/ node ../tools/meshy/device_shots.mts <out dir> <kind>[,<kind>...]
// Writes <kind>-<device>-<near|far>-<clip>.png.
import { createRequire } from 'node:module';
import { open } from '../../tests/harness.mts';
const { chromium } = createRequire(new URL('../../tests/package.json', import.meta.url))('playwright');
import { writeFileSync, mkdirSync, existsSync } from 'node:fs';
const [OUT, LIST] = process.argv.slice(2);
mkdirSync(OUT, { recursive: true });
const ROOT = new URL('../../', import.meta.url);
const DEVICES = [{ name: 'phone', w: 390, h: 844, touch: true, dpr: 2 }, { name: 'tablet', w: 820, h: 1180, touch: true, dpr: 1 }, { name: 'computer', w: 1280, h: 800, touch: false, dpr: 1 }];
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const _nc = b.newContext.bind(b); b.newContext = async (o: any) => { const c = await _nc(o); c.setDefaultNavigationTimeout(240000); c.setDefaultTimeout(240000); return c; };
let n = 0;
for (const d of DEVICES) {
  const P = await open(b, { w: d.w, h: d.h, touch: d.touch, dpr: d.dpr });
  try {
    await P.page.waitForTimeout(1500);
    for (const kind of LIST.split(',')) for (const lod of ['near', 'far']) {
      const name = `creature-${kind}${lod === 'near' ? '-hd' : ''}`;
      if (!existsSync(new URL(`models/world/${name}.glb`, ROOT))) { console.log('missing', name); continue; }
      for (const clip of ['idle', 'walk']) {
        const ok = await P.page.evaluate(async ([name, clip]) => {
          const G = (window as any).__sv, K = await import(String('/js/modelkit.js'));
          const h = G.heroes[0]; if (G.faceOwl) G.faceOwl(h, 1e9);
          const w = (window as any).__devShot; if (w) { w.obj.parent && w.obj.parent.remove(w.obj); }
          const m = await K.worldModel(name); if (!m) return false;
          const x = h.pos.x + Math.sin(h.yaw) * 2.2, z = h.pos.z + Math.cos(h.yaw) * 2.2;
          const y = G.world && G.world.groundAt ? G.world.groundAt(x, z, h.pos.y + 1) : h.pos.y;
          m.obj.position.set(x, y, z); m.obj.rotation.y = h.camYaw - .7; G.scene.add(m.obj); m.play(clip, 0);
          (window as any).__devShot = m; return true;
        }, [name, clip]);
        if (!ok) { console.log('not loaded', name); continue; }
        await P.page.waitForTimeout(1200);
        writeFileSync(`${OUT}/${kind}-${d.name}-${lod}-${clip}.png`, await P.page.screenshot()); n++;
      }
    }
  } finally { await P.page.context().close(); }
}
await b.close();
console.log('device shots', n, OUT);
