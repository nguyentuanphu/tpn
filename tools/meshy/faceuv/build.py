# Step 3b of the face-UV face: the game model, for any Meshy person. The baked face triangles round the eyes and the mouth
# leave the body and become one mesh per mood ("face-<mood>", shown by js/friend-model.ts like the old pieces), all sharing
# the same corners and each looking at its own tile of one mood atlas: the head's real surface, so every view matches.
# Every old floating piece goes (the mouths are laid on the mood pictures by eyes.py); the body loses its eye_boxes (the
# old eye repaint in the shader is then off for this model only: the flag is the model's own data, other models are
# unchanged).
#   python build.py <dressed.glb> <bakedir> <out.glb> <name>       (name: the meshes are <name>-face-<mood>)
# FACEUV_ATLAS: the atlas size a whole face picture would get (default 2 x its width: 2048 for a 1024 face picture); the
# atlas itself holds only the part of the face the moods change (see "Only what the moods change" below).
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import glb; from img import *
SRC, D, OUT, ID = sys.argv[1:5]
J, B = glb.read(SRC); Z = np.load(os.path.join(D, 'band.npz')); CFG = json.loads(str(Z['cfg']))
R, TH, Y0, Y1, W, H, ZC, XC = CFG['R'], CFG['TH'], CFG['Y0'], CFG['Y1'], CFG['W'], CFG['H'], CFG['ZC'], CFG['XC']
ORDER = ['smile', 'blink', 'half', 'happy', 'surprised', 'sad', 'lookL', 'lookR', 'excited']
KS = W / 1024.; AT = int(os.environ.get('FACEUV_ATLAS', 2 * W)); N_ = 3; G_ = max(2, int(round(8 * AT / 2048.)))   # tiles per row, gutter
SC = (AT / N_ - 2 * G_) / W   # atlas pixels per face-picture pixel (.65 at 2048 for 1024, as before)
ISL = load(os.path.join(D, 'face-mask.png'))[..., 0] > .5
def proj(P):
    th = np.arctan2(P[..., 0] - XC, P[..., 2] - ZC); return np.stack([(th + TH) / (2 * TH) * W, (Y1 - P[..., 1]) / (Y1 - Y0) * H], -1)
prims = [tuple(x) for x in Z['prims']]; keep = Z['keep']
PA = {}; UA = {}; IA = {}
for k, (mi, pi) in enumerate(prims):
    p = J['meshes'][mi]['primitives'][pi]; PA[k] = glb.acc(J, B, p['attributes']['POSITION']).astype(np.float64); UA[k] = glb.acc(J, B, p['attributes']['TEXCOORD_0']).astype(np.float64); IA[k] = glb.acc(J, B, p['indices']).reshape(-1, 3)
F0 = load(os.path.join(D, 'face-bake.png'))[..., :3]
MOOD = {k: load(os.path.join(D, 'mood-%s.png' % k))[..., :3] for k in ORDER}
# (first game shots: dark ticks, pale flecks and arcs beside the closed eyes at turned views) Meshy's surface is doubled
# and folded round the eyes: body triangles under or beside the face's own surface there (not its outermost layer in the
# projection, or facing inward) still carried the painted open eye and showed past it. Dropping them left holes (a dark
# ring round the open eye at three-quarters). So every such triangle whose middle lies in an eye hole (grown 24 px) joins
# the face meshes with a small cell of its own in a strip under the face picture: its own original colour, replaced by the
# mood picture's colour at its projected place wherever the mood changed that place (so: skin on shut eyes, as painted
# on open ones).
EYEM = dilate(load(os.path.join(D, 'eye-hole-full.png'))[..., 0] > .5, max(2, int(round(48 * KS)))); U = Z['under']   # (48 px, friends round 10 Dec 2026: 24 left Clara's lash flick above the corner)
EYE24 = dilate(load(os.path.join(D, 'eye-hole-full.png'))[..., 0] > .5, max(2, int(round(24 * KS))))   # (the mood meshes' own reach stays 24 px: 48 made the tiles larger)
uin = EYEM[np.clip(U[:, 3].astype(int), 0, H - 1), np.clip(U[:, 2].astype(int), 0, W - 1)] if len(U) else np.zeros(0, bool)
extra = U[uin][:, :2].astype(int)
# Only what the moods change (coordinator, 10 Dec 2026: the face UV added about 500 to 900 KB to a friend; most of the 3 x 3
# atlas was the same unchanged face nine times). A face triangle joins the mood meshes only if some mood changes a texel
# of it (or within 4 px), or it lies in an eye hole; every other face triangle stays on the body with its own picture,
# exactly as before (the bake is a texel-by-texel copy of it, so the edge between the two cannot be seen), and the tiles
# hold only the box round the mood meshes. The changed places are grown 16 px first, so that edge lies in plain skin.
CH = np.zeros((H, W), bool)
for k in ORDER: CH |= np.abs(MOOD[k] - F0).max(-1) > .03
CH = dilate(CH | EYE24, max(2, int(round(16 * KS)))) & dilate(ISL, 2)
def touches(S):   # does the triangle (face-picture corners) cover a changed texel?
    x0, y0 = np.floor(S.min(0) - 1).astype(int); x1, y1 = np.ceil(S.max(0) + 1).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
    if x1 < x0 or y1 < y0: return False
    sub = CH[y0:y1 + 1, x0:x1 + 1]
    if not sub.any(): return False
    gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; px_ = gx + .5; py_ = gy + .5
    (ax, ay), (bx, by), (cx, cy) = S; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-9: return bool(sub.any())
    l0 = ((by - cy) * (px_ - cx) + (cx - bx) * (py_ - cy)) / d; l1 = ((cy - ay) * (px_ - cx) + (ax - cx) * (py_ - cy)) / d; l2 = 1 - l0 - l1
    e = -.02   # (the changed places are already grown 16 px)
    return bool((sub & (l0 >= e) & (l1 >= e) & (l2 >= e)).any())
sel = np.array([touches(proj(PA[k][IA[k][t]])) for k, t in keep], bool) if len(keep) else np.zeros(0, bool)
keep = keep[sel]
print('face triangles that a mood changes', int(sel.sum()), 'of', len(sel), '(the rest stay on the body as they were)')
# the box of the face picture the tiles hold: round the mood meshes' corners
Sk = np.concatenate([proj(PA[k][IA[k][t]]) for k, t in keep]) if len(keep) else np.zeros((1, 2))
bx0 = max(0, int(np.floor(Sk[:, 0].min())) - 2); by0 = max(0, int(np.floor(Sk[:, 1].min())) - 2); bx1 = min(W, int(np.ceil(Sk[:, 0].max())) + 2); by1 = min(H, int(np.ceil(Sk[:, 1].max())) + 2)
CW, CHh = bx1 - bx0, by1 - by0
CELL = max(12, int(round(32 * KS))); MG = max(2, int(round(5 * KS))); PER = max(1, CW // CELL); SH = CELL * max(1, -(-len(extra) // PER)); HT = CHh + SH
print('under-layer triangles round the eyes given cells', len(extra), 'of', len(U), 'strip', SH, 'px; tile box', bx0, by0, bx1, by1)
TEX = load(os.path.join(D, 'atlas-src.png'))[..., :3]; TH_, TW_ = TEX.shape[:2]
def bil(A, x, y):   # pixel-centre coordinates -> colour
    hh, ww = A.shape[:2]; x = np.clip(x - .5, 0, ww - 1.001); y = np.clip(y - .5, 0, hh - 1.001); x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    return A[y0, x0] * (1 - fx) * (1 - fy) + A[y0, x0 + 1] * fx * (1 - fy) + A[y0 + 1, x0] * (1 - fx) * fy + A[y0 + 1, x0 + 1] * fx * fy
HOLE = blur(dilate(load(os.path.join(D, 'eye-hole-full.png'))[..., 0] > .5, max(1, int(round(6 * KS)))).astype(np.float32), 2)   # (the eye's whole hole, the part under hair too)
# (friends round, 10 Dec 2026: Clara's, Lumi's and Sol's painted lash flicks showed as a dark tick beside the shut eye:
# a cell past the hole's 6 px rim kept its own painted colour) on shut eyes a cell takes the mood picture everywhere it
# was chosen for (the hole grown 24 px)
HOLEW = np.maximum(HOLE, blur(EYEM.astype(np.float32), 2))
HAIRM = load(os.path.join(D, 'eye-hair.png'))[..., 0] > .5; USK = load(os.path.join(D, 'face-underskin.png'))[..., :3]   # under a lock over the eye, the surface below takes the skin as it would be without the lock
cells = []   # per extra triangle: (cell origin in the tile, old-atlas colour, projected px) for every texel of its cell
CORN = np.array([[MG, MG], [CELL - MG - 1., MG], [MG, CELL - MG - 1.]], np.float64)
gy, gx = np.mgrid[0:CELL, 0:CELL]; cx_ = gx + .5; cy_ = gy + .5
l1 = (cx_ - MG) / (CELL - 2 * MG - 1); l2 = (cy_ - MG) / (CELL - 2 * MG - 1); l0 = 1 - l1 - l2; Lc = np.clip(np.stack([l0, l1, l2], -1), 0, None); Lc = Lc / Lc.sum(-1, keepdims=True)
for j, (k, t) in enumerate(extra):
    vi = IA[k][t]; uv = Lc @ UA[k][vi]; sp = Lc @ proj(PA[k][vi])
    cells.append(((j % PER) * CELL, CHh + (j // PER) * CELL, bil(TEX, uv[..., 0] * TW_, uv[..., 1] * TH_), sp))
TW, THt = int(np.ceil(CW * SC)) + 2 * G_, int(np.ceil(HT * SC)) + 2 * G_   # one tile
ATW, ATH = -(-N_ * TW // 4) * 4, -(-N_ * THt // 4) * 4
atlas = np.zeros((ATH, ATW, 3), np.float32)
for i, k in enumerate(ORDER):
    m = MOOD[k]
    full = np.zeros((HT, CW, 3), np.float32)
    full[:CHh] = harmonic(m, ~dilate(ISL, 6), 60)[by0:by1, bx0:bx1]   # (filled smoothly beyond the island: no black at low mip levels)
    full[CHh:] = full[CHh - 1:CHh]
    for (ox, oy, orig, sp) in cells:
        mc = bil(m, sp[..., 0], sp[..., 1]); fc = bil(F0, sp[..., 0], sp[..., 1]); al = np.clip(np.abs(mc - fc).max(-1) * 12, 0, 1)[..., None]
        if k in ('blink', 'happy', 'excited'):
            iy_ = np.clip(sp[..., 1].astype(int), 0, H - 1); ix_ = np.clip(sp[..., 0].astype(int), 0, W - 1); al = np.maximum(al, HOLEW[iy_, ix_][..., None]); mc = np.where(HAIRM[iy_, ix_][..., None], bil(USK, sp[..., 0], sp[..., 1]), mc)   # (pale slivers beside shut eyes: a cell under the hole's faded rim kept part of its eye white; on fully shut eyes the whole hole is the mood picture's skin)
        full[oy:oy + CELL, ox:ox + CELL] = orig * (1 - al) + mc * al
    t = resize(full, TW - 2 * G_, THt - 2 * G_); t = np.pad(t, ((G_, G_), (G_, G_), (0, 0)), mode='edge')
    r, c = divmod(i, N_); atlas[r * THt:(r + 1) * THt, c * TW:(c + 1) * TW] = t
    if k == 'blink': save(os.path.join(D, 'tile-blink.png'), full)
atlas[N_ * THt:] = atlas[N_ * THt - 1:N_ * THt]; atlas[:, N_ * TW:] = atlas[:, N_ * TW - 1:N_ * TW]
WEBP = any(im.get('mimeType') == 'image/webp' for im in J['images']); AEXT = 'webp' if WEBP else 'jpg'   # (a model whose pictures are WebP, the villagers, gets WebP: Mai's atlas 93 KB against 239 as JPEG)
ATLAS = os.path.join(D, 'mood-atlas.' + AEXT); save(ATLAS, atlas)
# corners of the band triangles, gathered from the two body primitives
attrs = {'POSITION': [], 'NORMAL': [], 'COLOR_0': [], 'JOINTS_0': [], 'WEIGHTS_0': []}; idx = []; base = 0
body_node = None
for k, (mi, pi) in enumerate(prims):
    p = J['meshes'][mi]['primitives'][pi]; I = glb.acc(J, B, p['indices']).reshape(-1, 3)
    tk = keep[keep[:, 0] == k, 1]; band = np.zeros(len(I), bool); band[tk] = True; gone_ = np.zeros(len(I), bool); gone_[extra[extra[:, 0] == k, 1]] = True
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
S = proj(attrs['POSITION'].astype(np.float64)) - [bx0, by0]   # (in the tile's box)
if len(extra): S[nband:] = np.concatenate(xs_px)
print('face corners', base, 'tris', len(idx) // 3, 'tile range', S.min(0), S.max(0), 'tile', TW, THt, 'atlas', ATW, ATH)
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
for i, k in enumerate(ORDER):
    r, c = divmod(i, N_)
    uv = np.stack([(c * TW + G_ + S[:, 0] / CW * (TW - 2 * G_)) / ATW, (r * THt + G_ + S[:, 1] / HT * (THt - 2 * G_)) / ATH], -1)
    ua = glb.add_acc(J, B, uv, 5126, 'VEC2', 34962)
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
# the old pieces: all of them go (eyes.py laid the mouths of sad, surprised and excited on the mood pictures; with no
# source model it warned, and the pieces still go: a floating piece over the face-UV face would show its old eyes)
ey = json.load(open(os.path.join(D, 'eyes.json'))) if os.path.exists(os.path.join(D, 'eyes.json')) else {}
gone = [i for i, n in enumerate(J['nodes']) if 'mesh' in n and J['meshes'][n['mesh']]['primitives'][0].get('material') is not None
        and J['materials'][J['meshes'][n['mesh']]['primitives'][0]['material']].get('extras', {}).get('own_face')]
for n in J['nodes']:
    if 'children' in n: n['children'] = [c for c in n['children'] if c not in gone]
for sc in J['scenes']: sc['nodes'] = [c for c in sc['nodes'] if c not in gone]
print('old pieces removed', [J['nodes'][i]['name'] for i in gone], 'mouths laid on the face', ey.get('mouths'))
# (gltfpack keeps every material and its picture, used or not: the old pieces' 383 KB picture stayed in Sol's model) the old
# pieces' materials are renamed (no second "face-<mood>") and their picture becomes a 4 x 4 one
for m in J['materials']:
    if not m.get('extras', {}).get('own_face'): continue
    m['name'] = 'old-piece-' + m['name']; ti = m.get('pbrMetallicRoughness', {}).get('baseColorTexture', {}).get('index')
    if ti is None: continue
    oi = glb.tex_image(J, ti)
    if J['images'][oi].get('name') == 'old-pieces-gone': continue
    p4 = os.path.join(D, 'old-pieces-gone.png'); save(p4, np.full((4, 4, 3), .8, np.float32))
    J['images'][oi] = {'name': 'old-pieces-gone', 'mimeType': 'image/png', 'bufferView': glb.add_view(J, B, open(p4, 'rb').read())}
    for t in J['textures']:   # (a WebP texture keeps a plain fallback source)
        if t.get('extensions', {}).get('EXT_texture_webp', {}).get('source') == oi: t.pop('extensions'); t['source'] = oi
json.dump({'face_corners': int(base), 'face_tris': int(len(idx) // 3), 'face_tris_baked': int(len(sel)), 'under_cells': int(len(extra)), 'atlas': [ATW, ATH], 'atlas_full': AT, 'tile': [TW, THt], 'tile_box': [bx0, by0, bx1, by1],
           'face_picture': [W, H], 'strip': SH, 'atlas_kb': os.path.getsize(ATLAS) // 1024, 'atlas_format': AEXT, 'old_pieces_removed': len(gone), 'mouths': ey.get('mouths')}, open(os.path.join(D, 'build.json'), 'w'), indent=1)
glb.write(OUT, J, B); print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
