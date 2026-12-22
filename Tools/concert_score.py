"""Render, assemble or verify Torrid's orchestral edition of The Measure of Rain."""
import argparse
from contextlib import ExitStack
from dataclasses import dataclass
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


@dataclass(frozen=True)
class Edition:
    dest: Path
    album: str
    filename: str
    movements: tuple
    titles: tuple
    levels: tuple
    stage: object = None
    credit: str = ""


CONCERT = Edition(OUT / "Orchestral", "Torrid — The Measure of Rain (Orchestral Edition)",
                  "Torrid-The-Measure-of-Rain-Orchestral.mp3", (measure, counterweight, cup),
                  tuple(title for title, _ in CUES), (-16.8, -15.8, -18.3))


def game_master():
    from measure_of_rain.desks import MOVEMENTS, TITLES
    from measure_of_rain.stage import stage, LEVELS
    return Edition(OUT / "GameMaster", "Torrid — The Measure of Rain (Game Master)",
                   "Torrid-The-Measure-of-Rain-Game-Master.mp3", MOVEMENTS, TITLES,
                   tuple(LEVELS[i] for i in (0, 1, 3, 2)), stage,
                   "Piano adapted from Salamander Grand Piano V3 by Alexander Holm, "
                   "FLAC remap by kinwie, https://sfzinstruments.github.io/pianos/salamander/ "
                   "CC BY 3.0 https://creativecommons.org/licenses/by/3.0/")


def ffmpeg(*args):
    exe = shutil.which("ffmpeg") or next(
        (Path(__file__).resolve().parents[1]/".deps/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"),
        None)
    if not exe:
        raise FileNotFoundError("Install FFmpeg with libmp3lame and libvorbis on PATH")
    subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
                   check=True)


def record(edition, i, fetch, encode_only):
    title = edition.titles[i]
    path = edition.dest/(title+".wav")
    if not encode_only:
        score = edition.movements[i]()
        print(f"Recording {title}, {len(score.notes)} notes", flush=True)
        mix = render(score, fetch, edition.dest/"Stems"/title, stage=edition.stage,
                     target=edition.levels[i])
        sf.write(path, mix, SR, subtype="PCM_24")
        print(f"{len(mix)/SR:.1f} seconds, {loudness(mix):.1f} LUFS-I", flush=True)
    ffmpeg("-i", path, "-c:a", "libvorbis", "-q:a", "8",
           "-metadata", "title="+title[3:], "-metadata", f"track={i+1}/{len(edition.titles)}",
           "-metadata", "album="+edition.album, "-metadata", "genre=Soundtrack",
           "-metadata", "comment="+edition.credit,
           path.with_suffix(".ogg"))


def album(edition):
    args = []
    chapters = [";FFMETADATA1", "title="+edition.album, "album="+edition.album,
                "genre=Soundtrack", "comment="+edition.credit]
    start = 0
    for title in edition.titles:
        path = edition.dest/(title+".wav")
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
        count = len(edition.titles)
        inputs = "".join(f"[{i}:a]" for i in range(count))
        ffmpeg(*args, "-f", "ffmetadata", "-i", meta,
               "-filter_complex", f"{inputs}concat=n={count}:v=0:a=1[all]",
               "-map", "[all]", "-map_metadata", str(count), "-map_chapters", str(count),
               "-c:a", "libmp3lame", "-b:a", "320k", "-id3v2_version", "3",
               edition.dest/edition.filename)
    print(f"Album length {start/SR:.1f} seconds", flush=True)


def verify(edition, i):
    title = edition.titles[i]
    path = edition.dest/(title+".wav")
    with ExitStack() as stack:
        master = stack.enter_context(sf.SoundFile(path))
        stems = [stack.enter_context(sf.SoundFile(edition.dest/"Stems"/title/(name+".flac")))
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
        assert abs(level-edition.levels[i]) < .25
        assert np.max(np.abs(x)) < .79 and np.max(abs(x[-441:])) < 1.e-5
        energy = np.mean(x[:len(x)//SR*SR].reshape(-1, SR*2)**2, axis=1)
        assert energy.max() > 0 and np.isfinite(energy).all()
        print(f"{title}, {master.frames/SR:.1f} seconds, {level:.1f} LUFS-I, exact stem sum",
              flush=True)
        return master.frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing licensed recordings")
    parser.add_argument("--game-master", action="store_true", help="Four movements with the Vault")
    parser.add_argument("--encode-only", action="store_true", help="Use existing WAVs for previews")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--verify", action="store_true", help="Read and check existing exports")
    action.add_argument("--album-only", action="store_true", help="Reassemble the MP3 from WAVs")
    action.add_argument("--track", type=int, help="Only print one movement")
    args = parser.parse_args()
    edition = game_master() if args.game_master else CONCERT
    count = len(edition.titles)
    if args.track is not None and not 1 <= args.track <= count:
        parser.error(f"Choose track 1 through {count}")
    if not args.verify and not args.album_only:
        for i in (range(count) if not args.track else [args.track-1]):
            record(edition, i, args.fetch, args.encode_only)
    if args.track:
        verify(edition, args.track-1)
        return
    if not args.verify:
        album(edition)
    frames = sum(verify(edition, i) for i in range(count))
    mp3 = sf.info(edition.dest/edition.filename)
    assert mp3.channels == 2 and mp3.samplerate == SR and abs(mp3.frames-frames) <= 1152
    print(f"Verified album and all {count*len(STEMS)} stems", flush=True)


if __name__ == "__main__":
    main()
