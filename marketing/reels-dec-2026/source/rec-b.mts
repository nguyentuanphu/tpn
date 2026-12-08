// Video B "One tap, two languages": records the footage, frame by frame (30 fps, 1080 x 1920), in one language.
//   node rec-b.mts <en|vi> <framesdir>
// B1 the title screen: one tap changes the language (the Vietnamese film starts in English and taps Tiếng Việt; the
// English film starts in Tiếng Việt and taps English). B2 Letter Hunt, B3 Lantern Letters (tracing), B4 Count With Me,
// B5 a folk tale (Thánh Gióng) turning a page. A soft ring shows each tap; a finger mark follows the tracing.
import { film, quietUi, tidy, until, finger, ring } from './reel.mts';
import { REELS } from './lines.mts';
const [lang, dir] = process.argv.slice(2);
const SEC = Object.fromEntries(REELS.b.shots.map(s => [s.id, s.sec]));
const T = (id: string) => SEC[id] + 0.1;

// ---- B1: the title screen ----
{
  const from = lang === 'vi' ? 'en' : 'vi';
  const rec = await film({ dir, lang: from, play: false });
  const page = rec.page;
  await page.waitForTimeout(9000);
  // the last loading step finishes only after Tap to start: the progress line is taken off (as docs/launch-2027/capture.mts)
  await page.addStyleTag({ content: '.launch-progress { display: none !important; }' });
  await rec.start(); await rec.skip(0.5);
  rec.shot('B1'); await rec.hold(1.7);
  const xy = await page.evaluate((to: string) => { const b = [...document.querySelectorAll('.screen.title button')].find(e => (to === 'vi' ? /Tiếng Việt/ : /^\s*English\s*$/).test(e.textContent || '')) as HTMLElement; const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, lang);
  await rec.tapAt(xy[0], xy[1]);
  await rec.hold(T('B1') - 1.7);
  await rec.close();
}

// ---- B2 to B5: games in the valley ----
const rec = await film({ dir, lang });
const page = rec.page;
await quietUi(page);
// the game's showing hand over the right answer (for a first game) and its random "Lucky star! +3" banner, which lands
// where the caption is, are hidden in the film
await page.addStyleTag({ content: '.gl-hand, .gl .lucky { visibility: hidden !important; }' });
await rec.start(); await rec.skip(1);
const open = async (js: string, ready: string) => {
  await tidy(page);
  await page.evaluate(`document.querySelectorAll('.dialog').forEach(e => e.remove()); __sv.paused = false; ${js}; 1`);
  await until(rec, ready, 60);
};
const close = async () => { await page.evaluate(() => { const x = document.querySelector('.gl .gl-x, .theatre .th-x') as HTMLElement | null; if (x) x.click(); }); await rec.skip(1); await page.waitForTimeout(500); await tidy(page); await page.evaluate(() => document.querySelectorAll('.gl, .theatre').forEach(e => e.remove())); };
const centre = (sel: string) => page.evaluate((sel: string) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, sel);
// the right answer, read from the game's own screen: Letter Hunt shows its question ("Find the letter D" / "Tìm chữ đờ";
// the Vietnamese letter names are the game's, js/i18n.ts); Count With Me has its pictures to count
const rightChoice = (kind: 'letters' | 'counting') => page.evaluate(async (kind: string) => {
  const bs = [...document.querySelectorAll('.gl .choice')] as (HTMLElement & { _v: unknown })[];
  let want: unknown = null;
  if (kind === 'counting') want = document.querySelectorAll('.gl .count-item').length;
  else {
    const I = await import('/js/i18n.js' as string), names = I.VI_LETTER_NAMES as Record<string, string>;
    const q = [...document.querySelectorAll('.gl *')].map(e => e.childElementCount ? '' : (e.textContent || '').trim()).find(t => /^(Find the letter|Tìm chữ) /.test(t)) || '';
    const said = q.replace(/^(Find the letter|Tìm chữ) /, '').trim();
    want = bs.map(b => b._v).find(v => v === said || names[v as string] === said);
  }
  const b = bs.find(x => x._v === want); if (!b) return null;
  const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, String(want)];
}, kind);
const items = () => page.evaluate(() => [...document.querySelectorAll('.gl .count-item')].map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }));

// B2 Letter Hunt: a letter is found and spoken
await open("window.__sv.playGame(0, 'letters', 'replay')", `!!document.querySelector('.gl .choice')`);
await rec.skip(1.5);
rec.shot('B2'); await rec.hold(1.3);
let c = await rightChoice('letters'); console.log('B2 right', c);
if (c) await rec.tapAt(c[0] as number, c[1] as number);
await rec.hold(T('B2') - 1.3);
await close();

// B3 Lantern Letters: tracing a letter with a finger, along its glowing dots
await open("(async () => { await import('/js/games/readingmenu.js'); window.__sv.playGame(0, 'rd_trace', 'replay'); })()", `document.querySelectorAll('.rd-dot').length > 3`);
await rec.skip(0.8);
rec.shot('B3'); await rec.hold(0.4);
{
  // one stroke through the dots in reading order (top to bottom, nearest next), as a child would
  const pts: number[][] = await page.evaluate(() => [...document.querySelectorAll('.rd-dot')].map(d => { const r = d.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }));
  const left = pts.slice().sort((a, b) => a[1] - b[1] || a[0] - b[0]), path = [left.shift()!];
  while (left.length) { const p = path[path.length - 1]; left.sort((a, b) => Math.hypot(a[0] - p[0], a[1] - p[1]) - Math.hypot(b[0] - p[0], b[1] - p[1])); path.push(left.shift()!); }
  const frames = Math.round(2.0 * 30), pos = (k: number) => { const f = k / frames * (path.length - 1), i = Math.min(path.length - 2, Math.floor(f)), u = f - i; return [path[i][0] + (path[i + 1][0] - path[i][0]) * u, path[i][1] + (path[i + 1][1] - path[i][1]) * u]; };
  let [x, y] = pos(0); await ring(page, x, y); await finger(page, x, y); await page.mouse.move(x, y); await page.mouse.down();
  let k = 1;
  // (the finger lifts as soon as the lantern lights: the game then reads the letter and its word)
  for (; k <= frames; k++) { [x, y] = pos(k); await page.mouse.move(x, y, { steps: 2 }); await finger(page, x, y); await rec.hold(1 / 30); if (await page.evaluate(() => !!document.querySelector('.rd-lantern.lit'))) break; }
  await page.mouse.up(); await finger(page, null);
  await rec.hold(Math.max(0.5, T('B3') - 0.4 - k / 30));
}
await close();

// B4 Count With Me: count the pictures and tap the number
// (a round with at least three pictures, so there is something to count: a round with fewer is started again, unseen)
for (let k = 0; k < 6; k++) {
  await open("window.__sv.playGame(0, 'counting', 'replay')", `!!document.querySelector('.gl .choice')`);
  await rec.skip(1.5);
  const n = await page.evaluate(() => document.querySelectorAll('.gl .count-item').length); if (n >= 3 && n <= 5) break;
  await close();
}
rec.shot('B4'); await rec.hold(0.5);
// the child taps each picture to count it (the game counts it out loud), then taps the number
c = await rightChoice('counting'); console.log('B4 right', c);
let used = 0.5;
const its = await items(); if (its.length <= 5) for (const [x, y] of its) { await rec.tapAt(x, y); await rec.hold(0.4); used += 0.4; }
if (c) await rec.tapAt(c[0] as number, c[1] as number);
await rec.hold(Math.max(1.0, T('B4') - used));
await close();

// B5 a folk tale read aloud: Thánh Gióng, a page turns
await open("(async () => { const L = await import('/js/learn.js'); const t = L.TALES.find(x => /giong|gióng/i.test(String(x.id) + (x.title ? x.title() : ''))) || L.TALES[0]; (await import('/js/tales.js')).openTheatre(t, {}); })()", `!!document.querySelector('.theatre .th-next')`);
await rec.skip(2.5); await page.waitForTimeout(2000); await rec.skip(0.5);
rec.shot('B5'); await rec.hold(1.6);
const nx = await centre('.theatre .th-next'); if (nx) await rec.tapAt(nx[0], nx[1]);
await rec.hold(T('B5') - 1.6);
console.log('errors', rec.errors.slice(0, 5));
await rec.close();
