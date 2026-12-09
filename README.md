# GEM Grand Staircase: LiDAR reconstruction and navigation demo

This repo holds the repair, alignment, optimization, gap infill and PWA demo built from Polycam LiDAR scans of the Grand Egyptian Museum Grand Staircase. Coordinates use the frame `gem-great-hall-demo-v1` (metres, +Y up, ground floor at Y = 0).

| Folder | Contents |
|---|---|
| `Original/` | Untouched read-only copies of the source scans (primary, Erfan upper staircase, Additional1) and photos |
| `Working/` | Pipeline scripts (`Working/scripts/01…12`), alignment data, intermediate .blend files, logs |
| `Exports/` | Final deliverables: `gem_environment.glb` / `_draco.glb` / `.usdz` / `.blend`, `gem_environment_coordinates.json`, `demo/` (PWA) |
| `Documentation/` | Inspection, alignment, repair and reconstruction reports, validation, screenshots |

Start with `Documentation/reconstruction_report.md`. To run the demo, see `Exports/demo/README.md`.

Large binary files (meshes, textures, .blend) are stored with **Git LFS**. Run `git lfs install` before cloning.

Status: work in progress. Erfan's placement is an architecture-constrained estimate, the infill layers are estimates, and the exhibits are not yet identified.
