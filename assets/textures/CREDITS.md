# Ground textures

Ground looks come from [Poly Haven](https://polyhaven.com) (CC0: free to use, no credit required; shown in the app as
"Powered by Poly Haven"). Downloaded 2026-11-26 through the Poly Haven API at 1K JPG (diffuse, normal GL, roughness) and
recompressed for the web. Water and ice are not pictures: they are made in code (`apps/web/src/components/table/board/ground/boardLooks.ts`).

| Folder | Poly Haven asset | Authors |
| --- | --- | --- |
| `surfaces/grass` | [Grass Ground](https://polyhaven.com/a/grass_ground) | Charlotte Baglioni |
| `surfaces/moss` | [Forest Ground 01](https://polyhaven.com/a/forrest_ground_01) | Rob Tuytel |
| `surfaces/dirt` | [Dirt](https://polyhaven.com/a/dirt) | Charlotte Baglioni |
| `surfaces/cobble` | [Cobblestone Floor 001](https://polyhaven.com/a/cobblestone_floor_001) | Rob Tuytel |
| `surfaces/flagstone` | [Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02) | Charlotte Baglioni |
| `surfaces/rock` | [Rock Surface](https://polyhaven.com/a/rock_surface) | Amal Kumar |
| `surfaces/bricks` | [Red Brick 03](https://polyhaven.com/a/red_brick_03) | Rob Tuytel |
| `surfaces/snow` | [Snow 01](https://polyhaven.com/a/snow_01) | Rob Tuytel |
| `surfaces/bark` | [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) | Rob Tuytel |
| `surfaces/woodfloor` | [Wood Floor Deck](https://polyhaven.com/a/wood_floor_deck) | Dimitrios Savva |
| `surfaces/roof` | [Roof Tiles 14](https://polyhaven.com/a/roof_tiles_14) | Rob Tuytel |
| `terrain/rough` | [Rocky Trail](https://polyhaven.com/a/rocky_trail) | Amal Kumar |
| `terrain/steep` | [Cliff Side](https://polyhaven.com/a/cliff_side) | James Ray Cock, Jenelle van Heerden, Dario Barresi |
| `wall` | [Castle Wall Slates](https://polyhaven.com/a/castle_wall_slates) | Rob Tuytel |
| `wood/medieval` | [Medieval Wood](https://polyhaven.com/a/medieval_wood) | Rob Tuytel |
| `wood/dark-planks` | [Dark Wooden Planks](https://polyhaven.com/a/dark_wooden_planks) | Amal Kumar |
| `roof/slate` | [Roof Slates 02](https://polyhaven.com/a/roof_slates_02) | Rob Tuytel |

The doors (`wood/medieval`) and the palisades and timber (`wood/dark-planks`) were added 2026-11-30 for the castle set (W3), the same way.

Older sets still from ambientCG (CC0), not ground: `felt`, `wood` (the table: the pictures directly in `wood/`), `ice` (unused by the custom ice). Each
folder's `SOURCE.txt` says where its pictures came from.

# Sky light (HDRI)

Each mood's sky light is a [Poly Haven](https://polyhaven.com) HDRI (CC0), 2K HDR, used as environment lighting only (T5).
Downloaded 2026-11-26 through the Poly Haven API.

| Folder | Poly Haven asset | Authors |
| --- | --- | --- |
| `hdris/day` | [Kloofendal 43d Clear (Pure Sky)](https://polyhaven.com/a/kloofendal_43d_clear_puresky) | Greg Zaal |
| `hdris/dawn` | [Aarfontein Dawn](https://polyhaven.com/a/aarfontein_dawn) | Jarod Guest, Greg Zaal |
| `hdris/dusk` | [Belfast Sunset (Pure Sky)](https://polyhaven.com/a/belfast_sunset_puresky) | Greg Zaal, Dimitrios Savva, Jarod Guest |
| `hdris/night` | [Dikhololo Night](https://polyhaven.com/a/dikhololo_night) | Greg Zaal |
| `hdris/dungeon` | [Castle Zavelstein Cellar](https://polyhaven.com/a/castle_zavelstein_cellar) | Andreas Mischok |

# Models

The Poly Haven board models and the extra Poly Haven library paints were removed on 2026-11-29 (they are still in the git history).
Board models are now our own, made with Eclipse and cleaned with `npm run model`: see `assets/models/<id>/SOURCE.txt` and `packages/rules/src/board/modelsOwn.ts`.
