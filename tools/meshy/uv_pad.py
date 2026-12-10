"""uv_pad.py <kind> <model.glb>: edge padding for a fitted animal's pictures, only when animal_joints/<kind>.json sets
"uv_pad": true (otherwise the file is left exactly as it is).

Why (animals-fit, 10 Dec 2026): Meshy packs a model's picture as hundreds of small UV islands. Its padding around an
island is sometimes the NEXT island's colour, right up to the edge: the cockatoo's black beak island touches the yellow
padding of a crest island, and after the picture is scaled down and filtered in the game, thin yellow cracks run
across the beak. Here every pixel no triangle covers, and a 1-pixel ring just inside each island, takes the colour of
the nearest pixel well inside an island, so filtering only ever mixes an island with its own colour.

The picture is written again in its own format (JPEG at the joints file's jpeg_near / jpeg_far / jpeg quality, else
75, Blender's default); the new bytes go at the end of the binary chunk and gltfpack drops the old ones.
Light (numpy, scipy, Pillow); run from make_animal.ps1 between the fit and the packing."""
import io, json, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion, distance_transform_edt

kind, path = sys.argv[1], sys.argv[2]
FIX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'animal_joints', kind + '.json'), encoding='utf-8'))
if not FIX.get('uv_pad'):
    sys.exit(0)

b = open(path, 'rb').read()
jn = struct.unpack_from('<I', b, 12)[0]
js = json.loads(b[20:20 + jn])
bo = 20 + jn
bn = struct.unpack_from('<I', b, bo)[0]
bin_ = bytearray(b[bo + 8:bo + 8 + bn])


def acc(i):
    a = js['accessors'][i]; v = js['bufferViews'][a['bufferView']]
    ct = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[a['componentType']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    sz = np.dtype(ct).itemsize * nc; st = v.get('byteStride', 0) or sz
    if st == sz: return np.frombuffer(bytes(bin_), ct, count=a['count'] * nc, offset=o).reshape(a['count'], nc)
    return np.array([np.frombuffer(bytes(bin_), ct, count=nc, offset=o + k * st) for k in range(a['count'])])


def tex_images(mat):
    out = set()
    def walk(x):
        if isinstance(x, dict):
            if 'index' in x and set(x) <= {'index', 'texCoord', 'scale', 'strength', 'extensions'}:
                out.add(js['textures'][x['index']]['source'])
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(mat)
    return out


# which triangles (in UV) cover each picture
cover = {}
for m in js['meshes']:
    for p in m['primitives']:
        if 'material' not in p or 'TEXCOORD_0' not in p['attributes']: continue
        uv = acc(p['attributes']['TEXCOORD_0']); ix = acc(p['indices']).reshape(-1, 3)
        for im in tex_images(js['materials'][p['material']]):
            cover.setdefault(im, []).append(uv[ix])

# uv_inset (texels): each UV island shrunk about its own centre so the edge samples stay inside it. Two islands that
# touch with no gutter (the cockatoo's beak against a crest island, after the 2048 -> 1024 scale) still mix at the
# shared edge texel however the gutters are filled.
inset = float(FIX.get('uv_inset', 0))
if inset > 0:
    done = set()
    for m in js['meshes']:
        for p in m['primitives']:
            if 'TEXCOORD_0' not in p['attributes'] or p['attributes']['TEXCOORD_0'] in done: continue
            ai = p['attributes']['TEXCOORD_0']; done.add(ai)
            ims = tex_images(js['materials'][p['material']]) if 'material' in p else set()
            if not ims: continue
            I0 = js['images'][min(ims)]; v0 = js['bufferViews'][I0['bufferView']]; o0 = v0.get('byteOffset', 0)
            px = max(Image.open(io.BytesIO(bytes(bin_[o0:o0 + v0['byteLength']]))).size)
            uv = acc(ai).astype(np.float64).copy(); ix = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            par = np.arange(len(uv))
            def find(a):
                while par[a] != a: par[a] = par[par[a]]; a = par[a]
                return a
            for t in ix:
                r0 = find(t[0])
                for k in (1, 2):
                    rk = find(t[k])
                    if rk != r0: par[rk] = r0
            root = np.array([find(a) for a in range(len(uv))])
            _, g = np.unique(root, return_inverse=True); g = g.ravel(); n = g.max() + 1
            cnt = np.bincount(g, minlength=n)[:, None]
            c = np.stack([np.bincount(g, uv[:, j], n) for j in (0, 1)], 1) / cnt
            lo = np.full((n, 2), np.inf); hi = np.full((n, 2), -np.inf)
            np.minimum.at(lo, g, uv); np.maximum.at(hi, g, uv)
            ext = (hi - lo) * px
            f = np.where(ext > 2 * inset + 1, 1 - 2 * inset / np.maximum(ext, 1e-9), 1.0)
            # (per axis, so every edge moves in by the same `inset` texels; a big island hardly changes)
            uv = c[g] + (uv - c[g]) * f[g]
            a = js['accessors'][ai]; v = js['bufferViews'][a['bufferView']]
            o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or 8
            assert a['componentType'] == 5126
            for k in range(len(uv)):
                struct.pack_into('<ff', bin_, o + k * st, *uv[k].astype(np.float32))
            a.pop('min', None); a.pop('max', None)
            print(f'uv_inset {os.path.basename(path)}: {len(np.unique(root))} islands shrunk by {inset} texel of {px}')
    cover = {}
    for m in js['meshes']:
        for p in m['primitives']:
            if 'material' not in p or 'TEXCOORD_0' not in p['attributes']: continue
            uv = acc(p['attributes']['TEXCOORD_0']); ix = acc(p['indices']).reshape(-1, 3)
            for im in tex_images(js['materials'][p['material']]):
                cover.setdefault(im, []).append(uv[ix])

near = not os.path.basename(path).endswith(f'creature-{kind}.glb')
q = FIX.get('jpeg_near' if near else 'jpeg_far', FIX.get('jpeg', 75))
for im, tris in cover.items():
    I = js['images'][im]; v = js['bufferViews'][I['bufferView']]
    o = v.get('byteOffset', 0)
    pic = Image.open(io.BytesIO(bytes(bin_[o:o + v['byteLength']])))
    mode = pic.mode; pic = pic.convert('RGBA' if 'A' in mode else 'RGB')
    W, H = pic.size
    mask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mask)
    for t in tris:
        for tri in t * np.array([W, H]):
            d.polygon([tuple(x) for x in tri], fill=255)
    m = np.array(mask) > 0
    trusted = binary_erosion(m, iterations=1)
    if not trusted.any(): continue
    a = np.array(pic)
    _, (iy, ix) = distance_transform_edt(~trusted, return_indices=True)
    fill = ~trusted
    a[fill] = a[iy[fill], ix[fill]]
    buf = io.BytesIO()
    if I.get('mimeType') == 'image/png':
        Image.fromarray(a).save(buf, 'PNG', optimize=True)
    else:
        Image.fromarray(a[..., :3]).save(buf, 'JPEG', quality=int(q))
    nb = buf.getvalue()
    while len(bin_) % 4: bin_.append(0)
    v['byteOffset'] = len(bin_); v['byteLength'] = len(nb); v.pop('byteStride', None)
    bin_ += nb
    print(f'uv_pad {os.path.basename(path)} image {im}: {W}x{H}, {100 * fill.mean():.1f}% refilled, {len(nb) // 1024} KB')

while len(bin_) % 4: bin_.append(0)
js['buffers'][0]['byteLength'] = len(bin_)
jb = json.dumps(js, separators=(',', ':')).encode()
while len(jb) % 4: jb += b' '
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(bin_)) + struct.pack('<II', len(jb), 0x4E4F534A) + jb + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
open(path, 'wb').write(out)
