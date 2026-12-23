"""Embed Vey in the offline gallery and the template used by gallery.py.

Run from the project root. Use --preview DIR to save review copies and
--apply DIR to install that review with backups in DIR/originals.
"""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import tempfile


FILES = ("gallery.template.html", "Sages-Visual-Archive.html")
OPEN = b'<style id="vey-rain">'
CLOSE = b'</style>'


def embed(raw, css):
    # Restrict the edit to the head. The body includes a large JSON data set
    # of artwork, animation and sound. Its encoding and whitespace are significant.
    stop = raw.index(b"</head>")
    head = raw[:stop]
    nl = b"\r\n" if b"\r\n" in head else b"\n"
    if OPEN in head:
        start = head.index(OPEN)
        end = head.index(CLOSE, start) + len(CLOSE)
        if head[end:] != nl:
            raise ValueError("Unexpected content following the Vey block")
        head = head[:start]
    if OPEN in head or head.count(CLOSE) != 1 or b"Sages of the Abyss" not in head:
        raise ValueError("Unexpected gallery structure")
    block = nl.join((OPEN, css.replace(b"\n", nl), CLOSE, b""))
    return head + block + raw[stop:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", type=Path)
    mode.add_argument("--apply", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.project.resolve() / "Docs"
    book = root / "Rainbook"
    theme = root / "Interface"
    svg = b"data:image/svg+xml;base64," + base64.b64encode((theme / "mark.svg").read_bytes())
    css = (theme / "base.css").read_bytes() + b"\n" + Path(__file__).with_name("rain.css").read_bytes()
    if css.count(b'url("mark.svg")') != 1 or CLOSE in css:
        raise ValueError("Unexpected Vey stylesheet")
    css = css.replace(b"\r\n", b"\n").replace(b'url("mark.svg")', b'url("' + svg + b'")')
    before, after, manifest = {}, {}, {}
    for name in FILES:
        path = book / name
        if path.resolve() != path:
            raise SystemExit(f"Redirected gallery file {path}")
        raw = before[name] = path.read_bytes()
        result = after[name] = embed(raw, css)
        if not result.endswith(raw[raw.index(b"</head>"):]) or result != embed(result, css):
            raise ValueError(f"Payload or repeat-build mismatch in {name}")
        manifest[name] = [sha256(data).hexdigest() for data in (raw, result)]
    changes = [name for name in FILES if before[name] != after[name]]
    print("Changed pages:", ", ".join(changes) or "none")
    if args.check and changes:
        raise SystemExit(1)
    if args.preview and changes:
        args.preview.mkdir(parents=True, exist_ok=False)
        for name in FILES:
            (args.preview / name).write_bytes(after[name])
        (args.preview / "snapshot.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    if args.apply and changes:
        if manifest != json.loads((args.apply / "snapshot.json").read_text(encoding="utf8")):
            raise SystemExit("Gallery or theme changed. Make a fresh preview.")
        if any((args.apply / name).read_bytes() != after[name] for name in FILES):
            raise SystemExit("Review copies changed. Make a fresh preview.")
        backup = args.apply / "originals"
        backup.mkdir()
        for name in changes:
            (backup / name).write_bytes(before[name])
        for name in changes:
            path = book / name
            with tempfile.NamedTemporaryFile(dir=book, delete=False) as tmp:
                tmp.write(after[name])
            if path.read_bytes() != before[name]:
                Path(tmp.name).unlink()
                raise SystemExit(f"Concurrent change to {name}. Backups in {backup}")
            Path(tmp.name).replace(path)
        print("Backups:", backup)


if __name__ == "__main__":
    main()
