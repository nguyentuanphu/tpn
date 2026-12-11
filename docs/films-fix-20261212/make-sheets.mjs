// One sheet per film: 16 moments spread over the whole film, each 640x360, 4 by 4, with the time written on each.
import { chromium } from 'file:///D:/WorkSpace/sv-release-check/tests/node_modules/playwright/index.mjs';
import fs from 'node:fs';
const dir = process.argv[2], out = process.argv[3]; fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'msedge' }); const p = await b.newPage({ viewport: { width: 2560, height: 1440 } });
const files = fs.readdirSync(dir).filter(x => x.endsWith('.mp4'));
for (const f of files) {
  const url = 'data:video/mp4;base64,' + fs.readFileSync(`${dir}/${f}`).toString('base64');
  await p.setContent(`<body style="margin:0;background:#000"><video id=v muted></video><canvas id=c width=2560 height=1440></canvas></body>`);
  const dur = await p.evaluate(async u => {
    const v = document.getElementById('v'), c = document.getElementById('c').getContext('2d'); v.src = u;
    await new Promise((r, j) => { v.onloadeddata = r; v.onerror = () => j('cannot play'); });
    for (let i = 0; i < 16; i++) {
      const t = v.duration * (i + 0.5) / 16; v.currentTime = t; await new Promise(r => v.onseeked = r);
      const x = (i % 4) * 640, y = Math.floor(i / 4) * 360; c.drawImage(v, x, y, 640, 360);
      c.fillStyle = '#000a'; c.fillRect(x, y, 70, 26); c.fillStyle = '#fff'; c.font = '20px sans-serif'; c.fillText(t.toFixed(1) + 's', x + 4, y + 20);
    }
    return v.duration;
  }, url);
  const png = await p.evaluate(() => document.getElementById('c').toDataURL('image/png'));
  fs.writeFileSync(`${out}/${f.replace('-v1.mp4', '')}.png`, Buffer.from(png.split(',')[1], 'base64'));
  console.log(f, dur.toFixed(1));
}
await b.close();
