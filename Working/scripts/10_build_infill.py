"""Build the ESTIMATED infill layer (floor gaps, enclosing walls, ceiling) from the aligned scans.

Everything produced here is an estimate derived from the scans: it must stay in its own clearly
named layer ("INFILL_*") and never be mixed into scan geometry.

Method (2.5D, 0.25 m grid, primary/Blender frame, Z up):
  1. Floor height per cell = 10th percentile of upward-facing scan surfaces (primary + aligned Erfan).
  2. Walkable mask = scanned floor cells, morphologically closed (radius CLOSE_R) and with enclosed
     holes filled; regions under MIN_REGION_M2 are dropped (passing fragments).
  3. Missing heights: linear interpolation between scanned cells (stairs become ramps there).
  4. Base floor: heightfield over the whole mask, FLOOR_DROP below the scan so the scan stays on top
     and the base only shows where the scan has gaps.
  5. Walls: outline of the mask (pushed out one cell), simplified, extruded from just below the floor
     to WALL_H above the smoothed floor.
  6. Ceiling: smoothed floor + WALL_H, faces pointing down (separate layer, hidden by default).
Usage: python3 10_build_infill.py   (writes Working/Combined_Reconstruction/infill.npz + infill_mask.png)
"""
import numpy as np, json, os
from scipy import ndimage
from scipy.interpolate import griddata
from skimage import measure

SCR = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Alignment/face_samples"
ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
OUT = ROOT + "/Working/Combined_Reconstruction"
os.makedirs(OUT, exist_ok=True)
RES = 0.25; CLOSE_R = 2.5; MIN_REGION_M2 = 30.0; FLOOR_DROP = 0.04; WALL_H = 9.0; WALL_OUT_CELLS = 1
ERFAN_YAW = 171.6; ERFAN_T = np.array([-58.402, -17.949, 5.79])

def Rz(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

P = np.load(SCR + "/SRC_Youssef_Primary_fw.npy")
E = np.load(SCR + "/SRC_Erfan_Upper_fw.npy").copy()
E[:, :3] = E[:, :3] @ Rz(ERFAN_YAW).T + ERFAN_T
E[:, 3:6] = E[:, 3:6] @ Rz(ERFAN_YAW).T
A = np.vstack([P, E])
up = A[A[:, 5] > 0.9]

lo = up[:, :2].min(0) - 3; hi = up[:, :2].max(0) + 3
shape = tuple(np.ceil((hi - lo) / RES).astype(int) + 1)
ij = np.floor((up[:, :2] - lo) / RES).astype(int)
key = ij[:, 0] * shape[1] + ij[:, 1]
o = np.lexsort((up[:, 2], key)); key_s = key[o]; z_s = up[o, 2]
uk, start, cnt = np.unique(key_s, return_index=True, return_counts=True)
p10 = z_s[start + (cnt * 0.1).astype(int)]
H = np.full(shape, np.nan); H.flat[uk] = p10
known = ~np.isnan(H)

# walkable mask
r = int(round(CLOSE_R / RES)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = (xx ** 2 + yy ** 2) <= r * r
M = ndimage.binary_closing(known, structure=disk)
M = ndimage.binary_fill_holes(M) | known
lab, n = ndimage.label(M)
sizes = ndimage.sum(M, lab, range(1, n + 1)) * RES * RES
keep = np.isin(lab, 1 + np.where(sizes >= MIN_REGION_M2)[0])
M = keep
# interpolate missing heights inside the mask
ki = np.argwhere(known & M); mi = np.argwhere(M & ~known)
Hf = H.copy()
if len(mi):
    vals = griddata(ki, H[known & M], mi, method="linear")
    bad = np.isnan(vals)
    if bad.any(): vals[bad] = griddata(ki, H[known & M], mi[bad], method="nearest")
    Hf[tuple(mi.T)] = vals
Hf[~M] = np.nan
# smoothed height for wall tops / ceiling
Hn = np.where(M, Hf, 0.0); Wt = ndimage.gaussian_filter(M.astype(float), 6); Hs = ndimage.gaussian_filter(Hn, 6) / np.maximum(Wt, 1e-6)

def cell_xy(i, j): return lo + (np.stack([i, j], -1) + 0.5) * RES

# ---- base floor heightfield (cell centres, quads where all 4 cells are in mask)
idx = -np.ones(shape, int); cells = np.argwhere(M); idx[tuple(cells.T)] = np.arange(len(cells))
fv = np.c_[cell_xy(cells[:, 0], cells[:, 1]), Hf[tuple(cells.T)] - FLOOR_DROP]
q = M[:-1, :-1] & M[1:, :-1] & M[:-1, 1:] & M[1:, 1:]
qi = np.argwhere(q)
a = idx[qi[:, 0], qi[:, 1]]; b = idx[qi[:, 0] + 1, qi[:, 1]]; c = idx[qi[:, 0] + 1, qi[:, 1] + 1]; d = idx[qi[:, 0], qi[:, 1] + 1]
ff = np.vstack([np.c_[a, b, c], np.c_[a, c, d]])           # CCW seen from +Z (i ~ x, j ~ y)
covered = known[tuple(cells.T)]                              # per-vertex: under real scan?
# ---- ceiling (same grid, smoothed, facing down)
cv = np.c_[cell_xy(cells[:, 0], cells[:, 1]), Hs[tuple(cells.T)] + WALL_H]
cf = ff[:, ::-1].copy()
# ---- walls from outline
Mw = ndimage.binary_dilation(M, iterations=WALL_OUT_CELLS)
wv = []; wf = []
dist, (ni, nj) = ndimage.distance_transform_edt(~M, return_indices=True)   # nearest in-mask cell
for cont in measure.find_contours(np.pad(Mw, 1).astype(float), 0.5):
    cont = measure.approximate_polygon(cont - 1, tolerance=4.0)
    if len(cont) < 3: continue
    xy = lo + (cont + 0.5) * RES
    ii = np.clip(np.round(cont).astype(int), 0, np.array(shape) - 1)
    hb = Hf[ni[tuple(ii.T)], nj[tuple(ii.T)]]; ht = Hs[ni[tuple(ii.T)], nj[tuple(ii.T)]] + WALL_H
    base = len(wv)
    for (x, y), h0, h1 in zip(xy, hb, ht):
        wv.append((x, y, h0 - 0.3)); wv.append((x, y, h1))
    k = len(xy)
    for s in range(k - 1):
        p0, p1 = base + 2 * s, base + 2 * (s + 1)
        wf.append((p0, p1, p1 + 1)); wf.append((p0, p1 + 1, p0 + 1))
wv = np.array(wv); wf = np.array(wf)
# orient wall normals inwards (towards walkable area): check one sample per face
cen = wv[wf].mean(1); nrm = np.cross(wv[wf[:, 1]] - wv[wf[:, 0]], wv[wf[:, 2]] - wv[wf[:, 0]])
probe = cen[:, :2] + 0.6 * nrm[:, :2] / np.maximum(np.linalg.norm(nrm[:, :2], axis=1, keepdims=True), 1e-9)
pij = np.clip(np.floor((probe - lo) / RES).astype(int), 0, np.array(shape) - 1)
inside = M[pij[:, 0], pij[:, 1]]
flip = ~inside; wf[flip] = wf[flip][:, ::-1]

stats = {"grid_res_m": RES, "close_radius_m": CLOSE_R, "wall_height_above_floor_m": WALL_H,
         "walkable_area_m2": float(M.sum() * RES * RES), "scanned_floor_area_m2": float((known & M).sum() * RES * RES),
         "filled_floor_area_m2": float((M & ~known).sum() * RES * RES), "regions_kept": int((sizes >= MIN_REGION_M2).sum()),
         "regions_dropped": int((sizes < MIN_REGION_M2).sum()),
         "floor_tris": int(len(ff)), "wall_tris": int(len(wf)), "ceiling_tris": int(len(cf)), "wall_length_m": None}
seg = 0.0
for f in wf[::2]: seg += np.linalg.norm(wv[f[1], :2] - wv[f[0], :2])
stats["wall_length_m"] = round(float(seg), 1)
np.savez_compressed(OUT + "/infill.npz", floor_v=fv, floor_f=ff, floor_covered=covered, wall_v=wv, wall_f=wf, ceil_v=cv, ceil_f=cf,
                    lo=lo, res=RES, H=Hf, M=M, known=known)
json.dump(stats, open(OUT + "/infill_stats.json", "w"), indent=2)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(26, 12))
img = np.where(M, Hf, np.nan)
ax[0].imshow(img.T, origin="lower", cmap="turbo", extent=(lo[0], lo[0] + shape[0] * RES, lo[1], lo[1] + shape[1] * RES)); ax[0].set_title("walkable floor height (scanned + interpolated)")
st = np.zeros(shape + (3,)); st[known & M] = (0.2, 0.5, 0.9); st[M & ~known] = (1.0, 0.55, 0.1)
ax[1].imshow(np.transpose(st, (1, 0, 2)), origin="lower", extent=(lo[0], lo[0] + shape[0] * RES, lo[1], lo[1] + shape[1] * RES))
for f in wf[::2]: ax[1].plot(wv[f[:2], 0], wv[f[:2], 1], "r-", lw=0.8)
ax[1].set_title("blue = scanned floor, orange = ESTIMATED floor infill, red = ESTIMATED walls")
for a_ in ax: a_.set_aspect("equal"); a_.grid(alpha=.3)
plt.tight_layout(); plt.savefig(OUT + "/infill_mask.png", dpi=50)
print(json.dumps(stats))
