"""Coastal kit: shared materials and geometry builders for the lighthouse / island sets.

Used by bounce/render/setlib/{island_village,island_shore,lighthouse_room,lighthouse_top}.py.
Pure procedural & CC0 textures (sets.concrete_mat) — never reuses school/suburban assets.
"""
import math

import bpy

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, _brick_mat, tex_mat, hexcol, point


def metal_mat(name, color, rough=0.32, metallic=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    return m


def glass_mat(name="ck_glass", color="#9ecae6", alpha=0.10):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Alpha"].default_value = alpha
    try:
        b.inputs["Specular IOR Level"].default_value = 0.85
    except KeyError:
        pass
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m["no_haze"] = True
    return m


def ocean_mat(name="ck_ocean", c1="#051320", c2="#0c253b"):
    """Dark moonlit sea surface with horizontal wave bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.14
    try:
        b.inputs["Specular IOR Level"].default_value = 0.75
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.04, 0.22, 0.1)  # elongated wave crests along X
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.8
    nz.inputs["Detail"].default_value = 5.0
    nz.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hexcol(c1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = hexcol(c2)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.08
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def materials(lk):
    night = lk.get("name") == "night" or bool(lk.get("night"))
    try:
        stone = _brick_mat("ck_stone", "#4c5563", "#3a414d", "#20252d", scale=0.42)
        stone_light = _brick_mat("ck_stone_l", "#7b8490", "#646d79", "#373d47", scale=0.45)
        cobble = tex_mat("ck_cobble", "concrete", tile=8.0, tint="#28313e", tint_mix=0.55, bright=0.52, rough=0.88, normal=0.65)
    except Exception:
        stone = mat("ck_stone", "#444c59", 0.85)
        stone_light = mat("ck_stone_l", "#717a86", 0.85)
        cobble = mat("ck_cobble", "#363e4a", 0.9)
    return dict(
        night=night,
        stone=stone,
        stone_light=stone_light,
        cobble=cobble,
        slate=_noise_mat("ck_slate", "#27303c", "#1b212b", scale=35.0, rough=0.78, bump=0.25),
        rock=_noise_mat("ck_rock", "#1c222c", "#2d3644", scale=14.0, rough=0.35, speck="#11151b", bump=0.55, detail=6),
        turf=_noise_mat("ck_turf", "#1d2d29", "#273a32", scale=22.0, rough=0.92, bump=0.2),
        wood=_noise_mat("ck_wood", "#69452a", "#4e321d", scale=18.0, rough=0.75, bump=0.2, detail=4),
        wood_deck=_noise_mat("ck_deck", "#784c2c", "#5d3920", scale=12.0, rough=0.62, bump=0.16, detail=3),
        wood_dark=mat("ck_wood_dark", "#382214", 0.72),
        iron=metal_mat("ck_iron", "#212730", rough=0.45, metallic=0.8),
        brass=metal_mat("ck_brass", "#c99a3e", rough=0.28, metallic=0.88),
        lh_red=mat("ck_lh_red", "#b52d26", 0.65),
        lh_white=mat("ck_lh_white", "#dfe5ec", 0.65),
        ocean=ocean_mat(),
        foam=mat("ck_foam", "#a9cadb", 0.65, emit=0.08),
        glow_warm=emit_mat("ck_glow_warm", "#ffbe55", 2.2),
        glow_dim=emit_mat("ck_glow_dim", "#c98a38", 0.35),
        glow_win=emit_mat("ck_glow_win", "#ffb94d", 1.5),
        glow_beacon=emit_mat("ck_glow_beacon", "#ffd466", 2.4),
        beacon_off=emit_mat("ck_beacon_off", "#1e293b", 0.08),
        beam_cone=emit_mat("ck_beam_cone", "#ffea9c", 0.9, alpha=0.055),
        curtain_red=mat("ck_curtain_r", "#6d2626", 0.85),
        curtain_blue=mat("ck_curtain_b", "#29404f", 0.85),
        curtain_tan=mat("ck_curtain_t", "#69543e", 0.85),
        glass_dark=mat("ck_glass_dark", "#132233", 0.12, spec=0.7),
        glass_clear=glass_mat(),
        books=[mat("ck_book_%d" % i, c, 0.65) for i, c in enumerate(("#752620", "#274e3b", "#2a3c5f", "#7a5828", "#4d2f49"))],
        paper=mat("ck_paper", "#e8dbb8", 0.85),
    )


def night_fill(pts=None, scale=1.0):
    """Soft shadowless moonlit fill lights so actor faces stay readable at night."""
    pts = pts or (
        (-8.0, 12.0, 7.5, 1100.0),
        (8.0, 12.0, 7.5, 1100.0),
        (-7.0, -10.0, 7.0, 900.0),
        (7.0, -10.0, 7.0, 900.0),
        (0.0, 4.0, 10.0, 650.0),
    )
    for i, (x, y, z, e) in enumerate(pts):
        L = bpy.data.lights.new("ck_fill_%d" % i, "POINT")
        L.energy = e * scale
        L.color = (0.76, 0.84, 1.0)
        L.shadow_soft_size = 6.5
        L.use_shadow = False
        ob = bpy.data.objects.new("ck_fill_%d" % i, L)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (x, y, z)


def area_light(loc, size, energy, color="#fff6ea", shadow=True, rot=(0.0, 0.0, 0.0), square=False):
    L = bpy.data.lights.new("area", "AREA")
    L.energy = energy
    L.color = hexcol(color)[:3]
    if square:
        L.shape = "SQUARE"
        L.size = size[0]
    else:
        L.shape = "RECTANGLE"
        L.size, L.size_y = size
    L.use_shadow = shadow
    ob = bpy.data.objects.new("area", L)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def _rot_xy(x, y, yaw_deg):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return x * c - y * s, x * s + y * c


def add_gable_roof(B, cx, cy, z0, w, d, ridge_h, material, yaw=0.0):
    """Add a pitched gable roof prism (ridge along local X) into Batch B."""
    hw, hd = w / 2.0, d / 2.0
    local = [
        (-hw, -hd, 0.0), (hw, -hd, 0.0), (hw, hd, 0.0), (-hw, hd, 0.0),
        (-hw, 0.0, ridge_h), (hw, 0.0, ridge_h),
    ]
    vs, fs = B.parts.setdefault(material, ([], []))
    o = len(vs)
    for lx, ly, lz in local:
        rx, ry = _rot_xy(lx, ly, yaw)
        vs.append((cx + rx, cy + ry, z0 + lz))
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
        fs.append(tuple(o + i for i in f))


def _local_box(B, cx, cy, z0, lx, ly, lz, sx, sy, sz, material, yaw=0.0):
    rx, ry = _rot_xy(lx, ly, yaw)
    B.box((cx + rx, cy + ry, z0 + lz), (sx, sy, sz), material, yaw=yaw)


def cottage(B, m, rng, x, y, w=11.0, d=9.0, h=6.5, yaw=0.0, z0=0.0, curtain_m=None):
    """Coastal stone cottage with pitched slate roof, chimney, wood door, and shut-curtain warm windows."""
    cm = curtain_m or rng.choice((m["curtain_red"], m["curtain_blue"], m["curtain_tan"]))
    # Main stone body + foundation plinth
    _local_box(B, x, y, z0, 0, 0, h / 2, w, d, h, m["stone"], yaw)
    _local_box(B, x, y, z0, 0, 0, 0.3, w + 0.4, d + 0.4, 0.6, m["rock"], yaw)
    # Pitched slate roof + overhang eaves + stone chimney
    add_gable_roof(B, x, y, z0 + h, w + 1.2, d + 1.4, 3.6, m["slate"], yaw=yaw)
    _local_box(B, x, y, z0, w * 0.28, -d * 0.18, h + 2.8, 1.4, 1.4, 3.4, m["stone"], yaw)
    _local_box(B, x, y, z0, w * 0.28, -d * 0.18, h + 4.55, 1.7, 1.7, 0.3, m["slate"], yaw)

    # Front (+d/2 local) and back (-d/2 local) facades: wooden door + shut-curtain warm windows
    for side in (1, -1):
        fy = side * (d / 2.0 + 0.08)
        # Heavy wooden door on one side
        dx = -w * 0.26 * side
        _local_box(B, x, y, z0, dx, fy, 2.25, 2.5, 0.22, 4.5, m["wood_dark"], yaw)
        _local_box(B, x, y, z0, dx, fy + side * 0.08, 2.2, 2.0, 0.18, 4.1, m["wood"], yaw)
        _local_box(B, x, y, z0, dx + 0.65 * side, fy + side * 0.2, 2.1, 0.22, 0.12, 0.22, m["brass"], yaw)
        # Warm window with SHUT CURTAINS (warm glow slit peeking around & between two pleated closed panels)
        for wx in (w * 0.22 * side, -w * 0.25 * (-side) if w > 12 else None):
            if wx is None:
                continue
            _local_box(B, x, y, z0, wx, fy, 3.5, 2.8, 0.22, 2.5, m["wood_dark"], yaw)
            _local_box(B, x, y, z0, wx, fy + side * 0.06, 3.5, 2.35, 0.12, 2.05, m["glow_win"], yaw)
            # Two closed curtain panels with thin glowing gap at center & edges
            for px in (-0.56, 0.56):
                _local_box(B, x, y, z0, wx + px, fy + side * 0.14, 3.5, 1.02, 0.14, 1.92, cm, yaw)
                # vertical fabric pleat ridges
                for pr in (-0.26, 0.0, 0.26):
                    _local_box(B, x, y, z0, wx + px + pr, fy + side * 0.21, 3.5, 0.14, 0.08, 1.88, cm, yaw)
            # Dark curtain rod above + wooden sill below
            _local_box(B, x, y, z0, wx, fy + side * 0.22, 4.55, 2.7, 0.18, 0.18, m["iron"], yaw)
            _local_box(B, x, y, z0, wx, fy + side * 0.18, 2.2, 3.0, 0.45, 0.26, m["wood_dark"], yaw)


def lantern_post(B, m, x, y, z=0.0, h=6.0, light_energy=420.0, glow_mat=None):
    """Wooden coastal pier/lane post with iron arm and warm glowing lantern."""
    B.box((x, y, z + h / 2), (0.42, 0.42, h), m["wood_dark"])
    B.box((x, y, z + 0.35), (0.72, 0.72, 0.7), m["stone"])
    B.box((x, y, z + h + 0.15), (0.58, 0.58, 0.25), m["iron"])
    B.box((x, y, z + h + 0.65), (0.76, 0.76, 0.85), glow_mat or m["glow_warm"])
    B.cone((x, y, z + h + 1.05), 0.72, 0.1, 0.5, m["iron"], sides=4, rot=math.pi / 4)
    if light_energy > 0:
        point((x, y, z + h + 0.6), "#ffc266", light_energy, 0.6)


def wall_lantern(B, m, x, y, z, nx, ny, light_energy=260.0, glow_mat=None):
    """Wall-mounted iron lantern protruding along inward normal (nx, ny)."""
    bx, by = x + nx * 0.45, y + ny * 0.45
    B.box((x + nx * 0.22, y + ny * 0.22, z + 0.45), (0.18 + abs(nx) * 0.35, 0.18 + abs(ny) * 0.35, 0.16), m["iron"])
    B.box((bx, by, z), (0.55, 0.55, 0.75), glow_mat or m["glow_warm"])
    B.cone((bx, by, z + 0.38), 0.48, 0.08, 0.35, m["iron"], sides=4, rot=math.pi / 4)
    B.box((bx, by, z - 0.42), (0.45, 0.45, 0.12), m["iron"])
    if light_energy > 0:
        point((bx + nx * 0.2, by + ny * 0.2, z), "#ffc266", light_energy, 0.45)


def rock_cluster(B, rng, x, y, z, rx, ry, h, rock_m, n=5):
    """Cluster of jagged coastal rocks/boulders."""
    for i in range(n):
        ox = rng.uniform(-rx * 0.45, rx * 0.45) if i else 0.0
        oy = rng.uniform(-ry * 0.45, ry * 0.45) if i else 0.0
        sx = rx * rng.uniform(0.55, 1.05)
        sy = ry * rng.uniform(0.55, 1.05)
        sh = h * rng.uniform(0.55, 1.15)
        B.cone((x + ox, y + oy, z), max(sx, sy) * 0.75, max(sx, sy) * 0.32, sh, rock_m,
               sides=rng.choice((5, 6, 7)), rot=rng.uniform(0, math.pi))


def lighthouse_tower(B, m, x, y, z0=0.0, scale=1.0, door_yaw=0.0, beam_yaw=35.0, beam=True, lights=True):
    """Tall red-and-white striped stone lighthouse tower with glowing lantern room, doorway, and light cone."""
    s = scale
    # Stone plinth
    B.cone((x, y, z0), 5.6 * s, 5.2 * s, 2.2 * s, m["stone"], sides=12)
    # 5 tapered striped bands (white / red / white / red / white)
    bands = [
        (2.2, 5.0, 4.5, 5.6, m["lh_white"]),
        (7.8, 4.5, 4.05, 5.6, m["lh_red"]),
        (13.4, 4.05, 3.65, 5.6, m["lh_white"]),
        (19.0, 3.65, 3.25, 5.6, m["lh_red"]),
        (24.6, 3.25, 2.9, 5.4, m["lh_white"]),
    ]
    for bz, r0, r1, bh, mat_b in bands:
        B.cone((x, y, z0 + bz * s), r0 * s, r1 * s, bh * s, mat_b, sides=12)

    # Warm arched doorway at base facing door_yaw (0 = +y)
    dx, dy = _rot_xy(0.0, 5.0 * s, door_yaw)
    B.box((x + dx, y + dy, z0 + 2.3 * s), (2.8 * s, 1.1 * s, 4.6 * s), m["stone"], yaw=door_yaw)
    dx2, dy2 = _rot_xy(0.0, 5.28 * s, door_yaw)
    B.box((x + dx2, y + dy2, z0 + 2.1 * s), (2.0 * s, 0.7 * s, 3.8 * s), m["wood_dark"], yaw=door_yaw)
    dx3, dy3 = _rot_xy(0.0, 5.45 * s, door_yaw)
    B.box((x + dx3, y + dy3, z0 + 3.2 * s), (1.1 * s, 0.5 * s, 1.1 * s), m["glow_warm"], yaw=door_yaw)

    # Small glowing slit windows along tower shaft
    for wz in (10.5, 16.5, 22.5):
        wx, wy = _rot_xy(0.0, (4.3 - (wz - 7.0) * 0.07) * s, door_yaw)
        B.box((x + wx, y + wy, z0 + wz * s), (0.7 * s, 0.6 * s, 1.4 * s), m["glow_win"], yaw=door_yaw)

    # Gallery deck & iron railing
    gz = z0 + 30.0 * s
    B.cone((x, y, gz), 3.0 * s, 4.2 * s, 1.0 * s, m["stone"], sides=12)
    B.cone((x, y, gz + 1.0 * s), 4.2 * s, 4.2 * s, 0.4 * s, m["iron"], sides=12)
    for k in range(12):
        a = 2 * math.pi * k / 12
        px, py = x + math.cos(a) * 3.95 * s, y + math.sin(a) * 3.95 * s
        B.box((px, py, gz + 2.1 * s), (0.22 * s, 0.22 * s, 1.6 * s), m["iron"])
    # Upper rail ring
    for k in range(12):
        a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
        mx = x + math.cos((a0 + a1) / 2) * 3.95 * s
        my = y + math.sin((a0 + a1) / 2) * 3.95 * s
        seg = 2 * 3.95 * s * math.sin(math.pi / 12) + 0.1 * s
        B.box((mx, my, gz + 2.9 * s), (seg, 0.22 * s, 0.22 * s), m["iron"], yaw=math.degrees((a0 + a1) / 2) + 90)

    # Lantern room (glowing golden beacon + vertical iron ribs) + conical roof + finial
    lz = gz + 1.4 * s
    B.cone((x, y, lz), 2.55 * s, 2.55 * s, 4.2 * s, m["glow_beacon"], sides=10)
    for k in range(8):
        a = 2 * math.pi * k / 8
        B.box((x + math.cos(a) * 2.65 * s, y + math.sin(a) * 2.65 * s, lz + 2.1 * s),
              (0.28 * s, 0.28 * s, 4.2 * s), m["iron"])
    B.cone((x, y, lz + 4.2 * s), 3.3 * s, 0.15 * s, 3.2 * s, m["lh_red"], sides=10)
    B.cone((x, y, lz + 7.4 * s), 0.32 * s, 0.05 * s, 1.4 * s, m["brass"], sides=8)

    if lights:
        point((x, y, lz + 2.1 * s), "#ffdc7a", 1600.0 * s, 1.2 * s)
        point((x + dx3, y + dy3, z0 + 3.2 * s), "#ffc060", 350.0 * s, 0.6)

    if beam:
        # Sweeping beacon light cone extending out from the lantern room (built as separate non-shadow object)
        Bm = Batch("lh_beam")
        # Construct cone pointing along +Y then tilted slightly down and rotated by beam_yaw
        r_start, r_end, length = 1.6 * s, 14.0 * s, 70.0 * s
        vs, fs = Bm.parts.setdefault(m["beam_cone"], ([], []))
        sides = 12
        for k in range(sides):
            a = 2 * math.pi * k / sides
            lx0, lz0 = r_start * math.cos(a), r_start * math.sin(a)
            lx1, lz1 = r_end * math.cos(a), r_end * math.sin(a) - 7.5 * s
            rx0, ry0 = _rot_xy(lx0, 2.0 * s, beam_yaw)
            rx1, ry1 = _rot_xy(lx1, length, beam_yaw)
            vs.append((x + rx0, y + ry0, lz + 2.1 * s + lz0))
            vs.append((x + rx1, y + ry1, lz + 2.1 * s + lz1))
        for k in range(sides):
            k2 = (k + 1) % sides
            fs.append((2 * k, 2 * k + 1, 2 * k2 + 1, 2 * k2))
        Bm.build(shadows=False)
