# The approval page of one animal: D:\WorkSpace\meshy\fitted\gate\<id>\index.html, plain HTML with relative pictures.
# Old (the lid pieces in the game today) against new (face-UV lids) for every mood: at the game's own distance on a phone,
# a tablet and a computer, then close up at yaw -1.2 .. 1.2 and from above and below; the auditor's face pass; what the
# tool found (eyes, hole, moods).
#   python agate.py <id> [gate root]      (reads fitted\faceuv-<id>: shots-old, shots-new, shots-new\audit, bake\)
import sys, os, json, html
sys.path.insert(0, os.path.dirname(__file__)); from img import *
ID = sys.argv[1]; F = 'D:/WorkSpace/meshy/fitted'; O = f'{F}/faceuv-{ID}'; G = (sys.argv[2] if len(sys.argv) > 2 else f'{F}/gate') + '/' + ID; os.makedirs(G + '/img', exist_ok=True)
MOODS = [('open', 'open (eyes as painted)'), ('shut', 'shut (the blink, on the idle pose)'), ('joy', 'happy eyes "^" (on the idle pose)'), ('sleep', 'sleep (the game\'s own clip)'), ('happy', 'its happy move (the game\'s own clip)'), ('cheer', 'cheer (mouth open)')]
YC = ['0', '0.4', '-0.4', '0.7', '-0.7', '1.2', '-1.2', 'above', 'below']; YD = ['-0.7', '0', '0.7']; DEV = [('phone', 'Phone 390 x 844'), ('tablet', 'Tablet 820 x 1180'), ('computer', 'Computer 1280 x 800')]
def fn(y): return y if y in ('above', 'below') else 'y' + y
def ld(p, s):
    if not os.path.exists(p): return np.full((s, s, 3), .5, np.float32)
    return resize(load(p)[..., :3], s, s)
def near(p, s):
    if not os.path.exists(p): return np.full((s, s, 3), .5, np.float32)
    a = load(p)[..., :3]; k = max(1, s // a.shape[0]); a = np.repeat(np.repeat(a, k, 0), k, 1); return resize(a, s, s)
def bar(a, col, n=8): b = np.ones((n, a.shape[1], 3), np.float32) * np.array(col, np.float32); return np.concatenate([b, a], 0)
OLD, NEW = [.55, .55, .55], [.15, .6, .3]; missing = 0
for m, _ in MOODS:
    for dev, _ in DEV:
        if m == 'cheer': continue
        rows = []
        for d, c in (('old', OLD), ('new', NEW)):
            rows.append(bar(np.concatenate([np.pad(near(f'{O}/shots-{d}/{dev}-{m}-y{y}.png', 192), ((0, 0), (2, 2), (0, 0)), constant_values=1) for y in YD], 1), c))
            missing += sum(not os.path.exists(f'{O}/shots-{d}/{dev}-{m}-y{y}.png') for y in YD)
        save(f'{G}/img/{m}-{dev}.png', np.concatenate(rows, 0))
    for y in YC:
        pair = np.concatenate([bar(ld(f'{O}/shots-old/close-{m}-{fn(y)}.png', 640), OLD, 10), np.ones((650, 8, 3), np.float32), bar(ld(f'{O}/shots-new/close-{m}-{fn(y)}.png', 640), NEW, 10)], 1)
        missing += sum(not os.path.exists(f'{O}/shots-{d}/close-{m}-{fn(y)}.png') for d in ('old', 'new'))
        save(f'{G}/img/{m}-close-{fn(y)}.jpg', pair)
for k in ('eyes-found.png', 'moods-sheet.png'):
    if os.path.exists(f'{O}/bake/{k}'): save(f'{G}/img/{k}', load(f'{O}/bake/{k}')[..., :3])
au = json.load(open(f'{O}/shots-new/audit/summary.json')) if os.path.exists(f'{O}/shots-new/audit/summary.json') else None
ej = json.load(open(f'{O}/bake/eyes.json')) if os.path.exists(f'{O}/bake/eyes.json') else {}
bj = json.load(open(f'{O}/bake/build.json')) if os.path.exists(f'{O}/bake/build.json') else {}
sz = {k: os.path.getsize(p) // 1024 for k, p in (('old', json.load(open(f'{O}/model.json'))['old']), ('new', f'{O}/creature-{ID}-hd-faceuv-packed.glb')) if os.path.exists(p)}
def esc(x): return html.escape(str(x))
h = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">', f'<title>Face UV gate: {esc(ID)}</title>',
     '<style>body{font:16px/1.45 system-ui,sans-serif;margin:0;padding:12px;background:#f6f4ef;color:#222;max-width:1320px;margin:auto}h1{font-size:22px;margin:6px 0}h2{font-size:19px;margin:22px 0 6px;padding-top:8px;border-top:2px solid #ccc}h3{font-size:16px;margin:14px 0 4px}img{max-width:100%;height:auto;display:block;border:1px solid #bbb;background:#888}.px img{image-rendering:pixelated}.key span{display:inline-block;padding:2px 8px;color:#fff;border-radius:3px;margin-right:6px}.o{background:#8c8c8c}.n{background:#26994d}nav a{display:inline-block;margin:2px 8px 2px 0}table{border-collapse:collapse;font-size:14px}td,th{border:1px solid #bbb;padding:3px 6px;text-align:center}td.bad{background:#f7c5c0}.scroll{overflow-x:auto}.warn{background:#fff3c4;border:1px solid #d9b84a;padding:6px 10px;margin:6px 0}.note{color:#555;font-size:14px}figure{margin:6px 0 12px}figcaption{font-size:13px;color:#555}</style></head><body>',
     f'<h1>Face UV gate: {esc(ID)} <small>(models/world/creature-{esc(ID)}-hd.glb)</small></h1>',
     '<p class="key"><span class="o">old</span> the model in the game today (lid pieces laid in front of the eyes) <span class="n">new</span> the face-UV lids (the head\'s own triangles round each eye, the eye erased with fur copied from beside it). Game-distance strips: old row on top, new below; close-ups: old left, new right. Tap a picture for full size.</p>',
     '<nav>' + ''.join(f'<a href="#{m}">{m}</a>' for m, _ in MOODS) + '<a href="#audit">auditor</a><a href="#found">what was found</a></nav>']
if ej.get('warnings'): h.append('<div class="warn"><b>Warnings</b><ul>' + ''.join(f'<li>{esc(w)}</li>' for w in ej['warnings']) + '</ul></div>')
if missing: h.append(f'<div class="warn">{missing} pictures are missing (grey squares).</div>')
for m, title in MOODS:
    h.append(f'<h2 id="{m}">{esc(title)}</h2>')
    if m != 'cheer':
        h.append('<h3>At the game\'s distance (the head at its real pixels, enlarged; turned -.7, 0, .7)</h3>')
        for dev, dn in DEV: h.append(f'<figure class="px"><figcaption>{dn}</figcaption><a href="img/{m}-{dev}.png"><img loading="lazy" src="img/{m}-{dev}.png" alt="{m} {dev}"></a></figure>')
    h.append('<h3>Close up (old left, new right)</h3>')
    for y in YC: h.append(f'<figure><figcaption>{"turned " + y if y[0] != "a" and y[0] != "b" else "from " + y}</figcaption><a href="img/{m}-close-{fn(y)}.jpg"><img loading="lazy" src="img/{m}-close-{fn(y)}.jpg" alt="{m} {y}"></a></figure>')
h.append('<h2 id="audit">Auditor: face pass (new model)</h2>')
if au:
    h.append(f'<p>{au["cases"]} cases (9 views x shut and happy), <b>{au["failing"]} failing</b> (limit {au["limit"]} texels). Worst: ' + ', '.join(f'{esc(k)} {v}' for k, v in au['worst'].items()) + '.</p>')
    h.append('<div class="scroll"><table><tr><th>view</th><th>mood</th><th>eye</th><th>rim</th><th>stray</th><th>speck</th></tr>' + ''.join(
        f'<tr><td>{esc(r["view"])}</td><td>{r["mood"]}</td>' + ''.join(f'<td class="{"bad" if r[k] > au["limit"] else ""}">{r[k]}</td>' for k in ('eye', 'rim', 'stray', 'speck')) + '</tr>' for r in au['rows']) + '</table></div>')
    h.append('<ul class="note"><li><b>eye</b>: inside the erased eye, texels much paler or darker than the fur round it (an eye white, iris or outline left)</li><li><b>rim</b>: on the lid mesh but outside the erased eye, texels unlike the open face (a seam, a z-fight, a poke-through)</li><li><b>stray</b>: away from the lids, texels that change with the mood</li><li><b>speck</b>: the shrunk lids visible on the open face</li></ul>')
else: h.append('<p>No audit yet.</p>')
h.append('<h2 id="found">What the tool found</h2><p>Eyes found (red), the hole erased (green edge) and the lid mesh\'s extent (blue edge) on the baked head picture; then the eye-free picture and the two moods.</p>')
for k in ('eyes-found.png', 'moods-sheet.png'): h.append(f'<figure><a href="img/{k}"><img src="img/{k}" alt="{k}"></a></figure>')
h.append('<div class="scroll"><table>' + ''.join(f'<tr><th>{esc(k)}</th><td style="text-align:left">{esc(v)}</td></tr>' for k, v in [
    ('model size', f'{sz.get("old")} KB today, {sz.get("new")} KB with face-UV lids'), ('lid meshes', json.dumps(bj.get('pieces', {}))), ('mood atlas', f'{bj.get("atlas")} px, {bj.get("atlas_kb")} KB'),
    ('triangles left out (not wholly the head\'s)', bj.get('skipped_not_head')), ('eyes', json.dumps([dict(pupil=[round(x) for x in e['pupil']], fur_L=round(e['fur_L'], 2), px=e['eye_px']) for e in ej.get('eyes', [])]))]) + '</table></div>')
h.append(f'<p class="note">Made by tools/meshy/faceuv/agate.py (branch faceuv-animals). Single pictures: fitted/faceuv-{esc(ID)}/shots-old and shots-new.</p></body></html>')
open(G + '/index.html', 'w', encoding='utf-8').write('\n'.join(h))
print('gate page', G + '/index.html', 'missing pictures', missing)
