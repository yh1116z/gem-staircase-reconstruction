# Phase 1–2 inspection report: original scans (no changes made)

All measurements below were taken on unmodified in-memory imports of the original OBJ files. The scan data has not been changed. The working file `Working/inspection_originals_unmodified.blend` holds the three scans in separate collections, each in its original frame.

Axis note: sizes are given as **width (X) × height (Y, up) × depth (Z)** in metres, the glTF / RealityKit convention.

## 1. Youssef, primary scan

| Item | Value |
|---|---|
| Bounding box | 89.31 × 17.17 × 84.79 m, centred at the origin |
| Triangles / vertices | 779,451 / 521,423 (404,490 unique after welding chunk seams at 0.5 mm) |
| Surface area | 3,096 m²: about 2,042 m² facing up (floors, treads, plinth tops), 735 m² vertical (walls, risers, plinth sides), 76 m² facing down |
| Floor heights | Continuous from −8.6 m (ground floor) to about +0.5 m (top landing), with a few fragments up to +8 m |
| Connected parts (after welding) | **19**: two large parts (1,868 m² and 1,055 m²) and 17 small fragments of 0.8–35 m² |
| Holes (closed boundary loops) | 169 small holes with perimeter under 0.5 m; none between 0.5 and 10 m; 28 open boundaries over 10 m, which are the outer edges of the scanned area |
| Non-manifold edges | 426, scattered and local |
| Degenerate faces | 0 (welding collapsed 170 sliver triangles) |
| Textures | 28 JPEGs, 27 of them 4096×4096. Uncompressed in GPU memory that is about 1.8 GB, far too much for a phone or browser. |

What it shows (see `screenshots/original/primary_*.png` and `diagnostics/floor_heightmaps_all_scans.png`):

- **Upper stair band** (the larger part): the Grand Staircase flight with rows of statues on plinths, terraces and landings. It runs from about −7 m at its northeast end up to a flat landing at about −1 to 0 m at the west (x ≈ −45 to −25). This part has the most detail.
- **Lower stair band** (the second large part): a parallel sloped walkway or stair from about −8 m up to about −1 m. It has a tall wall carrying large lettering and a dark rectangular object, likely a screen or panel. Few statues.
- **Ground floor**: a flat floor at about −8.5 m extending east and northeast, plus a trail of small disconnected floor patches running to x ≈ +45 m. These are the walking path in and out, captured only in passing.
- **No ceiling**: the hall is far beyond LiDAR range, so only 76 m² of downward faces were captured. Walls are captured only to about 2–5 m above the floor and end in jagged, spiky edges.

### Area classification

| Area | Classification | Evidence |
|---|---|---|
| Upper stair band: treads, landings, plinths, statues, side wall | **Reliable** | Dense geometry; the step and landing profile is consistent; the Additional1 re-scan matches it independently (74% of surface within 10 cm) |
| West top landing (z ≈ −1 to 0) | **Reliable** (floor) / **Incomplete** (surroundings) | Floor is dense; its western edge is open |
| Lower stair band floor and lettered wall | **Reliable** within the band itself | Dense geometry, clean planar wall |
| Position and angle of the lower band relative to the upper band | **Uncertain** | The two bands are **separate parts with no mesh connection**, and a wedge-shaped gap opens between them (~45° apart in plan). Their relative pose rests only on Polycam's device tracking, which can drift on long scans. Nothing in the scan confirms it; a floor plan or a tape measurement would. |
| Ground floor near the stair foot | **Reliable** | |
| Trail of floor patches east of x ≈ 20 m (about 10 fragments) | **Incomplete** | Patches captured in passing, with gaps between them |
| Thin vertical slivers at x ≈ −44 (heights +1 to +5 m) | **Minor defect / uncertain** | 0.3–0.5 m wide parts not connected to anything; probably a glancing capture of a tall surface |
| 169 small holes (perimeter under 0.5 m) | **Minor defect** | Surrounded by surface on all sides; safe to fill |
| Wall tops: jagged "flame" edges | **Incomplete** | Limit of the LiDAR's range. These must not be straightened or extended. |
| Ceiling, upper walls, glazing | **Incomplete / not captured** | |

## 2. Erfan, upper staircase

| Item | Value |
|---|---|
| Bounding box | 58.65 × 13.79 × 41.45 m |
| Triangles / vertices | 433,662 / 267,899 (222,948 welded) |
| Surface area | 1,393 m²: 793 facing up, 378 vertical, 49 facing down |
| Floor heights | From −6.9 m (flat area with plinths at the west end) up a stair flight to about −0.5 to 0 m (a broad landing with plinths at the east end), with fragments up to +6.9 m |
| Connected parts | 12: one main part (1,282 m²) and 11 fragments of 3.8–22 m², mostly high wall or statue fragments |
| Holes | 104 under 0.5 m, 8 between 2 and 10 m (need checking: may be areas the scanner never saw, such as behind plinths), 10 outer boundaries |
| Non-manifold edges | 257 |
| Textures | 13 JPEGs: 12 at 4096², one at 4096×2336 |

Content: a staircase flight lined with columns, statues and stelae on plinths, with landings at both ends. Classification: the main flight and the end landings are **Reliable**. The fragments above +3 m are **Incomplete** (partial captures of walls and statues). The 2–10 m holes are **Incomplete**.

## 3. Additional1

| Item | Value |
|---|---|
| Bounding box | 33.37 × 15.27 × 28.47 m |
| Triangles / vertices | 198,409 / 123,784 (103,975 welded) |
| Connected parts | 6: one main part (478 m²), one wall piece (60 m²), 4 small fragments |
| Holes | 53 under 0.5 m, 3 between 2 and 10 m, 7 outer boundaries |

**Finding: Additional1 is a second scan of part of the primary staircase.** Registration converges to the same pose from every starting guess: rotation 359.91° about the vertical axis, translation (−16.89, +10.90, +1.24) m in Blender axes. In glTF Y-up axes that is (−16.89, +1.24, −10.90). After registration:

- 98% of its surface lies within 1 m of the primary scan;
- 74% lies within 10 cm, and 94% within 25 cm;
- the RMS distance is 5.3 cm.

It adds almost no new coverage. Merging it would create duplicate, z-fighting surfaces. Recommended use: independent evidence when classifying the primary scan, and possibly a source for hole repair or texture comparison. It should not become part of the combined mesh. See `diagnostics/additional1_registered_to_primary.png`.

## 4. Scale and units

- Polycam LiDAR exports are metric. The scale comes from the iPhone's LiDAR depth plus visual-inertial tracking, which is typically accurate to about 1–2% over tens of metres, and drift grows with path length.
- **The scale has not been checked against a real measurement yet.** Suggested calibration: measure two or three things on site with a tape or laser measure, such as one riser height, the width of one plinth, and the distance between two statue plinths. Compare them with the same distances in the scan, then apply one uniform scale if the error is over 1%. Until then, the scale is recorded as *"device-metric, not independently verified"*.

## 5. Main problems, ranked

1. **Erfan's scan cannot be placed on the primary scan from geometry alone** (details in `alignment_report.md`). This blocks the combined environment.
2. **Texture memory**: 46 textures of 4096² across the scans. Fine on disk, unusable as-is in a browser or on an iPhone.
3. **Triangle count**: 0.78M (primary) plus 0.43M (Erfan) is heavy for mobile web, but it can be reduced without losing architectural detail.
4. The two large parts of the primary scan are not connected, so their relative pose is uncertain.
5. Small issues that are safe to fix: chunk seams (welding), 169 + 104 small holes, about 700 non-manifold edges, and floating fragments.
6. Incomplete areas that must stay open: ceiling, wall tops, the eastern walking trail, and the outer scan edges.

## 6. Proposed repairs (not started)

| Operation | Scope | Basis |
|---|---|---|
| Weld chunk seams (0.5 mm) | All scans | Exact duplicate vertices; changes no geometry |
| Remove degenerate faces | All | Zero-area triangles |
| Fill holes with perimeter under 0.5 m | All | Surrounded by scanned surface (conservative geometric assumption) |
| Fix non-manifold edges | Local | Only where no visible geometry is lost |
| Recalculate normals consistently | All | The scan's own normals are mostly correct; only flipped patches are fixed |
| Fragments | Review one by one | Keep any that are real architecture (wall pieces, statues); remove only clear noise, such as unattached slivers under 1 m² |
| Smoothing | None by default | Treads, risers and plinth edges are the identifying detail |
| Decimation | Target set after a browser test; first try about 250–350k triangles for the combined scene, keeping planar areas at the edges (planar decimation) | Measured, not arbitrary |
| Textures | Re-bake each scan to a few 2048² atlases (original JPEG content, resampled; no new imagery), then KTX2/Basis for the web | Memory budget |
| Materials | One unlit or low-roughness, non-metallic material per atlas; Polycam's `Pm 1` removed | Correct look in three.js and RealityKit |
