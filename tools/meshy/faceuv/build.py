# Step 3b of the face-UV face: the game model, for any Meshy person. The baked face triangles leave the body and become one mesh per mood
# ("face-<mood>", shown by js/friend-model.ts like the old pieces), all sharing the same corners and each looking at its
# own tile of one mood atlas: the head's real surface, so every view matches. The old floating eye pieces go; the old
# pieces stay for the mouths only (their eye part made see-through); the body loses its eye_boxes (the old eye repaint
# in the shader is then off for this model only: the flag is the model's own data, other models are unchanged).
#   python build.py <dressed.glb> <bakedir> <out.glb> <id>
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import glb; from img import *
SRC, D, OUT, ID = sys.argv[1:5]
J, B = glb.read(SRC); Z = np.load(os.path.join(D, 'band.npz')); CFG = json.loads(str(Z['cfg']))
R, TH, Y0, Y1, W, H, ZC, XC = CFG['R'], CFG['TH'], CFG['Y0'], CFG['Y1'], CFG['W'], CFG['H'], CFG['ZC'], CFG['XC']
ORDER = ['smile', 'blink', 'half', 'happy', 'surprised', 'sad', 'lookL', 'lookR', 'excited']
KS = W / 1024.; AT = int(os.environ.get('FACEUV_ATLAS', 2 * W)); N_ = 3; T_ = AT // N_; G_ = max(3, int(round(8 * AT / 2048.)))   # atlas (2048 for a 1024 face picture), tiles per row, tile, gutter
ISL = load(os.path.join(D, 'face-mask.png'))[..., 0] > .5
def proj(P):
    th = np.arctan2(P[..., 0] - XC, P[..., 2] - ZC); return np.stack([(th + TH) / (2 * TH) * W, (Y1 - P[..., 1]) / (Y1 - Y0) * H], -1)
prims = [tuple(x) for x in Z['prims']]; keep = Z['keep']
# (first game shots: dark ticks, pale flecks and arcs beside the closed eyes at turned views) Meshy's surface is doubled
# and folded round the eyes: body triangles under or beside the face's own surface there (not its outermost layer in the
# projection, or facing inward) still carried the painted open eye and showed past it. Dropping them left holes (a dark
# ring round the open eye at three-quarters). So every such triangle whose middle lies in an eye hole (grown 24 px) joins
# the face meshes with a small cell of its own in a strip under the face picture: its own original colour, replaced by the
# mood picture's colour at its projected place wherever the mood changed that place (so: skin on shut eyes, as painted
# on open ones).
EYEM = dilate(load(os.path.join(D, 'eye-hole-full.png'))[..., 0] > .5, max(2, int(round(24 * KS)))); U = Z['under']
uin = EYEM[np.clip(U[:, 3].astype(int), 0, H - 1), np.clip(U[:, 2].astype(int), 0, W - 1)] if len(U) else np.zeros(0, bool)
extra = U[uin][:, :2].astype(int); CELL = max(12, int(round(32 * KS))); MG = max(2, int(round(5 * KS)))
TEX = load(os.path.join(D, 'atlas-src.png'))[..., :3]; TH_, TW_ = TEX.shape[:2]
PA = {}; UA = {}; IA = {}
for k, (mi, pi) in enumerate(prims):
    p = J['meshes'][mi]['primitives'][pi]; PA[k] = glb.acc(J, B, p['attributes']['POSITION']).astype(np.float64); UA[k] = glb.acc(J, B, p['attributes']['TEXCOORD_0']).astype(np.float64); IA[k] = glb.acc(J, B, p['indices']).reshape(-1, 3)
F0 = load(os.path.join(D, 'face-bake.png'))[..., :3]
MOOD = {k: load(os.path.join(D, 'mood-%s.png' % k))[..., :3] for k in ORDER}
# (faceuv-villagers, Dec 2026: villagers must stay under 500 KB; the whole face as nine meshes and a 3 x 3 atlas added 119 KB
# to Mai, 50 of it geometry: every mood mesh is its own copy of the face's corners after gltfpack) the layout:
#   face  the whole face picture is the mood mesh (the prototype; friends)
#   eyes  only the face triangles that touch what a mood changes (every mood picture against the baked face, the eye holes
#         grown 24 px for the under-layer cells, and a margin) leave the body; the rest of the face stays on the body with
#         Meshy's own picture, drawn as before. The mood pictures are cut to that region, and moods with the same picture
#         (smile, sad, surprised: the eyes as painted; happy, excited) share one tile. Default for villagers.
_row = os.path.join(os.path.dirname(os.path.abspath(D)), 'model.json'); ROW = json.load(open(_row)) if os.path.exists(_row) else {}
LAYOUT = os.environ.get('FACEUV_LAYOUT') or ROW.get('layout') or ('eyes' if ROW.get('kind') == 'villager' else 'face')
SEL = {k: np.ones(int((keep[:, 0] == k).sum()), bool) for k in range(len(prims))}   # per primitive, per keep row of it: does it join the mood meshes
X0, Y0_, X1, Y1_ = 0, 0, W, H
if LAYOUT == 'eyes':
    CH = EYEM.copy()
    for k in ORDER: CH |= np.abs(MOOD[k] - F0).max(-1) > 1.5 / 255
    CH = dilate(CH, max(3, int(round(16 * KS))))   # (a margin: the seam with the body lies on plain skin the moods never change)
    bw = np.array([(a, b, 8 - a - b) for a in range(9) for b in range(9 - a)], np.float64) / 8.   # 45 points over each triangle
    lo = np.array([1e9, 1e9]); hi = -lo
    for k in range(len(prims)):
        tk = keep[keep[:, 0] == k, 1]; Sx = proj(PA[k][IA[k][tk]])   # (n, 3, 2)
        smp = np.einsum('pc,ncd->npd', bw, Sx); ix = np.clip(smp[..., 0].astype(int), 0, W - 1); iy = np.clip(smp[..., 1].astype(int), 0, H - 1)
        SEL[k] = CH[iy, ix].any(1)
        if SEL[k].any(): s_ = Sx[SEL[k]].reshape(-1, 2); lo = np.minimum(lo, s_.min(0)); hi = np.maximum(hi, s_.max(0))
    for (k, t) in extra: s_ = proj(PA[k][IA[k][t]]); lo = np.minimum(lo, s_.min(0)); hi = np.maximum(hi, s_.max(0))
    X0, Y0_ = [int(max(0, np.floor(v) - 2)) for v in lo]; X1, Y1_ = int(min(W, np.ceil(hi[0]) + 2)), int(min(H, np.ceil(hi[1]) + 2))
    print('layout eyes: face triangles joining the mood meshes', sum(int(v.sum()) for v in SEL.values()), 'of', len(keep), 'region x', X0, X1, 'y', Y0_, Y1_)
CW = X1 - X0; PER = max(1, CW // CELL); SH = CELL * max(1, -(-len(extra) // PER)); HT = max(H, Y1_ + SH); YE = Y1_ + SH   # (YE: the end of what the tiles hold, the cells strip included)
print('under-layer triangles round the eyes given cells', len(extra), 'of', len(U), 'strip', SH, 'px')
def bil(A, x, y):   # pixel-centre coordinates -> colour
    hh, ww = A.shape[:2]; x = np.clip(x - .5, 0, ww - 1.001); y = np.clip(y - .5, 0, hh - 1.001); x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    return A[y0, x0] * (1 - fx) * (1 - fy) + A[y0, x0 + 1] * fx * (1 - fy) + A[y0 + 1, x0] * (1 - fx) * fy + A[y0 + 1, x0 + 1] * fx * fy
HOLE =blur(dilate(load(os.path.join(D, 'eye-hole-full.png'))[..., 0] > .5, max(1, int(round(6 * KS)))).astype(np.float32), 2)   # (the eye's whole hole, the part under hair too)
HAIRM = load(os.path.join(D, 'eye-hair.png'))[..., 0] > .5; USK = load(os.path.join(D, 'face-underskin.png'))[..., :3]   # under a lock over the eye, the surface below takes the skin as it would be without the lock
cells = []   # per extra triangle: (cell origin, old-atlas colour, projected px) for every texel of its cell
CORN = np.array([[MG, MG], [CELL - MG - 1., MG], [MG, CELL - MG - 1.]], np.float64)
gy, gx = np.mgrid[0:CELL, 0:CELL]; cx_ = gx + .5; cy_ = gy + .5
l1 = (cx_ - MG) / (CELL - 2 * MG - 1); l2 = (cy_ - MG) / (CELL - 2 * MG - 1); l0 = 1 - l1 - l2; Lc = np.clip(np.stack([l0, l1, l2], -1), 0, None); Lc = Lc / Lc.sum(-1, keepdims=True)
for j, (k, t) in enumerate(extra):
    vi = IA[k][t]; uv = Lc @ UA[k][vi]; sp = Lc @ proj(PA[k][vi])
    cells.append((X0 + (j % PER) * CELL, Y1_ + (j // PER) * CELL, bil(TEX, uv[..., 0] * TW_, uv[..., 1] * TH_), sp))
FULL = {}
for i, k in enumerate(ORDER):
    m = MOOD[k]
    full = np.zeros((HT, W, 3), np.float32)
    full[:H] = harmonic(m, ~dilate(ISL, 6), 60)   # the whole tile filled smoothly beyond the island (no black at low mip levels)
    full[Y1_:] = full[Y1_ - 1:Y1_]
    for (ox, oy, orig, sp) in cells:
        mc = bil(m, sp[..., 0], sp[..., 1]); fc = bil(F0, sp[..., 0], sp[..., 1]); al = np.clip(np.abs(mc - fc).max(-1) * 12, 0, 1)[..., None]
        if k in ('blink', 'happy', 'excited'):
            iy_ = np.clip(sp[..., 1].astype(int), 0, H - 1); ix_ = np.clip(sp[..., 0].astype(int), 0, W - 1); al = np.maximum(al, HOLE[iy_, ix_][..., None]); mc = np.where(HAIRM[iy_, ix_][..., None], bil(USK, sp[..., 0], sp[..., 1]), mc)   # (pale slivers beside shut eyes: a cell under the hole's faded rim kept part of its eye white; on fully shut eyes the whole hole is the mood picture's skin)
        full[oy:oy + CELL, ox:ox + CELL] = orig * (1 - al) + mc * al
    FULL[k] = full[Y0_:YE, X0:X1] if LAYOUT == 'eyes' else full
    if k == 'blink': save(os.path.join(D, 'tile-blink.png'), FULL[k])
WEBP = any(im.get('mimeType') == 'image/webp' for im in J['images']); AEXT = 'webp' if WEBP else 'jpg'   # (a model whose pictures are WebP, the villagers, gets WebP: Mai's atlas 93 KB against 239 as JPEG)
TILE = {}   # mood -> (x, y, w, h) of its tile's content in the atlas, pixels
if LAYOUT == 'eyes':
    # one tile per different picture; the tiles side by side in the grid closest to square; scale FACEUV_SCALE (default 1)
    uniq = []
    for k in ORDER:
        same = next((u for u in uniq if np.array_equal(FULL[u], FULL[k])), None)
        if same is None: uniq.append(k)
        TILE[k] = same or k
    RS = float(os.environ.get('FACEUV_SCALE', ROW.get('scale', 1.0))); th_, tw_ = FULL[ORDER[0]].shape[:2]; cw_, ch_ = max(8, int(round(tw_ * RS))), max(8, int(round(th_ * RS)))
    G_ = max(2, int(round(4 * KS * RS))); TW, THt = cw_ + 2 * G_, ch_ + 2 * G_
    NC_ = min(range(1, len(uniq) + 1), key=lambda c: (max(c * TW, -(-len(uniq) // c) * THt), c)); NR_ = -(-len(uniq) // NC_)
    AW, AH = -(-NC_ * TW // 4) * 4, -(-NR_ * THt // 4) * 4; atlas = np.zeros((AH, AW, 3), np.float32); pos = {}
    for i, u in enumerate(uniq):
        r, c = divmod(i, NC_); t = resize(FULL[u], cw_, ch_); t = np.pad(t, ((G_, G_), (G_, G_), (0, 0)), mode='edge')
        atlas[r * THt:(r + 1) * THt, c * TW:(c + 1) * TW] = t; pos[u] = (c * TW + G_, r * THt + G_, cw_, ch_)
    if AH > NR_ * THt: atlas[NR_ * THt:] = atlas[NR_ * THt - 1:NR_ * THt]
    if AW > NC_ * TW: atlas[:, NC_ * TW:] = atlas[:, NC_ * TW - 1:NC_ * TW]
    TILE = {k: pos[TILE[k]] for k in ORDER}; AT = [AW, AH]; T_ = [TW, THt]
    print('layout eyes: tiles', len(uniq), uniq, 'atlas', AW, 'x', AH, 'tile', cw_, 'x', ch_, 'scale', RS)
else:
    atlas = np.zeros((AT, AT, 3), np.float32); AW = AH = AT
    for i, k in enumerate(ORDER):
        t = resize(FULL[k], T_ - 2 * G_, T_ - 2 * G_); t = np.pad(t, ((G_, G_), (G_, G_), (0, 0)), mode='edge')
        r, c = divmod(i, N_); atlas[r * T_:(r + 1) * T_, c * T_:(c + 1) * T_] = t; TILE[k] = (c * T_ + G_, r * T_ + G_, T_ - 2 * G_, T_ - 2 * G_)
ATLAS = os.path.join(D, 'mood-atlas.' + AEXT); save(ATLAS, atlas)
# corners of the band triangles, gathered from the two body primitives
attrs = {'POSITION': [], 'NORMAL': [], 'COLOR_0': [], 'JOINTS_0': [], 'WEIGHTS_0': []}; idx = []; base = 0
body_node = None
for k, (mi, pi) in enumerate(prims):
    p = J['meshes'][mi]['primitives'][pi]; I = glb.acc(J, B, p['indices']).reshape(-1, 3)
    tk = keep[keep[:, 0] == k, 1][SEL[k]]; band = np.zeros(len(I), bool); band[tk] = True; gone_ = np.zeros(len(I), bool); gone_[extra[extra[:, 0] == k, 1]] = True
    used = np.unique(I[band]); remap = -np.ones(int(I.max()) + 1, np.int64); remap[used] = np.arange(len(used)) + base
    for a in attrs: attrs[a].append(glb.acc(J, B, p['attributes'][a])[used])
    idx.append(remap[I[band]]); base += len(used)
    rest = I[~band & ~gone_].reshape(-1); ct = J['accessors'][p['indices']]['componentType']
    p['indices'] = glb.add_acc(J, B, rest, ct, 'SCALAR', 34963)
    print('prim', mi, pi, 'tris', len(I), '-> body', (~band).sum(), 'face', band.sum())
    for ni, n in enumerate(J['nodes']):
        if n.get('mesh') == mi: body_node = ni
# the extra triangles: three corners of their own each (their cells are separate islands)
nband = base; xs_px = []; ACACHE = {}
for j, (k, t) in enumerate(extra):
    p = J['meshes'][prims[k][0]]['primitives'][prims[k][1]]; vi = IA[k][t]
    for a in attrs: attrs[a].append(ACACHE.setdefault((k, a), glb.acc(J, B, p['attributes'][a]))[vi])
    idx.append(np.arange(3)[None] + base); base += 3; ox, oy = cells[j][0], cells[j][1]; xs_px.append(CORN + [ox, oy])
for a in attrs: attrs[a] = np.concatenate(attrs[a])
idx = np.concatenate(idx).reshape(-1)
src_types = {a: J['accessors'][J['meshes'][prims[0][0]]['primitives'][prims[0][1]]['attributes'][a]]['componentType'] for a in attrs}
shared = {'POSITION': glb.add_acc(J, B, attrs['POSITION'], 5126, 'VEC3', 34962, minmax=True), 'NORMAL': glb.add_acc(J, B, attrs['NORMAL'], 5126, 'VEC3', 34962),
          'COLOR_0': glb.add_acc(J, B, attrs['COLOR_0'], 5126, 'VEC4', 34962), 'JOINTS_0': glb.add_acc(J, B, attrs['JOINTS_0'], src_types['JOINTS_0'], 'VEC4', 34962),
          'WEIGHTS_0': glb.add_acc(J, B, attrs['WEIGHTS_0'], 5126, 'VEC4', 34962)}
ia = glb.add_acc(J, B, idx, 5125 if base > 65535 else 5123, 'SCALAR', 34963)
S = proj(attrs['POSITION'].astype(np.float64))
if len(extra): S[nband:] = np.concatenate(xs_px)
print('face corners', base, 'tris', len(idx) // 3, 'proj range', S.min(0), S.max(0))
# the atlas image, its texture, one material per mood
iv = glb.add_view(J, B, open(ATLAS, 'rb').read()); J['images'].append({'name': ID + '-face-moods', 'mimeType': 'image/webp' if WEBP else 'image/jpeg', 'bufferView': iv})
J['textures'].append({'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': len(J['images']) - 1}}} if WEBP else {'sampler': 0, 'source': len(J['images']) - 1}); tex = len(J['textures']) - 1
skin_m = next(m for m in J['materials'] if m['name'].startswith('skin-tex'))
for m in J['materials']:
    ex = m.get('extras', {})
    if 'eye_boxes' in ex:   # (the old eye repaint off for this model; the regional villagers' eye_ovals and lid_ numbers go with it)
        for k_ in [k_ for k_ in ex if k_.startswith(('eye_', 'lid_'))]: del ex[k_]
        ex['face_uv'] = 'faceuv'
bn = J['nodes'][body_node]; parent = next((i for i, n in enumerate(J['nodes']) if body_node in n.get('children', [])), None)
new_nodes = []
UVA = {}
for i, k in enumerate(ORDER):
    tx, ty, tw, th = TILE[k]
    if TILE[k] not in UVA:   # (moods sharing a tile share their UVs)
        uv = np.stack([(tx + (S[:, 0] - X0) / CW * tw) / AW, (ty + (S[:, 1] - Y0_) / (YE - Y0_) * th) / AH], -1)
        UVA[TILE[k]] = glb.add_acc(J, B, uv, 5126, 'VEC2', 34962)
    ua = UVA[TILE[k]]
    J['materials'].append({'name': 'face-' + k, 'pbrMetallicRoughness': {'baseColorTexture': {'index': tex}, 'metallicFactor': 0, 'roughnessFactor': 1},
                           'doubleSided': skin_m.get('doubleSided', False),
                           'extras': {'skin_mark': True, 'skin_paint': skin_m['extras'].get('skin_paint'), 'face_uv': 'faceuv'}})
    J['meshes'].append({'name': ID + '-face-' + k, 'primitives': [{'attributes': dict(shared, TEXCOORD_0=ua), 'indices': ia, 'material': len(J['materials']) - 1}]})
    n = {'name': ID + '-face-' + k, 'mesh': len(J['meshes']) - 1, 'skin': bn['skin']}
    for t in ('translation', 'rotation', 'scale', 'matrix'):
        if t in bn: n[t] = bn[t]
    J['nodes'].append(n); new_nodes.append(len(J['nodes']) - 1)
if parent is None:
    for sc in J['scenes']:
        if body_node in sc['nodes']: sc['nodes'] += new_nodes
else: J['nodes'][parent]['children'] += new_nodes
# the old pieces: eye-only moods removed, the rest keep their mouths only
EYE_ONLY = {'smile', 'blink', 'half', 'happy', 'lookL', 'lookR'}
gone = [i for i, n in enumerate(J['nodes']) if 'mesh' in n and J['meshes'][n['mesh']]['primitives'][0].get('material') is not None
        and J['materials'][J['meshes'][n['mesh']]['primitives'][0]['material']].get('extras', {}).get('own_face') and J['nodes'][i]['name'][5:] in EYE_ONLY]
for n in J['nodes']:
    if 'children' in n: n['children'] = [c for c in n['children'] if c not in gone]
for sc in J['scenes']: sc['nodes'] = [c for c in sc['nodes'] if c not in gone]
print('old eye pieces removed', [J['nodes'][i]['name'] for i in gone])
for i in gone:   # (out of the scene was not enough: gltfpack -kn kept the nodes with their meshes, six old pieces still in Mai's file)
    for k_ in ('mesh', 'skin'): J['nodes'][i].pop(k_, None)
# what is left of the old pieces (surprised, sad, excited) keeps its mouth only: each piece's texels above the eye_box's
# lower edge (found through the piece's own corners: its picture's v is linear in the model's height) are made see-through
EB = json.load(open(os.path.join(D, 'cfg.json')))['eye_boxes']; YCUT = EB[2] - .005
oldm = [m for m in J['materials'] if m.get('extras', {}).get('own_face')]
if oldm:
    ot = oldm[0]['pbrMetallicRoughness']['baseColorTexture']['index']; oi = glb.tex_image(J, ot); ext = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp'}[J['images'][oi]['mimeType']]
    p0 = os.path.join(D, 'old-pieces.' + ext); open(p0, 'wb').write(glb.view_bytes(J, B, J['images'][oi]['bufferView']))
    a = load_ua(p0); ah, aw = a.shape[:2]; cut = 0; used = np.zeros((ah, aw), bool)   # (as stored: read premultiplied, the see-through texels' skin colour became black and the mouths had a grey patch round them far away)
    for n in J['nodes']:
        if 'mesh' not in n: continue
        q = J['meshes'][n['mesh']]['primitives'][0]
        if q.get('material') is None or not J['materials'][q['material']].get('extras', {}).get('own_face') or n['name'][5:] in EYE_ONLY: continue
        P = glb.acc(J, B, q['attributes']['POSITION']).astype(np.float64); UV = glb.acc(J, B, q['attributes']['TEXCOORD_0']).astype(np.float64)
        ca, cb = np.polyfit(P[:, 1], UV[:, 1], 1); vc = ca * YCUT + cb; v0, v1 = UV[:, 1].min(), UV[:, 1].max(); u0, u1 = UV[:, 0].min(), UV[:, 0].max()
        r0, r1 = (int(np.floor(v0 * ah)) - 1, int(np.ceil(vc * ah))) if ca < 0 else (int(np.floor(vc * ah)), int(np.ceil(v1 * ah)) + 1)   # (v grows downward as the height falls: the eyes are the rows above the cut)
        a[max(r0, 0):min(r1, ah), max(int(u0 * aw) - 1, 0):min(int(np.ceil(u1 * aw)) + 1, aw), 3] = 0; cut += 1
        used[max(int(v0 * ah) - 2, 0):min(int(np.ceil(v1 * ah)) + 2, ah), max(int(u0 * aw) - 2, 0):min(int(np.ceil(u1 * aw)) + 2, aw)] = True
        print('old piece', n['name'], 'eye rows made see-through', max(r0, 0), min(r1, ah), 'of its rows', int(v0 * ah), int(v1 * ah))
    # (size) what no kept piece's picture covers (the removed eye pieces' tiles) is one flat colour: WebP stores it for almost
    # nothing. (Flattening the see-through texels inside a kept piece too drew a grey ring round Mai's sad mouth: the
    # piece's soft edge blends them in at the lower mip levels.)
    seen = used & (a[..., 3] > 0); flat = ~dilate(used, 4)
    if seen.any(): a[flat, :3] = np.median(a[seen, :3], 0); a[flat, 3] = 0
    print('old pieces picture: texels made flat', int(flat.sum()), 'of', ah * aw)
    pm = os.path.join(D, 'old-pieces-mouth.' + ('webp' if ext == 'webp' else 'png')); save_ua(pm, a)   # (kept in the picture format it had)
    J['images'][oi] = {'name': J['images'][oi].get('name', 'face'), 'mimeType': 'image/webp' if ext == 'webp' else 'image/png', 'bufferView': glb.add_view(J, B, open(pm, 'rb').read())}
json.dump({'face_corners': int(base), 'face_tris': int(len(idx) // 3), 'under_cells': int(len(extra)), 'atlas': AT, 'tile': T_, 'face_picture': [W, H], 'strip': SH, 'atlas_kb': os.path.getsize(ATLAS) // 1024, 'atlas_format': AEXT, 'old_eye_pieces_removed': len(gone)}, open(os.path.join(D, 'build.json'), 'w'), indent=1)
glb.write(OUT, J, B); print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
