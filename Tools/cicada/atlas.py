"""Pack the 16 piece textures and the plain metal colours into one 4096 set.

python -B Tools/cicada/atlas.py   -> Docs/Cicada/Model/T_Cicada_{B,ORM,N}.jpg and atlas.json
"""
import io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

SRC, OUT = Path("Docs/Cicada/Source"), Path("Docs/Cicada/Model")
BIG = 4096
SPOT = {"head": (0, 0, 2048), "chest": (2048, 0, 2048), "back_plate": (0, 2048, 1024), "belly_ring": (1024, 2048, 1024),
        "forewing": (2048, 2048, 1024), "hindwing": (3072, 2048, 1024)}
for i, name in enumerate(("eye_cup", "tank_cage", "voice_ring", "singing_plate", "beak", "front_thigh", "belly_flap", "front_shin", "thigh", "shin")):
    SPOT[name] = (512 * (i % 8), 3072 + 512 * (i // 8), 512)
# base colour as shown (sRGB), roughness, metal
PLAIN = {"Brass": ((172, 140, 88), .34, 1), "Copper": ((203, 142, 107), .30, 1), "Steel": ((172, 174, 178), .28, 1), "Braid": ((148, 148, 151), .42, 1),
         "Silver": ((230, 229, 224), .18, 1), "Fold": ((228, 202, 178), .45, 0), "Leather": ((111, 74, 53), .6, 0), "Mica": ((243, 232, 211), .12, 0)}
for i, name in enumerate(PLAIN):
    SPOT[name] = (1024 + 256 * i, 3584, 256)


def pictures(name):
    raw = open(SRC / f"cicada_{name}.glb", "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
    m = doc["materials"][0]

    def art(slot):
        v = doc["bufferViews"][doc["images"][doc["textures"][slot["index"]]["source"]]["bufferView"]]
        at = v.get("byteOffset", 0)
        return Image.open(io.BytesIO(blob[at:at + v["byteLength"]])).convert("RGB")
    p = m["pbrMetallicRoughness"]
    return art(p["baseColorTexture"]), art(p["metallicRoughnessTexture"]), art(m["normalTexture"])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    base, orm, bump = Image.new("RGB", (BIG, BIG)), Image.new("RGB", (BIG, BIG), (255, 128, 0)), Image.new("RGB", (BIG, BIG), (128, 128, 255))
    for name, (x, y, side) in SPOT.items():
        if name in PLAIN:
            colour, rough, metal = PLAIN[name]
            base.paste(colour, (x, y, x + side, y + side))
            orm.paste((255, round(rough * 255), metal * 255), (x, y, x + side, y + side))
            continue
        for sheet, art in zip((base, orm, bump), pictures(name)):
            art = art.resize((side, side), Image.LANCZOS)
            if sheet is orm:      # the source leaves the first channel unused; Unreal reads it as shadowing
                art = Image.merge("RGB", (Image.new("L", art.size, 255), *art.split()[1:]))
            sheet.paste(art, (x, y))
    base.save(OUT / "T_Cicada_B.jpg", quality=93, subsampling=0)
    orm.save(OUT / "T_Cicada_ORM.jpg", quality=93, subsampling=0)
    bump.save(OUT / "T_Cicada_N.jpg", quality=95, subsampling=0)
    json.dump({"size": BIG, "spot": SPOT}, open(OUT / "atlas.json", "w", newline="\n"), indent=1)
    print({p.name: p.stat().st_size // 1024 for p in OUT.iterdir()})
