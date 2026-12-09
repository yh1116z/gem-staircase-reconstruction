# Alignment report: Erfan's scan RESOLVED (architecture-constrained estimate), Additional1 DONE

> Update 2026-12-10: the Erfan section below records the original blocker. The resolution is in the section "Erfan → primary: RESOLVED" at the end.

The primary scan (Youssef) is the reference frame. Every scan is gravity-aligned, so registration solves 4 degrees of freedom: yaw about the vertical axis plus a 3D translation. Scripts and raw results are in `Working/Alignment/`.

## Method

1. Each scan is turned into area-weighted surface samples (face centres plus world-space normals), voxel-downsampled to 5–10 cm.
2. **Global search**: yaw is tried in 1–2° steps over 360°. For each yaw, the plan-view occupancy maps of vertical surfaces (walls, plinth sides) and floors are cross-correlated by FFT to find the best horizontal shift. The vertical offset comes from a histogram of floor-height differences. The top 40 candidates are scored by the share of points within 15 cm.
3. **Refinement**: point-to-plane ICP (yaw plus translation) from each candidate, with a matching distance that shrinks from 1 m to 10 cm.
4. **Acceptance test**: among the points of the moving scan that lie within 1 m of the reference, the share within 5, 10 and 25 cm. Two scans of the same real surfaces should score over 60% within 10 cm. Scans that only roughly resemble each other score well below that.

## Additional1 → primary: ACCEPTED

| | |
|---|---|
| Yaw | 359.91° |
| Translation (Blender X, Y, Z-up) | (−16.89, +10.90, +1.24) m |
| Translation (glTF X, Y-up, Z) | (−16.89, +1.24, −10.90) m |
| All 9 nearby starting guesses converge to the same pose | yes |
| Within 10 cm / 25 cm (of points within 1 m) | 74% / 94% |
| RMS | 5.3 cm |

The result: Additional1 re-scans part of the primary staircase. It is redundant coverage and is kept separate (see the inspection report).

## Erfan → primary: NOT RESOLVED

| Test | Best pose | Within 10 cm | Verdict |
|---|---|---|---|
| Full scans, global search | yaw 181.6°, offset (−17.15, 14.71, −0.16) | 15% | **Rejected.** The floor-height profiles line up flight for flight, but the surfaces do not coincide: plinths and walls are off. The Grand Staircase repeats a similar flight-and-landing pattern, and this is a false match caused by that repetition. It does confirm that Erfan's scan is *not* a duplicate of the primary flight. |
| Full scans, second-best family | yaw ≈ 11–24°, Δz +5.53 to +5.75 m | 14–22% | **Inconclusive.** |
| Primary top (z > −2.6) vs Erfan bottom (z < −4.3) | yaw 9–24°, offset (−12.9 to −16.1, 7.1 to 11.0), Δz **+5.53 m** | 14–15% | **Inconclusive.** The vertical offset is very stable: Erfan's bottom landing sits at the same height as the primary's top landing. But the yaw spreads over ±7° and the horizontal position over ±2 m. In every candidate, Erfan's plinths and walls **pass through** the primary scan's plinths and walls (`diagnostics/erfan_candidates_top_landing_search.png`), which is physically impossible. |

### What this means

- The only shared surface is, at best, a **flat landing**. A flat floor fixes the height but not the rotation or horizontal position, so automatic registration cannot place Erfan's scan reliably.
- The one fairly well supported finding: **Erfan's lowest landing is about 5.53 m above Erfan's own origin relative to the primary frame**, consistent with it starting at the primary scan's top landing (z ≈ −1.0 to −1.4 m in the primary frame). Even this assumes the two landings are the same physical floor.
- Following the rules, Erfan's scan has **not** been stacked or placed by eye.

### What would resolve it (any one of these)

1. **A shared landmark**: one statue, stela, column or plinth that appears at the *top* of Youssef's scan and at the *bottom* of Erfan's, identified by someone who was there, or shown in a photo taken at the join. Two landmarks fix yaw and position; one landmark plus the wall direction also works.
2. **A short bridging scan** that starts on the primary's top landing and walks a few metres up Erfan's flight, overlapping both by at least 3–5 m and including walls or plinths. `Additional/Additional2/` is empty; if that capture exists, it may be exactly this.
3. **A floor plan or section drawing** of the Grand Staircase showing the flight directions and landing positions.


## Erfan → primary: RESOLVED (architecture-constrained estimate, 2026-12-10)

Free registration still fails: the overlap is a flat landing, which constrains only height. So the pose uses the staircase itself:

1. **Axis constraint.** The main flight in both scans was fitted by PCA on upward-facing stair surfaces. Both have an **8.3° slope** and about **13 m width**. Erfan's flight axis was made collinear with the primary statue flight, which sets yaw (171.6°) and lateral offset.
2. **Along-axis offset and height.** These come from matching 1-D floor-height profiles along the shared axis. The best match puts Erfan's lower landing on the primary top landing over about 11 m of overlap. There, 85–94 % of the overlapping profile agrees within 6 cm (median 2.5 cm), with dz = 5.78–5.80 m.
3. **Rejected:** free 4-DOF ICP from this pose slid 9–12° in yaw (only 38 % of points within 10 cm).

| Parameter | Value |
|---|---|
| Rotation about up axis | 171.6° |
| Translation, Blender primary frame | (-58.402, -17.949, 5.79) m |
| Translation, gem frame (glTF, after the ground shift) | (-58.402, 13.994, 17.949) m |
| Uncertainty | height ±0.05 m · along axis ±2 m · lateral ±0.5 m · yaw ±3° |

**Use:** Erfan's flight is a separate node (`scan_erfan_upper`), so the pose can be replaced without touching anything else. To confirm it, a single overlapping scan pass from the primary top landing onto the first steps of the upper flight would allow a proper ICP check.
