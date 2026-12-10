# Before vs after: baseline scene vs polished v2

- **Before:** tag `v0.1-baseline` (`Exports/gem_environment_draco.glb`, with the baseline web demo).
- **After:** commit `cd9bf25` (`Exports/gem_polished_draco.glb`, with the current web demo).

Both scenes use the same coordinate frame (`gem-great-hall-demo-v1`). Every pair was rendered in the web demo from **identical camera positions** in headless Chrome, with the UI and exhibit markers hidden.

- [comparison_scene.jpg](comparison_scene.jpg): 7 views of the whole space
- [comparison_statues.jpg](comparison_statues.jpg): 5 exhibit close-ups
- `pairs/`: the individual full-size images (`*_before.jpg` / `*_after.jpg`)

## Interactive comparison

Open `Exports/demo/compare.html`, or use the "⇔ Compare with the previous version" link in the navigation demo. Both scenes load together with one shared camera, and you can fly anywhere. There are three modes:

- **Slider:** drag the gold handle.
- **Side by side.**
- **Flip:** press Space to toggle.

The dropdown has the same 12 viewpoints as the images. Screenshot: [compare_viewer.jpg](compare_viewer.jpg).

On the upper landing (Erfan's scan) the statues sit up to about 2 m apart between the two versions. v2 corrected that scan's alignment (yaw 2.95°, 1.85 m along the climb) so its steps meet the lower flight on the same levels, so the same camera frames the objects slightly differently there.

## What changed

| | Before (baseline) | After (polished v2) |
|---|---|---|
| **Room** | Open scan "island" floating in black, with flat grey estimated filler walls that follow the edge of the scan | Closed hall box with limestone walls, faceted ceiling and a clerestory band (textures from the reference photos). The unscanned middle of the stairs is a solid wall block |
| **Stairs** | Raw scanned floor: melted and torn on the flights; the two scans' flights were not exactly on the same levels | Measured step geometry with matched levels across both scans, covering the full width. The real scanned floor texture is baked onto it; where never scanned, stone grain sampled from the scan |
| **Statues** | Raw scan, with open backs and torn edges | Mirrored twin side where the statue is symmetric, plus closure of unseen backs. A visibility test keeps real openings open (shrine interior, naos, gateways). Shards and slivers are hidden |
| **Stray geometry** | Torn scans of wall surfaces, pieces outside the hall, floating specks | Moved to the hidden `scan_outside_room` layer (not deleted) |
| **Honesty** | | Every estimated surface is tagged, and "Highlight estimated parts" in the demo tints it orange |

## Where it is still limited

Some statues were seen from one side only, and the tallest colossi are the worst case. These still show torn edges, because completing them would mean inventing sculpture. The positions of the walls, ceiling and glazing are estimates from photos, not a survey.
