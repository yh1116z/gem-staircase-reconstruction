"""Build the polished architecture (gem frame, Blender axes, z = height above ground floor):
crisp measured stairs + floors, enclosing walls with clerestory glazing, faceted sloped ceiling.
Writes Working/Polish/architecture.npz and textures to Exports/textures_polished/.
Measured: stair sections, riser phases, drift field, room footprint (encloses all scan data).
ESTIMATED (from reference photos): wall/ceiling heights, ceiling facets, clerestory band, materials.
"""
import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gem_polish_model as G
from PIL import Image, ImageFilter

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"; OUT = ROOT + "/Working/Polish"; TEX = ROOT + "/Exports/textures_polished"
os.makedirs(TEX, exist_ok=True)
G.load_fit()
rng = np.random.default_rng(20261210)

class Mesh:
    def __init__(s): s.V, s.F, s.UV = [], [], []
    def quad(s, p, uv):                      # p: 4x3 CCW seen from the front side, uv: 4x2
        b = len(s.V); s.V += [tuple(x) for x in p]; s.UV += [tuple(x) for x in uv]; s.F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    def tri(s, p, uv):
        b = len(s.V); s.V += [tuple(x) for x in p]; s.UV += [tuple(x) for x in uv]; s.F += [(b, b + 1, b + 2)]
    def arr(s): return np.array(s.V, float), np.array(s.F, int), np.array(s.UV, float)

def xyz(u, v, z):
    xy = G.uv_to_xy(u, v); return np.array([xy[0], xy[1], z])

def vrange(u):     # room width at along-climb position u
    return (-45.0, 26.5) if u < -2.43 else (-33.0, 45.5)

def splits(a, b, step):
    n = max(1, int(np.ceil((b - a) / step))); return np.linspace(a, b, n + 1)

# ---------------- room footprint (from the scanned areas; the unscanned middle is a solid wall block) ----------------
from scipy import ndimage
FP = np.load(OUT + "/footprint.npz"); RES = float(FP["res"]); FU0, FV0 = float(FP["ulo"]), float(FP["vlo"])
_loops = np.split(FP["poly"], np.cumsum(FP["loop_len"])[:-1])
# OUTER walls = the hall box (encloses all scan data); INNER walls = the unscanned middle block (solid wall, per user / photos)
OUTER = np.array(G.ROOM_POLY_UV, float)
HOLES = [l for l in _loops[1:]]
LOOPS = [OUTER] + HOLES
from skimage.draw import polygon as _rpoly
def raster(loop, shape):
    m = np.zeros(shape, bool); rr, cc = _rpoly((loop[:, 0] - FU0) / RES - 0.5, (loop[:, 1] - FV0) / RES - 0.5, shape); m[rr, cc] = True; return m
SHAPE = (int(140 / RES), int(100 / RES))
Mw = raster(OUTER, SHAPE)
for h in HOLES: Mw &= ~raster(h, SHAPE)
np.savez(OUT + "/room_mask.npz", Mw=Mw, ulo=FU0, vlo=FV0, res=RES)
def dil(m, metres):
    r = int(round(metres / RES)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; return ndimage.binary_dilation(m, structure=xx ** 2 + yy ** 2 <= r * r)
M_SURF = dil(Mw, 0.75)
WD_ = ndimage.distance_transform_edt(Mw) * RES          # distance to the nearest wall line (m)          # floor/ceiling run 0.75 m past the wall line (walls extend below floor / above ceiling: no gaps)
def inside(mask, u, v):
    i = np.clip(((np.asarray(u) - FU0) / RES).astype(int), 0, mask.shape[0] - 1); j = np.clip(((np.asarray(v) - FV0) / RES).astype(int), 0, mask.shape[1] - 1)
    return mask[i, j]
UMIN, UMAX = FU0, FU0 + Mw.shape[0] * RES; VMIN, VMAX = FV0, FV0 + Mw.shape[1] * RES

# ---------------- floor + stairs: clean measured steps, sat 6 cm BELOW the real scanned floor ----------------
# The scanned floor (real texture/mesh) is the visible surface; these clean steps only show where the scan has holes.
SINK = 0.0     # steps at the measured height; they carry the real scanned-floor texture (baked in 33)
EPS = 1e-4
bp = {UMIN, G.U_END}
for (a, b, *_rest) in G.sections_phased():
    if UMIN < a < G.U_END: bp.add(a)
for (uu, z0, z1) in G.riser_positions(): bp.add(uu)
bp = np.array(sorted(x for x in bp if UMIN <= x <= G.U_END))
treads, risers = Mesh(), Mesh()
TS = 2.4
VC = 1.0
vcells = np.arange(VMIN, VMAX, VC)
kept = {}
for i in range(len(bp) - 1):
    a, b = bp[i], bp[i + 1]
    if b - a < 1e-3: continue
    za, zb = G.floor_ideal(np.array([a + EPS]))[0], G.floor_ideal(np.array([b - EPS]))[0]
    us = splits(a, b, 1.0)
    for ua, ub in zip(us[:-1], us[1:]):
        zua = za + (zb - za) * (ua - a) / (b - a) - SINK; zub = za + (zb - za) * (ub - a) / (b - a) - SINK
        for va in vcells:
            vb = va + VC
            if not inside(M_SURF, 0.5 * (ua + ub), 0.5 * (va + vb)): continue
            if ua == a: kept.setdefault(i, set()).add(va)
            if ub == b: kept.setdefault(("end", i), set()).add(va)
            P = [xyz(ua, va, zua + G.drift(ua, va)), xyz(ub, va, zub + G.drift(ub, va)),
                 xyz(ub, vb, zub + G.drift(ub, vb)), xyz(ua, vb, zua + G.drift(ua, vb))]
            treads.quad(P, [(p[0] / TS, p[1] / TS) for p in P])
for k, x in enumerate(bp[1:-1], start=1):
    lo_, hi_ = G.floor_ideal(np.array([x - EPS]))[0] - SINK, G.floor_ideal(np.array([x + EPS]))[0] - SINK
    if abs(hi_ - lo_) < 1e-3: continue
    cells = kept.get(k, set()) | kept.get(("end", k - 1), set())
    for va in sorted(cells):
        vb = va + VC; da, db = G.drift(x, va), G.drift(x, vb)
        P = [xyz(x, vb, lo_ + db), xyz(x, va, lo_ + da), xyz(x, va, hi_ + da), xyz(x, vb, hi_ + db)]
        risers.quad(P, [(vb / TS, (lo_ + db) / TS), (va / TS, (lo_ + da) / TS), (va / TS, (hi_ + da) / TS), (vb / TS, (hi_ + db) / TS)])

# ---------------- ceiling: faceted (6 m triangular plates, ESTIMATE from photos), sampled on a 1 m grid ----------------
FG = 6.0
fu = np.arange(UMIN - FG, UMAX + 2 * FG, FG); fv = np.arange(VMIN - FG, VMAX + 2 * FG, FG)
OFF = np.clip(rng.normal(0, 0.9, (len(fu), len(fv))), -1.6, 1.6)
def ceil_fn(u, v):
    """Continuous faceted ceiling: base slope + piecewise-planar relief on 6 m triangles (alternating diagonals)."""
    u = np.asarray(u, float); v = np.asarray(v, float)
    gi = np.clip(((u - fu[0]) / FG).astype(int), 0, len(fu) - 2); gj = np.clip(((v - fv[0]) / FG).astype(int), 0, len(fv) - 2)
    s = (u - fu[gi]) / FG; t = (v - fv[gj]) / FG
    o00, o10, o01, o11 = OFF[gi, gj], OFF[gi + 1, gj], OFF[gi, gj + 1], OFF[gi + 1, gj + 1]
    alt = (gi + gj) % 2 == 0
    # diagonal (0,0)-(1,1) when alt, else (1,0)-(0,1)
    rA = np.where(s >= t, o00 + s * (o10 - o00) + t * (o11 - o10), o00 + t * (o01 - o00) + s * (o11 - o01))
    rB = np.where(s + t <= 1, o00 + s * (o10 - o00) + t * (o01 - o00), o11 + (1 - s) * (o01 - o11) + (1 - t) * (o10 - o11))
    # relief fades to zero within 4 m of the walls: straight ceiling line along every wall and a straight clerestory band (as in the photos)
    taper = np.clip(WD_[np.clip(((u - FU0) / RES).astype(int), 0, WD_.shape[0] - 1), np.clip(((v - FV0) / RES).astype(int), 0, WD_.shape[1] - 1)] / 4.0, 0, 1)
    return G.ceiling_base(u, v) + taper * np.where(alt, rA, rB)
ceiling = Mesh(); CS = 10.0; CC = 1.0
for ua in np.arange(UMIN, UMAX, CC):
    for va in np.arange(VMIN, VMAX, CC):
        if not inside(M_SURF, ua + CC / 2, va + CC / 2): continue
        c = [(ua, va), (ua + CC, va), (ua + CC, va + CC), (ua, va + CC)]
        P = [xyz(uu, vv, float(ceil_fn(uu, vv))) for uu, vv in c]; UVc = [(p[0] / CS, p[1] / CS) for p in P]
        ceiling.tri([P[0], P[2], P[1]], [UVc[0], UVc[2], UVc[1]]); ceiling.tri([P[0], P[3], P[2]], [UVc[0], UVc[3], UVc[2]])   # facing down

# ---------------- walls along the footprint loops (room on the left of each edge) ----------------
walls, glass = Mesh(), Mesh(); WS = 4.8
def floor_at(u, v): return float(G.floor_ideal(np.array([u]))[0] + G.drift(u, v))
n_cl = 0
for loop in LOOPS:
    for k in range(len(loop)):
        A_, B_ = loop[k], loop[(k + 1) % len(loop)]
        L = float(np.linalg.norm(B_ - A_)); n = max(1, int(np.ceil(L / 2.0)))
        d = (B_ - A_) / L; out_n = np.array([d[1], -d[0]])            # outward normal (room is on the left)
        is_cl = out_n[1] > 0.75 and min(A_[1], B_[1]) > 20.0          # far +v side: clerestory band (photos IMG_8369/4027/8371)
        n_cl += is_cl
        run0 = 0.0
        for q in range(n):
            p0 = A_ + d * L * q / n; p1 = A_ + d * L * (q + 1) / n; seg = L / n
            fz = min(floor_at(*(p0 + (p1 - p0) * t)) for t in np.linspace(0, 1, 5))
            zb = fz - 0.8
            t0, t1 = float(ceil_fn(*p0)) + 0.4, float(ceil_fn(*p1)) + 0.4      # walls rise through the ceiling plane (no light gap)
            if is_cl:
                m0, m1 = t0 - 0.4 - G.CLERESTORY_H, t1 - 0.4 - G.CLERESTORY_H
                walls.quad([xyz(*p0, zb), xyz(*p1, zb), xyz(*p1, m1), xyz(*p0, m0)],
                           [(run0 / WS, zb / WS), ((run0 + seg) / WS, zb / WS), ((run0 + seg) / WS, m1 / WS), (run0 / WS, m0 / WS)])
                glass.quad([xyz(*p0, m0), xyz(*p1, m1), xyz(*p1, t1), xyz(*p0, t0)],
                           [(run0 / 2.4, 0), ((run0 + seg) / 2.4, 0), ((run0 + seg) / 2.4, 1), (run0 / 2.4, 1)])
            else:
                walls.quad([xyz(*p0, zb), xyz(*p1, zb), xyz(*p1, t1), xyz(*p0, t0)],
                           [(run0 / WS, zb / WS), ((run0 + seg) / WS, zb / WS), ((run0 + seg) / WS, t1 / WS), (run0 / WS, t0 / WS)])
            run0 += seg

out = {}
for name, m in [("treads", treads), ("risers", risers), ("walls", walls), ("glass", glass), ("ceiling", ceiling)]:
    V, F, UV = m.arr()
    if name in ("walls", "glass"): F = F[:, ::-1].copy()      # quads were built facing outwards; flip to face the room
    out[name + "_v"] = V; out[name + "_f"] = F; out[name + "_uv"] = UV
np.savez_compressed(OUT + "/architecture.npz", **out)
stats = {k[:-2]: int(len(out[k])) for k in out if k.endswith("_f")}
stats["room_area_m2"] = float(FP["M"].sum() * RES * RES); stats["wall_loops"] = [len(l) for l in LOOPS]; stats["clerestory_edges"] = int(n_cl)
print(json.dumps(stats))
raise SystemExit   # textures now come from 28_real_textures.py (real scan grain + reference photos)

# ---------------- textures (sRGB, colours matched to scan stone and reference photos) ----------------
def noise(h, w, scale, seed):
    r = np.random.default_rng(seed); n = r.normal(0, 1, (h // scale + 2, w // scale + 2))
    img = Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(img, float) / 255 - 0.5
def save(a, name): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f"{TEX}/{name}.jpg", quality=90)

def stone(h, w, tile_w, tile_h, base, grout, seed, stagger=True, var=0.05):
    """Tiled limestone: per-tile tint, fine grain, mottling, thin grout joints. tile_* in px."""
    r = np.random.default_rng(seed); img = np.zeros((h, w, 3)) + np.array(base, float)
    rows = int(np.ceil(h / tile_h)); grain = noise(h, w, 2, seed + 1) * 10 + noise(h, w, 24, seed + 2) * 16 + noise(h, w, 96, seed + 3) * 10
    img += grain[..., None] * np.array([1.0, 0.95, 0.85])
    for rr in range(rows):
        off = (tile_w // 2) * (rr % 2) if stagger else 0
        for cc in range(-1, w // tile_w + 2):
            x0 = cc * tile_w + off; y0 = rr * tile_h
            t = 1 + r.normal(0, var); sl = (slice(max(y0, 0), min(y0 + tile_h, h)), slice(max(x0, 0), min(x0 + tile_w, w)))
            img[sl] *= t
            img[y0:y0 + 2, max(x0, 0):min(x0 + tile_w, w)] = grout
            if 0 <= x0 < w: img[y0:min(y0 + tile_h, h), x0:x0 + 2] = grout
    return img
# floor/steps: 1024 px = 2.4 m -> 0.6 x 1.2 m slabs
fl = stone(1024, 1024, 512, 256, (142, 125, 103), (104, 90, 72), 1)
save(fl, "env_floor_limestone")
save(fl * 0.80, "env_riser_limestone")                                    # risers read darker, as in the photos
# walls: 2048 x 2048 = 9.6 x 9.6 m: 1.2 x 0.6 m ashlar + one vertical vent strip (photos IMG_8369 / IMG_4027)
wl = stone(2048, 2048, 256, 128, (196, 181, 160), (168, 152, 131), 2, var=0.03)
x0 = 300; wl[:, x0:x0 + 70] = wl[:, x0:x0 + 70] * 0.55
for y in range(0, 2048, 12): wl[y:y + 5, x0 + 6:x0 + 64] *= 0.6
save(wl[::-1], "env_wall_limestone")
# ceiling: 1024 = 6 m, light stone-grey plates with joint lines + small black spotlight boxes
ce = np.zeros((1024, 1024, 3)) + np.array((206, 197, 182), float) + (noise(1024, 1024, 48, 5) * 12)[..., None]
for k in range(0, 1024, 256): ce[k:k + 3, :] *= 0.8; ce[:, k:k + 3] *= 0.8
for (cx, cy) in [(170, 300), (690, 820), (430, 560)]: ce[cy:cy + 14, cx:cx + 22] = (25, 25, 25); ce[cy + 4:cy + 10, cx + 6:cx + 16] = (250, 245, 225)
save(ce, "env_ceiling_stone")
# clerestory glazing: 1024 x 1024 = 2.4 m wide x full band height; translucent panels + dark mullions
gl = np.zeros((1024, 1024, 3)) + np.array((226, 226, 218), float) + (noise(1024, 1024, 64, 7) * 14)[..., None]
for x in range(0, 1024, 256): gl[:, x:x + 14] = (70, 70, 68)
for y in (0, 340, 680, 1010): gl[y:y + 12, :] = (70, 70, 68)
save(gl, "env_clerestory_glass")
print("textures ->", TEX)
