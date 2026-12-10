// (v1.08e nature, 6 Nov 2026 AEDT) The tiny part of the Blender nature models that is in the first download: the world's
// code marks a shape with the model that may replace it (natureModel), and the farm asks for a crop's model
// (natureGeo). js/world-nature.ts, loaded after the start, does the work; until then the marks wait here.
type Obj = { userData: Record<string, unknown> };
type Hook = { mark: (o: Obj, name: string) => void, geo: (name: string, at: { x: number, z: number }, ready: () => void) => unknown };
const waiting: [Obj, string][] = [], asks: [string, { x: number, z: number }, () => void][] = []; let hook: Hook = null;
/** mark a shape (a Mesh or an InstancedMesh, drawn with toonVC, its ground at y = 0) with the model that may replace it */
export function natureModel<T extends Obj>(o: T, name: string): T { o.userData.natureModel = name; if (hook) hook.mark(o, name); else waiting.push([o, name]); return o; }
/** a model's shape when it is here (null until then: draw the code shape); ready() is called once when it arrives */
export function natureGeo(name: string, at: { x: number, z: number }, ready: () => void): unknown { if (hook) return hook.geo(name, at, ready); if (asks.length < 40) asks.push([name, at, ready]); return null; }
export function setNatureHook(h: Hook) { hook = h; for (const [o, n] of waiting.splice(0)) h.mark(o, n); for (const [n, at, r] of asks.splice(0)) h.geo(n, at, r); }
// (owner, 10 Dec 2026 AEDT: "bushes do not fade") the copies of an InstancedMesh that a see-through ghost stands in for
// (js/seethrough.ts), as 'mesh id:copy': js/world-nature.ts keeps them hidden wherever it draws them (their tile or the
// close-up mesh, however the close-up copies are shuffled as the child walks), and says where a copy is drawn close up.
// Each holds the ghost (its matrix m, the copy's place, and its mesh), so js/softplants.ts can move a faded bush too.
export const ghosted = new Map<string, { m: unknown, mesh: unknown }>();
export const natureCopies: { at: ((src: unknown, i: number) => { mesh: unknown, j: number } | null) | null, of: ((mesh: unknown, j: number) => { src: unknown, i: number } | null) | null } = { at: null, of: null };
