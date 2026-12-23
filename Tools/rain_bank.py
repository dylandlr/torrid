"""Cut looping game arrangements from the approved 24-bit stems. Run after concert_score.py."""
from contextlib import ExitStack
from pathlib import Path
import struct
import zlib

import numpy as np

from concert_score import game_master, sf, SR, STEMS


OUTPUT = Path(__file__).resolve().parents[1]/"Content/AudioSource/Orchestra/RainScore.bank"
# One page is a tenth of a second of stereo PCM. Silent pages have no payload.
PAGE = 4410
# The first item in each tuple is a movement index. Other items are spans
# in that movement's *performed* beats. Each incoming span also specifies
# the duration of its crossfade and the pre-downbeat pickup in seconds.
EDITS = (
    (0, (0, 140, 3.5, .24)),                         # Exchange through Greater Vey
    (1, (16, 80, .46, .20), (128, 176, .34, .20)),    # skip the lift's long stall
    (2, (0, 112, 4.5, .25)),                         # Undercroft
    (3, (0, 60, 2.9, .22), (96, 114, 1.7, .22)),     # leave the high arch for the coda
    (3, (78, None, 0, .25)),                         # film, once
)


def cut(files, score, spans):
    def read(start, frames):
        result = np.empty((frames, len(files), 2), np.float32)
        for i, f in enumerate(files):
            f.seek(start)
            result[:, i] = f.read(frames, dtype="float32")
        return result

    # Reuse one set of sample boundaries and fade curves across all five
    # stereo desks. The outgoing tail is mixed over the incoming pickup.
    chunks = []
    for i, (first, last, overlap, pickup) in enumerate(spans):
        start = round((score.time(first)-pickup)*SR)
        if last is None:
            return read(start, files[0].frames-start)
        end = round((score.time(last)-spans[(i+1) % len(spans)][3])*SR)
        chunk = read(start, end-start)
        previous = round((score.time(spans[i-1][1])-pickup)*SR)
        frames = round(overlap*SR)
        arc = np.linspace(0, np.pi/2, frames, dtype=np.float32)[:, None, None]
        chunk[:frames] *= np.sin(arc)
        chunk[:frames] += read(previous, frames)*np.cos(arc)
        chunks.append(chunk)
    return np.concatenate(chunks) if len(chunks)>1 else chunks[0]


def build():
    edition = game_master()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temp = OUTPUT.with_suffix(".pending")
    rng = np.random.default_rng(1452)
    # Header: magic and CRC of everything after the CRC field. The PCM is
    # followed by page numbers in cue / time / desk order, then the rate,
    # page size and five cue lengths. Zero means silence. Pages are one-based.
    lengths, pages = [], []
    with temp.open("wb+") as bank:
        bank.write(b"TORRID01"+bytes(4))
        for index, *spans in EDITS:
            folder = edition.dest/"Stems"/edition.titles[index]
            with ExitStack() as stack:
                files = [stack.enter_context(sf.SoundFile(folder/(name+".flac"))) for name in STEMS]
                assert all(f.channels == 2 and f.samplerate == SR and
                           f.frames == files[0].frames and f.subtype == "PCM_24" for f in files)
                cue = cut(files, edition.movements[index](), spans)
            assert np.abs(cue).max() < 1
            lengths.append(len(cue))
            print(folder.name, f"{len(cue)/SR:.3f}s", flush=True)
            # Store the page directory after the PCM. A play cursor never
            # has to decode, allocate, seek on disk or access the filesystem.
            for at in range(0, len(cue), PAGE):
                for desk in range(len(STEMS)):
                    data = cue[at:at+PAGE, desk]*32768
                    if np.abs(data).max() < .25:
                        pages.append(0)
                        continue
                    pages.append(1+(bank.tell()-12)//(4*PAGE))
                    data += rng.random(data.shape, dtype=np.float32)-rng.random(data.shape, dtype=np.float32)
                    bank.write(np.rint(data).clip(-32768,32767).astype("<i2").tobytes())
                    bank.write(bytes((PAGE-len(data))*4))
            del cue
        bank.write(np.array(pages, dtype="<u4").tobytes())
        bank.write(struct.pack("<7I", SR, PAGE, *lengths))
        print(len(pages)-pages.count(0), "active pages of", len(pages), bank.tell(), "bytes")
        bank.seek(12)
        checksum = 0
        while data := bank.read(1 << 20):
            checksum = zlib.crc32(data, checksum)
        bank.seek(8)
        bank.write(struct.pack("<I", checksum))
    temp.replace(OUTPUT)


if __name__ == "__main__":
    build()
