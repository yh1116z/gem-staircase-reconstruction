"""Navigation data for the demo, derived from the aligned scans (primary/Blender frame -> gem glTF frame).

- Exhibit candidates: compact, tall vertical objects (statues, stelae, columns) standing on the floor.
  They are NOT identified by name; ids are exhibit_NN.
- Main route: polyline up the staircase axis (primary upper flight -> shared landing -> Erfan flight),
  pushed sideways away from obstacles, heights from the scanned floor.
Writes Working/Combined_Reconstruction/nav.json (gem-great-hall-demo-v1 coordinates).
"""
import numpy as np, json
from scipy import ndimage

SCR = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Alignment/face_samples"
ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
D = np.load(ROOT + "/Working/Combined_Reconstruction/infill.npz")
H, M, known, lo, RES = D["H"], D["M"], D["known"], D["lo"], float(D["res"])
DZ = 8.2039
ERFAN_YAW = 171.6; ERFAN_T = np.array([-58.402, -17.949, 5.79])
def Rz(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def to_gem(p): return [round(float(p[0]), 3), round(float(p[2] + DZ), 3), round(float(-p[1]), 3)]
def cell(p): return np.clip(np.floor((np.asarray(p)[..., :2] - lo) / RES).astype(int), 0, np.array(H.shape) - 1)

P = np.load(SCR + "/SRC_Youssef_Primary_fw.npy"); E = np.load(SCR + "/SRC_Erfan_Upper_fw.npy").copy()
E[:, :3] = E[:, :3] @ Rz(ERFAN_YAW).T + ERFAN_T; E[:, 3:6] = E[:, 3:6] @ Rz(ERFAN_YAW).T
A = np.vstack([np.c_[P, np.zeros(len(P))], np.c_[E, np.ones(len(E))]])

# ---------- exhibits: vertical surfaces 1.0-5 m above the local floor, compact footprint
V = A[np.abs(A[:, 5]) < 0.35]
ij = cell(V[:, :3]); hf = H[ij[:, 0], ij[:, 1]]
ok = ~np.isnan(hf); hab = V[:, 2] - np.where(ok, hf, 0)
tall = V[ok & (hab > 1.0) & (hab < 5.0)]
T = np.zeros(H.shape, bool); tij = cell(tall[:, :3]); T[tij[:, 0], tij[:, 1]] = True
T = ndimage.binary_closing(T, iterations=1)
lab, n = ndimage.label(ndimage.binary_dilation(T, iterations=1))
exhibits = []
for k in range(1, n + 1):
    cells = np.argwhere(lab == k)
    area = len(cells) * RES * RES
    ext = (cells.max(0) - cells.min(0) + 1) * RES
    if area < 0.4 or area > 14 or ext.max() > 5.0: continue
    pts = tall[(lab[tij[:, 0], tij[:, 1]] == k)]
    if len(pts) < 30: continue
    c = pts[:, :2].mean(0); ci = cell(c); floor = H[ci[0], ci[1]]
    if np.isnan(floor): continue
    top = float(np.percentile(pts[:, 2], 98))
    src = "erfan_upper" if pts[:, 7].mean() > 0.5 else "youssef_primary"
    exhibits.append({"c": c, "floor": float(floor), "top": top, "area": area, "src": src})
exhibits.sort(key=lambda e: (e["c"][0], e["c"][1]))
ex_out = []
for i, e in enumerate(exhibits):
    ex_out.append({"id": f"exhibit_{i + 1:02d}", "name": None,
                   "kind": "tall object on floor (statue / stela / column candidate)",
                   "position": to_gem([e["c"][0], e["c"][1], e["floor"]]),
                   "top_height": round(e["top"] + DZ, 2), "object_height_m": round(e["top"] - e["floor"], 2),
                   "footprint_m2": round(e["area"], 2), "source_scan": e["src"], "identified": False})

# ---------- main route along the staircase axis
yawP = np.radians(-139.9); ax = np.array([np.cos(yawP), np.sin(yawP)]); pp = np.array([-ax[1], ax[0]])
cP = np.array([-12.97, 15.4])
# obstacle map: cells occupied by tall objects or walls (vertical surfaces 0.3-2 m above floor), plus non-walkable
low = V[ok & (hab > 0.3) & (hab < 2.0)]
O = np.zeros(H.shape, bool); oij = cell(low[:, :3]); O[oij[:, 0], oij[:, 1]] = True
O = ndimage.binary_dilation(O, iterations=3) | ~M       # 0.75 m clearance
clear = ndimage.distance_transform_edt(~O) * RES
route = []; w_prev = 0.0
for s in np.arange(-42, 84.1, 1.5):
    best = None
    for w in np.arange(-6, 6.01, 0.25):
        q = cP + s * ax + w * pp; ci = cell(q)
        if O[ci[0], ci[1]]: continue
        cost = abs(w - w_prev) * 1.0 + abs(w) * 0.15 - min(clear[ci[0], ci[1]], 2.0) * 0.8
        if best is None or cost < best[0]: best = (cost, w, q, ci)
    if best is None: continue
    _, w_prev, q, ci = best
    z = H[ci[0], ci[1]]
    if np.isnan(z): continue
    route.append(to_gem([q[0], q[1], z + 0.05]))
# light smoothing of the route in plan and height
R = np.array(route)
if len(R) > 4:
    Rs = R.copy()
    for k in range(1, len(R) - 1): Rs[k] = 0.25 * R[k - 1] + 0.5 * R[k] + 0.25 * R[k + 1]
    R = Rs
route_nodes = [{"id": f"r{i:03d}", "position": [round(float(v), 3) for v in p]} for i, p in enumerate(R)]
nav = {"coordinate_system": "gem-great-hall-demo-v1",
       "route_main_staircase": {"description": "Ground level at the foot of the statue flight -> shared landing -> Erfan's upper flight -> upper landing. Auto-generated along the scanned floor; obstacle clearance 0.75 m.",
                                "nodes": route_nodes, "edges": [[i, i + 1] for i in range(len(route_nodes) - 1)]},
       "exhibits": ex_out}
json.dump(nav, open(ROOT + "/Working/Combined_Reconstruction/nav.json", "w"), indent=1)
print("exhibits", len(ex_out), "route nodes", len(route_nodes), "route start", route_nodes[0]["position"], "end", route_nodes[-1]["position"])
