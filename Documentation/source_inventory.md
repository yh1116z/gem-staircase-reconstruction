# Source inventory: GEM Grand Staircase reconstruction

Inventory date: 2026-12-09. All originals were copied byte-for-byte (verified with `diff -rq`) into `GEM_Reconstruction/Original/` and made read-only. The source folders in `Documents/3D/` were not modified.

## Scans

All three scans are Polycam LiDAR exports in three formats each: textured OBJ (with MTL and JPEG textures), FBX, and untextured STL. The STL triangle counts match the OBJ face counts exactly, so the formats hold the same geometry. **The textured OBJ is used as the source of truth** because it carries UVs, per-vertex normals and plain material references.

None of the exports contains a point cloud, camera poses or raw capture images. Only the meshed result is available.

| Source | Original folder | Copy | OBJ size | FBX size | STL size | Vertices | Triangles | Mesh chunks / materials | Textures |
|---|---|---|---|---|---|---|---|---|---|
| Youssef, primary | `Youssef's Export/` | `Original/Youssef_Primary_Scan/` | 93.4 MB | 160.4 MB | 39.0 MB | 521,423 (404,490 after welding seams) | 779,451 | 28 / 28 | 27 × 4096², 1 × 4096×256 (76 MB JPEG) |
| Erfan, upper staircase | `Erfan's Exports/` | `Original/Erfan_Upper_Staircase/` | 49.2 MB | 89.4 MB | 21.7 MB | 267,899 (222,948 welded) | 433,662 | 13 / 13 | 12 × 4096², 1 × 4096×2336 (43 MB JPEG) |
| Additional1 | `Additional/Additional1/` | `Original/Additional_Scans/Additional1/` | 21.6 MB | 34.9 MB | 9.9 MB | 123,784 (103,975 welded) | 198,409 | 5 / 5 | 4 × 4096², 1 × 4096×1600 (14 MB JPEG) |
| Additional2 | `Additional/Additional2/` | `Original/Additional_Scans/Additional2/` | — | — | — | — | — | — | **Folder is empty.** Nothing was provided here. |

Materials: each chunk has one material, `Kd 1 1 1` plus a single diffuse texture (`map_Kd`). `Pm 1 / Pr 1` (metallic 1, roughness 1) are Polycam defaults and must not reach the web export, because a metallic value of 1 renders the scan dark in three.js. All texture references resolve, and no textures are missing.

Polycam splits each scan into chunks **by texture atlas, not by location**: every chunk spans almost the whole scan. The roughly 239k "boundary edges" in the primary scan are mostly these chunk seams, not real holes. Welding at 0.5 mm closes them; see the inspection report.

## Coordinate frames

- The OBJ files are **Y-up, in metres**, gravity-aligned (Polycam / ARKit). Blender's OBJ importer turns them into Blender Z-up through an object rotation of +90° about X. Exporting glTF from Blender converts back, so the glTF axes match the original OBJ axes exactly.
- Each export is **centred on its own bounding box**: the bounds are symmetric about 0. So the three scans **do not share a coordinate frame**, and their relative position has to be recovered by registration.
- Vertical axis: gravity-aligned in all three scans, confirmed by the dominant floor normal (eigen-analysis of the area-weighted normal tensor). Registration therefore needs only 4 degrees of freedom: rotation about the vertical axis plus a 3D translation.

## Reference photographs (`Images/`, 48 files, 156 MB)

- 23 JPG (5712×4284 or 4032×3024) and 25 HEIC (4032×3024).
- **7 HEIC files are byte-identical duplicates** with the suffix " 11.16.28 PM": IMG_4016, 4024, 4025, 4026, 4027, 4028, 4029. So there are 41 unique photos.
- Capture dates: 2026-12-01, 07:54–11:54 UTC (the bulk), 2026-12-01 15:38 (IMG_5253), and 2026-12-09 (IMG_5585, 5615, 5617, 8790–8793).
- Content: the Grand Staircase seen along its length (steps on one side, statue terraces, angled triangular wall panels, a glazed side wall), individual statues and stelae on plinths, and one view out of the window to the pyramids (IMG_8376). A contact sheet is in `diagnostics/reference_photo_contact_sheet.jpg`.
- The photos have no position or pose metadata relative to the scans, so they cannot be used for photogrammetric registration. They are useful for identifying landmarks: which statue is which.
