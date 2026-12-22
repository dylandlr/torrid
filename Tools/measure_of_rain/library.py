"""Recorded instruments for The Measure of Rain. The two Versilian banks are CC0."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request


CACHE = Path(__file__).resolve().parents[2] / ".deps" / "versilian"
REVISIONS = {
    "VSCO-2-CE": "28092772094b2d9f1148d84cea97f4545b8c687d",
    "VCSL": "c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e",
    "SalamanderGrandPiano": "3382bf9496bba2486f5ab0de55a264d1dfc38404",
}
PIANO = "SalamanderGrandPiano"  # Alexander Holm, CC BY 3.0. See the score credits.


def upstream(repo):
    return ("sfzinstruments" if repo == PIANO else "sgossner") + "/" + repo

# VSCO labels middle C as C3. The harp and the VCSL piano use C4.
PITCHED = {
    "bass": "Strings/Solo Contrabass/SusNV",
    "bass_short": "Strings/Solo Contrabass/Spic",
    "bass_pizz": "Strings/Solo Contrabass/Pizz",
    "cello": "Strings/Cello Section/susvib",
    "cello_short": "Strings/Cello Section/spic",
    "cello_pizz": "Strings/Cello Section/pizzT",
    "viola": "Strings/Viola Section/susvib",
    "viola_short": "Strings/Viola Section/spic",
    "violin": "Strings/Violin Section/susVib",
    "violin_short": "Strings/Violin Section/Spic",
    "tremolo": "Strings/Violin Section/Trem",
    "horn": "Brass/F Horn/sus",
    "horn_short": "Brass/F Horn/stac",
    "trombone": "Brass/Tenor Trombone/sus",
    "trombone_short": "Brass/Tenor Trombone/stac",
    "tuba": "Brass/Tuba/sus",
    "clarinet": "Woodwinds/Clarinet/susLong",
    "flute": "Woodwinds/Flute/expvib",
    "oboe": "Woodwinds/Oboe/Vib",
    "harp": "Strings/Harp",
    "timpani": "Percussion/Timpani",
    "roll": "Percussion/Timpani/Rolls",
    "piano": "Chordophones/Zithers/Grand Piano, Steinway B/Sus",
    "bowed": "Idiophones/Struck Idiophones/Vibraphone/Bowed",
    "psaltery": "Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck",
    "grand": "Samples",
    "bass_trem": "Strings/Solo Contrabass/Trem",
    "cello_trem": "Strings/Cello Section/trem",
    "viola_trem": "Strings/Viola Section/trem",
    "bass_vib": "Strings/Solo Contrabass/SusVib",
    "solo": "Strings/Solo Violin/Arco Vib",
    "mute": "Brass/F Horn/mute",
    "harmon": "Brass/Trumpet/harmonM-sus",
    "second": "Brass/OldTrombone/Sustain",
    "bassoon": "Woodwinds/Bassoon/sus",
    "organ": "Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet",
    "pipes": "Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet Pedal",
    "great": "Aerophones/Edge-blown Aerophones/Pipe Organ/Loud",
    "wire": "Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow",
}
PERCUSSION = {
    "gran_cassa": "BDrumNew_hit",
    "room_drum": "bassdrum_hit_",
    "low_tom": "TomL_HitM",
    "high_tom": "TomH_HitM",
    "frame": "HDrumL_Hit_",
    "rim": "HDrumS_HitMuted_",
    "wood": "LogDrumLo_MedM",
    "brake": "BrakeDrum1_YarnM",
    "anvil": "Anvil_Hit2_",
    "shaker": "LShaker_Shake1",
    "snare": "RopeSnare_low_tsn_Main_",
    "stick": "TomH_HitS_",
    "tambourine": "Tamb1_Hit_",
    "cymbal": "susCymb1_hit_mp1",
    "swell": "susCymb1_cresc_4s",
    "wash": "susCymb1_cresc_1.5s",
    "gong": "gong_mf.",
}


@dataclass(frozen=True)
class Sample:
    path: Path
    note: int
    layer: int
    digest: str


def catalog(repo, fetch):
    path = CACHE / (repo + ".json")
    revision = REVISIONS[repo]
    if not path.exists():
        if not fetch:
            raise FileNotFoundError(f"Run with --fetch for the {repo} catalog")
        CACHE.mkdir(parents=True, exist_ok=True)
        url = f"https://api.github.com/repos/{upstream(repo)}/git/trees/{revision}?recursive=1"
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
        if json.loads(raw)["sha"] != revision:
            raise ValueError("Unexpected library revision")
        path.write_bytes(raw)
    data = json.loads(path.read_bytes())
    if data["sha"] != revision or data["truncated"]:
        raise ValueError(f"Check {path}")
    return data["tree"]


def root_note(part, name):
    if part in ("timpani", "roll"):
        return (42, 46, 49, 52, 54)[int(name[7])-1]
    if part in PERCUSSION:
        return 0
    letter, sharp, octave = re.search(r"_([A-G])(#?)(\d)_", Path(name).stem + "_").groups()
    middle = 1 if part in ("harp", "piano", "grand") else 2
    return (int(octave) + middle)*12 + "C D EF G A B".index(letter) + bool(sharp)


def get_bank(fetch=False, *, grand=False):
    instruments = {folder: part for part, folder in PITCHED.items()}
    voices = {}
    for repo in REVISIONS:
        if repo == PIANO and not grand:
            continue
        for row in catalog(repo, fetch):
            folder, _, name = row["path"].rpartition("/")
            if repo == PIANO:
                key = re.fullmatch(r"([A-G]#?\d)v(\d+)\.flac", name)
                if not key:
                    continue
                name = f"grand_{key[1]}_v{key[2]}.wav"
            if not name.endswith(".wav"):
                continue
            part = instruments.get(folder)
            if not part and repo == "VCSL":
                part = next((k for k, prefix in PERCUSSION.items() if name.startswith(prefix)), None)
            if not part or (part == "piano" and "_vl2_" not in name):
                continue
            match = re.search(r"_vl?(\d+)", name)
            layer = int(match[1]) if match else 1
            if part == "solo":
                layer = int(name.endswith("_f.wav")) + 1
            if part == "room_drum":
                layer = ("pp", "mp", "mf", "f", "ff").index(re.search(r"hit_([pmf]+)", name)[1])
            root = root_note(part, name)
            sample = Sample(Path(repo) / row["path"], root, layer, row["sha"])
            voices.setdefault(part, {}).setdefault(root, {}).setdefault(layer, []).append(sample)
    return voices


def select(voice, pitch, tone, count, alternate=False):
    # Neighbouring recordings give the two desks independent bow changes.
    pitches = sorted(voice, key=lambda p: (abs(p-pitch), p))
    use_next = alternate and len(pitches) > 1 and abs(pitches[1]-pitch) <= 4
    levels = voice[pitches[int(use_next)]]
    layers = sorted(levels)
    samples = levels[layers[round(tone*(len(layers)-1))]]
    return samples[count % len(samples)]


def ensure_samples(samples, fetch):
    def check(sample):
        path = CACHE / sample.path
        if not path.resolve().is_relative_to(CACHE.resolve()):
            raise ValueError(sample.path)
        if path.exists():
            data = path.read_bytes()
        elif fetch:
            repo, *parts = sample.path.parts
            filename = urllib.parse.quote("/".join(parts))
            url = f"https://raw.githubusercontent.com/{upstream(repo)}/{REVISIONS[repo]}/{filename}"
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read()
        else:
            raise FileNotFoundError(f"Run with --fetch to retrieve {sample.path}")
        # Match the git blob ID from the pinned upstream tree before decoding.
        blob = hashlib.sha1(f"blob {len(data)}\0".encode())
        blob.update(data)
        if blob.hexdigest() != sample.digest:
            raise ValueError(f"Sample verification failed for {path}")
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(".part")
            temp.write_bytes(data)
            temp.replace(path)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check, set(samples)))
