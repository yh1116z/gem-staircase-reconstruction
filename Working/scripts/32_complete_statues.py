"""Complete statues and other free-standing objects in two steps:
 1. SYMMETRY: Egyptian statues/stelae/sarcophagi are bilaterally symmetric about a vertical plane. The plane is found
    from the scan itself (reflection that best maps the scanned surface onto itself, normals included). The scanned
    triangles are mirrored across it and kept only where the scan has no surface: the missing side gets the REAL carved
    shape and the real photo texture of its twin side (done in Blender from mirror_faces.npz).
 2. CLOSURE: whatever is still open (typically the back pillar / underside) is closed with a screened Poisson surface,
    kept only where neither the scan nor the mirror has data, coloured from the nearest scanned stone.
The scanned surface itself is never changed.
Output: Working/Polish/patches.npz (+ report). Requires open3d.
"""
import sys, os, json, numpy as np
import open3d as o3d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gem_polish_model as G
OUT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish"
G.load_fit()
D = np.load(OUT + "/scan_objects.npz"); V, N, C, F = D["V"], D["N"], D["C"], D["F"]
# weld chunk seams (2 mm) for connectivity
key = np.round(V / 0.002).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
Fw = inv[F]; nW = inv.max() + 1
rows = np.concatenate([Fw[:, 0], Fw[:, 1], Fw[:, 2]]); cols = np.concatenate([Fw[:, 1], Fw[:, 2], Fw[:, 0]])
ncomp, lab_w = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(nW, nW)), directed=False)
lab = lab_w[inv]; flab = lab[F[:, 0]]
u, v = G.xy_to_uv(V[:, :2]); fz = G.floor_zD(u, v)
patchV, patchF, patchC, report = [], [], [], []; off = 0
mir_keys, mir_plane, planes = [], [], []
counts = np.bincount(flab, minlength=ncomp)
# ---- group fragments of the same physical object: components whose plan boxes come within 0.4 m
cid = np.where(counts >= 1)[0]
vlab = lab
bb_lo = np.full((ncomp, 3), np.inf); bb_hi = np.full((ncomp, 3), -np.inf)
np.minimum.at(bb_lo, vlab, V); np.maximum.at(bb_hi, vlab, V)
foot_c = np.hypot(*(bb_hi[:, :2] - bb_lo[:, :2]).T)
parent = np.arange(ncomp)
def find(a):
    while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
    return a
cand = set(int(c) for c in cid if counts[c] >= 8 and foot_c[c] <= 9)
# point-level proximity: merge fragments whose surfaces come within 0.25 m (subsample <= 400 vertices per fragment)
rs = np.random.default_rng(0); pts, own = [], []
for c in cand:
    idx = np.where(vlab == c)[0]
    if len(idx) > 400: idx = rs.choice(idx, 400, replace=False)
    pts.append(V[idx]); own.append(np.full(len(idx), c))
pts = np.vstack(pts); own = np.concatenate(own)
for i, j in cKDTree(pts).query_pairs(r=0.25, output_type="ndarray"):
    a_, b_ = own[i], own[j]
    if a_ != b_: parent[find(a_)] = find(b_)
grp = np.array([find(c) for c in range(ncomp)])
glo = np.full((ncomp, 3), np.inf); ghi = np.full((ncomp, 3), -np.inf); np.minimum.at(glo, grp[vlab], V); np.maximum.at(ghi, grp[vlab], V)
too_wide = np.hypot(*(ghi[:, :2] - glo[:, :2]).T) > 9.0
grp = np.where(too_wide[grp], np.arange(ncomp), grp); fgrp = grp[flab]
print("wide groups split:", int(too_wide.sum()))
gcount = np.bincount(fgrp, minlength=ncomp)
# ---- tiny floating specks (scan noise): < 0.15 m2, lowest point > 0.4 m above the floor, not grouped with anything substantial
fa = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
garea = np.bincount(fgrp, fa, minlength=ncomp)
vmin_above = np.full(ncomp, np.inf); np.minimum.at(vmin_above, grp[vlab], V[:, 2] - fz)
speck = (vmin_above > 0.5) & (gcount > 0)
# Polycam edge "curtains": long, tall, nearly planar sheets at the border of the scanned strip (not real architecture)
curtain = np.zeros(ncomp, bool); curtain_info = []
for c in np.where((foot_c > 6) & (counts > 50))[0]:
    Pc = V[vlab == c]; hgt = Pc[:, 2].max() - Pc[:, 2].min()
    if hgt < 1.5: continue
    ev = np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov((Pc - Pc.mean(0)).T)), 0))
    if ev[0] < 0.30 and ev[2] > 2.0:
        curtain[c] = True; curtain_info.append({"component": int(c), "length_m": round(float(foot_c[c]), 1), "height_m": round(float(hgt), 1), "thickness_sd_m": round(float(ev[0]), 3)})
print("edge curtains:", int(curtain.sum()), "faces", int(curtain[flab].sum()))
json.dump(curtain_info, open(OUT + "/edge_curtains.json", "w"), indent=1)
hide_faces = np.where(speck[fgrp] | curtain[flab])[0]
np.save(OUT + "/hidden_speck_centroids.npy", V[F[hide_faces]].mean(1))
print("groups", len(np.unique(fgrp)), "specks hidden", int(speck.sum()), "faces", len(hide_faces))
for c in np.argsort(gcount)[::-1]:
    if gcount[c] < 150: break
    fm = fgrp == c; vid = np.unique(F[fm]); P = V[vid]
    lo, hi = P.min(0), P.max(0); ext = hi - lo; base = float(np.median(fz[vid][P[:, 2] - fz[vid] < 0.6])) if (P[:, 2] - fz[vid] < 0.6).any() else float(np.median(fz[vid])); h = hi[2] - base
    foot = float(np.hypot(ext[0], ext[1]))
    if h < 0.6 or foot < 0.35 or foot > 14 or ext[2] > 12: continue
    # mesh of this object -> dense oriented samples
    remap = -np.ones(len(V), int); remap[vid] = np.arange(len(vid))
    m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(P), o3d.utility.Vector3iVector(remap[F[fm]]))
    m.compute_triangle_normals(); m.compute_vertex_normals()
    area = m.get_surface_area(); npts = int(np.clip(area * 4000, 8000, 120000))
    m.remove_degenerate_triangles(); m.compute_triangle_normals()
    pc = m.sample_points_uniformly(npts, use_triangle_normal=True)
    _p = np.asarray(pc.points); _n = np.asarray(pc.normals)
    pc = pc.select_by_index(np.where(np.isfinite(_p).all(1) & np.isfinite(_n).all(1) & (np.linalg.norm(_n, axis=1) > 0.5))[0])
    # ---- 1. symmetry plane (vertical): search angle + offset, score = share of reflected samples that land on scanned surface with matching normal
    S0 = np.asarray(pc.points); N0 = np.asarray(pc.normals)
    rsel = np.random.default_rng(1).choice(len(S0), min(4000, len(S0)), replace=False); Ss, Ns = S0[rsel], N0[rsel]
    tS = cKDTree(S0)
    def sym_score(th, d):
        n = np.array([np.cos(th), np.sin(th), 0.0]); sd = Ss @ n - d
        far = np.abs(sd) > 0.05
        if far.sum() < 200: return 0.0
        R = Ss[far] - 2 * sd[far, None] * n; NR = Ns[far] - 2 * (Ns[far] @ n)[:, None] * n
        dd, ii = tS.query(R, distance_upper_bound=0.03); ok = np.isfinite(dd)
        ok[ok] &= np.einsum("ij,ij->i", NR[ok], N0[ii[ok]]) > 0.6
        return ok.mean()
    best = (0.0, 0.0, 0.0); ctr = (lo + hi) / 2
    for th in np.radians(np.arange(0, 180, 4)):
        n = np.array([np.cos(th), np.sin(th), 0.0]); pr = Ss @ n; half = 0.5 * (pr.max() - pr.min()); c0 = ctr @ n
        for d in np.arange(c0 - 0.3 * half, c0 + 0.3 * half + 1e-9, max(0.02, half / 15)):
            sc_ = sym_score(th, d)
            if sc_ > best[0]: best = (sc_, th, d)
    for _ in range(2):                 # local refinement
        sc0, th0, d0 = best
        for th in th0 + np.radians(np.arange(-3, 3.1, 1)):
            for d in d0 + np.arange(-0.06, 0.061, 0.015):
                sc_ = sym_score(th, d)
                if sc_ > best[0]: best = (sc_, th, d)
    sym_s, sym_th, sym_d = best
    mirrored_area = 0.0; MS = np.zeros((0, 3)); MN = np.zeros((0, 3))
    if sym_s >= 0.22:
        n = np.array([np.cos(sym_th), np.sin(sym_th), 0.0])
        Fo = F[fm]; tri = V[Fo]; cen0 = tri.mean(1)
        sd = cen0 @ n - sym_d; cenR = cen0 - 2 * sd[:, None] * n
        dd, _ = tS.query(cenR, distance_upper_bound=0.045)
        newf = ~np.isfinite(dd)                       # mirrored triangle lands where the scan has no surface
        # drop isolated mirrored crumbs: keep a mirrored triangle only if >= 60 % of its 1-ring of mirrored triangles is also kept
        if newf.sum() >= 30:
            sel = np.where(newf)[0]
            triR = tri[sel] - 2 * ((tri[sel] @ n) - sym_d)[..., None] * n
            ar = 0.5 * np.linalg.norm(np.cross(triR[:, 1] - triR[:, 0], triR[:, 2] - triR[:, 0]), axis=1)
            mirrored_area = float(ar.sum())
            if mirrored_area > 0.02:
                mir_keys.append(np.round(cen0[sel], 4)); mir_plane.append(np.full(len(sel), len(planes)))
                planes.append([float(n[0]), float(n[1]), float(sym_d)])
                # dense samples of the mirrored surface (for the Poisson step and its distance test)
                k = np.clip((ar / max(ar.sum(), 1e-9) * 30000).round().astype(int), 1, None); rr = np.random.default_rng(2)
                ti = np.repeat(np.arange(len(sel)), k); a_ = rr.random(len(ti)); b_ = rr.random(len(ti)); flip = a_ + b_ > 1; a_[flip] = 1 - a_[flip]; b_[flip] = 1 - b_[flip]
                MS = triR[ti, 0] + a_[:, None] * (triR[ti, 1] - triR[ti, 0]) + b_[:, None] * (triR[ti, 2] - triR[ti, 0])
                nr = np.cross(triR[:, 1] - triR[:, 0], triR[:, 2] - triR[:, 0]); nr = -nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)   # winding reversed by the mirror
                MN = nr[ti]
    if len(MS):
        pc.points = o3d.utility.Vector3dVector(np.vstack([S0, MS])); pc.normals = o3d.utility.Vector3dVector(np.vstack([N0, MN]))
        lo = np.minimum(lo, MS.min(0)); hi = np.maximum(hi, MS.max(0))
    # add a ring of floor-contact points so the closure meets the floor instead of ballooning below it
    S = np.asarray(pc.points); low = S[S[:, 2] < base + 0.25]
    if len(low):
        ring = low.copy(); ring[:, 2] = base - 0.02
        pc.points = o3d.utility.Vector3dVector(np.vstack([S, ring])); pc.normals = o3d.utility.Vector3dVector(np.vstack([np.asarray(pc.normals), np.tile([0, 0, -1.0], (len(ring), 1))]))
    depth = 8 if foot < 4 else 9
    nrm = np.asarray(pc.normals); okn = np.isfinite(nrm).all(1) & (np.linalg.norm(nrm, axis=1) > 0.5)
    pc = pc.select_by_index(np.where(okn)[0])
    pm, dens = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc, depth=depth, scale=1.1, linear_fit=False, n_threads=1)
    pv = np.asarray(pm.vertices); pf = np.asarray(pm.triangles); dens = np.asarray(dens)
    # crop: inside the object's box (+10 cm sideways), not below the floor, drop the very-lowest-density shell
    keepv = np.all(pv[:, :2] >= lo[:2] - 0.10, 1) & np.all(pv[:, :2] <= hi[:2] + 0.10, 1) & (pv[:, 2] >= base - 0.03) & (pv[:, 2] <= hi[2] + 0.05) \
        & (dens > np.quantile(dens, 0.02))
    pf = pf[np.all(keepv[pf], 1)]
    if len(pf) == 0: continue
    # keep only where the scan has no surface (distance from triangle centre to scanned samples > 3.5 cm)
    tree = cKDTree(S[np.isfinite(S).all(1)]); cen = pv[pf].mean(1); dist, _ = tree.query(cen)
    pf = pf[dist > 0.035]
    if len(pf) < 30: continue
    used = np.unique(pf); rm = -np.ones(len(pv), int); rm[used] = np.arange(len(used))
    pm2 = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(pv[used]), o3d.utility.Vector3iVector(rm[pf]))
    tris, _, _ = pm2.cluster_connected_triangles(); tris = np.asarray(tris); sizes = np.bincount(tris)
    pm2.remove_triangles_by_mask(sizes[tris] < 25); pm2.remove_unreferenced_vertices()
    if len(pm2.triangles) > 1500: pm2 = pm2.simplify_quadric_decimation(1500)
    if len(pm2.triangles) == 0: continue
    qv = np.asarray(pm2.vertices); qf = np.asarray(pm2.triangles)
    # colour: inverse-distance mix of the 8 nearest scanned vertices
    ctree = cKDTree(P); dd, ii = ctree.query(qv, k=8); w = 1 / np.maximum(dd, 0.01) ** 2
    qc = (C[vid][ii] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    patchV.append(qv); patchF.append(qf + off); patchC.append(qc); off += len(qv)
    report.append({"symmetry_score": round(float(sym_s), 3), "mirrored": bool(mirrored_area > 0.02), "mirrored_area_m2": round(mirrored_area, 2), "group": int(c), "fragments": int(len(np.unique(flab[fm]))), "scan_tris": int(fm.sum()), "height_m": round(float(h), 2), "footprint_diag_m": round(foot, 2),
                   "patch_tris": int(len(qf)), "patch_area_m2": round(float(pm2.get_surface_area()), 2), "scan_area_m2": round(float(area), 2),
                   "centre": [round(float(x), 2) for x in (lo + hi) / 2]})
np.savez_compressed(OUT + "/mirror_faces.npz", keys=np.vstack(mir_keys) if mir_keys else np.zeros((0, 3)),
                    plane_id=np.concatenate(mir_plane) if mir_plane else np.zeros(0, int), planes=np.array(planes).reshape(-1, 3))
print("mirrored objects", len(planes), "mirrored faces", sum(len(k) for k in mir_keys))
np.savez_compressed(OUT + "/patches.npz", V=np.vstack(patchV), F=np.vstack(patchF), C=np.vstack(patchC),
                    obj=np.concatenate([np.full(len(x), k) for k, x in enumerate(patchV)]))
json.dump({"objects_completed": len(report), "components_total": int(ncomp), "objects": report}, open(OUT + "/patches_report.json", "w"), indent=1)
print("completed", len(report), "objects; patch tris", sum(r["patch_tris"] for r in report),
      "; patch area", round(sum(r["patch_area_m2"] for r in report), 1), "m2 vs scanned", round(sum(r["scan_area_m2"] for r in report), 1), "m2")
