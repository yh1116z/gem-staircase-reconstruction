"""Blender: assemble the polished GEM Grand Staircase and export GLB / Draco GLB / USDZ / .blend.
Run: Blender -b --factory-startup Working/Polish/stage31_classified.blend --python 33_assemble_polished.py

glTF hierarchy (all in gem-great-hall-demo-v1, Y up after export):
  gem_polished
    scan_objects            real scan: statues, plinths, artefacts (24 chunks, unlit, baked photo texture)
    scan_floor_surface      real scan floor/step surface (VISIBLE: the real stone mesh + texture is the walking surface)
    scan_outside_room       stray scan pieces outside the room walls / above the ceiling (hidden)
    completion_mirrored_*   missing statue sides = scanned twin side mirrored across the statue's symmetry plane (real texture)
    completion_statues      remaining closures (back pillars, undersides): Poisson, coloured from neighbouring scan
    architecture_stairs     clean measured steps 6 cm under the scanned floor: visible only through holes in the scan
    architecture_walls      enclosing walls (estimated position: just outside the scanned area)
    architecture_clerestory clerestory glazing band (from photos)
    architecture_ceiling    faceted sloped ceiling (estimated height/shape from photos)
"""
import bpy, json, os, sys
import numpy as np
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"; WD = ROOT + "/Working"; OUT = WD + "/Polish"; EXP = ROOT + "/Exports"
TEXP = EXP + "/textures_polished"; CS_ID = "gem-great-hall-demo-v1"
sc = bpy.context.scene
for o in sc.objects: o.select_set(False)

def mat_tex(name, img_name, unlit=True, emission=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; m.use_backface_culling = True   # single-sided -> cut-away overview
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{TEXP}/{img_name}.jpg", check_existing=True)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.nodes.active = t
    b.inputs["Metallic"].default_value = 0; b.inputs["Roughness"].default_value = 0.85
    if emission:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0
    return m

def add_mesh(name, V, F, UV=None, mat=None, col=None, vcol=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.validate(clean_customdata=False); me.update()
    if UV is not None:
        uvl = me.uv_layers.new(name="UVMap")
        # from_pydata keeps per-face corner order = F; UV given per vertex (vertices are unshared per quad/tri)
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
        uvl.data.foreach_set("uv", UV[li].astype(np.float32).ravel())
    if vcol is not None:
        ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        rgba = np.c_[vcol, np.ones(len(vcol))].astype(np.float32); ca.data.foreach_set("color", rgba.ravel())
    o = bpy.data.objects.new(name, me); (col or sc.collection).objects.link(o)
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = False
    return o

# ---- architecture
A = np.load(OUT + "/architecture.npz")
col_arch = bpy.data.collections.new("ARCHITECTURE"); sc.collection.children.link(col_arch)
m_tread = mat_tex("env_floor_limestone", "env_floor_limestone"); m_riser = mat_tex("env_riser_limestone", "env_riser_limestone")
m_wall = mat_tex("env_wall_limestone", "env_wall_limestone"); m_glass = mat_tex("gem_clerestory_glass", "env_clerestory_glass", emission=True)
m_ceil = mat_tex("env_ceiling_stone", "env_ceiling_stone")
o_tr = add_mesh("architecture_stairs", A["treads_v"], A["treads_f"], A["treads_uv"], m_tread, col_arch)
o_ri = add_mesh("architecture_risers_tmp", A["risers_v"], A["risers_f"], A["risers_uv"], m_riser, col_arch)
# join risers into the stair object (two materials)
bpy.ops.object.select_all(action='DESELECT'); o_tr.select_set(True); o_ri.select_set(True); bpy.context.view_layer.objects.active = o_tr; bpy.ops.object.join()
# ---- REAL floor texture on the measured steps: bake the scanned floor surface (selected-to-active) into one atlas.
# Where the scan has no floor, the ray hits a fallback copy (10 cm lower) textured with stone grain sampled from the scan.
BAKE_RES = 8192
bpy.ops.object.select_all(action='DESELECT'); o_tr.select_set(True); bpy.context.view_layer.objects.active = o_tr
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=0.0005); bpy.ops.object.mode_set(mode='OBJECT')
fb = o_tr.copy(); fb.data = o_tr.data.copy(); fb.name = "bake_fallback"; col_arch.objects.link(fb); fb.location.z -= 0.10
uv_b = o_tr.data.uv_layers.new(name="bake"); o_tr.data.uv_layers.active = uv_b
bpy.ops.object.select_all(action='DESELECT'); o_tr.select_set(True); bpy.context.view_layer.objects.active = o_tr
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0015, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
img_b = bpy.data.images.new("env_floor_scanbaked", BAKE_RES, BAKE_RES, alpha=False); img_b.generated_color = (0.42, 0.38, 0.32, 1)
for m in o_tr.data.materials:
    nt_ = m.node_tree; tn = nt_.nodes.new("ShaderNodeTexImage"); tn.image = img_b; tn.name = "BAKE_TARGET"
    uvn = nt_.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "bake"; nt_.links.new(uvn.outputs["UV"], tn.inputs["Vector"])
    for n_ in nt_.nodes: n_.select = False
    tn.select = True; nt_.nodes.active = tn
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = 0.25; bk.max_ray_distance = 0.55; bk.margin = 6
bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
srcs = [o for o in bpy.data.collections["SCAN_FLOOR_SURFACE"].objects if o.type == 'MESH'] + [fb]
bpy.ops.object.select_all(action='DESELECT')
for o in srcs: o.hide_render = False; o.select_set(True)
o_tr.select_set(True); bpy.context.view_layer.objects.active = o_tr
REUSE = os.environ.get('REUSE_BAKE') and os.path.exists(TEXP + '/env_floor_scanbaked.jpg')
if not REUSE: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=True, cage_extrusion=0.25, max_ray_distance=0.55, margin=6)
if not REUSE:
    img_b.filepath_raw = TEXP + "/env_floor_scanbaked.jpg"; img_b.file_format = 'JPEG'; sc.render.image_settings.quality = 85; img_b.save()
print("baked real floor texture ->", img_b.filepath_raw)
bpy.data.objects.remove(fb, do_unlink=True)
# single material on the steps: the baked atlas, UV 'bake' only
m_baked = bpy.data.materials.new("env_floor_scanbaked"); m_baked.use_nodes = True; m_baked.use_backface_culling = True
bb = next(n for n in m_baked.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); tb = m_baked.node_tree.nodes.new("ShaderNodeTexImage")
tb.image = bpy.data.images.load(TEXP + "/env_floor_scanbaked.jpg"); m_baked.node_tree.links.new(tb.outputs["Color"], bb.inputs["Base Color"])
bb.inputs["Roughness"].default_value = 0.6; bb.inputs["Metallic"].default_value = 0.0
o_tr.data.materials.clear(); o_tr.data.materials.append(m_baked)
for p_ in o_tr.data.polygons: p_.material_index = 0
o_tr.data.uv_layers.remove(o_tr.data.uv_layers["UVMap"]); o_tr.data.uv_layers.active = o_tr.data.uv_layers["bake"]
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items} else sc.render.engine

o_wl = add_mesh("architecture_walls", A["walls_v"], A["walls_f"], A["walls_uv"], m_wall, col_arch)
o_gl = add_mesh("architecture_clerestory", A["glass_v"], A["glass_f"], A["glass_uv"], m_glass, col_arch)
o_ce = add_mesh("architecture_ceiling", A["ceiling_v"], A["ceiling_f"], A["ceiling_uv"], m_ceil, col_arch)
for o in (o_wl, o_gl, o_ce):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=0.0005); bpy.ops.object.mode_set(mode='OBJECT')
    o["layer"] = "architecture"; o["coordinate_system"] = CS_ID
o_tr["layer"] = "architecture"; o_tr["coordinate_system"] = CS_ID
o_tr["source"] = "measured geometry (step heights, risers, landings fitted to the scans); texture = the REAL scanned floor baked onto it (stone grain sampled from the scan where the scan has no floor)"
o_wl["source"] = "estimated: traced 1.5 m outside the scanned area (unscanned middle = solid wall block); limestone texture cropped from reference photos"
o_gl["source"] = "estimated: clerestory glazing band along the +v wall per reference photos"
o_ce["source"] = "estimated: sloped faceted ceiling, 12-22 m above the floor line, per reference photos (not surveyed)"

# ---- completion patches (vertex coloured, unlit)
P = np.load(OUT + "/patches_filtered.npz")
m_patch = bpy.data.materials.new("gem_completion_stone"); m_patch.use_nodes = True; nt = m_patch.node_tree
b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
nt.links.new(ca.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
# scan colours were sampled from 8-bit sRGB images (Blender image.pixels returns the stored sRGB values) -> convert to linear
Cs = np.clip(P["C"], 0, 1); Clin = np.where(Cs <= 0.04045, Cs / 12.92, ((Cs + 0.055) / 1.055) ** 2.4)
o_pa = add_mesh("completion_statues", P["V"], P["F"], None, m_patch, col_arch, vcol=Clin)
for p in o_pa.data.polygons: p.use_smooth = True
o_pa["layer"] = "completion"; o_pa["source"] = "estimated: Poisson closure of unscanned statue sides; colour from nearest scanned stone"

# ---- floating scan specks (noise) -> raw layer object "scan_fragments"
import bmesh
spk = np.load(OUT + "/hidden_speck_centroids.npy"); keys = set(map(tuple, np.round(spk, 4)))
frag_objs = []
for o in sorted(bpy.data.collections["SCAN_OBJECTS"].objects, key=lambda o: o.name):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    hit = [f for f in bm.faces if tuple(np.round(np.mean([tuple(v.co) for v in f.verts], 0), 4)) in keys]
    if not hit: bm.free(); continue
    fr = o.copy(); fr.data = o.data.copy(); fr.name = o.name.replace("_objects", "_fragments"); bpy.data.collections["SCAN_FLOOR_SURFACE"].objects.link(fr)
    for c_ in list(fr.users_collection):
        if c_.name != "SCAN_FLOOR_SURFACE": c_.objects.unlink(fr)
    idx = {f.index for f in hit}
    bm2 = bmesh.new(); bm2.from_mesh(fr.data); bm2.faces.ensure_lookup_table()
    bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in idx], context='FACES'); bm2.to_mesh(fr.data); bm2.free()
    bmesh.ops.delete(bm, geom=hit, context='FACES'); bm.to_mesh(o.data); bm.free(); frag_objs.append(fr)
print("speck faces moved:", sum(len(f.data.polygons) for f in frag_objs))

# ---- symmetry completion: mirror scanned twin-side triangles (keeps the chunk's real photo texture)
MF = np.load(OUT + "/mirror_faces_filtered.npz"); mkey = {tuple(k): int(p) for k, p in zip(MF["keys"], MF["plane_id"])}; PL = MF["planes"]
col_cmp = bpy.data.collections.new("COMPLETION"); sc.collection.children.link(col_cmp)
mirror_objs = []
for o in sorted(bpy.data.collections["SCAN_OBJECTS"].objects, key=lambda o: o.name):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    sel = {}
    for f in bm.faces:
        k = tuple(np.round(np.mean([tuple(v.co) for v in f.verts], 0), 4))
        if k in mkey: sel.setdefault(mkey[k], []).append(f.index)
    bm.free()
    if not sel: continue
    parts = []
    for pid, fidx in sel.items():
        nx, ny, d = PL[pid]
        R = Matrix(((1 - 2 * nx * nx, -2 * nx * ny, 0, 2 * d * nx), (-2 * nx * ny, 1 - 2 * ny * ny, 0, 2 * d * ny), (0, 0, 1, 0), (0, 0, 0, 1)))
        me = o.data.copy(); bm2 = bmesh.new(); bm2.from_mesh(me); bm2.faces.ensure_lookup_table(); keep = set(fidx)
        bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in keep], context='FACES')
        bmesh.ops.transform(bm2, matrix=R, verts=bm2.verts); bmesh.ops.reverse_faces(bm2, faces=bm2.faces)
        bm2.to_mesh(me); bm2.free()
        mo = bpy.data.objects.new("tmp", me); col_cmp.objects.link(mo); parts.append(mo)
    bpy.ops.object.select_all(action='DESELECT')
    for mo in parts: mo.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    mo = bpy.context.view_layer.objects.active; mo.name = o.name.replace("_objects", "").replace("scan", "completion_mirrored")
    if not mo.name.startswith("completion_mirrored"): mo.name = "completion_mirrored_" + o.name
    mo["layer"] = "completion"; mo["source"] = "estimated: scanned twin side mirrored across the statue's vertical symmetry plane (fitted to the scan)"
    mirror_objs.append(mo)
print("mirrored completion objects:", len(mirror_objs), "faces", sum(len(m.data.polygons) for m in mirror_objs))

# ---- scan pieces outside the room walls or above the ceiling -> hidden "scan_outside_room"
import gem_polish_model as G
FPz = np.load(OUT + "/room_mask.npz"); Mw = FPz["Mw"]
SHEET = set(map(tuple, np.round(np.load(OUT + "/wall_sheet_centroids.npy"), 4))); RES_ = float(FPz["res"]); U0_, V0_ = float(FPz["ulo"]), float(FPz["vlo"])
col_out = bpy.data.collections.new("SCAN_OUTSIDE"); sc.collection.children.link(col_out)
out_objs = []
for o in sorted(list(bpy.data.collections["SCAN_OBJECTS"].objects) + list(bpy.data.collections["SCAN_FLOOR_SURFACE"].objects), key=lambda o: o.name):
    n_ = len(o.data.polygons)
    if n_ == 0: continue
    cen = np.zeros(n_ * 3); o.data.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    uu, vv = G.xy_to_uv(cen[:, :2]); ii = ((uu - U0_) / RES_).astype(int); jj = ((vv - V0_) / RES_).astype(int)
    okb = (ii >= 0) & (ii < Mw.shape[0]) & (jj >= 0) & (jj < Mw.shape[1])
    inroom = np.zeros(n_, bool); inroom[okb] = Mw[ii[okb], jj[okb]]
    bad = ~inroom | (cen[:, 2] > G.ceiling_base(uu, vv) - 1.7)
    if o.name.endswith("_objects"):
        bad |= np.array([tuple(k) in SHEET for k in np.round(cen, 4)], bool)
    if not bad.any(): continue
    idx = set(np.where(bad)[0].tolist())
    fr = o.copy(); fr.data = o.data.copy(); fr.name = o.name + "_outside"; col_out.objects.link(fr)
    for c_ in list(fr.users_collection):
        if c_ != col_out: c_.objects.unlink(fr)
    bm2 = bmesh.new(); bm2.from_mesh(fr.data); bm2.faces.ensure_lookup_table()
    bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in idx], context='FACES'); bm2.to_mesh(fr.data); bm2.free()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in idx], context='FACES'); bm.to_mesh(o.data); bm.free(); out_objs.append(fr)
print("outside-room faces moved:", sum(len(f.data.polygons) for f in out_objs))
def trim_outside(o):
    n_ = len(o.data.polygons); cen = np.zeros(n_ * 3); o.data.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    uu, vv = G.xy_to_uv(cen[:, :2]); ii = ((uu - U0_) / RES_).astype(int); jj = ((vv - V0_) / RES_).astype(int)
    okb = (ii >= 0) & (ii < Mw.shape[0]) & (jj >= 0) & (jj < Mw.shape[1]); inroom = np.zeros(n_, bool); inroom[okb] = Mw[ii[okb], jj[okb]]
    bad = set(np.where(~inroom)[0].tolist())
    if bad:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in bad], context='FACES'); bm.to_mesh(o.data); bm.free()
    return len(bad)
print("completion faces outside the room removed:", sum(trim_outside(o) for o in mirror_objs + [o_pa]))

# ---- hierarchy
def empty(name, parent=None, **props):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.parent = parent
    for k, v in props.items(): e[k] = v
    return e
root = empty("gem_polished", coordinate_system=CS_ID, units="meters", up_axis="+Y", environment_id="gem-grand-staircase-polished-v2",
             note="scan_* = real LiDAR; architecture_* = measured stairs + estimated enclosure; completion_* = estimated statue closures")
g_obj = empty("scan_objects", root, layer="scan"); g_flr = empty("scan_floor_surface", root, layer="scan", default_visible=False, note="raw scanned floor mesh; its texture is baked onto architecture_stairs")
g_out = empty("scan_outside_room", root, layer="scan", default_visible=False, note="stray scan pieces outside the walls / above the ceiling")
g_arch = empty("architecture", root, layer="architecture"); g_cmp = empty("completion", root, layer="completion")
objs = sorted(bpy.data.collections["SCAN_OBJECTS"].objects, key=lambda o: o.name)
flrs = sorted(bpy.data.collections["SCAN_FLOOR_SURFACE"].objects, key=lambda o: o.name)
for o in out_objs: o.parent = g_out
for o in mirror_objs: o.parent = g_cmp
for o in objs: o.parent = g_obj
for o in flrs:
    o.parent = g_flr
    # floor chunks share the chunk material/texture with their object half
for o in (o_tr, o_wl, o_gl, o_ce): o.parent = g_arch
o_pa.parent = g_cmp

# ---- export
allx = [root, g_obj, g_flr, g_out, g_arch, g_cmp] + objs + flrs + out_objs + mirror_objs + [o_tr, o_wl, o_gl, o_ce, o_pa]
def select(lst):
    bpy.ops.object.select_all(action='DESELECT')
    for o in lst: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = lst[0]
common = dict(export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_texcoords=True, export_normals=True,
              export_materials='EXPORT', export_extras=True, export_cameras=False, export_lights=False, export_image_format='AUTO')
props_g = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
if "export_vertex_color" in props_g: common["export_vertex_color"] = 'ACTIVE'
if "export_all_vertex_colors" in props_g: common["export_all_vertex_colors"] = False
select(allx); bpy.ops.export_scene.gltf(filepath=EXP + "/gem_polished.glb", export_draco_mesh_compression_enable=False, **common)
select(allx); bpy.ops.export_scene.gltf(filepath=EXP + "/gem_polished_draco.glb", export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
              export_draco_position_quantization=16, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12, export_draco_color_quantization=10, **common)
select(allx)
props = {p.identifier for p in bpy.ops.wm.usd_export.get_rna_type().properties}
kw = dict(filepath=EXP + "/gem_polished.usdz", selected_objects_only=True, export_materials=True, export_uvmaps=True, export_normals=True, export_animation=False)
for k, v in dict(generate_preview_surface=True, export_textures=True, overwrite_textures=True, convert_orientation=True, export_global_forward_selection='NEGATIVE_Z',
                 export_global_up_selection='Y', root_prim_path="/gem_polished", export_custom_properties=True, use_instancing=False, export_lights=False, export_cameras=False).items():
    if k in props: kw[k] = v
bpy.ops.wm.usd_export(**kw)
st = {"tris": {"scan_objects": sum(len(o.data.polygons) for o in objs), "scan_floor_surface": sum(len(o.data.polygons) for o in flrs),
               "completion": len(o_pa.data.polygons), "completion_mirrored": sum(len(m.data.polygons) for m in mirror_objs),
               "scan_outside_room": sum(len(m.data.polygons) for m in out_objs), "stairs": len(o_tr.data.polygons), "walls": len(o_wl.data.polygons),
               "clerestory": len(o_gl.data.polygons), "ceiling": len(o_ce.data.polygons)}}
json.dump(st, open(OUT + "/stage33_stats.json", "w"), indent=1)
for img in bpy.data.images:
    if img.source == 'FILE' and img.filepath: img.pack()
bpy.ops.wm.save_as_mainfile(filepath=EXP + "/gem_polished.blend", relative_remap=True, compress=True)
print("STAGE33 DONE", json.dumps(st))
