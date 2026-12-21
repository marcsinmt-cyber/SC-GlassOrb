"""SC GlassOrb - greybox player figure in a standard space suit (own model).
Run: blendenv/bin/python suit.py <out_dir>
Writes suit.blend and suit-front.png (front view, transparent background)."""
import math, sys, os
import bpy
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, rgb, rough=0.55, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


SUIT = mat('suit', (0.16, 0.16, 0.19), 0.75)
PLATE = mat('plate', (0.62, 0.61, 0.68), 0.45)
TRIM = mat('trim', (0.30, 0.30, 0.35), 0.6)
VISOR = mat('visor', (0.015, 0.015, 0.025), 0.12)


def smooth(o, sub=2):
    for p in o.data.polygons:
        p.use_smooth = True
    if sub:
        m = o.modifiers.new('sub', 'SUBSURF'); m.levels = sub; m.render_levels = sub


def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)


def ellipsoid(name, a, b, r_a, r_b=None, m=SUIT, flat=1.0):
    """Ellipsoid stretched between points a and b. flat < 1 flattens it front to back."""
    a, b = Vector(a), Vector(b)
    r_b = r_b if r_b is not None else r_a
    mid = (a + b) / 2
    L = (b - a).length
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=mid)
    o = bpy.context.object; o.name = name
    # taper: scale vertices by height
    for v in o.data.vertices:
        t = (v.co.z + 1) / 2          # 0 at a-end, 1 at b-end (after rotation below)
        r = r_a * (1 - t) + r_b * t
        v.co.x *= r; v.co.y *= r * flat; v.co.z *= L / 2 + (r_a + r_b) * 0.35
    d = (b - a).normalized()
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    assign(o, m); smooth(o, 1)
    return o


def box(name, loc, size, m=PLATE, bevel=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = 4
    assign(o, m); smooth(o, 0)
    return o


def sphere(name, loc, scale, m=PLATE, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale
    assign(o, m); smooth(o, 1)
    return o


def both(fn, name, *args, **kw):
    """Build a part on the left (+x is the figure's left, seen on the right of the image) and mirror it."""
    o1 = fn(name + '.L', *args, **kw)
    o2 = o1.copy(); o2.data = o1.data.copy(); o2.name = name + '.R'
    bpy.context.collection.objects.link(o2)
    o2.location.x = -o1.location.x
    if o1.rotation_mode == 'QUATERNION':
        q = o1.rotation_quaternion.copy(); o2.rotation_quaternion = (q.w, q.x, -q.y, -q.z)
    else:
        o2.rotation_euler = (o1.rotation_euler.x, -o1.rotation_euler.y, -o1.rotation_euler.z)
    o2.scale = (-o1.scale.x, o1.scale.y, o1.scale.z) if False else o1.scale
    return o1, o2


def mirrored(fn, name, a, b, *args, **kw):
    ellipsoid(name + '.L', a, b, *args, **kw)
    ellipsoid(name + '.R', (-a[0], a[1], a[2]), (-b[0], b[1], b[2]), *args, **kw)


# ---- under-suit (dark) ----
ellipsoid('torso', (0, 0, 1.02), (0, 0, 1.47), 0.15, 0.19, flat=0.62)
ellipsoid('pelvis', (0, 0, 0.86), (0, 0, 1.02), 0.135, 0.15, flat=0.68)
ellipsoid('neck', (0, 0, 1.50), (0, 0, 1.60), 0.06, 0.06)
ellipsoid('shoulders', (-0.19, 0, 1.43), (0.19, 0, 1.43), 0.085, 0.085, flat=0.75)
ellipsoid('chest', (0, 0, 1.22), (0, 0, 1.42), 0.165, 0.2, flat=0.6)
mirrored(ellipsoid, 'upperarm', (0.22, 0, 1.44), (0.30, 0, 1.15), 0.062, 0.052)
mirrored(ellipsoid, 'forearm', (0.30, 0, 1.15), (0.36, 0, 0.90), 0.052, 0.043)
mirrored(ellipsoid, 'thigh', (0.095, 0, 0.92), (0.125, 0, 0.52), 0.088, 0.062)
mirrored(ellipsoid, 'shin', (0.125, 0, 0.52), (0.15, 0, 0.12), 0.06, 0.045)

# ---- armour and gear (light) ----
sphere('helmet', (0, 0.01, 1.71), (0.135, 0.145, 0.15))
sphere('visor', (0, -0.06, 1.715), (0.105, 0.095, 0.095), VISOR)
bpy.ops.mesh.primitive_torus_add(major_radius=0.115, minor_radius=0.035, location=(0, 0, 1.55))
o = bpy.context.object; o.name = 'collar'; o.scale = (1, 0.85, 1); assign(o, PLATE); smooth(o, 1)
box('chestplate', (0, -0.08, 1.34), (0.33, 0.11, 0.22), bevel=0.05)
box('frontpanel', (0, -0.075, 1.13), (0.11, 0.08, 0.18), bevel=0.02)
for sx in (1, -1):
    sphere('shoulderpad', (sx * 0.205, 0, 1.46), (0.08, 0.085, 0.055), rot=(0, math.radians(-28 * sx), 0))
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.165, depth=0.06, location=(0, 0, 0.99))
o = bpy.context.object; o.name = 'belt'; o.scale = (1, 0.72, 1); assign(o, TRIM)
bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.01; bv.segments = 3; smooth(o, 0)
box('buckle', (0, -0.125, 0.99), (0.07, 0.02, 0.045), TRIM, bevel=0.006)
for sx in (1, -1):
    box('hippouch', (sx * 0.165, -0.03, 0.93), (0.055, 0.08, 0.10), TRIM, bevel=0.012)
for sx in (1, -1):
    box('thighpouch', (sx * 0.175, -0.01, 0.74), (0.05, 0.09, 0.12), PLATE, bevel=0.015)
mirrored(ellipsoid, 'forearmguard', (0.305, -0.02, 1.10), (0.35, -0.02, 0.94), 0.05, 0.046, PLATE)
mirrored(ellipsoid, 'glove', (0.36, 0, 0.90), (0.375, 0, 0.79), 0.045, 0.04, TRIM)
for sx in (1, -1):
    sphere('kneepad', (sx * 0.127, -0.035, 0.52), (0.068, 0.05, 0.072))
mirrored(ellipsoid, 'shinguard', (0.13, -0.025, 0.46), (0.148, -0.025, 0.20), 0.052, 0.044, PLATE)
for sx in (1, -1):
    box('boot', (sx * 0.152, -0.035, 0.065), (0.11, 0.24, 0.13), TRIM, bevel=0.035)

# ---- light, camera, render ----
world = bpy.data.worlds.new('w'); scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.02, 0.03, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35


def area(name, loc, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L = bpy.context.object; L.name = name
    L.data.energy = energy; L.data.size = size; L.data.color = color
    d = Vector((0, 0, 1.0)) - Vector(loc)
    L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


area('key', (-2.2, -3.0, 2.8), 160, 2.0)
area('fill', (2.5, -2.5, 1.2), 45, 3.0, (0.85, 0.85, 1.0))
area('rim', (0.5, 3.0, 2.5), 140, 1.5, (0.85, 0.82, 1.0))

bpy.ops.object.camera_add(location=(0, -6, 0.93), rotation=(math.radians(90), 0, 0))
cam = bpy.context.object; scene.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.95

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = 520
scene.render.resolution_y = 1040
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.filepath = os.path.join(OUT, 'suit-front.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'suit.blend'))
bpy.ops.render.render(write_still=True)
print('done', scene.render.filepath)
