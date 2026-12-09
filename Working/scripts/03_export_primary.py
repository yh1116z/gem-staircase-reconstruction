"""Stage 3: establish the gem-great-hall-demo-v1 frame, export GLB (+Draco variant) and USDZ, save the .blend.

Run:  Blender -b --factory-startup stage2_baked.blend --python 03_export_primary.py
Frame: glTF/RealityKit convention (X width, Y up, Z depth, metres). The original Polycam axes are kept
(no rotation, no scale). The only transform is a vertical translation so that Y = 0 is the ground-floor
level at the foot of the staircase.
"""
import bpy, json, os, time
import numpy as np

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
WD = ROOT + "/Working/Primary_Scan"
EXP = ROOT + "/Exports"
TEXJ = EXP + "/textures_primary"
os.makedirs(TEXJ, exist_ok=True)
CS_ID = "gem-great-hall-demo-v1"
sc = bpy.context.scene
full = bpy.data.objects["gem_primary_repaired_fullres"]
chunks = sorted(bpy.data.collections["PRIMARY_OPTIMIZED_CHUNKS"].objects, key=lambda o: o.name)

# ---- ground-floor reference level, measured on the repaired full-res mesh (Blender Z = glTF Y)
me = full.data
nz = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", nz); nz = nz.reshape(-1, 3)
cz = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("center", cz); cz = cz.reshape(-1, 3)
ar = np.empty(len(me.polygons), np.float32); me.polygons.foreach_get("area", ar)
gf = (nz[:, 2] > 0.95) & (cz[:, 2] < -7.9) & (cz[:, 2] > -8.8)
order = np.argsort(cz[gf, 2]); cum = np.cumsum(ar[gf][order])
ground_z = float(cz[gf, 2][order][np.searchsorted(cum, cum[-1] / 2)])   # area-weighted median
ground_spread = float(np.percentile(cz[gf, 2], 95) - np.percentile(cz[gf, 2], 5))
DZ = -ground_z
print("ground floor level (Polycam frame, up axis):", ground_z, "spread p5-p95", ground_spread)

from mathutils import Matrix
T = Matrix.Translation((0, 0, DZ))
for o in [full] + chunks:
    o.data.transform(T)

# ---- drop the stale Polycam UV layer: only the baked atlas UVs are valid on the optimized chunks
for o in chunks:
    for uv in [u for u in o.data.uv_layers if u.name != "bake"]:
        o.data.uv_layers.remove(uv)
    o.data.uv_layers["bake"].name = "UVMap"
    o.data.uv_layers.active = o.data.uv_layers["UVMap"]; o.data.uv_layers["UVMap"].active_render = True
    for n in o.data.materials[0].node_tree.nodes:
        if n.type == 'UVMAP': n.uv_map = "UVMap"

# ---- textures -> JPEG q90 (originals of the bake stay as PNG in Working/)
for o in chunks:
    img = o.data.materials[0].node_tree.nodes.active.image
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
    sc.render.image_settings.color_mode = 'RGB'
    path = f"{TEXJ}/{img.name}.jpg"
    img.save_render(path, scene=sc)
    img.filepath = path; img.source = 'FILE'; img.reload()

# ---- hierarchy + metadata
root = bpy.data.objects.new("gem_primary_environment", None); sc.collection.objects.link(root)
root["coordinate_system"] = CS_ID; root["units"] = "meters"; root["up_axis"] = "+Y"
root["source_scan"] = "youssef_primary_polycam_2026-12-09"
for o in chunks:
    o.parent = root; o["coordinate_system"] = CS_ID
full.hide_render = True

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

# ---- GLB (no Draco: maximum compatibility)
select([root] + chunks)
common = dict(export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_texcoords=True,
              export_normals=True, export_materials='EXPORT', export_extras=True, export_cameras=False,
              export_lights=False, export_image_format='AUTO')
bpy.ops.export_scene.gltf(filepath=EXP + "/gem_hallway_optimized.glb", export_draco_mesh_compression_enable=False, **common)
select([root] + chunks)
bpy.ops.export_scene.gltf(filepath=EXP + "/gem_hallway_optimized_draco.glb", export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=6, export_draco_position_quantization=16,
                          export_draco_normal_quantization=10, export_draco_texcoord_quantization=12, **common)

# ---- USDZ for RealityKit
select([root] + chunks)
props = {p.identifier for p in bpy.ops.wm.usd_export.get_rna_type().properties}
kw = dict(filepath=EXP + "/gem_hallway_realitykit.usdz", selected_objects_only=True, export_materials=True,
          export_uvmaps=True, export_normals=True, export_animation=False)
for k, v in dict(generate_preview_surface=True, export_textures=True, overwrite_textures=True, convert_orientation=True,
                 export_global_forward_selection='NEGATIVE_Z', export_global_up_selection='Y',
                 root_prim_path="/gem_primary", export_custom_properties=True, use_instancing=False,
                 export_meshes=True, export_lights=False, export_cameras=False, convert_world_material=False,
                 triangulate_meshes=False, export_mesh_colors=False).items():
    if k in props: kw[k] = v
bpy.ops.wm.usd_export(**kw)

# ---- metadata numbers in the glTF frame (x, y, z) = (X, Z, -Y) of Blender
P = []
for o in chunks:
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); P.append(v.reshape(-1, 3))
P = np.vstack(P); G = np.c_[P[:, 0], P[:, 2], -P[:, 1]]
meta = {"ground_floor_polycam_up": ground_z, "ground_floor_spread_m": ground_spread, "translation_applied_gltf": [0.0, DZ, 0.0],
        "bbox_min": G.min(0).round(4).tolist(), "bbox_max": G.max(0).round(4).tolist(),
        "tris": int(sum(len(o.data.polygons) for o in chunks)), "verts_blender": int(len(P)),
        "chunks": [{"name": o.name, "tris": len(o.data.polygons),
                    "bbox_min": np.c_[[0]].tolist()} for o in chunks]}
for i, o in enumerate(chunks):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    g = np.c_[v[:, 0], v[:, 2], -v[:, 1]]
    meta["chunks"][i]["bbox_min"] = g.min(0).round(3).tolist(); meta["chunks"][i]["bbox_max"] = g.max(0).round(3).tolist()
json.dump(meta, open(WD + "/stage3_meta.json", "w"), indent=2)

# ---- organised .blend: packed baked textures, original textures referenced relatively
full.users_collection[0].name = "REFERENCE_repaired_fullres_original_textures"
for o in chunks:
    o.data.materials[0].node_tree.nodes.active.image.pack()
bpy.ops.wm.save_as_mainfile(filepath=EXP + "/gem_hallway_repaired.blend", relative_remap=True, compress=True)
print("STAGE3 DONE", json.dumps({k: v for k, v in meta.items() if k != "chunks"}))
