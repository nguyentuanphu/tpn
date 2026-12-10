// (10 Dec 2026, regional batch of 28 Nov) The regional villagers in play on a phone, a tablet and a computer: each worn by a
// crowd person of its role (as game_shots.mts village <id>@<role>), standing in the valley, the child 2.5 m from it, the
// game's own camera and screen. One page per screen size, every listed villager in turn.
//   cd tests; node ../tools/meshy/device_shots.mts <out dir> r040@vn-aodai,r041@vn-dad
// Writes <out>/dev-<id>-phone|tablet|computer.png (the whole screen, as the player sees it).
import { createRequire } from 'node:module';
import { open, clear } from '../../tests/harness.mts';
const { chromium } = createRequire(new URL('../../tests/package.json', import.meta.url))('playwright');
import { mkdirSync } from 'node:fs';
const [OUT, LIST = ''] = process.argv.slice(2);
mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const nc = b.newContext.bind(b); b.newContext = async (o: any) => { const c = await nc(o); c.setDefaultNavigationTimeout(180000); c.setDefaultTimeout(180000); return c; };
const SIZES: [string, number, number, boolean][] = [['phone', 390, 844, true], ['tablet', 820, 1180, true], ['computer', 1440, 900, false]];
for (const [dev, W, H, touch] of SIZES) {
  const P = await open(b, { w: W, h: H, touch, fast: false }); await clear(P.page);
  for (const spec of LIST.split(',').filter(Boolean)) {
    const [id, role] = spec.split('@');
    const r = await P.page.evaluate(async ([id, role]) => {
      const G = (window as any).__sv, A = await import(String('/js/avatar.js')), CM = await import(String('/js/crowd-models.js')), { THREE } = await import(String('/js/gfx.js'));
      const h = G.heroes[0], p = new THREE.Vector3(); A.buildAllLate();
      const w = (ms: number) => { document.querySelectorAll('.storybook, .dialog, .modal, .reward').forEach(e => e.remove()); G.paused = false; G.world.time = .42; return new Promise(res => setTimeout(res, ms)); };
      const named = new Set(G.npcs.map((x: any) => x.obj)), mine = new Set(G.heroes.map((x: any) => x.av && x.av.root));
      const age = (r: string) => /grand/.test(r) ? 'elder' : /boy|girl/.test(r) ? 'kid' : 'adult';
      const free = (A.OUTLINED as any[]).filter(X => X.root.parent && X.painted && !X.late && !named.has(X.root) && !mine.has(X.root) && !X.root.userData.own && (!X.model || X.root.userData.villagerModel))
        .map(X => { X.root.getWorldPosition(p); return [X, CM.crowdRole(X.look || {}, X.height || 1, p.x, p.z)]; });
      const [c, host] = free.find(([, r]) => r === role) || free.find(([, r]) => age(r) === age(role)) || [null, ''];
      if (!c) return 'no host';
      c.root.getWorldPosition(p); h.place(p.x + 1.8, p.z + 1.8); const key = 'villager-' + id, ok = await A.loadFriendModels(key); await w(500);
      if (c.model) A.unwearVillagerModel(c);
      if (!(ok && A.wearVillagerModel(c, key))) return 'not worn';
      c.life = null; A.animate(c, 'idle', 1); A.showStill(c, false);
      await w(2500); A.showStill(c, false);
      return 'worn by ' + host;
    }, [id, role]);
    console.log(dev, id, r);
    await P.page.screenshot({ path: `${OUT}/dev-${id}-${dev}.png` });
  }
  await P.page.context().close();
}
await b.close();
