"""Step 1 of 3: take the skeleton and the male body (both CC0) out of the Human Base Meshes bundle.

Run:  python export_meshes.py <human_base_meshes_bundle.blend> raw.npz
Every mesh becomes two arrays: '<name>|v' (vertices in metres, x centred on the figure, front at
small y) and '<name>|t' (triangles). Names of the body and its eyes start with BODY.
"""
import sys
import bpy
import numpy as np

SKELETON, BODY = 'Skeleton - Realistic', 'Body Male - Realistic'
CENTRE = {SKELETON: -7.4105, BODY: -2.2645}  # where the two figures stand in the file

bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
meshes = [(c, o) for c in (SKELETON, BODY) for o in bpy.data.collections[c].all_objects if o.type == 'MESH']
for _, o in meshes:
    for m in o.modifiers:
        if m.type == 'SUBSURF':
            m.levels = 1 if len(o.data.vertices) > 5000 else 2
        elif m.type == 'MULTIRES':
            m.levels = m.total_levels
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()

out = {}
for collection, o in meshes:
    evaluated = o.evaluated_get(graph)
    me = evaluated.to_mesh()
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    world = np.array(o.matrix_world)
    v = v.reshape(-1, 3).astype(float) @ world[:3, :3].T + world[:3, 3] - [CENTRE[collection], 0, 0]
    evaluated.to_mesh_clear()
    name = o.name.replace('GEO-skeletion.', '') if collection == SKELETON else 'BODY_' + o.name
    out[name + '|v'], out[name + '|t'] = v, t.reshape(-1, 3)
np.savez(sys.argv[2], **out)
print(len(out) // 2, 'meshes')
