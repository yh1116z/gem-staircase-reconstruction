"""Stage 5: re-open the exports, check them against the source, render before/after screenshots.

Run:  Blender -b --factory-startup --python 05_validate_and_screenshots.py
Writes Documentation/validation.json and Documentation/screenshots/before_after/*.png
"""
import bpy, json, os
import numpy as np
from mathutils import Vector

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
EXP = ROOT + "/Exports"
SHOTS = ROOT + "/Documentation/screenshots/before_after"
os.makedirs(SHOTS, exist_ok=True)
meta = json.load(open(ROOT + "/Working/Primary_Scan/stage3_meta.json"))
DZ = meta["translation_applied_gltf"][1]
out = {}

def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def summarize(objs):
    P = []; tris = 0; imgs = set(); untextured = 0; mats = set()
    for o in objs:
        me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3); M = np.array(o.matrix_world); P.append(v @ M[:3, :3].T + M[:3, 3])
        me.calc_loop_triangles(); tris += len(me.loop_triangles)
        for m in me.materials:
            mats.add(m.name)
            tex = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image] if m and m.use_nodes else []
            if not tex: untextured += 1
            for n in tex: imgs.add((n.image.name, tuple(n.image.size), n.image.has_data))
    P = np.vstack(P)
    g = np.c_[P[:, 0], P[:, 2], -P[:, 1]]   # Blender Z-up -> glTF Y-up
    return {"objects": len(objs), "tris": tris, "materials": len(mats), "untextured_materials": untextured,
            "images": len(imgs), "images_without_pixels": sum(1 for i in imgs if not i[2] or i[1][0] == 0),
            "image_sizes": sorted({str(i[1]) for i in imgs}),
            "bbox_min_gltf": g.min(0).round(3).tolist(), "bbox_max_gltf": g.max(0).round(3).tolist()}

def setup_render(sc):
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x = 1280; sc.render.resolution_y = 800
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0.12, 0.12, 0.13)
    cd = bpy.data.cameras.new("cam"); cd.lens = 24; cd.clip_end = 600; cd.clip_start = 0.05
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    return cam

# Views in the gem-great-hall-demo-v1 frame, Blender axes (Z up)
VIEWS = {
    "01_overview_southeast": ((45, -55, 50), (0, 0, 5)),
    "02_staircase_statues": ((-3, 5, 2.5 + 8.3), (-12, 15, -2.5 + 8.3)),
    "03_lower_band_wall": ((12, -22, 12), (-10, -12, 6)),
    "04_top_landing_west": ((-20, 14, 14), (-38, -2, 8)),
}
def shoot(cam, sc, prefix):
    for name, (loc, tgt) in VIEWS.items():
        cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{SHOTS}/{name}_{prefix}.png"; bpy.ops.render.render(write_still=True)

# ---- BEFORE: original OBJ, moved only by the documented vertical translation so views match
sc = fresh()
bpy.ops.wm.obj_import(filepath=ROOT + "/Original/Youssef_Primary_Scan/obj/09_12_2026.obj")
orig = [o for o in sc.objects if o.type == 'MESH']
for o in orig: o.location.z += DZ
bpy.context.view_layer.update()
out["original_obj_in_gem_frame"] = summarize(orig)
cam = setup_render(sc); shoot(cam, sc, "a_original")

# ---- AFTER: GLB re-import
sc = fresh()
bpy.ops.import_scene.gltf(filepath=EXP + "/gem_hallway_optimized.glb")
glb = [o for o in sc.objects if o.type == 'MESH']
out["glb_reimport"] = summarize(glb)
out["glb_root_extras"] = {k: str(v) for o in sc.objects if o.type == 'EMPTY' for k, v in o.items() if not k.startswith("_")}
cam = setup_render(sc); shoot(cam, sc, "b_optimized_glb")

# ---- USDZ re-import
sc = fresh()
bpy.ops.wm.usd_import(filepath=EXP + "/gem_hallway_realitykit.usdz")
usd = [o for o in sc.objects if o.type == 'MESH']
out["usdz_reimport"] = summarize(usd)
cam = setup_render(sc); shoot(cam, sc, "c_usdz")

# ---- comparisons
o, g, u = out["original_obj_in_gem_frame"], out["glb_reimport"], out["usdz_reimport"]
out["bbox_diff_glb_vs_original_m"] = float(np.abs(np.array(g["bbox_min_gltf"] + g["bbox_max_gltf"]) - np.array(o["bbox_min_gltf"] + o["bbox_max_gltf"])).max())
out["bbox_diff_usdz_vs_glb_m"] = float(np.abs(np.array(u["bbox_min_gltf"] + u["bbox_max_gltf"]) - np.array(g["bbox_min_gltf"] + g["bbox_max_gltf"])).max())
json.dump(out, open(ROOT + "/Documentation/validation.json", "w"), indent=2)
print("STAGE5 DONE", json.dumps(out))
