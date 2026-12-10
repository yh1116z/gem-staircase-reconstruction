# GEM Grand Staircase: polished model (v2)

Deliverables in `Exports/`:

| File | Use |
|---|---|
| `gem_polished.glb` / `gem_polished_draco.glb` (≈40 MB, used by the web demo) | full scene |
| `gem_polished.usdz` (usdchecker --arkit: Success) | Apple / AR |
| `gem_polished.blend` | editable master |
| `gem_polished_coordinates.json` | layers, levels, route, exhibits |

Every node is tagged with a `layer` and a `source` property, so you can always tell real scan from estimate. In the web demo, "Highlight estimated parts" tints every estimated surface orange.

## What is real and what is estimated

| Layer | Content | Status |
|---|---|---|
| `scan_objects` | statues, plinths, artefacts | **real LiDAR**, untouched, photo texture |
| `architecture_stairs` | steps, landings, floors | geometry **measured** from the scans (46 + 40 risers, levels matched across the two scans); texture = **real scanned floor baked onto it**; where the scan has no floor, stone grain sampled from the scan |
| `scan_floor_surface` | raw scanned floor mesh | real, hidden by default (its texture is already on the stairs) |
| `completion_mirrored_*` | missing statue sides | **estimated**: the statue's own scanned twin side mirrored across its fitted vertical symmetry plane (real carving + real texture) |
| `completion_statues` | remaining closures (backs, undersides) | **estimated**: Poisson closure coloured from the adjacent stone |
| `architecture_walls`, `_clerestory`, `_ceiling` | the hall box + the solid middle block | **estimated** from the reference photos; wall, ceiling and glazing textures cropped from IMG_8369 / IMG_8371 |
| `scan_outside_room` | stray scan bits outside the walls, torn scans of wall surfaces, shards and slivers | real, hidden |

## Rules used (so nothing is invented)

1. **Room.**
   - The hall is a closed box.
   - The unscanned area in the middle of the stairs is a solid wall block. It is traced 1.5 m outside the scanned area, so no scanned object is cut.
2. **Statue completion is conservative.**
   - Mirroring is used only when the scan itself shows the symmetry: at least 22 % of reflected surface samples must land on scanned stone with matching normals.
   - **Visibility test** (`32c_visibility_filter.py`): from 72 viewpoints around each object, any completion triangle that hides a real scanned surface facing the viewer is removed. That surface was seen, so the space in front of it must be empty.
   - This test keeps naos openings, doorways and the gaps between legs open. It removed 53 % of the closure triangles and 53 % of the mirrored triangles from the earlier versions; see `Working/Polish/visibility_report.json`.
   - Loose shards (fewer than 60 triangles) and degenerate slivers (longer than 25 cm, narrower than 2 cm) are removed or hidden.
3. **Nothing is added that has no basis in the scan or the photos.**

## Known limits

- Statues the scanner saw from one side only still show torn edges where neither symmetry nor a safe closure applies. The tallest colossi near the top of the stairs are the worst case. Filling those would mean inventing sculpture.
- Wall, ceiling and clerestory positions and heights are estimates from photos, not surveyed.
- Ceiling facets are approximate. Only the faceted look comes from the photos.

## Pipeline

`26_footprint` → `30_build_architecture` → `28_real_textures` → `31_merge_classify` (Blender) → `32_complete_statues` → `32b_wall_sheets` → `32c_visibility_filter` → `33_assemble_polished` (Blender, includes the floor bake; set `REUSE_BAKE=1` to skip it) → `04_glb_unlit` → `34_polished_metadata`.

Screenshots: `Documentation/screenshots/polished/` (views 01–09) and `polished/statues/` (close-ups).
