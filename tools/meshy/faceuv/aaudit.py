# The auditor's face pass for animals (face-UV lids): reads the pictures ashots.mts drew in audit mode (the idle pose, each
# view drawn open, shut and happy pixel for pixel alike, open with the lid meshes taken away, and the lid meshes alone in
# the hole atlas's colours) and counts, per view and mood:
#   eye    texels inside the erased eye (not on the lash line) that do not look like the fur round it: much paler than its
#          palest texels or much darker than its darkest (an eye white, an iris or an outline showing through or left in
#          the fill; the old lids' 'lid' check);
#   rim    texels of the lid mesh outside the erased eye and the lash line that differ from the open face (the copy is the
#          head's own surface with the same fur there: any difference is a seam, a z-fight, a poke-through or a blur edge);
#   stray  texels outside the lid meshes that differ between open and shut (nothing else may change with a mood);
#   speck  texels where the open face (lids shrunk to 0.001) differs from the face with no lid meshes at all.
# A difference is more than 14 of 255 in a channel. Limits: every count at most 6 texels (antialiasing at a slant); a
# model needs nothing of its own.   python aaudit.py <shots dir> [limit]
# Writes <shots>/audit/summary.json, summary.txt and, for every failing case, <view>-<mood>-marks.png (red marks).
import sys, os, json, glob, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from img import load, save, dilate
D = os.path.join(sys.argv[1], 'audit'); LIM = int(sys.argv[2]) if len(sys.argv) > 2 else 6
views = sorted({os.path.basename(p).rsplit('-', 1)[0] for p in glob.glob(os.path.join(D, '*-open.png'))})
L = lambda a: a[..., :3] @ np.array([.3, .59, .11])
rows = []; worst = {}
for v in views:
    g = lambda k: load(os.path.join(D, f'{v}-{k}.png'))[..., :3]
    op, hid = g('open'), g('hidden')
    speck = (np.abs(op - hid).max(-1) > 14 / 255)
    for mood in ('shut', 'joy'):
        if not os.path.exists(os.path.join(D, f'{v}-m{mood}.png')): continue
        im, mk = g(mood), g('m' + mood)
        lid = mk[..., 0] > .5; hole = lid & (mk[..., 1] > .5); lash = lid & (mk[..., 2] > .5)
        diff = np.abs(im - op).max(-1) > 14 / 255
        rim = lid & ~dilate(hole, 2) & ~dilate(lash, 2) & diff
        stray = ~dilate(lid, 2) & diff
        ring = lid & ~dilate(hole, 4) & ~dilate(lash, 2)
        eye = np.zeros_like(lid)
        if ring.sum() > 20 and hole.any():
            lr = L(im)[ring]; lo, hi = np.percentile(lr, 2), np.percentile(lr, 98)
            eye = hole & ~dilate(lash, 2) & ((L(im) > hi + .12) | (L(im) < lo - .12))
        r = dict(view=v, mood=mood, eye=int(eye.sum()), rim=int(rim.sum()), stray=int(stray.sum()), speck=int(speck.sum()), lid_px=int(lid.sum()), hole_px=int(hole.sum()))
        r['fail'] = [k for k in ('eye', 'rim', 'stray', 'speck') if r[k] > LIM]
        rows.append(r)
        for k in ('eye', 'rim', 'stray', 'speck'): worst[k] = max(worst.get(k, 0), r[k])
        if r['fail']:
            m = im.copy(); bad = eye | rim | stray | speck
            m[dilate(bad, 1)] = (1, 0, 0); m[bad] = (1, 1, 0); save(os.path.join(D, f'{v}-{mood}-marks.png'), m)
fails = [r for r in rows if r['fail']]
json.dump(dict(limit=LIM, cases=len(rows), failing=len(fails), worst=worst, rows=rows), open(os.path.join(D, 'summary.json'), 'w'), indent=1)
txt = [f'face pass: {len(rows)} cases, {len(fails)} failing (limit {LIM} texels); worst ' + ', '.join(f'{k} {v}' for k, v in worst.items())]
txt += [f"  {r['view']} {r['mood']}: " + ', '.join(f"{k} {r[k]}" for k in r['fail']) for r in fails]
open(os.path.join(D, 'summary.txt'), 'w').write('\n'.join(txt) + '\n'); print('\n'.join(txt))
