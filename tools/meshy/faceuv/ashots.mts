// (face UV for animals, 10 Dec 2026) an animal's face the way the player sees it, drawn by the game's own code (the pets
// branch's js/modelkit.ts and js/creatures.ts), for the face-UV lids against the old lid pieces. Nothing is installed:
// the model's URLs (models/world/creature-<id>-hd.glb and creature-<id>.glb) are answered with the given files.
//   cd tests; SV_URL=http://localhost:8804/ node ../tools/meshy/faceuv/ashots.mts <out dir> <id> <near.glb> <far.glb|-> [close|device|audit|all] [<hole atlas png>]
// The pet is the child's own pet (as tools/meshy/pet_board.mts asks for it), drawn on an open stage of grass with the
// game's lights for the close-ups and the audit, and in the valley with the game's own camera for the device shots.
// The moods are shown the game's way (js/modelkit.ts tickWorldModels): the shut<i> / joy<i> bones whole or at 0.001.
//   close:  close-<mood>-y<yaw>.png, 1024 px, moods open, shut, joy (on the idle pose: pixel for pixel the same pose) and
//           the real clips sleep, <happy move>, cheer; yaw -1.2 .. 1.2, and from above and below.
//   device: <dev>-<mood>-y<yaw>.png, the head cut out of the game's own screen at its real size (phone 390x844, tablet
//           820x1180, computer 1280x800), the pet beside the child turned to the camera by yaw 0, +-.7; <dev>-full.png.
//   audit:  audit\<view>-{open,shut,joy,hidden,mshut,mjoy}.png at 640 px on the idle pose: open, shut, happy; open with the
//           lid meshes taken away; and the lid meshes alone drawn with the hole atlas (red = lid, green = the erased eye,
//           blue = the lash line), everything else black, for aaudit.py.
import { createRequire } from 'node:module';
import { open, clear } from '../../../tests/harness.mts';
import { writeFileSync, mkdirSync, readFileSync, existsSync } from 'node:fs';
const { chromium } = createRequire(new URL('../../../tests/package.json', import.meta.url))('playwright');
const [OUT, ID, NEAR, FAR = '-', WHAT = 'all', HOLE = ''] = process.argv.slice(2);
if (!NEAR) { console.error('usage: ashots.mts <out> <id> <near.glb> <far.glb|-> [close|device|audit|all] [hole.png]'); process.exit(2); }
mkdirSync(OUT, { recursive: true });
const GL = process.env.MESHY_GL === 'gpu' ? ['--use-angle=d3d11'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
const b = await chromium.launch({ args: GL });
const near = readFileSync(NEAR), far = FAR !== '-' ? readFileSync(FAR) : null, hole = HOLE && existsSync(HOLE) ? readFileSync(HOLE) : null;
const route = async (ctx: any) => {
  await ctx.route(`**/models/world/creature-${ID}-hd.glb`, (r: any) => r.fulfill({ body: near, contentType: 'model/gltf-binary' }));
  if (far) await ctx.route(`**/models/world/creature-${ID}.glb`, (r: any) => r.fulfill({ body: far, contentType: 'model/gltf-binary' }));
  if (hole) await ctx.route('**/__faceuv/hole.png', (r: any) => r.fulfill({ body: hole, contentType: 'image/png' }));
};
const setup = async (page: any) => page.evaluate(async ([kind]: any) => {
  const G = (window as any).__sv, h = G.heroes[0];
  const go = () => { document.querySelectorAll('.storybook, .dialog, .modal, .reward').forEach(e => e.remove()); G.paused = false; }; go();
  h.profile.pets = [{ kind, name: '' }]; G.pets.sync();
  let L: any = null; for (let i = 0; i < 300; i++) { go(); await new Promise(r => setTimeout(r, 200)); L = G.pets.live()[0]; const r = L && L.obj.userData.rig; if (r && r.model && r.hd) break; }
  const r = L && L.obj.userData.rig; if (!r || !r.model) return { error: 'no model' };
  const { CREATURE_HAPPY } = await import(String('/js/creatures.js'));
  (window as any).__brd = { L, h, t: 100 };
  return { ok: true, happy: CREATURE_HAPPY[kind] || 'hop' };
}, [ID]);
// one pose and many pictures: [clip, seconds, lids ('' = as the clip has them, 'open', 'shut', 'joy'), views, kind]
const draw = async (page: any, clip: string, at: number, lids: string, views: any[], W: number, mode: string, stage: boolean) => page.evaluate(async ([clip, at, lids, views, W, mode, stage]: any) => {
  const G = (window as any).__sv, F = (window as any).__brd, { THREE } = await import(String('/js/gfx.js')), { L, h } = F;
  document.querySelectorAll('.storybook, .dialog, .modal, .reward').forEach(e => e.remove()); G.paused = false;
  const r = L.obj.userData.rig; if (!(r.model.has && r.model.has(clip))) return { missing: clip };
  const dt = 1 / 30; for (let k = 0; k < Math.round((at + .35) / dt); k++) { L.want = clip; L.wantT = 5; L.obj.position.set(h.pos.x + 1.2, h.pos.y, h.pos.z + 1.2); L.obj.rotation.y = h.yaw; F.t += dt; G.world.update(dt, F.t); }
  const model = r.model.obj;
  const setLids = (k: string) => { for (const i of [0, 1]) { const s = model.getObjectByName('shut' + i), j = model.getObjectByName('joy' + i);
    if (s) s.scale.setScalar(k === 'shut' ? 1 : .001); if (j) j.scale.setScalar(k === 'joy' ? 1 : .001); } };
  if (lids) setLids(lids);
  let top = h.av.root; while (top.parent) top = top.parent;
  const o = L.obj, par = o.parent;
  let scene = top;
  if (stage) {
    if (!F.stage) { const st = new THREE.Scene(); st.background = new THREE.Color(0xcfe3f2);
      top.traverse((q: any) => { if (q.isLight) { const c = q.clone(); if (q.target) { c.target = q.target.clone(); st.add(c.target); } st.add(c); } });
      const gr = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), new THREE.MeshLambertMaterial({ color: 0x7fb069 })); gr.rotation.x = -Math.PI / 2; st.add(gr); F.stage = st; F.ground = gr; }
    F.ground.position.set(o.position.x, o.position.y - .002, o.position.z); F.stage.add(o); scene = F.stage;
  }
  o.updateMatrixWorld(true);
  const hid: any[] = []; o.traverse((q: any) => { if (q.isSprite && q.visible) { q.visible = false; hid.push(q); } });
  const R = G.renderer, out: any = {};
  const SRGB = new Uint8Array(256).map((_, i) => { const v = i / 255; return Math.round(255 * (v <= .0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - .055)); });
  const grab = (cam: any, w: number, hh: number, srgb = true) => { const rt = new THREE.WebGLRenderTarget(w, hh, { samples: 4 }); R.setRenderTarget(rt); R.clear(); R.render(scene, cam); const px = new Uint8Array(w * hh * 4); R.readRenderTargetPixels(rt, 0, 0, w, hh, px); R.setRenderTarget(null); rt.dispose();
    const cv = document.createElement('canvas'); cv.width = w; cv.height = hh; const x = cv.getContext('2d')!; const im = x.createImageData(w, hh);
    for (let yy = 0; yy < hh; yy++) for (let xx = 0; xx < w; xx++) { const s = ((hh - 1 - yy) * w + xx) * 4, d = (yy * w + xx) * 4; for (let c = 0; c < 3; c++) im.data[d + c] = srgb ? SRGB[px[s + c]] : px[s + c]; im.data[d + 3] = 255; }
    x.putImageData(im, 0, 0); return cv.toDataURL('image/png'); };
  const head = model.getObjectByName('head'), e0 = model.getObjectByName('shut0'), e1 = model.getObjectByName('shut1');
  const hq = head.getWorldQuaternion(new THREE.Quaternion()), fwd = new THREE.Vector3(0, 0, 1).applyQuaternion(hq); fwd.y = 0; fwd.normalize();
  // (the eyes' middle: the shut bones sit on them; measured with the bones whole)
  const s0 = e0.scale.x, s1 = e1.scale.x; e0.scale.setScalar(1); e1.scale.setScalar(1); model.updateMatrixWorld(true);
  const fc = e0.getWorldPosition(new THREE.Vector3()).add(e1.getWorldPosition(new THREE.Vector3())).multiplyScalar(.5), fr = e0.getWorldPosition(new THREE.Vector3()).distanceTo(e1.getWorldPosition(new THREE.Vector3()));
  e0.scale.setScalar(s0); e1.scale.setScalar(s1); model.updateMatrixWorld(true);
  const faceCam = (yaw: number, pitch: number, dist = 7.5) => { const cam = new THREE.PerspectiveCamera(30, 1, .01, 100); const dir = fwd.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), yaw); dir.applyAxisAngle(new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize(), pitch); dir.normalize();
    cam.position.copy(fc).addScaledVector(dir, fr * dist); cam.lookAt(fc.clone().add(new THREE.Vector3(0, -fr * .2, 0))); cam.updateMatrixWorld(true); return cam; };
  const lidMeshes: any[] = []; model.traverse((q: any) => { if (q.isMesh && /-(shut|joy)\d$/.test(q.name)) lidMeshes.push(q); });
  if (mode === 'pictures') for (const [name, yaw, pitch] of views) out[name] = grab(faceCam(yaw, pitch), W, W);
  else if (mode === 'audit') {
    for (const [name, yaw, pitch] of views) {
      const cam = faceCam(yaw, pitch, 5.5);
      for (const k of ['open', 'shut', 'joy']) { setLids(k); model.updateMatrixWorld(true); out[name + '-' + k] = grab(cam, W, W); }
      setLids('open'); lidMeshes.forEach(q => { q.visible = false; }); out[name + '-hidden'] = grab(cam, W, W); lidMeshes.forEach(q => { q.visible = true; });
      // the lid meshes alone with the hole atlas, everything else black (its depth kept)
      if (!F.holeTex) F.holeTex = await new THREE.TextureLoader().loadAsync('/__faceuv/hole.png').catch(() => null);
      if (F.holeTex) {
        F.holeTex.flipY = false; F.holeTex.colorSpace = THREE.NoColorSpace; F.holeTex.minFilter = F.holeTex.magFilter = THREE.NearestFilter; F.holeTex.generateMipmaps = false; F.holeTex.needsUpdate = true;
        const keep = new Map(); const black = new THREE.MeshBasicMaterial({ color: 0x000000 }), lidm = new THREE.MeshBasicMaterial({ map: F.holeTex, side: THREE.FrontSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, toneMapped: false });
        const bg = scene.background; scene.background = new THREE.Color(0x000000); const gv = F.ground && F.ground.visible; if (F.ground) F.ground.visible = false;
        o.traverse((q: any) => { if (q.isMesh) { keep.set(q, q.material); q.material = /-(shut|joy)\d$/.test(q.name) ? lidm : black; } });
        for (const k of ['shut', 'joy']) { setLids(k); model.updateMatrixWorld(true); out[name + '-m' + k] = grab(cam, W, W, false); }
        keep.forEach((m, q) => { q.material = m; }); scene.background = bg; if (F.ground) F.ground.visible = gv;
      }
      setLids('open');
    }
  } else if (mode === 'device') {
    // the game's own camera at its own place, the pet beside the child, turned to the camera by yaw
    const cam = h.cam || G.camera, cv = R.domElement; const Wc = cv.width, Hc = cv.height;
    for (const [name, yaw] of views) {
      const dx = cam.position.x - o.position.x, dz = cam.position.z - o.position.z; o.rotation.y = Math.atan2(dx, dz) + yaw; o.updateMatrixWorld(true);
      const p = head.getWorldPosition(new THREE.Vector3()).lerp(fc, .7), q = p.clone().project(cam), q2 = p.clone().add(new THREE.Vector3(0, fr * 1.6, 0)).project(cam);
      const cx = (q.x + 1) / 2 * Wc, cy = (1 - q.y) / 2 * Hc, half = Math.max(16, Math.round(Math.abs(q2.y - q.y) / 2 * Hc * 1.3));
      const rt = new THREE.WebGLRenderTarget(Wc, Hc, { samples: 4 }); R.setRenderTarget(rt); R.clear(); R.render(scene, cam); const px = new Uint8Array(Wc * Hc * 4); R.readRenderTargetPixels(rt, 0, 0, Wc, Hc, px); R.setRenderTarget(null); rt.dispose();
      const x0 = Math.max(0, Math.round(cx - half)), y0 = Math.max(0, Math.round(cy - half)), w = Math.min(Wc - x0, half * 2), hh = Math.min(Hc - y0, half * 2);
      const c2 = document.createElement('canvas'); c2.width = w; c2.height = hh; const x = c2.getContext('2d')!, im = x.createImageData(w, hh);
      for (let yy = 0; yy < hh; yy++) for (let xx = 0; xx < w; xx++) { const s = ((Hc - 1 - (y0 + yy)) * Wc + x0 + xx) * 4, d = (yy * w + xx) * 4; for (let c = 0; c < 3; c++) im.data[d + c] = SRGB[px[s + c]]; im.data[d + 3] = 255; }
      x.putImageData(im, 0, 0); out[name] = c2.toDataURL('image/png'); out[name + '-info'] = JSON.stringify({ dist: cam.position.distanceTo(p), headPx: half * 2 / 1.3 });
    }
  }
  hid.forEach(q => { q.visible = true; }); if (stage) par.add(o); o.updateMatrixWorld(true);
  return out;
}, [clip, at, lids, views, W, mode, stage]);
const save = (name: string, url: string) => { if (name.endsWith('-info')) return; writeFileSync(`${OUT}/${name}.png`, Buffer.from(url.split(',')[1], 'base64')); };
const VIEWS: [string, number, number][] = [-1.2, -.7, -.4, 0, .4, .7, 1.2].map(y => [`y${y}`, y, 0] as [string, number, number]).concat([['above', 0, .45], ['below', 0, -.4]]);
const retry = async (f: () => Promise<any>) => { for (let a = 0; a < 3; a++) { try { return await f(); } catch (e) { console.log('retry', String(e).slice(0, 120)); } } return null; };
if (WHAT === 'close' || WHAT === 'all' || WHAT === 'audit') {
  const P = await open(b, { w: 900, h: 700, fast: false, route }); await clear(P.page);
  const s: any = await setup(P.page); console.log(ID, JSON.stringify(s)); if (!s.ok) process.exit(1);
  await P.page.clock.install(); await P.page.clock.pauseAt(Date.now() + 2000);
  if (WHAT !== 'audit') {
    const MOODS: [string, string, number, string][] = [['open', 'idle', .6, 'open'], ['shut', 'idle', .6, 'shut'], ['joy', 'idle', .6, 'joy'], ['sleep', 'sleep', 1.0, ''], ['happy', s.happy, .9, ''], ['cheer', 'cheer', .5, '']];
    for (const [mood, clip, at, lids] of MOODS) {
      const res = await retry(() => draw(P.page, clip, at, lids, VIEWS.map(([n, y, p]) => [`close-${mood}-${n}`, y, p]), 1024, 'pictures', true));
      if (!res || res.missing) { console.log('missing', mood, clip); continue; }
      for (const [k, v] of Object.entries(res)) save(k, v as string); console.log('close', mood);
    }
  }
  if (WHAT === 'audit' || WHAT === 'all') {
    mkdirSync(`${OUT}/audit`, { recursive: true });
    for (const v of VIEWS) {
      const res = await retry(() => draw(P.page, 'idle', .6, 'open', [v], 640, 'audit', true));
      if (!res) { console.log('audit view failed', v[0]); continue; }
      for (const [k, val] of Object.entries(res)) writeFileSync(`${OUT}/audit/${k}.png`, Buffer.from((val as string).split(',')[1], 'base64'));
      console.log('audit', v[0]);
    }
  }
  await P.ctx.close();
}
if (WHAT === 'device' || WHAT === 'all') for (const dev of [{ name: 'phone', w: 390, h: 844, touch: true }, { name: 'tablet', w: 820, h: 1180, touch: true }, { name: 'computer', w: 1280, h: 800, touch: false }]) {
  const P = await open(b, { w: dev.w, h: dev.h, touch: dev.touch, fast: false, route }); await clear(P.page);
  const s: any = await setup(P.page); if (!s.ok) { console.log(dev.name, 'no model'); await P.ctx.close(); continue; }
  await P.page.clock.install(); await P.page.clock.pauseAt(Date.now() + 2000);
  writeFileSync(`${OUT}/${dev.name}-full.png`, await P.page.screenshot());
  for (const [mood, clip, at, lids] of [['open', 'idle', .6, 'open'], ['shut', 'idle', .6, 'shut'], ['joy', 'idle', .6, 'joy'], ['sleep', 'sleep', 1.0, ''], ['happy', s.happy, .9, '']] as [string, string, number, string][]) {
    const res = await retry(() => draw(P.page, clip, at, lids, [-.7, 0, .7].map(y => [`${dev.name}-${mood}-y${y}`, y]), 0, 'device', false));
    if (!res || res.missing) continue;
    for (const [k, v] of Object.entries(res)) { if (k.endsWith('-info')) { if (mood === 'open' && k.includes('y0-')) console.log(dev.name, v); continue; } save(k, v as string); }
  }
  await P.ctx.close();
}
await b.close();
console.log('done', OUT);
