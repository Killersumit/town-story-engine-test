# Public Domain (CC0) 3D Asset Library

All models under `assets_ext/public/` are verified **CC0 / Public Domain** assets downloaded from **Poly Haven** (`gltf/1k`), **Quaternius** (`CC0-1.0` via `trebeljahr/quaternius-showcase`), and **Kenney** (`CC0-1.0` via `shorepine/kenney`, with kit `Textures/` preserved in exact relative paths).

Every model was sequentially imported and verified in headless **Blender 5.3.0** (`--factory-startup`): `meshes > 0`, `0 < polys <= 80,000`, and **`missing_imgs == 0`** (`227/227` verified, `0` failed).

## Summary

- **Total verified models:** 227
- **Wired into `bounce/render/proplib.py`:** 26 prop builders (procedural fallbacks preserved; story-specific `logbook`, `curtain_window`, `lighthouse_beam`, `mist_wisp`, and `mannequin_hoodie` untouched)
- **Categories:** `furniture/`, `props/`, `nature/`, `town/`, `medieval/`

## Wired `proplib.py` Prop Mappings

| `proplib.py` Prop | Asset Path (`assets_ext/...`) | Source | License | Polys | Texture Check |
|---|---|---|---|---:|---|
| `mug` | `public/props/kenney_food/cup-coffee.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cup-coffee.glb) | CC0-1.0 | 108 | `missing_imgs=0` (1 imgs) |
| `knife` | `public/props/kenney_food/cooking-knife.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cooking-knife.glb) | CC0-1.0 | 39 | `missing_imgs=0` (1 imgs) |
| `soda` | `public/props/kenney_food/soda-can.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/soda-can.glb) | CC0-1.0 | 164 | `missing_imgs=0` (1 imgs) |
| `cookie` | `public/props/kenney_food/cookie.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cookie.glb) | CC0-1.0 | 68 | `missing_imgs=0` (1 imgs) |
| `homework, homework_desk` | `public/props/quaternius/Book1_Open.glb` | [Quaternius (rpg_items_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/rpg_items_pack/Book1_Open.glb) | CC0-1.0 | 464 | `missing_imgs=0` (0 imgs) |
| `lamp` | `public/furniture/kenney_furniture/lampRoundFloor.glb` | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/lampRoundFloor.glb) | CC0-1.0 | 76 | `missing_imgs=0` (0 imgs) |
| `pizza_box_open` | `public/props/kenney_food/pizza-box.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/pizza-box.glb) | CC0-1.0 | 84 | `missing_imgs=0` (1 imgs) |
| `skateboard` | `public/props/kenney_mini_skate/skateboard.glb` | [Kenney (mini-skate)](https://github.com/shorepine/kenney/blob/main/3d/mini-skate/skateboard.glb) | CC0-1.0 | 240 | `missing_imgs=0` (1 imgs) |
| `stairs` | `public/town/kenney_building/stairs-sides.glb` | [Kenney (building)](https://github.com/shorepine/kenney/blob/main/3d/building/stairs-sides.glb) | CC0-1.0 | 152 | `missing_imgs=0` (1 imgs) |
| `soccer_ball` | `public/props/dirty_football/dirty_football_1k.gltf` | [Poly Haven](https://polyhaven.com/a/dirty_football) | CC0 | 19,998 | `missing_imgs=0` (3 imgs) |
| `cereal_bowl` | `public/props/kenney_food/bowl-cereal.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/bowl-cereal.glb) | CC0-1.0 | 120 | `missing_imgs=0` (1 imgs) |
| `rocking_chair` | `public/furniture/Rockingchair_01/Rockingchair_01_1k.gltf` | [Poly Haven](https://polyhaven.com/a/Rockingchair_01) | CC0 | 11,866 | `missing_imgs=0` (3 imgs) |
| `backpack` | `public/props/quaternius/Backpack.glb` | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Backpack.glb) | CC0-1.0 | 1,748 | `missing_imgs=0` (0 imgs) |
| `fries` | `public/props/kenney_food/fries.glb` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/fries.glb) | CC0-1.0 | 564 | `missing_imgs=0` (1 imgs) |
| `watch` | `public/props/digital_wrist_watch/digital_wrist_watch_1k.gltf` | [Poly Haven](https://polyhaven.com/a/digital_wrist_watch) | CC0 | 10,390 | `missing_imgs=0` (3 imgs) |
| `dog (primary)` | `public/nature/quaternius/ShibaInu.glb` | [Quaternius (animals_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/animals_pack/ShibaInu.glb) | CC0-1.0 | 2,030 | `missing_imgs=0` (0 imgs) |
| `dog (fallback)` | `public/nature/kenney_cube_pets/animal-dog.glb` | [Kenney (cube-pets)](https://github.com/shorepine/kenney/blob/main/3d/cube-pets/animal-dog.glb) | CC0-1.0 | 490 | `missing_imgs=0` (1 imgs) |
| `storm_drain` | `public/town/water_manhole_cover/water_manhole_cover_1k.gltf` | [Poly Haven](https://polyhaven.com/a/water_manhole_cover) | CC0 | 6,301 | `missing_imgs=0` (3 imgs) |
| `toaster` | `public/furniture/kenney_furniture/toaster.glb` | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/toaster.glb) | CC0-1.0 | 220 | `missing_imgs=0` (0 imgs) |
| `kettle` | `public/props/vintage_electric_kettle/vintage_electric_kettle_1k.gltf` | [Poly Haven](https://polyhaven.com/a/vintage_electric_kettle) | CC0 | 14,838 | `missing_imgs=0` (3 imgs) |
| `broom` | `public/props/wooden_broom/wooden_broom_1k.gltf` | [Poly Haven](https://polyhaven.com/a/wooden_broom) | CC0 | 14,258 | `missing_imgs=0` (4 imgs) |
| `oak_tree (primary)` | `public/nature/quaternius/CommonTree_1.glb` | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/CommonTree_1.glb) | CC0-1.0 | 2,888 | `missing_imgs=0` (0 imgs) |
| `oak_tree (fallback)` | `public/nature/kenney_nature/tree_oak.glb` | [Kenney (nature)](https://github.com/shorepine/kenney/blob/main/3d/nature/tree_oak.glb) | CC0-1.0 | 196 | `missing_imgs=0` (0 imgs) |
| `ceiling_fan (primary)` | `public/props/ceiling_fan/ceiling_fan_1k.gltf` | [Poly Haven](https://polyhaven.com/a/ceiling_fan) | CC0 | 16,356 | `missing_imgs=0` (5 imgs) |
| `ceiling_fan (fallback)` | `public/furniture/kenney_furniture/ceilingFan.glb` | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/ceilingFan.glb) | CC0-1.0 | 214 | `missing_imgs=0` (0 imgs) |
| `oil_lamp (primary)` | `public/props/vintage_oil_lamp/vintage_oil_lamp_1k.gltf` | [Poly Haven](https://polyhaven.com/a/vintage_oil_lamp) | CC0 | 7,208 | `missing_imgs=0` (7 imgs) |
| `oil_lamp (fallback)` | `public/props/Lantern_01/Lantern_01_1k.gltf` | [Poly Haven](https://polyhaven.com/a/Lantern_01) | CC0 | 33,902 | `missing_imgs=0` (3 imgs) |
| `supply_boat (primary)` | `public/town/kenney_watercraft/boat-fishing-small.glb` | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/boat-fishing-small.glb) | CC0-1.0 | 237 | `missing_imgs=0` (1 imgs) |
| `supply_boat (fallback)` | `public/town/kenney_watercraft/boat-tug-a.glb` | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/boat-tug-a.glb) | CC0-1.0 | 471 | `missing_imgs=0` (1 imgs) |
| `rock_cluster (primary)` | `public/nature/rock_moss_set_01/rock_moss_set_01_1k.gltf` | [Poly Haven](https://polyhaven.com/a/rock_moss_set_01) | CC0 | 63,127 | `missing_imgs=0` (3 imgs) |
| `rock_cluster (fallback)` | `public/nature/rock_moss_set_02/rock_moss_set_02_1k.gltf` | [Poly Haven](https://polyhaven.com/a/rock_moss_set_02) | CC0 | 57,647 | `missing_imgs=0` (3 imgs) |

## Full Asset Catalog by Category

### `furniture/` (46 models)

| Filename (`assets_ext/...`) | `proplib` Prop | Source | License | Polys | Texture Check |
|---|---|---|---|---:|---|
| `public/furniture/ArmChair_01/ArmChair_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/ArmChair_01) | CC0 | 5,626 | `missing_imgs=0` (3 imgs) |
| `public/furniture/ClassicNightstand_01/ClassicNightstand_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/ClassicNightstand_01) | CC0 | 2,002 | `missing_imgs=0` (3 imgs) |
| `public/furniture/CoffeeTable_01/CoffeeTable_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/CoffeeTable_01) | CC0 | 10,404 | `missing_imgs=0` (3 imgs) |
| `public/furniture/GothicBed_01/GothicBed_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/GothicBed_01) | CC0 | 18,745 | `missing_imgs=0` (3 imgs) |
| `public/furniture/Rockingchair_01/Rockingchair_01_1k.gltf` | `rocking_chair` | [Poly Haven](https://polyhaven.com/a/Rockingchair_01) | CC0 | 11,866 | `missing_imgs=0` (3 imgs) |
| `public/furniture/SchoolChair_01/SchoolChair_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/SchoolChair_01) | CC0 | 5,072 | `missing_imgs=0` (3 imgs) |
| `public/furniture/SchoolDesk_01/SchoolDesk_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/SchoolDesk_01) | CC0 | 4,162 | `missing_imgs=0` (3 imgs) |
| `public/furniture/Sofa_01/Sofa_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/Sofa_01) | CC0 | 4,101 | `missing_imgs=0` (3 imgs) |
| `public/furniture/WoodenChair_01/WoodenChair_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/WoodenChair_01) | CC0 | 19,992 | `missing_imgs=0` (3 imgs) |
| `public/furniture/WoodenTable_01/WoodenTable_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/WoodenTable_01) | CC0 | 952 | `missing_imgs=0` (3 imgs) |
| `public/furniture/WoodenTable_02/WoodenTable_02_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/WoodenTable_02) | CC0 | 1,514 | `missing_imgs=0` (3 imgs) |
| `public/furniture/dining_table/dining_table_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/dining_table) | CC0 | 1,048 | `missing_imgs=0` (3 imgs) |
| `public/furniture/kenney_furniture/bedSingle.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/bedSingle.glb) | CC0-1.0 | 214 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/bench.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/bench.glb) | CC0-1.0 | 170 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/bookcaseOpen.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/bookcaseOpen.glb) | CC0-1.0 | 320 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/cabinetTelevision.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/cabinetTelevision.glb) | CC0-1.0 | 154 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/ceilingFan.glb` | `ceiling_fan (fallback)` | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/ceilingFan.glb) | CC0-1.0 | 214 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/chair.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/chair.glb) | CC0-1.0 | 170 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/chairDesk.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/chairDesk.glb) | CC0-1.0 | 588 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/desk.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/desk.glb) | CC0-1.0 | 198 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/lampRoundFloor.glb` | `lamp` | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/lampRoundFloor.glb) | CC0-1.0 | 76 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/lampRoundTable.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/lampRoundTable.glb) | CC0-1.0 | 76 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/loungeSofa.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/loungeSofa.glb) | CC0-1.0 | 128 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/table.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/table.glb) | CC0-1.0 | 120 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/toaster.glb` | `toaster` | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/toaster.glb) | CC0-1.0 | 220 | `missing_imgs=0` (0 imgs) |
| `public/furniture/kenney_furniture/trashcan.glb` | — (library) | [Kenney (furniture)](https://github.com/shorepine/kenney/blob/main/3d/furniture/trashcan.glb) | CC0-1.0 | 68 | `missing_imgs=0` (0 imgs) |
| `public/furniture/ornate_mirror_01/ornate_mirror_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/ornate_mirror_01) | CC0 | 14,246 | `missing_imgs=0` (3 imgs) |
| `public/furniture/painted_wooden_bench/painted_wooden_bench_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/painted_wooden_bench) | CC0 | 630 | `missing_imgs=0` (3 imgs) |
| `public/furniture/painted_wooden_chair_01/painted_wooden_chair_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/painted_wooden_chair_01) | CC0 | 724 | `missing_imgs=0` (3 imgs) |
| `public/furniture/quaternius/Bathroom_Sink.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Bathroom_Sink.glb) | CC0-1.0 | 350 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Bathroom_Toilet.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Bathroom_Toilet.glb) | CC0-1.0 | 402 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Bed_King.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Bed_King.glb) | CC0-1.0 | 676 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Bed_Single.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Bed_Single.glb) | CC0-1.0 | 536 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Bookshelf.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Bookshelf.glb) | CC0-1.0 | 120 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Chair_1.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Chair_1.glb) | CC0-1.0 | 216 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Chair_2.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Chair_2.glb) | CC0-1.0 | 352 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Couch_Large1.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Couch_Large1.glb) | CC0-1.0 | 1,460 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Door_1.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Door_1.glb) | CC0-1.0 | 456 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Kitchen_Fridge.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Kitchen_Fridge.glb) | CC0-1.0 | 404 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Kitchen_Oven.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Kitchen_Oven.glb) | CC0-1.0 | 524 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Light_Desk.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Light_Desk.glb) | CC0-1.0 | 356 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Light_Floor1.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Light_Floor1.glb) | CC0-1.0 | 226 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/NightStand_1.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/NightStand_1.glb) | CC0-1.0 | 172 | `missing_imgs=0` (0 imgs) |
| `public/furniture/quaternius/Table_RoundLarge.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Table_RoundLarge.glb) | CC0-1.0 | 592 | `missing_imgs=0` (0 imgs) |
| `public/furniture/wooden_bookshelf_worn/wooden_bookshelf_worn_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_bookshelf_worn) | CC0 | 10,106 | `missing_imgs=0` (3 imgs) |
| `public/furniture/wooden_stool_01/wooden_stool_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_stool_01) | CC0 | 10,946 | `missing_imgs=0` (3 imgs) |

### `props/` (74 models)

| Filename (`assets_ext/...`) | `proplib` Prop | Source | License | Polys | Texture Check |
|---|---|---|---|---:|---|
| `public/props/Camera_01/Camera_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/Camera_01) | CC0 | 26,987 | `missing_imgs=0` (9 imgs) |
| `public/props/Chandelier_01/Chandelier_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/Chandelier_01) | CC0 | 26,860 | `missing_imgs=0` (3 imgs) |
| `public/props/Lantern_01/Lantern_01_1k.gltf` | `oil_lamp (fallback)` | [Poly Haven](https://polyhaven.com/a/Lantern_01) | CC0 | 33,902 | `missing_imgs=0` (3 imgs) |
| `public/props/Megaphone_01/Megaphone_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/Megaphone_01) | CC0 | 15,814 | `missing_imgs=0` (3 imgs) |
| `public/props/Television_01/Television_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/Television_01) | CC0 | 1,918 | `missing_imgs=0` (3 imgs) |
| `public/props/Ukulele_01/Ukulele_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/Ukulele_01) | CC0 | 8,912 | `missing_imgs=0` (3 imgs) |
| `public/props/alarm_clock_01/alarm_clock_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/alarm_clock_01) | CC0 | 8,985 | `missing_imgs=0` (3 imgs) |
| `public/props/binder_notebook/binder_notebook_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/binder_notebook) | CC0 | 18,077 | `missing_imgs=0` (3 imgs) |
| `public/props/book_encyclopedia_set_01/book_encyclopedia_set_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/book_encyclopedia_set_01) | CC0 | 67,306 | `missing_imgs=0` (6 imgs) |
| `public/props/boombox/boombox_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/boombox) | CC0 | 10,168 | `missing_imgs=0` (5 imgs) |
| `public/props/brass_goblets/brass_goblets_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/brass_goblets) | CC0 | 9,600 | `missing_imgs=0` (9 imgs) |
| `public/props/cardboard_box_01/cardboard_box_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/cardboard_box_01) | CC0 | 16,952 | `missing_imgs=0` (3 imgs) |
| `public/props/ceiling_fan/ceiling_fan_1k.gltf` | `ceiling_fan (primary)` | [Poly Haven](https://polyhaven.com/a/ceiling_fan) | CC0 | 16,356 | `missing_imgs=0` (5 imgs) |
| `public/props/ceramic_vase_01/ceramic_vase_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/ceramic_vase_01) | CC0 | 10,296 | `missing_imgs=0` (3 imgs) |
| `public/props/classic_laptop/classic_laptop_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/classic_laptop) | CC0 | 14,450 | `missing_imgs=0` (3 imgs) |
| `public/props/clipboard/clipboard_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/clipboard) | CC0 | 6,176 | `missing_imgs=0` (3 imgs) |
| `public/props/desk_lamp_arm_01/desk_lamp_arm_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/desk_lamp_arm_01) | CC0 | 24,102 | `missing_imgs=0` (3 imgs) |
| `public/props/digital_wrist_watch/digital_wrist_watch_1k.gltf` | `watch` | [Poly Haven](https://polyhaven.com/a/digital_wrist_watch) | CC0 | 10,390 | `missing_imgs=0` (3 imgs) |
| `public/props/dirty_football/dirty_football_1k.gltf` | `soccer_ball` | [Poly Haven](https://polyhaven.com/a/dirty_football) | CC0 | 19,998 | `missing_imgs=0` (3 imgs) |
| `public/props/fish_knife/fish_knife_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/fish_knife) | CC0 | 2,736 | `missing_imgs=0` (3 imgs) |
| `public/props/football/football_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/football) | CC0 | 4,296 | `missing_imgs=0` (3 imgs) |
| `public/props/gamepad/gamepad_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/gamepad) | CC0 | 9,546 | `missing_imgs=0` (3 imgs) |
| `public/props/gaming_console/gaming_console_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/gaming_console) | CC0 | 31,710 | `missing_imgs=0` (4 imgs) |
| `public/props/kenney_food/apple.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/apple.glb) | CC0-1.0 | 136 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/banana.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/banana.glb) | CC0-1.0 | 104 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/bottle-ketchup.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/bottle-ketchup.glb) | CC0-1.0 | 96 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/bowl-cereal.glb` | `cereal_bowl` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/bowl-cereal.glb) | CC0-1.0 | 120 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/bread.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/bread.glb) | CC0-1.0 | 116 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/burger.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/burger.glb) | CC0-1.0 | 294 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/cake-birthday.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cake-birthday.glb) | CC0-1.0 | 1,146 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/cookie-chocolate.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cookie-chocolate.glb) | CC0-1.0 | 136 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/cookie.glb` | `cookie` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cookie.glb) | CC0-1.0 | 68 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/cooking-knife.glb` | `knife` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cooking-knife.glb) | CC0-1.0 | 39 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/cup-coffee.glb` | `mug` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/cup-coffee.glb) | CC0-1.0 | 108 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/fries.glb` | `fries` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/fries.glb) | CC0-1.0 | 564 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/frying-pan.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/frying-pan.glb) | CC0-1.0 | 200 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/honey.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/honey.glb) | CC0-1.0 | 140 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/hot-dog.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/hot-dog.glb) | CC0-1.0 | 272 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/mug.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/mug.glb) | CC0-1.0 | 232 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/pizza-box.glb` | `pizza_box_open` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/pizza-box.glb) | CC0-1.0 | 84 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/pizza.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/pizza.glb) | CC0-1.0 | 1,208 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/plate-broken.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/plate-broken.glb) | CC0-1.0 | 336 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/plate.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/plate.glb) | CC0-1.0 | 140 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/soda-can.glb` | `soda` | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/soda-can.glb) | CC0-1.0 | 164 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/styrofoam-dinner.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/styrofoam-dinner.glb) | CC0-1.0 | 240 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_food/turkey.glb` | — (library) | [Kenney (food)](https://github.com/shorepine/kenney/blob/main/3d/food/turkey.glb) | CC0-1.0 | 368 | `missing_imgs=0` (1 imgs) |
| `public/props/kenney_mini_skate/skateboard.glb` | `skateboard` | [Kenney (mini-skate)](https://github.com/shorepine/kenney/blob/main/3d/mini-skate/skateboard.glb) | CC0-1.0 | 240 | `missing_imgs=0` (1 imgs) |
| `public/props/quaternius/Backpack.glb` | `backpack` | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Backpack.glb) | CC0-1.0 | 1,748 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Book1_Closed.glb` | — (library) | [Quaternius (rpg_items_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/rpg_items_pack/Book1_Closed.glb) | CC0-1.0 | 284 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Book1_Open.glb` | `homework, homework_desk` | [Quaternius (rpg_items_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/rpg_items_pack/Book1_Open.glb) | CC0-1.0 | 464 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Can_Red.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Can_Red.glb) | CC0-1.0 | 332 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Compass_Open.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Compass_Open.glb) | CC0-1.0 | 656 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/FirstAidKit.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/FirstAidKit.glb) | CC0-1.0 | 754 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Knife.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Knife.glb) | CC0-1.0 | 450 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Match_Fire.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Match_Fire.glb) | CC0-1.0 | 80 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Matchbox.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Matchbox.glb) | CC0-1.0 | 396 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Pan.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Pan.glb) | CC0-1.0 | 246 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Phone.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Phone.glb) | CC0-1.0 | 224 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Plate_1.glb` | — (library) | [Quaternius (house_interior_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/house_interior_pack/Plate_1.glb) | CC0-1.0 | 136 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Pot.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Pot.glb) | CC0-1.0 | 326 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Radio.glb` | — (library) | [Quaternius (survival_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/survival_pack/Radio.glb) | CC0-1.0 | 481 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/Scroll.glb` | — (library) | [Quaternius (rpg_items_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/rpg_items_pack/Scroll.glb) | CC0-1.0 | 956 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/TV_1.glb` | — (library) | [Quaternius (cyberpunk_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/cyberpunk_pack/TV_1.glb) | CC0-1.0 | 312 | `missing_imgs=0` (0 imgs) |
| `public/props/quaternius/rpg_Backpack.glb` | — (library) | [Quaternius (rpg_items_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/rpg_items_pack/Backpack.glb) | CC0-1.0 | 3,960 | `missing_imgs=0` (0 imgs) |
| `public/props/signal_flashlight/signal_flashlight_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/signal_flashlight) | CC0 | 9,730 | `missing_imgs=0` (3 imgs) |
| `public/props/standing_picture_frame_01/standing_picture_frame_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/standing_picture_frame_01) | CC0 | 1,634 | `missing_imgs=0` (6 imgs) |
| `public/props/stationery_supplies/stationery_supplies_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/stationery_supplies) | CC0 | 4,412 | `missing_imgs=0` (3 imgs) |
| `public/props/tea_set_01/tea_set_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/tea_set_01) | CC0 | 40,296 | `missing_imgs=0` (3 imgs) |
| `public/props/vintage_electric_kettle/vintage_electric_kettle_1k.gltf` | `kettle` | [Poly Haven](https://polyhaven.com/a/vintage_electric_kettle) | CC0 | 14,838 | `missing_imgs=0` (3 imgs) |
| `public/props/vintage_oil_lamp/vintage_oil_lamp_1k.gltf` | `oil_lamp (primary)` | [Poly Haven](https://polyhaven.com/a/vintage_oil_lamp) | CC0 | 7,208 | `missing_imgs=0` (7 imgs) |
| `public/props/wooden_barrels_01/wooden_barrels_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_barrels_01) | CC0 | 33,142 | `missing_imgs=0` (9 imgs) |
| `public/props/wooden_bowl_01/wooden_bowl_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_bowl_01) | CC0 | 14,122 | `missing_imgs=0` (3 imgs) |
| `public/props/wooden_broom/wooden_broom_1k.gltf` | `broom` | [Poly Haven](https://polyhaven.com/a/wooden_broom) | CC0 | 14,258 | `missing_imgs=0` (4 imgs) |
| `public/props/wooden_crate_01/wooden_crate_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_crate_01) | CC0 | 6,576 | `missing_imgs=0` (3 imgs) |

### `nature/` (30 models)

| Filename (`assets_ext/...`) | `proplib` Prop | Source | License | Polys | Texture Check |
|---|---|---|---|---:|---|
| `public/nature/fern_02/fern_02_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/fern_02) | CC0 | 6,232 | `missing_imgs=0` (3 imgs) |
| `public/nature/kenney_cube_pets/animal-cat.glb` | — (library) | [Kenney (cube-pets)](https://github.com/shorepine/kenney/blob/main/3d/cube-pets/animal-cat.glb) | CC0-1.0 | 684 | `missing_imgs=0` (1 imgs) |
| `public/nature/kenney_cube_pets/animal-dog.glb` | `dog (fallback)` | [Kenney (cube-pets)](https://github.com/shorepine/kenney/blob/main/3d/cube-pets/animal-dog.glb) | CC0-1.0 | 490 | `missing_imgs=0` (1 imgs) |
| `public/nature/kenney_nature/plant_bushDetailed.glb` | — (library) | [Kenney (nature)](https://github.com/shorepine/kenney/blob/main/3d/nature/plant_bushDetailed.glb) | CC0-1.0 | 104 | `missing_imgs=0` (0 imgs) |
| `public/nature/kenney_nature/rock_largeA.glb` | — (library) | [Kenney (nature)](https://github.com/shorepine/kenney/blob/main/3d/nature/rock_largeA.glb) | CC0-1.0 | 80 | `missing_imgs=0` (0 imgs) |
| `public/nature/kenney_nature/tree_detailed.glb` | — (library) | [Kenney (nature)](https://github.com/shorepine/kenney/blob/main/3d/nature/tree_detailed.glb) | CC0-1.0 | 402 | `missing_imgs=0` (0 imgs) |
| `public/nature/kenney_nature/tree_oak.glb` | `oak_tree (fallback)` | [Kenney (nature)](https://github.com/shorepine/kenney/blob/main/3d/nature/tree_oak.glb) | CC0-1.0 | 196 | `missing_imgs=0` (0 imgs) |
| `public/nature/kenney_nature/tree_pineDefaultA.glb` | — (library) | [Kenney (nature)](https://github.com/shorepine/kenney/blob/main/3d/nature/tree_pineDefaultA.glb) | CC0-1.0 | 230 | `missing_imgs=0` (0 imgs) |
| `public/nature/potted_plant_02/potted_plant_02_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/potted_plant_02) | CC0 | 69,806 | `missing_imgs=0` (6 imgs) |
| `public/nature/quaternius/CommonTree_1.glb` | `oak_tree (primary)` | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/CommonTree_1.glb) | CC0-1.0 | 2,888 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/CommonTree_2.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/CommonTree_2.glb) | CC0-1.0 | 2,950 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/CommonTree_Autumn_1.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/CommonTree_Autumn_1.glb) | CC0-1.0 | 2,888 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Deer.glb` | — (library) | [Quaternius (animals_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/animals_pack/Deer.glb) | CC0-1.0 | 2,176 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Flowers.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/Flowers.glb) | CC0-1.0 | 408 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Fox.glb` | — (library) | [Quaternius (animals_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/animals_pack/Fox.glb) | CC0-1.0 | 1,928 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Horse.glb` | — (library) | [Quaternius (animals_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/animals_pack/Horse.glb) | CC0-1.0 | 2,262 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Husky.glb` | — (library) | [Quaternius (animals_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/animals_pack/Husky.glb) | CC0-1.0 | 2,000 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/PalmTree_1.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/PalmTree_1.glb) | CC0-1.0 | 1,772 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/PineTree_1.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/PineTree_1.glb) | CC0-1.0 | 1,911 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/PineTree_2.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/PineTree_2.glb) | CC0-1.0 | 1,681 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Rock_1.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/Rock_1.glb) | CC0-1.0 | 70 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Rock_Moss_1.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/Rock_Moss_1.glb) | CC0-1.0 | 70 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Rock_Moss_2.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/Rock_Moss_2.glb) | CC0-1.0 | 78 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/ShibaInu.glb` | `dog (primary)` | [Quaternius (animals_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/animals_pack/ShibaInu.glb) | CC0-1.0 | 2,030 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/TreeStump_Moss.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/TreeStump_Moss.glb) | CC0-1.0 | 232 | `missing_imgs=0` (0 imgs) |
| `public/nature/quaternius/Willow_1.glb` | — (library) | [Quaternius (nature_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/nature_pack/Willow_1.glb) | CC0-1.0 | 1,946 | `missing_imgs=0` (0 imgs) |
| `public/nature/rock_07/rock_07_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/rock_07) | CC0 | 14,844 | `missing_imgs=0` (3 imgs) |
| `public/nature/rock_09/rock_09_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/rock_09) | CC0 | 12,416 | `missing_imgs=0` (3 imgs) |
| `public/nature/rock_moss_set_01/rock_moss_set_01_1k.gltf` | `rock_cluster (primary)` | [Poly Haven](https://polyhaven.com/a/rock_moss_set_01) | CC0 | 63,127 | `missing_imgs=0` (3 imgs) |
| `public/nature/rock_moss_set_02/rock_moss_set_02_1k.gltf` | `rock_cluster (fallback)` | [Poly Haven](https://polyhaven.com/a/rock_moss_set_02) | CC0 | 57,647 | `missing_imgs=0` (3 imgs) |

### `town/` (40 models)

| Filename (`assets_ext/...`) | `proplib` Prop | Source | License | Polys | Texture Check |
|---|---|---|---|---:|---|
| `public/town/dutch_ship_medium/dutch_ship_medium_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/dutch_ship_medium) | CC0 | 69,162 | `missing_imgs=0` (9 imgs) |
| `public/town/kenney_building/stairs-open.glb` | — (library) | [Kenney (building)](https://github.com/shorepine/kenney/blob/main/3d/building/stairs-open.glb) | CC0-1.0 | 132 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_building/stairs-sides.glb` | `stairs` | [Kenney (building)](https://github.com/shorepine/kenney/blob/main/3d/building/stairs-sides.glb) | CC0-1.0 | 152 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_car/ambulance.glb` | — (library) | [Kenney (car)](https://github.com/shorepine/kenney/blob/main/3d/car/ambulance.glb) | CC0-1.0 | 2,804 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_car/delivery.glb` | — (library) | [Kenney (car)](https://github.com/shorepine/kenney/blob/main/3d/car/delivery.glb) | CC0-1.0 | 2,476 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_car/firetruck.glb` | — (library) | [Kenney (car)](https://github.com/shorepine/kenney/blob/main/3d/car/firetruck.glb) | CC0-1.0 | 2,767 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_car/police.glb` | — (library) | [Kenney (car)](https://github.com/shorepine/kenney/blob/main/3d/car/police.glb) | CC0-1.0 | 2,304 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_car/sedan.glb` | — (library) | [Kenney (car)](https://github.com/shorepine/kenney/blob/main/3d/car/sedan.glb) | CC0-1.0 | 2,032 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_car/taxi.glb` | — (library) | [Kenney (car)](https://github.com/shorepine/kenney/blob/main/3d/car/taxi.glb) | CC0-1.0 | 2,072 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_city_suburban/building-type-a.glb` | — (library) | [Kenney (city-suburban)](https://github.com/shorepine/kenney/blob/main/3d/city-suburban/building-type-a.glb) | CC0-1.0 | 1,174 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_city_suburban/building-type-b.glb` | — (library) | [Kenney (city-suburban)](https://github.com/shorepine/kenney/blob/main/3d/city-suburban/building-type-b.glb) | CC0-1.0 | 1,748 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_city_suburban/fence.glb` | — (library) | [Kenney (city-suburban)](https://github.com/shorepine/kenney/blob/main/3d/city-suburban/fence.glb) | CC0-1.0 | 88 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_city_suburban/tree-large.glb` | — (library) | [Kenney (city-suburban)](https://github.com/shorepine/kenney/blob/main/3d/city-suburban/tree-large.glb) | CC0-1.0 | 42 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_retro_urban/detail-bench.glb` | — (library) | [Kenney (retro-urban)](https://github.com/shorepine/kenney/blob/main/3d/retro-urban/detail-bench.glb) | CC0-1.0 | 84 | `missing_imgs=0` (2 imgs) |
| `public/town/kenney_retro_urban/detail-dumpster-closed.glb` | — (library) | [Kenney (retro-urban)](https://github.com/shorepine/kenney/blob/main/3d/retro-urban/detail-dumpster-closed.glb) | CC0-1.0 | 22 | `missing_imgs=0` (3 imgs) |
| `public/town/kenney_retro_urban/detail-light-double.glb` | — (library) | [Kenney (retro-urban)](https://github.com/shorepine/kenney/blob/main/3d/retro-urban/detail-light-double.glb) | CC0-1.0 | 96 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_retro_urban/detail-light-single.glb` | — (library) | [Kenney (retro-urban)](https://github.com/shorepine/kenney/blob/main/3d/retro-urban/detail-light-single.glb) | CC0-1.0 | 68 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_retro_urban/detail-light-traffic.glb` | — (library) | [Kenney (retro-urban)](https://github.com/shorepine/kenney/blob/main/3d/retro-urban/detail-light-traffic.glb) | CC0-1.0 | 114 | `missing_imgs=0` (2 imgs) |
| `public/town/kenney_retro_urban/truck-green.glb` | — (library) | [Kenney (retro-urban)](https://github.com/shorepine/kenney/blob/main/3d/retro-urban/truck-green.glb) | CC0-1.0 | 48 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_watercraft/boat-fishing-small.glb` | `supply_boat (primary)` | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/boat-fishing-small.glb) | CC0-1.0 | 237 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_watercraft/boat-row-small.glb` | — (library) | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/boat-row-small.glb) | CC0-1.0 | 168 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_watercraft/boat-tug-a.glb` | `supply_boat (fallback)` | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/boat-tug-a.glb) | CC0-1.0 | 471 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_watercraft/buoy.glb` | — (library) | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/buoy.glb) | CC0-1.0 | 118 | `missing_imgs=0` (1 imgs) |
| `public/town/kenney_watercraft/ship-small.glb` | — (library) | [Kenney (watercraft)](https://github.com/shorepine/kenney/blob/main/3d/watercraft/ship-small.glb) | CC0-1.0 | 1,723 | `missing_imgs=0` (1 imgs) |
| `public/town/metal_trash_can/metal_trash_can_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/metal_trash_can) | CC0 | 13,960 | `missing_imgs=0` (6 imgs) |
| `public/town/modular_street_seating/modular_street_seating_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/modular_street_seating) | CC0 | 25,156 | `missing_imgs=0` (12 imgs) |
| `public/town/quaternius/Boat.glb` | — (library) | [Quaternius (ships_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/ships_pack/Boat.glb) | CC0-1.0 | 172 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/BoatWSail.glb` | — (library) | [Quaternius (ships_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/ships_pack/BoatWSail.glb) | CC0-1.0 | 1,020 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/Building1_Small.glb` | — (library) | [Quaternius (buildings_pack_2)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/buildings_pack_2/Building1_Small.glb) | CC0-1.0 | 16,600 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/House1.glb` | — (library) | [Quaternius (buildings_pack_2)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/buildings_pack_2/House1.glb) | CC0-1.0 | 28,354 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/House2.glb` | — (library) | [Quaternius (buildings_pack_2)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/buildings_pack_2/House2.glb) | CC0-1.0 | 19,714 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/Lifeboat.glb` | — (library) | [Quaternius (ships_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/ships_pack/Lifeboat.glb) | CC0-1.0 | 626 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/Sign_Stop.glb` | — (library) | [Quaternius (street_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/street_pack/Sign_Stop.glb) | CC0-1.0 | 300 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/Streetlight_Double.glb` | — (library) | [Quaternius (street_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/street_pack/Streetlight_Double.glb) | CC0-1.0 | 2,486 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/Streetlight_Single.glb` | — (library) | [Quaternius (street_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/street_pack/Streetlight_Single.glb) | CC0-1.0 | 1,028 | `missing_imgs=0` (0 imgs) |
| `public/town/quaternius/TrafficLight.glb` | — (library) | [Quaternius (street_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/street_pack/TrafficLight.glb) | CC0-1.0 | 352 | `missing_imgs=0` (0 imgs) |
| `public/town/street_lamp_01/street_lamp_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/street_lamp_01) | CC0 | 30,610 | `missing_imgs=0` (3 imgs) |
| `public/town/street_lamp_02/street_lamp_02_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/street_lamp_02) | CC0 | 20,338 | `missing_imgs=0` (3 imgs) |
| `public/town/water_manhole_cover/water_manhole_cover_1k.gltf` | `storm_drain` | [Poly Haven](https://polyhaven.com/a/water_manhole_cover) | CC0 | 6,301 | `missing_imgs=0` (3 imgs) |
| `public/town/wooden_picnic_table/wooden_picnic_table_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_picnic_table) | CC0 | 10,210 | `missing_imgs=0` (6 imgs) |

### `medieval/` (37 models)

| Filename (`assets_ext/...`) | `proplib` Prop | Source | License | Polys | Texture Check |
|---|---|---|---|---:|---|
| `public/medieval/antique_estoc/antique_estoc_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/antique_estoc) | CC0 | 8,246 | `missing_imgs=0` (3 imgs) |
| `public/medieval/gothic_coffee_table/gothic_coffee_table_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/gothic_coffee_table) | CC0 | 23,836 | `missing_imgs=0` (3 imgs) |
| `public/medieval/kenney_fantasy_town/cart-high.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/cart-high.glb) | CC0-1.0 | 1,028 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/cart.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/cart.glb) | CC0-1.0 | 608 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/fountain-round-detail.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/fountain-round-detail.glb) | CC0-1.0 | 1,628 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/lantern.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/lantern.glb) | CC0-1.0 | 158 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/stairs-wood-handrail.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/stairs-wood-handrail.glb) | CC0-1.0 | 568 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/stall-bench.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/stall-bench.glb) | CC0-1.0 | 180 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/stall-green.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/stall-green.glb) | CC0-1.0 | 322 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/stall-red.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/stall-red.glb) | CC0-1.0 | 270 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kenney_fantasy_town/watermill.glb` | — (library) | [Kenney (fantasy-town)](https://github.com/shorepine/kenney/blob/main/3d/fantasy-town/watermill.glb) | CC0-1.0 | 600 | `missing_imgs=0` (1 imgs) |
| `public/medieval/kite_shield/kite_shield_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/kite_shield) | CC0 | 10,306 | `missing_imgs=0` (6 imgs) |
| `public/medieval/ornate_medieval_dagger/ornate_medieval_dagger_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/ornate_medieval_dagger) | CC0 | 6,290 | `missing_imgs=0` (3 imgs) |
| `public/medieval/quaternius/Axe.glb` | — (library) | [Quaternius (medieval_weapons_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_weapons_pack/Axe.glb) | CC0-1.0 | 1,130 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Barrel.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Barrel.glb) | CC0-1.0 | 1,312 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Bell.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Bell.glb) | CC0-1.0 | 779 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Bench_1.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Bench_1.glb) | CC0-1.0 | 376 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Blacksmith.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Blacksmith.glb) | CC0-1.0 | 7,659 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Bow_Wooden.glb` | — (library) | [Quaternius (medieval_weapons_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_weapons_pack/Bow_Wooden.glb) | CC0-1.0 | 728 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Cart.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Cart.glb) | CC0-1.0 | 2,659 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Cauldron.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Cauldron.glb) | CC0-1.0 | 1,238 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Crate.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Crate.glb) | CC0-1.0 | 784 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Dagger.glb` | — (library) | [Quaternius (medieval_weapons_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_weapons_pack/Dagger.glb) | CC0-1.0 | 726 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Fence.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Fence.glb) | CC0-1.0 | 208 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Gazebo.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Gazebo.glb) | CC0-1.0 | 698 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/House_1.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/House_1.glb) | CC0-1.0 | 5,758 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/House_2.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/House_2.glb) | CC0-1.0 | 7,162 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Inn.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Inn.glb) | CC0-1.0 | 7,756 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/MarketStand_1.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/MarketStand_1.glb) | CC0-1.0 | 1,548 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/MarketStand_2.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/MarketStand_2.glb) | CC0-1.0 | 1,132 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Mill.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Mill.glb) | CC0-1.0 | 8,114 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Shield_Heater.glb` | — (library) | [Quaternius (medieval_weapons_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_weapons_pack/Shield_Heater.glb) | CC0-1.0 | 1,760 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Spear.glb` | — (library) | [Quaternius (medieval_weapons_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_weapons_pack/Spear.glb) | CC0-1.0 | 1,202 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Sword.glb` | — (library) | [Quaternius (medieval_weapons_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_weapons_pack/Sword.glb) | CC0-1.0 | 872 | `missing_imgs=0` (0 imgs) |
| `public/medieval/quaternius/Well.glb` | — (library) | [Quaternius (medieval_village_pack)](https://github.com/trebeljahr/quaternius-showcase/blob/main/public/glb/medieval_village_pack/Well.glb) | CC0-1.0 | 1,870 | `missing_imgs=0` (0 imgs) |
| `public/medieval/wooden_axe/wooden_axe_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_axe) | CC0 | 3,348 | `missing_imgs=0` (3 imgs) |
| `public/medieval/wooden_lantern_01/wooden_lantern_01_1k.gltf` | — (library) | [Poly Haven](https://polyhaven.com/a/wooden_lantern_01) | CC0 | 8,321 | `missing_imgs=0` (6 imgs) |
