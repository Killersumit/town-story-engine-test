"""mountain_trail: high stone switchback climbing toward the summit cave above the kingdom valley."""
import kingdom_kit as KK
from sets import Batch, cutaway, occluder, plane, point


def build(rng, lk):
    m = KK.materials(lk)

    # Far kingdom valley floor & distant mist plane far below (-z = -34)
    plane("mt_valley", -900, -900, 900, 900, -34.0, m["grass"])

    # Miniature kingdom cottage lights dotted far below in the dusk valley
    V = Batch("mt_valley_town")
    KK.mountain_ring(V, m, rng, main_peak_h=95.0)
    for vx, vy in ((-26, -65), (-12, -72), (8, -68), (24, -74), (-34, -84), (18, -88)):
        V.box((vx, vy, -31.8), (6.5, 5.5, 4.4), m["stone_trim"], yaw=12.0)
        V.box((vx, vy + 2.8, -31.5), (1.4, 0.2, 1.4), m["win_warm"])
    V.build()

    # Mountain ridge platform & ascending flagstone switchback trail (stage [-9, -5, 9, 6] flat z=0)
    G = Batch("mt_ledge")
    G.box((0.0, 2.0, -6.0), (36.0, 22.0, 12.0), m["cave_rock"])       # cliff ledge foundation
    G.box((0.0, 0.5, 0.02), (30.0, 12.5, 0.08), m["cobble"])         # worn stone pilgrim trail
    G.box((-11.0, -14.0, -4.5), (26.0, 14.0, 9.0), m["cave_rock"])    # lower ascending approach shelf
    # Ascending stone slope rising toward summit cave entrance at (15, -18, 5.5)
    for step in range(9):
        sx = 8.0 + step * 1.4
        sy = -3.0 - step * 1.8
        sz = 0.55 + step * 0.65
        G.box((sx, sy, sz - 0.5), (6.5, 2.4, 1.0), m["flagstone"], yaw=-28.0)
    # Distant craggy mountain shoulders behind trail (-y flank)
    G.cone((-34.0, -56.0, -12.0), 28.0, 3.5, 48.0, m["mountain"], sides=8, rot=0.4)
    G.cone((36.0, -56.0, -12.0), 30.0, 4.0, 54.0, m["mountain"], sides=9, rot=-0.3)
    # Trail stone cairns & iron torch posts
    for tx, ty, tz in ((-8.2, -5.8, 0.0), (7.8, -5.8, 0.0), (13.0, -12.0, 3.2)):
        G.box((tx, ty, tz + 1.1), (0.65, 0.65, 2.2), m["stone_trim"])
        G.cone((tx, ty, tz + 2.2), 0.34, 0.08, 0.65, m["glow_amber"], sides=10)
        point((tx, ty, tz + 2.6), "#ff9f38", energy=340.0, radius=0.5)
    G.build()

    # Real CC0 boulders, mossy cliff rocks, alpine pines, and summit cave archway above
    sp = KK.ModelSpawner("mt")
    rocks = [
        (["nature/rock_07/rock_07_1k.gltf", "nature/quaternius/Rock_1.glb"], (7.5, 6.2, 4.4), (-13.5, -5.5, -0.3), 18.0),
        (["nature/rock_moss_set_01/rock_moss_set_01_1k.gltf"], (6.8, 5.5, 3.5), (12.0, 7.5, -0.2), -24.0),
        (["nature/rock_moss_set_02/rock_moss_set_02_1k.gltf"], (6.0, 5.2, 3.0), (-12.0, 8.5, -0.2), 45.0),
        (["nature/quaternius/Rock_Moss_1.glb"], (4.5, 4.2, 3.2), (-6.5, -7.2, -0.2), 12.0),
    ]
    for cands, sz, pos, yaw in rocks:
        sp.spawn(cands, sz, pos=pos, yaw=yaw, occlude=True)

    # Stone arch marking the approach to the summit cave above the trail
    sp.spawn(["medieval/quaternius/Arch.glb"], (9.5, 4.2, 11.0), pos=(15.5, -17.0, 4.8), yaw=32.0, occlude=True)
    sp.spawn(["medieval/quaternius/Torch_Wall.glb"], (0.8, 1.2, 2.4), pos=(12.2, -16.2, 7.2), yaw=-148.0)

    KK.pine_grove(sp, [
        (-16.5, -8.5, -0.2, 1.05), (-20.0, 5.0, -0.2, 1.15),
        (16.0, 8.0, -0.2, 0.95), (-11.0, -18.0, -0.4, 1.10),
    ], rng, occlude=True)
