"""Kingdom kit: shared CC0 PBR materials, GLTF asset placer, and mountain scenery for lantern_keeper sets.

Used by bounce/render/setlib/{kingdom_crossroads,temple_library,mountain_trail,summit_cave}.py.
Zero modern/suburban assets — strictly Poly Haven 1K CC0 PBR textures + Quaternius/Kenney/Poly Haven CC0 meshes.
"""
import math
import os
import random

import bpy
from mathutils import Vector

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, hexcol, point, occluder, cutaway, plane

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PUB = os.path.join(ROOT, "assets_ext", "public")
PBR = os.path.join(ROOT, "assets", "textures", "pbr")


def metal_mat(name, color, rough=0.32, metallic=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    return m


def _pbr(name, kind, tile=10.0, tint=None, tint_mix=0.0, rough_mult=0.9, normal_strength=0.72, fallback="#525a68"):
    d = os.path.join(PBR, kind)
    col = os.path.join(d, "diffuse.jpg")
    rgh = os.path.join(d, "rough.jpg")
    nrm = os.path.join(d, "nor_gl.jpg")
    if os.path.exists(col):
        return S.pbr_mat(name, col, rgh, nrm, tile=tile, tint=tint, tint_mix=tint_mix,
                         rough_mult=rough_mult, normal_strength=normal_strength)
    return mat(name, fallback, 0.85)


def materials(lk):
    gold_sky = lk.get("name") == "kingdom_gold" or "#ffd" in str(lk.get("sun", {}).get("color", "")).lower()
    return dict(
        cobble=_pbr("kk_cobble", "cobblestone", tile=12.0, rough_mult=0.92, normal_strength=0.72, fallback="#505561"),
        flagstone=_pbr("kk_flagstone", "flagstone", tile=10.0, rough_mult=0.86, normal_strength=0.68, fallback="#474d59"),
        castle_wall=_pbr("kk_castle_wall", "castle_wall", tile=9.5, rough_mult=0.90, normal_strength=0.76, fallback="#5b606b"),
        cave_rock=_pbr("kk_cave_rock", "cave_rock", tile=11.0, rough_mult=0.84, normal_strength=0.82, fallback="#222834"),
        wood_planks=_pbr("kk_wood", "wood_planks", tile=7.5, rough_mult=0.78, normal_strength=0.66, fallback="#4c3220"),
        grass=_noise_mat("kk_grass", "#2b4d2a", "#3d6636", scale=28.0, rough=0.92, bump=0.20),
        mountain=_noise_mat("kk_mtn", "#303b4f", "#202736", scale=10.0, rough=0.88, bump=0.45, detail=5),
        mountain_far=_noise_mat("kk_mtn_far", "#465573", "#323e57", scale=8.0, rough=0.90, bump=0.30, detail=4),
        dirt=_noise_mat("kk_dirt", "#4b392c", "#382a20", scale=16.0, rough=0.94, bump=0.28, detail=5),
        stone_trim=_noise_mat("kk_trim", "#737b87", "#5a626e", scale=14.0, rough=0.82, bump=0.22),
        slate=_noise_mat("kk_slate", "#1f2530", "#161b24", scale=20.0, rough=0.86, bump=0.25),
        brass=metal_mat("kk_brass", "#d4a348", rough=0.28, metallic=0.88),
        iron=metal_mat("kk_iron", "#20242c", rough=0.45, metallic=0.82),
        glow_warm=emit_mat("kk_glow_warm", "#ffd275" if gold_sky else "#ffbe55", strength=2.6),
        glow_amber=emit_mat("kk_glow_amber", "#ff9124", strength=3.0),
        win_warm=emit_mat("kk_win_warm", "#ffcf70", strength=1.25),
        win_moon=emit_mat("kk_win_moon", "#769ce8", strength=0.65),
    )


def _find_asset(candidates):
    for rel in candidates:
        p = rel if os.path.isabs(rel) else os.path.join(PUB, rel)
        if os.path.exists(p):
            return p
    return None


def _import_normalized(path, target_size):
    """Import a GLB/GLTF once into a detached prototype list [(mesh, materials, loc, rot, scale), ...]."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=path)
    imp = [o for o in bpy.context.selected_objects]
    meshes = [o for o in imp if o.type == "MESH"]
    bpy.context.view_layer.update()
    pts = []
    for o in meshes:
        for v in o.bound_box:
            pts.append(o.matrix_world @ Vector(v))
    if not pts:
        for o in imp:
            bpy.data.objects.remove(o, do_unlink=True)
        return []
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    sz = mx - mn
    cx, cy = (mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0
    sc = min(
        target_size[0] / max(sz.x, 1e-4),
        target_size[1] / max(sz.y, 1e-4),
        target_size[2] / max(sz.z, 1e-4),
    )
    proto = []
    for o in meshes:
        mw = o.matrix_world.copy()
        loc, rot_q, scale_v = mw.decompose()
        rel_loc = (loc - Vector((cx, cy, mn.z))) * sc
        rel_scale = Vector((scale_v.x * sc, scale_v.y * sc, scale_v.z * sc))
        proto.append((o.data, list(o.data.materials), rel_loc, rot_q.to_euler(), rel_scale))
    for o in imp:
        bpy.data.objects.remove(o, do_unlink=True)
    return proto


class ModelSpawner:
    """Caches normalized CC0 GLB/GLTF prototypes and spawns instanced placements with zero redundant loads."""

    def __init__(self, prefix="kk"):
        self.prefix = prefix
        self.cache = {}
        self.count = 0

    def spawn(self, candidates, target_size, pos=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, scale=1.0,
              occlude=False, mat_override=None):
        path = _find_asset(candidates)
        if not path:
            return None
        key = (path, tuple(round(v, 3) for v in target_size))
        if key not in self.cache:
            self.cache[key] = _import_normalized(path, target_size)
        proto = self.cache[key]
        if not proto:
            return None

        self.count += 1
        root = bpy.data.objects.new(f"{self.prefix}_m{self.count}", None)
        bpy.context.scene.collection.objects.link(root)
        root.location = tuple(pos)
        root.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
        root.scale = (scale, scale, scale)
        for idx, (me, mats, rel_loc, rot_e, rel_sc) in enumerate(proto):
            data = me
            if mat_override is not None:
                data = me.copy()
                data.materials.clear()
                data.materials.append(mat_override)
            ob = bpy.data.objects.new(f"{self.prefix}_m{self.count}_{idx}", data)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = root
            ob.location = rel_loc
            ob.rotation_euler = rot_e
            ob.scale = rel_sc
        if occlude:
            occluder([root])
        return root


def mountain_ring(B, m, rng, main_peak_h=78.0):
    """Distant jagged mountain peaks rising beyond the valley (-y & flanks)."""
    peaks = [
        (0.0, -172.0, 64.0, 2.2, main_peak_h, 0.2),       # Central sacred mountain peak
        (-66.0, -178.0, 58.0, 2.8, 62.0, 0.6),
        (68.0, -176.0, 60.0, 2.5, 65.0, -0.4),
        (-136.0, -152.0, 62.0, 3.0, 56.0, 0.9),
        (140.0, -150.0, 62.0, 3.0, 54.0, -0.8),
        (-178.0, -88.0, 56.0, 3.2, 48.0, 0.4),
        (178.0, -84.0, 56.0, 3.2, 46.0, -0.3),
        (-188.0, 12.0, 58.0, 3.5, 42.0, 0.1),
        (188.0, 16.0, 58.0, 3.5, 43.0, -0.5),
    ]
    for px, py, r0, r1, h, rot in peaks:
        mat_p = m["mountain_far"] if py < -145 else m["mountain"]
        B.cone((px, py, -1.5), r0, r1, h, mat_p, sides=8, rot=rot)
        B.cone((px + rng.uniform(-20, 20), py + 22.0, -1.5), r0 * 0.56, r1 * 1.1, h * 0.62,
               m["mountain"], sides=7, rot=rot + 0.55)
        B.cone((px - rng.uniform(-14, 14), py + 12.0, -1.5), r0 * 0.42, r1 * 1.3, h * 0.48,
               mat_p, sides=6, rot=rot - 0.45)


def pine_grove(spawner, points, rng, occlude=False):
    """Place varied Quaternius CC0 pine/common trees at given (x, y, z, scale) tuples."""
    cands = [
        ["nature/quaternius/PineTree_1.glb", "nature/kenney_nature/tree_pineDefaultA.glb"],
        ["nature/quaternius/PineTree_2.glb", "nature/quaternius/CommonTree_1.glb"],
        ["nature/quaternius/CommonTree_1.glb", "nature/quaternius/PineTree_1.glb"],
    ]
    for idx, pt in enumerate(points):
        x, y = pt[0], pt[1]
        z = pt[2] if len(pt) > 2 else 0.0
        sc = pt[3] if len(pt) > 3 else rng.uniform(0.85, 1.25)
        spawner.spawn(cands[idx % len(cands)], (8.0 * sc, 8.0 * sc, 15.0 * sc),
                      pos=(x, y, z), yaw=rng.uniform(0, 360), occlude=occlude)


def lantern_post(B, m, x, y, yaw=0.0, energy=360.0):
    """Tall dark-iron & timber medieval lantern post with glowing warm bulb."""
    yr = math.radians(yaw)
    fx, fy = -math.sin(yr), math.cos(yr)
    B.box((x, y, 3.1), (0.46, 0.46, 6.2), m["iron"], yaw=yaw)
    B.box((x, y, 0.21), (0.76, 0.76, 0.42), m["stone_trim"], yaw=yaw)
    B.box((x + fx * 0.45, y + fy * 0.45, 5.95), (0.42, 1.35, 0.34), m["iron"], yaw=yaw)
    B.box((x + fx * 0.95, y + fy * 0.95, 5.25), (0.64, 0.64, 0.88), m["glow_warm"], yaw=yaw)
    if energy > 0:
        point((x + fx * 0.95, y + fy * 0.95, 5.15), "#ffbb55", energy=energy, radius=0.45)
