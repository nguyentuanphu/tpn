# one animal's row (animals.json, or the default place) as JSON on stdout:  python amodel.py <id> [out.json]
import sys, os, json
i = sys.argv[1]; M = json.load(open(os.path.join(os.path.dirname(__file__), 'animals.json'), encoding='utf-8'))
r = M.get(i)
if r is None:
    d = f'D:/WorkSpace/meshy/animals/{i}'
    r = {'src': f'{d}/creature-{i}-hd.glb', 'far': f'{d}/creature-{i}.glb', 'old': f'{d}/creature-{i}-hd-packed.glb', 'oldfar': f'{d}/creature-{i}-packed.glb'}
r.setdefault('model', f'world/creature-{i}-hd'); r.setdefault('farmodel', f'world/creature-{i}'); r.setdefault('server', 'http://localhost:8804/'); r.setdefault('eyes', {})
r.setdefault('kind', i)
if len(sys.argv) > 2: json.dump(r, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(r))
