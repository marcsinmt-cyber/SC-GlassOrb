"""SC GlassOrb - greybox ship models for the shield overview (idea I-023).

Each ship is our own coarse blockout made from simple shapes (boxes, extruded outlines,
cylinders) in this script. Proportions were judged by eye from a top-view reference chart;
nothing was traced, extracted or copied, and no game meshes, textures, markings or logos are used
(Star Citizen Developer Terms: no game artwork).

Coordinates: metres, +Y = nose, +X = right (starboard) seen from above, +Z = up.

Run:  blendenv/bin/python ships.py <out_dir> [ship_id ...]
Writes per ship <id>-top.png (orthographic top view, nose up, transparent background)
and <id>-persp.png (3/4 view for reviewing the model). SHIP_SAMPLES (default 48) sets
the Cycles sample count, SHIP_SAVE_BLEND=1 also saves <id>.blend.
"""
import math, os, sys
import bpy
import bmesh  # after bpy: the bpy module provides it
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
WANTED = sys.argv[2:]
SAMPLES = int(os.environ.get('SHIP_SAMPLES', '48'))
os.makedirs(OUT, exist_ok=True)


# ---------- materials ----------
def mat(name, rgb, rough=0.55, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def materials():
    return {
        'hull': mat('hull', (0.50, 0.49, 0.56), 0.5),      # main plates, light grey with a lavender cast
        'dark': mat('dark', (0.26, 0.26, 0.31), 0.6),      # pods, recesses, trim
        'glass': mat('glass', (0.02, 0.02, 0.035), 0.1),   # canopy
        'nozzle': mat('nozzle', (0.10, 0.10, 0.12), 0.7),  # engine nozzles, barrels
    }


# ---------- shape helpers ----------
def _finish(o, m, bevel, segments=2):
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = False
    if bevel > 0:
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width = bevel
        b.segments = segments
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(35)
        b.harden_normals = False
    return o


def _link(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def prism(name, outline, z0, z1, m, bevel=0.4, top_inset=0.0, ridge=None):
    """Plan-view outline (list of (x, y)) extruded from z0 to z1.
    top_inset shrinks the top face towards the centre line x = 0 so the sides slope.
    ridge lifts the top face's points on x = 0 to this height, which folds the top
    into two planes along the centre line (outline must be symmetric, see mirror_x)."""
    bm = bmesh.new()
    low = [bm.verts.new((x, y, z0)) for x, y in outline]
    high = [bm.verts.new((x * (1 - top_inset), y, z1)) for x, y in outline]
    bm.faces.new(list(reversed(low)))
    top = bm.faces.new(high)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((low[i], low[j], high[j], high[i]))
    if ridge is not None:
        centre = [v for v in high if abs(v.co.x) < 1e-6]
        if len(centre) >= 2:
            ends = sorted(centre, key=lambda v: v.co.y)
            bmesh.ops.connect_verts(bm, verts=[ends[0], ends[-1]])
        for v in centre:
            v.co.z = ridge
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(_link(name, bm), m, bevel)


def mirror_x(outline_right):
    """Outline given for the right half (x >= 0) from nose to tail; returns the full symmetric outline."""
    left = [(-x, y) for x, y in reversed(outline_right) if x > 1e-6]
    return list(outline_right) + left


def box(name, center, size, m, bevel=0.3, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = _link(name, bm)
    o.location = center
    o.rotation_euler = [math.radians(a) for a in rot]
    return _finish(o, m, bevel)


def cyl(name, center, radius, length, m, axis='Y', verts=16, bevel=0.1):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=radius, radius2=radius, depth=length)
    o = _link(name, bm)
    o.location = center
    if axis == 'Y':
        o.rotation_euler = (math.radians(90), 0, 0)
    elif axis == 'X':
        o.rotation_euler = (0, math.radians(90), 0)
    _finish(o, m, bevel, 1)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def sphere(name, center, radius, m, squash=1.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=radius)
    for v in bm.verts:
        v.co.z *= squash
    o = _link(name, bm)
    o.location = center
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ---------- ships ----------
def rsi_constellation_mk5_centaurus(M):
    """RSI Constellation Mk V Centaurus, 82.5 m. Blunt nose with canopy, arrowhead main hull,
    two engine pods with side blocks at the rear, centre spine, two canted tail fins."""
    # forward fuselage, nose and canopy
    nose = mirror_x([(0, 41.0), (3.2, 40.8), (4.6, 39.4), (5.6, 35.5), (7.4, 33.0), (8.4, 27.0), (8.4, 24.0), (0, 24.0)])
    prism('nose', nose, 0.0, 4.4, M['hull'], bevel=0.6, top_inset=0.2, ridge=5.2)
    prism('canopy', mirror_x([(0, 40.4), (2.6, 40.1), (3.8, 38.6), (4.2, 35.6), (0, 34.6)]), 3.6, 5.3, M['glass'], bevel=0.4, top_inset=0.3, ridge=5.8)
    # arrowhead main hull
    wedge = mirror_x([(0, 28.0), (7.8, 27.0), (10.6, 22.0), (18.2, -7.0), (17.0, -10.5), (8.0, -12.0), (0, -12.0)])
    prism('wedge', wedge, 0.3, 5.0, M['hull'], bevel=0.5, top_inset=0.12, ridge=6.6)
    # raised centre spine with a turret blister, darker deck panels either side
    prism('spine', mirror_x([(0, 24.0), (3.0, 23.0), (4.2, 18.0), (5.0, -6.0), (0, -6.0)]), 5.4, 7.8, M['dark'], bevel=0.35, top_inset=0.2, ridge=8.2)
    sphere('turret', (0, 13.0, 8.2), 2.1, M['hull'], squash=0.7)
    for s in (1, -1):
        prism(f'deck_{s}', [(s * 7.6, 16.0), (s * 13.5, -4.0), (s * 7.6, -6.0)], 4.6, 6.0, M['dark'], bevel=0.25)
    # rear centre body between the pods
    prism('aft_body', mirror_x([(0, -6.0), (7.0, -6.0), (7.0, -31.0), (5.5, -34.0), (0, -34.0)]), 0.3, 6.4, M['hull'], bevel=0.45, top_inset=0.15, ridge=7.0)
    box('exhaust', (0, -34.8, 3.2), (9.0, 1.8, 4.0), M['nozzle'], bevel=0.2)
    for s in (1, -1):
        side = 'R' if s > 0 else 'L'
        # engine pods with outward blocks
        box(f'pod_{side}', (s * 13.4, -22.0, 3.0), (10.4, 28.0, 6.8), M['dark'], bevel=0.7)
        box(f'pod_top_{side}', (s * 13.4, -20.0, 6.8), (7.0, 20.0, 1.6), M['hull'], bevel=0.4)
        box(f'pod_block_{side}', (s * 20.2, -17.5, 4.0), (5.2, 10.5, 4.4), M['hull'], bevel=0.5)
        cyl(f'pod_nozzle_{side}', (s * 13.4, -36.6, 3.0), 3.0, 1.8, M['nozzle'])
        # tail fins: long thin plates swept outwards to the rear, tilted up
        box(f'fin_{side}', (s * 9.2, -37.0, 6.9), (3.0, 10.0, 0.7), M['hull'], bevel=0.2, rot=(0, s * -20, s * 33))
        # forward-facing barrels on the hull edge
        cyl(f'gun_front_{side}', (s * 8.7, 28.5, 2.0), 0.35, 4.0, M['nozzle'], verts=10)
        cyl(f'gun_wing_{side}', (s * 14.0, 8.0, 2.4), 0.35, 4.0, M['nozzle'], verts=10)
    return {'length': 82.5, 'span': 46.0}


SHIPS = {
    'RSI_Constellation_Mk5_Centaurus': rsi_constellation_mk5_centaurus,
}


# ---------- scene, lights, cameras ----------
def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('world')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.32, 0.32, 0.36, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.45
    sc.world = w
    key = bpy.data.lights.new('key', 'SUN')
    key.energy = 2.2
    key.angle = math.radians(8)
    k = bpy.data.objects.new('key', key)
    k.rotation_euler = (math.radians(38), math.radians(-24), math.radians(-30))
    sc.collection.objects.link(k)
    fill = bpy.data.lights.new('fill', 'SUN')
    fill.energy = 0.6
    f = bpy.data.objects.new('fill', fill)
    f.rotation_euler = (math.radians(-50), math.radians(30), 0)
    sc.collection.objects.link(f)
    return sc


def camera(sc, name, loc, target, ortho=None, lens=50):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    c = bpy.data.objects.new(name, cd)
    c.location = loc
    d = Vector(target) - Vector(loc)
    c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(c)
    return c


def render(sc, cam, path, res):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def build(ship_id):
    sc = setup_scene()
    dims = SHIPS[ship_id](materials())
    size = max(dims['length'], dims['span']) * 1.04
    top = camera(sc, 'top', (0, 0, 120), (0, 0, 0), ortho=size)
    top.rotation_euler = (0, 0, 0)  # straight down, nose (+Y) up in the image
    render(sc, top, os.path.join(OUT, f'{ship_id}-top.png'), (1024, 1024))
    d = dims['length'] * 1.25
    persp = camera(sc, 'persp', (-d * 0.75, d * 0.85, d * 0.55), (0, -2, 0), lens=55)
    render(sc, persp, os.path.join(OUT, f'{ship_id}-persp.png'), (1280, 800))
    if os.environ.get('SHIP_SAVE_BLEND') == '1':
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'{ship_id}.blend'))


for sid in (WANTED or list(SHIPS)):
    build(sid)
