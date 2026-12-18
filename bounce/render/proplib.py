"""Prop library (Blender side): chunky, bevelled, Roblox-style props built from code. Sizes and hand grips:
core/propinfo.py. Every builder makes its parts around a root empty: base at z = 0, front facing +y, 1 unit = 1 stud.

    root = build("cookie_jar")            # -> empty with the parts parented to it
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

import sets as S

_MATS = {}


def _m(color, rough=0.5, emit=0.0, spec=0.35):
    key = (color, rough, emit, spec)
    if key not in _MATS:
        _MATS[key] = S.mat("prop_%s" % color.strip("#"), color, rough, emit, spec)
    return _MATS[key]


def _ext_path(rel):
    """Locate an external CC0 model under assets_ext/ or bounce/clips/*/assets_ext/."""
    roots = [os.path.join(S.ROOT, "assets_ext")]
    clips_dir = os.path.join(S.ROOT, "bounce", "clips")
    if os.path.isdir(clips_dir):
        for clip in sorted(os.listdir(clips_dir)):
            d = os.path.join(clips_dir, clip, "assets_ext")
            if os.path.isdir(d):
                roots.append(d)
    for base in roots:
        p = os.path.join(base, rel)
        if os.path.exists(p):
            return p
    return None


def _import_gltf(k, candidates, target_size, rot=(0, 0, 0), bias=(1.0, 1.0, 1.0)):
    """Import first valid GLB/GLTF from candidates, normalize to target_size at z=0 centered in XY, parent to k.root."""
    for rel in candidates:
        path = _ext_path(rel)
        if not path:
            continue
        before_objs = set(bpy.data.objects)
        before_imgs = set(bpy.data.images)
        try:
            bpy.ops.import_scene.gltf(filepath=path)
        except Exception:
            continue
        new_objs = [o for o in bpy.data.objects if o not in before_objs]
        new_imgs = [img for img in bpy.data.images if img not in before_imgs]
        meshes = [o for o in new_objs if o.type == "MESH"]
        # Skip models with missing external image textures (e.g. unbundled colormap.png)
        if not meshes or any(img.size[0] == 0 and img.packed_file is None for img in new_imgs):
            for o in new_objs:
                bpy.data.objects.remove(o, do_unlink=True)
            continue
        roots = [o for o in new_objs if o.parent not in new_objs]
        wrap = bpy.data.objects.new(k.name + "_gltf", None)
        bpy.context.scene.collection.objects.link(wrap)
        wrap.rotation_euler = tuple(math.radians(a) for a in rot)
        for r in roots:
            r.parent = wrap
        bpy.context.view_layer.update()
        pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        sz = hi - lo
        s = min(target_size[i] / max(1e-6, sz[i]) for i in range(3))
        sx, sy, sz_ = s * bias[0], s * bias[1], s * bias[2]
        wrap.scale = (sx, sy, sz_)
        wrap.location = (
            -((lo.x + hi.x) / 2.0) * sx,
            -((lo.y + hi.y) / 2.0) * sy,
            -lo.z * sz_,
        )
        wrap.parent = k.root
        for m in meshes:
            m.visible_shadow = True
        return True
    return False


class Kit:
    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.name = name

    def _ob(self, bm, color, loc, rot, rough, emit, bevel, smooth, spec=0.35):
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        me.materials.append(_m(color, rough, emit, spec))
        ob = bpy.data.objects.new(self.name + "_part", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        ob.location = loc
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
        if bevel:
            md = ob.modifiers.new("bevel", "BEVEL")
            md.width = bevel
            md.segments = 2
            md.limit_method = "ANGLE"
        return ob

    def box(self, size, loc, color, rot=(0, 0, 0), rough=0.5, emit=0.0, bevel=0.05, spec=0.35):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, min(size) * 0.3), False, spec)

    def cyl(self, r, h, loc, color, rot=(0, 0, 0), r2=None, sides=24, rough=0.5, emit=0.0, bevel=0.03, spec=0.35):
        """Cylinder / frustum centred on loc (axis = local z before rot)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, h * 0.3, r * 0.3), True, spec)

    def torus(self, R, r, loc, color, rot=(0, 0, 0), seg=28, ring=10, rough=0.6, emit=0.0, spec=0.35):
        bm = bmesh.new()
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            row = []
            for j in range(ring):
                b = 2 * math.pi * j / ring
                x = (R + r * math.cos(b)) * math.cos(a)
                y = (R + r * math.cos(b)) * math.sin(a)
                z = r * math.sin(b)
                row.append(bm.verts.new((x, y, z)))
            rows.append(row)
        for i in range(seg):
            for j in range(ring):
                a, b = rows[i][j], rows[(i + 1) % seg][j]
                c, d = rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]
                bm.faces.new((a, b, c, d))
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, True, spec)

    def sphere(self, r, loc, color, scale=(1, 1, 1), rough=0.5, emit=0.0, spec=0.35):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        return self._ob(bm, color, loc, (0, 0, 0), rough, emit, 0.0, True, spec)


# ------------------------------------------------------------------ hand props

def controller(k):
    k.box((1.1, 0.55, 0.32), (0, 0, 0.16), "#2b2f3a", bevel=0.12)
    for sx in (-1, 1):
        k.box((0.36, 0.5, 0.36), (sx * 0.52, -0.15, 0.16), "#2b2f3a", rot=(0, 0, sx * 18), bevel=0.14)
    k.cyl(0.11, 0.12, (-0.28, 0.08, 0.36), "#111318")                           # sticks
    k.cyl(0.11, 0.12, (0.12, -0.1, 0.36), "#111318")
    for (x, y, c) in ((0.38, 0.14, "#ef4444"), (0.48, 0.04, "#3b82f6"), (0.28, 0.04, "#22c55e"), (0.38, -0.06, "#facc15")):
        k.cyl(0.05, 0.06, (x, y, 0.34), c, bevel=0.01)
    k.box((0.3, 0.12, 0.04), (0, 0.12, 0.33), "#60a5fa", emit=0.8, bevel=0.01)  # light bar


def mug(k):
    if _import_gltf(k, ["public/props/kenney_food/cup-coffee.glb"], (0.9, 0.7, 0.9), bias=(1.0, 1.0, 1.45)):
        return
    k.cyl(0.32, 0.8, (0, 0, 0.4), "#f8fafc", sides=24)
    k.cyl(0.27, 0.05, (0, 0, 0.78), "#5b3a1e", bevel=0.0)                       # coffee
    k.torus(0.2, 0.06, (0.36, 0, 0.42), "#f8fafc", rot=(90, 0, 0))
    k.cyl(0.325, 0.12, (0, 0, 0.5), "#ef4444", bevel=0.01)                      # stripe


def knife(k):
    if _import_gltf(k, ["public/props/kenney_food/cooking-knife.glb"], (0.25, 2.0, 0.12), rot=(0, 0, -90)):
        return
    k.box((0.16, 0.8, 0.12), (0, -0.55, 0.06), "#3a2416", bevel=0.05)            # handle
    k.box((0.2, 0.08, 0.16), (0, -0.13, 0.06), "#9ca3af", bevel=0.02)            # bolster
    k.box((0.22, 1.05, 0.03), (0, 0.45, 0.06), "#e5e7eb", rough=0.2, bevel=0.01)  # blade
    k.box((0.12, 0.25, 0.03), (0.04, 0.95, 0.06), "#e5e7eb", rot=(0, 0, 20), rough=0.2, bevel=0.01)


def soda(k):
    if _import_gltf(k, ["public/props/kenney_food/soda-can.glb"], (0.55, 0.55, 1.0)):
        return
    k.cyl(0.26, 0.95, (0, 0, 0.475), "#dc2626", sides=24, rough=0.3)
    k.cyl(0.2, 0.05, (0, 0, 0.97), "#d1d5db", rough=0.25)
    k.cyl(0.265, 0.25, (0, 0, 0.55), "#f8fafc", bevel=0.0)                       # label band


def toothbrush(k):
    k.box((0.12, 1.2, 0.1), (0, 0, 0.05), "#38bdf8", bevel=0.04)
    k.box((0.16, 0.32, 0.12), (0, 0.55, 0.15), "#f8fafc", bevel=0.03)            # bristles
    k.box((0.14, 0.2, 0.05), (0, 0.6, 0.24), "#7dd3fc", bevel=0.02)             # toothpaste


def ticket(k):
    k.box((1.0, 0.03, 0.5), (0, 0, 0.25), "#fbbf24", bevel=0.01)
    k.box((0.04, 0.035, 0.5), (0.3, 0, 0.25), "#b45309", bevel=0.0)
    k.box((0.5, 0.035, 0.12), (-0.15, 0, 0.32), "#7c2d12", bevel=0.0)


def remote(k):
    k.box((0.36, 1.2, 0.16), (0, 0, 0.08), "#1f2937", bevel=0.08)
    k.cyl(0.07, 0.04, (0, 0.42, 0.17), "#ef4444", bevel=0.01)
    for i in range(3):
        for j in range(2):
            k.box((0.08, 0.08, 0.03), (-0.07 + j * 0.14, 0.1 - i * 0.16, 0.17), "#9ca3af", bevel=0.01)


def remote_floor(k):
    remote(k)


def cookie(k):
    if _import_gltf(k, ["public/props/kenney_food/cookie.glb"], (0.6, 0.6, 0.15)):
        return
    k.cyl(0.28, 0.12, (0, 0, 0.06), "#c98a4b", sides=20, bevel=0.04)
    rng = random.Random(3)
    for _ in range(5):
        k.box((0.06, 0.06, 0.04), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.13), "#3b2314", bevel=0.01)


def pizza_slice(k):
    me = bmesh.new()
    v = [me.verts.new(p) for p in ((-0.5, 0.7, 0), (0.5, 0.7, 0), (0, -0.7, 0))]
    me.faces.new(v)
    ret = bmesh.ops.extrude_face_region(me, geom=me.faces[:])
    for vv in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        vv.co.z = 0.08
    k._ob(me, "#f59e0b", (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.02, False)
    k.box((1.0, 0.18, 0.14), (0, 0.66, 0.07), "#d97706", bevel=0.06)             # crust
    for (x, y) in ((-0.15, 0.3), (0.15, 0.25), (0.0, -0.05), (0.05, 0.45)):
        k.cyl(0.09, 0.03, (x, y, 0.1), "#b91c1c", bevel=0.0)                     # pepperoni


def homework(k):
    if _import_gltf(k, ["public/props/quaternius/Book1_Open.glb"], (1.3, 1.7, 0.24)):
        return
    k.box((1.3, 1.7, 0.08), (0, 0, 0.04), "#2563eb", bevel=0.03)                 # notebook cover
    k.box((1.2, 1.6, 0.04), (0.02, 0, 0.09), "#f8fafc", bevel=0.01)
    for i in range(6):
        k.box((1.0, 0.025, 0.005), (0.05, 0.6 - i * 0.22, 0.112), "#93c5fd", bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.3, -0.1, 0.16), "#facc15", rot=(0, 0, 30), bevel=0.02)  # pencil


def homework_desk(k):
    if _import_gltf(k, ["public/props/quaternius/Book1_Open.glb"], (2.2, 1.6, 0.35)):
        return
    for i, (dx, dy, r) in enumerate(((0, 0, 0), (0.25, 0.1, 12), (-0.3, -0.05, -9))):
        k.box((1.2, 1.55, 0.02), (dx, dy, 0.012 + i * 0.022), "#f8fafc", rot=(0, 0, r), bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.5, 0.2, 0.1), "#facc15", rot=(0, 0, 30), bevel=0.02)


# ------------------------------------------------------------------ table / floor props

def lamp(k):
    if _import_gltf(k, ["public/furniture/kenney_furniture/lampRoundFloor.glb"], (1.4, 1.4, 3.2)):
        k.sphere(0.18, (0, 0, 2.85), "#fff7d6", emit=2.0)
        return
    k.cyl(0.55, 0.15, (0, 0, 0.075), "#374151", bevel=0.05)
    k.cyl(0.08, 2.2, (0, 0, 1.25), "#9ca3af")
    k.cyl(0.65, 0.8, (0, 0, 2.7), "#fde68a", r2=0.38, rough=0.8, emit=0.6)
    k.sphere(0.2, (0, 0, 2.45), "#fff7d6", emit=2.0)


def lamp_broken(k):
    k.cyl(0.55, 0.15, (-0.6, 0.2, 0.075), "#374151", bevel=0.05)                  # base on its side
    k.cyl(0.08, 2.0, (0.2, -0.1, 0.12), "#9ca3af", rot=(0, 90, 25))               # pole lying down
    k.cyl(0.65, 0.8, (1.2, -0.4, 0.45), "#fde68a", r2=0.38, rot=(80, 0, 40), rough=0.8)   # shade tipped over
    rng = random.Random(7)
    for _ in range(6):                                                             # bulb glass shards
        s = rng.uniform(0.1, 0.22)
        k.box((s, s * 0.7, 0.03), (rng.uniform(-1.2, 1.4), rng.uniform(-1.0, 1.0), 0.02), "#e0f2fe",
              rot=(0, 0, rng.uniform(0, 90)), rough=0.15, bevel=0.0)


def mud(k):
    k.cyl(1.4, 0.04, (0, 0, 0.02), "#5b3a1e", sides=14, rough=0.9, bevel=0.0)
    k.cyl(0.8, 0.045, (1.2, 0.6, 0.022), "#4a2e17", sides=11, rough=0.9, bevel=0.0)
    for i in range(4):                                                              # muddy footprints leading off
        side = 0.35 if i % 2 else -0.35
        k.box((0.45, 0.75, 0.02), (1.6 + i * 0.75, -0.6 + side * 0.3, 0.012), "#5b3a1e", rot=(0, 0, -70), rough=0.9,
              bevel=0.0)


def cookie_jar(k):
    k.cyl(0.6, 1.2, (0, 0, 0.6), "#bfe3f5", rough=0.15, sides=28)                  # glass
    k.cyl(0.66, 0.2, (0, 0, 1.3), "#b45309", sides=28)                             # lid
    k.sphere(0.16, (0, 0, 1.48), "#92400e")
    k.box((0.7, 0.04, 0.35), (0, 0.6, 0.65), "#fef3c7", bevel=0.02)                # label
    k.box((0.5, 0.045, 0.08), (0, 0.61, 0.7), "#b45309", bevel=0.0)


def plates_broken(k):
    rng = random.Random(11)
    for _ in range(9):
        s = rng.uniform(0.3, 0.7)
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-1.1, 1.1)
        k.box((s, s * 0.6, 0.05), (x, y, 0.03), "#f8fafc", rot=(rng.uniform(-8, 8), 0, rng.uniform(0, 180)), rough=0.7,
              bevel=0.01)
        k.box((s * 0.9, 0.04, 0.055), (x, y + s * 0.25, 0.035), "#2563eb", rot=(0, 0, rng.uniform(0, 180)), bevel=0.0)
    k.cyl(0.5, 0.06, (1.0, -0.8, 0.03), "#f8fafc", r2=0.4, rough=0.7)               # one plate still whole


def tray(k):
    k.box((1.8, 1.3, 0.1), (0, 0, 0.05), "#ff7a59", bevel=0.05)
    for sx in (-1, 1):
        k.box((0.08, 1.3, 0.16), (sx * 0.86, 0, 0.12), "#e8663f", bevel=0.03)
    k.cyl(0.35, 0.08, (-0.45, 0.15, 0.14), "#f8fafc", rough=0.6)                     # plate
    k.sphere(0.24, (-0.45, 0.15, 0.24), "#fbbf24", scale=(1, 1, 0.5))               # mac and cheese
    k.box((0.55, 0.4, 0.22), (0.35, 0.25, 0.21), "#7cb342", bevel=0.06)              # salad cup
    k.box((0.3, 0.3, 0.45), (0.45, -0.35, 0.32), "#f8fafc", bevel=0.05)              # milk carton
    k.box((0.31, 0.31, 0.12), (0.45, -0.35, 0.4), "#3b82f6", bevel=0.02)
    k.box((0.5, 0.35, 0.1), (-0.3, -0.35, 0.15), "#c98a4b", bevel=0.04)              # cookie


def plate_stack(k):
    for i in range(5):
        k.cyl(0.75, 0.08, (0, 0, 0.05 + i * 0.1), "#f8fafc", r2=0.65, rough=0.7)
        k.cyl(0.76, 0.02, (0, 0, 0.08 + i * 0.1), "#60a5fa", bevel=0.0)


def pizza_box(k):
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)  # open lid
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    k.cyl(1.05, 0.08, (0, 0, 0.34), "#d97706")
    k.cyl(0.95, 0.06, (0, 0, 0.39), "#f59e0b")
    for a in range(8):
        r = 0.55 if a % 2 else 0.3
        k.cyl(0.13, 0.04, (r * math.cos(a), r * math.sin(a), 0.43), "#b91c1c", bevel=0.0)


def nest(k):
    for i in range(3):
        k.torus(0.7 - i * 0.05, 0.16, (0, 0, 0.18 + i * 0.13), ("#7a5230", "#8b6238", "#6b4423")[i])
    k.cyl(0.62, 0.12, (0, 0, 0.12), "#6b4423")
    for (x, y) in ((-0.18, 0.1), (0.15, 0.12), (0.0, -0.18)):
        k.sphere(0.17, (x, y, 0.32), "#bfdbfe", scale=(1, 1, 1.3))                   # eggs


def night_light(k):
    k.box((0.5, 0.15, 0.5), (0, 0, 0.25), "#f8fafc", bevel=0.06)
    k.sphere(0.2, (0, 0.1, 0.3), "#fff3a0", scale=(1, 0.6, 1), emit=4.0)


def console(k):
    k.box((3.0, 1.4, 1.2), (0, 0, 0.6), "#8b5a2b", rough=0.7)                    # TV stand
    k.box((2.8, 0.25, 1.6), (0, -0.2, 2.0), "#111318", rough=0.3, bevel=0.06)     # TV
    k.box((2.5, 0.05, 1.35), (0, -0.06, 2.0), "#38bdf8", emit=1.2, bevel=0.0)     # game on screen
    k.box((1.6, 0.06, 0.35), (0, -0.04, 2.25), "#22c55e", emit=1.4, bevel=0.0)
    k.box((0.9, 0.8, 0.25), (0.6, 0.1, 1.33), "#f8fafc", bevel=0.06)              # console


def skateboard(k):
    if _import_gltf(k, ["public/props/kenney_mini_skate/skateboard.glb"], (0.9, 2.8, 0.45)):
        return
    k.box((0.8, 2.6, 0.08), (0, 0, 0.36), "#7c3aed", bevel=0.04)
    k.box((0.78, 2.4, 0.01), (0, 0, 0.405), "#1f2937", bevel=0.0)                 # grip tape
    for y in (-0.85, 0.85):
        k.box((0.6, 0.12, 0.12), (0, y, 0.26), "#9ca3af", bevel=0.02)
        for x in (-0.33, 0.33):
            k.cyl(0.12, 0.12, (x, y, 0.13), "#facc15", rot=(0, 90, 0))


def bike(k):
    for y in (-1.6, 1.6):
        k.torus(0.8, 0.12, (0, y, 0.92), "#111318", rot=(0, 90, 0))
        k.cyl(0.08, 0.2, (0, y, 0.92), "#9ca3af", rot=(0, 90, 0))
        for a in range(0, 180, 45):                                                   # spokes
            k.box((0.03, 1.5, 0.03), (0, y, 0.92), "#d1d5db", rot=(a, 0, 0), bevel=0.0)
    col = "#ef4444"
    k.box((0.14, 2.1, 0.14), (0, 0.1, 1.75), col, rot=(-8, 0, 0), bevel=0.05)        # top tube
    k.box((0.14, 1.8, 0.14), (0, -0.6, 1.25), col, rot=(38, 0, 0), bevel=0.05)        # down tube
    k.box((0.14, 0.14, 1.3), (0, -0.55, 1.55), col, rot=(-15, 0, 0), bevel=0.05)      # seat tube
    k.box((0.14, 0.14, 1.2), (0, 1.35, 1.45), col, rot=(18, 0, 0), bevel=0.05)        # fork
    k.box((0.4, 0.8, 0.14), (0, -0.75, 2.27), "#1f2937", bevel=0.06)                   # seat
    k.box((1.4, 0.12, 0.12), (0, 1.15, 2.2), "#1f2937", bevel=0.04)                    # handlebar
    k.cyl(0.18, 0.2, (0, -0.1, 0.92), "#9ca3af", rot=(0, 90, 0))                        # pedals hub


def swing_set(k):
    wood, rope = "#8b5a2b", "#d6c4a8"
    for x in (-4.8, 4.8):
        for dy in (-1.6, 1.6):
            k.box((0.35, 0.35, 7.3), (x, dy * 0.5, 3.4), wood, rot=(math.degrees(math.atan2(dy, 7.0)) * -1, 0, 0),
                  bevel=0.06)
    k.box((10.0, 0.4, 0.4), (0, 0, 6.9), wood, bevel=0.06)
    for x in (-2.2, 2.2):
        for dx in (-0.55, 0.55):
            k.cyl(0.05, 5.2, (x + dx, 0, 4.25), rope, sides=8)
        k.box((1.4, 0.6, 0.12), (x, 0, 1.6), "#ef4444" if x < 0 else "#3b82f6", bevel=0.04)   # seats


def bleachers(k):
    for i in range(4):
        z = 0.9 + i * 1.0
        y = 2.0 - i * 1.3
        k.box((12.0, 1.0, 0.18), (0, y, z), "#cbd5e1", rough=0.3, bevel=0.03)              # bench plank
        k.box((12.0, 0.12, z - 0.1), (0, y + 0.55, (z - 0.1) / 2), "#64748b", bevel=0.0)      # riser
    for x in (-5.8, -2, 2, 5.8):
        k.box((0.2, 5.4, 0.2), (x, 0.0, 2.2), "#475569", rot=(-37, 0, 0), bevel=0.03)


def stairs(k):
    if _import_gltf(k, ["public/town/kenney_building/stairs-sides.glb"], (5.0, 6.0, 3.0), bias=(1.8, 1.0, 1.0)):
        return
    for i in range(6):
        k.box((5.0, 1.0, 0.5 * (i + 1)), (0, 2.5 - i * 1.0, 0.25 * (i + 1)), "#d6d3d1", rough=0.8, bevel=0.04)
    for x in (-2.6, 2.6):
        k.box((0.15, 6.4, 0.15), (x, 0, 3.4), "#9ca3af", rot=(-26, 0, 0), bevel=0.04)       # rails
        for i in range(4):
            k.box((0.12, 0.12, 1.2), (x, 2.2 - i * 1.6, 0.5 * (2 + i * 1.6) + 0.6), "#9ca3af", bevel=0.03)


# ------------------------------------------------------------------ cooties props (2026-11-19)

def marker(k):
    # chunky cartoon marker (about 1.7x real size, so it reads in a medium shot)
    k.cyl(0.24, 1.9, (0, 0, 0.95), "#f8fafc", sides=16, bevel=0.05)                    # barrel
    k.cyl(0.26, 0.7, (0, 0, 2.15), "#16a34a", sides=16, bevel=0.05)                     # cap
    k.cyl(0.25, 0.3, (0, 0, 0.6), "#16a34a", sides=16, bevel=0.03)                      # colour band
    k.cyl(0.11, 0.24, (0, 0, 2.62), "#16a34a", r2=0.04, sides=12, bevel=0.0)            # nib


def pool_noodle(k):
    k.cyl(0.32, 5.0, (0, 1.9, 0.32), "#f472b6", rot=(90, 0, 0), sides=10, rough=0.7, bevel=0.06)
    k.cyl(0.12, 5.02, (0, 1.9, 0.32), "#be185d", rot=(90, 0, 0), sides=10, bevel=0.0)   # hollow core


def oven_mitt(k):
    k.box((0.75, 0.6, 1.0), (0, 0, 0.5), "#ef4444", rough=0.9, bevel=0.22)
    k.box((0.3, 0.45, 0.55), (0.42, 0.05, 0.62), "#ef4444", rot=(0, 25, 0), rough=0.9, bevel=0.12)  # thumb
    k.box((0.8, 0.65, 0.25), (0, 0, 0.05), "#fde68a", rough=0.9, bevel=0.08)            # cuff


def mailbag(k):
    k.box((1.5, 0.6, 1.2), (0, 0, 0.6), "#1e3a8a", rough=0.8, bevel=0.15)
    k.box((1.52, 0.62, 0.45), (0, 0.02, 1.0), "#1e40af", rough=0.8, bevel=0.1)          # flap
    for i, c in enumerate(("#f8fafc", "#fde68a", "#f8fafc")):                            # letters poking out
        k.box((0.5, 0.06, 0.4), (-0.4 + i * 0.4, -0.1, 1.3), c, rot=(0, 0, 6 - i * 6), bevel=0.01)


def microphone(k):
    k.cyl(0.6, 0.12, (0, 0, 0.06), "#1f2937", sides=20)
    k.cyl(0.07, 4.2, (0, 0, 2.15), "#4b5563", sides=10, bevel=0.0)
    k.cyl(0.12, 0.6, (0, 0.1, 4.35), "#111827", rot=(-25, 0, 0), sides=12)
    k.sphere(0.2, (0, 0.25, 4.65), "#9ca3af", rough=0.3)


def soccer_ball(k):
    if _import_gltf(k, ["public/props/dirty_football/dirty_football_1k.gltf"], (1.3, 1.3, 1.3)):
        return
    k.sphere(0.65, (0, 0, 0.65), "#f8fafc", rough=0.4)
    for i in range(12):                                   # small dark patches spread over the whole ball
        th = math.acos(1 - 2 * (i + 0.5) / 12)
        ph = math.pi * (1 + 5 ** 0.5) * i
        x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
        k.sphere(0.13, (0.6 * x, 0.6 * y, 0.65 + 0.6 * z), "#111827", rough=0.4)


def cereal_bowl(k):
    if _import_gltf(k, ["public/props/kenney_food/bowl-cereal.glb"], (1.6, 1.6, 0.85)):
        return
    k.cyl(0.65, 0.5, (0, 0, 0.25), "#60a5fa", r2=0.8, sides=24, bevel=0.04)
    k.cyl(0.72, 0.06, (0, 0, 0.47), "#fef3c7", sides=24, bevel=0.0)                     # milk
    for i in range(9):
        a = i * 0.7
        k.torus(0.1, 0.04, (math.cos(a) * 0.4 * (i % 3) / 2, math.sin(a) * 0.4 * (i % 3) / 2, 0.52),
                ("#f59e0b", "#ef4444", "#22c55e")[i % 3], seg=10, ring=6)
    k.box((0.12, 1.1, 0.06), (0.35, 0.2, 0.62), "#d1d5db", rot=(20, 0, 30), rough=0.25, bevel=0.02)  # spoon


def wedding_arch(k):
    for x in (-3.4, 3.4):
        k.box((0.4, 0.4, 6.0), (x, 0, 3.0), "#f8fafc", bevel=0.08)
    for i in range(9):                                                                   # arched top
        a = math.radians(180 * i / 8)
        k.box((0.5, 0.5, 0.9), (-3.4 * math.cos(a), 0, 6.0 + 1.6 * math.sin(a)), "#f8fafc", rot=(0, -90 + 180 * i / 8, 0), bevel=0.08)
    for i in range(14):                                                                  # flowers
        a = math.radians(180 * i / 13)
        k.sphere(0.32, (-3.4 * math.cos(a), 0.25, 6.0 + 1.6 * math.sin(a)), ("#f9a8d4", "#fde68a", "#f8fafc")[i % 3])
    for x in (-3.4, 3.4):
        for j in range(4):
            k.sphere(0.28, (x, 0.25, 1.2 + j * 1.3), ("#f9a8d4", "#86efac")[j % 2])


def rocking_chair(k):
    if _import_gltf(k, ["public/furniture/Rockingchair_01/Rockingchair_01_1k.gltf"], (2.2, 2.8, 4.0)):
        return
    wood = "#92400e"
    for x in (-0.9, 0.9):
        k.box((0.2, 2.6, 0.2), (x, 0, 0.15), wood, rot=(0, 0, 0), bevel=0.06)           # rockers
        k.box((0.2, 0.2, 1.4), (x, 0.8, 0.85), wood, bevel=0.05)
        k.box((0.2, 0.2, 3.4), (x, -0.8, 1.9), wood, rot=(-8, 0, 0), bevel=0.05)
        k.box((0.18, 1.6, 0.18), (x, 0.05, 2.3), wood, bevel=0.05)                     # arms
    k.box((2.0, 1.8, 0.25), (0, 0, 1.55), wood, bevel=0.06)                             # seat
    k.box((1.6, 0.18, 2.0), (0, -0.85, 2.9), wood, rot=(-8, 0, 0), bevel=0.06)          # back
    k.box((1.7, 1.5, 0.2), (0, 0.05, 1.75), "#dc2626", rough=0.9, bevel=0.08)           # cushion


def shelf_photo(k):
    k.box((3.0, 0.9, 0.18), (0, 0, 0), "#a16207", bevel=0.04)
    k.box((1.0, 0.12, 1.2), (-0.6, 0.0, 0.7), "#78350f", rot=(-8, 0, 0), bevel=0.04)    # frame
    k.box((0.8, 0.04, 1.0), (-0.6, 0.07, 0.7), "#93c5fd", rot=(-8, 0, 0), bevel=0.0)    # photo
    k.box((0.3, 0.05, 0.45), (-0.6, 0.1, 0.6), "#ef4444", rot=(-8, 0, 0), bevel=0.0)    # kid in the photo
    k.box((0.22, 0.05, 0.22), (-0.6, 0.1, 0.92), "#facc15", rot=(-8, 0, 0), bevel=0.0)


def sandbox(k):
    for (sx, sy, x, y) in ((9.0, 0.6, 0, 3.9), (9.0, 0.6, 0, -3.9), (0.6, 8.4, 4.2, 0), (0.6, 8.4, -4.2, 0)):
        k.box((sx, sy, 0.9), (x, y, 0.45), "#a16207", rough=0.8, bevel=0.08)
    k.box((7.8, 7.2, 0.5), (0, 0, 0.3), "#f2d48a", rough=1.0, bevel=0.0)                # sand
    k.box((1.0, 1.0, 0.8), (-2.5, 1.5, 0.75), "#ef4444", rot=(0, 0, 20), bevel=0.12)    # toy bucket
    k.box((0.4, 1.2, 0.15), (2.0, -1.8, 0.6), "#3b82f6", rot=(10, 0, -30), bevel=0.05)  # spade
    for i in range(5):                                                                   # mounds
        k.sphere(0.9, (-2.6 + i * 1.3, -0.6 + (i % 2) * 1.4, 0.45), "#ebc877", scale=(1, 1, 0.45), rough=1.0)


def slide(k):
    k.box((3.0, 3.0, 0.3), (0, -3.0, 5.0), "#f59e0b", bevel=0.08)                       # deck
    for (x, y) in ((-1.4, -4.4), (1.4, -4.4), (-1.4, -1.6), (1.4, -1.6)):
        k.cyl(0.18, 5.0, (x, y, 2.5), "#2563eb", sides=12)
    for i in range(6):                                                                   # ladder
        k.box((2.0, 0.2, 0.2), (0, -4.6, 0.8 * (i + 1)), "#2563eb", bevel=0.05)
    k.box((2.4, 8.0, 0.25), (0, 2.4, 2.6), "#ef4444", rot=(-35, 0, 0), bevel=0.06)       # chute
    for x in (-1.25, 1.25):
        k.box((0.18, 8.0, 0.6), (x, 2.4, 2.9), "#dc2626", rot=(-35, 0, 0), bevel=0.05)
    for x in (-1.4, 1.4):
        k.box((0.15, 3.0, 0.15), (x, -3.0, 6.2), "#2563eb", bevel=0.04)                 # rails


def jungle_gym(k):
    blue, yel = "#2563eb", "#facc15"
    for x in (-3.0, 0.0, 3.0):
        for y in (-1.5, 1.5):
            k.cyl(0.14, 5.0, (x, y, 2.5), blue, sides=10)
    for z in (1.6, 3.2, 4.8):
        for y in (-1.5, 1.5):
            k.cyl(0.11, 6.0, (0, y, z), yel, rot=(0, 90, 0), sides=10)
        for x in (-3.0, 0.0, 3.0):
            k.cyl(0.11, 3.0, (x, 0, z), yel, rot=(90, 0, 0), sides=10)


def exam_bed(k):
    k.box((2.6, 6.0, 0.5), (0, 0, 2.6), "#93c5fd", rough=0.7, bevel=0.12)                # padded top
    k.box((2.7, 6.1, 0.2), (0, 0, 2.3), "#e5e7eb", bevel=0.05)
    for (x, y) in ((-1.1, -2.6), (1.1, -2.6), (-1.1, 2.6), (1.1, 2.6)):
        k.box((0.25, 0.25, 2.2), (x, y, 1.1), "#9ca3af", bevel=0.04)
    k.box((2.4, 1.6, 0.2), (0, -2.3, 3.1), "#bfdbfe", rot=(-20, 0, 0), bevel=0.08)       # pillow end
    k.box((2.5, 5.8, 0.04), (0, 0.3, 2.87), "#f8fafc", rough=0.9, bevel=0.0)           # paper sheet


def medical_cabinet(k):
    k.box((4.0, 1.6, 3.2), (0, 0, 1.6), "#f8fafc", bevel=0.06)
    k.box((4.1, 1.7, 0.15), (0, 0, 3.25), "#cbd5e1", bevel=0.04)
    for x in (-1.0, 1.0):
        k.box((1.85, 0.06, 2.8), (x, 0.82, 1.6), "#e2e8f0", bevel=0.02)
        k.box((0.12, 0.1, 0.6), (x * 0.2, 0.88, 1.8), "#94a3b8", bevel=0.02)
    k.box((1.2, 0.1, 1.2), (0, 0.85, 4.6), "#f8fafc", bevel=0.04)                       # red cross sign
    k.box((0.8, 0.12, 0.25), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.box((0.25, 0.12, 0.8), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.cyl(0.3, 0.7, (1.3, 0, 3.7), "#fbbf24", sides=12)                                  # jar of lollipops
    for i in range(4):
        k.sphere(0.13, (1.15 + i * 0.1, 0.1 * (i % 2), 4.25), ("#ef4444", "#22c55e", "#3b82f6", "#f472b6")[i])



# ------------------------------------------------------------------ the maze (2026-11-20)

STONE, STONE2, GROOVE, IVY = "#8a8e93", "#9da0a3", "#55595e", "#2f8f3a"


def maze_door(k):
    """One leaf of the great gate: a 36-stud stone slab with iron bands (slides sideways to shut)."""
    k.box((7.4, 2.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((7.5, 2.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    for z in (6.0, 18.0, 30.0):
        k.box((7.6, 2.3, 0.8), (0, 0, z), "#3a3f47", rough=0.45, bevel=0.06)
        for x in (-2.8, 0.0, 2.8):
            k.sphere(0.28, (x, 1.18, z), "#2b2f36", rough=0.4)
    k.box((1.2, 0.3, 14.0), (2.4, 1.05, 22.0), IVY, rough=0.9, bevel=0.05)


def maze_slab(k):
    """A moving maze wall segment, 16 long x 3 thick x 36 tall (slides across a hall at night)."""
    k.box((16.0, 3.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((16.1, 3.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    k.box((16.6, 3.6, 0.8), (0, 0, 36.4), "#b9bcbf", rough=0.85, bevel=0.05)
    k.box((16.5, 3.5, 1.2), (0, 0, 0.6), "#3f7d36", rough=0.95, bevel=0.05)
    for (x, L) in ((-5.0, 16.0), (3.5, 11.0)):
        k.box((2.2, 3.4, L), (x, 0, 36 - L / 2), IVY, rough=0.9, bevel=0.05)


def door_leaf(k):
    """The tiny door's wooden leaf, hinged at x = 0 and extending to +x (swing it with path yaw)."""
    k.box((3.5, 0.3, 5.5), (1.8, 0, 2.75), "#7c4a24", rough=0.7, bevel=0.06)
    for z in (1.0, 4.4):
        k.box((3.6, 0.42, 0.35), (1.8, 0, z), "#3a3f47", rough=0.45, bevel=0.04)
    k.sphere(0.2, (3.1, 0.28, 2.7), "#facc15", rough=0.3)


def statue_broken(k):
    """A broken stone statue on a pedestal: legs and half a torso standing, the head on the ground."""
    k.box((4.0, 4.0, 2.4), (0, 0, 1.2), STONE2, rough=0.9, bevel=0.15)
    k.box((4.4, 4.4, 0.4), (0, 0, 2.5), STONE, rough=0.9, bevel=0.1)
    for x in (-0.6, 0.6):
        k.box((1.0, 1.0, 3.0), (x, 0, 4.2), STONE2, rough=0.9, bevel=0.1)
    k.box((2.4, 1.2, 2.0), (0, 0, 6.6), STONE2, rough=0.9, bevel=0.1)
    k.box((1.2, 1.1, 0.8), (-0.4, 0.1, 7.9), STONE2, rot=(0, 25, 10), rough=0.9, bevel=0.1)
    k.box((1.0, 1.0, 1.0), (1.5, 0.2, 3.2), STONE2, rot=(30, 10, 0), rough=0.9, bevel=0.1)
    k.box((1.6, 1.6, 1.6), (2.6, 2.0, 0.8), STONE2, rot=(15, 0, 35), rough=0.9, bevel=0.2)
    for x in (2.3, 2.9):
        k.box((0.3, 0.1, 0.3), (x, 2.75, 1.05), "#3b3f45", rot=(15, 0, 35), rough=0.9, bevel=0.0)
    k.box((1.5, 0.35, 6.0), (-1.4, 2.0, 4.0), IVY, rough=0.9, bevel=0.05)


def puddle(k):
    """A dark, shiny puddle with two ripple rings (the stomps make it ripple)."""
    k.cyl(2.2, 0.05, (0, 0, 0.04), "#1e3a5f", rough=0.05, bevel=0.0, sides=28)
    k.cyl(1.4, 0.06, (0.4, -0.5, 0.045), "#27507d", rough=0.04, bevel=0.0, sides=24)
    k.torus(1.0, 0.05, (0.3, 0.2, 0.08), "#9cc3e6", rough=0.1)
    k.torus(1.6, 0.04, (0.3, 0.2, 0.08), "#7ea7cf", rough=0.1)


def fallen_slab(k):
    """A big wall slab fallen against the wall behind it (-y), leaving a low gap underneath to hide in."""
    k.box((9.0, 1.6, 9.5), (0, -1.8, 3.6), STONE, rot=(-48, 0, 0), rough=0.9, bevel=0.12)
    for (x, y, sz) in ((-4.0, 1.2, 1.2), (4.2, 0.8, 1.0), (3.4, 2.0, 0.7), (-3.0, 2.1, 0.6)):
        k.box((sz, sz, sz), (x, y, sz / 2), STONE2, rot=(0, 0, 25), rough=0.9, bevel=0.1)
    k.box((2.0, 0.4, 5.0), (-2.5, -0.2, 6.0), IVY, rot=(-48, 0, 0), rough=0.9, bevel=0.05)


def _maze_lines(k, w, h, y, z0, color="#3b2f2f", seed=3):
    r = random.Random(seed)
    for i in range(7):
        horiz = r.random() < 0.5
        L = r.uniform(0.25, 0.7) * (w if horiz else h)
        x, z = r.uniform(-w / 2 + 0.1, w / 2 - 0.1), r.uniform(z0 - h / 2 + 0.1, z0 + h / 2 - 0.1)
        sx, sz = (L, 0.05) if horiz else (0.05, L)
        x = max(-w / 2 + sx / 2, min(w / 2 - sx / 2, x))
        z = max(z0 - h / 2 + sz / 2, min(z0 + h / 2 - sz / 2, z))
        k.box((sx, 0.02, sz), (x, y, z), color, rough=0.8, bevel=0.0)


def map_paper(k):
    """A hand-drawn paper map of the maze (held up in the fist, face toward +y)."""
    k.box((1.5, 0.04, 1.15), (0, 0, 0.58), "#f3e3bf", rough=0.85, bevel=0.0)
    _maze_lines(k, 1.4, 1.05, 0.03, 0.58)


def map_stack(k):
    """A tall wobbly stack of paper maps (stack several to reach a ceiling)."""
    r = random.Random(9)
    z = 0.0
    while z < 9.6:
        t = r.uniform(0.25, 0.6)
        k.box((2.4, 1.8, t), (r.uniform(-0.15, 0.15), r.uniform(-0.12, 0.12), z + t / 2),
              r.choice(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa")), rot=(0, 0, r.uniform(-6, 6)), rough=0.9, bevel=0.0)
        z += t
    k.box((2.0, 0.02, 1.4), (0.1, 0.92, 9.0), "#f3e3bf", rot=(70, 0, 8), rough=0.9, bevel=0.0)


def map_pile(k):
    """Maps spread on a desk, the same corner circled in red on every one (top at z ~0.3)."""
    r = random.Random(4)
    for i in range(6):
        x, y = r.uniform(-1.1, 1.1), r.uniform(-0.6, 0.6)
        k.box((1.5, 1.15, 0.04), (x, y, 0.05 + i * 0.045), "#f3e3bf", rot=(0, 0, r.uniform(-20, 20)), rough=0.9, bevel=0.0)
        k.torus(0.18, 0.025, (x + 0.45, y - 0.3, 0.09 + i * 0.045), "#dc2626", rough=0.6)


def pizza_box_open(k):
    """An open pizza box, lid up, completely empty except crumbs."""
    if _import_gltf(k, ["public/props/kenney_food/pizza-box.glb"], (2.4, 2.4, 2.6)):
        return
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.2, 2.2, 0.04), (0, 0, 0.31), "#c08a5a", rough=0.85, bevel=0.0)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    for (x, y) in ((0.3, 0.2), (-0.5, -0.1), (0.1, -0.6)):
        k.box((0.12, 0.12, 0.06), (x, y, 0.35), "#b45309", rough=0.9, bevel=0.0)


def finish_ribbon(k):
    """Two posts with a finish banner on top and a ribbon across (race finish line)."""
    for x in (-4.0, 4.0):
        k.box((0.35, 0.35, 4.6), (x, 0, 2.3), "#f8fafc", rough=0.5, bevel=0.05)
    k.box((8.4, 0.2, 1.0), (0, 0, 4.3), "#16a34a", rough=0.6, bevel=0.05)
    k.box((8.0, 0.06, 0.14), (0, 0, 2.7), "#ef4444", rough=0.6, bevel=0.0)
    for x in range(-3, 4):
        k.box((0.45, 0.22, 0.45), (x * 1.1, 0.02, 4.3), "#111827" if x % 2 else "#ffffff", rough=0.6, bevel=0.0)


# ------------------------------------------------------------------ zero debt story props

def pen(k):
    """Chunky Roblox-style ballpoint pen."""
    k.cyl(0.085, 1.25, (0, 0, 0.78), "#1d4ed8", sides=14, rough=0.3, bevel=0.01)
    k.cyl(0.09, 0.1, (0, 0, 1.42), "#e5e7eb", sides=14, rough=0.25, bevel=0.01)      # collar ring
    k.cyl(0.085, 0.26, (0, 0, 1.58), "#d1d5db", r2=0.015, sides=14, rough=0.25, bevel=0.0)   # tip cone
    k.cyl(0.02, 0.06, (0, 0, 1.74), "#111827", sides=8, bevel=0.0)                   # nib
    k.cyl(0.055, 0.12, (0, 0, 0.08), "#e5e7eb", sides=12, rough=0.25, bevel=0.01)    # clicker
    k.box((0.04, 0.04, 0.55), (0, 0.1, 0.52), "#e5e7eb", rough=0.25, bevel=0.01)     # clip


def backpack(k):
    """Chunky school backpack (CC0 Backpack.glb when present, procedural fallback)."""
    if _import_gltf(k, ["public/props/quaternius/Backpack.glb", "backpack.glb"], (1.5, 0.85, 1.75), rot=(0, 0, 180)):
        return
    k.box((1.4, 0.65, 1.55), (0, -0.05, 0.78), "#1e3a8a", rough=0.75, bevel=0.16)
    k.box((1.15, 0.55, 0.3), (0, -0.05, 1.48), "#2563eb", rough=0.75, bevel=0.12)
    k.box((1.05, 0.26, 0.85), (0, 0.32, 0.52), "#2563eb", rough=0.75, bevel=0.1)     # front pocket
    k.box((0.85, 0.05, 0.06), (0, 0.45, 0.88), "#facc15", rough=0.35, bevel=0.01)    # zipper strip
    k.torus(0.18, 0.045, (0, -0.05, 1.66), "#1e293b", rot=(90, 0, 0), seg=16, ring=8)
    for sx in (-1, 1):
        k.box((0.22, 0.12, 1.2), (sx * 0.42, -0.4, 0.75), "#1e293b", rough=0.8, bevel=0.04)


def fries(k):
    """Red carton filled with golden french fries."""
    if _import_gltf(k, ["public/props/kenney_food/fries.glb"], (0.85, 0.6, 1.25), rot=(0, 0, 180)):
        return
    k.box((0.78, 0.4, 0.75), (0, 0, 0.38), "#dc2626", rough=0.55, bevel=0.06)
    k.box((0.55, 0.04, 0.25), (0, 0.2, 0.38), "#facc15", rough=0.5, bevel=0.01)
    rng = random.Random(5)
    for i in range(9):
        fx = -0.26 + (i % 5) * 0.13 + rng.uniform(-0.02, 0.02)
        fy = -0.07 + (i // 5) * 0.14
        fh = rng.uniform(0.55, 0.78)
        k.box((0.09, 0.09, fh), (fx, fy, 0.65 + fh * 0.35), ("#fde047", "#facc15")[i % 2],
              rot=(rng.uniform(-8, 8), rng.uniform(-12, 12), 0), rough=0.65, bevel=0.02)


def bill_50(k):
    """Crisp $50 banknote."""
    k.box((1.2, 0.04, 0.58), (0, 0, 0.3), "#86efac", rough=0.7, bevel=0.01)
    for z in (0.04, 0.56):
        k.box((1.16, 0.045, 0.05), (0, 0, z), "#15803d", bevel=0.0)
    for x in (-0.56, 0.56):
        k.box((0.05, 0.045, 0.54), (x, 0, 0.3), "#15803d", bevel=0.0)
    k.cyl(0.18, 0.05, (0, 0, 0.3), "#bbf7d0", rot=(90, 0, 0), sides=16, bevel=0.0)
    for x in (-0.36, 0.36):
        k.box((0.14, 0.05, 0.14), (x, 0, 0.3), "#166534", bevel=0.0)


def jacket(k):
    """Folded/draped dark brown leather jacket."""
    k.box((1.15, 0.45, 1.35), (0, 0, 0.7), "#4a2511", rough=0.4, bevel=0.14)
    for sx in (-1, 1):
        k.box((0.36, 0.14, 0.42), (sx * 0.28, 0.22, 1.24), "#2d1609", rot=(0, sx * 22, 0), rough=0.4, bevel=0.04)
        k.box((0.28, 0.4, 1.12), (sx * 0.62, -0.02, 0.68), "#3e1f0d", rot=(0, sx * -8, 0), rough=0.4, bevel=0.1)
    k.box((0.06, 0.05, 1.05), (0, 0.23, 0.58), "#cbd5e1", rough=0.25, bevel=0.01)
    k.box((0.32, 0.05, 0.05), (0.28, 0.23, 0.85), "#cbd5e1", rot=(0, 15, 0), rough=0.25, bevel=0.0)


def watch(k):
    """Wristwatch facing +y (CC0 digital_wrist_watch_1k.gltf when present, procedural fallback)."""
    if _import_gltf(k, ["public/props/digital_wrist_watch/digital_wrist_watch_1k.gltf", "wristwatch/digital_wrist_watch_1k.gltf"], (0.65, 0.4, 0.75), rot=(-90, 0, 0), bias=(2.4, 3.0, 1.0)):
        return
    k.box((0.32, 0.14, 0.92), (0, -0.05, 0.46), "#5c3a21", rough=0.7, bevel=0.04)     # strap
    k.cyl(0.28, 0.18, (0, 0.06, 0.48), "#cbd5e1", rot=(90, 0, 0), sides=20, rough=0.25, bevel=0.02)
    k.cyl(0.05, 0.1, (0.3, 0.06, 0.48), "#94a3b8", rot=(0, 90, 0), sides=10, bevel=0.01)
    k.cyl(0.22, 0.04, (0, 0.14, 0.48), "#fef9c3", rot=(90, 0, 0), sides=20, rough=0.4, bevel=0.0)
    k.box((0.035, 0.03, 0.13), (-0.01, 0.165, 0.53), "#111827", rot=(0, 6, 0), bevel=0.0)   # hour hand ~11:59
    k.box((0.025, 0.03, 0.18), (-0.02, 0.17, 0.55), "#dc2626", rot=(0, 12, 0), bevel=0.0)   # minute hand at :59
    k.sphere(0.03, (0, 0.17, 0.48), "#111827")


def dog(k):
    """Friendly dog prop (CC0 ShibaInu.glb / animal-dog.glb when present, creatures.dog fallback)."""
    if _import_gltf(k, ["public/nature/quaternius/ShibaInu.glb", "public/nature/kenney_cube_pets/animal-dog.glb", "dog_kenney.glb", "dog.glb"], (1.5, 3.2, 2.8), rot=(0, 0, 180)):
        return
    import creatures
    creatures.dog(k)


def storm_drain(k):
    """Storm drain / manhole cover (CC0 water_manhole_cover_1k.gltf when present, procedural fallback)."""
    if _import_gltf(k, ["public/town/water_manhole_cover/water_manhole_cover_1k.gltf", "storm_drain/water_manhole_cover_1k.gltf"], (3.6, 3.6, 0.4)):
        return
    k.box((4.6, 2.4, 0.14), (0, 0, 0.07), "#9ca3af", rough=0.9, bevel=0.04)
    k.box((3.2, 1.4, 0.16), (0, 0.15, 0.08), "#090d16", rough=0.95, bevel=0.0)
    k.box((4.6, 0.7, 0.95), (0, -0.85, 0.55), "#cbd5e1", rough=0.85, bevel=0.06)
    k.box((3.0, 0.25, 0.38), (0, -0.5, 0.35), "#090d16", rough=0.95, bevel=0.0)
    for i in range(7):
        k.box((0.12, 1.35, 0.1), (-1.35 + i * 0.45, 0.15, 0.16), "#374151", rough=0.5, bevel=0.02)
    for y in (-0.45, 0.75):
        k.box((3.2, 0.14, 0.1), (0, y, 0.16), "#374151", rough=0.5, bevel=0.02)


def clock_tower(k):
    """Tall Roblox-style clock tower with glowing dials frozen at 12:00."""
    k.box((6.0, 6.0, 3.0), (0, 0, 1.5), "#94a3b8", rough=0.85, bevel=0.12)
    k.box((4.6, 4.6, 12.0), (0, 0, 9.0), "#9f4a3c", rough=0.85, bevel=0.1)
    k.box((5.2, 5.2, 0.7), (0, 0, 15.0), "#cbd5e1", rough=0.8, bevel=0.08)
    k.box((5.0, 5.0, 4.4), (0, 0, 17.5), "#cbd5e1", rough=0.75, bevel=0.1)
    for s in (-1, 1):
        k.cyl(1.75, 0.25, (0, s * 2.52, 17.6), "#1e293b", rot=(90, 0, 0), sides=28, rough=0.4)
        k.cyl(1.5, 0.1, (0, s * 2.6, 17.6), "#fef3c7", rot=(90, 0, 0), sides=28, rough=0.4, emit=0.9)
        k.box((0.1, 0.08, 1.05), (0, s * 2.67, 18.05), "#0f172a", bevel=0.01)
        k.box((0.16, 0.08, 0.75), (0, s * 2.66, 17.9), "#0f172a", bevel=0.01)
    k.cyl(3.8, 4.6, (0, 0, 22.0), "#334155", r2=0.15, sides=4, rot=(0, 0, 45), rough=0.7, bevel=0.08)


# ------------------------------------------------------------------ mirror_5min story props


def _star_mesh(k, R, r, thickness, loc, color, rot=(0, 0, 0), emit=0.0):
    """Build an extruded 5-pointed star in local XZ (front normal +y before rot)."""
    bm = bmesh.new()
    ctr = bm.verts.new((0, 0, 0))
    ring = []
    for i in range(10):
        ang = math.radians(90 + i * 36)
        rad = R if i % 2 == 0 else r
        ring.append(bm.verts.new((rad * math.cos(ang), 0, rad * math.sin(ang))))
    for i in range(10):
        bm.faces.new((ctr, ring[i], ring[(i + 1) % 10]))
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for vv in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        vv.co.y = thickness
    return k._ob(bm, color, loc, rot, 0.45, emit, 0.005, False)


def mannequin(k):
    """Wooden/plastic shop dummy on a round stand with duct-tape patch."""
    DUMMY = "#e5d3b3"
    JOINT = "#94a3b8"
    k.cyl(0.95, 0.14, (0, 0, 0.07), "#64748b", rough=0.45, spec=0.6)             # stand base
    k.cyl(0.10, 1.9, (0, 0, 1.0), "#94a3b8", rough=0.3, spec=0.7)                # support pole
    for sx in (-0.42, 0.42):                                                     # jointed legs
        k.box((0.68, 0.68, 1.85), (sx, 0, 1.05), DUMMY, rough=0.45, bevel=0.1)
    k.box((1.65, 0.88, 1.95), (0, 0, 2.95), DUMMY, rough=0.42, bevel=0.14)       # torso
    k.box((1.72, 0.94, 0.28), (-0.05, 0, 2.75), "#cbd5e1", rot=(0, 8, 0), rough=0.35, bevel=0.02)  # duct tape
    k.cyl(0.24, 0.35, (0, 0, 4.05), "#d4be98", rough=0.45)                       # neck peg
    k.box((0.92, 0.92, 1.02), (0, 0, 4.68), DUMMY, rough=0.4, bevel=0.22)        # blank head
    for sx in (-1, 1):                                                           # articulated arms
        k.cyl(0.24, 0.18, (sx * 0.9, 0, 3.68), JOINT, rot=(0, 90, 0), rough=0.35)
        k.box((0.64, 0.64, 1.8), (sx * 1.24, 0, 2.92), DUMMY, rot=(0, sx * 4, 0), rough=0.42, bevel=0.1)


def mannequin_hoodie(k):
    """Shop dummy wearing Tessa's red hoodie with yellow star on sleeve + hood up."""
    DUMMY = "#e5d3b3"
    RED = "#dc2626"
    RED_DARK = "#991b1b"
    k.cyl(0.95, 0.14, (0, 0, 0.07), "#64748b", rough=0.45, spec=0.6)             # stand base
    k.cyl(0.10, 1.9, (0, 0, 1.0), "#94a3b8", rough=0.3, spec=0.7)                # support pole
    for sx in (-0.42, 0.42):
        k.box((0.68, 0.68, 1.85), (sx, 0, 1.05), DUMMY, rough=0.45, bevel=0.1)
    # Bulky red hoodie torso + hem + pocket + drawstrings
    k.box((1.95, 1.12, 2.05), (0, 0, 3.0), RED, rough=0.78, bevel=0.18)
    k.box((1.98, 1.14, 0.24), (0, 0, 2.08), RED_DARK, rough=0.8, bevel=0.06)
    k.box((1.12, 0.14, 0.62), (0, 0.54, 2.48), RED_DARK, rough=0.8, bevel=0.06)
    for sx in (-0.18, 0.18):
        k.box((0.06, 0.06, 0.72), (sx, 0.58, 3.45), "#f8fafc", rough=0.6, bevel=0.01)
    # Sleeves + cuffs + mannequin hands
    for sx in (-1, 1):
        k.box((0.82, 0.84, 1.68), (sx * 1.38, 0, 3.05), RED, rot=(0, sx * 6, 0), rough=0.78, bevel=0.14)
        k.box((0.8, 0.82, 0.2), (sx * 1.44, 0, 2.18), RED_DARK, rot=(0, sx * 6, 0), rough=0.8, bevel=0.05)
        k.box((0.58, 0.58, 0.36), (sx * 1.46, 0, 1.92), DUMMY, rot=(0, sx * 6, 0), rough=0.42, bevel=0.1)
    # Bright yellow 5-pointed star sewn on the left sleeve (front + outer)
    _star_mesh(k, 0.36, 0.16, 0.06, (-1.42, 0.41, 3.22), "#fde047", rot=(0, 6, 0), emit=0.15)
    _star_mesh(k, 0.36, 0.16, 0.06, (-1.81, 0.0, 3.22), "#fde047", rot=(0, 0, 90), emit=0.15)
    # Hood pulled UP over blank mannequin head
    k.box((1.46, 1.42, 1.46), (0, -0.05, 4.62), RED, rough=0.78, bevel=0.28)
    k.box((1.08, 0.3, 1.06), (0, 0.54, 4.58), "#1f1210", rough=0.9, bevel=0.08)    # shadowed hood opening
    k.box((0.84, 0.82, 0.92), (0, 0.25, 4.56), DUMMY, rough=0.42, bevel=0.2)     # blank head inside hood


def toaster(k):
    """Shiny chrome two-slice toaster."""
    if _import_gltf(k, ["public/furniture/kenney_furniture/toaster.glb"], (1.3, 0.85, 0.9)):
        return
    k.box((1.22, 0.78, 0.78), (0, 0, 0.43), "#e2e8f0", rough=0.12, bevel=0.14, spec=0.95)
    for sx in (-0.45, 0.45):
        for sy in (-0.25, 0.25):
            k.cyl(0.08, 0.08, (sx, sy, 0.04), "#1e293b", rough=0.8)
    for sy in (-0.16, 0.16):
        k.box((0.86, 0.14, 0.08), (0, sy, 0.80), "#111827", rough=0.8, bevel=0.01)
    k.box((0.12, 0.18, 0.1), (0.64, 0, 0.52), "#1e293b", rough=0.5, bevel=0.03)   # push lever
    k.cyl(0.08, 0.06, (0.32, 0.40, 0.28), "#334155", rot=(90, 0, 0), rough=0.3)   # dial


def kettle(k):
    """Shiny chrome stovetop kettle."""
    if _import_gltf(k, ["public/props/vintage_electric_kettle/vintage_electric_kettle_1k.gltf", "kettle/vintage_electric_kettle_1k.gltf"], (1.1, 1.0, 1.1)):
        return
    k.cyl(0.46, 0.08, (0, 0, 0.04), "#1e293b", rough=0.6)
    k.cyl(0.45, 0.70, (0, 0, 0.42), "#e2e8f0", r2=0.31, rough=0.1, bevel=0.04, spec=0.95)
    k.cyl(0.28, 0.12, (0, 0, 0.80), "#cbd5e1", r2=0.2, rough=0.12, spec=0.95)     # lid
    k.cyl(0.07, 0.1, (0, 0, 0.90), "#1e293b", rough=0.6)                          # lid knob
    k.cyl(0.08, 0.44, (0, 0.44, 0.54), "#e2e8f0", r2=0.05, rot=(-42, 0, 0), rough=0.12, spec=0.95)  # spout
    k.torus(0.32, 0.05, (0, -0.06, 0.82), "#1e293b", rot=(0, 90, 0), rough=0.6)   # top handle


def broom(k):
    """Wooden push-broom with angled bristles at z=0 and long handle up to z=4.2."""
    if _import_gltf(k, ["public/props/wooden_broom/wooden_broom_1k.gltf", "wooden_broom/wooden_broom_1k.gltf"], (1.2, 0.45, 4.4)):
        return
    k.box((1.15, 0.36, 0.16), (0, 0, 0.62), "#92400e", rough=0.75, bevel=0.04)   # bristle head block
    for i in range(6):
        x = -0.45 + i * 0.18
        k.box((0.14, 0.3, 0.56), (x, 0, 0.28), "#eab308" if i % 2 else "#ca8a04", rough=0.9, bevel=0.02)
    k.cyl(0.065, 3.55, (0, 0, 2.45), "#d97706", sides=14, rough=0.65, bevel=0.01)  # handle
    k.cyl(0.075, 0.18, (0, 0, 4.20), "#dc2626", sides=14, rough=0.5, bevel=0.02)   # handle cap


def oak_tree(k):
    """Large leafy oak tree with chunky trunk (base pivot at z=0 so path pitch tilts/falls cleanly)."""
    if _import_gltf(k, ["public/nature/quaternius/CommonTree_1.glb", "public/nature/kenney_nature/tree_oak.glb"], (11.0, 11.0, 15.0)):
        return
    BARK = "#6b4423"
    BARK2 = "#54351b"
    k.cyl(1.05, 6.6, (0, 0, 3.3), BARK, r2=0.72, sides=12, rough=0.9, bevel=0.08)   # main trunk
    for a in (0, 90, 180, 270):                                                   # root buttresses
        rx = 1.15 * math.cos(math.radians(a))
        ry = 1.15 * math.sin(math.radians(a))
        k.box((0.75, 0.75, 1.3), (rx, ry, 0.55), BARK2, rot=(0, 0, a), rough=0.9, bevel=0.14)
    for ax, ay, rz, rot in ((1.6, 0.5, 6.8, (15, -38, 12)), (-1.5, -0.7, 7.1, (-18, 36, -15)), (0.2, 1.6, 7.4, (-36, -10, 0))):
        k.cyl(0.42, 3.2, (ax, ay, rz), BARK, r2=0.25, rot=rot, sides=10, rough=0.9, bevel=0.04)
    # Chunky multi-cluster oak foliage
    for pos, r, sc, col in (
        ((0.0, 0.0, 10.6), 3.6, (1.25, 1.25, 0.95), "#2e7d32"),
        ((-2.6, 1.4, 9.6), 2.5, (1.15, 1.1, 0.9), "#388e3c"),
        ((2.7, -1.2, 9.5), 2.6, (1.15, 1.15, 0.9), "#1b5e20"),
        ((1.5, 2.4, 10.2), 2.4, (1.1, 1.1, 0.92), "#43a047"),
        ((-1.8, -2.3, 9.8), 2.4, (1.1, 1.1, 0.9), "#2e7d32"),
        ((0.0, 0.0, 13.0), 2.5, (1.2, 1.15, 0.85), "#43a047"),
    ):
        k.sphere(r, pos, col, scale=sc, rough=0.85)


def plastic_arm(k):
    """Detached mannequin plastic arm with silver duct-tape wrap."""
    DUMMY = "#e5d3b3"
    k.cyl(0.22, 0.14, (0, 0, 1.92), "#94a3b8", rough=0.35, spec=0.6)             # shoulder socket ring
    k.sphere(0.26, (0, 0, 1.78), DUMMY, rough=0.35, spec=0.6)                    # shoulder ball
    k.box((0.46, 0.46, 0.82), (0, 0, 1.32), DUMMY, rough=0.35, bevel=0.1, spec=0.6)  # upper arm
    k.box((0.48, 0.48, 0.24), (0, 0, 1.0), "#cbd5e1", rot=(0, 6, 0), rough=0.3, bevel=0.02)  # duct tape
    k.box((0.42, 0.42, 0.72), (0, 0.06, 0.62), DUMMY, rot=(-12, 0, 0), rough=0.35, bevel=0.1, spec=0.6)  # forearm
    k.box((0.36, 0.42, 0.34), (0, 0.14, 0.18), DUMMY, rot=(-12, 0, 0), rough=0.35, bevel=0.1, spec=0.6)  # hand


def mailbox(k):
    """Classic street mailbox on a sturdy post with red flag."""
    k.box((0.36, 0.36, 2.75), (0, 0, 1.38), "#475569", rough=0.7, bevel=0.04)    # post
    k.box((0.7, 1.3, 0.14), (0, 0, 2.75), "#334155", rough=0.6, bevel=0.03)      # base plate
    k.box((1.05, 1.55, 0.78), (0, 0, 3.2), "#1d4ed8", rough=0.35, bevel=0.08, spec=0.6)  # mailbox body
    k.cyl(0.525, 1.55, (0, 0, 3.58), "#1d4ed8", rot=(90, 0, 0), sides=18, rough=0.35, bevel=0.03, spec=0.6)  # curved top
    k.box((0.88, 0.06, 0.66), (0, 0.78, 3.22), "#1e40af", rough=0.35, bevel=0.03)  # front door
    k.box((0.28, 0.1, 0.08), (0, 0.83, 3.45), "#cbd5e1", rough=0.25, bevel=0.02)   # handle
    k.box((0.06, 0.14, 0.68), (0.56, 0.3, 3.65), "#ef4444", rough=0.45, bevel=0.01)  # flag stem
    k.box((0.06, 0.28, 0.22), (0.56, 0.4, 3.92), "#ef4444", rough=0.45, bevel=0.01)  # flag tab


def ceiling_fan(k):
    """Overhead ceiling fan with 4 blades and warm light globe."""
    if _import_gltf(k, ["public/props/ceiling_fan/ceiling_fan_1k.gltf", "public/furniture/kenney_furniture/ceilingFan.glb"], (5.2, 5.2, 1.85), bias=(1.0, 1.0, 0.78)):
        return
    k.cyl(0.32, 0.14, (0, 0, 1.33), "#94a3b8", rough=0.3, spec=0.7)              # ceiling mount
    k.cyl(0.11, 0.85, (0, 0, 0.90), "#cbd5e1", rough=0.25, spec=0.8)             # downrod
    k.cyl(0.58, 0.34, (0, 0, 0.44), "#94a3b8", rough=0.3, bevel=0.04, spec=0.7)  # motor housing
    k.sphere(0.34, (0, 0, 0.16), "#fef3c7", scale=(1.0, 1.0, 0.72), rough=0.2, emit=0.9)  # light globe
    for a in (0, 90, 180, 270):
        rad = math.radians(a)
        k.box((0.55, 2.05, 0.07), (math.sin(rad) * 1.48, math.cos(rad) * 1.48, 0.46),
              "#78350f", rot=(0, 0, -a), rough=0.55, bevel=0.02)


def mirror(k):
    """Eerie glowing cyan-tinted 5-minute-ahead mirror in a dark frame."""
    FRAME = "#1e293b"
    TRIM = "#334155"
    # Stand feet + side posts
    for sx in (-1.45, 1.45):
        k.box((0.28, 1.35, 0.18), (sx, 0, 0.09), FRAME, rough=0.6, bevel=0.04)
        k.box((0.26, 0.32, 5.4), (sx, 0, 2.8), FRAME, rough=0.5, bevel=0.05)
    k.box((3.2, 0.36, 0.34), (0, 0, 0.34), FRAME, rough=0.5, bevel=0.05)        # bottom rail
    k.box((3.2, 0.36, 0.38), (0, 0, 5.42), FRAME, rough=0.5, bevel=0.05)        # top rail
    k.box((2.76, 0.24, 4.78), (0, 0, 2.88), TRIM, rough=0.4, bevel=0.03)        # inner bezel
    # Eerie glowing cyan glass + subtle bright inner glow rim
    k.box((2.52, 0.08, 4.54), (0, 0.10, 2.88), "#22d3ee", rough=0.05, emit=0.55, bevel=0.01, spec=1.0)
    for sx in (-1.21, 1.21):
        k.box((0.06, 0.1, 4.50), (sx, 0.12, 2.88), "#a5f3fc", rough=0.1, emit=1.1, bevel=0.0)
    for sz in (0.64, 5.12):
        k.box((2.48, 0.1, 0.06), (0, 0.12, sz), "#a5f3fc", rough=0.1, emit=1.1, bevel=0.0)


def closet_door(k):
    """Wooden closet door with frame and brass knob."""
    FRAME = "#5c3a1e"
    LEAF = "#85522d"
    PANEL = "#6f4222"
    k.box((3.8, 0.65, 0.32), (0, 0, 6.04), FRAME, rough=0.75, bevel=0.04)        # top lintel
    for sx in (-1.75, 1.75):
        k.box((0.3, 0.65, 6.0), (sx, 0, 3.0), FRAME, rough=0.75, bevel=0.04)     # side jambs
    k.box((3.16, 0.28, 5.86), (0, 0, 2.94), LEAF, rough=0.68, bevel=0.04)        # door leaf
    for sz in (1.55, 4.25):                                                      # raised panels
        k.box((2.2, 0.34, 1.7), (0, 0, sz), PANEL, rough=0.72, bevel=0.04)
    k.sphere(0.18, (1.22, 0.28, 2.85), "#facc15", rough=0.25, spec=0.8)          # brass doorknob
    k.sphere(0.18, (1.22, -0.28, 2.85), "#facc15", rough=0.25, spec=0.8)


# ------------------------------------------------------------------ lighthouse_keeper story props


def logbook(k):
    """Open weathered leather keeper logbook with crossed-out names and uncrossed 'LENA' at bottom."""
    LEATHER = "#4a2c18"
    SPINE = "#2e1a0d"
    PAGE = "#efe2c4"
    EDGE = "#d9c69e"
    INK = "#292524"
    STRIKE = "#991b1b"

    # Weathered leather spine + open covers
    k.box((0.14, 1.16, 0.08), (0, 0, 0.04), SPINE, rough=0.75, bevel=0.02)
    for sx in (-1, 1):
        k.box((0.72, 1.14, 0.05), (sx * 0.38, 0, 0.03), LEATHER, rough=0.72, bevel=0.02)
        k.box((0.66, 1.06, 0.12), (sx * 0.36, 0, 0.115), EDGE, rough=0.88, bevel=0.01)
        k.box((0.64, 1.04, 0.02), (sx * 0.36, 0, 0.18), PAGE, rough=0.9, bevel=0.0)
    k.box((0.08, 1.06, 0.13), (0, 0, 0.12), "#cbb892", rough=0.9, bevel=0.0)    # center gutter shadow
    k.box((0.06, 0.36, 0.015), (-0.06, -0.62, 0.06), "#7f1d1d", rot=(0, 0, 12), rough=0.7, bevel=0.0)  # ribbon

    # Left page: log entries
    k.box((0.46, 0.045, 0.008), (-0.36, 0.42, 0.192), INK, rough=0.8, bevel=0.0)
    for row in range(6):
        ry = 0.26 - row * 0.12
        k.box((0.12, 0.024, 0.006), (-0.54, ry, 0.192), "#57534e", rough=0.8, bevel=0.0)
        k.box((0.32, 0.024, 0.006), (-0.28, ry, 0.192), INK, rough=0.8, bevel=0.0)

    # Right page: column of names, top 5 crossed off in red-ink strikethroughs
    k.box((0.46, 0.04, 0.008), (0.36, 0.44, 0.192), INK, rough=0.8, bevel=0.0)
    for row, w in enumerate((0.34, 0.38, 0.30, 0.36, 0.32)):
        ry = 0.29 - row * 0.125
        k.box((w, 0.028, 0.006), (0.34, ry, 0.192), INK, rough=0.8, bevel=0.0)
        k.box((0.46, 0.018, 0.008), (0.36, ry, 0.195), STRIKE, rot=(0, 0, 2 if row % 2 else -2), rough=0.6, bevel=0.0)

    # Bottom of right page, uncrossed: LENA (crisp block ink strokes)
    ly, lz, t = -0.38, 0.193, 0.018
    # L
    k.box((t, 0.10, 0.008), (0.14, ly, lz), INK, bevel=0.0)
    k.box((0.06, t, 0.008), (0.16, ly - 0.042, lz), INK, bevel=0.0)
    # E
    k.box((t, 0.10, 0.008), (0.24, ly, lz), INK, bevel=0.0)
    for dy in (0.042, 0.0, -0.042):
        k.box((0.06, t, 0.008), (0.26, ly + dy, lz), INK, bevel=0.0)
    # N
    k.box((t, 0.10, 0.008), (0.34, ly, lz), INK, bevel=0.0)
    k.box((t, 0.11, 0.008), (0.37, ly, lz), INK, rot=(0, 0, 26), bevel=0.0)
    k.box((t, 0.10, 0.008), (0.40, ly, lz), INK, bevel=0.0)
    # A
    k.box((t, 0.10, 0.008), (0.46, ly, lz), INK, rot=(0, 0, -12), bevel=0.0)
    k.box((t, 0.10, 0.008), (0.51, ly, lz), INK, rot=(0, 0, 12), bevel=0.0)
    k.box((0.05, t, 0.008), (0.485, ly - 0.01, lz), INK, bevel=0.0)


def oil_lamp(k):
    """Vintage brass & glass lighthouse keeper oil lamp (Poly Haven CC0) with warm glowing flame."""
    if _import_gltf(k, ["public/props/vintage_oil_lamp/vintage_oil_lamp_1k.gltf", "vintage_oil_lamp/vintage_oil_lamp_1k.gltf", "public/props/Lantern_01/Lantern_01_1k.gltf", "oil_lamp.glb", "lantern.glb"], (0.75, 0.75, 1.55)):
        k.sphere(0.09, (0, 0, 0.62), "#ffe082", scale=(0.8, 0.8, 1.35), rough=0.1, emit=2.2)
        return
    BRASS = "#b45309"
    BRASS_DK = "#78350f"
    BRASS_LT = "#d97706"
    # Base reservoir + fill cap
    k.cyl(0.38, 0.10, (0, 0, 0.05), BRASS_DK, sides=20, rough=0.35, spec=0.8)
    k.cyl(0.35, 0.24, (0, 0, 0.20), BRASS, r2=0.31, sides=20, rough=0.3, spec=0.85)
    k.cyl(0.28, 0.08, (0, 0, 0.35), BRASS_LT, sides=20, rough=0.3, spec=0.85)
    k.cyl(0.06, 0.08, (0.22, 0.0, 0.36), BRASS_LT, sides=10, rough=0.3)
    # Glowing amber glass globe + bright flame core
    k.cyl(0.24, 0.56, (0, 0, 0.66), "#fde047", r2=0.22, sides=20, rough=0.15, emit=0.85, bevel=0.02)
    k.sphere(0.11, (0, 0, 0.62), "#ffe082", scale=(0.8, 0.8, 1.4), rough=0.1, emit=2.4)
    # 4 brass cage guards
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        k.cyl(0.024, 0.62, (0.29 * math.cos(r), 0.29 * math.sin(r), 0.66), BRASS_DK, sides=8, rough=0.35)
    # Top vent hood + finial + carrying bail handle
    k.cyl(0.34, 0.07, (0, 0, 0.96), BRASS_DK, sides=20, rough=0.3, spec=0.8)
    k.cyl(0.30, 0.24, (0, 0, 1.10), BRASS, r2=0.14, sides=20, rough=0.3, spec=0.85)
    k.cyl(0.12, 0.09, (0, 0, 1.24), BRASS_LT, sides=16, rough=0.3)
    k.torus(0.27, 0.032, (0, 0, 1.26), BRASS_DK, rot=(90, 0, 0), seg=22, ring=8, rough=0.35)


def matches(k):
    """Red matchbox with slid-out tray and a tiny lit matchstick flame."""
    k.box((0.46, 0.34, 0.14), (0, 0, 0.07), "#b91c1c", rough=0.65, bevel=0.02)        # red outer box
    k.box((0.34, 0.28, 0.15), (0, 0, 0.072), "#facc15", rough=0.6, bevel=0.01)        # yellow label
    k.box((0.47, 0.04, 0.11), (0, 0.17, 0.07), "#292524", rough=0.9, bevel=0.0)       # striker strip
    k.box((0.36, 0.30, 0.11), (0.16, 0, 0.07), "#e7d3b0", rough=0.8, bevel=0.01)      # slid-out tray
    for dy, ang in ((-0.06, 6), (0.04, -4)):
        k.box((0.26, 0.035, 0.035), (0.18, dy, 0.13), "#e5c99b", rot=(0, 0, ang), bevel=0.0)
        k.sphere(0.03, (0.31, dy, 0.13), "#991b1b")
    # Upright lit matchstick + tiny glowing flame
    k.box((0.045, 0.045, 0.42), (-0.04, 0.04, 0.32), "#e5c99b", rot=(8, -10, 0), rough=0.7, bevel=0.008)
    k.sphere(0.038, (-0.08, 0.01, 0.51), "#1c1917", rough=0.9)
    k.sphere(0.068, (-0.08, 0.01, 0.58), "#f97316", scale=(0.8, 0.8, 1.45), rough=0.1, emit=1.8)
    k.sphere(0.038, (-0.08, 0.01, 0.57), "#fef08a", scale=(0.7, 0.7, 1.3), rough=0.1, emit=2.6)


def supply_boat(k):
    """Weathered coastal supply boat with wheelhouse cabin, deck cargo, and warm mast light."""
    if _import_gltf(k, ["public/town/kenney_watercraft/boat-fishing-small.glb", "public/town/kenney_watercraft/boat-tug-a.glb", "supply_boat.glb", "boat.glb"], (5.5, 13.0, 5.2)):
        return
    # Tapered Roblox-style boat hull (stern at y=-5.8, pointed bow at y=+6.3, keel at z=0)
    bm = bmesh.new()
    bot = [bm.verts.new(p) for p in ((-2.0, -5.8, 0.0), (2.0, -5.8, 0.0), (2.35, -1.5, 0.0), (1.85, 2.8, 0.0),
                                     (0.0, 6.3, 0.15), (-1.85, 2.8, 0.0), (-2.35, -1.5, 0.0))]
    top = [bm.verts.new(p) for p in ((-2.4, -6.0, 1.5), (2.4, -6.0, 1.5), (2.75, -1.5, 1.55), (2.25, 2.9, 1.7),
                                     (0.0, 6.7, 2.0), (-2.25, 2.9, 1.7), (-2.75, -1.5, 1.55))]
    n = len(bot)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    k._ob(bm, "#1e293b", (0, 0, 0), (0, 0, 0), 0.55, 0.0, 0.08, False)

    # Wooden deck + upper white bulwark rails
    k.box((4.4, 8.2, 0.12), (0, -1.4, 1.58), "#7c532c", rough=0.82, bevel=0.03)
    k.box((4.9, 0.25, 0.42), (0, -5.9, 1.72), "#e2e8f0", rough=0.6, bevel=0.04)
    for sx in (-1, 1):
        k.box((0.24, 8.6, 0.42), (sx * 2.45, -1.6, 1.74), "#e2e8f0", rough=0.6, bevel=0.04)
        k.box((0.22, 4.4, 0.42), (sx * 1.15, 4.4, 1.92), "#e2e8f0", rot=(0, 0, sx * 27), rough=0.6, bevel=0.04)
        k.box((0.18, 9.2, 0.14), (sx * 2.55, -1.6, 1.28), "#b91c1c", rough=0.55, bevel=0.02)

    # Wheelhouse cabin + glowing amber windows + mast
    k.box((2.9, 3.2, 2.3), (0, 0.6, 2.75), "#f1f5f9", rough=0.6, bevel=0.08)
    k.box((3.25, 3.55, 0.24), (0, 0.6, 3.98), "#334155", rough=0.6, bevel=0.05)
    k.box((2.3, 0.08, 0.72), (0, 2.22, 3.2), "#fde68a", rough=0.15, emit=0.95, bevel=0.01)
    for sx in (-1.47, 1.47):
        k.box((0.08, 1.6, 0.7), (sx, 0.6, 3.2), "#fde68a", rough=0.15, emit=0.85, bevel=0.01)
    k.cyl(0.10, 1.55, (0, 0.5, 4.82), "#475569", sides=10, rough=0.5)
    k.sphere(0.16, (0, 0.5, 5.6), "#fef08a", rough=0.1, emit=2.2)

    # Life preserver + deck crates
    k.torus(0.42, 0.11, (1.55, 0.6, 2.6), "#ea580c", rot=(0, 90, 0), seg=18, ring=8, rough=0.45)
    k.box((1.2, 1.2, 1.0), (-0.85, -3.3, 2.12), "#a16207", rot=(0, 0, 12), rough=0.8, bevel=0.05)
    k.box((0.95, 0.95, 0.85), (0.85, -3.7, 2.04), "#78350f", rot=(0, 0, -18), rough=0.8, bevel=0.05)
    k.cyl(0.42, 1.05, (0.9, -2.2, 2.14), "#475569", sides=14, rough=0.5)


def _beam_cone(k, r0, r1, length, color, strength, alpha):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=28, radius1=r0, radius2=r1, depth=length)
    me = bpy.data.meshes.new(k.name + "_cone")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(S.emit_mat(k.name + "_m", color, strength=strength, alpha=alpha))
    ob = bpy.data.objects.new(k.name + "_beam", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = k.root
    ob.location = (0, length / 2, 0)
    ob.rotation_euler = (math.radians(-90), 0, 0)
    ob.visible_shadow = False
    return ob


def lighthouse_beam(k):
    """Volumetric-look translucent glowing golden light cone extending along +y (sweeps via path)."""
    _beam_cone(k, 0.85, 10.5, 55.0, "#fde047", 0.75, 0.05)
    _beam_cone(k, 0.60, 6.6, 52.0, "#fef08a", 0.95, 0.09)
    _beam_cone(k, 0.35, 3.2, 46.0, "#fff3b0", 1.25, 0.14)
    fl = k.sphere(0.45, (0, 0, 0), "#ffe07a", rough=0.1, emit=1.8)
    fl.visible_shadow = False


def rock_cluster(k):
    """Cluster of dark wet coastal rocks with sea-moss highlights."""
    if _import_gltf(k, ["public/nature/rock_moss_set_01/rock_moss_set_01_1k.gltf", "public/nature/rock_moss_set_02/rock_moss_set_02_1k.gltf", "rock_cluster.glb", "rocks.glb"], (6.5, 5.5, 3.2), bias=(1.0, 1.0, 1.8)):
        return
    WET_DK = "#172026"
    WET_MD = "#222e36"
    WET_LT = "#2f3e48"
    MOSS = "#1e3a2f"
    specs = (
        ((3.0, 2.8, 2.2), (0.0, 0.0, 0.9), (8, -6, 15), WET_DK),
        ((2.2, 2.0, 3.0), (-1.4, -0.5, 1.3), (-12, 14, 38), WET_MD),
        ((2.4, 2.1, 1.8), (1.7, 0.4, 0.75), (6, 10, -25), WET_LT),
        ((1.8, 1.6, 1.4), (0.8, -1.6, 0.6), (-14, -8, 52), WET_DK),
        ((1.6, 1.5, 1.2), (-2.1, 1.2, 0.5), (10, 12, 70), WET_MD),
        ((1.3, 1.2, 0.9), (2.4, -1.1, 0.4), (4, -15, 18), WET_DK),
    )
    for sz, pos, rot, col in specs:
        k.box(sz, pos, col, rot=rot, rough=0.18, bevel=0.35, spec=0.72)
    for pos, r in (((-0.8, -0.2, 1.8), 0.7), ((1.4, 0.3, 1.3), 0.55), ((0.2, -1.2, 1.0), 0.5)):
        k.sphere(r, pos, MOSS, scale=(1.3, 1.0, 0.38), rough=0.35, spec=0.5)


def mist_wisp(k):
    """Translucent pale sea mist clouds hovering above the ground/surf."""
    m_out = S.emit_mat("mist_wisp_out", "#dbeafe", strength=0.28, alpha=0.10)
    m_in = S.emit_mat("mist_wisp_in", "#f1f5f9", strength=0.35, alpha=0.16)
    puffs = (
        ((0.0, 0.0, 1.1), 1.85, (1.8, 1.15, 0.55), m_out),
        ((-1.8, 0.4, 0.95), 1.45, (1.5, 1.1, 0.5), m_out),
        ((1.9, -0.3, 1.0), 1.5, (1.6, 1.05, 0.52), m_out),
        ((0.1, 0.1, 1.15), 1.25, (1.5, 0.9, 0.45), m_in),
        ((-1.1, -0.2, 0.9), 1.0, (1.3, 0.85, 0.42), m_in),
    )
    for pos, r, sc, mat in puffs:
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=r)
        bmesh.ops.scale(bm, vec=sc, verts=bm.verts)
        me = bpy.data.meshes.new(k.name + "_puff")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        ob = bpy.data.objects.new(k.name + "_puff", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = k.root
        ob.location = pos
        ob.visible_shadow = False


def curtain_window(k):
    """Weathered cottage window with heavy curtains drawn tightly shut."""
    FRAME = "#4a301e"
    SILL = "#362113"
    CURTAIN = "#475569"
    PLEAT = "#334155"
    k.box((3.6, 0.48, 0.24), (0, 0, 0.12), SILL, rough=0.8, bevel=0.04)           # window sill
    k.box((3.3, 0.34, 0.22), (0, 0, 4.18), FRAME, rough=0.75, bevel=0.04)         # top frame
    for sx in (-1.52, 1.52):
        k.box((0.24, 0.34, 3.96), (sx, 0, 2.15), FRAME, rough=0.75, bevel=0.04)   # side jambs
    k.box((2.82, 0.08, 3.85), (0, -0.04, 2.15), "#0f172a", rough=0.1, spec=0.9, bevel=0.0)   # dark night glass
    k.box((2.76, 0.06, 3.78), (0, -0.02, 2.15), "#1e3a5f", rough=0.15, emit=0.15, bevel=0.0) # faint moonlight sheen
    # Drawn-shut pleated curtains meeting at center
    for side in (-1, 1):
        for i in range(4):
            cx = side * (0.20 + i * 0.34)
            col = CURTAIN if i % 2 == 0 else PLEAT
            k.box((0.36, 0.18, 3.76), (cx, 0.14 + (0.03 if i % 2 == 0 else -0.01), 2.12), col, rough=0.88, bevel=0.05)
    k.box((0.04, 0.20, 3.76), (0, 0.15, 2.12), "#1e293b", rough=0.9, bevel=0.0)   # center shut seam
    k.cyl(0.065, 3.75, (0, 0.22, 4.08), SILL, rot=(0, 90, 0), sides=12, rough=0.6)  # curtain rod
    for sx in (-1.92, 1.92):
        k.sphere(0.11, (sx, 0.22, 4.08), "#78350f", rough=0.45)


# ------------------------------------------------------------------ lantern_keeper medieval story props


def keeper_lantern(k):
    """Medieval wood-and-iron Keeper's lantern with glowing amber flame core."""
    if not _import_gltf(k, [
        "public/medieval/wooden_lantern_01/wooden_lantern_01_1k.gltf",
        "public/medieval/brass_diya_lantern/brass_diya_lantern_1k.gltf",
        "public/props/Lantern_01/Lantern_01_1k.gltf",
    ], (0.85, 0.85, 1.45), bias=(1.0, 1.0, 1.45)):
        k.cyl(0.28, 0.14, (0, 0, 0.07), "#2c2520", sides=8, rough=0.65)
        k.cyl(0.24, 0.72, (0, 0, 0.50), "#fde047", sides=8, rough=0.15, emit=1.6)
        k.cyl(0.32, 0.14, (0, 0, 0.94), "#2c2520", sides=8, r2=0.10, rough=0.65)
    core = k.sphere(0.15, (0, 0, 0.56), "#fff3b0", scale=(1.0, 1.0, 1.25), rough=0.1, emit=3.2)
    halo = k.sphere(0.23, (0, 0, 0.56), "#ffb703", scale=(1.0, 1.0, 1.35), rough=0.15, emit=1.5)
    core.visible_shadow = halo.visible_shadow = False


def temple_book(k):
    """Ancient leather-bound temple library tome."""
    if _import_gltf(k, [
        "public/props/quaternius/Book1_Closed.glb",
        "public/props/book_encyclopedia_set_01/book_encyclopedia_set_01_1k.gltf",
    ], (1.10, 1.40, 0.28)):
        return
    k.box((1.10, 1.40, 0.26), (0, 0, 0.13), "#4a2c18", rough=0.75, bevel=0.03)
    k.box((0.98, 1.28, 0.20), (0.04, 0, 0.13), "#e8dcc4", rough=0.88, bevel=0.01)


def open_book(k):
    """Open medieval library tome."""
    if _import_gltf(k, ["public/props/quaternius/Book1_Open.glb"], (1.60, 1.20, 0.28)):
        return
    logbook(k)


def scroll(k):
    """Rolled temple parchment scroll."""
    if _import_gltf(k, ["public/props/quaternius/Scroll.glb"], (0.35, 1.35, 0.35)):
        return
    k.cyl(0.14, 1.30, (0, 0, 0.14), "#ead7b0", rot=(90, 0, 0), sides=16, rough=0.85)


def boot_pair(k):
    """Worn leather Keeper boot pair."""
    if _import_gltf(k, [
        "public/medieval/boots_lowpoly/Boots.glb",
        "public/medieval/rubber_boots/rubber_boots_1k.gltf",
    ], (1.10, 1.30, 1.05)):
        return
    for sx in (-0.28, 0.28):
        k.box((0.36, 0.95, 0.32), (sx, 0.08, 0.16), "#4a3222", rough=0.78, bevel=0.08)
        k.cyl(0.18, 0.72, (sx, -0.22, 0.56), "#3b2618", sides=12, rough=0.75)


def boots_ring(k):
    """Fifty-two pairs of worn leather boots arrayed in two solemn rows around the summit fire bowl."""
    before = set(S._all_children(k.root))
    has_mesh = _import_gltf(k, [
        "public/medieval/boots_lowpoly/Boots.glb",
        "public/medieval/rubber_boots/rubber_boots_1k.gltf",
    ], (0.95, 1.20, 0.90))
    if not has_mesh:
        boot_pair(k)
    new_objs = [o for o in S._all_children(k.root) if o not in before]
    tpl_meshes = [o for o in new_objs if o.type == "MESH" and o.data is not None]
    if not tpl_meshes:
        return

    bpy.context.view_layer.update()
    inv_root = k.root.matrix_world.inverted()
    tpl_info = []
    for o in tpl_meshes:
        m_rel = inv_root @ o.matrix_world
        loc, rot_q, sc = m_rel.decompose()
        tpl_info.append((o.data, loc, rot_q.to_euler(), sc))
    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)

    # Dark weathered medieval leather variants instead of bright yellow default GLB color
    leather_mats = [
        S.mat("boot_l_0", "#4f3422", rough=0.76, spec=0.28),
        S.mat("boot_l_1", "#382518", rough=0.80, spec=0.24),
        S.mat("boot_l_2", "#61442c", rough=0.72, spec=0.30),
        S.mat("boot_l_3", "#2b221c", rough=0.82, spec=0.25),
    ]
    mat_meshes = []
    for lm in leather_mats:
        variant = []
        for me, loc, rot_e, sc in tpl_info:
            mc = me.copy()
            mc.materials.clear()
            mc.materials.append(lm)
            variant.append((mc, loc, rot_e, sc))
        mat_meshes.append(variant)

    rng = random.Random(52)
    rings = ((26, 12.6), (26, 14.3))
    pair_idx = 0
    for count, radius in rings:
        for j in range(count):
            ang = (2.0 * math.pi * j / count) + (0.09 if radius > 13.5 else 0.0)
            px = radius * math.cos(ang)
            py = radius * math.sin(ang)
            yaw = ang + math.pi * 0.5 + rng.uniform(-0.16, 0.16)
            holder = bpy.data.objects.new(f"{k.name}_pair_{pair_idx:02d}", None)
            bpy.context.scene.collection.objects.link(holder)
            holder.parent = k.root
            holder.location = (px, py, 0.0)
            holder.rotation_euler = (0.0, 0.0, yaw)
            variant = mat_meshes[pair_idx % len(mat_meshes)]
            for idx, (mc, loc, rot_e, sc) in enumerate(variant):
                ob = bpy.data.objects.new(f"{k.name}_p{pair_idx:02d}_{idx}", mc)
                bpy.context.scene.collection.objects.link(ob)
                ob.parent = holder
                ob.location = loc
                ob.rotation_euler = rot_e
                ob.scale = sc
            pair_idx += 1


def _flame_tongue(k, r, r2, h, loc, color, strength=2.6, alpha=0.45, rot=(0, 0, 0), sides=18):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=sides, radius1=r, radius2=r2, depth=h)
    me = bpy.data.meshes.new(k.name + "_fl")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(S.emit_mat(f"{k.name}_flm_{color}_{int(alpha*100)}", color, strength=strength, alpha=alpha))
    ob = bpy.data.objects.new(k.name + "_fl_ob", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = k.root
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.visible_shadow = False
    return ob


def fire_bowl(k):
    """House-wide carved stone hearth filled with translucent layered flames and glowing embers."""
    _import_gltf(k, [
        "public/medieval/stone_fire_pit/stone_fire_pit_1k.gltf",
        "public/medieval/kenney_graveyard/fire-basket.glb",
    ], (23.5, 23.5, 3.2), bias=(1.0, 1.0, 0.5))
    # Substantial basalt cauldron wall framing the pit
    k.cyl(11.7, 2.0, (0, 0, 1.0), "#1f242e", sides=28, r2=11.1, rough=0.88, bevel=0.08)
    k.torus(11.2, 0.78, (0, 0, 2.02), "#2b3240", seg=28, ring=12, rough=0.84)
    # Glowing ember & magma floor deep inside bowl
    ember = k.cyl(10.1, 0.35, (0, 0, 1.35), "#ff3d00", sides=28, rough=0.25, emit=2.8)
    core_bed = k.cyl(7.8, 0.42, (0, 0, 1.48), "#ff8800", sides=24, rough=0.2, emit=3.4)
    ember.visible_shadow = core_bed.visible_shadow = False

    # Soft translucent nested fire rings & billowing flame plumes (zero opaque cone edges)
    rng = random.Random(108)
    for r0, r1, h, col, st, al in (
        (8.8, 6.4, 3.2, "#ff4d00", 1.8, 0.28),
        (7.2, 4.4, 4.4, "#ff7300", 2.2, 0.34),
        (5.4, 2.6, 5.6, "#ffaa1d", 2.8, 0.42),
        (3.4, 1.1, 6.6, "#ffe17d", 3.4, 0.52),
    ):
        _flame_tongue(k, r0, r1, h, (0, 0, 1.4 + h * 0.44), col, strength=st, alpha=al, sides=24)

    for idx in range(14):
        ang = 2.0 * math.pi * idx / 14.0
        dist = 2.2 + (idx % 3) * 2.1
        fx, fy = dist * math.cos(ang), dist * math.sin(ang)
        fh = 2.8 + (idx % 4) * 0.85
        col = "#ff6a00" if idx % 2 else "#ffb703"
        _flame_tongue(k, 1.9, 0.45, fh, (fx, fy, 1.4 + fh * 0.45), col, strength=2.4, alpha=0.32,
                      rot=(rng.uniform(-12, 12), rng.uniform(-12, 12), 0), sides=16)

    # Rising glowing ember sparks
    for _ in range(22):
        r = rng.uniform(1.0, 8.6)
        ang = rng.uniform(0, 2 * math.pi)
        sp = k.sphere(rng.uniform(0.09, 0.20),
                      (r * math.cos(ang), r * math.sin(ang), rng.uniform(2.6, 7.6)),
                      rng.choice(("#fff3b0", "#ffb703", "#ff6d00")), emit=3.2)
        sp.visible_shadow = False


def _wall_names_tex(path="/tmp/tse_wall_names_v2.png"):
    """Render 1024x1024 dark basalt stone texture scratched with 52 bold chalky Keeper names."""
    if os.path.exists(path):
        return path
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (34, 40, 52))
    rng = random.Random(42)
    px = im.load()
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            v = rng.randint(-8, 8)
            c = (max(0, min(255, 34 + v)), max(0, min(255, 40 + v)), max(0, min(255, 52 + v)))
            px[x, y] = px[min(W - 1, x + 1), y] = px[x, min(H - 1, y + 1)] = px[min(W - 1, x + 1), min(H - 1, y + 1)] = c
    dr = ImageDraw.Draw(im)
    for _ in range(22):
        x0, y0 = rng.randint(0, W), rng.randint(0, H)
        pts = [(x0 + s * 45 + rng.randint(-12, 12), y0 + rng.randint(-18, 18)) for s in range(6)]
        dr.line(pts, fill=(18, 22, 30), width=4)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 30)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 25)
    except Exception:
        font = ImageFont.load_default()
        small = font
    names = [
        "ALDRIC", "MAREN", "ROWAN", "CORIN", "ELARA", "BRAM", "THANE", "SYLVI", "DORIAN", "LYRA",
        "GARETH", "TAMSIN", "VANCE", "IRA", "KAIUS", "FREYA", "TORIN", "NEVE", "SOL", "ORIN",
        "LENA", "CEDRIC", "MAEVE", "ROOK", "HALE", "VERA", "FINN", "CASS", "BARD", "EIRA",
        "JUDE", "NORA", "PIKE", "SAGE", "ALVA", "LOKE", "DAHL", "WREN", "BRYN", "ASHA",
        "TARN", "MOIRA", "FEN", "KEST", "WARD", "SOLEN", "VALE", "TORV", "REED", "KIP",
        "ELLIS", "THORNE",
    ]
    romans = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
              "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX",
              "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII", "XXIX", "XXX",
              "XXXI", "XXXII", "XXXIII", "XXXIV", "XXXV", "XXXVI", "XXXVII", "XXXVIII", "XXXIX", "XL",
              "XLI", "XLII", "XLIII", "XLIV", "XLV", "XLVI", "XLVII", "XLVIII", "XLIX", "L",
              "LI", "LII"]
    rows = 13
    for idx in range(52):
        c, r = idx // rows, idx % rows
        cx = 44 + c * 246
        cy = 50 + r * 67
        dr.text((cx + 2, cy + 2), f"{romans[idx]} {names[idx]}", fill=(12, 14, 18), font=small)
        dr.text((cx, cy), f"{romans[idx]} {names[idx]}", fill=(238, 226, 198), font=small)
    dr.text((220, 938), "FIFTY-TWO KEEPERS  |  LIII  ______", fill=(252, 228, 168), font=font)
    tmp = f"{path}.{os.getpid()}.tmp.png"
    im.save(tmp)
    os.replace(tmp, path)
    return path


def wall_names(k):
    """Cave slate tablet scratched with 52 legible Keeper names + flanking torches."""
    k.box((11.6, 0.72, 6.4), (0, 0, 3.2), "#1f242e", rough=0.88, bevel=0.14)
    tex_path = _wall_names_tex()
    m = bpy.data.materials.new(k.name + "_names_mat")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(tex_path, check_existing=True)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    # Subtle chalk readability boost in dark cavern lighting
    try:
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.25
    except KeyError:
        pass

    bm = bmesh.new()
    v0 = bm.verts.new((-5.4, 0.39, 0.22))
    v1 = bm.verts.new((5.4, 0.39, 0.22))
    v2 = bm.verts.new((5.4, 0.39, 6.08))
    v3 = bm.verts.new((-5.4, 0.39, 6.08))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, co in zip(f.loops, ((1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0))):
        loop[uv].uv = co
    me = bpy.data.meshes.new(k.name + "_slab_face")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(k.name + "_names", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = k.root


def _statue_monument(k, stone_col="#8c929c", trim_col="#5e6572", robe_col="#767d88", metallic=0.0):
    has_ped = _import_gltf(k, [
        "public/medieval/quaternius/Pedestal2.glb",
        "public/medieval/kenney_graveyard/altar-stone.glb",
    ], (3.9, 3.9, 2.9))
    if not has_ped:
        k.box((3.9, 3.9, 0.6), (0, 0, 0.3), stone_col, rough=0.82, bevel=0.08)
        k.box((3.1, 3.1, 2.3), (0, 0, 1.75), trim_col, rough=0.82, bevel=0.08)
    # Keeper statue carved in exact Keeper ritual pose ("chin up, hands cupped" around a tiny flame)
    # Pedestal top z ~ 2.9
    z0 = 2.9
    statue_rough = 0.38 if metallic > 0.3 else 0.78
    # Robed lower body & legs
    for sx in (-0.52, 0.52):
        k.box((0.95, 1.0, 2.0), (sx, 0, z0 + 1.0), robe_col, rough=statue_rough, bevel=0.08)
    # Torso + sculpted stone tunic collar & chest medallion lantern
    k.box((2.0, 1.15, 2.05), (0, 0, z0 + 3.0), stone_col, rough=statue_rough, bevel=0.10)
    k.cyl(0.24, 0.14, (0, 0.62, z0 + 3.35), "#c99a3e", rot=(90, 0, 0), sides=12, rough=0.3)
    # Head tilted upward ("chin up")
    k.box((1.15, 1.15, 1.18), (0, -0.05, z0 + 4.72), stone_col, rot=(14, 0, 0), rough=statue_rough, bevel=0.16)
    k.box((1.24, 1.22, 0.42), (0, -0.10, z0 + 5.20), trim_col, rot=(14, 0, 0), rough=statue_rough, bevel=0.12)
    # Arms reaching forward & cupped together in front (+y)
    for sx in (-1, 1):
        k.box((0.75, 0.78, 1.85), (sx * 1.18, 0.55, z0 + 3.35), robe_col,
              rot=(72, 0, -sx * 18), rough=statue_rough, bevel=0.10)
        k.box((0.52, 0.52, 0.42), (sx * 0.36, 1.55, z0 + 3.30), stone_col,
              rot=(12, 0, -sx * 22), rough=statue_rough, bevel=0.08)
    # Tiny eternal glowing golden flame inside the statue's cupped hands
    fl = k.sphere(0.14, (0, 1.62, z0 + 3.55), "#fff3b0", scale=(0.85, 0.85, 1.5), rough=0.1, emit=3.2)
    halo = k.sphere(0.22, (0, 1.62, z0 + 3.58), "#ffb703", scale=(1.0, 1.0, 1.4), rough=0.15, emit=1.4)
    fl.visible_shadow = halo.visible_shadow = False


def keeper_statue(k):
    """Weathered limestone statue of the last Keeper at the crossroads."""
    _statue_monument(k, stone_col="#949aa3", trim_col="#646b75", robe_col="#7d848f")


def wick_statue(k):
    """Newly forged golden-bronze statue of Wick at the crossroads."""
    _statue_monument(k, stone_col="#c99c4a", trim_col="#8a6526", robe_col="#a87c32", metallic=0.6)


def flower_offering(k):
    """Wildflower bouquets and vases laid at the Keeper statue's feet."""
    if _import_gltf(k, [
        "public/medieval/flower_gazania/flower_gazania_1k.gltf",
        "public/medieval/flower_empodium/flower_empodium_1k.gltf",
        "public/nature/quaternius/Flowers.glb",
    ], (3.0, 3.0, 1.25)):
        return
    for x, y, col in ((-0.7, 0.2, "#fbbf24"), (0.0, -0.3, "#f43f5e"), (0.7, 0.3, "#fef08a"), (-0.2, 0.6, "#c084fc")):
        k.cyl(0.06, 0.55, (x, y, 0.28), "#2f6b3c", sides=8)
        k.sphere(0.28, (x, y, 0.62), col, scale=(1.1, 1.1, 0.7), rough=0.65)


def torch_wall(k):
    """Medieval wall torch sconce with flame."""
    if not _import_gltf(k, ["public/medieval/quaternius/Torch_Wall.glb"], (0.75, 1.20, 2.20)):
        k.box((0.22, 0.5, 0.22), (0, -0.25, 0.9), "#27272a", rough=0.5)
        k.cyl(0.14, 1.5, (0, 0.15, 1.05), "#4a2c18", rot=(-25, 0, 0), sides=10)
    fl = k.sphere(0.22, (0, 0.32, 1.92), "#ff9e2c", scale=(0.8, 0.8, 1.6), rough=0.1, emit=2.8)
    cr = k.sphere(0.13, (0, 0.32, 1.88), "#fff3b0", scale=(0.8, 0.8, 1.5), rough=0.1, emit=3.4)
    fl.visible_shadow = cr.visible_shadow = False


def temple_window(k):
    """Open medieval stone cottage window wall bay with swung wooden shutters (clean air opening)."""
    # Stone wall bay flanking open window aperture (bottom wall, left/right piers, upper lintel)
    k.box((6.2, 0.72, 2.2), (0, 0, 1.1), "#4a5160", rough=0.88, bevel=0.04)
    for sx in (-2.25, 2.25):
        k.box((1.7, 0.72, 3.3), (sx, 0, 3.85), "#4a5160", rough=0.88, bevel=0.04)
    k.box((6.2, 0.72, 1.2), (0, 0, 6.1), "#3e4552", rough=0.88, bevel=0.04)
    # Oak timber window sill, jambs, cross-mullion & swung open shutters
    k.box((3.3, 0.96, 0.24), (0, 0.05, 2.28), "#5a3a24", rough=0.78, bevel=0.03)
    k.box((3.1, 0.82, 0.24), (0, 0.02, 5.48), "#4c301c", rough=0.78, bevel=0.03)
    for sx in (-1.45, 1.45):
        k.box((0.24, 0.82, 3.2), (sx, 0.02, 3.88), "#4c301c", rough=0.78, bevel=0.03)
        # Open wooden shutters folded outward to either side (+y front)
        k.box((1.15, 0.14, 3.0), (sx * 1.38, 0.56, 3.88), "#633f26", rot=(0, 0, sx * 22), rough=0.78, bevel=0.02)
    k.box((0.12, 0.12, 3.1), (0, 0.0, 3.88), "#3a2314", rough=0.8)


def candelabra(k):
    """Tall bronze temple candelabra with warm wax candles."""
    if not _import_gltf(k, [
        "public/medieval/quaternius/Candelabrum_tall.glb",
        "public/medieval/brass_candleholders/brass_candleholders_1k.gltf",
    ], (1.40, 1.40, 4.20)):
        k.cyl(0.55, 0.25, (0, 0, 0.12), "#8a6526", sides=14)
        k.cyl(0.10, 3.6, (0, 0, 1.95), "#a87c32", sides=12)
    for dx in (-0.36, 0.0, 0.36):
        fl = k.sphere(0.09, (dx, 0, 4.05 if dx == 0 else 3.85), "#ffe07a", scale=(0.7, 0.7, 1.6), emit=3.0)
        fl.visible_shadow = False


BUILDERS = {name: fn for name, fn in globals().items() if callable(fn) and name in (
    "controller mug knife soda toothbrush ticket remote remote_floor cookie pizza_slice homework homework_desk lamp "
    "lamp_broken mud cookie_jar plates_broken plate_stack tray pizza_box nest night_light console skateboard bike "
    "swing_set bleachers stairs marker pool_noodle oven_mitt mailbag microphone soccer_ball cereal_bowl wedding_arch "
    "rocking_chair shelf_photo sandbox slide jungle_gym exam_bed medical_cabinet maze_door maze_slab door_leaf "
    "statue_broken puddle fallen_slab map_paper map_stack map_pile pizza_box_open finish_ribbon "
    "pen backpack fries bill_50 jacket watch dog storm_drain clock_tower "
    "mannequin mannequin_hoodie toaster kettle broom oak_tree plastic_arm mailbox ceiling_fan mirror closet_door "
    "logbook oil_lamp matches supply_boat lighthouse_beam rock_cluster mist_wisp curtain_window "
    "keeper_lantern temple_book open_book scroll boot_pair boots_ring fire_bowl wall_names "
    "keeper_statue wick_statue flower_offering torch_wall temple_window candelabra").split()}


def build(name, parent=None):
    k = Kit("prop_" + name)
    BUILDERS[name](k)
    if parent is not None:
        k.root.parent = parent
    return k.root
