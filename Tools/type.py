"""Freeze the reading weight so FreeType engines choose it consistently."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

dir = Path(__file__).resolve().parents[1] / "Content" / "Story"
font = instantiateVariableFont(TTFont(dir / "sourcesans3.ttf"), {"wght": 510})
for item in font["name"].names:
    # Respect the reserved family name of the original source.
    if item.nameID in (1,3,4,6,16,21,25):
        item.string = ("ExchangeSans" if item.nameID==6 else "Exchange Sans").encode(item.getEncoding())
    if item.nameID in (2,17):
        item.string = "Regular".encode(item.getEncoding())
font.save(dir / "ExchangeSans.ttf")

