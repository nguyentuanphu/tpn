# (animals-fit, 10 Dec 2026) Draw a 5 cm grid (labels every 10 cm, game metres) on grid_views.py's pictures and put
# front and side side by side: <dir>/<kind>-grid.png. Optional points to check a joints file: the joints are drawn
# as red dots with their names.
#   pyenv python tools/meshy/grid_draw.py <dir> <kind> [joints.json]
import json, os, sys
from PIL import Image, ImageDraw
D, K = sys.argv[1], sys.argv[2]
M = json.load(open(os.path.join(D, f'{K}-map.json')))
J = {}
if len(sys.argv) > 3:
    F = json.load(open(sys.argv[3], encoding='utf-8')); J = dict(F.get('joints', {}))
    for p in ('paw0', 'paw1'):
        if p in F: J[p] = F[p]
pics = []
for name in ('front', 'side'):
    v = M['views'][name]; im = Image.open(os.path.join(D, f'{K}-{name}.png')).convert('RGB'); d = ImageDraw.Draw(im)
    R, ppm, (ch, cz) = v['R'], v['ppm'], v['c']
    px = lambda h: R / 2 + (h - ch) * ppm
    pz = lambda z: R / 2 - (z - cz) * ppm
    half = R / 2 / ppm
    import math
    for i in range(math.floor((ch - half) / .05), math.ceil((ch + half) / .05) + 1):
        x = px(i * .05); major = i % 2 == 0
        d.line([(x, 0), (x, R)], fill=(90, 90, 200) if major else (190, 190, 230), width=1)
        if major: d.text((x + 2, 2), f'{i * .05:+.1f}', fill=(40, 40, 160))
    for i in range(math.floor((cz - half) / .05), math.ceil((cz + half) / .05) + 1):
        y = pz(i * .05); major = i % 2 == 0
        d.line([(0, y), (R, y)], fill=(90, 90, 200) if major else (190, 190, 230), width=1)
        if major: d.text((2, y + 2), f'{i * .05:.1f}', fill=(40, 40, 160))
    hi = 0 if name == 'front' else 1
    for n, p in J.items():
        x, y = px(p[hi]), pz(p[2]); d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(220, 30, 30)); d.text((x + 7, y - 6), n, fill=(200, 0, 0))
    d.text((R - 260, R - 16), f'{K} {name}: picture right = +{v["axis"][0]}', fill=(0, 0, 0))
    pics.append(im)
out = Image.new('RGB', (pics[0].width * 2, pics[0].height), 'white')
out.paste(pics[0], (0, 0)); out.paste(pics[1], (pics[0].width, 0))
out.save(os.path.join(D, f'{K}-grid.png')); print('wrote', os.path.join(D, f'{K}-grid.png'))
