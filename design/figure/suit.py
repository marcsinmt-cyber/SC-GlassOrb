"""SC GlassOrb - greybox player figure in a space suit, front view.

Body: "Body Male - Realistic" from Blender Studio's Human Base Meshes bundle
(CC0, public domain; https://download.blender.org/demo/asset-bundles/human-base-meshes/).
Everything on top of it (suit surface, helmet, visor, armour plates, belt, boots,
gloves) is our own geometry made in this script; no game assets are used.

Run:  blendenv/bin/python suit.py <human_base_meshes_bundle.blend> <out_dir>
Writes suit-front.png (front view, transparent background) and suit.blend.
"""
import math, os, sys
import bpy
import bmesh  # after bpy: the bpy module provides it
from mathutils import Vector

BUNDLE = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else '.'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------- materials ----------
def mat(name, rgb, rough=0.55, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


SUIT = mat('suit', (0.16, 0.16, 0.19), 0.75)      # fabric layer
PLATE = mat('plate', (0.62, 0.61, 0.68), 0.45)    # light armour plates
TRIM = mat('trim', (0.30, 0.30, 0.35), 0.6)       # belt, boots, gloves, collar
VISOR = mat('visor', (0.015, 0.015, 0.025), 0.12)


def assign(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


def shade_smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


# ---------- CC0 body ----------
with bpy.data.libraries.load(BUNDLE, link=False) as (src, dst):
    dst.objects = ['GEO-body_male_realistic']
body = dst.objects[0]
scene.collection.objects.link(body)
body.location = (0, 0, 0)            # the bundle places it at x = -2.26
mr = body.modifiers['Multires']
mr.levels = 1; mr.render_levels = 1; mr.sculpt_levels = 1
# wash out anatomy so it reads as a padded suit, then inflate the surface a little
sm = body.modifiers.new('suit_smooth', 'SMOOTH'); sm.factor = 1.0; sm.iterations = 24
dp = body.modifiers.new('suit_inflate', 'DISPLACE'); dp.strength = 0.014; dp.mid_level = 0.0
assign(body, SUIT)
body.data.materials.append(TRIM)   # gloves and feet in the darker trim colour
for p in body.data.polygons:
    c = p.center
    if (abs(c.x) > 0.31 and c.z < 0.885) or c.z < 0.2:
        p.material_index = 1
shade_smooth(body)
# hide the bare feet inside the boots
feet = body.vertex_groups.new(name='feet')
feet.add([v.index for v in body.data.vertices if v.co.z < 0.12], 1.0, 'REPLACE')
mk = body.modifiers.new('hide_feet', 'MASK'); mk.vertex_group = 'feet'; mk.invert_vertex_group = True
bpy.context.view_layer.update()

# evaluated suit surface, used to cut body-hugging plates out of it
# (cut on the base level: its quads follow the body's edge loops, so plate edges stay clean)
mr.levels = 0
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
SURF = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
mr.levels = 1
bpy.context.view_layer.update()


def torso(c):
    return abs(c.x) < (0.17 if c.z > 1.30 else 0.20 - max(0.0, 1.0 - c.z) * 0.25)


def arm(c):
    return abs(c.x) > 0.21 and 0.70 < c.z < 1.34


def leg(c):
    return c.z < 0.80 and abs(c.x) < 0.26


def shell(name, keep, m=PLATE, thick=0.018, lift=0.004, sub=2, round_edge=3, presmooth=0, cutter=None):
    """Cut the faces matching keep(centre, normal) from the suit surface and give them thickness.
    The cut edge is smoothed so the plate gets a clean, rounded outline."""
    bm = bmesh.new(); bm.from_mesh(SURF); bm.normal_update()
    bad = [f for f in bm.faces if not keep(f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=bad, context='FACES')
    # keep only the biggest connected pieces: drop stray single faces
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for f in list(bm.faces):
        if all(len(e.link_faces) == 1 for e in f.edges):
            bm.faces.remove(f)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for _ in range(round_edge):
        edge = [v for v in bm.verts if v.is_boundary]
        bmesh.ops.smooth_vert(bm, verts=edge, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    if presmooth:
        ps = o.modifiers.new('presmooth', 'SMOOTH'); ps.factor = 1.0; ps.iterations = presmooth
    d = o.modifiers.new('lift', 'DISPLACE'); d.strength = lift; d.mid_level = 0.0
    s = o.modifiers.new('solid', 'SOLIDIFY'); s.thickness = thick; s.offset = 1.0
    s.use_even_offset = False; s.use_quality_normals = True
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = min(0.006, thick * 0.35); bv.segments = 2
    if sub:
        ss = o.modifiers.new('sub', 'SUBSURF'); ss.levels = sub; ss.render_levels = sub
    if cutter:  # trim the plate to a clean outline: keep only what lies inside a rounded box
        ctr, half, bevel = cutter
        bpy.ops.mesh.primitive_cube_add(location=ctr)
        k = bpy.context.object; k.name = name + '_cutter'; k.scale = half
        kb = k.modifiers.new('bevel', 'BEVEL'); kb.width = bevel / min(half); kb.segments = 6  # width in local units
        k.hide_render = True; k.display_type = 'WIRE'
        b = o.modifiers.new('cut', 'BOOLEAN'); b.operation = 'INTERSECT'; b.object = k; b.solver = 'EXACT'
    assign(o, m); shade_smooth(o)
    return o


front = lambda n, k=-0.25: n.y < k

# chest plate and two abdomen segments
shell('chest', lambda c, n: torso(c) and 1.14 < c.z < 1.40 and front(n, -0.1) and abs(c.x) < 0.19,
      cutter=((0, -0.3, 1.268), (0.148, 0.3, 0.094), 0.035))
shell('abs_1', lambda c, n: torso(c) and 1.065 < c.z < 1.135 and front(n) and abs(c.x) < 0.115)
shell('abs_2', lambda c, n: torso(c) and 0.995 < c.z < 1.055 and front(n) and abs(c.x) < 0.11)
# shoulder pads (top half of the shoulder, all round)
# collar ring around the neck base
# belt
shell('belt', lambda c, n: 0.90 < c.z < 0.965 and abs(c.x) < 0.19, TRIM, thick=0.02)
# forearm guards, gloves
shell('forearm', lambda c, n: arm(c) and 0.90 < c.z < 1.04, thick=0.016)
# thigh plates, knee pads, shin guards, boots
shell('knees', lambda c, n: leg(c) and 0.42 < c.z < 0.54 and front(n, -0.3), thick=0.024)
shell('shins', lambda c, n: leg(c) and 0.20 < c.z < 0.40 and front(n, -0.35), thick=0.016)

# belt buckle and hip pouches (own boxes)
def box(name, loc, size, m, bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel / (min(size) / 2); bv.segments = 4  # width in local units
    assign(o, m); shade_smooth(o)
    return o


# shoulder pads: own ellipsoids, tilted down towards the arm
for sx in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(sx * 0.228, -0.005, 1.352))
    pad = bpy.context.object; pad.name = 'shoulder'; pad.scale = (0.098, 0.088, 0.058)
    pad.rotation_euler = (0, sx * math.radians(28), 0)
    assign(pad, PLATE); shade_smooth(pad)

# boots: own shapes, a rounded foot block and a shaft
for sx in (1, -1):
    ft = box('boot', (sx * 0.188, -0.05, 0.058), (0.15, 0.31, 0.12), TRIM, 0.045)
    ft.rotation_euler = (0, 0, sx * math.radians(9))
    fs = ft.modifiers.new('round', 'SUBSURF'); fs.levels = 1; fs.render_levels = 1
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.0, depth=1.0, location=(sx * 0.175, 0.03, 0.17))
    sh = bpy.context.object; sh.name = 'boot_shaft'; sh.scale = (0.07, 0.075, 0.11)
    bv = sh.modifiers.new('bevel', 'BEVEL'); bv.width = 0.25; bv.segments = 4
    assign(sh, TRIM); shade_smooth(sh)

box('buckle', (0, -0.135, 0.935), (0.075, 0.03, 0.05), PLATE, 0.008)
for sx in (1, -1):
    box('pouch', (sx * 0.175, -0.07, 0.83), (0.05, 0.11, 0.09), TRIM, 0.012)

# ---------- helmet ----------
HC = Vector((0.0, -0.058, 1.565))
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.145, location=HC)
helmet = bpy.context.object; helmet.name = 'helmet'; helmet.scale = (1.0, 1.06, 1.08)
assign(helmet, PLATE); shade_smooth(helmet)

# visor: an own flattened ellipsoid set into the helmet front
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1.0,
                                     location=(HC.x, HC.y - 0.085, HC.z + 0.008))
visor = bpy.context.object; visor.name = 'visor'; visor.scale = (0.112, 0.075, 0.078)
assign(visor, VISOR); shade_smooth(visor)
# collar ring where helmet meets suit
bpy.ops.mesh.primitive_torus_add(major_radius=0.112, minor_radius=0.03, location=(0, -0.035, 1.43))
collar = bpy.context.object; collar.name = 'collar'; collar.scale = (1.0, 1.05, 0.8)
assign(collar, TRIM); shade_smooth(collar)

# hide the eyes and anything else from the bundle except the body
for o in list(scene.objects):
    if o.type == 'MESH' and o.name.startswith('GEO-') and o is not body:
        bpy.data.objects.remove(o)

# ---------- light, camera, render ----------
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

bpy.ops.object.camera_add(location=(0, -6, 0.86), rotation=(math.radians(90), 0, 0))
cam = bpy.context.object; scene.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.90

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get('SUIT_SAMPLES', 64))
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = 560
scene.render.resolution_y = 1080
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.filepath = os.path.join(OUT, 'suit-front.png')
if os.environ.get('SUIT_SAVE_BLEND'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'suit.blend'))
bpy.ops.render.render(write_still=True)
print('done', scene.render.filepath)
