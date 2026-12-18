"""lighthouse_room: inside the keeper's octagonal stone watch room (saved set; metadata in lighthouse_room.json).

Octagonal cutaway stone walls (R_in = 16.0, H = 14.5) and timber-beamed ceiling so all camera angles work.
- Desk: x -4.2..4.2, y -4.6..-1.4, top z = 3.1 (propinfo-compatible "desk")
- Chair: (0.0, -6.4, seat z = 1.6, yaw = 0)
- Storm door: back-right diagonal wall (-11.1, -11.1) facing into room
- Shelf with old books: right wall (x = -15.0, y = 0.0)
- Winding wooden stairs: curving along left/back-left walls (+x = 12.5..14.0 -> back-left)
"""
import math

import coastal_kit as CK
import sets as S
from sets import Batch, cutaway, mat, emit_mat, plane


R_IN = 16.0
H = 19.5


def _bookshelf(B, m, rng, x, y, nx, ny):
    """Tall wooden shelf packed with old leather books against a wall with inward normal (nx, ny)."""
    yaw = math.degrees(math.atan2(ny, nx)) - 90.0  # local +Y faces into the room
    # Back & side frame (thin backboard behind shelves so books sit cleanly in front)
    CK._local_box(B, x, y, 0.0, 0.0, -0.60, 4.75, 6.4, 0.25, 9.5, m["wood_dark"], yaw)
    for sx in (-3.05, 3.05):
        CK._local_box(B, x, y, 0.0, sx, 0.12, 4.75, 0.3, 1.7, 9.5, m["wood"], yaw)
    for sz in (0.4, 2.6, 4.8, 7.0, 9.2):
        CK._local_box(B, x, y, 0.0, 0.0, 0.12, sz, 6.2, 1.65, 0.28, m["wood"], yaw)
    # Rows of old books on shelves
    for sz in (0.55, 2.75, 4.95, 7.15):
        bx = -2.65
        while bx < 2.55:
            bw = rng.uniform(0.28, 0.48)
            bh = rng.uniform(1.15, 1.65)
            bm = rng.choice(m["books"])
            CK._local_box(B, x, y, 0.0, bx + bw / 2, 0.22, sz + bh / 2, bw - 0.03, 1.05, bh, bm, yaw)
            bx += bw


def _storm_door(B, m, x, y, nx, ny):
    """Heavy oak storm door with iron strap hinges and brass ring on wall facing (nx, ny)."""
    yaw = math.degrees(math.atan2(ny, nx)) - 90.0
    # Stone threshold + heavy timber frame
    CK._local_box(B, x, y, 0.0, 0.0, 0.2, 0.2, 5.4, 1.4, 0.4, m["rock"], yaw)
    CK._local_box(B, x, y, 0.0, 0.0, 0.15, 4.5, 5.2, 0.6, 9.0, m["wood_dark"], yaw)
    CK._local_box(B, x, y, 0.0, 0.0, 0.32, 4.3, 4.2, 0.35, 8.4, m["wood"], yaw)
    # Plank grooves & heavy iron hinge straps
    for px in (-1.35, -0.45, 0.45, 1.35):
        CK._local_box(B, x, y, 0.0, px, 0.48, 4.3, 0.08, 0.12, 8.2, m["wood_dark"], yaw)
    for hz in (1.6, 4.4, 7.2):
        CK._local_box(B, x, y, 0.0, -0.3, 0.54, hz, 3.4, 0.1, 0.28, m["iron"], yaw)
    # Crossbar & brass ring handle
    CK._local_box(B, x, y, 0.0, 1.35, 0.58, 4.1, 0.35, 0.2, 0.35, m["brass"], yaw)
    # Small high porthole glass in upper door
    CK._local_box(B, x, y, 0.0, 0.0, 0.54, 6.6, 1.25, 0.12, 1.25, m["iron"], yaw)
    CK._local_box(B, x, y, 0.0, 0.0, 0.58, 6.6, 0.85, 0.12, 0.85, m["glass_dark"], yaw)


def _porthole(B, m, x, y, z, nx, ny):
    yaw = math.degrees(math.atan2(ny, nx)) - 90.0
    CK._local_box(B, x, y, z, 0.0, 0.18, 0.0, 3.0, 0.4, 3.0, m["brass"], yaw)
    CK._local_box(B, x, y, z, 0.0, 0.28, 0.0, 2.3, 0.3, 2.3, m["glass_dark"], yaw)
    CK._local_box(B, x, y, z, 0.0, 0.38, 0.0, 2.3, 0.1, 0.14, m["brass"], yaw)
    CK._local_box(B, x, y, z, 0.0, 0.38, 0.0, 0.14, 0.1, 2.3, m["brass"], yaw)


def build(rng, lk):
    m = CK.materials(lk)
    lights = float(lk.get("lights", 1.0))
    lg = m["glow_dim"] if lights < 0.5 else m["glow_warm"]

    # Wide timber plank floor extending past walls so cutaways never reveal a void
    plane("lr_floor", -60, -60, 60, 60, 0.0, m["wood_deck"])

    # 8 octagonal walls: angles -90 (back), -45 (back-left), 0 (left), 45 (front-left), 90 (front), ...
    side_w = 2.0 * R_IN * math.tan(math.pi / 8.0) + 0.9
    for k in range(8):
        ang = -90.0 + k * 45.0
        rad = math.radians(ang)
        cx, cy = R_IN * math.cos(rad), R_IN * math.sin(rad)
        nx, ny = -math.cos(rad), -math.sin(rad)
        wall_yaw = ang + 90.0  # local X tangent, local +Y toward center? Wait: at ang=-90, yaw=0 -> local X along X!
        # Let's place wall box centered slightly outside R_IN so inner face sits at R_IN
        ox, oy = (R_IN + 0.4) * math.cos(rad), (R_IN + 0.4) * math.sin(rad)

        B = Batch("lr_wall_%d" % k)
        # Lower timber wainscoting + upper stone blocks + timber top beam + corner stone pilasters
        B.box((ox, oy, 1.6), (side_w, 0.8, 3.2), m["wood_dark"], yaw=wall_yaw)
        B.box((ox - nx * 0.06, oy - ny * 0.06, 3.25), (side_w, 0.95, 0.28), m["wood"], yaw=wall_yaw)
        B.box((ox, oy, 3.2 + (H - 3.2) / 2), (side_w, 0.8, H - 3.2), m["stone"], yaw=wall_yaw)
        B.box((ox + nx * 0.1, oy + ny * 0.1, H - 0.35), (side_w, 1.0, 0.7), m["wood_dark"], yaw=wall_yaw)
        # Heavy vertical timber/stone pillar on the wall seam
        tx, ty = _tan_pt(cx, cy, nx, ny, side_w * 0.48)
        B.box((tx + nx * 0.25, ty + ny * 0.25, H / 2), (1.1, 1.1, H), m["wood_dark"], yaw=wall_yaw)

        if k == 0:  # back wall (-y): porthole + storm door on back-right + bookshelf on back-left
            _porthole(B, m, 0.0, -R_IN, 9.6, nx, ny)
            _storm_door(B, m, -3.4, -R_IN, nx, ny)
            _bookshelf(B, m, rng, 3.1, -R_IN + 0.85, nx, ny)
            CK.wall_lantern(B, m, 0.0, -R_IN, 13.0, nx, ny, light_energy=240.0 * lights, glow_mat=lg)
        elif k == 7:  # back-right (-x, -y): sea chart & lantern
            tx, ty = _tan_pt(cx, cy, nx, ny, 0.0)
            B.box((tx + nx * 0.18, ty + ny * 0.18, 6.4), (3.8, 0.16, 2.8), m["wood_dark"], yaw=wall_yaw)
            B.box((tx + nx * 0.26, ty + ny * 0.26, 6.4), (3.3, 0.08, 2.3), m["paper"], yaw=wall_yaw)
            lx, ly = _tan_pt(cx, cy, nx, ny, 3.8)
            CK.wall_lantern(B, m, lx, ly, 7.6, nx, ny, light_energy=260.0 * lights, glow_mat=lg)
        elif k == 6:  # right wall (-x): second tall bookshelf with old books
            _bookshelf(B, m, rng, cx + nx * 0.85, cy + ny * 0.85, nx, ny)
        elif k == 1:  # back-left (+x, -y): upper winding wooden stairs + wall lantern
            _stairs_arc(B, m, idx_start=7, idx_end=14)
            lx, ly = _tan_pt(cx, cy, nx, ny, -3.8)
            CK.wall_lantern(B, m, lx, ly, 8.2, nx, ny, light_energy=220.0 * lights, glow_mat=lg)
        elif k == 2:  # left wall (+x): lower winding wooden stairs curving up
            _stairs_arc(B, m, idx_start=0, idx_end=7)
        elif k == 4:  # front wall (+y): porthole + wall lantern (visible on az=180 reverse shots!)
            _porthole(B, m, 0.0, R_IN, 8.8, nx, ny)
            CK.wall_lantern(B, m, -4.2, R_IN, 7.4, nx, ny, light_energy=200.0 * lights, glow_mat=lg)
        elif k == 3:  # front-left (+x, +y): small crate & lantern
            lx, ly = _tan_pt(cx, cy, nx, ny, 2.5)
            CK.wall_lantern(B, m, lx, ly, 7.4, nx, ny, light_energy=180.0 * lights, glow_mat=lg)
        elif k == 5:  # front-right (-x, +y): maritime shelf & barrels
            B.box((cx + nx * 1.2, cy + ny * 1.2, 1.0), (2.2, 1.6, 2.0), m["wood"], yaw=wall_yaw)

        cutaway(B.build(), (cx, cy, 0.0), (nx, ny, 0.0))

    # Keeper's wooden desk (y ~ -3.0, top z = 3.1) + chair behind it (y = -6.4, seat z = 1.6)
    D = Batch("lr_desk")
    D.box((0.0, -3.0, 2.95), (8.4, 3.2, 0.3), m["wood"])
    for dx in (-3.85, 3.85):
        for dy in (-1.65, -4.35):
            D.box((dx, dy, 1.4), (0.42, 0.42, 2.8), m["wood_dark"])
    D.box((0.0, -1.55, 1.9), (7.8, 0.22, 1.8), m["wood_dark"])  # front modesty panel
    # Small brass inkwell / spyglass accent on far corner of desk (center kept clear for logbook/pen)
    D.cone((-3.4, -3.8, 3.1), 0.32, 0.22, 0.45, m["brass"], sides=10)
    D.build()

    # Chair behind desk (y = -6.9, facing +y); registered as occluder so az=180 reverse shots stay clear
    Ch = Batch("lr_chair")
    Ch.box((0.0, -6.9, 1.45), (2.0, 2.0, 0.3), m["wood"])
    for cx_ in (-0.8, 0.8):
        for cy_ in (-6.1, -7.7):
            Ch.box((cx_, cy_, 0.7), (0.26, 0.26, 1.4), m["wood_dark"])
    Ch.box((0.0, -7.8, 2.45), (2.0, 0.25, 1.8), m["wood"])
    S.occluder(Ch.build())

    # Ceiling + radial timber rafters + hanging brass lantern
    C = Batch("lr_ceiling")
    C.box((0.0, 0.0, H + 0.2), (120.0, 120.0, 0.4), m["wood_dark"])
    for k in range(8):
        ang = k * 45.0
        rad = math.radians(ang)
        C.box((8.0 * math.cos(rad), 8.0 * math.sin(rad), H - 0.3), (16.5, 0.65, 0.6), m["wood"], yaw=ang)
    C.cone((0.0, 0.0, H - 0.6), 2.2, 1.8, 0.6, m["stone"], sides=8)
    # Hanging brass lamp over the desk
    C.box((0.0, -3.0, H - 3.6), (0.14, 0.14, 7.2), m["iron"])
    C.cone((0.0, -3.0, H - 7.5), 1.35, 0.45, 0.75, m["brass"], sides=12)
    C.cone((0.0, -3.0, H - 7.95), 0.55, 0.35, 0.5, lg, sides=10)
    cutaway(C.build(shadows=False), (0.0, 0.0, H), (0.0, 0.0, -1.0))

    # Moody warm interior lighting (scales down with lk["lights"] during storm blackout while preserving cool fill)
    S.point((0.0, -3.0, H - 8.4), "#ffd38c", 850.0 * lights, 0.8)
    CK.area_light((0.0, 2.0, H - 0.6), (9.0, 9.0), 460.0 * lights, "#ffe8c8", shadow=False, square=True)
    S.point((0.0, 6.5, 7.5), "#9eb8ff" if lights < 0.5 else "#dbe4ff", max(320.0, 220.0 * lights), 1.4)
    S.point((0.0, -8.0, 7.0), "#ffe0b2", 180.0 * lights, 1.2)
    if lights < 0.5:
        S.point((-3.4, -7.5, 6.5), "#93b4ff", 280.0, 1.8)


def _tan_pt(cx, cy, nx, ny, offset):
    """Move along wall tangent by `offset`."""
    tx, ty = -ny, nx
    return cx + tx * offset, cy + ty * offset


def _stairs_arc(B, m, idx_start, idx_end):
    """Build winding wooden stairs curving along the left (+x) and back-left (+x, -y) wall."""
    # 14 steps sweeping from angle +18 deg (+x, slightly +y) down to -68 deg (+x, -y)
    r_mid = 13.3
    a0, a1 = math.radians(18.0), math.radians(-68.0)
    n_total = 14
    for k in range(idx_start, idx_end):
        u = (k + 0.5) / n_total
        a = a0 + (a1 - a0) * u
        sx, sy = r_mid * math.cos(a), r_mid * math.sin(a)
        sz = 0.6 + k * 0.82
        yaw = math.degrees(a)
        B.box((sx, sy, sz - 0.14), (3.6, 1.45, 0.28), m["wood_deck"], yaw=yaw)
        # Support post down every 2 steps + inner handrail post
        if k % 2 == 0:
            B.box((sx * 0.88, sy * 0.88, sz / 2.0), (0.28, 0.28, sz), m["wood_dark"])
        ix, iy = (r_mid - 1.6) * math.cos(a), (r_mid - 1.6) * math.sin(a)
        B.box((ix, iy, sz + 1.15), (0.22, 0.22, 2.3), m["wood_dark"])
        # Rail segment connecting to next step
        a_next = a0 + (a1 - a0) * ((k + 1.5) / n_total)
        mx = (r_mid - 1.6) * math.cos((a + a_next) / 2)
        my = (r_mid - 1.6) * math.sin((a + a_next) / 2)
        B.box((mx, my, sz + 2.35), (0.22, 1.6, 0.22), m["wood"], yaw=math.degrees((a + a_next) / 2))
