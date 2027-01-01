"""SC GlassOrb - greybox ship models for the shield overview (idea I-023).

Each ship is our own coarse blockout made from simple shapes (boxes, extruded outlines,
cylinders) in this script. Proportions come from widths measured along the hull on a top-view
reference chart (see README.md). No game meshes, textures, markings or logos are used
(Star Citizen Developer Terms: no game artwork).

Coordinates: metres, +Y = nose, +X = right (starboard) seen from above, +Z = up.

Run:  blendenv/bin/python ships.py <out_dir> [ship_id ...]
Writes per ship <id>-top.png (orthographic top view, nose up, transparent background)
and <id>-persp.png (3/4 view for reviewing the model). SHIP_SAMPLES (default 48) sets
the Cycles sample count, SHIP_SAVE_BLEND=1 also saves <id>.blend, SHIP_SHADED_TOP=0 skips the shaded top view.
Also writes <id>-fill.png and <id>-lines.png: white masks of the flat look C (see flat_masks).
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
    """RSI Constellation Mk V Centaurus, 82.5 m. Glazed cockpit head on a narrow neck between two cheeks, arrowhead
    hull with the turret in a well and a long spine, armoured flanks with thin guns, open rear body with a vee
    fuselage between two inner fins, two engine pods with stub wings, grille and swept tail fins at the stern."""
    # base under all plates
    prism('keel', mirror_x([(0, 32.0), (3.0, 28.0), (8.0, 4.0), (10.0, -4.0), (5.0, -22.0), (0, -26.0)]), -5.0, 1.0, M['dark'], bevel=0.4, top_inset=-0.3)
    prism('hull', mirror_x([(0, 34.0), (4.2, 34.0), (6.6, 23.0), (8.4, 25.2), (9.8, 22.0), (13.4, 11.0), (17.9, -0.8), (17.4, -7.0), (15.8, -10.0), (12.6, -9.8),
                            (10.0, -14.6), (9.0, -18.0), (9.0, -27.4), (5.2, -29.4), (0, -29.4)]), 0.0, 4.6, M['dark'], bevel=0.3)
    # cockpit head: glass, roof in two steps, channel with a hatch, neck
    prism('cockpit', mirror_x([(0, 41.3), (2.4, 41.3), (5.2, 37.2), (5.2, 34.8), (3.2, 33.0), (0, 33.0)]), 1.0, 5.0, M['glass'], bevel=0.2)
    prism('head', mirror_x([(0, 38.2), (1.8, 38.2), (3.0, 36.2), (3.1, 28.0), (1.6, 25.4), (0, 25.4)]), 3.0, 8.0, M['hull'], bevel=0.25)
    prism('headstep', mirror_x([(0, 36.8), (1.8, 36.8), (3.0, 35.6), (3.0, 34.4), (0, 34.4)]), 8.0, 8.6, M['hull'], bevel=0.05)
    box('headchannel', (0, 30.4, 8.2), (3.2, 6.2, 0.6), M['dark'], bevel=0.05)
    box('headhatch', (0, 30.6, 8.8), (1.4, 4.0, 0.6), M['hull'], bevel=0.05)
    prism('neck', mirror_x([(0, 25.4), (1.6, 25.4), (1.3, 21.4), (1.5, 18.6), (0, 18.6)]), 3.0, 7.0, M['hull'], bevel=0.15)
    # collar around the turret well, turret
    prism('collar', mirror_x([(0, 18.6), (1.5, 18.6), (2.8, 21.8), (4.2, 22.2), (6.1, 17.4), (4.4, 9.0), (0, 9.0)]), 4.0, 8.0, M['hull'], bevel=0.2)
    prism('well', mirror_x([(0, 17.0), (1.2, 17.0), (2.4, 14.6), (2.8, 9.0), (0, 9.0)]), 8.0, 8.4, M['dark'], bevel=0.05)
    prism('turret', mirror_x([(0, 15.4), (0.9, 15.4), (1.7, 12.6), (1.7, 10.4), (0, 10.4)]), 8.4, 10.4, M['hull'], bevel=0.15)
    # arrowhead deck with the spine on it
    prism('deck', mirror_x([(0, 9.0), (4.4, 9.0), (6.1, 17.4), (9.8, 4.6), (12.2, -2.6), (5.4, -9.8), (2.4, -9.4), (1.8, -8.0), (0, -8.0)]), 4.0, 7.4, M['hull'], bevel=0.25)
    prism('spine', mirror_x([(0, 9.0), (2.8, 9.0), (2.8, -0.4), (1.6, -3.8), (0, -3.8)]), 7.4, 9.4, M['hull'], bevel=0.15)
    box('spinehatch', (0, 4.0, 9.6), (2.4, 5.6, 0.6), M['dark'], bevel=0.05)
    box('spinehatch_aft', (0, -0.8, 9.6), (2.4, 1.8, 0.6), M['dark'], bevel=0.05)
    prism('decktail', mirror_x([(0, -3.8), (1.6, -3.8), (2.4, -3.0), (3.4, -3.0), (3.6, -6.0), (2.2, -8.0), (0, -8.0)]), 7.4, 8.4, M['hull'], bevel=0.1)
    # open rear body: vee fuselage, stern with grille
    prism('vee', mirror_x([(0, -8.0), (1.8, -8.0), (2.7, -10.0), (2.7, -15.6), (1.0, -23.0), (0, -23.0)]), 2.0, 6.6, M['hull'], bevel=0.15)
    prism('veenotch', mirror_x([(0, -9.0), (1.5, -9.0), (0, -13.4)]), 6.6, 7.0, M['nozzle'], bevel=0.0)
    prism('stern', mirror_x([(0, -25.0), (2.5, -25.0), (2.5, -26.2), (3.6, -26.2), (6.2, -24.4), (6.2, -28.0), (5.0, -28.2), (3.4, -29.6), (0, -29.6)]), 0.0, 6.0, M['hull'], bevel=0.15)
    prism('sternplate', mirror_x([(0, -25.0), (1.9, -25.0), (1.9, -27.0), (1.0, -28.4), (0, -28.4)]), 6.0, 6.6, M['hull'], bevel=0.05)
    box('grille', (0, -30.8, 3.0), (6.4, 2.6, 3.0), M['nozzle'], bevel=0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.12):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cheek beside the cockpit head, rail, front gun
        part('cheek', [(3.2, 33.0), (5.2, 34.8), (7.7, 31.0), (7.8, 25.2), (7.2, 22.6), (6.1, 19.0), (4.2, 22.2), (3.4, 26.6)], 1.0, 6.4, 'hull', 0.2)
        part('cheekpanel', [(4.6, 30.8), (6.4, 29.4), (6.4, 26.4), (4.6, 25.0)], 6.4, 7.0, 'dark', 0.05)
        part('groove', [(1.6, 25.4), (3.1, 27.6), (3.4, 26.6), (3.4, 22.0), (2.8, 21.8), (1.5, 18.6), (1.3, 21.4)], 4.6, 5.0, 'nozzle', 0.0)
        box(f'gun_front_{n}', (s * 8.6, 26.6, 3.0), (0.7, 3.4, 0.6), M['nozzle'], bevel=0.0)
        # flank: edge plate with a hatch, bevel plate, side panel with a hexagonal field, dark edge, wing gun
        part('edge_fore', [(7.2, 22.6), (8.4, 25.2), (9.8, 22.0), (13.4, 11.0), (12.0, 10.2)], 1.0, 5.6, 'hull', 0.15)
        part('edgehatch', [(10.4, 14.4), (12.0, 13.8), (12.8, 11.6), (11.8, 10.6)], 5.6, 6.0, 'dark', 0.0)
        part('bevel', [(6.1, 19.0), (7.2, 22.6), (12.0, 10.2), (9.7, 5.2), (6.1, 17.4)], 2.0, 6.4, 'hull', 0.15)
        part('bevelseam', [(8.4, 10.6), (10.0, 15.2), (12.0, 10.2), (9.7, 5.2)], 6.4, 6.8, 'hull', 0.0)
        part('sidepanel', [(9.7, 5.2), (12.0, 10.2), (15.8, -0.8), (12.2, -2.6)], 2.0, 6.0, 'hull', 0.15)
        part('sidefield', [(11.0, 2.6), (12.4, 4.4), (14.0, 2.4), (14.9, -0.6), (12.0, -1.4)], 6.0, 6.6, 'dark', 0.05)
        part('edge_aft', [(12.0, 10.2), (13.4, 11.0), (17.9, -0.8), (15.8, -0.8)], 1.0, 5.4, 'dark', 0.1)
        box(f'gun_wing_{n}', (s * 16.3, 5.2, 3.0), (0.7, 3.6, 0.6), M['nozzle'], bevel=0.0)
        # deck: inner seam and chevron
        part('deckseam', [(2.8, 9.0), (4.4, 9.0), (4.9, -2.2), (3.4, -3.0), (2.4, -3.0), (2.8, -0.4)], 7.4, 7.9, 'hull', 0.0)
        part('chevron', [(10.0, 1.4), (11.2, -1.8), (6.2, -7.0), (5.6, -4.4)], 7.4, 8.0, 'hull', 0.05)
        # flank block behind the deck, machinery, side intake
        part('flank', [(10.6, -4.4), (12.2, -2.6), (15.8, -0.8), (17.9, -0.8), (17.4, -7.0), (15.8, -10.0), (13.0, -7.6), (10.6, -9.6)], 1.0, 5.4, 'hull', 0.15)
        part('flankrecess', [(11.6, -6.8), (14.4, -4.2), (15.0, -5.4), (14.0, -7.4), (13.0, -7.6), (11.6, -8.6)], 5.4, 5.8, 'dark', 0.0)
        part('machinery', [(5.4, -9.8), (10.6, -4.4), (10.6, -9.6), (8.4, -12.6), (6.2, -12.2)], 1.0, 5.0, 'nozzle', 0.05)
        part('intake', [(17.4, -7.0), (19.3, -8.4), (19.4, -13.0), (17.2, -11.0), (15.8, -10.0)], 0.0, 4.0, 'dark', 0.1)
        # inner fin in two plates
        part('innerfin_fore', [(6.2, -12.2), (5.2, -13.0), (3.0, -18.6), (2.5, -20.2), (7.2, -20.2), (7.4, -17.8), (6.8, -14.4)], 2.0, 7.4, 'hull', 0.15)
        part('innerfin_aft', [(2.5, -20.2), (7.2, -20.2), (6.8, -23.4), (3.6, -26.2), (2.5, -26.2)], 2.0, 7.0, 'hull', 0.15)
        # engine pod: yoke, main plate, inner side with its window, tail with a hatch, outer radiators
        part('yoke', [(6.2, -12.2), (8.4, -12.6), (11.8, -8.2), (13.0, -7.6), (15.2, -9.6), (12.8, -10.2), (9.8, -13.8), (8.0, -16.8), (7.2, -15.4)], 2.0, 6.6, 'hull', 0.1)
        part('pod_main', [(12.8, -10.2), (15.2, -9.6), (16.4, -11.0), (16.4, -17.0), (17.4, -18.2), (17.4, -22.4), (16.2, -25.4), (14.8, -23.0), (12.7, -26.6), (10.2, -26.6), (9.8, -24.8), (9.8, -13.8)],
             0.0, 8.4, 'hull', 0.2)
        part('podbase', [(14.0, -9.0), (17.0, -9.0), (18.4, -13.0), (18.4, -23.6), (15.6, -26.0), (13.0, -22.0)], -1.0, 0.8, 'dark', 0.0)
        part('podseam', [(11.0, -14.4), (13.4, -12.2), (14.8, -12.2), (14.8, -20.4), (12.4, -24.6), (11.0, -24.6)], 8.4, 8.9, 'hull', 0.05)
        part('pod_in', [(8.2, -18.4), (9.8, -16.4), (9.8, -24.8), (10.2, -26.6), (12.7, -26.6), (13.0, -30.4), (9.2, -31.0), (8.2, -28.0)], 0.0, 7.0, 'hull', 0.15)
        part('podwindow', [(8.8, -19.4), (9.8, -17.6), (9.8, -22.6), (8.8, -21.4)], 7.0, 7.4, 'nozzle', 0.0)
        part('pod_tail', [(8.2, -28.0), (9.2, -31.0), (13.0, -30.4), (14.8, -30.4), (14.2, -34.0), (10.6, -36.6), (9.4, -36.4), (8.4, -33.0)], 0.0, 6.0, 'hull', 0.15)
        part('podhatch', [(10.8, -31.8), (12.6, -32.4), (12.0, -34.0), (10.4, -33.2)], 6.0, 6.4, 'nozzle', 0.0)
        part('podradiator', [(12.7, -26.6), (14.8, -23.0), (16.2, -25.4), (16.2, -29.0), (15.8, -31.8), (14.8, -31.8), (14.8, -30.4), (13.0, -30.4)], 0.0, 5.0, 'dark', 0.1)
        # stub wing with an open bay, tip and lower radiator
        part('wing', [(16.4, -11.0), (17.2, -11.0), (21.0, -15.0), (23.5, -16.6), (23.5, -19.2), (20.2, -22.4), (17.0, -24.8), (17.4, -18.2), (16.4, -17.0)], 1.0, 4.4, 'hull', 0.12)
        part('wingbay', [(17.8, -17.8), (20.0, -18.6), (20.0, -20.8), (17.8, -21.8)], 4.4, 4.8, 'nozzle', 0.0)
        part('wingtip', [(20.8, -15.0), (23.5, -16.6), (23.5, -19.2), (20.8, -18.4)], 4.4, 5.2, 'dark', 0.05)
        part('radiator', [(17.0, -24.8), (20.2, -22.4), (19.6, -25.6), (16.2, -28.8), (16.2, -25.4)], 0.0, 3.0, 'dark', 0.05)
        # stern: shaded side, clamp, tail fin on its strut
        part('sternside', [(6.2, -24.4), (7.4, -23.0), (8.2, -26.0), (9.0, -29.8), (7.8, -29.2), (6.6, -30.6), (4.9, -30.6), (5.0, -28.2), (6.2, -28.0)], 0.0, 3.6, 'dark', 0.05)
        box(f'clamp_{n}', (s * 4.2, -31.0, 3.4), (2.0, 3.4, 3.0), M['hull'], bevel=0.1)
        part('strut', [(4.8, -31.6), (5.2, -31.6), (6.2, -34.6), (5.5, -34.8)], 3.0, 4.0, 'nozzle', 0.0)
        part('tailfin', [(5.5, -34.2), (6.2, -34.2), (8.0, -36.8), (12.1, -40.6), (11.0, -41.2), (7.0, -39.8), (6.2, -38.8), (6.0, -37.4), (5.5, -37.4)], 3.0, 4.6, 'hull', 0.05)
        part('tailfinpanel', [(7.2, -37.0), (10.4, -39.8), (7.2, -38.8)], 4.6, 5.0, 'dark', 0.0)
    sides(side)
    return {'length': 82.5, 'span': 47.0}


def plate(name, outline, z0, z1, m, bevel=0.2):
    """Flat part with an arbitrary (not mirrored) plan outline."""
    return prism(name, outline, z0, z1, m, bevel=bevel)


def sides(fn):
    """Call fn(s, side) for the right (s = 1) and left (s = -1) side."""
    for s, side in ((1, 'R'), (-1, 'L')):
        fn(s, side)


def rsi_zeus_mk2_cl(M):
    """RSI Zeus Mk II CL, 46 m. Long glazed cockpit between two gun prongs, wedge wing with a dark leading edge and a
    rear spar, dorsal turret in a channel, open tractor bays beside the fuselage, nacelles with swept tips."""
    prism('keel', mirror_x([(0, 16.0), (3.0, 12.0), (5.0, -2.0), (3.0, -18.0), (0, -19.0)]), -3.0, 1.0, M['dark'], bevel=0.3, top_inset=-0.3)
    prism('wing', mirror_x([(0, 16.8), (2.0, 16.8), (2.9, 16.2), (3.8, 16.6), (5.0, 13.0), (7.2, 5.0), (8.6, 0.0), (10.4, -7.6), (10.3, -10.2), (4.2, -6.6), (0, -6.6)]), 0.0, 3.6, M['dark'], bevel=0.2)
    # cockpit, forward fuselage with the turret channel
    prism('cockpit', mirror_x([(0, 23.0), (1.1, 23.0), (1.8, 18.6), (1.95, 16.6), (0, 16.6)]), 1.0, 5.4, M['glass'], bevel=0.15)
    prism('cockpitroof', mirror_x([(0, 21.8), (0.8, 21.8), (1.2, 17.8), (0, 17.8)]), 5.4, 6.0, M['glass'], bevel=0.05)
    prism('fuselage', mirror_x([(0, 16.6), (1.95, 16.6), (2.1, 9.0), (1.9, 3.6), (2.0, -1.0), (2.2, -5.2), (1.8, -6.2), (0, -6.2)]), 1.0, 6.0, M['hull'], bevel=0.15)
    prism('channel', mirror_x([(0, 13.8), (0.8, 13.8), (1.5, 9.0), (1.5, 0.2), (0, 0.2)]), 6.0, 6.4, M['dark'], bevel=0.0)
    prism('turret', mirror_x([(0, 5.6), (1.0, 5.6), (1.0, 2.4), (1.4, 1.8), (1.4, 0.2), (0, 0.2)]), 6.4, 7.6, M['hull'], bevel=0.1)
    box('turretgun', (0, 8.6, 7.0), (0.9, 6.0, 0.9), M['nozzle'], bevel=0.05)
    box('fuselagehatch', (0, -3.2, 6.2), (1.3, 3.0, 0.5), M['dark'], bevel=0.05)
    # rear fuselage with two bays
    prism('rear', mirror_x([(0, -6.2), (1.8, -6.2), (2.2, -5.2), (3.4, -5.8), (4.2, -6.6), (4.2, -14.0), (4.2, -16.8), (3.3, -19.0), (3.0, -21.0), (0, -21.0)]), 0.0, 5.0, M['hull'], bevel=0.15)
    prism('bay', mirror_x([(0, -6.2), (1.8, -6.2), (1.8, -12.4), (1.4, -13.4), (0, -13.4)]), 5.0, 5.4, M['dark'], bevel=0.0)
    box('bayrib', (0, -9.8, 5.8), (0.9, 7.2, 0.8), M['hull'], bevel=0.05)
    prism('aftbay', mirror_x([(0, -14.4), (1.7, -14.4), (1.9, -19.4), (0, -19.4)]), 5.0, 5.4, M['dark'], bevel=0.0)
    box('aftbayrib', (0, -16.9, 5.6), (1.5, 5.0, 0.6), M['hull'], bevel=0.05)
    prism('transom', mirror_x([(0, -19.9), (3.2, -19.9), (3.0, -21.0), (0, -21.0)]), 5.0, 5.4, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.1):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # gun beside the cockpit, dark leading edge that ends in the prong
        box(f'gun_{n}', (s * 2.7, 20.2, 2.4), (0.4, 3.6, 0.4), M['nozzle'], bevel=0.0)
        box(f'gunbody_{n}', (s * 2.75, 18.4, 2.4), (0.9, 2.4, 1.0), M['dark'], bevel=0.0)
        part('leadingedge', [(3.6, 21.0), (4.3, 19.4), (6.0, 13.2), (8.0, 6.0), (8.9, 2.8), (9.3, 0.0), (9.4, -1.8), (10.9, -7.6), (10.4, -7.6), (8.9, -2.0), (8.6, 0.0), (7.2, 5.0), (5.0, 13.0), (3.8, 16.6), (3.4, 19.4)],
             0.0, 3.0, 'nozzle', 0.05)
        part('necktrim', [(1.95, 16.6), (2.9, 16.4), (3.0, 14.4), (2.1, 13.8)], 1.0, 4.0, 'nozzle', 0.0)
        # wing: front plate, cross beam, middle plate with a hatch, edge plate, rear plate, spar with its slot
        part('wing_fore', [(3.0, 14.4), (3.2, 15.6), (3.8, 16.6), (5.0, 13.0), (6.9, 6.0), (5.4, 5.7), (2.4, 8.6), (2.1, 9.0), (2.1, 13.8)], 1.0, 4.6, 'hull', 0.12)
        part('wing_beam', [(2.1, 9.0), (2.4, 8.6), (5.4, 5.7), (6.9, 6.0), (7.2, 4.9), (2.0, 3.2)], 1.0, 5.2, 'hull', 0.12)
        part('wing_mid', [(2.0, 3.2), (6.2, 4.6), (7.4, -0.8), (2.0, -0.9)], 1.0, 4.6, 'hull', 0.12)
        part('winghatch', [(4.8, 2.4), (6.0, 2.4), (6.7, 0.0), (5.4, 0.0)], 4.6, 5.0, 'dark', 0.0)
        part('wing_edge', [(6.2, 4.6), (7.2, 4.9), (8.6, 0.0), (8.9, -2.0), (8.0, -2.0), (7.4, -0.8)], 1.0, 4.2, 'hull', 0.1)
        part('wing_rear', [(2.0, -0.9), (7.4, -0.8), (8.0, -2.0), (8.9, -2.0), (10.4, -7.6), (4.0, -3.4), (2.1, -3.4)], 1.0, 4.4, 'hull', 0.12)
        part('spar', [(2.1, -3.4), (4.0, -3.4), (10.4, -7.6), (10.3, -10.2), (4.2, -6.6), (2.2, -5.2)], 1.0, 5.4, 'hull', 0.12)
        part('sparslot', [(3.6, -3.9), (4.4, -3.8), (6.8, -5.4), (6.4, -6.0)], 5.4, 5.7, 'nozzle', 0.0)
        # rear fuselage: side cover and vent
        part('sidecover', [(2.4, -5.8), (3.4, -5.9), (3.4, -8.8), (2.4, -9.8)], 5.0, 5.4, 'hull', 0.0)
        part('sidevent', [(2.5, -13.0), (3.4, -13.0), (3.4, -17.0), (2.5, -17.8)], 5.0, 5.4, 'dark', 0.0)
        # tractor bay with diagonal ribs, grey fin behind it, vent block
        part('baydoor', [(4.2, -6.6), (8.0, -8.8), (7.9, -13.8), (4.3, -17.2)], 0.0, 3.4, 'hull', 0.05)
        part('bayrib_fore', [(4.3, -9.6), (6.0, -7.8), (7.6, -8.6), (4.3, -12.0)], 3.4, 3.9, 'dark', 0.0)
        part('bayrib_aft', [(4.3, -14.2), (7.9, -10.8), (7.9, -13.0), (4.3, -16.6)], 3.4, 3.9, 'dark', 0.0)
        part('lowerfin', [(4.3, -17.2), (7.7, -14.0), (7.7, -20.4), (6.9, -21.0), (6.4, -23.0), (5.6, -23.0), (5.4, -20.6), (4.4, -18.2)], 0.0, 2.6, 'hull', 0.1)
        part('ventblock', [(8.0, -8.8), (10.3, -10.2), (10.1, -11.6), (7.9, -13.8)], 0.0, 4.0, 'nozzle', 0.05)
        # rear wing with its dark trailing edge
        part('rearwing', [(7.7, -14.0), (10.1, -11.6), (10.2, -15.0), (12.4, -15.4), (9.9, -16.6), (7.7, -18.6)], 0.0, 4.0, 'hull', 0.1)
        part('nacellebase', [(9.6, -9.8), (10.9, -9.8), (10.9, -15.2), (9.6, -14.8)], -0.6, 0.6, 'dark', 0.0)
        part('trailingedge', [(7.7, -18.6), (9.9, -16.6), (12.4, -15.4), (8.2, -20.2), (7.7, -20.4)], 0.0, 3.0, 'dark', 0.05)
        # nacelle with hatch and exhaust hood, swept tip on a dark root
        part('nacelle', [(10.4, -7.6), (12.3, -8.4), (12.8, -9.6), (12.7, -12.8), (12.4, -15.4), (10.2, -15.0), (10.3, -10.2)], 0.0, 5.8, 'hull', 0.15)
        box(f'nacellehatch_{n}', (s * 11.5, -10.6, 6.0), (0.9, 1.9, 0.5), M['dark'], bevel=0.0)
        part('hood', [(10.8, -14.0), (11.1, -12.8), (12.0, -12.8), (12.4, -14.0)], 5.8, 6.2, 'nozzle', 0.0)
        part('tiproot', [(12.7, -9.2), (13.1, -8.8), (13.9, -10.6), (13.9, -16.4), (13.6, -17.6), (13.1, -17.2), (12.6, -15.2)], 0.0, 4.4, 'dark', 0.05)
        part('tip', [(13.1, -8.8), (17.0, -17.8), (16.2, -18.6), (13.9, -17.0), (13.9, -10.6)], 0.0, 3.0, 'hull', 0.05)
        part('tipslot', [(14.4, -12.8), (15.5, -15.6), (14.4, -15.2)], 3.0, 3.4, 'nozzle', 0.0)
    sides(side)
    return {'length': 46.0, 'span': 34.2}


def rsi_meteor(M):
    """RSI Meteor, 30 m, the armed sister of the Mantis. Glazed nose, long spine, angular side wings with a missile bay
    and one long gun each, tapering waist, two outer engine nacelles and two blade-like tail booms."""
    prism('hull', mirror_x([(0, 12.0), (2.2, 12.0), (3.0, 10.0), (4.4, 10.2), (5.8, 9.2), (6.9, 7.8), (8.5, 6.3), (8.7, 5.8), (8.7, 2.8), (8.1, 1.2), (6.9, -0.4),
                            (6.0, -1.6), (5.8, -3.6), (5.3, -5.2), (4.6, -6.6), (2.7, -6.6), (2.5, -8.4), (1.6, -8.9), (1.0, -10.0), (0, -10.0)]), 0.0, 2.6, M['dark'], bevel=0.1)
    prism('glass', mirror_x([(0, 15.0), (1.3, 15.0), (1.7, 14.2), (2.6, 11.2), (1.8, 10.2), (0, 10.2)]), 0.6, 4.0, M['glass'], bevel=0.1)
    prism('glassroof', mirror_x([(0, 14.2), (0.9, 14.2), (1.5, 11.3), (0, 11.3)]), 4.0, 4.4, M['glass'], bevel=0.0)
    prism('spine', mirror_x([(0, 10.2), (1.0, 10.2), (1.6, 9.0), (1.6, 0.0), (1.2, -2.2), (1.2, -4.2), (0, -4.2)]), 1.0, 5.0, M['hull'], bevel=0.1)
    box('spinehatch', (0, 4.6, 5.1), (1.5, 6.4, 0.4), M['dark'], bevel=0.0)
    box('spinehatch_aft', (0, -1.4, 5.1), (1.1, 3.2, 0.4), M['dark'], bevel=0.0)
    prism('aftbody', mirror_x([(0, -4.2), (1.2, -4.2), (2.6, -3.2), (2.8, -6.0), (2.5, -8.4), (1.6, -8.9), (1.0, -10.0), (0, -10.0)]), 0.5, 4.2, M['hull'], bevel=0.1)
    prism('tailhatch', mirror_x([(0, -6.8), (0.8, -6.8), (1.0, -9.4), (0, -9.4)]), 4.2, 4.6, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.07):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # neck and rail beside the spine
        part('neck', [(1.6, 9.0), (1.0, 10.2), (1.8, 10.2), (2.6, 11.2), (3.0, 10.0), (3.0, 8.8), (2.1, 8.8)], 0.5, 3.4, 'hull')
        part('rail', [(2.1, 8.8), (3.0, 8.8), (4.2, 7.6), (3.6, 6.6), (3.5, 2.4), (2.8, 1.8), (2.1, 2.8)], 0.8, 4.4, 'hull')
        part('railpod', [(2.8, 1.8), (3.5, 2.4), (4.1, 0.0), (3.4, -2.8), (2.8, -5.0), (2.6, -3.2), (1.9, -0.8)], 0.8, 4.0, 'hull')
        # wing: missile bay plate, slot, outer plate with a hatch, rear plate with its trailing edge
        part('wing_in', [(4.2, 10.0), (4.5, 10.3), (5.8, 9.1), (5.8, 3.4), (4.6, 2.6), (4.1, 0.0), (3.6, 2.4), (3.7, 6.6), (4.2, 7.6)], 0.6, 3.8, 'hull')
        box(f'missilebay_{n}', (s * 4.9, 6.2, 3.9), (0.8, 4.6, 0.3), M['dark'], bevel=0.0)
        part('wing_out', [(6.2, 7.8), (6.9, 7.8), (8.5, 6.3), (8.7, 5.8), (8.7, 2.8), (8.2, 2.2), (6.2, 3.0)], 0.6, 3.8, 'hull')
        part('winghatch', [(6.8, 6.4), (7.3, 6.0), (7.9, 5.0), (7.9, 3.4), (6.8, 3.4)], 3.8, 4.1, 'dark', 0.0)
        part('wing_rear', [(4.6, 2.6), (5.8, 3.4), (6.2, 3.0), (8.2, 2.2), (4.6, -2.4), (3.4, -2.8), (4.1, 0.0)], 0.6, 3.6, 'hull')
        box(f'wingslot_{n}', (s * 5.4, 0.6, 3.7), (0.5, 1.6, 0.3), M['nozzle'], bevel=0.0)
        part('wing_edge', [(8.2, 2.2), (8.7, 2.8), (8.1, 1.2), (6.9, -0.4), (4.7, -3.1), (3.4, -3.4), (3.4, -2.8), (4.6, -2.4)], 0.6, 3.2, 'dark', 0.0)
        part('waist', [(3.4, -3.4), (4.7, -3.1), (6.0, -1.6), (5.8, -3.6), (5.3, -5.4), (4.4, -6.4), (2.8, -6.4), (2.8, -5.0)], 0.4, 3.0, 'hull')
        # guns
        box(f'gun_{n}', (s * 6.35, 10.0, 3.0), (0.85, 4.4, 0.9), M['nozzle'], bevel=0.05)
        box(f'smallgun_{n}', (s * 3.9, 9.8, 2.0), (0.4, 1.8, 0.4), M['nozzle'], bevel=0.0)
        # engine nacelle with its front lip, hatch and exhaust boom, strut to the hull
        part('strut', [(4.6, -5.6), (5.5, -5.4), (5.6, -10.2), (4.8, -9.8), (4.5, -7.0)], 0.0, 2.2, 'dark', 0.0)
        part('nacelle', [(5.3, -6.0), (6.2, -5.6), (6.8, -5.7), (8.2, -6.8), (8.2, -10.6), (6.6, -12.2), (5.4, -12.4), (5.6, -9.0)], 0.0, 4.2, 'hull')
        part('nacellelip', [(5.6, -6.0), (6.2, -5.6), (6.8, -5.7), (8.2, -6.8), (8.2, -7.6), (6.8, -6.7), (5.7, -6.9)], 4.2, 4.6, 'dark', 0.0)
        part('nacellehatch', [(6.8, -9.6), (8.2, -8.4), (8.2, -10.0), (6.8, -11.2)], 4.2, 4.5, 'dark', 0.0)
        part('exhaust', [(5.5, -12.2), (6.6, -12.2), (6.3, -13.4), (6.3, -15.0), (5.6, -15.0), (5.6, -13.4)], 0.8, 2.6, 'nozzle', 0.05)
        # tail boom
        part('boom', [(2.8, -6.4), (4.4, -6.4), (4.7, -10.0), (4.3, -11.2), (4.2, -12.6), (3.4, -13.6), (2.5, -14.9), (2.4, -12.6), (2.6, -9.6)], 0.4, 2.8, 'hull')
        part('boompanel', [(3.1, -8.0), (4.2, -8.0), (4.2, -10.2), (3.8, -12.4), (3.1, -13.2)], 2.8, 3.1, 'dark', 0.0)
    sides(side)
    return {'length': 30.0, 'span': 17.4}


def rsi_mantis(M):
    """RSI Mantis, 30 m. Blunt nose with the canopy behind it, large angular side wings, open frame with the quantum
    generator in the middle, two outer engine nacelles and two blade-like tail booms."""
    prism('hull', mirror_x([(0, 12.0), (2.2, 12.0), (3.0, 10.4), (4.2, 8.6), (4.5, 9.8), (8.0, 6.8), (8.7, 6.0), (8.7, 2.4), (8.0, 0.8), (6.2, -1.4), (6.1, -3.0),
                            (5.7, -3.8), (5.9, -6.0), (3.6, -6.0), (3.2, -4.4), (2.4, -5.0), (0, -5.0)]), 0.0, 2.4, M['dark'], bevel=0.1)
    # nose, canopy, back plate
    prism('nose', mirror_x([(0, 15.0), (1.3, 15.0), (1.7, 14.2), (2.2, 12.0), (1.4, 11.6), (0, 11.6)]), 0.4, 3.0, M['hull'], bevel=0.1)
    box('noseslot', (0, 13.5, 3.1), (1.7, 0.9, 0.4), M['dark'], bevel=0.0)
    prism('canopy', mirror_x([(0, 12.1), (0.8, 11.9), (1.6, 10.2), (1.5, 8.5), (0.9, 7.2), (0, 7.2)]), 1.0, 4.6, M['glass'], bevel=0.12)
    prism('back', mirror_x([(0, 7.2), (0.9, 7.2), (1.5, 8.5), (2.0, 8.0), (2.0, 2.2), (0, 2.2)]), 1.0, 4.0, M['hull'], bevel=0.1)
    box('backrail', (0, 4.6, 4.1), (0.8, 3.4, 0.4), M['dark'], bevel=0.0)
    # quantum generator frame
    prism('frame', mirror_x([(0, 2.2), (2.0, 2.2), (2.8, 0.0), (0, 0.0)]), 1.0, 3.2, M['nozzle'], bevel=0.0)
    prism('framecore', mirror_x([(0, 1.8), (1.0, 1.8), (1.0, 0.6), (0, 0.6)]), 3.2, 3.8, M['hull'], bevel=0.05)
    box('crossbar', (0, -0.3, 3.6), (6.4, 0.7, 0.8), M['hull'], bevel=0.05)
    prism('generator', mirror_x([(0, -0.6), (1.8, -0.6), (2.0, -4.6), (0, -4.6)]), 1.0, 3.2, M['dark'], bevel=0.05)
    prism('generatorcore', mirror_x([(0, -1.0), (1.2, -1.0), (0.8, -3.0), (0, -3.0)]), 3.2, 3.8, M['hull'], bevel=0.05)
    prism('aftblock', mirror_x([(0, -4.6), (2.0, -4.6), (2.6, -5.0), (2.4, -7.0), (1.6, -7.6), (1.4, -9.6), (0.8, -10.1), (0, -10.1)]), 0.6, 3.4, M['hull'], bevel=0.1)
    prism('afthatch', mirror_x([(0, -6.8), (0.9, -6.8), (0.9, -9.2), (0, -9.2)]), 3.4, 3.7, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.07):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # neck beside the canopy, rail along the hull
        part('neck', [(2.2, 12.0), (2.7, 11.4), (3.0, 11.0), (3.1, 9.8), (2.2, 9.0), (2.0, 8.0), (1.5, 8.5), (1.6, 10.2), (0.8, 11.9), (1.4, 12.1)], 0.6, 3.6, 'hull')
        part('rail', [(2.2, 9.0), (3.1, 9.8), (4.2, 8.6), (4.2, 7.4), (3.6, 6.6), (3.5, 2.6), (4.2, 0.6), (3.4, -2.0), (2.8, 0.0), (2.0, 2.2), (2.0, 8.0)], 0.8, 3.6, 'dark')
        box(f'railslot_{n}', (s * 2.7, 4.8, 3.7), (0.5, 3.6, 0.3), M['nozzle'], bevel=0.0)
        # wing: gun bay, leading plate, main plate with a mark-free seam, rear plate
        part('gunbay', [(4.2, 9.9), (4.5, 9.9), (5.7, 8.6), (5.9, 6.6), (4.5, 7.5), (4.2, 7.4)], 0.8, 3.4, 'nozzle', 0.0)
        part('wing_fore', [(4.3, 10.3), (4.7, 10.3), (8.0, 6.9), (8.4, 6.4), (5.9, 6.6), (5.7, 8.6), (4.5, 9.9)], 0.6, 4.4, 'hull')
        part('wing_main', [(3.6, 6.6), (4.5, 7.5), (5.9, 6.6), (8.4, 6.4), (8.7, 6.0), (8.7, 4.0), (7.8, 4.0), (5.0, 0.8), (4.2, 0.6), (3.5, 2.6)], 0.6, 4.0, 'hull')
        part('winghatch', [(6.4, 5.4), (7.6, 5.2), (7.0, 4.0), (6.0, 3.4)], 4.0, 4.3, 'dark', 0.0)
        part('wing_rear', [(5.0, 0.8), (7.8, 4.0), (8.7, 4.0), (8.7, 2.4), (8.0, 0.8), (6.2, -1.4), (6.1, -3.0), (4.6, -2.4), (3.4, -2.0), (4.2, 0.6)], 0.6, 3.6, 'hull')
        part('waist', [(3.4, -2.0), (4.6, -2.4), (6.1, -3.0), (5.7, -3.8), (5.9, -6.0), (5.0, -6.8), (4.4, -6.6), (3.6, -4.2)], 0.4, 3.2, 'hull')
        # tail boom in two blades
        part('boom_in', [(3.4, -2.6), (3.8, -4.0), (4.4, -6.6), (3.8, -8.0), (3.2, -11.0), (2.8, -13.6), (2.6, -12.6), (2.6, -10.0), (3.0, -7.0), (3.4, -4.6)], 0.4, 2.8, 'hull', 0.04)
        part('boom_out', [(4.4, -6.6), (5.0, -6.8), (5.2, -9.4), (4.6, -10.0), (4.3, -12.0), (4.2, -13.4), (3.4, -14.2), (2.4, -15.0), (2.3, -14.0), (2.8, -13.6), (3.2, -11.0), (3.8, -8.0)], 0.4, 2.4, 'dark', 0.04)
        # engine nacelle with its front plate, dark rear edge and exhaust boom
        part('nacelle', [(5.2, -6.6), (6.3, -5.8), (6.9, -5.9), (8.2, -7.0), (8.4, -7.6), (8.4, -8.8), (8.1, -10.6), (7.0, -12.0), (6.6, -12.6), (5.4, -12.0), (5.3, -9.0)], 0.0, 4.0, 'hull')
        part('nacelleplate', [(5.6, -7.6), (6.4, -6.6), (7.0, -6.6), (8.0, -7.6), (7.8, -8.8), (6.6, -10.2), (5.8, -10.2)], 4.0, 4.4, 'hull', 0.0)
        part('nacelleedge', [(8.4, -8.8), (8.1, -10.6), (7.0, -12.0), (6.5, -11.2)], 4.0, 4.3, 'dark', 0.0)
        part('exhaust', [(5.4, -12.0), (6.6, -12.6), (6.6, -13.2), (6.2, -13.6), (6.2, -15.0), (5.5, -15.0), (5.5, -13.0)], 0.8, 2.6, 'nozzle', 0.04)
    sides(side)
    return {'length': 30.0, 'span': 17.4}


def rsi_scorpius(M):
    """RSI Scorpius, 24 m. Two nose prongs beside a narrow canopy, compact hull with the remote turret, engine plates
    with long rear guns, wide swept wings with a dark outer plate and a flap."""
    prism('hull', mirror_x([(0, 9.6), (1.0, 9.6), (2.4, 9.0), (3.2, 6.6), (3.9, 5.2), (4.2, 3.8), (6.0, 1.2), (6.0, -2.8), (3.6, -6.4), (2.0, -6.4), (1.6, -5.6), (0, -5.6)]),
          0.0, 2.0, M['dark'], bevel=0.05)
    prism('cockpit', mirror_x([(0, 10.5), (0.9, 10.5), (1.0, 8.2), (1.2, 6.2), (0, 6.2)]), 0.6, 2.8, M['hull'], bevel=0.05)
    prism('glass', mirror_x([(0, 10.5), (0.42, 10.5), (0.5, 8.0), (0.42, 6.8), (0, 6.8)]), 2.8, 3.4, M['glass'], bevel=0.05)
    prism('back', mirror_x([(0, 6.2), (1.2, 6.2), (1.4, 4.6), (2.1, 3.2), (1.9, 0.0), (0, 0.0)]), 0.6, 3.4, M['hull'], bevel=0.08)
    prism('turret', mirror_x([(0, 4.4), (0.5, 4.2), (0.9, 2.2), (0.9, 0.4), (0, 0.4)]), 3.4, 4.2, M['dark'], bevel=0.05)
    box('turretgun', (0, 2.8, 4.3), (0.5, 2.6, 0.3), M['nozzle'], bevel=0.0)
    prism('tail', mirror_x([(0, 0.0), (1.9, 0.0), (1.7, -5.6), (1.4, -7.8), (1.0, -8.1), (0, -8.1)]), 0.4, 3.0, M['hull'], bevel=0.08)
    prism('tailrail', mirror_x([(0, -0.6), (0.7, -2.4), (0.7, -8.1), (0, -8.1)]), 3.0, 3.4, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.06):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # prong, cheek, side plate
        part('prong', [(1.0, 11.2), (1.35, 12.1), (1.8, 11.0), (2.2, 9.8), (1.2, 8.0), (0.9, 9.4)], 0.6, 2.6, 'dark', 0.0)
        part('cheek', [(2.2, 9.8), (2.5, 9.2), (3.0, 7.0), (2.7, 5.8), (2.1, 3.2), (1.4, 4.6), (1.2, 6.2), (1.2, 8.0)], 0.6, 3.0, 'hull')
        part('sideplate', [(3.0, 7.0), (3.5, 6.2), (4.2, 4.2), (3.4, 2.9), (2.3, 1.6), (2.1, 3.2), (2.7, 5.8)], 0.6, 2.6, 'dark')
        # engine plate with its front and rear edge, vent, slot, rear gun
        part('engine', [(2.3, 1.6), (3.4, 2.9), (4.2, 2.4), (6.0, 1.0), (6.1, -2.6), (5.8, -3.2), (3.8, -5.8), (3.4, -6.8), (2.3, -6.8)], 0.4, 3.4, 'hull', 0.08)
        part('engine_front', [(3.4, 2.9), (4.2, 4.0), (6.2, 1.6), (6.4, 0.0), (6.0, 1.0), (4.2, 2.4)], 0.4, 2.8, 'dark', 0.0)
        part('engine_rear', [(6.1, -2.6), (6.1, -4.9), (5.6, -4.9), (4.0, -6.9), (3.4, -7.6), (3.4, -6.8), (3.8, -5.8), (5.8, -3.2)], 0.4, 2.6, 'dark', 0.0)
        part('vent', [(2.3, -2.8), (2.9, -3.2), (2.9, -4.4), (2.5, -6.8), (2.3, -6.8)], 3.4, 3.7, 'dark', 0.0)
        part('panel', [(3.4, 1.2), (5.2, 0.4), (5.2, -2.0), (3.4, -3.6)], 3.4, 3.7, 'hull', 0.0)
        box(f'gunmount_{n}', (s * 2.85, -7.2, 1.8), (1.1, 1.2, 1.2), M['nozzle'], bevel=0.0)
        box(f'gun_{n}', (s * 2.75, -9.4, 1.8), (0.6, 3.6, 0.6), M['nozzle'], bevel=0.0)
        # wing: root, dark outer plate with a slot, light rear strip, flap
        part('wing_root', [(6.1, 0.2), (6.4, 0.0), (6.9, -0.9), (7.4, -2.4), (8.2, -5.6), (8.0, -6.3), (7.4, -6.0), (6.1, -4.9)], 0.6, 2.6, 'hull')
        part('wing_outer', [(6.4, 0.0), (13.4, -7.8), (14.2, -8.0), (15.0, -8.9), (14.8, -10.6), (13.6, -10.3), (8.2, -5.6), (7.4, -2.4), (6.9, -0.9)], 0.6, 2.2, 'dark')
        part('wing_slot', [(9.4, -5.0), (10.0, -5.0), (12.8, -8.2), (12.2, -8.2)], 2.2, 2.5, 'hull', 0.0)
        part('wing_strip', [(8.2, -5.6), (13.6, -10.3), (14.8, -10.6), (14.4, -11.4), (10.1, -8.1), (8.0, -6.3)], 0.6, 2.4, 'hull', 0.0)
        part('flap', [(10.1, -8.1), (10.3, -9.2), (14.0, -11.8), (14.7, -12.1), (14.8, -10.6), (14.4, -11.4)], 0.6, 1.8, 'dark', 0.0)
    sides(side)
    return {'length': 24.0, 'span': 30.0}


def rsi_aurora_mk1_cl(M):
    """RSI Aurora Mk I CL, 18 m. Pointed nose with the canopy, slim neck with two cheek pods, small foreplanes, cargo
    box on the back, broad wings with an armour band, two long engine tubes."""
    prism('hull', mirror_x([(0, 8.0), (0.8, 8.0), (1.25, 7.0), (1.25, 5.8), (1.1, 3.4), (1.1, 2.2), (2.3, 1.2), (3.1, 1.2), (3.6, -1.6), (3.4, -5.6), (2.0, -6.5),
                            (1.4, -7.2), (0, -7.2)]), 0.0, 1.0, M['dark'], bevel=0.05)
    prism('nose', mirror_x([(0, 9.1), (0.5, 8.5), (0.9, 8.2), (0.6, 7.5), (0, 7.8)]), 0.2, 1.8, M['hull'], bevel=0.05)
    prism('canopy', mirror_x([(0, 7.8), (0.6, 7.5), (0.8, 6.6), (0.6, 6.0), (0, 6.0)]), 0.4, 2.4, M['glass'], bevel=0.08)
    prism('neck', mirror_x([(0, 6.0), (0.6, 6.0), (1.2, 5.9), (1.1, 3.4), (0, 3.4)]), 0.4, 2.0, M['hull'], bevel=0.05)
    prism('cargobox', mirror_x([(0, 3.5), (0.4, 3.4), (0.65, 2.6), (0.55, 1.4), (0.38, 0.5), (0, 0.5)]), 1.0, 2.8, M['hull'], bevel=0.05)
    prism('slot', mirror_x([(0, 0.5), (0.38, 0.5), (0.9, -0.5), (0.9, -7.2), (0, -7.2)]), 1.0, 1.4, M['nozzle'], bevel=0.0)
    prism('spine', mirror_x([(0, 0.0), (0.22, -0.8), (0.3, -4.4), (0.5, -4.8), (0.5, -7.2), (0, -7.2)]), 1.4, 2.2, M['hull'], bevel=0.03)
    prism('tail', mirror_x([(0, -7.2), (1.0, -7.2), (1.55, -7.5), (1.5, -8.5), (1.1, -8.5), (0.9, -8.0), (0.4, -8.2), (0.12, -9.0), (0, -9.0)]), 0.2, 1.6, M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.04):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('canopyframe', [(0.9, 8.2), (1.35, 7.2), (1.35, 5.9), (0.6, 6.0), (0.8, 6.6), (0.6, 7.5)], 0.3, 1.9, 'hull')
        box(f'neckslot_{n}', (s * 0.48, 4.7, 2.1), (0.4, 1.2, 0.3), M['nozzle'], bevel=0.0)
        part('cheekpod', [(1.2, 5.9), (1.6, 5.9), (1.8, 4.8), (1.8, 4.0), (1.5, 3.6), (1.15, 3.8)], 0.2, 1.6, 'hull')
        part('foreplane', [(1.1, 2.9), (2.85, 2.9), (2.7, 2.0), (2.4, 1.5), (1.1, 2.3)], 0.2, 1.2, 'hull')
        part('shoulder', [(0.65, 2.6), (1.1, 2.3), (2.4, 1.5), (2.3, -1.0), (1.9, -1.4), (1.4, -1.0), (0.9, -0.5), (0.38, 0.5), (0.55, 1.4)], 0.4, 1.8, 'dark')
        # wing: rail, tip, armour band with two stripes, rear plate
        part('wingrail', [(2.4, 1.2), (2.75, 1.2), (2.85, 1.75), (3.1, 1.75), (3.1, -0.7), (2.5, -1.2), (1.9, -1.4), (2.3, -1.0)], 0.3, 2.0, 'hull')
        part('wingtip', [(3.1, 1.45), (4.0, 1.45), (4.0, -0.1), (3.8, -0.5), (3.1, -0.7)], 0.3, 1.5, 'dark')
        part('band', [(1.9, -1.4), (2.5, -1.2), (3.1, -0.7), (3.8, -0.5), (3.75, -1.9), (3.55, -2.3), (3.5, -3.2), (2.05, -4.2)], 0.3, 1.8, 'hull')
        part('stripe_fore', [(2.3, -2.0), (3.75, -0.9), (3.75, -1.3), (2.3, -2.4)], 1.8, 1.95, 'dark', 0.0)
        part('stripe_aft', [(2.2, -3.2), (3.55, -2.2), (3.5, -2.6), (2.2, -3.6)], 1.8, 1.95, 'dark', 0.0)
        part('wing_rear', [(2.05, -4.2), (3.5, -3.2), (3.5, -5.9), (2.6, -6.4), (2.0, -6.7)], 0.3, 1.5, 'dark')
        # engine tube and its cowl
        part('tube', [(0.9, -0.5), (1.4, -1.0), (1.45, -7.1), (1.0, -7.3), (0.9, -7.2)], 0.4, 2.0, 'hull')
        part('cowl', [(1.4, -1.0), (1.9, -1.4), (2.05, -6.7), (1.6, -7.0), (1.45, -7.1)], 0.4, 1.7, 'hull')
    sides(side)
    return {'length': 18.0, 'span': 8.0}


def rsi_aurora_mk2(M):
    """RSI Aurora Mk II, 23.6 m long and 27.6 m wide with the wings unfolded. Glazed cockpit frame between two long cheek blades,
    diamond shoulders with a gun at each tip, long swept upper wings over shorter lower ones, slatted rear body in an
    open tail frame, two side booms with a slot each. Drawn without a module in the tail frame."""
    # low base under the hull, so that no slit opens between the plates
    prism('keel', mirror_x([(0, 8.9), (0.85, 8.9), (1.6, 5.8), (2.45, 4.9), (2.5, 3.4), (3.6, 1.65), (2.95, -1.4), (2.0, -2.55), (1.85, -8.0), (1.27, -8.0), (1.1, -6.7), (0, -6.7)]),
          0.0, 0.6, M['dark'], bevel=0.0)
    # cockpit: frame, glass, canopy ridge
    prism('cockpit', mirror_x([(0, 11.8), (0.8, 11.8), (0.92, 10.6), (1.1, 8.0), (0, 8.0)]), 0.6, 2.4, M['hull'], bevel=0.03)
    prism('glass', mirror_x([(0, 11.25), (0.6, 11.25), (0.72, 8.85), (0, 8.85)]), 2.4, 2.6, M['glass'], bevel=0.0)
    prism('ridge', mirror_x([(0, 9.0), (0.25, 9.0), (0.4, 7.95), (0.3, 6.75), (0.15, 6.1), (0, 6.1)]), 2.6, 3.0, M['dark'], bevel=0.03)
    # cabin roof behind it, step down to the deck
    prism('cabin', mirror_x([(0, 8.0), (1.1, 8.0), (1.2, 5.2), (0.5, 5.35), (0, 5.35)]), 0.6, 2.6, M['hull'], bevel=0.05)
    prism('cabinstep', mirror_x([(0, 5.8), (0.45, 5.8), (0.75, 5.25), (0, 5.25)]), 2.6, 2.8, M['hull'], bevel=0.0)
    # deck: border plates, four fields, turret-like block, cargo hatch
    prism('deck', mirror_x([(0, 5.5), (1.0, 5.5), (1.15, 4.95), (1.1, -0.25), (1.05, -2.2), (0, -2.2)]), 0.6, 2.2, M['hull'], bevel=0.04)
    prism('field_1', mirror_x([(0, 4.85), (0.3, 4.85), (0.6, 3.7), (0, 3.7)]), 2.2, 2.4, M['dark'], bevel=0.0)
    prism('field_2', mirror_x([(0, 3.7), (0.6, 3.7), (0.6, 2.7), (0, 2.7)]), 2.2, 2.5, M['dark'], bevel=0.0)
    prism('field_3', mirror_x([(0, 2.7), (0.6, 2.7), (0.6, 1.65), (0, 1.65)]), 2.2, 2.4, M['dark'], bevel=0.0)
    prism('block', mirror_x([(0, 1.65), (0.6, 1.65), (0.75, 1.2), (0.75, -0.05), (0.55, -0.35), (0, -0.35)]), 2.2, 3.0, M['hull'], bevel=0.05)
    box('blockgrille', (0, 0.3, 3.0), (0.7, 0.8, 0.2), M['nozzle'], bevel=0.0)
    prism('field_4', mirror_x([(0, -0.35), (0.45, -0.35), (0.45, -2.2), (0, -2.2)]), 2.2, 2.5, M['dark'], bevel=0.0)
    prism('hatch', mirror_x([(0, -2.2), (1.05, -2.2), (1.0, -2.65), (0.55, -3.5), (0, -3.5)]), 0.8, 2.6, M['hull'], bevel=0.04)
    # rear body with four slats on each side
    prism('rearbody', mirror_x([(0, -3.55), (0.55, -3.55), (0.65, -4.0), (1.05, -4.0), (1.3, -3.6), (1.2, -7.05), (0.15, -7.65), (0, -7.65)]), 0.6, 2.2, M['hull'], bevel=0.05)
    prism('rearspine', mirror_x([(0, -3.55), (0.55, -3.55), (0.65, -4.0), (0.3, -7.2), (0, -7.2)]), 2.2, 2.5, M['hull'], bevel=0.03)
    # tail frame
    prism('tailframe', mirror_x([(0, -9.75), (0.15, -9.75), (1.3, -9.15), (1.55, -9.15), (1.55, -10.3), (0.45, -10.25), (0.15, -10.4), (0, -10.4)]), 0.4, 1.8, M['hull'], bevel=0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.04):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cheek: long blade outside, dark panel inside
        part('cheekpanel', [(0.9, 10.4), (1.05, 10.3), (1.75, 8.2), (2.3, 5.6), (2.4, 3.9), (2.1, 3.7), (1.2, 4.6), (1.1, 8.0)], 0.2, 1.4, 'dark')
        part('blade_fore', [(1.15, 11.05), (0.95, 10.3), (1.2, 9.4), (1.6, 7.9), (1.95, 8.1)], 0.2, 1.8, 'hull')
        part('blade_aft', [(1.95, 8.1), (1.6, 7.9), (1.45, 7.2), (2.1, 4.9), (2.4, 4.8), (2.5, 5.5), (2.05, 7.5)], 0.2, 1.7, 'hull')
        # beam beside the deck, from the cabin to the pistons
        part('beam_fore', [(1.15, 4.95), (1.3, 4.65), (2.15, 3.75), (1.8, 3.0), (1.75, -0.25), (1.4, -1.5), (1.1, -0.25)], 0.6, 2.0, 'hull')
        part('beam_aft', [(1.75, -0.25), (2.3, -1.65), (1.85, -2.45), (1.8, -4.4), (1.55, -4.4), (1.5, -2.1), (1.4, -1.5)], 0.6, 1.9, 'hull')
        part('hatchside', [(1.1, -0.25), (1.4, -1.5), (1.5, -2.95), (1.25, -3.55), (1.0, -3.95), (0.65, -3.95), (0.55, -3.5), (1.0, -2.65), (1.05, -2.2)], 0.6, 2.0, 'hull')
        # diamond shoulder: armour plate at the edge, big panel with two fields
        part('armour', [(2.5, 5.5), (4.9, 2.25), (5.05, 0.7), (4.2, 0.95), (4.2, 1.5), (2.2, 3.65), (2.4, 4.8)], 0.8, 2.4, 'hull')
        part('panel', [(2.05, 3.8), (2.35, 3.75), (4.35, 1.6), (4.4, 1.1), (2.95, -1.0), (2.3, -1.65), (1.75, -0.25), (1.8, 3.0)], 0.8, 2.6, 'hull')
        part('panelfield', [(2.45, 2.55), (3.1, 2.55), (3.1, 1.45), (2.45, 1.45)], 2.6, 2.8, 'dark', 0.0)
        part('panelvent', [(2.45, 1.25), (2.8, 1.25), (2.8, -0.45), (2.45, -1.2)], 2.6, 2.8, 'dark', 0.0)
        # gun beside the shoulder tip
        box(f'gunarm_{n}', (s * 5.15, 1.65, 1.4), (0.5, 0.9, 0.4), M['nozzle'], bevel=0.0)
        box(f'gunbody_{n}', (s * 5.42, 1.8, 1.4), (0.42, 1.6, 0.5), M['nozzle'], bevel=0.0)
        box(f'gunbarrel_{n}', (s * 5.35, 2.95, 1.4), (0.2, 0.9, 0.3), M['nozzle'], bevel=0.0)
        # behind the shoulder: louvres, diagonal strut, rear plate, engine pipes
        part('louvre', [(3.5, 0.4), (3.75, 0.1), (4.4, -0.45), (3.15, -1.85), (2.75, -0.85)], 0.6, 2.0, 'dark')
        part('strut', [(4.4, -0.45), (4.55, -0.75), (3.0, -2.5), (2.85, -2.2), (2.95, -1.0), (3.15, -1.85)], 0.6, 2.2, 'dark')
        part('rearplate', [(2.3, -1.65), (2.95, -1.0), (2.9, -2.45), (2.25, -3.85), (2.0, -4.4), (1.8, -4.4), (1.85, -2.45)], 0.6, 2.3, 'hull')
        part('wingjoint', [(4.1, 1.3), (5.0, 0.8), (5.05, -1.4), (4.0, -1.4), (3.4, -0.25)], 0.4, 1.3, 'dark', 0.0)
        part('engine', [(3.95, -1.3), (4.4, -0.85), (5.05, -1.3), (5.05, -2.5), (3.95, -2.5)], 0.4, 1.4, 'nozzle', 0.0)
        # upper wing: root, three marked fields, blade, tip with its trailing flap
        part('wing_root', [(4.2, 1.0), (4.8, 0.6), (6.5, -1.65), (6.6, -4.5), (5.55, -2.95), (4.5, -1.25)], 2.4, 3.0, 'hull')
        part('wing_mid', [(6.5, -1.65), (9.0, -4.65), (9.1, -7.0), (6.6, -4.5)], 2.4, 3.0, 'hull')
        part('wingmark_1', [(6.5, -1.65), (7.3, -2.6), (7.35, -3.4), (6.55, -2.55)], 3.0, 3.1, 'hull', 0.0)
        part('wingmark_2', [(7.3, -2.6), (8.1, -3.55), (8.15, -4.35), (7.35, -3.4)], 3.0, 3.1, 'dark', 0.0)
        part('wingmark_3', [(8.1, -3.55), (9.0, -4.65), (9.1, -6.2), (8.2, -5.35), (8.15, -4.35)], 3.0, 3.1, 'hull', 0.0)
        part('wing_outer', [(9.0, -4.65), (12.35, -8.55), (12.5, -10.45), (9.1, -7.0)], 2.4, 3.0, 'hull')
        part('wing_seam', [(9.05, -5.8), (12.4, -9.5), (12.5, -10.45), (9.1, -7.0)], 3.0, 3.1, 'dark', 0.0)
        part('wing_tip', [(12.35, -8.55), (13.4, -9.8), (13.75, -11.75), (12.5, -10.45)], 2.4, 3.0, 'hull')
        part('wingtip_light', [(13.2, -10.0), (13.55, -9.9), (13.9, -11.35), (13.55, -11.4)], 2.0, 2.6, 'nozzle', 0.0)
        # lower wing with a hatch and the bar at its tip
        part('lowerwing', [(4.1, -2.25), (5.0, -3.5), (4.9, -4.0), (9.45, -9.4), (9.8, -7.4), (9.65, -6.4), (5.55, -1.45)], -1.0, -0.4, 'hull')
        part('lowerwing_field', [(5.5, -4.7), (6.0, -2.55), (7.2, -4.1), (7.35, -6.85)], -0.4, -0.3, 'hull', 0.0)
        part('lowerwing_hatch', [(8.25, -5.95), (7.85, -6.45), (7.85, -7.0), (8.95, -8.2), (9.15, -8.1), (9.45, -6.75)], -0.4, -0.2, 'dark', 0.0)
        part('lowerwing_light', [(9.6, -7.2), (10.0, -7.75), (9.85, -8.7), (9.3, -8.7)], -1.2, -0.6, 'nozzle', 0.0)
        # side boom around its slot: front plate with a dark edge, outer arm, inner blade
        part('boom_front', [(2.8, -1.9), (3.25, -2.35), (3.9, -2.95), (3.9, -3.6), (3.55, -5.1), (3.35, -4.45), (3.15, -4.25), (2.1, -4.0), (2.3, -2.3)], 0.2, 1.4, 'hull')
        part('boom_edge', [(3.9, -2.95), (4.2, -3.25), (4.55, -4.1), (4.25, -5.2), (3.9, -5.05), (3.9, -3.6)], 0.2, 1.6, 'dark')
        part('boom_arm', [(3.9, -3.6), (3.9, -5.05), (4.25, -5.2), (3.05, -9.55), (2.2, -9.75), (2.2, -8.55), (2.45, -8.6), (3.55, -5.1)], 0.2, 1.3, 'hull')
        part('boom_inner', [(2.1, -4.0), (3.15, -4.25), (2.3, -7.65), (2.2, -8.55), (2.05, -7.95), (1.75, -7.85), (1.75, -4.0)], 0.2, 1.2, 'hull')
        part('boom_innerfield', [(2.15, -4.7), (2.7, -4.25), (2.4, -5.8), (1.9, -6.45), (1.9, -4.9)], 1.2, 1.3, 'dark', 0.0)
        # piston and tail pod with its handle
        part('piston', [(1.55, -4.5), (1.85, -4.5), (1.85, -7.9), (1.5, -7.9)], 0.6, 1.8, 'nozzle', 0.02)
        part('tailpod', [(1.25, -7.75), (2.1, -7.7), (2.2, -7.95), (2.2, -10.0), (1.6, -10.45), (1.5, -10.3), (1.3, -9.15)], 0.4, 2.2, 'hull', 0.05)
        box(f'tailhandle_{n}', (s * 1.85, -9.0, 2.2), (0.3, 1.0, 0.2), M['nozzle'], bevel=0.0)
        # slats of the rear body
        part('slats', [(0.8, -4.45), (1.05, -4.4), (0.8, -5.8), (0.5, -7.0), (0.4, -7.0), (0.55, -5.35)], 2.2, 2.4, 'nozzle', 0.0)
    sides(side)
    # the swept wings end far behind the hull: moved forward a little, so that the ship fills the ring better
    for o in bpy.context.scene.collection.objects:
        if o.type == 'MESH':
            o.location.y += 1.8
    return {'length': 23.6, 'span': 27.6}


def rsi_salvation(M):
    """RSI Salvation, 14.5 m, small salvage ship. Glazed cockpit at the front, four beams that form an X over a low
    hull, cargo drum in the middle, open tail between two booms, thin cable loops along the sides."""
    prism('hull', mirror_x([(0, 5.6), (1.4, 5.4), (3.1, 5.6), (3.3, 4.6), (3.2, 3.4), (3.4, 2.4), (3.9, 1.4), (4.1, 0.4), (3.9, -1.2), (3.8, -2.4), (4.6, -3.4), (4.6, -4.9),
                            (2.6, -7.0), (1.9, -7.0), (1.7, -5.0), (0.9, -4.3), (0, -4.3)]), 0.0, 0.8, M['dark'], bevel=0.04)
    prism('cockpit', mirror_x([(0, 6.2), (0.4, 6.0), (1.2, 6.0), (1.0, 5.0), (0, 5.0)]), 0.4, 1.8, M['glass'], bevel=0.05)
    prism('head', mirror_x([(0, 5.0), (1.0, 5.0), (1.1, 4.2), (0.8, 3.6), (0, 3.6)]), 0.4, 1.9, M['hull'], bevel=0.04)
    prism('body', mirror_x([(0, 3.6), (0.8, 3.6), (0.8, 2.2), (0, 2.2)]), 0.4, 1.6, M['dark'], bevel=0.03)
    prism('drum', mirror_x([(0, 2.2), (0.7, 2.2), (0.7, -1.7), (0, -1.7)]), 0.6, 2.2, M['hull'], bevel=0.06)
    box('drumcap', (0, 1.7, 2.25), (1.0, 0.6, 0.2), M['dark'], bevel=0.0)
    box('drumhatch', (0, -0.3, 2.25), (0.7, 1.8, 0.2), M['dark'], bevel=0.0)
    prism('machinery', mirror_x([(0, -1.7), (1.1, -1.7), (1.5, -2.5), (1.0, -3.0), (0, -3.0)]), 0.4, 1.4, M['nozzle'], bevel=0.0)
    cyl('winch', (0, -2.35, 1.6), 0.5, 0.5, M['hull'], axis='Z', verts=16, bevel=0.03)
    prism('tailplate', mirror_x([(0, -3.0), (1.0, -3.0), (0.8, -3.9), (0.9, -4.3), (0, -4.3)]), 0.4, 1.6, M['hull'], bevel=0.04)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.04):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('cockpitframe', [(1.2, 6.0), (1.5, 5.6), (1.6, 4.6), (1.0, 3.8), (1.1, 4.2), (1.0, 5.0)], 0.3, 1.4, 'dark', 0.0)
        # front beam, gusset, side panels, rail beside the drum
        part('beam_fore', [(2.7, 6.1), (3.2, 5.6), (3.25, 4.4), (1.8, 2.2), (1.3, 2.4), (0.8, 3.0), (0.8, 3.6), (1.6, 4.6)], 0.4, 2.4, 'hull', 0.06)
        part('gusset', [(3.25, 4.4), (3.35, 3.4), (3.45, 2.4), (2.2, 1.9), (1.8, 2.2)], 0.3, 1.4, 'dark')
        part('sidepanel_fore', [(2.2, 1.9), (3.45, 2.4), (3.95, 1.4), (4.1, 0.6), (3.5, 0.8), (2.4, -0.2)], 0.3, 1.7, 'hull')
        part('sidepanel_aft', [(3.5, 0.8), (4.1, 0.6), (4.0, -1.0), (3.8, -2.4), (2.1, -0.8), (2.4, -0.2)], 0.3, 1.5, 'dark')
        part('rail', [(1.0, 2.6), (1.3, 2.4), (1.8, 2.2), (2.2, 1.9), (2.4, -0.2), (2.1, -0.8), (1.4, -1.6), (1.2, 0.0)], 0.4, 1.9, 'hull')
        part('drumslot', [(0.7, 2.2), (1.05, 2.2), (1.2, 0.0), (1.1, -1.7), (0.7, -1.7)], 0.4, 1.0, 'nozzle', 0.0)
        # rear beam, dark block behind it, boom, brace to the tail plate
        part('beam_aft', [(2.1, -0.8), (4.6, -3.2), (4.75, -3.6), (4.75, -5.0), (4.2, -4.9), (2.4, -3.2), (1.9, -3.1), (1.5, -2.5), (1.4, -1.6)], 0.4, 2.4, 'hull', 0.06)
        part('aftblock', [(2.4, -3.2), (4.2, -4.9), (4.2, -5.4), (2.6, -7.0), (2.3, -6.4), (2.1, -4.4)], 0.3, 1.7, 'dark')
        part('boom', [(1.9, -3.1), (2.4, -3.2), (2.1, -4.4), (2.3, -6.4), (2.6, -7.0), (2.5, -7.25), (1.8, -7.25), (1.7, -5.0), (1.7, -3.8), (1.5, -2.9)], 0.3, 2.0, 'hull')
        part('brace', [(1.0, -3.0), (1.5, -2.5), (1.7, -3.8), (1.7, -5.0), (0.9, -4.3), (0.8, -3.9)], 0.3, 1.8, 'hull')
        # thin cable loop beside the hull and its hook at the front
        bar(f'cable_fore_{n}', (s * 3.3, 5.4), (s * 4.0, 3.4), 0.14, 0.6, 0.8, M['nozzle'])
        bar(f'cable_mid_{n}', (s * 4.0, 3.4), (s * 4.15, 1.6), 0.14, 0.6, 0.8, M['nozzle'])
        bar(f'cable_aft_{n}', (s * 4.15, 1.6), (s * 4.05, 0.4), 0.14, 0.6, 0.8, M['nozzle'])
        bar(f'hook_{n}', (s * 3.1, 5.8), (s * 3.4, 6.5), 0.18, 0.6, 0.8, M['nozzle'])
        bar(f'hooktip_{n}', (s * 3.4, 6.5), (s * 2.8, 7.2), 0.14, 0.6, 0.8, M['nozzle'])
    sides(side)
    return {'length': 14.5, 'span': 9.5}


def rsi_ursa_rover(M):
    """RSI Ursa Rover, 7.6 m, ground vehicle. Boxy cabin with a split windscreen, roof with hatches, fenders over
    three wheels per side."""
    prism('chassis', mirror_x([(0, 3.6), (0.9, 3.6), (1.4, 2.8), (1.6, 1.8), (1.6, 0.4), (1.9, 0.0), (1.9, -3.0), (1.4, -3.4), (0, -3.4)]), 0.6, 1.2, M['dark'], bevel=0.04)
    prism('bumper', mirror_x([(0, 3.85), (0.8, 3.85), (0.8, 3.15), (0, 3.15)]), 0.6, 1.5, M['hull'], bevel=0.04)
    prism('windscreen', mirror_x([(0, 3.15), (0.7, 3.15), (1.0, 2.4), (0.9, 1.4), (0, 1.4)]), 1.0, 2.0, M['glass'], bevel=0.04)
    box('windscreenbar', (0, 2.25, 2.05), (0.24, 1.75, 0.2), M['hull'], bevel=0.0)
    prism('roof', mirror_x([(0, 1.4), (0.9, 1.4), (1.2, 1.0), (1.2, -2.7), (0.9, -3.2), (0, -3.2)]), 1.0, 2.6, M['hull'], bevel=0.06)
    prism('roofhatch', mirror_x([(0, 0.9), (0.55, 0.9), (0.7, 0.5), (0.7, -0.3), (0, -0.3)]), 2.6, 2.75, M['dark'], bevel=0.0)
    box('roofbox', (0, -1.1, 2.7), (0.8, 0.9, 0.25), M['hull'], bevel=0.0)
    prism('rearhatch', mirror_x([(0, -1.95), (0.6, -1.95), (0.6, -2.9), (0, -2.9)]), 2.6, 2.75, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.03):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        box(f'lamp_{n}', (s * 1.15, 3.6, 1.3), (0.5, 0.5, 0.4), M['nozzle'], bevel=0.0)
        part('cheek', [(0.8, 3.15), (1.35, 3.1), (1.5, 2.4), (1.7, 1.8), (1.7, 0.6), (1.2, 0.4), (1.2, 1.0), (0.9, 1.4), (1.0, 2.4)], 0.8, 1.9, 'hull')
        part('fender', [(1.2, 0.4), (1.7, 0.0), (2.4, 0.0), (2.4, -3.2), (1.6, -3.2), (1.2, -2.7)], 1.0, 1.9, 'hull')
        box(f'sidevent_{n}', (s * 1.5, -1.5, 1.95), (0.26, 1.9, 0.2), M['nozzle'], bevel=0.0)
        part('step', [(0.9, -3.2), (1.2, -2.7), (1.6, -3.2), (1.45, -3.65), (0.85, -3.65)], 0.6, 1.4, 'dark')
        # wheels with hubs, front axle
        box(f'axle_{n}', (s * 1.8, 2.4, 0.8), (0.8, 0.5, 0.4), M['nozzle'], bevel=0.0)
        part('wheel_fore', [(2.0, 3.4), (2.45, 3.4), (2.7, 3.0), (2.7, 1.5), (2.0, 1.5)], 0.0, 1.5, 'dark')
        box(f'hub_fore_{n}', (s * 2.35, 2.45, 1.55), (0.36, 0.9, 0.2), M['hull'], bevel=0.0)
        part('wheel_mid', [(1.9, 0.1), (2.7, 0.1), (2.7, -1.75), (1.9, -1.75)], 0.0, 1.5, 'dark')
        part('wheel_aft', [(1.9, -2.05), (2.7, -2.05), (2.7, -3.85), (1.9, -3.85)], 0.0, 1.5, 'dark')
    sides(side)
    return {'length': 7.6, 'span': 5.4}


def rsi_skylark(M):
    """RSI Skylark, 7 m, small open flyer. Two nose prongs around the canopy, wedge body in stepped plates, dark engine
    bay, short claws at the wing ends."""
    prism('hull', mirror_x([(0, 2.6), (1.2, 2.6), (1.7, 2.0), (2.3, 0.8), (2.6, 0.0), (2.6, -2.6), (2.0, -3.3), (0, -3.3)]), 0.0, 0.5, M['dark'], bevel=0.03)
    prism('canopy', mirror_x([(0, 3.1), (0.5, 3.0), (0.9, 2.2), (0.8, 1.4), (0.4, 1.1), (0, 1.1)]), 0.2, 1.3, M['glass'], bevel=0.05)
    prism('canopypane', mirror_x([(0, 2.7), (0.35, 2.6), (0.55, 2.0), (0.4, 1.5), (0, 1.5)]), 1.3, 1.4, M['glass'], bevel=0.0)
    prism('back', mirror_x([(0, 1.1), (0.4, 1.1), (0.8, 1.4), (1.2, 0.9), (1.0, 0.0), (0.5, -0.8), (0, -0.8)]), 0.3, 1.5, M['hull'], bevel=0.04)
    box('backslot', (0, 0.1, 1.55), (0.36, 1.1, 0.12), M['dark'], bevel=0.0)
    prism('reardeck', mirror_x([(0, -0.8), (0.5, -0.8), (1.4, -0.6), (1.8, -1.6), (1.9, -2.9), (0, -2.9)]), 0.3, 1.2, M['hull'], bevel=0.04)
    prism('enginebay', mirror_x([(0, -1.7), (0.4, -1.7), (0.65, -2.6), (0, -2.6)]), 1.2, 1.35, M['nozzle'], bevel=0.0)
    prism('transom', mirror_x([(0, -2.9), (1.9, -2.9), (2.1, -3.3), (1.8, -3.7), (0, -3.7)]), 0.2, 0.9, M['dark'], bevel=0.03)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.03):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('prong_fore', [(0.5, 3.0), (0.75, 3.75), (1.1, 3.75), (1.5, 2.9), (1.6, 2.5), (0.8, 2.4)], 0.2, 0.9, 'hull')
        part('prong_aft', [(0.8, 2.4), (1.6, 2.5), (1.85, 2.0), (2.35, 0.9), (1.2, 0.9), (0.8, 1.4), (0.9, 2.2)], 0.2, 1.1, 'hull')
        part('wing_fore', [(1.2, 0.9), (2.35, 0.9), (2.75, 0.0), (2.4, -0.6), (1.4, -0.6), (1.0, 0.0)], 0.2, 1.0, 'hull')
        part('wingslot', [(1.5, 0.5), (2.1, 0.5), (2.2, 0.0), (1.5, 0.0)], 1.0, 1.12, 'dark', 0.0)
        part('wing_aft', [(1.4, -0.6), (2.4, -0.6), (2.6, -1.4), (2.6, -2.7), (2.1, -3.3), (1.9, -2.9), (1.8, -1.6)], 0.2, 0.9, 'hull')
        part('edge', [(2.75, 0.0), (2.95, -0.5), (2.95, -1.4), (2.6, -1.4), (2.4, -0.6)], 0.2, 0.7, 'dark', 0.0)
        part('claw', [(2.6, -1.4), (2.95, -1.7), (3.4, -2.4), (3.4, -3.1), (3.0, -2.8), (2.6, -2.7)], 0.1, 0.6, 'hull')
        box(f'enginevent_{n}', (s * 1.2, -2.1, 1.25), (0.5, 0.9, 0.12), M['dark'], bevel=0.0)
        box(f'nozzle_{n}', (s * 1.0, -3.5, 0.95), (0.8, 0.34, 0.14), M['nozzle'], bevel=0.0)
    sides(side)
    return {'length': 7.5, 'span': 6.8}  # drawn a little larger than its 7 m: 27 pixels on the chart


def _apollo_family(M, hermes=False):
    """Shared hull of the Apollo and the Hermes: glazed cockpit under a head plate, long roof with folded side plates,
    armoured flanks that are widest in the front half, round dorsal turret, rear hull with stern engines, and two
    nacelles on short outriggers. Written in the Apollo's metres; the Hermes is the same hull, 3 % smaller and set
    1 m further forward because its nacelle fins reach further back."""
    k, dy = (0.968, 0.87) if hermes else (1.0, 0.0)

    def at(outline):
        return [(x * k, y * k + dy) for x, y in outline]

    def mid(name, outline, z0, z1, m, bevel=0.15):
        prism(name, mirror_x(at(outline)), z0, z1, M[m], bevel=bevel)

    def block(name, x, y, z, size, m, bevel=0.05):
        box(name, (x * k, y * k + dy, z), (size[0] * k, size[1] * k, size[2]), M[m], bevel=bevel)
    # base under all plates
    mid('keel', [(0, 26.0), (5.0, 22.0), (8.0, 6.0), (7.0, -18.0), (0, -26.0)], -4.0, 1.0, 'dark', 0.5)
    mid('hull', [(0, 28.4), (7.2, 28.2), (9.6, 27.0), (10.2, 24.8), (10.4, 20.8), (11.4, 19.0), (13.6, 13.6), (15.2, 9.6), (15.0, 7.6), (13.8, 1.0), (12.6, -5.0),
                 (11.7, -9.0), (11.2, -9.6), (10.8, -14.0), (10.8, -26.0), (9.8, -26.4), (5.2, -29.2), (5.0, -30.2), (3.8, -31.9), (0, -31.9)], 0.0, 4.4, 'dark', 0.3)
    # cockpit glass, head plate, sensor plate, small turret
    mid('cockpit', [(0, 32.4), (2.6, 32.2), (4.9, 30.6), (7.4, 28.0), (0, 28.0)], 1.0, 4.6, 'glass', 0.2)
    mid('cockpitframe', [(0, 30.6), (2.4, 30.6), (3.8, 28.6), (0, 28.6)], 4.6, 5.4, 'glass', 0.1)
    mid('roof', [(0, 29.4), (3.6, 28.4), (3.6, 25.8), (4.6, 21.0), (4.6, 8.8), (4.2, 7.0), (4.2, -0.6), (2.2, 1.4), (0, 1.4)], 3.0, 7.0, 'hull', 0.2)
    mid('head', [(0, 30.0), (2.2, 30.0), (3.4, 28.2), (3.4, 24.8), (1.9, 24.8), (1.9, 25.6), (0, 25.6)], 5.0, 8.0, 'hull', 0.2)
    mid('sensorplate', [(0, 23.6), (2.0, 23.6), (2.7, 22.8), (2.7, 20.2), (1.8, 20.2), (1.4, 21.2), (0, 21.2)], 7.0, 7.6, 'dark', 0.05)
    mid('smallturret', [(0, 20.4), (1.2, 20.2), (2.2, 18.2), (2.2, 15.2), (1.4, 14.2), (0, 14.2)], 7.0, 8.4, 'hull', 0.1)
    mid('smallturretgun', [(0, 19.4), (0.7, 19.4), (1.2, 16.0), (0, 16.0)], 8.4, 9.0, 'nozzle', 0.05)
    if hermes:
        for i in range(5):  # five cargo hatches in a row
            block(f'hatch_{i}', 0, 11.2 - 2.1 * i, 7.4, (5.0, 1.9, 0.9), 'dark', 0.1)
    else:
        mid('medbay', [(0, 12.8), (2.0, 12.8), (2.8, 12.0), (2.8, 4.6), (3.0, 1.8), (2.0, 1.8), (1.0, 2.8), (0, 2.8)], 7.0, 7.8, 'glass', 0.1)
        mid('medbaypane', [(0, 12.0), (1.4, 12.0), (1.4, 4.4), (0, 4.4)], 7.8, 8.3, 'glass', 0.05)
    # round dorsal turret in its collar
    cyl('turretring', (0, -4.9 * k + dy, 6.6), 3.5 * k, 1.6, M['dark'], axis='Z', verts=24)
    mid('turrethead', [(0, -1.8), (1.4, -1.8), (1.4, -8.4), (0, -8.4)], 7.4, 8.6, 'hull', 0.1)
    block('turrethatch', 0, -4.2, 8.8, (1.4, 2.0, 0.6), 'nozzle')
    # aft spine down to the transom
    mid('aftspine', [(0, -8.6), (2.2, -9.6), (2.8, -11.0), (2.8, -24.0), (4.2, -24.6), (4.2, -28.0), (4.8, -30.2), (3.8, -31.9), (0, -31.9)], 3.0, 6.6, 'hull', 0.2)
    mid('spineneck', [(0, -9.6), (1.6, -9.6), (1.0, -14.6), (0, -14.6)], 6.6, 7.2, 'dark', 0.05)
    mid('spinerail', [(0, -16.6), (1.2, -16.6), (1.2, -24.2), (0, -24.2)], 6.6, 7.4, 'dark', 0.05)
    mid('sternhatch', [(0, -26.0), (1.2, -26.0), (1.2, -29.4), (0, -29.4)], 6.6, 7.2, 'dark', 0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.12):
            plate(f'{name}_{n}', [(s * x, y) for x, y in at(outline)], z0, z1, M[m], bevel=bevel)
        # cheeks beside the head
        part('cheek_in', [(3.6, 28.4), (5.4, 28.3), (5.4, 24.4), (9.8, 19.6), (9.4, 17.0), (8.8, 16.2), (4.6, 21.0), (3.6, 25.8)], 2.0, 6.0, 'hull', 0.15)
        part('cheek_out', [(5.4, 28.3), (7.2, 28.2), (9.6, 27.0), (10.2, 24.8), (10.4, 20.8), (9.8, 19.6), (5.4, 24.4)], 1.0, 5.4, 'hull', 0.15)
        part('lamp', [(8.4, 25.0), (9.6, 24.8), (10.2, 22.0), (8.8, 23.2)], 5.4, 5.8, 'nozzle', 0.0)
        # folded roof plate beside the medical bay or the cargo hatches
        part('roofplate', [(4.6, 21.0), (8.8, 16.2), (8.8, 9.4), (8.0, 1.8), (7.2, -0.6), (5.8, -3.2), (4.2, -0.6), (4.2, 7.0), (4.6, 8.8)], 2.0, 6.2, 'hull', 0.2)
        part('rooffacet', [(4.9, 19.6), (7.8, 2.6), (4.9, 8.4)], 6.2, 6.7, 'dark', 0.0)
        # channel with two vents between roof and flank
        block(f'channelvent_{n}', s * 9.6, 12.8, 4.7, (0.9, 2.8, 0.7), 'nozzle')
        block(f'channelbox_{n}', s * 9.8, -0.8, 4.9, (2.0, 2.0, 1.0), 'nozzle')
        # flank in two plates with the side recess
        part('siderecess', [(10.4, 20.8), (11.4, 19.0), (12.2, 16.8), (11.9, 15.4), (10.2, 15.2), (9.9, 18.0)], 2.0, 4.8, 'nozzle', 0.05)
        part('flank_fore', [(10.2, 15.2), (11.9, 15.4), (12.2, 16.8), (15.2, 9.6), (14.6, 9.0), (10.2, 13.4)], 1.0, 5.4, 'hull', 0.15)
        part('flank_aft', [(10.2, 13.4), (14.6, 9.0), (15.2, 9.6), (15.0, 7.6), (13.8, 1.0), (12.6, -5.0), (11.7, -9.0), (9.6, -8.8), (9.0, -6.0), (8.9, -2.0), (10.2, 6.0)], 1.0, 5.4, 'hull', 0.2)
        part('flankseam', [(12.6, 8.6), (13.6, 7.6), (12.8, 0.4), (11.8, -0.8)], 5.4, 5.8, 'dark', 0.0)
        # collar of the dorsal turret
        part('collar', [(2.2, 1.4), (4.2, -0.6), (5.8, -3.2), (5.8, -4.4), (2.2, -9.6), (1.4, -8.6), (3.4, -6.2), (3.7, -4.6), (3.2, -2.4), (1.6, -1.0)], 3.0, 7.4, 'hull', 0.1)
        # rear hull: inner plate with a hatch, outer plate, stern engine
        part('rear_in', [(5.8, -4.4), (7.2, -0.6), (8.9, -3.0), (9.0, -6.0), (9.6, -8.8), (10.2, -9.2), (5.8, -24.4), (4.2, -24.6), (2.8, -24.0), (2.8, -11.0), (2.4, -9.4)], 2.0, 5.8, 'hull', 0.15)
        part('rearhatch', [(4.3, -13.4), (7.6, -9.4), (6.4, -12.6), (6.4, -16.2), (4.3, -18.6)], 5.8, 6.3, 'dark', 0.0)
        part('rear_out', [(10.2, -9.2), (11.2, -9.6), (10.8, -14.0), (10.8, -24.0), (9.8, -24.8), (5.8, -27.0), (4.2, -28.0), (4.2, -24.6), (5.8, -24.4)], 1.0, 5.2, 'hull', 0.15)
        part('sternengine', [(5.6, -27.2), (9.8, -24.9), (9.8, -26.4), (5.6, -29.0)], 2.0, 4.8, 'nozzle', 0.05)
        # outrigger
        part('outrigger', [(10.8, -17.0), (12.6, -16.2), (13.6, -16.4), (13.6, -18.4), (15.0, -19.6), (15.4, -21.8), (13.2, -23.4), (13.0, -24.4), (10.8, -26.2)], 0.0, 3.4, 'hull', 0.15)
        part('outriggerpanel', [(12.2, -21.4), (15.0, -19.6), (15.4, -21.8), (13.4, -22.8)], 3.4, 3.9, 'dark', 0.0)
        block(f'spike_{n}', s * 11.0, -27.4, 2.0, (0.6, 3.0, 0.6), 'nozzle', 0.0)
        # nacelle: body, feed duct with its rod, round hatch, tail claw, whip antenna
        part('nacelle', [(17.8, -8.6), (16.4, -10.2), (12.8, -16.0), (12.9, -17.8), (15.0, -20.4), (15.4, -22.4), (16.8, -23.6), (17.9, -26.6), (20.4, -25.2), (22.8, -19.6), (22.8, -11.2), (20.6, -10.6), (18.2, -10.6)],
             -1.0, 6.0, 'hull', 0.25)
        part('duct', [(20.4, -10.8), (18.4, -12.4), (16.4, -12.4), (14.8, -14.6), (14.8, -17.8), (16.2, -19.2), (17.0, -19.2), (17.0, -13.8), (18.8, -13.8), (20.6, -11.8)], 6.0, 7.0, 'dark', 0.05)
        block(f'rod_{n}', s * 17.6, -18.8, 6.6, (1.0, 8.0, 1.2), 'nozzle', 0.1)
        cyl(f'nacellehatch_{n}', (s * 20.2 * k, -18.8 * k + dy, 6.2), 1.5 * k, 0.8, M['hull'], axis='Z', verts=20)
        part('nacelleside', [(22.8, -13.4), (23.4, -15.4), (23.4, -18.4), (22.8, -19.6)], 0.0, 4.0, 'dark', 0.0)
        part('claw', [(17.9, -26.6), (20.4, -25.2), (22.8, -21.8), (22.8, -23.4), (21.2, -26.4), (20.4, -31.9), (19.4, -31.9), (18.6, -30.2)], 1.0, 4.6, 'dark', 0.05)
        bar(f'whip_{n}', (s * 22.8 * k, -13.4 * k + dy), (s * 27.7 * k, -22.2 * k + dy), 0.5, 3.0, 3.6, M['nozzle'])
        if hermes:
            part('topfin', [(18.1, -6.7), (21.9, -9.5), (22.0, -11.0), (18.2, -11.0)], 2.0, 6.4, 'dark', 0.05)
            part('lowfin', [(14.4, -20.8), (17.4, -22.8), (18.6, -26.8), (18.6, -28.8), (18.6, -34.4), (17.8, -34.4), (17.5, -29.8), (15.7, -27.8)], -2.0, 1.0, 'dark', 0.05)
            part('blade', [(21.0, -20.4), (22.8, -19.8), (22.7, -32.2), (22.0, -32.2), (21.6, -25.0), (20.6, -25.6)], 0.0, 2.0, 'dark', 0.0)
            part('rootfin', [(10.6, -13.2), (13.2, -15.4), (12.6, -17.0), (10.6, -17.4)], -1.0, 1.0, 'dark', 0.0)
        else:
            part('topfin', [(17.8, -8.6), (20.4, -6.4), (20.6, -11.0), (18.2, -11.4)], 2.0, 6.4, 'dark', 0.05)
    sides(side)


def rsi_apollo_medivac(M):
    """RSI Apollo Medivac, 64.5 m (Apollo family hull, glass roof over the medical bay)."""
    _apollo_family(M)
    return {'length': 64.5, 'span': 55.0}


def rsi_hermes(M):
    """RSI Hermes, 65 m (Apollo family hull, cargo hatches on the spine, shorter outriggers)."""
    _apollo_family(M, hermes=True)
    return {'length': 65.0, 'span': 53.2}


def rsi_constellation_andromeda(M):
    """RSI Constellation Andromeda, 61 m. Glazed nose on a long head, two separate forward fins, narrow neck with a
    dorsal spine, waist with cargo doors, two heavy engine nacelles with intakes beside a round stern block."""
    prism('hull', mirror_x([(0, 27.0), (3.6, 27.0), (4.4, 26.2), (4.6, 23.8), (5.4, 22.6), (5.6, 13.0), (5.0, 11.4), (5.0, 10.2), (4.0, 9.4), (4.0, 8.4), (5.0, 5.2), (6.0, 1.2),
                            (6.1, -5.0), (6.6, -8.4), (5.6, -12.0), (4.6, -14.0), (4.4, -24.0), (0, -24.0)]), 0.0, 4.4, M['dark'], bevel=0.3)
    # nose glass in two steps, head plate with its rear facets, dorsal turret in a well
    prism('glass', mirror_x([(0, 30.5), (1.7, 30.5), (3.7, 27.0), (3.7, 26.0), (0, 26.0)]), 1.0, 5.4, M['glass'], bevel=0.15)
    prism('glassroof', mirror_x([(0, 28.2), (1.6, 28.2), (2.6, 26.6), (0, 26.6)]), 5.4, 6.0, M['glass'], bevel=0.05)
    prism('head', mirror_x([(0, 26.6), (3.6, 26.8), (4.4, 19.0), (3.7, 16.0), (1.3, 16.9), (0, 16.9)]), 2.0, 6.4, M['hull'], bevel=0.2)
    prism('headplate', mirror_x([(0, 25.2), (1.8, 25.2), (2.4, 21.0), (1.8, 18.4), (0, 18.4)]), 6.4, 6.9, M['hull'], bevel=0.05)
    prism('well', mirror_x([(0, 16.9), (1.4, 16.8), (1.4, 11.0), (0, 11.0)]), 3.0, 5.0, M['dark'], bevel=0.05)
    cyl('turret', (0, 13.8, 5.6), 1.4, 1.4, M['hull'], axis='Z', verts=20)
    # spine from the turret to the stern, stern block with nozzle
    prism('spine', mirror_x([(0, 11.2), (0.9, 11.2), (1.3, 5.0), (1.4, -1.0), (1.1, -9.0), (1.4, -13.8), (0, -13.8)]), 3.0, 7.0, M['hull'], bevel=0.15)
    box('spinehatch', (0, 6.4, 7.2), (1.1, 5.0, 0.6), M['dark'], bevel=0.05)
    box('spinehatch_aft', (0, -4.4, 7.2), (1.4, 5.4, 0.6), M['dark'], bevel=0.05)
    prism('sternblock', mirror_x([(0, -21.6), (1.0, -21.6), (2.8, -20.6), (3.8, -23.0), (3.1, -26.2), (0, -26.2)]), 0.0, 5.4, M['hull'], bevel=0.2)
    prism('sternnozzle', mirror_x([(0, -26.2), (3.1, -26.2), (2.2, -27.8), (1.2, -28.5), (0, -28.5)]), 0.0, 4.0, M['nozzle'], bevel=0.1)
    box('sternrib', (0, -18.0, 4.8), (1.2, 7.4, 1.0), M['hull'], bevel=0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.12):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # head: shoulder, side recess, pads and hatches along the neck
        part('shoulder', [(4.4, 19.0), (5.4, 19.4), (5.6, 13.0), (5.0, 11.4), (5.0, 10.2), (4.0, 9.8), (3.8, 12.4), (3.7, 16.0)], 1.0, 5.4, 'hull', 0.1)
        part('siderecess', [(4.2, 24.0), (4.6, 23.8), (5.4, 22.6), (5.4, 19.4), (4.4, 19.0)], 1.0, 5.0, 'nozzle', 0.05)
        part('pad', [(1.4, 16.8), (3.7, 16.0), (3.8, 12.4), (2.8, 11.6), (1.4, 11.6)], 2.0, 5.8, 'hull', 0.1)
        part('neckhatch', [(1.4, 10.0), (4.0, 9.8), (4.0, 6.2), (1.4, 6.2)], 3.0, 5.4, 'hull', 0.1)
        # waist: front plate, cargo door, side plate, rear plate
        part('waist_fore', [(1.3, 5.0), (4.8, 6.2), (5.6, 2.8), (3.7, 1.0), (1.4, 1.0)], 1.0, 5.6, 'hull', 0.1)
        part('door', [(1.4, 1.0), (3.7, 1.0), (3.7, -4.6), (1.4, -4.6)], 1.0, 5.0, 'dark', 0.1)
        box(f'doorbar_{n}', (s * 2.5, -1.8, 5.2), (0.9, 4.0, 0.6), M['hull'], bevel=0.05)
        part('waist_side', [(3.7, 1.0), (5.6, 2.8), (6.0, 1.2), (6.1, -4.6), (3.7, -4.6)], 1.0, 5.4, 'hull', 0.1)
        part('waist_aft', [(1.3, -4.6), (6.1, -4.6), (6.5, -8.0), (4.2, -8.6), (1.8, -9.6), (1.2, -9.0)], 1.0, 5.6, 'hull', 0.1)
        # forward fin in two plates
        part('finroot', [(5.3, 19.4), (6.2, 19.8), (6.2, 10.6), (5.4, 11.8)], 0.5, 2.0, 'dark', 0.0)
        part('fin_fore', [(5.9, 21.6), (9.8, 20.0), (9.8, 17.8), (9.4, 14.8), (5.8, 15.4)], 1.0, 3.6, 'hull', 0.1)
        part('fin_aft', [(5.8, 15.4), (9.4, 14.8), (9.0, 11.4), (7.4, 7.8), (6.3, 6.2), (6.0, 6.2)], 1.0, 3.2, 'hull', 0.1)
        part('finpanel', [(6.8, 19.8), (8.8, 19.0), (8.8, 16.4), (6.8, 16.4)], 3.6, 4.0, 'dark', 0.0)
        # nacelle: intake, outer cowl, main cover, inner strake, rear body with vents, tail fins
        part('nacellebase', [(6.9, -3.6), (8.6, -3.0), (9.0, -9.0), (7.8, -12.4), (6.4, -9.0)], -1.0, 0.8, 'dark', 0.0)
        part('intake', [(7.2, -2.2), (7.6, -0.9), (8.4, -0.4), (9.8, -0.5), (10.1, -2.0), (11.1, -2.4), (11.6, -5.0), (11.2, -9.4), (9.8, -8.8), (8.4, -7.4), (7.9, -7.0)], 0.0, 5.0, 'dark', 0.2)
        part('cowl', [(11.1, -2.0), (12.2, -3.4), (12.8, -5.0), (12.8, -11.0), (13.1, -11.6), (12.6, -13.6), (11.2, -15.0), (10.6, -18.0), (10.2, -20.6), (9.8, -16.0), (9.8, -8.8), (11.2, -9.4), (11.6, -5.0)],
             0.0, 6.0, 'hull', 0.2)
        part('cowlstep', [(9.8, -11.0), (12.8, -11.0), (13.1, -11.6), (12.6, -13.6), (11.2, -15.0), (9.8, -14.4)], 6.0, 6.5, 'hull', 0.05)
        part('cover', [(8.4, -7.4), (9.8, -8.8), (9.8, -16.0), (7.2, -19.4), (5.5, -17.0), (5.5, -15.2), (7.8, -12.0), (8.2, -9.6)], 0.0, 7.0, 'hull', 0.2)
        part('strake', [(6.4, -4.4), (7.2, -3.2), (7.9, -7.0), (8.2, -9.6), (7.8, -12.0), (5.5, -15.2), (5.0, -11.6), (6.5, -8.0)], 0.0, 4.8, 'hull', 0.1)
        part('strakeslot', [(7.4, -8.2), (8.0, -9.0), (7.4, -11.8), (6.6, -12.6)], 4.8, 5.2, 'nozzle', 0.0)
        part('rear', [(3.7, -13.4), (5.0, -11.6), (5.5, -15.2), (5.5, -17.0), (7.2, -19.4), (9.8, -16.0), (10.4, -19.6), (10.2, -23.0), (9.2, -25.6), (8.7, -28.8), (8.1, -28.8), (8.0, -27.6), (6.3, -27.6), (5.9, -29.1), (5.5, -29.1),
                      (5.0, -27.0), (4.2, -23.0), (3.7, -19.0)], 0.0, 5.6, 'hull', 0.15)
        part('rearvent', [(5.4, -17.0), (7.0, -19.4), (7.0, -23.4), (5.4, -21.8)], 5.6, 6.1, 'dark', 0.0)
        box(f'rearslot_{n}', (s * 8.4, -22.4, 5.8), (0.9, 3.4, 0.5), M['nozzle'], bevel=0.0)
        cyl(f'sterndrum_{n}', (s * 2.2, -17.6, 4.6), 1.6, 1.0, M['hull'], axis='Z', verts=20)
        part('tailfin', [(3.4, -23.6), (4.3, -23.2), (4.7, -27.0), (4.4, -30.4), (3.5, -30.4)], 1.0, 3.6, 'hull', 0.05)
        box(f'sideslat_{n}', (s * 10.2, -22.8, 2.0), (0.7, 4.0, 1.0), M['dark'], bevel=0.0)
    sides(side)
    return {'length': 61.0, 'span': 26.4}


def rsi_polaris(M):
    """RSI Polaris, 155 m, corvette. Glazed bow tip in a blunt nose between two torpedo launchers, bow shells with
    small fins, narrow neck with the bridge spine and two turrets, wedge hull with armoured flanks and a turret pod on
    each side, large hangar roof with folding doors, stepped stern block and two engine clusters on open arms.
    The ship is drawn very small for its size (about 1 pixel per metre on the touchscreen), so neighbouring parts share
    their edges: one line between two parts instead of two that would run together."""
    # bow: glass tip, nose shoulders, nose cap
    prism('glass', mirror_x([(0, 77.5), (2.5, 77.5), (4.0, 71.6), (4.8, 67.2), (0, 67.2)]), 3.0, 7.6, M['glass'], bevel=0.2)
    prism('glassframe', mirror_x([(0, 71.8), (4.0, 71.8), (4.8, 67.2), (0, 67.2)]), 3.0, 8.4, M['glass'], bevel=0.2)
    prism('noseframe', mirror_x([(0, 67.4), (5.0, 67.2), (7.5, 66.5), (8.8, 63.2), (8.8, 50.0), (0, 50.0)]), 0.0, 9.0, M['hull'], bevel=0.4)
    prism('bowbase', mirror_x([(0, 60.0), (9.0, 60.0), (12.6, 52.0), (14.0, 46.0), (12.4, 40.0), (0, 40.0)]), 0.0, 2.8, M['dark'], bevel=0.3)
    prism('nosecap', mirror_x([(0, 68.2), (2.7, 68.2), (4.4, 66.2), (6.2, 62.4), (7.0, 58.0), (7.0, 40.6), (0, 40.6)]), 7.0, 12.0, M['hull'], bevel=0.4)
    prism('nosepanel', mirror_x([(0, 62.4), (2.8, 62.4), (4.4, 60.4), (4.4, 58.8), (0, 58.8)]), 12.0, 12.6, M['hull'], bevel=0.1)
    # keel under neck and hull, sloping inwards to the bottom (only visible in the three-quarter view)
    prism('keel', mirror_x([(0, 56.0), (4.0, 50.0), (6.6, 20.0), (15.6, -14.0), (16.4, -34.0), (5.0, -54.0), (0, -54.0)]), -8.0, 3.0, M['dark'], bevel=0.6, top_inset=-0.7)
    # neck and wedge hull
    prism('neck', mirror_x([(0, 44.0), (12.0, 44.0), (12.4, 38.0), (12.4, 31.6), (13.2, 28.4), (0, 28.4)]), 0.0, 10.0, M['hull'], bevel=0.4)
    prism('hull', mirror_x([(0, 30.0), (12.8, 30.0), (18.4, 23.2), (18.4, 20.8), (19.2, 19.6), (25.2, 0.2), (27.6, -4.4), (30.1, -14.0), (32.2, -18.6),
                            (33.8, -24.6), (33.8, -29.0), (31.6, -36.6), (27.4, -45.2), (25.8, -46.6), (22.0, -48.4), (17.6, -52.0), (13.6, -54.8), (0, -54.8)]),
          2.0, 11.0, M['hull'], bevel=0.6)
    # fore deck with the command deck on it
    prism('foredeck', mirror_x([(0, 29.8), (9.9, 29.8), (12.9, 25.0), (10.0, 18.0), (12.8, 14.0), (16.0, -8.0), (0, -8.0)]), 10.0, 13.0, M['hull'], bevel=0.3)
    prism('commanddeck', mirror_x([(0, 23.0), (4.4, 23.0), (6.4, 15.6), (5.8, 8.0), (3.8, 2.0), (3.6, -1.2), (0, -1.2)]), 13.0, 15.0, M['hull'], bevel=0.25)
    prism('commandhatch', mirror_x([(0, 14.2), (1.6, 14.2), (2.4, 12.6), (1.4, 10.6), (0, 10.6)]), 15.0, 15.8, M['dark'], bevel=0.1)
    box('commandrail', (0, 3.8, 15.4), (3.0, 7.6, 0.8), M['dark'], bevel=0.1)
    # bridge spine from the nose to the fore deck
    prism('spine', mirror_x([(0, 56.6), (1.5, 56.6), (3.4, 52.8), (3.4, 36.4), (5.5, 33.4), (5.6, 29.6), (4.2, 22.8), (2.9, 19.6), (0, 19.6)]), 12.0, 17.0, M['hull'], bevel=0.35)
    prism('spinetop', mirror_x([(0, 51.6), (0.8, 51.6), (1.6, 48.0), (1.6, 34.6), (0, 34.6)]), 17.0, 18.6, M['dark'], bevel=0.2)
    box('spinestep', (0, 26.4, 17.4), (3.2, 5.0, 0.8), M['hull'], bevel=0.1)
    # raised rim that carries the hangar roof and narrows towards the stern
    prism('rim', mirror_x([(0, -1.2), (6.3, -1.2), (14.8, -7.4), (17.4, -16.0), (19.3, -24.0), (19.4, -34.6), (13.2, -47.4), (9.6, -61.4), (6.6, -57.6), (0, -57.6)]),
          11.0, 15.0, M['hull'], bevel=0.35)
    prism('roof', mirror_x([(0, -2.8), (5.6, -2.8), (12.0, -8.4), (15.4, -24.0), (15.4, -34.8), (10.8, -46.4), (0, -46.4)]), 15.0, 17.0, M['hull'], bevel=0.3)
    prism('lift', mirror_x([(0, -5.0), (2.0, -5.0), (2.0, -9.0), (1.0, -10.6), (0, -10.6)]), 17.0, 18.0, M['dark'], bevel=0.1)
    prism('roofdiamond', mirror_x([(0, -13.8), (2.9, -18.4), (2.9, -22.8), (1.7, -24.4), (0, -24.4)]), 17.0, 18.0, M['dark'], bevel=0.1)
    prism('roofhub', mirror_x([(0, -34.4), (2.6, -34.4), (2.6, -37.6), (0, -41.4)]), 17.0, 18.0, M['dark'], bevel=0.1)
    # stern: block with ribs, dorsal spine, turret and transom
    prism('stern', mirror_x([(0, -54.0), (8.6, -54.0), (9.8, -61.4), (8.8, -69.4), (8.8, -77.5), (0, -77.5)]), -2.0, 10.0, M['hull'], bevel=0.4)
    prism('dorsal', mirror_x([(0, -46.4), (2.3, -46.4), (2.3, -57.4), (1.5, -58.4), (1.5, -62.6), (0, -62.6)]), 15.0, 17.0, M['dark'], bevel=0.2)
    cyl('sternturret', (0, -65.0, 11.4), 3.0, 3.0, M['hull'], axis='Z', verts=20)
    cyl('sternturret_top', (0, -65.0, 13.2), 1.2, 1.2, M['nozzle'], axis='Z')
    prism('transom', mirror_x([(0, -72.6), (3.4, -72.6), (6.8, -77.5), (0, -77.5)]), 10.0, 11.4, M['dark'], bevel=0.2)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.2):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # bow: outer shell in two steps, torpedo launcher with its rear hatch, fin
        part('bowshell', [(8.8, 63.2), (9.7, 63.2), (10.8, 60.2), (12.4, 58.2), (14.8, 53.2), (15.8, 48.6), (16.7, 44.6), (14.0, 46.4), (12.0, 50.0), (8.8, 58.0)], 3.0, 8.0, 'hull', 0.3)
        part('bowshell_aft', [(11.0, 51.0), (14.0, 46.6), (16.6, 44.8), (16.5, 42.4), (15.9, 40.0), (14.1, 36.4), (13.6, 34.4), (12.2, 33.8), (11.0, 41.0)], 1.0, 6.5, 'dark', 0.3)
        part('launcher', [(7.0, 58.0), (8.2, 60.0), (9.6, 60.0), (10.6, 57.0), (11.9, 50.0), (12.1, 45.4), (11.5, 40.6), (7.0, 40.6)], 9.0, 14.0, 'hull', 0.35)
        part('launcher_hatch', [(7.0, 46.6), (12.1, 46.6), (12.1, 45.4), (11.5, 40.6), (7.0, 40.6)], 13.0, 14.8, 'dark', 0.15)
        part('bowfin', [(15.6, 40.0), (16.4, 39.6), (21.2, 32.2), (20.7, 32.0), (17.7, 35.2), (15.2, 38.6)], 3.0, 3.8, 'hull', 0.05)
        # neck: plate beside the spine, turret on the fore deck
        part('neckplate', [(5.4, 33.4), (8.5, 37.8), (9.9, 31.0), (9.4, 29.8), (5.4, 29.8)], 10.0, 14.0, 'hull', 0.2)
        cyl(f'turret_{n}', (s * 8.1, 25.0, 13.8), 2.4, 1.8, M['hull'], axis='Z', verts=20)
        box(f'turretgun_{n}', (s * 8.1, 27.4, 14.8), (1.3, 3.8, 0.8), M['nozzle'], bevel=0.05)
        # fore deck fittings
        part('deckslat', [(8.0, 14.6), (9.6, 14.6), (8.6, 6.6), (7.2, 6.6)], 13.0, 14.2, 'dark', 0.1)
        box(f'deckbox_{n}', (s * 8.8, 1.6, 13.4), (2.6, 2.8, 0.9), M['nozzle'], bevel=0.05)
        # flanks: shoulder, inner armour in two steps, outer armour in three plates
        part('shoulder', [(13.4, 28.6), (18.4, 23.2), (18.4, 20.8), (17.4, 13.0), (15.4, 19.8)], 11.0, 12.4, 'dark', 0.2)
        part('flank', [(14.8, 19.4), (12.8, 16.4), (14.6, 1.0), (15.4, -7.4), (17.4, -16.0), (19.2, -23.8), (19.9, -10.6), (20.4, 1.2), (17.4, 12.8)], 11.0, 13.4, 'hull', 0.25)
        part('flank_fore', [(14.8, 19.4), (12.8, 16.4), (14.2, 4.8), (17.0, 4.8), (18.8, 7.6), (17.4, 12.8)], 13.0, 14.2, 'hull', 0.1)
        part('armour_fore', [(19.2, 19.6), (25.2, 0.2), (22.8, 1.2), (20.4, 1.2), (17.5, 12.8)], 11.0, 12.6, 'hull', 0.2)
        part('armour_mid', [(25.2, 0.0), (27.6, -4.4), (30.1, -14.0), (28.0, -14.8), (25.0, -13.8), (20.2, -9.6), (20.4, 1.2), (22.8, 1.0)], 11.0, 13.2, 'hull', 0.2)
        part('armour_aft', [(30.2, -14.4), (32.2, -18.6), (33.8, -24.6), (33.6, -26.0), (31.8, -25.4), (31.8, -30.0), (27.0, -30.0), (27.0, -26.0), (25.6, -20.0), (22.4, -14.0), (28.0, -14.8)],
             11.0, 12.6, 'hull', 0.2)
        box(f'armourvent_{n}', (s * 28.9, -20.4, 12.8), (1.7, 4.2, 0.7), M['nozzle'], bevel=0.05, rot=(0, 0, s * 14))
        part('skirt', [(26.8, -30.0), (33.4, -30.0), (31.6, -36.6), (27.4, -45.2), (25.2, -42.4), (26.6, -37.4)], 10.0, 11.8, 'dark', 0.1)
        # turret pod with dome and long barrel, plate behind it
        part('turretpod', [(20.4, -10.0), (25.6, -20.0), (27.0, -26.0), (26.6, -37.4), (25.2, -42.4), (18.0, -42.4), (19.2, -24.0)], 11.0, 14.0, 'hull', 0.3)
        cyl(f'poddome_{n}', (s * 23.1, -26.8, 14.8), 2.5, 1.8, M['hull'], axis='Z', verts=20)
        box(f'podbarrel_{n}', (s * 23.1, -34.6, 14.8), (1.5, 11.0, 1.2), M['nozzle'], bevel=0.05)
        part('aftplate', [(15.6, -42.4), (25.2, -42.4), (27.4, -45.2), (25.8, -46.6), (22.0, -48.4), (17.8, -51.8), (12.4, -50.4)], 10.0, 12.4, 'hull', 0.2)
        part('winglet', [(32.4, -25.4), (33.8, -27.0), (34.2, -30.4), (36.6, -35.2), (38.0, -39.0), (37.2, -40.0), (35.4, -38.0), (33.2, -35.2), (32.4, -34.4)], 6.0, 13.0, 'hull', 0.15)
        # hangar roof: three folding doors per side
        part('door_fore', [(4.6, -5.0), (6.2, -5.0), (10.2, -9.0), (12.8, -24.4), (6.4, -24.4), (6.4, -21.8), (4.6, -18.2)], 17.0, 17.7, 'hull', 0.1)
        part('door_mid', [(6.0, -26.6), (13.0, -26.6), (13.0, -29.8), (11.0, -32.0), (6.0, -32.0)], 17.0, 17.7, 'hull', 0.1)
        part('door_aft', [(6.4, -34.4), (12.8, -34.4), (9.4, -44.2), (6.4, -44.2)], 17.0, 17.7, 'hull', 0.1)
        # stern deck: window and rib
        part('sternwindow', [(4.4, -48.8), (9.6, -48.8), (8.4, -52.0), (4.8, -52.0)], 15.0, 15.6, 'dark', 0.1)
        part('sternrib', [(5.6, -57.8), (7.4, -59.0), (4.8, -71.0), (3.2, -71.0)], 10.0, 12.0, 'hull', 0.1)
        # dark radiators beside the stern, open arm with its hatch and the clamp that carries the engines
        part('radiator_in', [(9.0, -54.0), (15.2, -54.0), (13.8, -58.4), (11.6, -61.6), (9.8, -69.4), (8.6, -69.4)], 1.0, 4.0, 'dark', 0.1)
        part('radiator_out', [(12.2, -60.6), (14.8, -55.0), (16.0, -55.2), (17.8, -58.8), (18.2, -64.8), (12.6, -68.2), (12.6, -63.0)], 1.0, 3.6, 'dark', 0.1)
        part('arm', [(8.8, -70.0), (12.0, -68.6), (17.8, -64.4), (20.2, -66.0), (20.2, -70.4), (18.4, -71.2), (9.2, -77.5), (8.8, -77.5)], 2.0, 8.0, 'hull', 0.3)
        part('armtail', [(18.4, -70.4), (20.4, -69.8), (20.4, -72.8), (19.6, -72.8)], 3.0, 6.0, 'dark', 0.05)
        part('armhatch', [(8.8, -71.8), (12.2, -70.4), (13.4, -73.0), (8.8, -75.8)], 8.0, 8.6, 'dark', 0.1)
        part('clamp', [(17.4, -54.8), (20.6, -54.2), (22.0, -56.6), (22.0, -67.0), (18.6, -67.4), (17.8, -64.4), (18.0, -58.6)], 3.0, 10.0, 'dark', 0.2)
        box(f'clampbar_{n}', (s * 20.0, -61.6, 10.4), (4.2, 4.0, 1.0), M['nozzle'], bevel=0.1)
        # engine cluster: inner nacelle, feed pipe, long intake, outer nacelle, antenna
        part('enginebase', [(21.8, -51.0), (30.2, -51.0), (31.0, -60.0), (30.2, -73.4), (21.8, -73.4)], -2.0, -1.0, 'dark', 0.1)
        part('engine_in', [(20.6, -49.6), (23.8, -48.9), (26.4, -50.2), (26.4, -73.8), (23.0, -73.8), (21.7, -73.2), (21.7, -59.8), (20.6, -56.0)], 0.0, 12.0, 'hull', 0.4)
        part('engine_in_cap', [(20.6, -49.6), (23.8, -48.9), (24.0, -56.0), (22.4, -58.4), (21.2, -58.0), (20.6, -56.0)], 11.0, 12.8, 'dark', 0.1)
        part('engine_in_aft', [(21.7, -62.0), (24.0, -64.6), (26.4, -64.6), (26.4, -73.8), (23.0, -73.8), (21.7, -73.2)], 11.0, 12.8, 'hull', 0.1)
        part('pipe', [(27.1, -46.6), (29.6, -45.4), (29.6, -57.6), (28.8, -60.8), (28.8, -71.2), (26.3, -71.2), (26.3, -52.0), (27.1, -50.6)], 8.0, 14.0, 'hull', 0.3)
        part('intake', [(29.8, -44.8), (30.8, -44.8), (30.8, -60.0), (28.8, -62.0), (29.4, -48.0)], 5.0, 12.0, 'dark', 0.1)
        part('engine_out', [(30.6, -52.2), (32.6, -52.6), (34.0, -55.2), (35.0, -58.4), (35.5, -62.0), (35.3, -69.6), (34.0, -73.8), (26.0, -73.8), (26.0, -69.0), (28.8, -60.0)], -1.0, 10.0, 'hull', 0.4)
        part('engine_out_cap', [(30.6, -52.2), (32.6, -52.6), (34.0, -55.2), (34.9, -58.0), (30.6, -58.0)], 9.0, 10.8, 'dark', 0.15)
        part('engine_out_tail', [(26.4, -70.0), (35.2, -70.0), (34.0, -73.8), (26.4, -73.8)], 9.0, 10.8, 'dark', 0.1)
        part('antenna', [(29.8, -58.8), (30.6, -58.8), (38.6, -69.0), (37.8, -69.0)], 13.0, 13.6, 'hull', 0.0)
        cyl(f'nozzle_in_{n}', (s * 24.4, -73.4, 5.5), 1.9, 1.6, M['nozzle'])
        cyl(f'nozzle_out_{n}', (s * 31.0, -73.4, 4.5), 2.4, 1.6, M['nozzle'])
    sides(side)
    return {'length': 155.0, 'span': 77.2}


def rsi_galaxy(M):
    """RSI Galaxy, 120 m, modular carrier. Two long bow blades either side of a sunken prow deck, bridge canopy in a
    well behind it, broad hull with vents, side armour and the module bay with its octagonal hatch, open side frames
    with a gun at the widest point, rear frame running down to the transom around the aft bay, two engine nacelles
    with radiator fins. Drawn small for its size like the Polaris, so neighbouring parts share their edges."""
    # prow deck between the blades, keel rib on it
    prism('prow', mirror_x([(0, 57.5), (2.0, 57.5), (2.6, 53.0), (4.2, 42.0), (4.9, 32.6), (5.8, 31.4), (0, 31.4)]), 0.0, 7.0, M['hull'], bevel=0.3)
    prism('prowbase', mirror_x([(0, 57.0), (2.8, 57.0), (5.4, 44.0), (8.0, 32.0), (0, 32.0)]), -1.0, 3.4, M['dark'], bevel=0.2)
    prism('prowrib', mirror_x([(0, 55.4), (1.6, 55.4), (1.6, 45.6), (0.9, 44.2), (0, 44.2)]), 7.0, 8.2, M['dark'], bevel=0.15)
    # hull under the deck parts, keel below it (only visible in the three-quarter view)
    prism('keel', mirror_x([(0, 40.0), (3.0, 34.0), (6.0, 16.0), (9.6, -6.0), (9.6, -30.0), (4.0, -43.0), (0, -43.0)]), -8.0, 1.0, M['dark'], bevel=0.6, top_inset=-0.5)
    prism('hull', mirror_x([(0, 34.0), (6.4, 34.0), (13.4, 22.0), (14.6, 18.0), (14.2, 17.0), (13.2, 14.4), (14.4, 6.0), (15.4, 5.4), (17.2, -2.6), (17.8, -4.8), (16.4, -12.0),
                            (16.4, -34.0), (10.2, -40.0), (0, -40.0)]), 0.0, 8.0, M['hull'], bevel=0.5)
    # bridge: brow with its window slot, well, canopy in three panes, deck behind it
    prism('well', mirror_x([(0, 31.4), (5.8, 31.4), (6.2, 27.0), (6.2, 16.8), (3.2, 15.4), (0, 15.4)]), 8.0, 9.0, M['dark'], bevel=0.2)
    prism('brow', mirror_x([(0, 38.4), (1.4, 38.4), (4.4, 34.8), (5.8, 31.2), (3.8, 28.2), (0, 28.2)]), 7.0, 11.0, M['hull'], bevel=0.3)
    box('browslot', (0, 30.0, 11.2), (4.6, 1.8, 0.8), M['nozzle'], bevel=0.05)
    prism('browstep', mirror_x([(0, 35.4), (1.4, 35.4), (3.4, 33.0), (0, 33.0)]), 11.0, 11.6, M['hull'], bevel=0.1)
    prism('canopy_fore', mirror_x([(0, 27.4), (1.9, 27.4), (3.3, 24.0), (0, 24.0)]), 8.0, 12.0, M['glass'], bevel=0.15)
    prism('canopy_mid', mirror_x([(0, 24.0), (3.3, 24.0), (3.0, 20.2), (0, 20.2)]), 8.0, 12.6, M['glass'], bevel=0.15)
    prism('canopy_aft', mirror_x([(0, 20.2), (2.0, 20.2), (2.0, 15.4), (0, 15.4)]), 8.0, 12.0, M['glass'], bevel=0.15)
    prism('bridgedeck', mirror_x([(0, 15.4), (3.2, 15.4), (6.2, 16.8), (6.4, 14.2), (3.4, 11.2), (0, 11.2)]), 8.0, 11.0, M['hull'], bevel=0.25)
    # centre deck with the module bay and its octagonal hatch
    prism('deck', mirror_x([(0, 8.6), (4.4, 8.6), (5.4, 5.4), (8.2, 2.0), (8.4, 0.0), (9.6, -8.0), (9.8, -14.0), (9.8, -28.0), (0, -28.0)]), 8.0, 10.0, M['hull'], bevel=0.3)
    prism('deckstrip', mirror_x([(0, 8.6), (2.2, 8.6), (2.2, -0.4), (0, -0.4)]), 10.0, 11.0, M['hull'], bevel=0.15)
    prism('module', mirror_x([(0, -0.4), (2.4, -0.4), (4.4, -3.0), (4.4, -12.6), (2.2, -15.4), (0, -15.4)]), 10.0, 13.0, M['hull'], bevel=0.3)
    prism('modulehatch', mirror_x([(0, -2.8), (1.4, -2.8), (2.4, -4.2), (2.4, -11.6), (1.4, -13.0), (0, -13.0)]), 13.0, 14.0, M['dark'], bevel=0.2)
    box('modulelight', (0, -6.8, 14.2), (1.4, 3.6, 0.7), M['glass'], bevel=0.05)
    prism('dorsal', mirror_x([(0, -15.4), (2.2, -15.4), (2.2, -28.2), (0, -28.2)]), 10.0, 12.0, M['dark'], bevel=0.2)
    box('dorsalbar', (0, -22.0, 12.4), (1.6, 7.0, 1.0), M['hull'], bevel=0.1)
    # collar in front of the aft bay, bay in three steps
    prism('collar', mirror_x([(0, -28.2), (4.4, -28.2), (7.4, -26.0), (7.4, -29.4), (4.8, -32.4), (0, -32.4)]), 8.0, 13.0, M['hull'], bevel=0.3)
    prism('bay', mirror_x([(0, -32.0), (4.8, -32.4), (7.4, -29.4), (10.2, -38.0), (5.8, -42.4), (5.8, -44.8), (0, -44.8)]), 4.0, 8.6, M['hull'], bevel=0.2)
    prism('bayfloor', mirror_x([(0, -34.8), (4.6, -34.8), (6.8, -33.2), (8.0, -37.4), (4.6, -41.0), (0, -41.0)]), 8.6, 9.2, M['dark'], bevel=0.1)
    prism('baylift', mirror_x([(0, -36.4), (3.2, -36.4), (3.2, -39.4), (0, -39.4)]), 9.2, 10.0, M['hull'], bevel=0.1)
    # transom
    prism('transom', mirror_x([(0, -44.8), (7.2, -44.8), (9.8, -47.2), (8.2, -49.8), (0, -49.8)]), 0.0, 9.6, M['hull'], bevel=0.3)
    prism('transomvent', mirror_x([(0, -46.8), (6.0, -46.8), (6.0, -48.4), (0, -48.4)]), 9.6, 10.2, M['dark'], bevel=0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.2):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # bow blade in three plates, chine below it
        part('blade_fore', [(2.4, 60.0), (3.0, 58.6), (8.2, 45.2), (4.2, 42.8), (3.0, 52.0)], 3.0, 10.0, 'hull', 0.25)
        part('blade_mid', [(4.2, 42.8), (8.2, 45.2), (13.6, 30.2), (10.0, 28.0), (8.2, 30.2), (5.8, 31.8), (4.9, 33.0)], 3.0, 10.6, 'hull', 0.25)
        part('blade_aft', [(10.0, 28.0), (13.6, 30.2), (16.6, 20.6), (14.2, 17.4), (12.6, 21.6)], 3.0, 10.2, 'hull', 0.25)
        part('chine', [(5.8, 51.6), (7.2, 50.6), (9.0, 46.4), (10.6, 40.2), (12.4, 34.4), (8.0, 42.0)], 2.0, 6.0, 'dark', 0.15)
        # cheek beside the bridge, shoulder armour
        part('cheek', [(5.8, 31.6), (8.2, 30.2), (10.0, 28.0), (12.6, 21.6), (12.4, 19.6), (8.8, 19.6), (7.2, 16.6), (6.2, 16.6)], 8.0, 10.0, 'hull', 0.2)
        part('shoulder', [(7.2, 16.6), (8.8, 19.6), (12.6, 17.6), (13.4, 11.8), (11.6, 10.0)], 8.0, 10.6, 'dark', 0.25)
        # vent beside the deck
        part('vent', [(7.4, 9.6), (10.8, 6.4), (10.8, 4.6), (8.6, 2.6), (7.4, 3.0), (5.6, 6.0), (5.6, 8.0)], 8.0, 10.4, 'hull', 0.15)
        part('ventslot', [(7.6, 7.8), (9.4, 6.0), (8.2, 4.4), (6.8, 6.4)], 10.4, 11.0, 'nozzle', 0.05)
        # side armour in two plates, rear flank with hatch and slot
        part('armour_fore', [(8.4, 0.0), (13.6, 5.4), (15.4, 5.4), (17.2, -2.4), (10.4, -8.8), (9.6, -8.0)], 8.0, 9.4, 'hull', 0.2)
        part('armour_aft', [(10.4, -8.8), (17.2, -2.4), (17.8, -4.8), (15.0, -16.6), (9.8, -14.0)], 8.0, 10.4, 'dark', 0.2)
        part('flank', [(9.8, -14.0), (15.0, -16.6), (16.4, -20.4), (16.4, -28.0), (9.8, -28.0)], 8.0, 9.4, 'hull', 0.2)
        part('flankhatch', [(11.6, -17.4), (13.8, -18.4), (13.8, -21.0), (11.6, -20.0)], 9.4, 10.0, 'dark', 0.05)
        part('flankslot', [(10.8, -23.4), (14.6, -27.0), (12.4, -27.0), (10.8, -25.4)], 9.4, 10.0, 'nozzle', 0.05)
        # yoke that holds the module, conduit behind it
        part('yoke', [(4.4, -5.6), (6.8, -2.6), (9.0, -7.4), (9.0, -10.8), (6.8, -14.4), (4.4, -11.6)], 10.0, 11.6, 'hull', 0.15)
        cyl(f'yokedome_{n}', (s * 7.0, -9.4, 12.0), 1.1, 1.0, M['dark'], axis='Z', verts=16)
        part('louvre', [(2.2, -15.4), (4.4, -12.6), (5.2, -13.6), (5.2, -18.0), (2.2, -21.0)], 10.0, 12.6, 'hull', 0.1)
        part('conduit', [(5.4, -15.0), (7.6, -16.4), (7.6, -26.0), (5.4, -27.4)], 10.0, 11.4, 'dark', 0.1)
        # dark wall between the hull and the rear frame
        part('aftwall', [(7.4, -28.0), (16.4, -28.0), (16.4, -31.4), (10.2, -38.0), (7.4, -29.4)], 8.0, 9.0, 'dark', 0.1)
        box(f'afthatch_{n}', (s * 11.0, -30.4, 9.2), (2.4, 2.6, 0.6), M['hull'], bevel=0.05)
        # open side frame: shoulder with a small mast, band, long outer plate with its recess, inner strut
        part('frame_fore', [(14.2, 28.6), (17.4, 22.0), (19.2, 21.0), (20.3, 17.4), (15.4, 12.4), (15.2, 15.8), (14.2, 17.2), (13.6, 20.0)], 1.0, 7.0, 'hull', 0.2)
        part('mast', [(18.2, 21.6), (18.5, 23.4), (19.0, 23.4), (19.3, 20.8)], 3.0, 5.0, 'dark', 0.05)
        part('frame_band', [(20.3, 17.4), (21.8, 13.2), (16.8, 7.6), (15.4, 12.4)], 1.0, 8.0, 'dark', 0.2)
        part('frame_mid', [(21.8, 13.2), (23.0, 9.6), (27.0, -4.4), (28.4, -9.6), (21.8, -6.6), (20.2, 5.0), (20.0, 11.2)], 1.0, 8.6, 'hull', 0.2)
        part('frame_recess', [(21.6, 9.4), (22.6, 9.0), (26.0, -4.6), (23.2, -3.6), (21.8, 5.0)], 8.6, 9.0, 'dark', 0.05)
        part('frame_strut', [(16.8, 7.6), (20.0, 11.2), (20.2, 5.0), (21.8, -6.6), (18.2, -5.4), (19.0, -2.0)], 0.0, 5.0, 'dark', 0.1)
        # pylon from the hull to the outer block, in two plates
        part('pylon_rim', [(17.8, -4.8), (21.8, -6.6), (28.4, -9.6), (28.8, -10.6), (23.8, -10.2), (17.2, -7.2)], 2.0, 9.0, 'hull', 0.1)
        part('pylon_fore', [(17.2, -7.2), (23.8, -10.2), (23.8, -15.2), (15.8, -11.8)], 2.0, 7.6, 'hull', 0.1)
        part('pylon_aft', [(15.8, -11.8), (23.8, -15.2), (23.8, -19.2), (20.0, -23.2), (15.6, -20.6)], 2.0, 6.6, 'dark', 0.1)
        part('pylon_panel', [(16.2, -14.4), (21.4, -16.6), (21.4, -19.2), (20.0, -20.8), (16.2, -18.8)], 6.6, 7.2, 'hull', 0.05)
        # outer block with the gun
        part('block_frame', [(23.8, -10.2), (25.4, -10.4), (25.4, -23.4), (23.8, -23.4)], 1.0, 9.6, 'hull', 0.1)
        part('block_fore', [(25.4, -10.4), (28.8, -10.6), (29.0, -14.6), (25.4, -14.6)], 1.0, 8.0, 'hull', 0.1)
        part('block_aft', [(25.4, -14.6), (29.7, -14.6), (29.9, -21.0), (29.4, -23.0), (25.4, -23.4)], 1.0, 9.0, 'dark', 0.2)
        box(f'blockhatch_{n}', (s * 28.0, -17.6, 9.2), (1.4, 2.6, 0.5), M['nozzle'], bevel=0.05)
        part('gunmount', [(28.8, -10.8), (30.0, -11.8), (31.2, -11.8), (31.2, -13.6), (30.0, -14.0), (28.8, -13.0)], 3.0, 6.0, 'dark', 0.05)
        box(f'gunbarrel_{n}', (s * 30.6, -9.4, 4.8), (0.6, 5.4, 0.6), M['nozzle'], bevel=0.0)
        # rear frame: dark inner beam, light outer plate, joint with its hatch
        part('beam_in', [(23.8, -18.8), (23.9, -23.4), (12.8, -37.4), (7.2, -44.8), (5.8, -44.8), (5.8, -42.4), (16.4, -31.4), (16.4, -28.4)], 2.0, 10.0, 'dark', 0.2)
        part('beam_out', [(23.9, -23.4), (29.4, -23.0), (21.0, -34.0), (14.0, -40.0), (12.4, -37.9)], 2.0, 9.0, 'hull', 0.25)
        part('beamslot_fore', [(23.6, -26.0), (24.2, -28.4), (23.4, -28.4), (22.8, -26.6)], 9.0, 9.4, 'nozzle', 0.0)
        part('beamslot_aft', [(19.8, -30.4), (20.4, -33.0), (19.6, -33.0), (19.0, -31.2)], 9.0, 9.4, 'nozzle', 0.0)
        part('joint', [(12.4, -37.9), (14.0, -40.0), (13.6, -43.2), (9.8, -47.2), (7.2, -44.8)], 2.0, 9.4, 'hull', 0.2)
        part('jointhatch', [(11.6, -40.8), (12.8, -42.2), (9.8, -45.6), (8.6, -44.4)], 9.4, 10.0, 'dark', 0.05)
        # stern corner and the machinery between it and the nacelle
        part('corner', [(9.8, -47.2), (11.6, -45.4), (11.6, -51.8), (9.4, -51.8), (7.2, -49.8), (8.2, -49.8)], 0.0, 8.0, 'hull', 0.15)
        part('machinery', [(11.6, -45.4), (13.6, -43.2), (14.4, -42.0), (14.2, -51.8), (11.6, -51.8)], 0.0, 6.0, 'dark', 0.1)
        part('nacelle_root', [(13.4, -39.4), (16.6, -36.8), (19.0, -37.4), (16.0, -42.0), (14.4, -44.0), (13.0, -43.8)], 0.0, 7.0, 'dark', 0.1)
        # engine nacelle: inner shell, dark intake, outer shell with dome and hatch, tail boom
        part('nacelle_in', [(14.2, -42.6), (15.4, -40.6), (18.2, -39.8), (18.2, -56.0), (16.2, -56.0), (15.0, -54.4), (13.8, -52.6)], -1.0, 8.0, 'hull', 0.3)
        part('nacelle_intake', [(16.0, -41.2), (18.2, -40.4), (18.2, -53.6), (16.0, -51.6)], 8.0, 8.6, 'nozzle', 0.05)
        part('nacelle_out', [(15.4, -40.4), (18.2, -37.8), (20.2, -36.8), (21.3, -38.4), (21.5, -45.0), (21.5, -51.0), (21.0, -55.0), (18.4, -55.0), (18.2, -40.0)], -1.0, 10.0, 'hull', 0.3)
        part('nacelle_cap', [(15.4, -40.4), (18.2, -37.8), (20.2, -36.8), (21.3, -38.4), (21.4, -40.4), (18.2, -40.4)], 10.0, 10.6, 'dark', 0.1)
        cyl(f'nacelle_dome_{n}', (s * 19.8, -43.6, 10.4), 1.2, 1.0, M['hull'], axis='Z', verts=16)
        box(f'nacelle_hatch_{n}', (s * 19.8, -49.6, 10.2), (1.6, 3.4, 0.6), M['nozzle'], bevel=0.05)
        part('tailboom', [(18.5, -52.8), (21.0, -52.8), (20.7, -58.6), (20.4, -60.0), (19.4, -60.0), (18.9, -56.4)], 2.0, 10.8, 'hull', 0.1)
        cyl(f'nozzle_{n}', (s * 16.8, -55.6, 3.5), 1.6, 1.6, M['nozzle'])
        # radiator fin: panel, dark strip, end plate
        part('fin', [(21.4, -38.8), (26.4, -34.6), (26.6, -33.0), (28.0, -33.0), (29.2, -34.6), (28.6, -40.6), (21.5, -45.8)], 3.0, 5.0, 'hull', 0.05)
        part('finstrip', [(21.4, -40.4), (28.2, -34.8), (28.4, -37.4), (21.5, -43.0)], 5.0, 5.8, 'dark', 0.05)
        part('finplate', [(28.0, -33.4), (29.3, -34.6), (29.4, -42.0), (28.9, -43.4), (28.2, -41.4)], 2.0, 8.0, 'dark', 0.05)
    sides(side)
    return {'length': 120.0, 'span': 62.6}


def rsi_perseus(M):
    """RSI Perseus, 100 m, gunship. Pointed bow with the front turret and bridge in a groove, side cheeks, missile
    blocks with bumpers on the flanks, long rear turret spine with its dome, swept armour wings with small tips, twin
    stern bodies between two large engine pods."""
    # base under all plates, keel below it
    prism('keel', mirror_x([(0, 38.0), (2.4, 32.0), (6.0, 8.0), (9.0, -12.0), (6.0, -34.0), (0, -38.0)]), -7.0, 1.0, M['dark'], bevel=0.5, top_inset=-0.4)
    prism('hull', mirror_x([(0, 50.0), (2.0, 48.0), (2.9, 45.0), (5.0, 39.4), (7.4, 31.8), (8.0, 26.4), (9.8, 24.2), (10.9, 23.0), (14.4, 10.0), (14.8, 9.0),
                            (14.8, -10.0), (18.4, -14.6), (18.4, -24.4), (11.0, -29.0), (9.0, -30.0), (9.0, -33.0), (7.8, -35.0), (7.8, -39.4), (4.4, -42.8),
                            (3.4, -43.2), (2.0, -44.2), (0, -44.2)]), 0.0, 6.0, M['hull'], bevel=0.4)
    # bow: beak, groove with the front turret, bridge glass, housing behind it
    prism('beak', mirror_x([(0, 50.0), (2.0, 48.0), (2.9, 45.0), (1.4, 42.4), (0, 43.8)]), 5.0, 8.0, M['hull'], bevel=0.2)
    prism('groove', mirror_x([(0, 43.8), (1.4, 41.0), (2.6, 34.0), (2.8, 28.0), (0, 28.0)]), 6.0, 7.0, M['dark'], bevel=0.1)
    prism('frontturret', mirror_x([(0, 38.6), (1.3, 37.6), (1.3, 32.0), (0, 32.0)]), 7.0, 9.6, M['hull'], bevel=0.15)
    prism('bridgeglass', mirror_x([(0, 32.0), (1.7, 32.0), (1.3, 28.0), (0, 28.0)]), 7.0, 10.4, M['glass'], bevel=0.1)
    prism('housing', mirror_x([(0, 28.0), (2.8, 28.0), (4.2, 27.0), (4.4, 22.6), (2.8, 20.0), (0, 20.0)]), 6.0, 11.0, M['hull'], bevel=0.25)
    prism('housingstep', mirror_x([(0, 26.8), (1.6, 26.8), (1.6, 23.8), (0.8, 22.2), (0, 22.2)]), 11.0, 11.8, M['dark'], bevel=0.1)
    # deck in two panels, bed of the rear turret's gun
    prism('deck_fore', mirror_x([(0, 20.0), (2.8, 20.0), (4.4, 22.0), (5.6, 15.6), (6.0, 9.8), (0, 9.8)]), 6.0, 9.0, M['hull'], bevel=0.2)
    prism('deck_aft', mirror_x([(0, 9.8), (6.0, 9.8), (6.0, -0.6), (3.0, 1.6), (0, 1.6)]), 6.0, 8.4, M['hull'], bevel=0.2)
    prism('gunbed', mirror_x([(0, 9.8), (1.6, 9.8), (3.0, 1.6), (0, 1.6)]), 8.4, 9.0, M['dark'], bevel=0.1)
    box('turretbarrel', (0, 5.0, 10.0), (1.4, 8.0, 1.4), M['nozzle'], bevel=0.1)
    # rear turret: dome and long spine down to the stern
    prism('dome', mirror_x([(0, 1.4), (1.8, 1.4), (3.4, -1.4), (3.6, -4.6), (2.4, -7.0), (0, -7.0)]), 6.0, 12.0, M['glass'], bevel=0.3)
    prism('spine', mirror_x([(0, -2.4), (0.9, -2.4), (2.4, -6.6), (2.4, -30.0), (1.5, -33.0), (1.5, -38.6), (0, -38.6)]), 10.0, 14.0, M['hull'], bevel=0.25)
    box('spinerail', (0, -11.0, 14.3), (1.3, 7.6, 0.7), M['nozzle'], bevel=0.05)
    box('spinehatch', (0, -20.4, 14.3), (2.0, 6.0, 0.7), M['dark'], bevel=0.1)
    box('spinehatch_aft', (0, -27.4, 14.3), (2.0, 3.6, 0.7), M['dark'], bevel=0.1)
    prism('tail', mirror_x([(0, -38.6), (1.5, -38.6), (2.0, -41.0), (3.4, -42.8), (2.0, -44.2), (0, -44.2)]), 5.0, 9.6, M['hull'], bevel=0.15)
    cyl('taildome', (0, -41.6, 10.0), 0.9, 0.9, M['dark'], axis='Z', verts=16)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.15):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # bow: blade beside the groove, chine, strip that runs back along the deck
        part('blade', [(1.4, 42.4), (3.0, 39.6), (7.0, 26.2), (4.8, 24.2), (4.2, 27.0), (2.8, 28.2), (2.6, 34.0)], 5.0, 9.0, 'hull', 0.2)
        part('chine', [(1.4, 42.4), (2.9, 45.0), (5.0, 39.4), (7.4, 31.8), (8.0, 26.4), (7.0, 26.2), (3.0, 39.6)], 4.0, 7.4, 'dark', 0.15)
        part('strip', [(4.8, 24.2), (7.0, 26.2), (8.0, 26.4), (8.7, 16.0), (8.8, 8.4), (8.8, -5.6), (6.0, -3.4), (6.0, 9.8), (5.6, 15.6)], 5.0, 8.0, 'hull', 0.15)
        # cheek with its recess, slot and mast
        part('cheek', [(8.0, 26.4), (9.8, 24.2), (10.9, 23.0), (14.4, 10.0), (9.8, 10.8), (8.7, 14.0)], 4.0, 7.4, 'hull', 0.2)
        part('cheekrecess', [(8.2, 25.4), (9.6, 23.8), (9.6, 20.6), (8.6, 21.0)], 7.4, 8.0, 'dark', 0.05)
        box(f'cheekslot_{n}', (s * 10.4, 17.4, 7.6), (0.9, 2.2, 0.6), M['nozzle'], bevel=0.0)
        part('mast', [(10.0, 25.8), (10.5, 25.8), (11.0, 23.4), (10.0, 23.8)], 3.0, 5.0, 'nozzle', 0.0)
        # missile block on the flank: two plates, door, recess, bumpers
        part('block_fore', [(8.8, 8.4), (9.8, 10.8), (14.4, 10.0), (14.8, 9.0), (14.8, 4.6), (10.4, 7.2)], 5.0, 8.4, 'hull', 0.15)
        part('door', [(11.6, 6.4), (14.8, 4.6), (14.8, -3.8), (13.4, -3.8), (11.6, -2.2)], 5.0, 8.4, 'dark', 0.15)
        part('blockrecess', [(11.0, -4.6), (13.6, -6.4), (13.6, -8.8), (11.0, -6.8)], 5.4, 6.8, 'dark', 0.05)
        box(f'bumper_fore_{n}', (s * 15.4, 7.8, 4.0), (1.8, 1.8, 2.0), M['dark'], bevel=0.1)
        box(f'bumper_mid_{n}', (s * 15.6, 0.6, 4.0), (1.8, 4.8, 2.4), M['nozzle'], bevel=0.1)
        box(f'bumper_aft_{n}', (s * 15.4, -7.0, 4.0), (1.8, 1.9, 2.0), M['dark'], bevel=0.1)
        # armour wing: leading beam, panel with a raised field, dark trailing edge, outer edge, tip
        part('wing_lead', [(6.0, -3.4), (17.2, -12.8), (17.2, -16.6), (8.6, -9.8), (5.6, -9.8), (5.4, -5.0)], 5.0, 9.4, 'hull', 0.2)
        box(f'wingbox_{n}', (s * 7.0, -8.0, 9.8), (2.6, 2.0, 0.9), M['dark'], bevel=0.1)
        part('wing_panel', [(8.6, -9.8), (17.2, -16.6), (17.2, -21.8), (8.2, -27.4), (7.0, -24.8), (7.0, -12.6)], 5.0, 8.4, 'hull', 0.2)
        part('wing_field', [(11.8, -16.6), (14.2, -15.6), (17.2, -17.8), (17.2, -21.8), (11.8, -25.0)], 8.4, 9.2, 'hull', 0.1)
        box(f'wingslot_{n}', (s * 15.2, -19.4, 9.4), (1.0, 2.0, 0.6), M['nozzle'], bevel=0.0)
        box(f'winghatch_{n}', (s * 9.8, -20.4, 8.8), (2.2, 3.6, 0.7), M['dark'], bevel=0.05)
        part('wing_edge', [(17.2, -12.8), (18.4, -14.6), (18.4, -24.4), (17.2, -21.8)], 4.0, 8.0, 'hull', 0.1)
        part('wing_trail', [(17.2, -21.8), (18.4, -24.4), (11.0, -29.0), (8.6, -30.0), (8.2, -27.4)], 4.0, 7.4, 'dark', 0.15)
        part('wing_slot', [(5.6, -11.6), (7.0, -11.0), (7.0, -25.4), (5.6, -26.6)], 6.0, 6.6, 'nozzle', 0.05)
        part('tip', [(18.4, -14.6), (19.8, -17.0), (28.0, -23.4), (26.8, -24.4), (20.0, -22.4), (18.4, -22.0)], 3.0, 5.0, 'hull', 0.1)
        part('tippanel', [(18.4, -17.6), (19.6, -18.4), (24.8, -22.4), (18.4, -20.6)], 5.0, 5.6, 'dark', 0.05)
        # shoulder beside the spine, then the twin stern body
        part('shoulder', [(2.4, -7.0), (3.6, -4.8), (5.5, -5.0), (5.6, -28.4), (2.4, -25.8)], 6.0, 12.0, 'hull', 0.2)
        box(f'shoulderhatch_{n}', (s * 4.0, -16.6, 12.2), (1.6, 4.0, 0.6), M['dark'], bevel=0.05)
        part('shoulderstep', [(2.4, -8.6), (5.5, -8.6), (5.5, -10.2), (2.4, -10.2)], 12.0, 12.6, 'hull', 0.05)
        part('sternroot', [(5.6, -26.6), (8.2, -27.4), (8.6, -30.0), (8.8, -33.0), (6.9, -34.6), (5.0, -31.0), (5.0, -28.0)], 5.0, 8.6, 'dark', 0.1)
        part('sternbody', [(2.4, -31.0), (5.0, -31.0), (6.9, -32.8), (7.2, -39.2), (4.2, -42.9), (3.4, -42.9), (1.9, -40.4), (1.5, -38.6), (1.5, -33.0)], 5.0, 10.4, 'hull', 0.2)
        part('sternpanel', [(3.0, -33.0), (5.2, -33.0), (5.2, -38.0), (3.0, -39.6)], 10.4, 11.0, 'dark', 0.05)
        # link to the pod, engine pod: inner body with a long hatch, outer shell, dark side, exhausts
        part('podlink', [(6.9, -34.6), (9.0, -32.8), (9.0, -30.0), (11.0, -28.4), (15.0, -25.4), (16.4, -26.4), (15.0, -29.0), (11.0, -31.0), (11.0, -45.0), (9.8, -45.0), (7.8, -41.6), (7.8, -39.2), (6.9, -38.0)], 1.0, 5.0, 'dark', 0.1)
        part('pod_in', [(10.8, -29.6), (15.4, -27.2), (15.4, -44.0), (10.6, -42.4)], 0.0, 9.0, 'hull', 0.25)
        part('pod_out', [(15.4, -27.2), (16.6, -26.2), (17.6, -27.4), (17.6, -44.0), (15.4, -44.0)], 0.0, 8.0, 'hull', 0.2)
        part('pod_side', [(17.6, -27.4), (18.5, -29.4), (18.5, -38.0), (18.2, -43.2), (17.6, -44.0)], 1.0, 6.0, 'dark', 0.1)
        part('podhatch', [(11.4, -30.6), (14.2, -30.6), (14.6, -33.0), (14.2, -41.0), (11.8, -41.0), (11.4, -34.0)], 9.0, 10.0, 'hull', 0.1)
        box(f'podvent_{n}', (s * 13.0, -35.8, 10.2), (1.3, 7.6, 0.6), M['dark'], bevel=0.05)
        part('exhaust', [(10.6, -42.4), (15.4, -44.0), (15.2, -45.6), (9.8, -45.6), (9.8, -43.0)], 1.0, 7.4, 'nozzle', 0.1)
        box(f'boom_in_{n}', (s * 14.2, -47.6, 4.0), (1.7, 4.8, 2.0), M['hull'], bevel=0.1)
        box(f'boom_out_{n}', (s * 16.5, -46.8, 4.0), (2.0, 6.0, 2.4), M['hull'], bevel=0.1)
        part('whip', [(18.4, -33.0), (19.2, -37.2), (18.6, -37.4), (18.0, -34.0)], 6.0, 6.6, 'hull', 0.0)
    sides(side)
    return {'length': 100.0, 'span': 56.3}


def anvl_hornet_f7c_mk2(M):
    """Anvil F7C Hornet Mk II, 22.5 m. Narrow cockpit nose, compact body with a round dorsal ring,
    wings with a swept leading edge and a straight trailing edge, a gun on each wing,
    small swept fins behind the wings, twin tail booms with outward-canted fins around the engines."""
    prism('nose', mirror_x([(0, 11.25), (0.6, 11.0), (0.8, 10.2), (1.25, 9.8), (1.5, 8.6), (1.6, 6.4), (0, 6.4)]),
          0.5, 1.9, M['hull'], bevel=0.12, top_inset=0.15, ridge=2.3)
    prism('canopy', mirror_x([(0, 10.0), (0.8, 9.6), (1.1, 8.4), (1.1, 6.8), (0, 6.5)]), 1.7, 2.7, M['glass'], bevel=0.1, top_inset=0.3, ridge=3.0)
    prism('body', mirror_x([(0, 6.6), (2.4, 6.2), (3.0, 5.8), (3.15, 3.6), (3.6, 2.6), (3.6, -1.6), (2.6, -3.8), (1.6, -4.4), (0, -4.4)]),
          0.0, 2.0, M['hull'], bevel=0.2, top_inset=0.1, ridge=2.4)
    # round dorsal ring with a low dome in it
    cyl('ring', (0, 0.4, 2.35), 2.2, 0.5, M['dark'], axis='Z', verts=32, bevel=0.05)
    cyl('ring_inner', (0, 0.4, 2.5), 1.6, 0.5, M['hull'], axis='Z', verts=32, bevel=0.05)
    sphere('dome', (0, 0.4, 2.7), 1.0, M['dark'], squash=0.45)
    # engine block between the booms, joined to them by a cross piece at the rear
    prism('engines', mirror_x([(0, -4.4), (1.6, -4.4), (1.6, -8.0), (2.4, -8.2), (2.4, -9.3), (0, -9.3)]), 0.2, 1.8, M['dark'], bevel=0.15, ridge=2.0)

    def side(s, n):
        # wing: swept leading edge, straight trailing edge, drooping towards the tip (anhedral);
        # it is rotated about the hull's centre line, so it starts higher to meet the body at its root
        w = plate(f'wing_{n}', [(s * 3.4, 2.6), (s * 11.25, -0.3), (s * 11.35, -1.45), (s * 3.4, -1.5)], 1.6, 2.0, M['hull'], bevel=0.1)
        w.rotation_euler = (0, math.radians(s * 12), 0)
        # wing gun under the wing, its barrel reaching forward past the leading edge
        box(f'gun_{n}', (s * 8.0, -0.2, -0.4), (0.6, 2.4, 0.5), M['dark'], bevel=0.06)
        cyl(f'barrel_{n}', (s * 8.0, 2.7, -0.4), 0.18, 3.6, M['nozzle'], verts=10)
        # small swept fin behind the wing
        plate(f'strake_{n}', [(s * 3.4, -0.6), (s * 6.0, -1.6), (s * 6.9, -2.2), (s * 6.9, -3.5), (s * 6.2, -3.5), (s * 4.6, -2.8), (s * 3.4, -2.8)],
              0.7, 1.0, M['hull'], bevel=0.08)
        # tail boom, flared at the end, with an outward-canted fin
        plate(f'boom_{n}', [(s * 2.6, -2.0), (s * 3.5, -2.2), (s * 3.7, -8.5), (s * 4.3, -10.2), (s * 4.0, -11.25), (s * 3.5, -11.2), (s * 2.8, -9.8), (s * 2.3, -9.2), (s * 2.3, -3.8)],
              0.3, 1.9, M['hull'], bevel=0.12)
        box(f'tailfin_{n}', (s * 3.9, -9.9, 2.9), (0.25, 2.6, 2.4), M['hull'], bevel=0.06, rot=(0, s * 28, 0))
        cyl(f'engine_{n}', (s * 0.8, -9.35, 1.0), 0.6, 0.6, M['nozzle'])
    sides(side)
    return {'length': 22.5, 'span': 22.2}


def anvl_hornet_f7cm(M):
    """Anvil F7C-M Super Hornet, 25.5 m. Hornet layout, stretched: long two-seat canopy, intakes beside the
    cockpit, round dorsal ring, swept wings with a small fin behind each tip, long open tail booms."""
    prism('nose', mirror_x([(0, 12.75), (0.9, 12.6), (1.1, 11.6), (1.9, 10.5), (1.9, 9.2), (2.2, 8.1), (1.7, 7.0), (0, 7.0)]),
          0.5, 2.0, M['hull'], bevel=0.12, top_inset=0.15, ridge=2.4)
    prism('canopy', mirror_x([(0, 11.8), (1.0, 11.3), (1.4, 9.8), (1.4, 7.6), (0, 7.3)]), 1.8, 2.9, M['glass'], bevel=0.1, top_inset=0.3, ridge=3.2)
    prism('body', mirror_x([(0, 7.2), (1.8, 7.0), (4.2, 5.9), (4.5, 4.6), (3.9, 3.5), (4.9, 2.3), (3.6, -2.3), (2.6, -4.2), (1.5, -5.0), (0, -5.0)]),
          0.0, 2.1, M['hull'], bevel=0.2, top_inset=0.1, ridge=2.5)
    cyl('ring', (0, -0.4, 2.45), 2.4, 0.5, M['dark'], axis='Z', verts=32, bevel=0.05)
    cyl('ring_inner', (0, -0.4, 2.6), 1.8, 0.5, M['hull'], axis='Z', verts=32, bevel=0.05)
    sphere('dome', (0, -0.4, 2.8), 1.1, M['dark'], squash=0.45)
    prism('engines', mirror_x([(0, -5.0), (1.5, -5.0), (1.5, -7.4), (1.1, -7.8), (0, -7.8)]), 0.2, 1.8, M['dark'], bevel=0.15, ridge=2.0)
    box('crossbar', (0, -9.2, 1.0), (5.6, 0.7, 0.6), M['hull'], bevel=0.08)

    def side(s, n):
        w = plate(f'wing_{n}', [(s * 3.6, 2.4), (s * 10.5, 0.0), (s * 11.9, -1.0), (s * 11.9, -1.7), (s * 3.6, -1.9)], 1.6, 2.0, M['hull'], bevel=0.1)
        w.rotation_euler = (0, math.radians(s * 10), 0)
        plate(f'tipfin_{n}', [(s * 6.4, -1.4), (s * 7.6, -1.4), (s * 7.6, -2.8), (s * 6.4, -2.4)], 0.5, 0.8, M['dark'], bevel=0.06)
        plate(f'boom_{n}', [(s * 2.4, -2.6), (s * 3.5, -2.3), (s * 3.6, -5.8), (s * 3.9, -11.6), (s * 3.7, -12.75), (s * 3.4, -12.75), (s * 2.9, -10.5), (s * 2.4, -7.0)],
              0.3, 1.9, M['hull'], bevel=0.12)
        box(f'tailfin_{n}', (s * 3.3, -11.0, 2.9), (0.25, 2.8, 2.4), M['hull'], bevel=0.06, rot=(0, s * 20, 0))
        cyl(f'engine_{n}', (s * 0.7, -7.9, 1.0), 0.55, 0.5, M['nozzle'])
    sides(side)
    return {'length': 25.5, 'span': 23.8}


def anvl_hurricane(M):
    """Anvil Hurricane, 22 m. Long triangular hull from a narrow cockpit nose, dorsal turret,
    swept wings at the rear third, two engine nacelles at the tail."""
    prism('hull', mirror_x([(0, 11.0), (0.6, 10.6), (1.9, 9.0), (2.0, 6.4), (4.5, -1.0), (4.2, -6.0), (3.4, -7.6), (0, -7.6)]),
          0.0, 2.2, M['hull'], bevel=0.2, top_inset=0.12, ridge=2.8)
    prism('canopy', mirror_x([(0, 10.0), (0.9, 9.6), (1.2, 8.2), (1.2, 6.2), (0, 5.8)]), 2.0, 3.0, M['glass'], bevel=0.1, top_inset=0.3, ridge=3.3)
    prism('deck', mirror_x([(0, 5.4), (0.5, 5.4), (2.4, -0.6), (2.4, -5.0), (0, -5.0)]), 2.3, 2.9, M['dark'], bevel=0.12, ridge=3.1)
    cyl('ring', (0, -2.0, 3.1), 1.9, 0.5, M['hull'], axis='Z', verts=32, bevel=0.05)
    cyl('ring_inner', (0, -2.0, 3.3), 1.3, 0.5, M['dark'], axis='Z', verts=32, bevel=0.05)

    def side(s, n):
        plate(f'wing_{n}', [(s * 4.4, -0.6), (s * 9.3, -3.4), (s * 9.4, -5.6), (s * 8.6, -5.9), (s * 4.4, -6.2)], 0.8, 1.3, M['hull'], bevel=0.1)
        box(f'nacelle_{n}', (s * 2.3, -7.9, 1.1), (1.6, 2.6, 1.8), M['dark'], bevel=0.2)
        cyl(f'engine_{n}', (s * 2.3, -9.3, 1.1), 0.65, 0.5, M['nozzle'])
        plate(f'tailfin_{n}', [(s * 3.0, -6.0), (s * 3.95, -6.0), (s * 3.95, -10.4), (s * 3.6, -11.0), (s * 3.1, -9.8)], 0.4, 2.6, M['hull'], bevel=0.08)
    sides(side)
    return {'length': 22.0, 'span': 18.8}


def anvl_gladiator(M):
    """Anvil Gladiator, 22.5 m. Narrow cockpit nose, wings with a forward spike beside the cockpit and a
    trailing edge swept inwards, a second pair of short wings behind them, two tail booms and a centre engine."""
    prism('hull', mirror_x([(0, 10.0), (0.8, 9.4), (1.4, 6.5), (1.8, 4.7), (2.6, 3.0), (2.8, -3.0), (2.6, -7.5), (1.2, -8.0), (1.0, -9.8), (0, -9.8)]),
          0.0, 2.0, M['hull'], bevel=0.18, top_inset=0.12, ridge=2.6)
    prism('canopy', mirror_x([(0, 9.2), (0.7, 8.8), (1.0, 7.2), (1.0, 5.0), (0, 4.6)]), 1.8, 2.8, M['glass'], bevel=0.1, top_inset=0.3, ridge=3.0)
    cyl('ring', (0, -0.4, 2.3), 2.0, 0.5, M['dark'], axis='Z', verts=32, bevel=0.05)
    cyl('engine', (0, -10.0, 1.0), 0.8, 0.6, M['nozzle'])

    def side(s, n):
        plate(f'wing_{n}', [(s * 2.2, 4.0), (s * 2.7, 4.6), (s * 3.5, 6.0), (s * 3.9, 5.6), (s * 4.5, 4.7), (s * 5.8, 2.8), (s * 10.4, 2.0),
                            (s * 10.4, 0.8), (s * 7.95, -0.9), (s * 5.2, -2.8), (s * 2.4, -3.2)], 0.8, 1.3, M['hull'], bevel=0.1)
        plate(f'aftwing_{n}', [(s * 2.6, -3.4), (s * 5.2, -3.6), (s * 7.5, -4.5), (s * 7.5, -4.9), (s * 6.1, -5.4), (s * 2.6, -5.6)], 0.7, 1.1, M['hull'], bevel=0.08)
        plate(f'boom_{n}', [(s * 4.2, -5.0), (s * 6.1, -5.0), (s * 6.1, -9.4), (s * 5.5, -11.2), (s * 5.2, -11.2), (s * 4.4, -10.3), (s * 3.9, -9.0), (s * 3.9, -6.4)],
              0.3, 1.7, M['dark'], bevel=0.12)
        box(f'tailfin_{n}', (s * 5.2, -7.8, 2.5), (0.25, 3.0, 2.0), M['hull'], bevel=0.06, rot=(0, s * 20, 0))
    sides(side)
    return {'length': 22.5, 'span': 20.8}


def anvl_hawk(M):
    """Anvil Hawk, 17 m. Pointed nose, broad wing swept back to the tips, narrow fuselage,
    two long booms under the wing reaching back past the tail."""
    prism('wing', mirror_x([(0, 8.5), (1.7, 6.9), (4.0, 6.0), (11.4, -0.1), (11.2, -1.5), (6.8, 0.8), (0, 1.6)]), 0.8, 1.4, M['hull'], bevel=0.1, ridge=1.9)
    prism('fuselage', mirror_x([(0, 8.2), (0.8, 7.2), (1.0, 2.0), (0.8, -6.6), (0, -7.0)]), 0.0, 2.0, M['dark'], bevel=0.15, top_inset=0.15, ridge=2.6)
    prism('canopy', mirror_x([(0, 7.4), (0.6, 6.8), (0.8, 5.0), (0, 4.4)]), 1.8, 2.7, M['glass'], bevel=0.08, top_inset=0.3, ridge=2.9)
    cyl('engine', (0, -7.1, 1.0), 0.6, 0.4, M['nozzle'])

    def side(s, n):
        plate(f'boom_{n}', [(s * 2.4, 2.4), (s * 5.4, 2.4), (s * 5.0, -0.6), (s * 5.0, -8.5), (s * 4.2, -8.5), (s * 3.1, -1.0), (s * 2.4, 0.0)],
              0.0, 0.7, M['hull'], bevel=0.1)
    sides(side)
    return {'length': 17.0, 'span': 22.8}


def anvl_f8c_lightning(M):
    """Anvil F8C Lightning, 26 m. Slim cockpit nose between two long cheek pods, body that widens like an arrowhead,
    wings in two steps swept far back with small tip fins, booms that run back inwards from the wing tips to the
    tail (open slot on each side), engine blocks beside the body and two long tail fins with a gap between them."""
    prism('hull', mirror_x([(0, 13.0), (0.9, 12.8), (1.3, 9.0), (3.2, 3.2), (3.9, -0.5), (3.4, -5.0), (2.9, -5.8), (0, -5.8)]),
          0.0, 2.4, M['hull'], bevel=0.2, top_inset=0.1, ridge=3.0)
    prism('canopy', mirror_x([(0, 9.4), (0.7, 9.0), (0.9, 7.2), (0, 6.6)]), 2.4, 3.2, M['glass'], bevel=0.1, top_inset=0.2, ridge=3.5)
    prism('spine', mirror_x([(0, 5.0), (1.1, 4.4), (0.8, -1.0), (0, -1.0)]), 2.6, 3.4, M['dark'], bevel=0.1)
    cyl('turret', (0, -2.6, 3.0), 1.9, 1.2, M['dark'], axis='Z')
    box('tailblock', (0, -7.0, 1.2), (2.2, 2.4, 1.4), M['dark'], bevel=0.15)

    def side(s, n):
        plate(f'cheek_{n}', [(s * 1.6, 13.0), (s * 3.0, 11.8), (s * 3.9, 6.6), (s * 4.9, 4.4), (s * 3.6, 3.6), (s * 1.7, 9.0)],
              0.4, 1.8, M['hull'], bevel=0.12)
        plate(f'shoulder_{n}', [(s * 3.0, 3.2), (s * 8.2, 0.2), (s * 7.0, -2.2), (s * 3.6, -1.4)], 1.1, 1.8, M['hull'], bevel=0.1)
        plate(f'wing_{n}', [(s * 8.2, 0.2), (s * 12.4, -3.6), (s * 11.6, -5.2), (s * 7.0, -2.2)], 0.9, 1.5, M['hull'], bevel=0.1)
        plate(f'tip_{n}', [(s * 11.6, -4.6), (s * 13.7, -6.9), (s * 12.6, -7.3), (s * 10.7, -6.0)], 0.6, 1.0, M['dark'], bevel=0.06)
        plate(f'rear_{n}', [(s * 4.0, -1.2), (s * 7.4, -1.6), (s * 11.6, -5.0), (s * 10.6, -6.8), (s * 8.4, -7.3), (s * 4.0, -7.3)],
              0.4, 0.9, M['dark'], bevel=0.08)
        plate(f'boom_{n}', [(s * 10.6, -6.6), (s * 6.4, -11.8), (s * 2.8, -11.8), (s * 2.8, -10.6), (s * 6.0, -10.6), (s * 8.8, -7.0)],
              0.3, 0.8, M['hull'], bevel=0.08)
        box(f'gun_{n}', (s * 8.6, 1.0, 1.2), (0.25, 2.6, 0.3), M['nozzle'], bevel=0.0)
        box(f'engine_{n}', (s * 4.9, -5.8, 1.4), (1.9, 5.6, 1.8), M['hull'], bevel=0.2)
        cyl(f'nozzle_{n}', (s * 4.9, -8.9, 1.3), 0.7, 0.8, M['nozzle'])
        plate(f'fin_{n}', [(s * 1.0, -5.6), (s * 2.9, -5.6), (s * 2.6, -9.0), (s * 2.9, -12.2), (s * 1.1, -13.0), (s * 1.1, -7.0)],
              1.6, 2.4, M['hull'], bevel=0.08)
    sides(side)
    return {'length': 26.0, 'span': 27.4}


def anvl_terrapin(M):
    """Anvil Terrapin, 20 m. Armoured box hull with a blunt cockpit nose, a round dorsal hatch ring,
    side blocks at the front and the rear, two engines at the tail."""
    prism('hull', mirror_x([(0, 10.0), (1.4, 10.0), (4.2, 7.4), (4.9, 5.5), (5.6, 2.0), (5.6, -0.8), (4.4, -3.6), (4.3, -8.0),
                            (3.3, -9.8), (0, -9.8)]),
          0.0, 3.0, M['hull'], bevel=0.3, top_inset=0.1, ridge=3.6)
    prism('canopy', mirror_x([(0, 9.8), (1.4, 9.6), (2.4, 8.6), (2.6, 7.4), (0, 7.0)]), 2.6, 3.4, M['glass'], bevel=0.12, top_inset=0.25, ridge=3.7)
    cyl('ring', (0, 0.0, 3.6), 2.6, 0.5, M['dark'], axis='Z', verts=32, bevel=0.05)
    cyl('ring_inner', (0, 0.0, 3.75), 2.0, 0.5, M['hull'], axis='Z', verts=32, bevel=0.05)

    def side(s, n):
        box(f'front_block_{n}', (s * 6.2, 3.6, 1.5), (2.6, 2.4, 2.4), M['dark'], bevel=0.2)
        box(f'rear_block_{n}', (s * 6.1, -5.9, 1.6), (3.4, 3.6, 2.6), M['dark'], bevel=0.25)
        cyl(f'engine_{n}', (s * 2.2, -9.9, 1.4), 1.0, 0.5, M['nozzle'])
    sides(side)
    return {'length': 20.0, 'span': 15.5}


def anvl_arrow(M):
    """Anvil Arrow, 16 m. Slim delta wing from a needle nose, notched trailing edge,
    centre fuselage with the canopy, two tail fins swept out to the rear."""
    prism('wing', mirror_x([(0, 8.0), (0.5, 7.5), (5.6, -4.0), (5.6, -5.2), (4.5, -4.2), (0, -4.0)]), 0.4, 0.9, M['hull'], bevel=0.08, ridge=1.3)
    prism('fuselage', mirror_x([(0, 8.0), (0.6, 6.6), (1.3, 2.0), (1.5, -2.0), (1.1, -4.6), (0, -4.6)]), 0.0, 1.6, M['dark'], bevel=0.12, top_inset=0.15, ridge=2.2)
    prism('canopy', mirror_x([(0, 6.4), (0.6, 5.6), (0.8, 3.6), (0, 3.0)]), 1.5, 2.2, M['glass'], bevel=0.08, top_inset=0.3, ridge=2.4)
    cyl('engine', (0, -4.7, 0.8), 0.7, 0.4, M['nozzle'])

    def side(s, n):
        plate(f'fin_{n}', [(s * 1.5, -3.2), (s * 2.5, -3.2), (s * 2.6, -4.4), (s * 3.3, -5.8), (s * 4.0, -7.0), (s * 4.0, -8.0), (s * 3.1, -7.3), (s * 2.1, -6.6), (s * 1.7, -5.2)],
              0.0, 0.35, M['hull'], bevel=0.06)
    sides(side)
    return {'length': 16.0, 'span': 11.4}


def anvl_c8_pisces(M):
    """Anvil C8 Pisces, 12 m. Small rounded hull, wide glass canopy at the front, the hull flares out into
    two short stub wings at the rear, twin engines."""
    prism('hull', mirror_x([(0, 5.0), (1.4, 4.8), (2.0, 3.4), (2.7, 0.5), (2.9, -1.8), (4.6, -3.4), (4.6, -4.5), (2.4, -5.4),
                            (0.9, -6.0), (0, -6.0)]),
          0.0, 2.0, M['hull'], bevel=0.15, top_inset=0.2, ridge=2.7)
    prism('canopy', mirror_x([(0, 4.9), (1.2, 4.6), (1.6, 3.5), (1.5, 2.2), (0, 2.0)]), 1.7, 2.7, M['glass'], bevel=0.08, top_inset=0.3, ridge=2.9)
    prism('spine', mirror_x([(0, 1.6), (1.0, 1.4), (1.2, -4.0), (0, -4.4)]), 2.3, 2.9, M['dark'], bevel=0.08, ridge=3.0)

    def side(s, n):
        cyl(f'gun_{n}', (s * 0.6, 5.4, 0.9), 0.1, 1.4, M['nozzle'], verts=8)
        cyl(f'engine_{n}', (s * 1.4, -5.6, 1.0), 0.5, 0.4, M['nozzle'])
    sides(side)
    return {'length': 12.0, 'span': 9.4}


def anvl_asgard(M):
    """Anvil Asgard, 48 m. Cockpit between two short nose prongs, wide hull with a round dorsal ring,
    forward engine pods on both sides, wings at mid length, rear pods on short stubs, narrow tail with small wings."""
    prism('cockpit', mirror_x([(0, 24.0), (1.0, 24.0), (2.0, 21.0), (2.0, 19.0), (0, 19.0)]), 1.5, 4.6, M['hull'], bevel=0.2, top_inset=0.2, ridge=5.2)
    prism('canopy', mirror_x([(0, 23.4), (0.8, 23.2), (1.4, 21.0), (1.4, 19.6), (0, 19.4)]), 4.0, 5.2, M['glass'], bevel=0.1, top_inset=0.3, ridge=5.5)
    prism('hull', mirror_x([(0, 20.5), (5.5, 20.5), (8.5, 15.0), (9.3, 11.5), (9.3, -5.0), (12.3, -6.0), (12.3, -9.5), (6.8, -13.0),
                            (6.8, -19.0), (5.0, -23.5), (0, -23.5)]),
          0.0, 5.0, M['hull'], bevel=0.4, top_inset=0.12, ridge=6.4)
    cyl('ring', (0, 3.0, 6.2), 4.0, 0.8, M['dark'], axis='Z', verts=40, bevel=0.08)
    cyl('ring_inner', (0, 3.0, 6.4), 3.0, 0.8, M['hull'], axis='Z', verts=40, bevel=0.08)
    prism('spine', mirror_x([(0, -2.0), (2.6, -2.5), (3.2, -18.0), (0, -20.0)]), 5.0, 6.8, M['dark'], bevel=0.2, ridge=7.2)

    def side(s, n):
        box(f'front_pod_{n}', (s * 11.95, 10.2, 2.6), (3.4, 7.4, 3.6), M['dark'], bevel=0.3)
        plate(f'wing_{n}', [(s * 9.0, 5.2), (s * 15.2, 4.4), (s * 15.5, 0.8), (s * 13.9, -0.3), (s * 9.0, -1.6)], 2.0, 3.0, M['hull'], bevel=0.15)
        box(f'rear_pod_{n}', (s * 14.8, -7.4, 2.6), (3.2, 8.6, 3.6), M['dark'], bevel=0.3)
        plate(f'tailwing_{n}', [(s * 6.6, -18.6), (s * 13.8, -19.4), (s * 13.9, -23.2), (s * 5.6, -22.6)], 1.6, 2.4, M['hull'], bevel=0.12)
        cyl(f'engine_{n}', (s * 4.0, -23.8, 2.4), 1.0, 0.8, M['nozzle'])
    sides(side)
    return {'length': 48.0, 'span': 33.6}


def anvl_valkyrie(M):
    """Anvil Valkyrie, 46 m. Cockpit nose, broad troop hull with a round dorsal ring, forward pods on both sides,
    wings swept back at mid length, rear pods close to the hull, narrow tail with small wings."""
    prism('cockpit', mirror_x([(0, 23.0), (0.9, 23.0), (1.7, 21.3), (1.9, 19.0), (0, 19.0)]), 1.5, 4.6, M['hull'], bevel=0.2, top_inset=0.2, ridge=5.2)
    prism('canopy', mirror_x([(0, 22.4), (0.8, 22.0), (1.3, 20.6), (1.3, 19.4), (0, 19.2)]), 4.0, 5.2, M['glass'], bevel=0.1, top_inset=0.3, ridge=5.5)
    prism('hull', mirror_x([(0, 20.0), (5.5, 20.0), (8.5, 14.0), (9.5, 10.5), (9.5, -4.5), (7.0, -6.5), (6.6, -18.5), (4.7, -22.5),
                            (0, -22.5)]),
          0.0, 5.0, M['hull'], bevel=0.4, top_inset=0.12, ridge=6.4)
    cyl('ring', (0, 3.0, 6.2), 3.6, 0.8, M['dark'], axis='Z', verts=40, bevel=0.08)
    cyl('ring_inner', (0, 3.0, 6.4), 2.6, 0.8, M['hull'], axis='Z', verts=40, bevel=0.08)
    prism('ramp', mirror_x([(0, -4.0), (3.4, -4.5), (3.8, -15.0), (0, -15.5)]), 5.0, 6.4, M['dark'], bevel=0.2, ridge=6.8)

    def side(s, n):
        box(f'front_pod_{n}', (s * 12.1, 9.0, 2.6), (3.0, 7.8, 3.6), M['dark'], bevel=0.3)
        plate(f'wing_{n}', [(s * 9.0, 3.6), (s * 16.0, -2.0), (s * 16.5, -5.4), (s * 9.0, -4.6)], 2.0, 3.0, M['hull'], bevel=0.15)
        box(f'rear_pod_{n}', (s * 9.4, -10.2, 2.6), (3.2, 8.8, 3.6), M['dark'], bevel=0.3)
        box(f'rear_strut_{n}', (s * 7.6, -10.6, 2.4), (1.4, 3.2, 1.2), M['nozzle'], bevel=0.1)
        plate(f'tailwing_{n}', [(s * 6.6, -18.2), (s * 12.0, -19.2), (s * 12.6, -19.4), (s * 12.6, -22.4), (s * 5.6, -21.8)], 1.6, 2.4, M['hull'], bevel=0.12)
        cyl(f'engine_{n}', (s * 3.9, -22.8, 2.4), 0.9, 0.8, M['nozzle'])
    sides(side)
    return {'length': 46.0, 'span': 33.2}


def anvl_legionnaire(M):
    """Anvil Legionnaire, 32 m. Wedge-shaped front hull with two short nose prongs, separate engine pods beside it,
    a narrow rear body, and a second pair of pods behind on short wings."""
    prism('hull', mirror_x([(0, 15.0), (4.5, 14.5), (5.5, 11.0), (8.7, 1.5), (8.5, -0.5), (5.5, -2.0), (3.2, -5.5), (3.2, -7.5),
                            (5.0, -9.0), (5.0, -11.0), (2.0, -12.0), (0, -13.6)]),
          0.0, 3.6, M['hull'], bevel=0.3, top_inset=0.12, ridge=4.8)
    prism('canopy', mirror_x([(0, 14.6), (1.6, 14.4), (2.2, 12.6), (2.0, 10.8), (0, 10.4)]), 3.2, 4.4, M['glass'], bevel=0.12, top_inset=0.3, ridge=4.9)
    prism('spine', mirror_x([(0, 9.0), (2.4, 8.4), (2.8, -2.0), (1.4, -11.0), (0, -11.6)]), 3.8, 5.2, M['dark'], bevel=0.15, ridge=5.6)
    cyl('engine', (0, -13.7, 1.8), 0.8, 0.6, M['nozzle'])

    def side(s, n):
        box(f'prong_{n}', (s * 2.0, 15.3, 1.6), (0.5, 1.6, 0.8), M['dark'], bevel=0.05)
        plate(f'front_pod_{n}', [(s * 9.5, 10.0), (s * 10.5, 10.0), (s * 11.7, 5.5), (s * 11.7, 1.2), (s * 9.5, 1.2)],
              0.6, 3.4, M['dark'], bevel=0.25)
        box(f'strut_{n}', (s * 8.9, 1.8, 1.8), (1.4, 1.2, 0.8), M['nozzle'], bevel=0.05)
        plate(f'rear_wing_{n}', [(s * 4.4, -8.8), (s * 7.6, -9.2), (s * 7.6, -10.8), (s * 4.8, -11.0)], 1.2, 1.8, M['hull'], bevel=0.1)
        plate(f'rear_pod_{n}', [(s * 7.7, -7.3), (s * 8.9, -7.3), (s * 9.6, -9.9), (s * 9.5, -15.0), (s * 8.5, -16.0), (s * 7.1, -15.0), (s * 7.1, -9.0)],
              0.6, 3.0, M['dark'], bevel=0.2)
    sides(side)
    return {'length': 32.0, 'span': 23.7}


def anvl_paladin(M):
    """Anvil Paladin, 53 m. Pointed armoured bow widening into broad wings with guns at the tips,
    a central dorsal turret, and two long rear hull halves with an open bay between them."""
    prism('hull', mirror_x([(0, 26.5), (2.0, 26.5), (3.6, 20.5), (9.5, 15.5), (13.0, 6.0), (18.2, 0.5), (18.0, -3.0), (12.0, -5.6),
                            (11.5, -8.5), (1.5, -9.4), (0, -10.5)]),
          0.0, 5.0, M['hull'], bevel=0.4, top_inset=0.15, ridge=7.0)
    prism('canopy', mirror_x([(0, 25.6), (1.6, 25.4), (2.4, 22.8), (2.4, 20.6), (0, 20.2)]), 4.6, 6.6, M['glass'], bevel=0.15, top_inset=0.3, ridge=7.2)
    prism('spine', mirror_x([(0, 19.5), (2.2, 18.4), (3.0, -8.0), (0, -9.4)]), 5.6, 7.6, M['dark'], bevel=0.25, ridge=8.0)
    cyl('turret_ring', (0, 2.0, 7.8), 3.2, 0.8, M['hull'], axis='Z', verts=40, bevel=0.08)
    sphere('turret', (0, 2.0, 8.2), 2.2, M['dark'], squash=0.5)

    def side(s, n):
        plate(f'rear_hull_{n}', [(s * 4.2, -8.0), (s * 11.4, -8.0), (s * 10.0, -18.0), (s * 9.0, -26.5), (s * 5.5, -26.5),
                            (s * 3.9, -23.0), (s * 4.6, -17.0)], 0.0, 4.6, M['hull'], bevel=0.3)
        box(f'pod_{n}', (s * 13.1, -12.2, 2.4), (2.4, 4.4, 3.0), M['dark'], bevel=0.25)
        plate(f'fin_{n}', [(s * 10.0, -20.0), (s * 11.0, -20.4), (s * 10.8, -24.5), (s * 10.0, -24.5)], 1.6, 2.6, M['dark'], bevel=0.08)
        cyl(f'gun_{n}', (s * 17.8, 2.6, 2.4), 0.25, 3.4, M['nozzle'], verts=10)
        cyl(f'engine_{n}', (s * 7.0, -26.8, 2.2), 1.4, 0.8, M['nozzle'])
    sides(side)
    return {'length': 53.0, 'span': 36.6}


def anvl_crucible(M):
    """Anvil Crucible, 90 m. Large boxy repair bay at the bow framed by side rails, a mid section with a round
    dorsal ring, long wings with engine pods, and two long rear hull halves with an open space between them."""
    prism('bay', mirror_x([(0, 45.0), (3.0, 45.0), (4.0, 42.5), (13.7, 42.5), (14.6, 41.0), (14.6, 6.0), (0, 6.0)]), 0.0, 11.0, M['hull'], bevel=0.6, ridge=12.0)
    box('bay_door', (0, 42.0, 11.4), (24.0, 3.0, 1.2), M['dark'], bevel=0.3)
    prism('mid', mirror_x([(0, 6.0), (13.0, 6.0), (11.0, 2.0), (12.5, -2.0), (12.0, -14.0), (6.6, -21.0), (0, -21.5)]),
          0.0, 8.0, M['hull'], bevel=0.5, top_inset=0.1, ridge=9.5)
    cyl('ring', (0, -10.5, 9.8), 5.8, 1.0, M['dark'], axis='Z', verts=48, bevel=0.1)
    cyl('ring_inner', (0, -10.5, 10.2), 4.4, 1.0, M['hull'], axis='Z', verts=48, bevel=0.1)
    prism('bridge', mirror_x([(0, 4.6), (3.0, 4.0), (3.4, -2.0), (0, -2.6)]), 8.0, 10.6, M['glass'], bevel=0.2, top_inset=0.2, ridge=11.0)

    def side(s, n):
        plate(f'rail_{n}', [(s * 15.2, 39.5), (s * 19.5, 39.5), (s * 19.6, -3.0), (s * 16.2, -6.0), (s * 15.2, -6.0)], 1.0, 6.0, M['dark'], bevel=0.3)
        plate(f'wing_{n}', [(s * 12.0, -7.5), (s * 36.4, -8.6), (s * 36.4, -12.6), (s * 19.6, -14.4), (s * 12.0, -14.4)], 3.0, 4.5, M['hull'], bevel=0.2)
        box(f'wing_pod_{n}', (s * 21.9, -10.5, 4.0), (3.2, 11.0, 4.2), M['dark'], bevel=0.3)
        plate(f'leg_{n}', [(s * 6.7, -14.0), (s * 19.7, -14.0), (s * 18.5, -21.0), (s * 11.5, -45.0), (s * 10.2, -45.0),
                            (s * 5.2, -41.5), (s * 9.2, -32.5), (s * 6.7, -23.0)], 0.0, 6.0, M['hull'], bevel=0.35)
        cyl(f'engine_{n}', (s * 9.0, -43.6, 3.0), 1.6, 1.2, M['nozzle'])
    sides(side)
    return {'length': 90.0, 'span': 72.8}


def anvl_carrack(M):
    """Anvil Carrack, 126.5 m. Long rounded explorer hull with the bridge at the bow, a dorsal spine,
    stub wings with large angled fins at two thirds of its length, a turret ring and engines at the stern."""
    prism('hull', mirror_x([(0, 63.0), (2.0, 63.0), (4.0, 55.0), (9.5, 50.5), (13.5, 30.0), (15.0, 5.0), (15.3, -9.0), (19.6, -17.0),
                            (19.6, -27.0), (18.3, -33.0), (15.5, -58.0), (13.0, -61.0), (0, -62.0)]),
          0.0, 15.0, M['hull'], bevel=0.8, top_inset=0.18, ridge=19.0)
    prism('bridge', mirror_x([(0, 62.4), (1.6, 62.0), (3.4, 58.5), (3.6, 54.0), (0, 53.4)]), 13.0, 17.0, M['glass'], bevel=0.3, top_inset=0.3, ridge=17.6)
    prism('spine', mirror_x([(0, 48.0), (4.0, 46.0), (6.0, -44.0), (0, -46.0)]), 16.0, 19.6, M['dark'], bevel=0.4, ridge=20.4)
    cyl('ring', (0, -50.0, 17.6), 6.0, 1.2, M['dark'], axis='Z', verts=48, bevel=0.1)
    cyl('ring_inner', (0, -50.0, 18.0), 4.4, 1.2, M['hull'], axis='Z', verts=48, bevel=0.1)

    def side(s, n):
        plate(f'wing_{n}', [(s * 19.0, -16.0), (s * 26.3, -20.0), (s * 26.3, -28.0), (s * 24.8, -29.5), (s * 18.5, -31.0)], 6.0, 9.0, M['hull'], bevel=0.3)
        plate(f'fin_{n}', [(s * 31.2, -12.5), (s * 34.5, -22.0), (s * 31.7, -30.0), (s * 31.7, -34.0), (s * 27.0, -34.0),
                            (s * 26.3, -28.0), (s * 28.5, -21.0)], 4.0, 12.0, M['dark'], bevel=0.4)
        box(f'engine_{n}', (s * 8.0, -61.6, 6.0), (10.0, 1.6, 8.0), M['nozzle'], bevel=0.3)
    sides(side)
    return {'length': 126.5, 'span': 69.4}


def anvl_liberator(M):
    """Anvil Liberator, 123.4 m. Carrier: two long side hulls with forward rails, an open flight deck
    between them, turrets on the hulls and two large engines at the stern."""
    box('deck', (0, -2.0, 3.0), (26.0, 110.0, 6.0), M['dark'], bevel=0.4)
    for i, y in enumerate((38.0, 14.0, -12.0, -36.0)):
        box(f'pad_{i}', (0, y, 6.2), (20.0, 20.0, 0.4), M['dark'], bevel=0.1)

    def side(s, n):
        plate(f'side_hull_{n}', [(s * 13.0, 54.6), (s * 28.8, 54.6), (s * 31.8, 6.0), (s * 30.7, -1.0), (s * 31.0, -12.0),
                            (s * 34.0, -18.0), (s * 33.8, -33.0), (s * 25.0, -41.0), (s * 26.2, -55.0), (s * 13.0, -55.0)], 0.0, 11.0, M['hull'], bevel=0.6)
        plate(f'side_top_{n}', [(s * 14.5, 50.0), (s * 22.0, 50.0), (s * 22.0, -34.0), (s * 14.5, -34.0)], 11.0, 13.0, M['hull'], bevel=0.3)
        box(f'rail_{n}', (s * 13.2, 58.8, 6.0), (0.8, 5.6, 1.2), M['dark'], bevel=0.1)
        sphere(f'turret_{n}', (s * 18.5, -14.0, 13.2), 2.2, M['dark'], squash=0.6)
        sphere(f'turret_front_{n}', (s * 18.5, 18.0, 13.2), 2.0, M['dark'], squash=0.6)
        plate(f'prong_{n}', [(s * 26.6, 54.0), (s * 28.9, 54.0), (s * 24.6, 60.6), (s * 22.6, 61.2), (s * 22.4, 59.6)], 4.0, 6.0, M['dark'], bevel=0.15)
        cyl(f'engine_{n}', (s * 19.8, -58.4, 6.0), 6.4, 6.6, M['nozzle'], verts=24)
    sides(side)
    return {'length': 123.4, 'span': 68.4}


# Keys are the vehicle names the telemetry sends. Only RSI_Constellation_Mk5_Centaurus is confirmed
# (Martin's recording, 2026-12-20); the others follow the same pattern and still need checking in game.
def drak_cutlass_black(M):
    """Drake Cutlass Black, 37.5 m. Narrow cockpit nose, stub wings right behind it with a long gun pod on each tip,
    boxy cargo hull under an A-shaped upper deck with the turret at its point, a spine that runs out into a pointed
    tail, and two big engine pods on arms far out at the rear."""
    prism('nose', mirror_x([(0, 18.7), (0.7, 18.6), (1.5, 16.0), (1.6, 10.0), (0, 10.0)]), 2.0, 4.4, M['hull'], bevel=0.2, top_inset=0.1)
    prism('canopy', mirror_x([(0, 17.6), (0.6, 17.4), (1.0, 15.6), (1.0, 11.0), (0, 11.0)]), 4.4, 5.2, M['glass'], bevel=0.1, top_inset=0.2)
    prism('hull', mirror_x([(0, 10.4), (1.7, 10.4), (3.5, 8.2), (5.3, 4.4), (5.3, -15.6), (3.1, -15.6), (3.1, -13.8), (0, -13.8)]),
          0.0, 4.0, M['hull'], bevel=0.25)
    prism('deck', mirror_x([(0, 6.4), (1.5, 6.0), (2.3, 4.0), (5.0, -7.2), (0, -7.2)]), 4.0, 5.0, M['dark'], bevel=0.15)
    prism('spine', mirror_x([(0, 1.8), (1.0, 1.8), (1.6, 0.4), (1.6, -16.6), (0.8, -18.7), (0, -18.7)]), 4.2, 6.0, M['hull'], bevel=0.2)
    cyl('turret', (0, 4.0, 5.2), 1.5, 1.6, M['dark'], axis='Z')

    def side(s, n):
        box(f'turretgun_{n}', (s * 0.55, 6.2, 5.6), (0.3, 2.2, 0.3), M['nozzle'], bevel=0.0)
        plate(f'wing_{n}', [(s * 1.0, 14.8), (s * 9.4, 13.3), (s * 9.4, 9.6), (s * 3.4, 8.2), (s * 1.0, 8.2)], 2.6, 3.2, M['hull'], bevel=0.1)
        plate(f'flap_{n}', [(s * 2.8, 12.2), (s * 9.3, 12.2), (s * 9.3, 10.4), (s * 2.8, 10.4)], 3.2, 3.6, M['dark'], bevel=0.05)
        plate(f'tip_{n}', [(s * 9.2, 13.6), (s * 10.0, 13.6), (s * 10.5, 12.4), (s * 10.3, 9.2), (s * 9.5, 9.2)], 1.6, 4.4, M['dark'], bevel=0.1)
        box(f'gun_{n}', (s * 9.65, 15.6, 2.4), (0.45, 5.2, 0.45), M['nozzle'], bevel=0.0)
        box(f'skid_{n}', (s * 9.95, 8.4, 2.4), (0.45, 2.0, 0.45), M['nozzle'], bevel=0.0)
        plate(f'bay_{n}', [(s * 2.0, -8.2), (s * 4.8, -8.2), (s * 4.8, -13.2), (s * 2.0, -13.2)], 4.0, 4.6, M['dark'], bevel=0.1)
        # engine arm: a block beside the hull and the pivot that carries the pod
        plate(f'arm_{n}', [(s * 5.9, -5.7), (s * 8.6, -5.7), (s * 8.6, -11.6), (s * 7.6, -12.8), (s * 5.9, -12.8)], 1.4, 3.6, M['dark'], bevel=0.15)
        box(f'pivot_{n}', (s * 7.2, -9.2, 2.4), (4.2, 1.8, 1.4), M['nozzle'], bevel=0.1)
        plate(f'pod_{n}', [(s * 10.0, -3.5), (s * 12.4, -3.5), (s * 13.2, -4.8), (s * 13.5, -8.4), (s * 12.7, -12.9), (s * 9.5, -12.9),
                           (s * 9.0, -10.6), (s * 9.0, -4.9)], 0.6, 4.4, M['hull'], bevel=0.25)
        plate(f'cowl_{n}', [(s * 11.2, -5.8), (s * 12.4, -7.8), (s * 12.0, -12.0), (s * 10.4, -12.0), (s * 10.0, -7.8)], 4.4, 5.2, M['dark'], bevel=0.1)
        box(f'nozzle_{n}', (s * 11.1, -14.5, 2.5), (3.1, 3.2, 3.0), M['nozzle'], bevel=0.15)
        box(f'ring_{n}', (s * 11.1, -14.4, 2.5), (3.5, 0.7, 3.4), M['dark'], bevel=0.05)
    sides(side)
    return {'length': 37.5, 'span': 27.0}


def drak_marauder(M):
    """Drake Marauder, 20 m. Long thin cockpit nose, body that steps out into short swept wings with a thruster pod on
    each tip, long side pylons, twin engines and a wedge-shaped tail block between them."""
    prism('hull', mirror_x([(0, 9.9), (0.7, 9.8), (1.0, 7.4), (1.3, 4.4), (1.9, 3.4), (2.1, 0.8), (2.1, -6.0), (0, -6.0)]),
          0.6, 2.4, M['hull'], bevel=0.1)
    prism('canopy', mirror_x([(0, 9.3), (0.4, 9.2), (0.7, 6.2), (0.5, 5.4), (0, 5.4)]), 2.4, 3.0, M['glass'], bevel=0.06, top_inset=0.2)
    prism('spine', mirror_x([(0, 4.2), (0.9, 4.0), (0.9, -4.4), (0, -4.4)]), 2.4, 3.0, M['dark'], bevel=0.08)
    prism('tailwedge', mirror_x([(0, -4.7), (0.8, -4.7), (1.1, -5.9), (0.6, -7.6), (0, -7.6)]), 2.0, 3.2, M['hull'], bevel=0.08)

    def side(s, n):
        plate(f'shoulder_{n}', [(s * 2.0, 1.0), (s * 2.9, 0.3), (s * 4.0, 0.3), (s * 4.6, -0.7), (s * 4.6, -4.0), (s * 2.0, -4.0)],
              0.8, 1.8, M['hull'], bevel=0.08)
        plate(f'wing_{n}', [(s * 4.2, -0.4), (s * 7.5, -1.9), (s * 7.5, -6.0), (s * 4.6, -6.0)], 0.9, 1.5, M['dark'], bevel=0.08)
        plate(f'tip_{n}', [(s * 7.3, -1.8), (s * 9.1, -2.8), (s * 9.0, -6.9), (s * 7.4, -6.9)], 0.6, 2.0, M['hull'], bevel=0.1)
        box(f'tipnozzle_{n}', (s * 8.0, -7.2, 1.2), (1.3, 0.8, 1.0), M['nozzle'], bevel=0.05)
        plate(f'pylon_{n}', [(s * 4.4, -1.8), (s * 5.4, -4.2), (s * 5.4, -9.3), (s * 4.1, -9.3), (s * 4.1, -2.4)], 1.5, 2.6, M['hull'], bevel=0.08)
        box(f'intake_{n}', (s * 2.9, -2.2, 2.2), (1.3, 3.0, 1.2), M['hull'], bevel=0.12)
        box(f'engine_{n}', (s * 3.1, -6.4, 1.6), (2.2, 5.2, 1.4), M['dark'], bevel=0.12)
        cyl(f'nozzle_{n}', (s * 3.3, -9.5, 1.5), 0.7, 1.0, M['nozzle'])
        plate(f'fairing_{n}', [(s * 0.9, -7.2), (s * 1.8, -6.2), (s * 2.6, -6.2), (s * 2.6, -8.3), (s * 2.1, -9.3), (s * 0.9, -9.3)],
              1.0, 2.6, M['hull'], bevel=0.08)
        box(f'gun_{n}', (s * 2.5, 1.5, 1.4), (0.25, 1.9, 0.25), M['nozzle'], bevel=0.0)
        box(f'winggun_{n}', (s * 5.4, -0.6, 1.2), (0.22, 1.2, 0.22), M['nozzle'], bevel=0.0)
    sides(side)
    return {'length': 20.0, 'span': 18.4}


def drak_buccaneer(M):
    """Drake Buccaneer, 15 m. Needle nose, two big engine drums on short arms, stub wings outside the drums and two
    long tail plates that spread beside the narrow tail."""
    prism('hull', mirror_x([(0, 7.6), (0.45, 7.6), (1.1, 4.3), (1.5, 0.8), (1.4, -2.0), (0.9, -4.8), (0.5, -6.4), (0, -6.4)]),
          0.6, 2.2, M['hull'], bevel=0.1)
    prism('canopy', mirror_x([(0, 7.1), (0.25, 7.0), (0.75, 4.6), (0.7, 3.3), (0, 3.0)]), 2.2, 2.8, M['glass'], bevel=0.06, top_inset=0.2)
    prism('spine', mirror_x([(0, 2.6), (0.6, 2.4), (0.7, -1.2), (0.5, -5.6), (0, -5.6)]), 2.2, 2.7, M['dark'], bevel=0.06)

    def side(s, n):
        plate(f'arm_{n}', [(s * 1.3, 0.4), (s * 3.0, 0.0), (s * 3.0, -1.1), (s * 1.3, -1.2)], 0.9, 1.5, M['dark'], bevel=0.06)
        box(f'intake_{n}', (s * 3.9, 0.7, 1.4), (1.8, 0.6, 1.8), M['dark'], bevel=0.08)
        plate(f'drum_{n}', [(s * 2.8, 0.5), (s * 5.0, 0.5), (s * 5.0, -0.9), (s * 2.6, -0.9)], 0.3, 2.6, M['hull'], bevel=0.12)
        box(f'engine_{n}', (s * 3.9, -2.5, 1.4), (1.9, 3.2, 1.8), M['hull'], bevel=0.12)
        box(f'nozzle_{n}', (s * 3.9, -4.9, 1.3), (1.6, 1.8, 1.4), M['nozzle'], bevel=0.08)
        plate(f'wing_{n}', [(s * 4.8, 0.3), (s * 8.1, -0.9), (s * 8.3, -2.6), (s * 5.1, -4.2), (s * 4.8, -4.0)], 0.9, 1.3, M['hull'], bevel=0.06)
        plate(f'wingpanel_{n}', [(s * 5.6, -0.6), (s * 7.4, -1.2), (s * 7.4, -2.6), (s * 5.6, -3.4)], 1.3, 1.5, M['dark'], bevel=0.04)
        plate(f'tailplate_{n}', [(s * 1.1, -0.9), (s * 2.7, -1.0), (s * 2.8, -7.3), (s * 2.3, -7.6), (s * 1.0, -6.0), (s * 1.0, -4.4)],
              1.6, 2.0, M['hull'], bevel=0.06)
        box(f'gun_{n}', (s * 2.3, 0.5, 1.2), (0.22, 1.2, 0.22), M['nozzle'], bevel=0.0)
    sides(side)
    return {'length': 15.25, 'span': 16.7}


def drak_golem(M):
    """Drake Golem, 15.5 m. Open mining frame: fork at the front, cab with side plates, two rails with cross bars,
    a wide machine block with a thruster pod out on each side and a short tail with two boxes."""
    prism('core', mirror_x([(0, 5.2), (1.0, 5.2), (1.0, -1.2), (0, -1.2)]), 0.4, 1.8, M['dark'], bevel=0.08)
    box('cradle', (0, 6.1, 1.0), (1.9, 1.9, 0.8), M['hull'], bevel=0.08)
    box('collar', (0, 4.2, 1.2), (3.6, 1.4, 1.0), M['hull'], bevel=0.1)
    box('cab', (0, 2.0, 2.2), (1.1, 5.0, 0.8), M['glass'], bevel=0.08)
    box('collar2', (0, 0.4, 1.2), (4.1, 0.8, 1.0), M['dark'], bevel=0.06)
    box('bar1', (0, -1.6, 1.0), (3.2, 0.3, 0.4), M['dark'], bevel=0.0)
    box('bar2', (0, -2.4, 1.0), (3.2, 0.3, 0.4), M['dark'], bevel=0.0)
    box('block', (0, -3.9, 1.2), (4.4, 2.1, 1.6), M['hull'], bevel=0.12)
    prism('tail', mirror_x([(0, -4.6), (1.3, -4.6), (1.3, -7.0), (0.9, -7.75), (0, -7.75)]), 0.8, 2.2, M['hull'], bevel=0.1)
    box('hood', (0, -4.8, 2.4), (1.1, 2.4, 0.4), M['dark'], bevel=0.06)
    box('vent', (0, -6.6, 2.4), (1.5, 0.7, 0.4), M['dark'], bevel=0.06)

    def side(s, n):
        box(f'fork_{n}', (s * 1.0, 6.4, 1.2), (0.3, 2.7, 0.4), M['nozzle'], bevel=0.0)
        plate(f'plate_{n}', [(s * 0.7, 3.1), (s * 1.5, 3.0), (s * 1.9, 2.3), (s * 1.9, 0.8), (s * 0.7, 0.8)], 1.6, 2.2, M['hull'], bevel=0.08)
        box(f'rail_{n}', (s * 1.6, -1.6, 1.2), (0.4, 3.4, 0.4), M['hull'], bevel=0.0)
        box(f'arm_{n}', (s * 2.4, -3.3, 1.2), (0.9, 0.8, 0.6), M['dark'], bevel=0.05)
        plate(f'pod_{n}', [(s * 2.8, -1.3), (s * 3.5, -1.3), (s * 3.75, -2.0), (s * 3.75, -3.6), (s * 3.5, -4.0), (s * 2.7, -4.0), (s * 2.6, -2.0)],
              0.4, 2.2, M['hull'], bevel=0.12)
        box(f'podnozzle_{n}', (s * 3.15, -4.5, 1.2), (0.7, 1.2, 0.8), M['nozzle'], bevel=0.06)
        box(f'tailbox_{n}', (s * 1.6, -6.1, 1.2), (1.0, 1.4, 1.0), M['dark'], bevel=0.08)
    sides(side)
    return {'length': 15.5, 'span': 7.6}


def drak_pitbull(M):
    """Drake Pitbull, 6 m. Snub fighter: blunt cockpit, stubby straight wings with small guns on the tips, two long
    guns beside the cockpit and a short tail with two thruster stubs."""
    prism('nose', mirror_x([(0, 3.0), (0.4, 3.0), (0.75, 2.4), (0.85, 0.9), (0, 0.9)]), 0.6, 1.2, M['hull'], bevel=0.05)
    prism('canopy', mirror_x([(0, 2.8), (0.25, 2.8), (0.35, 2.2), (0.3, 1.3), (0, 1.2)]), 1.2, 1.5, M['glass'], bevel=0.03, top_inset=0.2)
    prism('body', mirror_x([(0, 1.3), (0.7, 1.3), (1.0, 0.7), (1.0, -0.8), (0.75, -1.1), (0, -1.1)]), 0.4, 1.4, M['hull'], bevel=0.05)
    cyl('turret', (0, -0.3, 1.5), 0.42, 0.3, M['dark'], axis='Z')
    prism('tail', mirror_x([(0, -0.9), (0.85, -0.9), (0.9, -2.3), (0.6, -3.0), (0, -3.0)]), 0.3, 1.1, M['hull'], bevel=0.05)
    prism('tailpanel', mirror_x([(0, -1.4), (0.4, -1.4), (0.5, -2.4), (0, -2.4)]), 1.1, 1.3, M['dark'], bevel=0.03)

    def side(s, n):
        plate(f'wing_{n}', [(s * 0.9, 0.5), (s * 2.7, 0.5), (s * 2.9, 0.3), (s * 2.9, -0.25), (s * 0.9, -0.35)], 0.5, 0.8, M['hull'], bevel=0.04)
        plate(f'shoulder_{n}', [(s * 0.8, 1.7), (s * 1.3, 1.2), (s * 1.3, 0.4), (s * 0.8, 0.4)], 0.6, 1.0, M['dark'], bevel=0.03)
        box(f'gunbase_{n}', (s * 1.5, 0.75, 0.9), (0.42, 1.0, 0.3), M['dark'], bevel=0.03)
        box(f'gun_{n}', (s * 1.55, 1.85, 0.9), (0.16, 1.3, 0.14), M['nozzle'], bevel=0.0)
        box(f'tipgun_{n}', (s * 2.8, 0.8, 0.7), (0.12, 0.8, 0.12), M['nozzle'], bevel=0.0)
        plate(f'stub_{n}', [(s * 0.8, -1.5), (s * 1.35, -1.6), (s * 1.55, -1.8), (s * 1.55, -2.2), (s * 0.8, -2.2)], 0.4, 0.8, M['dark'], bevel=0.03)
    sides(side)
    return {'length': 6.0, 'span': 5.9}


def drak_herald(M):
    """Drake Herald, 24.75 m. Pointed armoured nose, hull that widens in steps to the wing roots, small swept wings far
    back and one big engine drum with thick feed pipes on both sides."""
    prism('hull', mirror_x([(0, 12.4), (0.3, 12.2), (0.9, 10.4), (1.3, 7.6), (1.9, 3.4), (1.9, -5.0), (0, -5.0)]),
          0.8, 3.0, M['hull'], bevel=0.15, top_inset=0.1)
    prism('canopy', mirror_x([(0, 9.8), (0.6, 9.8), (0.8, 8.4), (0, 8.4)]), 2.8, 3.4, M['glass'], bevel=0.06, top_inset=0.1)
    prism('deck1', mirror_x([(0, 6.6), (0.9, 6.6), (1.4, 3.2), (0, 3.2)]), 3.0, 3.6, M['hull'], bevel=0.08)
    prism('deck2', mirror_x([(0, 2.8), (1.4, 2.8), (1.4, -1.8), (0, -1.8)]), 3.0, 3.6, M['hull'], bevel=0.08)
    prism('deck3', mirror_x([(0, -2.0), (0.8, -2.0), (1.6, -3.2), (1.6, -5.0), (0, -5.0)]), 3.0, 4.2, M['dark'], bevel=0.1)
    prism('drum', mirror_x([(0, -4.6), (2.1, -4.6), (2.1, -7.9), (1.6, -8.4), (1.6, -10.0), (0, -10.0)]), 0.8, 3.2, M['hull'], bevel=0.12)
    box('drumslot', (0, -6.3, 3.4), (1.0, 2.0, 0.5), M['dark'], bevel=0.05)
    box('ring', (0, -9.3, 2.0), (3.6, 1.3, 2.7), M['dark'], bevel=0.1)
    box('tail', (0, -10.8, 2.0), (4.2, 1.4, 2.0), M['hull'], bevel=0.12)

    def side(s, n):
        plate(f'flank_{n}', [(s * 1.7, 3.6), (s * 2.8, 2.2), (s * 3.4, -2.15), (s * 1.7, -2.15)], 0.8, 2.4, M['hull'], bevel=0.12)
        plate(f'root_{n}', [(s * 1.7, -2.1), (s * 3.5, -2.1), (s * 3.9, -4.8), (s * 1.7, -4.8)], 0.8, 2.8, M['dark'], bevel=0.12)
        plate(f'wing_{n}', [(s * 3.4, -2.0), (s * 6.0, -3.5), (s * 6.4, -4.6), (s * 3.7, -4.2)], 1.4, 1.9, M['hull'], bevel=0.08)
        plate(f'skirt_{n}', [(s * 2.1, -4.8), (s * 3.8, -4.8), (s * 3.6, -6.2), (s * 3.0, -6.8), (s * 2.1, -6.8)], 0.8, 2.2, M['hull'], bevel=0.1)
        plate(f'pipe_{n}', [(s * 2.7, -6.6), (s * 3.3, -6.6), (s * 3.2, -8.4), (s * 2.3, -10.2), (s * 1.7, -10.2), (s * 2.6, -8.2)],
              1.0, 1.8, M['nozzle'], bevel=0.05)
        box(f'nozzle_{n}', (s * 1.4, -11.9, 1.8), (1.0, 1.0, 1.4), M['nozzle'], bevel=0.06)
    box('nozzle_C', (0, -11.7, 1.8), (1.2, 0.8, 1.4), M['nozzle'], bevel=0.06)
    sides(side)
    return {'length': 24.75, 'span': 12.8}


def drak_vulture(M):
    """Drake Vulture, 34 m. Two long salvage arms reaching forward like a fork, rounded cab with the cockpit between
    them, a cross beam and a broad machine hull with a thruster box on each side."""
    prism('cab', mirror_x([(0, 0.2), (3.5, 0.2), (4.6, -1.6), (4.7, -4.6), (4.0, -7.6), (0, -7.6)]), 0.6, 4.2, M['hull'], bevel=0.25)
    prism('neck', mirror_x([(0, 2.1), (0.9, 2.1), (1.2, -0.4), (0, -0.4)]), 1.6, 4.4, M['dark'], bevel=0.1)
    prism('canopy', mirror_x([(0, -0.2), (1.3, -0.2), (1.7, -1.6), (1.7, -3.9), (1.2, -4.5), (0, -4.5)]), 4.2, 5.2, M['glass'], bevel=0.12)
    box('beam', (0, -7.8, 2.4), (9.4, 0.9, 2.6), M['dark'], bevel=0.12)
    prism('aft', mirror_x([(0, -8.1), (4.5, -8.1), (4.8, -9.6), (4.7, -11.6), (4.2, -14.2), (4.1, -16.6), (3.8, -17.0), (0, -17.0)]),
          0.4, 4.0, M['hull'], bevel=0.25)
    prism('aftdeck', mirror_x([(0, -9.4), (2.4, -9.4), (2.6, -12.0), (1.9, -13.8), (0, -13.8)]), 4.0, 4.6, M['hull'], bevel=0.12)
    box('vent', (0, -12.9, 4.7), (3.1, 0.9, 0.4), M['dark'], bevel=0.05)
    prism('stern', mirror_x([(0, -15.9), (1.4, -15.9), (2.1, -17.0), (0, -17.0)]), 4.0, 4.5, M['dark'], bevel=0.08)

    def side(s, n):
        plate(f'arm_{n}', [(s * 3.9, 16.9), (s * 6.4, 16.9), (s * 6.7, 15.0), (s * 6.7, 5.5), (s * 3.9, 3.0)], 1.0, 3.4, M['hull'], bevel=0.2)
        plate(f'elbow_{n}', [(s * 2.9, 2.0), (s * 3.9, 3.3), (s * 6.4, 5.4), (s * 6.3, -2.9), (s * 4.5, -2.9), (s * 3.2, 0.0)],
              0.8, 3.0, M['hull'], bevel=0.15)
        box(f'rail_{n}', (s * 3.6, 9.7, 2.0), (0.8, 13.0, 1.2), M['dark'], bevel=0.08)
        box(f'head_{n}', (s * 5.3, 14.9, 3.5), (1.4, 1.8, 0.5), M['dark'], bevel=0.06)
        box(f'joint_{n}', (s * 2.0, 0.9, 2.0), (2.4, 1.6, 1.4), M['dark'], bevel=0.1)
        box(f'cheek_{n}', (s * 4.6, -3.4, 2.6), (0.9, 4.0, 2.0), M['dark'], bevel=0.12)
        box(f'slot_{n}', (s * 2.3, -3.2, 4.4), (0.4, 1.8, 0.4), M['dark'], bevel=0.0)
        box(f'axle_{n}', (s * 5.0, -10.2, 2.0), (1.2, 1.2, 1.0), M['nozzle'], bevel=0.05)
        plate(f'pod_{n}', [(s * 5.3, -7.9), (s * 7.9, -7.9), (s * 8.0, -12.0), (s * 5.3, -12.0)], 0.8, 3.4, M['hull'], bevel=0.15)
        box(f'podpanel_{n}', (s * 6.7, -10.0, 3.6), (1.2, 2.4, 0.4), M['dark'], bevel=0.05)
        box(f'podnozzle_{n}', (s * 6.7, -13.1, 2.0), (2.3, 2.3, 1.8), M['nozzle'], bevel=0.1)
        box(f'aftslot_{n}', (s * 3.4, -11.8, 4.2), (0.7, 1.6, 0.4), M['dark'], bevel=0.0)
    sides(side)
    return {'length': 34.0, 'span': 16.4}


def drak_clipper(M):
    """Drake Clipper, 26.5 m with the wings spread to 48 m. Lopsided: slim hull left of the centre, one big engine beside it
    on the right, a thin pod on the left, and two long wings of different depth outside of them."""
    hx = -3.6   # centre line of the hull
    plate('hull', [(hx - 1.3, 13.2), (hx + 1.3, 13.2), (hx + 2.0, 10.8), (hx + 2.6, 6.8), (hx + 3.4, 2.4), (hx + 3.6, -1.6), (hx + 2.9, -5.0),
                   (hx + 2.7, -8.0), (hx + 2.0, -11.2), (hx + 1.4, -13.2), (hx - 1.2, -13.2), (hx - 2.0, -11.2), (hx - 2.8, -8.0),
                   (hx - 2.9, -5.0), (hx - 3.6, -1.6), (hx - 3.4, 2.4), (hx - 2.6, 6.8), (hx - 2.0, 10.8)], 0.8, 4.0, M['hull'], bevel=0.25)
    plate('canopy', [(hx - 1.0, 12.7), (hx + 1.0, 12.7), (hx + 1.2, 10.6), (hx - 1.2, 10.6)], 4.0, 4.6, M['glass'], bevel=0.1)
    plate('spine', [(hx - 1.1, 9.4), (hx + 1.1, 9.4), (hx + 1.3, 6.0), (hx + 1.3, -8.0), (hx - 1.3, -8.0), (hx - 1.3, 6.0)], 4.0, 5.0, M['hull'], bevel=0.15)
    box('hatch', (hx, -2.8, 5.1), (1.8, 3.4, 0.4), M['dark'], bevel=0.06)
    box('sternband', (hx, -9.0, 4.2), (3.4, 1.0, 0.6), M['dark'], bevel=0.05)
    plate('flank', [(hx - 3.2, 1.4), (hx - 4.4, 1.0), (hx - 4.5, -2.8), (hx - 3.6, -3.8), (hx - 2.8, -3.8)], 1.2, 2.8, M['dark'], bevel=0.12)
    for x in (hx - 2.2, hx + 2.2):
        box(f'nosegun_{x:.1f}', (x, 12.0, 2.0), (0.4, 2.4, 0.4), M['nozzle'], bevel=0.0)
    # left: thin pod and the smaller wing
    plate('podL', [(-10.2, 3.3), (-8.9, 3.3), (-8.5, 2.0), (-8.5, -5.0), (-8.9, -8.6), (-10.1, -8.6), (-10.6, -5.0), (-10.6, 2.0)], 1.0, 3.0, M['hull'], bevel=0.2)
    box('podbandL', (-9.55, 1.4, 3.1), (1.7, 0.8, 0.4), M['dark'], bevel=0.0)
    for y in (0.2, -3.2):
        box(f'strutL_{y}', (-8.2, y, 2.0), (1.2, 0.8, 0.6), M['nozzle'], bevel=0.0)
    for y in (0.3, -1.6, -4.4):
        box(f'strutLL_{y}', (-11.0, y, 2.0), (1.2, 0.7, 0.6), M['nozzle'], bevel=0.0)
    plate('wingL', [(-23.6, 1.7), (-11.4, 1.8), (-11.4, -5.3), (-12.9, -5.3), (-23.0, -2.1), (-23.6, -1.2)], 1.6, 2.2, M['hull'], bevel=0.1)
    plate('panelL', [(-20.6, 1.7), (-15.6, 1.7), (-15.6, -0.9), (-20.6, -0.9)], 2.2, 2.5, M['dark'], bevel=0.04)
    plate('flapL', [(-15.0, -1.4), (-11.8, -1.4), (-11.8, -4.8), (-13.0, -4.8), (-15.0, -4.1)], 2.2, 2.5, M['dark'], bevel=0.04)
    # right: big engine with intake ring and nozzle, box at its inner side, the deeper wing
    plate('intakeR', [(1.4, 5.1), (4.1, 5.1), (4.6, 4.3), (4.6, 2.6), (0.8, 2.6), (0.8, 4.3)], 0.6, 4.4, M['hull'], bevel=0.2)
    box('engineR', (2.65, -2.1, 2.4), (3.5, 9.4, 3.2), M['dark'], bevel=0.25)
    box('enginepanelR', (2.7, -1.2, 4.1), (1.4, 3.6, 0.4), M['hull'], bevel=0.05)
    plate('nozzleR', [(1.1, -6.7), (4.2, -6.7), (3.8, -8.8), (1.7, -8.8)], 1.0, 3.6, M['nozzle'], bevel=0.12)
    box('boxR', (0.5, -4.9, 2.6), (2.2, 3.8, 1.8), M['dark'], bevel=0.12)
    box('strutR', (0.4, -0.8, 2.0), (1.4, 1.6, 0.8), M['nozzle'], bevel=0.0)
    for y in (0.5, -2.5, -5.4):
        box(f'strutRR_{y}', (5.0, y, 2.0), (1.4, 0.9, 0.6), M['nozzle'], bevel=0.0)
    plate('wingR', [(5.5, 2.2), (23.6, 2.2), (23.6, -0.1), (7.4, -7.1), (5.5, -7.1)], 1.6, 2.2, M['hull'], bevel=0.1)
    plate('panelR', [(5.9, 1.0), (16.6, 1.0), (16.6, -0.4), (5.9, -0.4)], 2.2, 2.5, M['dark'], bevel=0.04)
    plate('flapR', [(5.9, -3.5), (9.2, -3.5), (9.2, -5.7), (7.3, -6.6), (5.9, -6.6)], 2.2, 2.5, M['dark'], bevel=0.04)
    box('seamR', (19.0, 0.9, 2.3), (0.3, 2.4, 0.3), M['dark'], bevel=0.0)
    for x in (5.6, 8.4):
        box(f'winggun_{x}', (x, 2.6, 1.9), (0.3, 1.4, 0.3), M['nozzle'], bevel=0.0)
    for s in (1, -1):
        box(f'tip_{s}', (s * 23.8, 1.2, 1.9), (0.7, 2.2, 1.0), M['dark'], bevel=0.05)
        box(f'tipgun_{s}', (s * 23.9, 3.9, 1.9), (0.3, 3.4, 0.3), M['nozzle'], bevel=0.0)
    return {'length': 26.5, 'span': 48.4}


def drak_corsair(M):
    """Drake Corsair, 53 m. Lopsided: wedge-shaped hull with a glass nose left of the centre, a long dorsal deck, an engine
    pod on each side and two wings of very different size, the big one on the right."""
    hx = -6.4   # centre line of the hull
    plate('hull', [(hx - 1.4, 26.5), (hx + 1.4, 26.5), (hx + 3.1, 23.6), (hx + 5.3, 17.0), (hx + 7.7, 9.0), (hx + 9.4, 3.6), (hx + 9.4, -0.6),
                   (hx + 8.4, -3.0), (hx + 5.0, -6.0), (hx - 6.4, -6.0), (hx - 6.4, 3.4), (hx - 5.1, 13.0), (hx - 3.9, 20.0), (hx - 3.1, 23.6)],
          1.0, 6.0, M['hull'], bevel=0.4)
    plate('canopy', [(hx - 1.0, 26.0), (hx + 1.0, 26.0), (hx + 2.0, 23.2), (hx - 2.0, 23.2)], 6.0, 7.0, M['glass'], bevel=0.2)
    plate('forespine', [(hx - 1.2, 22.4), (hx + 1.2, 22.4), (hx + 1.2, 4.2), (hx - 1.2, 4.2)], 6.0, 7.2, M['dark'], bevel=0.2)
    plate('band', [(hx - 6.2, 4.1), (hx + 9.0, 4.1), (hx + 9.2, 3.1), (hx - 6.3, 3.1)], 6.0, 6.6, M['dark'], bevel=0.0)
    plate('hatchR', [(hx + 3.0, 1.6), (hx + 7.2, 1.6), (hx + 7.2, -1.8), (hx + 4.4, -4.0), (hx + 3.0, -4.0)], 6.0, 6.6, M['dark'], bevel=0.1)
    plate('aft', [(hx - 5.6, -5.8), (hx + 5.6, -5.8), (hx + 6.7, -14.0), (hx + 6.6, -19.6), (hx + 5.8, -24.6), (hx + 4.8, -26.4), (hx - 4.8, -26.4),
                  (hx - 5.8, -24.6), (hx - 6.6, -19.6), (hx - 6.7, -14.0)], 0.8, 5.6, M['hull'], bevel=0.4)
    plate('dorsal', [(hx - 1.4, 1.2), (hx + 1.4, 1.2), (hx + 2.5, -2.0), (hx + 2.5, -21.6), (hx - 2.5, -21.6), (hx - 2.5, -2.0)], 6.0, 8.4, M['hull'], bevel=0.3)
    plate('dorsaltop', [(hx - 1.1, -2.6), (hx + 1.1, -2.6), (hx + 1.1, -13.0), (hx - 1.1, -13.0)], 8.4, 9.0, M['dark'], bevel=0.1)
    cyl('turret', (hx, -16.4, 8.8), 1.5, 1.4, M['dark'], axis='Z')
    box('exhaust', (hx, -24.0, 5.8), (5.0, 3.6, 0.8), M['nozzle'], bevel=0.15)
    box('sensorR', (3.3, 1.0, 3.0), (1.2, 2.8, 1.6), M['dark'], bevel=0.1)

    def side(s, n):
        box(f'chin_{n}', (hx + s * 4.5, 22.4, 3.0), (2.6, 1.0, 1.0), M['dark'], bevel=0.0)
        box(f'chingun_{n}', (hx + s * 5.4, 23.8, 3.0), (0.4, 3.0, 0.4), M['nozzle'], bevel=0.0)
        box(f'pylon_{n}', (hx + s * (5.7 if s > 0 else 4.1), 14.5, 3.6), (2.6, 3.6, 2.0), M['hull'], bevel=0.2)
        box(f'pylongun_{n}', (hx + s * (7.8 if s > 0 else 6.2), 14.4, 3.6), (1.6, 2.4, 1.6), M['dark'], bevel=0.1)
        plate(f'hub_{n}', [(hx + s * 5.4, -6.4), (hx + s * 7.0, -6.4), (hx + s * 8.0, -8.0), (hx + s * 8.0, -12.0), (hx + s * 7.0, -13.7), (hx + s * 5.4, -13.7)],
              1.6, 6.2, M['dark'], bevel=0.3)
        box(f'axle_{n}', (hx + s * 8.6, -10.0, 3.6), (1.8, 3.4, 1.6), M['nozzle'], bevel=0.1)
        px = hx + s * 10.65
        plate(f'pod_{n}', [(px - 1.4, -2.2), (px + 1.4, -2.2), (px + 1.9, -5.0), (px + 2.0, -10.4), (px + 1.5, -16.1), (px - 1.5, -16.1), (px - 2.0, -10.4), (px - 1.9, -5.0)],
              1.2, 6.0, M['hull'], bevel=0.4)
        box(f'podcap_{n}', (px, -3.9, 6.1), (3.2, 0.7, 0.5), M['dark'], bevel=0.0)
        box(f'podslot_{n}', (px, -12.4, 6.1), (1.3, 6.2, 0.5), M['dark'], bevel=0.05)
    sides(side)
    # small wing on the left
    plate('wingL', [(-21.0, -5.0), (-30.0, -12.8), (-30.9, -13.8), (-30.7, -15.0), (-19.8, -15.0), (-19.8, -10.6), (-21.0, -9.4)], 3.0, 3.8, M['hull'], bevel=0.12)
    plate('wingpanelL', [(-21.6, -6.6), (-25.8, -10.2), (-25.8, -14.4), (-21.6, -14.4)], 3.8, 4.2, M['dark'], bevel=0.05)
    box('strutL', (-19.6, -9.0, 3.4), (2.6, 1.6, 0.8), M['nozzle'], bevel=0.05)
    box('wingmountL', (-19.8, -6.4, 3.4), (1.8, 1.2, 0.8), M['nozzle'], bevel=0.05)
    box('winggunL', (-20.7, -4.0, 3.4), (0.4, 3.2, 0.4), M['nozzle'], bevel=0.0)
    # big wing on the right, with two long bays and a gun at the tip
    plate('wingR', [(6.6, -3.0), (20.2, -9.6), (30.2, -14.6), (30.6, -17.4), (20.0, -17.2), (10.4, -16.8), (6.6, -15.0)], 3.0, 3.8, M['hull'], bevel=0.12)
    for y in (-8.1, -10.9):
        box(f'bayR_{y}', (10.2, y, 3.9), (6.0, 1.3, 0.5), M['dark'], bevel=0.08)
    box('seamR', (20.2, -13.3, 3.8), (0.4, 7.2, 0.5), M['dark'], bevel=0.0)
    box('strutR', (6.4, -9.6, 3.4), (1.2, 4.6, 0.8), M['nozzle'], bevel=0.05)
    plate('flapR', [(21.4, -15.6), (28.8, -15.9), (28.8, -16.8), (21.4, -16.7)], 3.8, 4.2, M['dark'], bevel=0.0)
    box('tipR', (30.2, -16.2, 3.4), (1.1, 3.4, 1.6), M['dark'], bevel=0.1)
    box('tipgunR', (30.1, -11.8, 3.4), (0.5, 5.6, 0.5), M['nozzle'], bevel=0.0)
    return {'length': 53.0, 'span': 62.0}


def drak_caterpillar(M):
    """Drake Caterpillar, 111.5 m. Long straight cargo spine in equal modules with collars between them, separate command
    module on the left, one large wing on the right, two engine pods out at the rear and two long main engines."""
    hx = -2.7   # centre line of the hull
    box('spine', (hx, 25.2, 4.0), (11.7, 51.6, 8.0), M['hull'], bevel=0.4)
    box('bow', (hx, 50.0, 8.2), (10.6, 2.6, 1.0), M['dark'], bevel=0.2)
    plate('bowdeck', [(hx - 4.9, 46.6), (hx + 4.9, 46.6), (hx + 4.0, 39.6), (hx - 4.0, 39.6)], 8.0, 9.0, M['dark'], bevel=0.2)
    cyl('bowturret', (hx, 42.0, 9.4), 1.9, 1.6, M['hull'], axis='Z')
    for i, y in enumerate((38.6, 28.6, 18.6, 8.6, -1.4)):
        box(f'collar_{i}', (hx, y, 4.6), (13.3, 1.1, 9.6), M['dark'], bevel=0.1)
        if i < 4:
            box(f'walk_{i}', (hx, y - 5.0, 8.5), (1.7, 8.8, 1.0), M['dark'], bevel=0.0)
            for s in (1, -1):
                box(f'door_{i}_{s}', (hx + s * 2.6, y - 5.0, 8.2), (2.5, 7.4, 0.6), M['hull'], bevel=0.1)
    plate('waist', [(hx - 6.0, -1.2), (hx + 6.0, -1.2), (hx + 6.0, -18.4), (hx + 6.3, -25.8), (hx + 8.0, -28.6), (hx + 8.0, -34.8), (hx + 5.6, -36.4),
                    (hx + 5.6, -40.0), (hx - 5.6, -40.0), (hx - 5.6, -36.4), (hx - 8.0, -34.8), (hx - 8.0, -28.6), (hx - 6.3, -25.8), (hx - 6.0, -18.4)],
          0.0, 8.0, M['hull'], bevel=0.4)
    box('crossbeam', (hx, -10.2, 8.4), (15.0, 4.0, 1.4), M['dark'], bevel=0.2)
    box('trench', (hx, -20.0, 8.2), (5.0, 14.0, 0.8), M['dark'], bevel=0.1)
    box('reardeck', (hx, -31.4, 8.3), (4.0, 7.0, 0.8), M['dark'], bevel=0.1)
    box('stern', (hx, -40.8, 4.0), (3.4, 2.4, 3.0), M['dark'], bevel=0.2)

    def side(s, n):
        box(f'bowgun_{n}', (hx + s * 5.2, 53.4, 4.0), (0.7, 4.8, 0.7), M['nozzle'], bevel=0.0)
        # long main engines at the stern
        box(f'mainneck_{n}', (hx + s * 4.2, -33.0, 8.6), (3.2, 12.0, 1.8), M['dark'], bevel=0.3)
        plate(f'main_{n}', [(hx + s * 1.4, -41.4), (hx + s * 6.8, -41.4), (hx + s * 7.1, -46.0), (hx + s * 6.4, -55.7), (hx + s * 2.0, -55.7), (hx + s * 1.3, -46.0)],
              1.0, 7.0, M['hull'], bevel=0.5)
        box(f'mainband_{n}', (hx + s * 4.2, -50.2, 7.2), (5.0, 0.7, 0.6), M['dark'], bevel=0.0)
        # engine pods on arms
        box(f'podarm_{n}', (hx + s * 8.8, -31.8, 4.0), (2.4, 2.6, 2.0), M['nozzle'], bevel=0.1)
        px = hx + s * 12.6
        plate(f'pod_{n}', [(px - 2.0, -28.6), (px + 2.0, -28.6), (px + 2.6, -33.8), (px + 3.4, -34.4), (px + 3.3, -40.6), (px - 3.3, -40.6), (px - 3.4, -34.4), (px - 2.6, -33.8)],
              1.0, 7.0, M['hull'], bevel=0.4)
        box(f'podpanel_{n}', (px, -36.0, 7.2), (2.2, 6.6, 0.6), M['dark'], bevel=0.1)
        plate(f'podnozzle_{n}', [(px - 1.7, -41.0), (px + 1.7, -41.0), (px + 2.6, -44.6), (px - 2.6, -44.6)], 2.0, 6.0, M['nozzle'], bevel=0.2)
    sides(side)
    # command module on the left
    cx = -14.4
    plate('command', [(cx - 1.5, 0.4), (cx + 1.5, 0.4), (cx + 3.2, -6.0), (cx + 3.4, -12.6), (cx + 5.0, -13.4), (cx + 5.0, -19.2), (cx - 5.0, -19.2), (cx - 5.0, -13.4), (cx - 3.4, -6.0)],
          1.0, 7.0, M['hull'], bevel=0.4)
    plate('commandglass', [(cx - 1.0, -0.6), (cx + 1.0, -0.6), (cx + 1.6, -5.0), (cx - 1.6, -5.0)], 7.0, 7.8, M['glass'], bevel=0.15)
    plate('commanddeck', [(cx - 1.7, -7.0), (cx + 1.7, -7.0), (cx + 2.2, -17.6), (cx - 2.2, -17.6)], 7.0, 7.8, M['dark'], bevel=0.15)
    plate('commandtail', [(cx - 2.0, -19.0), (cx + 2.0, -19.0), (cx + 1.2, -22.9), (cx - 1.2, -22.9)], 2.0, 6.0, M['dark'], bevel=0.2)
    box('commandarm', (-10.0, -10.4, 4.0), (3.4, 4.6, 2.4), M['nozzle'], bevel=0.1)
    # wing on the right
    plate('wing', [(3.0, -2.2), (6.0, -2.4), (19.6, -12.0), (19.6, -18.8), (18.6, -17.6), (3.0, -17.6)], 3.4, 4.8, M['hull'], bevel=0.2)
    plate('wingedge', [(3.0, -3.4), (5.6, -3.6), (18.4, -12.6), (18.4, -16.4), (3.0, -16.4)], 4.8, 5.4, M['dark'], bevel=0.1)
    plate('winghatch', [(5.2, -8.0), (9.2, -8.0), (10.8, -10.4), (9.2, -12.8), (5.2, -12.8)], 5.4, 6.0, M['hull'], bevel=0.1)
    box('winggun', (19.2, -9.4, 4.0), (0.6, 6.4, 0.6), M['nozzle'], bevel=0.0)
    return {'length': 111.5, 'span': 39.6}


def drak_ironclad(M):
    """Drake Ironclad, 117 m. Armoured slab with an open cargo deck, bow split into a ramp between two gun towers,
    armour skirts along the sides, tall centre superstructure aft, bridge module on the left and three huge engines."""
    hx = 2.9    # centre line of the hull
    plate('hull', [(hx - 11.0, 38.6), (hx + 11.0, 38.6), (hx + 13.8, 38.0), (hx + 17.0, 30.0), (hx + 18.6, 15.0), (hx + 18.6, -32.0), (hx - 18.6, -32.0), (hx - 18.6, 15.0),
                   (hx - 17.0, 30.0), (hx - 13.8, 38.0)], 0.0, 9.0, M['hull'], bevel=0.5)
    box('ramp', (hx, 44.6, 4.0), (11.6, 13.4, 5.0), M['hull'], bevel=0.3)
    box('rampdeck', (hx, 43.0, 6.7), (7.6, 7.6, 0.6), M['dark'], bevel=0.1)
    # open cargo deck with two lifts and the rails beside them
    box('deck', (hx, 19.2, 9.4), (22.8, 35.0, 0.8), M['dark'], bevel=0.2)
    box('lift1', (hx, 30.4, 10.0), (11.0, 11.0, 0.6), M['hull'], bevel=0.1)
    box('lift2', (hx, 17.4, 10.0), (11.0, 11.0, 0.6), M['hull'], bevel=0.1)
    box('decktail', (hx, 6.0, 10.0), (19.0, 8.4, 0.8), M['hull'], bevel=0.1)
    # superstructure on the centre line
    plate('tower', [(hx - 3.4, 0.6), (hx + 3.4, 0.6), (hx + 6.6, -4.0), (hx + 6.6, -13.6), (hx + 5.4, -15.0), (hx + 5.4, -33.6), (hx - 5.4, -33.6), (hx - 5.4, -15.0),
                    (hx - 6.6, -13.6), (hx - 6.6, -4.0)], 9.0, 14.0, M['hull'], bevel=0.4)
    box('towertop', (hx, -8.0, 14.4), (6.6, 14.0, 1.0), M['dark'], bevel=0.2)
    box('towertop2', (hx, -22.0, 14.4), (5.6, 9.0, 1.0), M['dark'], bevel=0.2)
    box('towerrail', (hx, -29.0, 14.4), (9.2, 1.6, 1.0), M['dark'], bevel=0.1)
    plate('deckhouse', [(-14.0, -14.6), (-3.4, -14.6), (-3.4, -25.2), (-14.0, -25.2)], 9.0, 11.6, M['hull'], bevel=0.3)
    cyl('deckturret', (-5.4, -19.6, 12.2), 1.9, 1.6, M['dark'], axis='Z')

    def side(s, n):
        # gun tower beside the ramp, outrigger pod and armour skirt
        plate(f'bow_{n}', [(hx + s * 7.6, 56.0), (hx + s * 12.6, 56.0), (hx + s * 13.4, 48.0), (hx + s * 15.0, 44.0), (hx + s * 14.6, 38.0), (hx + s * 7.0, 38.0)],
              1.0, 8.0, M['hull'], bevel=0.4)
        box(f'bowdeck_{n}', (hx + s * 10.8, 43.2, 8.2), (4.0, 5.4, 0.6), M['dark'], bevel=0.1)
        cyl(f'bowturret_{n}', (hx + s * 10.6, 50.4, 8.8), 2.0, 1.6, M['dark'], axis='Z')
        plate(f'outrigger_{n}', [(hx + s * 16.2, 54.6), (hx + s * 17.2, 54.6), (hx + s * 18.6, 48.6), (hx + s * 17.8, 43.2), (hx + s * 15.8, 43.2), (hx + s * 15.4, 48.6)],
              2.0, 6.0, M['dark'], bevel=0.3)
        box(f'skirtfront_{n}', (hx + s * 19.6, 30.0, 4.0), (1.8, 30.4, 5.0), M['dark'], bevel=0.2)
        box(f'skirt_{n}', (hx + s * 19.6, 1.0, 4.0), (2.6, 27.0, 6.0), M['hull'], bevel=0.3)
        for k, y in enumerate((6.4, 14.4)):
            box(f'vents_{n}_{k}', (hx + s * 16.0, y, 9.3), (3.0, 6.6, 0.8), M['dark'], bevel=0.1)
        box(f'side_{n}', (hx + s * 16.0, -5.4, 9.3), (4.0, 9.4, 0.8), M['dark'], bevel=0.1)
        # outer engine with its armour, slim engine between the big ones
        px = hx + s * 14.0
        plate(f'engine_{n}', [(px - 1.8, -26.6), (px + 1.8, -26.6), (px + 3.6, -33.0), (px + 3.6, -52.0), (px - 3.6, -52.0), (px - 3.6, -33.0)], 9.0, 13.0, M['hull'], bevel=0.4)
        box(f'enginepanel_{n}', (px, -47.0, 13.2), (4.0, 7.2, 0.6), M['dark'], bevel=0.1)
        box(f'enginecut_{n}', (px, -42.0, 13.2), (6.4, 0.9, 0.6), M['dark'], bevel=0.0)
        plate(f'armour_{n}', [(hx + s * 16.8, -31.0), (hx + s * 19.4, -32.6), (hx + s * 20.6, -36.0), (hx + s * 20.6, -40.0), (hx + s * 18.6, -45.6), (hx + s * 18.4, -51.0), (hx + s * 16.8, -51.0)],
              2.0, 8.0, M['dark'], bevel=0.3)
        box(f'nozzle_{n}', (px, -55.2, 7.0), (6.4, 6.6, 6.0), M['nozzle'], bevel=0.5)
        box(f'slim_{n}', (hx + s * 7.2, -38.6, 6.0), (5.4, 13.4, 5.0), M['dark'], bevel=0.3)
        box(f'slimnozzle_{n}', (hx + s * 7.2, -49.0, 6.0), (3.6, 7.6, 3.6), M['nozzle'], bevel=0.3)
    sides(side)
    plate('engine_C', [(hx - 3.0, -34.0), (hx + 3.0, -34.0), (hx + 3.8, -37.0), (hx + 3.8, -52.0), (hx - 3.8, -52.0), (hx - 3.8, -37.0)], 5.0, 13.0, M['hull'], bevel=0.4)
    box('enginepanel_C', (hx, -47.0, 13.2), (4.0, 7.2, 0.6), M['dark'], bevel=0.1)
    box('enginecut_C', (hx, -42.0, 13.2), (6.6, 0.9, 0.6), M['dark'], bevel=0.0)
    box('nozzle_C', (hx, -55.2, 7.0), (6.4, 6.6, 6.0), M['nozzle'], bevel=0.5)
    # bridge module outside the left armour
    plate('bridge', [(-20.8, -7.8), (-17.4, -7.8), (-16.0, -14.0), (-15.0, -30.6), (-17.0, -34.0), (-20.6, -34.0), (-21.2, -30.8), (-23.9, -30.4), (-23.9, -20.0), (-21.8, -13.0)],
          4.0, 10.4, M['hull'], bevel=0.4)
    plate('bridgeglass', [(-20.0, -8.8), (-18.0, -8.8), (-17.4, -13.0), (-20.6, -13.0)], 10.4, 11.2, M['glass'], bevel=0.15)
    box('bridgedeck', (-18.9, -21.6, 10.8), (3.2, 13.0, 0.8), M['dark'], bevel=0.15)
    return {'length': 117.0, 'span': 47.8}


def drak_kraken(M):
    """Drake Kraken, 270 m. Capital carrier: slim armoured bow with a pointed tip, a long landing deck with slanted
    ends over the left side, four smaller landing pads in a row on the right with a crane mast in front of them, open
    cargo spine between, and a heavy stern with side hulls, radiator arms and four engines."""
    bx = 2.0    # centre line of the bow; the stern sits on x = 0
    # bow
    plate('bowtip', [(bx, 132.4), (bx + 2.2, 128.0), (bx + 2.2, 124.6), (bx + 3.4, 124.0), (bx + 3.4, 112.0), (bx - 3.4, 112.0), (bx - 3.4, 124.0), (bx - 2.2, 124.6), (bx - 2.2, 128.0)],
          4.0, 14.0, M['hull'], bevel=0.4)
    plate('bowcabin', [(bx - 0.9, 119.8), (bx + 0.9, 119.8), (bx + 2.4, 115.4), (bx + 2.4, 112.0), (bx - 2.4, 112.0), (bx - 2.4, 115.4)], 14.0, 17.0, M['dark'], bevel=0.3)
    plate('bow', [(bx - 3.9, 112.4), (bx + 3.9, 112.4), (bx + 5.2, 108.8), (bx + 5.2, 98.0), (bx + 7.2, 95.6), (bx + 7.2, 86.0), (bx + 9.2, 84.0), (bx + 9.2, 60.0), (bx - 9.6, 60.0),
                  (bx - 9.6, 84.0), (bx - 7.2, 86.0), (bx - 7.2, 95.6), (bx - 5.2, 98.0), (bx - 5.2, 108.8)], 2.0, 16.0, M['hull'], bevel=0.5)
    box('bowspine', (bx, 99.6, 16.6), (4.2, 20.0, 1.6), M['dark'], bevel=0.2)
    box('bowturret', (bx, 88.4, 18.4), (3.4, 6.0, 3.0), M['nozzle'], bevel=0.3)

    def bow_side(s, n):
        plate(f'probe_{n}', [(bx + s * 5.1, 117.8), (bx + s * 6.2, 117.8), (bx + s * 6.8, 115.0), (bx + s * 6.8, 99.6), (bx + s * 5.1, 99.6)], 5.0, 9.0, M['dark'], bevel=0.2)
        plate(f'bowpod_{n}', [(bx + s * 7.0, 97.2), (bx + s * 8.8, 97.2), (bx + s * 12.0, 95.6), (bx + s * 11.6, 86.0), (bx + s * 10.0, 83.6), (bx + s * 7.0, 83.6)], 4.0, 12.0, M['dark'], bevel=0.3)
    sides(bow_side)

    # crane mast in front of the right pads
    box('mast', (16.7, 119.0, 10.0), (2.8, 24.0, 3.0), M['hull'], bevel=0.2)
    plate('masttip', [(15.4, 131.2), (17.6, 133.0), (18.2, 135.0), (18.2, 130.6), (15.4, 130.6)], 9.0, 11.0, M['hull'], bevel=0.05)
    box('mastfoot', (16.9, 93.6, 9.0), (4.8, 28.0, 5.0), M['hull'], bevel=0.3)
    box('mastrail', (16.3, 91.6, 11.8), (2.0, 22.0, 0.8), M['dark'], bevel=0.1)
    for k, y in enumerate((120.0, 110.8)):
        box(f'mastclamp_{k}', (16.8, y, 11.6), (4.0, 3.2, 1.4), M['dark'], bevel=0.2)

    # keel under pads and deck, open cargo spine between them
    plate('keel', [(-39.0, 40.0), (-20.0, 60.0), (12.0, 78.0), (27.2, 78.0), (27.2, -36.0), (-32.0, -36.0), (-32.0, -30.0), (-39.0, -30.0)], 0.0, 10.0, M['dark'], bevel=0.3)
    box('spine', (2.2, 22.0, 12.0), (19.8, 86.0, 4.0), M['hull'], bevel=0.3)
    for k, y in enumerate((68.4, 41.6, 14.8, -11.6)):
        box(f'spineblock_{k}', (6.4, y, 16.0), (11.4, 14.6, 4.0), M['hull'], bevel=0.3)
        box(f'padhinge_{k}', (12.4, y, 14.4), (2.4, 9.0, 1.6), M['nozzle'], bevel=0.1)
    for k, y in enumerate((25.2, -0.6)):
        box(f'tanks_{k}', (3.8, y, 15.0), (6.2, 6.4, 3.0), M['dark'], bevel=0.4)
    box('pipes', (-4.4, 2.0, 15.0), (4.6, 36.0, 1.6), M['nozzle'], bevel=0.2)

    # long landing deck with slanted ends, on its edge the strut that closes the aft corner
    plate('deck', [(-2.2, 87.0), (2.4, 86.4), (7.7, 80.0), (7.7, 40.0), (-7.6, 21.2), (-7.6, -49.0), (-10.6, -53.8), (-32.4, -30.8), (-39.8, -30.8), (-39.8, 46.2)],
          20.0, 25.0, M['hull'], bevel=0.4)
    plate('strut', [(-39.8, -30.0), (-36.4, -30.0), (-13.2, -55.2), (-10.6, -53.0), (-10.6, -58.8), (-14.2, -58.8)], 19.0, 24.0, M['hull'], bevel=0.2)
    plate('pad_fore', [(-20.0, 63.4), (-1.4, 63.4), (0.6, 61.4), (0.6, 34.4), (-1.4, 32.4), (-20.0, 32.4), (-22.0, 34.4), (-22.0, 61.4)], 25.0, 25.8, M['dark'], bevel=0.1)
    plate('pad_aft', [(-33.0, 15.6), (-14.4, 15.6), (-12.4, 13.6), (-12.4, -13.2), (-14.4, -15.2), (-33.0, -15.2), (-35.0, -13.2), (-35.0, 13.6)], 25.0, 25.8, M['dark'], bevel=0.1)
    plate('lift', [(-30.6, -22.2), (-14.4, -22.2), (-12.6, -24.0), (-12.6, -29.8), (-14.4, -31.6), (-23.6, -31.6), (-30.6, -25.2)], 25.0, 25.8, M['dark'], bevel=0.1)
    plate('deckbridge', [(-5.8, 81.6), (2.2, 81.6), (4.6, 78.2), (-2.4, 78.2)], 25.0, 26.4, M['glass'], bevel=0.1)
    # docking arm and fairing that stick out under the deck
    plate('fairing', [(-41.6, 70.8), (-18.2, 80.8), (-10.6, 80.8), (-8.8, 79.4), (-8.8, 64.0), (-41.6, 64.0)], 8.0, 14.0, M['hull'], bevel=0.2)
    for s, n in ((1, 'R'), (-1, 'L')):
        box(f'arm_{n}', (s * 33.0, 66.4, 12.0), (36.0, 8.6, 6.0), M['dark'], bevel=0.3)
        box(f'armhead_{n}', (s * 51.6, 66.0, 11.0), (1.6, 13.4, 5.0), M['nozzle'], bevel=0.3)
        box(f'armclamp_{n}', (s * 47.1, 66.2, 11.0), (2.4, 12.4, 5.0), M['nozzle'], bevel=0.2)
    for k, y in enumerate((36.8, 11.4, -15.0)):
        plate(f'fin_L{k}', [(-39.0, y + 9.6), (-49.4, y + 5.2), (-49.4, y), (-39.0, y)], 12.0, 14.0, M['hull'], bevel=0.1)
    # four landing pads on the right
    for k in range(4):
        d = -26.4 * k
        plate(f'pad_{k}', [(14.6, 79.8 + d), (15.4, 80.6 + d), (26.8, 80.6 + d), (45.2, 72.6 + d), (45.2, 62.4 + d), (41.4, 60.4 + d), (16.8, 60.4 + d), (13.0, 62.8 + d), (13.0, 71.4 + d), (14.6, 72.4 + d)],
              18.0, 23.0, M['hull'], bevel=0.3)
        plate(f'padtop_{k}', [(22.4, 73.8 + d), (39.2, 73.8 + d), (41.4, 71.6 + d), (41.4, 64.2 + d), (39.2, 62.0 + d), (22.4, 62.0 + d), (20.2, 64.2 + d), (20.2, 71.6 + d)], 23.0, 23.8, M['dark'], bevel=0.1)
        if k:
            plate(f'fin_R{k}', [(44.6, 69.4 + d), (49.4, 67.6 + d), (49.4, 63.0 + d), (44.6, 63.0 + d)], 12.0, 14.0, M['hull'], bevel=0.1)

    # stern: superstructure on the centre line
    plate('island', [(-5.6, -16.8), (5.6, -16.8), (6.2, -26.0), (11.6, -28.0), (12.0, -64.0), (8.4, -70.0), (8.4, -83.0), (-8.4, -83.0), (-8.6, -46.0), (-6.4, -44.0)],
          10.0, 29.0, M['hull'], bevel=0.5)
    box('islandtop', (-0.2, -28.6, 29.8), (5.6, 21.0, 2.0), M['dark'], bevel=0.2)
    box('islandside', (9.0, -49.0, 29.6), (4.4, 26.0, 1.6), M['dark'], bevel=0.2)
    box('islanddeck', (-2.8, -53.0, 29.6), (8.6, 13.0, 1.6), M['dark'], bevel=0.2)
    cyl('sternturret', (0.3, -68.6, 31.0), 2.9, 4.0, M['nozzle'], axis='Z')
    box('well', (0.2, -81.4, 29.8), (5.8, 10.0, 2.0), M['dark'], bevel=0.2)
    prism('sternhouse', mirror_x([(0, -83.0), (6.6, -83.0), (6.6, -81.0), (12.8, -81.0), (12.8, -98.0), (11.8, -99.0), (10.2, -117.2), (0, -117.2)]), 8.0, 27.0, M['hull'], bevel=0.5)
    prism('sternroof', mirror_x([(0, -91.8), (6.6, -91.8), (6.6, -112.0), (5.6, -115.4), (0, -115.4)]), 27.0, 28.6, M['dark'], bevel=0.2)
    box('hatch', (0, -90.6, 29.6), (6.2, 7.6, 2.0), M['dark'], bevel=0.2)
    box('nozzle_C', (0, -121.2, 14.0), (11.0, 8.6, 9.0), M['nozzle'], bevel=0.5)

    def side(s, n):
        plate(f'sidehull_{n}', [(s * 6.0, -30.0), (s * 31.8, -30.0), (s * 31.8, -36.0), (s * 30.2, -37.4), (s * 30.2, -45.0), (s * 31.8, -46.0), (s * 31.8, -64.0), (s * 30.8, -72.0), (s * 28.8, -74.0), (s * 28.8, -84.0), (s * 6.0, -84.0)],
              1.0, 11.0, M['dark'], bevel=0.4)
        box(f'shoulder_{n}', (s * 28.4, -33.0, 13.0), (7.0, 6.4, 4.0), M['hull'], bevel=0.3)
        box(f'armour_{n}', (s * 29.0, -58.6, 13.0), (4.6, 26.0, 4.0), M['hull'], bevel=0.3)
        box(f'bay_{n}', (s * 21.4, -56.0, 11.6), (7.6, 37.0, 1.2), M['hull'], bevel=0.2)
        box(f'bayrail_{n}', (s * 23.4, -56.0, 12.6), (2.0, 35.0, 1.0), M['nozzle'], bevel=0.0)
        plate(f'finfore_{n}', [(s * 30.0, -37.6), (s * 39.8, -41.4), (s * 39.8, -42.8), (s * 30.0, -42.4)], 5.0, 7.0, M['hull'], bevel=0.05)
        plate(f'finaft_{n}', [(s * 31.0, -61.6), (s * 44.4, -64.6), (s * 44.4, -66.2), (s * 31.0, -65.6)], 5.0, 7.0, M['hull'], bevel=0.05)
        # radiator arm: two bars, a tie near the end and a short web at the root
        box(f'radfore_{n}', (s * 40.0, -67.8, 6.0), (20.8, 1.6, 2.0), M['hull'], bevel=0.1)
        box(f'radaft_{n}', (s * 40.0, -72.4, 6.0), (20.8, 1.6, 2.0), M['hull'], bevel=0.1)
        box(f'radtie_{n}', (s * 47.4, -70.1, 6.4), (1.4, 7.8, 2.2), M['nozzle'], bevel=0.1)
        plate(f'radweb_{n}', [(s * 30.0, -67.0), (s * 39.4, -67.0), (s * 37.6, -70.0), (s * 39.4, -73.0), (s * 30.0, -73.0)], 5.0, 6.6, M['dark'], bevel=0.05)
        # cross beam with its clamp, then the outer engine
        box(f'beam_{n}', (s * 21.0, -80.0, 13.4), (19.0, 6.6, 3.6), M['hull'], bevel=0.3)
        box(f'beamclamp_{n}', (s * 28.8, -80.0, 14.6), (7.2, 7.4, 5.0), M['nozzle'], bevel=0.3)
        box(f'collar_{n}', (s * 15.2, -86.8, 13.0), (5.4, 12.0, 8.0), M['hull'], bevel=0.3)
        plate(f'neck_{n}', [(s * 14.0, -83.0), (s * 28.4, -83.0), (s * 26.6, -92.6), (s * 14.0, -92.6)], 3.0, 9.0, M['dark'], bevel=0.3)
        plate(f'pod_{n}', [(s * 17.7, -91.8), (s * 24.6, -91.8), (s * 27.2, -94.6), (s * 27.2, -103.0), (s * 26.2, -111.4), (s * 24.8, -113.4), (s * 17.8, -113.4), (s * 17.6, -96.0)],
              2.0, 15.0, M['hull'], bevel=0.6)
        plate(f'podplate_{n}', [(s * 19.6, -102.8), (s * 24.4, -102.8), (s * 24.4, -111.6), (s * 18.8, -111.6), (s * 18.8, -106.0)], 15.0, 16.0, M['dark'], bevel=0.2)
        box(f'podnozzle_{n}', (s * 21.2, -116.8, 8.0), (6.4, 7.0, 6.4), M['nozzle'], bevel=0.5)
        # inner engine block and main engine
        plate(f'engineblock_{n}', [(s * 4.0, -90.0), (s * 18.4, -90.0), (s * 18.4, -119.0), (s * 17.1, -120.4), (s * 17.1, -123.4), (s * 4.0, -123.4)], 1.0, 7.0, M['dark'], bevel=0.4)
        plate(f'main_{n}', [(s * 0.9, -122.6), (s * 14.0, -122.6), (s * 14.8, -127.0), (s * 14.4, -131.6), (s * 0.8, -131.6), (s * 0.6, -127.0)], 2.0, 14.0, M['hull'], bevel=0.8)
        box(f'mainnozzle_{n}', (s * 7.7, -133.2, 8.0), (11.2, 3.6, 9.0), M['nozzle'], bevel=0.5)
    sides(side)
    return {'length': 270.0, 'span': 105.0}


def drak_cutter(M):
    """Drake Cutter, 20 m. Drop-shaped hull with a blunt nose, two hatches on the back, a tapering ramp tail with two
    canted fins, and a big engine pod on a short arm on each side."""
    prism('hull', mirror_x([(0, 9.5), (1.3, 9.5), (1.7, 8.6), (2.05, 7.2), (2.35, 5.2), (2.95, 3.8), (3.4, 2.2), (3.65, 1.0), (3.65, -1.0), (3.2, -2.0), (3.2, -3.6), (2.85, -5.0), (2.6, -6.6), (2.1, -8.0),
                             (1.5, -9.2), (1.1, -9.5), (0, -9.5)]), 0.5, 3.0, M['hull'], bevel=0.15)
    prism('back', mirror_x([(0, 7.4), (0.7, 7.4), (1.1, 5.6), (1.7, 3.0), (2.1, 1.4), (2.1, -2.5), (1.5, -3.5), (1.15, -8.9), (0, -8.9)]), 3.0, 3.8, M['hull'], bevel=0.1)
    prism('canopy', mirror_x([(0, 8.7), (0.7, 8.7), (0.8, 8.0), (0, 8.0)]), 3.0, 3.5, M['glass'], bevel=0.05)
    prism('nosebar', mirror_x([(0, 9.75), (0.6, 9.7), (0.7, 9.2), (0, 9.2)]), 3.0, 3.3, M['dark'], bevel=0.03)
    box('ridge', (0, 5.0, 4.0), (0.75, 4.6, 0.5), M['dark'], bevel=0.05)
    prism('hatch1', mirror_x([(0, 2.2), (0.6, 2.2), (1.05, 1.7), (1.05, 0.5), (0.6, 0.0), (0, 0.0)]), 3.8, 4.3, M['dark'], bevel=0.05)
    prism('hatch2', mirror_x([(0, -0.4), (0.85, -0.4), (0.85, -2.1), (0.5, -2.5), (0, -2.5)]), 3.8, 4.3, M['dark'], bevel=0.05)
    prism('reardeck', mirror_x([(0, -3.6), (1.2, -3.6), (0.95, -7.0), (0, -7.0)]), 3.8, 4.1, M['nozzle'], bevel=0.05)
    prism('fan', mirror_x([(0, -4.0), (0.5, -4.0), (0.6, -6.8), (0, -6.8)]), 4.1, 4.5, M['hull'], bevel=0.05)
    prism('ramp', mirror_x([(0, -7.4), (0.85, -7.4), (0.65, -9.4), (0, -9.4)]), 3.8, 4.1, M['dark'], bevel=0.05)

    def side(s, n):
        box(f'antenna_{n}', (s * 0.5, 9.8, 3.1), (0.12, 0.5, 0.12), M['nozzle'], bevel=0.0)
        box(f'pipe_{n}', (s * 1.4, 0.9, 4.0), (0.22, 3.0, 0.4), M['nozzle'], bevel=0.03)
        plate(f'window_{n}', [(s * 0.5, 5.0), (s * 1.1, 5.0), (s * 1.6, 3.2), (s * 0.5, 3.2)], 3.8, 4.1, M['glass'], bevel=0.03)
        plate(f'cheek_{n}', [(s * 2.0, 5.5), (s * 2.8, 5.5), (s * 2.95, 4.4), (s * 2.7, 4.3), (s * 2.9, 3.6), (s * 2.3, 3.6)], 1.0, 3.3, M['dark'], bevel=0.05)
        box(f'arm_{n}', (s * 3.9, 0.6, 2.0), (1.0, 0.8, 0.8), M['nozzle'], bevel=0.05)
        plate(f'pod_{n}', [(s * 5.0, 3.0), (s * 6.25, 3.0), (s * 6.25, 0.1), (s * 6.0, -1.5), (s * 5.3, -1.5), (s * 4.5, 0.0), (s * 4.0, 0.0), (s * 4.0, 1.4), (s * 4.5, 2.6)], 0.8, 3.4, M['hull'], bevel=0.1)
        plate(f'podlip_{n}', [(s * 5.1, 3.45), (s * 6.25, 3.45), (s * 6.25, 3.0), (s * 5.0, 3.0)], 1.0, 3.1, M['nozzle'], bevel=0.03)
        plate(f'podpanel_{n}', [(s * 5.3, 2.4), (s * 6.0, 2.4), (s * 6.0, 0.4), (s * 4.7, 0.4), (s * 4.7, 1.6)], 3.4, 3.7, M['dark'], bevel=0.05)
        plate(f'podnozzle_{n}', [(s * 3.95, 0.0), (s * 5.4, 0.0), (s * 5.4, -1.5), (s * 4.3, -1.6), (s * 3.95, -0.9)], 1.0, 2.9, M['nozzle'], bevel=0.05)
        box(f'jet_{n}', (s * 3.62, -2.6, 1.6), (0.66, 1.6, 1.2), M['dark'], bevel=0.05)
        box(f'jetnozzle_{n}', (s * 3.5, -3.9, 1.6), (0.85, 0.9, 1.0), M['nozzle'], bevel=0.05)
        plate(f'tailfin_{n}', [(s * 1.9, -7.9), (s * 2.3, -7.9), (s * 3.5, -9.4), (s * 3.2, -10.0), (s * 1.9, -9.0)], 3.0, 3.5, M['hull'], bevel=0.05)
        plate(f'fintip_{n}', [(s * 3.05, -9.1), (s * 3.5, -9.4), (s * 3.2, -10.0), (s * 2.75, -9.65)], 3.5, 3.7, M['dark'], bevel=0.03)
    sides(side)
    return {'length': 20.0, 'span': 12.6}


def drak_mule(M):
    """Drake Mule, 4.2 m ground vehicle. Six wheels, sloped bonnet, roll cage around the driver in the middle and a
    ribbed cargo bed behind."""
    prism('frame', mirror_x([(0, 1.95), (0.55, 1.95), (0.75, 1.4), (1.05, 1.0), (1.05, -1.95), (0, -1.95)]), 0.4, 1.0, M['dark'], bevel=0.04)
    prism('bonnet', mirror_x([(0, 1.95), (0.42, 1.95), (0.62, 1.6), (0.68, 0.85), (0, 0.85)]), 1.0, 1.4, M['hull'], bevel=0.05)
    box('cabin', (0, 0.28, 1.3), (1.5, 1.14, 0.7), M['hull'], bevel=0.05)
    box('seatwell', (0, 0.42, 1.7), (0.5, 0.56, 0.16), M['nozzle'], bevel=0.02)
    plate('rollcage', [(-0.62, 0.68), (-0.42, 0.68), (-0.42, 0.04), (0.42, 0.04), (0.42, 0.68), (0.62, 0.68), (0.62, -0.18), (-0.62, -0.18)], 1.9, 2.1, M['dark'], bevel=0.02)
    box('bed', (0, -1.12, 1.1), (1.76, 1.5, 0.4), M['hull'], bevel=0.04)
    for k, y in enumerate((-0.68, -1.12, -1.56)):
        box(f'bedrib_{k}', (0, y, 1.35), (1.3, 0.22, 0.14), M['dark'], bevel=0.02)
    box('hitch', (0, -2.0, 0.7), (1.1, 0.2, 0.3), M['nozzle'], bevel=0.02)

    def side(s, n):
        box(f'guard_{n}', (s * 0.66, 1.95, 0.8), (0.2, 0.3, 0.4), M['nozzle'], bevel=0.02)
        plate(f'fender_{n}', [(s * 0.72, 1.7), (s * 1.1, 1.8), (s * 1.24, 1.5), (s * 1.24, 0.9), (s * 0.76, 0.86)], 1.0, 1.24, M['hull'], bevel=0.03)
        box(f'rail_{n}', (s * 1.0, -1.16, 1.3), (0.2, 1.5, 0.3), M['dark'], bevel=0.02)
        for k, y in enumerate((1.3, 0.04, -1.31)):
            box(f'wheel_{n}{k}', (s * 1.27, y, 0.55), (0.46, 1.2, 1.0), M['nozzle'], bevel=0.12)
            box(f'hub_{n}{k}', (s * 1.3, y, 1.07), (0.22, 0.8, 0.1), M['dark'], bevel=0.02)
    sides(side)
    return {'length': 4.2, 'span': 3.0}


def drak_dragonfly(M):
    """Drake Dragonfly, 6 m open bike. Two long prongs in front, a narrow body with two seats back to back, foot rests,
    and a cross block with two short thruster prongs at the rear."""
    prism('body', mirror_x([(0, 1.65), (0.23, 1.65), (0.24, 0.4), (0.18, 0.0), (0.18, -1.7), (0, -1.7)]), 0.5, 1.1, M['hull'], bevel=0.04)
    prism('tank', mirror_x([(0, 1.4), (0.12, 1.4), (0.15, 0.3), (0, 0.3)]), 1.1, 1.3, M['dark'], bevel=0.03)
    prism('dash', mirror_x([(0, 0.1), (0.26, 0.05), (0.26, -0.12), (0, -0.12)]), 1.1, 1.45, M['nozzle'], bevel=0.02)
    prism('seat1', mirror_x([(0, -0.18), (0.2, -0.18), (0.26, -0.5), (0.16, -0.72), (0, -0.72)]), 1.1, 1.3, M['dark'], bevel=0.03)
    prism('seat2', mirror_x([(0, -0.8), (0.16, -0.8), (0.32, -0.98), (0.3, -1.3), (0.2, -1.5), (0, -1.5)]), 1.1, 1.3, M['dark'], bevel=0.03)
    prism('rear', mirror_x([(0, -1.6), (0.88, -1.6), (0.9, -2.2), (0.42, -2.3), (0.2, -2.38), (0, -2.38)]), 0.4, 1.2, M['hull'], bevel=0.05)
    prism('rearcore', mirror_x([(0, -1.72), (0.26, -1.72), (0.3, -2.12), (0.12, -2.38), (0, -2.38)]), 1.2, 1.4, M['dark'], bevel=0.03)

    def side(s, n):
        plate(f'yoke_{n}', [(s * 0.15, 1.5), (s * 0.35, 1.7), (s * 0.8, 1.7), (s * 0.84, 0.75), (s * 0.5, 0.45), (s * 0.15, 0.7)], 0.4, 0.95, M['dark'], bevel=0.03)
        plate(f'prong_{n}', [(s * 0.3, 3.0), (s * 0.55, 3.0), (s * 0.64, 2.8), (s * 0.64, 0.9), (s * 0.5, 0.7), (s * 0.21, 0.9), (s * 0.21, 2.7)], 0.6, 1.2, M['hull'], bevel=0.03)
        plate(f'prongcap_{n}', [(s * 0.34, 1.9), (s * 0.55, 1.9), (s * 0.55, 1.05), (s * 0.34, 1.05)], 1.2, 1.35, M['dark'], bevel=0.02)
        box(f'rail_{n}', (s * 0.77, 2.1, 0.8), (0.12, 1.75, 0.3), M['nozzle'], bevel=0.02)
        box(f'railtie_{n}', (s * 0.7, 2.45, 0.7), (0.2, 0.12, 0.2), M['nozzle'], bevel=0.0)
        box(f'peg_{n}', (s * 0.36, -0.2, 0.7), (0.4, 0.12, 0.12), M['nozzle'], bevel=0.0)
        plate(f'thruster_{n}', [(s * 0.44, -1.7), (s * 0.84, -1.7), (s * 0.91, -2.0), (s * 0.91, -2.75), (s * 0.84, -2.85), (s * 0.44, -2.85), (s * 0.38, -2.5)], 1.2, 1.5, M['hull'], bevel=0.04)
        box(f'thrustercut_{n}', (s * 0.65, -2.25, 1.55), (0.26, 0.5, 0.12), M['dark'], bevel=0.02)
        box(f'nozzle_{n}', (s * 0.65, -2.88, 0.9), (0.4, 0.24, 0.5), M['nozzle'], bevel=0.02)
    sides(side)
    return {'length': 6.0, 'span': 1.85}


def bar(name, p, q, width, z0, z1, m):
    """Straight square bar seen from above, from point p to point q (pipes, frames, barrels)."""
    (ax, ay), (bx, by) = p, q
    length = math.hypot(bx - ax, by - ay)
    return box(name, ((ax + bx) / 2, (ay + by) / 2, (z0 + z1) / 2), (width, length + width * 0.7, z1 - z0), m, bevel=0.0,
               rot=(0, 0, math.degrees(math.atan2(-(bx - ax), by - ay))))


def glsn_shiv(M):
    """Grey's Market Shiv, 36 m on the chart. Built from other ships' parts: a cockpit nose and a long spine in a body that
    widens towards the rear, salvaged stub wings with pipes, frames and guns at the front, a drum-shaped engine
    behind each, a turret between two gun boxes, and swept rear wings with a heavy pod on each tip."""
    prism('nose', mirror_x([(0, 18), (0.6, 18), (1.1, 17), (1.6, 15.7), (1.8, 13.9), (1.9, 12.9), (1.9, 10), (0, 10)]), 1.6, 4.0, M['hull'], bevel=0.1)
    prism('canopy', mirror_x([(0, 17.3), (0.7, 17.3), (0.9, 13.9), (0.7, 13.5), (0, 13.5)]), 4.0, 4.8, M['glass'], bevel=0.1)
    prism('hatch', mirror_x([(0, 12.9), (0.9, 12.9), (1.1, 10.3), (0, 10.3)]), 4.0, 4.4, M['dark'], bevel=0.1)
    prism('neck', mirror_x([(0, 10), (1.7, 10), (1.7, 5.9), (0, 5.9)]), 2.8, 4.2, M['hull'], bevel=0.1)
    prism('body', mirror_x([(0, 12.2), (1.9, 12.2), (3.1, 9.4), (4.2, 6.5), (5.1, 3.8), (5.1, 2.1), (4.6, -0.2), (4.6, -1.6), (5.3, -4), (6.1, -6.5), (5.6, -7.9), (5.6, -12.8), (0, -12.8)]), 0.0, 2.8, M['hull'], bevel=0.1)
    prism('turretbase', mirror_x([(0, 5.9), (2, 5.9), (2.8, 5.2), (2.8, 2.3), (0, 2.3)]), 2.8, 3.8, M['hull'], bevel=0.1)
    prism('turret', mirror_x([(0, 5.5), (0.5, 5.5), (0.9, 4.7), (0.9, 3.3), (0.5, 2.6), (0, 2.6)]), 3.8, 5.4, M['dark'], bevel=0.1)
    prism('spine', mirror_x([(0, 2.3), (1.7, 2.3), (1.7, -0.6), (1.6, -2.6), (1.6, -5.9), (1.4, -6.5), (1.4, -12.8), (1.5, -15.6), (1.4, -17), (0.8, -17.4), (0.6, -18), (0, -18)]), 2.8, 4.6, M['hull'], bevel=0.1)
    prism('spinepanel', mirror_x([(0, -0.6), (1.7, -0.6), (1.6, -2.5), (0, -2.5)]), 4.6, 4.9, M['dark'], bevel=0.1)
    prism('fin', mirror_x([(0, -6.7), (0.5, -6.8), (0.7, -8.1), (0.7, -11.6), (0.8, -14), (0.6, -16.4), (0, -16.4)]), 4.6, 5.8, M['hull'], bevel=0.1)
    box('rail', (0, 8.9, 4.8), (4.1, 0.25, 0.3), M['nozzle'], bevel=0.0)
    box('lamps', (0, 8.1, 4.8), (3.7, 0.45, 0.3), M['nozzle'], bevel=0.0)

    def side(s, n):
        plate(f'window_{n}', [(s * 1, 15.9), (s * 1.6, 15.5), (s * 1.8, 13.8), (s * 1.5, 12.5), (s * 1, 13.6)], 3.2, 4.3, M['glass'], bevel=0.05)
        plate(f'gunbox_{n}', [(s * 1.3, 5.9), (s * 2.3, 6.1), (s * 2.4, 2.9), (s * 1.3, 2.7)], 3.8, 4.8, M['nozzle'], bevel=0.05)
        bar(f'turretgun_{n}', (s * 1.5, 6.8), (s * 1.5, 5.7), 0.35, 4.0, 4.4, M['nozzle'])
        bar(f'turretgun2_{n}', (s * 2, 6.8), (s * 2, 5.7), 0.35, 4.0, 4.45, M['nozzle'])
        plate(f'deck_{n}', [(s * 1.7, 1.7), (s * 2.5, 2.2), (s * 5.3, -7.6), (s * 4.7, -7.5), (s * 1.6, -5.8)], 2.8, 3.3, M['dark'], bevel=0.05)
        plate(f'shoulder_{n}', [(s * 1.3, -5.8), (s * 4.8, -7.5), (s * 5.6, -7.6), (s * 5.6, -12.6), (s * 3.4, -13.3), (s * 1.3, -12.8)], 2.8, 4.0, M['hull'], bevel=0.05)
        plate(f'cover_{n}', [(s * 1.7, -8.3), (s * 2.2, -7.8), (s * 4.8, -8.1), (s * 5.1, -12.4), (s * 2, -12.4), (s * 1.6, -11.7)], 4.0, 4.4, M['dark'], bevel=0.05)
        plate(f'block_{n}', [(s * 3, -13.2), (s * 5.5, -13.2), (s * 5.5, -15), (s * 2.9, -15)], 0.4, 3.4, M['hull'], bevel=0.05)
        plate(f'gap_{n}', [(s * 1.4, -13.2), (s * 3, -13.2), (s * 3, -14.4), (s * 1.7, -15.3)], 0.4, 2.4, M['dark'], bevel=0.05)
        plate(f'stub_{n}', [(s * 1.8, 14), (s * 3.4, 13.1), (s * 5.1, 11.9), (s * 6.6, 11.6), (s * 6.7, 7.4), (s * 3.7, 7.4), (s * 2, 12.1)], 0.6, 1.8, M['hull'], bevel=0.05)
        plate(f'intake_{n}', [(s * 2.2, 13.4), (s * 3.4, 12.9), (s * 5.1, 11.8), (s * 4.8, 11.4), (s * 2.4, 12.5)], 1.8, 2.2, M['glass'], bevel=0.05)
        bar(f'frame1_{n}', (s * 5.3, 11.4), (s * 6.1, 12.7), 0.35, 1.8, 2.4, M['nozzle'])
        bar(f'frame2_{n}', (s * 6.1, 12.7), (s * 7, 12.1), 0.35, 1.8, 2.45, M['nozzle'])
        bar(f'frame3_{n}', (s * 7, 12.1), (s * 6.8, 10.7), 0.35, 1.8, 2.5, M['nozzle'])
        bar(f'frame4_{n}', (s * 6.8, 10.7), (s * 5.3, 11.4), 0.35, 1.8, 2.55, M['nozzle'])
        plate(f'gun_{n}', [(s * 3.1, 8.8), (s * 3.7, 8.8), (s * 3.8, 7.6), (s * 3.7, 6.3), (s * 3.2, 6.3)], 2.8, 3.8, M['nozzle'], bevel=0.05)
        bar(f'barrel_{n}', (s * 3.4, 10.6), (s * 3.4, 8.7), 0.4, 3.0, 3.5, M['nozzle'])
        bar(f'pipe1_{n}', (s * 3.8, 8.5), (s * 5.3, 8.9), 0.55, 2.2, 2.9, M['hull'])
        bar(f'pipe2_{n}', (s * 5.3, 8.9), (s * 6.5, 8.7), 0.55, 2.2, 2.95, M['hull'])
        bar(f'pipe3_{n}', (s * 6.5, 8.7), (s * 6.8, 7.4), 0.55, 2.2, 3, M['hull'])
        plate(f'podbody_{n}', [(s * 4.2, 7.4), (s * 6.5, 7.4), (s * 6.7, 5.9), (s * 6.6, 3.1), (s * 4.9, 3.1), (s * 5.1, 3.8)], 0.4, 2.4, M['dark'], bevel=0.05)
        bar(f'line1_{n}', (s * 5, 5), (s * 6.2, 5), 0.45, 2.4, 2.9, M['hull'])
        bar(f'line2_{n}', (s * 6.2, 5), (s * 6.4, 3.1), 0.45, 2.4, 2.95, M['hull'])
        plate(f'engine_{n}', [(s * 5.2, 3), (s * 5.9, 3.4), (s * 6.8, 3.1), (s * 7, 1.7), (s * 7.1, -1.4), (s * 6.7, -1.8), (s * 5.4, -1.8), (s * 4.6, -1.4), (s * 4.6, -0.1), (s * 5.1, 1.7)], 0.2, 3.2, M['hull'], bevel=0.05)
        plate(f'band_{n}', [(s * 5, 1.4), (s * 7, 1.4), (s * 7, 0.9), (s * 4.9, 0.9)], 3.2, 3.5, M['dark'], bevel=0.05)
        plate(f'band2_{n}', [(s * 4.6, -0.6), (s * 7.1, -0.6), (s * 7.1, -1.4), (s * 4.6, -1.4)], 3.2, 3.5, M['dark'], bevel=0.05)
        plate(f'nozzle_{n}', [(s * 5.5, -1.8), (s * 6.7, -1.8), (s * 6.6, -2.2), (s * 5.6, -2.2)], 0.6, 2.6, M['nozzle'], bevel=0.05)
        plate(f'wing_{n}', [(s * 5.5, -6.3), (s * 6.1, -6.5), (s * 7, -7.5), (s * 9.6, -9.7), (s * 10.6, -9.8), (s * 10.6, -13.2), (s * 9.9, -13.3), (s * 5.5, -12.2)], 1.0, 1.8, M['hull'], bevel=0.05)
        plate(f'strip_{n}', [(s * 5.6, -9.4), (s * 10.5, -10.3), (s * 10.5, -12), (s * 5.6, -10.8)], 1.8, 2.1, M['dark'], bevel=0.05)
        plate(f'pod_{n}', [(s * 10.6, -8), (s * 13.1, -8), (s * 13.1, -9.1), (s * 13.3, -10.3), (s * 13.2, -12.8), (s * 12.9, -15.2), (s * 12.4, -15.6), (s * 11.3, -15.6), (s * 10.9, -15.2), (s * 10.5, -12.8), (s * 10.5, -10.3)], 0.4, 3.0, M['hull'], bevel=0.05)
        plate(f'podnose_{n}', [(s * 11.4, -7.7), (s * 12.3, -7.7), (s * 12.3, -10.1), (s * 11.4, -10.1)], 3.0, 3.8, M['dark'], bevel=0.05)
        plate(f'podtop_{n}', [(s * 11.1, -9), (s * 11.4, -9), (s * 11.4, -10.1), (s * 12.3, -10.1), (s * 12.3, -9), (s * 12.6, -9), (s * 12.6, -12.2), (s * 11.1, -12.2)], 3.0, 3.6, M['dark'], bevel=0.05)
        plate(f'podvent_{n}', [(s * 11.6, -13.9), (s * 12.2, -13.9), (s * 12.3, -15), (s * 11.5, -15)], 3.0, 3.4, M['glass'], bevel=0.05)
        bar(f'grip1_{n}', (s * 13.2, -12.5), (s * 13.8, -12.6), 0.4, 1.0, 1.8, M['nozzle'])
        bar(f'grip2_{n}', (s * 13.8, -12.6), (s * 13.9, -14.3), 0.4, 1.0, 1.85, M['nozzle'])
        bar(f'grip3_{n}', (s * 13.9, -14.3), (s * 13.5, -15.2), 0.6, 1.0, 1.9, M['nozzle'])
        bar(f'grip4_{n}', (s * 13.5, -15.2), (s * 13, -14.9), 0.4, 1.0, 1.95, M['nozzle'])
        bar(f'grip5_{n}', (s * 10.5, -13.4), (s * 9.9, -13.5), 0.4, 1.9, 2.4, M['nozzle'])
        bar(f'grip6_{n}', (s * 9.9, -13.5), (s * 9.8, -14.3), 0.4, 1.9, 2.45, M['nozzle'])
        bar(f'grip7_{n}', (s * 9.8, -14.3), (s * 10.2, -15.2), 0.6, 1.9, 2.5, M['nozzle'])
        bar(f'grip8_{n}', (s * 10.2, -15.2), (s * 10.8, -14.9), 0.4, 1.9, 2.55, M['nozzle'])
    sides(side)
    return {'length': 36.0, 'span': 28.0}
def glsn_basher(M):
    """Grey's Market Basher, 13.7 m. A long flat neck with two lances of unequal length at its blunt nose, the cockpit far
    back between two booms, short wing arms with a heavy engine pod on each tip. Lopsided: the left wing has
    a bite torn out of its rear edge, the right one carries a fin more."""
    prism('nose', mirror_x([(0, 4.1), (0.21, 3.94), (0.99, 3.76), (0.99, 3.39), (0.8, 3.12), (0.8, 1.22), (1.07, 0.86), (1.07, -1.03), (0, -1.03)]), 0.5, 1.4, M['hull'], bevel=0.03)
    prism('noseslot', mirror_x([(0, 3.71), (0.21, 3.68), (0.31, 3.47), (0.31, 2.94), (0.17, 2.78), (0, 2.78)]), 1.4, 1.6, M['dark'], bevel=0.03)
    cyl('eye', (0, 3.47, 1.65), 0.2, 0.2, M['nozzle'], axis='Z')
    bar('spike', (0, 4.73), (0, 4.04), 0.12, 0.8, 1.0, M['nozzle'])
    prism('chin', mirror_x([(0, -0.88), (1.14, -0.92), (2.29, -2.25), (2.29, -3.47), (1.72, -5), (1.45, -5.76), (1.03, -5.79), (0, -5.79)]), 0.4, 1.3, M['hull'], bevel=0.03)
    prism('channel', mirror_x([(0, 0.21), (0.18, 0), (0.44, -0.33), (0.47, -1.11), (0.5, -1.79), (0.79, -3.78), (0.79, -5.3), (0, -5.3)]), 1.4, 1.7, M['dark'], bevel=0.03)
    prism('cockpit', mirror_x([(0, -2.25), (0.29, -2.33), (0.47, -2.94), (0.66, -4), (0.66, -4.94), (0, -4.94)]), 1.7, 2.2, M['glass'], bevel=0.03)
    prism('tail', mirror_x([(0, -5.3), (0.59, -5.3), (0.53, -6.22), (0.43, -6.85), (0, -6.85)]), 0.6, 1.9, M['hull'], bevel=0.03)
    prism('tailgrid', mirror_x([(0, -5.68), (0.34, -5.68), (0.34, -6.45), (0, -6.45)]), 1.9, 2.0, M['dark'], bevel=0.03)
    bar('spine', (0, 0.15), (0, -5.76), 0.1, 2.2, 2.35, M['nozzle'])
    bar('lance_L', (-0.81, 6.52), (-0.81, 3.88), 0.09, 0.8, 1.0, M['nozzle'])
    plate('lancehead_L', [(-0.81, 6.85), (-0.67, 6.2), (-0.81, 6.31), (-0.95, 6.2)], 0.8, 1.05, M['nozzle'], bevel=0.03)
    bar('lance_R', (0.82, 5.79), (0.82, 3.88), 0.08, 0.8, 1.0, M['nozzle'])
    bar('lancegrip_R', (0.82, 5.51), (0.82, 5.01), 0.13, 0.8, 1.05, M['nozzle'])
    plate('wing_R', [(2.26, -2.25), (2.46, -2.08), (3.28, -1.84), (3.81, -2.42), (3.59, -3.1), (2.29, -4.46), (2.04, -4.92), (1.43, -5.51), (1.43, -3.47)], 0.7, 1.2, M['hull'], bevel=0.03)
    plate('wing_L', [(-2.26, -2.25), (-2.46, -2.08), (-3.28, -1.84), (-3.81, -2.42), (-3.66, -2.91), (-2.64, -4.05), (-2.38, -3.9), (-2.32, -3.64), (-2.06, -3.62), (-1.83, -4.23), (-1.89, -4.74), (-1.43, -5.68), (-1.43, -3.47)], 0.7, 1.2, M['hull'], bevel=0.03)
    plate('flap_R', [(2.29, -3.47), (3.36, -2.71), (3.59, -3.1), (2.29, -4.46)], 1.2, 1.35, M['dark'], bevel=0.03)
    plate('flap_L', [(-2.49, -3.32), (-3.36, -2.63), (-3.66, -2.91), (-2.64, -4.05)], 1.2, 1.35, M['dark'], bevel=0.03)
    plate('fin_L', [(-1.88, -4.71), (-1.73, -5), (-1.73, -6.31), (-1.88, -6.19)], 1.2, 1.5, M['nozzle'], bevel=0.03)
    plate('fin_R1', [(1.89, -4.16), (1.74, -4.26), (1.74, -6.31), (1.89, -6.17)], 1.2, 1.5, M['nozzle'], bevel=0.03)
    plate('fin_R2', [(2.29, -3.82), (2.14, -3.94), (2.14, -5.44), (2.29, -5.32)], 1.2, 1.5, M['nozzle'], bevel=0.03)

    def side(s, n):
        plate(f'deck_{n}', [(s * 0.07, 2.69), (s * 0.64, 2.69), (s * 0.69, 1.21), (s * 0.96, 0.83), (s * 0.96, -0.5), (s * 0.47, -0.13), (s * 0.07, 0.31)], 1.4, 1.5, M['dark'], bevel=0.02)
        plate(f'strip_{n}', [(s * 0.8, 3.09), (s * 0.95, 3.05), (s * 0.99, 1.73), (s * 0.8, 1.73)], 0.7, 1.1, M['dark'], bevel=0.02)
        plate(f'strapbox_{n}', [(s * 0.79, 1.73), (s * 1.05, 1.73), (s * 1.05, 1.24), (s * 0.79, 1.24)], 0.7, 1.3, M['dark'], bevel=0.02)
        plate(f'rack_{n}', [(s * 1.07, 0.72), (s * 1.31, 0.72), (s * 1.31, -0.82), (s * 1.07, -0.82)], 0.6, 1.2, M['dark'], bevel=0.02)
        bar(f'rackgun_{n}', (s * 1.42, 0.83), (s * 1.42, -0.92), 0.14, 0.7, 1.0, M['nozzle'])
        plate(f'shoulder_{n}', [(s * 0.58, -0.97), (s * 1.08, -0.97), (s * 1.21, -1.26), (s * 1.17, -1.87), (s * 0.9, -2.71), (s * 0.76, -2.63), (s * 0.64, -1.79)], 1.3, 1.9, M['hull'], bevel=0.02)
        plate(f'boom_{n}', [(s * 1.22, -1.64), (s * 1.37, -1.64), (s * 1.42, -2.86), (s * 1.4, -3.62), (s * 1.36, -5.68), (s * 1.24, -5.68), (s * 1.17, -3.62), (s * 1.16, -2.86)], 1.3, 1.8, M['hull'], bevel=0.02)
        plate(f'knuckle_{n}', [(s * 1.11, -2.92), (s * 1.53, -2.92), (s * 1.53, -3.49), (s * 1.11, -3.49)], 1.8, 2.1, M['dark'], bevel=0.02)
        plate(f'cowl_{n}', [(s * 0.79, -3.94), (s * 1.1, -3.94), (s * 1.14, -4.69), (s * 1.24, -5.3), (s * 1.24, -5.68), (s * 0.79, -5.68)], 1.3, 2.0, M['dark'], bevel=0.02)
        plate(f'rearbox_{n}', [(s * 0.58, -5.68), (s * 1.02, -5.68), (s * 1.02, -6.61), (s * 0.61, -6.67)], 0.5, 1.5, M['hull'], bevel=0.02)
        bar(f'winggun_{n}', (s * 3.11, -1.12), (s * 3.11, -2.02), 0.17, 0.7, 1.0, M['nozzle'])
        plate(f'hinge_{n}', [(s * 3.3, -1.69), (s * 3.6, -1.69), (s * 3.6, -2.46), (s * 3.4, -2.52), (s * 3.26, -2.42)], 1.0, 1.5, M['dark'], bevel=0.02)
        plate(f'arm_{n}', [(s * 3.55, -1.33), (s * 3.87, -1.33), (s * 3.87, -2.94), (s * 3.59, -2.63)], 0.6, 1.2, M['dark'], bevel=0.02)
        plate(f'pod_{n}', [(s * 4.09, -0.85), (s * 4.9, -0.85), (s * 5.13, -1.18), (s * 5.13, -2.63), (s * 5, -4), (s * 4.06, -4), (s * 3.91, -2.63), (s * 3.85, -2.17), (s * 3.85, -1.18)], 0.4, 1.8, M['hull'], bevel=0.02)
        plate(f'podhatch_{n}', [(s * 4.3, -1.18), (s * 4.65, -1.18), (s * 4.65, -2.07), (s * 4.3, -2.07)], 1.8, 2.0, M['dark'], bevel=0.02)
        plate(f'podband_{n}', [(s * 3.91, -2.19), (s * 5.11, -2.19), (s * 5.06, -2.71), (s * 3.94, -2.71)], 1.8, 1.95, M['dark'], bevel=0.02)
        plate(f'podvent_{n}', [(s * 4.04, -3.01), (s * 4.96, -3.01), (s * 4.91, -3.78), (s * 4.09, -3.78)], 1.8, 1.95, M['dark'], bevel=0.02)
        plate(f'podbox_{n}', [(s * 5.13, -1.38), (s * 5.42, -1.38), (s * 5.42, -3.09), (s * 5.29, -3.17), (s * 5.13, -3.1)], 0.7, 1.4, M['hull'], bevel=0.02)
        bar(f'hook1_{n}', (s * 5.39, -1.67), (s * 5.6, -1.69), 0.1, 1.0, 1.3, M['nozzle'])
        bar(f'hook2_{n}', (s * 5.6, -1.69), (s * 5.64, -2.91), 0.12, 1.0, 1.35, M['nozzle'])
        bar(f'mast1_{n}', (s * 4.12, -0.22), (s * 4.12, -0.88), 0.07, 1.0, 1.1, M['nozzle'])
        bar(f'mast2_{n}', (s * 4.87, -0.3), (s * 4.87, -0.88), 0.07, 1.0, 1.1, M['nozzle'])
        plate(f'podring_{n}', [(s * 3.97, -4), (s * 5.02, -4), (s * 5, -4.23), (s * 3.98, -4.23)], 0.7, 1.5, M['nozzle'], bevel=0.02)
        bar(f'petal1_{n}', (s * 4.09, -4.28), (s * 4.09, -4.68), 0.17, 0.8, 1.3, M['nozzle'])
        bar(f'petal2_{n}', (s * 4.36, -4.28), (s * 4.36, -4.68), 0.17, 0.8, 1.3, M['nozzle'])
        bar(f'petal3_{n}', (s * 4.62, -4.28), (s * 4.62, -4.68), 0.17, 0.8, 1.3, M['nozzle'])
        bar(f'petal4_{n}', (s * 4.89, -4.28), (s * 4.89, -4.68), 0.17, 0.8, 1.3, M['nozzle'])
    sides(side)
    return {'length': 13.7, 'span': 11.3}


def orig_m80(M):
    """Origin M80, 32 m. Long needle nose that flows into broad shoulders, slim canopy, an air intake on each side of
    the back, which runs out as a rounded tongue, dark swept wings with a rail on each tip, two long engine nacelles
    and two canted tail fins that stick out behind the wings."""
    prism('hull', mirror_x([(0, 16.0), (0.35, 15.4), (0.8, 14.2), (1.15, 12.8), (1.4, 10.8), (1.6, 9.6), (2.1, 8.0), (3.9, 6.0),
                            (4.6, 3.6), (5.2, 0.0), (5.3, -1.6), (5.9, -4.0), (6.7, -6.9), (3.6, -2.9), (3.6, 0.5), (3.1, 0.8), (2.1, -1.6), (1.8, -3.6),
                            (1.5, -5.6), (1.0, -6.5), (0.4, -6.8), (0, -6.8)]), 0.8, 2.8, M['hull'], bevel=0.15)
    prism('nosecone', mirror_x([(0, 15.2), (0.4, 14.0), (0.6, 12.9), (0.3, 13.1), (0, 13.2)]), 2.8, 3.1, M['dark'], bevel=0.05)
    prism('frame', mirror_x([(0, 12.5), (0.35, 12.0), (0.7, 10.8), (0.95, 9.0), (0.95, 6.4), (0.8, 4.4), (0.4, 2.3), (0, 1.7)]),
          2.8, 3.4, M['dark'], bevel=0.08)
    prism('canopy', mirror_x([(0, 11.8), (0.3, 11.2), (0.52, 9.4), (0.52, 7.0), (0.3, 5.8), (0, 5.4)]), 3.4, 4.2, M['glass'], bevel=0.05, top_inset=0.2)
    prism('back', mirror_x([(0, 0.6), (0.7, -0.2), (1.1, -2.2), (1.0, -4.6), (0.6, -5.7), (0, -6.0)]), 2.8, 3.1, M['hull'], bevel=0.05)
    prism('rear', mirror_x([(0, -4.0), (2.6, -4.0), (2.6, -8.6), (1.3, -9.2), (0, -11.2)]), 1.0, 2.4, M['dark'], bevel=0.12)
    prism('saddle', mirror_x([(0, -6.8), (0.4, -6.8), (1.0, -6.5), (1.5, -5.6), (1.5, -6.7), (1.0, -7.6), (0.4, -8.1), (0, -8.2)]),
          2.4, 2.9, M['hull'], bevel=0.05)
    prism('tailplate', mirror_x([(0, -9.4), (0.8, -9.4), (0, -10.7)]), 2.4, 2.7, M['hull'], bevel=0.04)
    box('tailbox', (0, -12.2, 1.4), (2.7, 1.5, 1.0), M['nozzle'], bevel=0.08)
    box('tailgrille', (0, -12.3, 2.0), (1.0, 0.8, 0.4), M['dark'], bevel=0.04)

    def side(s, n):
        plate(f'shoulder_{n}', [(s * 2.2, 7.2), (s * 3.7, 5.6), (s * 4.3, 3.4), (s * 4.75, 0.4), (s * 4.3, 0.4), (s * 3.9, 2.4),
                                (s * 2.9, 3.0), (s * 2.0, 4.6)], 2.8, 3.1, M['hull'], bevel=0.05)
        plate(f'flank_{n}', [(s * 4.4, -0.6), (s * 4.8, -0.6), (s * 5.1, -2.4), (s * 5.45, -3.9), (s * 4.4, -2.5)], 2.8, 3.0, M['dark'], bevel=0.04)
        plate(f'wing_{n}', [(s * 2.0, -2.4), (s * 4.2, -2.4), (s * 6.6, -6.6), (s * 8.2, -8.9), (s * 8.5, -10.2), (s * 7.5, -13.4), (s * 6.3, -12.7),
                            (s * 3.8, -11.4), (s * 2.0, -10.4)], 1.0, 1.7, M['dark'], bevel=0.1)
        plate(f'panel_{n}', [(s * 3.2, -4.4), (s * 6.9, -8.8), (s * 7.2, -10.0), (s * 6.7, -11.6), (s * 4.2, -10.3), (s * 3.2, -9.0)],
              1.7, 1.9, M['dark'], bevel=0.04)
        plate(f'lip_{n}', [(s * 1.9, -1.0), (s * 2.6, 0.7), (s * 3.1, 1.6), (s * 3.6, 1.6), (s * 3.95, 0.7), (s * 3.8, -2.9), (s * 3.4, -2.9),
                           (s * 3.5, 0.2), (s * 3.2, 0.5), (s * 2.2, -1.9)], 2.6, 3.6, M['hull'], bevel=0.05)
        plate(f'intake_{n}', [(s * 1.6, -1.4), (s * 2.6, 0.6), (s * 3.7, 0.4), (s * 3.7, -2.9), (s * 2.7, -5.6), (s * 1.3, -5.6)],
              1.7, 2.7, M['nozzle'], bevel=0.05)
        cyl(f'thruster_{n}', (s * 3.2, 5.3, 3.1), 0.35, 0.5, M['dark'], axis='Z')
        box(f'gun_{n}', (s * 8.3, -8.9, 1.4), (0.4, 2.2, 0.4), M['nozzle'], bevel=0.0)
        box(f'rail_{n}', (s * 8.35, -12.0, 1.4), (0.8, 2.7, 0.7), M['nozzle'], bevel=0.05)
        plate(f'nacelle_{n}', [(s * 1.2, -9.3), (s * 2.5, -9.8), (s * 3.9, -11.3), (s * 3.9, -12.8), (s * 3.4, -14.7), (s * 2.9, -15.7),
                               (s * 2.4, -16.0), (s * 1.7, -16.0), (s * 1.2, -15.2)], 0.6, 2.6, M['dark'], bevel=0.12)
        plate(f'nozzle_{n}', [(s * 1.8, -10.6), (s * 2.5, -10.4), (s * 3.5, -11.6), (s * 3.45, -13.0), (s * 3.0, -14.8), (s * 2.5, -15.3),
                              (s * 1.8, -15.1)], 2.6, 3.0, M['nozzle'], bevel=0.05)
        plate(f'step_{n}', [(s * 1.8, -12.6), (s * 3.45, -12.2), (s * 3.45, -13.0), (s * 1.8, -13.4)], 3.0, 3.3, M['dark'], bevel=0.03)
        plate(f'fairing_{n}', [(s * 3.9, -11.4), (s * 5.8, -12.4), (s * 4.9, -12.9), (s * 3.9, -13.0)], 0.8, 1.4, M['hull'], bevel=0.04)
        plate(f'fin_{n}', [(s * 6.3, -12.6), (s * 7.6, -13.4), (s * 7.4, -14.0), (s * 5.5, -15.6), (s * 4.7, -15.4), (s * 4.8, -13.9), (s * 5.6, -13.4)],
              1.7, 3.0, M['dark'], bevel=0.05)
        plate(f'finpanel_{n}', [(s * 6.4, -13.2), (s * 7.1, -13.6), (s * 5.6, -14.9), (s * 5.4, -14.1)], 3.0, 3.2, M['hull'], bevel=0.03)
    sides(side)
    return {'length': 32.0, 'span': 17.6}


def orig_100i(M):
    """Origin 100i, 19 m. Slender drop-shaped fuselage with a long teardrop canopy, stub pods beside the cockpit and
    broad swept wings at the tail with a small fin on each tip; one engine between them."""
    prism('hull', mirror_x([(0, 9.5), (0.35, 9.35), (0.75, 8.7), (1.05, 7.9), (1.3, 6.7), (1.65, 5.2), (1.9, 3.8), (2.2, 1.8), (2.3, 0.6),
                            (2.3, -1.6), (2.2, -4.0), (1.65, -6.4), (1.5, -8.0), (0, -8.1)]), 0.8, 2.2, M['hull'], bevel=0.12)
    prism('trim', mirror_x([(0, 7.9), (0.25, 7.85), (0.5, 7.3), (0.95, 6.0), (1.22, 4.5), (1.27, 3.3), (1.0, 2.3), (0.72, 1.4), (0.66, 0.6),
                            (0.35, 0.15), (0, 0.05)]), 2.2, 2.4, M['dark'], bevel=0.04)
    prism('canopy', mirror_x([(0, 7.2), (0.32, 6.8), (0.72, 5.4), (0.95, 4.0), (0.9, 2.9), (0.5, 1.9), (0, 1.6)]), 2.4, 3.0, M['glass'], bevel=0.05)
    prism('keel', mirror_x([(0, 6.9), (0.2, 6.2), (0.35, 4.4), (0.28, 3.0), (0, 2.3)]), 3.0, 3.2, M['dark'], bevel=0.03)
    prism('spine', mirror_x([(0, -2.2), (0.45, -2.4), (0.6, -4.2), (0.5, -6.4), (0.3, -7.1), (0, -7.1)]), 2.2, 2.4, M['hull'], bevel=0.04)
    prism('cowl', mirror_x([(0, -7.6), (1.3, -7.7), (2.1, -7.2), (2.3, -7.6), (1.5, -8.6), (0.9, -9.05), (0, -9.05)]), 0.9, 1.9, M['hull'], bevel=0.06)
    prism('engine', mirror_x([(0, -8.7), (0.95, -8.7), (1.05, -9.05), (0.6, -9.45), (0, -9.5)]), 0.7, 1.5, M['nozzle'], bevel=0.05)
    prism('grille', mirror_x([(0, -8.55), (0.75, -8.55), (0.85, -8.85), (0, -8.85)]), 1.9, 2.0, M['nozzle'], bevel=0.02)

    def side(s, n):
        plate(f'wing_{n}', [(s * 1.4, -1.2), (s * 2.3, -1.5), (s * 2.95, -2.4), (s * 3.95, -3.35), (s * 5.5, -4.45), (s * 5.55, -7.05), (s * 4.95, -7.5),
                            (s * 3.8, -8.0), (s * 2.5, -8.55), (s * 1.3, -8.8)], 0.7, 1.3, M['hull'], bevel=0.08)
        plate(f'wingpanel_{n}', [(s * 2.75, -3.0), (s * 3.7, -3.85), (s * 4.95, -4.75), (s * 4.95, -5.5), (s * 3.3, -7.0), (s * 2.1, -7.0), (s * 2.55, -5.0)],
              1.3, 1.45, M['hull'], bevel=0.03)
        plate(f'aileron_{n}', [(s * 4.5, -6.5), (s * 5.1, -5.95), (s * 5.1, -6.85), (s * 4.5, -6.85)], 1.3, 1.5, M['dark'], bevel=0.02)
        plate(f'tip_{n}', [(s * 5.35, -4.35), (s * 5.65, -4.55), (s * 5.65, -6.7), (s * 5.55, -7.2), (s * 5.35, -7.1)], 0.6, 2.0, M['nozzle'], bevel=0.03)
        box(f'pod_{n}', (s * 1.8, 5.7, 1.2), (0.85, 0.55, 0.5), M['nozzle'], bevel=0.05)
        cyl(f'thruster_{n}', (s * 1.42, 4.85, 2.2), 0.13, 0.3, M['dark'], axis='Z', bevel=0.0)
        box(f'vent_{n}', (s * 0.68, -1.35, 2.2), (0.3, 0.5, 0.3), M['nozzle'], bevel=0.0)
        box(f'slot_{n}', (s * 2.05, -1.3, 2.2), (0.16, 0.7, 0.3), M['nozzle'], bevel=0.0)
    sides(side)
    return {'length': 19.0, 'span': 11.3}


def orig_300i(M):
    """Origin 300i, 27 m. Slim fuselage with a long cabin window, and a closed ring of wings: the front pair sweeps
    back and meets the rear pair at the tips, which leaves an open triangle on each side."""
    box('probe', (0, 12.8, 0.9), (0.18, 1.6, 0.2), M['nozzle'], bevel=0.0)
    prism('hull', mirror_x([(0, 12.1), (0.5, 11.95), (0.95, 11.4), (1.35, 10.3), (1.7, 9.0), (2.1, 7.6), (2.5, 6.0), (2.85, 4.1), (3.0, 3.0), (3.0, 0.5),
                            (2.7, -2.5), (2.75, -4.5), (3.0, -7.0), (3.1, -8.5), (2.0, -9.7), (1.2, -10.7), (0, -10.7)]), 0.6, 2.4, M['hull'], bevel=0.15)
    prism('canopy', mirror_x([(0, 10.2), (0.6, 10.1), (1.0, 9.5), (1.35, 8.2), (1.2, 7.4), (0.8, 7.0), (0, 7.0)]), 2.4, 3.1, M['glass'], bevel=0.05)
    prism('skylight', mirror_x([(0, 7.2), (0.7, 7.2), (0.75, 5.0), (0.92, 3.6), (0.92, 0.7), (0.7, 0.3), (0, 0.3)]), 2.4, 3.0, M['glass'], bevel=0.04)
    box('rib', (0, 3.65, 3.0), (1.7, 0.2, 0.2), M['dark'], bevel=0.0)
    prism('saddle', mirror_x([(0, 0.4), (0.95, 0.4), (0.95, -0.2), (1.35, -0.9), (1.5, -2.8), (1.45, -6.0), (1.3, -8.3), (0, -8.3)]), 2.4, 2.7, M['dark'], bevel=0.04)
    prism('hood', mirror_x([(0, -0.5), (0.85, -0.6), (1.2, -1.3), (1.25, -4.2), (0.8, -5.2), (0, -5.3)]), 2.7, 3.0, M['hull'], bevel=0.06)
    prism('bay', mirror_x([(0, -8.1), (0.75, -8.1), (0.75, -9.6), (0, -9.6)]), 2.4, 2.6, M['nozzle'], bevel=0.02)
    prism('tail', mirror_x([(0, -10.3), (1.05, -10.3), (1.1, -12.2), (0.9, -13.4), (0, -13.5)]), 1.0, 2.0, M['hull'], bevel=0.1)
    box('tailbar', (0, -13.0, 2.0), (1.5, 0.22, 0.2), M['nozzle'], bevel=0.0)

    def side(s, n):
        plate(f'frontwing_{n}', [(s * 2.4, 2.4), (s * 3.05, 1.9), (s * 3.55, 1.15), (s * 5.6, -1.25), (s * 7.6, -3.45), (s * 8.1, -4.1), (s * 8.25, -6.2),
                                 (s * 7.0, -6.5), (s * 6.2, -6.4), (s * 2.4, -4.8)], 0.8, 1.3, M['hull'], bevel=0.08)
        plate(f'leading_{n}', [(s * 3.05, 1.65), (s * 3.45, 1.0), (s * 7.5, -3.5), (s * 7.25, -3.75), (s * 3.3, 0.45), (s * 3.05, 0.7)], 1.3, 1.5, M['nozzle'], bevel=0.02)
        plate(f'flap_{n}', [(s * 3.0, -1.6), (s * 3.9, -1.6), (s * 7.3, -4.0), (s * 6.3, -6.0), (s * 3.0, -4.6)], 1.3, 1.4, M['hull'], bevel=0.03)
        plate(f'rearwing_{n}', [(s * 7.75, -4.6), (s * 8.2, -4.8), (s * 8.35, -6.5), (s * 8.25, -7.8), (s * 7.9, -8.7), (s * 5.2, -10.15), (s * 2.9, -11.4),
                                (s * 2.0, -12.2), (s * 0.95, -13.4), (s * 0.9, -9.6), (s * 2.6, -8.75), (s * 6.0, -6.6), (s * 7.7, -5.7)],
              1.3, 1.9, M['hull'], bevel=0.08)
        plate(f'band_{n}', [(s * 7.8, -4.9), (s * 7.95, -5.9), (s * 7.6, -6.4), (s * 2.6, -9.75), (s * 1.45, -12.1), (s * 1.2, -12.0), (s * 2.2, -9.4),
                            (s * 6.1, -6.9), (s * 7.6, -5.95)], 1.9, 2.1, M['nozzle'], bevel=0.02)
        plate(f'tip_{n}', [(s * 7.3, -7.0), (s * 8.05, -6.6), (s * 8.0, -7.9), (s * 7.7, -8.5), (s * 7.1, -8.7)], 1.9, 2.05, M['hull'], bevel=0.03)
        plate(f'sidewindow_{n}', [(s * 1.6, 7.7), (s * 1.75, 7.4), (s * 1.35, 6.0), (s * 1.12, 6.0), (s * 1.0, 6.6), (s * 1.35, 7.6)], 2.4, 2.7, M['glass'], bevel=0.02)
        plate(f'cheek_{n}', [(s * 1.6, 5.6), (s * 2.2, 6.2), (s * 2.65, 3.8), (s * 2.65, 0.4), (s * 2.3, -1.6), (s * 1.8, -1.2), (s * 1.3, 0.6), (s * 1.3, 4.0)],
              2.4, 2.55, M['hull'], bevel=0.04)
    sides(side)
    return {'length': 27.0, 'span': 16.7}


def orig_400i(M):
    """Origin 400i, 60 m. Needle nose with a turret slot, a wide delta with clipped tips, an oval glazed bridge and
    cabin shell in the middle, a round pad behind it and a docking tail."""
    prism('hull', mirror_x([(0, 30.0), (0.45, 29.3), (1.05, 27.2), (1.7, 22.5), (2.55, 17.0), (3.3, 12.8), (4.05, 9.0), (4.65, 6.0), (5.2, 4.2), (6.3, 1.6),
                            (7.1, -0.2), (10.9, -6.2), (11.7, -7.4), (14.6, -10.3), (15.7, -11.5), (15.95, -13.5), (15.95, -17.8), (15.0, -18.7),
                            (11.6, -20.7), (8.5, -23.6), (5.8, -26.2), (3.7, -28.0), (2.4, -28.8), (1.1, -29.8), (0, -30.0)]), 0.0, 3.0, M['hull'], bevel=0.3)
    prism('slot', mirror_x([(0, 26.4), (0.4, 26.2), (0.65, 22.8), (1.1, 17.0), (1.2, 15.0), (0.75, 11.4), (0, 11.4)]), 3.0, 3.3, M['dark'], bevel=0.05)
    prism('noseturret', mirror_x([(0, 17.0), (0.55, 16.8), (0.85, 15.0), (0.5, 12.2), (0, 12.2)]), 3.3, 3.9, M['nozzle'], bevel=0.05)
    box('nosegun', (0, 25.0, 3.3), (0.35, 2.0, 0.4), M['nozzle'], bevel=0.0)
    box('mast', (0, 8.0, 3.2), (0.3, 4.6, 0.4), M['nozzle'], bevel=0.0)
    prism('bridge', mirror_x([(0, 6.7), (0.6, 6.2), (2.3, 4.9), (3.7, 2.6), (4.75, -0.4), (5.55, -4.2), (5.8, -6.0), (5.3, -8.5), (5.2, -12.0), (4.6, -15.6),
                              (3.4, -19.0), (2.2, -21.4), (0, -21.9)]), 3.0, 4.4, M['glass'], bevel=0.15)
    prism('shell', mirror_x([(0, 3.8), (1.2, 3.5), (2.6, 2.0), (3.75, 0.0), (4.5, -3.0), (4.85, -6.5), (4.85, -9.0), (4.5, -13.0), (3.7, -17.0), (2.5, -20.0),
                             (1.1, -21.0), (0, -21.1)]), 4.4, 5.4, M['hull'], bevel=0.15)
    prism('visor', mirror_x([(0, 3.1), (0.9, 2.8), (2.2, 1.4), (3.4, -0.6), (3.75, -1.9), (2.6, -3.3), (0, -3.3)]), 5.4, 5.7, M['hull'], bevel=0.06)
    prism('roof', mirror_x([(0, -4.0), (2.8, -4.0), (4.1, -2.9), (4.4, -6.0), (4.4, -8.4), (2.9, -9.6), (0, -9.6)]), 5.4, 5.6, M['hull'], bevel=0.05)
    box('fin', (0, -2.6, 5.9), (0.35, 11.6, 0.8), M['dark'], bevel=0.04)
    prism('terrace', mirror_x([(0, -10.7), (2.9, -10.7), (4.0, -10.0), (4.2, -11.2), (3.0, -13.3), (2.75, -16.4), (1.7, -18.6), (0, -19.1)]), 5.4, 5.6, M['dark'], bevel=0.05)
    prism('lounge', mirror_x([(0, -11.3), (1.9, -11.3), (2.25, -12.0), (2.25, -14.2), (0, -14.2)]), 5.6, 5.9, M['glass'], bevel=0.05)
    cyl('pad', (0, -16.8, 5.9), 1.9, 0.6, M['hull'], axis='Z', verts=32, bevel=0.0)
    prism('tailbody', mirror_x([(0, -20.0), (3.3, -18.5), (3.35, -27.6), (2.2, -28.5), (1.0, -29.4), (0, -29.5)]), 3.0, 3.3, M['hull'], bevel=0.06)
    prism('dock', mirror_x([(0, -22.3), (1.6, -22.3), (1.75, -26.0), (1.1, -27.2), (0, -27.3)]), 3.3, 3.5, M['nozzle'], bevel=0.05)
    prism('dockarm', mirror_x([(0, -22.3), (0.5, -22.6), (0.95, -24.2), (0.8, -25.8), (0, -26.2)]), 3.5, 3.9, M['hull'], bevel=0.05)

    def side(s, n):
        plate(f'strip_{n}', [(s * 1.3, 14.4), (s * 1.6, 14.0), (s * 4.2, 6.4), (s * 4.2, 3.0), (s * 3.75, 3.4), (s * 3.75, 6.2)], 3.0, 3.2, M['dark'], bevel=0.03)
        box(f'gun_{n}', (s * 3.3, 14.8, 1.0), (1.4, 1.4, 0.8), M['nozzle'], bevel=0.05)
        box(f'barrel_{n}', (s * 3.55, 16.2, 1.0), (0.3, 1.6, 0.3), M['nozzle'], bevel=0.0)
        plate(f'port_{n}', [(s * 4.6, 2.5), (s * 4.95, 2.2), (s * 5.4, 0.2), (s * 5.0, 0.0)], 3.0, 3.2, M['nozzle'], bevel=0.03)
        plate(f'seam_{n}', [(s * 6.4, 0.5), (s * 6.8, 0.4), (s * 9.5, -9.6), (s * 9.1, -9.7)], 3.0, 3.2, M['nozzle'], bevel=0.0)
        plate(f'channel_{n}', [(s * 10.9, -6.9), (s * 11.4, -7.4), (s * 11.4, -11.9), (s * 6.4, -16.3), (s * 4.6, -27.0), (s * 4.1, -27.2), (s * 5.8, -16.0), (s * 10.9, -11.5)],
              3.0, 3.3, M['nozzle'], bevel=0.04)
        plate(f'wingpanel_{n}', [(s * 12.1, -8.6), (s * 14.4, -10.9), (s * 14.6, -13.4), (s * 14.2, -18.4), (s * 11.4, -20.0), (s * 7.0, -24.2), (s * 7.9, -18.0), (s * 12.1, -14.2)],
              3.0, 3.2, M['hull'], bevel=0.05)
        plate(f'tip_{n}', [(s * 15.5, -11.6), (s * 15.8, -13.4), (s * 15.8, -17.6), (s * 14.8, -18.3), (s * 14.9, -14.0)], 3.0, 4.2, M['dark'], bevel=0.05)
        plate(f'thruster_{n}', [(s * 12.9, -15.9), (s * 13.25, -16.8), (s * 12.9, -18.3), (s * 12.55, -16.8)], 3.2, 3.5, M['nozzle'], bevel=0.0)
        plate(f'engine_{n}', [(s * 4.9, -7.8), (s * 5.95, -7.6), (s * 5.95, -9.4), (s * 5.5, -12.6), (s * 5.0, -13.4)], 3.0, 3.9, M['dark'], bevel=0.05)
    sides(side)
    return {'length': 60.0, 'span': 31.9}


def orig_600i(M):
    """Origin 600i, 92 m. Long bow with a wrap-around nose window and black intake strakes, a slim body on a wide
    wing whose tips reach forward, two engine booms swept towards the tail, a glazed court and a stern window."""
    prism('wing', mirror_x([(0, 19.0), (10.9, 19.0), (11.7, 16.2), (12.9, 11.4), (13.5, 9.0), (14.2, 6.7), (15.4, 4.0), (16.4, 2.0), (17.8, 0.1),
                            (20.2, -2.2), (25.8, -6.7), (26.0, -7.6), (25.8, -9.2), (24.6, -13.6), (21.4, -25.4), (12.0, -36.0), (9.6, -39.4), (5.6, -42.6),
                            (3.4, -45.4), (2.5, -45.9), (0, -45.9)]), 1.0, 3.0, M['hull'], bevel=0.3)
    prism('body', mirror_x([(0, 46.0), (1.4, 45.7), (2.8, 44.3), (4.0, 42.0), (5.1, 39.6), (6.4, 36.0), (8.2, 30.0), (9.9, 23.5), (11.2, 18.2), (11.9, 13.0), (12.0, 7.0),
                            (12.5, -2.0), (12.2, -8.0), (11.3, -14.0), (9.4, -20.5), (6.6, -27.4), (5.1, -30.6), (0, -30.6)]), 2.0, 4.0, M['hull'], bevel=0.3)
    prism('nosewindow', mirror_x([(0, 45.4), (1.3, 45.1), (2.6, 43.7), (3.9, 41.0), (5.0, 37.6), (5.9, 34.1), (5.2, 33.8), (1.9, 40.4), (0, 40.6)]), 4.0, 5.0, M['glass'], bevel=0.1)
    prism('nosebeam', mirror_x([(0, 45.2), (0.7, 45.0), (1.4, 41.6), (0, 41.4)]), 5.0, 5.2, M['dark'], bevel=0.03)
    prism('foredeck', mirror_x([(0, 38.4), (0.9, 38.0), (2.1, 24.6), (1.9, 17.6), (0, 17.0)]), 4.0, 4.3, M['hull'], bevel=0.08)
    prism('turretwell', mirror_x([(0, 23.5), (0.9, 23.2), (1.5, 22.0), (1.5, 19.4), (0.9, 18.4), (0, 18.2)]), 4.3, 4.6, M['nozzle'], bevel=0.05)
    box('turretgun', (0, 23.0, 4.8), (0.45, 8.0, 0.5), M['dark'], bevel=0.0)
    prism('deck', mirror_x([(0, 15.6), (3.2, 15.6), (5.0, 14.7), (5.5, 13.4), (5.9, 6.0), (6.4, 1.6), (4.9, 0.6), (4.8, -5.9), (6.7, -7.6), (7.2, -12.0), (6.9, -15.2),
                            (5.2, -18.2), (3.0, -19.5), (0, -19.7)]), 4.0, 5.4, M['hull'], bevel=0.15)
    prism('hatch', mirror_x([(0, 1.9), (1.8, 1.9), (2.25, -2.6), (0, -2.6)]), 5.4, 5.6, M['dark'], bevel=0.03)
    prism('court', mirror_x([(0, -2.2), (3.4, -2.2), (4.25, -3.2), (4.25, -15.4), (3.2, -17.0), (0, -17.1)]), 5.4, 5.8, M['glass'], bevel=0.08)
    prism('courtdeck', mirror_x([(0, -3.6), (2.6, -3.6), (2.6, -6.9), (2.1, -7.4), (2.1, -10.8), (0, -10.8)]), 5.8, 6.0, M['dark'], bevel=0.04)
    box('sternslot', (0, -18.6, 5.4), (4.8, 0.6, 0.3), M['nozzle'], bevel=0.0)
    prism('stern', mirror_x([(0, -17.0), (6.4, -15.6), (7.1, -15.6), (6.7, -21.0), (5.8, -26.0), (4.5, -30.2), (0, -30.2)]), 4.0, 4.7, M['dark'], bevel=0.1)
    prism('sternwindow', mirror_x([(0, -19.0), (5.4, -18.6), (6.2, -20.4), (5.5, -25.4), (3.4, -26.6), (0, -26.9)]), 4.7, 5.0, M['glass'], bevel=0.06)
    prism('afterdeck', mirror_x([(0, -30.0), (6.9, -30.2), (8.6, -34.2), (8.2, -37.8), (4.8, -40.8), (0, -41.0)]), 3.0, 3.6, M['dark'], bevel=0.1)
    prism('tailcone', mirror_x([(0, -42.0), (3.6, -42.0), (2.4, -44.9), (0, -45.0)]), 3.0, 3.3, M['nozzle'], bevel=0.05)

    def side(s, n):
        plate(f'strake_{n}', [(s * 4.4, 43.4), (s * 5.4, 41.4), (s * 7.2, 36.8), (s * 9.35, 30.8), (s * 9.7, 27.6), (s * 10.0, 23.6), (s * 8.4, 24.0), (s * 3.4, 42.0)],
              0.8, 1.9, M['nozzle'], bevel=0.1)
        plate(f'lamp_{n}', [(s * 3.2, 34.2), (s * 3.6, 33.6), (s * 4.5, 30.2), (s * 3.9, 29.8), (s * 3.4, 31.8)], 4.0, 4.3, M['nozzle'], bevel=0.0)
        plate(f'boom_{n}', [(s * 24.4, -12.6), (s * 23.0, -14.1), (s * 21.2, -14.9), (s * 17.3, -16.2), (s * 16.3, -17.6), (s * 11.4, -35.0), (s * 9.7, -41.2), (s * 11.9, -41.0),
                            (s * 13.1, -39.8), (s * 16.0, -39.2), (s * 19.1, -31.9), (s * 20.95, -27.6), (s * 21.45, -25.3)], 2.0, 4.6, M['hull'], bevel=0.2)
        plate(f'boomline_{n}', [(s * 22.2, -15.8), (s * 18.2, -17.4), (s * 12.6, -37.6), (s * 14.8, -37.6), (s * 19.4, -27.0)], 4.6, 4.8, M['hull'], bevel=0.05)
        plate(f'thruster_{n}', [(s * 16.6, -24.4), (s * 17.4, -25.4), (s * 16.8, -27.8), (s * 15.8, -27.6), (s * 15.6, -25.2)], 4.8, 5.1, M['nozzle'], bevel=0.0)
        plate(f'intake_{n}', [(s * 14.7, 4.4), (s * 16.8, 0.0), (s * 19.6, -2.6), (s * 24.9, -7.2), (s * 24.0, -11.8), (s * 22.8, -12.6), (s * 22.6, -7.2), (s * 19.0, -6.2),
                              (s * 16.2, -3.4)], 3.0, 3.3, M['nozzle'], bevel=0.05)
        plate(f'gunpod_{n}', [(s * 19.8, -7.8), (s * 21.9, -7.8), (s * 22.0, -13.0), (s * 20.8, -14.4), (s * 19.6, -13.4)], 3.0, 3.8, M['dark'], bevel=0.05)
        box(f'gun_{n}', (s * 20.8, -10.0, 4.0), (0.6, 7.2, 0.5), M['nozzle'], bevel=0.0)
        plate(f'wingpanel_{n}', [(s * 14.0, 2.0), (s * 15.2, -4.4), (s * 18.2, -7.6), (s * 18.2, -12.4), (s * 15.4, -15.4), (s * 13.0, -17.2), (s * 13.4, -10.0), (s * 13.6, -3.0)],
              3.0, 3.2, M['hull'], bevel=0.05)
        plate(f'rearpanel_{n}', [(s * 12.4, -20.6), (s * 14.4, -19.8), (s * 11.6, -31.6), (s * 9.6, -34.0), (s * 7.8, -29.2), (s * 10.2, -25.6)], 3.0, 3.2, M['hull'], bevel=0.05)
        plate(f'exhaust_{n}', [(s * 11.0, -36.6), (s * 9.4, -39.6), (s * 5.4, -42.2), (s * 5.2, -41.2), (s * 8.8, -38.4)], 3.0, 3.4, M['nozzle'], bevel=0.04)
    sides(side)
    return {'length': 92.0, 'span': 52.0}


def orig_890jump(M):
    """Origin 890 Jump, 205 m. Yacht: a long pointed bow with a black V line and a landing deck, a teardrop
    superstructure with a glazed pool deck, side terraces, slim intakes along the hull and two engine blocks."""
    prism('hull', mirror_x([(0, 102.5), (1.3, 102.2), (2.4, 100.0), (4.2, 94.0), (7.8, 82.0), (13.2, 61.5), (18.1, 41.0), (20.6, 30.8), (26.3, 10.3), (31.9, -10.2),
                            (32.0, -12.2), (31.0, -15.4), (31.9, -20.5), (33.6, -30.7), (34.7, -41.0), (35.4, -51.2), (35.3, -56.3), (34.1, -66.5), (31.4, -82.0),
                            (28.6, -92.2), (26.8, -98.4), (23.6, -96.0), (12.0, -90.0), (0, -90.0)]), 0.0, 8.0, M['hull'], bevel=0.7)
    prism('bowline', mirror_x([(0, 97.5), (1.6, 97.2), (2.7, 93.6), (10.6, 63.0), (18.2, 37.0), (18.2, 7.0), (17.2, 7.0), (16.7, 31.5), (13.6, 43.0), (2.6, 84.8), (0, 84.8)]),
          8.0, 8.6, M['nozzle'], bevel=0.1)
    prism('bowhatch', mirror_x([(0, 74.8), (2.8, 74.8), (3.9, 67.0), (0, 67.0)]), 8.0, 8.6, M['dark'], bevel=0.1)
    prism('padframe', mirror_x([(0, 58.2), (5.2, 57.8), (7.6, 47.0), (13.0, 29.6), (13.0, 26.0), (11.4, 23.6), (0, 23.6)]), 8.0, 8.6, M['nozzle'], bevel=0.1)
    prism('pad', mirror_x([(0, 56.4), (3.6, 56.4), (5.8, 46.6), (11.6, 29.4), (11.6, 26.6), (10.6, 25.4), (0, 25.4)]), 8.6, 9.0, M['hull'], bevel=0.1)
    box('padseam', (0, 38.0, 9.0), (0.5, 25.0, 0.3), M['nozzle'], bevel=0.0)
    prism('skirt', mirror_x([(0, 14.0), (2.2, 12.8), (4.0, 9.0), (8.0, -3.0), (13.5, -18.0), (17.6, -32.0), (20.4, -50.0), (20.7, -60.0), (19.8, -70.0), (17.6, -79.0),
                             (12.0, -86.0), (5.6, -88.6), (0, -88.8)]), 8.0, 11.0, M['hull'], bevel=0.4)
    prism('prow', mirror_x([(0, 10.4), (2.2, 8.8), (4.4, 2.0), (6.4, -4.6), (3.0, -4.0), (0, -1.6)]), 11.0, 11.6, M['hull'], bevel=0.1)
    prism('windscreen', mirror_x([(0, -6.0), (3.0, -7.6), (7.2, -13.6), (11.8, -23.8), (14.9, -37.6), (15.8, -50.0), (16.8, -58.0), (17.0, -65.0), (15.0, -73.0), (10.0, -77.4),
                                  (0, -77.6)]), 11.0, 13.0, M['nozzle'], bevel=0.3)
    prism('roof', mirror_x([(0, -12.8), (2.6, -13.8), (6.4, -19.8), (10.2, -29.4), (12.9, -39.0), (14.2, -50.0), (14.6, -58.0), (14.0, -66.0), (11.6, -73.0), (6.4, -76.0),
                            (0, -76.2)]), 13.0, 14.0, M['hull'], bevel=0.2)
    prism('skylight', mirror_x([(0, -29.6), (5.6, -29.8), (9.6, -33.6), (12.2, -42.0), (13.0, -50.0), (13.2, -58.0), (12.6, -65.0), (10.4, -71.6), (6.0, -74.6), (0, -74.8)]),
          14.0, 14.5, M['glass'], bevel=0.1)
    prism('roofgrille', mirror_x([(0, -26.2), (3.0, -26.2), (4.0, -28.6), (0, -28.6)]), 14.0, 14.5, M['nozzle'], bevel=0.0)
    prism('pooldeck', mirror_x([(0, -36.8), (8.0, -37.0), (10.4, -42.0), (11.2, -48.6), (8.6, -53.2), (0, -53.2)]), 14.5, 14.9, M['dark'], bevel=0.1)
    cyl('pool', (0, -45.2, 14.9), 5.4, 0.6, M['glass'], axis='Z', verts=32, bevel=0.0)
    prism('lounge', mirror_x([(0, -63.6), (7.8, -63.6), (9.6, -67.0), (9.4, -70.4), (6.6, -72.6), (0, -72.6)]), 14.5, 14.9, M['dark'], bevel=0.1)
    prism('sternhatch', mirror_x([(0, -76.8), (4.9, -76.8), (6.0, -86.8), (0, -87.2)]), 11.0, 13.4, M['hull'], bevel=0.15)
    prism('sternpanel', mirror_x([(0, -78.4), (2.4, -78.4), (3.0, -83.6), (0, -83.6)]), 13.4, 13.7, M['nozzle'], bevel=0.05)
    prism('engineblock', mirror_x([(0, -88.0), (12.0, -88.0), (24.0, -94.0), (26.9, -97.6), (24.8, -101.8), (22.4, -102.4), (20.6, -100.2), (8.8, -100.2), (6.4, -96.8), (4.6, -94.6),
                                   (0, -94.6)]), 0.5, 5.0, M['nozzle'], bevel=0.3)
    prism('drive', mirror_x([(0, -88.9), (3.4, -88.9), (4.4, -91.8), (2.8, -94.0), (0, -94.0)]), 5.0, 6.4, M['dark'], bevel=0.15)

    def side(s, n):
        plate(f'bowcap_{n}', [(s * 1.6, 101.2), (s * 4.2, 100.5), (s * 4.9, 97.3), (s * 6.0, 92.3), (s * 8.3, 82.0), (s * 7.0, 82.0), (s * 1.2, 100.0)], 0.5, 4.0, M['nozzle'], bevel=0.1)
        box(f'bowslit_{n}', (s * 7.0, 73.6, 8.7), (1.3, 6.6, 0.5), M['nozzle'], bevel=0.0, rot=(0, 0, s * 14))
        box(f'lift_{n}', (s * 15.5, 2.4, 8.4), (2.6, 2.8, 1.0), M['nozzle'], bevel=0.0)
        plate(f'terrace_{n}', [(s * 22.8, 7.6), (s * 18.6, 1.6), (s * 18.6, -2.4), (s * 15.4, -5.2), (s * 15.4, -12.6), (s * 18.6, -21.6), (s * 21.4, -21.6), (s * 28.8, -9.4),
                               (s * 28.0, -6.6)], 8.0, 8.6, M['dark'], bevel=0.12)
        plate(f'balcony_{n}', [(s * 20.8, -4.4), (s * 25.4, -7.8), (s * 19.8, -17.4), (s * 17.4, -12.0), (s * 17.4, -6.6)], 8.6, 9.0, M['hull'], bevel=0.1)
        plate(f'sideintake_{n}', [(s * 29.4, -18.8), (s * 30.8, -19.4), (s * 32.4, -29.6), (s * 34.0, -42.0), (s * 34.4, -50.8), (s * 33.6, -50.8), (s * 30.0, -34.4), (s * 27.4, -22.2)],
              8.0, 8.8, M['nozzle'], bevel=0.1)
        box(f'sideslit_{n}', (s * 29.4, -6.8, 8.2), (1.2, 7.0, 0.8), M['nozzle'], bevel=0.0, rot=(0, 0, s * 12))
        box(f'aftslit_{n}', (s * 31.4, -67.2, 8.2), (1.2, 7.0, 0.8), M['nozzle'], bevel=0.0, rot=(0, 0, s * -6))
        plate(f'hip_{n}', [(s * 23.0, -26.0), (s * 25.6, -26.6), (s * 29.0, -44.0), (s * 29.4, -60.0), (s * 27.6, -72.0), (s * 23.6, -78.0), (s * 22.4, -70.0), (s * 23.2, -56.0), (s * 22.4, -42.0)],
              8.0, 8.5, M['hull'], bevel=0.12)
        plate(f'vent_{n}', [(s * 14.8, -81.6), (s * 17.4, -81.0), (s * 20.6, -86.0), (s * 20.2, -88.0), (s * 14.4, -88.0), (s * 13.4, -85.6)], 8.0, 8.6, M['nozzle'], bevel=0.08)
        plate(f'afterline_{n}', [(s * 28.8, -76.0), (s * 29.4, -78.0), (s * 25.8, -95.4), (s * 24.2, -94.6)], 8.0, 8.6, M['nozzle'], bevel=0.05)
        plate(f'bell_{n}', [(s * 9.4, -96.4), (s * 20.6, -97.0), (s * 20.0, -99.4), (s * 9.8, -99.4)], 5.0, 6.0, M['dark'], bevel=0.1)
    sides(side)
    return {'length': 205.0, 'span': 70.9}


def orig_m60(M):
    """Origin M60, 11.74 m. Racer: needle nose with small canards, thin wings with a dark trailing edge and thin guns,
    and an open engine bay with two turbines behind the cockpit."""
    prism('hull', mirror_x([(0, 5.85), (0.28, 5.6), (0.48, 4.9), (0.68, 3.7), (0.92, 2.9), (1.02, 2.3), (1.42, 1.9), (1.58, 1.0), (1.62, 0.0), (1.7, -0.9), (2.0, -1.6),
                            (2.0, -3.4), (1.7, -4.0), (1.42, -4.7), (1.3, -5.3), (0, -5.3)]), 0.4, 1.3, M['hull'], bevel=0.05)
    prism('nose', mirror_x([(0, 4.4), (0.25, 4.0), (0.5, 3.1), (0.3, 2.9), (0, 2.95)]), 1.3, 1.4, M['hull'], bevel=0.02)
    prism('frame', mirror_x([(0, 2.8), (0.4, 2.4), (0.62, 1.6), (0.68, 0.7), (0.4, 0.35), (0, 0.2)]), 1.3, 1.5, M['dark'], bevel=0.02)
    prism('canopy', mirror_x([(0, 2.45), (0.24, 2.15), (0.38, 1.4), (0.36, 0.75), (0, 0.55)]), 1.5, 1.8, M['glass'], bevel=0.02)
    prism('bay', mirror_x([(0, -1.5), (0.5, -1.5), (0.9, -1.35), (1.2, -1.35), (1.2, -4.55), (0, -4.55)]), 1.3, 1.4, M['nozzle'], bevel=0.02)
    prism('fin', mirror_x([(0, -0.5), (0.18, -0.8), (0.2, -1.8), (0, -2.3)]), 1.4, 2.0, M['hull'], bevel=0.0)
    box('crossbar', (0, -4.0, 1.5), (2.2, 0.25, 0.2), M['dark'], bevel=0.0)
    box('tailband', (0, -4.9, 1.4), (2.3, 0.45, 0.3), M['hull'], bevel=0.0)

    def side(s, n):
        plate(f'canard_{n}', [(s * 0.15, 5.6), (s * 0.6, 5.55), (s * 1.42, 5.8), (s * 1.5, 5.62), (s * 0.75, 5.1), (s * 0.3, 5.1)], 0.6, 0.8, M['dark'], bevel=0.0)
        plate(f'wing_{n}', [(s * 1.5, -1.45), (s * 2.6, -1.4), (s * 4.0, -1.15), (s * 5.05, -0.85), (s * 5.25, -0.85), (s * 5.2, -1.4), (s * 4.7, -2.05), (s * 3.55, -2.95),
                            (s * 2.6, -3.55), (s * 1.5, -3.5)], 0.6, 0.9, M['hull'], bevel=0.02)
        plate(f'trailing_{n}', [(s * 5.15, -1.35), (s * 4.65, -2.0), (s * 3.5, -2.85), (s * 2.6, -3.42), (s * 2.3, -3.05), (s * 3.6, -2.35), (s * 4.75, -1.5)], 0.9, 1.0, M['dark'], bevel=0.0)
        plate(f'tip_{n}', [(s * 4.45, -1.15), (s * 4.95, -1.0), (s * 4.7, -1.45), (s * 4.25, -1.75)], 0.9, 1.0, M['dark'], bevel=0.0)
        box(f'gun_{n}', (s * 3.85, -0.65, 0.7), (0.16, 1.3, 0.16), M['nozzle'], bevel=0.0)
        box(f'gun2_{n}', (s * 3.15, -0.9, 0.7), (0.12, 1.0, 0.12), M['nozzle'], bevel=0.0)
        plate(f'cheek_{n}', [(s * 1.1, 2.0), (s * 1.36, 1.75), (s * 1.46, 0.9), (s * 1.5, -0.6), (s * 1.2, 0.5), (s * 0.95, 1.6)], 1.3, 1.4, M['dark'], bevel=0.02)
        plate(f'slit_{n}', [(s * 1.1, -0.45), (s * 1.28, -0.55), (s * 0.78, -1.2), (s * 0.6, -1.1)], 1.3, 1.5, M['nozzle'], bevel=0.0)
        cyl(f'turbine_{n}', (s * 0.62, -2.9, 1.5), 0.46, 0.3, M['dark'], axis='Z', bevel=0.0)
        cyl(f'hub_{n}', (s * 0.62, -2.9, 1.8), 0.2, 0.3, M['hull'], axis='Z', bevel=0.0)
        plate(f'root_{n}', [(s * 1.4, -1.7), (s * 1.8, -1.8), (s * 1.85, -3.2), (s * 1.4, -4.2)], 1.3, 1.4, M['hull'], bevel=0.0)
        box(f'nozzle_{n}', (s * 0.68, -5.4, 0.8), (1.1, 0.95, 0.5), M['nozzle'], bevel=0.03)
    sides(side)
    return {'length': 11.74, 'span': 10.5}


def orig_m50(M):
    """Origin M50, 11 m. Racer: short pointed nose with swept canards, thin forward-raked wings and two glazed
    engine bays side by side behind the cockpit."""
    prism('hull', mirror_x([(0, 5.5), (0.22, 5.35), (0.45, 4.95), (0.62, 4.1), (0.82, 3.4), (0.95, 3.0), (1.4, 2.45), (1.52, 2.0), (1.55, 0.0), (1.7, -0.7), (1.9, -1.2),
                            (2.0, -2.5), (1.85, -3.0), (1.76, -3.6), (1.7, -4.4), (1.45, -4.8), (1.3, -5.3), (0, -5.3)]), 0.4, 1.3, M['hull'], bevel=0.05)
    prism('nose', mirror_x([(0, 4.9), (0.2, 4.6), (0.4, 3.7), (0.35, 3.3), (0, 3.25)]), 1.3, 1.4, M['hull'], bevel=0.02)
    prism('frame', mirror_x([(0, 3.0), (0.4, 2.85), (0.62, 2.2), (0.86, 1.2), (0.76, 0.4), (0.4, 0.05), (0, 0.0)]), 1.3, 1.5, M['dark'], bevel=0.02)
    prism('canopy', mirror_x([(0, 2.75), (0.28, 2.6), (0.45, 1.8), (0.55, 1.1), (0.4, 0.8), (0, 0.8)]), 1.5, 1.8, M['glass'], bevel=0.02)
    prism('spine', mirror_x([(0, -0.2), (0.24, -0.35), (0.22, -1.6), (0.12, -2.8), (0, -2.9)]), 1.3, 1.7, M['hull'], bevel=0.0)
    prism('reardeck', mirror_x([(0, -2.95), (1.15, -2.95), (1.0, -3.6), (0.9, -4.75), (0, -4.75)]), 1.3, 1.5, M['hull'], bevel=0.02)
    box('reargrille', (0, -4.45, 1.5), (0.7, 0.35, 0.2), M['nozzle'], bevel=0.0)
    box('tailbar', (0, -5.02, 1.35), (2.2, 0.3, 0.2), M['dark'], bevel=0.0)

    def side(s, n):
        plate(f'canard_{n}', [(s * 0.3, 5.1), (s * 0.55, 5.05), (s * 1.12, 4.55), (s * 1.1, 4.2), (s * 0.85, 4.35), (s * 0.35, 4.75)], 0.6, 0.8, M['dark'], bevel=0.0)
        plate(f'wing_{n}', [(s * 1.5, -1.3), (s * 2.4, -1.15), (s * 3.6, -1.0), (s * 4.85, -0.75), (s * 5.0, -0.85), (s * 4.95, -1.35), (s * 4.1, -1.95), (s * 3.05, -2.7),
                            (s * 2.4, -2.85), (s * 1.5, -2.8)], 0.6, 0.9, M['dark'], bevel=0.02)
        plate(f'wingpanel_{n}', [(s * 2.15, -1.75), (s * 3.2, -1.55), (s * 4.7, -1.1), (s * 4.78, -1.3), (s * 4.0, -1.8), (s * 3.0, -2.4), (s * 2.15, -2.4)], 0.9, 1.0, M['hull'], bevel=0.0)
        box(f'gun_{n}', (s * 2.5, -0.55, 0.7), (0.14, 1.4, 0.14), M['nozzle'], bevel=0.0)
        box(f'intake_{n}', (s * 0.72, -1.25, 1.4), (0.85, 0.4, 0.3), M['hull'], bevel=0.0)
        box(f'engine_{n}', (s * 0.72, -2.18, 1.4), (0.85, 1.15, 0.3), M['glass'], bevel=0.0)
        box(f'turbine_{n}', (s * 0.72, -2.18, 1.6), (0.4, 0.75, 0.2), M['dark'], bevel=0.0)
        plate(f'rail_{n}', [(s * 1.25, -0.2), (s * 1.42, -0.3), (s * 1.75, -1.1), (s * 1.75, -2.6), (s * 1.5, -4.1), (s * 1.3, -4.1), (s * 1.38, -1.2)], 1.3, 1.45, M['dark'], bevel=0.0)
        plate(f'cheek_{n}', [(s * 1.05, 2.55), (s * 1.32, 2.2), (s * 1.38, 0.9), (s * 1.12, 0.9), (s * 0.9, 2.0)], 1.3, 1.4, M['hull'], bevel=0.0)
        box(f'nozzle_{n}', (s * 0.7, -5.25, 0.8), (0.85, 0.5, 0.5), M['nozzle'], bevel=0.02)
    sides(side)
    return {'length': 11.0, 'span': 10.0}


def orig_85x(M):
    """Origin 85X, 13 m. Round-nosed runabout with a big bubble canopy on a slim white body that tapers over a wide
    dark wing unit; thruster pods stick out on both sides of the tail."""
    prism('wingbody', mirror_x([(0, 0.2), (1.2, 0.2), (1.55, -0.25), (2.3, -0.65), (3.3, -1.15), (3.7, -1.35), (5.0, -1.1), (4.98, -1.6), (4.2, -2.1), (3.0, -3.15),
                                (2.4, -3.8), (1.9, -4.6), (1.66, -5.1), (1.4, -5.8), (0.95, -6.15), (0.4, -6.45), (0, -6.5)]), 0.2, 0.9, M['dark'], bevel=0.05)
    prism('hull', mirror_x([(0, 6.3), (0.45, 6.35), (0.75, 6.0), (1.05, 5.55), (1.35, 4.95), (1.68, 4.2), (1.9, 3.5), (1.97, 2.8), (1.95, 2.0), (1.75, 1.2), (1.55, 0.0),
                            (1.35, -1.0), (1.05, -2.0), (0.88, -3.0), (0.75, -4.4), (0.6, -5.25), (0, -5.3)]), 0.5, 1.6, M['hull'], bevel=0.06)
    box('grille', (0, 5.95, 1.6), (0.55, 0.85, 0.3), M['nozzle'], bevel=0.0)
    prism('frame', mirror_x([(0, 4.65), (0.8, 4.45), (1.3, 4.0), (1.5, 3.2), (1.42, 2.2), (1.05, 1.1), (0.45, 0.35), (0, 0.3)]), 1.6, 1.8, M['dark'], bevel=0.03)
    prism('canopy', mirror_x([(0, 4.4), (0.65, 4.2), (1.12, 3.7), (1.25, 2.9), (1.18, 2.0), (1.0, 1.35), (0, 1.35)]), 1.8, 2.4, M['glass'], bevel=0.05)
    box('hatch', (0, 0.72, 1.8), (0.75, 0.75, 0.3), M['nozzle'], bevel=0.0)
    box('spineslot', (0, -3.75, 1.6), (0.45, 3.0, 0.3), M['nozzle'], bevel=0.0)
    prism('tail', mirror_x([(0, -5.6), (0.95, -5.6), (0.55, -6.15), (0, -6.25)]), 0.9, 1.1, M['nozzle'], bevel=0.0)

    def side(s, n):
        plate(f'vent_{n}', [(s * 1.62, -0.65), (s * 2.95, -1.25), (s * 2.95, -1.4), (s * 1.62, -1.4)], 0.9, 1.05, M['nozzle'], bevel=0.0)
        plate(f'winglet_{n}', [(s * 3.55, -1.55), (s * 4.88, -1.25), (s * 4.86, -1.55), (s * 4.1, -2.02), (s * 3.45, -2.55)], 0.9, 1.05, M['hull'], bevel=0.0)
        plate(f'wingpanel_{n}', [(s * 1.5, -1.65), (s * 3.3, -1.65), (s * 3.2, -2.7), (s * 2.3, -3.6), (s * 1.75, -4.4), (s * 1.0, -4.4), (s * 1.15, -2.9)], 0.9, 1.05, M['hull'], bevel=0.0)
        cyl(f'thruster_{n}', (s * 1.75, -3.2, 1.1), 0.24, 0.3, M['nozzle'], axis='Z', bevel=0.0)
        box(f'gun_{n}', (s * 3.28, -0.75, 0.6), (0.18, 1.1, 0.18), M['nozzle'], bevel=0.0)
        plate(f'pod_{n}', [(s * 2.2, -3.78), (s * 2.7, -3.75), (s * 3.0, -4.1), (s * 3.0, -4.6), (s * 2.5, -4.85), (s * 1.5, -5.1), (s * 1.5, -4.3)], 0.0, 0.7, M['nozzle'], bevel=0.04)
        plate(f'podcap_{n}', [(s * 2.35, -4.1), (s * 2.7, -4.05), (s * 2.8, -4.5), (s * 2.3, -4.65)], 0.7, 0.8, M['dark'], bevel=0.0)
        plate(f'cheek_{n}', [(s * 1.62, 3.9), (s * 1.8, 3.3), (s * 1.8, 2.0), (s * 1.35, 0.0), (s * 1.0, 0.4), (s * 1.55, 2.0), (s * 1.65, 3.2)], 1.6, 1.7, M['hull'], bevel=0.0)
    sides(side)
    return {'length': 13.0, 'span': 10.0}


def orig_x1(M):
    """Origin X1, 5.5 m. Hover bike: a thin lance in front, two fork blades, a broad fairing with the saddle in the
    middle and two long rails to the rear with a gap between them."""
    box('lance', (0, 2.15, 0.5), (0.09, 1.2, 0.09), M['nozzle'], bevel=0.0)
    prism('nose', mirror_x([(0, 1.8), (0.1, 1.75), (0.18, 1.35), (0.4, 1.0), (0.44, 0.55), (0, 0.5)]), 0.4, 0.75, M['dark'], bevel=0.0)
    prism('noseridge', mirror_x([(0, 1.65), (0.07, 1.3), (0.14, 0.95), (0, 0.85)]), 0.75, 0.85, M['hull'], bevel=0.0)
    prism('fairing', mirror_x([(0, 0.62), (0.57, 0.6), (0.58, -0.5), (0.57, -1.9), (0.5, -2.74), (0.36, -2.74), (0.31, -1.35), (0.28, -0.7), (0, -0.7)]),
          0.3, 0.65, M['hull'], bevel=0.0)
    prism('saddle', mirror_x([(0, 0.05), (0.2, 0.05), (0.47, -0.35), (0.3, -0.62), (0.16, -1.05), (0, -1.35)]), 0.5, 0.85, M['dark'], bevel=0.0)
    prism('seat', mirror_x([(0, -0.12), (0.12, -0.14), (0.26, -0.36), (0.14, -0.7), (0, -0.95)]), 0.85, 0.95, M['nozzle'], bevel=0.0)
    box('handlebar', (0, 0.72, 0.8), (0.8, 0.09, 0.15), M['glass'], bevel=0.0)
    box('tank', (0, 0.32, 0.65), (0.34, 0.3, 0.2), M['hull'], bevel=0.0)

    def side(s, n):
        plate(f'fork_{n}', [(s * 0.24, 1.9), (s * 0.34, 1.95), (s * 0.47, 1.6), (s * 0.48, 0.95), (s * 0.3, 0.95), (s * 0.25, 1.5)], 0.2, 0.45, M['nozzle'], bevel=0.0)
        plate(f'shoulder_{n}', [(s * 0.36, 1.05), (s * 0.56, 1.05), (s * 0.58, 0.5), (s * 0.36, 0.5)], 0.25, 0.6, M['nozzle'], bevel=0.0)
        plate(f'engine_{n}', [(s * 0.18, -0.65), (s * 0.34, -0.65), (s * 0.34, -1.42), (s * 0.24, -1.4), (s * 0.14, -1.0)], 0.2, 0.5, M['nozzle'], bevel=0.0)
        plate(f'rail_{n}', [(s * 0.4, -0.75), (s * 0.5, -0.65), (s * 0.5, -1.9), (s * 0.45, -2.5), (s * 0.41, -2.5)], 0.65, 0.72, M['dark'], bevel=0.0)
    sides(side)
    return {'length': 5.5, 'span': 1.16}


def _corvette_aft(M, dy=0.0):
    """Rear of the Aegis corvettes, which the Hammerhead and the Tiburon share: stub wings with two blocks on a dark bed,
    long rear body down to its split point, two engine pods. dy moves it along the hull."""
    def mid(name, outline, z0, z1, m, bevel):
        prism(name, mirror_x([(x, y + dy) for x, y in outline]), z0, z1, M[m], bevel=bevel)
    # rear body: centre line with its fork, long barrel bed down to the split point
    mid('rearbase', [(0, -9.0), (4.0, -11.0), (10.8, -11.0), (10.6, -14.6), (10.4, -36.0), (9.7, -36.4), (9.2, -38.6), (9.6, -39.6), (7.5, -44.6), (6.4, -44.9),
                                (5.7, -46.5), (6.2, -47.4), (5.6, -49.0), (4.4, -49.4), (1.4, -56.0), (0, -56.0)], 0.0, 4.0, 'dark', 0.3)
    mid('rearline', [(0, -17.0), (1.0, -17.4), (1.0, -23.2), (0, -23.2)], 4.0, 6.0, 'nozzle', 0.05)
    mid('rearfork', [(0, -23.2), (1.0, -23.2), (1.0, -29.2), (2.2, -32.8), (2.2, -35.4), (1.0, -33.4), (0, -33.4)], 4.0, 7.2, 'dark', 0.1)
    mid('tailbed', [(0, -33.4), (1.0, -33.4), (2.2, -35.4), (3.6, -39.0), (1.5, -46.0), (0, -46.0)], 3.0, 4.6, 'nozzle', 0.05)
    mid('tailspine', [(0, -34.4), (1.0, -34.4), (1.0, -42.0), (0.6, -47.6), (0, -47.6)], 4.0, 6.4, 'hull', 0.1)
    box('tailbars', (0, dy - 39.8, 5.0), (4.6, 1.7, 1.0), M['dark'], bevel=0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.2):
            plate(f'{name}_{n}', [(s * x, y + dy) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # stub wing: front plate with its slot, dark bed with two blocks, swept rear plate
        part('wing_fore', [(16.6, 8.8), (26.0, 6.6), (26.0, 4.8), (16.6, 4.8)], 1.0, 6.6, 'hull', 0.2)
        part('wing_slot', [(17.4, 7.0), (23.0, 6.2), (23.0, 5.2), (17.4, 5.2)], 6.6, 7.0, 'dark', 0.05)
        part('wing_bed', [(16.6, 4.8), (26.0, 4.8), (26.0, 0.1), (16.6, 0.1)], 1.0, 5.4, 'dark', 0.15)
        part('wing_block_in', [(16.6, 3.8), (20.2, 3.8), (20.2, 1.2), (16.6, 1.2)], 5.4, 8.0, 'hull', 0.2)
        part('wing_block_out', [(22.2, 3.8), (26.0, 3.8), (26.0, 1.2), (22.2, 1.2)], 5.4, 7.4, 'hull', 0.2)
        part('wing_edge', [(18.4, 0.1), (26.0, 0.1), (26.0, -1.7), (23.0, -2.4)], 1.0, 4.0, 'nozzle', 0.1)
        part('wing_aft', [(16.6, 0.1), (18.4, 0.1), (23.0, -2.4), (25.8, -1.8), (15.0, -8.0)], 1.0, 6.0, 'hull', 0.2)
        part('wing_strut', [(11.4, -9.8), (14.2, -8.4), (13.2, -10.2), (12.2, -13.4), (11.2, -13.6)], 1.0, 4.4, 'dark', 0.05)
        # rear body: inner strip, front and rear plate with the second docking port, stepped tail edge, split point
        part('rear_in', [(1.0, -17.4), (4.0, -15.1), (4.0, -31.0), (2.2, -32.8), (1.0, -29.2)], 2.0, 8.0, 'hull', 0.2)
        part('rear_fore', [(4.0, -15.1), (5.4, -14.4), (6.2, -12.7), (11.4, -9.8), (11.1, -13.4), (10.1, -14.6), (9.7, -17.6), (8.6, -19.2), (8.6, -22.2), (4.0, -22.2)], 2.0, 7.4, 'hull', 0.2)
        part('rear_aft', [(4.0, -22.2), (8.6, -22.2), (8.4, -27.2), (9.2, -29.0), (9.5, -32.6), (5.8, -41.4), (5.0, -41.4), (2.2, -36.4), (2.2, -32.8), (4.0, -31.0)], 2.0, 8.0, 'hull', 0.25)
        part('dock_aft', [(6.7, -27.8), (7.9, -27.8), (8.6, -29.0), (8.6, -30.8), (7.9, -32.0), (6.7, -32.0), (6.0, -30.8), (6.0, -29.0)], 8.0, 8.8, 'dark', 0.1)
        part('tail_edge', [(9.5, -32.6), (9.7, -36.4), (9.2, -38.6), (9.6, -39.6), (7.5, -44.6), (6.4, -44.9), (5.7, -46.5), (6.2, -47.4), (5.6, -49.0), (4.4, -49.4), (2.6, -46.4),
                           (1.5, -46.0), (3.6, -39.0), (5.0, -41.4), (5.8, -41.4)], 1.0, 6.0, 'hull', 0.2)
        part('tail_fin', [(2.2, -44.4), (3.4, -45.2), (3.4, -47.6), (2.2, -45.8)], 6.0, 8.0, 'dark', 0.05)
        part('tail_point', [(0.5, -47.8), (1.5, -46.0), (2.6, -46.4), (4.4, -49.4), (1.1, -57.4), (0.5, -57.4)], 0.0, 5.0, 'hull', 0.15)
        # engine pod: inner wall, head, main cover with intake and hatch, exhaust bay, tail, long outer shell
        part('pod_in', [(11.0, -13.8), (11.6, -15.4), (11.6, -28.0), (10.8, -27.2), (9.9, -25.8), (9.9, -19.4)], 0.0, 5.0, 'dark', 0.1)
        part('pod_head', [(11.0, -13.8), (16.6, -11.4), (17.0, -13.2), (15.3, -14.2), (11.6, -15.4)], 0.0, 7.0, 'hull', 0.15)
        part('pod_main', [(11.6, -15.4), (15.3, -14.2), (15.3, -28.0), (11.6, -28.0)], 0.0, 9.0, 'hull', 0.25)
        part('pod_intake', [(12.2, -16.8), (14.7, -16.0), (14.7, -18.2), (12.2, -19.2)], 9.0, 9.6, 'nozzle', 0.05)
        part('pod_hatch', [(12.4, -23.6), (14.6, -23.6), (14.6, -26.4), (12.4, -26.4)], 9.0, 9.6, 'dark', 0.05)
        part('pod_exhaust', [(11.6, -28.0), (15.3, -28.0), (15.1, -40.2), (13.8, -34.2), (11.6, -34.2)], 0.0, 5.0, 'nozzle', 0.05)
        part('pod_slat', [(12.8, -28.8), (14.0, -28.8), (14.0, -33.4), (12.8, -33.4)], 5.0, 6.0, 'hull', 0.05)
        part('pod_tail', [(10.8, -27.2), (11.6, -28.0), (11.6, -34.2), (13.8, -34.2), (15.1, -40.4), (14.8, -40.4), (10.8, -38.4)], 0.0, 6.0, 'hull', 0.2)
        part('pod_shell', [(15.3, -14.2), (17.0, -13.2), (18.3, -14.9), (18.3, -23.2), (19.4, -25.2), (19.4, -28.8), (15.6, -40.4), (15.1, -40.4)], 0.0, 7.4, 'hull', 0.25)
        part('pod_shellpanel', [(16.8, -25.8), (19.4, -27.0), (19.4, -28.8), (16.8, -36.8)], 7.4, 8.0, 'dark', 0.1)
    sides(side)


def aegs_hammerhead(M):
    """Aegis Hammerhead, 115 m, corvette. Wide hammer head at the bow with a manned turret at each end and the bridge block
    between its halves, two booms around the open gap, broad centre body with the dorsal turret in a well, stub wings
    with the side turrets, two engine pods beside the long rear body that ends in a split point."""
    # bridge block between the halves of the head: ribbed brow, raised spine, dark rear end above the gap
    prism('bridgebase', mirror_x([(0, 56.6), (4.2, 56.6), (4.2, 51.0), (3.8, 50.0), (3.8, 35.0), (2.4, 32.8), (0, 32.8)]), 0.0, 4.0, M['nozzle'], bevel=0.3)
    prism('bridge', mirror_x([(0, 57.5), (3.4, 57.5), (4.2, 53.0), (2.8, 50.6), (2.0, 43.0), (1.6, 39.2), (0, 39.2)]), 2.0, 8.0, M['hull'], bevel=0.3)
    prism('bridgebrow', mirror_x([(0, 57.5), (2.2, 57.5), (2.4, 55.0), (0, 55.0)]), 8.0, 9.0, M['dark'], bevel=0.1)
    prism('bridgespine', mirror_x([(0, 53.6), (1.2, 53.6), (1.7, 46.0), (1.6, 39.2), (0.7, 36.8), (0, 36.8)]), 6.0, 10.0, M['hull'], bevel=0.2)
    box('bridgewindow', (0, 48.0, 10.2), (1.5, 3.8, 0.6), M['glass'], bevel=0.05)
    # centre well with the dorsal turret
    prism('keel', mirror_x([(0, 14.0), (3.0, 12.0), (7.0, 2.0), (7.0, -14.0), (4.0, -40.0), (0, -46.0)]), -7.0, 1.0, M['dark'], bevel=0.5, top_inset=-0.4)
    prism('well', mirror_x([(0, 16.4), (1.9, 16.4), (3.9, 14.0), (4.2, -15.0), (2.4, -17.0), (0, -17.0)]), 0.0, 4.0, M['nozzle'], bevel=0.2)
    prism('wellspine', mirror_x([(0, 13.0), (0.8, 13.0), (1.3, 10.4), (1.3, 7.6), (0.6, 6.0), (0, 6.0)]), 4.0, 7.0, M['hull'], bevel=0.15)
    prism('dorsalturret', mirror_x([(0, 1.2), (1.0, 1.2), (1.9, -1.0), (2.3, -5.0), (1.4, -8.4), (0, -9.0)]), 4.0, 11.0, M['hull'], bevel=0.25)
    prism('dorsalglass', mirror_x([(0, 0.6), (0.7, 0.6), (0.8, -3.8), (0, -3.8)]), 11.0, 11.8, M['glass'], bevel=0.05)
    prism('welldeck', mirror_x([(0, -8.4), (1.4, -8.4), (1.4, -15.0), (0, -15.0)]), 4.0, 7.0, M['hull'], bevel=0.15)
    box('wellhatch', (0, -12.0, 7.2), (1.4, 3.0, 0.6), M['dark'], bevel=0.05)
    _corvette_aft(M)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.2):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)

        def turret(name, x, y):
            # ball turret on a neck with a glazed slot and two long guns each side
            part(f'{name}_neck', [(x, y + 1.6), (x + 1.4, y + 1.6), (x + 1.4, y - 1.6), (x, y - 1.6)], 2.0, 5.0, 'nozzle', 0.05)
            part(f'{name}_ball', [(x + 0.8, y + 1.2), (x + 2.0, y + 2.1), (x + 4.4, y + 2.1), (x + 6.8, y + 0.6), (x + 6.8, y - 0.6), (x + 4.4, y - 2.1), (x + 2.0, y - 2.1), (x + 0.8, y - 1.2)], 1.0, 6.4, 'hull', 0.2)
            part(f'{name}_slot', [(x + 2.6, y + 0.5), (x + 6.4, y + 0.5), (x + 6.4, y - 0.5), (x + 2.6, y - 0.5)], 6.4, 7.0, 'glass', 0.05)
            for e, up in (('f', 1), ('a', -1)):
                part(f'{name}_mount_{e}', [(x + 1.6, y + up * 3.0), (x + 2.6, y + up * 4.0), (x + 4.4, y + up * 4.0), (x + 4.4, y + up * 2.1), (x + 2.6, y + up * 2.1)], 2.0, 5.0, 'dark', 0.05)
                box(f'{name}_gun_{e}_{n}', (s * (x + 6.0), y + up * 3.4, 3.8), (3.4, 0.6, 0.6), M['nozzle'], bevel=0.0)
        # hammer head: front plate, armour strip, rear plate with a vent and a raised field, trailing trim, end cap, turret
        part('head_fore', [(3.0, 51.2), (3.0, 57.3), (6.6, 57.2), (9.0, 57.2), (9.2, 55.4), (20.8, 50.2), (20.8, 47.0), (12.0, 51.2)], 1.0, 7.0, 'hull', 0.25)
        part('head_strip', [(9.0, 57.2), (9.8, 57.1), (21.2, 51.8), (21.6, 49.8), (20.8, 50.2), (9.2, 55.4)], 1.0, 8.0, 'dark', 0.15)
        part('head_aft', [(7.0, 51.2), (12.0, 51.2), (20.8, 47.0), (20.8, 41.2), (14.3, 39.6), (14.0, 41.0), (8.7, 42.8)], 1.0, 6.4, 'hull', 0.25)
        part('head_vent', [(8.0, 47.2), (9.0, 47.2), (11.2, 42.0), (8.7, 42.8)], 6.4, 7.0, 'nozzle', 0.05)
        part('head_field', [(11.2, 48.2), (12.6, 49.4), (14.4, 48.6), (14.4, 43.6), (12.2, 43.6)], 6.4, 7.0, 'hull', 0.1)
        part('head_trim', [(14.3, 39.6), (20.8, 41.2), (20.8, 39.6), (14.3, 38.0)], 1.0, 5.0, 'dark', 0.1)
        part('head_cap', [(20.8, 50.2), (21.6, 49.8), (22.0, 48.4), (22.0, 41.0), (20.8, 39.6)], 0.0, 7.4, 'dark', 0.15)
        turret('headturret', 21.8, 44.4)
        # boom beside the gap: base, inner and outer plate, docking port, gills, side bump
        part('boom_base', [(2.7, 34.0), (3.8, 38.0), (3.8, 51.6), (7.2, 51.6), (8.8, 42.6), (14.0, 40.6), (14.0, 24.0), (4.0, 13.4), (2.5, 14.2), (1.9, 18.0), (1.9, 24.0), (2.7, 25.2)], 0.0, 4.6, 'dark', 0.2)
        part('boom_in', [(3.8, 50.2), (7.2, 50.2), (8.8, 42.8), (8.2, 38.6), (6.4, 25.0), (4.2, 25.0), (4.1, 34.0), (4.4, 36.4), (3.8, 38.0)], 3.0, 8.0, 'hull', 0.25)
        part('boom_out', [(8.8, 42.8), (14.2, 40.8), (14.3, 25.0), (6.4, 25.0), (8.2, 38.6)], 3.0, 7.4, 'hull', 0.25)
        part('boom_gills', [(4.2, 43.2), (5.8, 43.2), (5.8, 39.2), (4.2, 39.2)], 8.0, 8.6, 'nozzle', 0.05)
        part('boom_panel', [(7.5, 33.4), (11.4, 32.0), (11.4, 25.0), (6.4, 25.0)], 7.4, 8.0, 'hull', 0.1)
        part('dock_fore', [(10.6, 39.2), (12.0, 39.2), (12.7, 37.8), (12.7, 35.8), (12.0, 34.6), (10.6, 34.6), (9.9, 35.8), (9.9, 37.8)], 7.4, 8.4, 'dark', 0.1)
        box(f'dock_fore_hatch_{n}', (s * 11.3, 36.9, 8.6), (1.2, 2.6, 0.5), M['nozzle'], bevel=0.05)
        part('boom_bump', [(14.3, 33.2), (15.3, 32.0), (15.3, 26.2), (14.3, 25.2)], 1.0, 5.0, 'dark', 0.1)
        # centre body: inner and middle plate, shoulder corner, light band that runs diagonally inwards
        part('mid_in', [(4.2, 25.0), (6.4, 25.0), (9.2, 17.2), (5.2, 6.8), (3.9, 6.8), (3.9, 13.2), (3.2, 13.2), (2.5, 14.4), (3.0, 22.6)], 3.0, 8.6, 'hull', 0.25)
        part('mid_out', [(6.4, 25.0), (14.3, 25.0), (11.8, 17.0), (6.0, 4.9), (3.9, 4.9), (3.9, 6.8), (5.2, 6.8), (9.2, 17.2)], 3.0, 8.0, 'hull', 0.25)
        part('corner', [(14.3, 25.0), (15.7, 22.4), (15.7, 15.9), (14.7, 15.2), (11.8, 17.0)], 1.0, 7.0, 'hull', 0.2)
        part('band', [(11.8, 17.0), (14.7, 15.2), (15.0, 13.6), (12.6, 14.9), (6.6, 2.6), (3.9, 2.6), (3.9, 4.9), (6.0, 4.9)], 1.0, 6.6, 'dark', 0.1)
        # main deck: strip beside the well, outer plate with grille, hatch, raised field and box
        part('wellplate', [(3.9, 13.2), (3.9, 2.6), (2.6, 2.6), (1.6, 4.4), (1.6, 8.8)], 3.0, 8.0, 'hull', 0.15)
        part('wellgun', [(2.8, 2.6), (4.0, 2.6), (4.0, -11.4), (2.8, -9.4)], 3.0, 7.0, 'dark', 0.1)
        part('deck_in', [(4.0, 2.6), (6.6, 2.6), (6.6, -9.8), (4.0, -11.4)], 3.0, 7.6, 'hull', 0.15)
        part('deck_out', [(12.6, 14.9), (15.9, 13.2), (16.6, 8.8), (16.6, 0.0), (15.0, -8.0), (14.2, -8.4), (6.2, -12.7), (5.4, -14.4), (4.0, -15.1), (4.0, -11.4), (6.6, -9.8), (6.6, 2.6)],
             3.0, 8.0, 'hull', 0.25)
        part('deck_grille', [(6.6, -1.4), (8.2, -1.4), (8.2, -9.0), (6.6, -9.8)], 8.0, 8.6, 'nozzle', 0.05)
        part('deck_hatch', [(9.4, -0.6), (11.4, -1.6), (11.4, -7.8), (10.0, -8.8), (9.4, -8.4)], 8.0, 8.8, 'hull', 0.1)
        part('deck_field', [(13.2, 3.6), (14.9, 3.6), (14.9, -3.8), (14.0, -5.0), (13.0, -4.8), (12.2, -1.8), (12.2, 1.2)], 8.0, 8.6, 'hull', 0.1)
        part('deck_box', [(13.0, 9.8), (15.4, 9.8), (15.4, 7.0), (13.0, 7.0)], 8.0, 9.6, 'dark', 0.1)
        # side turret at the end of the stub wing
        turret('wingturret', 26.0, 2.3)
    sides(side)
    return {'length': 115.0, 'span': 67.3}


def aegs_gladius(M):
    """Aegis Gladius, 20 m, light fighter. Pointed nose with cheeks and canards, slim waist, two engine nacelles beside a
    narrow spine, broken delta wing with a long gun through each half and tip rails, canted fins and lower stabilisers."""
    prism('hull', mirror_x([(0, 8.6), (0.35, 8.5), (2.2, 6.1), (2.2, 4.9), (1.9, 3.2), (1.9, 0.4), (2.2, -0.2), (5.0, -2.9), (5.0, -6.1), (4.2, -7.0), (2.4, -8.0), (2.1, -8.8),
                            (0.9, -8.8), (0.6, -7.4), (0.5, -8.6), (0, -8.6)]), 0.0, 0.8, M['dark'], bevel=0.05)
    box('noseprobe', (0, 9.3, 0.6), (0.22, 1.6, 0.2), M['nozzle'], bevel=0.0)
    prism('canopyframe', mirror_x([(0, 8.6), (0.35, 8.5), (0.65, 7.5), (0.95, 5.4), (0.95, 4.6), (0.5, 3.6), (0, 3.6)]), 0.4, 1.9, M['hull'], bevel=0.06)
    prism('canopy', mirror_x([(0, 7.5), (0.3, 7.1), (0.55, 6.0), (0.55, 4.9), (0, 4.9)]), 1.6, 2.3, M['glass'], bevel=0.06)
    prism('spine', mirror_x([(0, 3.6), (0.5, 3.6), (0.95, 4.6), (0.95, 3.1), (0.7, 2.6), (0.6, -0.2), (0.35, -2.5), (0, -2.5)]), 0.6, 1.9, M['hull'], bevel=0.05)
    prism('spinehatch', mirror_x([(0, -0.1), (0.5, -0.1), (0.4, -1.9), (0.2, -2.3), (0, -2.3)]), 1.9, 2.05, M['dark'], bevel=0.0)
    prism('tailspine', mirror_x([(0, -2.5), (0.35, -2.5), (0.45, -4.0), (0.55, -8.7), (0, -8.7)]), 0.4, 1.7, M['hull'], bevel=0.05)
    box('tailslot', (0, -4.4, 1.75), (0.3, 1.8, 0.2), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.04):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # nose cheek with its rail, thruster panel, canard
        part('cheek', [(0.35, 8.5), (2.3, 6.1), (2.3, 4.9), (1.6, 4.9), (1.35, 6.4), (0.9, 7.8)], 0.3, 1.3, 'hull')
        part('cheekrail', [(0.35, 8.5), (0.9, 7.8), (1.35, 6.4), (1.6, 4.9), (0.95, 4.9), (0.95, 5.4), (0.65, 7.5)], 0.3, 1.5, 'hull')
        part('neck', [(0.95, 4.9), (2.3, 4.9), (2.0, 3.1), (0.95, 3.1)], 0.3, 1.4, 'hull')
        cyl(f'thruster_{n}', (s * 1.45, 3.9, 1.5), 0.3, 0.2, M['nozzle'], axis='Z', verts=14, bevel=0.0)
        part('canard', [(2.3, 5.4), (3.3, 5.7), (3.4, 5.1), (2.3, 4.5)], 0.2, 0.5, 'dark')
        # intake and engine nacelle with its panel, exhaust ring and nozzle
        part('intake', [(1.0, 3.1), (1.7, 3.1), (1.8, 0.9), (0.7, 0.9), (0.7, 2.6)], 0.4, 1.0, 'nozzle', 0.0)
        part('waist', [(1.7, 3.1), (2.0, 3.1), (2.0, 0.4), (1.8, 0.9)], 0.2, 1.4, 'hull')
        part('nacelle', [(0.65, 0.9), (1.85, 0.9), (2.0, -0.2), (2.0, -7.3), (0.65, -7.3), (0.45, -2.5), (0.6, -0.2)], 0.3, 1.6, 'hull', 0.06)
        box(f'nacellepanel_{n}', (s * 1.35, -3.4, 1.65), (0.8, 1.5, 0.15), M['dark'], bevel=0.0)
        part('nacelleband', [(0.8, 0.0), (1.9, 0.0), (1.9, -0.4), (0.8, -0.4)], 1.6, 1.7, 'dark', 0.0)
        part('exhaustring', [(0.65, -7.3), (2.0, -7.3), (2.1, -8.8), (0.9, -8.8)], 0.3, 1.5, 'hull')
        cyl(f'nozzle_{n}', (s * 1.5, -9.4, 0.8), 0.6, 1.2, M['nozzle'], verts=14, bevel=0.0)
        part('fin', [(1.9, -4.6), (2.4, -4.6), (2.8, -6.0), (2.6, -6.9), (2.0, -7.6)], 1.6, 2.6, 'dark')
        # wing: dark leading edge, inner plate, outer plate with its flap, tip rail
        part('wingedge', [(2.0, 0.3), (2.3, 0.0), (5.1, -2.65), (5.1, -3.4), (2.0, -0.7)], 0.3, 0.9, 'dark')
        part('wing_in', [(2.0, -0.7), (5.1, -3.4), (5.1, -6.3), (4.4, -7.0), (3.3, -6.8), (2.7, -7.2), (2.0, -7.2)], 0.3, 1.1, 'hull')
        part('wing_out', [(5.1, -2.7), (6.3, -2.2), (7.4, -2.2), (7.4, -3.6), (5.1, -5.4)], 0.3, 1.0, 'hull')
        part('wingflap', [(5.1, -5.4), (7.4, -3.6), (7.4, -3.9), (5.1, -6.3)], 0.3, 0.7, 'dark', 0.0)
        part('tiprail', [(7.5, -1.4), (7.75, -1.4), (7.85, -2.8), (8.1, -4.3), (7.9, -4.4), (7.35, -3.8), (7.35, -2.2)], 0.2, 1.4, 'dark')
        # gun through the wing, small pylon gun, lower stabiliser
        box(f'gun_{n}', (s * 3.6, -5.1, 1.3), (0.34, 6.0, 0.3), M['hull'], bevel=0.0)
        box(f'gunmount_{n}', (s * 3.6, -4.4, 1.5), (0.8, 0.9, 0.4), M['nozzle'], bevel=0.0)
        box(f'pylongun_{n}', (s * 4.4, -1.8, 0.5), (0.2, 0.8, 0.2), M['nozzle'], bevel=0.0)
        part('stabiliser', [(2.4, -7.8), (3.3, -6.8), (4.2, -6.9), (4.9, -7.4), (4.9, -7.8), (2.7, -10.0), (2.4, -9.9)], -0.4, 0.2, 'hull')
    sides(side)
    return {'length': 20.0, 'span': 16.3}


def aegs_sabre(M):
    """Aegis Sabre, 24 m, stealth fighter. Cockpit pod with two guns, forked shoulders around open engine intakes, long
    open bay between two tail blades, strakes on the wing roots and long swept wings with split flaps."""
    prism('hull', mirror_x([(0, 8.0), (1.6, 8.0), (1.7, 4.0), (2.3, 3.9), (4.3, 1.8), (5.8, 0.6), (6.9, -0.8), (6.9, -1.8), (6.4, -3.0), (5.4, -4.4), (4.3, -5.2), (4.0, -6.2), (3.5, -9.4), (2.7, -10.8),
                            (1.4, -11.0), (1.0, -8.9), (0, -8.7)]), 0.0, 0.8, M['dark'], bevel=0.05)
    # cockpit pod
    prism('nose', mirror_x([(0, 12.0), (0.35, 12.0), (0.6, 11.3), (1.15, 10.4), (1.2, 8.0), (0.9, 6.7), (0, 6.6)]), 0.3, 1.8, M['hull'], bevel=0.06)
    prism('canopy', mirror_x([(0, 11.3), (0.5, 11.1), (0.7, 10.2), (0.65, 9.4), (0, 9.4)]), 1.8, 2.3, M['glass'], bevel=0.05)
    prism('canopyback', mirror_x([(0, 9.4), (0.65, 9.4), (0.9, 8.5), (0.4, 7.4), (0, 7.4)]), 1.8, 2.1, M['hull'], bevel=0.04)
    # spine and the open bay behind it
    prism('spine', mirror_x([(0, 6.6), (0.9, 6.7), (0.9, 3.4), (0.7, 1.6), (0, 1.6)]), 0.6, 2.0, M['hull'], bevel=0.05)
    box('spineslot', (0, 4.4, 2.05), (0.5, 1.7, 0.15), M['dark'], bevel=0.0)
    box('spinelatch', (0, 2.1, 2.1), (0.6, 1.1, 0.3), M['hull'], bevel=0.0)
    prism('bay', mirror_x([(0, 1.6), (0.6, 1.3), (1.0, 0.2), (1.0, -8.7), (0, -8.7)]), 0.6, 1.0, M['nozzle'], bevel=0.0)
    box('bayrail', (0, -1.5, 1.2), (0.9, 3.0, 0.4), M['hull'], bevel=0.0)
    for i, y in enumerate((-4.3, -5.9, -7.6)):
        box(f'bayrack_{i}', (0, y, 1.2), (1.3, 1.1, 0.4), M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.05):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # guns beside the cockpit, neck with a thruster, forked shoulder, intake drum
        box(f'nosegun_{n}', (s * 1.65, 9.4, 0.8), (0.2, 3.0, 0.2), M['nozzle'], bevel=0.0)
        box(f'nosegunbody_{n}', (s * 1.65, 8.7, 0.8), (0.6, 1.3, 0.4), M['dark'], bevel=0.0)
        part('neck', [(1.15, 8.0), (1.7, 8.0), (1.8, 4.0), (0.9, 4.0), (0.9, 6.7)], 0.3, 1.6, 'hull')
        cyl(f'thruster_{n}', (s * 1.3, 5.7, 1.7), 0.27, 0.2, M['nozzle'], axis='Z', verts=14, bevel=0.0)
        part('prong_in', [(2.1, 7.9), (2.3, 7.9), (2.7, 6.5), (2.6, 5.0), (2.2, 4.0), (1.8, 4.0), (1.7, 7.4)], 0.2, 1.3, 'hull')
        part('prong_out', [(2.7, 6.5), (3.1, 6.6), (4.7, 4.5), (4.8, 1.8), (4.4, 1.8), (4.4, 3.9), (3.4, 5.0), (2.6, 5.0)], 0.2, 1.2, 'hull')
        part('intakedrum', [(2.2, 4.0), (4.4, 4.0), (4.4, 2.0), (2.4, 2.0)], 0.0, 1.0, 'nozzle')
        # body plates between intake and bay, dark panel, slot, tail blade
        part('body_in', [(0.9, 4.0), (2.2, 4.0), (2.4, 2.0), (2.6, 0.0), (1.6, -2.1), (1.2, -1.7), (1.0, 0.2), (0.7, 1.6), (0.9, 3.4)], 0.4, 1.8, 'hull')
        part('body_out', [(2.4, 2.0), (4.4, 2.0), (4.3, -0.2), (3.3, -2.8), (1.6, -2.8), (1.6, -2.1), (2.6, 0.0)], 0.4, 1.7, 'hull')
        part('body_aft', [(1.6, -2.8), (3.3, -2.8), (3.5, -5.0), (3.7, -9.2), (3.2, -9.8), (2.8, -10.6), (2.7, -8.8), (2.3, -7.0), (1.5, -5.4)], 0.3, 1.5, 'hull')
        box(f'bodypanel_{n}', (s * 2.4, -4.3, 1.55), (1.3, 1.9, 0.15), M['dark'], bevel=0.0)
        box(f'bodyslot_{n}', (s * 2.95, -7.0, 1.55), (0.35, 2.4, 0.15), M['nozzle'], bevel=0.0)
        part('blade', [(1.0, 0.2), (1.2, -1.7), (1.6, -2.1), (1.5, -5.4), (2.3, -7.0), (2.8, -9.0), (2.7, -11.0), (2.0, -12.0), (1.4, -10.8), (1.0, -8.8)], 0.4, 2.2, 'hull')
        # wing root in two plates, strake, wing with its flap in three pieces, stabiliser, wing gun
        part('root_fore', [(4.4, 2.0), (4.8, 2.0), (6.4, 0.6), (7.1, -0.4), (7.2, -1.8), (5.8, -3.2), (4.3, -0.2)], 0.3, 1.3, 'hull')
        part('rootrib', [(5.0, 0.2), (6.2, -1.0), (5.8, -2.1), (4.6, -0.6)], 1.3, 1.45, 'dark', 0.0)
        part('root_aft', [(4.3, -0.2), (5.8, -3.2), (5.4, -4.5), (4.4, -5.2), (4.1, -6.2), (3.7, -9.2), (3.5, -5.0), (3.3, -2.8)], 0.3, 1.2, 'hull')
        part('strake', [(5.8, 2.9), (8.1, -0.3), (8.2, -1.2), (7.2, -1.8), (6.7, -1.4), (6.5, -0.2), (5.8, 0.8)], 0.2, 0.9, 'hull')
        part('strakeedge', [(5.8, 2.9), (8.1, -0.3), (7.6, -0.3), (5.8, 2.2)], 0.9, 1.1, 'dark', 0.0)
        part('wing', [(5.6, -3.2), (7.1, -1.9), (7.6, -2.1), (12.4, -8.0), (12.1, -8.8), (6.4, -4.0), (5.3, -4.5)], 0.3, 0.9, 'hull')
        for i, (a, b) in enumerate(((0.0, 0.32), (0.32, 0.64), (0.64, 1.0))):
            f0 = [(6.4 + (12.0 - 6.4) * t, -4.0 + (-8.7 + 4.0) * t) for t in (a, b)]
            f1 = [(5.8 + (11.7 - 5.8) * t, -5.0 + (-9.3 + 5.0) * t) for t in (b, a)]
            part(f'flap{i}', f0 + f1, 0.3, 0.7, 'dark', 0.0)
        part('stabiliser', [(4.0, -6.8), (4.7, -7.6), (4.8, -8.6), (4.4, -9.0), (3.6, -9.2)], 0.0, 0.5, 'dark')
        box(f'winggun_{n}', (s * 5.3, 2.7, 0.7), (0.2, 2.6, 0.2), M['nozzle'], bevel=0.0)
        box(f'winggunbody_{n}', (s * 5.4, 1.7, 0.7), (0.6, 1.2, 0.4), M['dark'], bevel=0.0)
    sides(side)
    return {'length': 24.0, 'span': 24.8}


def aegs_avenger(M):
    """Aegis Avenger, 20 m, smooth arrowhead hull with a dark edge all round, cockpit and neck on the centre line, two
    folded dorsal fins behind the neck, long tapering spine, tail fins and flaps at the straight trailing edge."""
    prism('edge', mirror_x([(0, 9.6), (0.4, 9.5), (1.2, 8.0), (1.7, 6.5), (2.1, 5.0), (2.5, 3.9), (3.6, 2.6), (4.15, 1.9), (5.1, 0.0), (6.1, -2.0), (6.7, -3.4), (7.15, -4.1),
                            (7.15, -6.2), (6.8, -7.0), (5.2, -7.6), (3.4, -8.3), (2.2, -8.6), (1.8, -9.2), (1.5, -10.0), (0, -10.05)]), 0.0, 0.7, M['dark'], bevel=0.08)
    prism('canopyframe', mirror_x([(0, 8.7), (0.3, 8.6), (0.8, 7.4), (0.8, 2.4), (0.5, 2.0), (0, 2.0)]), 0.6, 1.9, M['hull'], bevel=0.06)
    prism('canopy', mirror_x([(0, 8.4), (0.35, 8.0), (0.6, 7.2), (0.6, 6.2), (0, 6.2)]), 1.9, 2.4, M['glass'], bevel=0.06)
    prism('canopywindow', mirror_x([(0, 6.0), (0.6, 6.0), (0.5, 5.3), (0, 5.0)]), 1.9, 2.2, M['glass'], bevel=0.04)
    box('neckhatch', (0, 3.9, 1.95), (0.7, 1.0, 0.15), M['dark'], bevel=0.0)
    prism('spineslot', mirror_x([(0, 2.0), (0.4, 2.0), (0.4, 0.0), (0, 0.0)]), 0.6, 1.5, M['nozzle'], bevel=0.0)
    prism('spine', mirror_x([(0, 0.2), (0.6, 0.2), (0.35, -5.4), (0, -6.0)]), 0.6, 2.0, M['dark'], bevel=0.05)
    cyl('spinedome', (0, 0.0, 2.1), 0.3, 0.2, M['hull'], axis='Z', verts=14, bevel=0.0)
    prism('tail', mirror_x([(0, -8.6), (2.1, -8.5), (1.8, -9.1), (1.4, -9.7), (0, -9.8)]), 0.6, 1.0, M['nozzle'], bevel=0.05)
    box('tailslot', (0, -7.9, 1.5), (0.4, 2.2, 0.3), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.05):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # front hull beside the neck, wing plate, wing tip
        part('front', [(0.3, 8.7), (1.0, 7.6), (1.5, 6.0), (1.9, 4.4), (3.2, 2.7), (3.8, 1.9), (0.9, 1.9), (0.8, 7.4)], 0.5, 1.3, 'hull')
        cyl(f'thruster_{n}', (s * 1.2, 4.9, 1.4), 0.24, 0.2, M['nozzle'], axis='Z', verts=14, bevel=0.0)
        part('wing', [(0.8, 1.9), (3.8, 1.9), (5.7, -2.0), (6.2, -3.4), (5.9, -5.4), (5.1, -6.7), (3.3, -6.7), (3.1, -4.4), (2.9, -4.4), (2.9, 0.4)], 0.5, 1.2, 'hull')
        part('tip', [(6.2, -3.4), (6.8, -4.2), (6.8, -6.1), (6.4, -6.7), (5.1, -6.7), (5.9, -5.4)], 0.5, 1.0, 'hull')
        # folded dorsal fin, body plate, tail fin, thruster
        part('finfold', [(0.7, 2.0), (2.8, 0.7), (2.8, -1.3), (0.6, 0.2)], 1.2, 2.2, 'dark')
        part('finfoldedge', [(2.45, 0.9), (2.8, 0.7), (2.8, -1.3), (2.45, -1.05)], 2.2, 2.3, 'nozzle', 0.0)
        part('body', [(0.6, 0.2), (2.8, -1.3), (2.8, -4.3), (3.2, -4.6), (3.3, -7.9), (2.3, -8.3), (1.5, -5.0), (1.0, -6.0), (0.35, -6.0), (0.35, -5.4)], 0.5, 1.6, 'hull')
        part('bodyseam', [(0.55, -0.6), (1.2, -0.6), (1.0, -6.0), (0.35, -6.0)], 1.6, 1.75, 'hull', 0.0)
        part('tailfin', [(1.3, -4.9), (1.6, -5.0), (2.3, -8.3), (2.0, -8.7), (1.5, -6.6)], 1.2, 2.4, 'dark')
        part('tailplate', [(0.25, -6.0), (1.0, -6.0), (1.5, -6.6), (2.0, -8.7), (0.25, -8.7)], 0.5, 1.4, 'hull')
        box(f'tailhatch_{n}', (s * 0.9, -8.0, 1.45), (0.8, 1.2, 0.15), M['hull'], bevel=0.0)
        cyl(f'thruster_aft_{n}', (s * 2.65, -6.6, 1.65), 0.24, 0.2, M['nozzle'], axis='Z', verts=14, bevel=0.0)
        part('flap', [(3.4, -6.7), (5.1, -6.7), (5.1, -7.5), (3.4, -8.1)], 0.5, 0.9, 'dark')
    sides(side)
    return {'length': 20.0, 'span': 14.3}


def aegs_eclipse(M):
    """Aegis Eclipse, 20 m, stealth bomber. Flying wing of large facets with an open diamond in each half, slim cockpit
    ridge, long bomb bay door between two rows of slits, engine nacelles and folded outer panels."""
    prism('base', mirror_x([(0, 9.0), (1.0, 7.4), (3.0, 5.0), (5.2, 0.8), (3.9, -1.8), (3.7, -3.9), (3.4, -4.4), (3.0, -8.0), (2.2, -9.2), (1.2, -9.0), (0, -9.0)]), 0.0, 0.7, M['dark'], bevel=0.05)
    prism('nose', mirror_x([(0, 9.95), (0.9, 9.0), (0.6, 8.2), (0, 8.4)]), 0.2, 1.0, M['hull'], bevel=0.04)
    prism('ridge', mirror_x([(0, 8.8), (0.35, 8.6), (0.9, 7.0), (1.1, 5.4), (1.2, 2.6), (0.6, 2.0), (0, 2.0)]), 0.5, 2.0, M['hull'], bevel=0.05)
    prism('canopy', mirror_x([(0, 8.4), (0.4, 8.3), (0.75, 7.2), (0, 7.2)]), 2.0, 2.4, M['glass'], bevel=0.05)
    prism('ridgewell', mirror_x([(0, 5.4), (0.5, 5.4), (0.6, 3.6), (0.3, 2.6), (0, 2.6)]), 2.0, 2.15, M['dark'], bevel=0.0)
    # centre body: dark well with the bay door on it, grille, exhaust
    prism('baywell', mirror_x([(0, 2.0), (0.6, 1.8), (1.5, -2.2), (0.9, -7.8), (0, -7.8)]), 0.6, 1.5, M['dark'], bevel=0.0)
    prism('baydoor', mirror_x([(0, -0.3), (0.5, -0.3), (1.0, -2.2), (0.6, -6.0), (0, -6.0)]), 1.5, 2.0, M['hull'], bevel=0.05)
    box('baygrille', (0, 0.5, 1.6), (0.9, 0.9, 0.3), M['nozzle'], bevel=0.0)
    box('taildeck', (0, -7.3, 1.7), (1.4, 1.2, 0.4), M['hull'], bevel=0.04)
    prism('exhaust', mirror_x([(0, -8.0), (1.8, -8.2), (2.0, -9.7), (1.2, -9.95), (0, -9.95)]), 0.2, 0.9, M['nozzle'], bevel=0.04)
    box('exhaustslats', (0, -9.0, 1.0), (1.1, 0.8, 0.2), M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.05):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # front facets beside the ridge, dark fold, large intake facet with its lip
        part('front', [(0.9, 9.0), (1.7, 8.6), (1.9, 7.6), (0.75, 7.6), (0.6, 8.2)], 0.2, 0.9, 'hull')
        part('front_aft', [(0.75, 7.6), (1.9, 7.6), (2.3, 6.8), (3.6, 5.8), (2.0, 2.2), (1.2, 2.6), (1.1, 5.4), (0.9, 7.0)], 0.2, 1.3, 'hull')
        part('fold', [(3.6, 5.8), (4.1, 5.4), (2.9, 3.4), (2.6, 2.0), (2.0, 2.2)], 0.2, 0.8, 'nozzle', 0.0)
        part('intakefacet', [(4.1, 5.4), (6.3, 3.6), (4.8, 1.0), (3.6, 1.7), (2.9, 3.4)], 0.2, 1.4, 'hull')
        part('lip_in', [(1.0, 2.4), (1.4, 2.5), (2.2, 2.0), (1.6, 1.7)], 1.0, 1.7, 'dark')
        part('lip_out', [(3.6, 1.7), (4.8, 1.0), (4.6, 0.7), (3.5, 1.4)], 1.0, 1.6, 'dark')
        # wing facets in front of the diamond, middle plate, band behind the diamond with its stripes
        part('facet_fore', [(6.3, 3.6), (10.4, 0.2), (5.7, 0.2), (4.8, 1.0)], 0.2, 1.1, 'hull')
        cyl(f'thruster_{n}', (s * 7.9, 1.1, 1.2), 0.3, 0.2, M['nozzle'], axis='Z', verts=14, bevel=0.0)
        part('facet_aft', [(10.4, 0.2), (7.6, -2.2), (5.7, -3.9), (5.7, 0.2)], 0.2, 0.9, 'hull')
        part('wing_mid', [(10.4, 0.2), (11.9, -0.9), (11.9, -3.0), (10.2, -3.9), (7.6, -2.2)], 0.2, 0.7, 'hull')
        part('band', [(11.9, -3.0), (11.9, -4.8), (9.8, -6.3), (5.6, -9.0), (5.6, -4.9), (6.6, -6.0), (7.1, -6.0), (10.2, -3.9)], 0.2, 0.8, 'hull')
        part('bandstripes', [(5.8, -6.1), (7.0, -6.9), (9.5, -5.2), (9.5, -5.6), (7.0, -7.4), (5.8, -6.6)], 0.8, 0.95, 'dark', 0.0)
        # folded outer panel, wing tip
        part('panel', [(11.9, -0.9), (13.9, -2.45), (13.9, -8.5), (11.9, -9.4), (11.9, -4.8)], 0.0, 0.5, 'dark')
        part('paneltop', [(11.9, -1.9), (13.4, -3.0), (13.4, -7.8), (11.9, -9.4), (11.1, -9.4), (9.8, -8.4), (9.8, -6.3), (11.9, -4.8)], 0.0, 1.0, 'hull')
        part('tip', [(13.9, -2.45), (17.75, -5.4), (17.85, -6.6), (15.2, -8.0), (14.8, -8.5), (13.9, -8.3)], 0.0, 0.6, 'hull')
        box(f'tiphatch_{n}', (s * 14.5, -6.4, 0.65), (0.4, 1.7, 0.15), M['dark'], bevel=0.0)
        # engine nacelle with vent and exhaust, body flank with the slits, dark side blade
        part('nacelle', [(3.5, 1.4), (4.8, 1.0), (5.9, 0.2), (5.8, -9.0), (4.4, -9.7), (3.8, -9.3), (3.8, -4.0), (3.5, -1.8), (3.0, 0.0)], 0.2, 1.7, 'hull')
        part('nacellevent', [(4.7, -1.8), (5.3, -1.8), (5.5, -3.0), (4.4, -3.0)], 1.7, 1.85, 'dark', 0.0)
        part('nacelleband', [(4.1, -3.6), (5.8, -4.3), (5.8, -4.7), (4.1, -4.0)], 1.7, 1.85, 'dark', 0.0)
        part('nacelleexhaust', [(4.2, -5.6), (5.5, -6.6), (5.4, -8.2), (4.3, -8.2)], 1.7, 1.85, 'nozzle', 0.0)
        part('flank', [(0.6, 2.0), (1.6, 1.7), (2.2, 2.0), (3.0, 0.0), (3.3, -1.8), (3.0, -3.6), (2.4, -7.6), (3.0, -8.0), (2.0, -9.6), (1.6, -8.2), (0.9, -7.8), (1.5, -2.2)], 0.3, 1.9, 'hull')
        part('flankslits', [(1.35, 1.8), (1.65, 1.6), (2.1, -2.2), (1.4, -8.0), (1.1, -7.9), (1.75, -2.2)], 1.9, 2.05, 'dark', 0.0)
        part('blade', [(3.0, -3.6), (3.7, -5.4), (3.3, -7.8), (2.9, -7.4), (2.4, -7.6)], 0.2, 1.4, 'dark')
    sides(side)
    return {'length': 20.0, 'span': 35.9}


def aegs_vanguard(M):
    """Aegis Vanguard, 38.5 m, heavy fighter. Slender cockpit fuselage with the nose guns, turret well behind it, two
    long engine booms with open intakes, thin forward-set wings and splayed tail fins at the ends of the booms."""
    box('nosegun', (0, 18.4, 1.0), (0.3, 1.8, 0.3), M['nozzle'], bevel=0.0)
    box('nosegunbody', (0, 17.7, 1.0), (0.8, 1.4, 0.6), M['dark'], bevel=0.0)
    prism('fuselagebase', mirror_x([(0, 12.0), (2.0, 12.0), (4.2, 9.9), (4.8, 8.0), (4.8, -0.2), (2.6, -0.2), (1.4, -6.0), (0, -6.0)]), 0.1, 1.0, M['dark'], bevel=0.0)
    prism('fuselage', mirror_x([(0, 17.6), (0.35, 17.6), (1.0, 16.2), (1.6, 13.6), (1.7, 9.0), (1.9, 6.0), (1.9, 2.0), (1.2, 0.6), (0, 0.6)]), 0.2, 2.6, M['hull'], bevel=0.12)
    prism('canopy', mirror_x([(0, 16.4), (0.35, 16.3), (0.75, 14.7), (0.7, 14.0), (0, 14.0)]), 2.6, 3.3, M['glass'], bevel=0.08)
    prism('canopyback', mirror_x([(0, 14.0), (0.9, 14.0), (0.5, 12.6), (0, 12.6)]), 2.6, 3.0, M['hull'], bevel=0.06)
    box('necksquare', (0, 12.1, 2.65), (0.9, 0.7, 0.2), M['nozzle'], bevel=0.0)
    prism('neckplate', mirror_x([(0, 11.7), (1.5, 11.7), (1.3, 8.0), (0, 8.0)]), 2.6, 2.8, M['hull'], bevel=0.05)
    prism('neckhatch', mirror_x([(0, 11.0), (0.35, 11.0), (0.6, 9.8), (0.3, 8.6), (0, 8.6)]), 2.8, 2.95, M['dark'], bevel=0.0)
    prism('turretwell', mirror_x([(0, 7.6), (1.0, 7.5), (1.35, 6.8), (1.35, 3.0), (0.5, 1.3), (0, 1.3)]), 2.6, 2.8, M['nozzle'], bevel=0.0)
    prism('turret', mirror_x([(0, 7.2), (0.5, 7.2), (0.85, 6.4), (0.85, 5.0), (0.45, 4.3), (0.35, 1.8), (0, 1.8)]), 2.8, 3.8, M['hull'], bevel=0.08)
    box('turretglass', (0, 6.5, 3.9), (0.9, 0.9, 0.3), M['glass'], bevel=0.05)
    prism('tailspine', mirror_x([(0, 0.6), (0.55, 0.6), (0.55, -8.1), (0.4, -8.6), (0, -8.6)]), 0.4, 2.8, M['hull'], bevel=0.08)
    box('tailslot', (0, -6.6, 2.85), (0.5, 2.4, 0.2), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.08):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # shoulder with its slot and panel, rear fuselage flank, link to the boom
        part('shoulder', [(1.6, 13.0), (2.1, 13.0), (2.4, 12.0), (4.0, 10.2), (4.3, 8.4), (4.6, 5.6), (4.1, 4.4), (3.4, 4.4), (2.6, 6.2), (1.9, 6.0), (1.7, 9.0)], 0.2, 2.0, 'hull')
        box(f'shoulderslot_{n}', (s * 2.0, 9.5, 2.05), (0.3, 1.7, 0.2), M['nozzle'], bevel=0.0)
        part('shoulderpanel', [(2.7, 11.2), (3.9, 9.9), (3.9, 8.8), (2.8, 9.2)], 2.0, 2.15, 'dark', 0.0)
        part('flank', [(1.9, 6.0), (2.6, 6.2), (3.3, 4.4), (2.9, 1.4), (2.6, -1.0), (2.1, -4.8), (1.7, -6.8), (1.3, -8.1), (0.55, -8.1), (0.55, 0.6), (1.2, 0.6), (1.9, 2.0)], 0.3, 2.4, 'hull')
        part('flankpanel', [(2.1, 5.4), (2.5, 5.4), (3.0, 4.2), (2.6, 1.4), (2.1, 2.2)], 2.4, 2.55, 'dark', 0.0)
        for i, y in enumerate((-2.6, -4.8)):
            box(f'flankvent{i}_{n}', (s * 1.1, y, 2.45), (0.3, 0.9, 0.2), M['nozzle'], bevel=0.0)
        part('flankside', [(2.7, -0.2), (2.9, -1.2), (2.6, -3.6), (2.0, -4.6), (2.4, -2.6)], 0.2, 1.2, 'dark', 0.0)
        part('link', [(3.3, 4.4), (4.6, 4.6), (4.6, -0.3), (2.8, -0.3), (2.9, 1.4)], 0.2, 1.6, 'dark')
        # engine boom: intake head, long middle with a hexagonal hatch, dark inner wall
        part('boom_fore', [(4.2, 10.6), (4.7, 11.3), (6.4, 11.3), (6.8, 10.6), (7.1, 8.0), (7.1, 5.6), (4.6, 5.6), (4.3, 8.4)], 0.0, 2.4, 'hull', 0.1)
        box(f'boomintake_{n}', (s * 5.75, 9.7, 2.45), (1.1, 2.0, 0.2), M['nozzle'], bevel=0.0)
        box(f'boomvents_{n}', (s * 5.85, 6.8, 2.45), (1.5, 0.8, 0.2), M['dark'], bevel=0.0)
        part('boom_mid', [(4.6, 5.6), (7.1, 5.6), (7.2, 1.6), (7.8, 0.4), (7.7, -1.0), (7.0, -7.8), (5.2, -7.8), (5.1, -5.4), (4.6, 0.0)], 0.0, 2.6, 'hull', 0.1)
        part('boomhatch', [(5.4, 5.2), (6.5, 5.2), (7.0, 4.0), (6.3, 0.8), (5.6, 0.8), (5.0, 4.0)], 2.6, 2.8, 'hull', 0.04)
        part('boomhatch_in', [(5.55, 3.3), (6.35, 3.3), (6.1, 1.5), (5.8, 1.5)], 2.8, 2.95, 'dark', 0.0)
        part('boomstep', [(5.6, -4.6), (7.3, -4.6), (7.0, -7.8), (5.6, -7.8)], 2.6, 2.75, 'hull', 0.0)
        part('boom_in', [(3.8, -0.3), (4.9, -0.3), (5.5, -5.4), (5.5, -7.8), (4.1, -7.8), (3.9, -5.0)], 0.0, 1.2, 'nozzle')
        part('strut', [(2.7, -3.2), (2.1, -3.6), (2.1, -5.2), (3.8, -8.6), (4.2, -7.8)], 0.0, 0.8, 'dark', 0.0)
        # rear of the boom: clamp, engine, nozzle, tail fin in two plates
        part('boom_aft', [(3.9, -7.8), (7.0, -7.8), (6.9, -9.4), (6.6, -10.6), (6.5, -13.5), (4.0, -13.5), (3.3, -10.4), (3.6, -8.4)], 0.0, 2.2, 'hull', 0.1)
        part('boomridge', [(5.1, -7.8), (6.4, -7.8), (6.3, -12.0), (5.0, -12.0)], 2.2, 2.4, 'hull', 0.04)
        box(f'boomslot_{n}', (s * 5.75, -9.6, 2.45), (0.3, 1.9, 0.2), M['nozzle'], bevel=0.0)
        part('clamp', [(3.1, -9.8), (3.6, -8.2), (4.1, -8.2), (3.9, -10.0)], 0.0, 1.8, 'dark', 0.0)
        part('nozzle', [(4.0, -13.5), (6.6, -13.5), (6.6, -15.8), (6.2, -16.7), (5.2, -16.7), (4.3, -15.2)], 0.2, 1.6, 'dark')
        part('sidepod', [(7.0, -7.8), (7.6, -8.4), (7.8, -9.8), (7.6, -11.0), (6.9, -9.4)], 0.0, 1.4, 'dark', 0.0)
        part('fin_in', [(6.9, -9.4), (8.3, -13.4), (8.5, -18.6), (8.2, -18.4), (7.6, -16.6), (7.2, -18.5), (6.6, -15.8), (6.2, -13.4), (6.2, -10.0)], 0.4, 1.2, 'dark', 0.04)
        part('fin_out', [(6.9, -9.4), (7.9, -11.4), (11.0, -16.1), (11.0, -17.5), (8.8, -19.3), (8.5, -18.6), (8.3, -13.4)], 0.4, 1.8, 'hull', 0.04)
        # wing root with its bracket, hinge, wing with the flap in three pieces
        part('root', [(6.8, 8.0), (7.1, 7.9), (9.4, 5.9), (9.6, 4.2), (9.3, 1.4), (7.9, 0.6), (6.8, 0.6)], 0.2, 1.8, 'hull')
        part('bracket', [(7.9, 4.6), (9.2, 4.6), (9.1, 1.9), (8.2, 1.3), (7.8, 1.8)], 1.8, 2.0, 'hull', 0.04)
        box(f'bracketslot_{n}', (s * 8.4, 3.2, 2.05), (0.3, 1.6, 0.2), M['nozzle'], bevel=0.0)
        part('hinge', [(9.5, 4.2), (10.3, 4.2), (10.3, 1.2), (9.9, 0.7), (9.3, 1.4)], 0.2, 1.3, 'dark')
        part('wing', [(10.1, 4.3), (18.5, 0.3), (18.4, -0.6), (10.1, 2.0)], 0.4, 1.0, 'hull')
        for i, (a, b) in enumerate(((0.0, 0.32), (0.32, 0.62), (0.62, 1.0))):
            f0 = [(10.3 + 8.0 * t, 2.2 - 2.6 * t) for t in (a, b)]
            f1 = [(10.3 + 7.9 * t, 0.5 - 2.0 * t) for t in (b, a)]
            part(f'flap{i}', f0 + f1, 0.4, 0.8, 'dark', 0.0)
    sides(side)
    return {'length': 38.5, 'span': 36.9}


def aegs_redeemer(M):
    """Aegis Redeemer, 51 m, gunship. Tapering cockpit nose with two ball domes on each cheek, dorsal turret in a round
    well, broad shoulders with intakes, one large engine drum on each side, slim tail boom with swept fins and end plates."""
    prism('hull', mirror_x([(0, 25.0), (0.6, 24.8), (2.6, 20.0), (3.1, 17.0), (3.2, 13.6), (3.9, 11.6), (6.4, 9.2), (6.4, 4.6), (5.4, 1.6), (5.3, -2.4), (5.0, -5.6), (2.6, -7.5),
                            (2.2, -10.0), (1.9, -15.0), (1.9, -21.4), (0, -21.4)]), 0.0, 1.8, M['dark'], bevel=0.1)
    # cockpit, roof strip with vent and hatch
    prism('nosecap', mirror_x([(0, 25.5), (0.5, 25.3), (1.2, 23.6), (1.3, 21.4), (0, 21.4)]), 1.0, 3.2, M['hull'], bevel=0.1)
    prism('canopy', mirror_x([(0, 24.9), (0.4, 24.7), (0.9, 22.4), (0.9, 21.4), (0.35, 22.4), (0, 22.6)]), 3.2, 3.7, M['glass'], bevel=0.05)
    prism('roofdiamond', mirror_x([(0, 21.4), (0.9, 21.4), (0.4, 19.6), (0, 19.6)]), 1.0, 3.9, M['hull'], bevel=0.08)
    prism('roof', mirror_x([(0, 19.6), (0.6, 19.6), (1.1, 14.6), (1.1, 11.4), (0, 11.4)]), 1.0, 3.6, M['hull'], bevel=0.1)
    box('roofslot', (0, 17.4, 3.7), (0.6, 2.2, 0.2), M['dark'], bevel=0.0)
    box('roofvent', (0, 12.1, 3.7), (1.5, 0.8, 0.3), M['nozzle'], bevel=0.0)
    prism('deck', mirror_x([(0, 11.4), (3.4, 11.4), (3.2, 8.2), (3.2, 5.6), (2.0, 6.4), (1.2, 7.2), (0, 7.5)]), 1.0, 3.8, M['hull'], bevel=0.12)
    box('deckhatch', (0, 10.4, 3.9), (1.5, 1.2, 0.2), M['dark'], bevel=0.0)
    # dorsal turret in its well
    prism('well', mirror_x([(0, 7.5), (1.2, 7.2), (2.0, 6.4), (2.6, 4.0), (2.6, -4.2), (0, -4.2)]), 1.4, 2.4, M['nozzle'], bevel=0.0)
    prism('turret', mirror_x([(0, 5.6), (0.6, 4.8), (0.9, 2.6), (1.15, 0.0), (0.8, -2.2), (0.35, -3.9), (0, -4.0)]), 2.4, 4.8, M['hull'], bevel=0.12)
    prism('turretglass', mirror_x([(0, 2.2), (0.6, 1.8), (0.65, 0.0), (0.3, -1.4), (0, -1.4)]), 4.8, 5.2, M['glass'], bevel=0.05)
    # tail boom
    prism('collar', mirror_x([(0, -4.2), (2.6, -4.2), (3.0, -4.8), (2.6, -5.6), (1.2, -5.0), (0, -5.0)]), 1.0, 4.0, M['hull'], bevel=0.1)
    prism('boom', mirror_x([(0, -5.0), (1.2, -5.0), (1.2, -17.8), (0, -17.8)]), 1.0, 3.6, M['hull'], bevel=0.12)
    box('boomhatch', (0, -16.8, 3.7), (0.9, 1.6, 0.2), M['dark'], bevel=0.0)
    prism('ramp', mirror_x([(0, -17.8), (0.7, -17.8), (1.2, -21.8), (0, -21.8)]), 1.0, 2.4, M['nozzle'], bevel=0.0)
    box('rampbar', (0, -19.4, 2.6), (1.7, 0.5, 0.4), M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.08):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # nose cheek with the two ball domes
        part('cheek', [(0.5, 25.3), (1.1, 23.9), (1.8, 22.3), (2.6, 20.3), (3.1, 17.4), (3.3, 13.6), (3.8, 12.0), (3.4, 11.4), (1.1, 11.4), (1.1, 14.6), (0.6, 19.6), (0.9, 21.4), (1.3, 21.4), (1.2, 23.6)],
             0.6, 2.8, 'hull', 0.1)
        for i, y in enumerate((16.3, 13.4)):
            cyl(f'dome{i}_{n}', (s * 2.1, y, 3.0), 0.95, 0.6, M['hull'], axis='Z', verts=20, bevel=0.0)
            cyl(f'domecap{i}_{n}', (s * 2.3, y, 3.4), 0.45, 0.3, M['dark'], axis='Z', verts=16, bevel=0.0)
        # shoulder, side plate with two intakes, rear side plate, thruster
        part('shoulder', [(3.4, 11.4), (3.8, 12.0), (6.6, 9.2), (6.6, 7.4), (3.6, 9.9)], 0.6, 3.4, 'hull')
        part('sideplate', [(3.4, 11.4), (3.6, 9.9), (6.6, 7.4), (6.4, 4.6), (5.5, 1.8), (5.5, 0.4), (3.0, 0.4), (3.2, 5.6), (3.2, 8.2)], 0.6, 3.0, 'hull')
        part('intake_fore', [(3.5, 7.9), (4.0, 7.6), (4.6, 5.6), (3.5, 5.2)], 3.0, 3.2, 'nozzle', 0.0)
        part('intake_aft', [(3.6, 4.5), (4.0, 4.3), (4.6, 1.2), (3.6, 1.8)], 3.0, 3.2, 'nozzle', 0.0)
        part('sidepanel', [(5.1, 7.4), (6.0, 6.8), (5.9, 4.8), (5.2, 2.2), (4.9, 2.2), (5.1, 4.8)], 3.0, 3.15, 'dark', 0.0)
        part('rearplate', [(3.0, 0.4), (5.5, 0.4), (5.4, -2.4), (5.2, -5.4), (4.7, -6.4), (2.6, -7.6), (3.0, -4.8), (2.6, -4.2), (2.6, 0.4)], 0.6, 2.8, 'hull')
        cyl(f'thruster_{n}', (s * 4.8, -5.2, 2.9), 0.4, 0.3, M['dark'], axis='Z', verts=16, bevel=0.0)
        part('lowernozzle', [(2.7, -7.2), (4.7, -6.2), (4.3, -8.6), (3.1, -8.7)], 0.2, 1.4, 'nozzle')
        # turret guns
        box(f'turretgun_{n}', (s * 1.7, 4.0, 3.2), (0.6, 3.8, 0.6), M['nozzle'], bevel=0.0)
        box(f'turretgunbody_{n}', (s * 1.75, 0.2, 3.2), (0.9, 3.6, 0.9), M['dark'], bevel=0.05)
        # pylon, joint disc, engine drum with its slot, intake ring and outer ring
        part('pylon', [(6.4, 8.2), (7.5, 8.1), (7.9, 6.6), (7.6, 4.0), (7.8, 0.6), (6.9, 0.2), (6.8, -1.0), (5.4, -1.6), (5.4, 1.8), (6.4, 4.6)], 0.2, 2.0, 'dark')
        part('joint', [(7.2, 5.4), (8.4, 6.0), (8.8, 6.0), (8.8, 2.2), (7.8, 2.2), (7.2, 3.2)], 0.4, 2.6, 'nozzle')
        part('drum', [(8.4, 6.2), (8.9, 7.0), (11.0, 7.0), (11.3, 6.0), (11.2, 1.6), (11.2, 0.0), (8.7, 0.0), (8.7, 1.4), (8.4, 2.4)], 0.0, 3.8, 'hull', 0.1)
        part('drumband', [(9.3, 5.4), (9.6, 7.0), (10.4, 7.0), (10.7, 5.4), (10.5, 3.2), (9.5, 3.2)], 3.8, 4.0, 'dark', 0.0)
        part('drumring', [(11.2, 6.2), (11.7, 5.6), (11.7, 2.0), (11.2, 1.6)], 0.4, 2.4, 'dark')
        part('engine', [(8.7, 0.0), (11.2, 0.0), (10.9, -9.4), (8.95, -9.4)], 0.0, 3.4, 'hull', 0.1)
        box(f'engineslot_{n}', (s * 9.95, -3.4, 3.5), (0.6, 6.8, 0.3), M['nozzle'], bevel=0.0)
        box(f'enginevent_{n}', (s * 9.95, -8.3, 3.5), (1.0, 1.4, 0.2), M['dark'], bevel=0.0)
        part('enginetail', [(8.95, -9.4), (10.9, -9.4), (10.8, -11.2), (10.5, -12.3), (9.4, -12.3), (9.05, -11.2)], 0.2, 3.0, 'dark')
        # tail boom side, tail root, fin with its flap in two pieces, end plate
        part('boomside', [(1.2, -5.0), (2.6, -5.6), (2.5, -7.7), (2.3, -10.0), (2.0, -14.8), (1.6, -15.8), (1.2, -17.8)], 0.8, 3.0, 'hull')
        part('tailroot', [(1.6, -15.6), (2.2, -16.8), (2.5, -18.0), (2.5, -21.3), (1.9, -21.7), (1.2, -21.8), (0.7, -17.8), (1.2, -17.8)], 0.6, 3.2, 'hull')
        part('fin', [(2.2, -17.0), (7.0, -21.8), (6.9, -22.8), (2.3, -20.2)], 1.0, 1.8, 'hull')
        part('finflap_in', [(2.3, -19.8), (4.5, -21.1), (4.4, -23.1), (2.3, -21.8)], 1.0, 1.5, 'dark', 0.0)
        part('finflap_out', [(4.5, -21.1), (6.9, -22.4), (6.7, -24.6), (4.4, -23.1)], 1.0, 1.5, 'dark', 0.0)
        part('endplate', [(6.8, -21.6), (7.15, -21.9), (7.15, -25.5), (6.85, -25.5)], 0.0, 3.6, 'hull', 0.0)
    sides(side)
    return {'length': 51.0, 'span': 23.6}


def aegs_retaliator(M):
    """Aegis Retaliator, 70 m, heavy bomber. Long nose that widens to the shoulders with small canards, narrow waist,
    layered spine with its long skylight, turret housings, twin torpedo tubes, swept wings and splayed tail fins."""
    prism('keel', mirror_x([(0, 24.0), (2.0, 18.0), (2.6, 0.0), (2.0, -16.0), (0, -26.0)]), -4.0, 0.6, M['dark'], bevel=0.4, top_inset=-0.4)
    prism('hull', mirror_x([(0, 34.4), (0.8, 34.0), (2.4, 31.6), (5.0, 27.0), (8.2, 24.0), (8.6, 17.6), (5.2, 4.2), (5.3, -0.6), (7.0, -5.2), (8.2, -10.0), (8.2, -17.2), (6.6, -18.4),
                            (4.4, -19.8), (2.2, -20.4), (2.0, -24.0), (0, -24.0)]), 0.0, 2.6, M['dark'], bevel=0.2)
    # nose and spine, from the canopy to the tail
    prism('nosecap', mirror_x([(0, 35.0), (0.8, 34.3), (1.3, 32.6), (1.2, 30.0), (0, 30.0)]), 1.0, 4.4, M['hull'], bevel=0.15)
    prism('canopy', mirror_x([(0, 33.4), (0.5, 33.3), (0.8, 31.6), (0.7, 30.2), (0, 30.2)]), 4.4, 5.0, M['glass'], bevel=0.08)
    prism('spine_fore', mirror_x([(0, 30.0), (0.9, 30.0), (1.4, 26.6), (1.6, 22.2), (1.0, 17.4), (0, 17.4)]), 1.0, 5.0, M['hull'], bevel=0.15)
    box('spineslot', (0, 27.2, 5.1), (0.7, 1.9, 0.2), M['nozzle'], bevel=0.0)
    prism('turret_fore', mirror_x([(0, 25.4), (0.9, 25.2), (1.1, 22.8), (0.8, 19.4), (0, 19.4)]), 5.0, 6.2, M['hull'], bevel=0.12)
    box('turret_fore_glass', (0, 20.8, 6.3), (1.0, 1.4, 0.3), M['glass'], bevel=0.0)
    prism('spine_mid', mirror_x([(0, 17.4), (1.0, 17.4), (1.0, 10.2), (0.6, 7.4), (0, 7.4)]), 1.0, 4.6, M['hull'], bevel=0.12)
    for i, y in enumerate((14.4, 12.0)):
        box(f'spinewindow{i}', (0, y, 4.7), (1.3, 1.6, 0.2), M['glass'], bevel=0.0)
    cyl('spinedome', (0, 6.2, 4.4), 1.25, 1.0, M['hull'], axis='Z', verts=24, bevel=0.0)
    box('spinebar', (0, 2.8, 4.2), (1.0, 3.8, 0.8), M['dark'], bevel=0.0)
    prism('bay', mirror_x([(0, 1.0), (1.8, 1.0), (1.9, -4.0), (1.7, -9.8), (0, -9.8)]), 1.0, 4.0, M['hull'], bevel=0.12)
    prism('skylight', mirror_x([(0, -1.4), (0.6, -1.6), (1.0, -5.0), (0.7, -9.2), (0, -9.2)]), 4.0, 4.6, M['glass'], bevel=0.05)
    prism('spine_aft', mirror_x([(0, -9.8), (0.9, -9.8), (0.8, -13.2), (0.5, -19.8), (0, -19.8)]), 1.0, 4.4, M['hull'], bevel=0.1)
    box('spine_aft_slot', (0, -15.8, 4.5), (0.6, 4.6, 0.2), M['nozzle'], bevel=0.0)
    prism('tail', mirror_x([(0, -19.8), (2.1, -20.2), (2.1, -25.0), (1.8, -31.0), (1.0, -33.7), (0, -33.7)]), 0.6, 4.0, M['hull'], bevel=0.15)
    prism('tailstep', mirror_x([(0, -21.4), (1.0, -21.4), (1.0, -29.6), (0.5, -32.6), (0, -32.6)]), 4.0, 4.3, M['hull'], bevel=0.05)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.1):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # nose side, cheek that widens to the shoulder with its recess, front torpedo tube, canard
        part('noseside', [(1.3, 32.6), (2.2, 31.0), (3.7, 23.2), (2.3, 22.6), (1.6, 22.2), (1.4, 26.6), (0.9, 30.0), (1.2, 30.0)], 1.0, 4.2, 'hull')
        part('cheek', [(0.8, 34.3), (2.5, 31.8), (4.6, 27.7), (8.4, 24.5), (7.4, 23.8), (6.5, 22.2), (3.7, 23.2), (2.2, 31.0), (1.3, 32.6)], 0.6, 3.6, 'hull', 0.12)
        part('cheekrecess', [(3.9, 26.0), (4.8, 25.8), (6.9, 23.9), (6.0, 22.9), (4.4, 23.5)], 3.6, 3.8, 'dark', 0.0)
        box(f'tube_front_{n}', (s * 5.1, 30.0, 1.0), (1.4, 6.4, 1.4), M['hull'], bevel=0.1)
        box(f'tube_front_rail_{n}', (s * 5.1, 28.8, 0.6), (1.9, 4.0, 1.0), M['dark'], bevel=0.0)
        box(f'tube_front_slot_{n}', (s * 5.1, 28.8, 1.8), (0.5, 2.0, 0.2), M['dark'], bevel=0.0)
        part('canard', [(8.4, 23.4), (13.7, 25.9), (13.6, 25.1), (8.7, 22.4)], 0.4, 1.0, 'hull', 0.04)
        part('canardflap', [(8.7, 22.4), (13.6, 25.1), (9.3, 21.5), (8.4, 21.7)], 0.4, 0.8, 'dark', 0.0)
        # shoulder plates: middle, outer, dark band, edge
        part('shoulder_mid', [(2.3, 22.6), (3.7, 23.2), (6.5, 22.2), (6.7, 21.0), (6.0, 20.2), (4.7, 17.0), (2.5, 16.8)], 0.8, 4.0, 'hull', 0.12)
        part('shoulderslot', [(5.4, 21.3), (5.8, 21.0), (5.1, 18.7), (4.7, 19.0)], 4.0, 4.2, 'nozzle', 0.0)
        part('shoulder_out', [(6.5, 22.2), (7.4, 23.8), (7.1, 19.4), (6.9, 15.6), (3.5, 14.6), (3.5, 16.8), (4.7, 17.0), (6.0, 20.2), (6.7, 21.0)], 0.6, 3.6, 'hull', 0.12)
        part('band', [(7.4, 23.8), (8.4, 17.0), (8.0, 15.4), (6.9, 15.6), (7.1, 19.4)], 0.6, 2.8, 'dark', 0.05)
        part('edge', [(7.4, 23.8), (8.4, 24.5), (8.7, 21.6), (8.8, 17.5), (5.3, 4.0), (5.0, 4.0), (6.9, 15.6), (8.0, 15.4), (8.4, 17.0)], 0.4, 3.0, 'hull')
        # waist with two layers, box rail beside the spine, dark channel
        part('waist', [(2.6, 16.8), (3.5, 16.8), (3.5, 14.6), (6.9, 15.6), (5.0, 4.0), (5.4, -0.5), (4.6, -10.2), (4.4, -17.4), (2.4, -17.4), (2.4, 9.8)], 0.6, 3.4, 'hull', 0.12)
        part('waiststrip', [(2.9, 15.4), (3.5, 14.6), (3.4, 4.0), (3.4, -16.6), (2.4, -17.4), (2.4, 9.8)], 3.4, 3.9, 'hull', 0.05)
        part('waistpanel', [(4.0, 3.6), (5.0, 3.6), (5.2, -0.6), (4.6, -9.0), (4.0, -9.0)], 3.4, 3.6, 'dark', 0.0)
        part('rail', [(1.0, 16.6), (2.4, 16.5), (2.6, 15.8), (2.3, 10.2), (1.0, 10.2)], 1.0, 4.8, 'hull')
        box(f'railslot_{n}', (s * 1.7, 13.4, 4.9), (0.6, 5.2, 0.2), M['nozzle'], bevel=0.0)
        part('channel', [(1.0, 10.2), (2.4, 10.2), (2.4, -19.0), (1.0, -19.8), (1.9, -9.8), (1.9, 1.0), (1.0, 5.0)], 0.6, 2.8, 'nozzle', 0.0)
        # rear flank, turret housing, dark strip beside it
        part('flank', [(5.4, -0.5), (7.2, -5.2), (7.5, -9.4), (6.8, -10.2), (4.6, -10.2), (5.0, -4.0)], 0.6, 3.8, 'hull', 0.12)
        part('turrethouse', [(4.6, -10.2), (6.8, -10.2), (7.5, -11.4), (7.5, -15.2), (7.0, -15.9), (4.3, -15.9), (4.3, -12.0)], 0.8, 5.0, 'hull', 0.15)
        cyl(f'turretball_{n}', (s * 5.8, -12.9, 5.2), 0.85, 0.8, M['glass'], axis='Z', verts=20, bevel=0.0)
        part('turretaft', [(4.3, -15.9), (7.0, -15.9), (5.9, -18.0), (4.8, -18.0)], 0.8, 4.4, 'hull')
        part('strip', [(7.2, -5.2), (8.2, -10.0), (8.4, -17.7), (7.8, -18.0), (7.0, -15.9), (7.5, -15.2), (7.5, -9.4)], 0.6, 3.6, 'dark', 0.05)
        # pylon in front of the wing with two blisters, twin torpedo tubes on their mount
        part('pylon_fore', [(6.9, -5.0), (7.2, -5.2), (10.6, -7.4), (11.1, -9.0), (7.4, -8.0)], 0.6, 3.2, 'hull')
        part('pylon_aft', [(7.4, -7.8), (11.0, -8.6), (11.7, -12.8), (8.3, -15.3), (7.8, -15.4), (7.6, -10.0)], 0.6, 2.6, 'hull')
        for i, (x, y) in enumerate(((8.7, -11.2), (9.8, -11.6))):
            box(f'blister{i}_{n}', (s * x, y, 2.8), (0.4, 4.2, 0.5), M['dark'], bevel=0.0)
        part('tubemount', [(6.6, -3.2), (11.0, -3.2), (11.8, -3.3), (12.1, -5.0), (12.1, -7.8), (11.7, -8.6), (11.7, -12.2), (10.8, -8.0), (7.0, -5.0)], 0.0, 1.6, 'dark', 0.05)
        for i, x in enumerate((7.8, 9.9)):
            box(f'tube{i}_{n}', (s * x, -0.3, 1.2), (1.45, 8.2, 1.6), M['hull'], bevel=0.1)
            box(f'tuberail{i}_{n}', (s * x, -1.2, 0.8), (1.9, 6.0, 1.0), M['dark'], bevel=0.0)
            box(f'tubeslot{i}_{n}', (s * x, -2.2, 2.1), (0.5, 4.0, 0.3), M['nozzle'], bevel=0.0)
        # main engine beside the tail, tail blade, tail fin in two plates
        part('engine', [(2.4, -17.4), (4.4, -17.4), (4.3, -20.0), (2.5, -20.0)], 0.4, 3.0, 'hull')
        part('enginenozzle', [(2.5, -20.0), (4.3, -20.0), (4.2, -22.0), (3.8, -23.4), (2.6, -25.5), (2.3, -23.0)], 0.2, 2.4, 'nozzle', 0.05)
        part('blade', [(4.8, -18.0), (5.9, -18.0), (6.5, -17.0), (6.6, -28.4), (6.4, -34.8), (5.6, -34.9), (5.1, -31.0), (4.7, -23.0)], 0.6, 3.4, 'hull')
        box(f'bladeslot_{n}', (s * 5.6, -23.4, 3.5), (0.4, 9.4, 0.2), M['dark'], bevel=0.0)
        part('fin_in', [(6.4, -17.2), (7.8, -18.0), (8.0, -21.4), (9.0, -25.0), (9.0, -32.9), (8.0, -28.9), (7.5, -32.0), (7.2, -31.8), (7.2, -30.0), (6.4, -28.4)], 0.6, 2.2, 'dark', 0.05)
        part('fin_out', [(7.8, -18.0), (8.4, -17.7), (8.5, -20.2), (12.9, -28.2), (12.9, -30.4), (9.9, -33.0), (9.0, -32.9), (9.0, -25.0), (8.0, -21.4)], 0.6, 2.8, 'hull', 0.05)
        # wing: leading edge, main plate, flap in four pieces
        part('wing', [(7.9, -15.0), (8.3, -15.0), (11.7, -12.5), (12.9, -14.0), (20.6, -27.6), (20.1, -28.2), (10.8, -17.4), (9.7, -18.7), (8.4, -17.7)], 0.8, 2.0, 'hull')
        part('wingedge', [(11.7, -12.4), (13.0, -13.9), (13.6, -14.0), (21.3, -27.0), (20.6, -27.6), (12.9, -14.0), (11.7, -12.8)], 0.8, 1.6, 'dark', 0.0)
        for i in range(4):
            a, b = i / 4, (i + 1) / 4
            f0 = [(10.8 + 9.5 * t, -16.8 - 11.0 * t) for t in (a, b)]
            f1 = [(9.5 + 9.8 * t, -19.5 - 9.6 * t) for t in (b, a)]
            part(f'flap{i}', f0 + f1, 0.8, 1.4, 'dark', 0.0)
    sides(side)
    return {'length': 70.0, 'span': 42.6}


def aegs_tiburon(M):
    """Aegis Tiburon, 121 m, corvette. Rounded bow with the long spinal gun in an open channel between two plated halves,
    ammunition racks beside the barrel, dark cheek fins, ribbed flanks, heavy side turrets with a gun that points
    forward; wings, engine pods and rear body as on the Hammerhead."""
    # channel with the spinal gun: muzzle block, red cradle, barrel with its rings
    prism('keel', mirror_x([(0, 46.0), (4.0, 38.0), (8.0, 8.0), (7.0, -16.0), (4.0, -42.0), (0, -48.0)]), -7.0, 1.0, M['dark'], bevel=0.5, top_inset=-0.4)
    prism('channel', mirror_x([(0, 58.4), (3.0, 58.4), (3.0, 31.0), (5.4, 26.0), (5.4, 8.0), (0, 8.0)]), 0.0, 3.0, M['nozzle'], bevel=0.0)
    prism('bowcap', mirror_x([(0, 60.4), (2.0, 60.1), (3.6, 59.0), (2.2, 57.8), (0, 58.4)]), 1.0, 7.0, M['hull'], bevel=0.2)
    box('muzzle', (0, 56.0, 6.0), (4.2, 3.4, 4.0), M['hull'], bevel=0.2)
    prism('cradle', mirror_x([(0, 54.4), (2.5, 54.4), (2.6, 45.4), (1.6, 46.4), (1.5, 50.0), (1.1, 52.6), (0, 52.6)]), 3.0, 6.0, M['dark'], bevel=0.1)
    prism('barrel', mirror_x([(0, 52.6), (1.1, 52.6), (1.6, 49.4), (1.4, 30.0), (1.2, 9.0), (0, 9.0)]), 3.0, 7.0, M['hull'], bevel=0.2)
    box('barrelcore', (0, 28.8, 7.3), (1.1, 37.6, 0.6), M['hull'], bevel=0.0)
    for i, y in enumerate((41.4, 30.0, 22.6, 12.4)):
        box(f'barrelring{i}', (0, y, 6.6), (2.8, 1.3, 2.6), M['dark'], bevel=0.05)
    # centre well: dorsal turret, seat behind it, module with the two domes
    prism('well', mirror_x([(0, 8.0), (3.4, 8.0), (4.2, -17.8), (2.4, -20.0), (0, -20.0)]), 0.0, 4.0, M['nozzle'], bevel=0.2)
    prism('dorsalturret', mirror_x([(0, 8.6), (0.9, 8.6), (1.4, 6.0), (1.6, 1.0), (1.1, -4.8), (0, -4.8)]), 4.0, 9.0, M['hull'], bevel=0.2)
    box('dorsalglass', (0, 0.4, 9.2), (1.2, 2.4, 0.6), M['glass'], bevel=0.05)
    box('dorsalgun', (0, 5.0, 9.2), (0.9, 4.4, 0.6), M['nozzle'], bevel=0.0)
    prism('seat', mirror_x([(0, -4.8), (1.1, -4.8), (1.7, -10.4), (0, -10.8)]), 4.0, 8.0, M['hull'], bevel=0.15)
    prism('module', mirror_x([(0, -11.8), (1.4, -11.8), (1.4, -18.0), (0, -18.0)]), 4.0, 7.0, M['hull'], bevel=0.15)
    box('modulehatch', (0, -14.6, 7.2), (1.4, 3.0, 0.6), M['dark'], bevel=0.05)
    _corvette_aft(M, dy=-2.9)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.2):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # dark base under the plates
        part('base', [(2.9, 58.0), (5.4, 55.4), (9.4, 48.6), (15.6, 34.6), (16.0, 26.4), (13.2, 23.0), (13.2, 2.0), (17.0, 1.0), (17.0, -9.4), (15.0, -10.6), (4.0, -17.4), (3.0, 8.0), (5.2, 10.0), (5.2, 26.0), (2.9, 31.0)],
             0.0, 4.0, 'dark', 0.2)
        # bow: inner plate, forward field, rim down to the flank
        part('bow_in', [(2.2, 57.8), (3.6, 59.0), (5.3, 57.1), (5.4, 56.0), (4.8, 54.0), (6.8, 46.0), (5.6, 47.2), (3.8, 45.4), (3.0, 45.0), (3.0, 54.0)], 2.0, 7.4, 'hull', 0.2)
        part('field_fore', [(5.4, 54.8), (6.6, 51.8), (9.2, 46.0), (6.8, 46.0), (4.8, 54.0)], 2.0, 6.8, 'dark', 0.1)
        part('rim', [(5.2, 57.2), (6.2, 56.0), (8.2, 52.6), (10.0, 49.4), (12.6, 44.6), (14.6, 40.0), (16.0, 35.0), (14.4, 35.0), (13.0, 40.4), (11.7, 42.6), (10.6, 46.0), (9.2, 46.0), (6.6, 51.8), (5.4, 54.8), (5.0, 56.4)], 2.0, 6.4, 'hull', 0.2)
        part('rimslot', [(12.4, 44.4), (13.2, 43.8), (15.4, 37.6), (14.8, 37.0), (13.6, 40.8)], 6.4, 7.0, 'dark', 0.05)
        # long field in its frame, side block with a docking port, side wall
        part('frame', [(3.0, 45.0), (3.8, 45.4), (5.6, 47.2), (6.8, 46.0), (4.4, 43.6), (4.4, 30.6), (7.2, 25.2), (5.4, 25.2), (3.0, 31.0)], 2.0, 7.4, 'hull', 0.2)
        part('field_mid', [(6.8, 46.0), (10.6, 46.0), (11.7, 42.6), (10.2, 40.4), (10.2, 25.2), (7.2, 25.2), (4.4, 30.6), (4.4, 43.6)], 2.0, 6.8, 'dark', 0.1)
        part('sideblock', [(10.2, 40.4), (11.7, 41.6), (13.0, 40.4), (14.4, 35.0), (14.8, 27.4), (12.6, 25.2), (10.2, 25.2)], 2.0, 7.4, 'hull', 0.2)
        part('dock_fore', [(10.9, 32.4), (12.3, 32.4), (13.0, 31.0), (13.0, 29.2), (12.3, 27.8), (10.9, 27.8), (10.4, 29.2), (10.4, 31.0)], 7.4, 8.2, 'dark', 0.1)
        part('sidewall', [(14.4, 35.0), (16.0, 35.0), (16.4, 30.8), (16.5, 26.6), (14.8, 27.4)], 1.0, 6.0, 'hull', 0.15)
        # cheek fin with its vent and gun
        part('cheekfin', [(9.6, 49.8), (12.2, 48.0), (13.2, 46.2), (15.4, 45.6), (19.7, 43.6), (20.0, 42.0), (19.9, 38.6), (16.0, 34.8), (14.0, 40.0)], 0.0, 4.6, 'dark', 0.2)
        part('cheekvent', [(15.4, 42.8), (16.6, 42.4), (18.0, 39.6), (16.8, 38.6)], 4.6, 5.2, 'nozzle', 0.05)
        box(f'cheekgun_{n}', (s * 13.8, 47.6, 3.0), (0.9, 5.2, 0.9), M['nozzle'], bevel=0.0)
        # ammunition racks in the channel
        for i, y in enumerate((27.0, 22.7, 18.6, 14.5, 10.4)):
            box(f'rack{i}_{n}', (s * 3.5, y, 4.0), (2.4, 3.0, 3.0), M['dark'], bevel=0.1)
        # plate behind the bow with its two fields, stripe that runs inwards, inner flank with a vent
        part('waist', [(5.4, 25.2), (10.4, 25.2), (12.4, 23.6), (7.6, 8.6), (5.4, 9.8)], 2.0, 7.0, 'hull', 0.2)
        part('waistfield_fore', [(7.0, 24.4), (10.0, 24.4), (11.0, 23.0), (10.4, 21.2), (7.0, 21.2)], 7.0, 7.5, 'dark', 0.05)
        part('waistfield_aft', [(7.0, 19.8), (10.0, 19.8), (8.2, 12.6), (7.0, 12.6)], 7.0, 7.5, 'dark', 0.05)
        part('stripe', [(16.4, 26.6), (16.4, 25.2), (13.6, 23.2), (8.4, 5.4), (7.3, 5.4), (12.4, 23.6)], 2.0, 6.2, 'dark', 0.05)
        part('flank_in', [(13.6, 23.2), (13.6, 8.0), (12.8, 4.4), (11.2, 0.0), (7.8, 0.0), (7.8, 3.4), (8.4, 5.4)], 2.0, 6.8, 'hull', 0.2)
        part('flankvent', [(8.8, 7.0), (10.4, 7.0), (10.4, 1.0), (8.8, 1.0)], 6.8, 7.4, 'nozzle', 0.05)
        # ribbed flank in five steps
        ribs = [(24.2, 16.2), (21.0, 18.0), (17.8, 18.9), (14.6, 19.2), (11.4, 19.2), (7.8, 18.6)]
        for i in range(5):
            (y0, x0), (y1, x1) = ribs[i], ribs[i + 1]
            part(f'rib{i}', [(13.4, y0), (x0, y0), (x1, y1), (13.4, y1)], 0.0, 5.0 + 0.4 * (i % 2), 'dark', 0.1)
            box(f'ribhatch{i}_{n}', (s * 16.6, (y0 + y1) / 2, 5.6), (1.9, 1.1, 0.5), M['hull'], bevel=0.0)
        part('ribtail', [(13.4, 7.8), (18.6, 7.8), (16.6, 6.2), (13.4, 6.8)], 0.0, 4.4, 'hull', 0.1)
        # middle deck: plate with its field, louvres, inner and outer plate, long slot, hatch, strip beside the wing
        part('mid_in', [(3.4, 8.0), (4.8, 9.4), (7.6, 10.6), (7.8, 6.6), (4.8, -1.6), (3.4, -1.6)], 2.0, 7.4, 'hull', 0.2)
        part('mid_field', [(5.0, 8.0), (7.0, 9.2), (7.0, 6.6), (5.6, 2.8), (5.0, 2.8)], 7.4, 7.9, 'dark', 0.05)
        part('louvre', [(4.8, -1.6), (7.8, 6.6), (7.8, 0.0), (7.0, -2.6), (4.8, -2.6)], 1.0, 5.0, 'nozzle', 0.05)
        part('truss', [(2.8, 7.6), (3.4, 8.0), (4.0, -13.4), (2.8, -11.4)], 2.0, 5.6, 'dark', 0.05)
        part('deck_in', [(3.4, -1.6), (4.8, -2.6), (6.8, -2.6), (6.8, -13.6), (6.2, -15.6), (5.4, -17.3), (4.0, -18.0), (3.8, -11.0)], 2.0, 7.0, 'hull', 0.2)
        part('deckslot', [(6.8, -2.6), (8.6, -3.4), (8.8, -12.6), (6.8, -13.6)], 2.0, 7.6, 'dark', 0.1)
        box(f'deckslot_in_{n}', (s * 7.7, -7.6, 7.8), (1.0, 7.0, 0.5), M['nozzle'], bevel=0.0)
        part('deck_out', [(7.8, 0.0), (14.4, 0.0), (15.2, -3.0), (15.0, -10.9), (14.2, -11.3), (6.2, -15.6), (6.8, -13.6), (8.8, -12.6), (8.6, -3.4), (7.0, -2.6)], 2.0, 7.2, 'hull', 0.2)
        part('deckhatch', [(9.8, -2.6), (10.6, -1.8), (11.8, -2.6), (12.2, -4.0), (12.2, -9.8), (11.2, -10.8), (9.8, -10.2)], 7.2, 8.0, 'hull', 0.1)
        part('deckstrip', [(13.4, 7.2), (15.4, 6.6), (16.8, 6.0), (16.8, -2.8), (15.2, -2.8), (14.4, 0.0), (11.2, 0.0), (12.8, 4.4)], 2.0, 6.4, 'hull', 0.15)
        # turret blades in the well
        part('wellblade', [(1.6, 6.0), (2.8, 7.8), (2.8, -11.4), (1.7, -10.4), (1.3, -4.8), (1.8, 1.0)], 3.0, 8.0, 'hull', 0.15)
        # side turret: brow over the wing, neck, body with its window, gun that points forward
        part('brow', [(22.0, 5.2), (24.2, 4.9), (30.6, 4.6), (32.2, 3.5), (26.0, 3.2)], 1.0, 7.0, 'dark', 0.1)
        part('neck', [(25.6, 3.6), (28.0, 3.6), (28.0, -4.2), (25.6, -4.4)], 1.0, 5.6, 'nozzle', 0.1)
        part('gunbody', [(27.4, 0.8), (28.8, 1.6), (30.2, 3.0), (31.8, 3.6), (32.0, -2.6), (30.6, -3.2), (28.8, -3.0), (27.4, -1.4)], 1.0, 8.0, 'hull', 0.2)
        part('gunwindow', [(31.8, 3.4), (34.0, 2.6), (34.0, -2.2), (32.0, -2.6)], 1.0, 6.4, 'glass', 0.1)
        box(f'gunblock_{n}', (s * 29.0, 1.8, 8.4), (1.7, 2.4, 1.0), M['dark'], bevel=0.05)
        box(f'gun_{n}', (s * 29.0, 5.2, 7.4), (1.0, 5.4, 1.0), M['nozzle'], bevel=0.0)
        part('sill', [(26.0, -3.2), (28.8, -3.0), (30.6, -3.2), (32.0, -2.6), (30.6, -4.3), (25.6, -4.4)], 0.0, 4.4, 'dark', 0.05)
        # fin on the engine pod
        part('podfin', [(17.4, -27.4), (18.0, -27.6), (18.9, -35.8), (18.3, -35.9), (17.3, -34.6)], 7.4, 11.0, 'hull', 0.05)
    sides(side)
    return {'length': 121.0, 'span': 68.0}


def aegs_reclaimer(M):
    """Aegis Reclaimer, 155 m, salvager. Blunt head with a turret in its brow, tractor dome amidships, long square rear
    body with vents and side fins; on each side four beams carry a large armoured engine block at the front and one
    shaft carries a smaller one behind it."""
    prism('keel', mirror_x([(0, 70.0), (4.0, 62.0), (8.0, 30.0), (10.0, -10.0), (10.0, -60.0), (6.0, -72.0), (0, -72.0)]), -10.0, 1.0, M['dark'], bevel=0.8, top_inset=-0.3)
    prism('hull', mirror_x([(0, 75.0), (4.6, 73.4), (7.2, 68.0), (9.4, 60.0), (12.6, 50.0), (12.0, 41.0), (11.2, 36.0), (11.2, 22.0), (12.6, 18.0), (15.4, 12.0), (15.6, -9.0), (14.4, -14.0),
                            (14.4, -56.0), (13.2, -68.0), (7.6, -75.0), (0, -75.0)]), 0.0, 6.0, M['dark'], bevel=0.3)
    # head: brow, hatch block, slats, turret
    prism('brow', mirror_x([(0, 76.4), (2.0, 76.0), (2.4, 72.0), (2.2, 67.4), (0, 67.4)]), 4.0, 12.0, M['dark'], bevel=0.2)
    box('browblock', (0, 71.0, 12.4), (2.6, 3.6, 1.0), M['hull'], bevel=0.1)
    prism('headdeck', mirror_x([(0, 67.4), (2.2, 67.4), (3.2, 65.0), (3.2, 51.0), (1.8, 48.8), (0, 48.8)]), 4.0, 11.0, M['hull'], bevel=0.2)
    box('headslats', (0, 63.6, 11.2), (2.4, 4.8, 0.6), M['nozzle'], bevel=0.0)
    prism('headturret', mirror_x([(0, 60.0), (1.0, 59.8), (2.1, 57.4), (1.8, 53.0), (0, 50.4)]), 11.0, 13.4, M['hull'], bevel=0.2)
    box('headturretglass', (0, 57.0, 13.6), (1.5, 3.2, 0.6), M['glass'], bevel=0.05)
    # midships: sunken deck with a tower, main deck, dome of the tractor beam
    prism('midwell', mirror_x([(0, 44.8), (4.6, 44.8), (5.4, 42.4), (3.6, 40.0), (3.4, 30.0), (1.8, 27.6), (0, 27.6)]), 4.0, 8.4, M['dark'], bevel=0.1)
    box('midrail', (0, 39.0, 9.0), (1.4, 8.6, 1.2), M['hull'], bevel=0.05)
    box('midtower', (0, 30.6, 9.4), (2.6, 4.8, 2.0), M['hull'], bevel=0.1)
    prism('maindeck', mirror_x([(0, 27.6), (1.8, 27.6), (3.4, 30.0), (4.8, 30.0), (4.8, 9.6), (0, 9.6)]), 4.0, 10.0, M['hull'], bevel=0.2)
    cyl('domering', (0, 14.8, 10.4), 3.2, 0.9, M['hull'], axis='Z', verts=28, bevel=0.0)
    cyl('dome', (0, 14.8, 11.0), 1.5, 0.6, M['nozzle'], axis='Z', verts=20, bevel=0.0)
    prism('bay', mirror_x([(0, 9.6), (4.2, 9.6), (5.0, 4.6), (4.9, -7.8), (0, -8.2)]), 4.0, 7.6, M['dark'], bevel=0.1)
    box('bayrail', (0, 1.0, 8.2), (1.6, 15.0, 1.2), M['hull'], bevel=0.05)
    # block in front of the rear body
    prism('aftblock', mirror_x([(0, -8.2), (4.4, -8.6), (6.1, -11.0), (6.0, -14.2), (4.2, -17.6), (4.2, -23.6), (0, -23.6)]), 4.0, 11.0, M['hull'], bevel=0.25)
    box('aftblockstep', (0, -12.8, 11.4), (3.8, 4.8, 0.9), M['dark'], bevel=0.1)
    prism('aftturret', mirror_x([(0, -20.4), (1.1, -21.2), (1.3, -23.8), (0, -25.2)]), 11.0, 12.6, M['dark'], bevel=0.1)
    # rear body: deck, engine spire, long recess with its machinery, end band, hook
    prism('rearcollar', mirror_x([(0, -23.6), (5.4, -23.6), (7.8, -25.6), (7.8, -27.4), (0, -27.4)]), 4.0, 11.4, M['hull'], bevel=0.2)
    prism('reardeck', mirror_x([(0, -27.4), (7.8, -27.4), (7.8, -75.8), (0, -75.8)]), 4.0, 10.4, M['hull'], bevel=0.25)
    prism('spire', mirror_x([(0, -28.6), (0.8, -28.8), (2.4, -33.0), (4.5, -40.0), (4.5, -42.0), (0, -42.0)]), 10.4, 12.4, M['hull'], bevel=0.2)
    box('spireslot', (0, -36.4, 12.6), (1.4, 7.2, 0.6), M['nozzle'], bevel=0.0)
    prism('recess', mirror_x([(0, -42.0), (5.2, -42.0), (5.4, -68.4), (0, -68.4)]), 10.4, 10.9, M['nozzle'], bevel=0.0)
    prism('machine', mirror_x([(0, -45.6), (1.9, -46.6), (2.6, -50.0), (2.6, -60.0), (0, -60.0)]), 10.9, 12.6, M['hull'], bevel=0.15)
    box('machinebar', (0, -51.6, 12.8), (3.0, 1.6, 0.5), M['dark'], bevel=0.0)
    cyl('machinedome', (0, -56.2, 12.9), 1.3, 0.7, M['dark'], axis='Z', verts=20, bevel=0.0)
    box('machineaft', (0, -64.4, 11.6), (9.6, 5.4, 1.4), M['hull'], bevel=0.1)
    prism('endband', mirror_x([(0, -70.4), (7.8, -70.4), (7.8, -72.2), (0, -72.2)]), 10.4, 11.0, M['hull'], bevel=0.05)
    prism('hook', mirror_x([(0, -75.4), (2.1, -75.4), (1.6, -77.4), (0, -77.4)]), 2.0, 6.0, M['dark'], bevel=0.1)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.2):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # head: inner cheek, light band, outer plates with the painted band, mast, side fin with its gun
        part('cheek_in', [(2.0, 76.0), (3.0, 73.0), (4.5, 68.4), (5.8, 60.0), (5.9, 46.6), (4.6, 44.8), (0.4, 44.8), (0.4, 48.8), (1.8, 48.8), (3.2, 51.0), (3.2, 65.0), (2.2, 67.4), (2.4, 72.0)],
             3.0, 10.0, 'hull', 0.25)
        part('cheekband', [(2.0, 76.0), (5.0, 74.3), (6.3, 66.0), (7.4, 57.0), (7.4, 46.0), (5.8, 44.0), (4.6, 44.8), (5.9, 46.6), (5.8, 60.0), (4.5, 68.4), (3.0, 73.0)], 2.0, 9.0, 'hull', 0.2)
        part('headplate_fore', [(5.0, 74.3), (6.4, 73.8), (7.9, 67.8), (10.0, 60.6), (6.9, 60.6), (6.3, 66.0)], 1.0, 7.4, 'hull', 0.2)
        part('headplate_band', [(6.9, 60.6), (10.0, 60.6), (11.3, 56.8), (7.4, 56.8)], 1.0, 7.8, 'dark', 0.1)
        part('headplate_aft', [(7.4, 56.8), (11.3, 56.8), (13.2, 50.0), (12.1, 41.6), (11.0, 37.2), (9.6, 44.0), (7.4, 46.0)], 1.0, 7.4, 'hull', 0.2)
        part('mast', [(6.4, 72.4), (7.0, 72.4), (8.7, 70.4), (8.8, 68.2), (7.4, 69.4)], 1.0, 5.0, 'dark', 0.05)
        part('sidefin', [(13.2, 50.0), (14.7, 48.9), (20.6, 44.2), (21.1, 43.3), (21.1, 41.5), (12.1, 41.5)], 0.0, 5.0, 'hull', 0.2)
        part('sidefingun', [(13.4, 48.6), (14.8, 48.4), (16.4, 46.8), (15.4, 45.6)], 5.0, 6.0, 'nozzle', 0.05)
        # midships: side deck, light rim that runs down the whole side, flank with a panel, aft side plate
        part('sidedeck', [(3.6, 40.0), (5.4, 42.4), (4.6, 44.8), (5.8, 44.0), (7.4, 41.4), (7.6, 30.6), (4.8, 30.0), (3.4, 30.0)], 3.0, 9.4, 'hull', 0.2)
        part('rim', [(5.8, 44.0), (7.4, 46.0), (9.6, 44.0), (11.0, 37.2), (11.2, 24.0), (12.3, 8.0), (13.8, -10.0), (14.5, -14.8), (12.4, -14.8), (11.8, -4.0), (10.8, 5.0), (9.8, 12.0),
                     (9.6, 26.0), (7.6, 30.6), (7.6, 40.0)], 2.0, 9.0, 'hull', 0.2)
        part('flank', [(4.8, 30.0), (7.6, 30.6), (9.6, 26.0), (9.8, 12.0), (8.8, 5.2), (4.9, 5.2), (4.2, 9.6), (4.8, 9.6)], 3.0, 8.4, 'hull', 0.2)
        part('flankpanel', [(6.2, 27.2), (8.2, 25.6), (8.2, 19.8), (6.2, 19.8)], 8.4, 9.0, 'dark', 0.05)
        part('aftside', [(4.9, 5.2), (8.8, 5.2), (9.8, 12.0), (10.8, 5.0), (11.8, -4.0), (12.4, -14.8), (8.2, -15.6), (6.0, -11.0), (4.9, -7.8)], 3.0, 8.4, 'hull', 0.2)
        part('aftsidestep', [(5.6, 3.4), (8.6, 3.4), (10.2, 1.0), (10.2, -13.4), (8.6, -13.8), (5.8, -6.4)], 8.4, 9.4, 'dark', 0.1)
        # shoulder of the rear body with its recess, sloping side, slit, painted band, ram, vent
        part('shoulder', [(8.2, -15.6), (12.4, -14.8), (14.5, -14.8), (14.6, -17.0), (7.8, -25.6), (5.4, -23.6), (4.2, -23.6), (4.2, -17.6), (6.0, -14.2)], 3.0, 10.0, 'hull', 0.2)
        part('shoulderrecess', [(6.2, -21.8), (7.4, -21.8), (11.8, -16.4), (9.0, -16.8)], 10.0, 10.6, 'nozzle', 0.05)
        part('rearside', [(7.8, -25.6), (14.6, -17.0), (14.6, -50.0), (14.2, -57.0), (13.9, -66.0), (13.4, -69.0), (7.8, -75.8)], 1.0, 8.4, 'hull', 0.25)
        box(f'rearslit_{n}', (s * 10.0, -38.4, 8.6), (0.8, 24.0, 0.5), M['nozzle'], bevel=0.0)
        part('rearband', [(7.8, -56.4), (11.0, -54.0), (14.4, -50.6), (14.2, -57.4), (10.0, -63.2), (7.8, -58.6)], 8.4, 8.9, 'dark', 0.05)
        part('ram', [(12.0, -44.0), (13.4, -44.0), (13.0, -60.0), (11.4, -60.0)], 8.9, 9.8, 'hull', 0.05)
        part('rearvent', [(9.8, -65.4), (13.2, -62.0), (12.8, -67.0), (9.8, -70.4)], 8.4, 9.2, 'nozzle', 0.05)
        for i, (y, x) in enumerate(((-38.6, 19.5), (-44.9, 19.1), (-50.9, 18.7))):
            part(f'fin{i}', [(14.0, y), (x, y - 1.4), (x - 0.1, y - 3.8), (14.0, y - 4.2)], 2.0, 6.0, 'hull', 0.1)
            box(f'finvent{i}_{n}', (s * (x - 2.8), y - 2.2, 6.2), (2.2, 1.8, 0.5), M['nozzle'], bevel=0.0)
        box(f'recessbox_{n}', (s * 4.0, -49.0, 11.2), (2.0, 5.0, 0.8), M['dark'], bevel=0.05)
        box(f'recessvent_{n}', (s * 4.0, -57.2, 11.2), (2.0, 6.0, 0.8), M['dark'], bevel=0.05)
        # front arm: four beams in two steps, two rams between them, all on one root
        part('armroot', [(10.8, 40.8), (13.8, 40.8), (13.8, 18.8), (10.8, 18.8)], 0.0, 1.8, 'dark', 0.1)
        for i, y in enumerate((39.0, 32.0, 27.0, 20.6)):
            box(f'beam{i}_{n}', (s * 15.8, y, 4.0), (10.6, 3.6, 3.6), M['hull'], bevel=0.15)
            box(f'beamrod{i}_{n}', (s * 25.0, y, 4.0), (8.6, 2.6, 2.6), M['dark'], bevel=0.1)
        for i, y in enumerate((35.6, 23.7)):
            box(f'ram{i}_{n}', (s * 15.4, y, 2.4), (8.6, 2.4, 2.0), M['dark'], bevel=0.1)
        # carrier of the engine block: spine, upper and lower box, square plate between them
        part('carrier', [(26.2, 40.4), (29.8, 40.4), (29.8, 19.2), (26.2, 19.2)], 1.0, 4.4, 'dark', 0.1)
        part('carrier_fore', [(26.0, 38.6), (33.4, 38.6), (34.8, 36.6), (34.8, 34.4), (25.6, 34.4), (25.6, 37.0)], 2.0, 7.0, 'hull', 0.2)
        part('carrier_mid', [(28.6, 33.8), (35.4, 33.8), (35.4, 25.2), (28.6, 25.2)], 2.0, 6.4, 'hull', 0.2)
        box(f'carrierhatch_{n}', (s * 31.4, 29.5, 6.8), (3.8, 5.0, 1.0), M['dark'], bevel=0.1)
        part('carrier_aft', [(25.6, 25.0), (34.8, 25.0), (34.8, 22.4), (33.4, 20.4), (26.0, 20.4), (25.6, 22.0)], 2.0, 7.0, 'hull', 0.2)
        # large engine block: inner drum, armoured body with a raised spine, side tabs, tail with its cutters
        part('drum', [(35.2, 35.0), (38.6, 37.2), (38.6, 22.6), (35.6, 23.6), (35.0, 30.0)], 0.0, 6.0, 'nozzle', 0.2)
        part('block', [(36.2, 39.0), (38.9, 42.9), (46.4, 43.1), (47.9, 39.6), (48.4, 38.6), (48.4, 23.4), (37.6, 23.4), (37.6, 37.0), (36.2, 37.0)], 0.0, 8.0, 'hull', 0.3)
        part('blockspine', [(41.0, 42.2), (47.0, 42.2), (47.4, 37.0), (47.4, 23.4), (41.4, 23.4), (41.0, 36.0)], 8.0, 9.4, 'hull', 0.2)
        part('blockhatch', [(41.8, 35.6), (46.6, 35.6), (46.0, 32.6), (42.4, 32.6)], 9.4, 10.0, 'nozzle', 0.05)
        for i, y in enumerate((38.2, 34.4, 30.8, 27.2)):
            box(f'tab{i}_{n}', (s * 39.2, y, 8.2), (2.6, 2.4, 1.6), M['dark'], bevel=0.1)
            box(f'tabout{i}_{n}', (s * 48.6, y - 1.0, 5.0), (1.3, 2.6, 4.0), M['dark'], bevel=0.1)
        part('blocktail', [(35.6, 23.4), (49.2, 23.4), (49.2, 13.4), (47.6, 12.6), (36.2, 12.6), (35.9, 17.0)], 0.0, 7.4, 'hull', 0.25)
        part('blocktailstep', [(41.0, 23.4), (47.6, 23.4), (47.2, 13.8), (40.4, 13.8), (39.6, 17.0)], 7.4, 9.0, 'dark', 0.15)
        part('cutters', [(37.0, 12.6), (47.6, 12.6), (47.4, 11.0), (44.8, 10.4), (43.6, 11.2), (38.4, 10.2)], 1.0, 4.0, 'nozzle', 0.05)
        # small fin behind the front arm, forked pylon, shaft with its collar and flaps
        part('armfin', [(12.0, 18.3), (21.0, 18.3), (20.8, 16.2), (15.5, 12.4), (12.6, 10.0)], 1.0, 6.0, 'dark', 0.15)
        part('pylon_fore', [(12.6, 10.0), (15.5, 12.4), (16.0, 8.2), (18.4, 5.0), (22.9, 3.4), (23.1, 1.6), (15.8, 1.6), (12.6, 4.0)], 1.0, 6.4, 'hull', 0.2)
        part('pylon_aft', [(13.2, -4.0), (15.8, -2.4), (23.1, -2.4), (22.9, -4.2), (16.5, -6.8), (15.8, -9.6), (14.6, -13.4), (13.6, -9.0)], 1.0, 6.4, 'hull', 0.2)
        part('pylonroot', [(12.4, 4.0), (15.8, 1.6), (19.4, 1.4), (19.4, -2.0), (15.8, -2.4), (13.0, -4.0)], 1.0, 5.4, 'dark', 0.1)
        box(f'shaft_{n}', (s * 22.0, -0.4, 3.6), (6.4, 3.0, 3.0), M['nozzle'], bevel=0.2)
        part('collar', [(24.2, 1.6), (25.4, 2.2), (28.0, 2.8), (28.6, 2.4), (28.6, -3.2), (28.0, -3.6), (25.4, -3.0), (24.2, -2.4)], 1.0, 6.4, 'hull', 0.15)
        part('flap_fore', [(25.6, 6.0), (27.9, 5.6), (27.9, 2.8), (25.6, 2.8)], 1.0, 5.4, 'dark', 0.1)
        part('flap_aft', [(25.6, -3.6), (28.0, -3.6), (28.0, -6.4), (25.6, -7.0)], 1.0, 5.4, 'dark', 0.1)
        # small engine block with grille, waist, hatch and claws
        part('pod', [(28.5, 8.0), (31.6, 8.4), (32.0, 9.1), (35.6, 9.1), (35.9, 8.4), (39.0, 7.6), (38.8, 2.0), (38.2, -8.0), (37.6, -10.6), (29.4, -10.6), (28.8, -3.0), (28.4, 0.0)], 0.0, 7.0, 'hull', 0.3)
        part('podstep', [(30.4, 6.0), (37.2, 6.0), (36.6, -1.4), (35.2, -4.0), (32.0, -4.0), (30.6, -1.4)], 7.0, 8.4, 'dark', 0.15)
        box(f'podgrille_{n}', (s * 33.8, 2.8, 8.6), (2.8, 5.0, 0.6), M['nozzle'], bevel=0.0)
        box(f'podhatch_{n}', (s * 33.6, -6.4, 7.2), (3.0, 3.0, 0.6), M['dark'], bevel=0.05)
        part('podclaw', [(29.4, -10.6), (37.6, -10.6), (37.2, -12.0), (36.0, -12.7), (34.6, -11.4), (32.6, -11.4), (31.2, -12.7), (30.0, -12.0)], 1.0, 5.0, 'nozzle', 0.05)
    sides(side)
    return {'length': 155.0, 'span': 99.3}


def aegs_idris(M):
    """Aegis Idris, 242 m, frigate. Wedge bow with a spinal gun, long deck between two rows of side blocks, sponsons that
    lead to outer rails with turrets, diagonal beams from the rails to the hull, an arrow-shaped stern with a round
    hatch, and two engine blocks per side on their own arms. Less than one pixel per metre on the panel, so only the
    large shapes are drawn."""
    prism('keel', mirror_x([(0, 100.0), (6.0, 80.0), (14.0, 40.0), (14.0, -60.0), (8.0, -100.0), (0, -110.0)]), -18.0, 1.0, M['dark'], bevel=1.0, top_inset=-0.4)
    prism('hull', mirror_x([(0, 111.0), (2.6, 110.8), (28.0, 61.6), (29.8, 52.0), (29.4, 42.4), (30.0, 20.0), (30.0, 6.0), (26.0, -4.0), (26.0, -12.0), (35.0, -17.0), (30.6, -29.6), (28.2, -35.2),
                            (22.8, -47.0), (22.8, -56.0), (21.8, -68.0), (17.8, -74.0), (15.0, -80.0), (17.0, -100.0), (12.0, -111.0), (0, -112.0)]), 0.0, 8.0, M['dark'], bevel=0.4)
    # bow: spinal gun, long nose deck with a ring and a docking port
    box('spinalgun', (0, 116.0, 8.0), (4.0, 10.0, 4.0), M['nozzle'], bevel=0.2)
    prism('nosedeck', mirror_x([(0, 111.8), (2.8, 111.6), (5.4, 100.0), (5.0, 88.0), (5.0, 61.0), (5.8, 54.0), (4.8, 51.4), (0, 51.4)]), 4.0, 15.0, M['hull'], bevel=0.4)
    cyl('nosering', (0, 100.6, 15.2), 3.2, 0.8, M['hull'], axis='Z', verts=24, bevel=0.0)
    prism('noseport', mirror_x([(0, 88.0), (1.6, 88.0), (2.7, 85.4), (2.7, 79.6), (1.6, 77.0), (0, 77.0)]), 15.0, 16.2, M['dark'], bevel=0.1)
    box('noseport_in', (0, 82.5, 16.4), (2.6, 6.0, 0.6), M['nozzle'], bevel=0.0)
    # forward bay in its frame, centre deck with the windows
    prism('bayframe', mirror_x([(0, 51.4), (4.8, 51.4), (5.8, 54.0), (8.8, 50.4), (8.8, 42.4), (5.6, 40.0), (0, 40.0)]), 4.0, 13.4, M['hull'], bevel=0.3)
    prism('foredeckbay', mirror_x([(0, 49.2), (6.4, 49.2), (6.8, 48.4), (6.8, 43.8), (4.6, 42.0), (0, 42.0)]), 13.4, 14.0, M['nozzle'], bevel=0.0)
    prism('deck', mirror_x([(0, 40.0), (5.6, 40.0), (8.8, 42.4), (8.8, -7.0), (7.4, -10.0), (7.4, -20.6), (0, -20.6)]), 4.0, 12.4, M['hull'], bevel=0.3)
    prism('deckstrip', mirror_x([(0, 39.0), (3.0, 39.0), (3.0, 12.0), (0, 12.0)]), 12.4, 13.2, M['hull'], bevel=0.1)
    box('windowframe', (0, -0.6, 12.7), (16.4, 6.0, 0.8), M['dark'], bevel=0.05)
    for i, x in enumerate((-5.4, 0.0, 5.4)):
        box(f'window{i}', (x, -0.6, 13.3), (3.6, 3.8, 0.6), M['glass'], bevel=0.0)
    box('deckvent', (0, -13.0, 12.7), (9.0, 5.0, 0.8), M['dark'], bevel=0.05)
    # bridge island with its glazed front, long ridge down to a point, grille behind it
    prism('bridgebase', mirror_x([(0, -20.6), (2.8, -20.6), (4.8, -25.0), (8.4, -28.0), (8.6, -44.0), (7.6, -58.0), (6.6, -64.0), (4.2, -69.8), (0, -69.8)]), 4.0, 14.0, M['dark'], bevel=0.3)
    prism('bridgeglass', mirror_x([(0, -21.8), (2.4, -21.8), (4.0, -25.0), (3.0, -26.4), (0, -26.4)]), 14.0, 16.0, M['glass'], bevel=0.1)
    prism('bridgeridge', mirror_x([(0, -27.6), (3.2, -27.6), (5.2, -31.4), (5.2, -44.0), (4.4, -58.0), (2.0, -68.0), (0, -68.0)]), 14.0, 17.0, M['hull'], bevel=0.3)
    cyl('bridgedome', (0, -33.0, 17.4), 2.0, 1.0, M['dark'], axis='Z', verts=20, bevel=0.0)
    box('bridgeslot', (0, -46.0, 17.2), (2.2, 20.0, 0.7), M['nozzle'], bevel=0.0)
    box('grille', (0, -73.4, 10.4), (6.0, 3.8, 0.8), M['nozzle'], bevel=0.0)
    # stern: plate, round hatch in two steps, small tower, end plate
    prism('sternplate', mirror_x([(0, -69.8), (4.2, -69.8), (4.4, -76.8), (8.4, -77.2), (17.4, -89.2), (18.8, -93.0), (18.4, -97.6), (13.4, -110.0), (12.0, -111.4), (7.2, -111.4), (2.6, -108.0), (0, -108.0)]),
          4.0, 10.0, M['hull'], bevel=0.4)
    cyl('sternring', (0, -88.4, 10.6), 9.6, 1.4, M['hull'], axis='Z', verts=36, bevel=0.0)
    cyl('sternhatch', (0, -88.4, 11.6), 7.4, 0.8, M['dark'], axis='Z', verts=36, bevel=0.0)
    box('sterntower', (0, -103.2, 11.0), (4.2, 8.4, 2.4), M['dark'], bevel=0.1)
    prism('sternend', mirror_x([(0, -108.0), (2.6, -108.0), (5.4, -115.0), (5.4, -119.4), (0, -120.9)]), 2.0, 9.0, M['hull'], bevel=0.3)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.3):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)

        def port(name, x, y, z):
            # docking port: long octagon with its hatch
            part(f'{name}_rim', [(x - 1.6, y + 5.5), (x + 1.6, y + 5.5), (x + 2.7, y + 3.0), (x + 2.7, y - 3.0), (x + 1.6, y - 5.5), (x - 1.6, y - 5.5), (x - 2.7, y - 3.0), (x - 2.7, y + 3.0)], z, z + 1.0, 'dark', 0.1)
            box(f'{name}_hatch_{n}', (s * x, y, z + 1.2), (2.6, 6.0, 0.6), M['nozzle'], bevel=0.0)

        def pod(name, x, y, k):
            # engine block around its middle (x, y), k stretches it: nose cover, body, tail, nozzles, side covers
            def p(sub, outline, z0, z1, m, bevel=0.3):
                part(f'{name}_{sub}', [(x + k * a, y + k * b) for a, b in outline], z0, z1, m, bevel)
            p('cover', [(-5.2, 5.0), (-4.0, 16.0), (-2.6, 16.2), (3.4, 16.2), (4.6, 12.0), (5.6, 5.0), (5.2, -1.2), (4.2, -1.2), (4.2, 8.0), (-3.0, 8.0), (-3.0, -0.8), (-5.2, -0.4)], 0.0, 5.0, 'dark', 0.2)
            p('nose', [(-1.3, 19.6), (1.3, 19.6), (2.4, 9.4), (-2.6, 9.4)], 0.0, 9.0, 'hull')
            p('body', [(-3.1, 13.0), (-1.9, 13.0), (-2.6, 9.4), (2.4, 9.4), (1.7, 13.0), (3.0, 13.0), (4.4, 6.0), (3.7, -5.6), (-3.1, -5.6)], 0.0, 7.6, 'hull')
            p('step', [(-1.6, 6.6), (1.6, 6.6), (1.6, -2.6), (-1.6, -2.6)], 7.6, 8.4, 'dark', 0.1)
            p('tail', [(-3.9, -5.6), (4.0, -5.6), (4.0, -13.6), (3.4, -15.6), (-3.2, -15.6), (-3.9, -13.6)], 0.0, 6.6, 'hull')
            p('nozzle', [(-3.0, -15.6), (3.0, -15.6), (2.6, -19.6), (-2.6, -19.6)], 1.0, 4.4, 'nozzle', 0.1)
        # wedge bow: strip beside the nose deck, three facets, dark lower plate, shoulder with its turret
        part('nosestrip', [(2.8, 111.6), (7.9, 101.8), (7.9, 73.4), (5.0, 73.4), (5.0, 88.0), (5.4, 100.0)], 3.0, 13.0, 'dark')
        part('facet_fore', [(7.9, 101.8), (25.2, 68.4), (7.9, 80.2)], 2.0, 12.0, 'hull')
        part('facet_mid', [(7.9, 80.2), (25.2, 68.4), (28.8, 61.2), (7.9, 73.4)], 2.0, 11.0, 'hull')
        part('facet_low', [(7.9, 73.4), (28.8, 61.2), (29.2, 59.2), (24.6, 52.6)], 2.0, 10.0, 'hull')
        part('lowerplate', [(5.0, 73.4), (7.9, 73.4), (24.6, 52.6), (24.5, 42.4), (5.8, 54.0), (5.0, 61.0)], 2.0, 9.0, 'dark')
        part('bowshoulder', [(28.6, 61.8), (30.2, 61.0), (30.2, 52.0), (29.6, 50.6), (29.6, 42.4), (24.5, 42.4), (24.6, 52.6), (29.2, 59.2)], 1.0, 8.4, 'hull')
        box(f'bowturret_{n}', (s * 27.4, 49.6, 9.0), (3.2, 4.4, 1.4), M['dark'], bevel=0.1)
        # dark channel beside the deck with its cross ribs
        part('channel', [(8.8, 50.4), (14.4, 46.6), (14.4, -27.0), (12.4, -28.0), (12.4, -44.0), (8.6, -44.0), (8.4, -28.0), (4.8, -25.0), (2.8, -20.6), (7.4, -20.6), (7.4, -10.0), (8.8, -7.0)], 1.0, 9.4, 'dark', 0.2)
        for i, y in enumerate((36.0, 24.4, 10.4, -5.0, -18.0)):
            box(f'channelrib{i}_{n}', (s * 11.6, y, 9.8), (5.4, 2.0, 1.2), M['hull'], bevel=0.0)
        # side blocks: front block with two hatches and its sloping edge, middle block with a docking port
        part('block_fore', [(14.4, 42.0), (20.4, 42.0), (25.0, 35.0), (25.0, 18.6), (14.4, 18.6)], 2.0, 11.4, 'hull')
        for i, y in enumerate((30.4, 23.0)):
            box(f'blockhatch{i}_{n}', (s * 19.7, y, 11.6), (7.6, 4.6, 0.8), M['dark'], bevel=0.05)
        part('block_edge', [(20.4, 42.0), (25.4, 42.0), (30.4, 34.4), (30.9, 30.0), (30.6, 20.0), (30.2, 18.6), (25.0, 18.6), (25.0, 35.0)], 1.0, 9.0, 'hull')
        part('block_mid', [(14.4, 18.6), (25.0, 18.6), (25.0, -9.8), (14.4, -9.8)], 2.0, 11.0, 'hull')
        port('midport', 20.2, -1.6, 11.0)
        box(f'midvents_{n}', (s * 21.6, 15.0, 11.2), (4.0, 4.0, 0.7), M['dark'], bevel=0.0)
        part('block_out', [(25.0, 18.6), (30.2, 18.6), (30.3, 5.4), (25.0, 5.4)], 1.0, 9.4, 'hull')
        # sponson, slope to the outer rail, rear side block with three hatches, inner wall with its bracket
        part('sponson', [(25.0, 5.4), (30.3, 5.4), (30.3, 11.8), (33.8, 7.4), (33.8, -7.6), (35.0, -10.0), (27.0, -9.8), (25.0, -5.0)], 1.0, 8.4, 'hull')
        part('slope', [(25.0, -5.0), (27.0, -9.8), (35.0, -10.0), (40.4, -13.0), (46.2, -15.4), (46.2, -18.0), (37.0, -18.0), (25.0, -12.4)], 1.0, 9.4, 'hull')
        part('block_aft', [(14.4, -9.8), (25.0, -9.8), (25.0, -36.6), (20.0, -41.6), (14.4, -43.4), (12.4, -44.0), (12.4, -28.0), (14.4, -27.0)], 2.0, 10.4, 'hull')
        for i, y in enumerate((-13.8, -19.4, -25.0)):
            box(f'afthatch{i}_{n}', (s * 20.2, y, 10.6), (7.0, 4.4, 0.8), M['dark'], bevel=0.05)
        part('innerwall', [(25.0, -12.4), (37.0, -18.0), (37.0, -32.4), (34.2, -33.4), (33.6, -30.6), (32.2, -29.8), (28.6, -35.2), (25.0, -36.6)], 0.0, 5.4, 'dark', 0.2)
        part('bracket', [(25.0, -23.4), (31.6, -27.0), (31.6, -29.6), (27.0, -30.6), (25.0, -29.6)], 5.4, 8.0, 'hull', 0.2)
        # outer rail with a raised spine and two turrets, dark outer edge, armoured tip
        part('rail', [(37.0, -18.0), (46.2, -18.0), (46.2, -64.6), (36.2, -64.6), (36.2, -42.6), (33.8, -40.4), (33.8, -34.8), (37.0, -32.4)], 1.0, 9.0, 'hull')
        part('railspine', [(38.0, -26.4), (42.0, -26.4), (42.0, -46.6), (38.0, -46.6)], 9.0, 10.4, 'hull', 0.2)
        part('railturret_fore', [(38.0, -15.6), (41.8, -15.6), (42.4, -21.0), (40.8, -25.4), (39.0, -25.4), (37.4, -21.0)], 9.0, 12.4, 'dark', 0.3)
        part('railturret_aft', [(38.0, -57.4), (41.8, -57.4), (42.4, -52.0), (40.8, -47.6), (39.0, -47.6), (37.4, -52.0)], 9.0, 12.4, 'dark', 0.3)
        part('railedge', [(46.2, -34.6), (49.8, -34.6), (49.8, -42.0), (50.7, -50.0), (50.7, -55.0), (49.6, -60.4), (48.9, -64.6), (48.4, -78.8), (46.2, -80.0)], 0.0, 6.0, 'dark')
        part('railtip', [(45.2, -9.2), (46.4, -9.2), (49.0, -14.6), (51.2, -22.4), (51.3, -29.0), (49.8, -34.6), (46.2, -34.6), (46.2, -18.0), (45.2, -15.0)], 0.0, 7.4, 'hull')
        part('railtipstep', [(46.2, -24.6), (48.2, -24.6), (51.3, -29.4), (49.8, -34.6), (46.2, -34.6)], 7.4, 8.0, 'dark', 0.1)
        # diagonal beam from the rail to the hull
        part('beam', [(25.0, -36.6), (33.8, -33.6), (37.0, -34.6), (37.0, -39.4), (30.0, -40.4), (19.0, -47.6), (16.0, -48.4), (8.6, -46.8), (8.6, -43.4), (16.0, -43.4), (20.0, -41.6)], 4.0, 13.0, 'hull')
        # rear deck: main plate, light band beside the bridge, dark side plate
        part('reardeck', [(8.6, -46.8), (16.0, -48.4), (19.0, -47.6), (23.0, -46.6), (23.6, -56.0), (22.4, -64.0), (22.0, -69.0), (18.4, -72.0), (17.8, -74.8), (15.8, -77.4), (8.4, -77.2), (4.4, -76.8),
                          (4.2, -69.8), (6.6, -64.0), (7.6, -58.0)], 3.0, 9.4, 'hull')
        part('rearband', [(12.6, -48.0), (16.0, -48.4), (12.4, -58.0), (9.6, -63.0), (6.8, -62.0), (7.6, -58.0)], 9.4, 11.0, 'hull', 0.2)
        part('rearplate', [(12.6, -59.0), (17.0, -57.4), (17.8, -61.0), (17.2, -75.4), (12.0, -74.0), (11.0, -64.0)], 9.4, 10.2, 'dark', 0.2)
        # inner engine under the beam, its mount
        part('innermount', [(22.6, -46.4), (26.4, -46.4), (26.4, -52.4), (22.6, -52.4)], 0.0, 4.0, 'nozzle', 0.1)
        part('innerpod', [(28.4, -39.0), (32.8, -39.0), (34.6, -42.6), (36.4, -43.6), (36.4, -66.0), (26.6, -70.4), (26.6, -61.0), (25.6, -60.6), (25.2, -56.0), (24.4, -52.0), (26.0, -49.8), (26.4, -45.0)], 0.0, 5.6, 'dark')
        part('innerpodstep', [(28.6, -44.0), (33.4, -44.0), (33.6, -62.0), (27.4, -62.0), (27.4, -52.0)], 5.6, 7.0, 'hull', 0.2)
        # cross arm at the stern: front plate, rear plate with its light edge, ramp on the rail
        part('crossarm', [(15.8, -77.4), (17.8, -74.8), (26.4, -70.4), (33.0, -67.4), (36.2, -64.6), (36.2, -74.0), (27.6, -80.8), (18.0, -80.8)], 2.0, 9.0, 'hull')
        part('crossarm_aft', [(18.0, -80.8), (27.6, -80.8), (36.2, -74.0), (43.4, -70.8), (43.4, -64.6), (46.2, -64.6), (46.2, -78.0), (44.8, -80.0), (34.0, -82.0), (26.0, -86.0), (22.0, -89.4),
                              (19.0, -95.0), (17.4, -89.2), (20.4, -84.0)], 1.0, 8.0, 'hull')
        part('sternedge', [(44.8, -80.0), (34.2, -84.8), (26.4, -88.4), (23.4, -90.6), (20.2, -95.0), (18.0, -99.8), (18.8, -93.0), (22.0, -89.4), (26.0, -86.0), (34.0, -82.0)], 0.0, 6.4, 'dark', 0.1)
        part('ramp', [(36.2, -59.8), (43.4, -59.8), (43.4, -70.8), (36.2, -74.0)], 9.0, 10.0, 'hull', 0.2)
        box(f'rampslot_{n}', (s * 39.8, -62.8, 10.2), (5.4, 2.8, 0.7), M['nozzle'], bevel=0.0)
        # stern: folded arm beside the round hatch, docking port, end pieces
        part('sternarm', [(8.4, -77.2), (15.8, -77.4), (20.4, -84.0), (17.4, -89.2), (12.6, -88.0)], 9.0, 12.0, 'hull', 0.2)
        port('sternport', 12.0, -101.6, 10.0)
        part('sternside', [(5.4, -115.0), (2.6, -108.0), (7.2, -111.4), (11.2, -111.4), (8.4, -117.2), (6.6, -117.2), (6.2, -119.6), (5.4, -119.4)], 1.0, 7.0, 'dark', 0.2)
        # engine blocks on their arms
        part('forearm', [(29.4, 40.2), (33.6, 41.0), (33.6, 34.0), (30.2, 34.0)], 1.0, 5.0, 'nozzle', 0.2)
        pod('forepod', 37.4, 28.8, 1.0)
        part('aftarm', [(50.0, -50.0), (53.0, -50.0), (53.0, -55.4), (50.0, -55.4)], 1.0, 5.0, 'nozzle', 0.2)
        pod('aftpod', 57.2, -61.4, 1.09)
    sides(side)
    return {'length': 242.0, 'span': 126.4}


def argo_mpuv(M):
    """ARGO MPUV Personnel, 9.3 m, small transport tug. Kite-shaped cabin with a round top hatch and dark rear corners,
    narrow nose with a tank on each side, flat bed underneath, one engine pod on each side on a short pylon."""
    prism('bed', mirror_x([(0, 1.75), (2.0, 1.75), (2.0, 1.5), (2.12, 1.5), (2.12, -0.75), (2.0, -0.8), (2.0, -4.2), (0, -4.2)]), 0.0, 0.4, M['hull'], bevel=0.0)
    prism('cabin', mirror_x([(0, 4.4), (0.55, 4.4), (0.78, 2.6), (0.86, 1.2), (2.0, -1.0), (1.65, -2.0), (1.7, -3.2), (1.2, -3.9), (0, -3.9)]), 0.4, 2.0, M['hull'], bevel=0.05)
    prism('nose', mirror_x([(0, 4.3), (0.42, 4.3), (0.42, 3.6), (0, 3.6)]), 2.0, 2.2, M['nozzle'], bevel=0.0)
    prism('hatch_fore', mirror_x([(0, 3.45), (0.35, 3.45), (0.35, 2.2), (0, 2.1)]), 2.0, 2.2, M['dark'], bevel=0.0)
    prism('hatch_mid', mirror_x([(0, 1.9), (0.33, 1.9), (0.3, 0.55), (0, 0.45)]), 2.0, 2.3, M['dark'], bevel=0.0)
    cyl('manhole', (0, -0.1, 2.05), 0.62, 0.2, M['nozzle'], axis='Z', verts=28, bevel=0.0)
    cyl('manhole_in', (0, -0.1, 2.2), 0.36, 0.15, M['dark'], axis='Z', verts=20, bevel=0.0)
    box('keel', (0, -3.0, 2.05), (0.2, 1.9, 0.2), M['nozzle'], bevel=0.0)
    box('frontrail', (0, 4.6, 1.0), (1.55, 0.09, 0.1), M['dark'], bevel=0.0)
    box('tailbar', (0, -4.36, 0.6), (2.5, 0.42, 0.4), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.0):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # nose rail, side tank, cabin edge strip, step
        part('rail', [(0.72, 4.64), (0.8, 4.64), (0.86, 4.0), (0.74, 4.0)], 0.9, 1.1, 'dark')
        part('tank', [(0.6, 4.0), (1.1, 4.0), (1.22, 3.8), (1.28, 3.2), (1.1, 2.9), (0.7, 2.9)], 0.3, 1.3, 'dark')
        part('nosestrip', [(0.5, 4.35), (0.6, 4.35), (0.95, 2.5), (0.82, 2.2), (0.75, 2.6)], 1.2, 2.1, 'dark')
        part('step', [(0.7, 3.0), (0.95, 2.9), (1.0, 2.25), (1.15, 2.2), (1.15, 1.2), (1.45, 0.4), (1.4, 0.05), (0.86, 1.2)], 0.4, 1.2, 'dark')
        part('fender', [(1.7, 1.45), (2.0, 1.45), (2.0, 0.25), (1.7, 0.25)], 0.4, 0.7, 'dark')
        # roof: grab rail, port, slot, rear vent, dark corner
        box(f'grab_{n}', (s * 0.9, 0.05, 2.1), (0.1, 1.25, 0.2), M['dark'], bevel=0.0)
        cyl(f'port_{n}', (s * 1.05, -1.55, 2.05), 0.24, 0.2, M['dark'], axis='Z', verts=16, bevel=0.0)
        box(f'slot_{n}', (s * 0.4, -1.85, 2.1), (0.15, 1.4, 0.2), M['dark'], bevel=0.0)
        part('corner', [(1.95, -1.1), (2.3, -1.85), (2.3, -2.9), (1.7, -3.2), (1.62, -2.0)], 0.4, 2.2, 'dark')
        part('vent', [(0.3, -3.75), (1.1, -3.75), (1.6, -3.3), (1.75, -3.5), (1.3, -4.05), (0.3, -4.05)], 0.6, 2.2, 'nozzle')
        # cargo clamps on the bed
        for i, y in enumerate((1.38, -1.2, -3.85)):
            box(f'clamp{i}_{n}', (s * 2.1, y, 0.5), (0.26, 0.36, 0.5), M['nozzle'], bevel=0.0)
        # pylon and engine pod
        part('pylon', [(2.2, -1.75), (2.6, -1.9), (2.6, -2.45), (2.25, -2.6)], 0.6, 1.4, 'nozzle')
        part('pod', [(2.76, 0.0), (3.55, 0.0), (3.6, -0.9), (3.75, -1.0), (3.75, -2.75), (3.5, -3.3), (3.45, -3.62), (2.9, -3.62), (2.85, -3.3), (2.55, -2.75), (2.55, -1.0), (2.7, -0.9)], 0.2, 1.8, 'dark', 0.03)
        part('podtop', [(2.8, -0.15), (3.5, -0.15), (3.5, -2.7), (3.4, -3.5), (2.95, -3.5), (2.8, -2.7)], 1.8, 2.1, 'hull')
        box(f'podcap_{n}', (s * 3.15, -0.03, 1.0), (0.8, 0.2, 1.7), M['nozzle'], bevel=0.0)
        box(f'podport_{n}', (s * 3.18, -1.05, 2.15), (0.28, 0.4, 0.15), M['dark'], bevel=0.0)
        box(f'podslot_{n}', (s * 3.15, -2.25, 2.15), (0.32, 0.6, 0.15), M['nozzle'], bevel=0.0)
    sides(side)
    return {'length': 9.3, 'span': 7.5}


def argo_atls(M):
    """ARGO ATLS, 2 m, power suit. Open cage around the pilot with a pack behind, a thick arm on each side:
    a short tool on the left hand, the long tractor tool on the right hand (the only lopsided shape here)."""
    prism('frame', mirror_x([(0, 0.27), (0.2, 0.3), (0.36, 0.26), (0.44, 0.0), (0.42, -0.72), (0.29, -0.8), (0.27, -0.98), (0, -0.98)]), 0.0, 1.6, M['dark'], bevel=0.0)
    prism('seat', mirror_x([(0, 0.2), (0.14, 0.2), (0.16, -0.32), (0, -0.32)]), 1.6, 1.7, M['nozzle'], bevel=0.0)
    box('cagebar', (0, -0.06, 1.8), (0.42, 0.045, 0.1), M['hull'], bevel=0.0)
    prism('headrest', mirror_x([(0, -0.32), (0.16, -0.32), (0.13, -0.47), (0, -0.47)]), 1.6, 1.9, M['hull'], bevel=0.0)
    prism('pack', mirror_x([(0, -0.47), (0.17, -0.47), (0.2, -0.93), (0, -0.93)]), 1.6, 2.0, M['hull'], bevel=0.0)
    box('packslot', (0, -0.62, 2.05), (0.18, 0.18, 0.1), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.0):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('visor', [(0.14, 0.27), (0.22, 0.3), (0.37, 0.26), (0.4, 0.14), (0.3, 0.14), (0.27, 0.2), (0.14, 0.2)], 1.6, 1.9, 'hull')
        box(f'cagerail_{n}', (s * 0.21, -0.12, 1.8), (0.045, 0.62, 0.15), M['hull'], bevel=0.0)
        # shoulder bar, upper arm, forearm, elbow
        part('shoulder', [(0.34, 0.25), (0.72, 0.25), (0.72, 0.12), (0.34, 0.12)], 0.8, 1.8, 'dark')
        part('upperarm', [(0.42, 0.12), (0.74, 0.12), (0.78, -0.3), (0.42, -0.3)], 0.6, 1.7, 'hull')
        part('forearm', [(0.42, -0.3), (0.78, -0.3), (0.83, -0.62), (0.8, -0.7), (0.68, -0.8), (0.65, -0.86), (0.47, -0.86), (0.42, -0.68)], 0.5, 1.6, 'hull')
        part('joint', [(0.4, -0.2), (0.6, -0.24), (0.62, -0.38), (0.4, -0.4)], 1.7, 1.8, 'nozzle')
        part('elbow', [(0.48, -0.7), (0.62, -0.7), (0.62, -0.94), (0.5, -0.94)], 1.6, 1.8, 'dark')
    sides(side)
    # left hand: short tool
    prism('tool_l', [(-0.66, 0.6), (-0.42, 0.6), (-0.42, 0.25), (-0.62, 0.25), (-0.66, 0.42)], 0.6, 1.4, M['dark'], bevel=0.0)
    box('tooltip_l', (-0.54, 0.53, 1.45), (0.24, 0.07, 0.1), M['hull'], bevel=0.0)
    # right hand: long tractor tool with claws
    prism('tool_r', [(0.45, 0.72), (0.6, 0.72), (0.58, 0.44), (0.66, 0.4), (0.68, 0.25), (0.45, 0.25)], 0.6, 1.4, M['dark'], bevel=0.0)
    prism('claw_a', [(0.33, 0.72), (0.4, 0.92), (0.49, 1.01), (0.5, 0.55), (0.42, 0.56)], 0.6, 1.5, M['hull'], bevel=0.0)
    prism('claw_b', [(0.56, 1.01), (0.64, 0.92), (0.71, 0.72), (0.63, 0.56), (0.55, 0.55)], 0.6, 1.5, M['hull'], bevel=0.0)
    box('toolbar', (0.525, 0.78, 1.5), (0.07, 0.46, 0.2), M['nozzle'], bevel=0.0)
    return {'length': 2.0, 'span': 1.75}


def argo_srv(M):
    """ARGO SRV, 31.4 m, tug. Dark cab in front of a long wedge body with a round tractor turret, a big folded tractor
    boom down the middle, two long engine booms at the rear and four thrusters on short arms."""
    prism('cab', mirror_x([(0, 15.6), (1.35, 15.6), (1.6, 14.6), (1.95, 12.9), (0, 12.9)]), 0.6, 3.4, M['dark'], bevel=0.08)
    box('cabhatch', (0.4, 14.5, 3.45), (0.5, 0.9, 0.15), M['nozzle'], bevel=0.0)
    box('cabhatch_l', (-0.45, 14.6, 3.45), (0.6, 0.7, 0.15), M['nozzle'], bevel=0.0)
    prism('body', mirror_x([(0, 12.9), (1.95, 12.9), (2.8, 9.0), (3.5, 5.6), (3.6, 3.9), (1.8, -0.35), (0, -0.35)]), 0.6, 4.0, M['hull'], bevel=0.12)
    prism('neck', mirror_x([(0, 12.9), (0.5, 12.9), (0.55, 10.8), (0, 10.8)]), 4.0, 4.1, M['dark'], bevel=0.0)
    prism('wedge', mirror_x([(0, 10.8), (0.65, 10.8), (1.4, 6.6), (1.4, 5.4), (0, 5.4)]), 4.0, 4.3, M['dark'], bevel=0.0)
    box('wedgevent', (0, 7.2, 4.4), (0.95, 1.4, 0.2), M['nozzle'], bevel=0.0)
    # tractor turret in its ring
    cyl('ring', (0, 3.95, 4.2), 2.0, 0.6, M['dark'], axis='Z', verts=36, bevel=0.0)
    cyl('ring_in', (0, 3.95, 4.6), 1.2, 0.3, M['hull'], axis='Z', verts=28, bevel=0.0)
    box('turretbar', (0, 3.95, 5.1), (4.5, 1.0, 0.8), M['dark'], bevel=0.08)
    prism('taillight', mirror_x([(0, 1.45), (0.65, 1.45), (0.35, 0.95), (0, 0.95)]), 4.0, 4.1, M['dark'], bevel=0.0)
    box('tailhatch', (0, 0.4, 4.05), (1.7, 0.5, 0.15), M['nozzle'], bevel=0.0)
    # folded tractor boom
    prism('boom_bay', mirror_x([(0, 0.2), (1.2, 0.2), (1.2, -4.6), (0, -4.6)]), 0.4, 1.6, M['nozzle'], bevel=0.0)
    box('boom_a', (0, -2.6, 2.4), (1.25, 2.6, 1.4), M['dark'], bevel=0.08)
    box('boom_b', (0, -4.8, 2.2), (0.8, 2.2, 1.0), M['nozzle'], bevel=0.0)
    box('boom_joint', (0, -5.7, 2.6), (2.5, 0.85, 1.0), M['dark'], bevel=0.08)
    box('boom_c', (0, -8.0, 2.2), (0.95, 4.6, 1.0), M['hull'], bevel=0.05)
    for x, n in ((0.62, 'R'), (-0.62, 'L')):
        box(f'boomrod_{n}', (x, -7.6, 1.8), (0.4, 4.2, 0.5), M['nozzle'], bevel=0.0)
    box('boom_d', (0, -10.8, 2.0), (0.62, 1.8, 0.8), M['dark'], bevel=0.0)
    box('boom_e', (0, -12.45, 2.0), (1.5, 0.9, 1.0), M['dark'], bevel=0.05)
    prism('boom_f', mirror_x([(0, -11.5), (0.45, -11.5), (0.35, -13.3), (0.95, -13.5), (0.6, -14.2), (0, -14.2)]), 1.2, 2.4, M['nozzle'], bevel=0.0)
    prism('dish', mirror_x([(0, -14.1), (0.7, -14.2), (1.75, -14.7), (1.2, -15.1), (0.4, -15.3), (0.2, -15.7), (0, -15.7)]), 0.8, 2.8, M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.06):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # side box beside the cab, dark flank
        part('sidebox', [(1.6, 14.4), (3.95, 14.4), (3.95, 11.0), (3.6, 5.2), (2.4, 9.8), (1.7, 12.9)], 0.3, 2.4, 'dark')
        part('sidetank', [(2.35, 12.7), (3.5, 12.7), (3.5, 6.2), (3.3, 6.6), (2.7, 9.4), (2.15, 11.9)], 2.4, 3.4, 'hull')
        part('flank', [(3.4, 11.4), (4.35, 11.4), (4.6, 8.8), (4.6, 4.5), (4.5, 1.5), (4.6, 0.8), (4.6, -1.8), (3.8, -2.2), (2.6, -1.0), (1.7, -0.6), (3.5, 3.9), (3.4, 5.6)], 0.3, 2.2, 'dark')
        part('flankplate', [(3.3, 2.9), (3.9, 2.6), (3.9, 0.0), (2.2, 0.0)], 2.2, 3.0, 'nozzle', 0.0)
        part('roofline', [(1.0, 12.9), (1.15, 12.9), (2.15, 6.2), (2.0, 6.2)], 4.0, 4.1, 'dark', 0.0)
        part('window', [(2.4, 9.5), (2.65, 9.4), (2.75, 8.4), (2.5, 8.3), (2.3, 8.6)], 4.0, 4.1, 'glass', 0.0)
        part('handrail', [(3.0, 3.75), (3.2, 3.7), (2.8, 1.8), (1.65, 0.45), (1.55, 0.6), (2.6, 1.9)], 4.0, 4.2, 'dark', 0.0)
        # rear plate with the hazard corner
        part('rearplate', [(0.6, -0.3), (4.0, -0.3), (4.0, -3.7), (2.5, -5.0), (0.6, -5.0)], 0.6, 2.4, 'hull')
        part('rearpanel', [(1.3, -0.7), (3.0, -0.7), (2.9, -2.4), (2.0, -3.6), (1.3, -2.4)], 2.4, 2.6, 'dark', 0.0)
        part('rearstripe', [(1.1, -2.2), (1.8, -3.4), (1.8, -4.3), (1.1, -4.3)], 2.4, 2.5, 'nozzle', 0.0)
        # engine boom: orange upper half, inner truss, end block and nozzle
        part('truss', [(3.7, -1.4), (5.2, -1.4), (5.2, -13.2), (4.0, -13.2), (3.5, -12.4), (3.5, -4.2)], 0.4, 2.6, 'dark')
        for i, y in enumerate((-6.6, -8.6, -10.6)):
            part(f'trussbay{i}', [(3.7, y + 0.8), (4.45, y + 0.4), (4.45, y - 0.5), (3.7, y - 0.9)], 2.6, 2.8, 'nozzle', 0.0)
        part('trussport', [(3.1, -5.0), (3.5, -5.0), (3.5, -10.9), (3.1, -10.9)], 0.6, 1.6, 'nozzle', 0.0)
        part('intakelip', [(4.7, 1.5), (7.25, 1.5), (7.25, 0.8), (4.45, 0.8)], 0.8, 3.4, 'nozzle')
        part('boomhull', [(4.45, 0.85), (7.7, 0.85), (7.75, -4.6), (7.5, -5.2), (7.5, -10.5), (6.9, -10.5), (6.2, -11.4), (5.55, -11.4), (4.65, -10.5), (4.65, -7.0), (5.0, -6.4), (5.0, -1.8), (4.45, -1.8)], 0.2, 4.2, 'hull', 0.12)
        part('boomline', [(5.0, 0.85), (5.15, 0.85), (5.35, -5.0), (5.35, -9.0), (5.2, -9.0), (5.2, -5.0)], 4.2, 4.3, 'dark', 0.0)
        part('boomedge', [(7.0, 0.4), (7.15, 0.4), (7.15, -9.0), (7.0, -9.0)], 4.2, 4.3, 'dark', 0.0)
        box(f'boomhatch_{n}', (s * 6.3, -3.6, 4.25), (1.1, 0.8, 0.2), M['nozzle'], bevel=0.0)
        part('boomtail', [(5.55, -9.15), (7.15, -9.15), (7.15, -9.8), (6.3, -11.2), (6.0, -11.2), (5.55, -10.1)], 4.2, 4.4, 'dark', 0.0)
        part('sideguard', [(7.4, -4.6), (7.75, -4.6), (8.2, -5.6), (8.2, -7.2), (8.6, -7.6), (8.6, -10.2), (8.2, -10.45), (7.4, -10.45)], 0.6, 1.8, 'hull', 0.0)
        part('elbow', [(4.0, -2.6), (4.9, -2.6), (4.9, -5.4), (5.5, -5.6), (5.5, -6.2), (4.6, -6.2), (4.6, -4.6), (4.0, -4.0)], 2.6, 4.4, 'dark')
        part('endblock', [(4.3, -10.6), (7.25, -10.6), (7.25, -13.2), (4.4, -13.2), (4.0, -12.6), (4.3, -12.4)], 0.6, 3.2, 'dark')
        part('endport', [(5.0, -11.3), (6.2, -11.3), (6.2, -13.0), (5.0, -13.0)], 3.2, 3.4, 'nozzle', 0.0)
        part('endcollar', [(4.15, -13.2), (7.2, -13.2), (7.2, -13.9), (6.8, -14.3), (4.6, -14.3), (4.15, -13.9)], 0.8, 3.6, 'hull', 0.0)
        part('nozzle', [(4.6, -14.3), (6.6, -14.3), (6.5, -15.65), (4.65, -15.65)], 0.6, 2.8, 'nozzle')
        # disc on the inner side of the end block
        part('discarm', [(3.0, -11.7), (3.6, -11.7), (3.6, -12.8), (3.0, -12.8)], 1.0, 2.0, 'nozzle', 0.0)
        part('disc', [(2.3, -11.0), (2.8, -10.9), (3.1, -11.4), (3.1, -13.0), (2.8, -13.4), (2.4, -13.3), (2.2, -12.6), (2.2, -11.6)], 0.4, 2.4, 'dark')
        # three thrusters on arms
        def thruster(name, x0, x1, y0, y1, xa, w):
            ym = (y0 + y1) / 2
            box(f'{name}_arm_{n}', (s * (xa + x0) / 2, ym, 1.4), (x0 - xa + 0.3, w, 1.0), M['nozzle'], bevel=0.0)
            box(f'{name}_{n}', (s * (x0 + x1) / 2, (y0 - 0.35 + y1) / 2, 1.6), (x1 - x0, y0 - y1 - 0.35, 2.0), M['hull'], bevel=0.06)
            box(f'{name}_fins_{n}', (s * (x0 + x1) / 2, y0 - 0.17, 1.6), (x1 - x0 - 0.1, 0.36, 1.8), M['nozzle'], bevel=0.0)
            box(f'{name}_port_{n}', (s * (x0 + x1) / 2, ym, 2.7), (0.3, (y0 - y1) * 0.36, 0.2), M['dark'], bevel=0.0)
        thruster('fore', 5.0, 6.25, 8.4, 5.75, 3.9, 1.6)
        thruster('mid', 9.2, 10.45, -1.9, -4.85, 7.6, 2.0)
        thruster('aft', 8.3, 9.2, -11.3, -13.3, 7.2, 1.6)
    sides(side)
    return {'length': 31.4, 'span': 21.0}


def argo_raft(M):
    """ARGO RAFT, 39.5 m, container hauler. Broad flat front hull with a crane turret in a round well, two legs
    around the cargo deck, open pipe and frame work behind it, two long container clamps, dark rear blocks and
    four engine pods, each with a thruster outside."""
    prism('hull', mirror_x([(0, 18.0), (1.7, 18.2), (2.9, 18.3), (3.1, 17.8), (3.9, 17.7), (4.3, 16.2), (5.2, 12.0), (6.0, 9.2), (6.1, 7.4), (5.1, 4.8), (5.1, -0.8), (3.4, -0.8), (3.4, 3.5), (2.1, 4.75), (0, 4.75)]), 0.8, 4.0, M['hull'], bevel=0.15)
    # nose deck between the docking posts
    prism('nosebar', mirror_x([(0, 18.6), (1.2, 18.6), (1.4, 17.6), (0, 17.6)]), 0.6, 3.0, M['nozzle'], bevel=0.0)
    prism('nosedeck', mirror_x([(0, 17.6), (1.2, 17.6), (1.3, 12.8), (0, 12.8)]), 4.0, 4.3, M['dark'], bevel=0.0)
    box('nosepanel', (0, 15.2, 4.4), (1.3, 2.4, 0.2), M['hull'], bevel=0.0)
    box('channel', (0, 11.6, 4.1), (1.5, 2.4, 0.2), M['nozzle'], bevel=0.0)
    # crane turret and its arm
    cyl('well', (0, 8.2, 4.1), 1.95, 0.3, M['dark'], axis='Z', verts=36, bevel=0.0)
    cyl('well_in', (0, 8.2, 4.4), 1.25, 0.3, M['nozzle'], axis='Z', verts=28, bevel=0.0)
    box('cranehead', (0, 8.3, 4.9), (1.7, 1.1, 0.7), M['hull'], bevel=0.05)
    box('cranearm', (0, 5.9, 4.7), (0.9, 3.6, 0.7), M['dark'], bevel=0.05)
    box('cranejoint', (0, 4.1, 4.9), (1.1, 1.2, 0.8), M['hull'], bevel=0.05)
    # cargo deck and tail hatch
    prism('deck', mirror_x([(0, 5.4), (1.85, 5.4), (1.85, -1.6), (1.4, -1.8), (0, -1.8)]), 0.6, 3.0, M['hull'], bevel=0.08)
    box('deckplate', (0, 0.3, 3.05), (2.3, 2.3, 0.15), M['nozzle'], bevel=0.0)
    box('deckgear', (0, 2.8, 3.2), (2.8, 0.7, 0.5), M['dark'], bevel=0.0)
    prism('tailhatch', mirror_x([(0, -1.8), (1.35, -1.8), (0.95, -4.0), (0.7, -4.3), (0, -4.3)]), 0.4, 2.2, M['dark'], bevel=0.05)
    prism('tailhatch_in', mirror_x([(0, -2.8), (0.8, -2.8), (0.6, -3.9), (0, -3.9)]), 2.2, 2.4, M['nozzle'], bevel=0.0)
    # cross plates and the cargo grab between the clamps
    box('crossplate_a', (0, -4.4, 0.3), (6.0, 2.4, 0.6), M['nozzle'], bevel=0.0)
    box('crossplate_b', (0, -9.0, 0.3), (6.0, 2.4, 0.6), M['nozzle'], bevel=0.0)
    box('crossplate_c', (0, -13.2, 0.3), (5.6, 2.8, 0.6), M['nozzle'], bevel=0.0)
    box('grabbar', (0, -12.5, 2.2), (3.7, 0.95, 1.0), M['dark'], bevel=0.05)
    prism('grab', mirror_x([(0, -12.9), (1.8, -12.9), (1.8, -13.8), (0.8, -13.9), (0.6, -13.4), (0, -13.4)]), 0.8, 1.6, M['hull'], bevel=0.0)
    box('grabtop', (0, -11.65, 1.8), (2.6, 0.7, 0.8), M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.08):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # docking post, window, hull lines, wing block with its grill
        part('post', [(1.6, 19.7), (2.65, 19.7), (2.65, 19.3), (2.5, 19.2), (2.5, 18.0), (1.7, 18.0), (1.7, 19.2), (1.6, 19.3)], 1.0, 3.6, 'dark', 0.0)
        part('window', [(2.8, 15.4), (3.7, 15.4), (4.05, 13.5), (3.1, 13.5)], 4.0, 4.1, 'dark', 0.0)
        part('windowglass', [(3.05, 15.1), (3.45, 15.1), (3.65, 13.8), (3.25, 13.8)], 4.1, 4.2, 'glass', 0.0)
        part('noseline', [(2.2, 17.8), (2.35, 17.8), (2.7, 13.0), (3.7, 11.2), (5.9, 9.0), (5.8, 8.8), (3.5, 11.0), (2.5, 12.9)], 4.0, 4.1, 'dark', 0.0)
        cyl(f'light_{n}', (s * 2.55, 9.8, 4.05), 0.3, 0.2, M['dark'], axis='Z', verts=12, bevel=0.0)
        part('wingbox', [(4.6, 14.0), (5.6, 14.0), (5.6, 12.0), (5.0, 12.0)], 0.4, 2.0, 'dark', 0.0)
        part('wingintake', [(5.6, 12.8), (7.0, 12.8), (7.0, 12.0), (5.6, 12.0)], 0.6, 2.2, 'nozzle', 0.0)
        part('wing', [(5.0, 12.1), (7.6, 12.1), (7.6, 10.4), (7.2, 10.2), (7.2, 7.6), (6.0, 7.4), (5.8, 9.0)], 0.6, 3.2, 'hull')
        part('wingplate', [(5.7, 11.8), (7.4, 11.8), (7.4, 10.7), (5.9, 10.7)], 3.2, 3.3, 'dark', 0.0)
        # dark side plate, deck panel, side frame with braces
        part('sideplate', [(6.05, 7.4), (6.0, 0.7), (5.0, -0.8), (4.9, 4.7)], 0.5, 3.4, 'dark')
        part('legpanel', [(4.3, 3.0), (5.0, 3.0), (5.0, -0.1), (4.3, -0.1)], 4.0, 4.1, 'dark', 0.0)
        part('gearbox', [(5.0, 7.6), (7.2, 7.6), (7.7, 6.2), (7.7, 5.2), (6.8, 4.6), (5.0, 4.4)], 0.4, 2.2, 'nozzle', 0.0)
        part('gearplate', [(6.2, 5.8), (7.2, 6.0), (7.2, 4.9), (6.2, 4.7)], 2.2, 2.5, 'hull', 0.0)
        part('crossbar', [(5.8, 4.5), (8.3, 4.5), (8.3, 3.5), (5.8, 3.5)], 1.0, 2.6, 'dark')
        part('strut', [(6.2, 3.5), (7.2, 3.5), (6.9, 2.0), (6.2, 1.2)], 0.8, 1.6, 'hull', 0.0)
        part('brace', [(7.6, 3.6), (8.1, 3.6), (8.0, 2.2), (6.1, 0.2), (6.0, 0.9), (7.6, 2.4)], 0.8, 1.8, 'hull', 0.0)
        # open frame: outer and inner rails with gas bottles, struts to the rear block
        part('innerrail', [(1.6, 5.4), (2.6, 5.4), (3.6, 4.4), (3.6, -1.0), (3.2, -4.2), (2.1, -4.2), (2.0, -1.8), (1.8, -1.6)], 0.4, 1.8, 'nozzle', 0.0)
        part('frame', [(3.0, -0.6), (5.2, -0.6), (6.1, 0.7), (6.3, -0.7), (6.5, -2.4), (6.4, -5.0), (5.2, -5.4), (5.0, -9.6), (3.0, -9.6)], 0.3, 1.4, 'nozzle', 0.0)
        part('railouter', [(7.7, 3.6), (8.2, 3.6), (8.2, -2.4), (7.7, -2.4)], 0.8, 1.6, 'dark', 0.0)
        part('railinner', [(6.2, 0.2), (6.7, 0.0), (6.7, -2.4), (6.2, -2.4)], 0.8, 1.6, 'dark', 0.0)
        part('bottle_in', [(4.8, -2.3), (6.5, -2.3), (6.5, -4.8), (4.8, -4.8)], 1.0, 2.6, 'dark')
        part('bottleport_in', [(5.2, -2.8), (6.1, -2.8), (6.1, -4.3), (5.2, -4.3)], 2.6, 2.8, 'nozzle', 0.0)
        part('bottle_out', [(6.9, -2.1), (8.4, -2.1), (8.4, -4.4), (6.9, -4.4)], 1.0, 2.6, 'dark')
        part('bottleport_out', [(7.2, -2.6), (8.0, -2.6), (8.0, -3.9), (7.2, -3.9)], 2.6, 2.8, 'nozzle', 0.0)
        part('neck_in', [(5.2, -4.7), (6.3, -4.7), (6.1, -6.2), (5.5, -7.8), (5.5, -10.0), (4.7, -10.0), (4.7, -7.8), (5.2, -6.2)], 0.8, 1.8, 'dark', 0.0)
        part('neck_out', [(7.4, -4.3), (8.4, -4.3), (8.4, -6.2), (7.6, -8.0), (7.6, -10.0), (6.8, -10.0), (6.8, -7.8), (7.4, -6.2)], 0.8, 1.8, 'dark', 0.0)
        part('postrear', [(5.4, -7.0), (6.9, -7.0), (6.9, -10.0), (5.4, -10.0)], 0.6, 1.4, 'nozzle', 0.0)
        # container clamp: dark beam, orange jaws, long pad at the rear
        part('beam', [(2.6, -4.2), (4.2, -4.2), (4.2, -15.2), (2.6, -15.2)], 0.6, 3.0, 'dark')
        for i, (y0, y1) in enumerate(((-6.2, -8.2), (-9.0, -10.6), (-11.4, -13.9))):
            box(f'beambox{i}_{n}', (s * 3.4, (y0 + y1) / 2, 3.1), (1.0, y0 - y1, 0.3), M['nozzle'], bevel=0.0)
        part('jaw', [(1.15, -4.9), (2.7, -4.9), (2.7, -10.4), (2.0, -9.9), (1.2, -9.3), (1.2, -8.6), (1.9, -8.2), (1.9, -7.2), (1.15, -6.6)], 0.8, 2.4, 'hull')
        part('claw_a', [(1.5, -10.8), (2.7, -10.8), (2.7, -11.5), (1.5, -11.5)], 0.8, 2.2, 'dark', 0.0)
        part('claw_b', [(1.5, -14.2), (2.7, -14.2), (2.7, -14.9), (1.5, -14.9)], 0.8, 2.2, 'dark', 0.0)
        part('pad', [(2.8, -15.1), (4.45, -15.1), (4.45, -19.2), (2.85, -19.6), (2.8, -18.2)], 0.4, 3.2, 'hull', 0.1)
        box(f'padslot_{n}', (s * 3.65, -17.0, 3.25), (0.4, 2.4, 0.2), M['dark'], bevel=0.0)
        part('padfoot', [(1.95, -16.0), (2.85, -15.6), (2.85, -17.5), (1.95, -17.5)], 0.2, 1.2, 'dark', 0.0)
        # rear block
        part('rearblock', [(4.2, -9.4), (7.0, -9.0), (7.8, -9.2), (7.8, -16.0), (6.0, -16.8), (4.2, -15.2)], 0.4, 3.6, 'dark', 0.12)
        part('rearstep', [(4.6, -10.6), (7.5, -10.6), (7.5, -12.4), (4.6, -12.4)], 3.6, 3.9, 'hull', 0.0)
        part('rearwindow', [(5.9, -13.7), (6.9, -13.7), (6.9, -15.4), (5.9, -15.4)], 3.6, 3.8, 'glass', 0.0)
        # engine pods with thruster, front and rear alike
        for i, dy in (('f', 0.0), ('r', -20.0)):
            def pod(name, outline, z0, z1, m, bevel=0.06):
                part(f'{name}_{i}', [(x, y + dy) for x, y in outline], z0, z1, m, bevel)
            pod('podlink', [(7.1, 10.2), (8.2, 10.2), (8.2, 8.0), (7.1, 8.0)], 0.6, 2.4, 'nozzle')
            pod('podcap', [(8.15, 12.0), (9.25, 12.0), (9.25, 10.8), (8.9, 10.4), (8.3, 10.4), (8.05, 10.9)], 0.4, 3.2, 'dark')
            pod('podfin', [(8.2, 12.3), (8.8, 12.3), (8.8, 12.0), (8.2, 12.0)], 0.6, 2.0, 'nozzle', 0.0)
            pod('pod', [(7.95, 10.5), (9.3, 10.5), (9.35, 5.4), (9.75, 5.3), (9.75, 4.3), (7.85, 4.1), (7.75, 7.8)], 0.2, 3.0, 'hull', 0.1)
            pod('podbay', [(8.3, 6.8), (8.9, 6.8), (8.9, 5.2), (8.3, 5.2)], 3.0, 3.2, 'dark', 0.0)
            pod('podline', [(8.55, 10.4), (8.7, 10.4), (8.7, 7.4), (8.55, 7.4)], 3.0, 3.1, 'nozzle', 0.0)
            pod('podfoot', [(7.9, 4.2), (9.2, 4.2), (9.0, 2.6), (9.3, 2.1), (8.0, 2.1), (8.3, 2.7), (8.1, 3.4)], 0.0, 1.6, 'nozzle')
            pod('thrusterlink', [(9.2, 9.9), (9.8, 9.9), (9.8, 8.2), (9.2, 8.2)], 0.8, 2.0, 'nozzle', 0.0)
            pod('grill', [(9.75, 11.3), (10.9, 10.9), (11.0, 10.3), (9.75, 10.3)], 0.6, 2.4, 'nozzle', 0.0)
            pod('thruster', [(9.75, 10.4), (11.4, 10.2), (11.4, 8.4), (11.0, 8.1), (9.75, 8.1)], 0.4, 2.8, 'hull')
            pod('thrusterport', [(10.2, 9.6), (10.5, 9.6), (10.5, 8.6), (10.2, 8.6)], 2.8, 3.0, 'dark', 0.0)
            pod('thrustertail', [(9.75, 8.1), (11.0, 8.1), (10.9, 7.2), (10.75, 6.6), (10.2, 6.6), (10.0, 7.2)], 0.6, 2.4, 'dark')
        part('landingfoot', [(4.4, -15.6), (7.9, -15.6), (7.9, -16.4), (7.5, -17.2), (7.5, -18.0), (5.8, -18.0), (5.8, -17.5), (6.3, -16.9)], 0.0, 0.6, 'nozzle', 0.0)
    sides(side)
    return {'length': 39.5, 'span': 22.9}


def _argo_hauler(M, k=1.0, dy=0.0):
    """Shared base of the ARGO MOLE and MOTH: angular cab, long hull that is widest behind the turret, dark spine,
    pipes, side boxes, arm pods beside the hull, twin engine blocks and outer thrusters at the rear.
    k and dy scale and shift the plan view (the MOTH sits a little further back and is a little smaller)."""
    def top(name, outline, z0, z1, m, bevel=0.1):
        prism(name, mirror_x([(x * k, y * k + dy) for x, y in outline]), z0, z1, M[m], bevel=bevel)

    # cab roof with the window band, main hull
    top('nosebar', [(0, 21.9), (2.4, 21.9), (2.6, 21.4), (0, 21.4)], 1.0, 4.4, 'dark', 0.0)
    top('hull', [(0, 21.5), (2.6, 21.5), (3.85, 16.7), (4.9, 16.0), (5.3, 13.0), (5.6, 11.0), (6.1, 9.3), (7.3, 4.6), (7.3, 3.8), (6.0, 0.0), (5.4, -2.0), (5.4, -7.3),
                 (4.6, -8.8), (4.6, -14.6), (4.2, -15.4), (0, -15.4)], 0.6, 4.6, 'hull', 0.15)
    top('cabroof', [(0, 21.4), (1.8, 21.4), (2.4, 17.9), (0, 17.9)], 4.6, 5.0, 'hull', 0.0)
    top('cabband', [(0, 18.75), (2.25, 18.75), (3.3, 18.5), (3.35, 18.25), (2.3, 18.45), (0, 18.45)], 5.0, 5.2, 'dark', 0.0)
    top('cabbar', [(0, 17.9), (2.4, 17.9), (2.45, 17.45), (0, 17.45)], 4.6, 5.1, 'nozzle', 0.0)
    # dark spine: wedge, triangle recess, vent, long back with louvres, bands and tail
    top('wedge', [(0, 17.4), (0.45, 17.4), (1.65, 11.4), (1.7, 8.6), (2.6, 8.2), (2.9, 6.6), (2.3, 4.6), (1.9, 3.3), (2.7, 3.1), (2.4, 2.4), (0, 2.4)], 4.6, 5.2, 'dark')
    top('wedgepanel', [(0, 15.0), (0.55, 15.0), (0.9, 13.1), (0, 13.1)], 5.2, 5.4, 'hull', 0.0)
    top('recess', [(0, 12.8), (0.2, 12.8), (1.05, 9.7), (0, 9.7)], 5.2, 5.3, 'nozzle', 0.0)
    top('turretvent', [(0, 5.6), (0.9, 5.6), (0.8, 3.4), (0, 3.4)], 5.2, 5.4, 'nozzle', 0.0)
    top('spine', [(0, 2.4), (2.6, 2.4), (2.7, -0.9), (2.8, -14.0), (2.8, -17.8), (2.2, -18.8), (0, -18.8)], 1.0, 5.4, 'dark')
    top('louvreframe', [(0, -1.4), (1.6, -1.4), (1.6, -7.9), (0, -7.9)], 5.4, 5.7, 'hull', 0.0)
    top('louvre', [(0, -2.5), (0.95, -2.5), (0.95, -7.5), (0, -7.5)], 5.7, 5.9, 'nozzle', 0.0)
    top('band_a', [(0, -10.9), (1.35, -10.9), (1.35, -12.8), (0, -12.8)], 5.4, 5.7, 'hull', 0.0)
    top('band_b', [(0, -13.3), (1.35, -13.3), (1.35, -14.6), (0, -14.6)], 5.4, 5.6, 'nozzle', 0.0)
    top('tailplate', [(0, -15.0), (1.2, -15.0), (1.2, -16.8), (0, -16.8)], 5.4, 5.7, 'hull', 0.0)
    top('tailbay', [(0, -17.2), (1.0, -17.2), (0.8, -18.6), (0, -18.6)], 5.4, 5.5, 'nozzle', 0.0)
    top('rampbar', [(0, -18.7), (2.8, -18.7), (2.7, -19.4), (1.7, -19.4), (1.5, -19.0), (0, -19.1)], 0.6, 2.0, 'nozzle', 0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.1):
            plate(f'{name}_{n}', [(s * x * k, y * k + dy) for x, y in outline], z0, z1, M[m], bevel=bevel)

        def pipe(name, pts, w, z0, z1, m):
            """Pipe with bends: straight bars from point to point."""
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                bar(f'{name}{i}_{n}', (s * p[0] * k, p[1] * k + dy), (s * q[0] * k, q[1] * k + dy), w * k, z0, z1, M[m])
        # cab: window pillar, roof lamp, cheek step, window
        part('pillar', [(2.15, 21.4), (2.6, 21.4), (3.9, 16.6), (3.5, 16.7)], 4.6, 4.9, 'glass', 0.0)
        part('lamp', [(1.35, 19.6), (2.4, 19.6), (2.4, 18.8), (2.1, 18.7), (2.1, 17.4), (1.6, 17.4), (1.6, 18.7), (1.35, 18.8)], 5.2, 5.6, 'dark', 0.0)
        part('cheekstep', [(3.7, 17.2), (4.6, 17.2), (4.9, 16.0), (3.9, 16.6)], 0.8, 3.6, 'hull', 0.0)
        part('window', [(3.55, 15.7), (4.6, 15.7), (4.8, 13.9), (3.9, 13.9), (3.6, 14.4)], 4.6, 4.8, 'dark', 0.0)
        part('windowglass', [(4.0, 15.3), (4.35, 15.3), (4.5, 14.2), (4.15, 14.2)], 4.8, 4.9, 'glass', 0.0)
        # raised roof panel along the spine
        part('roofpanel', [(0.45, 17.4), (2.45, 17.4), (3.9, 11.4), (4.4, 9.4), (4.4, 4.5), (3.9, 3.3), (1.9, 3.3), (2.3, 4.6), (2.9, 6.6), (2.6, 8.2), (1.7, 8.6), (1.65, 11.4)], 4.6, 5.0, 'hull', 0.0)
        part('roofvent', [(2.7, 14.1), (3.1, 14.1), (3.15, 13.0), (2.75, 13.0)], 5.0, 5.1, 'nozzle', 0.0)
        # side box beside the cab
        part('boxbase', [(5.0, 15.4), (6.3, 15.4), (6.8, 14.8), (6.8, 8.6), (6.3, 8.1), (5.4, 11.0)], 0.4, 2.2, 'nozzle')
        part('boxfin', [(6.2, 16.3), (7.5, 15.7), (7.5, 14.8), (6.2, 14.8)], 0.6, 2.4, 'dark')
        part('box_a', [(6.5, 14.9), (8.05, 14.9), (8.05, 12.9), (6.5, 12.9)], 0.6, 3.2, 'hull')
        part('box_b', [(6.65, 12.9), (8.0, 12.9), (8.0, 8.65), (6.65, 8.65)], 0.6, 3.0, 'hull')
        # spine: hatch, side rail; pipes along the back
        part('hatch', [(0.8, 0.8), (1.9, 0.8), (1.9, -0.7), (0.8, -0.7)], 5.4, 5.6, 'hull', 0.0)
        part('siderail', [(1.6, -8.2), (2.5, -8.2), (2.5, -17.0), (1.6, -17.0)], 5.4, 6.0, 'hull')
        part('tailcorner', [(1.5, -17.2), (2.8, -17.0), (2.8, -17.9), (2.2, -18.8), (1.5, -18.8)], 5.4, 5.8, 'dark', 0.0)
        pipe('pipe_a', [(3.6, 3.3), (3.6, 1.0), (4.35, -0.1), (4.35, -4.3), (3.25, -5.7), (3.25, -12.9)], 0.42, 4.6, 5.1, 'dark')
        pipe('pipe_b', [(4.7, 1.0), (4.7, -5.6), (3.8, -6.6), (3.8, -11.9)], 0.24, 4.6, 5.0, 'nozzle')
        part('rearwindow', [(3.2, -13.2), (4.1, -13.2), (4.1, -14.9), (3.2, -14.9)], 4.6, 4.8, 'glass', 0.0)
        # pylon to the arm pod with braces and the dark box behind it
        part('gillbox', [(5.4, 1.4), (6.6, 2.2), (6.6, -1.6), (5.4, -1.6)], 0.4, 2.4, 'nozzle', 0.0)
        part('brace', [(5.3, -0.9), (6.5, -0.9), (8.2, -2.4), (8.2, -2.8), (5.3, -2.8)], 0.6, 2.6, 'dark')
        part('pylon', [(5.3, -2.7), (9.4, -2.7), (9.4, -5.1), (5.3, -5.1)], 0.6, 3.6, 'dark')
        part('pylonplate', [(5.6, -3.1), (6.9, -3.1), (6.9, -4.5), (5.6, -4.5)], 3.6, 3.8, 'nozzle', 0.0)
        part('underbox', [(4.5, -5.0), (7.4, -5.0), (7.7, -7.5), (7.7, -9.6), (4.5, -9.6)], 0.2, 1.8, 'nozzle', 0.0)
        part('ladder', [(5.4, -5.3), (6.7, -5.3), (6.7, -7.3), (5.4, -7.3)], 1.8, 2.4, 'dark', 0.0)
        # arm pod: arm with its head, long shell outside
        part('arm', [(8.1, 5.0), (9.3, 5.0), (9.3, -7.9), (8.2, -7.9), (8.2, -0.2), (7.8, -0.4), (7.8, 2.8), (8.1, 3.2)], 0.4, 2.6, 'dark')
        part('armhead', [(8.35, 6.0), (9.05, 6.0), (9.1, 4.4), (8.3, 4.4)], 0.6, 2.8, 'nozzle', 0.0)
        part('armplate', [(8.35, 2.0), (9.15, 2.0), (9.15, -0.1), (8.35, -0.1)], 2.6, 2.9, 'hull', 0.0)
        cyl(f'armjoint_{n}', (s * 8.7 * k, -0.9 * k + dy, 2.8), 0.7 * k, 0.6, M['nozzle'], axis='Z', verts=20, bevel=0.0)
        part('armhook', [(8.1, -7.6), (9.5, -7.4), (9.3, -8.8), (8.9, -9.15), (8.4, -9.15), (8.1, -8.8)], 0.4, 1.0, 'nozzle', 0.0)
        part('shellin', [(9.2, 5.3), (10.9, 5.3), (10.6, 0.6), (9.2, 0.4)], 0.4, 2.0, 'nozzle', 0.0)
        part('shell', [(10.6, 5.3), (11.25, 5.3), (11.25, -5.95), (9.3, -5.95), (9.3, 1.0), (10.05, 1.7)], 0.2, 4.0, 'hull', 0.12)
        part('shelledge', [(10.6, 5.3), (10.85, 5.3), (10.35, 1.5), (9.3, 0.7), (9.3, 1.0), (10.05, 1.7)], 4.0, 4.2, 'dark', 0.0)
        part('shellport', [(10.65, -2.75), (11.45, -2.75), (11.45, -4.85), (10.65, -4.85)], 0.6, 4.2, 'dark', 0.0)
        part('shellgap', [(9.3, -5.9), (11.0, -5.9), (11.0, -6.8), (9.3, -6.8)], 0.6, 2.0, 'nozzle', 0.0)
        part('shelltail', [(9.3, -6.7), (11.25, -6.7), (11.25, -8.65), (10.7, -8.65), (9.9, -7.7), (9.3, -7.5)], 0.2, 3.8, 'hull')
        # engine block: two grey drums in front, two orange housings, skirt and nozzle
        part('enginebay', [(2.7, -14.6), (4.4, -14.6), (4.4, -9.4), (5.2, -9.4), (5.2, -20.6), (4.1, -20.2), (4.1, -18.2), (2.7, -17.6)], 0.4, 1.8, 'nozzle', 0.0)
        part('drum_in', [(4.8, -10.2), (7.4, -9.9), (7.4, -14.1), (4.8, -13.7)], 0.4, 3.8, 'dark')
        part('drum_out', [(7.1, -9.8), (9.4, -9.8), (9.6, -10.3), (9.6, -12.8), (9.3, -13.6), (9.2, -14.8), (8.0, -14.8), (7.4, -13.0), (7.0, -11.4)], 0.4, 4.4, 'hull')
        part('drumplate', [(8.1, -10.3), (9.1, -10.3), (9.1, -12.2), (8.1, -12.2)], 4.4, 4.6, 'dark', 0.0)
        part('housing_in', [(5.0, -13.6), (7.3, -13.6), (8.0, -14.6), (8.0, -20.4), (5.0, -20.4)], 0.6, 4.0, 'hull')
        part('housingfill', [(7.0, -12.6), (8.6, -13.6), (8.6, -16.0), (7.0, -16.0)], 0.2, 0.5, 'nozzle', 0.0)
        part('housingpanel', [(5.4, -14.2), (7.0, -14.2), (7.0, -17.0), (5.4, -17.0)], 4.0, 4.2, 'dark', 0.0)
        box(f'housingbar_{n}', (s * 6.2 * k, -17.9 * k + dy, 4.1), (2.2 * k, 0.9 * k, 0.3), M['nozzle'], bevel=0.0)
        part('housing_out', [(7.7, -14.4), (8.1, -14.8), (9.2, -14.8), (9.35, -14.4), (9.8, -15.0), (9.8, -20.6), (9.6, -21.0), (7.9, -20.6), (7.6, -20.2)], 0.4, 4.6, 'hull', 0.12)
        part('housinggrill', [(8.2, -15.2), (9.3, -15.2), (9.3, -16.9), (8.2, -16.9)], 4.6, 4.8, 'nozzle', 0.0)
        part('skirt', [(5.0, -20.3), (7.7, -20.3), (8.0, -20.7), (9.3, -20.8), (9.3, -21.5), (4.8, -21.6), (4.8, -20.8)], 0.8, 3.6, 'dark')
        part('nozzle', [(5.7, -21.5), (8.7, -21.5), (8.6, -22.1), (8.0, -22.4), (6.3, -22.4), (5.7, -22.1)], 0.4, 2.4, 'nozzle', 0.0)
        # outer thruster on its joint
        part('joint', [(9.4, -13.1), (9.9, -13.3), (10.2, -14.2), (10.7, -14.0), (10.7, -15.8), (10.1, -15.8), (9.9, -16.6), (9.4, -16.8)], 0.6, 2.2, 'nozzle')
        part('thrusterbase', [(11.0, -12.4), (12.2, -12.4), (12.2, -19.0), (11.0, -18.9), (10.6, -17.6), (10.6, -13.6)], 0.4, 2.4, 'dark')
        part('thrusterfin_f', [(11.4, -11.5), (12.0, -11.75), (12.0, -12.8), (11.5, -12.8)], 0.6, 2.2, 'nozzle', 0.0)
        part('thruster_a', [(11.9, -11.7), (13.45, -11.7), (13.45, -17.2), (11.9, -17.2), (11.5, -16.4), (11.5, -12.8)], 0.4, 3.4, 'hull')
        part('thrusterline', [(12.0, -12.2), (13.45, -12.2), (13.45, -12.0), (12.0, -12.0)], 3.4, 3.5, 'dark', 0.0)
        part('thruster_b', [(11.6, -17.2), (13.4, -17.2), (13.4, -19.6), (12.9, -19.6), (11.6, -19.3)], 0.4, 3.0, 'dark')
        part('thrusterfin_r', [(11.5, -19.2), (13.0, -19.6), (12.9, -20.0), (11.45, -21.0)], 0.4, 2.0, 'nozzle')
    sides(side)


def argo_mole(M):
    """ARGO MOLE, 45 m, multi-crew miner. Common ARGO hauler hull with the long bar of the mining turret across its
    round well, sensor heads on the nose and on both arm pods."""
    _argo_hauler(M)
    cyl('turretring', (0, 7.4, 5.3), 1.95, 0.3, M['hull'], axis='Z', verts=36, bevel=0.0)
    prism('turretbar', mirror_x([(0, 7.85), (2.6, 7.85), (2.9, 7.5), (2.9, 6.8), (2.7, 6.45), (0, 6.45)]), 5.4, 6.2, M['dark'], bevel=0.08)
    prism('turretbartop', mirror_x([(0, 7.55), (1.75, 7.55), (1.75, 6.7), (0, 6.7)]), 6.2, 6.4, M['hull'], bevel=0.0)
    cyl('turrethub', (0, 7.15, 6.5), 0.5, 0.3, M['dark'], axis='Z', verts=20, bevel=0.0)
    cyl('dome', (0, -9.5, 5.6), 0.7, 0.4, M['hull'], axis='Z', verts=24, bevel=0.0)
    prism('nosesensor', mirror_x([(0, 22.2), (0.7, 22.5), (0.75, 22.2), (0.4, 21.8), (0, 21.8)]), 2.0, 3.0, M['nozzle'], bevel=0.0)

    def side(s, n):
        plate(f'headprongs_{n}', [(s * x, y) for x, y in [(8.0, 6.3), (8.35, 5.95), (9.05, 5.95), (9.4, 6.3), (9.3, 5.8), (9.0, 5.5), (8.4, 5.5), (8.1, 5.8)]], 1.0, 2.2, M['nozzle'], bevel=0.0)
        plate(f'antenna_{n}', [(s * x, y) for x, y in [(4.8, 16.2), (5.1, 16.4), (5.1, 18.0), (5.3, 18.0), (5.4, 15.6), (4.9, 15.4)]], 1.0, 2.0, M['nozzle'], bevel=0.0)
    sides(side)
    return {'length': 45.0, 'span': 27.1}


def argo_moth(M):
    """ARGO MOTH, 45 m, salvage ship. Common ARGO hauler hull with two folded claw arms in front, a seat turret with
    two housings and round scraper heads on the nose and on both arm pods."""
    k, dy = 0.95, -1.2
    _argo_hauler(M, k, dy)
    cyl('turretring', (0, 5.7, 5.3), 1.75, 0.3, M['nozzle'], axis='Z', verts=36, bevel=0.0)
    box('turretseat', (0, 5.9, 5.8), (0.75, 2.2, 0.8), M['dark'], bevel=0.0)
    prism('nosehead', mirror_x([(0, 20.1), (0.65, 20.2), (0.4, 19.6), (0, 19.6)]), 2.0, 3.0, M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.08):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('turrethousing', [(0.55, 7.0), (1.9, 7.0), (1.95, 5.0), (1.5, 4.4), (0.9, 4.6), (0.7, 5.4)], 5.4, 6.2, 'hull')
        # claw arm: upper arm along the cheek, elbow, claw
        part('upperarm', [(3.55, 18.7), (5.2, 18.7), (5.35, 18.0), (5.3, 14.0), (4.3, 14.0), (3.6, 15.2)], 0.4, 3.0, 'hull', 0.1)
        part('upperarmline', [(4.0, 18.5), (4.15, 18.5), (4.15, 15.2), (4.0, 15.2)], 3.0, 3.1, 'dark', 0.0)
        part('hoses', [(4.8, 14.1), (5.3, 14.1), (5.6, 11.0), (5.7, 8.8), (5.0, 9.0), (4.8, 12.0)], 0.4, 2.0, 'nozzle', 0.0)
        part('claw', [(3.65, 18.8), (3.8, 20.6), (4.15, 22.3), (4.4, 22.55), (4.65, 21.9), (5.1, 19.9), (5.55, 19.6), (5.6, 19.1), (5.4, 18.7)], 0.6, 2.6, 'dark')
        part('clawline', [(4.35, 22.2), (4.5, 21.9), (4.5, 19.0), (4.3, 19.0)], 2.6, 2.7, 'nozzle', 0.0)
        cyl(f'clawjoint_{n}', (s * 5.05, 19.25, 2.7), 0.35, 0.3, M['hull'], axis='Z', verts=16, bevel=0.0)
        part('scraperhead', [(7.5, 4.7), (8.8, 4.7), (8.5, 4.1), (8.5, 3.4), (7.8, 3.4), (7.8, 4.1)], 1.0, 2.9, 'nozzle', 0.0)
    sides(side)
    return {'length': 45.0, 'span': 25.7}


def crus_starlifter(M):
    """Crusader Hercules Starlifter (C2, M2, A2), 94 m, heavy lifter. Long rounded nose, wings split from the body by a
    long dark slot, engine intakes in the wing, lift engine boxes behind it, two broad tail booms around the cargo ramp."""
    prism('body', mirror_x([(0, 47.0), (1.5, 46.4), (2.7, 44.6), (4.0, 41.5), (5.8, 35.5), (8.3, 28.0), (10.3, 22.5), (13.0, 15.2), (17.6, 6.0), (21.4, -1.0), (22.0, -6.0), (24.0, -14.0), (20.4, -20.8),
                            (17.0, -24.0), (15.3, -28.4), (8.0, -24.6), (2.5, -20.0), (0, -19.6)]), 0.6, 4.0, M['dark'], bevel=0.0)
    prism('hull', mirror_x([(0, 45.8), (1.3, 45.2), (2.6, 42.6), (4.6, 36.4), (6.2, 27.0), (6.6, 20.6), (6.6, 11.6), (14.8, -3.0), (16.0, -6.0), (17.2, -14.0), (16.4, -21.4), (15.4, -23.8), (4.0, -17.2), (2.5, -16.5), (0, -16.5)]), 4.0, 7.0, M['hull'], bevel=0.2)
    prism('canopy', mirror_x([(0, 45.4), (1.2, 44.8), (2.4, 41.0), (1.5, 41.0), (0.9, 43.0), (0, 43.6)]), 7.0, 7.3, M['glass'], bevel=0.0)
    prism('ridge', mirror_x([(0, 39.0), (1.0, 37.0), (1.5, 12.0), (0, 12.0)]), 7.0, 7.4, M['hull'], bevel=0.0)
    box('spinehatch', (0, 1.6, 7.1), (2.2, 6.0, 0.2), M['dark'], bevel=0.0)
    # dorsal turret in its well, plate behind it, tail gunner's bay
    box('turretwell', (0, -7.5, 7.1), (4.9, 5.6, 0.3), M['dark'], bevel=0.0)
    box('turret', (0, -7.5, 7.6), (2.6, 4.4, 0.8), M['hull'], bevel=0.0)
    box('rearplate', (0, -13.3, 7.1), (3.6, 5.6, 0.3), M['dark'], bevel=0.0)
    prism('bay', mirror_x([(0, -18.6), (2.6, -18.8), (8.4, -23.4), (15.2, -28.0), (15.4, -31.8), (14.3, -30.2), (7.0, -30.2), (0, -30.2)]), 0.4, 2.0, M['nozzle'], bevel=0.0)
    prism('bayplate', mirror_x([(0, -21.0), (3.6, -21.2), (8.0, -24.6), (4.0, -25.4), (0, -25.0)]), 2.0, 2.4, M['dark'], bevel=0.0)
    prism('ramp', mirror_x([(0, -25.0), (4.0, -25.4), (6.0, -27.6), (7.1, -30.2), (2.7, -33.1), (0, -33.1)]), 2.0, 3.4, M['hull'], bevel=0.1)
    box('rampport', (0, -26.8, 3.5), (2.2, 2.8, 0.2), M['dark'], bevel=0.0)

    # light band that arches over the ramp and runs out into both tail plates
    outer = [(2.5, -16.5), (4.0, -17.2), (15.3, -23.8), (17.1, -24.0), (17.6, -33.0), (18.0, -46.9)]
    inner = [(11.3, -46.9), (11.1, -41.6), (11.7, -40.0), (15.7, -33.0), (15.6, -29.0), (14.8, -28.3), (8.0, -23.7), (2.5, -19.3)]
    plate('arch', outer + inner + [(-x, y) for x, y in reversed(outer + inner)], 3.0, 7.4, M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.12):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cheek, dorsal air duct, hull seams, missile panel
        part('cheek', [(3.0, 30.3), (5.2, 26.0), (5.7, 19.2), (3.8, 19.2), (3.5, 27.0)], 7.0, 7.3, 'hull', 0.0)
        part('duct', [(3.8, 7.9), (6.5, 7.9), (7.2, -4.9), (4.0, -4.9)], 7.0, 7.6, 'hull', 0.0)
        part('ductintake', [(3.8, 8.0), (6.5, 8.0), (6.0, 6.0), (4.4, 6.0)], 7.6, 7.8, 'nozzle', 0.0)
        part('panel', [(12.0, 0.4), (14.8, -4.6), (16.8, -14.0), (16.0, -20.6), (10.0, -20.2), (8.8, -13.0), (11.0, -2.0)], 7.0, 7.2, 'hull', 0.0)
        part('missiles', [(17.4, -11.2), (19.2, -12.0), (19.2, -14.7), (17.8, -14.7)], 4.0, 4.4, 'nozzle', 0.0)
        part('slotedge', [(16.0, -5.6), (18.8, -8.8), (20.2, -13.4), (17.6, -15.6), (16.9, -14.0)], 2.0, 4.0, 'hull', 0.0)
        # wing: root strake, inner wing with the engine, outer wing, seams
        part('strake', [(5.0, 38.0), (5.8, 35.5), (8.3, 28.0), (10.3, 22.5), (13.0, 15.2), (13.6, 14.7), (20.6, 10.6), (29.0, 9.6), (29.0, 4.0), (29.4, -1.6), (21.0, -1.6), (18.6, -4.4), (10.0, 11.4), (8.2, 15.4), (7.0, 20.8), (6.6, 26.0)], 2.0, 4.6, 'hull')
        part('intake', [(20.1, 10.6), (20.0, 12.0), (20.6, 12.6), (28.2, 12.6), (28.7, 12.0), (28.8, 9.0), (20.6, 9.0)], 1.0, 4.2, 'nozzle')
        part('intakelip', [(13.2, 14.6), (20.6, 10.6), (23.2, 9.4), (29.0, 9.4), (29.0, 8.3), (23.4, 8.3), (20.6, 9.5), (13.6, 13.4)], 4.6, 4.9, 'hull', 0.0)
        part('wingpanel', [(13.0, 7.0), (17.0, 7.0), (22.6, 4.0), (29.0, 4.0), (29.4, -1.6), (21.0, -1.6), (18.6, -4.4)], 4.6, 4.8, 'hull', 0.0)
        part('hinge', [(21.0, -1.5), (30.4, -1.5), (30.4, -2.8), (19.6, -2.8)], 1.6, 3.4, 'dark', 0.0)
        part('wing', [(20.8, -2.4), (28.5, -2.4), (31.0, -3.2), (34.5, -5.6), (35.0, -17.9), (24.0, -17.9), (22.4, -12.6), (18.6, -4.2)], 1.8, 4.2, 'hull')
        part('wingseam', [(32.2, -4.2), (32.8, -4.5), (33.4, -17.9), (32.8, -17.9)], 4.2, 4.3, 'dark', 0.0)
        # lift engine box with its nozzle
        part('liftnozzle', [(20.6, -17.0), (28.4, -17.4), (28.4, -19.2), (27.4, -20.6), (21.0, -23.4), (20.4, -22.0)], 0.4, 2.2, 'nozzle')
        part('liftbox', [(18.0, -15.6), (24.4, -12.6), (25.4, -12.8), (27.3, -18.2), (21.0, -21.0), (17.4, -21.5), (16.1, -21.0), (16.0, -15.8)], 3.0, 7.6, 'hull', 0.2)
        part('liftseam', [(17.4, -15.6), (18.1, -15.8), (18.5, -21.2), (17.8, -21.4)], 7.6, 7.7, 'dark', 0.0)
        # tail boom: outer dark side, light arch band that ends in the broad tail plate
        part('boom', [(17.0, -20.8), (20.7, -20.8), (21.5, -35.0), (21.6, -41.2), (22.2, -42.0), (22.2, -46.9), (17.4, -46.9), (16.8, -30.0)], 1.0, 6.0, 'dark')
        part('boomtop', [(17.0, -23.8), (18.6, -23.8), (19.6, -39.8), (21.6, -41.4), (22.2, -42.0), (22.2, -46.9), (17.4, -46.9)], 6.0, 6.3, 'hull', 0.0)
        part('tailseam', [(11.2, -45.3), (18.0, -44.6), (18.0, -45.3), (11.2, -46.0)], 7.4, 7.5, 'dark', 0.0)
        part('wheelbay', [(7.2, -30.2), (7.6, -28.4), (9.0, -27.3), (10.6, -27.3), (12.4, -28.6), (14.4, -30.2)], 2.0, 2.4, 'dark', 0.0)
    sides(side)
    return {'length': 94.0, 'span': 70.2}


def crus_star_runner(M):
    """Crusader Mercury Star Runner, 56 m, data runner. Lopsided: the cockpit body carries a broad plate and the round
    dish on the right, a separate long arm stands on the left. Two wide wings, an open machine deck, twin tail pods."""
    # open deck between the wings
    prism('deck', [(-7.6, 1.0), (-6.6, 13.0), (-3.0, 13.0), (3.0, 5.0), (12.0, 5.0), (12.0, -6.0), (9.8, -20.5), (-9.8, -20.5), (-12.0, -6.0), (-12.0, 0.0)], 0.2, 1.4, M['nozzle'], bevel=0.0)
    # body: base, left flank, broad right plate, spine
    prism('bodybase', [(-1.7, 27.0), (-2.6, 22.0), (-3.5, 17.0), (-7.2, 13.0), (-7.2, 11.0), (-3.0, 5.0), (12.0, 5.0), (12.0, 11.0), (11.3, 14.1), (10.0, 20.0), (9.3, 21.6), (1.7, 26.8)], 0.4, 1.2, M['nozzle'], bevel=0.0)
    prism('bodyflank', [(-1.6, 27.4), (-2.0, 27.0), (-2.6, 22.0), (-3.4, 17.6), (-4.4, 16.4), (-4.7, 13.0), (-2.8, 12.8), (-2.3, 20.6), (-1.7, 22.0)], 1.0, 4.0, M['dark'], bevel=0.1)
    prism('body', [(-1.6, 25.0), (1.7, 27.2), (6.6, 24.1), (9.4, 21.9), (9.9, 21.0), (10.2, 19.0), (11.3, 14.2), (10.2, 13.2), (8.0, 11.3), (7.6, 5.2), (3.3, 5.2), (3.3, 0.0), (2.3, -9.4), (1.5, -10.2),
                   (-1.3, -10.2), (-2.1, -9.4), (-3.4, 0.6), (-3.2, 5.0), (-2.4, 17.2), (-2.3, 20.6), (-1.7, 22.0)], 1.4, 5.0, M['hull'], bevel=0.15)
    prism('cockpit', [(-1.4, 28.3), (1.2, 28.3), (1.6, 27.0), (1.8, 24.8), (-1.7, 24.8), (-1.6, 27.0)], 2.0, 5.2, M['glass'], bevel=0.1)
    prism('plateline', [(2.2, 25.8), (6.6, 23.5), (9.4, 21.4), (9.2, 21.0), (6.4, 23.0), (2.2, 25.3)], 5.0, 5.1, M['dark'], bevel=0.0)
    prism('bodyseam', [(-3.0, 17.4), (10.6, 17.4), (10.7, 16.9), (-3.0, 16.9)], 5.0, 5.1, M['dark'], bevel=0.0)
    prism('nosehatch', mirror_x([(0, 18.6), (0.7, 18.6), (0.95, 17.4), (0.6, 15.2), (0, 15.2)]), 5.1, 5.5, M['dark'], bevel=0.0)
    prism('flankplate', [(-2.8, 12.7), (-4.6, 11.7), (-5.2, 5.0), (-5.2, 1.1), (-3.3, 0.5), (-3.0, 5.0)], 1.4, 4.4, M['hull'], bevel=0.1)
    prism('crossbar', [(-5.2, 5.3), (3.4, 5.3), (3.4, 4.5), (-5.2, 4.5)], 5.0, 5.4, M['dark'], bevel=0.0)
    prism('hatch', [(-1.6, 4.5), (1.6, 4.5), (1.4, 1.7), (-1.4, 1.7)], 5.0, 5.3, M['dark'], bevel=0.0)
    box('hatchtop', (0, 3.2, 5.4), (1.5, 1.5, 0.2), M['hull'], bevel=0.0)
    prism('bodyline', mirror_x([(0, 1.1), (3.2, 1.1), (3.2, 0.7), (0, 0.7)]), 5.0, 5.1, M['dark'], bevel=0.0)
    # rear turret
    prism('turretbay', mirror_x([(0, -3.1), (1.95, -3.1), (2.0, -5.4), (1.6, -9.3), (0, -9.3)]), 5.0, 5.2, M['nozzle'], bevel=0.0)
    prism('turret', mirror_x([(0, -3.6), (0.7, -3.6), (0.8, -5.0), (2.4, -5.0), (2.3, -6.3), (1.5, -7.6), (0.7, -8.4), (0, -8.4)]), 5.2, 6.2, M['hull'], bevel=0.0)
    # dish on the right in its dark collar, hatch block beside it
    prism('dishbase', [(7.4, 5.4), (8.1, 11.0), (11.2, 13.8), (11.6, 11.0), (11.6, 0.0), (10.4, -3.0), (5.6, -3.0), (3.2, 0.0), (3.2, 5.2)], 0.8, 3.6, M['dark'], bevel=0.0)
    cyl('dish', (6.4, 2.4, 4.6), 3.4, 2.2, M['dark'], axis='Z', verts=40, bevel=0.0)
    cyl('dishring', (6.4, 2.4, 5.8), 2.35, 0.3, M['hull'], axis='Z', verts=36, bevel=0.0)
    cyl('dishcap', (6.4, 2.4, 6.05), 1.35, 0.3, M['dark'], axis='Z', verts=28, bevel=0.0)
    prism('hatchblock', [(8.8, 10.4), (10.2, 10.4), (10.6, 9.0), (10.4, 5.6), (8.3, 5.6), (8.5, 9.0)], 3.6, 4.0, M['hull'], bevel=0.0)
    box('hatchport', (9.45, 7.9, 4.1), (0.9, 2.6, 0.2), M['glass'], bevel=0.0)
    prism('rightstrip', [(10.6, 13.4), (11.3, 13.8), (12.9, 2.0), (16.1, -1.0), (15.8, -4.0), (10.6, -4.0), (11.6, -0.4), (11.4, 2.0)], 1.8, 4.4, M['hull'], bevel=0.0)
    # long arm on the left with its own intake
    prism('armnose', [(-10.6, 19.6), (-7.4, 19.6), (-7.2, 16.0), (-7.4, 12.6), (-11.0, 14.0), (-11.6, 14.8), (-10.9, 19.0)], 1.0, 3.6, M['dark'], bevel=0.1)
    prism('arm', [(-10.8, 18.5), (-7.6, 18.5), (-7.5, 12.4), (-6.4, 11.4), (-6.4, 0.9), (-7.9, 0.3), (-9.6, -1.8), (-10.6, -4.0), (-15.8, -4.0), (-16.1, -1.0), (-12.9, 1.8), (-12.2, 7.0), (-11.0, 14.6)], 1.8, 4.6, M['hull'], bevel=0.12)
    box('armintake', (-9.0, 19.0, 3.7), (2.4, 0.5, 0.2), M['nozzle'], bevel=0.0)
    prism('armhatch', [(-9.9, 9.5), (-9.2, 9.5), (-8.9, 9.0), (-8.9, 6.6), (-10.2, 6.6), (-10.2, 9.0)], 4.6, 4.8, M['glass'], bevel=0.0)
    prism('coupler', [(-6.9, 17.6), (-6.0, 18.4), (-4.8, 18.4), (-3.6, 17.6), (-4.6, 16.4), (-4.7, 12.8), (-6.9, 12.8)], 0.8, 2.6, M['dark'], bevel=0.0)
    # machine deck: centre block, rear crossbar, engine block
    box('core', (0, -14.9, 2.0), (2.8, 6.2, 1.8), M['hull'], bevel=0.0)
    box('corevent', (0, -14.8, 3.0), (1.2, 2.4, 0.3), M['nozzle'], bevel=0.0)
    prism('rearbar', mirror_x([(0, -18.4), (0.9, -18.4), (1.2, -19.6), (6.4, -19.6), (6.4, -20.8), (1.2, -20.8), (0.6, -21.2), (0, -21.2)]), 1.4, 4.0, M['hull'], bevel=0.0)
    prism('engineblock', mirror_x([(0, -20.6), (7.4, -20.4), (7.2, -25.0), (7.2, -26.0), (5.0, -25.8), (4.0, -26.7), (0, -26.7)]), 0.6, 3.2, M['dark'], bevel=0.1)
    prism('enginecover', mirror_x([(0, -23.6), (1.0, -23.6), (2.2, -22.8), (3.8, -22.8), (4.6, -20.8), (0, -20.8)]), 3.2, 3.6, M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.1):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # wing: dark base with leading edge, inner and outer light panel, slot and hatch between them
        part('wingbase', [(11.2, 13.4), (12.0, 11.0), (12.4, 11.0), (15.9, 2.0), (16.6, 1.6), (25.6, -3.2), (25.7, -6.8), (24.7, -9.0), (20.4, -20.0), (19.0, -21.8), (14.9, -23.4), (14.0, -20.0), (9.4, -20.0), (9.4, -12.0), (10.6, -4.0), (12.9, 1.8)], 0.8, 2.6, 'dark')
        part('strut', [(12.4, 10.9), (15.9, 2.0), (17.2, -0.2), (16.2, -0.7), (13.6, 5.2), (11.9, 10.9)], 2.6, 3.0, 'hull', 0.0)
        part('wingin', [(10.7, -3.9), (15.8, -3.9), (15.7, -19.5), (13.6, -19.4), (10.8, -19.2)], 1.8, 4.4, 'hull', 0.0)
        part('wingout', [(16.9, -0.2), (23.9, -3.3), (23.9, -8.5), (20.3, -17.2), (15.6, -19.4), (15.8, -13.6), (16.4, -13.6), (16.7, -1.0)], 1.8, 4.2, 'hull', 0.1)
        part('slotcap', [(15.0, -14.0), (16.6, -14.0), (16.6, -16.2), (15.0, -16.2)], 4.4, 4.7, 'glass', 0.0)
        part('wingflap', [(15.0, -22.0), (19.8, -20.6), (19.0, -21.8), (15.0, -23.4)], 2.6, 2.9, 'hull', 0.0)
        # inner side: pad, vents, clamp, side beam
        part('pad', [(10.8, -5.6), (10.8, -20.2), (9.1, -20.2), (9.1, -15.2), (10.4, -13.6), (10.4, -5.6)], 2.2, 3.8, 'dark', 0.0)
        part('honeycomb', [(10.4, -5.6), (8.4, -7.0), (8.4, -8.8), (10.4, -10.0)], 1.4, 2.2, 'dark', 0.0)
        part('clamp', [(10.0, -10.4), (8.2, -10.4), (7.2, -11.4), (7.2, -12.4), (10.0, -12.4)], 1.4, 2.4, 'hull', 0.0)
        part('beam', [(6.2, -4.0), (7.4, -2.6), (8.4, -3.0), (7.4, -6.0), (8.3, -19.5), (6.0, -19.5), (5.2, -16.0), (5.8, -8.0)], 1.0, 3.0, 'dark', 0.0)
        part('coil', [(3.6, -0.2), (5.2, -0.2), (5.2, -11.0), (3.2, -11.0), (2.8, -8.0)], 1.0, 2.2, 'dark', 0.0)
        part('battery', [(2.4, -12.4), (5.0, -12.4), (5.0, -18.8), (2.4, -18.8)], 1.0, 2.6, 'hull', 0.0)
        for i, y in enumerate((-14.0, -15.8, -17.4)):
            box(f'batteryline{i}_{n}', (s * 3.7, y, 2.7), (2.4, 0.35, 0.15), M['nozzle'], bevel=0.0)
        # tail pod and engine drum
        part('podbase', [(7.2, -19.0), (9.6, -19.0), (15.2, -19.6), (15.0, -22.6), (13.6, -27.8), (7.2, -27.9), (6.9, -24.0)], 0.4, 3.0, 'dark')
        part('pod', [(9.7, -20.4), (15.0, -20.4), (13.8, -26.4), (9.7, -26.4)], 3.0, 4.2, 'hull')
        part('podstripe', [(9.7, -25.3), (14.0, -25.3), (13.9, -25.8), (9.7, -25.8)], 4.2, 4.3, 'dark', 0.0)
        part('drum', [(2.0, -23.6), (6.3, -23.4), (6.4, -25.5), (2.0, -25.5)], 3.2, 3.8, 'nozzle', 0.0)
    sides(side)
    return {'length': 56.0, 'span': 51.6}


def _spirit(M, a1=False):
    """Crusader Spirit: long body with a flat canopy, bright cheeks, big swept wings on open engine bays, two tail prongs
    around the tail gun. The A1 bomber has a hood with a round turret where the C1 and E1 have the long roof slot."""
    prism('belly', mirror_x([(0, 23.6), (1.9, 23.7), (2.6, 23.0), (3.6, 18.3), (4.4, 14.6), (5.0, 9.0), (5.0, -12.0), (5.8, -12.4), (5.8, -16.4), (5.4, -17.2), (1.4, -17.4), (0, -17.4)]), 0.4, 2.6, M['dark'], bevel=0.1)
    prism('canopy', mirror_x([(0, 23.6), (1.8, 23.6), (1.9, 20.1), (0, 20.1)]), 2.6, 4.4, M['glass'], bevel=0.1)
    prism('roof', mirror_x([(0, 20.1), (1.95, 20.1), (2.75, 15.6), (3.05, 11.0), (3.6, 0.0), (4.4, -12.0), (3.8, -20.2), (3.6, -23.7), (1.0, -23.7), (1.0, -22.8), (1.65, -22.0), (1.4, -7.4), (1.0, -6.6), (0, -6.6)]), 1.6, 5.0, M['hull'], bevel=0.1)
    prism('roofseam', mirror_x([(0, 13.95), (2.9, 13.95), (2.95, 13.55), (0, 13.55)]), 5.0, 5.1, M['dark'], bevel=0.0)
    if a1:
        box('slot', (0, 10.1, 5.1), (1.2, 8.8, 0.3), M['dark'], bevel=0.0)
        prism('hood', mirror_x([(0, 5.6), (2.3, 5.5), (2.6, 3.0), (3.3, -2.8), (2.1, -5.2), (1.4, -5.6), (1.0, -5.2), (0, -5.2)]), 5.0, 6.0, M['hull'], bevel=0.0)
        cyl('turret', (0, -2.0, 6.1), 1.95, 0.4, M['dark'], axis='Z', verts=32, bevel=0.0)
        cyl('turretcap', (0, -2.0, 6.4), 1.05, 0.4, M['hull'], axis='Z', verts=24, bevel=0.0)
    else:
        box('slot', (0, 4.7, 5.1), (1.45, 19.4, 0.3), M['dark'], bevel=0.0)
        box('slothead', (0, 13.6, 5.4), (0.9, 1.5, 0.3), M['hull'], bevel=0.0)
        box('noseplate', (0, 17.3, 5.05), (1.4, 4.4, 0.1), M['hull'], bevel=0.0)
    # tail gun between the prongs
    prism('gunbay', mirror_x([(0, -6.6), (1.0, -6.6), (1.4, -7.6), (1.6, -17.4), (0, -17.4)]), 2.6, 3.2, M['nozzle'], bevel=0.0)
    box('gunhead', (0, -8.4, 3.8), (1.0, 3.0, 1.2), M['hull'], bevel=0.0)
    box('gun', (0, -15.0, 3.6), (0.75, 10.0, 0.8), M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.08):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cheek with window, raised facet and vent
        part('cheek', [(3.05, 16.2), (4.3, 14.4), (4.9, 12.8), (5.4, 9.4), (6.1, 6.4), (9.6, -4.0), (9.6, -10.2), (7.6, -12.2), (7.6, -14.0), (4.8, -14.6), (5.0, -12.0), (4.2, -1.0), (3.5, 10.0)], 1.0, 4.4, 'hull', 0.1)
        part('window', [(3.5, 11.2), (4.5, 10.2), (4.5, 8.4), (3.8, 7.5), (3.6, 8.4)], 4.4, 4.6, 'dark', 0.0)
        part('facet', [(4.9, 3.6), (6.3, 2.2), (7.3, -1.0), (7.5, -4.2), (5.5, -2.8)], 4.4, 4.7, 'hull', 0.0)
        part('facetlow', [(5.0, 0.6), (5.5, -2.8), (6.1, -3.2), (6.1, -6.4), (5.6, -6.6)], 4.4, 4.6, 'dark', 0.0)
        part('vent', [(6.1, -4.4), (9.0, -6.6), (9.0, -9.6), (6.1, -9.2)], 4.4, 4.6, 'nozzle', 0.0)
        part('prongtip', [(3.8, -20.2), (3.6, -23.7), (1.0, -23.7), (1.0, -22.8), (2.6, -21.6)], 5.0, 5.2, 'dark', 0.0)
        # engine bay with its gun, open towards the cheek
        part('engine', [(6.0, 5.6), (7.6, 7.4), (8.2, 7.6), (9.0, 7.2), (12.0, 4.0), (12.0, -17.0), (12.6, -18.8), (5.9, -18.8), (5.6, -18.0), (5.6, -13.0), (6.4, 0.0)], 0.2, 1.8, 'nozzle')
        part('enginerib', [(7.9, 1.0), (10.4, 1.0), (10.4, -0.6), (8.4, -0.6)], 1.8, 2.4, 'dark', 0.0)
        part('enginebox', [(9.9, -5.8), (11.4, -5.8), (11.4, -9.8), (9.9, -9.8)], 1.8, 2.8, 'dark', 0.0)
        part('enginetail', [(5.8, -15.4), (9.8, -15.4), (9.8, -16.6), (5.8, -16.6)], 1.8, 2.6, 'dark', 0.0)
        part('gunbarrel', [(7.7, 10.0), (8.1, 10.0), (8.1, 2.0), (7.7, 2.0)], 1.0, 2.2, 'dark', 0.0)
        # wing: dark leading edge, light plate, wing tip box, trailing flap
        part('wingedge', [(8.2, 7.6), (9.0, 7.2), (18.4, -2.6), (18.4, -3.6), (17.0, -4.0), (11.0, 2.4), (10.2, 3.6)], 0.8, 2.6, 'dark')
        part('wing', [(10.2, 3.6), (11.4, 3.3), (12.0, 2.9), (18.0, -3.4), (22.6, -5.3), (23.0, -5.5), (23.0, -7.1), (21.5, -7.2), (21.6, -13.8), (22.0, -13.8), (22.0, -15.0), (9.6, -16.6), (9.6, -12.7), (11.7, -10.8), (11.7, -4.4), (10.3, -0.3)], 1.0, 3.6, 'hull', 0.1)
        part('winginner', [(10.2, 3.6), (11.3, 3.3), (11.3, -3.4), (10.3, -0.3)], 3.6, 3.7, 'dark', 0.0)
        part('wingseam', [(14.4, -5.0), (22.8, -5.8), (22.8, -6.1), (14.6, -5.4), (12.2, -13.0), (11.9, -13.0)], 3.6, 3.7, 'dark', 0.0)
        part('tipplate', [(16.2, -8.0), (21.4, -7.3), (21.5, -13.6), (14.7, -13.2), (14.7, -11.8)], 3.6, 3.9, 'hull', 0.0)
        part('tipbox', [(19.6, -8.5), (21.6, -8.5), (21.6, -13.1), (19.4, -13.1)], 3.9, 4.2, 'dark', 0.0)
        part('flap', [(9.6, -16.0), (13.6, -16.0), (14.6, -15.5), (22.0, -14.4), (22.0, -15.2), (14.6, -16.9), (13.0, -17.2), (12.4, -18.2), (10.3, -18.1)], 1.2, 3.8, 'dark', 0.0)
    sides(side)
    return {'length': 47.5, 'span': 46.0}


def crus_spirit(M):
    """Crusader Spirit C1 (also E1), 47.5 m, light freighter."""
    return _spirit(M)


def crus_spirit_a1(M):
    """Crusader Spirit A1, 47.5 m, bomber."""
    return _spirit(M, a1=True)


def _ares(M, inferno=False):
    """Crusader Ares Star Fighter, 27 m. Slim body between two layers of swept wings, a very large gun on the right
    only (long beam cannon on the Ion, gatling on the Inferno), big engine boxes at the rear."""
    prism('body', mirror_x([(0, 12.6), (0.7, 12.6), (0.9, 12.0), (1.15, 9.4), (2.2, 7.2), (2.2, -2.4), (1.95, -2.8), (1.9, -5.4), (1.4, -6.4), (1.3, -7.9), (0.8, -8.35), (0, -8.4)]), 0.8, 3.4, M['hull'], bevel=0.08)
    prism('belly', mirror_x([(0, -1.0), (2.8, -1.0), (2.8, -9.0), (0, -9.0)]), 0.2, 0.7, M['nozzle'], bevel=0.0)
    prism('canopy', mirror_x([(0, 12.5), (0.65, 12.5), (0.85, 11.4), (1.05, 8.5), (0.75, 10.1), (0, 10.1)]), 3.4, 3.8, M['glass'], bevel=0.04)
    prism('collar', mirror_x([(0, 6.5), (0.9, 6.4), (1.35, 6.0), (1.5, 4.0), (1.15, 3.8), (1.05, 4.6), (0, 4.6)]), 3.4, 4.0, M['dark'], bevel=0.0)
    box('collarvent', (0, 5.4, 4.1), (1.0, 0.9, 0.1), M['nozzle'], bevel=0.0)
    prism('back', mirror_x([(0, 4.6), (1.0, 4.6), (1.05, -3.0), (0, -3.0)]), 3.4, 3.8, M['hull'], bevel=0.0)
    box('backhatch', (0, -1.6, 3.9), (0.9, 1.8, 0.2), M['nozzle'], bevel=0.0)
    box('tailhatch', (0, -6.6, 3.5), (1.0, 2.2, 0.2), M['dark'], bevel=0.0)
    prism('taildeck', mirror_x([(0, -7.6), (2.2, -7.6), (2.2, -12.2), (1.9, -12.5), (0, -12.5)]), 0.4, 2.0, M['nozzle'], bevel=0.0)
    box('tailrib', (0, -10.2, 2.2), (0.75, 4.0, 0.4), M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.06):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('seam', [(2.1, 0.8), (1.2, 0.8), (1.2, 0.6), (2.0, 0.6), (2.0, -1.1), (1.2, -1.1), (1.2, -1.3), (2.1, -1.3)], 3.4, 3.5, 'dark', 0.0)
        part('window', [(1.55, 5.8), (1.95, 5.8), (1.95, 4.9), (1.55, 4.9)], 3.4, 3.5, 'glass', 0.0)
        # nose strake, side channel, lower swept wing
        part('strake', [(1.2, 11.4), (1.35, 11.3), (2.7, 8.4), (2.8, 5.0), (2.1, 6.4), (1.15, 9.2)], 0.8, 2.6, 'dark')
        part('channel', [(2.1, 7.4), (2.8, 6.0), (2.8, -3.2), (1.9, -3.2)], 0.6, 1.8, 'nozzle', 0.0)
        part('lowwing', [(2.2, 11.0), (2.45, 11.0), (3.5, 9.9), (4.8, 8.2), (10.0, 2.7), (10.35, 2.2), (10.35, -0.8), (6.0, 0.6), (2.7, 2.0), (1.9, 10.4)], 0.0, 1.0, 'dark')
        part('lowwingline', [(3.0, 9.4), (9.6, 1.6), (9.3, 1.3), (2.9, 8.8)], 1.0, 1.1, 'nozzle', 0.0)
        # upper wing: dark edge, light plate, slot and tip panel
        part('wingedge', [(5.3, 3.1), (8.0, 1.0), (14.6, -2.8), (15.1, -3.4), (15.15, -5.6), (14.6, -6.3), (11.4, -10.7), (10.2, -10.95), (9.1, -12.2), (8.2, -12.2), (8.2, -7.8), (5.3, -4.0)], 1.0, 2.2, 'dark')
        part('wing', [(5.3, 2.0), (6.2, 1.4), (14.2, -3.8), (14.2, -6.2), (11.1, -10.2), (8.2, -10.6), (8.2, -8.5), (7.3, -7.9), (7.3, -4.6), (6.6, -2.7), (5.3, -1.8)], 2.2, 2.8, 'hull', 0.0)
        part('slot', [(7.95, -1.1), (8.4, -1.1), (8.5, -2.6), (8.5, -7.9), (7.95, -7.9)], 2.8, 3.0, 'nozzle', 0.0)
        part('slit', [(8.5, -1.4), (13.4, -4.1), (9.6, -3.2), (9.3, -2.6)], 2.8, 2.9, 'nozzle', 0.0)
        part('tipedge', [(9.5, -3.3), (9.5, -7.8), (8.3, -8.4), (8.5, -7.8), (9.0, -7.5), (9.0, -3.6)], 2.8, 2.9, 'dark', 0.0)
        box(f'tiphatch_{n}', (s * 13.0, -5.55, 2.85), (0.45, 0.9, 0.1), M['dark'], bevel=0.0)
        # inner fin and engine box with nozzle
        part('fin', [(7.5, -4.8), (7.4, -7.8), (6.95, -10.0), (6.0, -11.75), (5.2, -11.75), (5.2, -7.0)], 1.0, 3.0, 'hull')
        part('finrod', [(7.1, -7.6), (7.35, -7.6), (7.35, -11.0), (7.1, -11.0)], 1.0, 2.0, 'nozzle', 0.0)
        part('engine', [(2.6, -1.8), (5.8, -1.8), (6.7, -2.7), (6.6, -5.6), (5.5, -7.5), (5.45, -11.7), (1.9, -11.3), (1.9, -4.0), (2.6, -3.0)], 1.0, 4.2, 'dark', 0.1)
        if inferno:
            for i in range(5):
                box(f'missile{i}_{n}', (s * 4.4, -2.75 - 0.85 * i, 4.3), (1.7, 0.6, 0.2), M['nozzle'], bevel=0.0)
        else:
            part('grill', [(3.6, -2.8), (5.2, -2.8), (5.3, -6.7), (3.6, -6.7)], 4.2, 4.4, 'nozzle', 0.0)
        part('engineline', [(2.85, -3.0), (3.05, -3.0), (3.05, -11.2), (2.85, -11.2)], 4.2, 4.3, 'nozzle', 0.0)
        box(f'enginehatch_{n}', (s * 4.4, -9.8, 4.3), (0.8, 3.2, 0.2), M['hull'], bevel=0.0)
        part('nozzle', [(2.35, -11.2), (5.0, -11.2), (5.0, -12.8), (4.8, -13.5), (2.6, -13.5), (2.35, -12.8)], 0.4, 2.8, 'nozzle')
    sides(side)
    # left inner wing; on the right this room is the gun bay
    prism('innerwing_L', [(-2.7, -2.8), (-2.7, 4.3), (-3.05, 4.8), (-3.05, 8.4), (-5.8, 2.6), (-6.2, 2.0), (-6.6, 1.2), (-6.6, -2.7)], 1.0, 2.6, M['hull'], bevel=0.0)
    prism('inneredge_L', [(-2.75, 8.6), (-3.05, 8.4), (-3.05, 6.6), (-5.4, 2.2), (-6.4, 1.3), (-6.6, 1.7), (-5.8, 2.7), (-3.2, 8.3)], 2.6, 2.7, M['dark'], bevel=0.0)
    prism('gunbay_R', [(2.7, 8.4), (3.6, 9.6), (4.8, 8.0), (5.5, 2.6), (5.5, -1.9), (2.7, -1.9)], 0.6, 1.4, M['nozzle'], bevel=0.0)
    if inferno:
        prism('barrel', [(3.35, 13.5), (4.25, 13.5), (4.3, 12.8), (4.3, 8.0), (4.45, 7.4), (4.45, 6.0), (3.1, 6.0), (3.1, 8.2), (3.25, 8.4), (3.25, 12.8)], 1.4, 3.6, M['dark'], bevel=0.0)
        box('barrelring_a', (3.78, 8.1, 3.7), (1.3, 0.3, 0.2), M['nozzle'], bevel=0.0)
        box('barrelring_b', (3.78, 12.8, 3.7), (1.05, 0.3, 0.2), M['nozzle'], bevel=0.0)
        box('barrelcore', (3.78, 10.5, 3.65), (0.3, 4.0, 0.1), M['nozzle'], bevel=0.0)
        prism('gunbody', [(2.9, 6.5), (3.8, 6.4), (5.35, 3.2), (5.35, -0.1), (4.9, -1.2), (3.3, -1.7), (2.85, -1.0)], 1.6, 4.2, M['hull'], bevel=0.05)
        prism('gunwindow', [(3.7, 2.2), (4.5, 1.8), (4.6, 0.4), (3.7, 0.4)], 4.2, 4.3, M['nozzle'], bevel=0.0)
        prism('guncut', [(3.3, 4.8), (4.0, 4.6), (4.8, 3.0), (4.4, 2.9), (3.3, 3.6)], 4.2, 4.3, M['dark'], bevel=0.0)
    else:
        prism('barrel', [(3.4, 13.1), (3.7, 13.5), (4.45, 13.5), (4.7, 13.1), (4.85, 6.0), (4.9, 2.6), (4.4, 4.6), (3.3, 5.6)], 1.4, 3.4, M['dark'], bevel=0.0)
        box('barrelslot', (4.05, 9.0, 3.5), (0.35, 6.6, 0.2), M['nozzle'], bevel=0.0)
        prism('gunbody', [(3.2, 5.8), (3.8, 5.2), (4.6, 3.2), (4.7, 0.8), (4.6, -0.6), (4.3, -1.5), (3.8, -1.4), (3.35, -0.2), (3.1, 1.0), (3.1, 3.2)], 1.6, 4.0, M['hull'], bevel=0.05)
        prism('guncut', [(3.4, 0.5), (3.9, 0.1), (4.5, 0.9), (4.5, 0.5), (3.9, -0.3), (3.4, 0.1)], 4.0, 4.1, M['dark'], bevel=0.0)
        prism('guncable', [(4.6, 2.2), (5.2, 1.2), (5.2, -0.5), (4.6, -0.8)], 1.4, 2.4, M['dark'], bevel=0.0)
    return {'length': 27.0, 'span': 30.3}


def crus_starfighter_ion(M):
    """Crusader Ares Star Fighter Ion, 27 m."""
    return _ares(M)


def crus_starfighter_inferno(M):
    """Crusader Ares Star Fighter Inferno, 27 m."""
    return _ares(M, inferno=True)


def crus_intrepid(M):
    """Crusader Intrepid, 23 m, starter ship. Lopsided: long cockpit left of the centre line, large gun on the right,
    dark tail deck in the middle, swept wings with cut-away tips and two square engines."""
    prism('hull', [(-3.3, 7.0), (-0.7, 6.4), (1.4, 4.9), (3.4, 4.0), (4.4, 3.6), (6.1, -2.0), (9.0, -4.3), (9.2, -5.2), (5.6, -8.4), (-5.6, -8.4), (-9.2, -5.2), (-9.0, -4.3), (-6.1, -2.0), (-4.4, 3.6), (-3.5, 3.6)], 0.6, 2.4, M['hull'], bevel=0.06)
    prism('nose', [(-2.7, 11.5), (-1.35, 11.5), (-1.1, 11.0), (-0.75, 8.4), (-0.65, 6.2), (-1.0, 2.0), (-3.2, 2.0), (-3.3, 7.6), (-2.95, 11.0)], 1.0, 3.6, M['hull'], bevel=0.06)
    prism('canopy', [(-2.6, 11.25), (-1.45, 11.25), (-1.2, 8.5), (-2.8, 8.5)], 3.6, 3.9, M['glass'], bevel=0.04)
    box('canopybar', (-2.0, 9.85, 3.95), (1.3, 0.22, 0.12), M['dark'], bevel=0.0)
    box('spineslot', (-2.0, 4.6, 3.7), (0.5, 3.1, 0.2), M['dark'], bevel=0.0)
    prism('cheekport', [(-0.45, 5.7), (-0.2, 5.75), (1.3, 4.4), (1.3, 3.9), (-0.45, 5.0)], 2.4, 2.6, M['dark'], bevel=0.0)
    # gun on the right
    prism('gunbase', [(2.6, 5.9), (3.4, 6.2), (3.4, 3.0), (3.1, 2.4), (2.6, 2.4)], 0.6, 2.2, M['nozzle'], bevel=0.0)
    box('gunbarrel', (2.08, 7.4, 2.8), (0.46, 4.2, 0.5), M['dark'], bevel=0.0)
    box('gunmuzzle', (2.08, 9.3, 2.9), (0.62, 0.34, 0.6), M['nozzle'], bevel=0.0)
    prism('gunbody', [(1.45, 5.7), (2.65, 5.7), (2.65, 2.8), (1.45, 2.8)], 2.0, 3.6, M['dark'], bevel=0.05)
    prism('gunrear', [(1.4, 2.8), (2.7, 2.8), (2.7, 0.2), (2.45, -0.75), (1.65, -0.75), (1.4, 0.2)], 2.0, 3.2, M['dark'], bevel=0.0)
    box('gunslot', (2.05, 1.4, 3.3), (0.7, 2.0, 0.15), M['nozzle'], bevel=0.0)
    # dark tail deck
    prism('taildeck', mirror_x([(0, 0.3), (1.1, 0.25), (1.5, -1.8), (1.55, -3.2), (2.0, -4.1), (1.9, -6.0), (0.9, -7.0), (0.9, -8.4), (0, -8.4)]), 2.4, 2.9, M['dark'], bevel=0.0)
    box('tailslot', (0, -2.8, 3.0), (0.5, 4.8, 0.2), M['nozzle'], bevel=0.0)
    prism('tailgun', mirror_x([(0, -6.2), (0.35, -6.2), (0.75, -8.4), (0.75, -10.0), (0.45, -10.2), (0, -9.95)]), 1.0, 3.2, M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.05):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # shoulder plate, dark leading edge, body seam
        part('shoulder', [(3.35, 7.0), (3.6, 6.8), (4.4, 4.3), (4.5, 3.5), (3.6, 3.5), (3.35, 4.2)], 0.8, 2.6, 'dark')
        part('shoulderport', [(3.55, 5.0), (3.95, 5.0), (4.0, 3.9), (3.55, 3.9)], 2.6, 2.8, 'nozzle', 0.0)
        part('edge', [(4.4, 3.8), (5.2, 2.9), (6.35, -1.3), (9.0, -3.5), (9.2, -4.4), (6.0, -2.4)], 0.4, 1.8, 'dark')
        part('trim', [(4.3, 3.3), (4.5, 3.3), (6.05, -2.1), (8.9, -4.2), (8.8, -4.5), (5.85, -2.3)], 2.4, 2.5, 'dark', 0.0)
        part('seam', [(1.6, -3.0), (3.4, -3.0), (4.1, -3.3), (5.0, -2.9), (5.0, -3.15), (4.1, -3.6), (3.4, -3.25), (1.6, -3.25)], 2.4, 2.5, 'dark', 0.0)
        # wing tip panel
        part('wing', [(5.9, -3.4), (6.2, -4.1), (8.4, -4.9), (10.0, -5.8), (10.0, -10.2), (9.4, -10.2), (7.6, -9.8), (7.6, -8.2), (4.8, -8.3), (3.2, -7.9), (2.2, -8.2), (2.0, -4.2), (3.4, -3.6)], 0.8, 3.0, 'hull')
        part('wingtrim', [(8.3, -4.75), (10.0, -5.7), (10.0, -6.1), (8.0, -5.2)], 3.0, 3.1, 'dark', 0.0)
        part('tiprail', [(9.95, -7.1), (10.15, -7.2), (10.12, -9.6), (9.95, -9.6)], 0.8, 1.6, 'dark', 0.0)
        # wing engine box with coloured panel, tail pad, rear wing arm, square engine
        part('panel', [(7.2, -6.0), (8.8, -6.4), (8.8, -7.1), (7.6, -8.0), (7.6, -8.4), (6.9, -8.4), (6.9, -7.0)], 3.0, 3.1, 'hull', 0.0)
        part('wingbox', [(4.4, -5.9), (5.5, -5.3), (7.2, -5.9), (7.2, -6.6), (6.9, -7.0), (6.9, -9.6), (5.0, -9.6), (5.0, -7.1), (4.4, -6.5)], 1.0, 3.3, 'dark')
        part('wingboxport', [(5.7, -6.9), (6.5, -6.9), (6.5, -8.2), (5.7, -8.2)], 3.3, 3.5, 'nozzle', 0.0)
        part('tailpetal', [(1.9, -4.7), (2.05, -5.8), (0.95, -6.7), (0.85, -6.3), (1.5, -5.6)], 2.9, 3.4, 'hull', 0.0)
        part('tailpad', [(0.95, -6.7), (2.05, -6.0), (2.05, -8.0), (0.9, -7.8)], 2.9, 3.3, 'hull', 0.0)
        part('reararm', [(0.7, -8.0), (4.8, -8.0), (7.8, -8.2), (7.8, -9.6), (4.9, -9.3), (3.6, -9.4), (2.4, -10.0), (0.7, -10.0)], 0.4, 2.0, 'nozzle', 0.0)
        part('engine', [(1.2, -9.4), (4.95, -9.2), (4.85, -10.4), (4.6, -11.5), (1.45, -11.5), (1.2, -10.4)], 0.4, 2.4, 'dark')
        part('engineport', [(2.2, -10.0), (3.9, -10.0), (3.8, -11.4), (2.3, -11.4)], 2.4, 2.6, 'nozzle', 0.0)
    sides(side)
    return {'length': 23.0, 'span': 20.3}


def _starlancer(M, tac=False):
    """MISC Starlancer, 83 m, long round nose, two crewed turrets on the spine, a ribbed engine nacelle and a bent
    winglet on each side. The TAC has a large hatch plate in the middle where the MAX has two air ducts."""
    prism('hull', mirror_x([(0, 41.5), (1.5, 41.3), (2.5, 39.8), (3.6, 36.6), (4.3, 36.2), (4.7, 33.0), (5.0, 28.0), (5.8, 25.0), (6.7, 22.6), (6.7, 21.2), (6.3, 19.4), (5.7, 15.4), (9.0, 8.0), (10.6, 4.0), (10.6, -27.0),
                            (9.8, -27.5), (9.2, -33.5), (8.8, -36.4), (8.0, -38.0), (6.0, -39.8), (3.6, -41.0), (2.5, -41.5), (0, -41.5)]), 0.6, 4.0, M['dark'], bevel=0.2)
    prism('back', mirror_x([(0, 41.0), (1.4, 40.7), (2.4, 38.8), (3.6, 34.0), (4.2, 28.0), (4.2, 20.0), (5.2, 15.0), (5.0, 9.0), (5.6, 5.0), (8.0, -2.0), (8.7, -5.0), (8.7, -11.0), (8.2, -16.0), (6.8, -21.5), (7.4, -28.0), (7.6, -35.6), (6.6, -37.8), (4.0, -39.4), (0, -39.8)]), 4.0, 7.0, M['hull'], bevel=0.2)
    prism('canopy', mirror_x([(0, 40.6), (1.3, 40.3), (2.2, 38.4), (2.0, 35.8), (1.2, 34.7), (0, 34.6)]), 7.0, 7.4, M['glass'], bevel=0.0)
    # turrets fore and aft
    for i, (y, r) in enumerate(((9.6, 2.7), (-20.8, 3.1))):
        cyl(f'well{i}', (0, y, 7.1), r, 0.4, M['nozzle'], axis='Z', verts=32, bevel=0.0)
        prism(f'turret{i}', mirror_x([(0, y + 3.9), (1.5, y + 3.7), (2.0, y + 1.4), (1.9, y - 1.6), (1.4, y - 2.6), (0, y - 2.6)]), 7.4, 9.0, M['hull'], bevel=0.1)
        box(f'turretvent{i}', (0, y - 0.8, 9.1), (2.2, 1.4, 0.2), M['dark'], bevel=0.0)
    if tac:
        box('hatchplate', (0, -4.5, 7.1), (7.8, 7.8, 0.3), M['hull'], bevel=0.0)
        box('hatchbar', (0, -4.5, 7.4), (6.0, 0.8, 0.3), M['dark'], bevel=0.0)
    prism('tailvent', mirror_x([(0, -36.2), (3.3, -36.2), (2.6, -38.0), (0, -38.0)]), 7.0, 7.3, M['nozzle'], bevel=0.0)
    prism('taildeck', mirror_x([(0, -34.2), (4.2, -34.2), (4.2, -36.6), (3.6, -39.4), (3.2, -39.5), (3.4, -36.2), (0, -36.2)]), 7.0, 7.1, M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.1):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # nose seam, cheek with the side gun
        part('nosestrip', [(2.3, 37.4), (3.4, 34.6), (3.7, 30.0), (3.3, 30.0), (3.0, 34.4), (2.0, 36.6)], 7.0, 7.2, 'dark', 0.0)
        part('nosepanel', [(2.8, 24.7), (4.1, 24.7), (4.1, 20.8), (2.8, 20.8)], 7.0, 7.2, 'dark', 0.0)
        part('gunarm', [(6.4, 22.4), (7.2, 22.4), (7.2, 20.4), (6.4, 20.4)], 1.4, 3.0, 'nozzle', 0.0)
        part('gun', [(7.3, 25.2), (7.7, 25.2), (7.7, 22.8), (8.0, 22.4), (8.4, 21.0), (8.2, 20.0), (7.2, 19.5), (7.2, 22.4)], 1.0, 3.4, 'dark', 0.0)
        # shoulder with a rounded tank and vent disc, slot beside the turret
        part('shoulder', [(5.5, 15.7), (7.8, 15.7), (8.4, 14.8), (9.4, 11.2), (10.4, 6.0), (10.4, -3.0), (8.6, -4.6), (7.9, -2.0), (5.5, 5.0), (4.9, 9.0)], 1.6, 5.0, 'hull')
        part('shouldertank', [(5.1, 11.4), (5.6, 12.4), (6.7, 12.6), (7.5, 11.6), (7.4, 4.0), (6.6, 2.4), (5.6, 5.0), (5.1, 9.0)], 5.0, 5.8, 'hull', 0.0)
        cyl(f'vent_{n}', (s * 7.7, 8.1, 5.9), 0.8, 0.4, M['nozzle'], axis='Z', verts=20, bevel=0.0)
        part('slot', [(3.2, 14.0), (4.1, 14.0), (4.1, 6.4), (3.2, 6.4)], 7.0, 7.2, 'nozzle', 0.0)
        if not tac:
            part('duct', [(0.8, -1.2), (3.3, -1.2), (2.9, -5.8), (1.3, -5.8)], 7.0, 7.5, 'hull', 0.0)
            part('ductvent', [(1.35, -4.7), (2.95, -4.7), (2.85, -5.8), (1.3, -5.8)], 7.5, 7.6, 'nozzle', 0.0)
            box(f'spinehatch_{n}', (s * 0.75, 3.5, 7.1), (1.0, 2.6, 0.2), M['dark'], bevel=0.0)
        # waist: side plate, louvres, stripe pad, long tank and disc at the rear
        part('sideplate', [(6.7, -5.4), (8.5, -5.4), (8.5, -10.0), (6.7, -10.0)], 7.0, 7.2, 'dark', 0.0)
        part('sidelouvre', [(6.1, -10.4), (8.5, -10.4), (8.2, -12.6), (6.1, -12.6)], 7.0, 7.2, 'nozzle', 0.0)
        part('pad', [(2.4, -12.5), (6.9, -13.1), (7.2, -14.4), (7.2, -15.6), (2.8, -15.2)], 7.2, 7.6, 'dark', 0.0)
        part('reartank', [(3.4, -22.6), (4.2, -21.6), (5.6, -21.6), (6.4, -23.0), (6.5, -28.6), (5.8, -31.0), (4.6, -31.8), (3.2, -31.2), (2.6, -29.6)], 7.0, 7.6, 'hull', 0.0)
        cyl(f'reardisc_{n}', (s * 6.0, -33.4, 7.1), 0.75, 0.3, M['nozzle'], axis='Z', verts=16, bevel=0.0)
        part('rearside', [(6.8, -21.5), (8.2, -16.0), (9.4, -16.0), (9.8, -27.5), (9.2, -33.5), (7.7, -35.0), (7.4, -28.0)], 4.0, 4.4, 'hull', 0.0)
        part('tailfin', [(9.6, -33.8), (9.4, -35.4), (8.2, -37.2), (7.6, -36.8), (8.0, -35.0)], 2.0, 7.2, 'hull', 0.0)
        # nacelle: intake, body with side bulge, hatch, ribs, bracket, louvres, exhaust
        part('intake', [(10.3, 5.8), (12.2, 5.8), (12.2, 6.4), (15.4, 6.4), (15.4, 5.2), (16.2, 5.2), (16.0, 3.0), (10.3, 3.0)], 1.0, 5.4, 'nozzle', 0.0)
        part('nacelle', [(9.9, 4.7), (13.0, 5.0), (13.6, 5.4), (16.2, 5.3), (17.3, -1.0), (18.0, -5.0), (18.3, -7.0), (18.3, -22.4), (17.4, -25.5), (16.4, -28.0), (10.0, -28.0), (9.5, -25.0), (9.1, -19.0), (9.3, -10.0)], 0.8, 6.0, 'hull', 0.2)
        part('nacelleseam', [(14.6, 5.2), (15.0, 5.2), (15.7, -4.0), (15.3, -14.0), (16.8, -20.0), (16.4, -20.0), (14.8, -14.0), (15.2, -4.0)], 6.0, 6.1, 'dark', 0.0)
        part('nachatch', [(11.5, 0.6), (13.9, 0.6), (14.2, -4.0), (11.5, -4.0)], 6.0, 6.3, 'dark', 0.0)
        part('nacrib', [(12.4, -6.0), (13.0, -5.6), (13.5, -6.0), (13.5, -14.4), (12.9, -14.9), (12.4, -14.4)], 6.0, 6.8, 'hull', 0.0)
        part('nacrib_in', [(11.3, -6.6), (11.8, -6.6), (11.8, -14.0), (11.3, -14.0)], 6.0, 6.4, 'hull', 0.0)
        part('nacbracket', [(11.0, -17.8), (15.2, -17.8), (15.6, -20.2), (10.6, -20.2)], 6.0, 6.9, 'dark', 0.0)
        part('nacgrill', [(11.2, -20.2), (14.9, -20.2), (14.9, -25.9), (11.2, -25.9)], 6.0, 6.2, 'nozzle', 0.0)
        for i in range(4):
            box(f'naclouvre{i}_{n}', (s * 13.05, -21.2 - 1.3 * i, 6.3), (3.5, 0.75, 0.3), M['hull'], bevel=0.0)
        part('exhaust', [(10.0, -27.9), (16.4, -27.9), (16.2, -28.9), (10.3, -28.9)], 1.2, 5.0, 'nozzle', 0.0)
        # winglet on two links
        part('link_a', [(18.0, -7.4), (19.4, -7.0), (19.4, -8.6), (18.0, -8.8)], 1.8, 3.4, 'nozzle', 0.0)
        part('link_b', [(18.0, -13.6), (19.2, -13.6), (19.2, -15.0), (18.0, -15.0)], 1.8, 3.4, 'nozzle', 0.0)
        part('winglet', [(19.6, -4.8), (20.2, -5.0), (24.8, -8.8), (25.4, -10.0), (25.4, -28.6), (24.6, -30.0), (22.2, -32.8), (21.0, -33.1), (20.5, -27.6), (21.3, -26.0), (21.3, -18.0), (18.7, -14.6), (18.8, -7.6), (19.6, -7.0)], 1.2, 4.2, 'hull', 0.15)
        part('wingletpad', [(19.0, -8.2), (19.8, -8.4), (22.4, -11.4), (22.4, -17.4), (21.6, -18.0), (18.9, -14.4)], 4.2, 4.5, 'dark', 0.0)
        part('winglettip', [(20.7, -29.6), (24.4, -26.8), (24.8, -29.6), (22.2, -32.7), (21.1, -33.0)], 4.2, 4.4, 'hull', 0.0)
    sides(side)
    return {'length': 83.0, 'span': 50.9}


def misc_starlancer_max(M):
    """MISC Starlancer MAX, 83 m."""
    return _starlancer(M)


def misc_starlancer_tac(M):
    """MISC Starlancer TAC, 83 m."""
    return _starlancer(M, tac=True)


def misc_starfarer(M):
    """MISC Starfarer, 101 m, fuel tanker. Cab in front, two very long tank booms joined by an arch at the stern, round
    fuel spheres on their inner and outer side, engine pods outside the booms, a turret and a long centre pod."""
    prism('neck', mirror_x([(0, 40.0), (5.6, 40.0), (5.8, 33.0), (6.4, 28.0), (6.4, -19.5), (4.4, -19.5), (0, -19.5)]), 0.8, 4.0, M['dark'], bevel=0.0)
    prism('cab', mirror_x([(0, 50.5), (1.9, 50.2), (3.2, 48.4), (4.1, 45.5), (4.6, 43.0), (5.4, 42.6), (5.6, 38.6), (3.0, 38.6), (0, 38.6)]), 1.0, 6.4, M['hull'], bevel=0.2)
    prism('cabroof', mirror_x([(0, 48.6), (1.5, 48.3), (2.4, 45.6), (2.6, 38.8), (0, 38.8)]), 6.4, 6.9, M['dark'], bevel=0.0)
    prism('canopy', mirror_x([(0, 49.6), (1.6, 49.3), (2.6, 47.6), (2.0, 47.2), (1.5, 48.3), (0, 48.6)]), 6.4, 6.6, M['glass'], bevel=0.0)
    prism('grillbase', mirror_x([(0, 38.6), (2.9, 38.6), (2.9, 29.0), (0, 29.0)]), 4.0, 5.8, M['hull'], bevel=0.0)
    for i in range(3):
        box(f'grill{i}', (0, 35.4 - 1.7 * i, 5.9), (4.2, 0.9, 0.3), M['nozzle'], bevel=0.0)
    # turret in its wide ring, funnel plate behind it
    cyl('ring', (0, 21.0, 4.3), 6.0, 0.6, M['hull'], axis='Z', verts=44, bevel=0.0)
    cyl('ring_in', (0, 21.0, 4.7), 3.9, 0.4, M['nozzle'], axis='Z', verts=36, bevel=0.0)
    prism('turret', mirror_x([(0, 24.6), (1.4, 24.2), (2.4, 22.0), (2.4, 17.6), (0, 17.6)]), 4.9, 7.0, M['hull'], bevel=0.1)
    box('turretvent', (0, 19.4, 7.1), (3.0, 1.6, 0.2), M['dark'], bevel=0.0)
    prism('funnel', mirror_x([(0, 14.4), (4.6, 14.4), (3.2, 11.4), (1.7, 9.6), (1.6, 2.2), (0, 2.2)]), 4.0, 5.0, M['hull'], bevel=0.0)
    box('funnelslot', (0, 6.0, 5.1), (1.9, 6.2, 0.2), M['nozzle'], bevel=0.0)
    # centre pod with its dark hood and loading frame
    prism('pod', mirror_x([(0, 2.4), (1.9, 2.3), (3.5, -1.0), (4.2, -5.0), (5.1, -11.0), (5.0, -17.0), (4.0, -22.6), (3.4, -24.0), (0, -24.0)]), 3.0, 7.6, M['hull'], bevel=0.2)
    prism('podhood', mirror_x([(0, 1.8), (1.6, 1.7), (2.6, -1.2), (3.2, -5.0), (3.4, -10.6), (0, -10.6)]), 7.6, 8.0, M['dark'], bevel=0.0)
    box('podband', (0, -13.0, 7.7), (7.6, 0.8, 0.2), M['dark'], bevel=0.0)
    prism('podtail', mirror_x([(0, -23.4), (3.5, -23.4), (3.5, -27.2), (2.8, -28.8), (0, -28.8)]), 2.0, 5.0, M['dark'], bevel=0.0)
    box('podport', (0, -25.8, 5.1), (4.0, 2.2, 0.2), M['nozzle'], bevel=0.0)
    # arch that joins the booms at the stern
    prism('arch', mirror_x([(0, -38.0), (6.0, -38.2), (9.0, -37.2), (11.0, -35.4), (11.7, -33.4), (11.7, -39.4), (9.6, -42.4), (7.0, -43.4), (0, -44.0)]), 5.0, 8.4, M['hull'], bevel=0.2)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.12):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cab side: gun, dark window blocks
        part('gun', [(6.4, 43.6), (6.8, 43.6), (6.8, 41.0), (7.1, 40.2), (6.9, 37.6), (5.4, 38.4), (5.4, 41.0), (6.4, 41.0)], 1.0, 3.4, 'nozzle', 0.0)
        for i in range(3):
            box(f'sideblock{i}_{n}', (s * 4.2, 36.6 - 2.8 * i, 5.0), (2.2, 2.1, 2.0), M['hull'], bevel=0.0)
        # long boom
        part('boom', [(8.3, 35.5), (10.0, 35.5), (10.6, 35.0), (11.8, 32.5), (12.6, 28.5), (12.8, 20.0), (12.7, 0.0), (12.3, -12.0), (11.8, -30.0), (11.4, -40.0), (10.9, -49.5), (10.3, -50.4), (6.4, -50.3), (6.0, -48.6), (6.0, 30.0), (6.6, 34.0)], 0.6, 8.0, 'hull', 0.25)
        part('boomcap', [(6.0, 28.6), (12.6, 28.6), (12.6, 28.0), (6.0, 28.0)], 8.0, 8.1, 'dark', 0.0)
        part('boomwindow', [(8.3, 26.4), (10.6, 26.4), (10.6, 17.0), (9.8, 15.8), (8.8, 16.0), (8.0, 17.4), (8.0, 24.4)], 8.0, 8.2, 'nozzle', 0.0)
        box(f'boomhatch_{n}', (s * 11.4, -8.6, 8.1), (1.6, 2.6, 0.2), M['dark'], bevel=0.0)
        box(f'boompatch_{n}', (s * 8.6, -16.4, 8.05), (1.8, 1.2, 0.1), M['dark'], bevel=0.0)
        part('archseam', [(6.9, -38.0), (7.5, -37.9), (7.5, -43.2), (6.9, -43.4)], 8.4, 8.5, 'dark', 0.0)
        part('archseam_in', [(3.9, -38.1), (4.4, -38.1), (4.4, -43.8), (3.9, -43.8)], 8.4, 8.5, 'dark', 0.0)
        # fuel spheres on their clamps
        for i, (x, y, r) in enumerate(((5.6, -25.4, 2.5), (5.8, -34.8, 2.9), (12.3, -14.0, 1.9), (11.4, -35.0, 2.9))):
            cyl(f'sphere{i}_{n}', (s * x, y, 2.6), r, 3.0, M['dark'], axis='Z', verts=28, bevel=0.0)
        box(f'clamp_in_{n}', (s * 4.6, -25.3, 4.6), (2.6, 0.7, 0.6), M['nozzle'], bevel=0.0)
        box(f'clamp_aft_{n}', (s * 4.8, -35.0, 4.6), (3.4, 0.7, 0.6), M['nozzle'], bevel=0.0)
        # front engine pod with intake block and side fairing
        part('podintake', [(12.6, 28.2), (14.1, 28.0), (14.2, 28.9), (18.2, 28.8), (18.2, 25.6), (12.6, 25.6)], 1.4, 5.4, 'dark', 0.0)
        cyl(f'intakedome_{n}', (s * 16.0, 28.8, 3.0), 0.95, 2.4, M['nozzle'], axis='Z', verts=20, bevel=0.0)
        part('sidepod', [(12.4, 26.3), (18.4, 26.3), (20.5, 23.6), (21.2, 21.4), (21.3, 16.0), (20.6, 8.0), (19.6, 3.6), (18.6, 1.0), (17.8, -4.2), (15.4, -4.2), (12.4, -8.2)], 0.8, 6.4, 'hull', 0.2)
        part('fairing', [(18.6, 23.8), (20.2, 22.4), (20.5, 16.0), (20.0, 9.0), (19.0, 7.2), (18.5, 10.0)], 6.4, 6.8, 'dark', 0.0)
        part('podseam', [(12.6, 6.4), (18.9, 6.4), (18.8, 5.9), (12.6, 5.9)], 6.4, 6.5, 'dark', 0.0)
        part('podline', [(16.4, 5.9), (16.8, 5.9), (15.8, -4.2), (15.4, -4.2)], 6.4, 6.5, 'dark', 0.0)
        part('podexhaust', [(12.4, -7.0), (15.4, -4.0), (17.9, -4.0), (17.8, -5.6), (16.0, -7.6), (13.2, -8.4), (12.4, -8.4)], 1.0, 3.6, 'nozzle', 0.0)
        # rear engine pod on its pylon, with fin
        part('pylon', [(11.9, -12.6), (14.5, -12.6), (14.0, -28.4), (12.9, -29.0), (11.6, -31.4)], 1.0, 4.0, 'dark', 0.0)
        part('fin', [(18.6, -15.6), (20.8, -14.7), (21.3, -13.5), (22.4, -13.2), (23.0, -14.6), (23.3, -19.0), (22.5, -24.0), (20.6, -28.0), (18.6, -29.8)], 1.0, 4.6, 'hull', 0.1)
        part('rearpod', [(14.3, -11.9), (18.2, -11.9), (18.8, -14.4), (19.1, -22.0), (18.9, -28.0), (18.0, -33.6), (14.4, -33.6), (13.7, -26.0), (13.7, -15.6)], 0.8, 6.8, 'hull', 0.2)
        part('rearpodcap', [(13.7, -16.8), (18.9, -16.8), (19.0, -17.4), (13.7, -17.4)], 6.8, 6.9, 'dark', 0.0)
        part('rearpodport', [(15.7, -18.2), (16.9, -18.2), (16.9, -20.8), (15.7, -20.8)], 6.8, 7.0, 'nozzle', 0.0)
        part('rearnozzle', [(14.4, -33.4), (18.0, -33.4), (17.8, -35.3), (14.8, -35.3)], 1.4, 5.4, 'nozzle', 0.0)
    sides(side)
    return {'length': 101.0, 'span': 46.8}


def misc_hull_c(M):
    """MISC Hull C, 91 m, folded for flight without cargo. Slim round body with two cargo grabs behind the cab, a
    shoulder that spreads to the stern and one large engine drum with a dark fairing on each side."""
    prism('hull', mirror_x([(0, 45.1), (1.8, 44.8), (3.6, 43.6), (4.6, 42.6), (5.4, 42.6), (5.8, 41.2), (5.8, 39.8), (6.9, 37.8), (7.0, 36.0), (6.5, 34.4), (6.6, 27.0), (7.3, 20.0), (7.2, 17.0), (7.9, 11.0), (7.9, 6.0), (7.7, 0.0), (7.8, -11.0),
                            (8.4, -26.0), (8.4, -38.2), (7.0, -41.2), (0, -41.2)]), 0.8, 4.0, M['dark'], bevel=0.15)
    prism('cab', mirror_x([(0, 44.3), (1.6, 44.0), (3.2, 42.8), (4.4, 40.6), (4.9, 38.0), (5.0, 35.6), (1.9, 35.6), (0, 35.6)]), 4.0, 7.0, M['hull'], bevel=0.15)
    prism('cabline', mirror_x([(0, 42.2), (1.6, 41.6), (2.4, 38.6), (2.4, 36.6), (2.0, 36.6), (2.0, 38.4), (1.3, 41.0), (0, 41.6)]), 7.0, 7.1, M['dark'], bevel=0.0)
    prism('spine', mirror_x([(0, 35.6), (1.9, 35.6), (2.2, 28.0), (2.3, 14.0), (1.8, 5.8), (1.8, -4.2), (0, -4.2)]), 4.0, 7.2, M['hull'], bevel=0.1)
    for i, y in enumerate((28.0, 20.2)):
        cyl(f'spinedome{i}', (0, y, 7.3), 1.1, 0.4, M['dark'], axis='Z', verts=20, bevel=0.0)
    box('spinerail', (0, 16.4, 7.3), (1.0, 5.4, 0.2), M['dark'], bevel=0.0)
    box('louvre', (0, 0.0, 7.3), (3.2, 8.2, 0.2), M['nozzle'], bevel=0.0)
    # stern body with the rear cockpit, coloured band and tail nozzle
    prism('stern', mirror_x([(0, -4.2), (1.0, -4.5), (2.2, -6.6), (3.0, -10.0), (3.8, -18.0), (4.3, -30.0), (4.3, -37.2), (0, -38.0)]), 4.0, 7.8, M['hull'], bevel=0.15)
    prism('reardome', mirror_x([(0, -17.8), (0.8, -18.4), (0.9, -20.4), (0.4, -21.4), (0, -21.4)]), 7.8, 8.2, M['dark'], bevel=0.0)
    prism('rearcockpit', mirror_x([(0, -22.6), (1.2, -23.6), (1.8, -26.0), (1.6, -30.0), (0.8, -32.8), (0, -33.8)]), 7.8, 8.4, M['dark'], bevel=0.0)
    prism('rearglass', mirror_x([(0, -23.8), (0.7, -24.6), (0.9, -26.6), (0.4, -28.8), (0, -29.0)]), 8.4, 8.6, M['glass'], bevel=0.0)
    prism('band', mirror_x([(0, -38.0), (4.3, -37.2), (7.0, -36.6), (7.0, -38.6), (4.2, -39.8), (0, -40.6)]), 4.0, 6.0, M['hull'], bevel=0.0)
    prism('tailnozzle', mirror_x([(0, -40.6), (3.7, -40.6), (2.9, -44.0), (2.0, -45.4), (0, -45.5)]), 1.4, 5.0, M['nozzle'], bevel=0.1)
    box('tailring', (0, -42.8, 5.1), (4.6, 0.7, 0.2), M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.1):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cargo grabs in the rail beside the spine, window, hazard band
        part('grabhead', [(1.9, 35.6), (5.0, 35.6), (5.9, 35.0), (5.9, 33.0), (2.0, 33.0)], 5.0, 7.0, 'hull', 0.0)
        part('grab', [(2.7, 32.9), (5.6, 32.9), (5.5, 23.4), (2.9, 23.4)], 4.0, 6.0, 'hull', 0.0)
        part('grabplate', [(3.9, 32.0), (5.3, 32.0), (5.3, 29.8), (3.9, 29.8)], 6.0, 6.2, 'dark', 0.0)
        part('grabrod', [(3.4, 29.0), (4.4, 29.0), (4.9, 24.0), (3.4, 24.0)], 6.0, 6.2, 'nozzle', 0.0)
        part('grabrail', [(3.2, 23.4), (5.2, 23.4), (5.2, 16.2), (3.2, 16.2)], 4.0, 5.0, 'hull', 0.0)
        part('railplate', [(2.3, 16.2), (5.8, 16.2), (6.0, 5.8), (1.9, 5.8)], 4.0, 4.6, 'hull', 0.0)
        part('hazard', [(2.6, 5.6), (6.6, 6.2), (6.6, 5.0), (2.6, 4.4)], 4.6, 4.8, 'nozzle', 0.0)
        part('siderail', [(2.0, 4.4), (5.9, 5.0), (6.0, -10.4), (3.2, -9.6), (2.3, -6.6), (1.8, -4.2)], 4.0, 4.6, 'hull', 0.0)
        part('sidestrip', [(7.0, 4.4), (7.5, 4.4), (7.5, -10.4), (7.0, -10.4)], 4.0, 4.4, 'nozzle', 0.0)
        # shoulder that spreads to the stern
        part('shoulder', [(3.0, -9.6), (6.6, -10.6), (8.2, -10.4), (8.3, -12.0), (10.6, -15.0), (10.6, -24.0), (8.6, -26.0), (8.6, -36.0), (4.4, -36.4), (4.3, -30.0), (3.8, -18.0)], 1.4, 6.6, 'hull', 0.15)
        part('shoulderline', [(3.4, -10.6), (7.0, -11.4), (7.0, -11.9), (3.4, -11.1)], 6.6, 6.7, 'dark', 0.0)
        part('shoulderseam', [(7.4, -12.0), (7.8, -12.0), (7.8, -35.8), (7.4, -35.8)], 6.6, 6.7, 'dark', 0.0)
        # engine: neck, drum with bands and pipe, exhaust, dark fairing outside
        part('neck', [(10.4, -15.6), (12.6, -16.2), (13.6, -17.6), (13.8, -19.6), (13.6, -24.6), (10.4, -24.6)], 1.4, 5.4, 'dark', 0.1)
        part('neckband', [(10.6, -17.4), (13.7, -18.0), (13.7, -18.7), (10.6, -18.1)], 5.4, 5.6, 'hull', 0.0)
        part('fairing', [(13.4, -20.4), (14.8, -20.4), (15.2, -21.6), (16.8, -23.6), (17.7, -26.0), (17.8, -31.6), (17.0, -32.6), (17.1, -35.6), (16.6, -38.0), (14.6, -37.4), (14.6, -26.0), (13.4, -24.0)], 0.8, 4.4, 'dark', 0.1)
        part('fairingstrip', [(16.3, -25.0), (17.0, -25.6), (17.1, -31.4), (16.4, -31.4)], 4.4, 4.6, 'nozzle', 0.0)
        part('drum', [(9.8, -24.0), (13.8, -24.0), (15.0, -26.6), (15.1, -38.6), (14.2, -39.2), (9.4, -39.2), (8.2, -38.0), (8.0, -26.4)], 0.8, 6.2, 'hull', 0.15)
        part('drumbay', [(9.4, -27.0), (14.2, -27.0), (14.2, -29.2), (9.4, -29.2)], 6.2, 6.4, 'nozzle', 0.0)
        part('drumband', [(8.6, -36.4), (15.0, -36.4), (15.0, -37.0), (8.6, -37.0)], 6.2, 6.4, 'dark', 0.0)
        bar(f'pipe_{n}', (s * 13.4, -25.6), (s * 13.6, -30.6), 0.7, 6.8, 7.3, M['dark'])
        bar(f'pipelow_{n}', (s * 13.6, -30.6), (s * 12.2, -34.0), 0.7, 6.8, 7.3, M['dark'])
        part('exhaust', [(9.4, -39.1), (14.6, -39.1), (14.2, -40.5), (10.6, -40.5)], 1.6, 5.0, 'nozzle', 0.0)
    sides(side)
    return {'length': 91.0, 'span': 35.7}


def misc_hull_b(M):
    """MISC Hull B, 46 m, folded for flight without cargo. Compact body with a wide windscreen, open cargo mechanism on
    the back, a cross band behind it, striped fins on both sides and a grey stern."""
    prism('hull', mirror_x([(0, 23.0), (1.5, 22.8), (2.3, 21.7), (3.2, 19.6), (4.0, 17.6), (4.6, 17.3), (5.2, 15.4), (5.9, 11.8), (6.2, 8.6), (6.5, 4.0), (6.4, 0.5), (7.0, -6.0), (7.2, -8.4), (7.2, -14.0), (7.1, -16.0), (6.3, -18.2), (5.4, -19.4),
                            (5.0, -20.8), (4.4, -21.8), (0, -22.0)]), 0.8, 3.6, M['dark'], bevel=0.1)
    prism('top', mirror_x([(0, 21.4), (1.2, 21.3), (2.0, 20.8), (3.3, 18.0), (4.4, 14.0), (4.95, 9.0), (5.0, 5.0), (4.7, 1.0), (4.2, -2.6), (4.4, -5.0), (3.0, -8.2), (2.7, -12.0), (3.5, -20.8), (0, -21.0)]), 3.6, 5.4, M['hull'], bevel=0.1)
    prism('windscreen', mirror_x([(0, 22.7), (1.3, 22.5), (1.9, 21.2), (1.2, 21.3), (0, 21.4)]), 3.6, 4.8, M['glass'], bevel=0.0)
    prism('roof', mirror_x([(0, 20.7), (1.35, 20.6), (1.6, 13.6), (1.2, 12.6), (1.2, 9.2), (0, 8.8)]), 5.4, 5.6, M['hull'], bevel=0.0)
    box('roofseam', (0, 13.4, 5.65), (3.0, 0.2, 0.1), M['dark'], bevel=0.0)
    # cargo mechanism
    prism('bay', mirror_x([(0, 8.7), (1.0, 8.4), (1.7, 7.0), (1.95, 4.0), (1.95, -4.0), (1.2, -5.4), (0, -5.4)]), 5.4, 5.7, M['nozzle'], bevel=0.0)
    prism('arm', mirror_x([(0, 6.6), (0.6, 6.2), (0.8, 4.0), (0.5, 2.6), (0.95, 1.6), (0.95, -3.4), (0, -3.6)]), 5.7, 6.5, M['hull'], bevel=0.0)
    box('armhead', (0, -0.6, 6.6), (0.9, 2.4, 0.3), M['dark'], bevel=0.0)
    # cross band, name plate, rear deck
    prism('band', mirror_x([(0, -5.5), (3.0, -5.4), (4.6, -4.0), (5.6, -6.8), (3.3, -7.9), (2.4, -8.2), (0, -8.2)]), 5.4, 6.0, M['hull'], bevel=0.0)
    prism('nameplate', mirror_x([(0, -8.2), (2.9, -8.2), (2.75, -11.0), (2.2, -11.8), (0, -11.8)]), 5.4, 5.8, M['dark'], bevel=0.0)
    box('platevent', (0, -11.4, 5.9), (2.7, 0.5, 0.1), M['nozzle'], bevel=0.0)
    box('deckvent', (0, -13.4, 5.5), (1.9, 1.2, 0.2), M['nozzle'], bevel=0.0)
    box('deckslot', (0, -17.0, 5.5), (0.35, 4.6, 0.1), M['dark'], bevel=0.0)
    prism('sternrim', mirror_x([(0, -20.9), (3.4, -20.7), (4.4, -19.6), (5.2, -17.2), (6.0, -17.0), (5.0, -20.4), (4.4, -21.9), (0, -22.1)]), 2.0, 5.0, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.06):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # canard, cheek line, port lamp, side pipe
        part('canard', [(5.0, 15.5), (5.4, 15.2), (7.0, 13.8), (7.0, 10.4), (6.0, 10.0), (5.4, 11.4)], 0.6, 2.4, 'hull')
        part('lamp', [(1.5, 20.2), (2.0, 20.2), (2.1, 19.4), (1.6, 19.4)], 5.4, 5.6, 'dark', 0.0)
        part('sidewindow', [(5.2, 11.4), (5.5, 11.2), (5.9, 9.0), (5.6, 8.9)], 3.6, 3.8, 'glass', 0.0)
        part('sidepipe', [(6.4, 4.4), (6.8, 4.4), (6.8, 0.4), (6.3, 0.4)], 1.0, 2.4, 'nozzle', 0.0)
        # raised plate beside the bay
        part('sideplate', [(2.3, 10.4), (2.5, 11.9), (4.3, 11.9), (4.8, 6.6), (4.6, 0.2), (3.6, -4.2), (2.9, -5.0), (2.1, -4.6), (2.0, 5.0)], 5.4, 6.0, 'hull', 0.0)
        part('platevent', [(2.2, 7.2), (4.7, 7.0), (4.7, 6.4), (2.2, 6.6)], 6.0, 6.1, 'nozzle', 0.0)
        part('tank', [(1.1, 5.2), (1.6, 5.2), (1.6, -3.6), (1.1, -3.6)], 5.7, 6.2, 'dark', 0.0)
        # striped fin, side grille with its small turret
        part('fin', [(5.6, 1.5), (6.4, 0.6), (8.0, -2.0), (8.1, -5.8), (7.6, -6.3), (5.2, -6.9), (4.5, -4.6), (4.4, -2.0)], 0.8, 4.4, 'hull')
        part('finpanel', [(5.8, 0.4), (7.5, -2.2), (7.5, -5.3), (5.2, -6.4), (5.2, -0.4)], 4.4, 4.6, 'dark', 0.0)
        part('finstripe', [(5.2, -2.6), (7.5, -1.9), (7.5, -3.1), (5.2, -3.9)], 4.6, 4.7, 'hull', 0.0)
        part('grille', [(5.7, -7.0), (6.8, -6.5), (7.2, -7.2), (7.2, -10.4), (6.7, -10.6), (5.7, -9.0)], 3.6, 4.4, 'nozzle', 0.0)
        part('sidegun', [(7.1, -7.3), (7.8, -7.0), (8.2, -7.2), (8.2, -8.0), (7.1, -7.9)], 1.0, 2.4, 'nozzle', 0.0)
        # stern flank with window box, tail engine
        part('flank', [(3.2, -8.0), (5.2, -7.3), (5.6, -9.6), (6.7, -10.8), (6.8, -14.6), (5.4, -16.8), (4.4, -19.6), (3.6, -20.6), (2.8, -12.0)], 3.6, 5.0, 'hull', 0.0)
        part('portbox', [(4.8, -14.4), (5.6, -14.4), (5.7, -17.0), (4.8, -17.0)], 5.0, 5.3, 'nozzle', 0.0)
        part('flankslot', [(4.3, -9.8), (4.6, -9.6), (4.3, -12.8), (4.05, -12.8)], 5.0, 5.1, 'dark', 0.0)
        part('tailengine', [(1.4, -21.9), (3.9, -21.9), (3.8, -23.0), (1.7, -23.0)], 0.8, 2.6, 'nozzle', 0.0)
    sides(side)
    return {'length': 46.0, 'span': 16.5}


def misc_freelancer(M):
    """MISC Freelancer, 38 m. Round-nosed body with dark roof, dorsal turret and tail turret, a small gun on each side,
    one long engine nacelle per side and a bent wing plate outside it."""
    prism('hull', mirror_x([(0, 18.9), (1.0, 18.6), (2.0, 17.4), (2.5, 15.8), (2.6, 13.0), (2.9, 9.5), (3.2, 8.0), (3.5, 6.6), (3.9, 6.0), (4.0, 2.8), (3.6, 1.8), (3.4, 0.5), (3.5, -1.5), (3.35, -10.0), (3.5, -13.0), (3.7, -16.7), (2.4, -17.4),
                            (1.3, -17.8), (1.0, -18.1), (0, -18.2)]), 0.8, 4.0, M['hull'], bevel=0.1)
    prism('roof', mirror_x([(0, 18.5), (0.9, 18.2), (1.8, 16.8), (2.15, 15.0), (2.15, 11.0), (1.8, 8.6), (1.0, 6.4), (0, 6.0)]), 4.0, 4.6, M['dark'], bevel=0.0)
    prism('canopy', mirror_x([(0.12, 17.8), (0.8, 17.4), (1.25, 16.6), (1.1, 15.9), (0.6, 15.6), (0.12, 15.6)]), 4.6, 4.8, M['glass'], bevel=0.0)
    prism('roofpanel', mirror_x([(0, 13.8), (1.6, 13.8), (1.6, 9.4), (0, 9.4)]), 4.6, 4.7, M['hull'], bevel=0.0)
    prism('roofvent', mirror_x([(0, 8.3), (1.6, 8.6), (1.0, 6.7), (0, 6.5)]), 4.6, 4.8, M['nozzle'], bevel=0.0)
    # dorsal turret, open bay behind it, dark belt around the waist
    cyl('turretring', (0, 4.0, 4.2), 1.75, 0.5, M['dark'], axis='Z', verts=32, bevel=0.0)
    cyl('turretdome', (0, 4.0, 4.6), 1.0, 0.5, M['glass'], axis='Z', verts=28, bevel=0.0)
    prism('bay', mirror_x([(0, 1.9), (2.0, 1.9), (2.2, 1.3), (1.5, 0.2), (0, 0.1)]), 4.0, 4.3, M['nozzle'], bevel=0.0)
    box('backseam', (0, -1.0, 4.05), (5.4, 0.16, 0.1), M['dark'], bevel=0.0)
    prism('belt', mirror_x([(0, -4.0), (3.4, -4.0), (3.2, -9.7), (2.2, -10.5), (0, -10.8)]), 4.0, 4.7, M['dark'], bevel=0.0)
    # tail turret
    cyl('tailring', (0, -13.0, 4.2), 1.65, 0.4, M['dark'], axis='Z', verts=32, bevel=0.0)
    prism('tailturret', mirror_x([(0, -11.2), (0.7, -11.4), (0.95, -12.6), (0.8, -14.3), (0, -14.4)]), 4.4, 5.4, M['hull'], bevel=0.0)
    prism('tailplate', mirror_x([(0, -14.4), (0.8, -14.4), (0.8, -16.4), (0, -16.4)]), 4.0, 4.6, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.06):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('beltseam', [(1.0, -4.1), (1.15, -4.1), (1.15, -10.6), (1.0, -10.6)], 4.7, 4.8, 'nozzle', 0.0)
        part('beltseam_out', [(2.6, -4.1), (2.75, -4.1), (2.65, -10.0), (2.5, -10.2)], 4.7, 4.8, 'nozzle', 0.0)
        # gun mount and gun
        part('gunmount', [(3.8, 6.0), (4.4, 5.8), (4.6, 5.0), (4.6, 3.3), (4.2, 2.7), (3.8, 2.6)], 1.2, 3.6, 'dark', 0.0)
        part('gun', [(4.5, 5.2), (5.2, 5.1), (5.2, 7.0), (5.42, 7.0), (5.42, 5.1), (5.8, 4.6), (5.8, 2.6), (5.5, 2.6), (5.5, 1.8), (5.2, 1.8), (5.2, 3.2), (4.5, 3.2)], 1.4, 3.2, 'nozzle', 0.0)
        for i, (x, y) in enumerate(((2.45, 7.45), (2.75, -15.7))):
            cyl(f'port{i}_{n}', (s * x, y, 4.05), 0.45, 0.3, M['nozzle'], axis='Z', verts=18, bevel=0.0)
        # pylon, nacelle with top plate and rings, exhaust
        part('pylon', [(3.2, -3.7), (4.2, -3.7), (4.8, -4.4), (4.8, -7.2), (4.1, -7.8), (3.2, -7.6)], 1.0, 3.4, 'nozzle', 0.0)
        part('nacelle', [(5.1, 0.1), (7.5, 0.1), (7.8, -1.5), (7.95, -4.0), (8.0, -8.0), (7.9, -11.0), (7.7, -13.0), (4.9, -13.0), (4.6, -9.0), (4.6, -4.5), (4.8, -1.8)], 0.6, 4.4, 'hull', 0.1)
        part('nacelletop', [(5.2, -0.1), (7.3, -0.1), (7.4, -12.8), (5.2, -12.8)], 4.4, 4.6, 'hull', 0.0)
        part('nacellehatch', [(5.7, -7.9), (6.9, -7.9), (6.9, -12.8), (5.7, -12.8)], 4.6, 4.8, 'dark', 0.0)
        part('nacelletail', [(4.95, -12.9), (7.7, -12.9), (7.4, -14.8), (7.1, -16.0), (5.3, -16.0), (5.1, -14.8)], 1.0, 4.0, 'dark', 0.0)
        part('ring_a', [(5.05, -14.2), (7.55, -14.2), (7.5, -14.6), (5.1, -14.6)], 4.0, 4.2, 'hull', 0.0)
        part('ring_b', [(5.2, -15.0), (7.35, -15.0), (7.3, -15.4), (5.25, -15.4)], 4.0, 4.2, 'hull', 0.0)
        part('exhaust', [(5.6, -15.9), (7.0, -15.9), (6.9, -16.6), (5.7, -16.6)], 1.4, 3.4, 'nozzle', 0.0)
        # wing plate
        part('wing', [(7.8, -5.7), (8.1, -5.9), (11.2, -9.7), (11.6, -10.6), (11.7, -15.5), (11.2, -17.0), (10.4, -18.6), (9.8, -19.0), (8.2, -19.0), (8.2, -16.2), (8.9, -16.2), (8.9, -14.0), (8.4, -13.2), (7.8, -12.6)], 1.2, 2.8, 'hull', 0.08)
        part('wingdark', [(8.0, -8.9), (8.3, -8.9), (10.5, -11.6), (11.6, -11.6), (11.6, -16.2), (9.4, -16.2), (9.4, -13.2), (8.0, -11.4)], 2.8, 3.0, 'dark', 0.0)
        part('wingtip', [(8.2, -16.2), (11.5, -16.2), (11.1, -17.0), (10.3, -18.6), (9.8, -18.9), (8.2, -18.9)], 2.8, 3.1, 'dark', 0.0)
        part('wingstrip', [(8.3, -16.5), (8.6, -16.5), (8.6, -18.7), (8.3, -18.7)], 3.1, 3.2, 'hull', 0.0)
    sides(side)
    return {'length': 38.0, 'span': 23.4}


def misc_starlite(M):
    """MISC Starlite, 32 m. Tapered nose with the cockpit at its end, two rounded side hulls that carry the cargo bay
    between them, cross beam at the stern and one engine pod on each side."""
    prism('nose', mirror_x([(0, 16.0), (0.9, 15.9), (1.3, 15.5), (2.3, 13.6), (2.7, 11.4), (3.2, 9.0), (3.3, 4.2), (0, 4.2)]), 0.8, 4.4, M['hull'], bevel=0.08)
    prism('windscreen', mirror_x([(0, 15.95), (0.9, 15.85), (1.25, 15.4), (2.25, 13.5), (2.1, 13.2), (1.1, 15.3), (0, 15.5)]), 4.4, 4.7, M['glass'], bevel=0.0)
    prism('nosepanel', mirror_x([(0, 14.7), (0.7, 14.7), (0.7, 10.6), (0, 10.6)]), 4.4, 4.6, M['dark'], bevel=0.0)
    prism('hood', mirror_x([(0, 8.7), (0.7, 8.4), (1.2, 7.4), (1.6, 5.4), (1.7, 4.3), (0, 4.3)]), 4.4, 5.2, M['hull'], bevel=0.0)
    cyl('cockpitring', (0, 5.5, 5.3), 1.15, 0.3, M['dark'], axis='Z', verts=28, bevel=0.0)
    box('cockpitseat', (0, 5.5, 5.6), (0.7, 1.9, 0.4), M['nozzle'], bevel=0.0)
    # cargo bay with containers and the clasp bar
    prism('bay', mirror_x([(0, 4.4), (3.6, 4.4), (4.6, -3.0), (5.2, -10.8), (0, -11.6)]), 0.2, 0.8, M['nozzle'], bevel=0.0)
    box('claspbar_f', (0, 2.8, 2.4), (6.3, 0.7, 1.2), M['hull'], bevel=0.0)
    prism('box_f', mirror_x([(0, 2.3), (3.0, 2.3), (3.6, -1.6), (3.6, -3.4), (2.6, -4.7), (0, -4.7)]), 0.8, 2.6, M['dark'], bevel=0.0)
    prism('boxplate_f', mirror_x([(0, 0.6), (1.4, 0.6), (1.8, -1.0), (2.7, -2.6), (2.7, -3.4), (0, -3.4)]), 2.6, 2.8, M['hull'], bevel=0.0)
    box('claspbar', (0, -6.15, 2.8), (7.8, 1.5, 1.2), M['hull'], bevel=0.0)
    box('claspplate', (0, -6.15, 3.5), (3.6, 1.0, 0.2), M['dark'], bevel=0.0)
    prism('box_r', mirror_x([(0, -7.3), (3.2, -7.3), (3.2, -9.2), (2.0, -10.6), (0, -10.6)]), 0.8, 2.6, M['dark'], bevel=0.0)
    box('boxline_r', (0, -8.6, 2.65), (4.0, 0.3, 0.1), M['nozzle'], bevel=0.0)
    # stern beam and machinery behind it
    prism('sternbeam', mirror_x([(0, -10.8), (3.0, -10.7), (5.1, -9.3), (5.8, -9.3), (5.6, -12.4), (0, -12.5)]), 1.0, 4.4, M['hull'], bevel=0.06)
    box('beamseam', (0, -11.2, 4.45), (9.6, 0.15, 0.1), M['dark'], bevel=0.0)
    prism('sternblock', mirror_x([(0, -12.3), (3.8, -12.3), (3.7, -13.2), (3.3, -14.4), (2.9, -15.6), (1.9, -15.8), (1.2, -15.0), (0.6, -15.7), (0, -15.9)]), 0.6, 2.8, M['nozzle'], bevel=0.0)
    box('sternbar', (0, -14.5, 2.9), (6.0, 0.6, 0.3), M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.06):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        # cheek between nose and side hull
        part('cheek', [(2.2, 13.6), (2.6, 13.4), (2.9, 12.5), (3.2, 11.2), (3.2, 8.0), (2.2, 11.0)], 0.6, 3.6, 'hull')
        part('nosetank', [(1.2, 11.2), (1.7, 11.6), (2.2, 10.6), (2.9, 8.0), (3.0, 4.5), (2.0, 4.5), (1.9, 8.0)], 4.4, 4.9, 'hull', 0.0)
        # side hull: nose cap, long tank, seam pipe, hatch, aft leg
        part('intake', [(3.3, 11.6), (4.6, 11.6), (5.1, 11.3), (5.1, 10.8), (3.3, 10.8)], 1.0, 3.6, 'nozzle', 0.0)
        part('sidehull', [(2.6, 11.4), (5.1, 11.4), (5.3, 11.0), (5.9, 9.0), (6.9, 5.4), (7.2, 3.0), (7.45, 0.6), (7.65, -2.0), (7.65, -3.5), (7.4, -4.9), (6.9, -5.1), (6.7, -7.8), (6.7, -13.2), (4.3, -13.4), (4.2, -12.0), (5.2, -10.0), (4.9, -5.0),
                          (4.6, -4.0), (4.0, -3.4), (3.7, -0.6), (3.3, 4.2), (3.1, 8.0)], 0.6, 4.8, 'hull', 0.1)
        part('redband_f', [(3.3, 11.2), (5.2, 11.2), (5.6, 10.2), (3.6, 10.2)], 4.8, 4.9, 'dark', 0.0)
        part('hatch', [(3.1, 10.4), (3.6, 10.4), (3.6, 9.1), (3.1, 9.1)], 4.8, 5.0, 'glass', 0.0)
        part('tank', [(3.3, 8.0), (3.8, 8.7), (4.4, 8.3), (5.0, 4.6), (5.2, 0.0), (5.0, -2.4), (4.4, -2.9), (3.95, -2.0), (3.7, 1.6)], 4.8, 5.4, 'hull', 0.0)
        part('seampipe', [(4.9, 5.6), (5.15, 5.6), (5.5, 2.0), (5.4, -3.0), (7.4, -3.0), (7.4, -3.25), (5.15, -3.25), (5.2, 2.0)], 5.4, 5.6, 'dark', 0.0)
        part('sidetank', [(6.2, 2.0), (6.7, 2.9), (7.0, 1.6), (7.3, -2.2), (6.9, -2.8), (6.1, -2.4)], 4.8, 5.2, 'hull', 0.0)
        part('redband_r', [(5.4, -3.3), (7.65, -3.3), (7.55, -4.0), (5.4, -4.0)], 4.8, 4.9, 'dark', 0.0)
        part('leg', [(5.8, -4.9), (6.9, -5.1), (6.7, -7.7), (6.3, -8.3), (5.9, -7.6)], 4.8, 5.2, 'hull', 0.0)
        part('leghatch', [(5.3, -7.8), (5.7, -7.8), (5.7, -9.1), (5.3, -9.1)], 4.8, 5.0, 'glass', 0.0)
        part('truss', [(3.8, -3.0), (5.2, -3.4), (5.6, -5.6), (5.7, -9.8), (3.2, -10.6), (4.0, -8.0), (4.3, -5.6)], 0.8, 3.0, 'dark', 0.0)
        part('antenna', [(6.1, 8.1), (7.0, 8.2), (7.5, 6.0), (7.5, 5.4), (6.8, 5.4)], 1.0, 2.6, 'nozzle', 0.0)
        # engine pod on its joint
        part('joint', [(6.6, -9.7), (7.1, -9.7), (7.2, -10.1), (8.3, -10.1), (8.3, -11.4), (7.2, -11.4), (7.1, -11.8), (6.6, -11.8)], 1.2, 3.2, 'nozzle', 0.0)
        part('pod', [(8.2, -7.5), (8.4, -7.1), (9.0, -7.1), (9.4, -7.5), (9.9, -9.5), (9.95, -12.5), (9.85, -13.6), (8.5, -13.6), (8.2, -12.6), (8.0, -11.6), (8.05, -9.0)], 0.8, 4.0, 'hull')
        part('podstrip', [(8.35, -7.6), (8.95, -7.6), (9.1, -10.8), (8.35, -10.8)], 4.0, 4.2, 'dark', 0.0)
        part('podtail', [(8.3, -11.0), (9.1, -11.0), (9.3, -12.7), (9.9, -12.7), (9.85, -13.6), (8.5, -13.6), (8.3, -12.6)], 4.0, 4.3, 'nozzle', 0.0)
    sides(side)
    return {'length': 32.0, 'span': 19.9}


def _prospector_family(M, fortune=False):
    """Common shape of the MISC Prospector and Fortune: rounded cab, open truss in the middle, bell-shaped stern with an
    engine pod on each side."""
    # truss and stern
    prism('truss', mirror_x([(0, 3.0), (2.1, 3.0), (2.1, -3.6), (0, -3.6)]), 0.6, 1.8, M['nozzle'], bevel=0.0)
    prism('stern', mirror_x([(0, -3.4), (1.7, -3.4), (2.0, -2.2), (2.5, -2.1), (3.3, -2.8), (3.45, -4.2), (3.5, -5.0), (3.45, -7.0), (3.1, -9.0), (2.75, -11.3), (2.1, -11.8), (0, -11.9)]) if fortune else
          mirror_x([(0, -3.4), (1.8, -3.4), (2.0, -2.7), (2.9, -2.8), (3.35, -3.7), (3.5, -4.5), (3.5, -7.0), (3.15, -9.0), (2.8, -11.3), (2.1, -11.8), (0, -11.9)]), 0.6, 3.6, M['hull'], bevel=0.06)
    prism('sternplate', mirror_x([(0, -5.0), (1.6, -5.0), (2.3, -6.4), (1.95, -8.6), (1.4, -11.1), (0, -11.1)]), 3.6, 4.2, M['hull'], bevel=0.0)
    box('sternvent', (0, -11.4, 3.7), (1.6, 0.35, 0.2), M['nozzle'], bevel=0.0)
    prism('yoke', mirror_x([(0, -3.6), (1.1, -3.6), (1.7, -3.2), (1.95, -3.3), (1.95, -4.3), (1.5, -5.0), (0, -5.0)]), 3.6, 4.6, M['dark'], bevel=0.0)
    # cab with canopy and roof spine
    prism('dome', mirror_x([(0, 10.9), (0.8, 10.6), (1.4, 9.7), (1.85, 7.8), (2.05, 5.4), (1.95, 3.4), (1.2, 2.7), (0, 2.6)]), 2.4, 4.6, M['hull'], bevel=0.08)
    prism('canopy', mirror_x([(0, 10.0), (0.35, 9.9), (0.55, 9.0), (0.62, 7.4), (0, 7.4)]), 4.6, 4.9, M['glass'], bevel=0.0)
    prism('roofspine', mirror_x([(0, 7.2), (0.6, 7.2), (0.95, 5.4), (0.9, 3.2), (0.55, 1.7), (0, 1.7)]), 4.6, 5.0, M['dark'], bevel=0.0)
    box('spineslot', (0, 3.7, 5.05), (0.7, 1.9, 0.2), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.05):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('window', [(1.25, 8.0), (1.5, 8.0), (1.5, 7.4), (1.25, 7.4)], 4.6, 4.7, 'glass', 0.0)
        part('shoulder', [(1.9, 5.8), (2.7, 5.7), (3.15, 5.2), (3.2, 4.4), (2.95, 3.5), (2.95, 2.6), (2.4, 2.2), (1.2, 2.2), (1.2, 2.7), (1.95, 3.4)], 0.8, 3.4, 'hull')
        part('rail_in', [(0.35, 1.8), (0.62, 1.8), (1.1, -3.6), (0.75, -3.6)], 1.8, 2.8, 'hull', 0.0)
        part('rail_out', [(1.35, 2.3), (1.6, 2.3), (1.6, -3.4), (1.35, -3.4)], 1.8, 2.4, 'dark', 0.0)
        part('ridge', [(0.75, -5.4), (1.1, -5.4), (1.0, -10.2), (0.85, -10.2)], 4.2, 4.5, 'dark', 0.0)
        part('sternseam', [(2.6, -4.4), (2.8, -4.4), (2.9, -7.0), (2.3, -10.8), (2.1, -10.8), (2.7, -7.0)], 3.6, 3.7, 'dark', 0.0)
        cyl(f'lamp_{n}', (s * 2.35, -11.1, 3.7), 0.2, 0.2, M['nozzle'], axis='Z', verts=14, bevel=0.0)
        # engine arm, pod with its rail, hoses
        part('arm', [(3.4, -3.9), (5.1, -3.9), (5.1, -5.6), (4.7, -6.0), (4.6, -6.6), (3.4, -6.6)], 1.0, 3.0, 'dark')
        part('armplate', [(3.7, -4.1), (4.7, -4.1), (4.7, -5.3), (3.7, -5.3)], 3.0, 3.1, 'hull', 0.0)
        part('hoses', [(4.2, -6.5), (5.0, -6.5), (5.0, -8.4), (4.4, -8.6), (4.2, -7.6)], 1.0, 2.2, 'nozzle', 0.0)
        part('pod', [(5.0, -3.8), (5.3, -4.1), (6.9, -4.3), (7.05, -5.0), (7.0, -8.0), (6.7, -8.3), (4.9, -8.1), (4.9, -5.4)], 0.6, 3.6, 'hull', 0.06)
        part('podrail', [(5.1, -5.6), (5.55, -5.6), (5.55, -8.0), (5.1, -8.0)], 3.6, 3.8, 'nozzle', 0.0)
        part('podseam', [(6.0, -4.3), (6.15, -4.3), (6.15, -8.0), (6.0, -8.0)], 3.6, 3.7, 'dark', 0.0)
        part('podexhaust', [(5.4, -8.1), (6.7, -8.2), (6.5, -8.65), (5.6, -8.65)], 1.0, 2.8, 'nozzle', 0.0)
    sides(side)


def misc_prospector(M):
    """MISC Prospector, 24 m, miner. Mining head on the nose, two pairs of eight-sided ore pods beside the open truss."""
    _prospector_family(M)
    prism('noseframe', mirror_x([(0, 11.4), (1.0, 11.4), (1.9, 11.1), (2.1, 10.5), (2.3, 8.5), (2.65, 5.6), (0, 5.6)]), 1.0, 2.4, M['dark'], bevel=0.0)
    prism('mininghead', mirror_x([(0, 11.8), (0.35, 12.0), (0.45, 11.6), (0.3, 11.2), (0, 11.2)]), 1.6, 3.0, M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.0):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('fin', [(3.1, 5.0), (3.3, 5.3), (3.3, 6.2), (4.35, 5.2), (4.2, 4.6), (3.7, 4.1), (3.1, 4.0)], 1.0, 2.2, 'hull')
        for i, y in enumerate((1.33, -1.36)):
            oct_ = lambda r: [(3.5 + r * math.cos(math.radians(22.5 + 45 * k)), y + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
            part(f'pod{i}', oct_(1.47), 0.8, 2.6, 'hull')
            part(f'podlink{i}', [(1.9, y + 1.1), (2.6, y + 0.8), (2.6, y - 0.8), (1.9, y - 1.1)], 0.6, 1.6, 'nozzle')
            part(f'podring{i}', oct_(0.95), 2.6, 2.9, 'dark')
            part(f'podarm{i}', [(1.6, y + 0.35), (3.6, y + 0.2), (3.6, y - 0.2), (1.6, y - 0.35)], 2.9, 3.3, 'nozzle')
    sides(side)
    return {'length': 24.0, 'span': 14.1}


def misc_fortune(M):
    """MISC Fortune, light salvager (labelled 26 m, but drawn 24 m long on the chart). Prospector shape without ore pods,
    broader nose frame with two small scanner bars and a scraper pod on each side of the cab."""
    _prospector_family(M, fortune=True)
    prism('noseframe', mirror_x([(0, 11.7), (1.0, 11.5), (1.75, 11.0), (2.1, 9.5), (2.4, 7.5), (2.75, 5.6), (0, 5.6)]), 1.0, 2.4, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.0):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('scanner', [(1.1, 11.6), (1.4, 11.9), (2.5, 11.95), (2.5, 11.65), (1.6, 11.55), (1.3, 11.2)], 1.6, 2.6, 'nozzle')
        part('podlink', [(3.0, 5.3), (3.7, 5.3), (3.7, 4.2), (3.0, 4.2)], 1.0, 2.0, 'nozzle')
        part('scraper', [(3.5, 5.8), (3.6, 6.3), (4.7, 6.0), (4.95, 4.2), (4.9, 3.6), (4.3, 3.4), (3.6, 3.9), (3.5, 4.4)], 0.8, 2.8, 'hull', 0.05)
        part('scrapertip', [(3.55, 6.0), (3.6, 6.3), (4.7, 6.0), (4.75, 5.7)], 2.8, 3.0, 'nozzle')
        part('scraperseam', [(4.0, 5.8), (4.15, 5.8), (4.35, 3.6), (4.2, 3.6)], 2.8, 2.9, 'dark')
    sides(side)
    return {'length': 24.0, 'span': 14.3}


def misc_hull_a(M):
    """MISC Hull A, 17 m, folded for flight without cargo. Drop-shaped cab, hexagonal middle with the cargo arms on the
    back, square stern block on a narrow joint."""
    prism('mid', mirror_x([(0, 2.8), (1.8, 2.8), (3.2, 0.6), (3.35, 0.2), (3.35, -2.0), (3.0, -2.6), (1.8, -3.1), (0, -3.2)]), 0.4, 2.4, M['hull'], bevel=0.05)
    prism('cab', mirror_x([(0, 8.5), (0.6, 8.2), (1.0, 7.5), (1.25, 6.5), (1.5, 4.6), (1.65, 2.8), (0.6, 2.4), (0, 2.4)]), 0.6, 3.0, M['hull'], bevel=0.05)
    prism('noseglass', mirror_x([(0, 8.4), (0.55, 8.1), (0.95, 7.5), (1.15, 6.7), (0.95, 6.7), (0.7, 7.4), (0, 7.75)]), 3.0, 3.2, M['glass'], bevel=0.0)
    prism('roof', mirror_x([(0, 7.4), (0.45, 7.15), (0.7, 6.4), (0.75, 4.9), (0.6, 3.6), (0.45, 3.15), (0, 3.15)]), 3.0, 3.4, M['dark'], bevel=0.0)
    prism('roofhatch', mirror_x([(0, 6.0), (0.35, 5.8), (0.4, 4.8), (0, 4.8)]), 3.4, 3.6, M['nozzle'], bevel=0.0)
    # cargo arms and spine slot, engine hood
    box('slot', (0, 0.95, 2.6), (0.95, 3.4, 0.4), M['nozzle'], bevel=0.0)
    box('slotrail', (0, 0.95, 2.9), (0.16, 3.4, 0.2), M['hull'], bevel=0.0)
    prism('hood', mirror_x([(0, -0.8), (1.1, -0.8), (1.25, -0.9), (1.4, -2.6), (1.0, -3.0), (0, -3.05)]), 2.4, 3.4, M['hull'], bevel=0.0)
    box('hoodvent', (0, -1.85, 3.45), (1.3, 1.1, 0.1), M['nozzle'], bevel=0.0)
    box('hoodlight', (0, -1.0, 3.45), (0.9, 0.3, 0.1), M['dark'], bevel=0.0)
    # joint and stern block
    prism('joint', mirror_x([(0, -2.9), (1.8, -3.0), (1.5, -3.6), (1.1, -3.8), (0.9, -3.85), (0.9, -4.3), (0, -4.3)]), 0.6, 1.8, M['nozzle'], bevel=0.0)
    prism('stern', mirror_x([(0, -4.0), (1.5, -4.0), (1.85, -5.0), (1.92, -6.5), (1.8, -7.2), (1.3, -8.3), (1.15, -8.5), (0, -8.5)]), 0.4, 2.2, M['dark'], bevel=0.05)
    prism('sterntop', mirror_x([(0, -4.05), (1.4, -4.05), (1.35, -6.0), (1.25, -8.2), (0, -8.2)]), 2.2, 2.8, M['hull'], bevel=0.0)
    prism('sternpanel', mirror_x([(0, -4.4), (0.95, -4.4), (0.95, -5.4), (0.8, -5.6), (0, -5.6)]), 2.8, 3.0, M['hull'], bevel=0.0)
    prism('sternhatch', mirror_x([(0, -5.6), (0.32, -5.6), (0.32, -7.45), (0, -7.45)]), 2.8, 2.95, M['dark'], bevel=0.0)
    box('sternseam', (0, -7.5, 2.85), (2.5, 0.08, 0.1), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.0):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('cheekfin', [(1.2, 6.55), (1.9, 6.5), (2.0, 5.8), (1.9, 4.8), (1.75, 4.0), (1.4, 4.4)], 0.6, 1.8, 'hull')
        part('cheekport', [(1.35, 6.35), (1.9, 6.35), (1.9, 5.9), (1.35, 5.9)], 1.8, 2.0, 'nozzle')
        part('window', [(1.05, 5.7), (1.2, 5.7), (1.25, 5.2), (1.1, 5.2)], 3.0, 3.1, 'glass')
        part('drum', [(1.5, 4.0), (2.1, 3.9), (2.15, 3.2), (2.1, 2.5), (1.9, 2.2), (1.4, 2.4)], 0.6, 2.2, 'dark')
        part('cargoarm', [(0.55, 3.1), (1.5, 3.1), (1.45, 0.4), (1.25, -0.2), (1.1, -0.8), (0.55, -0.8)], 2.4, 3.2, 'dark')
        part('armseam', [(0.55, 1.95), (1.48, 1.95), (1.48, 1.8), (0.55, 1.8)], 3.2, 3.3, 'nozzle')
        part('gearbay', [(0.7, 3.7), (1.45, 3.7), (1.5, 3.1), (0.6, 3.1)], 3.0, 3.1, 'nozzle')
        # wing: dark rim, raised duct beside the hood
        part('rim_f', [(1.7, 2.75), (1.95, 2.6), (3.2, 0.6), (3.0, 0.45), (1.75, 2.35)], 2.4, 2.5, 'dark')
        part('rim_s', [(3.12, 0.2), (3.35, 0.2), (3.35, -2.0), (3.12, -1.9)], 2.4, 2.5, 'dark')
        part('rim_r', [(3.3, -2.05), (3.0, -2.6), (1.8, -3.1), (1.4, -3.0), (1.5, -2.6), (2.9, -2.2)], 2.4, 2.6, 'dark')
        part('duct', [(1.9, 0.5), (2.1, 0.6), (2.1, -1.8), (1.7, -2.3), (1.45, -2.4), (1.3, -0.7)], 2.4, 3.0, 'hull')
    sides(side)
    return {'length': 17.0, 'span': 6.8}


def misc_reliant(M):
    """MISC Reliant Kore, 14.5 m long and 27 m wide. Round glass dome in front of a long tail body, one wide wing with
    pivots and round engines close to the body, a small gun on each wing tip."""
    prism('dome', mirror_x([(0, 5.85), (0.6, 5.78), (1.2, 5.45), (1.8, 4.85), (2.2, 4.1), (2.2, 3.7), (1.6, 2.9), (1.2, 2.4), (0, 2.4)]), 1.0, 3.2, M['glass'], bevel=0.05)
    prism('domeseat', mirror_x([(0, 5.4), (0.9, 5.1), (1.2, 4.0), (0.85, 3.6), (0, 3.6)]), 3.2, 3.4, M['dark'], bevel=0.0)
    prism('neck', mirror_x([(0, 3.7), (0.85, 3.6), (1.3, 2.9), (1.35, 1.3), (1.0, 1.0), (0.9, 0.0), (0, 0.0)]), 1.4, 3.8, M['hull'], bevel=0.05)
    box('neckseam', (0, 2.95, 3.85), (2.2, 0.12, 0.1), M['dark'], bevel=0.0)
    box('neckhatch', (0, 2.1, 3.85), (0.8, 1.1, 0.1), M['dark'], bevel=0.0)
    prism('tail', mirror_x([(0, 1.05), (2.15, 1.05), (2.3, 0.6), (2.35, -4.3), (1.55, -6.9), (1.3, -7.2), (0, -7.2)]), 0.8, 3.0, M['hull'], bevel=0.06)
    prism('tongue', mirror_x([(0, 0.0), (0.72, 0.0), (0.55, -1.2), (0.25, -1.8), (0, -1.95)]), 3.0, 3.5, M['dark'], bevel=0.0)
    box('tailseam', (0, -4.35, 3.05), (4.4, 0.1, 0.1), M['dark'], bevel=0.0)
    # one long antenna on the right wing
    box('antenna', (3.05, 5.7, 1.6), (0.13, 3.2, 0.2), M['nozzle'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m, bevel=0.04):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=bevel)
        part('tailline', [(0.85, 0.2), (0.95, 0.2), (1.0, -4.4), (0.75, -6.9), (0.65, -6.9), (0.9, -4.4)], 3.0, 3.1, 'dark', 0.0)
        part('tailhatch_a', [(1.35, 0.0), (2.2, 0.0), (2.2, -0.45), (1.35, -0.45)], 3.0, 3.1, 'dark', 0.0)
        part('tailhatch_b', [(1.35, -3.15), (2.25, -3.15), (2.25, -3.6), (1.35, -3.6)], 3.0, 3.1, 'dark', 0.0)
        part('tailvent', [(2.25, -0.9), (2.6, -1.2), (2.6, -2.6), (2.3, -2.8)], 0.8, 1.8, 'nozzle', 0.0)
        # inner wing, white strut, pivot
        part('wingroot', [(1.7, 3.0), (2.3, 3.9), (2.8, 4.35), (4.6, 4.1), (4.6, 3.2), (3.9, 1.9), (3.7, 1.0), (1.4, 1.0), (1.2, 2.1)], 0.6, 2.0, 'hull')
        part('rootbase', [(1.1, 3.2), (5.3, 3.8), (5.3, -0.4), (2.3, -0.4), (2.2, 1.0), (1.1, 1.0)], 0.2, 0.6, 'nozzle', 0.0)
        part('rootedge', [(2.3, 3.75), (2.8, 4.3), (4.5, 4.05), (4.5, 3.4)], 2.0, 2.2, 'dark', 0.0)
        part('strut', [(1.4, 2.15), (3.6, 1.55), (3.5, 1.1), (1.4, 1.55)], 2.0, 2.5, 'dark', 0.0)
        part('pivot', [(4.4, 3.3), (5.0, 3.1), (4.2, 1.8), (4.1, 1.0), (3.6, 1.0), (3.7, 1.9)], 2.0, 2.8, 'nozzle', 0.0)
        # engine beside the body
        cyl(f'engine_{n}', (s * 3.75, -0.1, 1.6), 1.2, 2.0, M['hull'], axis='Z', verts=28, bevel=0.0)
        part('enginetail', [(2.75, -0.9), (4.7, -0.9), (4.5, -1.9), (2.85, -1.9)], 0.6, 2.8, 'dark', 0.0)
        part('enginelink', [(2.2, 0.6), (3.0, 0.6), (3.0, -0.9), (2.2, -0.9)], 0.6, 1.6, 'nozzle', 0.0)
        # outer wing with dark leading edge, stripe, disc, capsule and flap
        part('wing', [(4.55, 4.6), (6.0, 4.4), (9.0, 3.9), (12.1, 3.3), (12.4, 2.4), (12.7, 1.5), (9.5, -0.1), (6.0, -2.0), (4.95, -2.6), (4.9, 0.4), (4.0, 1.0), (4.0, 1.7), (4.9, 3.2), (4.55, 3.4)], 0.8, 2.2, 'hull')
        part('wingedge', [(4.55, 4.6), (6.0, 4.4), (9.0, 3.9), (12.1, 3.3), (12.1, 3.05), (9.0, 3.6), (6.0, 4.0), (4.55, 4.05)], 2.2, 2.4, 'dark', 0.0)
        part('stripe', [(9.45, 3.45), (9.95, 3.38), (9.95, 0.15), (9.45, -0.1)], 2.2, 2.4, 'dark', 0.0)
        cyl(f'disc_{n}', (s * 11.05, 2.2, 2.3), 0.72, 0.3, M['dark'], axis='Z', verts=28, bevel=0.0)
        part('capsule', [(5.3, 2.8), (5.6, 3.05), (5.95, 2.8), (5.95, 1.6), (5.6, 1.35), (5.3, 1.6)], 2.2, 2.6, 'hull', 0.0)
        part('wingseam', [(6.1, 3.9), (6.22, 3.9), (6.22, 0.35), (6.1, 0.35)], 2.2, 2.3, 'dark', 0.0)
        part('flap', [(5.0, 0.7), (6.9, 0.0), (7.3, -0.6), (7.2, -1.3), (6.0, -1.9), (5.0, -1.9)], 2.2, 2.5, 'dark', 0.0)
        # rear rods and wing tip gun
        part('rod_out', [(4.85, -2.2), (5.05, -2.2), (5.05, -4.9), (4.85, -4.9)], 1.0, 1.6, 'nozzle', 0.0)
        part('rod_in', [(2.55, -2.0), (2.72, -2.0), (2.85, -3.95), (2.72, -3.95)], 1.0, 1.6, 'nozzle', 0.0)
        part('tipgun', [(12.0, 3.2), (12.75, 3.2), (13.0, 3.5), (13.15, 4.4), (13.3, 4.4), (13.35, 3.4), (13.7, 3.0), (13.7, 2.6), (13.4, 2.1), (12.7, 1.6), (12.2, 1.6)], 1.0, 2.6, 'nozzle', 0.0)
        cyl(f'tipball_{n}', (s * 13.2, 2.8, 2.7), 0.38, 0.3, M['hull'], axis='Z', verts=18, bevel=0.0)
    sides(side)
    return {'length': 14.5, 'span': 27.4}


def _raptor(M):
    """Common front of the MISC Raptor and Pelican, 4.3 m, small wheeled carriers: flat cab with side boxes."""
    prism('cab', mirror_x([(0, 1.72), (0.72, 1.72), (0.78, 1.5), (0.78, 0.4), (0, 0.4)]), 0.5, 1.4, M['hull'], bevel=0.02)
    prism('windscreen', mirror_x([(0, 1.6), (0.66, 1.6), (0.7, 1.2), (0, 1.2)]), 1.4, 1.45, M['glass'], bevel=0.0)
    prism('roof', mirror_x([(0, 1.0), (0.55, 1.0), (0.55, 0.6), (0, 0.6)]), 1.4, 1.6, M['dark'], bevel=0.0)


def misc_raptor(M):
    """MISC Raptor, 4.3 m, small wheeled carrier with a closed container."""
    _raptor(M)
    prism('container', mirror_x([(0, 0.5), (0.84, 0.5), (0.96, 0.38), (0.96, -1.88), (0, -1.88)]), 0.4, 1.9, M['hull'], bevel=0.02)
    box('contseam', (0, 0.3, 1.92), (1.2, 0.05, 0.04), M['dark'], bevel=0.0)
    prism('contpanel', mirror_x([(0, 0.1), (0.68, 0.1), (0.68, -1.45), (0, -1.45)]), 1.9, 1.95, M['hull'], bevel=0.0)
    box('contstripe', (0, -1.7, 1.93), (1.6, 0.12, 0.05), M['dark'], bevel=0.0)
    prism('bumper', mirror_x([(0, -1.86), (0.96, -1.86), (0.94, -2.08), (0.6, -2.12), (0.55, -2.18), (0, -2.18)]), 0.4, 0.9, M['dark'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=0.0)
        part('wheel', [(0.2, 2.0), (0.3, 2.14), (0.72, 2.14), (0.84, 2.0), (0.84, 1.6), (0.2, 1.6)], 0.0, 0.7, 'nozzle')
        part('wheelhub', [(0.34, 1.95), (0.7, 1.95), (0.7, 1.75), (0.34, 1.75)], 0.7, 0.8, 'dark')
        part('sidebox', [(0.7, 1.65), (0.92, 1.62), (0.97, 1.4), (0.97, 0.4), (0.7, 0.4)], 0.2, 0.9, 'dark')
    sides(side)
    return {'length': 4.32, 'span': 2.0}


def misc_raptor_cargo(M):
    """MISC Pelican (class name MISC_Raptor_Cargo), 4.3 m, the Raptor with an open flat bed."""
    prism('cab', mirror_x([(0, 2.15), (0.72, 2.12), (0.8, 1.9), (0.8, 0.75), (0, 0.75)]), 0.5, 1.4, M['hull'], bevel=0.02)
    prism('windscreen', mirror_x([(0, 1.95), (0.68, 1.95), (0.72, 1.3), (0, 1.3)]), 1.4, 1.45, M['glass'], bevel=0.0)
    prism('roof', mirror_x([(0, 1.15), (0.62, 1.15), (0.62, 0.82), (0, 0.82)]), 1.4, 1.6, M['dark'], bevel=0.0)
    prism('seat', mirror_x([(0, 0.76), (0.72, 0.76), (0.72, 0.4), (0, 0.4)]), 0.4, 1.1, M['nozzle'], bevel=0.0)
    box('seatbar', (0, 0.62, 1.15), (0.66, 0.16, 0.1), M['hull'], bevel=0.0)
    prism('bed', mirror_x([(0, 0.44), (0.7, 0.44), (0.7, -2.18), (0, -2.18)]), 0.4, 1.0, M['hull'], bevel=0.0)
    prism('bedfloor', mirror_x([(0, 0.3), (0.58, 0.3), (0.58, -2.16), (0, -2.16)]), 1.0, 1.05, M['dark'], bevel=0.0)
    prism('bedrail', mirror_x([(0, 0.12), (0.13, 0.08), (0.13, -2.16), (0, -2.16)]), 1.05, 1.1, M['hull'], bevel=0.0)

    def side(s, n):
        def part(name, outline, z0, z1, m):
            plate(f'{name}_{n}', [(s * x, y) for x, y in outline], z0, z1, M[m], bevel=0.0)
        part('sidebox', [(0.68, 2.0), (1.0, 2.0), (1.04, 1.2), (1.1, 1.18), (1.1, -1.8), (1.0, -1.92), (0.68, -1.92)], 0.2, 0.9, 'dark')
        part('sidelid', [(0.8, 0.0), (1.0, 0.0), (1.0, -1.6), (0.8, -1.6)], 0.9, 0.95, 'hull')
        part('lamp', [(0.3, 2.13), (0.5, 2.13), (0.48, 2.19), (0.32, 2.19)], 0.6, 1.0, 'nozzle')
    sides(side)
    return {'length': 4.32, 'span': 2.16}


SHIPS = {
    'RSI_Constellation_Mk5_Centaurus': rsi_constellation_mk5_centaurus,
    'RSI_Polaris': rsi_polaris,
    'RSI_Galaxy': rsi_galaxy,
    'RSI_Perseus': rsi_perseus,
    'RSI_Hermes': rsi_hermes,
    'RSI_Apollo_Medivac': rsi_apollo_medivac,
    'RSI_Constellation_Andromeda': rsi_constellation_andromeda,
    'RSI_Zeus_CL': rsi_zeus_mk2_cl,
    'RSI_Meteor': rsi_meteor,
    'RSI_Mantis': rsi_mantis,
    'RSI_Scorpius': rsi_scorpius,
    'RSI_Aurora_CL': rsi_aurora_mk1_cl,
    'RSI_Aurora_Mk2': rsi_aurora_mk2,
    'RSI_Salvation': rsi_salvation,
    'RSI_Ursa_Rover': rsi_ursa_rover,
    'RSI_Skylark': rsi_skylark,
    'ANVL_Hornet_F7C_Mk2': anvl_hornet_f7c_mk2,
    'ANVL_Hornet_F7A_Mk2': anvl_hornet_f7c_mk2,
    'ANVL_Hornet_F7CM': anvl_hornet_f7cm,
    'ANVL_Hurricane': anvl_hurricane,
    'ANVL_Gladiator': anvl_gladiator,
    'ANVL_Hawk': anvl_hawk,
    'ANVL_Lightning_F8C': anvl_f8c_lightning,
    'ANVL_Terrapin': anvl_terrapin,
    'ANVL_Arrow': anvl_arrow,
    'ANVL_Pisces': anvl_c8_pisces,
    'ANVL_Asgard': anvl_asgard,
    'ANVL_Valkyrie': anvl_valkyrie,
    'ANVL_Legionnaire': anvl_legionnaire,
    'ANVL_Paladin': anvl_paladin,
    'ANVL_Crucible': anvl_crucible,
    'ANVL_Carrack': anvl_carrack,
    'ANVL_Liberator': anvl_liberator,
    'DRAK_Cutlass': drak_cutlass_black,
    'DRAK_Ironclad': drak_ironclad,
    'DRAK_Caterpillar': drak_caterpillar,
    'DRAK_Corsair': drak_corsair,
    'DRAK_Clipper': drak_clipper,
    'DRAK_Vulture': drak_vulture,
    'DRAK_Herald': drak_herald,
    'DRAK_Pitbull': drak_pitbull,
    'DRAK_Golem': drak_golem,
    'DRAK_Buccaneer': drak_buccaneer,
    'DRAK_Marauder': drak_marauder,
    'DRAK_Dragonfly': drak_dragonfly,
    'DRAK_Mule': drak_mule,
    'DRAK_Cutter': drak_cutter,
    'DRAK_Kraken': drak_kraken,
    'GLSN_Shiv': glsn_shiv,
    'GLSN_Basher': glsn_basher,
    'ORIG_M80': orig_m80,
    'ORIG_890Jump': orig_890jump,
    'ORIG_600i': orig_600i,
    'ORIG_400i': orig_400i,
    'ORIG_300i': orig_300i,
    'ORIG_100i': orig_100i,
    'ORIG_85X': orig_85x,
    'ORIG_M60': orig_m60,
    'ORIG_M50': orig_m50,
    'ORIG_X1': orig_x1,
    'AEGS_Hammerhead': aegs_hammerhead,
    'AEGS_Gladius': aegs_gladius,
    'AEGS_Sabre': aegs_sabre,
    'AEGS_Avenger': aegs_avenger,
    'AEGS_Eclipse': aegs_eclipse,
    'AEGS_Vanguard': aegs_vanguard,
    'AEGS_Redeemer': aegs_redeemer,
    'AEGS_Retaliator': aegs_retaliator,
    'AEGS_Tiburon': aegs_tiburon,
    'AEGS_Reclaimer': aegs_reclaimer,
    'AEGS_Idris': aegs_idris,
    'ARGO_MPUV': argo_mpuv,
    'ARGO_ATLS': argo_atls,
    'ARGO_SRV': argo_srv,
    'ARGO_RAFT': argo_raft,
    'ARGO_MOLE': argo_mole,
    'ARGO_MOTH': argo_moth,
    'CRUS_Starlifter': crus_starlifter,
    'CRUS_Star_Runner': crus_star_runner,
    'CRUS_Spirit': crus_spirit,
    'CRUS_Spirit_A1': crus_spirit_a1,
    'CRUS_Starfighter_Ion': crus_starfighter_ion,
    'CRUS_Starfighter_Inferno': crus_starfighter_inferno,
    'CRUS_Intrepid': crus_intrepid,
    'MISC_Starlancer_MAX': misc_starlancer_max,
    'MISC_Starlancer_TAC': misc_starlancer_tac,
    'MISC_Starfarer': misc_starfarer,
    'MISC_Hull_C': misc_hull_c,
    'MISC_Hull_B': misc_hull_b,
    'MISC_Freelancer': misc_freelancer,
    'MISC_Starlite': misc_starlite,
    'MISC_Prospector': misc_prospector,
    'MISC_Fortune': misc_fortune,
    'MISC_Hull_A': misc_hull_a,
    'MISC_Reliant': misc_reliant,
    'MISC_Raptor': misc_raptor,
    'MISC_Raptor_Cargo': misc_raptor_cargo,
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


def _plain_mat(name, kind):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if kind == 'holdout':
        sh = nt.nodes.new('ShaderNodeHoldout')
        nt.links.new(sh.outputs[0], out.inputs['Surface'])
    else:
        sh = nt.nodes.new('ShaderNodeEmission')
        sh.inputs['Color'].default_value = (1, 1, 1, 1)
        nt.links.new(sh.outputs[0], out.inputs['Surface'])
    return m


def flat_masks(sc, cam, ship_id, res=512):
    """Look C (Martin, 2026-12-21): flat shape with an outline and the model's edges as thin lines.
    Renders two white masks on transparent ground that the app colours with the theme:
    -fill (the shape) and -lines (every visible edge). The thicker outer outline is cut from the fill mask
    (fill minus an eroded copy), which is more reliable than Freestyle's external contour on separate parts."""
    for o in sc.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'BEVEL':
                md.show_render = False      # sharp edges give one clean line each
    vl = sc.view_layers[0]
    sc.cycles.samples = 8
    sc.cycles.use_denoising = False
    vl.material_override = _plain_mat('flat_white', 'emission')
    sc.render.use_freestyle = False
    render(sc, cam, os.path.join(OUT, f'{ship_id}-fill.png'), (res, res))
    vl.material_override = _plain_mat('flat_hold', 'holdout')
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(150)
    ls = fs.linesets[0]
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    st = ls.linestyle or bpy.data.linestyles.new('flat')
    ls.linestyle = st
    st.color = (1, 1, 1)
    st.caps = 'ROUND'
    for e in ('silhouette', 'border', 'crease', 'ridge_valley', 'suggestive_contour', 'material_boundary',
              'contour', 'external_contour', 'edge_mark'):
        setattr(ls, f'select_{e}', e in ('silhouette', 'border', 'crease', 'external_contour'))
        setattr(ls, f'exclude_{e}', False)
    st.thickness = res / 210
    render(sc, cam, os.path.join(OUT, f'{ship_id}-lines.png'), (res, res))


def build(ship_id):
    sc = setup_scene()
    dims = SHIPS[ship_id](materials())
    size = max(dims['length'], dims['span']) * 1.04
    top = camera(sc, 'top', (0, 0, 120), (0, 0, 0), ortho=size)
    top.rotation_euler = (0, 0, 0)  # straight down, nose (+Y) up in the image
    if os.environ.get('SHIP_SHADED_TOP', '1') == '1':
        render(sc, top, os.path.join(OUT, f'{ship_id}-top.png'), (1024, 1024))
    d = dims['length'] * 1.25
    persp = camera(sc, 'persp', (-d * 0.75, d * 0.85, d * 0.55), (0, -2, 0), lens=55)
    render(sc, persp, os.path.join(OUT, f'{ship_id}-persp.png'), (1280, 800))
    if os.environ.get('SHIP_SAVE_BLEND') == '1':
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'{ship_id}.blend'))
    flat_masks(sc, top, ship_id)


for sid in (WANTED or list(SHIPS)):
    build(sid)
