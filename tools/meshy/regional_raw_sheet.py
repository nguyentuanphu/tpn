# (10 Dec 2026) One picture per regional person after regional_raw_check.py: the ChatGPT front / left side / back on top,
# Meshy's model from the same three sides under it, and the 30k remesh, 9k remesh and rig fronts last, with the counts.
#   python tools/meshy/regional_raw_sheet.py <raw-check dir> <id> [<id> ...]
# Writes <dir>/<id>-sheet.jpg. Reference pictures: docs/meshy-regional-40-100/reference-images/<nnn>-<name>/.
import json, os, sys, glob
from PIL import Image, ImageDraw
D = sys.argv[1]; REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
H = 600; W = 400
for id_ in sys.argv[2:]:
    ref = glob.glob(os.path.join(REPO, 'docs', 'meshy-regional-40-100', 'reference-images', id_[1:] + '-*'))[0]
    rep = json.load(open(os.path.join(D, f'{id_}-raw.json')))
    sheet = Image.new('RGB', (3 * W, 3 * H + 120), (255, 255, 255)); dr = ImageDraw.Draw(sheet)
    def put(p, col, row):
        if not os.path.exists(p): dr.text((col * W + 10, row * H + 10), 'MISSING ' + os.path.basename(p), fill=(200, 0, 0)); return
        im = Image.open(p).convert('RGB'); im.thumbnail((W, H)); sheet.paste(im, (col * W + (W - im.width) // 2, row * H + (H - im.height) // 2))
    for c, v in enumerate(('front', 'left-side', 'back')): put(os.path.join(ref, v + '.png'), c, 0)
    for c, v in enumerate(('front', 'side', 'back')): put(os.path.join(D, f'{id_}-model-{v}.png'), c, 1)
    for c, k in enumerate(('remesh30k', 'remesh9k', 'rigged')): put(os.path.join(D, f'{id_}-{k}-front.png'), c, 2)
    y = 3 * H + 6
    for k, r in rep['files'].items():
        t = f"{k}: " + (r['error'] if 'error' in r else f"{r['kb']} KB, {r['tris']} tris, images {[(i[1], i[2]) for i in r['images']]}, bones {r['bones']}, skinned {r['skinned']}, size {r['size']}")
        dr.text((10, y), t, fill=(0, 0, 0)); y += 26
    sheet.save(os.path.join(D, f'{id_}-sheet.jpg'), quality=88)
    print('sheet', id_)
