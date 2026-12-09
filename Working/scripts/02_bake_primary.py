"""Stage 2: transfer the ORIGINAL scan textures onto the optimized chunks (no new imagery).

Each chunk gets one 2048x2048 atlas. Colour is sampled from the repaired full-resolution mesh
(original UVs + original Polycam JPEGs) by short-range ray casting (selected-to-active, EMIT pass,
so no lighting is added or removed).
Run:  Blender -b --factory-startup stage1_prepared.blend --python 02_bake_primary.py
"""
import bpy, json, time, os
import numpy as np

ROOT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction"
WD = os.environ.get("GEM_OUT_DIR", ROOT + "/Working/Primary_Scan")
PREFIX = os.environ.get("GEM_PREFIX", "gem_primary")
TEX_DIR = WD + "/baked_textures"
SIZE = 2048
os.makedirs(TEX_DIR, exist_ok=True)
t0 = time.time()
sc = bpy.context.scene

full = bpy.data.objects[PREFIX + "_repaired_fullres"]
# bake-source materials: original texture -> Emission (exact texture colour)
for i, m in enumerate(list(full.data.materials)):
    c = m.copy(); c.name = "BAKESRC_" + m.name
    nt = c.node_tree
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    full.data.materials[i] = c

chunks = sorted([o for o in bpy.data.collections[PREFIX.upper() + "_OPTIMIZED_CHUNKS"].objects], key=lambda o: o.name)
for o in chunks:
    n = o.name.replace(PREFIX + "_", "")
    img = bpy.data.images.new(f"{PREFIX}_{n}_albedo", SIZE, SIZE, alpha=False)
    mat = bpy.data.materials.new(f"{PREFIX}_{n}"); mat.use_nodes = True; nt = mat.node_tree
    bsdf = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "bake"
    nt.links.new(uvn.outputs[0], tex.inputs[0]); nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.nodes.active = tex
    o.data.materials.clear(); o.data.materials.append(mat)

# one bake call for all chunks: join COPIES into a temporary target (materials keep their own images)
tmp_objs = []
for o in chunks:
    c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c); tmp_objs.append(c)
bpy.ops.object.select_all(action='DESELECT')
for c in tmp_objs: c.select_set(True)
bpy.context.view_layer.objects.active = tmp_objs[0]
bpy.ops.object.join()
target = bpy.context.view_layer.objects.active; target.name = "BAKE_TARGET_TMP"

sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = (d.type == 'METAL')
sc.cycles.device = 'GPU'; sc.cycles.samples = 4; sc.cycles.use_denoising = False
print("devices", [d.name for d in prefs.devices if d.use])

bpy.ops.object.select_all(action='DESELECT')
full.select_set(True); target.select_set(True); bpy.context.view_layer.objects.active = target
tb = time.time()
bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=0.03, max_ray_distance=0.12,
                    margin=8, margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES')
bake_s = time.time() - tb

report = {"bake_seconds": round(bake_s, 1), "images": []}
for o in chunks:
    img = o.data.materials[0].node_tree.nodes.active.image
    px = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)[:, :3]
    black = float(np.mean(np.all(px < 1e-4, 1)))
    path = f"{TEX_DIR}/{img.name}.png"
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    img.filepath = path; img.source = 'FILE'
    report["images"].append({"image": img.name, "share_pure_black_px": round(black, 4)})

bpy.data.objects.remove(target)
# restore full-res materials to the originals (bake-source copies were only for baking)
for i, m in enumerate(list(full.data.materials)):
    orig = bpy.data.materials.get(m.name.replace("BAKESRC_", ""))
    if orig: full.data.materials[i] = orig
for m in list(bpy.data.materials):
    if m.name.startswith("BAKESRC_"): bpy.data.materials.remove(m)

report["seconds"] = round(time.time() - t0, 1)
json.dump(report, open(WD + "/stage2_bake_report.json", "w"), indent=2)
bpy.ops.wm.save_as_mainfile(filepath=WD + "/stage2_baked.blend")
print("STAGE2 DONE", json.dumps(report))
