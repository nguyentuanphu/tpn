# An unpacked GLB from a fitted animal's saved .blend, for an animal whose only GLBs are packed (gltfpack refuses its own
# output, and the face-UV tools read plain GLBs): exported with fit_animal.py's own settings (all clips, skins, extras).
#   blender -b <fitted.blend> --python tools/meshy/faceuv/blend2glb.py [-- <out.glb>]   (default: <blend>.raw.glb beside it;
#   through heavy.ps1 PowerShell drops the '--', so leave the out path off there)
import bpy, sys, os
out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.splitext(bpy.data.filepath)[0] + '.raw.glb'
for o in bpy.data.objects:
    if o.type == 'ARMATURE' and o.pose:
        for pb in o.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_lights=False,
                          export_cameras=False, export_apply=False, export_extras=True, export_skins=True, export_morph=False, use_selection=False,
                          export_image_format='AUTO', export_jpeg_quality=90, export_force_sampling=True, export_frame_step=2)
print('WROTE', out, flush=True)
