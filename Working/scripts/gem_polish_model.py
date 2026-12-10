"""Shared measured model for the polished GEM Grand Staircase scene (pure numpy; usable inside Blender).

Frame: Blender world after the ground shift (z = gem height, ground floor = 0), plan axes in metres.
u = distance along the climb direction (step edges are perpendicular to it), v = across the stair.
All numbers below were measured from the aligned scans (Working/Polish/*.png, scripts 21-24) unless marked ESTIMATE.
"""
import numpy as np

DZ = 8.2039                                     # Polycam z -> gem height
CLIMB_YAW_DEG = -184.95                         # step-normal direction, measured (21_step_direction.py)
_a = np.radians(CLIMB_YAW_DEG)
U = np.array([np.cos(_a), np.sin(_a)])
V = np.array([-U[1], U[0]])

# Erfan refinement on top of the first pose (yaw 171.6, t=(-58.402,-17.949,5.79) in the Polycam frame):
# rotate dyaw about pivot (Blender xy), then shift du along U and dz up. (22_step_profile.py)
ERFAN_DYAW = 2.95
ERFAN_PIVOT_XY = None      # filled from erfan_refine2.json by callers
ERFAN_DU = 1.85
ERFAN_DZ = -0.023

# ---- measured stair sections along u: (u_start, u_end, z_start, z_end, kind, n_risers)
SECTIONS = [
    (-60.0, -2.43, 0.0, 0.0, "floor", 0),        # ground-floor hall
    (-2.43, 26.27, 0.0, 7.05, "flight", 46),     # lower flight (Youssef): rise 0.153, going 0.624
    (26.27, 45.17, 7.05, 7.33, "landing", 0),    # shared landing (measured 1.5 % fall towards the lower flight)
    (45.17, 48.57, 7.33, 8.77, "flight", 10),    # Erfan flight 1
    (48.57, 51.27, 8.77, 8.77, "landing", 0),
    (51.27, 55.32, 8.77, 10.37, "flight", 11),   # Erfan flight 2
    (55.32, 57.77, 10.37, 10.37, "landing", 0),
    (57.77, 60.12, 10.37, 11.74, "flight", 9),    # Erfan flight 3
    (60.12, 64.32, 11.74, 11.74, "landing", 0),
    (64.32, 66.30, 11.74, 13.245, "flight", 10),  # Erfan flight 4
    (66.30, 81.20, 13.245, 13.30, "landing", 0),  # upper landing (scan ends; next flight starts at u~81.2)
]
U_END = 81.2

def floor_z(u):
    """Crisp measured stair/floor height at along-climb position u (array ok)."""
    u = np.asarray(u, float); z = np.zeros_like(u)
    for (a, b, za, zb, kind, n) in SECTIONS:
        m = (u >= a) & (u < b) if b < U_END else (u >= a)
        if not m.any(): continue
        t = (u[m] - a) / (b - a)
        if kind == "flight":
            k = np.clip(np.floor(t * n) + 1, 1, n)            # tread index after the k-th riser
            z[m] = za + (zb - za) * k / n
        else:
            z[m] = za + (zb - za) * t
    return z

def treads():
    """List of horizontal tread strips (u0, u1, z) and risers (u, z0, z1) for mesh building."""
    T, Rz = [], []
    for (a, b, za, zb, kind, n) in SECTIONS:
        if kind == "flight":
            go = (b - a) / n; rise = (zb - za) / n
            for k in range(n):
                u0 = a + k * go; Rz.append((u0, za + k * rise, za + (k + 1) * rise))
                T.append((u0, u0 + go, za + (k + 1) * rise, za + (k + 1) * rise))
        else:
            T.append((a, b, za, zb))
    return T, Rz

# ---- room footprint in (u, v): ground hall + stair hall (encloses every scanned surface by >= 0.8 m)
ROOM_POLY_UV = [(-47.0, -45.0), (-2.43, -45.0), (-2.43, -33.0), (U_END, -33.0),
                (U_END, 45.5), (-2.43, 45.5), (-2.43, 26.5), (-47.0, 26.5)]

def in_room(u, v):
    u = np.asarray(u); v = np.asarray(v)
    g = (u >= -47.0) & (u <= -2.43) & (v >= -45.0) & (v <= 26.5)
    s = (u >= -2.43) & (u <= U_END) & (v >= -33.0) & (v <= 45.5)
    return g | s

# ---- ceiling (ESTIMATE from photos: sloped with the stair, higher on the clerestory wall side (+v),
#      faceted into large triangular plates)
CEIL_SLOPE = (13.30 + 0.0) / (U_END + 2.43) * 0.95
def ceiling_base(u, v):
    u = np.asarray(u, float); v = np.asarray(v, float)
    s = np.maximum(0.0, (u + 2.43)) * CEIL_SLOPE
    return s + 12.0 + 10.0 * (v + 45.0) / 90.5          # 12 m above the floor line at the -v side, 22 m at the +v wall

CLERESTORY_SIDE_V = 45.5      # +v wall carries the clerestory glazing band (photos IMG_8369, IMG_4027, IMG_8371)
CLERESTORY_H = 5.0

def uv_to_xy(u, v):
    u = np.asarray(u, float); v = np.asarray(v, float)
    return np.stack([u * U[0] + v * V[0], u * U[1] + v * V[1]], -1)

def xy_to_uv(xy):
    xy = np.asarray(xy, float); return xy @ U, xy @ V

# ---- fitted refinements (25_fit_floor.py): riser phase per flight + smooth drift-correction field D(u,v)
_FIT = None
def load_fit(path="/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish/floor_fit.npz"):
    global _FIT
    f = np.load(path); _FIT = {"D": f["D"], "ulo": float(f["ulo"]), "vlo": float(f["vlo"]), "res": float(f["res"]),
                              "phase": {int(k): float(p) for k, p in zip(f["phase_keys"], f["phase_vals"])}}
    return _FIT

def drift(u, v):
    """Bilinear lookup of the drift field (numpy only, so it also runs inside Blender)."""
    if _FIT is None: load_fit()
    f = _FIT; D = f["D"]; scalar = np.ndim(u) == 0 and np.ndim(v) == 0
    u = np.atleast_1d(np.asarray(u, float)); v = np.atleast_1d(np.asarray(v, float)); u, v = np.broadcast_arrays(u, v)
    x = np.clip((u - f["ulo"]) / f["res"] - 0.5, 0, D.shape[0] - 1); y = np.clip((v - f["vlo"]) / f["res"] - 0.5, 0, D.shape[1] - 1)
    x0 = np.minimum(np.floor(x).astype(int), D.shape[0] - 2); y0 = np.minimum(np.floor(y).astype(int), D.shape[1] - 2)
    tx = x - x0; ty = y - y0
    r = (D[x0, y0] * (1 - tx) * (1 - ty) + D[x0 + 1, y0] * tx * (1 - ty) + D[x0, y0 + 1] * (1 - tx) * ty + D[x0 + 1, y0 + 1] * tx * ty)
    return float(r.ravel()[0]) if scalar else r

def sections_phased():
    """SECTIONS with flight riser positions shifted by the fitted phase (fraction of a going)."""
    if _FIT is None: load_fit()
    out = []
    for i, (a, b, za, zb, kind, n) in enumerate(SECTIONS):
        out.append((a, b, za, zb, kind, n, _FIT["phase"].get(i, 0.0)))
    return out

def floor_ideal(u):
    u = np.asarray(u, float); z = np.zeros_like(u)
    for (a, b, za, zb, kind, n, p) in sections_phased():
        m = (u >= a) & (u < b) if b < U_END else (u >= a)
        if not m.any(): continue
        t = (u[m] - a) / (b - a)
        if kind == "flight":
            k = np.clip(np.floor(t * n - p) + 1, 0, n); z[m] = za + (zb - za) * k / n
        else:
            z[m] = za + (zb - za) * t
    return z

def floor_zD(u, v):
    return floor_ideal(u) + drift(u, v)

def riser_positions():
    """(u, z_below, z_above) for every riser, consistent with floor_ideal (before drift)."""
    out = []
    for (a, b, za, zb, kind, n, p) in sections_phased():
        if kind != "flight": continue
        rise = (zb - za) / n; go = (b - a) / n
        # risers where floor(t*n - p) increments: t*n - p = integer k  ->  u = a + (k + p) * go
        for k in range(-1, n + 1):
            uu = a + (k + p) * go
            if a < uu < b:
                lev0 = np.clip(k, 0, n); lev1 = np.clip(k + 1, 0, n)
                if lev1 > lev0: out.append((uu, za + rise * lev0, za + rise * lev1))
    return out
