# (10 Dec 2026, regional batch of 28 Nov) Check one regional person's four raw Meshy files before fitting:
#   blender -b -P tools/meshy/regional_raw_check.py -- <meshy root> <id> <out dir>
# For raw-models/B/<id>.glb, remesh/<id>.glb, remesh/<id>-9000.glb and rigged/<id>.glb: does it open, triangles, pictures
# (size), armature bones, height. Writes <out>/<id>-raw.json and renders (400x600, the same framing as render_views.py)
# the model front / left side (nose to the picture's left, as the sheet's left-side view) / back and the front of the
# three others, for regional_raw_sheet.py to set beside the ChatGPT views.
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
ROOT, ID, OUT = a[0], a[1], a[2]
os.makedirs(OUT, exist_ok=True)
FILES = {'model': f'B/{ID}.glb', 'remesh30k': f'remesh/{ID}.glb', 'remesh9k': f'remesh/{ID}-9000.glb', 'rigged': f'rigged/{ID}.glb'}
VIEWS = {'model': (('front', 0), ('side', 90), ('back', 180)), 'remesh30k': (('front', 0),), 'remesh9k': (('front', 0),), 'rigged': (('front', 0),)}
rep = {'id': ID, 'files': {}}

def scene_setup(sc, size, center):
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 400, 600
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.93, 0.91, 0.88, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    for rot, en in (((math.radians(50), 0, math.radians(30)), 3.0), ((math.radians(60), 0, math.radians(200)), 1.5)):
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = en; lo_ = bpy.data.objects.new('sun', l); lo_.rotation_euler = rot; sc.collection.objects.link(lo_)
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = max(size.z, size.x * 600 / 400) * 1.08
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    return co

for key, rel in FILES.items():
    src = os.path.join(ROOT, 'raw-models', rel); r = {'path': src}
    rep['files'][key] = r
    if not os.path.exists(src): r['error'] = 'missing'; continue
    r['kb'] = os.path.getsize(src) // 1024
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.import_scene.gltf(filepath=src)
    except Exception as e: r['error'] = f'import failed: {e}'; continue
    sc = bpy.context.scene
    meshes = [o for o in sc.objects if o.type == 'MESH']
    arms = [o for o in sc.objects if o.type == 'ARMATURE']
    r['meshes'] = len(meshes)
    r['tris'] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    r['uv'] = all(len(o.data.uv_layers) > 0 for o in meshes)
    r['images'] = [[im.name, im.size[0], im.size[1]] for im in bpy.data.images if im.size[0] > 0]
    r['bones'] = sum(len(o.data.bones) for o in arms)
    r['bone_names'] = [b.name for o in arms for b in o.data.bones]
    r['skinned'] = any(any(m.type == 'ARMATURE' for m in o.modifiers) for o in meshes)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not pts: r['error'] = 'no mesh'; continue
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size, center = hi - lo, (lo + hi) / 2
    r['size'] = [round(v, 3) for v in size]
    co = scene_setup(sc, size, center)
    for name, ang in VIEWS[key]:
        co.location = (center.x + 10 * math.sin(math.radians(ang)), center.y - 10 * math.cos(math.radians(ang)), center.z)
        co.rotation_euler = (math.radians(90), 0, math.radians(ang))
        sc.render.filepath = os.path.join(OUT, f'{ID}-{key}-{name}.png'); bpy.ops.render.render(write_still=True)
    print('RAW', ID, key, r['tris'], 'tris', len(r['images']), 'images', r['bones'], 'bones', r['size'])
json.dump(rep, open(os.path.join(OUT, f'{ID}-raw.json'), 'w'), indent=1)
print('RAW done', ID)
