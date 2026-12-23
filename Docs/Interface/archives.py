"""Embed the shared theme into both offline archive pages, including rebuilt exports.

Run with --check for a read-only comparison or --preview DIR for a separate copy.
The media, story payload and original browser code remain byte-for-byte intact.
"""
from pathlib import Path
import argparse
import re


HERE = Path(__file__).resolve().parent
OUTPUTS = HERE.parent
ARCHIVES = {"Dishonored Visual Archive.html": "art", "Story Archive.html": "story"}


def find(source, pattern):
    items = re.findall(pattern, source, flags=re.DOTALL)
    if len(items) != 1:
        raise ValueError(f"Expected a single match for {pattern!r}, found {len(items)}")
    return items[0]


def theme(source, page, css, mark):
    # Only the chrome before the data scripts changes. Extract the original links
    # and controls on each pass so the counts and download URLs follow each export.
    body, sep, data = source.partition("<script")
    if not sep:
        raise ValueError("Archive contains no data")
    head = body.split("<style", 1)[0].rstrip()
    title = find(body, r"<h1>.*?</h1>")
    description = find(body, r"<h1>.*?</h1>\s*(<p>.*?</p>)")
    shelves = find(body, r'<(?:nav|div) class="(?:shelfgrid|shelves)" id="shelves"[^>]*></(?:nav|div)>')
    nav = find(body, r'<(?:nav|div) class="tabs"[^>]*>(.*?)</(?:nav|div)>')
    _, controls, tail = body.partition('<div class="controls">')
    if not controls:
        raise ValueError("Archive contains no controls")

    if page == "art":
        # Local documents are a third browse mode. Keep the live count and disabled
        # state on their actual button rather than constructing another control.
        docs = find(body, r'<button id="docsTab".*?</button>')
        nav = nav.replace(docs, "") + docs
        link = find(body, r'<a href="Story Archive.html".*?</a>')
        download = find(body, r'<a href="Catalog.csv".*?</a>')
        shelves = f'<nav aria-label="Select a collection">{shelves}</nav>'
    else:
        link = find(body, r'<a href="Dishonored Visual Archive.html".*?</a>')
        download = find(body, r'<a class="pack".*?</a>')
        tail = tail.replace('<label>Search<input ', '<label><span>Search</span><input ', 1)

    shell = f"""<style id="vey-archives">
{css}
</style></head>
<body class="vey-shell {page}">
<a class="skip" href="#library" onclick="event.preventDefault();document.getElementById('search').focus()">Skip to search</a>
<header><div class="wrap">
<div class="mast">{mark}<div class="identity">{title}{description}</div>
<nav class="tools" aria-label="Archive links">{link}{download}</nav></div>
{shelves}
</div></header>
<main class="wrap" id="library">
<nav class="tabs" aria-label="Library">{nav}</nav>
"""
    return head + "\n" + shell + controls + tail + sep + data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="Write both pages to a preview directory")
    parser.add_argument("--check", action="store_true", help="Report stale output without writing")
    args = parser.parse_args()
    root = args.preview or OUTPUTS
    css = "\n".join((HERE / name).read_text(encoding="utf-8").strip()
                    for name in ("base.css", "archives.css"))
    mark = (HERE / "mark.svg").read_text(encoding="utf-8").strip().replace(
        "<svg ", '<svg class="vey-mark" ', 1)
    changed = {}
    for name, page in ARCHIVES.items():
        source = (OUTPUTS / name).read_bytes().decode("utf-8")
        themed = theme(source, page, css, mark)
        if theme(themed, page, css, mark) != themed:
            raise ValueError(f"Second build changed {name}")
        target = root / name
        if not target.exists() or themed.encode("utf-8") != target.read_bytes():
            changed[target] = themed.encode("utf-8")
    if args.check and changed:
        raise SystemExit("Theme out of date in " + ", ".join(map(str, changed)))
    for target, data in changed.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print(target)
    print(f"Checked {len(ARCHIVES)} archives, updated {len(changed)}")


if __name__ == "__main__":
    main()
