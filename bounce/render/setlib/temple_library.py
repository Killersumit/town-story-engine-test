"""temple_library: solemn stone temple sanctuary and archival library."""
import kingdom_kit as KK
from sets import Batch, cutaway, point


def build(rng, lk):
    m = KK.materials(lk)

    # Flagstone temple hall floor + arched stone piers (no leaks, full cutaways)
    F = Batch("tl_floor")
    F.box((0.0, 0.0, -0.25), (34.0, 28.0, 0.5), m["flagstone"])
    F.box((0.0, -2.9, 0.03), (12.5, 7.6, 0.04), m["wood_planks"])   # woven wood sanctuary inlay
    F.build()

    # Architectural stone shell clipped dynamically per camera direction via cutaway()
    def wall_batch(bname, boxes, p, n):
        B = Batch(bname)
        for pos, sz, mat_key in boxes:
            B.box(pos, sz, m[mat_key])
        cutaway(B.build(), p, n)

    wall_batch("tl_north", [
        ((0.0, -13.8, 7.0), (34.0, 1.0, 14.0), "castle_wall"),
        ((-9.5, -13.1, 7.0), (1.8, 0.8, 14.0), "stone_trim"),
        ((9.5, -13.1, 7.0), (1.8, 0.8, 14.0), "stone_trim"),
    ], (0.0, -12.5, 0.0), (0.0, 1.0, 0.0))

    wall_batch("tl_south", [
        ((0.0, 13.8, 7.0), (34.0, 1.0, 14.0), "castle_wall"),
    ], (0.0, 12.0, 0.0), (0.0, -1.0, 0.0))

    wall_batch("tl_west", [
        ((-16.8, 0.0, 7.0), (1.0, 28.0, 14.0), "castle_wall"),
    ], (-15.0, 0.0, 0.0), (1.0, 0.0, 0.0))

    wall_batch("tl_east", [
        ((16.8, 0.0, 7.0), (1.0, 28.0, 14.0), "castle_wall"),
    ], (15.0, 0.0, 0.0), (-1.0, 0.0, 0.0))

    wall_batch("tl_roof", [
        ((0.0, 0.0, 14.2), (34.5, 28.5, 0.8), "wood_planks"),
        ((0.0, -4.5, 13.4), (33.5, 0.9, 1.1), "wood_planks"),
        ((0.0, 4.5, 13.4), (33.5, 0.9, 1.1), "wood_planks"),
    ], (0.0, 0.0, 12.0), (0.0, 0.0, -1.0))

    # Practical study table + chair matching SURFACES/SEATS["temple_library"]
    sp = KK.ModelSpawner("tl")
    sp.spawn(["furniture/WoodenTable_01/WoodenTable_01_1k.gltf", "furniture/quaternius/Table_RoundLarge.glb"],
             (8.8, 3.4, 3.0), pos=(0.0, -2.9, 0.0), yaw=0.0)
    sp.spawn(["furniture/WoodenChair_01/WoodenChair_01_1k.gltf", "furniture/quaternius/Chair_1.glb"],
             (2.3, 2.3, 3.8), pos=(0.0, -6.8, 0.0), yaw=0.0)

    # Tall medieval oak bookshelves against north & side walls (cutaway matched!)
    north_shelves = []
    for sx in (-12.5, -5.0, 5.0, 12.5):
        ob = sp.spawn(["furniture/wooden_bookshelf_worn/wooden_bookshelf_worn_1k.gltf", "furniture/quaternius/Bookshelf.glb"],
                      (4.6, 2.0, 8.2), pos=(sx, -12.4, 0.0), yaw=0.0, occlude=True)
        if ob:
            north_shelves.append(ob)
    if north_shelves:
        cutaway(north_shelves, (0.0, -11.5, 0.0), (0.0, 1.0, 0.0))

    west_shelves = []
    for sy in (-7.5, 0.0, 7.5):
        ob = sp.spawn(["furniture/quaternius/Bookshelf.glb"], (4.6, 2.0, 8.2), pos=(-15.1, sy, 0.0), yaw=90.0, occlude=True)
        if ob:
            west_shelves.append(ob)
    if west_shelves:
        cutaway(west_shelves, (-14.0, 0.0, 0.0), (1.0, 0.0, 0.0))

    east_shelves = []
    for sy in (-7.5, 0.0, 7.5):
        ob = sp.spawn(["furniture/quaternius/Bookshelf.glb"], (4.6, 2.0, 8.2), pos=(15.1, sy, 0.0), yaw=-90.0, occlude=True)
        if ob:
            east_shelves.append(ob)
    if east_shelves:
        cutaway(east_shelves, (14.0, 0.0, 0.0), (-1.0, 0.0, 0.0))

    # Open stone arched temple window centered on back sanctuary wall + moonlight glow
    moon = Batch("tl_win_glow")
    moon.box((0.0, -13.25, 6.2), (3.4, 0.08, 5.2), m["win_moon"])
    moon.box((-1.8, -13.15, 6.2), (0.36, 0.35, 5.6), m["stone_trim"])
    moon.box((1.8, -13.15, 6.2), (0.36, 0.35, 5.6), m["stone_trim"])
    moon.box((0.0, -13.15, 3.5), (4.0, 0.45, 0.35), m["stone_trim"])
    moon.box((0.0, -13.15, 8.9), (4.0, 0.45, 0.45), m["stone_trim"])
    moon.box((0.0, -13.18, 6.2), (0.14, 0.14, 5.2), m["iron"])
    moon.box((0.0, -13.18, 6.2), (3.3, 0.14, 0.14), m["iron"])
    cutaway(moon.build(), (0.0, -12.5, 0.0), (0.0, 1.0, 0.0))
    point((0.0, -11.5, 6.2), "#88acff", energy=220.0, radius=1.2)

    # Tall bronze candelabra + study books/scrolls + hanging chandelier
    for cx in (-8.0, 8.0):
        sp.spawn(["medieval/quaternius/Candelabrum_tall.glb"], (1.5, 1.5, 4.8), pos=(cx, -9.8, 0.0), yaw=0.0)
        point((cx, -9.8, 4.8), "#ffbb55", energy=340.0, radius=0.5)
    sp.spawn(["medieval/lantern_chandelier_01/lantern_chandelier_01_1k.gltf", "props/Chandelier_01/Chandelier_01_1k.gltf"],
             (4.6, 4.6, 4.0), pos=(0.0, -2.5, 9.5), yaw=0.0)
    point((0.0, -2.5, 8.6), "#ffc46b", energy=520.0, radius=0.9)

    # Books & scrolls arranged neatly on study table + shelf tome stacks
    sp.spawn(["props/quaternius/Book1_Open.glb"], (1.6, 1.2, 0.3), pos=(1.2, -2.7, 3.0), yaw=-18.0)
    sp.spawn(["props/quaternius/Book1_Closed.glb"], (1.1, 1.4, 0.3), pos=(-2.0, -3.1, 3.0), yaw=14.0)
    sp.spawn(["props/quaternius/Book1_Closed.glb"], (1.1, 1.4, 0.3), pos=(-2.1, -3.0, 3.28), yaw=-6.0)
    sp.spawn(["props/quaternius/Scroll.glb"], (0.35, 1.4, 0.35), pos=(2.7, -2.9, 3.0), yaw=42.0)

    shelf_tomes = []
    for sx in (-12.5, -5.0, 5.0, 12.5):
        for sh_z in (2.2, 4.1, 5.9):
            for dx in (-1.2, 0.0, 1.1):
                ob = sp.spawn(["props/quaternius/Book1_Closed.glb"], (0.95, 1.2, 0.32),
                              pos=(sx + dx, -12.3, sh_z), yaw=rng.uniform(-10, 10))
                if ob:
                    shelf_tomes.append(ob)
    if shelf_tomes:
        cutaway(shelf_tomes, (0.0, -11.5, 0.0), (0.0, 1.0, 0.0))
