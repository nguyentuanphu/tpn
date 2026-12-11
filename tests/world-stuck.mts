// (owner, 10 Dec 2026 AEDT: "read the board and GitHub and fix the bugs") the tester's auto play stood still on its way to
// a game at the same few spots: the town (27, -21), the market (193, 121), the Dawn Plateau (-2, -83), the meadow by the Opera
// House (-102, 29) and the home garden (Trồng Cây). From each reported spot the child walks to the game's place with auto
// play's own walking (G.autoplay.walkTo: the same path finder, tap-to-walk and stuck rule as a game step, at Watch speed, so
// nothing is flown) and must arrive: no "stuck", no jump, no fly. Check `worldstuck` (tests/run.mts).
// Alone (the page server on SV_URL): node world-stuck.mts [outFolder]. With SV_BEFORE=<folder>, the game's js files found
// in that folder are served instead (the code before the fix), for the before run (expected to fail).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium, type Browser, type BrowserContext } from 'playwright';
import { open, clear, noWelcome } from './harness.mts';

// name, the issues, where the child stood, the game it walked to (or the place to tap: to, an interactable's id)
export const ROUTES: { name: string, issues: string, from: [number, number], game: string, to?: string }[] = [
  { name: 'town', issues: '#884 #889', from: [27, -21], game: 'rd_listentouch' },
  { name: 'market', issues: '#840 #842', from: [193, 121], game: 'kite' },
  { name: 'plateau', issues: '#830 #835 #836', from: [-2, -83], game: 'pattern' },
  { name: 'home', issues: '#839 #841', from: [-1, 37], game: 'sci_plant' },
  { name: 'meadow', issues: '#837', from: [-102, 29], game: 'memory', to: 'sh_memory' }
];

export async function worldStuckCheck(b: Browser, { out = 'out/worldstuck', before = '', url = undefined as string | undefined } = {}) {
  fs.mkdirSync(out, { recursive: true });
  const tag = before ? 'before' : 'after';
  // (auto play shows on a tester's device: Studio's rule for this device, as tests/autoplay-shrine.mts)
  const live = { releases: { autoplay: { on: true, devices: ['worldstuck001'] } }, festivals: {} };
  const route = async (ctx: BrowserContext) => {
    await ctx.route('**/api/live**', r => r.fulfill({ json: live }));
    await ctx.route('**/api/tester**', r => r.fulfill({ json: { ok: true, rid: 'synthetic-worldstuck', mine: [], open: [] } }));
    if (before) for (const f of fs.readdirSync(before).filter(f => f.endsWith('.js'))) await ctx.route('**/js/' + f, r => r.fulfill({ path: path.join(before, f), contentType: 'text/javascript' }));
  };
  const results: Record<string, unknown> = {}, bad: string[] = [];
  const P = await open(b, { w: 1280, h: 800, fast: false, route, pre: () => { localStorage.setItem('sv2_playerid', 'worldstuck001'); }, ...(url ? { url } : {}) });
  try {
    await clear(P.page); await noWelcome(P.page);
    await P.page.waitForFunction(() => !!(window as any).__sv.autoplay && !!(window as any).__sv.solidsReady, null, { timeout: 30000 });
    for (const r of ROUTES) {
      const res = await P.page.evaluate(async ({ from, game, to }) => {
        const G = (window as any).__sv, h = G.heroes[0]; await G.solidsReady;
        const spot = to ? G.interactables.find((i: any) => i.id === to) : G.gameSpot(game); if (!spot) return { error: 'no place for ' + (to || game) };
        const near = Math.max(.35, (spot.r || 2) * .95);
        h.place(from[0], from[1]); h.goal = null; G.paused = false;
        await new Promise(res => setTimeout(res, 600));
        const start = [+h.pos.x.toFixed(2), +h.pos.z.toFixed(2)];
        const walked = await G.autoplay.walkTo(spot.x, spot.z, 'watch', near);
        const left = Math.hypot(h.pos.x - spot.x, h.pos.z - spot.z);
        return { spot: { id: spot.id, x: +spot.x.toFixed(2), z: +spot.z.toFixed(2), near: +near.toFixed(2) }, start, end: [+h.pos.x.toFixed(2), +h.pos.z.toFixed(2)], left: +left.toFixed(2), ...walked };
      }, r);
      results[r.name] = res;
      await P.page.screenshot({ path: `${out}/${tag}-${r.name}.png` });
      const w = res as { error?: string, problems?: string[], trail?: string[], left?: number, spot?: { near: number } };
      if (w.error) { bad.push(`${r.name}: ${w.error}`); continue; }
      const odd = (w.trail || []).filter(s => /^(stuck|jump|fly):/.test(s));
      // (the walk itself says it arrived; the child slides up to half a metre on after the last tap-to-walk stops)
      if (w.problems?.length || odd.length || !(w.left! <= w.spot!.near + .5))
        bad.push(`${r.name} (${r.issues}): from ${r.from} to ${r.game} the child ${w.left! <= w.spot!.near + .5 ? 'arrived only after' : 'did not arrive'} (${w.left} m left; ${[...(w.problems || []), ...odd].join(', ') || 'no problem said'})`);
    }
    if (P.errors.length) bad.push(`page errors: ${P.errors.slice(0, 3).join(' | ')}`);
  } finally { fs.writeFileSync(`${out}/${tag}.json`, JSON.stringify(results, null, 1) + '\n'); await P.ctx.close(); }
  if (bad.length) throw new Error(bad.join('; '));
  return `${ROUTES.length} reported stuck spots walked to their game's place with no stuck, jump or fly (${ROUTES.map(r => r.name).join(', ')})`;
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
  let code = 0;
  try { console.log('PASS', await worldStuckCheck(b, { out: process.argv[2] || 'out/world-stuck', before: process.env.SV_BEFORE || '', url: process.env.SV_URL || 'http://localhost:8765/' })); }
  catch (e) { console.log('FAIL', String((e as Error).message || e)); code = 1; }
  finally { await b.close(); }
  process.exit(code);
}
