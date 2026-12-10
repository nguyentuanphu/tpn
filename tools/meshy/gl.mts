// (GPU rendering, 10 Dec 2026; owner saw headless_shell.exe at ~66% CPU) The one place the Meshy picture tools (faceuv
// shots and auditor, game_shots, the friends' auditor) start Chromium. With MESHY_GL=gpu WebGL is drawn on the graphics
// card: Direct3D 11 through ANGLE, in the same Playwright headless shell as before (it reaches the GPU with these
// switches; tested 10 Dec 2026: RTX 3060 Ti, D3D11, so no channel change is needed).
//   MESHY_GL=gpu         --use-angle=d3d11 --enable-gpu --ignore-gpu-blocklist --force_high_performance_gpu
//                        (the last one picks the RTX 3060 Ti over the Intel UHD on this two-GPU PC)
//   MESHY_GL=swiftshader (default until the auditor check in docs/meshy-sol-eyes/HANDOFF.md "GPU rendering" is done)
//                        the old software WebGL (every frame on the CPU). To make the GPU the default: DEFAULT below.
// The renderer string (WEBGL_debug_renderer_info) is printed once per run, so every log says which way it drew; with
// gpu a page that still draws with SwiftShader stops the run instead of silently using the CPU.
//   cd tests; node ../tools/meshy/gl.mts        prints the renderer string for the current MESHY_GL and exits
import { createRequire } from 'node:module';
const { chromium } = createRequire(new URL('../../tests/package.json', import.meta.url))('playwright');
const DEFAULT = 'swiftshader';   // (WIP pause 10 Dec: pictures proved, the auditor counts not yet; then 'gpu')
export const GL = (process.env.MESHY_GL || DEFAULT).toLowerCase();
export function glOptions(): any {
  if (GL === 'swiftshader') return { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] };
  if (GL !== 'gpu') throw new Error(`MESHY_GL=${GL}: use gpu or swiftshader`);
  // (--force_high_performance_gpu: without it ANGLE took the Intel UHD on some runs and the RTX 3060 Ti on others)
  return { args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] };
}
export async function renderer(page: any): Promise<string> {
  return page.evaluate(() => {
    const gl = document.createElement('canvas').getContext('webgl2') || document.createElement('canvas').getContext('webgl');
    if (!gl) return 'no WebGL';
    const d = gl.getExtension('WEBGL_debug_renderer_info');
    return d ? `${gl.getParameter(d.UNMASKED_VENDOR_WEBGL)} | ${gl.getParameter(d.UNMASKED_RENDERER_WEBGL)}` : String(gl.getParameter(gl.RENDERER));
  });
}
// launch the browser and check the renderer on a blank page once
export async function launchGL(): Promise<any> {
  const b = await chromium.launch(glOptions());
  const p = await b.newPage(); const r = await renderer(p); await p.close();
  console.log(`MESHY_GL=${GL} renderer: ${r}`);
  if (GL === 'gpu' && /swiftshader|no WebGL/i.test(r)) { await b.close(); throw new Error(`MESHY_GL=gpu but WebGL draws with "${r}": set MESHY_GL=swiftshader to use the CPU`); }
  return b;
}
if ((process.argv[1] || '').replace(/\\/g, '/').endsWith('tools/meshy/gl.mts')) {
  const b = await launchGL(); await b.close();
}
