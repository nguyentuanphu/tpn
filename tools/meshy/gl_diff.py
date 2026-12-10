"""(GPU rendering, 10 Dec 2026) Compare two folders of pictures drawn the two ways (MESHY_GL=swiftshader and gpu).
  python -I tools/meshy/gl_diff.py <dir a> <dir b> <out dir> [prefix]
For every PNG in both (whose name starts with prefix, if given): max and mean absolute difference over R,G,B (0..255),
the share of pixels off by more than 8 and by more than 32 in any channel, and a diff picture <out>/<name> (the
difference times 4, black = the same). Pictures of different sizes are listed, not compared. Writes <out>/diff.txt
(worst mean first) and prints the totals. PIL only (system python)."""
import sys, os
from PIL import Image, ImageChops, ImageStat

a, b, out = sys.argv[1:4]
pre = sys.argv[4] if len(sys.argv) > 4 else ''
os.makedirs(out, exist_ok=True)
rows, odd = [], []
for n in sorted(f for f in os.listdir(a) if f.endswith('.png') and f.startswith(pre) and os.path.exists(os.path.join(b, f))):
    x = Image.open(os.path.join(a, n)).convert('RGB'); y = Image.open(os.path.join(b, n)).convert('RGB')
    if x.size != y.size:
        odd.append(f'{n} {x.size} {y.size}'); continue
    d = ImageChops.difference(x, y)
    mx = max(e[1] for e in d.getextrema()); mean = sum(ImageStat.Stat(d).mean) / 3
    r, g, bb = d.split(); m = ImageChops.lighter(ImageChops.lighter(r, g), bb); h = m.histogram(); tot = x.size[0] * x.size[1]
    rows.append((n, mx, mean, 100 * sum(h[9:]) / tot, 100 * sum(h[33:]) / tot))
    d.point(lambda v: min(255, v * 4)).save(os.path.join(out, n))
rows.sort(key=lambda r: -r[2])
avg = lambda k: sum(r[k] for r in rows) / len(rows)
lines = [f'{len(rows)} pictures compared, {len(odd)} of a different size' + (': ' + '; '.join(odd) if odd else ''),
         f'max over all {max(r[1] for r in rows)}; mean of means {avg(2):.3f}; worst mean {rows[0][2]:.3f} ({rows[0][0]}); '
         f'pixels off >8: mean {avg(3):.3f}% worst {max(r[3] for r in rows):.3f}%; >32: mean {avg(4):.3f}% worst {max(r[4] for r in rows):.3f}%',
         'name max mean %>8 %>32']
lines += [f'{n} {mx} {mn:.3f} {p8:.3f} {p32:.3f}' for n, mx, mn, p8, p32 in rows]
open(os.path.join(out, 'diff.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines[:2]))
