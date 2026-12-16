"""Read-only inventory of historical NPC requests. Use fish_batch.py for speech."""
import argparse
from io import BytesIO
import json
from math import gcd
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
import wave

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "Content" / "AudioSource"
STORY = ROOT / "Content" / "Story" / "story.json"
CAST = {
    "Keeper": ("fal-ai/kokoro/british-english", "bf_emma", 0.948),
    "Iona": ("fal-ai/kokoro/british-english", "bf_alice", 0.91),
    "Sef": ("fal-ai/kokoro/british-english", "bm_lewis", 1.06),
    "Mara": ("fal-ai/kokoro/american-english", "af_kore", 0.97),
}
RATE = 44100


def game_wav(source):
    """Resample integer or floating-point WAV and emit the exact UTideAudio format."""
    import numpy as np
    from scipy.io import wavfile
    from scipy.signal import resample_poly

    rate, data = wavfile.read(BytesIO(source))
    if not 8000 <= rate <= 192000 or not 1 <= len(data) <= 120 * rate:
        raise ValueError("Unexpected input sample rate or duration")
    if data.ndim == 1:
        data = data[:, None]
    if data.ndim != 2 or data.shape[1] not in (1, 2):
        raise ValueError("Expected mono or stereo WAV")
    if data.dtype.kind == "u":
        data = (data.astype(np.float32) - 128.0) / 128.0
    elif data.dtype.kind == "i":
        data = data.astype(np.float32) / float(-int(np.iinfo(data.dtype).min))
    if not np.isfinite(data).all():
        raise ValueError("Invalid waveform")
    if rate != RATE:
        common = gcd(rate, RATE)
        data = resample_poly(data, RATE // common, rate // common, axis=0)
    peak = float(np.max(np.abs(data)))
    if peak < 0.0001:
        raise ValueError("Silent waveform")
    data = data * min(2.0, 0.84 / peak)
    # Short tapers prevent clicks at the limits of the rendered line.
    edge = min(len(data) // 2, RATE // 200)
    if edge:
        ramp = np.linspace(0, 1, edge, dtype=np.float32)[:, None]
        data[:edge] *= ramp
        data[-edge:] *= ramp[::-1]
    if data.shape[1] == 1:
        data = data.repeat(2, axis=1)
    pcm = np.rint(data * 32767).astype("<i2").tobytes()
    out = BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    encoded = out.getvalue()
    if len(encoded) != len(pcm) + 44 or encoded[36:40] != b"data":
        raise ValueError("Unexpected WAV header")
    return encoded


def fetch_result(url):
    import httpx

    source = urlsplit(url)
    host = source.hostname or ""
    if source.scheme != "https" or not (host == "fal.media" or host.endswith(".fal.media")):
        raise ValueError("Expected an HTTPS fal.media audio URL")
    buf = BytesIO()
    with httpx.stream("GET", url, timeout=60, follow_redirects=False) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes():
            if buf.tell() + len(chunk) > 32 * 1024 * 1024:
                raise ValueError("Unexpectedly large speech file")
            buf.write(chunk)
    return buf.getvalue()


def load_key():
    if not os.environ.get("FAL_KEY"):
        path = ROOT / ".env.local"
        if path.is_file() and not path.is_symlink():
            for row in path.read_text(encoding="utf-8-sig").splitlines():
                if row.startswith("FAL_KEY="):
                    os.environ["FAL_KEY"] = row.split("=",1)[1].strip().strip("'\\\"")
                    break
    return bool(os.environ.get("FAL_KEY", "").strip())


def render(endpoint, arguments, output):
    raise SystemExit("Torrid uses Fish Audio for speech. Use Tools/fish_batch.py with a Fish voice brief.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--node", help="One NPC dialogue node from story.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Only preview locally (default)")
    mode.add_argument("--allow-paid", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.allow_paid:
        parser.error("Torrid uses Fish Audio for speech. Use Tools/fish_batch.py with a Fish voice brief.")
    nodes = json.loads(STORY.read_text(encoding="utf-8-sig"))["nodes"]
    nodes.update(json.loads((STORY.parent/'undercroft.json').read_text(encoding='utf-8-sig'))["nodes"])
    lines = {key: item for key, item in nodes.items() if item["speaker"] in CAST}
    if args.node is not None and args.node not in lines:
        parser.error("Unknown NPC node. Run without arguments to see available lines.")
    if not args.allow_paid:
        print("Offline preview. No requests or file changes.")
    for node_id in ([args.node] if args.node else lines):
        if not re.fullmatch(r"[a-z0-9_]+", node_id):
            parser.error("Expected a lowercase dialogue node ID")
        node = lines[node_id]
        speaker = node["speaker"]
        endpoint, voice, speed = CAST[speaker]
        prompt = node["text"].strip()
        if not prompt:
            parser.error(f"Missing text for {node_id}")
        payload = {"prompt": prompt, "voice": voice, "speed": speed}
        output = AUDIO / f"VO_{node_id}.wav"
        state = "present" if output.exists() else "missing"
        print(f"{node_id:14} {speaker:5} {voice:10} {speed:.2f}x {len(prompt):3} chars  {output.name}  {state}")
        if args.node:
            print(endpoint)
            print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
