"""Add KHR_materials_unlit to every material of a GLB (in place, writes a .bak first).

Scan textures already contain the real lighting, so the web viewer should display them unlit.
Usage: python3 04_glb_unlit.py file.glb [more.glb ...]
"""
import json, struct, sys, shutil

def patch(path):
    data = open(path, "rb").read()
    magic, ver, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67, "not a GLB"
    off = 12; chunks = []
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        chunks.append([ctype, data[off + 8: off + 8 + clen]]); off += 8 + clen
    js = json.loads(chunks[0][1].decode("utf-8").rstrip(" \x00"))
    for m in [m for m in js.get("materials", []) if m.get("name", "").startswith("gem_")]:
        m.setdefault("extensions", {})["KHR_materials_unlit"] = {}
        pbr = m.setdefault("pbrMetallicRoughness", {}); pbr["metallicFactor"] = 0.0; pbr["roughnessFactor"] = 1.0
    used = js.setdefault("extensionsUsed", [])
    if "KHR_materials_unlit" not in used: used.append("KHR_materials_unlit")
    raw = json.dumps(js, separators=(",", ":")).encode("utf-8")
    raw += b" " * ((4 - len(raw) % 4) % 4)
    chunks[0][1] = raw
    body = b"".join(struct.pack("<II", len(c[1]), c[0]) + c[1] for c in chunks)
    shutil.copyfile(path, path + ".bak")
    open(path, "wb").write(struct.pack("<III", magic, ver, 12 + len(body)) + body)
    print("patched", path, len(js.get("materials", [])), "materials")

for p in sys.argv[1:]: patch(p)
