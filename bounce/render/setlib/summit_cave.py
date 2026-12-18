"""summit_cave: dark basalt summit cavern around the house-wide fire bowl (radial cutaways, zero sky leaks)."""
import math

import kingdom_kit as KK
from sets import Batch, cutaway, occluder, point


def build(rng, lk):
    m = KK.materials(lk)

    # Dark cavern basalt floor (large crater chamber centered at (0, -2))
    F = Batch("sc_floor")
    F.cone((0.0, -2.0, -1.2), 38.0, 38.0, 1.2, m["cave_rock"], sides=24)
    F.cone((0.0, -13.5, -0.02), 16.8, 16.8, 0.07, m["slate"], sides=24)   # flat boot-ring slate plinth around hearth
    F.build()

    # Enclosed polygonal rock walls with radial cutaway normals -> solid backdrop from ALL camera angles,
    # automatically opening whichever single wall slice is directly behind the active camera.
    cx0, cy0, rad = 0.0, -2.0, 32.0
    segs = 14
    cave_mouth_seg = 2   # NE entrance gap toward (14, 22) where Wick bursts in
    for i in range(segs):
        ang = 2.0 * math.pi * (i + 0.5) / segs
        nx, ny = math.cos(ang), math.sin(ang)
        wx, wy = cx0 + rad * nx, cy0 + rad * ny
        w_len = 2.0 * rad * math.sin(math.pi / segs) + 3.2
        yaw = math.degrees(ang) + 90.0
        B = Batch(f"sc_wall_{i:02d}")
        if i == cave_mouth_seg:
            # Framed open cave mouth letting cold blue moonlight spill in from the summit ridge
            B.box((wx, wy, 19.0), (w_len, 3.2, 8.0), m["cave_rock"], yaw=yaw)
            point((wx * 0.9, wy * 0.9, 6.5), "#6d9bff", energy=420.0, radius=2.2)
        else:
            B.box((wx, wy, 11.5), (w_len, 3.5, 24.0), m["cave_rock"], yaw=yaw)
            # Inward rock buttress rib for rich silhouette & torch bounce
            B.box((cx0 + (rad - 2.2) * nx, cy0 + (rad - 2.2) * ny, 9.5), (2.4, 2.8, 19.0),
                  m["slate"], yaw=yaw)
        cutaway(B.build(), (cx0 + (rad - 4.0) * nx, cy0 + (rad - 4.0) * ny, 0.0), (-nx, -ny, 0.0))

    # Vaulted dark rock cave ceiling (cut away on high downward shots only)
    R = Batch("sc_ceiling")
    R.cone((cx0, cy0, 22.4), 37.0, 28.0, 2.4, m["cave_rock"], sides=16)
    cutaway(R.build(), (cx0, cy0, 17.5), (0.0, 0.0, -1.0))

    # Real CC0 cave rock formations, ancient basalt temple columns, cave mouth arch & wall torches
    sp = KK.ModelSpawner("sc")
    mouth_ang = 2.0 * math.pi * (cave_mouth_seg + 0.5) / segs
    mx, my = cx0 + 27.5 * math.cos(mouth_ang), cy0 + 27.5 * math.sin(mouth_ang)
    m_arch = sp.spawn(["medieval/quaternius/Arch.glb"], (11.5, 4.5, 13.5),
                      pos=(mx, my, 0.0), yaw=math.degrees(mouth_ang) + 90.0)
    if m_arch:
        cutaway([m_arch], (mx * 0.85, my * 0.85, 0.0), (-math.cos(mouth_ang), -math.sin(mouth_ang), 0.0))

    # Ancient carved columns & craggy rock faces lining back rim of hearth
    for col_ang_deg in (-145, -110, -70, -35, 165, 15):
        ar = math.radians(col_ang_deg)
        rx, ry = cx0 + 24.5 * math.cos(ar), cy0 + 24.5 * math.sin(ar)
        ob = sp.spawn(["medieval/quaternius/Column.glb"], (3.4, 3.4, 15.0),
                      pos=(rx, ry, 0.0), yaw=col_ang_deg + 90.0, occlude=True)
        if ob:
            cutaway([ob], (cx0 + 21.0 * math.cos(ar), cy0 + 21.0 * math.sin(ar), 0.0), (-math.cos(ar), -math.sin(ar), 0.0))

    for rx, ry, yaw, sc in (
        (-19.5, -18.0, 35.0, 1.1), (19.5, -18.0, -35.0, 1.1),
        (-22.0, 4.0, 82.0, 0.95), (21.0, -5.0, -90.0, 1.0),
    ):
        ob = sp.spawn(["medieval/rock_face_01/rock_face_01_1k.gltf", "nature/rock_09/rock_09_1k.gltf"],
                      (9.5 * sc, 5.5 * sc, 10.5 * sc), pos=(rx, ry, 0.0), yaw=yaw)
        if ob:
            nx, ny = rx - cx0, ry - cy0
            ln = max(1e-4, math.hypot(nx, ny))
            cutaway([ob], (rx * 0.82, ry * 0.82, 0.0), (-nx / ln, -ny / ln, 0.0))

    # Warm flickering torch accents + core firelight reflection fill (key warmth from hearth, cool fill from rim)
    for tx, ty, tyaw in ((-16.5, -11.0, 35.0), (16.5, -11.0, -35.0), (-19.0, 6.5, 95.0)):
        ob = sp.spawn(["medieval/quaternius/Torch_Wall.glb"], (0.85, 1.3, 2.4), pos=(tx, ty, 6.5), yaw=tyaw)
        if ob:
            nx, ny = tx - cx0, ty - cy0
            ln = max(1e-4, math.hypot(nx, ny))
            cutaway([ob], (tx * 0.82, ty * 0.82, 0.0), (-nx / ln, -ny / ln, 0.0))
        point((tx * 0.88, ty * 0.88, 7.6), "#ff9436", energy=460.0, radius=0.6)

    # Central hearth bounce lights + warm sconce light grazing left Keeper names wall
    point((0.0, -13.5, 7.2), "#ff7b24", energy=2200.0, radius=3.5)
    point((0.0, 5.0, 8.0), "#ffb05c", energy=650.0, radius=2.5)
    point((-11.5, -1.0, 4.2), "#ffaa4c", energy=420.0, radius=0.8)
