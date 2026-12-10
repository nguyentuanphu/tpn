# one model's row (models.json, or the default places) as JSON on stdout:  python model.py <id> [model.json out]
import sys, os, json
i = sys.argv[1]; F = 'D:/WorkSpace/meshy/fitted'; M = json.load(open(os.path.join(os.path.dirname(__file__), 'models.json'), encoding='utf-8'))
r = M.get(i)
if r is None:
    if os.path.exists(f'{F}/{i}-own/{i}-dressed-hd.glb'): r = {'kind': 'friend', 'src': f'{F}/{i}-own/{i}-dressed-hd.glb', 'old': f'{F}/{i}-own/{i}-dressed-hd-packed.glb', 'model': i + '-hd'}
    else: r = {'kind': 'villager', 'src': f'{F}/{i}/{i}-mid.glb', 'old': f'{F}/{i}/{i}-mid-packed.glb', 'model': 'villager-' + i}
r.setdefault('cfg', {}); r.setdefault('eyes', {}); r.setdefault('server', os.environ.get('FACEUV_SERVER') or 'http://localhost:8797/')   # (FACEUV_SERVER: another worktree's page server for the friends, e.g. http://localhost:8801/)
r.setdefault('name', i)   # (the meshes are <name>-face-<mood>, and a friend's shots build the friend <name>)
# villagers are packed with gltfpack 0.24.0 (it keeps WebP pictures), friends with 0.20.0, as fit_person.ps1 does
r.setdefault('pack', '0.24.0' if r['kind'] == 'villager' else '0.20.0')
# "like": <id> (a friend's light model): the same face as that model's, made already. Its frame (bake.py) is taken from
# that model's bake, so the two face pictures lie pixel on pixel, and like.py copies its mood pictures (no eye finding on
# the light model's own 400 px picture)
if r.get('like'):
    c = json.load(open(f'{os.environ.get("FACEUV_OUT") or F}/faceuv-{r["like"]}/bake/cfg.json'))
    r['cfg'] = dict({k: c[k] for k in ('R', 'TH', 'Y0', 'Y1', 'XC', 'ZC', 'W')}, **r['cfg'])
if len(sys.argv) > 2: json.dump(r, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(r))
