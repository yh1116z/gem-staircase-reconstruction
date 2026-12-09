"""Stage 1: build the repaired full-resolution primary mesh and the optimized, chunked mesh.

Run:  Blender -b --factory-startup --python 01_prepare_primary.py
Reads the read-only original OBJ; writes Working/Primary_Scan/stage1_prepared.blend and stage1_stats.json.
Nothing in Original/ is modified.
"""
import bpy, bmesh, json, time, os, math
from mathutils import Matrix
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
SRC_OBJ = os.environ.get("GEM_SRC_OBJ", ROOT + "/Original/Youssef_Primary_Scan/obj/09_12_2026.obj")
OUT_DIR = os.environ.get("GEM_OUT_DIR", ROOT + "/Working/Primary_Scan")
PREFIX = os.environ.get("GEM_PREFIX", "gem_primary")
DECIMATE_RATIO = 0.25      # chosen from measured deviation tests (see repair report)
N_CHUNK_LEVELS = int(os.environ.get("GEM_LEVELS", "4"))   # 2^levels spatial chunks of equal surface area
# optional rigid transform into the PRIMARY frame (Blender axes): yaw about up (deg) then translation
ALIGN_YAW = float(os.environ.get("GEM_YAW", "0")); ALIGN_T = [float(x) for x in os.environ.get("GEM_T", "0,0,0").split(",")]
WELD_DIST = 0.0005         # 0.5 mm: closes Polycam texture-chunk seams only

stats = {}
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'

# --- import original (OBJ is Y-up metres; importer adds +90deg X object rotation -> Blender Z-up)
bpy.ops.wm.obj_import(filepath=SRC_OBJ)
src = [o for o in sc.objects if o.type == 'MESH']
src.sort(key=lambda o: int(o.name.split("_")[1]))

# --- join into one world-space mesh, one material per Polycam chunk
bm = bmesh.new(); mats = []
for o in src:
    tmp = o.data.copy(); tmp.transform(o.matrix_world)
    mi = len(mats); mats.append(o.material_slots[0].material)
    for p in tmp.polygons: p.material_index = mi
    bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
stats["original"] = {"verts": len(bm.verts), "tris": len(bm.faces), "materials": len(mats)}
if ALIGN_YAW or any(ALIGN_T):
    bmesh.ops.transform(bm, matrix=Matrix.Translation(ALIGN_T) @ Matrix.Rotation(math.radians(ALIGN_YAW), 4, 'Z'), verts=bm.verts)
    stats["alignment_applied"] = {"yaw_deg_about_up": ALIGN_YAW, "translation_blender_xyz": ALIGN_T}
for o in src: bpy.data.objects.remove(o)

# --- repairs
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=WELD_DIST)
stats["after_weld"] = {"verts": len(bm.verts), "tris": len(bm.faces)}
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
zero = [f for f in bm.faces if f.calc_area() < 1e-9]
bmesh.ops.delete(bm, geom=zero, context='FACES')
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
seen = set(); dups = []
for f in bm.faces:
    k = tuple(sorted(v.index for v in f.verts))
    if k in seen: dups.append(f)
    else: seen.add(k)
bmesh.ops.delete(bm, geom=dups, context='FACES')
stats["degenerate_removed"] = len(zero); stats["loose_verts_removed"] = len(loose); stats["duplicate_faces_removed"] = len(dups)
stats["inconsistent_winding_edges"] = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)
stats["nonmanifold_edges_kept"] = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
stats["repaired_fullres"] = {"verts": len(bm.verts), "tris": len(bm.faces)}

col_full = bpy.data.collections.new(PREFIX.upper() + "_REPAIRED_FULLRES"); sc.collection.children.link(col_full)
me = bpy.data.meshes.new(PREFIX + "_repaired_fullres"); bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
full = bpy.data.objects.new(PREFIX + "_repaired_fullres", me); col_full.objects.link(full)
for p in me.polygons: p.use_smooth = True

# --- decimation (collapse, triangulated)
opt = full.copy(); opt.data = full.data.copy(); opt.name = opt.data.name = PREFIX + "_optimized"
sc.collection.objects.link(opt)
md = opt.modifiers.new("dec", "DECIMATE"); md.decimate_type = 'COLLAPSE'; md.ratio = DECIMATE_RATIO; md.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = opt
bpy.ops.object.modifier_apply(modifier="dec")
stats["optimized"] = {"tris": len(opt.data.polygons), "verts": len(opt.data.vertices)}

# --- deviation: original (repaired) vertices -> optimized surface
dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(opt, dg)
V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
S = V[::4]
d = np.array([bvh.find_nearest(Vector(p))[3] for p in S])
stats["deviation_m"] = {"samples": int(len(S)), "median": float(np.median(d)), "p95": float(np.percentile(d, 95)),
                        "p99": float(np.percentile(d, 99)), "max": float(d.max()),
                        "share_over_2cm": float((d > 0.02).mean()), "share_over_5cm": float((d > 0.05).mean()),
                        "share_over_10cm": float((d > 0.10).mean())}

# --- split into equal-area spatial chunks (plan-view recursive bisection) -> frustum culling + one atlas each
om = opt.data
fc = np.empty(len(om.polygons) * 3, np.float32); om.polygons.foreach_get("center", fc); fc = fc.reshape(-1, 3)
fa = np.empty(len(om.polygons), np.float32); om.polygons.foreach_get("area", fa)
labels = np.zeros(len(fc), int)
def split(idx, depth, lab):
    if depth == 0: labels[idx] = lab; return
    P = fc[idx]; ax = int(np.argmax(np.ptp(P[:, :2], 0)))
    o = np.argsort(P[:, ax]); ca = np.cumsum(fa[idx][o]); k = int(np.searchsorted(ca, ca[-1] / 2))
    split(idx[o[:k]], depth - 1, lab * 2); split(idx[o[k:]], depth - 1, lab * 2 + 1)
split(np.arange(len(fc)), N_CHUNK_LEVELS, 0)
n_chunks = 2 ** N_CHUNK_LEVELS
col_ch = bpy.data.collections.new(PREFIX.upper() + "_OPTIMIZED_CHUNKS"); sc.collection.children.link(col_ch)
bm0 = bmesh.new(); bm0.from_mesh(om)
chunks = []
for i in range(n_chunks):
    b = bm0.copy(); b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[f for f in b.faces if labels[f.index] != i], context='FACES')
    m = bpy.data.meshes.new(f"{PREFIX}_chunk_{i:02d}"); b.to_mesh(m); b.free()
    ob = bpy.data.objects.new(m.name, m); col_ch.objects.link(ob); chunks.append(ob)
bm0.free()
bpy.data.objects.remove(opt)

# --- new UV per chunk (0-1), packed
for ob in chunks:
    uv = ob.data.uv_layers.new(name="bake"); ob.data.uv_layers.active = uv
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=0.002, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')

stats["chunks"] = []
for ob in chunks:
    b = bmesh.new(); b.from_mesh(ob.data); uvl = b.loops.layers.uv["bake"]; a = 0
    for f in b.faces:
        p = [l[uvl].uv for l in f.loops]
        for k in range(1, len(p) - 1): a += abs((p[k] - p[0]).cross(p[k + 1] - p[0])) / 2
    A = sum(f.calc_area() for f in b.faces); b.free()
    stats["chunks"].append({"name": ob.name, "tris": len(ob.data.polygons), "area_m2": round(A, 2),
                            "uv_coverage": round(a, 3), "texel_mm_at_2048": round(1000 * (A / (a * 2048 * 2048)) ** 0.5, 1)})

stats["seconds"] = round(time.time() - t0, 1)
os.makedirs(OUT_DIR, exist_ok=True)
json.dump(stats, open(OUT_DIR + "/stage1_stats.json", "w"), indent=2)
bpy.ops.wm.save_as_mainfile(filepath=OUT_DIR + "/stage1_prepared.blend")
print("STAGE1 DONE", json.dumps({k: v for k, v in stats.items() if k != "chunks"}))
