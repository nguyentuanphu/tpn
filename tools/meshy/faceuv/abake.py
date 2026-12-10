# Face UV for animals (pets, companions, valley animals fitted by tools/meshy/fit_animal.py), step 1: the head's front
# baked once into one clean picture, the frame found from the model alone (no eye_boxes, no skin mark, no per-model
# numbers):
#   - the head = the body's corners weighted mostly to the "head" bone (ears, jaw piece and lids are other bones/meshes);
#   - the snout faces +z (fit_animal.py turns every animal to look along three's +z);
#   - axis: vertical, through the head bone's x and the middle of the head's z extent (a long snout or a deep skull keeps
#     the eyes well inside the picture);
#   - picture: a cylinder about that axis, +-1.5 rad (eyes on the side of the head, as a calf's or a bunny's, stay inside),
#     y over the head's own height; the outermost surface only (a z-buffer on the radius);
#   - texel size: twice the body picture's own density on the head (so the copy is as sharp as the body), at most 1024 px wide.
# The colour is copied texel by texel through each triangle's own barycentric coordinates from its original UVs.
#   python abake.py <fitted.glb> <outdir>
# Writes face-bake.png, face-mask.png, band.npz (texel owner, texel position, z-buffer, per-triangle projection), cfg.json.
import sys, os, json, re, numpy as np, OpenImageIO as oiio
sys.path.insert(0, os.path.dirname(__file__)); import glb
from img import save
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
J, B = glb.read(SRC)
PIECE = re.compile(r'-(shut\d|joy\d|mouth)$')
def body_prim(J):
    best = None
    for mi, me in enumerate(J['meshes']):
        for pi, p in enumerate(me['primitives']):
            m = J['materials'][p['material']]
            if PIECE.search(m['name']) or 'baseColorTexture' not in m.get('pbrMetallicRoughness', {}): continue
            n = J['accessors'][p['indices']]['count'] // 3
            if best is None or n > best[0]: best = (n, mi, pi)
    return best[1], best[2]
MI, PI = body_prim(J); prim = J['meshes'][MI]['primitives'][PI]; MAT = J['materials'][prim['material']]
names = [n.get('name') for n in J['nodes']]; WM = glb.world(J); SK = J['skins'][0]['joints']
HEAD = names.index('head'); HB = WM[HEAD][:3, 3]; HJ = SK.index(HEAD)
P = glb.acc(J, B, prim['attributes']['POSITION']).astype(np.float64); UV = glb.acc(J, B, prim['attributes']['TEXCOORD_0']).astype(np.float64)
JT = glb.acc(J, B, prim['attributes']['JOINTS_0']); WT = glb.acc(J, B, prim['attributes']['WEIGHTS_0']).astype(np.float64)
HW = (WT * (JT == HJ)).sum(1) / np.maximum(WT.sum(1), 1e-9)   # each corner's weight on the head bone
I = glb.acc(J, B, prim['indices']).reshape(-1, 3)
hv = HW > .5
if hv.sum() < 200: raise SystemExit('abake: almost nothing is weighted to the head bone')
HP = P[hv]
XC = float(HB[0]); ZC = float((np.percentile(HP[:, 2], 1) + np.percentile(HP[:, 2], 99)) / 2)
Y0 = float(np.percentile(HP[:, 1], .5)); Y1 = float(np.percentile(HP[:, 1], 99.5)); TH = 1.5
# the body picture
ti = MAT['pbrMetallicRoughness']['baseColorTexture']['index']; im_ = glb.tex_image(J, ti)
ext = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp'}[J['images'][im_]['mimeType']]
tmp = os.path.join(OUT, 'atlas-src.' + ext); open(tmp, 'wb').write(glb.view_bytes(J, B, J['images'][im_]['bufferView']))
TEX = oiio.ImageBuf(tmp).get_pixels(oiio.FLOAT)[..., :3]; TH_, TW_ = TEX.shape[:2]
T = P[I]; C = T.mean(1); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); AR = np.linalg.norm(N, axis=1) / 2
rad = np.c_[C[:, 0] - XC, np.zeros(len(C)), C[:, 2] - ZC]; OUTW = (N * rad).sum(1) > 0
HT = HW[I].min(1) > .5   # a head triangle
# the head's size and the body picture's density on it
RAD = np.hypot(C[:, 0] - XC, C[:, 2] - ZC); RM = float(np.median(RAD[HT & OUTW]))
UVA = np.abs(np.cross(UV[I][:, 1] - UV[I][:, 0], UV[I][:, 2] - UV[I][:, 0])) / 2 * TW_ * TH_
sel = HT & (AR > 1e-9); DENS = float(np.median(np.sqrt(UVA[sel] / AR[sel])))   # texels per metre on the head
PPM = 2 * DENS; W = int(min(1024, round(2 * TH * RM * PPM / 8) * 8)); PPM = W / (2 * TH * RM); H = int(round((Y1 - Y0) * PPM))
def proj(Q):   # metres -> picture pixels (x right = model +x seen from the front, y down)
    th = np.arctan2(Q[..., 0] - XC, Q[..., 2] - ZC)
    return np.stack([(th + TH) / (2 * TH) * W, (Y1 - Q[..., 1]) / (Y1 - Y0) * H], -1)
print('frame: head bone', HB.round(3), 'axis x', round(XC, 3), 'z', round(ZC, 3), 'y', round(Y0, 3), round(Y1, 3), 'head radius', round(RM, 3),
      'body texels/m', round(DENS), 'picture', W, H, 'px/mm', round(PPM / 1000, 2))
S = proj(T)
CAND = (np.abs(np.arctan2(C[:, 0] - XC, C[:, 2] - ZC)) < TH * .985) & (C[:, 1] > Y0) & (C[:, 1] < Y1) & (S[..., 0].min(1) > 2) & (S[..., 0].max(1) < W - 2) & (S[..., 1].min(1) > 2) & (S[..., 1].max(1) < H - 2)
def raster(Sx):
    x0, y0 = np.floor(Sx.min(0) - 1).astype(int); x1, y1 = np.ceil(Sx.max(0) + 1).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
    if x1 < x0 or y1 < y0: return None
    gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; px = gx + .5; py = gy + .5
    (ax, ay), (bx, by), (cx, cy) = Sx; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-9: return None
    l0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / d; l1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / d; l2 = 1 - l0 - l1
    ins = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
    return gx[ins], gy[ins], np.stack([l0[ins], l1[ins], l2[ins]], -1)
def bil(u, v):
    x = np.clip(u * TW_ - .5, 0, TW_ - 1.001); y = np.clip(v * TH_ - .5, 0, TH_ - 1.001); x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    return TEX[y0, x0] * (1 - fx) * (1 - fy) + TEX[y0, x0 + 1] * fx * (1 - fy) + TEX[y0 + 1, x0] * (1 - fx) * fy + TEX[y0 + 1, x0 + 1] * fx * fy
ZB = np.full((H, W), -1.0); RS = {}
idx = np.nonzero(CAND & OUTW)[0]
for t in idx:
    r_ = raster(S[t]); RS[t] = r_
    if r_ is None: continue
    xs, ys, l = r_; Q = l @ T[t]; np.maximum.at(ZB, (ys, xs), np.hypot(Q[:, 0] - XC, Q[:, 2] - ZC))
COL = np.zeros((H, W, 3)); OWN = np.full((H, W), -1, np.int32); PX = np.zeros((H, W, 3), np.float32)
for t in idx:
    r_ = RS[t]
    if r_ is None or not len(r_[0]): continue
    xs, ys, l = r_; Q = l @ T[t]; top = np.hypot(Q[:, 0] - XC, Q[:, 2] - ZC) >= ZB[ys, xs] - .0015
    xs, ys, l, Q = xs[top], ys[top], l[top], Q[top]
    if not len(xs): continue
    uv = l @ UV[I[t]]; COL[ys, xs] = bil(uv[:, 0], uv[:, 1]); OWN[ys, xs] = t; PX[ys, xs] = Q
MASK = OWN >= 0
Cg = COL.copy(); M = MASK.copy()
for _ in range(6):   # a few texels beyond the island take their neighbour's colour (bilinear and mip bleed)
    acc = np.zeros_like(Cg); n = np.zeros((H, W))
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        acc += np.roll(np.roll(Cg * M[..., None], dy, 0), dx, 1); n += np.roll(np.roll(M, dy, 0), dx, 1)
    g_ = ~M & (n > 0); Cg[g_] = acc[g_] / n[g_, None]; M = M | g_
save(os.path.join(OUT, 'face-bake.png'), Cg); save(os.path.join(OUT, 'face-mask.png'), MASK.astype(np.float32))
# per triangle (every one in the frame, any layer, either facing): its middle's place in the picture and how deep under
# the outermost surface it lies (build: the lids take every layer round the eye, not only the outermost)
cs = proj(C); ix = np.clip(cs[:, 0].astype(int), 0, W - 1); iy = np.clip(cs[:, 1].astype(int), 0, H - 1)
depth = np.where(CAND, ZB[iy, ix] - RAD, 1e9)
CFG = dict(XC=XC, ZC=ZC, Y0=Y0, Y1=Y1, TH=TH, W=W, H=H, R=RM, ppm=PPM, body_density=DENS, head_bone=[float(x) for x in HB], mesh=MI, prim=PI, src=SRC,
           atlas=[TW_, TH_], material=MAT['name'], face_tris=int(len(np.unique(OWN[MASK]))))
np.savez_compressed(os.path.join(OUT, 'band.npz'), own=OWN, px=PX, zb=ZB.astype(np.float32), tri_px=cs.astype(np.float32), tri_depth=depth.astype(np.float32), cand=CAND, head_w=HW.astype(np.float32))
json.dump(CFG, open(os.path.join(OUT, 'cfg.json'), 'w'), indent=1)
print('baked', CFG['face_tris'], 'triangles ->', OUT)
