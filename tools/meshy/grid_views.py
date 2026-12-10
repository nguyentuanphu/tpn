# (animals-fit, 10 Dec 2026) Front and side views of a raw Meshy animal placed exactly as fit_animal.py places it
# (head to -y, scaled to the joints file's height or the spec box, centred on the code shape's box), for reading
# joints by hand (upright animals: joey, bear, penguin, kangaroo, quokka).
#   blender -b -P tools/meshy/grid_views.py -- <kind> <raw glb> <out dir>
# Writes <kind>-front.png (camera at -y, facing the animal: picture right is +x) and
# <kind>-side.png (camera at +x looking -x: picture right is +y, the tail's side) plus <kind>-map.json
# (pixel <-> metre) for grid_draw.py, which draws a 5 cm grid with labels.
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]
KIND, SRC, OUT = a[0], a[1], a[2]
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, '..', 'blender', 'creatures-spec.json'), encoding='utf-8'))
JP = os.path.join(HERE, 'animal_joints', KIND + '.json')
FIX = json.load(open(JP, encoding='utf-8')) if os.path.exists(JP) else {}
BASE = FIX.get('base', KIND)
COMP = BASE in SPEC['companions']
A = SPEC['companions'][BASE] if COMP else SPEC['animals'][BASE]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in ms:
    o.data.transform(o.matrix_world); o.matrix_world = Matrix()
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
o = ms[0]
if len(ms) > 1:
    bpy.ops.object.select_all(action='DESELECT')
    for m in ms: m.select_set(True)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
V = np.array([v.co[:] for v in o.data.vertices]); H = V[:, 2].max() - V[:, 2].min()
top = V[V[:, 2] > V[:, 2].min() + H * .75]
if top[:, 1].mean() > (V[:, 1].min() + V[:, 1].max()) / 2: o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
if FIX.get('flip'): o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
V = np.array([v.co[:] for v in o.data.vertices])
want = FIX.get('height', A['box']['max'][1] - (A['box']['min'][1] if COMP else 0))
k = want / (V[:, 2].max() - V[:, 2].min())
c = Vector(((V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()))
bx = A['box']; at = Vector(((bx['min'][0] + bx['max'][0]) / 2, -(bx['min'][2] + bx['max'][2]) / 2, 0))
if COMP:
    c.z = (V[:, 2].min() + V[:, 2].max()) / 2; at.z = (bx['min'][1] + bx['max'][1]) / 2 + FIX.get('lift', 0)
o.data.transform(Matrix.Translation(at) @ Matrix.Scale(k, 4) @ Matrix.Translation(-c))
if FIX.get('shift'): o.data.transform(Matrix.Translation(Vector(FIX['shift'])))
V = np.array([v.co[:] for v in o.data.vertices]); lo, hi = V.min(0), V.max(0)
print('STAT box', lo.round(3).tolist(), hi.round(3).tolist())
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.view_settings.view_transform = 'Standard'
R = 900; sc.render.resolution_x = sc.render.resolution_y = R
span = float(max(hi - lo)) * 1.1; mid = (lo + hi) / 2
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = span
maps = {}
for name, loc, rot, ax in (('front', (mid[0], lo[1] - 3, mid[2]), (math.pi / 2, 0, 0), (0, 2)),
                           ('side', (hi[0] + 3, mid[1], mid[2]), (math.pi / 2, 0, math.pi / 2), (1, 2))):
    cam.location = loc; cam.rotation_euler = rot
    sc.render.filepath = os.path.join(OUT, f'{KIND}-{name}.png'); bpy.ops.render.render(write_still=True)
    # picture x grows with world x (front) or world y (side); picture y grows down with -z
    maps[name] = dict(axis=['xyz'[ax[0]], 'z'], c=[float(mid[ax[0]]), float(mid[2])], ppm=R / span, R=R)
json.dump(dict(kind=KIND, box=[lo.tolist(), hi.tolist()], views=maps), open(os.path.join(OUT, f'{KIND}-map.json'), 'w'))
print('STAT done', OUT)
