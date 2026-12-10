"""Route, exhibits and coordinates JSON for the polished scene (gem-great-hall-demo-v1, glTF axes: x, y=up, z)."""
import sys, os, json, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gem_polish_model as G
ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"; OUT = ROOT + "/Working/Polish"; EXP = ROOT + "/Exports"
G.load_fit()
def gem(p): return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(-p[1]), 3)]     # Blender (x,y,z=height) -> glTF
S = np.load(OUT + "/scan_objects.npz"); V = S["V"]; vu, vv = G.xy_to_uv(V[:, :2]); vh = V[:, 2] - G.floor_zD(vu, vv)
A = np.load(OUT + "/combined_faces_gem_z.npy"); au, av = G.xy_to_uv(A[:, :2])
rep = json.load(open(OUT + "/patches_report.json"))

# ---- obstacle grid (objects standing > 0.25 m above the floor), 0.5 m cells, 0.7 m clearance
RES = 0.5; ulo, uhi, vlo, vhi = -47, G.U_END, -45, 45.5
O = np.zeros((int((uhi - ulo) / RES) + 1, int((vhi - vlo) / RES) + 1), bool)
m = (vh > 0.25) & (vh < 6)
O[((vu[m] - ulo) / RES).astype(int).clip(0, O.shape[0] - 1), ((vv[m] - vlo) / RES).astype(int).clip(0, O.shape[1] - 1)] = True
O = ndimage.binary_dilation(O, iterations=2)
clear = ndimage.distance_transform_edt(~O) * RES
# preferred lane: where people walked while scanning (median v of scanned floor per 4 m band), smoothed
ub = np.arange(-44, 80, 2.0); pref = []
for a in ub:
    mm = (au > a - 3) & (au < a + 3) & (A[:, 5] > 0.9); pref.append(np.median(av[mm]) if mm.sum() > 200 else np.nan)
pref = np.array(pref); ok = ~np.isnan(pref); pref = np.interp(ub, ub[ok], pref[ok]); pref = ndimage.gaussian_filter1d(pref, 3)
route = []; wprev = None
for a, p in zip(ub, pref):
    best = None
    for w in np.arange(p - 6, p + 6.01, 0.25):
        if not G.in_room(a, w): continue
        i, j = int((a - ulo) / RES), int((w - vlo) / RES)
        if O[i, j]: continue
        cost = abs(w - p) * 0.3 + (abs(w - wprev) * 1.5 if wprev is not None else 0) - min(clear[i, j], 2.5)
        if best is None or cost < best[0]: best = (cost, w)
    if best is None: continue
    wprev = best[1]; xy = G.uv_to_xy(a, best[1]); route.append((a, best[1], xy[0], xy[1], float(G.floor_zD(a, best[1]) + 0.05)))
R = np.array(route); R[:, 1] = ndimage.gaussian_filter1d(R[:, 1], 1.5)
nodes = []
for k, (a, w, _, _, _) in enumerate(R):
    xy = G.uv_to_xy(a, w); z = float(G.floor_zD(a, w) + 0.05); nodes.append({"id": f"r{k:03d}", "position": gem([xy[0], xy[1], z]), "u": round(float(a), 2)})

# ---- exhibits: completed free-standing objects >= 1.0 m tall
ex = []
for r in rep["objects"]:
    if r["height_m"] < 1.0: continue
    c = np.array(r["centre"]); cu, cv = G.xy_to_uv(c[:2][None]); fl = float(G.floor_zD(cu, cv)[0])
    ex.append({"c": c, "floor": fl, "h": r["height_m"], "foot": r["footprint_diag_m"], "u": float(cu[0]), "scan_tris": r["scan_tris"],
               "completed_share": round(r["patch_area_m2"] / max(r["patch_area_m2"] + r["scan_area_m2"], 1e-6), 2)})
ex.sort(key=lambda e: e["u"])
exhibits = [{"id": f"exhibit_{i + 1:02d}", "name": None, "identified": False,
             "kind": "free-standing object (statue / stela / column / plinth group candidate)",
             "position": gem([e["c"][0], e["c"][1], e["floor"]]), "top_height": round(e["floor"] + e["h"], 2), "object_height_m": e["h"],
             "footprint_diag_m": e["foot"], "share_of_surface_completed": e["completed_share"], "u_along_climb_m": round(e["u"], 1)}
            for i, e in enumerate(ex)]

# ---- Erfan transform (scan OBJ frame -> gem frame), composed from first pose + refinement
Rf = json.load(open(OUT + "/erfan_refine2.json"))
def Rz(a): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
t0 = np.array([-58.402, -17.949, 5.79]); piv = np.array([Rf["pivot_blender"][0], Rf["pivot_blender"][1], 0.0]); U3 = np.array([Rf["U"][0], Rf["U"][1], 0])
t = Rz(Rf["dyaw"]) @ (t0 - piv) + piv + Rf["du"] * U3 + np.array([0, 0, Rf["dz"]]); yaw = 171.6 + Rf["dyaw"]
old = json.load(open(EXP + "/gem_environment_coordinates.json"))
st = json.load(open(OUT + "/stage33_stats.json")) if os.path.exists(OUT + "/stage33_stats.json") else {}
doc = {
 "environment_id": "gem-grand-staircase-polished-v2", "coordinate_system": "gem-great-hall-demo-v1", "asset": "gem_polished.glb", "units": "meters",
 "axes": old["axes"], "origin": old["origin"],
 "stair_frame": {"climb_direction_gltf_xz": [round(float(G.U[0]), 5), round(float(-G.U[1]), 5)],
                 "note": "u = distance along the climb (step edges are perpendicular to it); measured from the step pattern (yaw -184.95 deg in the Blender plan)"},
 "stair_model_measured": [{"u_start": a, "u_end": b, "y_start": za, "y_end": zb, "kind": k, "risers": n,
                           **({"rise_m": round((zb - za) / n, 4), "going_m": round((b - a) / n, 3)} if n else {})} for (a, b, za, zb, k, n) in G.SECTIONS[1:]],
 "levels": [{"id": "ground_floor", "y": 0.0}, {"id": "landing_shared (lower/upper scans)", "y": 7.05, "y_far_end": 7.33},
            {"id": "landing_2", "y": 8.77}, {"id": "landing_3", "y": 10.37}, {"id": "landing_4", "y": 11.74}, {"id": "upper_landing (scan end)", "y": 13.25}],
 "layers": {
   "scan_objects": {"kind": "scan", "default_visible": True, "content": "statues, plinths, artefacts and everything standing on the floor"},
   "scan_floor_surface": {"kind": "scan", "default_visible": False, "content": "the scanned floor/step surface, replaced visually by architecture_stairs"},
   "completion_statues": {"kind": "estimated", "default_visible": True, "content": "closures of unscanned statue sides (screened Poisson), coloured from adjacent scanned stone; no carved detail invented"},
   "architecture_stairs": {"kind": "measured", "default_visible": True, "content": "crisp steps/landings at measured heights, rise and going; drift-corrected to the scan"},
   "architecture_walls": {"kind": "estimated", "default_visible": True, "content": "enclosure ~1 m outside the furthest scanned surface"},
   "architecture_clerestory": {"kind": "estimated", "default_visible": True, "content": "glazing band along the +v wall per reference photos"},
   "architecture_ceiling": {"kind": "estimated", "default_visible": True, "content": "faceted sloped ceiling 12-22 m above the floor line, per reference photos"}},
 "source_scans": [
   {"id": "youssef_primary", "transform_to_gem": {"rotation_y_deg": 0.0, "translation": [0.0, G.DZ, 0.0], "scale": 1.0}},
   {"id": "erfan_upper_staircase", "transform_to_gem": {"rotation_y_deg": round(yaw, 3), "translation": [round(float(t[0]), 4), round(float(t[2] + G.DZ), 4), round(float(-t[1]), 4)], "scale": 1.0},
    "alignment": "v2: step edges made parallel to the lower flight (yaw +2.95 deg vs v1), along-climb +1.85 m and height -0.023 m from step-profile matching over the shared landing",
    "uncertainty": {"height_m": 0.05, "along_climb_m": 0.5, "across_m": 1.0, "yaw_deg": 0.5}}],
 "navigation": {"description": "Ground hall -> lower flight -> shared landing -> upper flights -> upper landing; follows the scanned walking path, 0.7 m clearance from objects.",
                "nodes": nodes, "edges": [[i, i + 1] for i in range(len(nodes) - 1)]},
 "points_of_interest": exhibits,
 "points_of_interest_note": "Detected automatically as free-standing objects >= 1 m tall; not identified by name; some may be visitors captured during scanning.",
 "triangle_counts": st.get("tris"),
}
json.dump(doc, open(EXP + "/gem_polished_coordinates.json", "w"), indent=1)
print("route nodes", len(nodes), "exhibits", len(exhibits), "erfan yaw", round(yaw, 2), "t_gem", doc["source_scans"][1]["transform_to_gem"]["translation"])
