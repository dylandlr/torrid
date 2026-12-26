"""Cut the piece views and write the fal mesh jobs for the cicada.

python -B Tools/cicada/pieces.py OUT.json [piece ...]
OUT.json holds inlined pictures, so keep it out of git. Run it with
Tools/armoury/paint.py from the armoury branch, with the shared ledger and cap.
"""
import base64, io, json, sys
from pathlib import Path
from PIL import Image

ROOT = Path("Docs/Cicada/Concepts")
MANY, ONE = "tripo3d/h3.5/multiview-to-3d", "tripo3d/h3.5/image-to-3d"
# name: sheet, cells across, (row, column); four views when the column is None
PIECES = {
    "head": ("stage4/r1_turnaround.jpg", 4, (0, None)),
    "chest": ("stage4/r1_turnaround.jpg", 4, (1, None)),
    "back_plate": ("stage4/r1_turnaround.jpg", 4, (2, None)),
    "belly_ring": ("stage4/r1_turnaround.jpg", 4, (3, None)),
    "eye_cup": ("stage4/r2_singles.jpg", 3, (0, 0)),
    "tank_cage": ("stage4/r2_singles.jpg", 3, (0, 1)),
    "voice_ring": ("stage4/r3_fixed.jpg", 2, (0, 0)),
    "forewing": ("stage4/r2_singles.jpg", 3, (1, 0)),
    "hindwing": ("stage4/r2_singles.jpg", 3, (1, 1)),
    "singing_plate": ("stage4/r2_singles.jpg", 3, (1, 2)),
    "beak": ("stage4/r2_singles.jpg", 3, (2, 0)),
    "front_thigh": ("stage4/r3_fixed.jpg", 2, (0, 1)),
    "belly_flap": ("stage4/r2_singles.jpg", 3, (2, 2)),
    "front_shin": ("stage3/d4_parts.jpg", 4, (2, 1)),
    "thigh": ("stage3/d4_parts.jpg", 4, (2, 2)),
    "shin": ("stage3/d4_parts.jpg", 4, (2, 3)),
}


def cell(sheet, across, row, column):
    art = Image.open(ROOT / sheet).convert("RGB")
    side = art.width / across
    drop = (art.height - side) / 2 if art.width > art.height else 0      # one row on a wide sheet
    edge = 10      # hides the thin seam between cells
    box = (column * side + edge, row * side + edge + drop, (column + 1) * side - edge, (row + 1) * side - edge + drop)
    return art.crop([round(v) for v in box]).resize((1024, 1024), Image.LANCZOS)


def inline(picture):
    out = io.BytesIO()
    picture.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def job(name):
    sheet, across, (row, column) = PIECES[name]
    four = column is None
    views = [cell(sheet, across, row, c) for c in (range(4) if four else [column])]
    look = {"image_urls": [inline(v) for v in views]} if four else {"image_url": inline(views[0])}
    setting = {"texture": True, "pbr": True, "texture_quality": "detailed" if four else "standard",
               "geometry_quality": "detailed" if four else "standard",
               "texture_alignment": "original_image", "face_limit": 300000 if four else 100000}
    return {"name": "cicada_" + name, "model": MANY if four else ONE, "price": .65 if four else .40, "input": {**setting, **look}}, views


if __name__ == "__main__":
    jobs = []
    for name in sys.argv[2:] or PIECES:
        made, views = job(name)
        jobs.append(made)
        print(name, made["price"], len(views), "views")
    json.dump({"model": MANY, "jobs": jobs}, open(sys.argv[1], "w"))
