# GEM Staircase Navigator: PWA demo

Run it locally from the `Exports` folder (the demo loads `../gem_environment_draco.glb` and `../gem_environment_coordinates.json`):

```bash
cd GEM_Reconstruction/Exports && python3 -m http.server 8765 --bind 127.0.0.1
```

Then open http://127.0.0.1:8765/demo/ in Chrome, Edge or Safari. "Install app" in the browser menu adds it as a standalone app. After the first visit it works offline.

To deploy: copy `demo/`, `gem_environment_draco.glb` and `gem_environment_coordinates.json` to any HTTPS static host, keeping the same relative layout. A service worker needs HTTPS or localhost.

Controls:
- Drag to orbit, scroll or pinch to zoom.
- **Route** goes to a chosen destination. **Walk the staircase** plays a first-person walk-through.
- Click an exhibit pin to see its details.
- Layers can be toggled. Orange highlights mean estimated (not scanned) geometry.

URL option: `?model=../gem_environment.glb` loads the non-Draco file.
