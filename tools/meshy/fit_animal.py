# (Meshy pets, 10 Nov 2026) A Meshy animal made ready for the game: our own four-legged rig on Meshy's model.
# Meshy's auto-rigging is humanoid only, so the skeleton is the game's own creature skeleton (the same bone names as
# tools/blender/world-creatures.py: body, head, ear0/1, tail, leg0-3, knee0-3, the face bones), placed on the Meshy
# mesh from its shape (with tools/meshy/animal_joints/<kind>.json to correct a joint by hand), weighted part by part,
# and given the same clips (idle, walk, the happy move, follow, cheer, sad, surprised, sleep) by world-creatures.py's
# own animal_moves(). The face: Meshy's painted eyes are kept; shut eyes are a small piece of the head's own surface
# over each eye, painted with the fur round the eye and a lash line (shown by the clips' blinks and sleep), and an
# open mouth piece for the happy moves.
#   blender -b -P tools/meshy/fit_animal.py -- <kind> <near.glb> <far.glb> <out dir> [debug]
# writes <out dir>/creature-<kind>-hd.glb (near) and creature-<kind>.glb (far), raw (pack them with gltfpack -cc -kn -km -ke),
# and <out dir>/<kind>-joints.png (the joints drawn on the model) when debug is given.
import sys, os, math, json, importlib.util
sys.dont_write_bytecode = True
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
KIND, NEAR, FAR, OUT = argv[:4]
DEBUG = 'debug' in argv[4:]
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))

# world-creatures.py as a module (its own run is kept for `blender -P`; given an empty out dir it builds nothing here)
_argv = sys.argv; sys.argv = [sys.argv[0], '--', os.path.join(OUT, '_wc')]
spec = importlib.util.spec_from_file_location('wc', os.path.join(ROOT, 'tools', 'blender', 'world-creatures.py'))
wc = importlib.util.module_from_spec(spec); spec.loader.exec_module(wc); sys.argv = _argv
SPEC = json.load(open(os.path.join(ROOT, 'tools', 'blender', 'creatures-spec.json')))
# (11 Nov 2026) the companions (the little dragon, Sparkle the firefly) fly: centred in the air on the code shape's
# middle, a body, a head (for the hat), two wings and a tail, and world-creatures.py's companion moves (fly, flap ...)
JOINTS = os.path.join(HERE, 'animal_joints', KIND + '.json')
FIX = json.load(open(JOINTS, encoding='utf-8')) if os.path.exists(JOINTS) else {}
# (animals-fit, 10 Dec 2026) an animal with no code shape of its own (the regional r088 kangaroo ... r100 kingfisher) takes
# the skeleton, box and moves of a game animal like it: "base" in its json (r088 -> joey, r096 goose -> chicken ...)
BASE = FIX.get('base', KIND)
COMP = BASE in SPEC['companions']
A = SPEC['companions'][BASE] if COMP else SPEC['animals'][BASE]
if not COMP: A = dict(A, legs=[dict(l) for l in A['legs']])
NL = 0 if COMP else len(A['legs'])   # (four legs, or two: the birds (chicken, emu, crane, peacock) stand on leg0/1 only)

def load(path):
    """the Meshy model, one mesh, turned to face -y (three's +z), standing on z 0, as tall as the game's animal"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.image_settings.color_mode = 'RGBA'   # keep generated eyelid feather alpha when packing PNGs
    bpy.context.scene.render.fps = wc.FPS   # (the clips' frames are 30 a second, as world-creatures.py makes them)
    bpy.ops.import_scene.gltf(filepath=path)
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in ms: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    o = ms[0]
    if len(ms) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for m in ms: m.select_set(True)
        bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    V = np.array([v.co[:] for v in o.data.vertices])
    H = V[:, 2].max() - V[:, 2].min()
    # the head is the top: it faces -y
    top = V[V[:, 2] > V[:, 2].min() + H * .75]
    if top[:, 1].mean() > (V[:, 1].min() + V[:, 1].max()) / 2: o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
    if FIX.get('flip'): o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))   # (the guess is wrong when the top leans back: Sparkle's antennae)
    if FIX.get('cut_x'):   # (Sparkle's wings: Meshy makes them solid; the game keeps its own see-through wings)
        import bmesh as _bm
        bm = _bm.new(); bm.from_mesh(o.data); cx = FIX['cut_x']; zx = FIX.get('cut_keep_below', -1e9)
        V0 = np.array([v.co[:] for v in bm.verts]); wx = (V0[:, 0].max() - V0[:, 0].min()) / 2; mx = (V0[:, 0].max() + V0[:, 0].min()) / 2
        z0, z1 = V0[:, 2].min(), V0[:, 2].max()
        gone = [f for f in bm.faces if abs(f.calc_center_median().x - mx) > wx * cx and f.calc_center_median().z > z0 + (z1 - z0) * zx]
        if FIX.get('cut_pale'):   # (and the wings' roots by their colour: pale and grey-white, beside the body, above the tail)
            im, px = tex_of(o); uvl = bm.loops.layers.uv.active; px0, px1 = FIX['cut_pale']
            for f in bm.faces:
                cm = f.calc_center_median(); fx = abs(cm.x - mx) / wx; fz = (cm.z - z0) / (z1 - z0)
                if fx < px0 or not (px1 < fz < FIX.get('cut_top', .8)): continue   # (cut_top: below the head, so the pale face and the eyes' whites stay)
                uv = np.mean([l[uvl].uv[:] for l in f.loops], 0); c = sample(px, uv); L = c @ np.array([.3, .59, .11]); sat = c.max() - c.min()
                if L > FIX.get('cut_light', .55) and sat < FIX.get('cut_sat', .14): gone.append(f)   # (cut_light, cut_sat: the pale strands of the wings' roots)
        _bm.ops.delete(bm, geom=list(set(gone)), context='FACES'); bm.to_mesh(o.data); bm.free()
    V = np.array([v.co[:] for v in o.data.vertices])
    want = FIX.get('height', A['box']['max'][1] - (A['box']['min'][1] if COMP else 0))
    k = want / (V[:, 2].max() - V[:, 2].min())
    c = Vector(((V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()))
    # (where the game's animal stands: the middle of the code shape's box, three's z is blender's -y)
    bx = A['box']; at = Vector(((bx['min'][0] + bx['max'][0]) / 2, -(bx['min'][2] + bx['max'][2]) / 2, 0))
    if COMP:   # (a companion flies: its middle on the code shape's middle)
        c.z = (V[:, 2].min() + V[:, 2].max()) / 2; at.z = (bx['min'][1] + bx['max'][1]) / 2 + FIX.get('lift', 0)
    o.data.transform(Matrix.Translation(at) @ Matrix.Scale(k, 4) @ Matrix.Translation(-c))
    if FIX.get('shift'): o.data.transform(Matrix.Translation(Vector(FIX['shift'])))   # (the box's middle is not the body's: the joey's tail curls off to one side)
    # Fit the underlying face curvature from fur round the eye. Only reduce the
    # forward bulge; never translate vertices sideways or cut a hard depth band.
    if FIX.get('eye_subdivide'):
        bm=bmesh.new();bm.from_mesh(o.data)
        def socket(v):
            x,y,z=v.co
            return y<-.55 and any(math.hypot((x-cx)/.055,(z-cz)/.065)<1.4 for cx,cz,_ in FIX['eye_inward_shift'])
        edges=[e for e in bm.edges if all(socket(v) for v in e.verts)]
        bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(o.data);bm.free();o.data.update()
    rest_vertices=np.array([v.co[:] for v in o.data.vertices])
    if FIX.get('eye_inward_shift'):
        vertices=rest_vertices.copy();dx=np.zeros(len(vertices))
        front=1-smooth01((vertices[:,1]+.50)/.15)
        for cx,cz,amount in FIX['eye_inward_shift']:
            radius=np.hypot((vertices[:,0]-cx)/.055,(vertices[:,2]-cz)/.065)
            weight=1-smooth01((radius-.8)/.85)
            dx-=math.copysign(amount,cx)*weight*front
        for v,co,shift in zip(o.data.vertices,vertices,dx):v.co=(co[0]+shift,co[1],co[2])
        o.data.update()
        print('EYE_VERTEX_SHIFT',float(dx.min()),float(dx.max()),flush=True)
    inset = FIX.get('eye_socket_inset')
    if inset:
        V = np.array([v.co[:] for v in o.data.vertices]); original = V.copy()
        for cx, cz in inset['centers']:
            x=(original[:,0]-cx)/inset['radius'][0]; z=(original[:,2]-cz)/inset['radius'][1]
            d=np.hypot(x,z);loc,_,_,_=bvh_of(o).ray_cast(Vector((cx,-2,cz)),Vector((0,1,0)))
            if loc is None:raise ValueError('Eye socket misses source')
            front=np.abs(original[:,1]-loc.y)<.075
            ring=(d>1.2)&(d<1.85)&front
            design=np.column_stack((np.ones(len(V)),x,z,x*x,x*z,z*z))
            co=np.linalg.lstsq(design[ring],original[ring,1],rcond=None)[0]
            target=design@co
            t=np.clip((d-.7)/.85,0,1);w=(1-t*t*(3-2*t))
            t=np.clip((np.abs(original[:,1]-loc.y)-.055)/.06,0,1);w*=1-t*t*(3-2*t)
            delta=inset['max_depth']*np.tanh(np.maximum(target-original[:,1],0)/max(1e-9,inset['max_depth']))*w
            V[:,1]+=delta
            print('SOCKET',cx,'fit',int(ring.sum()),'max inset',float(delta.max()),flush=True)
        for v,co in zip(o.data.vertices,V):v.co=co
        o.data.update()
    o.name = 'creature-' + KIND
    return o

def final_cow_body_texture(o, quality=None):
    # glTF 4.3 uses export_image_quality, not the legacy export_jpeg_quality.
    # More importantly, construct lids from the exact final body JPEG, so a
    # second body-only encode cannot shift the coat hue under a lossless PNG lid.
    image,_=tex_of(o);path=os.path.join(OUT,'cow-body-'+('far' if FARLOD else 'near')+'.jpg')
    image.file_format='JPEG';quality=quality if quality is not None else FIX.get('jpeg_far' if FARLOD else 'jpeg_near',65)
    image.save(filepath=path,quality=quality)
    encoded=bpy.data.images.load(path,check_existing=False);encoded.pack()
    for node in o.data.materials[0].node_tree.nodes:
        if node.type=='TEX_IMAGE' and node.image==image:node.image=encoded
    print('FINAL_COW_BODY_JPEG',quality,os.path.getsize(path),flush=True)

def bvh_of(o):
    # Cow fitting samples its rest mesh, before animation. Evaluated armature
    # weights can move it slightly even at rest, corrupting per-triangle UV rays.
    if KIND=='cow':return BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())

def joints(o):
    """the joints from the shape (blender frame: x right, -y forward, z up)"""
    if FIX.get('upright'): return upright_joints(o)
    V = np.array([v.co[:] for v in o.data.vertices]); bvh = bvh_of(o)
    H = V[:, 2].max(); y0, y1 = V[:, 1].min(), V[:, 1].max()
    J = {}
    # the belly: the lowest underside along the middle, between the legs
    under = []
    for t in np.linspace(.25, .75, 11):
        y = y0 + (y1 - y0) * t; loc, _, _, _ = bvh.ray_cast(Vector((0, y, -.5)), Vector((0, 0, 1)))
        if loc is not None and loc.z < H * .7: under.append(loc.z)
    belly = FIX.get('belly', float(np.median(under)) if under else H * .3)   # e.g. cow udder is below the trunk/leg junction
    # the legs: everything below the belly, in four corners
    L = V[V[:, 2] < belly * .85]
    ymid = float(np.median(L[:, 1]))
    legs = {}
    corners = ((1, True), (-1, True), (1, False), (-1, False)) if NL == 4 else ((1, None), (-1, None))   # (a bird: one leg each side, leg0 at x>0 as the game's)
    for i, (sx, front) in enumerate(corners):   # (leg0 right front ... as the game's: x>0 front first)
        if front is None:
            sel = L[np.sign(L[:, 0]) == sx]; foot = sel[sel[:, 2] < belly * .3]
            if not len(foot): foot = sel
            # (the foot's toes reach forward: the leg's column is where the shin is, just above the foot)
            shin = sel[(sel[:, 2] > belly * .3) & (sel[:, 2] < belly * .7)]
            if len(shin) > 20: foot = shin
            legs[i] = dict(x=float(np.median(foot[:, 0])), y=float(np.median(foot[:, 1])), front=True); continue
        # three's x is blender's x; three's +z (front) is blender's -y
        sel = L[(np.sign(L[:, 0]) == sx) & ((L[:, 1] < ymid) == front)]
        foot = sel[sel[:, 2] < belly * .3]
        cx, cy = float(np.median(foot[:, 0])), float(np.median(foot[:, 1]))
        legs[i] = dict(x=cx, y=cy, front=front)
    fy = min(l['y'] for l in legs.values()); by = max(l['y'] for l in legs.values())
    # the back's top: over the back half (a big head overhangs the front half), the lowest of a few
    tops = []
    for t in np.linspace(.35, .9, 6):
        loc, _, _, _ = bvh.ray_cast(Vector((0, fy + (by - fy) * t, H * 2)), Vector((0, 0, -1)))
        if loc is not None: tops.append(loc.z)
    back = float(min(tops)) if tops else H * .55
    hip = belly + (back - belly) * .35
    for i, l in legs.items():
        J['leg%d' % i] = (l['x'], l['y'], hip)
        J['knee%d' % i] = (l['x'], l['y'], belly * FIX.get('knee_h', .45))   # (knee_h: a hoofed Meshy leg whose knee sat just over the hoof sheared the hoof into a spike)
    J['body'] = (0, 0, 0)
    # the neck: over the front legs, a little above the back's line
    J['head'] = (0, fy, back + (H - back) * .08)
    # the tail's root: the rearmost point above the hips, on the middle
    R = V[(V[:, 2] > hip) & (np.abs(V[:, 0]) < (V[:, 0].max() * .5))]
    r = R[R[:, 1] > R[:, 1].max() - (y1 - y0) * .06]
    J['tail'] = (0, float(r[:, 1].min()) - (y1 - y0) * .03, float(np.median(r[:, 2])))
    # the ears: the widest parts of the head, on each side, at the top of what hangs there
    Hd = V[(V[:, 2] > J['head'][2] - H * .1) & (V[:, 1] < J['head'][1] + (by - fy) * .3)]
    for i, sx in enumerate((-1, 1)):   # (ear0 left, ear1 right, as the game's)
        side = Hd[np.sign(Hd[:, 0]) == sx]
        out = side[np.abs(side[:, 0]) > np.abs(side[:, 0]).max() * .78]
        J['ear%d' % i] = (float(np.median(out[:, 0])) * .8, float(np.median(out[:, 1])), float(out[:, 2].max()) - H * .03)
    # (animals-fit: no ears where the game's animal has none (the birds): an ear bone that never moves still took the
    # cheeks' weights. "no_ears" in the json for an animal whose ears are part of its head)
    roles = {p['role'] for p in A['pivots']}
    if 'ear0' not in roles or FIX.get('no_ears'):
        for k in ('ear0', 'ear1'): J.pop(k, None)
    J.update({k: tuple(v) for k, v in FIX.get('joints', {}).items()})
    M = dict(belly=belly, back=back, hip=hip, H=H, fy=fy, by=by)
    for k in ('belly', 'back', 'hip'):   # (a bird's belly is high and its back short: set by hand from the ortho renders)
        if k in FIX.get('measures', {}): M[k] = FIX['measures'][k]
    return J, M

def upright_joints(o):
    """an animal standing up on its hind feet (the joey): every joint set by hand in animal_joints/<kind>.json, read from
    ortho renders with a 10 cm grid (the four-leg finder looks for four leg columns and put the joints in the air); leg0/1
    are the arms (shoulder, knee = elbow), leg2/3 the hind legs (hip, knee = the hock, where the long foot starts)"""
    V = np.array([v.co[:] for v in o.data.vertices])
    J = {k: tuple(v) for k, v in FIX['joints'].items()}; J['body'] = (0, 0, 0)
    hip = J['leg2'][2]
    return J, dict(belly=FIX.get('belly', hip * .6), back=J['head'][2], hip=hip, H=float(V[:, 2].max()), fy=float(V[:, 1].min()), by=float(V[:, 1].max()))

def upright_W(V, J, M, names, ix):
    """an upright animal's weights: the head over its neck's plane, ears up from their roots, the tail behind and below its
    root (and its tip along the ground), the arms by their distance to the line from the shoulder to the paw (the forearm
    from the elbow down), the hind legs below the hips on each side of the middle (the foot below the hock); body the rest"""
    n = len(V); W = np.zeros((n, len(names))); X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
    hp = np.array(J['head']); nrm = np.array((0, -FIX.get('neck_tilt', .55), 1.0)); nrm /= np.linalg.norm(nrm)
    ns = FIX.get('neck_soft', .04); head = smooth01(((V - hp) @ nrm + ns * .375) / ns)
    head *= smooth01((hp[1] + (M['by'] - M['fy']) * FIX.get('head_back', .25) - Y) / .03)
    ear = np.zeros(n); ear_side = np.zeros(n, int)
    for i in ((0, 1) if 'ear0' in ix else ()):   # (animals-fit: the bear's and penguin's code shapes have no ears and no tail)
        ex, ey, ez = J['ear%d' % i]; side = np.sign(ex)
        e = smooth01((Z - ez) / .015) * smooth01((X * side - FIX.get('ear_mid', .04)) / .015) * (np.sign(X) == side)
        ear = np.maximum(ear, e); ear_side[e > 0] = i
    ear *= head > .5
    tx, ty, tz = J.get('tail', (0, 9, 0)); tw = FIX.get('tail_w', .06)
    tail = (0 if 'tail' not in ix else 1) * smooth01((Y - ty + .01) / .03) * smooth01((tz + .03 - Z) / .04) * np.maximum(smooth01((tw - np.abs(X - tx)) / .02),
           smooth01((.08 - Z) / .02) * smooth01((Y - ty - .01) / .02))   # (near the middle, or its tip lying along the ground behind)
    w_head = head * (1 - ear); w_ear = head * ear; w_tail = tail * (1 - head)
    free = (1 - head) * (1 - w_tail); taken = w_head + w_ear + w_tail
    ar = FIX.get('arm_r', .035)
    for i in (0, 1):   # (the arms)
        s0 = np.array(J['leg%d' % i]); el = np.array(J['knee%d' % i]); paw = np.array(FIX['paw%d' % i])
        d = paw - s0; L2 = d @ d; t = np.clip(((V - s0) @ d) / L2, 0, 1); dist = np.linalg.norm(V - (s0 + t[:, None] * d), axis=1)
        a = smooth01((ar - dist) / .015 + .5) * free; te = ((el - s0) @ d) / L2; lo = smooth01((t - te) / .12 + .5)
        W[:, ix['leg%d' % i]] += a * (1 - lo); W[:, ix['knee%d' % i]] += a * lo; taken = taken + a; free = free * (1 - a)
    for i in (2, 3):   # (the hind legs)
        hx, hy, hz = J['leg%d' % i]; side = np.sign(hx); kz = J['knee%d' % i][2]
        h = smooth01((hz + .02 - Z) / FIX.get('hip_soft', .1)) * smooth01((X * side - FIX.get('leg_mid', .02)) / .03) * free
        lo = smooth01((kz + .04 - Z) / .06)
        W[:, ix['leg%d' % i]] += h * (1 - lo); W[:, ix['knee%d' % i]] += h * lo; taken = taken + h
    W[:, ix['head']] += w_head
    if 'tail' in ix: W[:, ix['tail']] += w_tail
    for i in ((0, 1) if 'ear0' in ix else ()): W[:, ix['ear%d' % i]] += w_ear * (ear_side == i)
    W[:, ix['body']] += np.clip(1 - taken, 0, 1)
    return W

def comp_joints(o):
    """a companion's joints (blender frame): the body at the middle, the head (the top or the front, as the animal is
    made), the wings and the tail from boxes in animal_joints/<kind>.json (fractions of the model's own box)"""
    V = np.array([v.co[:] for v in o.data.vertices]); lo, hi = V.min(0), V.max(0); sz = hi - lo
    at = lambda f: tuple(lo + sz * np.array(f))
    J = {'body': (0, 0, (lo[2] + hi[2]) / 2 * 0)}
    J['body'] = (0, 0, 0)
    J['head'] = at(FIX.get('head_at', (.5, .3, .62)))
    for i, k in enumerate(('wing0', 'wing1')):
        if 'wing_box' in FIX: b = FIX['wing_box']; x = (b[0][0] + b[1][0]) / 2; J[k] = at((x if i else 1 - x, (b[0][1] + b[1][1]) / 2, (b[0][2] + b[1][2]) / 2)); J[k] = (J[k][0] * .6, J[k][1], J[k][2])
    if 'tail_at' in FIX: J['tail'] = at(FIX['tail_at'])
    M = dict(H=sz[2], belly=lo[2], hip=lo[2], back=hi[2], fy=lo[1], by=hi[1], lo=lo, hi=hi)
    return J, M

def comp_weights(o, J, M):
    """the head (above or in front of the neck), the wings and the tail (boxes, softly), the body the rest; welded at the
    picture's seams and smoothed as the animals' are"""
    V = np.array([v.co[:] for v in o.data.vertices]); n = len(V); lo, hi = M['lo'], M['hi']; sz = hi - lo
    U = (V - lo) / sz
    names = [b for b in ('body', 'head', 'wing0', 'wing1', 'tail') if b in J]; ix = {b: i for i, b in enumerate(names)}
    W = np.zeros((n, len(names)))
    def soft_box(b, w=.04):
        (x0, y0, z0), (x1, y1, z1) = b
        return smooth01((U[:, 0] - x0) / w + .5) * smooth01((x1 - U[:, 0]) / w + .5) * smooth01((U[:, 1] - y0) / w + .5) * smooth01((y1 - U[:, 1]) / w + .5) * smooth01((U[:, 2] - z0) / w + .5) * smooth01((z1 - U[:, 2]) / w + .5)
    head = soft_box(FIX.get('head_box', ((0, 0, .55), (1, .7, 1))))
    wing = np.zeros(n); side = np.zeros(n, int)
    if 'wing_box' in FIX:
        (x0, y0, z0), (x1, y1, z1) = FIX['wing_box']
        wr = soft_box(((x0, y0, z0), (x1, y1, z1))); wl = soft_box(((1 - x1, y0, z0), (1 - x0, y1, z1))); wing = np.maximum(wr, wl); side[wr >= wl] = 1   # (wing1 on +x)
    tail = soft_box(FIX['tail_box']) if 'tail_box' in FIX else np.zeros(n)
    w_wing = wing * (1 - head); w_tail = tail * (1 - head) * (1 - w_wing)
    W[:, ix['head']] = head; W[:, ix['body']] = np.clip(1 - head - w_wing - w_tail, 0, 1)
    for i, k in enumerate(('wing0', 'wing1')):
        if k in ix: W[:, ix[k]] = w_wing * (side == i)
    if 'tail' in ix: W[:, ix['tail']] = w_tail
    _, grp = np.unique(np.round(V / .0003).astype(np.int64), axis=0, return_inverse=True); grp = grp.ravel(); ng = grp.max() + 1
    S = np.zeros((ng, W.shape[1])); np.add.at(S, grp, W); cnt = np.bincount(grp, minlength=ng)[:, None]; Wg = S / np.maximum(1, cnt)
    adj = [set() for _ in range(ng)]
    for e in o.data.edges:
        a, b = grp[e.vertices[0]], grp[e.vertices[1]]
        if a != b: adj[a].add(b); adj[b].add(a)
    nb = [np.array(sorted(a), dtype=int) for a in adj]
    for _ in range(FIX.get('smooth', 3)): Wg = np.array([(Wg[i] + Wg[nb[i]].mean(0)) / 2 if len(nb[i]) else Wg[i] for i in range(ng)])
    W = Wg[grp]; W /= np.maximum(1e-6, W.sum(1, keepdims=True))
    for b in names:
        g = o.vertex_groups.new(name=b); col = W[:, ix[b]]
        for i in np.nonzero(col > .002)[0]: g.add([int(i)], float(col[i]), 'REPLACE')
    return names

def tail_sway(pose, name):
    """the companion's tail swings as it flies (world-creatures.py's companion moves have no tail)"""
    amp = {'fly': .35, 'follow': .45, 'flap': .6, 'cheer': .5, 'idle': .2, 'sad': .1, 'surprised': .3, 'sleep': .08}.get(name, .2)
    def f(t):
        P = pose(t)
        if 'tail' in P: P['tail'] = ((-.1, math.sin(t * math.pi * 2 / .9) * amp, 0), (0, 0, 0), (1, 1, 1))
        return P
    return f

def debug_picture(o, J, path):
    sc = bpy.context.scene
    for k, p in J.items():
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.018, location=p); s = bpy.context.active_object; s.name = 'j-' + k; s.show_in_front = True
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.film_transparent = False
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.4
    shots = []
    for nm, pos, rot in (('side', (2, 0, .45), (math.pi / 2, 0, math.pi / 2)), ('front', (0, -2, .45), (math.pi / 2, 0, 0)), ('top', (0, 0, 3), (0, 0, 0))):
        cam.location = pos; cam.rotation_euler = rot; f = path.replace('.png', f'-{nm}.png'); sc.render.filepath = f
        # spheres in red over the model (xray for the joints only)
        for s in [x for x in sc.objects if x.name.startswith('j-')]: s.color = (1, 0, 0, 1)
        bpy.ops.render.render(write_still=True); shots.append(f)
    for s in [x for x in sc.objects if x.name.startswith('j-')]: bpy.data.objects.remove(s)
    print('DEBUG', shots)

PARENT = {'body': None, 'head': 'body', 'wing0': 'body', 'wing1': 'body', 'ear0': 'head', 'ear1': 'head', 'tail': 'body', 'leg0': 'body', 'leg1': 'body', 'leg2': 'body', 'leg3': 'body',
          'knee0': 'leg0', 'knee1': 'leg1', 'knee2': 'leg2', 'knee3': 'leg3'}
if FIX.get('eye_retract'): PARENT.update({'retract0':'head','retract1':'head'})

def JPEG_Q():
    """(animals-fit, 10 Dec 2026) Blender 4.2's glTF exporter reads export_image_quality; export_jpeg_quality is ignored,
    so a joints file's jpeg / jpeg_near / jpeg_far never took effect. Passed only when the file sets one, so every other
    animal's pictures stay as they were."""
    k = 'jpeg_far' if FARLOD else 'jpeg_near'
    q = FIX.get(k, FIX.get('jpeg'))
    return {'export_image_quality': int(q)} if q is not None else {}

def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def weights(o, J, M):
    """each point's bone weights, part by part: legs below the belly (the knee below its band), the tail behind, the
    head over the neck's plane, the ears beside the head; the body between, with soft blends at every border"""
    V = np.array([v.co[:] for v in o.data.vertices]); n = len(V)
    names = [b for b in PARENT if b in J]; ix = {b: i for i, b in enumerate(names)}
    W = np.zeros((n, len(names)))
    belly, hip, H = M['belly'], M['hip'], M['H']
    # the head: in front of and above the neck's plane (tilted forward), softly over 3 cm
    hp = np.array(J['head']); nrm = np.array((0, -FIX.get('neck_tilt', .55), 1.0)); nrm /= np.linalg.norm(nrm)   # (neck_tilt: how far the neck's plane leans forward; a panda's big round head sits on its body, its neck line rises only a little to the back: 0.31)
    ns = FIX.get('neck_soft', .04); head = smooth01(((V - hp) @ nrm + ns * .375) / ns)   # (neck_soft: how wide the head blends into the body; a panda's big head needs a wider neck, or the neck ring stretched when it turned)
    # (and not far behind the neck: a kitty's tall tail reaches above the neck's plane at the back, and its tip moved with the head)
    head *= smooth01((hp[1] + (M['by'] - M['fy']) * FIX.get('head_back', .25) - V[:, 1]) / .03)
    # the ears: on the head, out beyond the cheeks, below the ear's root
    ear = np.zeros(n); ear_side = np.zeros(n, int)
    for i in (0, 1):
        k = 'ear%d' % i
        if k not in J: continue
        ex, ey, ez = J[k]; side = np.sign(ex)
        if FIX.get('ear_up'):   # (ears that stand up (kitty, bunny, calf): above their root and off the middle; the hanging-ear rule took a kitty's wide cheeks as ears, and they stretched when the ears moved)
            e = smooth01((V[:, 2] - ez) / .015) * smooth01((V[:, 0] * side - FIX.get('ear_mid', .04)) / .015) * (np.sign(V[:, 0]) == side)
        else: e = smooth01((V[:, 0] * side - abs(ex) * FIX.get('ear_in', .98)) / .02) * smooth01((ez + .02 - V[:, 2]) / .03) * (np.sign(V[:, 0]) == side)
        ear = np.maximum(ear, e); ear_side[e > 0] = i
    ear *= head > .5
    # the tail: behind its root, above the hips
    tail = np.zeros(n)
    if 'tail' in J:
        # (behind its root, above it and near the middle: not the whole rump, which wagged with it)
        tx, ty, tz = J['tail']; tw = FIX.get('tail_w', .06)
        tail = smooth01((V[:, 1] - ty + .01) / .03) * smooth01((V[:, 2] - (tz - .02)) / .03) * smooth01((tw - np.abs(V[:, 0])) / .02)
        if FIX.get('tail_drop'):   # (a tail that hangs down (the calf's): also below its root, a little clear of the rump behind it)
            tail = np.maximum(tail, smooth01((V[:, 1] - ty - FIX.get('tail_gap', .02)) / .02) * smooth01((V[:, 2] - (tz - FIX['tail_drop'])) / .03) * smooth01((tw - np.abs(V[:, 0])) / .02))
    if FIX.get('tail_profile'):
        # Curved, hanging tail: separate the full tuft from the rump by its rear silhouette.
        profile = np.array(FIX['tail_profile'])
        edge = np.interp(V[:, 2], profile[:, 0], profile[:, 1])
        tail = smooth01((V[:, 1] - edge) / .015) * smooth01((FIX.get('tail_w', .06) - np.abs(V[:, 0])) / .02)
    # the legs: below the belly fully, blended into the body up to the hips; each point to its nearest leg (seen from above)
    lx = np.array([[J['leg%d' % i][0], J['leg%d' % i][1]] for i in range(NL)])
    d2 = ((V[:, None, :2] - lx[None]) ** 2).sum(-1); near = np.argmin(d2, 1); dist = np.sqrt(d2[np.arange(n), near])
    # how thick each leg is (its points below the belly, seen from above): the belly's fur between the legs is body
    rl = np.array([np.percentile(dist[(near == i) & (V[:, 2] < belly * .6)], 85) * 1.15 if ((near == i) & (V[:, 2] < belly * .6)).any() else .05 for i in range(NL)])   # (an upright joey's arms have nothing below the belly: its own weights replace these)
    rl = np.minimum(rl, FIX.get('leg_r', 9.))   # (leg_r: the peacock's train hangs to the ground beside its legs and made the leg's reach take it in)
    lt = FIX.get('leg_top', 1.0)   # (how high the leg's own weight reaches, as a fraction of the way from the belly to the hip)
    leg = (1 - smooth01((V[:, 2] - belly * .9) / max(.02, (belly * .1 + (hip - belly) * lt)))) * smooth01((rl[near] - dist) / .025 + .5)
    knee_z = np.array([J['knee%d' % i][2] for i in range(NL)])[near]; band = np.maximum(.02, knee_z * .35)
    lower = smooth01((knee_z + band - V[:, 2]) / (2 * band))
    rest = 1.0
    w_tail = tail * (1 - head); w_head = head * (1 - ear); w_ear = head * ear
    w_leg = leg * (1 - head) * (1 - w_tail)
    w_body = np.clip(1 - w_tail - w_head - w_ear - w_leg, 0, 1)
    W[:, ix['body']] += w_body; W[:, ix['head']] += w_head
    if 'tail' in ix: W[:, ix['tail']] += w_tail
    for i in (0, 1):
        if 'ear%d' % i in ix: W[:, ix['ear%d' % i]] += w_ear * (ear_side == i)
    for i in range(NL):
        m = near == i; W[m, ix['leg%d' % i]] += (w_leg * (1 - lower))[m]; W[m, ix['knee%d' % i]] += (w_leg * lower)[m]
    if FIX.get('upright'): W = upright_W(V, J, M, names, ix)
    # round the legs' tops, smooth in space too: Meshy's fur is many loose cards, and two cards side by side with different
    # weights pull apart when a leg turns far (the elbow's fur torn into strands while lying down)
    sr = FIX.get('spatial_r', 0)
    if sr:
        from mathutils.kdtree import KDTree
        kd = KDTree(n)
        for i, p in enumerate(V): kd.insert(p, i)
        kd.balance(); band = np.nonzero((V[:, 2] < hip + .04) & (V[:, 2] > belly * .5))[0]; W2 = W.copy()
        for i in band:
            nb_ = [j for _, j, _ in kd.find_range(V[i], sr)]
            if len(nb_) > 1: W2[i] = W[nb_].mean(0)
        W = W2
    # smooth over the surface a little (neighbours only: an ear lying on a cheek is not joined to it)
    # (the glTF import splits the surface at every seam of Meshy's picture, 6430 pieces on the puppy: points at the same
    # place are one point here, so a seam never opens when a leg or the head turns)
    _, grp = np.unique(np.round(V / .0003).astype(np.int64), axis=0, return_inverse=True); grp = grp.ravel(); ng = grp.max() + 1
    def weld(Wv):
        S = np.zeros((ng, Wv.shape[1])); np.add.at(S, grp, Wv); c = np.bincount(grp, minlength=ng)[:, None]
        return (S / np.maximum(1, c))[grp]
    W = weld(W)
    adj = [set() for _ in range(ng)]
    for e in o.data.edges:
        a, b = grp[e.vertices[0]], grp[e.vertices[1]]
        if a != b: adj[a].add(b); adj[b].add(a)
    nb = [np.array(sorted(a), dtype=int) for a in adj]
    Wg = weld(W)[np.unique(grp, return_index=True)[1]]   # (one row per welded point)
    for _ in range(FIX.get('smooth', 3)):
        Wg = np.array([(Wg[i] + Wg[nb[i]].mean(0)) / 2 if len(nb[i]) else Wg[i] for i in range(ng)])
    W = Wg[grp]
    if FIX.get('eye_retract'):
        # The original painted eyeball moves under its lid during a blink. The
        # surrounding skin blends back to the head, and the open eye stays unchanged.
        rx, rz = FIX['surface_eye_radii']
        for i in (0,1):
            center=np.array(Fc['eye%d' % i])
            distance=np.hypot((V[:,0]-center[0])/rx,(V[:,2]-center[2])/rz)
            strength=(1-smooth01((distance-1.2)/.5))*(np.abs(V[:,1]-center[1])<.09)
            transfer=W[:,ix['head']]*strength
            W[:,ix['head']]-=transfer;W[:,ix['retract%d' % i]]+=transfer
    W /= np.maximum(1e-6, W.sum(1, keepdims=True))
    for b in names:
        g = o.vertex_groups.new(name=b); col = W[:, ix[b]]
        for i in np.nonzero(col > .002)[0]: g.add([int(i)], float(col[i]), 'REPLACE')
    return names

def rig(o, J, M, names):
    size = max(o.dimensions)
    ad = bpy.data.armatures.new('rig'); arm = bpy.data.objects.new('rig', ad); bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for b in names + [k for k in J if k not in PARENT]:
        e = ad.edit_bones.new(b); h = Vector(J[b]); e.head = h; e.tail = h + Vector((0, 0, size * .08)); e.roll = 0; eb[b] = e
    if KIND=='cow' and 'jaw' in eb:
        normal=Vector(Fc['mouth_n']).normalized();side=Vector((0,0,1)).cross(normal).normalized();up=normal.cross(side).normalized()
        eb['jaw'].tail=eb['jaw'].head+up*(size*.08);eb['jaw'].align_roll(normal)
    for b, e in eb.items():
        p = PARENT.get(b, 'head')
        if p and p in eb: e.parent = eb[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    o.parent = arm; md = o.modifiers.new('rig', 'ARMATURE'); md.object = arm
    return arm, size

def material(o, tex_px):
    """Meshy's painted picture only (no normal or roughness pictures: the game draws it by its own light), made smaller"""
    for m in o.data.materials:
        m.name = 'meshy-' + KIND
        nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for inp in ('Metallic', 'Roughness', 'Normal'):
            for l in list(bsdf.inputs[inp].links): nt.links.remove(l)
        for n in list(nt.nodes):
            if n.type == 'TEX_IMAGE' and n.image and not n.outputs['Color'].links or (n.type == 'TEX_IMAGE' and n.image and 'metallic' in n.image.name) or n.type == 'NORMAL_MAP': nt.nodes.remove(n)
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] > tex_px: n.image.scale(tex_px, tex_px)
        bsdf.inputs['Metallic'].default_value = 0; bsdf.inputs['Roughness'].default_value = 1

FARLOD = False
def make(path, J, M, out, tex_px):
    o = load(path)
    if COMP: return make_comp(o, J, M, out, tex_px)
    names = weights(o, J, M)
    arm, size = rig(o, J, M, names)
    A['hip'] = M['hip']
    for i, l in enumerate(A['legs']): l['front'] = J['leg%d' % i][1] < 0
    if FIX.get('textured_fur_lids'):
        material(o, tex_px); final_cow_body_texture(o); face_pieces(o, arm, J, Fc)
    else:
        if not NO_FACE: face_pieces(o, arm, J, Fc)
        material(o, tex_px)
    moves = wc.animal_moves(BASE, A, arm, names + FACE_BONES, F, size)
    moves = [(n_, L_, lie_down(p_, J, M) if n_ == 'sleep' and not FIX.get('upright') else p_) for n_, L_, p_ in moves]
    # (animals-fit: a bird has none of the pets' four-leg moves ("extra_move_names": [] in its json); a valley animal keeps run and jump)
    extra = [] if FIX.get('extra_move_names') == [] else (upright_moves if FIX.get('upright') else extra_moves)(J, M, names + FACE_BONES)   # (made for Meshy's own legs: not damped)
    if 'extra_move_names' in FIX: extra = [e for e in extra if e[0] in FIX['extra_move_names']]
    own = {e[0] for e in extra}; moves = [m for m in moves if m[0] not in own]   # (an animal's own move of the same name replaces the code shape's: the joey's sleep)
    for name, L, pose in moves: ground(o, arm, wc.clip(arm, name, L, damp(pose)))
    for name, L, pose in extra: ground(o, arm, wc.clip(arm, name, L, pose))
    moves = moves + extra
    if FIX.get('separate_eye_sources'):
        for action in bpy.data.actions:
            for fc in action.fcurves:
                if any(f'pose.bones["{name}"]'in fc.data_path for name in ('shut0','shut1','joy0','joy1','retract0','retract1'))and(fc.data_path.endswith('.scale')or fc.data_path.endswith('.location')):
                    for key in fc.keyframe_points:key.interpolation='CONSTANT'
    for pb in arm.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_lights=False,
                              export_cameras=False, export_apply=False, export_extras=bool(FIX.get('textured_fur_lids')), export_skins=True, export_morph=False, use_selection=False,
                              export_image_format='AUTO' if FIX.get('textured_fur_lids') else 'JPEG', export_jpeg_quality=FIX.get('jpeg_far' if FARLOD else 'jpeg_near',FIX.get('jpeg',80)), **JPEG_Q(), export_force_sampling=True, export_frame_step=2)
    print('MADE', out, 'tris', sum(len(p.vertices) - 2 for p in o.data.polygons), 'bones', len(arm.data.bones), 'clips', ','.join(m[0] for m in moves), flush=True)
    return o, arm

def make_comp(o, J, M, out, tex_px):
    names = comp_weights(o, J, M)
    arm, size = rig(o, J, M, names)
    if FIX.get('textured_fur_lids'):
        material(o, tex_px); final_cow_body_texture(o); face_pieces(o, arm, J, Fc)
    else:
        face_pieces(o, arm, J, Fc); material(o, tex_px)
    moves = wc.companion_moves(BASE, A, arm, names + FACE_BONES, F, size)
    for name, L, pose in moves: wc.clip(arm, name, L, tail_sway(pose, name))
    if FIX.get('separate_eye_sources'):
        for action in bpy.data.actions:
            for fc in action.fcurves:
                if any(f'pose.bones["{name}"]'in fc.data_path for name in ('shut0','shut1','joy0','joy1','retract0','retract1'))and(fc.data_path.endswith('.scale')or fc.data_path.endswith('.location')):
                    for key in fc.keyframe_points:key.interpolation='CONSTANT'
    for pb in arm.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_lights=False,
                              export_cameras=False, export_apply=False, export_extras=bool(FIX.get('textured_fur_lids')), export_skins=True, export_morph=False, use_selection=False,
                              export_image_format='AUTO' if FIX.get('textured_fur_lids') else 'JPEG', export_jpeg_quality=FIX.get('jpeg_far' if FARLOD else 'jpeg_near',FIX.get('jpeg',80)), **JPEG_Q(), export_force_sampling=True, export_frame_step=2)
    print('MADE', out, 'tris', sum(len(p.vertices) - 2 for p in o.data.polygons), 'bones', len(arm.data.bones), 'clips', ','.join(m[0] for m in moves), flush=True)
    return o, arm

def ground(o, arm, act):
    """no clip goes through the ground: at every frame where the model's lowest point is under it, the body is lifted just
    enough (the code shapes' moves were made for thin legs; Meshy's thick legs and long fur hang lower)"""
    fc = next((f for f in act.fcurves if f.data_path == 'pose.bones["body"].location' and f.array_index == 1), None)
    if fc is None: return act
    arm.animation_data.action = act; sc = bpy.context.scene; lifted = 0
    n = len(o.data.vertices); co = np.empty(n * 3, dtype=np.float32)
    for k in fc.keyframe_points:
        sc.frame_set(int(round(k.co[0]))); dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); m = oe.to_mesh()
        m.vertices.foreach_get('co', co); z = float((np.array(o.matrix_world) @ np.c_[co.reshape(-1, 3), np.ones(n)].T)[2].min()); oe.to_mesh_clear()
        if z < -.003: k.co[1] += -z + .002; k.handle_left[1] += -z + .002; k.handle_right[1] += -z + .002; lifted += 1
    arm.animation_data.action = None
    if lifted: print('GROUND', act.name, 'lifted', lifted, 'of', len(fc.keyframe_points), flush=True)
    return act

def damp(pose):
    """Meshy's legs are thick and its ears hang soft: the code shapes' swings, smaller (animal_joints: leg_amp, ear_amp)"""
    la, ea = FIX.get('leg_amp', .6), FIX.get('ear_amp', .45)
    def f(t):
        P = pose(t)
        for b, (r, l, s) in list(P.items()):
            k = la if b.startswith(('leg', 'knee')) else ea if b.startswith('ear') else 1
            if k != 1: P[b] = (tuple(x * k for x in r), l, s)
        return P
    return f

def lie_down(pose, J, M):
    """sleep for a Meshy animal: lying on its belly like a sphinx (the belly on the ground, the front legs stretched
    forward, the back legs tucked forward under it), not the code shapes' folded sticks, which went through the ground"""
    la = FIX.get('leg_amp', .6)
    def f(t):
        P = pose(t); r, l, s = P['body']
        P['body'] = (r, (0, -M['belly'] * FIX.get('lie_drop', .92), 0), s)
        for i in range(NL):
            front = NL == 4 and J['leg%d' % i][1] < 0   # (a bird's two legs fold under it as hind legs do)
            P['leg%d' % i] = ((FIX.get('lie_front', -1.45) / la if front else FIX.get('lie_back', -1.3) / la, 0, 0), (0, 0, 0), (1, 1, 1))   # (divided by leg_amp: damp() scales it back)
            P['knee%d' % i] = ((FIX.get('lie_front_knee', 0) / la if front else FIX.get('lie_back_knee', .25) / la, 0, 0), (0, 0, 0), (1, 1, 1))
        return P
    return f

def extra_moves(J, M, bones):
    """the puppy's own moves (owner, 10 Nov 2026: run fast, jump and bounce, sit and beg, roll over and scratch, swim; dig
    and carry for its skills), in three's frame as world-creatures.py's: body x turn negative = nose up, head x positive =
    head down, a leg's x turn negative = forward, a knee's positive = the lower leg back, the tail's x negative = down;
    the body's place (x, up, forward). Each loops; ground() keeps it out of the ground"""
    TAU = math.pi * 2; H = M['H']; Z3 = (0, 0, 0); O3 = (1, 1, 1)
    front = [i for i in range(4) if J['leg%d' % i][1] < 0]; back = [i for i in range(4) if i not in front]
    ears = [b for b in bones if b.startswith('ear')] if FIX.get('ear_amp', 1) else []   # (ears kept still (the panda's, ear_amp 0) in these moves too: its ears' weights reach down the cheeks, which stretched when the ears swung in run and swim)
    def R(): return {b: (Z3, Z3, O3) for b in bones}
    def put(P, b, rx=0., ry=0., rz=0., loc=Z3):
        if b in P: P[b] = ((rx, ry, rz), loc, O3)
    def legs(P, i, a, k=0.): put(P, 'leg%d' % i, a); put(P, 'knee%d' % i, k)
    def blink(t, times): return wc.blink(t, times)
    def run(t, carry=False):
        L = .42; ph = TAU * t / L; P = R(); rl = FIX.get('run_legs', 1.0)   # (animals-fit: short thick legs under a big body (sheep, pig) swing less, or they stretched out of the body)
        put(P, 'body', math.sin(ph) * .12, loc=(0, abs(math.sin(ph)) * .05 * H, 0))
        for n, i in enumerate(front): legs(P, i, math.sin(ph + n * .35) * .95 * rl, max(0, -math.cos(ph + n * .35)) * 1.2 * rl)
        for n, i in enumerate(back): legs(P, i, math.sin(ph + math.pi + n * .35) * .9 * rl, max(0, math.cos(ph + n * .35)) * .9 * rl)
        put(P, 'head', -math.sin(ph) * .1 - (.18 if carry else 0))
        for k, e in enumerate(ears): put(P, e, -.55 + math.sin(2 * ph + k) * .25)
        put(P, 'tail', .35, math.sin(2 * ph) * .25)
        face(P, None, eye=blink(t, (.9,)), smile=1.25, jaw=.25 if carry else .4)
        return P
    # (13 Nov 2026, owner after the films: "tất cả con vật khi nhảy đều nhìn quá cứng") the jump as poses one after another,
    # joined by a smooth curve through them: a crouch to gather, the push off with the body stretched and the nose up, the
    # back arched in the air with the hind legs tucked, the nose down as it comes in, the front legs reaching for the ground,
    # a squash on landing and a little settle; head, ears and tail come a beat behind the body (they were held still, and
    # the legs snapped from pose to pose, so it looked stiff)
    JK = [  # u,   up/H,  pitch,  front leg, front knee, back leg, back knee, head, tail, ears, squash
        (0.,   0.,    0.,    0.,   .05,   0.,   .05,  0.,   .05, 0.,   1.),
        (.2,  -.075,  .14,   .18,  .85,  -.3,   .95,  .08, -.05, .12,  .92),
        (.33,  .14,  -.34,  -.8,   .1,    .75,  .05,  .22,  .1, -.35, 1.07),
        (.5,   .45,  -.04,  -.62,  .55,   .45,  .75,  .06,  .45, -.4,  1.),
        (.66,  .22,   .26,  -.42,  .05,   .25,  .3,  -.14,  .4,  .05, 1.02),
        (.77, -.06,   .1,    .12,  .7,   -.22,  .75,  .12,  .15, .3,   .91),
        (.88,  .01,  -.03,   .02,  .15,   0.,   .2,  -.04,  .02, .08, 1.01),
        (1.,   0.,    0.,    0.,   .05,   0.,   .05,  0.,   .05, 0.,   1.)]
    def jump_at(u):
        k = max(0, min(len(JK) - 2, next((n for n in range(len(JK) - 1) if JK[n + 1][0] >= u), len(JK) - 2)))
        a = (u - JK[k][0]) / max(1e-6, JK[k + 1][0] - JK[k][0]); a = max(0., min(1., a))
        p0, p1, p2, p3 = JK[max(0, k - 1)], JK[k], JK[k + 1], JK[min(len(JK) - 1, k + 2)]
        return [.5 * (2 * p1[c] + (-p0[c] + p2[c]) * a + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * a * a + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * a ** 3) for c in range(1, 11)]   # (Catmull-Rom through the poses)
    def jump(t):
        L = 1.2; u = t / L; P = R()
        up, pitch, fl, fk, bl, bk, hd, tl, er, sq = jump_at(u)
        lag = jump_at(max(0., u - .06))   # (head, ears and tail a beat behind)
        P['body'] = ((pitch, 0, 0), (0, up * H, .08 * H * (1 - math.cos(math.pi * min(1, max(0, (u - .2) / .57)))) / 2), (1 + (1 - sq) * .4, sq, 1 + (1 - sq) * .4))
        jl, jk = FIX.get('jump_legs', 1.0), FIX.get('jump_knee', 1.0)   # (a kitty's long thin legs: reaching out and folding less in the air, or its paws stretched)
        for i in front: legs(P, i, fl * jl, fk * jk)
        for i in back: legs(P, i, bl * jl, bk * jk)
        put(P, 'head', -lag[1] * .55 + hd); put(P, 'tail', .3 + lag[7], math.sin(TAU * t * 2) * .2)
        for e in ears: put(P, e, lag[8])
        air = .25 < u < .74
        face(P, None, big=1.1 if air else 1., smile=1.3, jaw=.6 if air else .15)   # (eyes wide in the air: a lid growing mid-leap showed the eye under it)
        return P
    def bounce(t):
        L = 1.6; hop = abs(math.sin(TAU * t / L * 2)); P = R(); sq = 1 - .07 * (1 - hop) ** 6   # (a soft squash each time it lands)
        P['body'] = ((-.08 * hop, 0, 0), (0, hop * .12 * H, 0), (1 + (1 - sq) * .4, sq, 1 + (1 - sq) * .4))
        for i in front: legs(P, i, -.35 * hop, .5 * hop)
        for i in back: legs(P, i, .15 * hop, .25 * hop)
        put(P, 'head', -.1 * hop, 0, math.sin(TAU * t / L) * .15)
        for e in ears: put(P, e, -.4 + .5 * hop)
        put(P, 'tail', .3, math.sin(TAU * t / L * 6) * .55)
        face(P, None, joy=True, smile=1.35, jaw=.5 + .3 * hop)
        return P
    def sitting(P, pitch=-.55):
        put(P, 'body', pitch, loc=(0, 0, -.06 * H))
        for i in back: legs(P, i, -1.1, 1.25)
        for i in front: legs(P, i, -pitch, 0)
        put(P, 'tail', -.45)
    def sit(t):
        L = 6.; w = TAU / L; P = R(); sitting(P)
        put(P, 'head', .5 + math.sin(2 * w * t) * .03, math.sin(w * t) * .4)
        P['tail'] = ((-.45, math.sin(3 * w * t) * .25, 0), Z3, O3)
        for k, e in enumerate(ears): put(P, e, math.sin(2 * w * t + k) * .05)
        face(P, None, eye=blink(t, (1.4, 4.1)), smile=1.05, look=math.sin(w * t) * .15)
        return P
    def beg(t):
        L = 2.4; w = TAU / L; P = R(); sitting(P, -1.0)
        for n, i in enumerate(front): legs(P, i, .1 + math.sin(2 * w * t + n * math.pi) * .18, 1.35)
        put(P, 'head', .6 + math.sin(w * t) * .05, 0, math.sin(w * t) * .18)
        P['tail'] = ((-.4, math.sin(4 * w * t) * .4, 0), Z3, O3)
        for e in ears: put(P, e, .15)
        face(P, None, eye=blink(t, (1.6,)), big=1.08, smile=1.2, jaw=.15)
        return P
    def roll(t):
        L = 3.; w = TAU / L; P = R(); wig = math.sin(2 * w * t)
        put(P, 'body', 0, 0, math.pi * .68 + wig * .12, loc=(0, -.1 * H, 0))   # (on its side and back, not upside down)
        for n, i in enumerate(front + back): legs(P, i, -.5 + math.sin(3 * w * t + n) * .2, .8 + math.sin(3 * w * t + n) * .2)
        hk = FIX.get('head_turn', 1.0); put(P, 'head', -.15 * hk, 0, (-1.0 + wig * .1) * hk); put(P, 'tail', 0, math.sin(4 * w * t) * .5)   # (the face turned up to the child; head_turn: less for a big head on a short neck (the panda's), whose neck stretched)
        for e in ears: put(P, e, .4)
        face(P, None, joy=True, smile=1.4, jaw=.55)
        return P
    def scratch(t):
        L = 2.; w = TAU / L; P = R(); sitting(P, -.5)
        sc = back[0] if back else 2
        legs(P, sc, -1.75 + math.sin(TAU * t * 6) * .3, .9)
        hk = FIX.get('head_turn', 1.0); put(P, 'head', .55 * hk, -.25 * hk, .35 * hk)
        face(P, None, eye=.35, smile=1.15, jaw=.1)
        return P
    def swim(t):
        L = 1.1; ph = TAU * t / L; P = R()
        put(P, 'body', math.sin(ph * 2) * .03)
        for n, i in enumerate(front): legs(P, i, -.45 + math.sin(ph + n * math.pi) * .55, max(0, math.cos(ph + n * math.pi)) * 1.0)
        for n, i in enumerate(back): legs(P, i, .2 + math.sin(ph + n * math.pi + 1) * .35, .3)
        put(P, 'head', -.3 + math.sin(ph * 2) * .04)
        for e in ears: put(P, e, -.35)
        put(P, 'tail', .05, math.sin(ph) * .2)
        face(P, None, eye=blink(t, (.6,)), smile=1.1)
        return P
    def dig(t):
        L = 1.2; ph = TAU * t / L * 2; P = R()
        put(P, 'body', .22, loc=(0, -.02 * H, .03 * H))
        for n, i in enumerate(front): legs(P, i, -.2 + math.sin(ph + n * math.pi) * .6, .4 + max(0, math.sin(ph + n * math.pi)) * .6)
        for i in back: legs(P, i, -.15, .1)
        put(P, 'head', .35 + math.sin(ph) * .05)
        for e in ears: put(P, e, -.25)
        put(P, 'tail', .5, math.sin(ph * 1.5) * .5)
        face(P, None, eye=blink(t, (.5,)) * .8, smile=1.2, jaw=.2)
        return P
    return [('run', 1.26, run), ('carry', 1.26, lambda t: run(t, True)), ('jump', 1.2, jump), ('bounce', 1.6, bounce), ('sit', 6., sit),
            ('beg', 2.4, beg), ('roll', 3., roll), ('scratch', 2., scratch), ('swim', 1.1, swim), ('dig', 1.2, dig)]

def upright_moves(J, M, bones):
    """the pets' own moves for an animal standing on its hind feet (the joey): it hops on both feet with the arms tucked
    and the tail out behind, sits back on its tail, begs with its paws up, rolls on its side, scratches its ear with a paw,
    swims lying forward and digs bent over. Same names as extra_moves (the game asks for these clips); same frame"""
    TAU = math.pi * 2; H = M['H']; Z3 = (0, 0, 0); O3 = (1, 1, 1)
    arms, hind = (0, 1), (2, 3); ears = [b for b in bones if b.startswith('ear')]
    def R(): return {b: (Z3, Z3, O3) for b in bones}
    def put(P, b, rx=0., ry=0., rz=0., loc=Z3):
        if b in P: P[b] = ((rx, ry, rz), loc, O3)
    def legs(P, i, a, k=0.): put(P, 'leg%d' % i, a); put(P, 'knee%d' % i, k)
    def blink(t, times): return wc.blink(t, times)
    def hop(P, u, big=1.0, lean=.3):   # u 0..1 through one hop: crouch, push off, fly, land
        air = max(0, math.sin(u * TAU)); crouch = max(0, -math.sin(u * TAU))
        put(P, 'body', lean + .1 * air - .1 * crouch, loc=(0, air * .1 * H * big - crouch * .02 * H, 0))
        for i in hind: legs(P, i, .45 * air - .35 * crouch, -.2 * air + .5 * crouch)
        for i in arms: legs(P, i, -.5, -.5)
        put(P, 'tail', .15 + .25 * air, 0, 0)
        put(P, 'head', -lean * .7 - .05 * air)
        return air
    def run(t, carry=False):
        L = .45; P = R(); air = hop(P, (t / L) % 1, 1.0, .45)
        if carry: put(P, 'head', -.15)
        for k, e in enumerate(ears): put(P, e, -.35 - .2 * air)
        face(P, None, eye=blink(t, (.9,)), smile=1.25, jaw=.25 if carry else .4)
        return P
    def jump(t):
        L = 1.2; P = R(); u = t / L
        if u < .25: k = math.sin(u / .25 * math.pi / 2); up = -.03 * H * k; pitch = .2 * k; lg = -.4 * k; kn = .6 * k; ar = -.3
        elif u < .75: a = (u - .25) / .5; up = .3 * H * math.sin(a * math.pi); pitch = .15 - .3 * a; lg = .5; kn = -.2; ar = -1.0
        elif u < .9: k = 1 - (u - .75) / .15; up = -.03 * H * k; pitch = .15 * k; lg = -.35 * k; kn = .5 * k; ar = -.3
        else: up = pitch = lg = kn = 0; ar = -.3
        put(P, 'body', pitch, loc=(0, up, .06 * H * min(1, max(0, (u - .25) / .5))))
        for i in hind: legs(P, i, lg, kn)
        for i in arms: legs(P, i, ar, -.3)
        put(P, 'head', -pitch * .6); put(P, 'tail', .3 if .25 < u < .75 else .05)
        for e in ears: put(P, e, -.4 if .25 < u < .75 else 0)
        face(P, None, big=1.1 if .25 < u < .75 else 1., smile=1.3, jaw=.6 if .25 < u < .75 else .15)
        return P
    def bounce(t):
        L = 1.6; P = R(); hp_ = abs(math.sin(TAU * t / L * 2))
        put(P, 'body', -.05 * hp_, loc=(0, hp_ * .07 * H, 0))
        for i in hind: legs(P, i, .2 * hp_, -.1 * hp_)
        for i in arms: legs(P, i, -.6 - .5 * hp_, -.4)
        put(P, 'head', -.1 * hp_, 0, math.sin(TAU * t / L) * .15)
        for e in ears: put(P, e, -.3 * hp_)
        put(P, 'tail', .1 + .15 * hp_)
        face(P, None, joy=True, smile=1.35, jaw=.5 + .3 * hp_)
        return P
    def sitting(P, pitch=-.12):   # back on its tail: the body lower and leaning back, the hind legs folded forward, the tail flat behind
        put(P, 'body', pitch, loc=(0, -.07 * H, .02 * H))
        for i in hind: legs(P, i, -.55, .75)
        for i in arms: legs(P, i, -.25, -.35)
        put(P, 'tail', -.1)
    def sit(t):
        L = 6.; w = TAU / L; P = R(); sitting(P)
        put(P, 'head', .1 + math.sin(2 * w * t) * .03, math.sin(w * t) * .45)
        for k, e in enumerate(ears): put(P, e, math.sin(2 * w * t + k) * .08)
        face(P, None, eye=blink(t, (1.4, 4.1)), smile=1.05, look=math.sin(w * t) * .15)
        return P
    def beg(t):
        L = 2.4; w = TAU / L; P = R(); put(P, 'body', -.08, loc=(0, .01 * H, 0))
        for n, i in enumerate(arms): legs(P, i, -1.2 + math.sin(2 * w * t + n * math.pi) * .2, -.5)
        put(P, 'head', -.25 + math.sin(w * t) * .05, 0, math.sin(w * t) * .15)
        put(P, 'tail', 0, math.sin(2 * w * t) * .2)
        for e in ears: put(P, e, .1)
        face(P, None, eye=blink(t, (1.6,)), big=1.08, smile=1.2, jaw=.15)
        return P
    def roll(t):
        L = 3.; w = TAU / L; P = R(); wig = math.sin(2 * w * t)
        put(P, 'body', 0, 0, math.pi * .5 + wig * .1)   # (on its side; ground() lifts it out of the ground)
        for n, i in enumerate(hind): legs(P, i, -.5 + math.sin(3 * w * t + n) * .35, .4 + math.sin(3 * w * t + n) * .2)
        for n, i in enumerate(arms): legs(P, i, -.8 + math.sin(3 * w * t + n + 1) * .3, -.4)
        put(P, 'head', -.1, 0, -.6 + wig * .1); put(P, 'tail', 0, math.sin(4 * w * t) * .3)   # (the face turned up to the child)
        for e in ears: put(P, e, .3)
        face(P, None, joy=True, smile=1.4, jaw=.55)
        return P
    def scratch(t):
        L = 2.; P = R(); sitting(P)
        legs(P, 0, -1.5 + math.sin(TAU * t * 6) * .12, -1.3)   # (a paw up to its cheek; raised higher, the arm's fur stretched to the chin)
        put(P, 'head', .15, .15, -.35)
        face(P, None, eye=.35, smile=1.15, jaw=.1)
        return P
    def swim(t):
        L = 1.1; ph = TAU * t / L; P = R()
        put(P, 'body', .55 + math.sin(ph * 2) * .03)   # (leaning forward in the water, the head up: lying flat it looked like flying)
        for n, i in enumerate(hind): legs(P, i, .3 + math.sin(ph + n * math.pi) * .45, .2)
        for n, i in enumerate(arms): legs(P, i, -.9 + math.sin(ph + n * math.pi + 1) * .4, -.3)
        put(P, 'head', -.45 + math.sin(ph * 2) * .04)
        for e in ears: put(P, e, -.3)
        put(P, 'tail', -.3, math.sin(ph) * .25)
        face(P, None, eye=blink(t, (.6,)), smile=1.1)
        return P
    def dig(t):
        L = 1.2; ph = TAU * t / L * 2; P = R()
        put(P, 'body', .55, loc=(0, -.02 * H, 0))
        for n, i in enumerate(arms): legs(P, i, -.6 + math.sin(ph + n * math.pi) * .45, -.3 - max(0, math.sin(ph + n * math.pi)) * .5)
        for i in hind: legs(P, i, -.3, .35)
        put(P, 'head', .1 + math.sin(ph) * .05)
        for e in ears: put(P, e, -.25)
        put(P, 'tail', .3, math.sin(ph * 1.5) * .3)
        face(P, None, eye=blink(t, (.5,)) * .8, smile=1.2, jaw=.2)
        return P
    def sleep(t):   # lying on its side, curled a little, breathing slowly
        L = 4.; w = TAU / L; P = R(); b = math.sin(w * t)
        put(P, 'body', 0, 0, math.pi * .5, loc=(0, 0, 0)); P['body'] = (P['body'][0], Z3, (1 + b * .015, 1 + b * .03, 1 + b * .015))
        for i in hind: legs(P, i, -.6, .5)
        for i in arms: legs(P, i, -.5, -.6)
        put(P, 'head', .25, 0, -.35 + b * .02); put(P, 'tail', 0, .4)
        for e in ears: put(P, e, .45)
        face(P, None, shut=True, smile=.8)
        return P
    return [('sleep', 4., sleep), ('run', 1.35, run), ('carry', 1.35, lambda t: run(t, True)), ('jump', 1.2, jump), ('bounce', 1.6, bounce), ('sit', 6., sit),
            ('beg', 2.4, beg), ('roll', 3., roll), ('scratch', 2., scratch), ('swim', 1.1, swim), ('dig', 1.2, dig)]

# ---------- the face ----------
FACE_BONES = ['shut0', 'shut1', 'joy0', 'joy1', 'jaw']
def face(P, F_, eye=1.0, big=1.0, brow_y=0.0, brow_tilt=0.0, smile=1.0, frown=False, jaw=0.0, look=0.0, joy=False, shut=False):
    """world-creatures.py's face() for a painted face: shut eyes (sleep, blinks, a squint) show the "◡" lids, happy eyes
    the "^" lids, both hidden (shrunk into the eye) otherwise; the open mouth grows with the jaw"""
    tiny = (.001, .001, .001); one = (1, 1, 1)
    happy = joy and not shut; closed = shut or (not joy and eye < .45)
    for i in (0, 1):
        P['shut%d' % i] = ((0, 0, 0), (0, 0, 0), one if closed else tiny)
        P['joy%d' % i] = ((0, 0, 0), (0, 0, 0), one if happy else tiny)
        if FIX.get('eye_retract'):
            P['retract%d' % i] = ((0,0,0),((.025 if i==0 else -.025)if FIX.get('native_grid_lids')and(closed or happy)else 0,0,-FIX['eye_retract'] if closed or happy else 0),tiny if FIX.get('separate_eye_sources')and(closed or happy)else one)
    s = max(.001, jaw)
    # A curved muzzle is approximately quadratic in its tangent plane. Its
    # normal depth must scale by s² as the opening scales by s, or skin cuts
    # through the shrunken mouth. The small normal offset stays constant.
    P['jaw'] = ((0,0,0),(0,0,.0011) if KIND=='cow' and jaw>.05 else (0,0,0),(s,s,s*s if KIND=='cow' else s) if jaw>.05 else tiny)
wc.face = face   # (animal_moves calls the module's face)

def tex_of(o):
    m = o.data.materials[0]; n = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.outputs['Color'].links)
    im = n.image; w, h = im.size; px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    return im, px   # (rows from the bottom, as Blender keeps them)

def sample(px, uv):
    if FIX.get('textured_fur_lids'):
        # Match the game's LINEAR sRGB sampler at texel centres. Nearest
        # sampling shifted the painted coat edge in the copied eyelid image.
        h,w=px.shape[:2];pos=(np.asarray(uv)%1)*np.array((w,h))-.5
        base=np.floor(pos).astype(int);f=pos-base
        a=px[base[...,1]%h,base[...,0]%w];b=px[base[...,1]%h,(base[...,0]+1)%w]
        c=px[(base[...,1]+1)%h,base[...,0]%w];d=px[(base[...,1]+1)%h,(base[...,0]+1)%w]
        linear=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
        fx,fy=f[...,0,None],f[...,1,None]
        v=(linear(a)*(1-fx)+linear(b)*fx)*(1-fy)+(linear(c)*(1-fx)+linear(d)*fx)*fy
        return np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,0)**(1/2.4)-.055)
    h, w = px.shape[:2]; x = np.clip((uv[..., 0] % 1) * w, 0, w - 1).astype(int); y = np.clip((uv[..., 1] % 1) * h, 0, h - 1).astype(int)
    return px[y, x]

def find_face(o, J, M):
    """the painted eyes and nose, seen from the front: the dark round patches on the head (rays from the front)"""
    bvh = bvh_of(o); im, px = tex_of(o); uvl = o.data.uv_layers.active.data; me = o.data
    H = M['H']; hz = J['head'][2]; X = np.linspace(-.25, .25, 120); Z = np.linspace(hz - .05, H, 120)
    G = np.zeros((len(Z), len(X), 3)); P3 = np.full((len(Z), len(X), 3), np.nan)
    for a, z in enumerate(Z):
        for b, x in enumerate(X):
            loc, nor, fi, _ = bvh.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
            if loc is None or nor.y > -.15: continue
            poly = me.polygons[fi]; vs = [me.vertices[i].co for i in poly.vertices[:3]]
            from mathutils.geometry import barycentric_transform
            uvs = [uvl[li].uv for li in poly.loop_indices[:3]]
            u = barycentric_transform(loc, vs[0], vs[1], vs[2], Vector((*uvs[0], 0)), Vector((*uvs[1], 0)), Vector((*uvs[2], 0)))
            G[a, b] = sample(px, np.array([u.x, u.y])); P3[a, b] = loc[:]
    lum = G @ np.array([.3, .59, .11]); dark = (lum < FIX.get('eye_dark', .2)) & ~np.isnan(P3[..., 0])
    if DEBUG:   # (what the rays saw, and the dark parts in red)
        dbg = np.concatenate([G, np.ones(G.shape[:2] + (1,))], 2); dbg[dark] = (1, 0, 0, 1)
        di = bpy.data.images.new('facegrid', G.shape[1], G.shape[0]); di.pixels[:] = dbg.astype(np.float32).ravel()
        di.filepath_raw = os.path.join(OUT, KIND + '-facegrid.png'); di.file_format = 'PNG'; di.save()
        print('FACELUM', np.percentile(lum[~np.isnan(P3[..., 0])], [1, 5, 25, 50]).round(3).tolist(), flush=True)
    # the dark patches, joined (4-neighbours)
    lab = np.zeros(dark.shape, int); k = 0; comps = []
    for a in range(dark.shape[0]):
        for b in range(dark.shape[1]):
            if dark[a, b] and not lab[a, b]:
                k += 1; st = [(a, b)]; lab[a, b] = k; cells = []
                while st:
                    p, q = st.pop(); cells.append((p, q))
                    for dp, dq in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        u, v = p + dp, q + dq
                        if 0 <= u < dark.shape[0] and 0 <= v < dark.shape[1] and dark[u, v] and not lab[u, v]: lab[u, v] = k; st.append((u, v))
                pts = np.array([P3[p, q] for p, q in cells]); comps.append(dict(n=len(cells), c=pts.mean(0), pts=pts))
    comps = [c for c in comps if c['n'] >= 6]
    mids = [c for c in comps if abs(c['c'][0]) < .03]
    nose = min(mids, key=lambda c: c['c'][1]) if mids else None   # (the middle one farthest forward; the dragon has none)
    eyes = sorted((c for c in comps if .03 <= abs(c['c'][0]) <= FIX.get('eye_xmax', 1.0) and (nose is None or c['c'][2] > nose['c'][2])), key=lambda c: -c['n'])[:2]   # (eye_xmax: not the panda's black ears, which are bigger dark patches than its eye patches)
    eyes.sort(key=lambda c: c['c'][0])
    if nose is None:   # (no dark nose: a point on the face's middle below the eyes, a nose-sized one)
        ed = float(np.linalg.norm(eyes[0]['c'] - eyes[1]['c'])); mid = (eyes[0]['c'] + eyes[1]['c']) / 2
        loc, _, _, _ = bvh.ray_cast(Vector((mid[0], -2, mid[2] - ed * FIX.get('nose_drop', .45))), Vector((0, 1, 0)))
        nc = np.array(loc[:]) if loc is not None else mid - np.array((0, 0, ed * .45))
        nose = dict(c=nc, pts=np.array([nc + np.array((ed * .12, 0, 0)), nc - np.array((ed * .12, 0, 0))]))
    out = {'nose': nose['c'], 'nose_r': float(np.linalg.norm(nose['pts'] - nose['c'], axis=1).max())}
    for i, e in enumerate(eyes):
        out['eye%d' % i] = e['c']; out['eye%d_r' % i] = float(np.percentile(np.linalg.norm(e['pts'] - e['c'], axis=1), 95)) * FIX.get('eye_grow', 1.3)
    # the mouth: on the face under the nose, where the painted smile is
    loc, nor, _, _ = bvh.ray_cast(Vector((nose['c'][0], -2, nose['c'][2] - out['nose_r'] * FIX.get('mouth_drop', 2.0))), Vector((0, 1, 0)))
    if loc is not None: out['mouth'] = np.array(loc[:]); out['mouth_n'] = np.array(nor[:])
    # Per-animal landmarks for patterned faces where black coat patches resemble eyes.
    # Hints are front-view x,z coordinates and radius in fitted Blender metres.
    for name, hint in FIX.get('face_hints', {}).items():
        x, z = hint[:2]
        loc, nor, _, _ = bvh.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
        if loc is None:
            raise ValueError('Face landmark misses surface: ' + name)
        out[name] = np.array(loc[:])
        if len(hint) > 2: out[name + '_r'] = hint[2]
        if name == 'mouth': out['mouth_n'] = np.array(nor[:])
    return out

def closed_eye_shape(o,center):
    """Close on the surrounding head curvature, rather than the eyeball dome.
    Open-eye geometry stays untouched. Existing retract bones move the covered
    original surface just behind this closure, with spatially matched weights.
    """
    V=np.array([v.co[:] for v in o.data.vertices]);c=np.array(center)
    if FIX.get('closed_native_surface'):
        # Continue the native head with a C1 surface. A single extrapolated
        # quadratic plus radial fade retained a physical oval crease at its edge.
        # Minimize discrete bending over the socket, with the real surrounding
        # head and its first boundary ring fixed. No painted eye samples enter
        # the unknown surface, and the muzzle stays fixed.
        from scipy import sparse
        from scipy.sparse.linalg import spsolve
        from scipy.ndimage import map_coordinates
        bvh=bvh_of(o);N=73;extent=np.array((.105,.120))
        xx=np.linspace(c[0]-extent[0],c[0]+extent[0],N)
        zz=np.linspace(c[2]-extent[1],c[2]+extent[1],N)
        X,Z=np.meshgrid(xx,zz);Y=np.zeros((N,N));valid=np.zeros((N,N),bool)
        for j,z in enumerate(zz):
            for i,x in enumerate(xx):
                loc,normal,_,_=bvh.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
                if loc is not None:Y[j,i]=loc.y;valid[j,i]=True
        radius=np.hypot((X-c[0])/.043,(Z-c[2])/.050)
        unknown=valid&(radius<1.65)&(Z>c[2]-.060)&(np.abs(Y-c[1])<.12)
        unknown[[0,-1],:]=False;unknown[:,[0,-1]]=False
        lookup=np.full((N,N),-1,int);lookup[unknown]=np.arange(int(unknown.sum()))
        rows=[];cols=[];values=[];rhs=[];row=0
        dx=xx[1]-xx[0];dz=zz[1]-zz[0]
        stencil=((0,0,-2-2*(dx/dz)**2),(0,-1,1),(0,1,1),(-1,0,(dx/dz)**2),(1,0,(dx/dz)**2))
        for j in range(1,N-1):
            for i in range(1,N-1):
                if not all(valid[j+dj,i+di] for dj,di,_ in stencil):continue
                if not any(unknown[j+dj,i+di] for dj,di,_ in stencil):continue
                b=0.
                for dj,di,w in stencil:
                    k=lookup[j+dj,i+di]
                    if k>=0:rows.append(row);cols.append(k);values.append(w)
                    else:b-=w*Y[j+dj,i+di]
                rhs.append(b);row+=1
        A=sparse.csr_matrix((values,(rows,cols)),shape=(row,int(unknown.sum())))
        if A.shape[1]<30:raise ValueError('Missing native closure surface')
        solved=Y.copy();solved[unknown]=spsolve(A.T@A,A.T@np.array(rhs))
        coords=np.array(((V[:,2]-zz[0])/dz,(V[:,0]-xx[0])/dx))
        closed_eye_shape.surface=(xx,zz,solved,valid)
        displacement=solved-Y
        delta=map_coordinates(displacement,coords,order=1,mode='constant',cval=0.)
        # Apply only to the visible anterior shell, never hidden back surfaces.
        source=map_coordinates(Y,coords,order=1,mode='nearest')
        delta*=1-smooth01((np.abs(V[:,1]-source)-.003)/.012)
        delta=np.clip(delta,-.06,.06);closed=V.copy();closed[:,1]+=delta
        print('NATIVE_CLOSURE',float(c[0]),'samples',int(unknown.sum()),'maxDelta',round(float(delta.max()),5),'minDelta',round(float(delta.min()),5),flush=True)
        return closed,delta
    rx,rz=FIX['eye_socket_inset']['radius'];x=(V[:,0]-c[0])/rx;z=(V[:,2]-c[2])/rz;d=np.hypot(x,z)
    front=np.abs(V[:,1]-c[1])<.075;normals=np.array([v.normal[:] for v in o.data.vertices])
    # UV seams duplicate vertices with different partial-mesh normals. Every
    # copy of one physical point must close by exactly the same amount.
    _,groups=np.unique(np.rint(V*1e5).astype(np.int64),axis=0,return_inverse=True)
    shared=np.zeros((groups.max()+1,3));np.add.at(shared,groups,normals)
    shared/=np.maximum(np.linalg.norm(shared,axis=1,keepdims=True),1e-9);normals=shared[groups]
    ring=(d>1.2)&(d<1.85)&front&(normals[:,1]<-.1)
    if ring.sum()<12:raise ValueError('Insufficient native head curvature for closure')
    A=np.column_stack((np.ones(len(V)),x,z,x*x,x*z,z*z));coef=np.linalg.lstsq(A[ring],V[ring,1],rcond=None)[0]
    w=1-smooth01((d-.8)/.75)
    delta=np.clip(A@coef-V[:,1],0,.012)*w*front
    # Back/hidden head surfaces are not eyelid surfaces to project forward.
    delta*=normals[:,1]<-.05
    closed=V.copy();closed[:,1]+=delta
    return closed,delta

def surface_lid(o, arm, name, center, side, up, picture, picture_radius, eye_index, bone_name, mask_picture=None, uv_data=None):
    """Copy the actual socket surface with one continuous frontal UV picture.
    The original eye is not moved in texture space. Shared mesh points prevent
    seams; a single picture avoids hundreds of padded tiles after eye refinement.
    """
    me=o.data;me.calc_loop_triangles();c=np.array(center);side=np.array(side);up=np.array(up)
    V=np.array([v.co[:] for v in me.vertices]);radii=np.array(FIX['surface_eye_radii'])
    closure_delta=None
    if FIX.get('closed_eye_curvature'):
        V,closure_delta=closed_eye_shape(o,c)
        # Match actual closed body to this surface without a separate dome.
        alpha=mask_picture;n=len(alpha);uv=np.column_stack(((V-c)@side,(V-c)@up))/(2*picture_radius)+.5
        ij=np.clip((uv*n).astype(int),0,n-1);cover=alpha[ij[:,1],ij[:,0]]
        if uv_data is not None:
            cover=np.zeros(len(V));origin=np.array(uv_data['origin']);size=np.array(uv_data['bodySize'])
            for loop in me.loops:
                q=((np.array(me.uv_layers.active.data[loop.index].uv)*size-origin)*uv_data.get('scale',1)).astype(int)
                if (q>=0).all() and (q<n).all():cover[loop.vertex_index]=max(cover[loop.vertex_index],alpha[q[1],q[0]])
        total_distance=FIX['eye_retract'];head=o.vertex_groups['head'];retract=o.vertex_groups['retract%d'%eye_index]
        artwork=None
        if FIX.get('native_grid_lids'):
            from scipy.ndimage import binary_dilation
            w,h=uv_data['eyeUV'][:2];mask=np.zeros(w*h,bool)
            for start,length in zip(uv_data['eyeUV'][2::2],uv_data['eyeUV'][3::2]):mask[start:start+length]=True
            mask=binary_dilation(mask.reshape(h,w),iterations=2)
            cream=np.zeros(w*h,bool)
            for start,length in zip(uv_data['nativeUV'][2::2],uv_data['nativeUV'][3::2]):cream[start:start+length]=True
            mask&=~cream.reshape(h,w)
            artwork=np.zeros(len(V))
            for loop in me.loops:
                q=np.floor(np.array(me.uv_layers.active.data[loop.index].uv)*np.array((w,h))).astype(int)
                q=np.minimum(np.maximum(q,0),np.array((w-1,h-1)))
                if mask[q[1],q[0]]:artwork[loop.vertex_index]=1.
            # A texture seam must never split the motion of one physical point.
            _,weld=np.unique(np.rint(np.array([v.co[:]for v in me.vertices])*1e5).astype(np.int64),axis=0,return_inverse=True)
            joined=np.zeros(weld.max()+1);np.maximum.at(joined,weld,artwork);artwork=joined[weld]
        for vi,delta in enumerate(closure_delta):
            membership={g.group:g.weight for g in me.vertices[vi].groups}
            available=membership.get(head.index,0.)+membership.get(retract.index,0.)
            # Negative target differences need no retraction; such a closure
            # sits just outside the native fur and blends to it at the edge.
            physical_radius=math.hypot((V[vi,0]-c[0])/.038,(V[vi,2]-c[2])/.047)
            safety=.0008*(1-smooth01((physical_radius-1.2)/.6))*(1-smooth01((abs(V[vi,1]-c[1])-.055)/.035))
            weight=min(available,max(0.,float(delta)+safety)/total_distance)
            if FIX.get('native_grid_lids'):
                # Only the original painted eye retracts. Native fur, the
                # blaze boundary and bridge of the nose keep their real shape.
                weight=available*.55*artwork[vi]
            # The eye shell closes independently of the protruding muzzle.
            original=o.data.vertices[vi].co
            if original.z<c[2]-.06 or original.y<c[1]-.075:weight=0.
            if available>0 and not FIX.get('separate_eye_sources'):
                head.add([vi],available-weight,'REPLACE');retract.add([vi],weight,'REPLACE')

    if FIX.get('native_grid_lids'):
        return cow_grid_lid(o,arm,name,c,bone_name,uv_data,picture_radius)

    _,groups=np.unique(np.rint(V*1e5).astype(np.int64),axis=0,return_inverse=True)
    normals=np.array([v.normal[:] for v in me.vertices])
    if closure_delta is not None:
        normals=np.zeros_like(V);triangles=np.array([t.vertices[:]for t in me.loop_triangles])
        a,b,d=V[triangles[:,0]],V[triangles[:,1]],V[triangles[:,2]];face_normals=np.cross(b-a,d-a)
        if FIX.get('closed_native_surface'):face_normals[face_normals[:,1]>0]*=-1
        for k in range(3):np.add.at(normals,triangles[:,k],face_normals)
    shared=np.zeros((groups.max()+1,3));np.add.at(shared,groups,normals)
    shared/=np.maximum(np.linalg.norm(shared,axis=1,keepdims=True),1e-9)
    close=((((V[:,[0,2]]-c[[0,2]])/radii)**2).sum(1)<FIX.get('surface_eye_selection',2.6)**2)&(np.abs(V[:,1]-c[1])<(.18 if FIX.get('closed_native_surface') else .09))
    alpha=mask_picture if mask_picture is not None else np.ones(picture.shape[:2])
    rgba=np.concatenate((picture.copy(),alpha[...,None]),axis=-1).astype(np.float32)
    guard=alpha>0
    for _ in range(2):guard=guard|np.roll(guard,1,0)|np.roll(guard,-1,0)|np.roll(guard,1,1)|np.roll(guard,-1,1)
    # Straight-alpha linear filtering needs native RGB just beyond the edge.
    # Black RGB at alpha zero creates a dark fringe despite invisible texels.
    rgba[~guard,:3]=0
    height,width=alpha.shape
    image=uv_data.get('_fur_image')if uv_data is not None and uv_data.get('share_fur')else None
    if image is None:
        image=bpy.data.images.new(name+'-surface',width,height,alpha=True)
        image.file_format='PNG';image.pixels[:]=rgba.ravel();image.pack()
        if uv_data is not None and uv_data.get('share_fur'):uv_data['_fur_image']=image
        if DEBUG:image.filepath_raw=os.path.join(OUT,name+'-surface.png');image.save()
    bm=bmesh.new();uv_layer=bm.loops.layers.uv.new('UVMap');verts={};corner_normals=[]
    original_V=np.array([v.co[:]for v in me.vertices]);source_bvh=bvh_of(o)if FIX.get('closed_native_surface')else None
    for tri in me.loop_triangles:
        if not close[list(tri.vertices)].any():continue
        if source_bvh is not None:
            a,b,d=original_V[list(tri.vertices)];visible=False
            # Winding is not a visibility test on a double-sided source mesh.
            # Boundary triangles can be partly visible even if their centre is hidden.
            for q in ((a+b+d)/3,a,b,d,(a+b)/2,(b+d)/2,(d+a)/2):
                loc,_,_,_=source_bvh.ray_cast(Vector((q[0],-2,q[2])),Vector((0,1,0)))
                if loc is not None and abs(float(loc.y-q[1]))<.0015:visible=True;break
            if not visible:continue
        projected=np.column_stack(((V[list(tri.vertices)]-c)@side,(V[list(tri.vertices)]-c)@up))
        uv=(projected/picture_radius+1)*.5
        if uv_data is not None:
            uv=(np.array([me.uv_layers.active.data[k].uv[:]for k in tri.loops])*np.array(uv_data['bodySize'])-np.array(uv_data['origin']))/uv_data['size']
        low=np.maximum(0,np.floor(uv.min(0)*np.array((width,height))).astype(int)-1)
        high=np.minimum(np.array((width,height)),np.ceil(uv.max(0)*np.array((width,height))).astype(int)+1)
        if (high<=low).any() or not (alpha[low[1]:high[1],low[0]:high[0]]>0).any():continue
        for vi in tri.vertices:
            group=int(groups[vi])
            if group not in verts:verts[group]=bm.verts.new(Vector(V[vi])+Vector(shared[group])*FIX['surface_lid_forward'])
        order=[0,1,2];sign=1.
        if source_bvh is not None:
            a,b,d=V[list(tri.vertices)]
            if np.cross(b-a,d-a)[1]>0:order=[2,1,0];sign=-1.
        face=bm.faces.new([verts[int(groups[tri.vertices[j]])]for j in order]);face.smooth=True
        for loop,j in zip(face.loops,order):loop[uv_layer].uv=tuple(uv[j])
        for j in order:
            vi,li=tri.vertices[j],tri.loops[j]
            original=np.array(me.corner_normals[li].vector)*sign;geometric=shared[int(groups[vi])]
            if original@geometric<0:original=-original
            radius=math.hypot((V[vi,0]-c[0])/.043,(V[vi,2]-c[2])/.050)
            blend=(1-smooth01((radius-1.3)/.6))if closure_delta is not None else 0.
            normal=original*(1-blend)+geometric*blend;normal/=max(float(np.linalg.norm(normal)),1e-9);corner_normals.append(tuple(normal))
    if not verts:raise ValueError('Empty anatomical eyelid surface')
    mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free()
    # A copied subset recomputes different normals at its perimeter. Preserve
    # each source corner's full-head normal, including original UV seams, so
    # matching fur RGB is lit identically instead of making a new shading rim.
    mesh.normals_split_custom_set(corner_normals)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.surface_render_method='DITHERED'
    nodes=mat.node_tree;tex=nodes.nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='CLIP'
    bsdf=nodes.nodes['Principled BSDF'];nodes.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']);nodes.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
    mesh.materials.append(mat);group=obj.vertex_groups.new(name=bone_name);group.add(list(range(len(mesh.vertices))),1.,'REPLACE')
    obj.parent=arm;mod=obj.modifiers.new('rig','ARMATURE');mod.object=arm
    return obj

def cow_finish_fur_head(o,arm,Fc):
    """Sculpt the unchanging furry head onto its native surrounding curvature.
    Original eye artwork follows the same surface; only that artwork blinks.
    """
    me=o.data;V=np.array([v.co[:]for v in me.vertices]);delta=np.zeros(len(V))
    old=np.array([n.vector[:]for n in me.corner_normals])
    for index in (0,1):
        _,change=closed_eye_shape(o,np.array(Fc[f'eye{index}']));delta+=change
    for v,d in zip(me.vertices,delta):v.co.y+=float(d)
    me.update();me.calc_loop_triangles();P=np.array([v.co[:]for v in me.vertices])
    _,weld=np.unique(np.rint(P*1e5).astype(np.int64),axis=0,return_inverse=True)
    shared=np.zeros((weld.max()+1,3))
    for t in me.loop_triangles:
        a,b,c=P[list(t.vertices)];normal=np.cross(b-a,c-a)
        if any(abs(delta[k])>1e-6 for k in t.vertices)and normal[1]>0:normal=-normal
        for k in t.vertices:shared[weld[k]]+=normal
    shared/=np.maximum(np.linalg.norm(shared,axis=1,keepdims=True),1e-9)
    normals=[]
    for loop in me.loops:
        i=loop.vertex_index;blend=min(1.,abs(delta[i])/.002);n=old[loop.index]*(1-blend)+shared[weld[i]]*blend;n/=max(float(np.linalg.norm(n)),1e-9);normals.append(tuple(n))
    me.normals_split_custom_set(normals);bvh=bvh_of(o)
    for index in (0,1):
        source=bpy.data.objects[f'meshy-cow-open{index}'];normals=[]
        for v in source.data.vertices:
            loc,nor,_,_=bvh.ray_cast(Vector((v.co.x,-2,v.co.z)),Vector((0,1,0)))
            if loc is None:raise ValueError('Original eye source misses sculpted head')
            if nor.y>0:nor=-nor
            v.co=loc+nor*.0008;normals.append(tuple(nor))
        source.data.update();source.data.normals_split_custom_set_from_vertices(normals)
        # Include both source and base ROI in the common rest-world bounds.
        b=np.array(o[f'svEye{index}B']);vs=np.array([v.co[:]for v in source.data.vertices]);points=np.column_stack((vs[:,0],vs[:,2],-vs[:,1]))
        b[:3]=np.minimum(b[:3],points.min(0)-.002);b[3:]=np.maximum(b[3:],points.max(0)+.002);o[f'svEye{index}B']=b.tolist()
        # The visible crease rides the sculpted head, not the old socket.
        for kind in ('shut','joy'):
            ink=bpy.data.objects[f'meshy-cow-{kind}-ink-{kind}{index}'];ns=[]
            for v in ink.data.vertices:
                loc,nor,_,_=bvh.ray_cast(Vector((v.co.x,-2,v.co.z)),Vector((0,1,0)))
                if loc is None:raise ValueError('Crease misses sculpted head')
                if nor.y>0:nor=-nor
                v.co=loc+nor*.00025;ns.append(tuple(nor))
            ink.data.update();ink.data.normals_split_custom_set_from_vertices(ns)
            for key in ('svLash','svLashBand'):
                values=np.array(ink[key]).reshape(-1,3)
                for row in values:
                    loc,nor,_,_=bvh.ray_cast(Vector((float(row[0]),-2,float(row[1]))),Vector((0,1,0)))
                    if loc is None:raise ValueError('Crease annotation misses sculpted head')
                    if nor.y>0:nor=-nor
                    point=loc+nor*.00025;row[:]=(point.x,point.z,-point.y)
                ink[key]=values.ravel().tolist()
    print('SCULPTED_NATIVE_FUR_HEAD',int((np.abs(delta)>1e-6).sum()),'max',float(np.max(np.abs(delta))),flush=True)


def cow_open_eye_source(o,arm,data,index,px):
    """Bake the original front eye onto one continuous head surface.
    Retain the source painting, without collapsing wrapped eye-wall UVs.
    """
    from scipy.ndimage import binary_dilation
    image_rgb=data['original_front'];mask=data['front_aperture'];TP=len(mask);P=data['front_radius'];c=np.array(data['front_center'])
    inner=binary_dilation(mask,iterations=2);outer=binary_dilation(inner,iterations=1);alpha=inner.astype(float);alpha[outer&~inner]=.5;guard=binary_dilation(outer,iterations=2)
    rgba=np.concatenate((image_rgb,alpha[...,None]),axis=-1).astype(np.float32);rgba[~guard,:3]=0
    lum=image_rgb@np.array((.3,.59,.11));sat=(image_rgb.max(-1)-image_rgb.min(-1))/np.maximum(image_rgb.max(-1),1e-6)
    yy,xx=(np.mgrid[:TP,:TP]+.5)/TP*2*P-P
    if index==0:pigment=mask&((lum<.4)|((lum>.65)&(sat<.12)))
    else:pigment=mask&(((lum>.55)&(sat<.17))|((image_rgb[...,0]>image_rgb[...,1]*1.35)&(image_rgb[...,0]-image_rgb[...,1]>.05))|((lum<.25)&(np.hypot(xx,yy)<.75*.042)))
    def runs(m):
        d=np.diff(np.r_[False,m.ravel(),False].astype(np.int8));return [TP,TP]+[int(v)for pair in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)-np.flatnonzero(d==1))for v in pair]
    o[f'svEye{index}T']=runs(mask);o[f'svEye{index}Q']=runs(pigment)
    name=f'meshy-cow-open{index}';image=bpy.data.images.new(name,TP,TP,alpha=True);image.file_format='PNG';image.pixels[:]=rgba.ravel();image.pack()
    ys,xs=np.where(outer);lo=np.array((xs.min(),ys.min()))/TP-.02;hi=(np.array((xs.max(),ys.max()))+1)/TP+.02
    GN=24 if FARLOD else 32;vertices=[];normals=[];uvs=[];lookup={};bvh=bvh_of(o)
    for j in range(GN+1):
        for i in range(GN+1):
            u,v=lo+(hi-lo)*np.array((i/GN,j/GN));x=c[0]+(2*u-1)*P;z=c[2]+(2*v-1)*P
            loc,nor,_,_=bvh.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
            if loc is None:continue
            if nor.y>0:nor=-nor
            lookup[j,i]=len(vertices);vertices.append(tuple(loc+nor*.0008));normals.append(tuple(nor));uvs.append((float(u),float(v)))
    faces=[]
    for j in range(GN):
        for i in range(GN):
            keys=((j,i),(j,i+1),(j+1,i+1),(j+1,i))
            if all(k in lookup for k in keys):
                a,b,d,e=[lookup[k]for k in keys];faces.extend(((a,b,d),(a,d,e)))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        poly.use_smooth=True
        for li in poly.loop_indices:uv.data[li].uv=uvs[mesh.loops[li].vertex_index]
    mesh.normals_split_custom_set_from_vertices(normals)
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.surface_render_method='DITHERED';tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='CLIP';bsdf=mat.node_tree.nodes['Principled BSDF'];mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']);mat.node_tree.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha']);mesh.materials.append(mat)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);group=obj.vertex_groups.new(name=f'retract{index}');group.add(list(range(len(mesh.vertices))),1.,'REPLACE');obj.parent=arm;mod=obj.modifiers.new('rig','ARMATURE');mod.object=arm;obj['svEyeSourceIndex']=index
    print('ORIGINAL_EYE_FRONT_SOURCE',index,'vertices',len(mesh.vertices),flush=True)


def cow_grid_lid(o,arm,name,c,bone_name,data,P):
    """One anterior skin sheet, without the source eyeball's folded walls.
    Its height continues the native head; its texture is sampled frontally from
    that same head. Original UV masks remain the independent eye-artwork probe.
    """
    from scipy.ndimage import map_coordinates
    from mathutils.geometry import barycentric_transform
    xx,zz,field,field_valid=closed_eye_shape.surface
    bvh=bvh_of(o);me=o.data;uvl=me.uv_layers.active.data
    image_rgb=data['frontal_fill'].copy();TP=len(image_rgb);alpha=np.zeros((TP,TP))
    from scipy.ndimage import distance_transform_edt
    pink=(image_rgb[...,0]-image_rgb[...,1]>.08)&(image_rgb[...,0]-image_rgb[...,1]>1.5*(image_rgb[...,1]-image_rgb[...,2])+.02)
    native_cream=np.zeros((TP,TP),bool);source_art=np.zeros((TP,TP),bool);w,h=data['nativeUV'][:2];cream=np.zeros(w*h)
    for start,length in zip(data['nativeUV'][2::2],data['nativeUV'][3::2]):cream[start:start+length]=1.
    cream=cream.reshape(h,w);art=np.zeros(w*h)
    for start,length in zip(data['eyeUV'][2::2],data['eyeUV'][3::2]):art[start:start+length]=1.
    art=art.reshape(h,w)
    # Coverage is anatomical and continuous in world space, never a UV seam.
    # Preserve original brow/coat/nose colours outside the repaired artwork.
    for j in range(TP):
        z=c[2]+((j+.5)/TP*2-1)*P
        for i in range(TP):
            x=c[0]+((i+.5)/TP*2-1)*P
            rho=math.hypot((x-c[0])/.043,(z-c[2])/.050)
            if rho>2.35:continue
            loc,_,fi,_=bvh.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
            if loc is None or abs(loc.y-c[1])>.18:continue
            poly=me.polygons[fi];vs=[me.vertices[k].co for k in poly.vertices[:3]];us=[uvl[k].uv for k in poly.loop_indices[:3]]
            q=barycentric_transform(loc,*vs,*(Vector((*u,0))for u in us))
            native_cream[j,i]=map_coordinates(cream,np.array([[q.y*h-.5],[q.x*w-.5]]),order=1,mode='nearest')[0]>.25
            source_art[j,i]=map_coordinates(art,np.array([[q.y*h-.5],[q.x*w-.5]]),order=1,mode='nearest')[0]>.01
            a=1-smooth01((rho-1.65)/.30)
            a*=smooth01((z-(data['bounds'][2]-.018))/.010)
            rgb=image_rgb[j,i]
            if rgb[0]-rgb[1]>.08 and rgb[0]-rgb[1]>1.5*(rgb[1]-rgb[2])+.02:a=0.
            if native_cream[j,i]:a=0.
            alpha[j,i]=a
    protected=pink|native_cream;edge_distance=distance_transform_edt(~protected)*(2*P/TP)
    alpha[~source_art]*=smooth01((edge_distance[~source_art]-.002)/.003)
    image_rgb[protected]=data['frontal_source'][protected]
    key='_grid_image';image=data.get(key)
    GN=28 if FARLOD else 40;verts=[];normals=[];uvs=[];indices={}
    dx=xx[1]-xx[0];dz=zz[1]-zz[0];gy,gx=np.gradient(field,dz,dx)
    middle=(np.array(Fc['eye0'])+np.array(Fc['eye1']))*.5;middle[2]-=.035
    cameras=[]
    for yaw in (-math.pi/2,-.9,-.7,-.4,0,.4,.7,.9,math.pi/2,math.pi):
        for elevation in (-.7,-.5,-.3,-.15,0,.15,.3,.5,.7,1.):
            direction=Vector((math.sin(yaw),-math.cos(yaw),elevation)).normalized()
            cameras.append(Vector(middle)+direction*1.2)
    def inside_original_silhouettes(p):
        for camera in cameras:
            hit,_,_,_=bvh.ray_cast(camera,(p-camera).normalized(),4.)
            if hit is None:return False
        return True
    clipped=0
    for j in range(GN+1):
        z=c[2]+(j/GN*2-1)*P
        for i in range(GN+1):
            x=c[0]+(i/GN*2-1)*P
            rho=math.hypot((x-c[0])/.043,(z-c[2])/.050)
            if rho>2.5:continue
            loc,nor,_,_=bvh.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
            if loc is None or abs(loc.y-c[1])>.18:continue
            coords=np.array([[(z-zz[0])/dz],[(x-xx[0])/dx]])
            if not (0<=coords[0,0]<=len(zz)-1 and 0<=coords[1,0]<=len(xx)-1):continue
            if map_coordinates(field_valid.astype(float),coords,order=1)[0]<.99:continue
            y=map_coordinates(field,coords,order=1)[0]
            texture_coord=np.array([[(z-c[2]+P)/(2*P)*TP-.5],[(x-c[0]+P)/(2*P)*TP-.5]])
            distance=float(map_coordinates(edge_distance,texture_coord,order=1,mode='nearest')[0])
            # Stitch the visible sheet to the untouched native fur/muzzle at
            # its transparent boundary, instead of dragging that boundary.
            follow=smooth01((distance-.003)/.012)*(1-smooth01((rho-1.4)/.3))
            y=float(loc.y)+(y-float(loc.y))*follow
            normal=Vector((float(map_coordinates(gx,coords,order=1)[0]),-1.,float(map_coordinates(gy,coords,order=1)[0]))).normalized()
            if nor.y>0:nor=-nor
            blend=1-smooth01((rho-1.4)/.5);normal=(normal*blend+nor*(1-blend)).normalized()
            point=Vector((x,y-FIX['surface_lid_forward'],z))
            # Filling a concave socket must not enlarge the face silhouette.
            # Test the real original head from both sides and above/below;
            # keep the new sheet inside those projections, including its lift.
            if not inside_original_silhouettes(point):
                back=Vector((x,float(loc.y)+.001,z));front=point.copy()
                if not inside_original_silhouettes(back):back.y+=.003
                for _ in range(12):
                    mid=(front+back)*.5
                    if inside_original_silhouettes(mid):back=mid
                    else:front=mid
                point=back;clipped+=1
            indices[j,i]=len(verts);verts.append(tuple(point));normals.append(tuple(normal));uvs.append((i/GN,j/GN))
    faces=[]
    for j in range(GN):
        for i in range(GN):
            keys=((j,i),(j,i+1),(j+1,i+1),(j+1,i))
            if not all(k in indices for k in keys):continue
            a,b,d,e=[indices[k]for k in keys];faces.extend(((a,b,d),(a,d,e)))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        poly.use_smooth=True
        for li in poly.loop_indices:uv.data[li].uv=uvs[mesh.loops[li].vertex_index]
    mesh.normals_split_custom_set_from_vertices(normals)
    if image is None:
        # A triangle chord can still cross a concave silhouette although its
        # vertices are inside. Clip the actual interpolated sheet fragments,
        # rather than accepting a thin new strip along the bridge of the nose.
        for j,i in np.argwhere(alpha>0):
            # The original eye must stay fully covered. This fragment trim is
            # only the lower native-fur hem at the concave nose bridge; using
            # it inside the socket would cut holes through the closure itself.
            if c[2]+((j+.5)/TP*2-1)*P>=data['bounds'][2]-.003:continue
            u=(i+.5)/TP*GN;v=(j+.5)/TP*GN;gi,gj=int(u),int(v);u-=gi;v-=gj
            keys=((gj,gi),(gj,gi+1),(gj+1,gi+1),(gj+1,gi))
            if not all(k in indices for k in keys):alpha[j,i]=0.;continue
            a,b,d,e=[verts[indices[k]][1]for k in keys]
            y=(1-u)*a+(u-v)*b+v*d if v<=u else (1-v)*a+u*d+(v-u)*e
            point=Vector((c[0]+((i+.5)/TP*2-1)*P,y,c[2]+((j+.5)/TP*2-1)*P))
            if not inside_original_silhouettes(point):alpha[j,i]=0.
        if c[0]>0:
            # Straight-alpha filtering needs black-fur RGB through the
            # invisible cream gutter; cream RGB there made a pale halo.
            _,nearest=distance_transform_edt(alpha<.999,return_indices=True)
            gutter=(alpha<.999)&(distance_transform_edt(~native_cream)*(2*P/TP)<.008)&~pink
            image_rgb[gutter]=image_rgb[nearest[0][gutter],nearest[1][gutter]]
        rgba=np.concatenate((image_rgb,alpha[...,None]),axis=-1).astype(np.float32)
        guard=alpha>0
        for _ in range(2):guard=guard|np.roll(guard,1,0)|np.roll(guard,-1,0)|np.roll(guard,1,1)|np.roll(guard,-1,1)
        rgba[~guard,:3]=0
        image=bpy.data.images.new(name+'-surface',TP,TP,alpha=True);image.file_format='PNG';image.pixels[:]=rgba.ravel();image.pack();data[key]=image
        if DEBUG:image.filepath_raw=os.path.join(OUT,name+'-surface.png');image.save()
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.surface_render_method='DITHERED';tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='CLIP';bsdf=mat.node_tree.nodes['Principled BSDF'];mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']);mat.node_tree.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha']);mesh.materials.append(mat)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);group=obj.vertex_groups.new(name=bone_name);group.add(list(range(len(verts))),1.,'REPLACE');obj.parent=arm;mod=obj.modifiers.new('rig','ARMATURE');mod.object=arm
    # Crease samples this frontal texture in the new mesh's own UVs.
    data['fill']=image_rgb
    print('COW_LID_VISUAL_HULL',name,'clipped',clipped,'vertices',len(verts),flush=True)
    return obj


def cow_mesh_lash(lid,arm,data,c,r,kind,index,curve,body=None):
    me=body.data if body is not None else lid.data;me.calc_loop_triangles();V=[v.co for v in me.vertices];tris=[list(t.vertices)for t in me.loop_triangles]
    bvh=BVHTree.FromPolygons(V,tris,all_triangles=True);uvl=me.uv_layers.active.data
    from mathutils.geometry import barycentric_transform
    ew=r*.78;cols,rows=48,16;pixels=np.zeros((rows,cols,4));vertices=[];normals=[];face_rows=4
    def point(u,v):
        taper=math.sqrt(max(0,1-(u/(ew*.85))**2));z=float(c[2])+curve(u)+v*r*.09*taper
        loc,nor,fi,_=bvh.ray_cast(Vector((float(c[0])+u,-2,z)),Vector((0,1,0)))
        if loc is None:raise ValueError(f'Crease misses {kind}{index}: u={u:.5f}, v={v:.3f}, x={float(c[0])+u:.5f}, z={z:.5f}')
        tri=me.loop_triangles[fi];a,b,d=[me.vertices[k].co for k in tri.vertices];uv=[uvl[k].uv for k in tri.loops]
        q=barycentric_transform(loc,a,b,d,*(Vector((*x,0))for x in uv))
        if body is not None:
            picture_uv=(np.array(q[:2])*np.array(data['bodySize'])-np.array(data['origin']))/data['size'];rgb=sample(data['native_fur_fill'],picture_uv)
        else:rgb=sample(data['fill'],np.array(q[:2]))
        ns=[me.corner_normals[k].vector for k in tri.loops];normal=barycentric_transform(loc,a,b,d,*ns).normalized()
        if body is not None and normal.y>0:normal=-normal
        return loc,normal,rgb
    for j,u in enumerate(np.linspace(-ew*.85,ew*.85,cols)):
        for b,v in enumerate(np.linspace(-1,1,rows)):
            _,_,base=point(float(u),float(v));ink=np.clip((.65-abs(v))/.2,0,1)
            if FIX['lid_coat'][index]=='dark':
                hi=.90*math.exp(-((v-.65)/.25)**2);base=base*(1-hi)+np.array((.46,.43,.39))*hi
            colour=np.array((.37,.35,.32))if FIX['lid_coat'][index]=='dark'else np.array((.025,.018,.012))
            rgb=base*(1-ink)+colour*ink;pixels[b,j]=np.r_[rgb,1.]
        for v in np.linspace(-1,1,face_rows):
            loc,normal,_=point(float(u),float(v));vertices.append(tuple(loc+normal*.00025));normals.append(tuple(normal))
    faces=[]
    for j in range(cols-1):
        for b in range(face_rows-1):
            k=j*face_rows+b;faces.extend([(k,k+face_rows,k+1),(k+1,k+face_rows,k+face_rows+1)])
    name=f'meshy-cow-{kind}-ink-{kind}{index}';mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        poly.use_smooth=True
        for li in poly.loop_indices:
            vi=mesh.loops[li].vertex_index;j,b=divmod(vi,face_rows);uv.data[li].uv=(j/(cols-1),b/(face_rows-1))
    mesh.normals_split_custom_set_from_vertices(normals);image=bpy.data.images.new(name,cols,rows,alpha=True);image.file_format='PNG';image.pixels[:]=pixels.ravel();image.pack()
    mat=bpy.data.materials.new(name);mat.use_nodes=True;tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes['Principled BSDF'].inputs['Base Color']);mesh.materials.append(mat)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);group=obj.vertex_groups.new(name=f'{kind}{index}');group.add(list(range(len(vertices))),1.,'REPLACE');obj.parent=arm;mod=obj.modifiers.new('rig','ARMATURE');mod.object=arm
    return obj


def fur_lid_fill(img,hit,xx,yy,r,eye):
    """Inpaint only the actual eye opening, preserving local fur colour + grain.
    The old dark-pixel flood on a patterned coat swallowed the whole black patch.
    Here the isolated sclera (dark coat), or iris/outline (white coat), bounds it.
    """
    n=len(img);lum=img@np.array((.3,.59,.11));chroma=(img.max(-1)-img.min(-1))/np.maximum(img.max(-1),1e-6);coat=FIX['lid_coat'][eye]
    protected=np.zeros((n,n),bool)
    feature=hit & ((lum>.45) if coat=='dark' else (lum<.38));seen=np.zeros((n,n),bool);components=[]
    for y,x in np.argwhere(feature):
        if seen[y,x]:continue
        st=[(y,x)];seen[y,x]=True;cells=[];border=False
        while st:
            a,b=st.pop();cells.append((a,b));border|=a==0 or b==0 or a==n-1 or b==n-1
            for da,db in ((1,0),(-1,0),(0,1),(0,-1)):
                u,v=a+da,b+db
                if 0<=u<n and 0<=v<n and feature[u,v] and not seen[u,v]:seen[u,v]=True;st.append((u,v))
        if border:
            p=np.array(cells);protected[p[:,0],p[:,1]]=True
            continue
        if len(cells)<3:continue
        p=np.array(cells);cx=float(xx[p[:,0],p[:,1]].mean());cy=float(yy[p[:,0],p[:,1]].mean())
        if coat=='light' and math.hypot(cx,cy)>=r*1.4:protected[p[:,0],p[:,1]]=True
        if math.hypot(cx,cy)<r*1.8:components.append((len(cells),p))
    if not components:raise ValueError('No isolated eye opening '+str(eye))
    if coat=='dark':protected[:]=False   # the opening crosses a real coat boundary
    largest,cells=max(components,key=lambda x:x[0])
    # Native coat flecks are not extra sclera. The old union of every bright
    # fleck inflated the black-eye hull down to the cream/black fur boundary.
    if coat=='dark':
        cells=np.concatenate([p for size,p in components if np.hypot(xx[p[:,0],p[:,1]].mean(),yy[p[:,0],p[:,1]].mean())<r*1.3],axis=0)
    if coat=='light':
        cells=np.concatenate([p for size,p in components if size>=largest*.06 and np.hypot(xx[p[:,0],p[:,1]].mean(),yy[p[:,0],p[:,1]].mean())<r*1.15],axis=0)
    if DEBUG:print('EYE_FEATURE_COMPONENTS',eye,[(size,round(float(xx[p[:,0],p[:,1]].mean()/r),2),round(float(yy[p[:,0],p[:,1]].mean()/r),2)) for size,p in components],flush=True)

    coords=np.column_stack((xx[cells[:,0],cells[:,1]],yy[cells[:,0],cells[:,1]]))
    # Bound actual sclera, glints and iris pigment; do not mirror the crescent.
    if coat=='dark':
        # The crescent is asymmetric. Mirroring it also captured cream cheek
        # hairs; use the actual brown iris with the actual sclera instead.
        brown=hit&(np.hypot(xx,yy)<r*1.1)&(lum>.08)&(img[...,0]>img[...,1]*1.35)&(img[...,0]-img[...,1]>.05)&(img[...,0]-img[...,2]>.075)
        bright=hit&(lum>.6)&(chroma<.12)&(np.hypot(xx,yy)<r*1.3)
        # Small sclera/glint fragments can connect to the border fur component.
        # Keep those actual bright pixels too, not only isolated components.
        points=np.concatenate((coords,np.column_stack((xx[brown],yy[brown])),np.column_stack((xx[bright],yy[bright]))),axis=0)
    else:
        # On cream fur the dark iris/eyeline alone does not bound the white
        # crescent. Grow the actual pale, neutral sclera connected to that
        # artwork; do not treat the missing crescent as an arbitrary fur pad.
        near=np.zeros((n,n),bool);near[cells[:,0],cells[:,1]]=True
        for _ in range(2):near=near|np.roll(near,1,0)|np.roll(near,-1,0)|np.roll(near,1,1)|np.roll(near,-1,1)
        white=hit&(lum>.64)&(chroma<.17)&(np.hypot(xx,yy)<r*1.35)
        sclera=white&near;stack=[tuple(q) for q in np.argwhere(sclera)]
        while stack:
            y,x=stack.pop()
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                a,b=y+dy,x+dx
                if 0<=a<n and 0<=b<n and white[a,b] and not sclera[a,b]:sclera[a,b]=True;stack.append((a,b))
        points=np.concatenate((coords,np.column_stack((xx[sclera],yy[sclera]))),axis=0)
    # Source samples represent texel areas, not dimensionless centres.
    half=float(xx[0,1]-xx[0,0])*.5
    points=np.concatenate([points+np.array((dx,dy)) for dx in (-half,half) for dy in (-half,half)])
    pts=sorted(set(map(tuple,points.tolist())))
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];hi=[]
    for p in pts:
        while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
        hi.append(p)
    hull=lo[:-1]+hi[:-1];mask=np.ones((n,n),bool)
    for a,b in zip(hull,hull[1:]+hull[:1]):mask&=((b[0]-a[0])*(yy-a[1])-(b[1]-a[1])*(xx-a[0]))>=-1e-8
    native_cream=np.zeros((n,n),bool)
    if coat=='dark':
        # Shadowed cream is still cream. Protect the full native transition,
        # not only bright hairs: blackening its shadows detached pale flecks.
        cream_candidate=hit&~mask&(lum>.25)&(chroma>.1)&(img[...,0]>=img[...,1])&(img[...,0]-img[...,1]<.18)&(img[...,1]>=img[...,2])&(img[...,1]-img[...,2]<.25)
        # The cream blaze joins the left edge of this frontal patch. Warm
        # grey eye fringe can share its RGB but is a separate component.
        stack=[(int(y),0) for y in np.flatnonzero(cream_candidate[:,0])]
        for y,x in stack:native_cream[y,x]=True
        while stack:
            y,x=stack.pop()
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                a,b=y+dy,x+dx
                if 0<=a<n and 0<=b<n and cream_candidate[a,b] and not native_cream[a,b]:native_cream[a,b]=True;stack.append((a,b))
        protected|=native_cream
    aperture=mask&~protected&hit
    if not aperture[cells[:,0],cells[:,1]].all():raise ValueError('Detected source eye excluded from aperture mask')
    if coat=='light' and not aperture[sclera].all():raise ValueError('Detected light-coat sclera excluded from aperture mask')
    if coat=='dark':
        independent=hit&(lum>.6)&(chroma<.12)&(np.hypot(xx,yy)<r*1.3)
        if not aperture[independent].all():
            missing=independent&~aperture;coords_missing=np.argwhere(missing)
            print('SOURCE_EYE_MISSING',eye,'count',int(missing.sum()),'range',coords_missing.min(0).tolist(),coords_missing.max(0).tolist(),flush=True)
            if DEBUG:
                dbg=img.copy();dbg[missing]=(1,0,1)
                dim=bpy.data.images.new('missing-eye',n,n);dim.pixels[:]=np.concatenate((dbg,np.ones((n,n,1))),-1).astype(np.float32).ravel();dim.filepath_raw=os.path.join(OUT,'missing-eye.png');dim.file_format='PNG';dim.save()
            raise ValueError('Independent bright-eye pixels missing from aperture')
    def grow(a):return a|np.roll(a,1,0)|np.roll(a,-1,0)|np.roll(a,1,1)|np.roll(a,-1,1)
    opaque_guard=aperture.copy()
    for _ in range(2):opaque_guard=grow(opaque_guard)
    protected&=~opaque_guard

    # Include pale sclera just outside the dark iris on a light coat. It is not
    # native cream fur, and leaving it is what makes a grey closed-eye rim.
    fur_ring=hit&(np.hypot(xx,yy)>r*1.6)&(np.hypot(xx,yy)<r*2.5)&(lum>.55)&(chroma>.12)
    native_light=float(np.median(lum[fur_ring])) if fur_ring.any() else .78
    # The baked AO shadow of the open eyeball is not closed-lid fur. Include
    # that connected pale/dark rim, while preserving separate brows and temple.
    cream=(img[...,0]>=img[...,1])&(img[...,0]-img[...,1]<.10)&(img[...,1]>=img[...,2])&(img[...,1]-img[...,2]<.18)
    # The open eyeball's AO shadow may be warm cream as well as neutral grey.
    # Fill that connected shadow on closure, retaining brows and pink blush.
    shade=((chroma<.14)|(cream&(lum<native_light-.025)))&(lum>.28)
    extra=hit&(np.hypot(xx,yy)<r*1.4)&shade&~protected
    if coat=='light':
        # Socket repair must not flood into cheek/blush or the muzzle projected
        # in front of it. Bound it to the actual painted eye plus a short AO band.
        ay,ax=np.where(aperture);margin=round(3*n/128);gy,gx=np.mgrid[:n,:n]
        extra&=(gx>=ax.min()-margin)&(gx<=ax.max()+margin)&(gy>=ay.min()-margin)&(gy<=ay.max()+margin) if coat=='light' else np.zeros((n,n),bool)
    # Remove the connected socket AO completely. The actual-aperture bbox
    # below bounds this flood, preserving the cheek and muzzle.
    for _ in range(round(18*n/128)):mask|=grow(mask)&extra
    repair=mask.copy()
    if coat=='dark':
        neutral=hit&(chroma<.14)&(lum>.25)&~protected
        for _ in range(3):repair|=grow(repair)&neutral
        mask|=repair
    correction=repair.astype(float);band=repair.copy()
    steps=round((3 if coat=='light' else 5)*n/128)
    for step in range(1,steps+1):
        expanded=grow(band);correction[expanded&~band]=.5+.5*math.cos(math.pi*step/steps);band=expanded
    for _ in range(steps):mask=grow(mask)
    alpha_protected=protected
    mask&=~alpha_protected
    if mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any():raise ValueError('Eye mask reaches picture edge')
    soft=mask.astype(float);ring=mask.copy()
    for value in (.75,.35):
        nxt=grow(ring)&~alpha_protected;soft[nxt&~ring]=value;ring=nxt
    # Cover the full source texel footprint, including bilinear neighbours.
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if not (soft[np.roll(aperture,(dy,dx),(0,1))]>.999).all():raise ValueError('Eye opening has translucent filter neighbours')
    radius=max(2,round(n/64));window=range(-radius,radius+1)
    blur=sum(np.roll(img,(dy,dx),(0,1)) for dy in window for dx in window)/(2*radius+1)**2
    low_lum=blur@np.array((.3,.59,.11));hp=(lum/np.maximum(low_lum,.025)-1)[...,None];hp=np.repeat(hp,3,axis=-1)
    def weave(known,seed,boundary=None):
        if known.sum()<20:raise ValueError('Not enough native fur donors')
        pins=known if boundary is None else boundary
        field=img.copy();field[~pins]=np.median(img[known],axis=0)
        for _ in range(n*3):
            avg=(np.roll(field,1,0)+np.roll(field,-1,0)+np.roll(field,1,1)+np.roll(field,-1,1))/4
            field=np.where(pins[...,None],img,avg)
        patches=[];tile=round(8*n/128)
        for size in (tile,round(4*n/128)):
            for y in range(0,n-size,2):
                for x in range(0,n-size,2):
                    if known[y:y+size,x:x+size].all():patches.append(hp[y:y+size,x:x+size].copy())
            if patches:tile=size;break
        if not patches:raise ValueError('No native fur grain '+str(eye))
        rng=np.random.default_rng(seed);acc=np.zeros((n+tile,n+tile,3));den=np.zeros((n+tile,n+tile,1));step=tile//2
        win=np.outer(np.hanning(tile+2)[1:-1],np.hanning(tile+2)[1:-1])[...,None]
        for y in range(0,n,step):
            for x in range(0,n,step):
                patch=patches[int(rng.integers(len(patches)))];acc[y:y+tile,x:x+tile]+=patch*win;den[y:y+tile,x:x+tile]+=win
        grain=(acc/np.maximum(den,1e-9))[:n,:n]
        # Measure real fur donors, excluding the coat/eye boundary pixels
        # rejected by the patch selector. Their high-pass shadow inflated
        # contrast and made the reconstructed hairs look like dark wedges.
        native=float(np.std(np.concatenate([p.ravel() for p in patches])));grain*=min(2.,native/max(float(np.std(grain)),1e-6))
        print('FUR_WEAVE',eye,'seed',seed,'donors',len(patches),'tile',tile,'grain',round(native,4),flush=True)
        return np.clip(field*np.maximum(.25,1+grain),0,1)
    if coat=='dark':
        known=hit&~ring&(lum>.025)&(lum<.25)&(chroma<.45)
        fill=weave(known,1700+eye)
        # Keep the complete dark eye fringe inpainted; its neutral grey
        # pixels are not native fur to restore at the RGB boundary.
        core=repair.copy()
        for _ in range(round(2*n/128)):core=grow(core)
        correction=core.astype(float);band=core.copy();fade=round(3*n/128)
        for step in range(1,fade+1):
            expanded=grow(band);correction[expanded&~band]=.5+.5*math.cos(math.pi*step/fade);band=expanded
        fill[native_cream]=img[native_cream]
    else:
        known=hit&~ring&(lum>native_light-.055)&(chroma>.12)
        # The complete connected AO repair is already excluded by ring. Pin
        # the remaining warm native fur, including its genuine dim folds,
        # so bright-only donors do not make a ridge at the inner corner.
        boundary=hit&~ring&(lum>.35)&(chroma>.12)&cream
        fill=weave(known,1700+eye,boundary)
    # Match the source exactly at the repair band's outer boundary. Applying
    # synthetic grain to known native pixels made a new bright/dark ridge.
    fill=fill*correction[...,None]+img*(1-correction[...,None])
    if DEBUG:np.savez_compressed(os.path.join(OUT,f'eye-fur-{eye}-{n}.npz'),source=img,hit=hit,aperture=aperture,native_cream=native_cream,protected=protected,fill=fill,alpha=soft)
    print('FUR_LID',eye,'opening',len(cells),'mask',int(mask.sum()),flush=True)
    fur_lid_fill.native_cream=native_cream.copy()
    return fill,soft,hull,aperture

def face_pieces(o, arm, J, Fc):
    """the lids: the head's own surface over each eye (a little in front of it), with its own small picture: the
    painted fur round the eye filled in over the eye, and a lash line ("◡" shut, "^" happy); the open mouth: a soft
    dark oval with a tongue, just under the nose, sunk into the face while shut"""
    me = o.data; im, px = tex_of(o); base_px=px.copy(); uvl = me.uv_layers.active.data
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); N = np.array([v.normal[:] for v in me.vertices])
    uv_helper=None
    if FIX.get('uv_fur_lids'):
        spec=importlib.util.spec_from_file_location('cow_uv_lids',os.path.join(HERE,'cow_uv_lids.py'));uv_helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(uv_helper)
    bvh = bvh_of(o); TP = FIX.get('lid_px_far', FIX.get('lid_px',128)) if FARLOD else FIX.get('lid_px',128)
    for i in (0, 1):
        c = np.array(Fc['eye%d' % i]); r = Fc['eye%d_r' % i]; R = r * FIX.get('lid_size', 2.4); Rx = R * FIX.get('lid_wide', 1.0)   # (lid_wide: an oval lid, wider than tall, over lashes that flick outwards)
        P = R * FIX.get('lid_pic', 1.0)   # (the picture's half size: bigger when the lid goes on the painted eye's own middle, lid_on_eye)
        tris = [t for t in me.loop_triangles if np.linalg.norm(V[list(t.vertices)].mean(0) - c) < R]
        if not tris: continue
        # the eye's own frame: out of the face (the patch's mean normal), sideways and up
        frame_tris = tris
        if FIX.get('lid_normal_radius'):
            core = [t for t in tris if np.linalg.norm(V[list(t.vertices)].mean(0) - c) < r * FIX['lid_normal_radius']]
            if core: frame_tris = core   # orient from the eyeball, not surrounding cheek/nose curvature
        vi_all = sorted({vi for t in frame_tris for vi in t.vertices}); nrm = N[vi_all].mean(0); nrm /= np.linalg.norm(nrm)
        side = np.cross((0, 0, 1.0), nrm); side /= np.linalg.norm(side); up = np.cross(nrm, side)
        if FIX.get('textured_fur_lids'):
            # Cow landmarks use the frontal X/Z frame. Sample that frame for
            # lids/probes rather than averaging the old eyeball bulge normals.
            nrm=np.array((0.,-1.,0.));side=np.array((1.,0.,0.));up=np.array((0.,0.,1.))
        ray_distance=float(np.max((V-c)@nrm))+.02 if FIX.get('textured_fur_lids') else R
        # the picture: the face seen straight on over the eye (rays along -normal), TP x TP texels over 2P x 2P
        img0 = np.zeros((TP, TP, 3)); Pp = np.full((TP, TP, 3), np.nan)
        for a in range(TP):
            for b in range(TP):
                x = (b + .5) / TP * 2 * P - P; y = (a + .5) / TP * 2 * P - P
                # Start in front of the entire head. A radius-length ray
                # started inside the protruding blaze and sampled rear skin.
                frm = c + side * x + up * y + nrm * ray_distance
                loc, nor, fi, _ = bvh.ray_cast(Vector(frm), Vector(-nrm))
                if loc is None: continue
                poly = me.polygons[fi]; vs = [me.vertices[k].co for k in poly.vertices[:3]]; uvs3 = [uvl[li].uv for li in poly.loop_indices[:3]]
                from mathutils.geometry import barycentric_transform
                u = barycentric_transform(loc, vs[0], vs[1], vs[2], Vector((*uvs3[0], 0)), Vector((*uvs3[1], 0)), Vector((*uvs3[2], 0)))
                img0[a, b] = sample(px, np.array([u.x, u.y])); Pp[a, b] = loc[:]
        yy, xx = (np.mgrid[0:TP, 0:TP] + .5) / TP * 2 * P - P
        # the whole painted eye (white, outline, iris, lashes): joined to its middle through texels unlike the fur round it
        rr = np.hypot(xx, yy); hit = ~np.isnan(Pp[..., 0])
        ring = (rr > r * 1.5) & (rr < r * 2.1) & hit   # (the colour just round the eye: Sparkle's face is a peach mask on a navy head)
        fur = np.median(img0[ring if ring.sum() > 20 else ((rr > P * .8) & (rr < P) & hit)], 0)
        odd = (np.linalg.norm(img0 - fur, axis=2) > FIX.get('eye_odd', .16)) & hit & (rr < R * FIX.get('eye_reach', .9))   # (the painted eye is looked for this far from its found middle)
        eye = np.zeros((TP, TP), bool); st = [(a, b) for a in range(TP) for b in range(TP) if rr[a, b] < r * .5 and hit[a, b]]
        for a, b in st: eye[a, b] = True
        while st:
            a, b = st.pop()
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u, v = a + da, b + db
                if 0 <= u < TP and 0 <= v < TP and odd[u, v] and not eye[u, v]: eye[u, v] = True; st.append((u, v))
        for _ in range(3): eye = eye | np.roll(eye, 1, 0) | np.roll(eye, -1, 0) | np.roll(eye, 1, 1) | np.roll(eye, -1, 1)   # (a little wider)
        inside = eye | (rr < r * FIX.get('lid_force_fill', 1.05)); known = ~inside & hit
        ys, xs = np.nonzero(eye); ew = (xx[eye].max() - xx[eye].min()) / 2 if eye.any() else r; ecx = xx[eye].mean() if eye.any() else 0; ecy = yy[eye].mean() if eye.any() else 0
        print('EYE', i, 'width', round(float(ew), 4), 'centre off', round(float(ecx), 4), round(float(ecy), 4), flush=True)
        gx, gy = (float(ecx), float(ecy)) if FIX.get('lid_on_eye') else (0., 0.)   # (the lid's middle)
        gy += r * FIX.get('lid_up', 0)   # (raised over lashes that flick upwards)
        if FIX.get('lid_out') and abs(gx) > 1e-6: gx += math.copysign(r * FIX['lid_out'], gx)   # (moved further out, over lashes that flick outwards: the painted eye's middle lies outwards of the eye found)
        if FIX.get('lash_dark'):   # (painted lashes apart from the eye, under the lid: anything darker than this is filled as fur too)
            Lm = img0 @ np.array([.3, .59, .11]); dark = (Lm < FIX['lash_dark']) & hit & ((((xx - gx) / Rx) ** 2 + ((yy - gy) / R) ** 2) < 1.15)
            if FIX.get('lash_spot'):   # (lash tips: small warm specks a little darker than the face round them (a 7x7 mean), not the navy hair (bluer), not a smooth blush; they run along the hair's edge where the picture is squeezed to a texel or two)
                mL = sum(np.roll(Lm, (d0, d1), (0, 1)) for d0 in range(-3, 4) for d1 in range(-3, 4)) / 49
                dark |= (Lm < mL - FIX['lash_spot']) & (img0[..., 2] - img0[..., 0] < .02) & hit & ((((xx - gx) / Rx) ** 2 + ((yy - gy) / R) ** 2) < 1.15)
            for _ in range(2): dark = dark | np.roll(dark, 1, 0) | np.roll(dark, -1, 0) | np.roll(dark, 1, 1) | np.roll(dark, -1, 1)
            inside = inside | dark; known = ~inside & hit
        fill = img0.copy(); fill[~known] = img0[known].mean(0) if known.any() else .5
        if DEBUG:   # (what the lid covers: the painted face, the eye found (red) and the lid's own edge (green))
            dbg = img0.copy(); dbg[eye] = dbg[eye] * .5 + np.array((.5, 0, 0)); el = np.abs(np.hypot((xx - gx) / Rx, (yy - gy) / R) - 1) < 2 * P / TP / R; dbg[el] = (0, 1, 0)
            dim = bpy.data.images.new(f'src{i}', TP, TP); dim.pixels[:] = np.concatenate([dbg, np.ones((TP, TP, 1))], 2).astype(np.float32).ravel(); dim.filepath_raw = os.path.join(OUT, f'{KIND}-lidsrc{i}.png'); dim.file_format = 'PNG'; dim.save()
        # (fill_near: only the fur like the colour round the eye feeds the fill, so a peach face under navy hair shuts
        # with a peach lid, not a grey one mixed from both; the hair itself is kept as painted)
        src = known & (np.linalg.norm(img0 - fur, axis=2) < FIX['fill_near']) if FIX.get('fill_near') else known
        if FIX.get('fill_near'): fill[~src] = fur
        if DEBUG: dbg[inside & hit] = dbg[inside & hit] * .6 + np.array((0, 0, .4)); dim.pixels[:] = np.concatenate([dbg, np.ones((TP, TP, 1))], 2).astype(np.float32).ravel(); dim.save()   # (blue: what is filled)
        for _ in range(TP * 2):   # (fill the eye from the fur round it: neighbours' average, the fur kept)
            avg = (np.roll(fill, 1, 0) + np.roll(fill, -1, 0) + np.roll(fill, 1, 1) + np.roll(fill, -1, 1)) / 4
            fill = np.where(src[..., None], img0, avg)
        fill = np.where(known[..., None], img0, fill)
        fur_mask=None
        if FIX.get('textured_fur_lids'):
            fill,fur_mask,eye_hull,eye_aperture=fur_lid_fill(img0,hit,xx,yy,r,i)
            three=lambda v:[round(float(v[0]),6),round(float(v[2]),6),round(float(-v[1]),6)]
            for key,value in (('C',three(c)),('S',three(side)),('U',three(up)),('N',three(nrm)),('H',[round(float(x),6) for p in eye_hull for x in p])):o[f'svEye{i}{key}']=value
            in_hull=hit.copy()
            for a,b in zip(eye_hull,eye_hull[1:]+eye_hull[:1]):in_hull&=((b[0]-a[0])*(yy-a[1])-(b[1]-a[1])*(xx-a[0]))>=-1e-8
            # The socket is not a quadratic surface. Preserve its measured front
            # depth interval; the actual artwork hull limits the probe in X/Z.
            depths=(Pp[in_hull]-c)@nrm
            interval=[float(depths.min())-.002,float(depths.max())+.002]
            print('APERTURE_DEPTH',i,'vertices',len(eye_hull),'interval',interval,flush=True)
            if len(eye_hull)>64 or interval[1]-interval[0]>.15:raise ValueError('Eye aperture front surface is not trustworthy')
            o[f'svEye{i}D']=[round(x,6) for x in interval]
            # Exact non-convex opening excludes connected native cream hairs
            # inside the symmetric hull. Those hairs are not sclera to occlude.
            changes=np.diff(np.r_[False,eye_aperture.ravel(),False].astype(np.int8))
            starts=np.flatnonzero(changes==1);ends=np.flatnonzero(changes==-1)
            o[f'svEye{i}M']=[TP]+[int(value) for start,end in zip(starts,ends) for value in (start,end-start)]
            o[f'svEye{i}P']=round(P,6)

        uv_data=None
        if uv_helper is not None:
            uv_data=uv_helper.prepare(o,px,c,r,FIX['lid_coat'][i])
            if FIX.get('separate_eye_sources'):
                # Quilt in physical head space, then bake back to native UVs.
                # Quilting directly in the old eyeball UV island stretched
                # the grain into a smooth/radial oval after sculpting.
                changed=np.max(np.abs(uv_data['fill']-uv_data['source']),axis=-1)>1e-7
                paint=changed&uv_data['valid'];positions=uv_data['world'][paint]
                coordinates=np.column_stack(((positions-c)@side,(positions-c)@up))/(2*P)+.5
                physical_fill=uv_data['fill'].copy()
                physical_fill[paint]=sample(fill,coordinates)
                if i==0:
                    # Match the amplitude of the real UV donor fur, preserving
                    # the physical weave direction instead of the eyeball UV fan.
                    from scipy.ndimage import uniform_filter, binary_erosion
                    core=uv_data['opening']&binary_erosion(uv_data['valid'],iterations=2)
                    smooth=uniform_filter(physical_fill,size=(3,3,1),mode='nearest')
                    native_smooth=uniform_filter(uv_data['fill'],size=(3,3,1),mode='nearest')
                    luma=np.array((.2126,.7152,.0722))
                    measured=np.quantile(np.abs((physical_fill-smooth)@luma)[core],.75)
                    target_grain=np.quantile(np.abs((uv_data['fill']-native_smooth)@luma)[core],.75)
                    gain=float(np.clip(target_grain/max(measured,1e-6),1,4))
                    physical_fill=np.clip(smooth+(physical_fill-smooth)*gain,0,1)
                    print('NATIVE_FUR_GRAIN',i,'gain',gain,'physical',measured,'native',target_grain,flush=True)
                weight=uv_data['repairWeight'][...,None]
                uv_data['fill']=physical_fill*weight+uv_data['source']*(1-weight)
                uv_data['original_front']=img0.copy();uv_data['front_aperture']=eye_aperture.copy();uv_data['front_radius']=P;uv_data['front_center']=c.copy()
                cow_open_eye_source(o,arm,uv_data,i,px)
                x0,y0=uv_data['origin'];n=uv_data['size'];target=base_px[y0:y0+n,x0:x0+n]
                changed=np.max(np.abs(uv_data['fill']-uv_data['source']),axis=-1)>1e-7
                target[changed]=uv_data['fill'][changed]

            o[f'svEye{i}UV']=uv_data['eyeUV'];o[f'svEye{i}K']=uv_data['pigmentUV'];o[f'svEye{i}F']=uv_data['nativeUV']
            b=uv_data['bounds'];lo=np.array((b[0],b[2],-b[4]));hi=np.array((b[3],b[5],-b[1]));o[f'svEye{i}B']=[round(float(x),6)for x in np.r_[lo,hi]]
            print('EYE_UV',i,'size',uv_data['size'],'opening',int(uv_data['opening'].sum()),'origin',uv_data['origin'],flush=True)
            if DEBUG:np.savez_compressed(os.path.join(OUT,f'eye-uv-{i}-{len(px)}.npz'),**{k:uv_data[k]for k in ('fill','alpha','world','opening','source','valid')})
            uv_data['native_fur_fill']=uv_data['fill'].copy()
            uv_data['frontal_fill']=fill.copy()
            uv_data['frontal_source']=img0.copy()
            uv_data['frontal_native_cream']=fur_lid_fill.native_cream.copy()
            if not FIX.get('mesh_lash'):uv_data=uv_helper.supersample(uv_data,2)
            else:uv_data['share_fur']=True

        lash = np.array(FIX.get('lash', (.22, .14, .1)))
        if FIX.get('textured_fur_lids'):
            lash = np.array((.025,.018,.012))
            ew=r*.78; ecx=ecy=0.

        for kind, curve in (('shut', lambda u: -.1 * r + .3 * r * (u / ew) ** 2), ('joy', lambda u: .1 * r - .45 * r * (u / ew) ** 2)):
            img = fill.copy()
            if os.environ.get("LID_DEBUG"): img[:] = (1, 0, 1)   # (debug: the lid painted magenta, to see what it covers in the game)
            px_ = 2 * P / TP; dl = np.abs((yy - ecy) - curve(xx - ecx)); de = np.abs(xx - ecx) - ew * .85
            a_ = np.clip((r * .09 - dl) / px_ + .5, 0, 1) * np.clip(-de / px_ + .5, 0, 1)   # (across the whole eye, at its middle; soft edges a texel wide, not stair steps)
            if FIX.get('textured_fur_lids'):
                # A tapered, softly filtered hair stroke, not a flat ribbon.
                u=np.abs((xx-ecx)/(ew*.85));half_width=r*.06*np.sqrt(np.maximum(0,1-u*u))
                a_=np.clip((half_width-dl)/(px_*1.5)+.5,0,1)*(u<1)
                grain=np.clip((fill@np.array((.3,.59,.11)))/max(float(np.median(fill[eye_aperture])),.02),.78,1.22)
                stroke_rgb=lash[None,None,:]*grain[...,None]
                if FIX['lid_coat'][i]=='dark':
                    taper=np.sqrt(np.maximum(0,1-u*u))
                    highlight=np.clip((r*.025*taper-np.abs((yy-ecy)-curve(xx-ecx)-r*.055*taper))/(px_*1.5)+.5,0,1)*(u<1)
                    highlight*=.55
                    img=img*(1-highlight[...,None])+np.array((.40,.38,.35))*grain[...,None]*highlight[...,None]
            else:stroke_rgb=lash
            img = img * (1 - a_[..., None]) + stroke_rgb * a_[..., None]
            if uv_data is not None:
                img=uv_data['fill'] if FIX.get('mesh_lash') else uv_helper.expression(uv_data,c,r,kind,FIX['lid_coat'][i]);fur_mask=uv_data['alpha']
            name = f'meshy-{KIND}-{kind}{i}'
            alpha = np.ones((len(img),len(img),1))
            if FIX.get('lid_feather') and uv_data is None:
                mask_r = r * FIX.get('lid_fill_radius', R / r)
                alpha = np.clip((.98 - np.hypot((xx-gx)/mask_r, (yy-gy)/(mask_r*1.1))) / FIX['lid_feather'], 0, 1)[...,None]
            if uv_data is None:
                pim = bpy.data.images.new(name, len(img), len(img), alpha=True); pim.pixels[:] = np.concatenate([img, alpha], 2).astype(np.float32).ravel()
                pim.pack()
                if DEBUG: pim.filepath_raw = os.path.join(OUT, name + '.png'); pim.file_format = 'PNG'; pim.save()
            if FIX.get('surface_lids'):
                lid=surface_lid(o, arm, name, c, side, up, img, P, i, f'{kind}{i}', fur_mask, uv_data)
                if FIX.get('textured_fur_lids'):
                    stroke=[];stroke_band=[];stroke_widths=[]
                    stroke_bvh=bvh
                    if FIX.get('closed_eye_curvature'):
                        closed_vertices,_=closed_eye_shape(o,c)
                        stroke_bvh=BVHTree.FromPolygons([Vector(v)for v in closed_vertices],[list(p.vertices)for p in me.polygons],all_triangles=False)
                    lash_offset=FIX['surface_lid_forward']
                    if FIX.get('mesh_lash'):
                        stroke_bvh=bvh_of(o)if FIX.get('separate_eye_sources')else BVHTree.FromPolygons([v.co for v in lid.data.vertices],[list(p.vertices)for p in lid.data.polygons],all_triangles=False);lash_offset=.00025
                    us=np.linspace(-ew*.85,ew*.85,30);half_width=r*.09+px_*.75
                    for j,u in enumerate(us):
                        frm=c+side*(u+ecx)+up*(ecy+curve(u))+nrm*(1.5 if FIX.get('closed_native_surface') else ray_distance)
                        loc,normal,_,_=stroke_bvh.ray_cast(Vector(frm),Vector(-nrm))
                        if loc is None:raise ValueError('Lash centre misses face')
                        stroke.extend(three(np.array(loc[:])+np.array(normal[:])*lash_offset))
                        edge_u=u+(-px_*.5 if j==0 else px_*.5 if j==len(us)-1 else 0)
                        local_width=r*.09*math.sqrt(max(0,1-(u/(ew*.85))**2))+px_*.75
                        stroke_widths.append(round(local_width,6))
                        for sign in (-1,1):
                            frm=c+side*(edge_u+ecx)+up*(ecy+curve(edge_u)+sign*local_width)+nrm*(1.5 if FIX.get('closed_native_surface') else ray_distance)
                            loc,normal,_,_=stroke_bvh.ray_cast(Vector(frm),Vector(-nrm))
                            if loc is None:raise ValueError(f'Lash band misses {kind}{i}, u={edge_u:.5f}, width={local_width:.5f}, sign={sign}')
                            stroke_band.extend(three(np.array(loc[:])+np.array(normal[:])*lash_offset))
                    lid['svLash']=stroke;lid['svLashBand']=stroke_band;lid['svLashWidths']=stroke_widths;lid['svLashBone']=f'{kind}{i}';lid['svLashWidth']=round(half_width,6);lid['svEyeIndex']=i
                    if FIX.get('mesh_lash'):
                        ink=cow_mesh_lash(lid,arm,uv_data,c,r,kind,i,curve,o if FIX.get('separate_eye_sources')else None)
                        if FIX.get('separate_eye_sources'):
                            for key,value in lid.items():ink[key]=value
                            bpy.data.objects.remove(lid,do_unlink=True)

                continue
            # the piece: a fine grid laid on the head's surface over the eye (rays along -normal), a little in front, its
            # picture straight on; no gaps (the head's own triangles, copied, showed the eye through cracks at their edges)
            bm = bmesh.new(); uvL = bm.loops.layers.uv.new('UVMap'); GN = FIX.get('lid_grid', 28) if not FARLOD else FIX.get('lid_grid_far', 20); grid = {}
            lift = FIX.get('lid_lift', .003); hits = {}
            for a in range(GN + 1):
                for b in range(GN + 1):
                    x = gx + (b / GN * 2 - 1) * Rx; y = gy + (a / GN * 2 - 1) * R
                    if math.hypot((x - gx) / Rx, (y - gy) / R) > 1.02: continue
                    loc, nor, _, dist = bvh.ray_cast(Vector(c + side * x + up * y + nrm * R), Vector(-nrm))
                    if loc is not None: hits[a, b] = (x, y, loc, nor, dist)
            if FIX.get('lid_spike'):   # (a point much nearer than the face round it lies on something sticking out (an antenna): left out, so the lid does not ride on it)
                for (a, b), h in list(hits.items()):
                    nb = [hits[a + i, b + j][4] for i in range(-3, 4) for j in range(-3, 4) if (a + i, b + j) in hits]
                    if h[4] < float(np.median(nb)) - FIX['lid_spike']: del hits[a, b]
            for (a, b), (x, y, loc, nor, _) in hits.items():
                if True:
                    k = 1 - smooth01((math.hypot((x - gx) / Rx, (y - gy) / R) - .82) / .18)   # (down to the surface at its rim)
                    off = (Vector(nrm) * (lift * k + .0004)) if not FIX.get("lid_rim") else (Vector(nrm) * lift * k + nor.normalized() * FIX["lid_rim"])   # (lid_rim: the rim held off the surface along the surface's own normal: where the head turns away the lid's flat squares dipped under it and its painted lashes showed through)
                    grid[a, b] = bm.verts.new(loc + off)
            for a in range(GN):
                for b in range(GN):
                    q = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]
                    if not all(k in grid for k in q): continue
                    f = bm.faces.new([grid[k] for k in q])
                    for lp, (ga, gb) in zip(f.loops, q): lp[uvL].uv = ((gx + (gb / GN * 2 - 1) * Rx + P) / (2 * P), (gy + (ga / GN * 2 - 1) * R + P) / (2 * P))
            pm = bpy.data.meshes.new(name); bm.to_mesh(pm); bm.free()
            po = bpy.data.objects.new(name, pm); bpy.context.collection.objects.link(po)
            mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = pim
            nt.links.new(tn.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); pm.materials.append(mat)
            if FIX.get('lid_feather'):
                nt.links.new(tn.outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])
                mat.surface_render_method = 'DITHERED'
            g = po.vertex_groups.new(name=f'{kind}{i}'); g.add(list(range(len(pm.vertices))), 1.0, 'REPLACE')
            po.parent = arm; md = po.modifiers.new('rig', 'ARMATURE'); md.object = arm
    if FIX.get('separate_eye_sources'):
        # Keep every native head vertex fixed to its original head/neck blend.
        head=o.vertex_groups['head'];retracts=[o.vertex_groups[f'retract{i}']for i in (0,1)]
        for v in me.vertices:
            weights={g.group:g.weight for g in v.groups};total=weights.get(head.index,0.)+sum(weights.get(g.index,0.)for g in retracts)
            if total:head.add([v.index],total,'REPLACE')
            for g in retracts:g.add([v.index],0.,'REPLACE')
        cow_finish_fur_head(o,arm,Fc)
        im.pixels[:]=np.concatenate((base_px,np.ones((*base_px.shape[:2],1))),axis=-1).astype(np.float32).ravel()
        final_cow_body_texture(o,quality=85);o['svEyeSourceMode']='separate-original-eyes'
    # the open mouth (owner, 11 Nov 2026: "có thử khi há miệng chưa"): a piece laid on the muzzle's own surface, as the
    # lids are, with its own picture: the fur there as painted and an open mouth (dark red, a pink tongue below) in it.
    # Grown from its middle by the jaw bone. (A round piece set into the face stuck out of both cheeks from below.)
    nr = Fc['nose_r']
    if 'mouth' in Fc:
        c = np.array(Fc['mouth']); nrm = np.array(Fc['mouth_n']); nrm = nrm / np.linalg.norm(nrm)
        side = np.cross((0, 0, 1.0), nrm); side /= np.linalg.norm(side); up = np.cross(nrm, side)
        Wm = nr * FIX.get('mouth_w', 1.1); R = Wm * FIX.get('mouth_patch', 1.2); TP = FIX.get('mouth_px', 96); GN = FIX.get('mouth_grid', 18) if not FARLOD else 12   # (a small piece: a wide one reached where the face turns away and showed as a pale square; its own picture size and grid, not the lids')
        if KIND=='cow':GN=32 if not FARLOD else 24
        mouth_ray_distance=float(np.max((V-c)@nrm))+.02 if KIND=='cow' else R
        img = np.zeros((TP, TP, 3)); hit = np.zeros((TP, TP), bool)
        from mathutils.geometry import barycentric_transform
        for a in range(TP):
            for b in range(TP):
                x = (b + .5) / TP * 2 * R - R; y = (a + .5) / TP * 2 * R - R
                loc, nor_, fi, _ = bvh.ray_cast(Vector(c + side * x + up * y + nrm * mouth_ray_distance), Vector(-nrm))
                if loc is None: continue
                poly = me.polygons[fi]; vs = [me.vertices[k].co for k in poly.vertices[:3]]; uvs3 = [uvl[li].uv for li in poly.loop_indices[:3]]
                u = barycentric_transform(loc, vs[0], vs[1], vs[2], Vector((*uvs3[0], 0)), Vector((*uvs3[1], 0)), Vector((*uvs3[2], 0)))
                img[a, b] = sample(px, np.array([u.x, u.y])); hit[a, b] = True
        if hit.any(): img[~hit] = img[hit].mean(0)
        yy, xx = (np.mgrid[0:TP, 0:TP] + .5) / TP * 2 * R - R
        rx, ry = Wm * .85, Wm * .55; e = (xx / rx) ** 2 + (yy / ry) ** 2
        inside = np.clip((1 - e) / .12, 0, 1)[..., None]   # (a soft edge, two or three texels)
        mouth = np.where(((yy < -ry * .15) & ((xx / (rx * .7)) ** 2 + ((yy + ry * .55) / (ry * .55)) ** 2 < 1))[..., None], np.array((.95, .45, .5)), np.array((.22, .05, .07)))
        img = img * (1 - inside) + mouth * inside
        name = f'meshy-{KIND}-mouth'
        mouth_alpha=inside if KIND=='cow' else np.ones((TP,TP,1))
        pim = bpy.data.images.new(name, TP, TP, alpha=True); pim.pixels[:] = np.concatenate([img, mouth_alpha], 2).astype(np.float32).ravel(); pim.pack()
        if DEBUG: pim.filepath_raw = os.path.join(OUT, name + '.png'); pim.file_format = 'PNG'; pim.save()
        bm = bmesh.new(); uvL = bm.loops.layers.uv.new('UVMap'); grid = {}; lift = FIX.get('mouth_lift', .0025)
        for a in range(GN + 1):
            for b in range(GN + 1):
                x = b / GN * 2 * R - R; y = a / GN * 2 * R - R
                if math.hypot(x, y) > R * 1.02: continue
                loc, nor_, _, _ = bvh.ray_cast(Vector(c + side * x + up * y + nrm * mouth_ray_distance), Vector(-nrm))
                if loc is None: continue
                k = 1 - smooth01((math.hypot(x, y) / R - .82) / .18)
                grid[a, b] = bm.verts.new(loc + Vector(nrm) * (lift * k + (.00005 if KIND=='cow' else .0004)))
        for a in range(GN):
            for b in range(GN):
                q = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]
                if not all(k in grid for k in q): continue
                if KIND=='cow':
                    # Keep every cell intersecting the ink (including filtering
                    # margin), discard unused skin around it before export.
                    x0=b/GN*2*R-R;x1=(b+1)/GN*2*R-R;y0=a/GN*2*R-R;y1=(a+1)/GN*2*R-R
                    u=np.clip(0,x0,x1);v=np.clip(0,y0,y1)
                    if (u/rx)**2+(v/ry)**2>1.1:continue
                f = bm.faces.new([grid[k] for k in q])
                for lp, (ga, gb) in zip(f.loops, q): lp[uvL].uv = (gb / GN, ga / GN)
        if KIND=='cow':bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        pm = bpy.data.meshes.new(name); bm.to_mesh(pm); bm.free()
        po = bpy.data.objects.new(name, pm); bpy.context.collection.objects.link(po)
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = pim
        nt.links.new(tn.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); pm.materials.append(mat)
        if KIND=='cow':
            nt.links.new(tn.outputs['Alpha'],nt.nodes['Principled BSDF'].inputs['Alpha']);mat.surface_render_method='DITHERED'
        g = po.vertex_groups.new(name='jaw'); g.add(list(range(len(pm.vertices))), 1.0, 'REPLACE')
        po.parent = arm; md = po.modifiers.new('rig', 'ARMATURE'); md.object = arm

F = {}
o = load(NEAR)
J, M = comp_joints(o) if COMP else joints(o)
# (animals-fit, 10 Dec 2026: "no_face" leaves Meshy's painted face as it is, with no lid or mouth pieces: a bird's eyes are
# on the sides of its head, where the front-view finder cannot see them, and the face-UV tool (tools/meshy/faceuv) makes
# the moods later. The face bones still exist (at the head), so every clip plays.)
NO_FACE = bool(FIX.get('no_face'))
if NO_FACE:
    # (what the face-UV tool needs, written beside the models: where the painted eyes are (the finder's own guess, or the
    # json's face_hints), in Blender's frame of the fitted model (x right, -y forward, z up, metres), and the head joint)
    hp = np.array(J['head']); Fc = {'eye0': hp, 'eye1': hp, 'nose': hp, 'nose_r': .01}; found = None
    try: found = find_face(o, J, M)
    except Exception as e: print('FACE_NOT_FOUND', repr(e), flush=True)
    face_out = {'head': list(map(float, hp)), 'found': bool(found and 'eye1' in found)}
    if found: face_out.update({k: (np.round(v, 4).tolist() if hasattr(v, '__len__') else round(float(v), 4)) for k, v in found.items()})
    json.dump(face_out, open(os.path.join(OUT, KIND + '-face.json'), 'w'), indent=1)
else: Fc = find_face(o, J, M)
print('FACE', json.dumps({k: (np.round(v, 3).tolist() if hasattr(v, '__len__') else round(v, 4)) for k, v in Fc.items()}), flush=True)
for i in (0, 1):
    J['shut%d' % i] = J['joy%d' % i] = tuple(Fc['eye%d' % i])
    if FIX.get('eye_retract'): J['retract%d' % i] = tuple(Fc['eye%d' % i])
if 'mouth' in Fc: J['jaw'] = tuple(Fc['mouth'])
print('JOINTS', json.dumps({k: [round(x, 3) for x in v] for k, v in J.items()}), json.dumps({k: (np.round(v, 3).tolist() if hasattr(v, '__len__') else round(float(v), 3)) for k, v in M.items()}), flush=True)
if DEBUG: debug_picture(o, J, os.path.join(OUT, KIND + '-joints.png'))
make(NEAR, J, M, os.path.join(OUT, f'creature-{KIND}-hd.glb'), FIX.get('tex_near', 1024))
if DEBUG: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, KIND + '-hd.blend'))
FARLOD = True   # (the far model: coarser lid pieces)
make(FAR, J, M, os.path.join(OUT, f'creature-{KIND}.glb'), FIX.get('tex_far', 512))
