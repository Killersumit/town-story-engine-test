"""island_village: nighttime coastal island village (saved set; metadata in island_village.json).

Cobblestone lane along X (stage [-14, -6, 14, 6]), stone cottages with shut curtains on warm-lit windows,
wooden harbor pier & lantern posts, dark ocean water toward -y, and a distant lighthouse silhouette with
glowing beacon on the rocky headland at (11, -72).
"""
import math

import coastal_kit as CK
import sets as S
from sets import Batch, plane


def build(rng, lk):
    m = CK.materials(lk)

    # Endless dark ocean plane + pale surf foam along the village seawall
    plane("iv_ocean", -900, -900, 900, 900, -1.8, m["ocean"])

    G = Batch("iv_ground")
    # Island peninsula ground under the village (z = 0)
    G.box((0.0, 82.0, -0.9), (240.0, 196.0, 1.8), m["turf"])
    # Rocky coastal seawall along y = -16 and peninsula flanks
    G.box((0.0, -16.4, -0.8), (240.0, 2.2, 1.7), m["rock"])
    for sx in (-120.0, 120.0):
        G.box((sx, 82.0, -0.8), (3.0, 198.0, 1.7), m["rock"])
    # Main cobblestone street along X + pier approach lane
    G.box((0.0, 0.0, 0.02), (220.0, 17.0, 0.08), m["cobble"])
    G.box((0.0, -12.0, 0.02), (9.0, 9.0, 0.08), m["cobble"])
    # Low stone street curbs (with opening at x -4.5..4.5 for pier)
    for cx, w in ((-58.0, 107.0), (58.0, 107.0)):
        G.box((cx, -8.8, 0.22), (w, 0.7, 0.44), m["stone"])
    G.box((0.0, 8.8, 0.22), (220.0, 0.7, 0.44), m["stone"])
    # Seafoam ribbons lapping the seawall and headland
    for fy in (-18.2, -20.5):
        G.box((-45.0, fy, -1.7), (80.0, 0.9, 0.08), m["foam"])
        G.box((45.0, fy, -1.7), (80.0, 0.9, 0.08), m["foam"])
    # Wooden harbor pier extending into the dark sea (-y)
    G.box((0.0, -27.0, 0.0), (7.6, 22.0, 0.35), m["wood_deck"])
    for py in (-19.0, -25.0, -31.0, -37.0):
        for px in (-3.3, 3.3):
            G.box((px, py, -0.5), (0.65, 0.65, 3.2), m["wood_dark"])
    # Distant rocky headland for the lighthouse silhouette
    G.cone((14.0, -76.0, -2.0), 24.0, 15.0, 4.0, m["rock"], sides=10, rot=0.3)
    G.cone((-26.0, -96.0, -2.0), 30.0, 16.0, 5.5, m["rock"], sides=9, rot=0.8)
    G.build()

    B = Batch("iv_village")
    # Cottages on -y side (flanking the central harbor pier opening x -10..10)
    cottages_back = [
        (16.0, -17.5, 11.5, 9.0, 6.4, -4.0, m["curtain_red"]),
        (31.0, -18.5, 12.0, 9.5, 6.8, 6.0, m["curtain_blue"]),
        (48.0, -17.0, 11.0, 9.0, 6.2, -6.0, m["curtain_tan"]),
        (-16.0, -17.5, 11.5, 9.0, 6.4, 5.0, m["curtain_blue"]),
        (-31.5, -18.5, 12.5, 9.5, 6.8, -5.0, m["curtain_red"]),
        (-48.0, -17.0, 11.0, 9.0, 6.2, 8.0, m["curtain_tan"]),
        (36.0, -34.0, 12.0, 9.5, 6.8, -12.0, m["curtain_red"]),
        (-36.0, -34.0, 12.0, 9.5, 6.8, 12.0, m["curtain_blue"]),
    ]
    # Cottages on +y side (keep |x| < 14, y 0..27 clear for az=0 camera; visible in az=180 reverse shots!)
    cottages_front = [
        (-20.0, 17.5, 11.5, 9.0, 6.4, 174.0, m["curtain_tan"]),
        (20.0, 17.5, 11.5, 9.0, 6.4, -174.0, m["curtain_red"]),
        (-36.0, 18.5, 12.0, 9.5, 6.8, 180.0, m["curtain_blue"]),
        (36.0, 18.5, 12.0, 9.5, 6.8, 180.0, m["curtain_tan"]),
        (0.0, 32.5, 13.0, 9.5, 7.0, 180.0, m["curtain_red"]),
        (-16.0, 31.5, 11.5, 9.0, 6.4, 176.0, m["curtain_blue"]),
        (16.0, 31.5, 11.5, 9.0, 6.4, -176.0, m["curtain_tan"]),
    ]
    for cx, cy, cw, cd, ch, cyaw, cm in cottages_back + cottages_front:
        CK.cottage(B, m, rng, cx, cy, w=cw, d=cd, h=ch, yaw=cyaw, curtain_m=cm)

    # Low stone garden walls & wooden crates/barrels along cottage fronts
    for wx in (-24.0, 24.0, -40.0, 40.0):
        B.box((wx, -10.5, 0.75), (8.0, 0.7, 1.5), m["stone"])
        B.box((wx, 11.2, 0.75), (8.0, 0.7, 1.5), m["stone"])
    for bx, by in ((-10.2, -12.2), (10.2, -12.0), (-15.0, 11.8), (15.5, 11.8)):
        B.box((bx, by, 0.7), (1.4, 1.4, 1.4), m["wood"])
        B.cone((bx + 1.5, by + 0.3, 0.0), 0.6, 0.65, 1.5, m["wood_dark"], sides=10)

    is_day = lk.get("name") == "day"
    lg = m["glow_dim"] if is_day else m["glow_warm"]

    # Wooden lantern posts along cobblestone lane & pier (clear of y = +-8.8 curbs)
    for lx, ly, en in (
        (-8.5, -9.5, 420.0), (8.5, -9.5, 420.0),
        (-24.0, -9.5, 320.0), (24.0, -9.5, 320.0),
        (-13.5, 9.6, 380.0), (13.5, 9.6, 380.0),
        (-30.0, 9.6, 280.0), (30.0, 9.6, 280.0),
        (-3.2, -26.0, 320.0), (3.2, -36.5, 320.0),
    ):
        CK.lantern_post(B, m, lx, ly, z=0.0, h=5.8, light_energy=(0.0 if is_day else en), glow_mat=lg)

    # Coastal rocks along seawall & headland
    for rx, ry, rr, rh in (
        (-11.0, -18.5, 3.2, 2.6), (11.5, -18.5, 3.0, 2.5),
        (-25.0, -23.0, 4.5, 3.2), (24.0, -24.0, 4.0, 3.0),
        (5.0, -68.0, 5.5, 4.5), (23.0, -70.0, 5.0, 4.2),
    ):
        CK.rock_cluster(B, rng, rx, ry, -1.8, rr, rr * 0.85, rh, m["rock"], n=4)

    # Distant dark coastal pines behind the village
    pine_leaf = S.mat("iv_pine", "#142422", 0.9)
    for px, py, ps in (
        (-58.0, 14.0, 1.5), (58.0, 14.0, 1.5), (-45.0, 38.0, 1.7), (45.0, 38.0, 1.7),
        (-28.0, 55.0, 1.9), (28.0, 55.0, 1.9), (0.0, 62.0, 2.1),
        (-62.0, -25.0, 1.6), (62.0, -25.0, 1.6),
    ):
        S.lowpoly_pine(B, px, py, ps, pine_leaf, m["wood_dark"], rot=rng.uniform(0, 1))

    # Distant lighthouse silhouette on the headland
    CK.lighthouse_tower(B, m, 11.0, -74.0, z0=1.8, scale=0.72, door_yaw=10.0, beam_yaw=-140.0, beam=(not is_day), lights=(not is_day))

    B.build()
    if m["night"] or lk.get("name") == "dusk":
        CK.night_fill()
