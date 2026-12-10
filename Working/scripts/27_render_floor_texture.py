"""Render the real scanned floor top-down (flat, unlit texture) over well-scanned flat areas -> texture source."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gem_polish_model as G
import numpy as np
OUT = "/Users/youssefashraf/Documents/3D/GEM_Reconstruction/Working/Polish/texsrc"
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'
sc.view_settings.view_transform = 'Standard'
for o in bpy.data.objects: o.hide_render = not (o.type == 'MESH' and o.name.endswith("_floor"))
cam_d = bpy.data.cameras.new("c"); cam_d.type = 'ORTHO'; cam_d.ortho_scale = 4.8
cam = bpy.data.objects.new("c", cam_d); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x = sc.render.resolution_y = 2048; sc.render.film_transparent = False
spots = {"landing_shared": (33.0, 8.0), "landing_shared2": (38.0, 12.0), "ground_hall": (-30.0, 12.0), "top_landing": (72.0, 30.0), "lower_flight": (14.0, -12.0)}
for k, (u, v) in spots.items():
    xy = G.uv_to_xy(u, v); z = float(G.floor_zD(u, v)) + 20
    cam.location = (float(xy[0]), float(xy[1]), z); cam.rotation_euler = (0, 0, math.radians(G.CLIMB_YAW_DEG + 90))
    sc.render.filepath = f"{OUT}/floor_{k}.png"; bpy.ops.render.render(write_still=True); print("rendered", k)
