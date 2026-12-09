# Combined reconstruction report: GEM Grand Staircase (gem-grand-staircase-demo-v1)

Date: 2026-12-10 · Frame: `gem-great-hall-demo-v1` (metres, +Y up, ground floor at Y = 0)

## What the final scene contains

| Layer (glTF node) | Kind | Triangles | Source / confidence |
|---|---|---|---|
| `scan_youssef_primary` | **real scan** | 194,820 (16 chunks) | Youssef's Polycam scan, repaired + decimated; median deviation 1.8 mm, p95 6.6 mm |
| `scan_erfan_upper` | **real scan** | 108,387 (8 chunks) | Erfan's Polycam scan, same pipeline; median 1.9 mm, p95 6.7 mm. Placement is an *architecture-constrained estimate* (see alignment_report.md) |
| `infill_estimated_floor` | **estimated** | 14,097 | Continuous base 4 cm below the scan; shows only in scan gaps (803 m² of 3,765 m² walkable area) |
| `infill_estimated_walls` | **estimated** | 194 | Enclosure along the outline of the walkable area, 9 m tall, 408 m long |
| `infill_estimated_ceiling` | **estimated** | 5,873 | Placeholder 9 m above the smoothed floor; hidden by default |

Total is 323,371 triangles, with 27 materials and draw calls. The scan materials are `KHR_materials_unlit` because the lighting is already in the photo textures. The estimated materials are plain beige PBR. Their names all start with `infill_estimated_`, so they cannot be confused with scan data.

Additional1 is a redundant re-scan of the primary (74 % within 10 cm). It was used only to cross-check the primary and is not merged. Additional2 was empty. The 48 photos were used for visual reference only and were not used for geometry.

## How the gaps were filled (and what was *not* done)

The original rules say not to invent walls, doors or ceilings. The latest request was to "fill all the gaps" for a usable full-room scene. Both are respected like this:

- **Scan geometry was never modified to look complete.** Every reconstructed surface lives in its own `infill_estimated_*` node. Each node can be toggled in the demo and highlighted in orange ("Highlight estimated parts"), and is marked `"layer": "estimated"` in the glTF extras.
- **No generative 3D and no invented architecture.** The infill is derived only from the scans with a 2.5D method (`Working/scripts/10_build_infill.py`):
  - a 0.25 m floor-height grid built from upward surfaces of both aligned scans;
  - morphological closing (2.5 m) and hole filling;
  - linear interpolation of the missing heights;
  - walls traced on the outline of the result;
  - a ceiling at a fixed offset.
- **Known limits.** In filled gaps the stairs become **ramps**, because interpolation cannot recreate steps. The walls follow where people walked, not the surveyed museum walls. The ceiling height (9 m) is a placeholder, not a measurement. The online/published plans of GEM were **not** used for geometry: no dimensioned drawing was available to align against, and using one would mean guessing the registration.

## Navigation data (in `gem_environment_coordinates.json`)

- **`navigation`**: an 84-node main route, 132 m long. It runs from the ground floor at the foot of the statue flight (Y ≈ 0.8) → shared landing (Y ≈ 7.2) → Erfan's upper flight → upper landing (Y ≈ 13.5). It was generated on the scanned floor with 0.75 m obstacle clearance (`11_nav_data.py`).
- **`points_of_interest`**: 72 exhibit candidates, detected as compact tall objects (1–5 m) standing on the floor. **None is named or identified**, and some may be people captured during scanning, or wall fragments. Each carries `"identified": false` and should be confirmed on site before naming.
- **`levels`, `landmarks`, `source_scans`**: these include both scan transforms and the Erfan uncertainty.

## Deliverables (`Exports/`)

| File | Size | Notes |
|---|---|---|
| `gem_environment.glb` | 34.3 MB | primary web asset |
| `gem_environment_draco.glb` | 24.5 MB | used by the demo |
| `gem_environment.usdz` | 44.1 MB | `usdchecker --arkit`: Success |
| `gem_environment.blend` | 86.2 MB | textures packed; includes `REFERENCE_erfan_repaired_fullres` and the primary full-res mesh (hidden) |
| `gem_environment_coordinates.json` | | coordinates, route, POIs, layers, uncertainty |
| `demo/` | | installable PWA (see `demo/README.md`) |
| `gem_hallway_*` | | earlier primary-only deliverables, kept for reference |

## Validation (Chrome headless + Claude browser pane, local server)

- The demo loads in 0.36–0.66 s locally, renders 323k triangles at 60 fps, and uses a JS heap of about 65 MB.
- The service worker activates and caches the app shell, three.js, the Draco decoder, the model and the metadata. **An offline reload works**: verified in headless Chrome with the network emulated offline.
  - The Claude app's built-in browser pane refuses service-worker registration. This is a limit of that pane: the same page works in Chrome.
- The route, first-person walk-through, layer toggles, estimated-highlight and exhibit selection were all exercised. Screenshots are in `screenshots/combined/` (`contact_sheet.jpg`).

## Open items

1. Confirm Erfan's placement with one overlapping scan pass (landing → first upper steps), then replace the transform in the JSON and the `scan_erfan_upper` node.
2. Name the exhibits on site and drop false positives (people, fragments).
3. Replace the placeholder ceiling and enclosure walls if real measurements or a dimensioned plan become available.
4. Optional, needs approval for an npm download: KTX2 texture compression with gltf-transform to cut GPU memory.
