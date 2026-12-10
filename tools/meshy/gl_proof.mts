// (GPU rendering, 10 Dec 2026) Same pictures drawn on the GPU and on SwiftShader, for a pixel comparison of the two ways.
// shots.mts and the auditor's pictures are not repeatable run to run (the game runs in real time: the idle pose, the
// random head turn and the valley behind change between runs), so they cannot show what the renderer alone changes.
// Here every source of change is pinned: Math.random is seeded before the game loads, the game loop and the clock
// (performance.now, Date.now) are stopped after the setup, the person is posed by avatar.animate at a fixed time, and only the person and the scene's lights are drawn.
//   cd tests; MESHY_GL=gpu|swiftshader SV_URL=http://localhost:8797/ node ../tools/meshy/gl_proof.mts <out> <id> <model> <glb>
// Writes close-<mood>-y<yaw>.png (512 px, the head as in shots.mts close) and far-<mood>-y<yaw>.png (48 px, the head
// about 18 px tall as on a phone at the game's distance), every mood at yaw -.7, 0, .7. A friend only.
import { open, clear } from '../../tests/harness.mts';
import { launchGL } from './gl.mts';
import { writeFileSync, mkdirSync, readFileSync } from 'node:fs';
const [OUT, ID, MODEL, GLB] = process.argv.slice(2);
if (!GLB) { console.error('usage: gl_proof.mts <out> <id> <model> <glb>'); process.exit(2); }
mkdirSync(OUT, { recursive: true });
const t0 = Date.now();
const b = await launchGL();
const body = readFileSync(GLB);
const route = async (ctx: any) => { await ctx.route('**/models/' + MODEL + '.glb', (r: any) => r.fulfill({ body, contentType: 'model/gltf-binary' })); };
const seed = () => { let s = 12345; Math.random = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x80000000; }; };
const P = await open(b, { w: 900, h: 700, fast: false, route, pre: seed }); await clear(P.page);
const shots: Record<string, string> = await P.page.evaluate(async ([ID]: any) => {
  const G = (window as any).__sv, A = await import(String('/js/avatar.js')), { THREE } = await import(String('/js/gfx.js')), R = G.renderer, out: Record<string, string> = {};
  const w = (ms: number) => new Promise(r => setTimeout(r, ms));
  await A.loadFriendModels(ID); await A.loadFriendModels(ID + '-hd');
  const av = A.buildAvatar({ set: 'boy', friend: ID, skin: '#f6c7a5' }, null, { hd: true });
  A.showHD(av, true); G.scene.add(av.root); await w(1500);
  window.requestAnimationFrame = (() => 0) as any; await w(300);   // (the game loop stops: nothing moves from here on)
  performance.now = () => 100000; Date.now = () => 1.8e12;   // (and the clock: the head's small turns read it while drawing)
  const M = av.modelHD || av.model; G.world.time = .42;
  for (const o of [...G.scene.children]) if (o !== av.root && !o.isLight) o.visible = false;
  av.root.visible = true; M.obj.visible = true; if (av.modelHD && av.model) av.model.obj.visible = false; if (av.rig) av.rig.visible = true;
  av.root.traverse((o: any) => o.layers.set(0));   // (the game's distance culling moves far things off layer 0, as in shots.mts)
  av.root.position.set(0, 0, 0); av.root.rotation.y = 0; let tris = 0;
  const grab = (name: string, cam: any, W: number) => {
    const rt = new THREE.WebGLRenderTarget(W, W); R.setRenderTarget(rt); R.setClearColor(0x8ab4d8, 1); R.clear(); R.render(G.scene, cam); tris += R.info.render.triangles;
    const px = new Uint8Array(W * W * 4); R.readRenderTargetPixels(rt, 0, 0, W, W, px); R.setRenderTarget(null); rt.dispose();
    const cv = document.createElement('canvas'); cv.width = W; cv.height = W; const x = cv.getContext('2d')!, im = x.createImageData(W, W);
    for (let y = 0; y < W; y++) im.data.set(px.subarray((W - 1 - y) * W * 4, (W - y) * W * 4), y * W * 4); x.putImageData(im, 0, 0);
    out[name] = cv.toDataURL('image/png');
  };
  for (const m of ['smile', 'blink', 'half', 'happy', 'o', 'sad', 'lookL', 'lookR', 'excited']) for (const yaw of [-.7, 0, .7]) {
    av.life = null; A.animate(av, 'idle', 10); av.life.seed = 3; A.animate(av, 'idle', 10.1);
    av.life.mood = m; av.life.blink = av.life.t + 60; av.life.glance = av.life.t + 60; av.life.feel = ''; M.follow(m);
    av.root.rotation.y = yaw; av.root.updateMatrixWorld(true);
    let head: any = null; M.obj.traverse((o: any) => { if (o.isBone && o.name === 'head') head = o; });
    const box = new THREE.Box3().setFromObject(M.obj, true), hp = head.getWorldPosition(new THREE.Vector3()), hh = Math.max(.3, box.max.y - hp.y), at = hp.clone().add(new THREE.Vector3(0, .23 * hh, 0));
    const close = new THREE.PerspectiveCamera(28, 1, .05, 200); close.position.copy(at).add(new THREE.Vector3(0, 0, hh * 2.38)); close.lookAt(at); grab(`close-${m}-y${yaw}`, close, 512);
    const far = new THREE.PerspectiveCamera(5.2, 1, .5, 200); far.position.copy(at).add(new THREE.Vector3(0, 4, 10.6)); far.lookAt(at); grab(`far-${m}-y${yaw}`, far, 48);
  }
  if (!tris) throw new Error('nothing was drawn');
  return out;
}, [ID]);
for (const [k, v] of Object.entries(shots)) writeFileSync(`${OUT}/${k}.png`, Buffer.from(v.split(',')[1], 'base64'));
console.log('done', OUT, Object.keys(shots).length, 'pictures', ((Date.now() - t0) / 1000).toFixed(1), 's');
await P.ctx.close(); await b.close();
