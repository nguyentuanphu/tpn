// (#855 #866 #892-#906, #824) games that "did not open" on tester devices (tests/games-open.mts, check gamesopen):
// - a game the game refuses on purpose for this child (second-set game not unlocked, a tester game not open on this
//   device) is not reported as "did not open", and the retest does not count it as "came back"; an unknown game still is
// - a game that waits for the late-loading v1.08 pictures (js/art.ts moreArt) opens and is not reported meanwhile
// - when those pictures cannot be fetched (a page left open over a deploy), the Play list and the games still open and
//   the page keeps answering (before: the Play list asked again for ever and the page stopped)
// - a part of the game gone after a deploy is noted, not filed, when a newer version is live; filed on the live version
// - the tester's report window with its "New to test" list open has every button within reach on a phone held sideways
// on a phone, a tablet and a computer.
import fs from 'fs';
import type { Browser, BrowserContext, Page } from 'playwright';
import { open, clear, start } from './harness.mts';

const NEWS = ['jobs', 'villagerTalk', 'singers', 'rideAny', 'busFares', 'rideBikes', 'xichloRides', 'dailySurprise', 'companionGrow', 'saveGoal', 'collectibles', 'mysteryBox'];
const pre = (extra = '', peeks: string[] = []) => `try { localStorage.setItem('sv2_playerid', 'tester000001'); localStorage.setItem('sv2_live', JSON.stringify({ releases: { tester: { on: true, devices: ['tester000001'], levels: { tester000001: 'auto' }, peeks: ${JSON.stringify(peeks)} } }, festivals: {} })); localStorage.setItem('sv2_tester', JSON.stringify({ at: 1, b: 'r1' })); ${extra} } catch (e) { }`;
type Post = { auto?: string; detail?: string; k?: string; fixed?: boolean } | null;
const site = async (ctx: BrowserContext, status: () => unknown) => { const got: Post[] = [];
  await ctx.route('**/api/tester**', async rt => { const q = rt.request();
    if (q.method() === 'POST') { let body = null; try { body = JSON.parse(q.postData() || 'null'); } catch (e) { } got.push(body); return rt.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true, k: '0123456789abcdef', rid: 'fedcba9876543210', status: 'new' }) }); }
    return rt.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(status()) }); });
  return got; };
const ready = (page: Page) => page.waitForFunction(() => !!(window as any).__sv.tester, null, { timeout: 20000 });
const noopens = (got: Post[]) => got.filter(x => x && x.auto === 'noopen').map(x => x.detail);
const opens = (page: Page, id: string, ms = 12000) => page.waitForSelector(`.gl[data-game-id="${id}"]`, { timeout: ms }).then(() => true, () => false);
const closeGames = (page: Page) => page.evaluate(() => document.querySelectorAll<HTMLElement>('.gl .gl-x').forEach(x => x.click()));
const step = (m: string) => { if (process.env.SV_DEBUG) console.log('gamesopen:', m); };
const SIZES = [{ name: 'phone', w: 390, h: 760, touch: true }, { name: 'tablet', w: 820, h: 1180, touch: true }, { name: 'computer', w: 1280, h: 800, touch: false }];

export async function gamesOpenCheck(b: Browser): Promise<string> {
  const bad: string[] = [];
  fs.mkdirSync('out', { recursive: true });
  for (const s of SIZES) {
    let retest: unknown[] = [];
    step(s.name); const P = await open(b, { w: s.w, h: s.h, touch: s.touch, pre: pre() }); const got = await site(P.ctx, () => ({ mine: [], open: [], retest, helped: 0, reports: 0 }));
    try {
      await ready(P.page); await clear(P.page);
      await P.page.waitForFunction(async () => (await import(String('/js/art.js'))).moreArtReady(), null, { timeout: 20000 });
      const refused = await P.page.evaluate(async () => { const F = await import(String('/js/games/frame.js')), T = await import(String('/js/content/tester-arcades.js')), p = (window as any).__sv.heroes[0].profile;
        return { banhchung: F.canStartGame('banhchung', [p]), orchard: T.testerArcadeAvailable('sparkleorchard', 'single') }; });
      if (refused.banhchung || refused.orchard) bad.push(`${s.name}: the set-up changed, these games are no longer refused here: ${JSON.stringify(refused)}`);
      // refused on purpose: the game does not open, and that is not reported
      for (const id of ['banhchung', 'sparkleorchard']) { await P.page.evaluate(id => { void (window as any).__sv.playGame(0, id, 'replay'); }, id); await P.page.waitForTimeout(500); }
      // a real game opens and is not reported; a game id the game does not know is still reported
      await P.page.evaluate(() => { void (window as any).__sv.playGame(0, 'pattern', 'replay'); });
      if (!await opens(P.page, 'pattern')) bad.push(s.name + ': pattern did not open');
      await P.page.waitForTimeout(800); await P.page.screenshot({ path: `out/gamesopen-${s.name}-pattern.png` }); await closeGames(P.page); await P.page.waitForTimeout(800); await clear(P.page);
      await P.page.evaluate(() => { void (window as any).__sv.playGame(0, 'no-such-game-for-gamesopen', 'replay'); });
      // (release 11 Dec 2026) the report goes out with its picture of the screen: the open wait is 3 s, but copying the
      // screen took 6 to 10 s on a test machine drawing 2 frames a second, so a fixed 5 s wait missed a report that came
      // (red on the release branch, green on its own branch only by the machine's speed). Wait up to 20 s for it to arrive.
      for (let k = 0; k < 40 && !noopens(got).some(d => /no-such-game-for-gamesopen/.test(String(d))); k++) await P.page.waitForTimeout(500);
      await P.page.waitForTimeout(500);
      const n = noopens(got);
      if (n.some(d => /banhchung|sparkleorchard|pattern/.test(String(d)))) bad.push(`${s.name}: a game refused on purpose or opened was reported as not opening: ${n.join(', ')}`);
      if (!n.some(d => /no-such-game-for-gamesopen/.test(String(d)))) bad.push(s.name + ': an unknown game that did not open was not reported');
      // the retest: a problem in a refused game is not replayed and not told "came back"
      retest = [{ k: 'gamesopen-banhchung', where: { game: 'game:banhchung' }, auto: 'noopen', title: 'noopen banhchung' }];
      await P.page.evaluate(async () => { const t = (window as any).__sv.tester; await t.refresh(); await t.retest(); });
      await P.page.waitForTimeout(1000);
      const told = got.filter(x => x && x.k === 'gamesopen-banhchung');
      if (told.length) bad.push(`${s.name}: the retest replayed a refused game and told ${JSON.stringify(told)}`);
      if (P.errors.length) bad.push(s.name + ': ' + P.errors.slice(0, 3).join(' | '));
    } finally { await P.ctx.close(); }
  }
  step('late pictures');
  // the late pictures arrive 20 s after the game asked for them: a game opened meanwhile opens when they are in, unreported
  // (release 11 Dec 2026) the game asks for them 1.5 s after it starts (js/main.ts), so a fixed 20 s delay from that moment
  // ran out while a slow machine was still starting (red: "the pictures were already in"). They are now held until the
  // check has asked for its game, and let through 20 s after that.
  { let letThrough = () => { }; const held = new Promise<void>(r => { letThrough = r; });
    const P = await open(b, { w: 1024, h: 768, pre: pre(), route: async ctx => { await ctx.route('**/js/art/games108.js', async r => { await held; try { await r.continue(); } catch (e) { } }); } });
    const got = await site(P.ctx, () => ({ mine: [], open: [], retest: [] }));
    try {
      await ready(P.page); await clear(P.page);
      const early = await P.page.evaluate(async () => { const A = await import(String('/js/art.js')); const was = A.moreArtReady(); void (window as any).__sv.playGame(0, 'memory', 'replay'); return was; });
      setTimeout(letThrough, 20000);
      if (early) bad.push('late pictures: the pictures were already in, the case was not tested');
      if (!await opens(P.page, 'memory', 45000)) bad.push('late pictures: memory did not open after its pictures came');
      await P.page.waitForTimeout(4000);
      if (noopens(got).length) bad.push('late pictures: reported as not opening while the pictures were loading: ' + noopens(got).join(', '));
    } finally { letThrough(); await P.ctx.close(); }
  }
  step('pictures gone');
  // the late pictures cannot be fetched (gone after a deploy): Play and the games still open, the page keeps answering
  { const P = await open(b, { w: 1024, h: 768, pre: pre(), play: false, route: async ctx => { await ctx.route('**/js/art/games108.js', r => r.abort()); } });
    // (the update the game offers for it is set aside here, so the check can start playing: it is checked below)
    await P.page.addStyleTag({ content: '.update-notice { pointer-events: none !important; }' });
    await start(P.page); const offered = await P.page.evaluate(() => !!document.querySelector('.update-notice'));
    const got = await site(P.ctx, () => ({ mine: [], open: [], retest: [] }));
    try {
      await ready(P.page); await clear(P.page); await P.page.waitForTimeout(2500);
      const hub = await Promise.race([P.page.evaluate(async () => { (window as any).__sv.openGamesHub(0); for (let k = 0; k < 60; k++) { if (document.querySelector('.modal.hub')) return 'open'; await new Promise(r => setTimeout(r, 100)); } return 'no list'; }), new Promise(r => setTimeout(() => r('the page stopped answering'), 15000))]);
      if (hub !== 'open') bad.push('pictures gone: the Play list ' + hub);
      else {
        await P.page.evaluate(() => document.querySelectorAll('.modal').forEach(e => e.remove())); await clear(P.page);
        await P.page.evaluate(() => { void (window as any).__sv.playGame(0, 'counting', 'replay'); });
        if (!await opens(P.page, 'counting')) bad.push('pictures gone: counting did not open');
        const update = offered || await P.page.evaluate(() => !!document.querySelector('.update-notice'));
        if (!update) bad.push('pictures gone: the update was not offered');
        await P.page.waitForTimeout(3500); if (noopens(got).length) bad.push('pictures gone: reported as not opening: ' + noopens(got).join(', '));
      }
    } finally { await P.ctx.close(); }
  }
  // a part of the game gone after a deploy: noted when a newer version is live, filed when this is the live version
  for (const live of ['v9.99', 'same']) { step('module gone ' + live);
    const P = await open(b, { w: 1024, h: 768, pre: pre(), route: async ctx => { await ctx.route('**/studio/version.json*', async r => { const own = await r.fetch(); const j = await own.json(); await r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(live === 'same' ? j : { studio: live }) }); }); } });
    const got = await site(P.ctx, () => ({ mine: [], open: [], retest: [] }));
    try {
      await ready(P.page); await clear(P.page);
      await P.page.evaluate(() => { void Promise.reject(new TypeError('Failed to fetch dynamically imported module: http://localhost/bundle/c-GONE1234.js')); });
      const isFiled = () => got.some(x => x && x.auto === 'error' && /dynamically imported module/.test(String(x.detail)));
      // (up to 30 s: the report carries its picture of the screen, 6 to 10 s to take on a test machine at 2 frames a second)
      for (let k = 0; k < 60 && !isFiled(); k++) await P.page.waitForTimeout(500);
      const filed = isFiled();
      if (live === 'same' && !filed) bad.push('module gone on the live version was not filed: ' + JSON.stringify(got.map(x => x && [x.auto, String(x.detail || '').slice(0, 60)])));
      if (live !== 'same' && filed) bad.push('module gone on an old page (newer version live) was filed as a bug');
    } finally { await P.ctx.close(); }
  }
  // (#824) the report window with "New to test" open, on a phone held sideways: every button within reach
  step('news');
  for (const s of [{ name: 'phone-sideways', w: 800, h: 480 }, { name: 'phone', w: 390, h: 760 }]) {
    const P = await open(b, { w: s.w, h: s.h, touch: true, lang: 'vi', pre: pre(`localStorage.setItem('sv2_tester_news_open', '1');`, NEWS) });
    await site(P.ctx, () => ({ mine: [], open: [], retest: [], peeks: NEWS }));
    try {
      await ready(P.page); await clear(P.page);
      await P.page.evaluate(() => { void (window as any).__sv.tester.openPanel(0); });
      // (the window opens once its picture of the screen is taken: 6 to 10 s on a test machine drawing 2 frames a second)
      await P.page.waitForSelector('.modal.tpanel .tp-news[open] [data-go-news]', { timeout: 30000 });
      await P.page.waitForTimeout(600); await P.page.screenshot({ path: `out/gamesopen-news-${s.name}.png` });
      const r = await P.page.evaluate(async () => { const D = await import(String('/js/tester-detection.js')); const top = D.activeReportPanel(document);
        const all = [...document.querySelectorAll<HTMLElement>('.modal.tpanel button')]; return { go: all.filter(x => x.matches('[data-go-news]')).length, lost: all.filter(x => D.unreachableControl(x, top)).map(x => x.textContent?.trim().slice(0, 30)), small: all.filter(x => x.getClientRects().length && x.getBoundingClientRect().height < 43.5).map(x => x.textContent?.trim().slice(0, 30)) }; });
      if (r.go < 5) bad.push(`${s.name}: the New to test list shows only ${r.go} Go there buttons`);
      if (r.lost.length) bad.push(`${s.name}: buttons out of reach in the report window: ${r.lost.join(', ')}`);
      if (r.small.length) bad.push(`${s.name}: buttons under 44 px in the report window: ${r.small.join(', ')}`);
    } finally { await P.ctx.close(); }
  }
  if (bad.length) throw Error(bad.join(' | '));
  return 'phone, tablet, computer: refused games (second set, tester games) not reported and not replayed by the retest, an unknown game still reported, a real game opens unreported; a game waiting 20 s for its pictures opens unreported; with the pictures gone the Play list and games open and the update is offered; a gone module is noted on an old page, filed on the live version; the report window\'s New to test buttons are within reach and 44 px on a phone (upright and sideways)';
}
