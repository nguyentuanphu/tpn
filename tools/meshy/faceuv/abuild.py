# Face UV for animals, last step: the game model. Kitty's and every pet's separate lid pieces (fit_animal.py face_pieces:
# a flat grid laid in front of each eye with a ray-cast picture of its own) are replaced by face-UV mood meshes: copies
# of the head's OWN triangles round each eye (every layer there, not only the outermost: Meshy's eyes are doubled and
# folded), each with UVs into one small mood atlas cut from the baked face picture (aeyes.py: the eye erased by the fur
# fill, a lash line drawn). The copies share the body's corners exactly (position, normal), so a shut lid has no rim,
# no lift and no flat patch at any view.
# The game needs no change (js/modelkit.ts as it is on the pets branch):
#   - the meshes keep the old pieces' node, mesh and material names (meshy-<kind>-shut0/1, -joy0/1): the game draws them
#     on top of the face with a polygon offset (same surface, no z-fight), front faces only, lit as the body;
#   - shown by the old way: every corner is weighted wholly to its eye's shut<i> / joy<i> bone, a child of the head that
#     only scales (the clips snap it to whole or 0.001 about the eye's middle); at scale 1 that is exactly the head bone's
#     motion, so the copy lies on the face; at 0.001 the copy shrinks to a speck at the eye's middle, inside the surface.
#     A triangle whose corners are not wholly the head's (an ear's or the neck's weight) is never copied: it would not
#     shrink cleanly.
#   - the open mouth piece (jaw) is kept as it is.
#   python abuild.py <fitted.glb> <bakedir> <out.glb> <id>
import sys, os, json, re, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import glb; from img import load, save
SRC, D, OUT, ID = sys.argv[1:5]
J, B = glb.read(SRC); Z = np.load(os.path.join(D, 'band.npz')); CFG = json.load(open(os.path.join(D, 'cfg.json'))); EJ = json.load(open(os.path.join(D, 'eyes.json')))
XC, ZC, Y0, Y1, TH, W, H, RM = (CFG[k] for k in ('XC', 'ZC', 'Y0', 'Y1', 'TH', 'W', 'H', 'R'))
prim = J['meshes'][CFG['mesh']]['primitives'][CFG['prim']]
P = glb.acc(J, B, prim['attributes']['POSITION']).astype(np.float64); NR = glb.acc(J, B, prim['attributes']['NORMAL']).astype(np.float64)
I = glb.acc(J, B, prim['indices']).reshape(-1, 3); HW = Z['head_w']
def proj(Q):
    th = np.arctan2(Q[..., 0] - XC, Q[..., 2] - ZC); return np.stack([(th + TH) / (2 * TH) * W, (Y1 - Q[..., 1]) / (Y1 - Y0) * H], -1)
REG = (load(os.path.join(D, 'lid-region.png'))[..., 0] * 2 + .5).astype(int)   # 0 none, 1 eye 0, 2 eye 1
names = [n.get('name') for n in J['nodes']]; SK = J['skins'][0]['joints']
# which eye is which bone: the eye nearer each shut bone's own place (fit_animal.py set them on the painted eyes)
WM = glb.world(J); bone_x = [float(WM[names.index('shut%d' % i)][:3, 3][0]) for i in (0, 1)]
eye_x = EJ['eye_model_x']   # model x of eye 1 and eye 2 of the region map
swap = abs(eye_x[0] - bone_x[0]) + abs(eye_x[1] - bone_x[1]) > abs(eye_x[0] - bone_x[1]) + abs(eye_x[1] - bone_x[0])
tp = Z['tri_px']; ix = np.clip(tp[:, 0].astype(int), 0, W - 1); iy = np.clip(tp[:, 1].astype(int), 0, H - 1)
DEP = Z['tri_depth']; pure = HW[I].min(1) > .95
lab = np.where(Z['cand'] & (DEP < .3 * RM), REG[iy, ix], 0)
skipped = int(((lab > 0) & ~pure).sum()); lab[~pure] = 0
# the mood atlas: the region's box cut from each mood picture, one tile per mood (shut above, joy below)
SA = proj(P[np.unique(I[lab > 0])]); G_ = 6   # (the box round every copied triangle's corners, not only round the region: no UV outside its tile)
bx0, by0, bx1, by1 = max(int(SA[:, 0].min()) - G_, 0), max(int(SA[:, 1].min()) - G_, 0), min(int(SA[:, 0].max()) + G_ + 1, W), min(int(SA[:, 1].max()) + G_ + 1, H)
tw, th_ = bx1 - bx0, by1 - by0
tiles = {k: load(os.path.join(D, 'mood-%s.png' % k))[by0:by1, bx0:bx1, :3] for k in ('shut', 'joy')}
AT = np.concatenate([tiles['shut'], tiles['joy']], 0)
ATLAS = os.path.join(D, 'mood-atlas.jpg'); save(ATLAS, AT)
# the same layout for the auditor (aaudit.py): red the lid, green the erased eye, blue the lash line
hl = load(os.path.join(D, 'hole.png'))[by0:by1, bx0:bx1, 0]
save(os.path.join(D, 'hole-atlas.png'), np.concatenate([np.stack([np.ones_like(hl), hl, load(os.path.join(D, 'lash-%s.png' % k))[by0:by1, bx0:bx1, 0]], -1) for k in ('shut', 'joy')], 0))
iv = glb.add_view(J, B, open(ATLAS, 'rb').read()); J['images'].append({'name': ID + '-face-moods', 'mimeType': 'image/jpeg', 'bufferView': iv})
body_tex = J['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']['index']
J['textures'].append({'sampler': J['textures'][body_tex].get('sampler', 0), 'source': len(J['images']) - 1}); TEX = len(J['textures']) - 1
info = {}
for kind, row in (('shut', 0), ('joy', 1)):
    for i in (0, 1):
        li = (i + 1) if not swap else (2 - i)   # region label of the eye this bone belongs to
        tris = np.nonzero(lab == li)[0]
        name = f'meshy-{ID}-{kind}{i}'
        mi = next((k for k, m in enumerate(J['meshes']) if m.get('name') == name), None)
        if mi is None: mi = next((n_['mesh'] for n_ in J['nodes'] if n_.get('name') == name and 'mesh' in n_), None)   # (meshes may be unnamed; the node keeps the name)
        if mi is None:
            # (animals-fit, 26 Dec 2026) a model fitted 'no_face' has the shut/joy bones but no lid pieces: make the piece here, with
            # the names fit_animal.py's face_pieces gives (the game finds them by name), as a node beside the body's, same skin
            J['materials'].append({'name': name, 'doubleSided': False, 'pbrMetallicRoughness': {'baseColorTexture': {'index': TEX}, 'metallicFactor': 0}})
            J['meshes'].append({'name': name, 'primitives': [{'attributes': {}, 'material': len(J['materials']) - 1, 'mode': 4}]}); mi = len(J['meshes']) - 1
            bn = next(k for k, n_ in enumerate(J['nodes']) if n_.get('mesh') == CFG['mesh'])
            J['nodes'].append({'name': name, 'mesh': mi, 'skin': J['nodes'][bn]['skin']})
            par = next((n_ for n_ in J['nodes'] if bn in n_.get('children', [])), None)
            (par['children'] if par is not None else J['scenes'][0]['nodes']).append(len(J['nodes']) - 1)
        used = np.unique(I[tris]); remap = -np.ones(len(P), np.int64); remap[used] = np.arange(len(used))
        pos = P[used]; S = proj(pos)
        uv = np.stack([(S[:, 0] - bx0) / tw, (row * th_ + S[:, 1] - by0) / (2 * th_)], -1)
        bone = SK.index(names.index(f'{kind}{i}'))
        jt = np.zeros((len(used), 4), np.uint16); jt[:, 0] = bone; wt = np.zeros((len(used), 4), np.float32); wt[:, 0] = 1
        q = J['meshes'][mi]['primitives'][0]
        q['attributes'] = {'POSITION': glb.add_acc(J, B, pos, 5126, 'VEC3', 34962, minmax=True), 'NORMAL': glb.add_acc(J, B, NR[used], 5126, 'VEC3', 34962),
                           'TEXCOORD_0': glb.add_acc(J, B, uv, 5126, 'VEC2', 34962), 'JOINTS_0': glb.add_acc(J, B, jt, 5123, 'VEC4', 34962),
                           'WEIGHTS_0': glb.add_acc(J, B, wt, 5126, 'VEC4', 34962)}
        q['indices'] = glb.add_acc(J, B, remap[I[tris]].reshape(-1), 5125 if len(used) > 65535 else 5123, 'SCALAR', 34963)
        m = J['materials'][q['material']]; m['pbrMetallicRoughness'] = {'baseColorTexture': {'index': TEX}, 'metallicFactor': 0}
        m.setdefault('extras', {})['face_uv'] = 'faceuv-animal'
        for k_ in ('alphaMode', 'alphaCutoff', 'normalTexture', 'occlusionTexture', 'emissiveTexture'): m.pop(k_, None)   # (the cow's fur lids were see-through: the copy of the face is solid)
        if 'primitives' in J['meshes'][mi] and 'COLOR_0' in q['attributes']: q['attributes'].pop('COLOR_0')
        info[name] = dict(tris=int(len(tris)), corners=int(len(used)))
        print(name, 'triangles', len(tris), 'corners', len(used))
json.dump(dict(pieces=info, atlas=[int(AT.shape[1]), int(AT.shape[0])], atlas_kb=os.path.getsize(ATLAS) // 1024, skipped_not_head=skipped, swap=bool(swap)), open(os.path.join(D, 'build.json'), 'w'), indent=1)
glb.write(OUT, J, B); print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB', 'skipped (not wholly the head)', skipped)
