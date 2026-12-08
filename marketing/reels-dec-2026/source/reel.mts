// Shared recorder for the two December 2026 Reels (marketing/reels-dec-2026/README.md).
// Built on marketing/source/filmrec.mts: the page clock is taken over (VT) so every frame is exactly 1/30 s apart,
// however slow the machine. Added here:
//   - the device date is moved to a chosen day and time (Christmas Day 2026, 18:35), so the game shows Christmas as it
//     does on the day, with no Studio change and no change to the game;
//   - in the world shots, the floating name signs and icons over people and places are hidden (they are pictures drawn
//     on canvases), so the valley itself shows; the small round glow sprites (lights, sparkles) stay;
//   - 30 frames a second.
import fs from 'fs';
import { launch, open, clear } from '../../../tests/harness.mts';
import { VT } from '../../source/filmrec.mts';
export { cine, walkTo, placeAt } from '../../source/filmrec.mts';

export const FPS = 30;
// the device's clock reads this local date and time ([y, monthIndex, d, h, m]) from the first line of the game's code
export const dateShift = (at: number[]) => `(()=>{const R=Date;const off=new R(${at.join(',')}).getTime()-R.now();class D extends R{constructor(...a){if(a.length===0)super(D.now());else super(...a);}static now(){return R.now()+off;}}window.Date=D;})();`;

export async function film({ w = 540, h = 960, dpr = 2, pixelRatio = 1.2, lang = 'en', dir, at = [2026, 11, 25, 18, 35], screen = 'valley', play = true, settings = {} as Record<string, unknown>, mode = 'solo', url = undefined as string | undefined }) {
  fs.mkdirSync(dir, { recursive: true });
  const b = await launch();
  const dstr = new Date(at[0], at[1], at[2]).toDateString();
  const P = await open(b, { w, h, dpr, lang, touch: true, fast: false, play, screen, mode, ...(url ? { url } : {}), pre: dateShift(at) + `(${VT.toString()})();`,
    settings: { quality: 'high', alwaysDay: true, captions: false, familyMsgDay: dstr, ...settings } });
  const page = P.page;
  if (play) {
    await clear(page);
    await page.evaluate(pr => { (window as any).__sv.renderer.setPixelRatio(pr); dispatchEvent(new Event('resize')); }, pixelRatio);
  }
  await page.waitForTimeout(1500);
  let n = 0, cur = dir; const marks: [string, number][] = [];
  const step = 1000 / FPS;
  const rec = {
    page, b, errors: P.errors, frames: () => n, marks, mark(id: string) { marks.push([id, n / FPS]); },
    // each shot's frames go to <dir>/<id>/ (made afresh)
    shot(id: string) { cur = `${dir}/${id}`; fs.rmSync(cur, { recursive: true, force: true }); fs.mkdirSync(cur, { recursive: true }); n = 0; console.log('shot', id); },
    start: () => page.evaluate(() => (window as any).__vt.start()),
    async hold(sec: number, each?: (t: number, i: number) => Promise<unknown> | void) {
      const k = Math.round(sec * FPS);
      for (let i = 0; i < k; i++) {
        if (each) await each(i / FPS, i);
        await page.evaluate(ms => (window as any).__vt.advance(ms), step);
        await page.screenshot({ path: `${cur}/f${String(++n).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 90 });
      }
    },
    // move the clock on without saving pictures (to let something load or settle between shots)
    async skip(sec: number) { const k = Math.round(sec * FPS); for (let i = 0; i < k; i++) await page.evaluate(ms => (window as any).__vt.advance(ms), step); },
    async tapAt(x: number, y: number) { await ring(page, x, y); await page.mouse.click(x, y); },
    async tap(sel: string) { const el = await page.$(sel); if (!el) { console.log('no', sel); return false; } const bb = await el.boundingBox(); if (!bb) return false; await rec.tapAt(bb.x + bb.width / 2, bb.y + bb.height / 2); return true; },
    async close() { await b.close(); }
  };
  return rec;
}

// a soft tap ring where a finger touches (an overlay of the film, not part of the game); it grows and fades over 0.6 s
export async function ring(page: any, x: number, y: number) {
  await page.evaluate(([x, y]: number[]) => {
    const d = document.createElement('div');
    d.style.cssText = `position:fixed;left:${x - 30}px;top:${y - 30}px;width:60px;height:60px;border-radius:50%;border:5px solid rgba(255,255,255,.95);background:rgba(255,255,255,.25);box-shadow:0 0 12px rgba(60,30,90,.45);z-index:2147483647;pointer-events:none`;
    document.documentElement.appendChild(d);
    d.animate([{ transform: 'scale(.5)', opacity: 1 }, { transform: 'scale(1.3)', opacity: 0 }], { duration: 650, easing: 'ease-out', fill: 'forwards' });
    setTimeout(() => d.remove(), 700);
  }, [x, y]);
}

// world shots: hide everything over the 3D view and the floating signs in it (canvas pictures 100 px or wider)
export async function worldOnly(page: any, on: boolean) {
  await page.evaluate((on: boolean) => {
    const G = (window as any).__sv, R = G.renderer;
    let st = document.getElementById('reel-world') as HTMLStyleElement | null;
    if (on && !st) { st = document.createElement('style'); st.id = 'reel-world'; st.textContent = 'body > *:not(#stage):not(#split) { visibility: hidden !important; }'; document.head.appendChild(st); }
    if (!on && st) st.remove();
    (window as any).__reelHide = on;
    if (!R.__reelHooked) {
      const orig = R.render.bind(R);
      R.render = (s: any, c: any) => {
        if ((window as any).__reelHide && s && s.traverse) s.traverse((o: any) => { if (o.isSprite) { const im = o.material && o.material.map && o.material.map.image; if (im && im.width >= 100) o.visible = false; } });
        return orig(s, c);
      };
      R.__reelHooked = true;
    }
  }, on);
}
// close what the world opens by itself (the HUD's own toast element stays: the game writes into it)
export const tidy = (page: any) => page.evaluate(() => { document.querySelectorAll('.theatre, .storybook, .region-banner, .banner, .vc-pop, .modal, .dialog, .reward').forEach(e => e.remove()); (window as any).__sv.paused = false; (window as any).__sv.closeUp = null; });
// the sky: day (alwaysDay) or a time of the game's day (0.8 = dusk, the lights come on)
export const sky = (page: any, t: number | null) => page.evaluate(async (t: number | null) => { const S = await import('/js/state.js' as any); if (t == null) S.settings.alwaysDay = true; else { S.settings.alwaysDay = false; (window as any).__sv.world.time = t; } }, t);
// game screens in the valley: the HUD, place names and floating signs hidden; the game's own pop-ups (speech box, reward,
// game window) stay
export async function quietUi(page: any) {
  await worldOnly(page, true);
  await page.evaluate(() => { const st = document.getElementById('reel-world'); if (st) st.textContent = '#huds, .nametags, .stick, #toast, #songBtn, .htoast { visibility: hidden !important; }'; });
}
// a finger mark that stays where the finger is while it drags (tracing)
export async function finger(page: any, x: number | null, y = 0) {
  await page.evaluate(([x, y]: [number | null, number]) => {
    let d = document.getElementById('reel-finger');
    if (x == null) { d && d.remove(); return; }
    if (!d) { d = document.createElement('div'); d.id = 'reel-finger'; d.style.cssText = 'position:fixed;width:54px;height:54px;border-radius:50%;border:5px solid rgba(255,255,255,.95);background:rgba(255,255,255,.35);box-shadow:0 0 12px rgba(60,30,90,.45);z-index:2147483647;pointer-events:none'; document.documentElement.appendChild(d); }
    d.style.left = x - 27 + 'px'; d.style.top = y - 27 + 'px';
  }, [x, y]);
}
// move the clock on until a test is true (a screen has opened), at most sec seconds
export async function until(rec: any, test: string, sec = 30) {
  for (let i = 0; i < sec * 10; i++) { if (await rec.page.evaluate(test)) return true; await rec.skip(0.1); await rec.page.waitForTimeout(20); }
  console.log('waited too long for', test); return false;
}
