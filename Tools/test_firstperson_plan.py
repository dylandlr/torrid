"""Check the hand animation planning table against live C++ and Blender readback.
No Blender, game execution or network access is needed for these consistency checks.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Source" / "Torrid"
ART = ROOT / "Art"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def function_body(src, name):
    # Delimit using the indentation of the definition, not the first nested closing brace.
    header = r"^(?P<i>[ \t]*)(?:void|bool)\s+(?:ATidePawn::)?" + re.escape(name)
    match = re.search(header + r"\([^\n]*\)\s*\n(?P=i)\{.*?^(?P=i)\}", src, re.M | re.S)
    require(match, f"Function not found: {name}")
    return match.group(0)


def main():
    with (ART / "FirstPersonClips.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(rows and len(rows) == len({r["clip_id"] for r in rows}), "Missing or duplicate clip")
    by_id = {row["clip_id"]: row for row in rows}
    priority = Counter(r["priority"] for r in rows)
    require(set(priority) == {"P0", "P1", "P2"}, f"Unexpected priorities: {priority}")
    sources = {}
    for row in rows:
        key = row["clip_id"]
        require(re.fullmatch("[a-z][a-z0-9_]+", key), f"Bad name for {key}")
        require(None not in row and all(v and v.strip() for v in row.values()), f"Missing cell in {key}")
        require(row["layer"] in {"base", "both", "left", "right", "additive"}, f"Layer for {key}")
        require(row["mode"] in {"loop", "stride", "once"}, f"Timing mode for {key}")
        require(0 <= int(row["accent_ms"]) < int(row["duration_ms"]), f"Out of range marker for {key}")
        src = row["source"]
        require(re.fullmatch(r"\w+\.(?:cpp|inl)", src), f"Unexpected path for {key}")
        if src not in sources:
            sources[src] = (SOURCE / src).read_text(encoding="utf-8-sig")
        body = function_body(sources[src], row["function"])
        require(row["source_token"] in body, f"{key} no longer matches {src} {row['function']}")
    timers = {"Cast": ["still", "toll", "slip"], "Drink": ["tonic", "dew"], "Swap": ["bell_change"],
              "Dodge": ["slip_balance"], "Damage": ["moth_shock"]}
    bell = sources["NinthBell.cpp"]
    for timer, names in timers.items():
        match = re.search(r"B\." + timer + r"=([.\d]+)f", bell)
        require(match, f"{timer} assignment changed")
        for name in names:
            require(round(1000 * float(match.group(1))) == int(by_id[name]["duration_ms"]), f"{name} timer drift")
    delays = re.search(r"Delay\[\]=\{(.*?)\}", bell)
    require(delays, "Trial cue durations missing")
    cues = ["starling", "sunbell", "crescent", "vesper"]
    require([round(float(t.strip().rstrip("f")) * 1000) for t in delays.group(1).split(",")] ==
            [int(by_id[n]["duration_ms"]) for n in cues], "Trial duration mismatch")
    study = json.loads((ART / "HandsRig.json").read_text(encoding="utf-8"))
    require(study["fps"] == 60 and study["centimetres_per_unit"] == 1, "Study units changed")
    actions = study["actions"]
    expected = {"walk", "run", "breath", "listen_open", "listen_wait", "listen_release",
                "seed", "bell_rest", "still", "toll", "slip"}
    require(expected <= actions.keys() <= by_id.keys(), "Unknown or missing study actions")
    for name, action in actions.items():
        for col, field in (("duration_ms", "frames"), ("accent_ms", "accent_frame")):
            require(1 + round(.06 * int(by_id[name][col])) == action[field], f"{name} {col} is stale")
        require(action["wrist_error_cm"] <= .12, f"Wrist IK residual in {name}")
    checks = study["readback"]
    require(checks["sampled_frames"] == sum(a["frames"] for a in actions.values()), "Incomplete readback")
    require(checks["hand_pair_frames"] == actions["seed"]["frames"], "Missing close-contact frames")
    require(checks["hand_pair_overlap_frames"] == 0 and checks["seed_index_nearest_cm"] <= .05,
            "Pip contact or hand separation failed")
    require(checks["wrist_max_degrees"] < 60, "Wrist bend exceeds study threshold")
    require(checks["finger_branches"] == [4, 4], "Fused fingers in proxy")
    export = ART / "FirstPerson"
    detail = json.loads((export / "Export.json").read_text(encoding="utf-8"))
    require(detail["fps"] == study["fps"] and detail["skinned_meshes"] == 1 and detail["bones"] == 51,
            "FBX skeleton or rate changed")
    require(detail["seed_max_roundtrip_cm"] < .05 and abs(detail["forearm_cm"] - 27) < .01,
            "FBX keyframe or unit drift")
    require(detail["clips"] == {k: v["frames"] for k, v in actions.items()},
            "Missing clips or wrong duration")
    surface = detail["surface"]
    require(surface["min_area_cm2"] > .00005 and surface["min_uv_area"] > 1.e-9 and
            surface["min_normal_length"] > .999 and surface["min_tangent_length"] > .999 and
            surface["max_normal_tangent_dot"] < .005, "Degenerate export surface")
    sources_fbx = [export / "Hands.fbx", *(export / "Clips" / (n + ".fbx") for n in actions)]
    for item in sources_fbx:
        with item.open("rb") as stream:
            require(stream.read(18) == b"Kaydara FBX Binary", f"Invalid FBX header in {item.name}")
    data = sources_fbx[0].read_bytes()
    require(all(layer in data for layer in (b"LayerElementNormal", b"LayerElementBinormal", b"LayerElementTangent")),
            "Normal or tangent layer missing from combined FBX")
    require(sum(item.stat().st_size for item in sources_fbx) == detail["fbx_bytes"], "FBX files changed")
    print(f"PASS {len(sources_fbx)} FBX files, one skinned mesh, {detail['bones']} exported bones")
    for item in (ART / "HandsRig.blend", ROOT / "Previews" / "HandsRig.jpg"):
        require(item.is_file() and item.stat().st_size > 10000, f"Missing or empty {item.name}")
    print(f"PASS {len(rows)} cues across {len(sources)} C++ files, {dict(sorted(priority.items()))}")
    print(f"PASS {len(actions)} proxy actions, {checks['sampled_frames']} Blender frames, "
          f"{len(rows)-len(actions)} further gestures planned")


if __name__ == "__main__":
    main()
