"""Step 4 of 5: put head and hands (CC0 body), overall and suit parts together and render the front view.

Run:  python render.py <human_base_meshes_bundle.blend> overall.npz parts.npz suit-front.png
SUIT_SAMPLES (128), SUIT_SCALE (1 = 560 x 1080 px) and SUIT_CROP (x0,x1,y0,y1 in 0..1) set the quality.
"""
import sys, os, math, bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
BUNDLE, GAR, PARTS, OUT = sys.argv[1:5]
SAMPLES = int(os.environ.get('SUIT_SAMPLES', 128)); SCALE = float(os.environ.get('SUIT_SCALE', 1)); CROP = os.environ.get('SUIT_CROP')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def mat(name, rgb, rough=0.6, metal=0.0, bump=0.0, scale=300.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 3
        c = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(c.outputs['Object'], n.inputs['Vector'])
        u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = 0.002
        nt.links.new(n.outputs['Fac'], u.inputs['Height']); nt.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
M = {'PLATE': mat('plate', (0.56, 0.55, 0.62), 0.42, coat=0.15), 'VEST': mat('vest', (0.085, 0.085, 0.105), 0.8, bump=0.35),
     'TRIM': mat('trim', (0.17, 0.17, 0.205), 0.55), 'BOOT': mat('boot', (0.10, 0.10, 0.122), 0.5, bump=0.2, scale=120),
     'GLOVE': mat('glove', (0.105, 0.105, 0.128), 0.62, bump=0.25), 'SKIN': mat('skin', (0.47, 0.43, 0.43), 0.5), 'EYE': mat('eye', (0.62, 0.62, 0.66), 0.2),
     'IRIS': mat('iris', (0.03, 0.03, 0.045), 0.15), 'SCREEN': mat('screen', (0.012, 0.012, 0.02), 0.12)}
g = bpy.data.materials.new('glass'); g.use_nodes = True; nt = g.node_tree; nt.nodes.clear()      # thin clear visor: see-through with a soft reflection
o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); fr = nt.nodes.new('ShaderNodeFresnel')
tr.inputs[0].default_value = (0.86, 0.86, 0.93, 1); gl.inputs['Roughness'].default_value = 0.06; fr.inputs[0].default_value = 1.35
nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0]); M['GLASS'] = g

def obj(name, v, f, m, sub=0):
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if sub: s = o.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    return o
# the head looks a little to the side, which takes the mannequin stiffness out of the pose
YAW, PIV = math.radians(7), np.array([0, -0.03, 0])
def turn(v):
    q = np.asarray(v, float) - PIV; c, s_ = math.cos(YAW), math.sin(YAW); return np.stack([c * q[:, 0] - s_ * q[:, 1], s_ * q[:, 0] + c * q[:, 1], q[:, 2]], 1) + PIV
def turn_mesh(me):
    a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); me.vertices.foreach_set('co', turn(a.reshape(-1, 3)).astype(np.float32).ravel()); me.update()
# ---- parts ----
d = np.load(PARTS); pts = []
for k in d.files:
    n, m, a = k.split('|')
    if a != 'v': continue
    v = d[k] if n != 'cap' else turn(d[k]); o = obj(n, v, d[f'{n}|{m}|f'], M[m])
    s = o.modifiers.new('smooth', 'SMOOTH'); s.factor = 0.5; s.iterations = 3
    if m == 'GLASS': o.visible_shadow = False
    if n not in ('helmet', 'rim', 'visor', 'pods', 'cap', 'neck_ring', 'sole'): pts.append(v[::3])
# visor: exact ellipsoid patch, so the reflection stays clean
nu, nv = 72, 72; C = np.array([0, -0.052, 1.576]); R = np.array([0.126, 0.150, 0.153]) * 0.955
gu, gw = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing='ij'); rr = np.maximum(np.abs(gu), np.abs(gw)); a_ = np.hypot(gu, gw) + 1e-9
dx, dz = gu * rr / a_ * 0.106, gw * rr / a_ * 0.112
vv = np.stack([dx, C[1] - R[1] * np.sqrt(np.clip(1 - (dx / R[0]) ** 2 - (dz / R[2]) ** 2, 0, 1)), 1.580 + dz], -1).reshape(-1, 3)
qi = np.arange(nu * nv).reshape(nu, nv); vf = np.stack([qi[:-1, :-1], qi[1:, :-1], qi[1:, 1:], qi[:-1, 1:]], -1).reshape(-1, 4)
obj('visor', vv, vf, M['GLASS']).visible_shadow = False
# ---- overall: pressed flat where a part sits on it, two-tone panels ----
fl = np.load(PARTS.replace('.npz', '_field.npz')); D1, LO, G = fl['D1'], fl['LO'], float(fl['G'])
def dist(p):
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1); i = (q - LO) / G; j = np.clip(np.floor(i).astype(int), 0, np.array(D1.shape) - 2); w = i - j; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + D1[j[:, 0] + a, j[:, 1] + b, j[:, 2] + c] * abs(1 - a - w[:, 0]) * abs(1 - b - w[:, 1]) * abs(1 - c - w[:, 2])
    return r
def grad(p, e=0.004):
    r = np.stack([dist(p + np.eye(3)[k] * e) - dist(p - np.eye(3)[k] * e) for k in range(3)], 1); return r / (np.linalg.norm(r, axis=1, keepdims=True) + 1e-9)
ga = np.load(GAR); gv = ga['v'].astype(float); pts = np.concatenate(pts); kd = KDTree(len(pts))
for i, p in enumerate(pts): kd.insert(p, i)
kd.balance()
near = np.array([kd.find(p)[2] for p in gv]); w = np.clip((0.016 - near) / 0.009, 0, 1); w = w * w * (3 - 2 * w)
dd = dist(gv); gv = gv - grad(gv) * (np.maximum(dd - 0.0045, 0) * w)[:, None]
gm = bpy.data.materials.new('overall'); gm.use_nodes = True; nt = gm.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.78; bs.inputs['Sheen Weight'].default_value = 0.15
# fabric fully hidden under the vest is left out, so it cannot poke through
lim = np.interp(gv[:, 2], [1.060, 1.075, 1.12, 1.19, 1.228, 1.262, 1.31, 1.37], [0.168, 0.192, 0.203, 0.216, 0.204, 0.178, 0.138, 0.146])
hid = (gv[:, 2] > 1.060) & (gv[:, 2] < 1.37) & (np.abs(gv[:, 0]) < lim)
gq = ga['q'][~hid[ga['q']].all(1)]
go = obj('overall', gv, gq, gm, 2)
def ang(p, A, B):
    A, B = np.array(A), np.array(B); a = (B - A) / np.linalg.norm(B - A); f = np.array([0, -1, 0.0]); f -= a * f.dot(a); f /= np.linalg.norm(f); o = np.cross(a, f); o = o if o[0] > 0 else -o
    q = p - A; return np.arctan2(q @ o, q @ f)
ab = np.stack([np.abs(gv[:, 0]), gv[:, 1], gv[:, 2]], 1); arm = ab[:, 0] > 0.205; up = ab[:, 2] > 1.085; kn = ab[:, 2] > 0.49
th = np.where(arm & (ab[:, 2] > 0.84), np.where(up, ang(ab, (.19, .01, 1.35), (.30, -.004, 1.085)), ang(ab, (.30, -.004, 1.085), (.379, -.066, .868))), np.where(kn, ang(ab, (.098, -.015, .86), (.133, .004, .49)), ang(ab, (.133, .004, .49), (.172, .055, .10))))
th = th + np.clip((ab[:, 2] - 0.80) / 0.05, 0, 1) * (~arm) * 2.0        # no inner panel above the thighs
at = go.data.attributes.new('panel', 'FLOAT', 'POINT'); at.data.foreach_set('value', th.astype(np.float32))
an = nt.nodes.new('ShaderNodeAttribute'); an.attribute_name = 'panel'; mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1.2; mr.inputs['From Max'].default_value = 0.0
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'; e = cr.color_ramp.elements
e[0].position = 0; e[0].color = (0.095, 0.095, 0.118, 1); e[1].position = 0.50; e[1].color = (0.42, 0.38, 0.72, 1); x = e.new(0.545); x.color = (0.255, 0.25, 0.295, 1)
nt.links.new(an.outputs['Fac'], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs['Base Color'])
# ---- CC0 body: head, neck and hands stay visible ----
with bpy.data.libraries.load(BUNDLE, link=False) as (s, dd_): dd_.objects = ['GEO-body_male_realistic', 'GEO-body_male_realistic.eye.L', 'GEO-body_male_realistic.eye.R']
b = dd_.objects[0]; sc.collection.objects.link(b); b.location = (0, 0, 0)
for q in dd_.objects[1:]: sc.collection.objects.link(q)
m = b.modifiers['Multires']; m.levels = 2; m.render_levels = 2; bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); full = bpy.data.meshes.new_from_object(b.evaluated_get(dg))
for q in dd_.objects[1:]:
    me = q.data.copy(); me.transform(q.matrix_world); me.materials.clear(); me.materials.append(M['EYE']); me.materials.append(M['IRIS'])
    c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices); r = max((v.co - c).length for v in me.vertices)
    for p in me.polygons:
        p.use_smooth = True; h = p.center - c
        if h.y < 0 and math.hypot(h.x, h.z) < 0.47 * r: p.material_index = 1
    turn_mesh(me); e_ = bpy.data.objects.new('eyeball', me); sc.collection.objects.link(e_); bpy.data.objects.remove(q)
bpy.data.objects.remove(b)
def cut(name, keep, m, inflate=0.0, smooth=0):
    bm = bmesh.new(); bm.from_mesh(full); bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.polygons.foreach_set('material_index', [0] * len(me.polygons))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if smooth: s = o.modifiers.new('s', 'SMOOTH'); s.factor = 0.5; s.iterations = smooth
    if inflate: t = o.modifiers.new('d', 'DISPLACE'); t.strength = inflate; t.mid_level = 0
cut('head', lambda c: c.z > 1.40 and abs(c.x) < 0.12, M['SKIN'])
hm = bpy.data.objects['head'].data; a = np.empty(len(hm.vertices) * 3, np.float32); hm.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
ax_ = np.abs(a[:, 0]); bz = 1.5925 + 0.10 * (ax_ - 0.018) - 5.0 * (ax_ - 0.030) ** 2        # brows and lips only a shade darker: still greybox
brow = np.exp(-((a[:, 2] - bz) / 0.0042) ** 2) * np.clip((ax_ - 0.011) / 0.006, 0, 1) * np.clip((0.058 - ax_) / 0.012, 0, 1) * (a[:, 1] < -0.09)
lips = np.exp(-((a[:, 2] - 1.5035) / 0.0065) ** 2) * np.clip((0.027 - ax_) / 0.006, 0, 1) * (a[:, 1] < -0.12)
q = hm.attributes.new('tone', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.clip(0.80 * brow + 0.30 * lips, 0, 1).astype(np.float32)); turn_mesh(hm)
nt = M['SKIN'].node_tree; an = nt.nodes.new('ShaderNodeAttribute'); an.attribute_name = 'tone'; mc = nt.nodes.new('ShaderNodeMix'); mc.data_type = 'RGBA'
mc.inputs[6].default_value = (0.47, 0.43, 0.43, 1); mc.inputs[7].default_value = (0.09, 0.08, 0.085, 1); nt.links.new(an.outputs['Fac'], mc.inputs[0]); nt.links.new(mc.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color'])
cut('gloves', lambda c: abs(c.x) > 0.30 and c.z < 0.90, M['GLOVE'], 0.0032, 4)
# ---- light, camera, render ----
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.75, 0.75, 0.95, 1); bg.inputs[1].default_value = 0.10
def area(loc, e, size, col=(1, 1, 1), at=(0, 0, 1.05)):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object; L.data.energy = e; L.data.size = size; L.data.color = col
    L.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return L
area((-2.3, -2.4, 2.8), 118, 0.9); area((2.6, -2.2, 1.3), 22, 2.5, (0.84, 0.84, 1.0)).visible_glossy = False
area((-1.7, 1.9, 1.9), 105, 0.9, (0.80, 0.77, 1.0)); area((1.7, 1.9, 1.7), 120, 0.9, (0.80, 0.77, 1.0)); area((0, -1.5, 1.45), 5, 0.5, at=(0, 0, 1.58)).visible_glossy = False
L = area((-2.2, -1.2, 3.4), 60, 2.2, (0.9, 0.9, 1.0), at=(0, 0, 1.6)); L.visible_diffuse = False      # only a reflection on visor and plates
bpy.ops.object.camera_add(location=(0, -6, 0.87), rotation=(math.radians(90), 0, 0)); cam = bpy.context.object; sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.90
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 16
r.film_transparent = True; r.resolution_x = int(560 * SCALE); r.resolution_y = int(1080 * SCALE); r.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('SUIT_EXPOSURE', 0))
if CROP: r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, CROP.split(','))
r.filepath = OUT; bpy.ops.render.render(write_still=True)
