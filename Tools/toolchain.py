"""Optional local Win64 build tools for Torrid. Run with CPython 3.11+.

python Tools/toolchain.py --check     Offline inspection (default)
python Tools/toolchain.py --install   Download missing tools inside .deps

Installation uses the SDK from NuGet and the MSVC package inventory of an
installed Visual Studio 2026 instance. No machine-wide SDK or VS changes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import stat
import tempfile
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen
from zipfile import ZipFile, BadZipFile


DEPS = Path(__file__).resolve().parents[1] / ".deps"
WIN = DEPS / "AutoSDK/HostWin64/Win64"
SDK = DEPS / "sdk/c"
KIT = WIN / "Windows Kits/10"
VS = WIN / "VS2026"
VC = VS / "14.50.35717"
VERSION = "10.0.26100.0"
NUGET = "10.0.26100.7705"
SDK_HASHES = {
    "microsoft.windows.sdk.cpp": "ff455660bee071a744715a9665666fa29c07681579d3d815959a9eec5a556424",
    "microsoft.windows.sdk.cpp.x64": "ad6ce90ff94010699d29548b3c2b1e52c89eb81143e2199155d9a5c38001b52b",
}
PACKAGES = [
    f"Microsoft.VC.14.50.18.0.{part}.base" for part in (
        "Tools.HostX64.TargetX64", "Tools.HostX64.TargetX64.Res", "CRT.Headers",
        "CRT.x64.Desktop", "CRT.x64.Store", "ATL.Headers", "ATL.X64",
    )
]
SDK_FILES = [
    f"Include/{VERSION}/um/Windows.h", f"Include/{VERSION}/shared/windef.h",
    f"Include/{VERSION}/ucrt/corecrt.h", f"Lib/{VERSION}/um/x64/kernel32.lib",
    f"Lib/{VERSION}/ucrt/x64/ucrt.lib", f"UnionMetadata/{VERSION}/Windows.winmd",
    f"References/{VERSION}/Windows.Foundation.FoundationContract.winmd",
    f"bin/{VERSION}/x64/rc.exe", f"bin/{VERSION}/x64/rcdll.dll",
    f"bin/{VERSION}/x64/mt.exe", f"bin/{VERSION}/x86/rc.exe",
]
VS_FILES = [f"{VC.name}/{name}" for name in (
    "bin/Hostx64/x64/cl.exe", "bin/Hostx64/x64/c1xx.dll", "bin/Hostx64/x64/c2.dll",
    "bin/Hostx64/x64/1033/clui.dll", "bin/Hostx64/x64/link.exe", "bin/Hostx64/x64/lib.exe",
    "include/vector", "include/vcruntime.h", "lib/x64/msvcprt.lib", "lib/x64/vcruntime.lib",
    "lib/x64/store/msvcprt.lib", "atlmfc/include/atlbase.h", "atlmfc/lib/x64/atls.lib",
)]


def catalog_packages(catalog):
    """Use one matching inventory, including neutral and English payloads."""
    root = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Microsoft/VisualStudio/Packages/_Instances"
    paths = [catalog] if catalog else sorted(root.glob("*/catalog.json"),
                                            key=lambda p: p.stat().st_mtime, reverse=True)
    for path in paths:
        data = json.loads(path.read_bytes())
        entries = {p["id"]: p for p in data["packages"]
                   if p["id"] in PACKAGES and p.get("language") in (None, "en-US")
                   and p["type"] == "Vsix" and p.get("payloads")}
        if len(entries) == len(PACKAGES):
            print("Using Visual Studio inventory", path)
            return [payload for key in PACKAGES for payload in entries[key]["payloads"]]
    raise ValueError("No installed Visual Studio catalog provides all seven MSVC 14.50 packages. "
                     "Specify the VS 2026 catalog.json with --catalog.")


def archive(work, name, url, expected, size=None):
    remote = urlsplit(url)
    if remote.scheme != "https" or remote.hostname not in (
            "api.nuget.org", "download.visualstudio.microsoft.com"):
        raise ValueError(f"Unexpected Microsoft archive source for {name}")
    cached = DEPS / name
    path = cached if cached.is_file() else work / name
    if not path.exists():
        print("Downloading", name, flush=True)
        with urlopen(url, timeout=120) as response, path.open("xb") as target:
            shutil.copyfileobj(response, target)
    with path.open("rb") as src:
        digest = hashlib.file_digest(src, "sha256").hexdigest()
    if digest != expected.lower() or (size is not None and path.stat().st_size != size):
        raise ValueError(f"Archive verification failed for {path}")
    return path


def extract(path, folder, prefix, allowed=()):
    """Extract a subset into a new staging tree. VSIX uses escaped filenames."""
    count = 0
    with ZipFile(path) as z:
        for item in z.infolist():
            name = unquote(item.filename).replace("\\", "/")
            if item.is_dir() or not name.lower().startswith(prefix.lower()):
                continue
            tail = name[len(prefix):]
            if allowed and not tail.startswith(allowed):
                continue
            rel = PureWindowsPath(tail)
            if rel.anchor or not rel.parts or ".." in rel.parts or ":" in tail or rel.is_reserved():
                raise ValueError(f"Unsafe archive member {name}")
            target = folder / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            count += 1
    if not count:
        raise ValueError(f"{path.name} contains no selected files under {prefix}")
    return count


def unpack_sdk(work, folder):
    total = 0
    for name, digest in SDK_HASHES.items():
        url = f"https://api.nuget.org/v3-flatcontainer/{name}/{NUGET}/{name}.{NUGET}.nupkg"
        path = archive(work, name + ".zip", url, digest)
        if name.endswith(".x64"):
            total += extract(path, folder / "Lib" / VERSION, "c/", ("um/x64/", "ucrt/x64/"))
        else:
            total += extract(path, folder, "c/", ("Include/", "References/", "UnionMetadata/",
                                                  f"bin/{VERSION}/x64/", f"bin/{VERSION}/x86/"))
    if total != 5563:
        raise ValueError(f"Unexpected SDK file count {total}")


def unpack_vs(work, folder, catalog):
    for item in catalog_packages(catalog):
        name = PureWindowsPath(item["fileName"]).name
        if not name.lower().endswith(".vsix") or ":" in name:
            raise ValueError(f"Unexpected VSIX filename {name}")
        path = archive(work, name, item["url"], item["sha256"], item["size"])
        extract(path, folder, "Contents/VC/Tools/MSVC/")


def missing(folder, files):
    return [f for f in files if not (folder/f).is_file() or not (folder/f).stat().st_size]


def linked():
    return (os.path.lexists(KIT) and KIT.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
            and KIT.resolve() == SDK.resolve())


def check():
    ok = True
    for path, files in ((SDK, SDK_FILES), (VS, VS_FILES)):
        absent = missing(path, files)
        print(path, "missing " + ", ".join(absent) if absent else "OK")
        ok &= not absent
    junction = linked()
    print(KIT, "OK" if junction else f"expected junction to {SDK}")
    return ok and junction


def install(catalog):
    import _winapi  # CPython's native directory junction operation
    for path in (SDK, VS, KIT.parent):
        if path.resolve() != path:
            raise ValueError(f"Refusing to install through a redirected folder {path}")
    if os.path.lexists(KIT) and not linked():
        raise ValueError(f"Existing path at {KIT} is not the expected SDK junction")
    for dest, files in ((VS, VS_FILES), (SDK, SDK_FILES)):
        if os.path.lexists(dest) and missing(dest, files):
            raise ValueError(f"Incomplete tree at {dest}. Preserve or move it before installing.")
    DEPS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEPS) as temp:
        work = Path(temp)
        for dest, files in ((VS, VS_FILES), (SDK, SDK_FILES)):
            if dest.exists():
                continue
            folder = work / dest.name
            if dest == VS:
                unpack_vs(work, folder, catalog)
            else:
                unpack_sdk(work, folder)
            absent = missing(folder, files)
            if absent:
                raise ValueError(f"Missing staged files {absent}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            folder.rename(dest)
    if not os.path.lexists(KIT):
        KIT.parent.mkdir(parents=True, exist_ok=True)
        _winapi.CreateJunction(str(SDK), str(KIT))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check the local tools without writing or downloading")
    mode.add_argument("--install", action="store_true",
                      help="Download and extract into .deps under your Visual Studio and SDK licenses "
                           "(https://aka.ms/WinSDKLicenseURL)")
    parser.add_argument("--catalog", type=Path, help="Path to an installed Visual Studio catalog.json")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Win64 tools require Windows")
    try:
        if args.install:
            install(args.catalog)
        return 0 if check() else 1
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        parser.exit(1, f"Toolchain setup failed. {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
