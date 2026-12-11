// (owner, 11 Dec 2026 AEDT: "when did I agree to these faces? where are the new eyes and the hair?") The round pictures of
// the four friends in each of the five skin tones (Who's playing, the HUD, settings, Grown-ups, rankings), made from the
// game's own high-detail models (js/friend-view.ts, the same eyes and hair as the friend up close in the valley) and kept
// as files, so a phone shows them at once and never needs to build the 3D model first:
//   serve the game (python -m http.server 8821 --protocol HTTP/1.1), then  SV_URL=http://localhost:8821/ node tools/make-friend-portraits.mts
// Writes icons/friends/<id>-face-<n>.webp, n = the skin's place in SKIN (js/state.ts), 320 by 320.
// Needs playwright (tests/node_modules).
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { chromium } = createRequire(path.join(ROOT, 'tests', 'package.json'))('playwright');
const URL = process.env.SV_URL || 'http://localhost:8821/';
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), page = await b.newPage();
await page.goto(URL, { waitUntil: 'load' });
const out: Record<string, string> = await page.evaluate(async () => {
  const V = await import('/js/friend-view.js'), S = await import('/js/state.js');
  const res: Record<string, string> = {};
  for (const id of ['finn', 'sol', 'clara', 'lumi']) for (let n = 0; n < S.SKIN.length; n++) {
    const t = document.createElement('canvas'); t.width = t.height = 320;
    if (!(await V.drawFriend(t, id, S.SKIN[n], .25, 'smile', true))) throw new Error('no picture ' + id);
    const c = document.createElement('canvas'); c.width = c.height = 320; const x = c.getContext('2d');
    x.fillStyle = '#f4ecda'; x.fillRect(0, 0, 320, 320); x.drawImage(t, 0, 0);
    res[`${id}-face-${n}`] = c.toDataURL('image/webp', .88);
  }
  return res;
});
for (const [k, u] of Object.entries(out)) {
  fs.writeFileSync(path.join(ROOT, 'icons', 'friends', k + '.webp'), Buffer.from(u.split(',')[1], 'base64'));
  console.log(`icons/friends/${k}.webp`);
}
await b.close();
