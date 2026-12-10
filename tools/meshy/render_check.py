# (animals-fit, 10 Dec 2026) Render raw Meshy animals for the look check: each model from the front, its left side, the
# back and three-quarters (orthographic, textured, flat studio light, 512 px), to compare with the reference sheet.
#   blender -b -P tools/meshy/render_check.py -- <out dir> <glb> [<glb> ...]
# Writes <out dir>/<glb name>-{front,left,back,tq}.png and prints STAT lines (box size).
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
OUT, SRCS = a[0], a[1:]
os.makedirs(OUT, exist_ok=True)
for src in SRCS:
    name = os.path.splitext(os.path.basename(src))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    sc = bpy.context.scene
    ms = [o for o in sc.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size, c = hi - lo, (lo + hi) / 2
    print('STAT', name, 'box', tuple(round(v, 3) for v in size))
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_backface_culling = False
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = max(size) * 1.1
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    # glTF +z (the model's front) is Blender's -y; its left side is Blender's +x
    for view, ang, el in (('front', 0, 0), ('left', 90, 0), ('back', 180, 0), ('tq', -40, 15)):
        r = math.radians(ang); e = math.radians(el)
        co.location = (c.x + 10 * math.sin(r) * math.cos(e), c.y - 10 * math.cos(r) * math.cos(e), c.z + 10 * math.sin(e))
        co.rotation_euler = (math.radians(90) - e, 0, r)
        sc.render.filepath = os.path.join(OUT, '%s-%s.png' % (name, view)); bpy.ops.render.render(write_still=True)
print('STAT done')
