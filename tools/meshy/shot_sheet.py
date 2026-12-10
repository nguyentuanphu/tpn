# (animals-fit, 10 Dec 2026) Tile pet_shots.mts pictures at their own size (no scaling), one row per clip, so every
# shot can be looked at at full size: <out dir>/sheet-<kind>[-hd]-<n>.png, rows of front/side/tq/face/facetq (+back/top).
#   pyenv python tools/meshy/shot_sheet.py <fitted dir>/<kind> <kind> [hd|far]
import os, sys
from PIL import Image, ImageDraw
D, K = sys.argv[1], sys.argv[2]; which = sys.argv[3] if len(sys.argv) > 3 else 'hd'
S = os.path.join(D, 'shots'); pre = f'{K}-hd-' if which == 'hd' else f'{K}-'
files = sorted(f for f in os.listdir(S) if f.startswith(pre) and (which == 'hd' or not f.startswith(f'{K}-hd-')))
rows = {}
for f in files:
    clip, view = f[len(pre):-4].rsplit('-', 1); rows.setdefault(clip, {})[view] = f
for c in list(rows):   # (idle's back and top views get a row of their own, so a sheet is at most 5 pictures wide: 2000 px)
    extra = {v: rows[c].pop(v) for v in ('back', 'top') if v in rows[c]}
    if extra: rows[c + '(back,top)'] = {('front' if v == 'back' else 'side'): f for v, f in extra.items()}
order = ['idle', 'idle(back,top)'] + sorted(c for c in rows if not c.startswith('idle'))
order = [c for c in order if c in rows]
views = ['front', 'side', 'tq', 'face', 'facetq']
per = 4
for n in range(0, len(order), per):
    chunk = order[n:n + per]
    ims = [[Image.open(os.path.join(S, rows[c][v])) if v in rows[c] else None for v in views] for c in chunk]
    w = max(i.width for r in ims for i in r if i); h = max(i.height for r in ims for i in r if i)
    cols = [j for j in range(len(views)) if any(r[j] for r in ims)]
    out = Image.new('RGB', (w * len(cols), (h + 16) * len(chunk)), 'white'); d = ImageDraw.Draw(out)
    for ri, r in enumerate(ims):
        for ci, j in enumerate(cols):
            if r[j]: out.paste(r[j], (ci * w, ri * (h + 16) + 16))
            d.text((ci * w + 4, ri * (h + 16) + 2), f'{K} {which} {chunk[ri]} {views[j]}', fill=(0, 0, 0))
    p = os.path.join(D, f'sheet-{K}-{which}-{n // per}.png'); out.save(p); print(p, out.size)
