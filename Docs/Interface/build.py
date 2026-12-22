"""Refresh Vey in the Torrid checkout and optionally an existing offline archive.

    python Docs/Interface/build.py
    python Docs/Interface/build.py --export "path/to/outputs" --check

The export directory must contain the original archives and Story Agent reports.
Checks regenerate in memory and return a nonzero status for stale or missing files.
"""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys

# A check should leave even a clean checkout unchanged.
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT / "Docs" / "Campaign"
BOOK = CAMPAIGN / "Read Torrid.html"
GUIDE = HERE / "Interface guide.html"
HEADER = ROOT / "Source" / "Torrid" / "VeyPalette.h"

# Only named interface sources and published documents may leave the checkout.
INTERFACE = (
    "base.css", "mark.svg", "symbols.svg", "build.py", "palette.py", "guide.py",
    "journal.py", "journal.template", "journal.css", "journal.js",
    "studio.py", "studio.css", "rain.py", "rain.css", "archives.py", "archives.css", "reports.py",
    "reports.css", "desktop.py", "screens.json",
)
OPTIONAL = ("Harbour.png", "Case.png", "Art notes.md", "README.md")


class JournalOutput:
    """Supply journal.build with the old plate fallback and a memory-only writer."""

    def __init__(self):
        self.data = None

    def __str__(self):
        return str(BOOK)

    def read_text(self, encoding):
        return BOOK.read_text(encoding=encoding)

    def write_text(self, text, encoding):
        self.data = text.replace("\n", os.linesep).encode(encoding)
        return len(text)


def render():
    import guide
    import journal
    import palette

    header = palette.render((HERE / "base.css").read_text(encoding="utf-8"))
    book = JournalOutput()
    journal.build((CAMPAIGN / "Torrid.md").read_text(encoding="utf-8-sig"), book)
    if not book.data:
        raise ValueError("The journal renderer produced no pages.")
    # The desktop document editor also works in a standalone archive without CSS on disk.
    import re
    tokens=dict(re.findall(r'--vey-([a-z]+):(#[a-fA-F0-9]{6});',(HERE / "base.css").read_text(encoding="utf-8")))
    desktop=HERE / "desktop.py"
    text=desktop.read_bytes().decode("utf-8")
    defs=(("NAVY, ENAMEL, WELL, EDGE",("night","panel","deep",None)),
          ("BRASS, IVORY, PATINA, MIST",("brass","bone","active","mute")),
          ("PAPER, INK, OXBLOOD, TEAL",("paper","ink","red",None)))
    for names,keys in defs:
        pattern="^"+names+r" = ([^\r\n]+)"
        old=re.search(pattern,text,re.M)[1].split(", ")
        colors=[('"'+tokens[key].upper()+'"') if key else old[i] for i,key in enumerate(keys)]
        text=re.sub(pattern,names+" = "+", ".join(colors),text,flags=re.M)
    compile(text,"desktop.py","exec")
    return {
        desktop: text.encode("utf-8"),
        HEADER: header.replace("\n", os.linesep).encode("utf-8"),
        GUIDE: guide.build().encode("utf-8"),
        BOOK: book.data,
    }


def safe_path(path):
    if path.resolve() != path:
        raise ValueError(f"Refusing redirected path {path}")
    return path


def export_files(out, generated):
    kit = out / "Torrid UI"
    reader = out / "Torrid"
    desk = out / "Story Agent 3"
    files = {
        kit / GUIDE.name: generated[GUIDE],
        reader / BOOK.name: generated[BOOK],
        desk / "Worlds" / "Torrid.json": safe_path(CAMPAIGN / "Torrid.json").read_bytes(),
        desk / "desk.py": generated[HERE / "desktop.py"],
    }
    for name in INTERFACE + OPTIONAL:
        source = safe_path(HERE / name)
        if name in INTERFACE or source.exists():
            files[kit / name] = generated[source] if source in generated else source.read_bytes()
    for name in ("Torrid.md", "What changed.md", "Things they kept.md"):
        files[reader / name] = safe_path(CAMPAIGN / name).read_bytes()
    return files


def sync(files, check):
    import studio

    changes = []
    for path, data in files.items():
        if not safe_path(path).exists() or path.read_bytes() != data:
            changes.append(path)
    for path in changes:
        if check:
            print("Out of date:", path)
        else:
            studio.write(path, files[path])
            print("Updated:", path)
    print(f"Checked {len(files)} files, {len(changes)} differences")
    return not changes or not check


def run(script, *args):
    subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)],
                   cwd=ROOT, check=True)


def update_studio(check,adapter):
    script = HERE / adapter
    if check:
        run(script, "--project", ROOT, "--check")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    preview = safe_path(ROOT / "Saved" / "Interface" / (adapter + "-" + stamp))
    if preview.exists():
        raise FileExistsError(preview)
    # studio.py creates a preview only when one or more pages would change.
    run(script, "--project", ROOT, "--preview", preview)
    if (preview / "snapshot.json").is_file():
        run(script, "--project", ROOT, "--apply", preview)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--export", type=Path, metavar="OUTPUTS_DIR",
                        help="Update an existing offline archive and its Story Agent pages")
    parser.add_argument("--check", action="store_true", help="Compare without writing any files")
    args = parser.parse_args()
    if HERE != ROOT / "Docs" / "Interface" or not HEADER.parent.is_dir():
        parser.error("Run the build.py in the game checkout under Docs/Interface.")
    out = args.export.resolve() if args.export else None
    if out:
        import archives
        import reports

        for name in (*reports.PAGES, *archives.ARCHIVES):
            if not safe_path(out / name).is_file():
                parser.error(f"Missing original page in --export directory: {name}")
    generated = render()
    exported = export_files(out, generated) if out else {}
    ok = sync(generated, args.check)
    for adapter in ("studio.py", "rain.py"):
        update_studio(args.check, adapter)
    if out:
        # Never run stale local copies of these scripts when checking an export.
        if not sync(exported, args.check):
            return 1
        for script in ("reports.py", "archives.py"):
            run(out / "Torrid UI" / script, *(["--check"] if args.check else []))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
