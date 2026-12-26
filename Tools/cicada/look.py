"""Draw meshes from six sides without Blender, for a quick quality check.

python -B Tools/cicada/look.py OUT.jpg mesh.glb [mesh.glb ...]
"""
import io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

KIND = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def load(path):
    raw = open(path, "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]

    def view(i):
        v = doc["bufferViews"][i]
        return blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]], v.get("byteStride")

    def array(i):
        a = doc["accessors"][i]
        data, stride = view(a["bufferView"])
        kind, wide = np.dtype(KIND[a["componentType"]]), WIDE[a["type"]]
        start = a.get("byteOffset", 0)
        if stride and stride != kind.itemsize * wide:
            rows = np.frombuffer(data, np.uint8)[start:]
            rows = np.lib.stride_tricks.as_strided(rows, (a["count"], kind.itemsize * wide), (stride, 1))
            return np.frombuffer(rows.tobytes(), kind).reshape(-1, wide)
        return np.frombuffer(data, kind, a["count"] * wide, start).reshape(-1, wide)

    points, faces, colours, base = [], [], [], 0
    for part in (p for m in doc["meshes"] for p in m["primitives"]):
        p = array(part["attributes"]["POSITION"]).astype(float)
        f = array(part["indices"]).reshape(-1, 3).astype(int)
        shade = np.full((len(f), 3), 170.)
        skin = doc.get("materials", [{}])[part.get("material", 0)].get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if skin and "TEXCOORD_0" in part["attributes"]:
            tex = doc["textures"][skin["index"]]
            source = tex.get("source", tex.get("extensions", {}).get("EXT_texture_webp", {}).get("source"))
            art = np.asarray(Image.open(io.BytesIO(view(doc["images"][source]["bufferView"])[0])).convert("RGB"))
            uv = array(part["attributes"]["TEXCOORD_0"])[f].mean(1) % 1
            shade = art[(uv[:, 1] * (art.shape[0] - 1)).astype(int), (uv[:, 0] * (art.shape[1] - 1)).astype(int)].astype(float)
        points.append(p); faces.append(f + base); colours.append(shade); base += len(p)
    return np.vstack(points), np.vstack(faces), np.vstack(colours)


def draw(p, f, colour, right, up, side=420):
    right, up = np.array(right, float), np.array(up, float)
    toward = np.cross(right, up)
    mid = (p.max(0) + p.min(0)) / 2
    q = (p - mid) @ np.stack([right, up, toward], 1)
    q *= side * .9 / np.ptp(p, 0).max()
    corner = q[f]
    normal = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    area = np.linalg.norm(normal, axis=1) + 1e-12
    light = np.abs(normal @ np.array([.3, .5, .81])) / area
    many = np.clip(np.ceil(area * 2).astype(int), 1, 400)      # enough dots to cover each triangle
    pick = np.repeat(np.arange(len(f)), many)
    r = np.random.default_rng(1).random((len(pick), 2)); r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
    c = corner[pick]
    dots = c[:, 0] + (c[:, 1] - c[:, 0]) * r[:, :1] + (c[:, 2] - c[:, 0]) * r[:, 1:]
    x = np.clip((dots[:, 0] + side / 2).astype(int), 0, side - 1)
    y = np.clip((side / 2 - dots[:, 1]).astype(int), 0, side - 1)
    order = np.argsort(dots[:, 2])      # nearest last, so it wins
    out = np.full((side, side, 3), 225, np.uint8)
    tone = np.clip(colour * (.45 + .9 * light[:, None]), 0, 255)
    out[y[order], x[order]] = tone[pick][order]
    return Image.fromarray(out)


VIEWS = [("+Z", (1, 0, 0), (0, 1, 0)), ("-Z", (-1, 0, 0), (0, 1, 0)), ("+X", (0, 0, -1), (0, 1, 0)),
         ("-X", (0, 0, 1), (0, 1, 0)), ("+Y", (1, 0, 0), (0, 0, -1)), ("-Y", (1, 0, 0), (0, 0, 1))]

if __name__ == "__main__":
    out = Image.new("RGB", (420 * 6, 420 * len(sys.argv[2:])))
    for row, path in enumerate(sys.argv[2:]):
        p, f, colour = load(path)
        print(Path(path).stem, len(f), "faces, size", np.round(np.ptp(p, 0), 3))
        for column, (name, right, up) in enumerate(VIEWS):
            tile = draw(p, f, colour, right, up)
            ImageDraw.Draw(tile).text((8, 8), f"{Path(path).stem} {name}", (0, 0, 0))
            out.paste(tile, (420 * column, 420 * row))
    out.save(sys.argv[1], quality=90)
