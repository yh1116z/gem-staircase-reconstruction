"""Textures built from REAL data:
 - floor/steps: stone grain sampled from the scanned floor (Working/Polish/texsrc/grain_*.png), laid as 0.6 x 1.2 m slabs
 - walls: limestone panels + vent strip cropped from reference photo IMG_8369 / IMG_4027
 - ceiling: cushioned stone plates with slot lights cropped from IMG_8371
 - clerestory: frosted glazing cropped from IMG_8369
Output: Exports/textures_polished/env_*.jpg (same names as before, so the assembly script is unchanged)."""
import numpy as np, os, glob
from PIL import Image, ImageFilter
SRC = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish/texsrc"
PH = "/private/tmp/claude-501/s/906105357499/scratchpad"
TEX = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Exports/textures_polished"
rng = np.random.default_rng(7)

def seamless(a, feather=0.18):
    """Offset-and-blend: make an image tile seamlessly (blend with its half-shifted copy near the borders)."""
    h, w = a.shape[:2]; b = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    y = np.minimum(np.arange(h), h - 1 - np.arange(h)) / (h * feather); x = np.minimum(np.arange(w), w - 1 - np.arange(w)) / (w * feather)
    m = np.clip(np.minimum(y[:, None], x[None, :]), 0, 1)[..., None]
    return a * m + b * (1 - m)
def flatten(a, sigma=40):
    """Remove the photo's own lighting (large-scale brightness changes), keep stone detail and joints."""
    from scipy import ndimage
    L = a.mean(2); B = ndimage.gaussian_filter(L, sigma); return a / np.maximum(B, 1)[..., None] * L.mean()
def save(a, name): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f"{TEX}/{name}.jpg", quality=90)

# ---------- floor / steps from scanned grain (1024 px = 2.4 m; slab 0.6 x 1.2 m = 256 x 512 px)
grains = [np.asarray(Image.open(f).convert("RGB"), float) for f in sorted(glob.glob(SRC + "/grain_*.png"))]
keep = [0, 1, 2, 3, 5, 8, 9, 11]
grains = [grains[i] for i in keep if i < len(grains)]
target = np.mean([g.reshape(-1, 3).mean(0) for g in grains], 0) * np.array([1.0, 0.98, 0.94])   # slightly warmer, as in the photos
def norm(g): return (g - g.reshape(-1, 3).mean(0)) * 1.0 + target
fl = np.zeros((1024, 1024, 3))
for r in range(2):                     # rows of 1.2 m (512 px)
    off = 128 * (r % 2)
    for c in range(-1, 5):
        x0 = c * 256 + off
        slab = np.vstack([np.rot90(norm(grains[rng.integers(len(grains))]), 2 * rng.integers(2)) for _ in range(2)])
        slab *= 1 + rng.normal(0, 0.025)
        if x0 + 256 <= 0 or x0 >= 1024: continue
        xs = slice(max(x0, 0), min(x0 + 256, 1024)); fl[r * 512:(r + 1) * 512, xs] = slab[:, (max(x0, 0) - x0):(min(x0 + 256, 1024) - x0)]
fl = np.asarray(Image.fromarray(np.clip(fl, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), float)
for y in (0, 512): fl[y:y + 2, :] *= 0.78
for r in range(2):
    for c in range(0, 5):
        x = (c * 256 + 128 * (r % 2)) % 1024; fl[r * 512:(r + 1) * 512, x:x + 2] *= 0.78
save(fl, "env_floor_limestone"); save(fl * 0.84, "env_riser_limestone")

# ---------- walls from photo: panel stone + real vent strip
wall = np.asarray(Image.open(PH + "/crop_wall_8369.jpg").convert("RGB"), float)
H, W = wall.shape[:2]
# clean panel region (left of the vent strip) and the vent strip itself (column of darker slats)
cols = wall.mean((0, 2)); vent_c = int(np.argmin(np.convolve(cols, np.ones(15) / 15, "same")[W // 6: 5 * W // 6]) + W // 6)
vw = max(18, W // 16)
vent = wall[:, max(vent_c - vw // 2, 0): vent_c + vw // 2]
panel = flatten(wall[int(H * 0.04): int(H * 0.58), : max(vent_c - vw, W // 4)])
panel = np.asarray(Image.fromarray(panel.astype(np.uint8)).resize((512, 1024)), float)
panel = seamless(panel)
wl = np.tile(panel, (2, 4, 1))                              # 2048 x 2048 = 9.6 m (panel tile 2.4 m wide x 4.8 m tall)
vt = flatten(np.asarray(Image.fromarray(vent.astype(np.uint8)).resize((70, 2048)), float), 30) * 0.8
wl[:, 300:370] = vt
save(wl[::-1], "env_wall_limestone")

# ---------- ceiling from photo
ce = np.asarray(Image.open(PH + "/crop_ceil_8371.jpg").convert("RGB"), float)
h, w = ce.shape[:2]; ce = ce[int(h * 0.15): int(h * 0.95), int(w * 0.05): int(w * 0.62)]
ce = flatten(np.asarray(Image.fromarray(ce.astype(np.uint8)).resize((1024, 1024)), float), 60)
ce = seamless(ce, 0.22)
save(ce, "env_ceiling_stone")

# ---------- clerestory glazing from photo: frosted panes + dark mullions in the photo's proportions
cl = np.asarray(Image.open(PH + "/crop_clere_8369.jpg").convert("RGB"), float)
ch, cw = cl.shape[:2]
pane_px = cl[int(ch * 0.2): int(ch * 0.8)]; bright = pane_px.reshape(-1, 3)[pane_px.reshape(-1, 3).mean(1) > np.percentile(pane_px.mean(2), 60)]
pane_col = bright.mean(0)
gl = np.zeros((1024, 1024, 3)) + pane_col
streak = np.asarray(Image.fromarray((rng.normal(0, 1, (8, 1024)) * 40 + 128).clip(0, 255).astype(np.uint8)).resize((1024, 1024), Image.BICUBIC), float) - 128
gl += streak[..., None] * 0.25
for x in range(0, 1024, 256): gl[:, x:x + 16] = (38, 40, 42)
for y in (0, 480, 1008): gl[y:y + 14, :] = (38, 40, 42)
save(gl, "env_clerestory_glass")
print("textures from real data ->", TEX, "floor target colour", target.round())
