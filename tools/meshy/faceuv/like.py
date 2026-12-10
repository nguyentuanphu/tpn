# A friend's light model gets the same face as its high-detail model (instead of eyes.py): the moods, the eye holes and
# the baked face of that model's bake are copied into this bake. bake.py laid this model's face picture in that model's
# frame (model.py "like"), so the pictures lie pixel on pixel; build.py then puts them on this model's own triangles.
#   python like.py <bakedir> <model.json>
import sys, os, json, shutil
D, row = sys.argv[1], json.load(open(sys.argv[2]))
S = f'{os.environ.get("FACEUV_OUT") or "D:/WorkSpace/meshy/fitted"}/faceuv-{row["like"]}/bake'
a, b = json.load(open(os.path.join(S, 'cfg.json'))), json.load(open(os.path.join(D, 'cfg.json')))
for k in ('W', 'H', 'Y0', 'Y1', 'XC', 'ZC', 'TH'):
    if abs(a[k] - b[k]) > 1e-6: raise SystemExit(f'like: the frames differ ({k} {a[k]} against {b[k]}): bake this model with model.py "like"')
names = ['face-mask.png', 'eye-hole-full.png', 'eye-hair.png', 'face-underskin.png', 'eyes.json', 'moods-sheet.png'] + [f for f in os.listdir(S) if f.startswith('mood-') and f.endswith('.png')]
shutil.copy(os.path.join(S, 'face-bake.png'), os.path.join(D, 'face-bake-own.png'))   # (this model's own bake kept aside)
for f in names + ['face-bake.png']: shutil.copy(os.path.join(S, f), os.path.join(D, f))
print('like', row['like'], 'copied', len(names) + 1, 'pictures from', S)
