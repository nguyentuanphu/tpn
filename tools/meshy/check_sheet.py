# (animals-fit, 10 Dec 2026) One look-check sheet per animal: the reference views sent to Meshy (front, left side, back)
# on the top row, the raw Meshy model (render_check.py: front, left, back, three-quarters) below, each 512 px.
#   python -I tools/meshy/check_sheet.py <renders dir> <out dir> <id> [<id> ...]
import json, os, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REN, OUT, IDS = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
S = 512

def refs(a):
    spec = json.load(open(os.path.join(ROOT, 'docs', 'meshy-animals', 'job-specifications', a + '.json'), encoding='utf-8'))
    base = 'meshy-regional-40-100' if a.startswith('r') and a[1:].isdigit() else 'meshy-production-20261107'
    return [os.path.join(ROOT, 'docs', base, im['localPath']) for im in spec['inputImages']]

def fit(p):
    im = Image.open(p).convert('RGB'); im.thumbnail((S, S)); bg = Image.new('RGB', (S, S), (235, 232, 226))
    bg.paste(im, ((S - im.width) // 2, (S - im.height) // 2)); return bg

for a in IDS:
    sheet = Image.new('RGB', (S * 4, S * 2 + 28), (255, 255, 255)); d = ImageDraw.Draw(sheet)
    for i, p in enumerate(refs(a)): sheet.paste(fit(p), (i * S, 28))
    for i, v in enumerate(('front', 'left', 'back', 'tq')):
        p = os.path.join(REN, '%s-%s.png' % (a, v))
        if os.path.exists(p): sheet.paste(fit(p), (i * S, S + 28))
    d.text((6, 6), '%s: reference front / left / back (top); Meshy 30k front / left / back / three-quarter (below)' % a, fill=(0, 0, 0))
    sheet.save(os.path.join(OUT, a + '-check.png')); print(os.path.join(OUT, a + '-check.png'))
