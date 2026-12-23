"""Regenerate Torrid's Studio and guide chrome from Docs/Interface.

From the project root, run studio.py --preview <new-directory> to review
changes after publishing a guide, then --apply <same-directory> to back up
and apply those exact edits. Without options, only print a dry run.
"""
import argparse
import base64
import difflib
import hashlib
import json
from pathlib import Path
import re
import tempfile


STUDIO = """AAA Canopy Carillon compare Folio Guild index Inlay listen Markets Mercer Moth
Nacre Oriel Rill Skyline Spindle Streets Tessera Towers Valve Velum Wells""".split()
GUIDES = """AshStairs Atlas Automata Cast Copper Districts Exchange FieldGuide FitCast Foundry
GreaterVey Islands Reeds Sirocco StormFlight SurfaceReview Vey Workshop""".split()
ASSETS = Path("Docs/Interface")
OPEN = "<!-- vey-studio -->"
CLOSE = "<!-- /vey-studio -->"


def theme(raw, page, payload):
    # Work on unnormalised UTF-8 so scripts, BOMs, CRLF and embedded images survive.
    text = raw.decode("utf-8")
    attr = f' data-vey-page="{page}"'
    newline = "\r\n" if "\r\n" in text else "\n"
    if OPEN in text:
        if text.count(OPEN) != 1 or text.count(CLOSE) != 1 or text.count(attr) != 1:
            raise ValueError(f"Unexpected Vey markers in {page}")
        prefix, generated = text.split(newline + OPEN)
        text = prefix.replace(attr, "", 1) + generated.split(CLOSE)[1]
    if text.count("<html ") != 1 or text.count("</style>") != 1 or " data-vey-page=" in text:
        raise ValueError(f"Changed HTML structure in {page}")
    insertion = newline + OPEN + newline + payload.replace("\n", newline) + newline + CLOSE
    result = text.replace("<html ", "<html" + attr + " ", 1).replace("</style>", "</style>" + insertion, 1)
    if result.replace(insertion, "", 1).replace(attr, "", 1) != text:
        raise ValueError(f"Unrelated change in {page}")
    return result.encode("utf-8")


def build(root):
    source = root / ASSETS
    base = (source / "base.css").read_bytes()
    mark = (source / "mark.svg").read_bytes()
    css = Path(__file__).with_name("studio.css").read_bytes()
    files = {ASSETS / "studio.css": css, ASSETS / "base.css": base, ASSETS / "mark.svg": mark}
    # Studio stays linked. Guide bundles are copied to unrelated folders by
    # release.py, ash_release.py, cast_bundle.py and other packagers.
    links = '\n'.join(f'<link rel="stylesheet" href="../../Docs/Interface/{name}.css">' for name in ("base", "studio"))
    svg = "data:image/svg+xml;base64," + base64.b64encode(mark).decode("ascii")
    inline = (base + css).decode("utf-8").replace("\r\n", "\n").replace('url("mark.svg")', f'url("{svg}")')
    for folder, names, style in (("Previews/Studio", STUDIO, links), ("Docs", GUIDES, f"<style>\n{inline}</style>")):
        for name in names:
            path = Path(folder) / (name + ".html")
            raw = (root / path).read_bytes()
            files[path] = theme(raw, name, style)
            if theme(files[path], name, style) != files[path]:
                raise ValueError(f"Non-idempotent build of {path}")
    return files


def digest(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    Path(tmp.name).replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", type=Path)
    mode.add_argument("--apply", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.project.resolve()
    targets = build(root)
    before, changes, snapshot = {}, [], {}
    for path, new in targets.items():
        dest = root / path
        if dest.resolve() != dest:
            raise ValueError(f"Refusing redirected path {dest}")
        old = before[path] = dest.read_bytes() if dest.exists() else None
        snapshot[path.as_posix()] = [digest(old), digest(new)]
        if old != new:
            changes.append(path)
    print(f"{len(STUDIO)} Studio pages, {len(GUIDES)} guides, {len(changes)} changes")
    if not changes:
        return
    if args.check:
        raise SystemExit("Out of date: " + ", ".join(map(str, changes)))
    if args.preview:
        preview = args.preview.resolve()
        preview.mkdir(parents=True, exist_ok=False)
        for path, new in targets.items():
            write(preview / path, new)
        with (preview / "review.diff").open("w", encoding="utf-8", newline="") as patch:
            for path in changes:
                old = (before[path] or b"").decode("utf-8").splitlines(keepends=True)
                new = targets[path].decode("utf-8").splitlines(keepends=True)
                patch.writelines(difflib.unified_diff(old, new, "a/"+path.as_posix(), "b/"+path.as_posix(), n=0))
        (preview / "snapshot.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        print(f"Preview and unified diff: {preview}")
    elif args.apply:
        preview = args.apply.resolve()
        if snapshot != json.loads((preview / "snapshot.json").read_text(encoding="utf-8")):
            raise SystemExit("Source or theme changed since review. Create a new preview.")
        if any((preview / path).read_bytes() != new for path, new in targets.items()):
            raise SystemExit("Preview modified. Create a new preview.")
        backup = preview / "originals"
        backup.mkdir()
        for path in changes:
            if before[path] is not None:
                write(backup / path, before[path])
        for path in changes:
            dest = root / path
            if (dest.read_bytes() if dest.exists() else None) != before[path]:
                raise SystemExit(f"Stopped before concurrent edit to {dest}. Backups at {backup}")
            write(dest, targets[path])
        print(f"Applied {len(changes)} changes. Backups: {backup}")
    else:
        for path in changes:
            print(path)


if __name__ == "__main__":
    main()
