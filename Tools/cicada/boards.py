"""Put names and measurements on the cicada blueprint pictures.

Sizes come from the design (80 mm across the wings) and Tools/cicada/flap.py.
Run from the project root: python -B Tools/cicada/boards.py
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import flap

HERE = Path("Docs/Cicada/Concepts/stage3")
INK, FAINT = (52, 40, 30), (120, 84, 52)
FONT = "C:/Windows/Fonts/georgia.ttf"


def sheet(name, width=2400, top=130, bottom=0, title=""):
    art = Image.open(HERE / name).convert("RGB")
    art = art.resize((width, round(art.height * width / art.width)), Image.LANCZOS)
    paper = Image.new("RGB", (width, art.height + top + bottom), art.getpixel((6, 6)))
    paper.paste(art, (0, top))
    draw = ImageDraw.Draw(paper)
    draw.text((50, 32), title, INK, ImageFont.truetype(FONT, 58))
    return paper, draw, width / 1700, top


def note(draw, k, top, text, at, to=None, size=30, anchor="mm"):
    """Positions are in the 1700 pixel wide picture."""
    x, y = at[0] * k, at[1] * k + top
    font = ImageFont.truetype(FONT, size)
    if to:
        a, b = to[0] * k, to[1] * k + top
        draw.line((x, y, a, b), FAINT, 3)
        draw.ellipse((a - 7, b - 7, a + 7, b + 7), FAINT)
        box = draw.multiline_textbbox((x, y), text, font, anchor, align="center")
        draw.rounded_rectangle((box[0] - 12, box[1] - 8, box[2] + 12, box[3] + 10), 8, (250, 245, 232), FAINT, 2)
    draw.multiline_text((x, y), text, INK, font, anchor, align="center")


def span(draw, k, top, a, b, text, side=0):
    """A measured line with end ticks; side moves the text off the line."""
    p, q = (a[0] * k, a[1] * k + top), (b[0] * k, b[1] * k + top)
    draw.line((*p, *q), FAINT, 3)
    flat = abs(p[1] - q[1]) < abs(p[0] - q[0])
    for x, y in (p, q):
        draw.line((x, y - 14, x, y + 14) if flat else (x - 14, y, x + 14, y), FAINT, 3)
    x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    font = ImageFont.truetype(FONT, 32)
    draw.text((x, y + 28 + side) if flat else (x + 16, y), text, INK, font, "mm" if flat else "lm")


def views():
    im, d, k, t = sheet("d1_views.jpg", title="Storm cicada: outside")
    span(d, k, t, (36, 800), (836, 800), "80 mm across the wings")
    span(d, k, t, (863, 95), (1280, 95), "40 mm long", -58)
    span(d, k, t, (1318, 145), (1318, 325), "")
    note(d, k, t, "17 mm deep", (1318, 122), size=32)
    span(d, k, t, (1376, 72), (1559, 72), "17.5 mm across the eyes", -58)
    span(d, k, t, (360, 270), (517, 270), "15.5 mm chest", -58)
    note(d, k, t, "From above", (436, 880)); note(d, k, t, "Left side", (1070, 465))
    note(d, k, t, "Front", (1468, 465)); note(d, k, t, "From below", (1210, 925))
    note(d, k, t, "Forewing 32 mm", (690, 270), (690, 390))
    note(d, k, t, "Hindwing 19 mm", (770, 650), (650, 560))
    im.save(HERE / "blueprint_1_outside.jpg", quality=92)


def inside():
    im, d, k, t = sheet("d2_cutaway.jpg", title="Inside: cicada organ, then the steam part that does its job")
    for text, at, to in (
        ("Sucking pump behind the ribbed face:\nleather diaphragm and six rods", (205, 730), (340, 555)),
        ("Eye: iris blades", (120, 330), (300, 440)),
        ("Voice (not in a cicada):\ntwo folds in a horn ring", (560, 930), (450, 625)),
        ("Lengthwise flight muscles:\nthree steam braids, wings DOWN", (330, 90), (720, 395)),
        ("Upright flight muscles:\ntwo steam braids, wings UP", (330, 180), (620, 440)),
        ("Springy back", (640, 160), (660, 240)),
        ("Self-tripping steam valve,\nworked by the back plate", (720, 1050), (745, 635)),
        ("Heart along the back:\nsteam pipe", (900, 130), (960, 348)),
        ("Hollow belly:\nsound chamber", (1090, 60), (975, 420)),
        ("Singing muscles in a V", (1330, 90), (1088, 505)),
        ("Ribbed singing plate", (930, 960), (862, 590)),
        ("Gut and its water filter:\nfeed pipe and coil", (1500, 640), (1155, 535)),
        ("Water tank and steam", (1480, 760), (1330, 610)),
        ("Nerve cord: control rod", (1440, 860), (1130, 680)),
        ("Eardrum and belly flap", (1440, 950), (1090, 770)),
    ):
        note(d, k, t, text, at, to, 28)
    im.save(HERE / "blueprint_2_inside.jpg", quality=92)


def drive():
    r = flap.solve()
    im, d, k, t = sheet("d3_wingdrive.jpg", title="Wing drive: the same two muscle pairs as the insect")
    note(d, k, t, f"Upstroke: upright muscles swell and shorten {r['upright']:.0%}.\nBack plate down, wings {flap.UP}° up.", (338, 890), size=34)
    note(d, k, t, f"Downstroke: upright muscles empty.\nBack plate up {r['travel']:.1f} mm, wings {flap.DOWN}° down.", (850, 890), size=34)
    note(d, k, t, f"Downstroke, side view: lengthwise muscles shorten\n{r['lengthwise']:.0%} and bow the back plate up.", (1390, 890), size=34)
    note(d, k, t, "At each end of the stroke the back plate moves a rod, the rod slides the valve,\n"
         "and steam goes to the other pair. Nothing has to be wound up.", (850, 1010), size=36)
    im.save(HERE / "blueprint_3_wing_drive.jpg", quality=92)


def parts():
    im, d, k, t = sheet("d4_parts.jpg", title="Pieces to generate on fal: 16 meshes make 29 pieces")
    names = ["Head  ×1", "Eye  ×2", "Chest  ×1", "Springy back plate  ×1",
             "Front belly ring  ×1", "Water tank  ×1", "Forewing  ×2", "Hindwing  ×2",
             "Front leg, upper  ×2", "Front leg, lower  ×2", "Middle and back leg, upper  ×4", "Middle and back leg, lower  ×4",
             "Beak and needle  ×1", "Voice box  ×1", "Singing plate  ×2", "Belly flap  ×2"]
    counts = [int(n.rsplit("×", 1)[1]) for n in names]
    assert len(names) == 16, len(names)
    assert sum(counts) == 29, sum(counts)
    for i, name in enumerate(names):
        note(d, k, t, name, (212 + 425 * (i % 4), 398 + 425 * (i // 4)), size=30)
    im.save(HERE / "blueprint_4_pieces.jpg", quality=90)
    return sum(counts)


if __name__ == "__main__":
    views(); inside(); drive(); parts()
