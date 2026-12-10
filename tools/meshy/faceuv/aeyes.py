# Face UV for animals, step 2: find the painted eyes on the baked head picture, erase them with the fur fill and draw the
# moods (shut "U", happy "^"). No eye_boxes and no per-model numbers: everything is found on the picture abake.py made.
#   python aeyes.py <bakedir> [model.json]
# 1. The eyes: a painted animal eye is a dark round pupil with a bright highlight in it (or touching it), inside an iris and
#    usually a white. Dark round patches (luminance under .25) of a pupil's size that hold or touch a highlight are the
#    candidates; the eyes are the best pair mirrored about the head's middle (the picture's middle column is the head
#    bone's x): about the same height and size, one on each side. The nose (dark, on the middle) is never paired.
# 2. Each eye's extent: the fur round it is the median colour in a ring 3.2-4.2 pupil radii out; the eye is everything
#    unlike that fur joined to the pupil (iris, white, highlight), then the dark outline and lashes touching it.
#    A dark eye patch (the panda's) is the fur there: the eye ends at its white, the patch stays.
# 3. The hole: the eye grown and rounded; filled by the fur fill (furfill.py: texture synthesis from the fur beside it).
# 4. Moods on the eye-free picture: shut, a lash line "U" across the eye; joy, "^". The line is dark on light fur and
#    light on dark fur (the cow's black patch, the panda's: a dark line sank into it).
# Writes face-noeyes.png, mood-shut.png, mood-joy.png, lid-region.png (1 = eye 0, 2 = eye 1, /2), hole.png, lash-shut.png,
# lash-joy.png, eyes-found.png (what was found, for a look) and eyes.json.
import sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from img import load, save, dilate, blur, hsv, stroke
import furfill
D = sys.argv[1]; F = load(os.path.join(D, 'face-bake.png'))[..., :3]; ISL = load(os.path.join(D, 'face-mask.png'))[..., 0] > .5
CFG = json.load(open(os.path.join(D, 'cfg.json'))); Z = np.load(os.path.join(D, 'band.npz')); PX = Z['px']
PRM = dict(pupil_v=.25, fur_d=.14, iris_d=.16, rim_d=.1, white_s=.13, white_v=.72, lash_dark=[.20, .11, .07])
if len(sys.argv) > 2 and os.path.exists(sys.argv[2]): PRM.update(json.load(open(sys.argv[2])).get('eyes', {}))
H, W = ISL.shape; yy, xx = np.mgrid[0:H, 0:W]; WARN = []; t0 = time.time()
S, V = hsv(F); Lm = F @ np.array([.3, .59, .11])
def comps(m):   # 4-connected components: list of boolean masks (small pictures: a plain flood)
    lab = np.zeros(m.shape, np.int32); out = []; k = 0
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]: continue
        k += 1; st = [(y, x)]; lab[y, x] = k; pts = []
        while st:
            a, b = st.pop(); pts.append((a, b))
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u, v = a + da, b + db
                if 0 <= u < m.shape[0] and 0 <= v < m.shape[1] and m[u, v] and not lab[u, v]: lab[u, v] = k; st.append((u, v))
        out.append(np.array(pts))
    return out
def flood(seed, through):
    prev = -1
    while True:
        seed = seed | (dilate(seed, 1) & through); s_ = int(seed.sum())
        if s_ == prev: return seed
        prev = s_
# 1. pupils
dark = ISL & (Lm < PRM['pupil_v']); bright = ISL & (V > .8) & (S < .35)
cands = []
for pts in comps(dark):
    n = len(pts)
    if n < (W * .012) ** 2 or n > (W * .12) ** 2: continue
    # (calf: the pupil's dark patch joined the dark lash line above it, and the eye came out twice its size, or not round
    # enough to count) the patch is first opened (eroded, then grown back by the same amount, .6 of its depth): thin lines
    # fall away; the pupil is then its largest inscribed disc: eroded until nothing is left, the last texels are its
    # middle, the passes its radius
    m0 = np.zeros((H, W), bool); m0[pts[:, 0], pts[:, 1]] = True; ers = [m0]
    while True:
        e_ = ers[-1] & np.roll(ers[-1], 1, 0) & np.roll(ers[-1], -1, 0) & np.roll(ers[-1], 1, 1) & np.roll(ers[-1], -1, 1)
        if not e_.any(): break
        ers.append(e_)
    k_ = len(ers) - 1; iy_, ix_ = np.nonzero(ers[-1]); ri_ = k_ + .5
    j_ = max(1, int(.6 * k_)); op = dilate(ers[j_], j_) & m0 if k_ >= 2 else m0
    op = flood(ers[-1], op); q = np.argwhere(op)
    if len(q) < (W * .012) ** 2: continue
    n = len(q); cy, cx = q.mean(0); r = np.sqrt(n / np.pi)
    span = max(np.ptp(q[:, 0]), np.ptp(q[:, 1])) / 2 + .5; round_ = r / span   # (1 for a disc)
    near = (np.hypot(yy - cy, xx - cx) < span * 1.25)
    hl = int((bright & near).sum())
    if round_ < .55: continue
    cands.append(dict(c=(float(ix_.mean()), float(iy_.mean())), r=float(ri_), span=float(span), round=float(round_), hl=hl, n=n))
best = None
for i, a in enumerate(cands):
    for b in cands[i + 1:]:
        l, rr = (a, b) if a['c'][0] < b['c'][0] else (b, a)
        if not (l['c'][0] < W / 2 < rr['c'][0]): continue
        mir = abs((l['c'][0] + rr['c'][0]) / 2 - W / 2) / W; dy = abs(l['c'][1] - rr['c'][1]) / H; sz = max(l['r'], rr['r']) / min(l['r'], rr['r'])
        if mir > .08 or dy > .08 or sz > 1.8: continue
        sc = (l['round'] + rr['round']) * (l['n'] + rr['n']) ** .5 / (1 + 20 * mir + 20 * dy + (sz - 1))
        if min(l['hl'], rr['hl']) == 0: sc *= .2   # (a highlight in both: real eyes)
        if best is None or sc > best[0]: best = (sc, l, rr)
if best is None: raise SystemExit('aeyes: no pair of eyes found on the head picture')
EYES = [best[1], best[2]]
for e in EYES: print('pupil at', np.round(e['c'], 1), 'r', round(e['r'], 1), 'round', round(e['round'], 2), 'highlight px', e['hl'])
if not min(e['hl'] for e in EYES): WARN.append('no highlight found in an eye: the pair may be wrong')
# 2. each eye's extent, from the eye's own parts, not from "unlike the fur" (the fur round an animal's eye is often of
# two colours: the calf's brown patch and cream blaze, the panda's black patch in white fur): the iris is what joins the
# pupil and has the colour just outside it (up to 2.3 pupil radii); the white is what is nearly colourless and bright and
# joins the iris; the opening is these with their holes filled, in an oval 3.8 pupil radii wide and 2.1 high each side
# (an eye is wider than tall: the kitty's ran up into the cream fur under its brow). The fur is then read in a band just
# outside the opening, and on light fur the dark outline and lashes touching the opening join the eye.
EYE = np.zeros((H, W), bool); info = []
for e in EYES:
    cx, cy = e['c']; rp = e['r']; rad = np.hypot(xx - cx, yy - cy)
    oval = ISL & ((((xx - cx) / (3.8 * rp)) ** 2 + ((yy - cy) / (2.1 * rp)) ** 2) < 1) & ((xx < W / 2) if cx < W / 2 else (xx >= W / 2))   # (each eye on its own half of the face)
    pup = ISL & (rad < rp * 1.1) & (Lm < PRM['pupil_v'])
    ann = ISL & (rad > 1.12 * rp) & (rad < 1.4 * rp) & (Lm >= PRM['pupil_v']) & ~bright
    iris_c = np.median(F[ann], 0) if ann.sum() > 10 else np.median(F[pup], 0)
    irisish = (np.abs(F - iris_c).max(-1) < PRM['iris_d']) | (Lm < PRM['pupil_v']) | bright
    # (calf: a brown iris in brown fur ran out into the fur where no outline parts them) the iris's radius is the median,
    # over 64 rays from the pupil's middle, of where the iris colour stops: a few rays that leak do not move it
    ex = []
    for a in np.linspace(0, 2 * np.pi, 64, endpoint=False):
        for rr_ in np.arange(1.05 * rp, 2.6 * rp, max(.5, rp / 20)):
            px_, py_ = int(round(cx + rr_ * np.cos(a))), int(round(cy + rr_ * np.sin(a)))
            if not (0 <= px_ < W and 0 <= py_ < H) or not ISL[py_, px_] or not irisish[py_, px_]: ex.append(rr_); break
        else: ex.append(2.6 * rp)
    ri = float(np.median(ex))
    iris = flood(pup, irisish & (rad < max(1.15 * ri, 1.2 * rp)) & ISL)
    # the white: nearly colourless and bright (the eyes' whites measured .02-.11 saturation, the white fur round the
    # panda's and the bunny's eyes .17-.23), joined to the iris across a thin darker ring (the puppy's)
    # (the calf's whites are warm, .15-.2: "nearly colourless" is measured against the fur round the eye, at most .6 of its
    # saturation, never under .13 nor over .25)
    # (panda: the ring lay mostly in its black patch, saturated, and the test let in the white fur by its nose (.17): the
    # light fur nearby, if there is some, also bounds it, at .8 of its saturation)
    ring = ISL & (rad > 3.2 * rp) & (rad < 4.2 * rp); s_ring = float(np.median(S[ring])) if ring.sum() > 20 else .3
    lt = ISL & (rad > 2.5 * rp) & (rad < 5 * rp) & (V > PRM['white_v']) & ~iris
    if lt.sum() > 20: s_ring = min(s_ring, float(np.median(S[lt])) * .8 / .6)
    ws = min(.25, max(PRM['white_s'], .6 * s_ring))
    white = oval & (S < ws) & (V > PRM['white_v'])
    # joined to the iris across a soft darker ring (the puppy's thin one, the kitty's wide beige one)
    opening = flood(iris | pup | (white & (rad < max(ri, 1.2 * rp) + 1.3 * rp)), iris | pup | white | (bright & oval)) & (oval | iris)
    n_ = max(2, int(round(.3 * rp)))   # (closed: gaps between the iris and the white, notches)
    opening = opening | (dilate(opening, n_) & ~dilate(~dilate(opening, n_), n_) & oval)
    band = dilate(opening, max(2, int(.8 * rp))) & ~dilate(opening, max(1, int(.3 * rp))) & ISL
    fur = np.median(F[band], 0); furL = float(fur @ np.array([.3, .59, .11])); thr = PRM['fur_d']
    eye = opening.copy()
    if furL > .3:   # (on light fur: the dark outline and lashes touching the opening; on dark fur the outline is the fur)
        line = dilate(opening, max(2, int(.6 * rp))) & (Lm < .85 * furL) & (np.abs(F - fur).max(-1) > thr) & ISL
        eye = eye | flood(dilate(opening, 1) & line, line)
    # holes inside it (highlights, glints) are eye too
    ys, xs = np.nonzero(eye); box = (xs.min() - 1, ys.min() - 1, xs.max() + 2, ys.max() + 2)
    inb = (xx >= box[0]) & (xx < box[2]) & (yy >= box[1]) & (yy < box[3]); eye = eye | (inb & ~flood(~inb, ~eye))
    EYE |= eye
    pm = PX[int(round(cy)), int(round(cx))]
    info.append(dict(pupil=[cx, cy], pupil_r=float(rp), iris_r=ri, iris=[float(x) for x in iris_c], fur=[float(x) for x in fur], fur_L=furL, fur_test=thr, box=[int(x) for x in box], eye_px=int(eye.sum()), model=[float(x) for x in pm]))
    print('eye box', box, 'px', int(eye.sum()), 'fur', fur.round(3), 'test', round(thr, 3))
    if eye.sum() > np.pi * (3.0 * rp) ** 2: WARN.append('eye at %d,%d: the eye ran wide (%d px): look at eyes-found.png' % (cx, cy, eye.sum()))
def hull_mask(m):   # the convex hull of a mask (monotone chain over the texel corners), filled
    ys_, xs_ = np.nonzero(m)
    if len(ys_) < 3: return m
    P_ = np.unique(np.concatenate([np.stack([xs_ + a, ys_ + b], 1) for a in (0, 1) for b in (0, 1)]), axis=0).astype(np.float64)
    def half(pts):
        out = []
        for p_ in pts:
            while len(out) >= 2 and np.cross(out[-1] - out[-2], p_ - out[-2]) <= 0: out.pop()
            out.append(p_)
        return out
    lo_, up_ = half(P_), half(P_[::-1]); hv = np.array(lo_[:-1] + up_[:-1])
    x0_, y0_ = int(hv[:, 0].min()), int(hv[:, 1].min()); x1_, y1_ = int(np.ceil(hv[:, 0].max())), int(np.ceil(hv[:, 1].max()))
    gy_, gx_ = np.mgrid[y0_:y1_, x0_:x1_] + .5; ins = np.ones(gx_.shape, bool)
    for a_, b_ in zip(hv, np.roll(hv, -1, 0)):
        ins &= (b_[0] - a_[0]) * (gy_ - a_[1]) - (b_[1] - a_[1]) * (gx_ - a_[0]) >= 0
    r_ = m.copy(); r_[y0_:y1_, x0_:x1_] |= ins; return r_
# 3. the hole: the eye grown a little and rounded (a ragged edge shows as a ragged shape), each eye on its own
K = W / 600.
grow = max(2, int(round(3 * K)), int(round(.15 * min(e['pupil_r'] for e in info))))   # (the soft outline just outside the opening: the puppy's and calf's showed as a ring)
HOLE = np.zeros((H, W), bool); LAB = np.zeros((H, W), np.uint8)
for i, e in enumerate(info):
    one = np.zeros((H, W), bool); one[EYE & (np.hypot(xx - e['pupil'][0], yy - e['pupil'][1]) < 4.2 * e['pupil_r'])] = True
    # (kitty: the beige ring between its iris and its white was left out, a crescent too wide for the growing to close,
    # and showed through the shut lid) an eye's opening is convex: the hole is the eye's convex hull
    one = hull_mask(one) & ISL
    h_ = blur(dilate(one, grow).astype(np.float32), max(2, int(4 * K))) > .3
    # (the puppy's, the calf's and the kitty's soft outlines still showed as a ring round the filled eye) the rim: within
    # .6 pupil radii of the hole, what is unlike the fur beyond it (the fur's mean over texels farther out, a pupil radius
    # wide) and joins the hole is taken in, and the hole rounded again
    rr = max(3, int(round(.6 * e['pupil_r']))); far_ = ISL & ~dilate(h_, rr)
    fm, fw = furfill._mblur(F, far_, max(3, int(e['pupil_r'])))
    unlike = dilate(h_, rr) & ~h_ & ISL & (fw > .02) & (np.abs(F - fm).max(-1) > PRM['rim_d'])
    h_ = h_ | flood(dilate(h_, 1) & unlike, unlike)
    h_ = blur(h_.astype(np.float32), max(2, int(3 * K))) > .4
    HOLE |= h_ & ISL
    LAB[dilate(h_, max(6, int(round(12 * K)))) & ISL] = i + 1   # (the lid: the hole and a margin of fur, where the copy shows the same fur)
# the fur fill: sources are fur only (not the eyes, not dark lines or anything far from the fur colours, not off the head)
NO = F.copy()
for i, e in enumerate(info):
    hole = HOLE & (LAB == i + 1)
    fur = np.array(e['fur']); dfur = np.abs(F - fur).max(-1)
    # the fur the lid is made of is the eye's own (the band round it): a Laplace fill across two fur colours makes grey
    # (tried on the panda: its black patch faded to white across the shut eye); the eyelid is of the fur round the eye.
    # Not sources: a fur of another colour, the nose, and thin dark lines (darker by .15 than their closing: outlines,
    # lashes, brows)
    lw = max(2, int(round(3 * K))); Lc = Lm.copy()
    for _ in range(lw): Lc = np.maximum.reduce([Lc, np.roll(Lc, 1, 0), np.roll(Lc, -1, 0), np.roll(Lc, 1, 1), np.roll(Lc, -1, 1)])
    for _ in range(lw): Lc = np.minimum.reduce([Lc, np.roll(Lc, 1, 0), np.roll(Lc, -1, 0), np.roll(Lc, 1, 1), np.roll(Lc, -1, 1)])
    notfur = (dfur > .45) | ((dfur > .2) & (Lm < .6 * e['fur_L'])) | (Lc - Lm > .15)
    src = ISL & ~dilate(EYE, max(3, int(round(5 * K)))) & ~dilate(notfur, 2) & ~dilate(~ISL, 3)
    pk = 9 if W >= 500 else 7
    NO = furfill.synth(NO, hole, src, patch=pk, seed=11 + i, log=print)
save(os.path.join(D, 'face-noeyes.png'), NO)
# 4. moods
def arc(b, yf, bend, n=40, x0=.06, x1=.94):
    w_, h_ = b[2] - b[0], b[3] - b[1]
    return [(b[0] + w_ * (x0 + (x1 - x0) * t), b[1] + h_ * yf + bend * h_ * (1 - (2 * t - 1) ** 2)) for t in np.linspace(0, 1, n)]
M = {}; LASH = {}
for k, yf, bend in (('shut', .52, .16), ('joy', .62, -.30)):
    im = NO.copy(); lm = np.zeros((H, W, 3), np.float32)
    for e in info:
        b = e['box']; ew = b[2] - b[0]
        # the eye's own box, as tall as about half its width at most (a box grown by lashes is no taller than the eye)
        cy = e['pupil'][1]; hh = min(b[3] - b[1], .6 * ew); bb = (b[0], cy - hh / 2, b[2], cy + hh / 2)
        lw = max(1.2, .035 * ew)
        if e['fur_L'] > .3: col = np.array(PRM['lash_dark'])
        else: col = np.clip(np.array(e['fur']) + .38, 0, 1)   # (dark fur: a light line, still the fur's own hue)
        pts = arc(bb, yf, bend)
        stroke(im, pts, col, lw); stroke(lm, pts, (1, 1, 1), lw + 1)
    M[k] = im; LASH[k] = lm[..., 0] > .5
    save(os.path.join(D, 'mood-%s.png' % k), im); save(os.path.join(D, 'lash-%s.png' % k), LASH[k].astype(np.float32))
save(os.path.join(D, 'lid-region.png'), LAB.astype(np.float32) / 2); save(os.path.join(D, 'hole.png'), HOLE.astype(np.float32))
dbg = F.copy(); dbg[EYE] = dbg[EYE] * .5 + np.array((.5, 0, 0)); edge = dilate(HOLE, 1) & ~HOLE; dbg[edge] = (0, 1, 0); ed2 = dilate(LAB > 0, 1) & ~(LAB > 0); dbg[ed2] = (0, 0, 1)
save(os.path.join(D, 'eyes-found.png'), dbg)
sheet = np.concatenate([np.concatenate([F, NO], 1), np.concatenate([M['shut'], M['joy']], 1)], 0); save(os.path.join(D, 'moods-sheet.png'), sheet)
# the shut bones (fit_animal.py set them on the eyes it found from the front): a check of the finder
json.dump(dict(eyes=info, eye_model_x=[e['model'][0] for e in info], hole_px=int(HOLE.sum()), warnings=WARN, params=PRM, seconds=round(time.time() - t0, 1)), open(os.path.join(D, 'eyes.json'), 'w'), indent=1)
for w_ in WARN: print('WARNING', w_)
print('eyes done in', round(time.time() - t0, 1), 's')
