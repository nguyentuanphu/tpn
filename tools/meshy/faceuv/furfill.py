# A fur-aware fill for an erased eye (numpy only, no torch): the smooth Laplace fill looks flat on fur, so the hole is
# filled by texture synthesis from the fur beside it (patch-based, onion-peel order, in the manner of Efros and Freeman's
# image quilting):
#   - The picture is split into a very smooth layer (a blur of the fur only, about half as wide as the hole: the colour's
#     slow change across the face, carried into the hole by a Laplace fill) and the rest (stripes, tufts, grain). Only the
#     rest is synthesised, so the lid's colour always follows the fur round it, and a darker painted socket leaves no
#     patch of another tone.
#   - From the rim inwards, the hole texel with the most known neighbours is taken; the source patch (patch x patch) most
#     like its known neighbourhood (squared difference, Gaussian weighted, over the known texels only, plus a small cost
#     for sources far away: fur runs in a direction that changes over the face) is chosen at random among the near-best
#     (nothing repeats), and its middle block (step x step) is written into the hole's unknown texels. The patch's known
#     margin is the overlap that makes neighbouring blocks agree.
#   - Sources: only fur (the caller's mask: no eye, lash, outline, nose, or anything off the head) whose whole patch lies
#     in the fur, at most MAXC of them (the nearest first, then a random sample): about a second an eye.
import numpy as np
from img import harmonic, blur, resize

def _box(a, R):   # a box mean of radius R along both axes (cumulative sums: any radius at the same cost), edges clamped
    for ax in (0, 1):
        n = a.shape[ax]; c = np.cumsum(np.concatenate([np.zeros_like(np.take(a, [0], ax)), a], ax), ax)
        i = np.arange(n); lo = np.clip(i - R, 0, n); hi = np.clip(i + R + 1, 0, n)
        a = (np.take(c, hi, ax) - np.take(c, lo, ax)) / (hi - lo).reshape([-1 if k == ax else 1 for k in range(a.ndim)])
    return a

def _mblur(a, m, R):   # a smooth mean of a over the texels in m only (two box passes of radius R, normalised)
    w = _box(_box(m.astype(np.float32), R), R); s = _box(_box(a * m[..., None], R), R)
    return s / np.maximum(w, 1e-4)[..., None], w

def synth(F, hole, src, patch=9, step=None, reach=None, seed=1, lo_n=None, tol=.1, near=.02, maxc=4000, half=True, log=None):
    """F: HxWx3 float picture; hole: texels to make; src: texels that may be copied (fur). Returns the filled picture."""
    H, W = hole.shape
    ys, xs = np.nonzero(hole)
    if not len(ys): return F.copy()
    hr = max(ys.max() - ys.min(), xs.max() - xs.min()) / 2 + 1
    reach = int(reach or max(16, 1.6 * hr))
    y0, y1 = max(0, ys.min() - reach), min(H, ys.max() + reach + 1); x0, x1 = max(0, xs.min() - reach), min(W, xs.max() + reach + 1)
    f = F[y0:y1, x0:x1].astype(np.float32); hm = hole[y0:y1, x0:x1].copy(); sm = src[y0:y1, x0:x1] & ~hm
    h, w = hm.shape
    # (calf, first try: with the smooth layer half the hole wide, the copied 'detail' still held blotches of the next
    # colour and the fill came out patchy) the smooth layer is the fur's own mean over a few texels only (no dark lines,
    # nothing but fur), carried smoothly across the hole by a Laplace fill; only the grain (stroke-sized) is copied
    lo_n = lo_n or 3
    lo, wt = _mblur(f, sm, lo_n); lo = harmonic(lo, hm | (wt < .05), 300)
    d = f - lo
    # (puppy: a thin dark line inside the filled edge) the detail of texels that are not fur (the eye's outline left just
    # outside the hole) is no guide for the patches next to it: it is set to none, and what is made is kept within the
    # fur's own range of detail
    d = np.where(sm[..., None], d, 0.); dl = np.percentile(np.abs(d[sm]), 98) if sm.any() else .05
    # (the baked picture has about two texels to each of the body picture's: synthesised at half size, nothing real is
    # lost and it is four times quicker; the detail is then brought back up)
    hs = 2 if half else 1
    if hs > 1:
        h2, w2 = -(-h // 2), -(-w // 2); pad2 = ((0, h2 * 2 - h), (0, w2 * 2 - w))
        dd = np.pad(d, pad2 + ((0, 0),), mode='edge').reshape(h2, 2, w2, 2, 3).mean((1, 3))
        hm2 = np.pad(hm, pad2, mode='edge').reshape(h2, 2, w2, 2).any((1, 3)); sm2 = np.pad(sm, pad2, mode='edge').reshape(h2, 2, w2, 2).all((1, 3)) & ~hm2
        det2, n, nc = _quilt(dd, hm2, sm2, patch, step, (ys.mean() - y0) / 2, (xs.mean() - x0) / 2, hr / 2, seed, tol, near, maxc)
        det = resize(det2, w2 * 2, h2 * 2)[:h, :w]
    else: det, n, nc = _quilt(d, hm, sm, patch, step, ys.mean() - y0, xs.mean() - x0, hr, seed, tol, near, maxc)
    det = np.clip(det, -dl, dl)
    res = F.copy(); res[y0:y1, x0:x1] = np.where(hm[..., None], lo + det, f)
    if log: log('fur fill: %d texels made (at 1/%d), %d sources, patch %d, smooth radius %d' % (n, hs, nc, patch, lo_n))
    return np.clip(res, 0, 1)

def _quilt(d, hm, sm, patch, step, hcy, hcx, hr, seed, tol, near, maxc):
    h, w = hm.shape
    r = patch // 2; step = step or max(2, patch // 2)
    g = np.exp(-((np.mgrid[-r:r + 1, -r:r + 1] ** 2).sum(0)) / (2 * (patch / 2.5) ** 2)).astype(np.float32).reshape(-1)
    P = lambda a, v: np.pad(a, ((r, r), (r, r)) + ((0, 0),) * (a.ndim - 2), constant_values=v)
    okp = P(sm, False); full = np.ones((h, w), bool)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1): full &= okp[r + dy:r + dy + h, r + dx:r + dx + w]
    cy, cx = np.nonzero(full)
    if len(cy) < 30: cy, cx = np.nonzero(sm)   # (too little fur for whole patches: any fur texel)
    if not len(cy): return np.zeros_like(d), 0, 0
    rng = np.random.default_rng(seed); dist = np.hypot(cy - hcy, cx - hcx)
    if len(cy) > maxc:   # the nearest half, and a random sample of the rest
        o = np.argsort(dist); keep = np.concatenate([o[:maxc // 2], rng.choice(o[maxc // 2:], maxc - maxc // 2, replace=False)]); cy, cx = cy[keep], cx[keep]
    oy, ox = np.mgrid[-r:r + 1, -r:r + 1]; oy = oy.reshape(-1); ox = ox.reshape(-1)
    CP = P(d, 0.)[cy[:, None] + r + oy[None], cx[:, None] + r + ox[None]]   # C x K x 3
    out = P(d.copy(), 0.); kn = P(~hm, False); todo = hm.copy(); n = 0; s = step // 2
    while todo.any():
        known = kn[r:r + h, r:r + w]
        nb = sum(np.roll(np.roll(known, a, 0), b, 1).astype(np.int32) for a in range(-2, 3) for b in range(-2, 3))
        front = todo & (nb > 0)
        if not front.any(): front = todo
        fy, fx = np.nonzero(front); order = np.argsort(-nb[fy, fx], kind='stable')
        for k in order:   # (one layer of the onion, the best-surrounded first; texels a block already wrote are skipped)
            y, x = fy[k], fx[k]
            if not todo[y, x]: continue
            m = kn[y + r + oy, x + r + ox].astype(np.float32) * g
            t = out[y + r + oy, x + r + ox]
            if m.sum() > 0:
                ssd = (((CP - t[None]) ** 2).sum(-1) * m[None]).sum(1) / m.sum()
                ssd = ssd + near * ((cy - y) ** 2 + (cx - x) ** 2) / (hr * hr) * (ssd.mean() + 1e-4)
                ok = np.nonzero(ssd <= ssd.min() * (1 + tol) + 1e-7)[0]
            else: ok = np.arange(len(cy))
            c = ok[rng.integers(len(ok))]
            for a in range(-s, step - s):
                for b in range(-s, step - s):
                    yy, xx = y + a, x + b
                    if 0 <= yy < h and 0 <= xx < w and todo[yy, xx]:
                        out[yy + r, xx + r] = CP[c, (a + r) * patch + (b + r)]; kn[yy + r, xx + r] = True; todo[yy, xx] = False; n += 1
    return out[r:r + h, r:r + w], n, len(cy)
