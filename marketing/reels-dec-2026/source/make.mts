// Puts one Reel together from its recorded footage: node make.mts <a|b> <en|vi> <framesdir> <out.mp4>
// <framesdir> holds one folder of frames per shot (<id>/f00001.jpg ..., 30 fps; video A's A4 is A4a + A4b). Each shot gets
// a slow zoom, its big word and its caption (the voice line) in the game's font (Baloo 2), white with a soft shadow; the
// shots cross-fade with a soft sparkle; then the 3 s end card. The voice lines (voice/) are laid on the jingle
// (marketing/source/music.py, quietly). Also writes <out>-cover.jpg (1080 x 1920), also built in as the mp4's cover.
// Pictures are drawn in the browser from http://localhost:8765/ (the repo served, for the fonts and the logo).
import fs from 'fs';
import { execFileSync } from 'child_process';
import { chromium } from 'playwright';
import { REELS, PROMISE, FADE, END } from './lines.mts';
const [name, lang, dir, out] = process.argv.slice(2);
const SRC = new URL('.', import.meta.url).pathname, k = lang === 'vi' ? 1 : 0, W = 1080, H = 1920, FPS = 30;
const R = REELS[name], DUR = JSON.parse(fs.readFileSync(SRC + 'voice/durations.json', 'utf8'));
const tmp = `${dir}/build-${lang}`; fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true });
const run = (cmd: string, args: string[]) => execFileSync(cmd, args, { stdio: ['ignore', 'ignore', 'inherit'] });
const ORIGIN = 'http://localhost:8765';
// where the big word and the caption sit on each shot (centre heights, px of 1920), away from the game's own buttons and
// words; zoom: how far the slow zoom goes (world shots more, game screens a little so no button is cut)
const LAYOUT: Record<string, { word: number, cap: number, zoom: number }> = {
  A1: { word: 330, cap: 1500, zoom: 1.08 }, A2: { word: 330, cap: 1500, zoom: 1.08 }, A3: { word: 330, cap: 1500, zoom: 1.08 },
  A4a: { word: 330, cap: 480, zoom: 1.03 }, A4b: { word: 330, cap: 480, zoom: 1.03 }, A5: { word: 330, cap: 1500, zoom: 1.08 },
  B1: { word: 360, cap: 1440, zoom: 1.03 }, B2: { word: 380, cap: 580, zoom: 1.03 }, B3: { word: 255, cap: 390, zoom: 1.03 },
  B4: { word: 440, cap: 1470, zoom: 1.03 }, B5: { word: 330, cap: 1250, zoom: 1.03 },
};
const OVER = { ...LAYOUT, ...JSON.parse(process.env.LAYOUT || '{}') };

// the clips: each shot's footage; A4 is two clips (the cookie, then Pass the Parcel) under one voice line
type Clip = { id: string, shot: string, n: number, dur: number };
const clips: Clip[] = [];
for (const s of R.shots) for (const id of (s.id === 'A4' ? ['A4a', 'A4b'] : [s.id])) {
  const n = fs.readdirSync(`${dir}/${id}/`).filter(f => f.endsWith('.jpg')).length;
  clips.push({ id, shot: s.id, n, dur: n / FPS });
}
// clip i starts (begins to fade in) at start[i]; the end card after the last
const start: number[] = []; let t = 0;
for (const c of clips) { start.push(t); t += c.dur - FADE; }
const endAt = t;
const speech = (id: string) => Math.max(0.6, DUR[`${id}-${lang}`] - 0.85);   // (each recording ends with about 0.9 s of quiet)
const lines: [string, number][] = []; let free = 0;
R.shots.forEach(s => { const ci = clips.findIndex(c => c.shot === s.id); const at = Math.max(start[ci] + 0.3, free); lines.push([s.id, at]); free = at + speech(s.id) + 0.25; });
lines.push([R.end.id, Math.max(endAt + 0.1, free)]);
// the end card is 3 s, longer only if its line needs it (it ends 0.5 s before the film does)
const CARD = Math.max(END, lines[lines.length - 1][1] + speech(R.end.id) + 0.5 - endAt), total = endAt + CARD;


// ---- pictures: words, captions, sparkles, end card, cover ----
const b = await chromium.launch({ executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium' });
const p = await b.newPage({ viewport: { width: W, height: H } });
await p.goto(`${ORIGIN}/marketing/source/stage.html`).catch(() => p.goto(ORIGIN + '/'));
const css = `<link rel="stylesheet" href="${ORIGIN}/marketing/source/fonts.css"><style>
body{margin:0;font-family:'Baloo 2',sans-serif;font-weight:800;color:#fff}
.t{position:absolute;left:50px;right:50px;text-align:center;transform:translateY(-50%);paint-order:stroke fill;-webkit-text-stroke:12px rgba(43,34,56,.62);text-shadow:0 4px 20px rgba(20,10,40,.6),0 2px 5px rgba(20,10,40,.55)}
.word{font-size:104px;line-height:1.02;letter-spacing:.5px;white-space:nowrap}
.cap{font-size:66px;line-height:1.12;font-weight:600;-webkit-text-stroke:10px rgba(43,34,56,.62)}
</style>`;
const shot = async (html: string, file: string, transparent = false) => {
  await p.setContent(`<html><head>${css}</head><body style="width:${W}px;height:${H}px;position:relative;overflow:hidden;${transparent ? 'background:transparent' : ''}">${html}</body></html>`);
  await p.evaluate(async () => { await Promise.all(["800 40px 'Baloo 2'", "600 40px 'Baloo 2'"].map(f => (document as any).fonts.load(f, 'Aàăâđêôơưấầẩẫậắằẳẵặềểễệốồổỗộớờởỡợứừửữựỳỷỹỵ'))); await (document as any).fonts.ready; });
  // a big word stays on one line (smaller if it must); a caption keeps to two lines
  await p.evaluate(() => { for (const e of document.querySelectorAll<HTMLElement>('.word')) { let f = parseFloat(getComputedStyle(e).fontSize); while (e.scrollWidth > e.clientWidth && f > 40) { f -= 2; e.style.fontSize = f + 'px'; } }
    for (const e of document.querySelectorAll<HTMLElement>('.cap')) { let f = parseFloat(getComputedStyle(e).fontSize); while (e.getBoundingClientRect().height > f * 1.12 * 2 + 4 && f > 40) { f -= 2; e.style.fontSize = f + 'px'; } } });
  await p.waitForTimeout(120);
  await p.screenshot({ path: file, omitBackground: transparent, type: file.endsWith('.png') ? 'png' : 'jpeg', quality: file.endsWith('.png') ? undefined : 92 });
};
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
for (const c of clips) {
  const s = R.shots.find(x => x.id === c.shot)!, L = OVER[c.id];
  await shot(`<div class="t word" style="top:${L.word}px">${esc(s.word[k])}</div><div class="t cap" style="top:${L.cap}px">${esc(s.say[k])}</div>`, `${tmp}/text-${c.id}.png`, true);
}
// the sparkle between shots: soft four-point stars, drawn here
const star = (x: number, y: number, r: number, c: string, o: number) => `<svg style="position:absolute;left:${x - r}px;top:${y - r}px;opacity:${o}" width="${2 * r}" height="${2 * r}" viewBox="-10 -10 20 20"><path d="M0-10C1-2 2-1 10 0 2 1 1 2 0 10-1 2-2 1-10 0-2-1-1-2 0-10Z" fill="${c}" style="filter:drop-shadow(0 0 3px ${c})"/></svg>`;
let rnd = 7; const rand = () => ((rnd = (rnd * 16807) % 2147483647) / 2147483647);
const stars = Array.from({ length: 34 }, () => star(60 + rand() * 960, 120 + rand() * 1680, 16 + rand() * 38, rand() < .5 ? '#fff6c8' : '#ffffff', .55 + rand() * .45)).join('');
await shot(`<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,rgba(255,255,255,.18),rgba(255,255,255,0) 70%)"></div>${stars}`, `${tmp}/sparkle.png`, true);
// end card: logo, the name, sparklevalley.au, the promise line
const brand = k ? 'Thung Lũng Lấp Lánh' : 'Sparkle Valley';
const card = (extra = '') => `<div style="position:absolute;inset:0;background:linear-gradient(180deg,#5ec8f2 0%,#a8e3f7 52%,#8fdc6a 52%,#5fb447 100%)"></div>
  ${stars.replace(/opacity:[0-9.]+/g, 'opacity:.35')}
  <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:44px;text-align:center;padding:0 60px">
    <img src="${ORIGIN}/marketing/source/icon-512.png" style="width:300px;height:300px;border-radius:66px;border:10px solid #fff;box-shadow:0 14px 40px rgba(43,34,56,.35)">
    <div style="font-size:${k ? 96 : 132}px;line-height:1.02;white-space:nowrap;color:#ffd23f;-webkit-text-stroke:12px #2b2238;paint-order:stroke fill;text-shadow:0 9px 0 #2b2238">${brand}</div>
    <div style="font-size:84px;color:#fff;background:#2b2238;border-radius:999px;padding:6px 52px 14px">sparklevalley.au</div>
    <div class="t" style="position:static;transform:none;font-size:${k ? 56 : 66}px;line-height:1.2;font-weight:800;max-width:960px">${esc(PROMISE[k])}</div>${extra}
  </div>`;
await shot(card(), `${tmp}/end.jpg`);
// cover: a frame of the film (video B's game screen enlarged, so its own top bar is off the picture), the headline in its language, the logo and the website
const head = ({ a: ['The valley gets ready for Christmas', 'Thung lũng đón Giáng sinh'], b: ['One tap, two languages', 'Một chạm, hai thứ tiếng'] } as Record<string, string[]>)[name][k];
const coverClip = name === 'a' ? 'A1' : 'B2', cf = `${dir}/${coverClip}/f${String(Math.round(clips.find(c => c.id === coverClip)!.n * (name === 'a' ? .5 : .55))).padStart(5, '0')}.jpg`;
await p.route('**/coverbg.jpg', r => r.fulfill({ body: fs.readFileSync(cf), contentType: 'image/jpeg' }));
const coverFile = out.replace(/\.mp4$/, '-cover.jpg');
await shot(`<div style="position:absolute;inset:0;background:url(${ORIGIN}/coverbg.jpg) ${name === 'a' ? 'center/cover' : 'center 58%/125% auto no-repeat'}"></div>
  <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(43,34,56,.62),rgba(43,34,56,.12) 38%,rgba(43,34,56,.1) 62%,rgba(43,34,56,.62))"></div>
  <div style="position:absolute;left:0;right:0;top:110px;display:flex;align-items:center;justify-content:center;gap:26px"><img src="${ORIGIN}/marketing/source/icon-512.png" style="width:140px;height:140px;border-radius:32px;border:7px solid #fff"><div style="font-size:${k ? 74 : 88}px;color:#ffd23f;-webkit-text-stroke:9px #2b2238;paint-order:stroke fill;text-shadow:0 7px 0 #2b2238">${brand}</div></div>
  <div class="t word" style="top:540px;font-size:120px;line-height:1.05;white-space:normal">${esc(head)}</div>
  <div style="position:absolute;left:0;right:0;bottom:150px;text-align:center"><span style="display:inline-block;font-size:72px;color:#fff;background:#2b2238;border-radius:999px;padding:6px 52px 14px">sparklevalley.au</span></div>`, coverFile);
await b.close();

// ---- video ----
const inputs: string[] = [], f: string[] = [];
clips.forEach((c, i) => {
  const L = OVER[c.id], z = L.zoom - 1;
  inputs.push('-framerate', String(FPS), '-i', `${dir}/${c.id}/f%05d.jpg`, '-loop', '1', '-framerate', String(FPS), '-t', c.dur.toFixed(3), '-i', `${tmp}/text-${c.id}.png`);
  // the words fade in just after the shot starts and out as it ends (a shot of a two-part line keeps them on across its cut)
  const first = i === 0 || clips[i - 1].shot !== c.shot, last = i === clips.length - 1 || clips[i + 1].shot !== c.shot;
  const fin = first ? `,fade=in:st=0.35:d=0.35:alpha=1` : '', fout = last ? `,fade=out:st=${(c.dur - FADE - 0.1).toFixed(2)}:d=0.35:alpha=1` : '';
  f.push(`[${2 * i}:v]scale=${2 * W}:${2 * H}:flags=lanczos,zoompan=z='1+${z}*on/${c.n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=${W}x${H}:fps=${FPS},setsar=1[z${i}]`);
  f.push(`[${2 * i + 1}:v]format=rgba${fin}${fout}[w${i}]`);
  f.push(`[z${i}][w${i}]overlay=0:0:shortest=1,format=yuv420p,trim=duration=${c.dur.toFixed(3)},setpts=PTS-STARTPTS[c${i}]`);
});
const ei = clips.length * 2;
inputs.push('-loop', '1', '-framerate', String(FPS), '-t', String(CARD + FADE), '-i', `${tmp}/end.jpg`);
f.push(`[${ei}:v]scale=${2 * W}:${2 * H},zoompan=z='1+0.04*on/${Math.round((CARD + FADE) * FPS)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=${W}x${H}:fps=${FPS},setsar=1,format=yuv420p[cend]`);
let lastV = 'c0', acc = clips[0].dur;
for (let i = 1; i <= clips.length; i++) {
  const nx = i < clips.length ? `c${i}` : 'cend', off = acc - FADE;
  f.push(`[${lastV}][${nx}]xfade=transition=fade:duration=${FADE}:offset=${off.toFixed(3)}[x${i}]`);
  lastV = `x${i}`; acc = off + (i < clips.length ? clips[i].dur : CARD + FADE);
}
// a soft sparkle over each change of shot (not inside A4's own cut)
const si = ei + 1; inputs.push('-loop', '1', '-framerate', String(FPS), '-t', String(total), '-i', `${tmp}/sparkle.png`);
const cuts = clips.map((c, i) => i ? start[i] : -1).filter((x, i) => i > 0 && clips[i].shot !== clips[i - 1].shot).concat(endAt);
f.push(`[${si}:v]format=rgba,split=${cuts.length}${cuts.map((_, j) => `[sp${j}]`).join('')}`);
cuts.forEach((ct, j) => {
  const st = Math.max(0, ct - 0.1);
  f.push(`[sp${j}]trim=duration=0.9,fade=in:st=0:d=0.3:alpha=1,fade=out:st=0.4:d=0.5:alpha=1,setpts=PTS-STARTPTS+${st.toFixed(3)}/TB[spk${j}]`);
  f.push(`[${lastV}][spk${j}]overlay=0:0:eof_action=pass[y${j}]`); lastV = `y${j}`;
});
f.push(`[${lastV}]format=yuv420p[vout]`);
run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...inputs, '-filter_complex', f.join(';'), '-map', '[vout]', '-t', total.toFixed(3), '-r', String(FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', `${tmp}/video.mp4`]);

// ---- audio: each line soon after its shot starts (never over the line before), the jingle quietly underneath ----
console.log('voice at', lines.map(([id, at]) => `${id} ${at.toFixed(2)}-${(at + speech(id)).toFixed(2)}`).join(', '), 'total', total.toFixed(2));
run('python3', [`${SRC}../../source/music.py`, `${tmp}/music.wav`, total.toFixed(2), '7']);
const aIn: string[] = [], aF: string[] = [];
lines.forEach(([id, at], i) => { aIn.push('-i', `${SRC}voice/${id}-${lang}.mp3`); const ms = Math.round(at * 1000); aF.push(`[${i + 1}:a]aresample=44100,adelay=${ms}|${ms},volume=1.7[a${i}]`); });
const audio = `${aF.join(';')};[0:a]volume=0.16[m];${lines.map((_, i) => `[a${i}]`).join('')}[m]amix=inputs=${lines.length + 1}:normalize=0:duration=longest,alimiter=limit=0.89:level=false[aout]`;
run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', `${tmp}/music.wav`, ...aIn, '-filter_complex', audio, '-map', '[aout]', '-t', total.toFixed(3), '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', `${tmp}/audio.m4a`]);
run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', `${tmp}/video.mp4`, '-i', `${tmp}/audio.m4a`, '-i', coverFile, '-map', '0:v', '-map', '1:a', '-map', '2', '-c', 'copy', '-c:v:1', 'mjpeg', '-disposition:v:1', 'attached_pic', '-t', total.toFixed(3), '-movflags', '+faststart', out]);
console.log('made', out, total.toFixed(1), 's');
