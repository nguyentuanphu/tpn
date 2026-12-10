# (10 Dec 2026) What a fitted villager GLB carries, read from its JSON chunk (no Blender): file size, meshes and triangles,
# materials with their extras (eye_boxes, eye_ovals, eye_skin, skin_ref, own_face ...), mood pieces, bones, pictures.
#   python tools/meshy/glb_facts.py models/villager-r045.glb [more.glb ...]
# Prints one JSON line per file; compare a new regional person with r045 (the face-UV tool needs the same extras).
import json, struct, sys, os
for f in sys.argv[1:]:
    b = open(f, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n])
    acc = j.get('accessors', []); tris = 0
    for m in j.get('meshes', []):
        for p in m['primitives']:
            if 'indices' in p: tris += acc[p['indices']]['count'] // 3
    mats = j.get('materials', [])
    ext = {m.get('name', '?'): sorted((m.get('extras') or {}).keys()) for m in mats if m.get('extras')}
    out = {'file': os.path.basename(f), 'kb': len(b) // 1024, 'meshes': len(j.get('meshes', [])), 'tris': tris,
           'materials': [m.get('name') for m in mats], 'extras': ext,
           'bones': sum(len(s['joints']) for s in j.get('skins', [])), 'images': len(j.get('images', [])),
           'mood_pieces': sorted({m.get('name') for m in mats if str(m.get('name', '')).startswith('face-')})}
    print(json.dumps(out))
