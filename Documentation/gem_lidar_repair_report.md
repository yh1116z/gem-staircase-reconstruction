# GEM LiDAR repair and optimization report: primary scan (Youssef)

Date: 2026-12-10. Scope: the primary Polycam scan only. Erfan's upper-staircase scan is **not** included, because it cannot yet be aligned reliably; see `alignment_report.md`. The whole pipeline is scripted and repeatable, in `Working/scripts/01–05_*.py`.

## Deliverables

| File | Size | Notes |
|---|---|---|
| `Exports/gem_hallway_optimized.glb` | 20.4 MB | Main web asset. 16 meshes, 194,820 triangles, 16 JPEG textures at 2048², materials marked `KHR_materials_unlit` |
| `Exports/gem_hallway_optimized_draco.glb` | 14.9 MB | Same content with Draco geometry compression (16-bit positions, about 1.4 mm steps). Needs `DRACOLoader`. |
| `Exports/gem_hallway_realitykit.usdz` | 27.1 MB | USD Preview Surface materials, textures embedded. Passes `usdchecker --arkit`. |
| `Exports/gem_hallway_repaired.blend` | 54.6 MB | Optimized chunks (baked textures packed) plus the repaired full-resolution mesh (collection `REFERENCE_…`, original textures linked relatively from `Original/`) |
| `Exports/gem_hallway_coordinates.json` | | Frame, origin, transforms, levels, landmarks, source-scan transforms |
| `Exports/viewer/index.html` | | three.js test viewer (serve `Exports/` over HTTP) |
| `Documentation/validation.json` | | Re-import checks |
| `Documentation/screenshots/before_after/` | | Same camera, same four views: original / GLB / USDZ |

## 1. Original condition

See `inspection_report.md`. In short: 779,451 triangles in 28 texture-chunk objects, 28 textures at 4096² (about 1.8 GB of GPU memory), 89 × 17 × 85 m. Two large stair bands that are not connected to each other, 17 small fragments, no ceiling, jagged wall tops at the limit of the LiDAR's range, and Polycam's default "metallic = 1" materials.

## 2. Repairs

| # | Change | Why | Area | Basis | Result |
|---|---|---|---|---|---|
| R1 | Welded vertices closer than 0.5 mm | Polycam splits the mesh at texture-atlas borders; the duplicate vertices along those seams create false boundaries | Whole scan | Exact duplicates (scan evidence) | 521,423 → 404,490 vertices; 170 sliver triangles collapsed; 238k false boundary edges → 31k real ones |
| R2 | Checked degenerate, duplicate and zero-area faces, and loose vertices | Mesh hygiene | Whole scan | | Zero found after R1 |
| R3 | Checked normals | | Whole scan | | 0 edges with inconsistent winding, so **no normals were flipped** |
| R4 | Holes | | | | The 169 "small holes" found during inspection are **single open edges next to non-manifold vertices, not holes**. All 28 remaining openings are the outer edges of the scanned area or areas never scanned. **Nothing was filled.** |
| R5 | Non-manifold edges (426) | | Scattered | | **Kept.** They do not affect rendering in WebGL or RealityKit, and splitting them gives no visual gain. |
| R6 | Disconnected fragments (17) | | See `Working/Primary_Scan/fragments.json` | Checked one by one | **All kept.** They are statues next to plinths, floor patches at real floor heights, and wall pieces. Two thin vertical slivers (about 0.4 × 4 m) floating about 1 m above the west landing at x ≈ −44 are **Uncertain**: possibly glazing reflections. They are kept and flagged rather than deleted. |
| R7 | Smoothing | | | | **None applied.** Treads, risers and plinth edges were left as scanned. |

No geometry was added, extended or invented anywhere.

## 3. Optimization

| | Original | Optimized |
|---|---|---|
| Triangles | 779,451 | **194,820** (decimate collapse, ratio 0.25) |
| Vertices (glTF, after UV seams) | 521,423 | 108,787 |
| Objects / materials / draw calls | 28 / 28 / 28 | 16 / 16 / 16 (spatial chunks of about 191 m² each, so the renderer can skip chunks outside the view) |
| Textures | 28 JPEGs: 27 × 4096², 1 × 4096×256 (76 MB on disk; about 1.8 GB on the GPU with mipmaps) | 16 JPEGs at 2048², quality 90 (about 14 MB; about 360 MB on the GPU with mipmaps, uncompressed) |
| Texel size | about 2.6 mm/px (much of it unused) | 8.2–10.7 mm/px (chunk 11: 13.8 mm/px) |
| Files | OBJ 93.4 MB + textures 76 MB (FBX 160 MB) | GLB 20.4 MB · Draco GLB 14.9 MB · USDZ 27.1 MB |

**How the reduction ratio was chosen (measured, not a preset target).** Distance from each original vertex to the decimated surface, over 101k samples:

| Ratio | Triangles | Median | 95th percentile | 99th percentile |
|---|---|---|---|---|
| 0.50 | 390k | 0.7 mm | 3.0 mm | 5.5 mm |
| 0.35 | 273k | 1.2 mm | 4.7 mm | 11 mm |
| **0.25** | **195k** | **1.8 mm** | **6.6 mm** | **17 mm** |
| 0.18 | 140k | 2.4 mm | 8.9 mm | 24.5 mm |

At 0.25, 99.1% of the surface stays within 2 cm of the original and only 0.32% moves more than 5 cm. The largest moves (up to 25 cm) are at the tips of spiky, ragged scan edges. iPhone LiDAR noise is itself about 1–2 cm, so the decimation error is smaller than the scan's own noise.

**Textures were re-baked, not re-used.** Keeping the original UVs on the decimated mesh visibly warped the texture on flat walls; the vent grille in view 02 went wavy. Instead, each chunk got a new UV layout, and the colour was transferred from the repaired full-resolution mesh with its original JPEGs. The transfer uses short-range ray casting: 3 cm cage, 12 cm maximum distance, emission pass, so no lighting is added. The texture content is entirely the original Polycam imagery, resampled; nothing was generated.

**Materials.** Polycam's metallic = 1 was removed (metallic 0, roughness 1, specular 0). The GLB marks all materials `KHR_materials_unlit`: the real museum lighting is already in the textures, and three.js then uses `MeshBasicMaterial`. The USDZ uses UsdPreviewSurface with a diffuse texture. In RealityKit, swapping to `UnlitMaterial` gives the same look as the web.

**Visual compromises.** Texture detail drops from about 3 mm to about 9 mm per pixel. Small inscriptions are still legible on plinths, but less sharp in close-up. Statue silhouettes are slightly softer. Spiky edge tips are shortened by up to 25 cm.

## 4. Coordinate system: `gem-great-hall-demo-v1`

- Y up (gravity), metres, right-handed (glTF / RealityKit). **No rotation and no scale** were applied.
- One translation: **+8.2039 m in Y**, so that Y = 0 is the ground-floor level at the foot of the staircase (area-weighted median of the ground-floor surface; floor spread 0.38 m between the 5th and 95th percentiles).
- The horizontal origin is still Polycam's export centre, which is **not a physical landmark**. It should be tied to a surveyed point on site; `gem_hallway_coordinates.json` explains how.
- X and Z keep Polycam's arbitrary capture heading. The proposed "X = width, Z = hallway depth" convention was **not** imposed: the scan has two stair bands at different headings, and forcing one of them onto Z would be an arbitrary rotation.
- Bounding box: min (−44.657, −0.384, −42.347), max (44.656, 16.551, 42.345). Size 89.31 × 16.94 × 84.69 m.
- **Scale is device-metric and has not been checked against a real measurement.** The calibration procedure is in the JSON.
- The GLB root node carries `extras`: `coordinate_system`, `units`, `up_axis`, `source_scan`. Its transform is the identity; the offset is applied to the vertices.

## 5. Validation

| Check | Result |
|---|---|
| GLB re-opened in Blender | 16 meshes, 194,820 triangles, 16 materials, 16 textures at 2048², all with pixels; extras present |
| GLB bounding box vs original OBJ in the same frame | Identical to within 0.24 m; the only difference is a decimated spike tip (top 16.79 → 16.55 m). Orientation and scale unchanged. |
| USDZ re-opened in Blender | 16 meshes, 194,820 triangles, 16 textured materials; bounding box **identical** to the GLB (difference 0.000 m) |
| `usdchecker --arkit` | **Success** |
| Before/after renders, 4 matching views | `screenshots/before_after/before_after_comparison.jpg`: geometry, statues, steps and walls match; the grille is straighter than in the plain-decimation test |
| Browser (Chromium, three.js r160, on this M1 MacBook) | Both GLBs load in about 0.3 s from localhost; 60 fps (the display's frame cap) for a full overview; 16 meshes, 16 textures, all unlit; JS heap about 13 MB; bounding box matches the JSON |
| Marker placement | A marker at `top_landing_west_edge` (−40.30, 7.35, 3.31) from the JSON appears on the top-landing floor next to the sphinx and the stone doorway |
| First export attempt | Failed visually: the stale Polycam UV layer was exported as the main UV set and textures came out scrambled. Fixed by removing that layer before export; the failed version was kept in `Working/Primary_Scan/superseded/`. |

**Not yet verified:** a real iPhone (Safari WebGL memory, frame rate, and loading over a mobile network) and loading the USDZ in a RealityKit scene or Reality Composer. Over a 20 Mbit/s connection the 20 MB GLB takes about 8 s to download.

## 6. Limitations and open items

1. **Erfan's upper staircase is not included**; alignment is blocked (see `alignment_report.md`). The combined `gem_environment.glb` will be produced once a shared landmark, a bridging scan or a floor plan is available.
2. The two stair bands of the primary scan are separate parts of the mesh; their relative angle depends on Polycam's tracking and is **Uncertain**.
3. Not captured: the ceiling, upper walls and glazing. The eastern walking trail is fragmentary. All of these are left open, not filled.
4. Scale is not independently verified.
5. No points of interest have been identified yet (no statue named).
6. **Texture memory on phones:** about 360 MB of uncompressed GPU textures. If iPhone Safari struggles, the next step is KTX2/Basis texture compression (about 4–8× smaller on the GPU) with `gltf-transform`, which needs an npm install, or a 1024² texture variant. Neither was done before measuring on a device.
7. Additional1 (a re-scan of the same stair) is registered (74% of its surface within 10 cm) but deliberately **not merged**, to avoid duplicate overlapping surfaces.

## 7. Checklist

- [x] Original scan preserved (read-only byte copies in `Original/`; source folders untouched)
- [x] Mesh inspected from multiple angles
- [x] Geometry defects documented
- [x] Noise and isolated fragments addressed (reviewed; all kept, two flagged as uncertain)
- [x] Only defensible holes repaired (none needed repair)
- [x] Architectural geometry preserved (no smoothing; decimation error under scan noise)
- [x] Textures and materials validated
- [x] Mesh optimized for iPhone and web (4× fewer triangles, 16× less texture data)
- [x] Coordinate system documented (horizontal origin still provisional)
- [x] GLB exported and validated (Blender and browser)
- [x] USDZ exported and validated (`usdchecker`, Blender re-import); not yet tested in RealityKit itself
- [x] Blender project saved
- [x] Repair report created
- [x] Before-and-after screenshots available
- [ ] Erfan scan aligned and merged (blocked)
- [ ] Real-device test (iPhone Safari and RealityKit)

## Addendum 2026-12-10: Erfan's upper staircase

The same pipeline (`01_prepare_primary.py` / `02_bake_primary.py` with `GEM_PREFIX=gem_erfan GEM_LEVELS=3`):

- Triangles: 433,662 → 433,550 after repair, 108,387 optimized, in 8 chunks with 2048² baked atlases.
- Weld: 0.5 mm.
- Defects found and kept: 257 non-manifold edges and 2 inconsistent-winding edges. No degenerate or duplicate faces were found.
- Decimation deviation: median 1.9 mm, p95 6.7 mm, p99 15.6 mm; 0.30 % of samples over 5 cm.

Combined scene, gap infill and demo: see `reconstruction_report.md`.
