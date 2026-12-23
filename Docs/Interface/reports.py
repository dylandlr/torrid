"""Embed the shared theme in the five standalone reading and evaluation pages.

Run this after regenerating reports. Use --preview DIR to build copies instead
of updating the originals, or --check to check existing pages without writes.
The original markup, scripts, inline data, and style sheets stay intact.
"""

import argparse
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
OUTPUTS = HERE.parent
# Page identifier and the exact insertion point for the decorative seal.
PAGES = {
    "Story Agent/Results.html": ("paired", '<header id="top"><div class="wrap">'),
    "Story Agent 2/Results.html": ("triple", '<header id="scores"><div class="wrap">'),
    "Story Agent 2/Training library.html": ("library", '<header><div class="wrap">'),
    "Story Agent 3/Results.html": ("stories", '<div class="logo">'),
    "Story Agent 3/Blind reading.html": ("ballot", '<div class="wrap bar flex"><div>'),
}
STYLE = re.compile(r'<style id="vey-reports">.*?</style>', re.DOTALL)
SEAL = re.compile(r'<span class="vey-seal" aria-hidden="true">.*?</span>', re.DOTALL)


def replace_once(source, marker, replacement):
    if source.count(marker) != 1:
        raise ValueError(f"Expected exactly one {marker!r} in the source report")
    return source.replace(marker, replacement, 1)


def theme(source, page, anchor, css, mark):
    # Remove only generated payloads. Rebuilding must not stack overrides.
    attribute = f' data-vey-report="{page}"'
    clean = STYLE.sub("", SEAL.sub("", source)).replace(attribute, "", 1)
    themed = replace_once(clean, '<html lang="en">', f'<html lang="en"{attribute}>')
    themed = replace_once(themed, "</style>", f'</style><style id="vey-reports">\n{css}\n</style>')
    return replace_once(themed, anchor, anchor + f'<span class="vey-seal" aria-hidden="true">{mark}</span>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="Build a separate tree of preview pages")
    parser.add_argument("--check", action="store_true", help="Fail if a page would change")
    args = parser.parse_args()
    root = args.preview or OUTPUTS
    css = "\n".join((HERE / name).read_text(encoding="utf-8").strip() for name in ("base.css", "reports.css"))
    mark = (HERE / "mark.svg").read_text(encoding="utf-8").strip()
    mark = replace_once(mark, "<svg ", '<svg class="vey-mark" ')
    generated = {}
    for path, (kind, anchor) in PAGES.items():
        source = (OUTPUTS / path).read_bytes().decode("utf-8")
        html = theme(source, kind, anchor, css, mark)
        if theme(html, kind, anchor, css, mark) != html:
            raise ValueError(f"Second build changed {path}")
        generated[root / path] = html.encode("utf-8")
    changes = {p: data for p, data in generated.items() if not p.exists() or p.read_bytes() != data}
    if args.check and changes:
        raise SystemExit("Theme out of date in " + ", ".join(map(str, changes)))
    for path, data in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(path)
    print(f"Checked {len(generated)} reports, updated {len(changes)}")


if __name__ == "__main__":
    main()
