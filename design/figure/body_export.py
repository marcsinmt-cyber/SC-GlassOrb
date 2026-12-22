"""Step 1 of 5: export the CC0 body as arrays (body.npz) and print landmarks for placing the parts.

Run:  python body_export.py <human_base_meshes_bundle.blend> body.npz
"""
import sys, bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(sys.argv[1], link=False) as (s, d):
    d.objects = ['GEO-body_male_realistic']
b = d.objects[0]; bpy.context.scene.collection.objects.link(b); b.location = (0, 0, 0)
m = b.modifiers['Multires']; m.levels = 2; m.render_levels = 2
bpy.context.view_layer.update()
me = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get()))
me.calc_loop_triangles()
v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
np.savez(sys.argv[2], v=v, t=t)
print('verts', v.shape, 'tris', t.shape, 'min', v.min(0), 'max', v.max(0))
e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
_, c = np.unique(e, axis=0, return_counts=True); print('open edges', (c == 1).sum())
r = v[v[:, 0] > 0]
def cen(mask, n):
    p = r[mask]; print(n, 'centre', p.mean(0).round(3), 'min', p.min(0).round(3), 'max', p.max(0).round(3))
for z in (1.30, 1.25, 1.2, 1.15, 1.1, 1.05, 1.0, .95, .9, .85, .8, .75):
    cen((abs(r[:, 2] - z) < .006) & (r[:, 0] > (.15 if z > 1.27 else .205)), f'arm z{z}')
for z in (.8, .7, .6, .5, .45, .4, .3, .2, .1, .05, .02):
    cen((abs(r[:, 2] - z) < .006) & (r[:, 0] < .26), f'leg z{z}')
for z in (1.62, 1.55, 1.5, 1.46, 1.43, 1.4, 1.36):
    cen((abs(r[:, 2] - z) < .006), f'upper z{z}')
