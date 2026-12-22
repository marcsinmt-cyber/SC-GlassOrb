"""Step 2 of 5: drape a loose flight overall over the CC0 body with Blender's cloth simulation.

Run:  python cloth.py <human_base_meshes_bundle.blend> overall.npz [frames, 34 used] [extra fabric, 0.09 used]

The overall starts as the inflated body surface with 9 % extra fabric; cuffs, neck, belt and straps
hold it, so gravity makes real folds between them.
"""
import sys, time, bpy, bmesh, numpy as np
BUNDLE, OUT = sys.argv[1], sys.argv[2]
FR = int(sys.argv[3]) if len(sys.argv) > 3 else 34
GROW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.09
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
with bpy.data.libraries.load(BUNDLE, link=False) as (s, d):
    d.objects = ['GEO-body_male_realistic']
b = d.objects[0]; sc.collection.objects.link(b); b.location = (0, 0, 0)
m = b.modifiers['Multires']; m.levels = 1; m.render_levels = 1
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
col_me = bpy.data.meshes.new_from_object(b.evaluated_get(dg)); bm0 = bmesh.new(); bm0.from_mesh(col_me)
pel = [v for v in bm0.verts if 0.74 < v.co.z < 0.93 and abs(v.co.x) < 0.085 and v.co.y < -0.01]
for _ in range(60): bmesh.ops.smooth_vert(bm0, verts=pel, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm0.to_mesh(col_me); bm0.free(); gar_me = col_me.copy()
bpy.data.objects.remove(b)
body = bpy.data.objects.new('body', col_me); sc.collection.objects.link(body)
c = body.modifiers.new('col', 'COLLISION'); body.collision.thickness_outer = 0.004; body.collision.cloth_friction = 12
gar = bpy.data.objects.new('gar', gar_me); sc.collection.objects.link(gar)
bm = bmesh.new(); bm.from_mesh(gar_me); bm.normal_update()
def keep(p):
    if p.z < 0.115 or p.z > 1.447: return False
    if abs(p.x) > 0.30 and p.z < 0.872 - 0.45 * (0.378 - abs(p.x)): return False   # wrists
    return True
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
for v in bm.verts: v.co += v.normal * 0.011
bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.to_mesh(gar_me)
bidx = {v.index for v in bm.verts if v.is_boundary}
ring = {w.index for v in bm.verts if v.is_boundary for e in v.link_edges for w in e.verts}
waist = {v.index for v in bm.verts if 0.955 < v.co.z < 0.985 and abs(v.co.x) < 0.2}
# straps hold the fabric above and below the knee and on the upper arm, so it bunches there
S_, E_ = np.array((.190, .010, 1.350)), np.array((.300, -.004, 1.085)); L_ = np.linalg.norm(E_ - S_)
def held(p):
    if abs(p.x) < 0.26 and (abs(p.z - 0.566) < 0.008 or abs(p.z - 0.408) < 0.008): return True
    t = np.dot(np.array((abs(p.x), p.y, p.z)) - S_, (E_ - S_) / L_); return abs(p.x) > 0.205 and p.z > 1.08 and abs(t - 0.6 * L_) < 0.008
strap = {v.index for v in bm.verts if held(v.co)}
bm.free()
g = gar.vertex_groups.new(name='pin'); g.add(list(bidx | ring), 1.0, 'REPLACE'); g.add(list(waist | strap), 0.7, 'REPLACE')
cl = gar.modifiers.new('cloth', 'CLOTH'); S = cl.settings
S.quality = 8; S.mass = 0.25; S.tension_stiffness = 20; S.compression_stiffness = 20; S.shear_stiffness = 6; S.bending_stiffness = 0.35
S.tension_damping = 8; S.compression_damping = 8; S.shear_damping = 8; S.air_damping = 3
S.vertex_group_mass = 'pin'; S.pin_stiffness = 1.0; S.shrink_min = -GROW
C = cl.collision_settings; C.collision_quality = 3; C.distance_min = 0.004; C.use_self_collision = True; C.self_distance_min = 0.003
sc.frame_start = 1; sc.frame_end = FR; cl.point_cache.frame_start = 1; cl.point_cache.frame_end = FR
t0 = time.time()
for f in range(1, FR + 1):
    sc.frame_set(f)
    if f % 10 == 0: print('frame', f, round(time.time() - t0, 1), 's', flush=True)
me = bpy.data.meshes.new_from_object(gar.evaluated_get(bpy.context.evaluated_depsgraph_get()))
rest = np.empty(len(gar_me.vertices) * 3, np.float32); gar_me.vertices.foreach_get('co', rest)
v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); rest = rest.reshape(-1, 3)
q = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 4], np.int32)
print('verts', len(v), 'quads', len(q), 'moved mean/max', np.linalg.norm(v - rest, axis=1).mean(), np.linalg.norm(v - rest, axis=1).max())
np.savez(OUT, v=v, q=q, rest=rest)
