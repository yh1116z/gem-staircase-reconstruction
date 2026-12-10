"""Scan pieces that are really the surface of a WALL (the middle block / hall walls), captured as torn vertical sheets.
They are replaced by the modelled walls, so they move to the hidden 'scan_outside_room' layer; their Poisson/mirror
completions are dropped. Criterion per connected scan component: >= 60 % of its points within 2.5 m (plan) of a wall line,
near-planar (thickness sd < 0.25 m), wall-parallel (normal within ~35 deg of the wall normal), > 1.2 m long and > 1 m tall."""
import sys, os, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gem_polish_model as G
OUT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish"
D = np.load(OUT + "/scan_objects.npz"); V, F = D["V"], D["F"]
G.load_fit()
key = np.round(V / 0.002).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
# floor scraps (near-horizontal faces within 0.4 m of the floor) link statues to wall sheets: cut them before finding components
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
fc = V[F].mean(1); fu_, fv_ = G.xy_to_uv(fc[:, :2]); floorish = (np.abs(fn[:, 2]) > 0.8) & (np.abs(fc[:, 2] - G.floor_zD(fu_, fv_)) < 0.4)
F_all = F; F = F[~floorish]
Fw = inv[F]; nW = inv.max() + 1
rows = np.concatenate([Fw[:, 0], Fw[:, 1], Fw[:, 2]]); cols = np.concatenate([Fw[:, 1], Fw[:, 2], Fw[:, 0]])
ncomp, lab_w = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(nW, nW)), directed=False)
lab = lab_w[inv]; flab_cut = lab[F[:, 0]]
flab = np.full(len(F_all), -1); flab[~floorish] = flab_cut; F = F_all
FP = np.load(OUT + "/footprint.npz"); loops = [np.array(G.ROOM_POLY_UV, float)] + np.split(FP["poly"], np.cumsum(FP["loop_len"])[:-1])[1:]
# dense wall samples in plan (u, v) with wall normals
ws, wn = [], []
for L in loops:
    for k in range(len(L)):
        a, b = L[k], L[(k + 1) % len(L)]; d = b - a; l = np.linalg.norm(d)
        t = np.linspace(0, 1, max(2, int(l / 0.25))); ws.append(a + t[:, None] * d); wn.append(np.tile([d[1] / l, -d[0] / l], (len(t), 1)))
ws = np.vstack(ws); wn = np.vstack(wn); wt = cKDTree(ws)
u, v = G.xy_to_uv(V[:, :2]); UV = np.c_[u, v]
dist, wi = wt.query(UV)
flag = []; giant = []
used_v = np.zeros(len(V), bool); used_v[F_all[~floorish].ravel()] = True
for c in np.unique(lab[used_v]):
    idx = np.where((lab == c) & used_v)[0]
    if len(idx) < 40: continue
    near = dist[idx] < 2.5
    P = np.c_[UV[idx], V[idx, 2]]; ev, evec = np.linalg.eigh(np.cov((P - P.mean(0)).T)); sd = np.sqrt(np.maximum(ev, 0))
    hgt = P[:, 2].max() - P[:, 2].min(); length = sd[2] * 3.4
    if length > 12.0 and hgt > 3.0 and sd[0] < 2.0:      # a single scanned surface tens of metres long and storeys high is a wall, not an exhibit
        giant.append(int(c)); continue
    if near.mean() < 0.6: continue
    n_plane = evec[:, 0]
    wnm = wn[wi[idx]].mean(0); wnm /= max(np.linalg.norm(wnm), 1e-9)
    aligned = abs(n_plane[0] * wnm[0] + n_plane[1] * wnm[1]) > 0.82
    if (sd[0] < 0.25 and aligned and length > 1.2 and hgt > 1.0) or (sd[0] < 0.30 and abs(n_plane[0] * wnm[0] + n_plane[1] * wnm[1]) > 0.75 and hgt > 3.0):
        flag.append(int(c))
flag = np.array(flag, int); ff = np.isin(flab, flag)
# giant components may still hold real exhibits: only their faces within 3 m of a wall line or > 4 m above the floor are wall surface
if giant:
    fcu, fcv = G.xy_to_uv(V[F].mean(1)[:, :2]); fdist, _ = wt.query(np.c_[fcu, fcv]); fh = V[F].mean(1)[:, 2] - G.floor_zD(fcu, fcv)
    ff |= np.isin(flab, giant) & ((fdist < 3.0) | (fh > 4.0))
# loose scan shards: tiny separate pieces (< 40 faces and < 0.04 m2) are scan noise, not exhibit detail
_ar = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
_W = inv[F]; _r = np.concatenate([_W[:, 0], _W[:, 1], _W[:, 2]]); _c = np.concatenate([_W[:, 1], _W[:, 2], _W[:, 0]])
_, _lw = connected_components(coo_matrix((np.ones(len(_r)), (_r, _c)), shape=(nW, nW)), directed=False)
_l2 = _lw[_W[:, 0]]; _cnt = np.bincount(_l2); _area = np.bincount(_l2, _ar)
shard = (_cnt[_l2] < 40) & (_area[_l2] < 0.04)
# degenerate slivers (longest edge > 25 cm, width < 2 cm): reconstruction artefacts, never carved surface
_t = V[F]; _L = np.max(np.stack([np.linalg.norm(_t[:, 1] - _t[:, 0], axis=1), np.linalg.norm(_t[:, 2] - _t[:, 1], axis=1), np.linalg.norm(_t[:, 0] - _t[:, 2], axis=1)], 1), 1)
shard |= (_L > 0.25) & (2 * _ar / np.maximum(_L, 1e-9) < 0.02)
print("loose scan shard faces:", int(shard.sum()))
cen = V[F[ff | shard]].mean(1)
np.save(OUT + "/wall_sheet_centroids.npy", cen)
# drop completions of those sheets
P = np.load(OUT + "/patches.npz"); pv, pf, pc, po = P["V"], P["F"], P["C"], P["obj"]
if ff.any():
    st = cKDTree(V[np.unique(F[ff])]); pcen = pv[pf].mean(1); dd, _ = st.query(pcen); pobj = po[pf[:, 0]]
    bad_obj = np.unique(pobj[dd < 0.3]); share = {o: (dd[pobj == o] < 0.3).mean() for o in bad_obj}
    drop_obj = [o for o, s_ in share.items() if s_ > 0.3]
    keepf = ~np.isin(pobj, drop_obj)
else:
    drop_obj = []; keepf = np.ones(len(pf), bool)
# closure facets that sit IN FRONT of a scanned surface (coarse decimated triangles cutting across real carving) are removed
Nv = D["N"]; nrm_ok = np.linalg.norm(Nv, axis=1) > 0.5
Mk = np.load(OUT + "/mirror_faces.npz"); mk = set(map(tuple, Mk["keys"]))
fcen_all = np.round(V[F].mean(1), 4); msel = np.array([tuple(k) in mk for k in fcen_all], bool)
pid_of = {tuple(k): int(p_) for k, p_ in zip(Mk["keys"], Mk["plane_id"])}
mv, mn = [], []
for fi in np.where(msel)[0]:
    nx, ny, d_ = Mk["planes"][pid_of[tuple(fcen_all[fi])]]; n3 = np.array([nx, ny, 0.0])
    tri = V[F[fi]]; triR = tri - 2 * ((tri @ n3) - d_)[:, None] * n3; nr = -np.cross(triR[1] - triR[0], triR[2] - triR[0]); l = np.linalg.norm(nr)
    if l > 0: mv.append(triR.mean(0)); mn.append(nr / l)
SP = np.vstack([V[nrm_ok]] + ([np.array(mv)] if mv else [])); SN = np.vstack([Nv[nrm_ok]] + ([np.array(mn)] if mn else []))
stree = cKDTree(SP)
tri = pv[pf]; cen3 = tri.mean(1); probe = np.concatenate([cen3[:, None], cen3[:, None] + 0.8 * (tri - cen3[:, None])], 1)   # centroid + 3 shrunken corners
pr = probe.reshape(-1, 3); dd, ii = stree.query(pr, distance_upper_bound=0.12); hit = np.isfinite(dd)
front = np.zeros(len(pr), bool); front[hit] = np.einsum("ij,ij->i", pr[hit] - SP[ii[hit]], SN[ii[hit]]) > 0.04
occl = front.reshape(-1, 4).sum(1) >= 2
keepf &= ~occl
print("closure facets in front of scanned surface removed:", int(occl.sum()), "of", len(pf))
np.savez_compressed(OUT + "/patches_filtered.npz", V=pv, F=pf[keepf], C=pc, obj=po)
M = np.load(OUT + "/mirror_faces.npz"); keys = M["keys"]
ck = set(map(tuple, np.round(cen, 4))); km = np.array([tuple(k) not in ck for k in keys], bool) if len(keys) else np.zeros(0, bool)
np.savez_compressed(OUT + "/mirror_faces_filtered.npz", keys=keys[km], plane_id=M["plane_id"][km], planes=M["planes"])
print(json.dumps({"wall_sheet_components": len(flag), "faces": int(ff.sum()), "area_m2": round(float((0.5 * np.linalg.norm(np.cross(V[F[ff]][:, 1] - V[F[ff]][:, 0], V[F[ff]][:, 2] - V[F[ff]][:, 0]), axis=1)).sum()), 1),
                  "patch_objects_dropped": len(drop_obj), "mirror_faces_dropped": int((~km).sum())}))
