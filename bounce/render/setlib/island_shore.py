"""island_shore: jagged dark coastal shore with surf, boulders, stairs, and lighthouse tower (saved set).

Stage [-11, -5, 11, 7] on flat dark coastal rock at z=0. Ocean surf & pale sea-foam bands along -y (y < -6),
wet dark boulders on -y and flanks (keeping camera sector (-24..-12, -18..-5) clear), wooden cliff stairs
rising from (5.0, -5.5, 0.0) to (10.2, -16.2, 3.4), and the tall red-and-white striped stone lighthouse
tower on screen-left/back at (11.5, -23.0, 3.4).
"""
import math

import coastal_kit as CK
import sets as S
from sets import Batch, plane


def build(rng, lk):
    m = CK.materials(lk)

    # Vast dark ocean plane across the whole world
    plane("is_ocean", -900, -900, 900, 900, -1.2, m["ocean"])

    G = Batch("is_shore")
    # Main flat rocky shore stage around origin (actors at z = 0.0)
    # Pulled back on -x/-y so dark ocean water & pale seafoam bands show clearly in frame 1 & 4!
    G.box((1.5, 1.5, -0.65), (21.0, 13.0, 1.3), m["rock"])
    G.box((0.0, 16.5, -0.65), (34.0, 18.0, 1.3), m["rock"])
    G.box((0.0, 56.0, -0.65), (120.0, 62.0, 1.3), m["turf"])
    # Stepped rock ledges down into the surf along -y (y = -5.5..-8.5)
    G.box((-1.5, -5.8, -0.85), (15.0, 2.8, 0.9), m["rock"], yaw=6.0)
    G.box((-5.5, -8.2, -1.05), (12.0, 2.6, 0.7), m["rock"], yaw=-10.0)
    # Rocky cliff headland under the lighthouse tower on screen-left/back (+x, -y)
    G.cone((12.0, -22.5, -1.5), 11.5, 7.0, 4.9, m["rock"], sides=9, rot=0.35)
    G.cone((19.5, -18.5, -1.5), 9.0, 5.0, 4.0, m["rock"], sides=8, rot=0.9)
    G.cone((15.5, -13.5, -1.5), 7.0, 3.5, 2.6, m["rock"], sides=7, rot=0.1)

    # Pale sea-foam surf bands lapping along the dark shoreline (-y and -x)
    foam_segs = [
        (-7.5, -9.8, 16.0, 1.1, -10.0),
        (-16.0, -5.5, 14.0, 1.1, 22.0),
        (-28.0, -14.0, 20.0, 1.2, -14.0),
        (1.0, -14.5, 12.0, 0.95, 18.0),
        (24.0, -24.0, 22.0, 1.1, -15.0),
        (-12.0, -24.0, 16.0, 1.0, 5.0),
    ]
    for fx, fy, fw, fd, fyaw in foam_segs:
        G.box((fx, fy, -1.12), (fw, fd, 0.08), m["foam"], yaw=fyaw)

    # Wet dark coastal rocks & tide boulders (-y surf, sides, and distant sea stacks)
    # Note: keep (-24..-12, -18..-5) clear of tall rocks so az=120 ground camera never clips inside a rock!
    boulders = [
        (-11.0, -2.5, 2.4, 2.1, 1.8), (-10.0, -12.5, 2.4, 2.2, 1.5),
        (-4.5, -13.5, 2.2, 2.0, 1.3), (-32.0, -18.0, 5.2, 4.6, 4.2),
        (-30.0, -32.0, 5.5, 4.8, 4.5), (-9.0, -29.0, 3.6, 3.2, 2.6),
        (16.5, -4.5, 3.5, 3.2, 2.8), (22.0, -8.0, 4.5, 4.0, 3.6),
        (27.0, -18.0, 5.2, 4.6, 4.5), (-18.0, 9.0, 4.2, 3.6, 3.4),
        (19.0, 9.0, 4.0, 3.4, 3.2),
        # +y cliff ridge (far behind az=0 camera; fills az=180 reverse shot)
        (-20.0, 32.0, 6.0, 5.0, 5.5), (20.0, 32.0, 6.0, 5.0, 5.5),
        (-9.0, 38.0, 6.5, 5.2, 6.2), (9.0, 38.0, 6.5, 5.2, 6.2),
        (0.0, 42.0, 8.0, 6.0, 7.0),
        # distant sea stacks out in the ocean (-y)
        (-42.0, -56.0, 9.0, 8.0, 10.0), (42.0, -64.0, 10.0, 9.0, 12.0),
        (-12.0, -85.0, 12.0, 10.0, 11.0), (28.0, -110.0, 14.0, 12.0, 14.0),
    ]
    for bx, by, rx, ry, bh in boulders:
        CK.rock_cluster(G, rng, bx, by, -1.2, rx, ry, bh, m["rock"], n=4)
    G.build()

    B = Batch("is_props")
    # Wooden cliff stairs climbing from shore (5.0, -5.5, 0.0) up to lighthouse base (10.2, -16.2, 3.4)
    x0, y0, z0 = 5.0, -5.5, 0.0
    x1, y1, z1 = 10.2, -16.2, 3.4
    stair_yaw = math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90.0
    n_steps = 10
    for k in range(n_steps):
        u = (k + 0.5) / n_steps
        sx = x0 + (x1 - x0) * u
        sy = y0 + (y1 - y0) * u
        sz = z0 + (z1 - z0) * u
        B.box((sx, sy, sz - 0.15), (3.4, 1.25, 0.32), m["wood_deck"], yaw=stair_yaw)
        if k % 2 == 0:
            B.box((sx, sy, sz / 2.0 - 0.2), (2.8, 0.4, max(0.4, sz)), m["wood_dark"], yaw=stair_yaw)
    # Landing deck at top of stairs in front of lighthouse doorway
    B.box((10.6, -17.2, 3.3), (4.4, 2.8, 0.35), m["wood_deck"], yaw=stair_yaw)
    # Wooden stair posts
    for side in (-1.55, 1.55):
        px_off, py_off = CK._rot_xy(side, 0.0, stair_yaw)
        for u in (0.05, 0.5, 0.95):
            px = x0 + (x1 - x0) * u + px_off
            py = y0 + (y1 - y0) * u + py_off
            pz = z0 + (z1 - z0) * u
            B.box((px, py, pz + 1.0), (0.25, 0.25, 2.2), m["wood_dark"])

    is_day = lk.get("name") == "day"
    lg = m["glow_dim"] if is_day else m["glow_warm"]

    # Tall red-and-white striped stone lighthouse tower on screen-left/back (top beacon visible in frame!)
    CK.lighthouse_tower(B, m, 11.5, -23.0, z0=3.4, scale=0.74, door_yaw=22.0, beam_yaw=135.0, beam=False, lights=(not is_day))

    # Dark coastal pines on +y island ridge (reverse shots)
    pine_leaf = S.mat("is_pine", "#132321", 0.9)
    for px, py, ps in ((-16.0, 35.0, 1.6), (16.0, 35.0, 1.6), (-7.0, 44.0, 1.8), (11.0, 46.0, 1.8)):
        S.lowpoly_pine(B, px, py, ps, pine_leaf, m["wood_dark"], rot=rng.uniform(0, 1))
    B.build()

    # Lantern posts placed on solid ground as occluders so they never block reverse shots
    for lx, ly, en in ((3.2, -4.4, 420.0), (-10.5, 24.0, 320.0), (11.5, 24.0, 320.0)):
        Bl = Batch("is_lamp")
        CK.lantern_post(Bl, m, lx, ly, z=0.0, h=5.6, light_energy=(0.0 if is_day else en), glow_mat=lg)
        S.occluder(Bl.build())

    if m["night"] or lk.get("name") == "dusk":
        CK.night_fill()
