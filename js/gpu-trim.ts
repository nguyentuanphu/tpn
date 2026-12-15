// (#355, 10 Dec 2026 AEDT, owner: "do it in this round") On an iPhone the game went white or started again after a child
// walked through many places. The JS memory stayed level, but the graphics kept every shape and picture of every place
// visited (331 shapes at the start, 1824 after one tour of nine places, 2054 after three), and an iPhone has far less
// graphics memory than a computer. Two things keep it bounded:
// 1. Let go of far places: a shape or picture that has not been drawn for a while and whose every user is far from every
//    child (more than FAR m) has its graphics copy freed. Only the copy in the graphics is freed: the shape's points and the
//    picture stay in the page, so three.js sends them again by itself the next time they are drawn. A picture coming back
//    within WARM m is sent ahead, a few each frame, so walking back never stalls on many pictures at once. Shared shapes
//    and pictures are judged by every object that uses them: one near user keeps them.
// 2. Smaller pictures on iPhone and iPad: three.js shrinks any picture larger than the graphics' largest size when it
//    sends it, so on iOS that largest size is lowered (512 px on an iPhone, 1024 px on an iPad). A computer and an
//    Android device keep every picture as it is.
// Nothing here changes what a child sees: a freed shape is drawn the same once it is sent again.

type V3 = { x: number, y: number, z: number };
type Geo = { dispose(): void, boundingSphere?: { radius: number, center: V3 } | null, userData?: Record<string, unknown>, _listeners?: Record<string, unknown[]>, __gpuSeen?: number, __gpuFreed?: number, attributes?: Record<string, { array?: ArrayLike<number> }> };
type Tex = { dispose(): void, isTexture: true, image?: unknown, userData?: Record<string, unknown>, isRenderTargetTexture?: boolean, isVideoTexture?: boolean, isCubeTexture?: boolean, isDataTexture?: boolean, isCompressedTexture?: boolean, __gpuFreed?: number };
type Mat = Record<string, unknown> & { uniforms?: Record<string, { value?: unknown }>, __gpuSeen?: number };
type Skel = { boneTexture?: Tex | null, dispose(): void };
type Obj = { children: Obj[], geometry?: Geo, material?: Mat | Mat[], skeleton?: Skel, matrixWorld: { elements: ArrayLike<number> }, isMesh?: boolean, isPoints?: boolean, isLine?: boolean, isSprite?: boolean, isInstancedMesh?: boolean, isSkinnedMesh?: boolean, boundingSphere?: { radius: number } | null, userData: Record<string, unknown>, __gpuSeen?: number };
type Item = { object?: Obj | null, geometry?: Geo | null, material?: Mat | null };
type Renderer = {
  renderLists: { get(scene: unknown, i: number): { opaque: Item[], transmissive: Item[], transparent: Item[] } },
  properties: { get(t: unknown): { __webglInit?: boolean } },
  capabilities: { maxTextureSize: number },
  initTexture?: (t: unknown) => void
};

/** the texture slots of three.js materials (toon, standard, basic, sprite, points) */
const SLOTS = ['map', 'alphaMap', 'aoMap', 'bumpMap', 'displacementMap', 'emissiveMap', 'envMap', 'lightMap', 'metalnessMap', 'normalMap', 'roughnessMap', 'specularMap', 'gradientMap', 'matcap', 'clearcoatMap', 'clearcoatNormalMap', 'clearcoatRoughnessMap', 'sheenColorMap', 'sheenRoughnessMap', 'transmissionMap', 'thicknessMap', 'iridescenceMap', 'iridescenceThicknessMap', 'anisotropyMap', 'specularColorMap', 'specularIntensityMap'];

/** the largest picture side for this device: 512 on an iPhone, 1024 on an iPad, 0 (no limit) elsewhere */
export function textureCapFor(nav: { userAgent: string, platform?: string, maxTouchPoints?: number }, scr: { width: number, height: number }): number {
  const ios = /iPad|iPhone|iPod/.test(nav.userAgent) || (nav.platform === 'MacIntel' && (nav.maxTouchPoints || 0) > 1);
  if (!ios) return 0;
  return Math.min(scr.width, scr.height) < 600 ? 512 : 1024;
}
/** lower the graphics' largest picture size (three.js shrinks larger pictures as it sends them); again after a lost picture comes back */
export function capTextures(renderer: Renderer, cap: number) {
  if (cap > 0 && renderer.capabilities.maxTextureSize > cap) renderer.capabilities.maxTextureSize = cap;
}

export type GpuTrimStats = { passes: number, freedShapes: number, freedPictures: number, sentAhead: number, lastPass: { shapes: number, pictures: number, ms: number }, longestSlice: number };

export function createGpuTrim(o: {
  renderer: Renderer, scene: Obj & { environment?: unknown, background?: unknown },
  spots: () => { x: number, z: number }[],
  far?: number, warm?: number, hold?: number, slice?: number, every?: number
}) {
  const FAR = o.far ?? 160, WARM = o.warm ?? 135, HOLD = o.hold ?? 150, SLICE = o.slice ?? 400, EVERY = o.every ?? 3000;
  let drawn = 1; // main-scene pictures drawn so far (time stands still while a game covers the valley)
  const stats: GpuTrimStats = { passes: 0, freedShapes: 0, freedPictures: 0, sentAhead: 0, lastPass: { shapes: 0, pictures: 0, ms: 0 }, longestSlice: 0 };
  const freedTex = new Set<Tex>(); // pictures let go of, to send ahead when a child comes back near
  let warmQueue: Tex[] = [];
  // one pass over the scene, a slice each frame
  let stack: Obj[] | null = null, spots: { x: number, z: number }[] = [], next = 0, passMs = 0;
  let geo = new Map<Geo, number>(), tex = new Map<Tex, number>(), texSeen = new Map<Tex, number>(), skels = new Map<Skel, { d: number, seen: number }>();
  const nearOf = (ob: Obj) => {
    const e = ob.matrixWorld.elements;
    // (an instanced mesh is spread over many places: its own sphere is unknown until it is first drawn, so it is kept)
    const s = ob.isInstancedMesh ? ob.boundingSphere as { radius: number, center: V3 } | null | undefined : ob.geometry && ob.geometry.boundingSphere;
    if (ob.isInstancedMesh && !s) return -1;
    let x = e[12], z = e[14], r = 0;
    if (s) { // the sphere's middle in the valley, and its size with the object's scale (a merged shape sits at 0,0 but spans a place)
      const c = s.center; x += e[0] * c.x + e[4] * c.y + e[8] * c.z; z += e[2] * c.x + e[6] * c.y + e[10] * c.z;
      r = s.radius * Math.sqrt(Math.max(e[0] * e[0] + e[1] * e[1] + e[2] * e[2], e[4] * e[4] + e[5] * e[5] + e[6] * e[6], e[8] * e[8] + e[9] * e[9] + e[10] * e[10]));
    }
    let d = 1e9; for (const p of spots) d = Math.min(d, Math.hypot(p.x - x, p.z - z));
    return d - r;
  };
  const texOf = (m: Mat, each: (t: Tex) => void) => {
    for (const k of SLOTS) { const v = m[k] as Tex | undefined; if (v && v.isTexture) each(v); }
    if (m.uniforms) for (const k in m.uniforms) { const v = m.uniforms[k] && m.uniforms[k].value as Tex | undefined; if (v && v.isTexture) each(v); }
  };
  const near = (map: Map<any, number>, k: unknown, d: number) => { const was = map.get(k); if (was === undefined || d < was) map.set(k, d); };
  const visit = (ob: Obj) => {
    const g = ob.geometry, ms = ob.material;
    if (!g && !ms) return;
    const d = nearOf(ob);
    if (g && !ob.isSprite) near(geo, g, ob.userData.gpuKeep ? -1 : d);
    if (ob.isSkinnedMesh && ob.skeleton && ob.skeleton.boneTexture) {
      const sk = ob.skeleton, keep = !!ob.userData.gpuKeep || !!sk.boneTexture.userData?.gpuKeep;
      const kd = keep ? -1 : d, s = ob.__gpuSeen || 0;
      const cur = skels.get(sk);
      if (!cur) skels.set(sk, { d: kd, seen: s });
      else { if (kd < cur.d) cur.d = kd; if (s > cur.seen) cur.seen = s; }
    }
    if (ms) for (const m of Array.isArray(ms) ? ms : [ms]) { if (!m) continue; const s = m.__gpuSeen || 0;
      texOf(m, t => { near(tex, t, ob.userData.gpuKeep ? -1 : d); if ((texSeen.get(t) || 0) < s) texSeen.set(t, s); }); }
  };
  const sent = (g: Geo) => !!(g._listeners && g._listeners.dispose && g._listeners.dispose.length);
  const canFreeTex = (t: Tex) => !(t.isRenderTargetTexture || t.isVideoTexture || t.isCubeTexture || t.isCompressedTexture || !t.image || (t.userData && t.userData.gpuKeep) || t === o.scene.environment || t === o.scene.background);
  const finish = () => {
    const old = drawn - HOLD; let shapes = 0, pictures = 0;
    warmQueue = warmQueue.filter(t => tex.has(t)); // (a picture taken out of the valley meanwhile is not sent ahead)
    for (const [g, d] of geo) {
      if (d > FAR && (g.__gpuSeen || 0) < old && sent(g) && !(g.userData && g.userData.gpuKeep)) { g.dispose(); g.__gpuFreed = (g.__gpuFreed || 0) + 1; shapes++; }
    }
    for (const [t, d] of tex) {
      if (d > FAR && (texSeen.get(t) || 0) < old && canFreeTex(t) && o.renderer.properties.get(t).__webglInit) { t.dispose(); t.__gpuFreed = (t.__gpuFreed || 0) + 1; freedTex.add(t); pictures++; }
      else if (d < WARM && freedTex.has(t)) { freedTex.delete(t); if (!o.renderer.properties.get(t).__webglInit) warmQueue.push(t); }
    }
    for (const [sk, info] of skels) {
      if (info.d > FAR && info.seen < old && sk.boneTexture && canFreeTex(sk.boneTexture) && o.renderer.properties.get(sk.boneTexture).__webglInit) {
        sk.dispose();
        pictures++;
      }
    }
    // a picture let go of and no longer in the valley is forgotten
    for (const t of freedTex) if (!tex.has(t)) freedTex.delete(t);
    stats.passes++; stats.freedShapes += shapes; stats.freedPictures += pictures; stats.lastPass = { shapes, pictures, ms: Math.round(passMs * 10) / 10 };
    geo = new Map(); tex = new Map(); texSeen = new Map(); skels = new Map(); stack = null;
  };
  return {
    /** after each picture of the valley is drawn: mark what was in it */
    seen() {
      drawn++;
      const L = o.renderer.renderLists.get(o.scene, 0);
      for (const list of [L.opaque, L.transmissive, L.transparent]) for (const it of list) { if (it.object) it.object.__gpuSeen = drawn; if (it.geometry) it.geometry.__gpuSeen = drawn; if (it.material) it.material.__gpuSeen = drawn; }
    },
    /** each frame while a child plays: a slice of the pass, and two pictures sent ahead */
    tick(now: number) {
      for (let n = 0; n < 2 && warmQueue.length; n++) { const t = warmQueue.shift()!; if (!o.renderer.properties.get(t).__webglInit && o.renderer.initTexture) { o.renderer.initTexture(t); stats.sentAhead++; } }
      if (!stack) { if (now < next) return; next = now + EVERY; stack = [o.scene]; spots = o.spots(); passMs = 0; }
      const t0 = performance.now();
      for (let n = 0; n < SLICE && stack.length; n++) { const ob = stack.pop()!; visit(ob); for (const c of ob.children) stack.push(c); }
      const ms = performance.now() - t0; passMs += ms; if (ms > stats.longestSlice) stats.longestSlice = Math.round(ms * 10) / 10;
      if (!stack.length) finish();
    },
    /** after the 3D picture was lost and came back: three.js starts afresh, so does this */
    reset() { freedTex.clear(); warmQueue = []; stack = null; geo = new Map(); tex = new Map(); texSeen = new Map(); skels = new Map(); },
    stats: () => ({ ...stats, waiting: warmQueue.length, freedHeld: freedTex.size, drawn })
  };
}
