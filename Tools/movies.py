"""Prepare silent game reels from Art/Film/*.mp4.

Run "python Tools/movies.py" for all clips or give base names for a subset.
The REL1 layout is shared with Source/Torrid/TideCinema.cpp. All integers are
little-endian uint32. A 20-byte header precedes independent JPEG frames and
a trailing table of N+1 absolute byte offsets for direct reads and looping.
"""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Art" / "Film"
OUTPUT = ROOT / "Content" / "Film"
HEADER = struct.Struct("<4sIIII")
FORMAT = (b"REL1", 1920, 1080, 24)
MAX_FRAMES = 24 * 180
MAX_FRAME_BYTES = 8 * 1024 * 1024
MAX_LIBRARY_BYTES = 1_200_000_000


def executable():
    bundled = ROOT / ".deps" / "imageio_ffmpeg" / "binaries"
    binary = next(bundled.glob("ffmpeg*.exe"), None)
    if binary:
        return binary
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def arguments(source, quality):
    # Account for pixel aspect ratio before fitting the master into 16:9.
    filters = (
        "fps=24,scale=w='2*trunc(min(1920,1080*dar)/2)':"
        "h='2*trunc(min(1080,1920/dar)/2)':flags=lanczos:"
        "out_range=full:out_color_matrix=bt601,setsar=1,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,format=yuvj420p"
    )
    # The generated memory shot has a faux film gate. Use the central
    # 2880 x 1620 of its 4K master to keep the scene inside the gate.
    if source.stem=='Freeze' and source.parent==SOURCE:
        filters="crop=iw*0.73:ih*0.73,"+filters
    return [str(executable()), "-hide_banner", "-loglevel", "error", "-nostdin",
            "-xerror", "-i", str(source), "-map", "0:v:0", "-map_metadata", "-1",
            "-an", "-sn", "-dn", "-vf", filters, "-c:v", "mjpeg", "-threads", "4",
            "-q:v", str(quality), "-f", "image2pipe", "pipe:1"]


def frames(pipe):
    """Split FFmpeg's metadata-free MJPEG stream without buffering an entire film."""
    data = bytearray()
    while chunk := pipe.read(256 * 1024):
        pos = max(len(data) - 1, 0)
        data.extend(chunk)
        while (marker := data.find(b"\xff\xd9", pos)) >= 0:
            end = marker + 2
            if not data.startswith(b"\xff\xd8") or end > MAX_FRAME_BYTES:
                raise ValueError("Invalid or oversized FFmpeg JPEG")
            yield data[:end]
            del data[:end]
            pos = 0
        if len(data) > MAX_FRAME_BYTES:
            raise ValueError("Incomplete or oversized JPEG")
    if data:
        raise ValueError("Truncated JPEG at end of stream")


def pack(pipe, out, budget):
    out.write(HEADER.pack(*FORMAT, 0))
    offsets = [out.tell()]
    for frame in frames(pipe):
        if len(offsets) > MAX_FRAMES:
            raise ValueError("Clip exceeds three minutes")
        if out.tell() + len(frame) + 4 * (len(offsets) + 1) > budget:
            raise ValueError("Film library would exceed 1.2 GB. Increase --quality to compress more.")
        out.write(frame)
        offsets.append(out.tell())
    count = len(offsets) - 1
    if not count:
        raise ValueError("No video frames decoded")
    out.write(struct.pack(f"<{len(offsets)}I", *offsets))
    out.seek(0)
    out.write(HEADER.pack(*FORMAT, count))
    return count


def frame_count(file):
    """Check the cached header and complete seek table before accepting an output."""
    header = file.read(HEADER.size)
    if len(header) != HEADER.size:
        return 0
    fields = HEADER.unpack(header)
    count = fields[-1]
    if fields[:-1] != FORMAT or not 0 < count <= MAX_FRAMES:
        return 0
    size = file.seek(0, 2)
    index = size - 4 * (count + 1)
    if index < HEADER.size or size > MAX_LIBRARY_BYTES:
        return 0
    file.seek(index)
    offsets = struct.unpack(f"<{count + 1}I", file.read())
    if offsets[0] != HEADER.size or offsets[-1] != index:
        return 0
    return count if all(4 <= b - a <= MAX_FRAME_BYTES for a, b in zip(offsets, offsets[1:])) else 0


def convert(source, dest, budget, quality):
    # Publish only a complete, checked reel. Failure leaves the previous cut intact.
    target = tempfile.NamedTemporaryFile(dir=dest.parent, suffix=".partial", delete=False)
    temp = Path(target.name)
    try:
        with target as out:
            with subprocess.Popen(arguments(source, quality), stdout=subprocess.PIPE) as proc:
                try:
                    count = pack(proc.stdout, out, budget)
                except BaseException:
                    proc.terminate()
                    raise
                finally:
                    proc.stdout.close()
                if proc.wait():
                    raise ValueError(f"FFmpeg failed for {source.name}")
            out.seek(0)
            if count != frame_count(out):
                raise ValueError("Invalid output index")
        temp.replace(dest)
        return count
    finally:
        temp.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("names", nargs="*", help="Clip base names, with or without .mp4")
    cli.add_argument("--force", action="store_true", help="Re-encode even when cached")
    cli.add_argument("--quality", type=int, choices=range(2, 16), default=4,
                     help="JPEG quantizer, lower values preserve more detail (default 3)")
    args = cli.parse_args()
    if any(Path(n).name != n or n in ("", ".", "..") for n in args.names):
        cli.error("Use clip names from Art/Film without directory components")
    sources = sorted(set(SOURCE / (n if n.lower().endswith(".mp4") else n + ".mp4")
                         for n in args.names)) if args.names else sorted(SOURCE.glob("*.mp4"))
    if not sources:
        print("No MP4 sources in Art/Film.")
        return
    sources=[SOURCE/'Edits'/s.name if (SOURCE/'Edits'/s.name).is_file() else s for s in sources]
    for source in sources:
        if not source.is_file():
            cli.error(f"Missing {source}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    total = sum(p.stat().st_size for p in OUTPUT.glob("*.reel"))
    for source in sources:
        dest = OUTPUT / (source.stem + ".reel")
        old = dest.stat() if dest.exists() else None
        if old and not args.force and old.st_mtime_ns >= source.stat().st_mtime_ns:
            with dest.open("rb") as file:
                if count := frame_count(file):
                    print(f"Cached {dest.name}  {count} frames")
                    continue
        print(f"Converting {source.name}", flush=True)
        total -= old.st_size if old else 0
        count = convert(source, dest, MAX_LIBRARY_BYTES - total, args.quality)
        size = dest.stat().st_size
        total += size
        print(f"Saved {dest.name}  {count} frames  {count / 24:.2f} s  {size / 1e6:.2f} MB")
    if total > MAX_LIBRARY_BYTES:
        cli.error("Existing reels exceed 1.2 GB. Rebuild with --force and a higher --quality.")
    print(f"Film library  {total / 1e6:.2f} MB / 1200 MB")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ModuleNotFoundError) as exc:
        raise SystemExit(f"Film conversion failed. {exc}") from None
