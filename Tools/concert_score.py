"""Render, assemble or verify Torrid's orchestral edition of The Measure of Rain."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np

from measure_of_rain.arrangement import measure, counterweight, cup
from measure_of_rain.mix import render
from measure_of_rain.performance import SR, STEMS, sf
from official_score import CUES, OUT
from trailer_score import loudness


DEST = OUT / "Orchestral"
ALBUM = "Torrid — The Measure of Rain (Orchestral Edition)"
ALBUM_FILE = "Torrid-The-Measure-of-Rain-Orchestral.mp3"
MOVEMENTS = measure, counterweight, cup


def ffmpeg(*args):
    exe = shutil.which("ffmpeg") or next(
        (Path(__file__).resolve().parents[1]/".deps/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"),
        None)
    if not exe:
        raise FileNotFoundError("Install FFmpeg with libmp3lame and libvorbis on PATH")
    subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
                   check=True)


def record(i, fetch):
    title = CUES[i][0]
    score = MOVEMENTS[i]()
    print(f"Recording {title}, {len(score.notes)} notes", flush=True)
    mix = render(score, fetch, DEST/"Stems"/title)
    path = DEST/(title+".wav")
    sf.write(path, mix, SR, subtype="PCM_24")
    ffmpeg("-i", path, "-c:a", "libvorbis", "-q:a", "8",
           "-metadata", "title="+title[3:], "-metadata", f"track={i+1}/3",
           "-metadata", "album="+ALBUM, "-metadata", "genre=Soundtrack",
           path.with_suffix(".ogg"))
    print(f"{len(mix)/SR:.1f} seconds, {loudness(mix):.1f} LUFS-I", flush=True)


def album():
    args = []
    chapters = [";FFMETADATA1", "title="+ALBUM, "album="+ALBUM, "genre=Soundtrack"]
    start = 0
    for title, _ in CUES:
        path = DEST/(title+".wav")
        args.extend(["-i", path])
        info = sf.info(path)
        assert info.samplerate == SR
        end = start + info.frames
        chapters.extend(["[CHAPTER]", f"TIMEBASE=1/{SR}", f"START={start}",
                         f"END={end}", "title="+title[3:]])
        start = end
    with tempfile.TemporaryDirectory() as tmp:
        meta = Path(tmp) / "chapters.txt"
        meta.write_text("\n".join(chapters)+"\n", encoding="utf-8")
        ffmpeg(*args, "-f", "ffmetadata", "-i", meta,
               "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1[all]",
               "-map", "[all]", "-map_metadata", "3", "-map_chapters", "3",
               "-c:a", "libmp3lame", "-b:a", "320k", "-id3v2_version", "3",
               DEST/ALBUM_FILE)
    print(f"Album length {start/SR:.1f} seconds", flush=True)


def verify(i):
    title = CUES[i][0]
    path = DEST/(title+".wav")
    with ExitStack() as stack:
        master = stack.enter_context(sf.SoundFile(path))
        stems = [stack.enter_context(sf.SoundFile(DEST/"Stems"/title/(name+".flac")))
                 for name in STEMS]
        for f in [master, *stems]:
            assert f.channels == 2 and f.samplerate == SR and f.subtype == "PCM_24", f.name
            assert f.frames == master.frames and f.frames % 4410 == 0, f.name
        for block in master.blocks(65536, dtype="int32"):
            total = sum(stem.read(len(block), dtype="int32").astype("int64") for stem in stems)
            assert np.array_equal(block, total), f"Stem sum mismatch in {title}"
        ogg = sf.info(path.with_suffix(".ogg"))
        assert ogg.frames == master.frames and ogg.samplerate == SR and ogg.channels == 2
        master.seek(0)
        x = master.read(dtype="float32")
        level = loudness(x)
        assert abs(level-(-16.8, -15.8, -18.3)[i]) < .25
        assert np.max(np.abs(x)) < .79 and np.max(abs(x[-441:])) < 1.e-5
        energy = np.mean(x[:len(x)//SR*SR].reshape(-1, SR*2)**2, axis=1)
        assert energy.max() > 0 and np.isfinite(energy).all()
        print(f"{title}, {master.frames/SR:.1f} seconds, {level:.1f} LUFS-I, exact stem sum",
              flush=True)
        return master.frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing CC0 recordings")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--verify", action="store_true", help="Read and check existing exports")
    action.add_argument("--album-only", action="store_true", help="Reassemble the MP3 from WAVs")
    action.add_argument("--track", type=int, choices=(1, 2, 3), help="Only print one movement")
    args = parser.parse_args()
    if not args.verify and not args.album_only:
        for i in (range(3) if not args.track else [args.track-1]):
            record(i, args.fetch)
    if args.track:
        verify(args.track-1)
        return
    if not args.verify:
        album()
    frames = sum(verify(i) for i in range(3))
    mp3 = sf.info(DEST/ALBUM_FILE)
    assert mp3.channels == 2 and mp3.samplerate == SR and abs(mp3.frames-frames) <= 1152
    print(f"Verified album and all {3*len(STEMS)} stems", flush=True)


if __name__ == "__main__":
    main()
