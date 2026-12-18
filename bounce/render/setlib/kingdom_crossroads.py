"""kingdom_crossroads: medieval kingdom crossroads square overlooking Mount Solis."""
import kingdom_kit as KK
import sets as S
from sets import Batch, cutaway, occluder, plane, point


def build(rng, lk):
    m = KK.materials(lk)

    # Kingdom valley grass & cobblestone crossroads
    plane("kc_valley", -900, -900, 900, 900, -0.05, m["grass"])

    G = Batch("kc_ground")
    G.box((0.0, 0.0, 0.01), (260.0, 19.0, 0.08), m["cobble"])         # main East-West market road
    G.box((0.0, -10.0, 0.01), (19.0, 220.0, 0.08), m["cobble"])       # North-South road toward mountain
    # Octagonal flagstones under central crossroads statue plinth (prop spot ~ (0, -5.5))
    G.cone((0.0, -5.5, -0.02), 9.6, 9.6, 0.11, m["flagstone"], sides=16)
    G.cone((0.0, -5.5, -0.02), 10.3, 9.9, 0.09, m["stone_trim"], sides=16)
    # Stone curbs along outer road perimeter (gaps at central plaza)
    for sx in (-1, 1):
        G.box((sx * 48.0, -9.8, 0.18), (74.0, 0.8, 0.36), m["stone_trim"])
        G.box((sx * 48.0, 9.8, 0.18), (74.0, 0.8, 0.36), m["stone_trim"])
    KK.mountain_ring(G, m, rng, main_peak_h=86.0)
    G.build()

    # Practical glowing lantern posts framing crossroads
    L = Batch("kc_lanterns")
    for lx, ly, yaw, en in (
        (-10.5, -10.6, 0.0, 380.0), (10.5, -10.6, 0.0, 380.0),
        (-10.5, 10.6, 180.0, 320.0), (10.5, 10.6, 180.0, 320.0),
        (-28.0, -10.6, 0.0, 260.0), (28.0, -10.6, 0.0, 260.0),
    ):
        KK.lantern_post(L, m, lx, ly, yaw=yaw, energy=en)
    L.build()

    sp = KK.ModelSpawner("kc")
    # Background medieval buildings lining -y north side of crossroads (clear center gap for mountain peak!)
    back_buildings = [
        (["medieval/quaternius/House_1.glb"], (14, 14, 15), (-18.0, -19.5, 0.0), 12.0),
        (["medieval/quaternius/Inn.glb"], (18, 16, 17), (-36.0, -21.0, 0.0), -8.0),
        (["medieval/quaternius/Blacksmith.glb"], (16, 15, 15), (18.5, -19.5, 0.0), -14.0),
        (["medieval/quaternius/House_2.glb"], (14, 14, 15), (36.5, -20.5, 0.0), 8.0),
        (["medieval/quaternius/Mill.glb"], (16, 16, 20), (-54.0, -26.0, 0.0), 18.0),
        (["medieval/quaternius/Bell_Tower.glb", "medieval/quaternius/House_1.glb"], (13, 13, 24), (54.0, -25.0, 0.0), -16.0),
    ]
    for cands, sz, pos, yaw in back_buildings:
        sp.spawn(cands, sz, pos=pos, yaw=yaw, occlude=True)

    # Front-flank cottages on +y side (keep |x| < 16 & y 0..32 completely open for az=0 hero shots!)
    front_buildings = [
        (["medieval/quaternius/House_2.glb"], (14, 14, 15), (-23.0, 26.0, 0.0), 172.0),
        (["medieval/quaternius/House_1.glb"], (14, 14, 15), (23.0, 26.0, 0.0), -172.0),
        (["medieval/quaternius/Inn.glb"], (18, 16, 17), (-41.0, 28.0, 0.0), 180.0),
        (["medieval/quaternius/House_2.glb"], (14, 14, 15), (41.0, 28.0, 0.0), 180.0),
    ]
    south_cut = []
    for cands, sz, pos, yaw in front_buildings:
        ob = sp.spawn(cands, sz, pos=pos, yaw=yaw, occlude=True)
        if ob:
            south_cut.append(ob)
    if south_cut:
        cutaway(south_cut, (0.0, 18.0, 0.0), (0.0, -1.0, 0.0))

    # Plaza market stalls, stone well, wooden benches, carts & barrels (strictly CC0 medieval!)
    sp.spawn(["medieval/quaternius/Well.glb"], (5.2, 5.2, 6.2), pos=(-13.5, -6.5, 0.0), yaw=25.0, occlude=True)
    sp.spawn(["medieval/quaternius/MarketStand_1.glb"], (6.2, 4.4, 5.5), pos=(14.5, -6.0, 0.0), yaw=-35.0, occlude=True)
    sp.spawn(["medieval/quaternius/MarketStand_2.glb"], (6.2, 4.4, 5.5), pos=(-25.0, -10.5, 0.0), yaw=10.0, occlude=True)
    sp.spawn(["medieval/quaternius/Bench_1.glb"], (4.2, 1.9, 2.1), pos=(-10.2, 2.5, 0.0), yaw=90.0)
    sp.spawn(["medieval/quaternius/Bench_2.glb", "medieval/quaternius/Bench_1.glb"], (4.2, 1.9, 2.1), pos=(10.2, 2.5, 0.0), yaw=-90.0)
    sp.spawn(["medieval/quaternius/Cart.glb"], (5.8, 3.4, 3.2), pos=(24.0, -11.5, 0.0), yaw=28.0)
    sp.spawn(["medieval/quaternius/Barrel.glb"], (1.4, 1.4, 1.8), pos=(-15.0, -9.8, 0.0), yaw=15.0)
    sp.spawn(["medieval/quaternius/Barrel.glb"], (1.4, 1.4, 1.8), pos=(-16.2, -10.5, 0.0), yaw=-30.0)
    sp.spawn(["medieval/quaternius/Crate.glb"], (1.5, 1.5, 1.5), pos=(16.5, -9.5, 0.0), yaw=12.0)

    # Pine grove framing the town horizon and mountain pass flanks
    KK.pine_grove(sp, [
        (-28.0, -34.0, 0.0, 1.15), (28.0, -34.0, 0.0, 1.10),
        (-15.0, -45.0, 0.0, 1.30), (15.0, -45.0, 0.0, 1.25),
        (-46.0, -38.0, 0.0, 1.40), (46.0, -38.0, 0.0, 1.35),
        (-34.0, 32.0, 0.0, 1.20), (34.0, 32.0, 0.0, 1.25),
    ], rng, occlude=True)

    # Wildflower clusters around outer grass edges
    for fx, fy in ((-12.2, -10.0), (12.2, -10.0), (-8.5, -13.5), (8.5, -13.5)):
        sp.spawn(["nature/quaternius/Flowers.glb"], (2.6, 2.6, 1.2), pos=(fx, fy, 0.0), yaw=rng.uniform(0, 360))
