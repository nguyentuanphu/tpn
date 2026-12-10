"""uv_gutter.py <model.glb> <out.png> [x0 y0 x1 y1 [plain]]: the model's base-colour picture with every pixel no triangle
covers painted magenta (the gutters between UV islands). A crack of a wrong colour across a part (the cockatoo's
yellow lines on its black beak) shows up as magenta lines here if it is a gutter the GPU's filtering reaches.
Reads plain (not meshopt-packed) GLB files. Light: numpy and Pillow only."""
import io, json, struct, sys
import numpy as np
from PIL import Image, ImageDraw


def read_glb(p):
    b = open(p, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    js = json.loads(b[20:20 + n])
    off = 20 + n
    bn = struct.unpack_from('<I', b, off)[0]
    return js, b[off + 8:off + 8 + bn]


def acc(js, bin_, i):
    a = js['accessors'][i]; v = js['bufferViews'][a['bufferView']]
    ct = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[a['componentType']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    sz = np.dtype(ct).itemsize * nc; st = v.get('byteStride', 0) or sz
    if st == sz: return np.frombuffer(bin_, ct, count=a['count'] * nc, offset=o).reshape(a['count'], nc)
    return np.array([np.frombuffer(bin_, ct, count=nc, offset=o + k * st) for k in range(a['count'])])


def main():
    js, bin_ = read_glb(sys.argv[1])
    img = None
    mask = None
    for m in js['meshes']:
        for p in m['primitives']:
            mat = js['materials'][p['material']]
            t = mat.get('pbrMetallicRoughness', {}).get('baseColorTexture')
            if t is None: continue
            im = js['images'][js['textures'][t['index']]['source']]
            v = js['bufferViews'][im['bufferView']]
            pic = Image.open(io.BytesIO(bin_[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')
            if img is None:
                img = pic; mask = Image.new('L', pic.size, 0); d = ImageDraw.Draw(mask)
            if pic.size != img.size: continue
            uv = acc(js, bin_, p['attributes']['TEXCOORD_0']) * np.array(img.size)
            ix = acc(js, bin_, p['indices']).reshape(-1, 3)
            for tri in uv[ix]:
                d.polygon([tuple(x) for x in tri], fill=255)
    a = np.array(img); m = np.array(mask) > 0
    print('covered %.1f%% of %s' % (100 * m.mean(), img.size))
    if 'plain' not in sys.argv: a[~m] = (255, 0, 255)
    out = Image.fromarray(a)
    if len(sys.argv) > 6:
        x0, y0, x1, y1 = map(float, sys.argv[3:7]); W, H = out.size
        out = out.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
        out = out.resize((out.width * 5, out.height * 5), Image.NEAREST)
    out.save(sys.argv[2])


main()
