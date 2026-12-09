"""Combine primary + aligned Erfan scan + ESTIMATED infill into one environment; export GLB/Draco/USDZ/.blend.

Run: Blender -b --factory-startup Working/Primary_Scan/stage2_baked.blend --python 12_export_combined.py
Hierarchy (glTF):
  gem_environment
    scan_youssef_primary      (16 chunks, real scan, unlit)
    scan_erfan_upper          (8 chunks, real scan, unlit, architecture-constrained alignment)
    infill_estimated_floor    (estimated, lit)
    infill_estimated_walls    (estimated, lit)
    infill_estimated_ceiling  (estimated, lit, hide by default)
"""
import bpy, bmesh, json, os
import numpy as np
from mathutils import Matrix

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
EXP = ROOT + "/Exports"; WD = ROOT + "/Working"
TEXJ = EXP + "/textures_environment"; os.makedirs(TEXJ, exist_ok=True)
CS_ID = "gem-great-hall-demo-v1"; DZ = 8.2039
sc = bpy.context.scene

# ---- bring in Erfan's processed objects
with bpy.data.libraries.load(WD + "/Erfan_Scan/stage2_baked.blend", link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("gem_erfan_chunk_") or n == "gem_erfan_repaired_fullres"]
col_e = bpy.data.collections.new("GEM_ERFAN_OPTIMIZED_CHUNKS"); sc.collection.children.link(col_e)
col_ref = bpy.data.collections.new("REFERENCE_erfan_repaired_fullres"); sc.collection.children.link(col_ref)
for o in dst.objects:
    (col_ref if o.name.endswith("fullres") else col_e).objects.link(o)

prim = sorted(bpy.data.collections["GEM_PRIMARY_OPTIMIZED_CHUNKS"].objects if "GEM_PRIMARY_OPTIMIZED_CHUNKS" in bpy.data.collections
              else bpy.data.collections["PRIMARY_OPTIMIZED_CHUNKS"].objects, key=lambda o: o.name)
erf = sorted(col_e.objects, key=lambda o: o.name)
fulls = [bpy.data.objects["gem_primary_repaired_fullres"], bpy.data.objects["gem_erfan_repaired_fullres"]]

# ---- scan chunks: only baked UVs, JPEG textures
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; sc.render.image_settings.color_mode = 'RGB'
for o in prim + erf:
    for uv in [u for u in o.data.uv_layers if u.name != "bake"]: o.data.uv_layers.remove(uv)
    o.data.uv_layers["bake"].name = "UVMap"; o.data.uv_layers.active = o.data.uv_layers["UVMap"]
    o.data.uv_layers["UVMap"].active_render = True
    nt = o.data.materials[0].node_tree
    for n in nt.nodes:
        if n.type == 'UVMAP': n.uv_map = "UVMap"
    img = nt.nodes.active.image
    path = f"{TEXJ}/{img.name}.jpg"; img.save_render(path, scene=sc); img.filepath = path; img.source = 'FILE'; img.reload()
    o["layer"] = "scan"; o["coordinate_system"] = CS_ID

# ---- infill meshes from the npz
D = np.load(WD + "/Combined_Reconstruction/infill.npz")
def make(name, V, F, color, rough=0.9, decimate=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.validate(); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if decimate:
        md = o.modifiers.new("dec", "DECIMATE"); md.decimate_type = 'COLLAPSE'; md.ratio = decimate; md.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="dec")
    m = bpy.data.materials.new(name + "_mat"); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = 0; b.inputs["Roughness"].default_value = rough
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = False
    o["layer"] = "estimated"; o["coordinate_system"] = CS_ID
    return o
fl = make("infill_estimated_floor", D["floor_v"], D["floor_f"], (0.56, 0.50, 0.42), decimate=0.12)
wl = make("infill_estimated_walls", D["wall_v"], D["wall_f"], (0.62, 0.56, 0.47))
ce = make("infill_estimated_ceiling", D["ceil_v"], D["ceil_f"], (0.30, 0.28, 0.26), decimate=0.05)
fl["description"] = "Estimated floor: continuous base 4 cm under the scan; visible only where the scan has gaps (interpolated heights)."
wl["description"] = "Estimated enclosing walls along the outline of the walkable area, 9 m above the floor. Not surveyed."
ce["description"] = "Estimated ceiling 9 m above the smoothed floor. Not surveyed; hide for plan views."

# ---- frame: + DZ up (ground floor = 0)
T = Matrix.Translation((0, 0, DZ))
for o in prim + erf + fulls + [fl, wl, ce]: o.data.transform(T)

# ---- hierarchy
def empty(name, parent=None, **props):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.parent = parent
    for k, v in props.items(): e[k] = v
    return e
root = empty("gem_environment", coordinate_system=CS_ID, units="meters", up_axis="+Y",
             environment_id="gem-grand-staircase-demo-v1",
             note="scan_* nodes are real LiDAR data; infill_estimated_* nodes are estimates, not surveyed")
g1 = empty("scan_youssef_primary", root, layer="scan", alignment="reference frame")
g2 = empty("scan_erfan_upper", root, layer="scan", alignment="architecture-constrained estimate (staircase axis + landing height)")
g3 = empty("infill_estimated", root, layer="estimated")
for o in prim: o.parent = g1
for o in erf: o.parent = g2
for o in (fl, wl, ce): o.parent = g3
for o in fulls: o.hide_render = True

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
allx = [root, g1, g2, g3] + prim + erf + [fl, wl, ce]
common = dict(export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_texcoords=True,
              export_normals=True, export_materials='EXPORT', export_extras=True, export_cameras=False,
              export_lights=False, export_image_format='AUTO')
select(allx); bpy.ops.export_scene.gltf(filepath=EXP + "/gem_environment.glb", export_draco_mesh_compression_enable=False, **common)
select(allx); bpy.ops.export_scene.gltf(filepath=EXP + "/gem_environment_draco.glb", export_draco_mesh_compression_enable=True,
              export_draco_mesh_compression_level=6, export_draco_position_quantization=16, export_draco_normal_quantization=10,
              export_draco_texcoord_quantization=12, **common)
select(allx)
props = {p.identifier for p in bpy.ops.wm.usd_export.get_rna_type().properties}
kw = dict(filepath=EXP + "/gem_environment.usdz", selected_objects_only=True, export_materials=True, export_uvmaps=True,
          export_normals=True, export_animation=False)
for k, v in dict(generate_preview_surface=True, export_textures=True, overwrite_textures=True, convert_orientation=True,
                 export_global_forward_selection='NEGATIVE_Z', export_global_up_selection='Y', root_prim_path="/gem_environment",
                 export_custom_properties=True, use_instancing=False, export_lights=False, export_cameras=False).items():
    if k in props: kw[k] = v
bpy.ops.wm.usd_export(**kw)

# ---- stats
def bbox(objs):
    P = []
    for o in objs:
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); P.append(v.reshape(-1, 3))
    P = np.vstack(P); G = np.c_[P[:, 0], P[:, 2], -P[:, 1]]; return G.min(0).round(3).tolist(), G.max(0).round(3).tolist()
st = {"tris": {"scan_primary": sum(len(o.data.polygons) for o in prim), "scan_erfan": sum(len(o.data.polygons) for o in erf),
               "infill_floor": len(fl.data.polygons), "infill_walls": len(wl.data.polygons), "infill_ceiling": len(ce.data.polygons)},
      "bbox_scan": bbox(prim + erf), "bbox_all": bbox(prim + erf + [fl, wl, ce]), "materials_scan": len(prim) + len(erf)}
json.dump(st, open(WD + "/Combined_Reconstruction/export_stats.json", "w"), indent=2)
for o in prim + erf: o.data.materials[0].node_tree.nodes.active.image.pack()
bpy.ops.wm.save_as_mainfile(filepath=EXP + "/gem_environment.blend", relative_remap=True, compress=True)
print("STAGE12 DONE", json.dumps(st))
