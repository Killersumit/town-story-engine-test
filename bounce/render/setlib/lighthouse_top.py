"""lighthouse_top: inside the glass-walled octagonal lamp room at the top of the lighthouse (saved set).

Octagonal cutaway iron-framed glass walls (R_in = 12.0, H = 10.5) + conical roof so all camera angles work.
- Stage: [-7.5, -7.5, 7.5, 7.5] on wood/iron deck at z = 0.0
- Fresnel beacon pedestal: centered at (0.0, -3.5, 0.0), glowing golden lamp core at z = 4.0..6.4
- Brass & iron safety railing around the perimeter (R_rail = 10.8) + outer gallery (R_gal = 14.8)
- Dark moonlit ocean plane far below at z = -32.0 + distant rocky island silhouettes
"""
import math

import bpy

import coastal_kit as CK
import sets as S
from sets import Batch, cutaway, plane


R_IN = 12.0
H = 10.5


def build(rng, lk):
    m = CK.materials(lk)
    lights = float(lk.get("lights", 1.0))
    beacon_mat = m["glow_beacon"].copy()

    # Ocean plane far below the tower + distant rocky islands on the horizon
    plane("lt_ocean", -900, -900, 900, 900, -16.0, m["ocean"])

    B_ext = Batch("lt_tower_below")
    # Tower shaft descending beneath the lamp room down to the ocean
    B_ext.cone((0.0, 0.0, -16.0), 14.2, 11.8, 14.8, m["stone"], sides=12)
    # Gallery floor ring & lamp room wooden deck (z = 0.0)
    B_ext.cone((0.0, 0.0, -1.2), 12.0, 15.4, 1.05, m["stone"], sides=12)
    B_ext.cone((0.0, 0.0, -0.15), 12.6, 12.6, 0.15, m["wood_deck"], sides=16)
    # Stairwell hatch & brass coaming at (5.8, -6.2) where keeper climbs up
    B_ext.box((5.8, -6.2, 0.08), (3.2, 2.8, 0.16), m["wood_dark"], yaw=35.0)
    B_ext.box((5.8, -6.2, 0.2), (3.4, 0.25, 0.3), m["iron"], yaw=35.0)
    # Distant dark island ridges around the ocean horizon
    for a_deg, dist, rr, rh in (
        (-130, 125, 22, 10), (-75, 145, 26, 12), (-20, 160, 28, 11),
        (45, 150, 25, 10), (115, 135, 24, 12), (170, 155, 26, 11),
    ):
        rad = math.radians(a_deg)
        CK.rock_cluster(B_ext, rng, math.cos(rad) * dist, math.sin(rad) * dist, -16.0, rr, rr * 0.75, rh, m["rock"], n=4)
    B_ext.build()

    # 8 octagonal cutaway iron-framed glass walls + inner brass/iron safety railing + outer gallery rail
    side_w = 2.0 * R_IN * math.tan(math.pi / 8.0) + 0.35
    rail_w = 2.0 * 10.8 * math.tan(math.pi / 8.0) + 0.15
    gal_w = 2.0 * 14.9 * math.tan(math.pi / 8.0) + 0.2
    for k in range(8):
        ang = -90.0 + k * 45.0
        rad = math.radians(ang)
        cx, cy = R_IN * math.cos(rad), R_IN * math.sin(rad)
        nx, ny = -math.cos(rad), -math.sin(rad)
        wall_yaw = ang + 90.0

        Bw = Batch("lt_wall_%d" % k)
        # Low cast-iron knee-wall + upper iron frame ring
        Bw.box((cx, cy, 0.7), (side_w, 0.45, 1.4), m["iron"], yaw=wall_yaw)
        Bw.box((cx, cy, H - 0.25), (side_w, 0.55, 0.5), m["iron"], yaw=wall_yaw)
        # Corner mullions + mid-mullions + horizontal astragal bars
        for frac in (-0.49, 0.0, 0.49):
            mx, my = cx - ny * (side_w * frac), cy + nx * (side_w * frac)
            Bw.box((mx, my, 1.4 + (H - 1.4) / 2), (0.36 if frac else 0.2, 0.36 if frac else 0.2, H - 1.4),
                   m["iron"], yaw=wall_yaw)
        for hz in (4.5, 7.6):
            Bw.box((cx, cy, hz), (side_w, 0.2, 0.18), m["iron"], yaw=wall_yaw)

        # Inner brass & iron safety railing (r = 10.8)
        rx, ry = 10.8 * math.cos(rad), 10.8 * math.sin(rad)
        Bw.box((rx, ry, 2.95), (rail_w, 0.22, 0.18), m["brass"], yaw=wall_yaw)
        Bw.box((rx, ry, 1.55), (rail_w, 0.14, 0.12), m["iron"], yaw=wall_yaw)
        for frac in (-0.42, -0.14, 0.14, 0.42):
            bx, by = rx - ny * (rail_w * frac), ry + nx * (rail_w * frac)
            Bw.box((bx, by, 1.48), (0.16, 0.16, 2.95), m["iron"])

        # Outer gallery railing (r = 14.9)
        gx, gy = 14.9 * math.cos(rad), 14.9 * math.sin(rad)
        Bw.box((gx, gy, 2.85), (gal_w, 0.2, 0.18), m["iron"], yaw=wall_yaw)
        for frac in (-0.35, 0.0, 0.35):
            bx, by = gx - ny * (gal_w * frac), gy + nx * (gal_w * frac)
            Bw.box((bx, by, 1.4), (0.16, 0.16, 2.9), m["iron"])

        objs = Bw.build()

        # Semi-transparent glass pane (separate non-shadow object so moonlight & beacon shine cleanly)
        Bg = Batch("lt_glass_%d" % k)
        Bg.box((cx, cy, 1.4 + (H - 1.9) / 2), (side_w - 0.3, 0.08, H - 1.9), m["glass_clear"], yaw=wall_yaw)
        objs += Bg.build(shadows=False)

        # Cutaway threshold at inner rail (10.6) so camera never shoots through a rail or wall
        cutaway(objs, (10.6 * math.cos(rad), 10.6 * math.sin(rad), 0.0), (nx, ny, 0.0))

    # Central Fresnel beacon pedestal at (0.0, -4.8, 0.0) — occluder so az=180 reverse shots never clip
    bx, by = 0.0, -4.8
    Bf = Batch("lt_fresnel")
    Bf.cone((bx, by, 0.0), 1.85, 1.55, 0.6, m["iron"], sides=8, rot=math.pi / 8)
    Bf.cone((bx, by, 0.6), 1.45, 1.25, 2.7, m["iron"], sides=8, rot=math.pi / 8)
    Bf.cone((bx, by, 3.3), 1.5, 1.5, 0.4, m["brass"], sides=12)
    # Winding crank / gear box on the side of the pedestal
    Bf.box((bx + 1.45, by, 2.1), (0.55, 0.85, 0.9), m["brass"])
    Bf.cone((bx + 1.82, by, 2.1), 0.52, 0.52, 0.16, m["iron"], sides=10)
    # Glowing golden lamp core + concentric Fresnel brass lens rings
    Bf.cone((bx, by, 3.7), 1.0, 1.0, 2.6, beacon_mat, sides=12)
    for rz in (4.1, 4.75, 5.4, 6.05):
        Bf.cone((bx, by, rz), 1.22, 1.22, 0.14, m["brass"], sides=12)
    for k in range(6):
        a = 2 * math.pi * k / 6
        Bf.box((bx + math.cos(a) * 1.16, by + math.sin(a) * 1.16, 5.0), (0.14, 0.14, 2.6), m["brass"])
    # Brass lamp hood & chimney flue rising into the conical dome
    Bf.cone((bx, by, 6.3), 1.35, 0.5, 1.1, m["brass"], sides=12)
    Bf.cone((bx, by, 7.4), 0.35, 0.35, 3.2, m["iron"], sides=10)
    fresnel_objs = Bf.build()

    # Subtle outer glass drum around the Fresnel core
    Bfg = Batch("lt_fresnel_glass")
    Bfg.cone((bx, by, 3.7), 1.18, 1.18, 2.6, m["glass_clear"], sides=12)
    fresnel_objs += Bfg.build(shadows=False)
    S.occluder(fresnel_objs)

    # Conical iron/copper dome roof (cutaway when camera is above z = H)
    Cr = Batch("lt_roof")
    Cr.cone((0.0, 0.0, H), 13.6, 0.4, 6.2, m["iron"], sides=8, rot=math.pi / 8)
    for k in range(8):
        a = math.radians(-90 + 22.5 + k * 45.0)
        Cr.box((6.5 * math.cos(a), 6.5 * math.sin(a), H + 0.15), (12.8, 0.32, 0.35), m["iron"], yaw=-90 + 22.5 + k * 45.0)
    Cr.cone((0.0, 0.0, H + 6.2), 0.55, 0.08, 2.0, m["brass"], sides=8)
    cutaway(Cr.build(shadows=False), (0.0, 0.0, H), (0.0, 0.0, -1.0))

    # Golden beacon point light (optionally keyframed out/in at storm transition) + cool moonlit face fills
    pt = S.point((bx, by, 5.0), "#ffd26e", 1450.0 * lights, 0.9)
    em_node = next((n for n in beacon_mat.node_tree.nodes if n.type == "EMISSION"), None)
    off_s = lk.get("beacon_off_s")
    on_s = lk.get("beacon_on_s")
    if off_s is not None:
        sc = bpy.context.scene
        fps = sc.render.fps or 24
        f0 = 1 + int(round(float(off_s) * fps))
        for fr, en, st in ((1, 1450.0, 2.4), (max(1, f0 - 2), 1450.0, 2.4), (f0 + 2, 0.0, 0.08)):
            pt.data.energy = en
            pt.data.keyframe_insert("energy", frame=fr)
            if em_node:
                em_node.inputs["Strength"].default_value = st
                em_node.inputs["Strength"].keyframe_insert("default_value", frame=fr)
    elif on_s is not None:
        sc = bpy.context.scene
        fps = sc.render.fps or 24
        f0 = 1 + int(round(float(on_s) * fps))
        for fr, en, st in ((1, 0.0, 0.08), (max(1, f0 - 2), 0.0, 0.08), (f0 + 2, 1450.0, 2.4)):
            pt.data.energy = en
            pt.data.keyframe_insert("energy", frame=fr)
            if em_node:
                em_node.inputs["Strength"].default_value = st
                em_node.inputs["Strength"].keyframe_insert("default_value", frame=fr)
    elif lights < 0.2 and em_node:
        em_node.inputs["Strength"].default_value = 0.08

    CK.night_fill(((-7.0, 9.0, 6.0, 950.0), (7.0, 9.0, 6.0, 950.0), (-7.0, -8.5, 6.5, 800.0), (7.0, -8.5, 6.5, 800.0), (0.0, 3.0, 8.5, 600.0)), scale=max(0.75, lights))
