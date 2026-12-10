"""Blender: merge primary + Erfan (refined pose), lift to gem heights, split every scan chunk into
  *_objects  (statues, plinths, artefacts, everything standing on the floor)  -> kept in the polished scene
  *_floor    (scan floor/step surface within -0.35..+0.22 m of the measured stair, or outside the room) -> raw-scan layer
and export the object surfaces (vertices, normals, texture colours) for statue completion.
Run: Blender -b --factory-startup Working/Primary_Scan/stage2_baked.blend --python 31_merge_classify.py
"""
import bpy, bmesh, sys, os, json
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gem_polish_model as G

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"; WD = ROOT + "/Working"; OUT = WD + "/Polish"
TEXJ = ROOT + "/Exports/textures_environment"
G.load_fit(); sc = bpy.context.scene
R = json.load(open(OUT + "/erfan_refine2.json"))

with bpy.data.libraries.load(WD + "/Erfan_Scan/stage2_baked.blend", link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("gem_erfan_chunk_")]
col_e = bpy.data.collections.new("GEM_ERFAN_OPTIMIZED_CHUNKS"); sc.collection.children.link(col_e)
for o in dst.objects: col_e.objects.link(o)
pc = bpy.data.collections.get("GEM_PRIMARY_OPTIMIZED_CHUNKS") or bpy.data.collections["PRIMARY_OPTIMIZED_CHUNKS"]
prim = sorted(pc.objects, key=lambda o: o.name); erf = sorted(col_e.objects, key=lambda o: o.name)
# drop the full-res reference meshes from this working file (kept in earlier .blend files)
for o in list(bpy.data.objects):
    if o.name.endswith("repaired_fullres"): bpy.data.objects.remove(o, do_unlink=True)

# ---- Erfan refinement (Polycam frame): rotate about pivot, shift along climb, shift height
piv = Vector((R["pivot_blender"][0], R["pivot_blender"][1], 0.0)); U3 = Vector((R["U"][0], R["U"][1], 0.0))
M_ref = Matrix.Translation(piv + R["du"] * U3 + Vector((0, 0, R["dz"]))) @ Matrix.Rotation(np.radians(R["dyaw"]), 4, 'Z') @ Matrix.Translation(-piv)
for o in erf: o.data.transform(M_ref)
T = Matrix.Translation((0, 0, G.DZ))
for o in prim + erf: o.data.transform(T)

# ---- UVs: keep only the baked layer; images point at the JPEGs already exported
for o in prim + erf:
    for uv in [u for u in o.data.uv_layers if u.name != "bake"]: o.data.uv_layers.remove(uv)
    o.data.uv_layers["bake"].name = "UVMap"; o.data.uv_layers.active = o.data.uv_layers["UVMap"]; o.data.uv_layers["UVMap"].active_render = True
    nt = o.data.materials[0].node_tree
    for n in nt.nodes:
        if n.type == 'UVMAP': n.uv_map = "UVMap"
    img = nt.nodes.active.image; img.filepath = f"{TEXJ}/{img.name}.jpg"; img.source = 'FILE'; img.reload()

# ---- classify + split, sample texture colours for object vertices
objV, objN, objC, objF, objChunk = [], [], [], [], []; voff = 0; report = {}
col_obj = bpy.data.collections.new("SCAN_OBJECTS"); sc.collection.children.link(col_obj)
col_flr = bpy.data.collections.new("SCAN_FLOOR_SURFACE"); sc.collection.children.link(col_flr)
for o in prim + erf:
    me = o.data; n = len(me.vertices)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    u, v = G.xy_to_uv(co[:, :2]); d = co[:, 2] - G.floor_zD(u, v)
    inside = G.in_room(u, v) & (co[:, 2] < G.ceiling_base(u, v) - 0.5)
    flo = ((d > -0.35) & (d < 0.22)) | ~inside
    # texture colour per vertex (average of its loops)
    img = me.materials[0].node_tree.nodes.active.image; W, H = img.size
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    nl = len(me.loops); luv = np.empty(nl * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", luv); luv = luv.reshape(-1, 2)
    lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    lc = px[np.clip((luv[:, 1] * H).astype(int), 0, H - 1), np.clip((luv[:, 0] * W).astype(int), 0, W - 1), :3]
    vc = np.zeros((n, 3)); cnt = np.bincount(lv, minlength=n).astype(float)
    for c in range(3): vc[:, c] = np.bincount(lv, lc[:, c], minlength=n)
    vc /= np.maximum(cnt, 1)[:, None]
    # split with bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    floor_faces = [f for f in bm.faces if all(flo[vv.index] for vv in f.verts)]
    fl_copy = o.copy(); fl_copy.data = me.copy(); fl_copy.name = o.name + "_floor"; col_flr.objects.link(fl_copy)
    bm2 = bmesh.new(); bm2.from_mesh(fl_copy.data); bm2.faces.ensure_lookup_table()
    keep_idx = {f.index for f in floor_faces}
    bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in keep_idx], context='FACES')
    bm2.to_mesh(fl_copy.data); bm2.free()
    bmesh.ops.delete(bm, geom=floor_faces, context='FACES')
    bmesh.ops.delete(bm, geom=[vv for vv in bm.verts if not vv.link_faces], context='VERTS')
    # export the object part (after deletion) with colours: map remaining verts back to original indices
    keep_v = np.array([vv.index for vv in bm.verts], int)
    bm.verts.index_update(); bm.faces.ensure_lookup_table()
    F = np.array([[vv.index for vv in f.verts] for f in bm.faces if len(f.verts) == 3], int)
    Nn = np.array([tuple(vv.normal) for vv in bm.verts], float)
    Vv = np.array([tuple(vv.co) for vv in bm.verts], float)
    bm.to_mesh(me); bm.free(); me.update()
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    col_obj.objects.link(o); o.name = o.name + "_objects"
    objV.append(Vv); objN.append(Nn); objC.append(vc[keep_v]); objF.append(F + voff); objChunk.append(np.full(len(Vv), len(objChunk))); voff += len(Vv)
    report[o.name] = {"object_tris": len(me.polygons), "floor_tris": len(fl_copy.data.polygons)}
np.savez_compressed(OUT + "/scan_objects.npz", V=np.vstack(objV), N=np.vstack(objN), C=np.vstack(objC), F=np.vstack(objF), chunk=np.concatenate(objChunk))
tot_o = sum(r["object_tris"] for r in report.values()); tot_f = sum(r["floor_tris"] for r in report.values())
json.dump({"chunks": report, "object_tris": tot_o, "floor_tris": tot_f}, open(OUT + "/classify_report.json", "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/stage31_classified.blend")
print("STAGE31 DONE", json.dumps({"object_tris": tot_o, "floor_tris": tot_f, "chunks": len(report)}))
