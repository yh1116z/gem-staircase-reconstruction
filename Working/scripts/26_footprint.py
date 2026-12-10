"""Room footprint = areas the scans actually cover (closed over small gaps). Large unscanned areas
(e.g. the empty middle between the two scanned strips) are treated as solid wall, per the user."""
import sys, json, numpy as np
from scipy import ndimage
from skimage import measure
sys.path.insert(0, "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/scripts"); import gem_polish_model as G
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
A = np.load("combined_faces_gem_z.npy"); u, v = G.xy_to_uv(A[:, :2]); z = A[:, 2]
RES = 0.25; ulo, vlo = -50.0, -50.0; nu, nv = int(135 / RES), int(100 / RES)
i = ((u - ulo) / RES).astype(int); j = ((v - vlo) / RES).astype(int); ok = (i >= 0) & (i < nu) & (j >= 0) & (j < nv) & (u < G.U_END)
# floor evidence: upward faces near the stair/floor model
fl = ok & (A[:, 5] > 0.8) & (np.abs(z - G.floor_zD(u, v)) < 0.6)
M0 = np.zeros((nu, nv), bool); M0[i[fl], j[fl]] = True
r = int(2.0 / RES); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = xx ** 2 + yy ** 2 <= r * r
M = ndimage.binary_closing(M0, structure=disk, iterations=1)
def fill_small_holes(m, max_m2):
    h = ndimage.binary_fill_holes(m) & ~m; hl, hn = ndimage.label(h)
    hs = ndimage.sum(h, hl, range(1, hn + 1)) * RES * RES
    return m | np.isin(hl, 1 + np.where(hs < max_m2)[0])
M = fill_small_holes(M, 80.0)          # small unscanned patches are floor; large enclosed gaps (the middle block) stay wall
M = ndimage.binary_opening(M, structure=np.ones((5, 5)))          # drop thin slivers
lab, n = ndimage.label(M); sizes = ndimage.sum(M, lab, range(1, n + 1)) * RES * RES
M = np.isin(lab, 1 + np.where(sizes >= 40)[0])
# everything standing in the room must be inside: add object footprints (cells with any scan) dilated 0.5 m, if adjacent
Mall = np.zeros_like(M); Mall[i[ok], j[ok]] = True
M = M | (ndimage.binary_dilation(Mall, iterations=2) & ndimage.binary_dilation(M, iterations=8))
M = fill_small_holes(ndimage.binary_closing(M, structure=np.ones((5, 5))), 80.0)
lab, n = ndimage.label(M); sizes = ndimage.sum(M, lab, range(1, n + 1)); M = lab == (1 + np.argmax(sizes))
# walls are traced 1.5 m OUTSIDE the scanned area, so the straightened wall line (tolerance 1.5 m) never cuts a scanned object
rw = int(1.5 / RES); yy, xx = np.mgrid[-rw:rw + 1, -rw:rw + 1]; Mw = ndimage.binary_dilation(M, structure=xx ** 2 + yy ** 2 <= rw * rw)
loops = []
for cont in measure.find_contours(np.pad(Mw, 1).astype(float), 0.5):
    if len(cont) < 20: continue
    poly = measure.approximate_polygon(cont - 1, tolerance=6.0)
    uvp = np.c_[ulo + (poly[:, 0] + 0.5) * RES, vlo + (poly[:, 1] + 0.5) * RES]
    if np.allclose(uvp[0], uvp[-1]): uvp = uvp[:-1]
    if len(uvp) < 3: continue
    # orient so the ROOM is on the left of every edge: test a point just left of the longest edge
    k = np.argmax(np.linalg.norm(np.roll(uvp, -1, 0) - uvp, axis=1)); a_, b_ = uvp[k], uvp[(k + 1) % len(uvp)]
    d = (b_ - a_) / np.linalg.norm(b_ - a_); left = (a_ + b_) / 2 + 0.6 * np.array([-d[1], d[0]])
    li, lj = int((left[0] - ulo) / RES), int((left[1] - vlo) / RES)
    if not Mw[np.clip(li, 0, nu - 1), np.clip(lj, 0, nv - 1)]: uvp = uvp[::-1]
    loops.append(uvp)
area = float(M.sum() * RES * RES)
uvp = np.vstack(loops)
np.savez("footprint.npz", M=M, Mw=Mw, ulo=ulo, vlo=vlo, res=RES, poly=uvp, loop_len=np.array([len(l) for l in loops]))
fig, ax = plt.subplots(figsize=(20, 14)); ext = (ulo, ulo + nu * RES, vlo, vlo + nv * RES)
ax.imshow(np.where(M, 1, 0).T, origin="lower", extent=ext, cmap="Greys", vmin=0, vmax=2)
ax.scatter(u[ok][::40], v[ok][::40], s=.2, c=z[ok][::40], cmap="turbo")
for l in loops: ax.plot(np.r_[l[:, 0], l[:1, 0]], np.r_[l[:, 1], l[:1, 1]], "r-", lw=2)
ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title(f"room footprint {area:.0f} m2 (grey); red = walls; white inside = solid wall block")
plt.tight_layout(); plt.savefig("footprint.png", dpi=45)
print("footprint area", round(area), "m2, loops", [len(l) for l in loops])
