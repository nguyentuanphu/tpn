# (animals-fit, 10 Dec 2026) Check the raw Meshy animal files without Blender: does each GLB open, how many triangles and
# points, which pictures (size), which materials. Reads only the GLB's JSON chunk and the picture headers.
#   python -I tools/meshy/raw_check.py <out.json> <id> [<id> ...]
# Looks for raw-models\{R,E,F}\<id>.glb, remesh\<id>.glb (30k) and remesh\<id>-9000.glb (9k).
import json, os, struct, sys

RAW = r'D:\WorkSpace\meshy\raw-models'

def glb(path):
    with open(path, 'rb') as f:
        head = f.read(12)
        magic, ver, length = struct.unpack('<4sII', head)
        if magic != b'glTF': raise ValueError('not a GLB')
        clen, ctype = struct.unpack('<II', f.read(8))
        js = json.loads(f.read(clen))
        blen, btype = struct.unpack('<II', f.read(8))
        bin_at = f.tell()
        tris = verts = 0
        for m in js.get('meshes', []):
            for p in m['primitives']:
                verts += js['accessors'][p['attributes']['POSITION']]['count']
                if 'indices' in p: tris += js['accessors'][p['indices']]['count'] // 3
                else: tris += js['accessors'][p['attributes']['POSITION']]['count'] // 3
        imgs = []
        for im in js.get('images', []):
            bv = js['bufferViews'][im['bufferView']]
            f.seek(bin_at + bv.get('byteOffset', 0)); b = f.read(min(bv['byteLength'], 64))
            w = h = None
            if b[:8] == b'\x89PNG\r\n\x1a\n': w, h = struct.unpack('>II', b[16:24])
            elif b[:2] == b'\xff\xd8':   # (JPEG: walk the markers for the frame size)
                f.seek(bin_at + bv.get('byteOffset', 0) + 2); end = bin_at + bv.get('byteOffset', 0) + bv['byteLength']
                while f.tell() < end:
                    mk = f.read(4)
                    if len(mk) < 4: break
                    seg = struct.unpack('>H', mk[2:])[0]
                    if mk[1] in (0xC0, 0xC1, 0xC2): h, w = struct.unpack('>HH', f.read(5)[1:]); break
                    f.seek(seg - 2, 1)
            imgs.append(dict(mime=im.get('mimeType'), w=w, h=h, bytes=bv['byteLength']))
        mats = [m.get('name', '') for m in js.get('materials', [])]
        tex_used = any('baseColorTexture' in m.get('pbrMetallicRoughness', {}) for m in js.get('materials', []))
        return dict(bytes=os.path.getsize(path), tris=tris, verts=verts, meshes=len(js.get('meshes', [])),
                    images=imgs, materials=mats, base_colour_texture=tex_used, skins=len(js.get('skins', [])))

def find_raw(a):
    for g in 'REFB':
        p = os.path.join(RAW, g, a + '.glb')
        if os.path.exists(p): return p
    return None

out, ids = sys.argv[1], sys.argv[2:]
res = {}
for a in ids:
    r = {}
    for k, p in (('raw', find_raw(a)), ('r30k', os.path.join(RAW, 'remesh', a + '.glb')), ('r9k', os.path.join(RAW, 'remesh', a + '-9000.glb'))):
        if not p or not os.path.exists(p): r[k] = dict(error='missing'); continue
        try: r[k] = dict(path=p, **glb(p))
        except Exception as e: r[k] = dict(path=p, error=repr(e))
    faults = []
    for k in ('raw', 'r30k', 'r9k'):
        x = r[k]
        if 'error' in x: faults.append(k + ': ' + x['error']); continue
        if not x['images'] or not x['base_colour_texture']: faults.append(k + ': no colour picture')
        if x['tris'] < 1000: faults.append(k + ': only %d triangles' % x['tris'])
    if 'tris' in r['r30k'] and not 20000 <= r['r30k']['tris'] <= 40000: faults.append('r30k: %d triangles' % r['r30k']['tris'])
    if 'tris' in r['r9k'] and not 6000 <= r['r9k']['tris'] <= 12000: faults.append('r9k: %d triangles' % r['r9k']['tris'])
    r['faults'] = faults; res[a] = r
    print('%-9s raw %8s tris  30k %6s tris %6s pts  9k %6s tris %6s pts  pics %s  %s' % (a, r['raw'].get('tris'), r['r30k'].get('tris'), r['r30k'].get('verts'),
          r['r9k'].get('tris'), r['r9k'].get('verts'), [(i['w'], i['h']) for i in r['r30k'].get('images', [])], '; '.join(faults) or 'ok'))
json.dump(res, open(out, 'w'), indent=1)
