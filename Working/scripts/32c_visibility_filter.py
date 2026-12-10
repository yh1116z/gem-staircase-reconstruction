"""Visibility test for every completion triangle (Poisson closures and mirrored twin-side triangles).
A completion surface is WRONG if, seen from anywhere a visitor could stand around the object, it hides a real
scanned surface that faces that visitor: that surface was visible, so the space in front of it is empty
(e.g. the opening of a naos, the gap between a statue's legs, a doorway). Such triangles are removed.
Legitimate closures (backs/undersides the scanner never saw) only hide the INSIDE of the scanned shell, which faces away.
Viewpoints: 24 directions x 3 heights on a ring around each object (radius >= 2.5 m).
In : patches_filtered.npz, mirror_faces_filtered.npz, scan_objects.npz, patches_report.json
Out: same two files, overwritten with the visible-safe subset (+ visibility_report.json)."""
import os, sys, json, numpy as np
import open3d as o3d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gem_polish_model as G
OUT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish"
G.load_fit()
D = np.load(OUT + "/scan_objects.npz"); V, F = D["V"].astype(np.float32), D["F"].astype(np.uint32)
scene = o3d.t.geometry.RaycastingScene(); scene.add_triangles(o3d.core.Tensor(V), o3d.core.Tensor(F))
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
def cast(o, d, tmax=np.inf):
    r = scene.cast_rays(o3d.core.Tensor(np.c_[o, d].astype(np.float32)))
    t = r["t_hit"].numpy(); pid = r["primitive_ids"].numpy().astype(np.int64); hit = np.isfinite(t) & (t < tmax)
    return t, pid, hit
def bad_triangles(cen, nrm, centre, radius, base_z, top_z):
    """cen: (n,3) triangle centroids (nudged along their normals), centre: object centre."""
    bad = np.zeros(len(cen), bool)
    ang = np.radians(np.arange(0, 360, 15))
    for zz in (base_z + 0.8, base_z + 1.6, max(base_z + 2.6, top_z + 0.5)):
        for a in ang:
            p = np.array([centre[0] + radius * np.cos(a), centre[1] + radius * np.sin(a), zz], np.float32)
            d = cen - p; L = np.linalg.norm(d, axis=1); d = d / L[:, None]
            facing = np.einsum("ij,ij->i", nrm, -d) > 0.05            # completion triangle faces this viewpoint
            if not facing.any(): continue
            idx = np.where(facing)[0]
            t1, _, h1 = cast(np.repeat(p[None], len(idx), 0), d[idx])
            vis = ~(h1 & (t1 < L[idx] - 0.03))                         # nothing scanned in front of it
            idx = idx[vis]
            if not len(idx): continue
            o2 = cen[idx] + d[idx] * 0.03
            t2, pid2, h2 = cast(o2, d[idx], 1.5)
            front = h2 & (np.einsum("ij,ij->i", fn[np.where(h2, pid2, 0)], d[idx]) < -0.2)   # scanned surface behind it faces the viewer
            bad[idx[front]] = True
    return bad
rep = json.load(open(OUT + "/patches_report.json"))["objects"]
# ---- Poisson closures
P = np.load(OUT + "/patches_filtered.npz"); pv, pf, pc, po = P["V"], P["F"], P["C"], P["obj"]
tri = pv[pf]; cen = tri.mean(1); nr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
pobj = po[pf[:, 0]]; badP = np.zeros(len(pf), bool)
for k in np.unique(pobj):
    m = pobj == k; r = rep[k]; c = np.array(r["centre"]); rad = max(2.5, 0.9 * r["footprint_diag_m"])
    base = float(G.floor_zD(*G.xy_to_uv(c[None, :2]))[0]) if np.ndim(G.floor_zD(*G.xy_to_uv(c[None, :2]))) else float(G.floor_zD(*G.xy_to_uv(c[None, :2])))
    # Poisson normals may point either way: test both orientations
    cc = cen[m]
    b1 = bad_triangles(cc + nr[m] * 0.01, nr[m], c, rad, base, base + r["height_m"])
    b2 = bad_triangles(cc - nr[m] * 0.01, -nr[m], c, rad, base, base + r["height_m"])
    badP[np.where(m)[0]] = b1 | b2
# drop small leftover islands created by the removal (loose shards): components < 60 triangles or < 0.08 m2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def islands(Fk, Vk, min_tris, min_area):
    if len(Fk) == 0: return np.zeros(0, bool)
    key = np.round(Vk / 0.001).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); W = inv[Fk]
    n = inv.max() + 1; r = np.concatenate([W[:, 0], W[:, 1], W[:, 2]]); c_ = np.concatenate([W[:, 1], W[:, 2], W[:, 0]])
    _, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c_)), shape=(n, n)), directed=False); fl = lab[W[:, 0]]
    t = Vk[Fk]; ar = 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    cnt = np.bincount(fl); area = np.bincount(fl, ar)
    return (cnt[fl] >= min_tris) & (area[fl] >= min_area)
keepP = ~badP
kp = np.where(keepP)[0]; keepP[kp[~islands(pf[kp], pv, 60, 0.08)]] = False
np.savez_compressed(OUT + "/patches_filtered.npz", V=pv, F=pf[keepP], C=pc, obj=po)
# ---- mirrored triangles
M = np.load(OUT + "/mirror_faces_filtered.npz"); keys, pids, planes = M["keys"], M["plane_id"], M["planes"]
V64 = D["V"]; Fc = np.round(V64[D["F"]].mean(1), 4); look = {tuple(k): i for i, k in enumerate(Fc)}
fidx = np.array([look.get(tuple(k), -1) for k in keys]); ok = fidx >= 0
badM = np.zeros(len(keys), bool)
for pid in np.unique(pids[ok]):
    m = ok & (pids == pid); nx, ny, d_ = planes[pid]; n3 = np.array([nx, ny, 0.0])
    t = V[F[fidx[m]]].astype(float); tR = t - 2 * ((t @ n3) - d_)[..., None] * n3
    nrR = -np.cross(tR[:, 1] - tR[:, 0], tR[:, 2] - tR[:, 0]); nrR /= np.maximum(np.linalg.norm(nrR, axis=1, keepdims=True), 1e-12)
    cR = tR.mean(1); allpts = np.vstack([cR, V[F[fidx[m]]].mean(1)]); c = 0.5 * (allpts.min(0) + allpts.max(0))
    foot = float(np.hypot(*(allpts.max(0) - allpts.min(0))[:2])); base = float(allpts[:, 2].min()); top = float(allpts[:, 2].max())
    badM[np.where(m)[0]] = bad_triangles(cR + nrR * 0.01, nrR, c, max(2.5, 0.9 * foot), base, top)
keepM = ok & ~badM
for pid in np.unique(pids[keepM]):
    m = np.where(keepM & (pids == pid))[0]; nx, ny, d_ = planes[pid]; n3 = np.array([nx, ny, 0.0])
    t = V64[D["F"][fidx[m]]]; tR = t - 2 * ((t @ n3) - d_)[..., None] * n3
    Vk = tR.reshape(-1, 3); Fk = np.arange(len(Vk)).reshape(-1, 3)
    keepM[m[~islands(Fk, Vk, 30, 0.05)]] = False
np.savez_compressed(OUT + "/mirror_faces_filtered.npz", keys=keys[keepM], plane_id=pids[keepM], planes=planes)
rp = {"closure_triangles": int(len(pf)), "closure_removed_hiding_scanned_surface": int(badP.sum()),
      "mirrored_triangles": int(ok.sum()), "mirrored_removed_hiding_scanned_surface": int(badM.sum()),
      "closure_kept": int(keepP.sum()), "mirrored_kept": int(keepM.sum())}
json.dump(rp, open(OUT + "/visibility_report.json", "w"), indent=1); print(json.dumps(rp))
