"""Old Chimes AAA gate: re-check the deterministic obligations against the checked-out commit.

Run from the repository root:

    python -B Tools/aaa_gate.py [--json out.json] [--root DIR] [--strict]

Every deterministic obligation is checked directly against the committed source
and records. Each line names the source files it read, the measured value and the
threshold. Verdicts follow the formal-verification vocabulary:

  PROVED       a sound code argument or exhaustive check over the stated domain
  DISPROVED    a concrete violation (file, value, frame) was found
  TESTED_ONLY  the code clauses hold but the runtime clause rests on recorded runs
  UNKNOWN      evidence is missing, unparseable or not in the repository

Missing evidence is UNKNOWN, never PROVED. Aesthetic comparison with the
reference video is a human judgement and is never PROVED here. This gate does not
and cannot declare AAA reached: that needs the owner's agreement.

Exit status: 1 if any mandatory deterministic obligation is DISPROVED or UNKNOWN
(missing or unparseable evidence); with --strict, TESTED_ONLY also fails. 0 otherwise.
Python 3.11 standard library only. The gate only reads files.
"""
from __future__ import annotations

import argparse
import dataclasses
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

PROVED, DISPROVED, TESTED_ONLY, UNKNOWN = "PROVED", "DISPROVED", "TESTED_ONLY", "UNKNOWN"

SRC = "Source/Torrid/"
MOTH = SRC + "Moth.inl"
PORTER = SRC + "Porter.inl"
VENDORS = SRC + "Vendors.inl"
AUDIO = SRC + "MarketAudio.inl"
RUN = SRC + "SpindleRun.inl"
SPINDLE = SRC + "Spindle.inl"
BENCHSRC = SRC + "Benchmark.inl"
TOWERS = SRC + "BoroughTowers.inl"
FACADES = SRC + "BoroughFacades.inl"
VISIT = SRC + "BoroughVisit.inl"
TIDE = SRC + "TideAudio.cpp"
BOROUGH = SRC + "Borough.cpp"
TAILOR = "Tools/moth_tailor.py"
MASKS = "Tools/moth_masks.py"
DOC = "Docs/Spindle.md"
D = "Docs/Spindle/"
MOTHJSON = D + "Moth.json"
CHEATSHEET = ".agents/skills/torrid-project-history/cheatsheet.md"
CITY = "Docs/CityProduction.md"
PHASES = ("Morning", "Midday", "Evening")
BENCH = [(p, ed, f"{D}Bench{p}{'Chimes' if ed else ''}.json") for p in PHASES for ed in (False, True)]


class Missing(Exception):
    """An evidence file the check needs is not in the checkout."""


class Unparsed(Exception):
    """The source no longer has the shape the check reads; the claim is left open."""


@dataclasses.dataclass
class Result:
    id: str
    area: str
    verdict: str
    measured: str
    threshold: str
    sources: list
    notes: str = ""
    mandatory: bool = True
    kind: str = "deterministic"
    missing: list = dataclasses.field(default_factory=list)


class Repo:
    def __init__(self, root):
        self.root = Path(root)
        self.read = set()

    def has(self, rel):
        return (self.root / rel).is_file()

    def text(self, rel):
        p = self.root / rel
        if not p.is_file():
            raise Missing(rel)
        self.read.add(rel)
        return p.read_text(encoding="utf-8", errors="replace")

    def json(self, rel):
        try:
            return json.loads(self.text(rel))
        except json.JSONDecodeError as e:
            raise Unparsed(f"{rel}: {e}")

    # The gate's own contract and verdicts (Docs/AAA/) quote the evidence strings it searches for,
    # so they must never count as evidence for themselves.
    SELF = ("Docs/AAA/", "Saved/AAA/")

    def glob(self, pattern):
        rels = (str(p.relative_to(self.root)).replace("\\", "/") for p in self.root.glob(pattern) if p.is_file())
        return sorted(rel for rel in rels if not rel.startswith(self.SELF))

    def git(self, *args):
        try:
            out = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.returncode, out.stdout


# ---------------------------------------------------------------- helpers


def strip_code(text):
    """Remove // and /* */ comments and #if 0 ... #endif blocks, so disabled code never counts."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return re.sub(r"^\s*#\s*if\s+0\b.*?^\s*#\s*endif[^\n]*", "", text, flags=re.S | re.M)


def depth_at(text, pos):
    """Brace depth of position pos inside text (0 = the function body's own level)."""
    return text.count("{", 0, pos) - text.count("}", 0, pos)


def req(cond, what):
    if not cond:
        raise Unparsed(what)
    return cond


def line_no(text, needle, start=0):
    i = text.find(needle, start)
    return None if i < 0 else text.count("\n", 0, i) + 1


def at(rel, text, needle):
    n = line_no(text, needle)
    return f"{rel}:{n}" if n else rel


def body(text, header):
    """Brace-matched body of the first definition matching the header regex."""
    m = req(re.search(header, text), f"definition {header!r}")
    i = req(text.find("{", m.end()) + 1, f"body of {header!r}")
    depth, j = 1, i
    while depth and j < len(text):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        j += 1
    req(depth == 0, f"unbalanced body {header!r}")
    return text[i:j - 1]


def num(pattern, text, what):
    m = req(re.search(pattern, text), what)
    return float(m.group(1))


def bench_runs(r):
    runs = []
    for phase, packaged, rel in BENCH:
        d = r.json(rel)
        runs.append((phase, packaged, rel, d))
    return runs


def stops_by_name(d):
    return {s["name"]: s for s in d["stops"]}


def stop_lines(text, name):
    return [i + 1 for i, l in enumerate(text.splitlines()) if name in l]


# ---------------------------------------------------------------- characters

def ch01(r):
    m, a, run = r.text(MOTH), r.text(AUDIO), r.text(RUN)
    mp = body(m, r"const FSpindle\* MothPitch\(\)const")
    sm = body(m, r"void SeatMoth\(\)")
    clauses = {
        "near tier only (B->LOD!=2 -> nullptr)": "B->LOD!=2" in mp and "Find({-12,4})" in mp and "Moth Salt Fish" in mp,
        "control places nobody (EmptyFair return)": bool(re.search(r"if\(EmptyFair \|\| OrsoFailed\)return;", sm)),
        "single slot, retired before respawn": "TWeakObjectPtr<USkeletalMeshComponent> Orso;" in m
        and 0 <= sm.find("RetireMoth();") < sm.find("NewObject<USkeletalMeshComponent>"),
        "retired with the block": bool(re.search(r"if\(!Stall \|\| !B \|\| !B->Mesh\)\{if\(Orso\.IsValid\(\) \|\| OrsoStand\)RetireMoth\(\);return;\}", sm))
        and "C->SetupAttachment(B->Mesh)" in sm,
        "vendor side 1.02 m, facing street": "Inward*1.02" in sm and "Z(-Stall->Axis,0)" in sm,
    }
    code_ok = all(clauses.values())
    # The bench path returns before CheckFair's Fail("proprietor")/Fail("moth rig");
    # binding in bench runs is shown instead by the market loops, which need Orso.
    bench_skips_fail = "if(BenchReview){RunBench();return;}" in run
    audio_needs_orso = "!Orso.IsValid()" in body(a, r"void MountMarketAudio\(\)")
    seen = []
    for phase, packaged, rel, d in bench_runs(r):
        s = stops_by_name(d)
        bound = bool(d.get("audioStarts")) and audio_needs_orso
        extra = s["Orso's counter"]["maps"] - s["Market row"]["maps"]
        seen.append((phase, "packaged" if packaged else "editor", bound, extra))
    runs_ok = all(b for _, _, b, _ in seen)
    measured = (f"code clauses {sum(clauses.values())}/{len(clauses)}; runs with Orso bound "
                f"{sum(b for _, _, b, _ in seen)}/6 (audio loops started, MarketAudio.inl requires Orso); "
                f"Orso-stop minus row-stop maps {[e for *_, e in seen]}")
    notes = ("Correction to the acceptable-evidence text: SpindleRun.inl routes -SpindleBench runs to RunBench "
             "before the Fail(\"proprietor\")/Fail(\"moth rig\") checks" if bench_skips_fail else "")
    notes += "; Orso exists only at LOD 2, so 'persistent' holds within near-tier streaming only."
    if not code_ok:
        v = DISPROVED
        notes += " Failing clauses: " + ", ".join(k for k, ok in clauses.items() if not ok)
    else:
        v = TESTED_ONLY if runs_ok else UNKNOWN
    return Result("CH-01", "characters", v, measured,
                  "one Orso per near-tier load in all three phases; zero in EmptyFair; zero off LOD 2",
                  [at(MOTH, m, "MothPitch()const"), at(MOTH, m, "void SeatMoth()"), at(RUN, run, "if(BenchReview)"),
                   at(AUDIO, a, "!Orso.IsValid()")] + [x[2] for x in BENCH], notes)


def ch02a(r):
    mj, t, m = r.json(MOTHJSON), r.text(TAILOR), r.text(MOTH)
    maps = []
    for e in req(mj.get("maps"), "Moth.json maps"):
        parts = e.split()
        maps.append((parts[1], parts[2]))
    unique4k = [n for n, s in maps if re.search(r"orso|moth", n, re.I) and s == "4096x4096"]
    brine = sorted({n for n, s in maps if n in ("SkinBase", "StromaBase", "StrandMasks", "VeilBase") and s == "4096x4096"})
    reuse_mesh = "face=bpy.data.objects['SK_Rigger_Flax']" in t and "face.name=mesh.name='SK_Orso'" in t
    rigger = "SK_Rigger_%s" in m
    measured = (f"Orso-unique 4096^2 maps {len(unique4k)}; Brine 4096^2 maps bound {brine}; "
                f"SK_Orso is Brine's SK_Rigger_Flax mesh renamed: {reuse_mesh}; Brine Rigger garments worn: {rigger}")
    v = DISPROVED if not unique4k and reuse_mesh else UNKNOWN
    return Result("CH-02a", "characters", v, measured,
                  ">=1 Orso-unique 4096^2 skin colour map plus eye and hair assets differing from Brine's",
                  [MOTHJSON, at(TAILOR, t, "SK_Rigger_Flax"), at(TAILOR, t, "face.name"), at(MOTH, m, "SK_Rigger_%s")],
                  f"Moth.json is from module {mj.get('module', '?')[:8]} (pre-porter); the code path (moth_tailor.py) is unchanged on this commit.")


def ch04(r):
    m, vd, po, doc = r.text(MOTH), r.text(VENDORS), r.text(PORTER), r.text(DOC)
    sm = body(m, r"void SeatMoth\(\)")
    parts = re.findall(r'TEXT\("(\w+)"\)', req(re.search(r"for\(const TCHAR\* Part:\{([^}]*)\}\)", sm), "Orso garment list").group(1))
    orso = len(parts) + (1 if "Wear(Apron" in sm else 0)
    leader = "SetLeaderPoseComponent(C)" in sm
    mara_gate = "if(!Her)for(const TCHAR* Part:" in vd
    mara_garments = 0 if mara_gate else None
    porter_garments = po.count("SetLeaderPoseComponent")
    porter_mara = "SK_EX_Mara" in po
    mm = re.search(r"(\d+) Sef, (\d+) Mara", doc)
    nmara = int(mm.group(2)) if mm else None
    measured = (f"Orso separate garments {orso}/6 (leader pose {leader}); Mara vendors {nmara} with "
                f"{mara_garments} garment components; porter (SK_EX_Mara {porter_mara}) garment components {porter_garments}")
    ok_orso = orso == 6 and leader
    v = DISPROVED if (mara_garments == 0 or (porter_mara and porter_garments == 0)) else (PROVED if ok_orso else DISPROVED)
    return Result("CH-04", "characters", v, measured,
                  "every placed character wears separate garment geometry (rule 8); Orso 6/6",
                  [at(MOTH, m, "SK_Rigger_%s"), at(VENDORS, vd, "if(!Her)for"), at(PORTER, po, "SK_EX_Mara"), at(DOC, doc, "Sef, ")],
                  "Orso clause holds (6/6). Fails for Mara vendors and the porter unless the owner scopes rule 8 to principals.")


def ch06(r):
    m = r.text(MOTH)
    sm = body(m, r"void SeatMoth\(\)")
    morph = "Body->GetMorphTargets().Num()!=38" in sm
    length = "FMath::IsNearlyEqual(Reel->GetPlayLength(),15.f,.02f)" in sm
    stops_on_fail = bool(re.search(r"OrsoFailed=true;\s*UE_LOG\(LogTemp,Error,TEXT\(\"MOTH failed binding", sm))
    bones_asserted = bool(re.search(r"GetNumBones\(\)\s*(!=|==)\s*64", m))
    runs = bench_runs(r)
    bound = sum(bool(d.get("audioStarts")) for *_, d in runs)
    mj = r.json(MOTHJSON) if r.has(MOTHJSON) else {}
    rig = (mj.get("rig") or ["(none)"])[0]
    code_ok = morph and length and stops_on_fail
    measured = (f"bind asserts morphs==38 {morph}, |len-15|<=0.02 {length}, failure unbinds {stops_on_fail}; "
                f"bones asserted {bones_asserted}; runs past bind {bound}/6; Moth.json rig '{rig[:60]}'")
    v = DISPROVED if not code_ok else (TESTED_ONLY if bound == 6 else UNKNOWN)
    return Result("CH-06", "characters", v, measured, "morphs == 38, |length-15| <= 0.02; bones 64 (logged only)",
                  [at(MOTH, m, "GetMorphTargets().Num()!=38"), MOTHJSON] + [x[2] for x in BENCH],
                  "Bones: 64 appears only in Moth.json from an earlier module; not asserted in code. Art/Moth/imported.json is gitignored.")


def ch07(r):
    t, m, doc = r.text(TAILOR), r.text(MOTH), r.text(DOC)
    frames = int(num(r"for frame in range\((\d+)\)", t, "frame range"))
    seglen = int(num(r"action=frame//(\d+)%5", t, "segment frames"))
    fps = num(r"S\.render\.fps=(\d+)", t, "fps")
    work = req(re.search(r"const int Work\[3\]\[3\]=\{\{(\d),(\d),(\d)\},\{(\d),(\d),(\d)\},\{(\d),(\d),(\d)\}\};", m), "Work table")
    table = [list(map(int, work.groups()[i:i + 3])) for i in (0, 3, 6)]
    greet = int(num(r"MothGreeting=(\d+)", m, "MothGreeting"))
    action = num(r"MothAction=([\d.]+)", m, "MothAction")
    expected = [[0, 1, 0], [1, 2, 3], [4, 1, 4]]
    ok = table == expected and greet == 3 and seglen / fps == 3.0 == action and frames // seglen == 5
    doc_says_evening_only_close = "closing up" in doc and 1 in table[2]
    measured = (f"actions {frames // seglen} x {seglen} frames at {fps:g} fps = {seglen / fps:g} s; "
                f"Work {table}; greeting index {greet}")
    return Result("CH-07", "characters", PROVED if ok else DISPROVED, measured,
                  "5 actions of 90 frames (3 s); Morning {0,1,0}, Midday {1,2,3}, Evening {4,1,4}; greeting 3",
                  [at(TAILOR, t, "action=frame//"), at(MOTH, m, "const int Work[3][3]"), at(MOTH, m, "MothGreeting=")],
                  "Names map to indices only through comments. Evening includes index 1 (wrapping)" +
                  (", contrary to Spindle.md's evening description." if doc_says_evening_only_close else "."))


def ch08(r):
    t = r.text(TAILOR)
    targets = set(re.findall(r"keyframe_insert\('([^']+)'", t))
    clears = "shape_keys.animation_data_clear()" in t
    armature_only = "output('A_Counter',None)" in t and "{'ARMATURE','MESH'} if obj else {'ARMATURE'}" in t
    flex = req(re.search(r"\[(-?\d+(?:,-?\d+){4})\]\[action\]\+4\*wave", t), "finger flex table").group(1)
    flex = [int(x) for x in flex.split(",")]
    morph_curves = 0 if (targets == {"rotation_quaternion"} and clears and armature_only) else None
    measured = (f"keyed channels {sorted(targets)}; shape keys cleared {clears}; A_Counter exported armature-only "
                f"{armature_only}; morph curves in segment 3 = {morph_curves}; finger flex per action {flex}")
    v = DISPROVED if morph_curves == 0 else UNKNOWN
    return Result("CH-08", "characters", v, measured, ">=1 non-zero morph curve in segment 3; finger curl varies per action",
                  [at(TAILOR, t, "shape_keys.animation_data_clear()"), at(TAILOR, t, "keyframe_insert"), at(TAILOR, t, "output('A_Counter',None)")],
                  f"Hands clause holds ({len(set(flex))} distinct flex values). Assumes the imported A_Counter is this script's "
                  "output (cuts.json/imported.json are gitignored).")


def ch10(r):
    m, run, doc = r.text(MOTH), r.text(RUN), r.text(DOC)
    tm = body(m, r"void TendMoth\(\)")
    forced = "if(Customer && Segment!=MothGreeting)Orso->SetPosition(float(MothGreeting*MothAction+Rest),false);" in tm
    repick = req(re.search(r"else if\(!Customer && !Fits && \(Key\([^;]*?%(\d+)\)\)", tm), "re-pick").group(1)
    work = re.search(r"\{\{\d,\d,\d\},\{(\d),(\d),(\d)\}", tm)
    midday_has_greet = work and "3" in work.groups()
    test = "SetPosition(2.99f,false);OrsoSegment=0." in run and "SetPosition(3.01f,false)" in run \
        and "!=MothGreeting){Fail(TEXT(\"moth greeting\"))" in run
    # Replay the forced cut: segment 0 -> 1 at 3.01 s with a customer present.
    at_, seg_prev, greet, act = 3.01, 0.0, 3, 3.0
    seg = at_ // act
    landed = greet * act + (at_ - seg * act) if seg != seg_prev else at_
    p_skip = (int(repick) - 1) / int(repick)
    doc_two_in_three = "skipped two times in three" in doc
    ok = forced and test and midday_has_greet and 9.0 <= landed < 12.0
    measured = (f"forced cut lands at {landed:.2f} s; re-pick probability away from a customer {int(repick) - 1}/{repick}; "
                f"midday set contains greeting {bool(midday_has_greet)}; test asserts landing {test}")
    return Result("CH-10", "characters", PROVED if ok else DISPROVED, measured, "forced cut in [9,12) s in every phase",
                  [at(MOTH, m, "if(Customer && Segment!=MothGreeting)"), at(RUN, run, "SetPosition(2.99f")],
                  ("Spindle.md says 'skipped two times in three'; code gives "
                   f"{p_skip:.2f}." if doc_two_in_three else ""))


def ch11(r):
    m = r.text(MOTH)
    day = num(r"MarketDay=([\d.]+);", m, "MarketDay")
    start_third = "MarketStart=FPlatformTime::Seconds()-MarketDay/3.;" in m
    clock = "Day<1./3.?MarketMorning:Day<2./3.?MarketMidday:MarketEvening" in m
    logs = "UE_LOG(LogTemp,Display,TEXT(\"MOTH market %s\"),MarketName(Phase));" in m
    req(start_third and clock, "MarketClock shape")

    def phase(t):
        x = ((t + day / 3) % day) / day
        return "Morning" if x < 1 / 3 else "Midday" if x < 2 / 3 else "Evening"
    seq = [phase(t) for t in (0, 239.9, 240, 479.9, 480)]
    code_ok = seq == ["Midday", "Midday", "Evening", "Evening", "Morning"] and logs
    # A run log, not a quote: a .log or .txt holding the logged turn line for all three phases.
    evidence = [p for p in r.glob("Docs/**/*") if p.endswith((".log", ".txt"))
                and all(re.search(r"\bMOTH market " + ph + r"\b", (r.root / p).read_text(encoding="utf-8", errors="replace"))
                        for ph in ("Morning", "Midday", "Evening"))]
    measured = f"phase at t=0/239.9/240/479.9/480 s: {seq}; 'MOTH market' logged at turns {logs}; unswitched-run logs in repo {len(evidence)}"
    if not code_ok:
        v, miss = DISPROVED, []
    else:
        v, miss = (TESTED_ONLY, []) if evidence else (UNKNOWN, ["log of an unswitched run >= 480 s"])
    res = Result("CH-11", "characters", v, measured, "all three phases in one continuous run, 'MOTH market' at each turn",
                 [at(MOTH, m, "MarketStart="), at(MOTH, m, "int MarketClock()")],
                 "Code clauses hold. Clock is wall time (FPlatformTime): pauses and menus advance it.", missing=miss)
    return res


def porter_schedule(cart_x, far_x, carry_add, carry_mul, beat, speed, step=1 / 120, horizon=200.0):
    haul = (cart_x - far_x) / speed
    carry = (cart_x + carry_add) / speed * carry_mul
    st = [haul, haul + 1.5, haul + 1.5 + carry, haul + 1.5 + carry + beat,
          haul + 1.5 + carry + beat + carry, haul + 1.5 + carry + beat + carry + haul]
    seen, t = [], 0.0
    while t < horizon:
        s = 0
        while s < 6 and t >= st[s]:
            s += 1
        if not seen or seen[-1][0] != s:
            seen.append((s, round(t, 2)))
        t += step
    beat_len = next((b[1] for a, b in zip(seen, seen[1:]) if a[0] == 3), None)
    beat_start = next((a[1] for a in seen if a[0] == 3), None)
    return carry, st, seen, (None if beat_len is None else round(beat_len - beat_start, 2))


def ch12(r):
    po, doc = r.text(PORTER), r.text(DOC)
    cart_x = num(r"CartX=(-?[\d.]+)", po, "CartX")
    far_x = num(r"FarX=(-?[\d.]+)", po, "FarX")
    cm = req(re.search(r"Carry=\(CartX\+([\d.]+)\)/PorterSpeed\*([\d.]+);", po), "Carry formula")
    beat = num(r"const double Beat=([\d.]+);", po, "Beat")
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    carry, st, seen, beat_len = porter_schedule(cart_x, far_x, float(cm.group(1)), float(cm.group(2)), beat, speed)
    stages = [s for s, _ in seen]
    jump = abs(-float(cm.group(1)) - cart_x)
    sign_any_speed = cart_x + float(cm.group(1))
    measured = (f"Carry=({cart_x}+{cm.group(1)})/v*{cm.group(2)} = {carry:.3f} s at v={speed} (sign of {sign_any_speed:.2f} "
                f"for every v>0); stages reached {stages}; beat {beat_len} s (not {beat}); jump {jump:.2f} m cart->counter")
    v = DISPROVED if stages != [0, 1, 2, 3, 4, 5, 6] else UNKNOWN
    miss = [] if v == DISPROVED else ["morning-run log of 'MOTH porter ... stage' and 'path N samples clear M'"]
    return Result("CH-12", "characters", v, measured, "stages 0..6 in order, continuous positions, clear == samples",
                  [at(PORTER, po, "const double Carry="), at(PORTER, po, "static constexpr double CartX"), at(DOC, doc, "m/s")],
                  "PORTER_TABLE in Spindle.md was never filled; porter reuses SK_EX_Mara.", missing=miss)


def ch14(r):
    vp, cs, doc = r.json(D + "VendorPerf.json"), r.text(CHEATSHEET), r.text(DOC)
    line = req(vp.get("frameTimeMs", {}).get("LodMoth", {}).get("vendors"), "VendorPerf LodMoth")[0]
    n, lod2, lod1, lod0 = (int(x) for x in req(re.search(r"^(\d+) triangles (\d+) .* near (\d+) full (\d+)", line), "vendor line").groups())
    band = req(re.search(r"background (\d+)\D(\d+)K", cs), "background band")
    lo, hi = int(band.group(1)) * 1000, int(band.group(2)) * 1000
    per = re.search(r"Sef with clothes / Mara \| ([\d,]+) / ([\d,]+)", doc)
    avg1, avg2 = lod1 / n, lod2 / n
    measured = (f"{n} vendors: LOD1 avg {avg1:,.0f}, LOD2 avg {avg2:,.0f}, LOD0 per rig "
                f"{per.group(1) + ' / ' + per.group(2) if per else '?'}; Orso and porter triangle counts: none in repo")
    v = DISPROVED if avg1 > hi else UNKNOWN
    return Result("CH-14", "characters", v, measured, f"background band {lo:,}-{hi:,} at the LOD drawn at gameplay distance (LOD1 at the ~6 m stall view)",
                  [D + "VendorPerf.json", at(CHEATSHEET, cs, "Proposed NPC tiers"), at(DOC, doc, "Sef with clothes")],
                  "ASSUMPTION: bands are proposed, not owner-approved. LOD1 average above the band means at least one vendor is above it. Orso/porter UNKNOWN.")


def ch15(r):
    hits = []
    for rel in r.glob(SRC + "*"):
        if not rel.endswith((".inl", ".cpp", ".h")):
            continue
        txt = r.text(rel)
        for i, l in enumerate(txt.splitlines(), 1):
            for lit in re.findall(r'TEXT\("([^"]*)"\)', l):
                if "Orso" in lit:
                    kind = ("log" if "UE_LOG" in l else "asset path" if "/Game/" in lit
                            else "bench label" if rel.endswith("Benchmark.inl") else "player-facing")
                    hits.append((rel, i, lit, kind))
    porter_uses = []
    po = r.text(PORTER)
    for i, l in enumerate(po.splitlines(), 1):
        if "PorterName" in l and "FString PorterName" not in l:
            porter_uses.append((i, "log" if "UE_LOG" in l else "assign" if "PorterName=" in l else "other"))
    player = [h for h in hits if h[3] == "player-facing"]
    porter_player = [u for u in porter_uses if u[1] == "other"]
    measured = (f"'Orso' literals {len(hits)} ({', '.join(sorted({h[3] for h in hits}))}); player-facing {len(player)}; "
                f"porter name uses {[(i, k) for i, k in porter_uses]}")
    v = PROVED if player and porter_player else DISPROVED
    return Result("CH-15", "characters", v, measured, ">=1 player-visible string names Orso (and the porter)",
                  [SRC + "*.inl/.cpp/.h", at(PORTER, po, "PorterName=")],
                  "ASSUMPTION about 'named'. The sign 'Moth Salt Fish' carries the surname only.")


# ---------------------------------------------------------------- environment

def en01(r):
    sp, m, po = r.text(SPINDLE), r.text(MOTH), r.text(PORTER)
    dp = body(sp, r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)")
    tail = req(dp.split("if(!Moth)return;", 1), "Moth tail")[-1]
    marks = {
        "stock": 'Stock(TEXT("S02")' in dp,
        "brass balance": "// Brass balance" in tail and "Stock(TEXT(\"S10\")" in tail,
        "brine decal": "M_Brine_Decal" in m,
        "salt decal": "M_Salt_Decal" in m,
        "swept walk + broom": "// The swept walk" in tail and "// Broom against the post" in tail,
        "patched valance": "Ochre patch sewn over a tear" in tail,
        "ice cart (not evening)": "DrawCart(P)" in po and "if(GMarketPhase==MarketEvening)return;" in po,
        "refuse basket": "refuse basket" in tail,
        "worn lip band": "front lip" in tail,
        "brine helper": "BuildHelper(*Stall,*B);" in m,
    }
    k = sum(marks.values())
    v = TESTED_ONLY if k == 10 else DISPROVED
    return Result("EN-01", "environment", v, f"elements in code {k}/10" + ("" if k == 10 else f"; missing {[a for a, b in marks.items() if not b]}"),
                  "10 of 10 at the Moth pitch (cart absent in evening by design)",
                  [at(SPINDLE, sp, "static void DressPitch"), at(MOTH, m, "void DressDecals"), at(PORTER, po, "static void DrawCart")],
                  "Code presence only; visible presence rests on MothMorning.webp and Bench*Orso*.webp stills. Only the Moth pitch is dressed.")


def moth_castings(dp):
    cond = req(re.search(r'if\(([^()]*)\)\s*Stock\(TEXT\("S02"\)', dp), "S02 condition").group(1)
    tail = dp.split("if(!Moth)return;", 1)[1]
    extra = len(re.findall(r"\bStock\(TEXT\(", tail))
    out = []
    for phase in range(3):
        n = sum(condition(cond, {"Moth": True, "Phase": phase, "MarketEvening": 2, "N": k}) for k in (-1, 0, 1))
        out.append(n + extra)
    return out


def condition(expr, env):
    """Evaluate a C++ disjunction of simple terms (!X, A<B, A==B, A!=B) without eval()."""
    def val(tok):
        tok = tok.strip()
        return int(tok) if re.fullmatch(r"-?\d+", tok) else env[tok]
    def term(t):
        t = t.strip()
        if t.startswith("!"):
            return not val(t[1:])
        m = req(re.fullmatch(r"(\w+)\s*(<=|>=|==|!=|<|>)\s*(-?\w+)", t), f"term {t!r}")
        a, op, b = val(m.group(1)), m.group(2), val(m.group(3))
        return {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b, "==": a == b, "!=": a != b}[op]
    return any(term(t) for t in expr.split("||"))


def en02(r):
    sp = r.text(SPINDLE)
    dp = body(sp, r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)")
    cast = moth_castings(dp)
    parcels = "if(Moth && Phase==MarketMorning)for(int J=0;J<3;++J)" in dp
    salt = "if(Moth && Phase==MarketEvening && N!=0)" in dp
    rec = ""
    if r.has(MOTHJSON):
        mj = r.json(MOTHJSON)
        got = {}
        for key, val in [("Midday", mj.get("dressing"))] + [(p, mj.get("phases", {}).get(p, {}).get("dressing")) for p in ("Morning", "Evening")]:
            if val:
                got[key] = int(re.search(r"castings (\d+)", val[0]).group(1))
        rec = f"; Moth.json castings {got}"
    ok = cast == [4, 4, 2] and parcels and salt
    return Result("EN-02", "environment", PROVED if ok else DISPROVED,
                  f"castings Morning/Midday/Evening {cast}; morning parcels {parcels}; evening salt heaps {salt}{rec}",
                  "castings 4 / 4 / 2 with parcels in the morning and salt in the evening",
                  [at(SPINDLE, sp, 'Stock(TEXT("S02")'), at(SPINDLE, sp, "if(!Moth)return;")])


def en03(r):
    m, mk = r.text(MOTH), r.text(MASKS)
    dd = body(m, r"void DressDecals\(const FSpindle& Stall,const FBrick& B\)")
    lays = len(re.findall(r"\bLay\((Brine|Salt),", dd))
    decal = "NewObject<UDecalComponent>" in dd
    size = int(req(re.search(r"^N=(\d+)", mk, re.M), "mask size").group(1))
    ok = lays == 4 and decal and size == 2048
    return Result("EN-03", "environment", TESTED_ONLY if ok else DISPROVED,
                  f"decal components {lays}; UDecalComponent {decal}; mask size {size}; added triangles 0 (decals)",
                  "4 deferred decal components, 2K masks, 0 added triangles",
                  [at(MOTH, m, "void DressDecals"), at(MASKS, mk, "N=")],
                  "Materials load at run time (code logs 'MOTH decals missing' otherwise); GPU cost unmeasured; DECAL_TABLE unfilled.")


def en05(r):
    m = r.text(MOTH)
    teeth = req(re.search(r"const int Teeth=I\?(\d+):(\d+);", m), "teeth")
    big, small = int(teeth.group(1)), int(teeth.group(2))
    ph = body(m, r"void PoseHelper\(\)")
    k0 = req(re.search(r"Helper\[0\]->SetRelativeTransform\(FTransform\(FQuat\(Z::ForwardVector,(-?)HelperTheta(?:\*([\d.]+))?\)", ph), "pinion pose")
    k1 = req(re.search(r"Helper\[1\]->SetRelativeTransform\(FTransform\(FQuat\(Z::ForwardVector,(-?)HelperTheta(?:\*([\d.]+))?\)", ph), "wheel pose")
    f = lambda g: (-1 if g.group(1) else 1) * (float(g.group(2)) if g.group(2) else 1.0)
    ratio = f(k1) / f(k0)
    writers = [l for l in m.splitlines() if re.search(r"\bHelperTheta\s*=(?!=)", l) and not l.strip().startswith("double ")]
    ok = ratio == -small / big and len(writers) == 1
    return Result("EN-05", "environment", PROVED if ok else DISPROVED,
                  f"wheel/pinion angle ratio {ratio:g}; teeth {small}/{big}; single writer of HelperTheta {len(writers) == 1}",
                  f"ratio exactly -{small}/{big} on every call, from one shaft angle",
                  [at(MOTH, m, "void PoseHelper()"), at(MOTH, m, "const int Teeth")])


def en16(r):
    m, a = r.text(MOTH), r.text(AUDIO)
    th = body(m, r"void TurnHelper\(\)")
    own = re.findall(r'StartLoop\(TEXT\("(\w+)"\),Helper\[', a)
    others = [rel for rel in r.glob(SRC + "*") if rel != AUDIO and own
              and own[0] in (r.root / rel).read_text(encoding="utf-8", errors="replace")]
    own_elsewhere = bool(others)
    run = r.text(RUN)
    visit = r.text(VISIT) + body(run, r"bool ReadPitch\(\)")
    have = {
        "job": "brine helper" in m,
        "schedule": bool(re.search(r"GMarketPhase|MarketClock", th)),
        "own sound": bool(own) and not own_elsewhere,
        "player interaction": bool(re.search(r"\bHelper\b", visit)),
        "inspection view": bool(re.search(r"Inspect\w*\(.*Helper|Helper.*Inspect", m + visit)),
    }
    k = sum(have.values())
    return Result("EN-16", "environment", PROVED if k == 5 else DISPROVED,
                  f"present {k}/5 {have}; WardLoom also used in {others[:3]}",
                  "job, phase schedule, own sound, interaction, inspection view: 5/5",
                  [at(MOTH, m, "void TurnHelper()"), at(AUDIO, a, "WardLoom"), VISIT, RUN])


def en06(r):
    vd, st = r.text(VENDORS), r.json(D + "Street.json")
    sv = body(vd, r"void SeatVendors\(\)")
    skip = 'if(Item.Title.StartsWith(TEXT("Moth Salt Fish")))continue;' in sv
    lod = "B->LOD!=2" in sv
    turn = "Dt*140." in body(vd, r"void TendVendors\(\)")
    main = next((int(x.split()[3]) for x in st.get("markets", []) if x.startswith("-12 4 ")), None)
    seated = None
    if r.has(MOTHJSON):
        seated = int(re.match(r"(\d+)", r.json(MOTHJSON)["vendors"][0]).group(1))
    code_ok = skip and lod and turn and main is not None
    expected = main - 1 if main else None
    v = DISPROVED if not code_ok else (TESTED_ONLY if seated == expected == 15 else UNKNOWN)
    return Result("EN-06", "environment", v,
                  f"pitches on (-12,4) {main}; code seats every non-Moth pitch -> {expected}; recorded seated {seated}; turn 140 deg/s {turn}",
                  "15 of 15 on the main parcel", [at(VENDORS, vd, "Moth Salt Fish"), D + "Street.json", MOTHJSON],
                  "Vendor title goes to the log only. Pitches on (-12,3)/(-11,3) have no vendors (scope ambiguity). Seated count is from Moth.json (older module).")


def trade_stock(dp):
    seg = dp[dp.index("if(Kind==0)"):dp.index("// The tin measure rack")]
    parts = re.split(r"\belse if\(Kind==(\d)\)|\belse\s*\n", seg)
    branches = {0: re.findall(r'Stock\(TEXT\("(\w+)"\)', parts[0])}
    rest = [p for p in parts[1:] if p is not None]
    i = 0
    while i < len(rest):
        if rest[i].strip().isdigit():
            branches[int(rest[i])] = re.findall(r'Stock\(TEXT\("(\w+)"\)', rest[i + 1])
            i += 2
        else:
            branches[3] = re.findall(r'Stock\(TEXT\("(\w+)"\)', rest[i])
            i += 1
    seeded_ids = bool(re.search(r"Stock\((?!TEXT\()", seg))
    return branches, seeded_ids


def en07(r):
    sp = r.text(SPINDLE)
    dp = body(sp, r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)")
    branches, seeded = trade_stock(dp)
    fixed = all(branches.get(k) for k in (1, 2, 3)) and not seeded
    measured = f"per-trade item sets {dict(sorted(branches.items()))}; IDs depend on seed: {seeded}"
    return Result("EN-07", "environment", DISPROVED if fixed else UNKNOWN, measured,
                  "same-trade pitches differ in item set or arrangement (not only twist/handedness)",
                  [at(SPINDLE, sp, "if(Kind==0)"), at(SPINDLE, sp, "else if(Kind==1)")],
                  "Counterexample: any two pear-house pitches carry the identical set " + str(branches.get(1)) +
                  ". ASSUMPTION: rotation/scale jitter is not a distinct layout.")


def en08(r):
    sp = r.text(SPINDLE)
    dp = body(sp, r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)")
    branches, _ = trade_stock(dp)
    tail = dp.split("if(!Moth)return;", 1)[1]
    used = set(re.findall(r'Stock\(TEXT\("(\w+)"\)', tail))
    names = {1: "pear houses", 2: "potters", 3: "instrument makers"}
    links = {names[k]: bool(used & (set(branches[k]) - set(branches[0]))) for k in (1, 2, 3)}
    k = sum(links.values())
    return Result("EN-08", "environment", PROVED if k == 3 else DISPROVED, f"fish-trade links {k}/3 {links}",
                  "at least one concrete link to each of the other three trades",
                  [at(SPINDLE, sp, "// Brass balance")], "Only link found: the pear-house weight in Orso's balance.")


def tower_attrs(fa):
    massing = {}
    for fam in ("Condenser", "Pressure", "Store", "Bell"):
        mm = req(re.search(r"Family==Tower%s\)\{([^}]*)\}" % fam, fa), f"massing {fam}").group(1)
        tiers = int(req(re.search(r"Tiers=(\d)", mm), f"tiers {fam}").group(1))
        sb = re.search(r"Setback=([\d.]+)", mm)
        massing[fam] = (tiers, float(sb.group(1)) if sb else None)
    return massing


def window_count(fam, w, n, front):
    c = max(3, min(7 if front else 5, int(w / (2.16 + .213 * (n % 4)))))
    if fam == 0:
        c = max(6, min(12, int(w / 1.25)))
    elif fam == 1:
        c = max(4, min(9, int(w / 1.7)))
    elif fam == 2:
        c = max(2, min(4, int(w / 4.3)))
    return c


def en09(r):
    tw, fa, bo = r.text(TOWERS), r.text(FACADES), r.text(BOROUGH)
    fam = body(tw, r"static int VeyTowerFamily\(const FLot& L\)")
    cover = "if(Plain || L.Floors<17)return TowerNone;" in fam and "return (L.Seed/53)%4;" in fam
    nonneg = "&0x7fffffffU" in bo and "int Seed=Key(" in bo
    mass = tower_attrs(fa)
    req("Family==TowerCondenser)Count=FMath::Clamp(int(W/1.25),6,12)" in fa, "window rhythm table")
    win_equal = []
    for a, b in itertools.combinations(range(4), 2):
        for wi in range(200, 4001):
            w = wi / 100
            if any(window_count(a, w, n, f) == window_count(b, w, n, f) for n in range(4) for f in (0, 1)):
                win_equal.append((a, b, w))
                break
    fams = list(mass)
    same_tiers = [(x, y) for x, y in itertools.combinations(fams, 2) if mass[x][0] == mass[y][0]]
    ok = cover and nonneg and not win_equal and not same_tiers
    measured = (f"coverage of Floors>=17 with Seed>=0: {cover and nonneg}; massing (tiers, setback) {mass}; "
                f"window-count collisions over W 2-40 m {win_equal}; pairs with equal tier/setback count {same_tiers}")
    return Result("EN-09", "environment", PROVED if ok else DISPROVED, measured,
                  "every tall lot assigned; all 5 attributes differ for each of the 6 family pairs",
                  [at(TOWERS, tw, "static int VeyTowerFamily"), at(FACADES, fa, "Family==TowerCondenser){Tiers"),
                   at(FACADES, fa, "Family==TowerCondenser)Count"), at(BOROUGH, bo, "int Seed=Key(")],
                  "ASSUMPTION: 'setbacks' compared as the number of setback steps. Spindle.md also records the lower floors unchanged.")


def en10(r):
    tw, doc = r.text(TOWERS), r.text(DOC)
    sig = req(re.search(r"static int VeyTowerFamily\(([^)]*)\)", tw), "VeyTowerFamily signature").group(1)
    fam = body(tw, r"static int VeyTowerFamily\([^)]*\)")
    neighbour = "," in sig or bool(re.search(r"Neighbo|Adjacent|Lots\[", fam))
    # Gaps pass: a lattice crown style. Reported only. The frozen threshold needs a neighbour
    # conflict pass, and the lattice repeats a style inside one 45 m cell and between some cells
    # about 405 m apart, inside a 420 m street view.
    lattice = bool(re.search(r"static int VeyTowerStyle\(const FLot& L\)", tw))
    lower = bool(re.search(r"lower (floors?|storeys?|stories)[^.]{0,60}\b(repeat|unchanged|same)|(repeat|unchanged|same)[^.]{0,40}lower (floors?|storeys?|stories)", doc, re.I))
    v = PROVED if neighbour and not lower else DISPROVED
    return Result("EN-10", "environment", v,
                  f"family function inputs ({sig}); neighbour conflict pass {neighbour}; lattice crown style {lattice}; lower floors unchanged per Spindle.md {lower}",
                  "0 adjacent same-family pairs via a neighbour conflict pass; lower floors vary",
                  [at(TOWERS, tw, "static int VeyTowerFamily"), at(DOC, doc, "lower floors")],
                  "Without a conflict pass adjacent repeats occur by seed chance; the view-shed enumeration is not in the repo.")


# ---------------------------------------------------------------- systems

def sy01(r):
    run = r.text(RUN)
    rp = body(run, r"bool ReadPitch\(\)")
    tally_cond = ('Stall->Title.StartsWith(TEXT("Moth Salt Fish")) && (Clippings.Contains(Flag) || Pawn->Has(Flag)) '
                  '&& !Clippings.Contains(Tally) && !Pawn->Has(Tally)') in rp
    returns_first = rp.find("return true;", rp.find("Clippings.Add(Tally);")) < rp.find("Clippings.Add(Flag);")
    nums = list(map(int, re.findall(r"Paid for (\d+) litres\. The porter's chit says (\d+)\. The drum took (\d+)", rp)[0]))
    imp = body(run, r"int Impressions\(\)const")
    counts_only = 'spindle_docket_%d' in imp and "I<4" in imp and "tally" not in imp
    deduction = "The fifty litres missing from Moth's ice" in run
    ok = tally_cond and returns_first and nums == [240, 240, 190] and counts_only and deduction and nums[0] - nums[2] == 50
    return Result("SY-01", "systems", PROVED if ok else DISPROVED,
                  f"tally once-guard {tally_cond}; returns before counting {returns_first}; figures {nums}; "
                  f"Impressions counts docket flags only {counts_only}; deduction 50 L line {deduction}",
                  "tally shown once; Impressions unchanged; deduction contains the 50 L line",
                  [at(RUN, run, "Ice tally"), at(RUN, run, "int Impressions()const"), at(RUN, run, "fifty litres")])


def sy02(r):
    run = r.text(RUN)
    imp = body(run, r"int Impressions\(\)const")
    rp = body(run, r"bool ReadPitch\(\)")
    req("Total+=Clippings.Contains(Flag)||Pawn->Has(Flag);" in imp and "for(int I=0;I<4;++I)" in imp, "Impressions shape")
    req('FString::Printf(TEXT("spindle_docket_%d"),Stall->Trade)' in rp and "if(After==4)VerdictAfter=6.;" in rp, "ReadPitch shape")
    # Model: flags are a set; reading adds trade flag (or the tally once); a deduction fires at 4.
    passed = total = 0
    for order in itertools.permutations(range(4)):
        for dups in itertools.product((1, 2), repeat=4):
            flags, fired = set(), False
            for trade, times in zip(order, dups):
                for _ in range(times):
                    flags.add(trade)
                    fired |= len(flags) == 4
            total += 1
            passed += len(flags) == 4 and fired
    perms = len(list(itertools.permutations(range(4))))
    return Result("SY-02", "systems", PROVED if passed == total else DISPROVED,
                  f"{perms} orders x 16 duplicate patterns: {passed}/{total} reach 4 receipts and the deduction",
                  "24 of 24 orders with any duplicates", [at(RUN, run, "int Impressions()const"), at(RUN, run, "bool ReadPitch()")],
                  "Model of Impressions()/ReadPitch(): receipts are the set of spindle_docket_<trade> flags.")


def sy03(r):
    vs = r.text(VISIT)
    key = "Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)"
    op = bool(re.search(re.escape(key) + r"\)\s*\n\s*if\(auto\* D=R\.NearCopper\(\)\)\{R\.Operate\(\*D\);", vs))
    rd = bool(re.search(r"\(" + re.escape(key) + r"\) && \(R\.CallBell\(\) \|\| R\.ReadPitch\(\)\)", vs))
    bottom = "FaceButton_Bottom" in "\n".join(l for l in vs.splitlines() if "ReadPitch" in l or "Operate" in l)
    ok = op and rd and not bottom
    return Result("SY-03", "systems", PROVED if ok else DISPROVED,
                  f"G/FaceButton_Left -> Operate {op}; -> ReadPitch {rd}; FaceButton_Bottom on these lines {bottom}",
                  "both keys route to Operate and ReadPitch", [at(VISIT, vs, "R.ReadPitch()")],
                  "Keys are polled in code, not bound in DefaultInput.ini. FaceButton_Left is Xbox X.")


def sy06(r):
    m = r.text(MOTH)
    tm = body(m, r"void TurnMarket\(\)")
    keys = re.findall(r"FIntPoint\((-?\d+),(-?\d+)\)", tm)
    touches = bool(re.search(r"Checkpoint|Save|StoryTime|Clock\(", tm.replace("MarketClock()", "")))
    ok = sorted(keys) == sorted([("-12", "4"), ("-12", "3"), ("-11", "3")]) and not touches
    res = ch11(r)
    v = DISPROVED if not ok else (UNKNOWN if res.verdict == UNKNOWN else res.verdict)
    return Result("SY-06", "systems", v, f"retired keys {keys}; touches story time/save {touches}; turns {res.measured.split(';')[0]}",
                  "turns at 240 s and 480 s; only (-12,4), (-12,3), (-11,3) retire", [at(MOTH, m, "void TurnMarket()")],
                  "Code clauses hold; no committed log of an unswitched run.", missing=res.missing)


def sy07(r):
    fails, counter, nonvac = [], 0, 0
    for phase, packaged, rel, d in bench_runs(r):
        for s in d["stops"]:
            if not s["stand"]:
                fails.append(f"{rel} stop {s['index']} {s['name']} frame {s['frame']} stand false")
        for s in d["stops"]:
            if s["name"] in ("Orso's counter", "Pear house", "Pottery", "Instruments"):
                nonvac += 1
                counter += bool(s["counterSolid"])
    stand_pass = 6 * 9 - len(fails)
    v = DISPROVED if fails else TESTED_ONLY
    return Result("SY-07", "systems", v, f"stand {stand_pass}/54 over 6 runs; counter centre blocked {counter}/{nonvac} non-vacuous",
                  "stand 27/27 per build; counter 12/12", [x[2] for x in BENCH] + [BENCHSRC + ":156-157"],
                  ("Smallest counterexample: " + fails[0] + ". " if fails else "") +
                  "'stand' is Allowed(Here) at a scripted point, not physics collision.")


def sy08(r):
    ok, total, bad = 0, 0, []
    for phase, packaged, rel, d in bench_runs(r):
        prev = None
        for s in d["stops"]:
            if s["name"] in ("Orso's counter", "Pear house", "Pottery", "Instruments"):
                total += 1
                rise = prev is None or s["receipts"] >= prev
                if s["prompt"] and rise and s["receipts"] >= 1:
                    ok += 1
                else:
                    bad.append(f"{rel} {s['name']}")
                prev = s["receipts"]
    v = TESTED_ONLY if ok == total == 24 else DISPROVED
    return Result("SY-08", "systems", v, f"trade stops with expected-trade prompt and docket read {ok}/{total} (12 per build)",
                  "12 of 12 non-vacuous per build", [x[2] for x in BENCH] + [BENCHSRC + ":155"],
                  ("Failures: " + "; ".join(bad[:3]) + ". " if bad else "") +
                  "Prompt is Near->Trade==Stop.Trade, not a visible UI prompt; true by definition at non-counter stops.")


def sy09(r):
    po, doc = r.text(PORTER), r.text(DOC)
    nocol = "C->SetCollisionEnabled(ECollisionEnabled::NoCollision);" in body(po, r"void SeatPorter\(\)")
    tp = body(po, r"void TendPorter\(\)")
    uses_player = bool(re.search(r"\bHere\b|Allowed\(", tp))
    solid_only_parked = "B->Solid.Add" in body(po, r"void ParkCart\(\)") and "Solid" not in tp.replace("ParkCart", "")
    admitted = "she walks through; no avoidance" in doc
    v = DISPROVED if nocol and not uses_player else UNKNOWN
    return Result("SY-09", "systems", v,
                  f"porter NoCollision {nocol}; path depends on player {uses_player}; cart solid only when parked {solid_only_parked}",
                  "0 interpenetrations in a scripted block test",
                  [at(PORTER, po, "NoCollision"), at(PORTER, po, "void ParkCart()"), at(DOC, doc, "no avoidance")],
                  "Positions are a function of time only, so a player standing on the walk line is passed through" +
                  (" (Spindle.md admits it)." if admitted else "."))


# ---------------------------------------------------------------- audio

def au01(r):
    a, td = r.text(AUDIO), r.text(TIDE)
    mm = body(a, r"void MountMarketAudio\(\)")
    loops = re.findall(r"StartLoop\(TEXT\(\"(\w+)\"\)", mm)
    via = "Pawn->Sound->LoopOn(Name,Mount,Offset,Level,Machine)" in a
    lo = body(td, r"UAudioComponent\* UTideAudio::LoopOn\(")
    emit = "Emit(Wave, bMachine ? ESpace::Machine : ESpace::Swarm, Offset, Parent, Level)" in lo
    em = body(td, r"UAudioComponent\* UTideAudio::Emit\(")
    flags = {f: f in em for f in ("A.bSpatialize = true;", "SPATIALIZATION_Default", "A.bAttenuateWithLPF = true;",
                                   "A.bEnableOcclusion = true;", "A.bEnableReverbSend = true;")}
    two_d = bool(re.search(r"Cue\(|PlaySound\w*\(|SpawnSound\w*\(|CreateSound2D\(", strip_code(a)))
    starts = {}
    for phase, packaged, rel, d in bench_runs(r):
        starts[rel.split("/")[-1]] = len(d.get("audioStarts", []))
    ok = via and emit and all(flags.values()) and not two_d and len(loops) >= 3  # every loop in MountMarketAudio, at least the original 3
    return Result("AU-01", "audio", PROVED if ok else DISPROVED,
                  f"loops {loops} (cart loop only when Cart exists); LoopOn->Emit {emit}; attenuation {sum(flags.values())}/5; 2D calls {two_d}; recorded starts {starts}",
                  "every market loop (at least the original 3; 2 in the evening) on the spatial path; none 2D",
                  [at(AUDIO, a, "StartLoop(TEXT"), at(TIDE, td, "UTideAudio::LoopOn"), at(TIDE, td, "A.bSpatialize = true;")])


def au03(r):
    a = r.text(AUDIO)
    radius = re.search(r"\(Here-Stall->Centre\)\.Size\(\)<([\d.]+)", a)
    bad = []
    for phase, packaged, rel, d in bench_runs(r):
        for s in d["stops"]:
            if s["name"] in ("Orso's counter", "Pear house", "Pottery", "Instruments", "Market row") and "room Old Chimes" not in s["audio"]:
                bad.append(f"{rel} stop {s['index']} {s['name']} frame {s['frame']}: '{s['audio'].split(';')[-1].strip()}'")
    v = DISPROVED if radius or bad else TESTED_ONLY
    return Result("AU-03", "audio", v,
                  f"switch rule: {'radius ' + radius.group(1) + ' m from the Moth stall' if radius else 'not a radius'}; market stops outside the room {len(bad)}",
                  "room 'Old Chimes' at every market stop and 'street' beyond; boundary matches the parcels",
                  [at(AUDIO, a, "Size()<"), BENCHSRC + ":89-92 (Instruments is FindPitch on block (-12,4))"] + [x[2] for x in BENCH],
                  ("Smallest counterexample: " + bad[0] + "." if bad else ""))


def au04(r):
    a, po = r.text(AUDIO), r.text(PORTER)
    header = "Three installed ElevenLabs masters, never regenerated" in a
    voices = bool(re.search(r"Speak|Speech|Voice\w*\(|FishAudio|Fish Audio", a + po, re.I) and re.search(r"Speak\(|FishAudio", a + po))
    ledgers = r.glob("**/*.ledger.json")
    miss = [] if ledgers else ["*.ledger.json / provider ledger (gitignored)"]
    v = DISPROVED if voices or not header else (UNKNOWN if miss else TESTED_ONLY)
    return Result("AU-04", "audio", v, f"SFX header says installed ElevenLabs masters {header}; voice calls in pass {voices}; ledgers in repo {len(ledgers)}",
                  "0 routing violations; 0 unapproved charges", [at(AUDIO, a, "ElevenLabs"), ".gitignore (AGENTS.md, *.ledger.json)"],
                  "Spend cannot be established from the repository.", missing=miss)


def au08(r):
    td = r.text(TIDE)
    table = req(re.search(r"constexpr FLocationMix Locations\[\] = \{(.*?)\};", td, re.S), "Locations table").group(1)
    music = re.findall(r'^\s*\{TEXT\("(\w+)"\), TEXT\("\w+"\), \{', table, re.M)
    sl = body(td, r"void UTideAudio::SetLocation\(int32 InLocation\)")
    guard_same_music = bool(re.search(r"Locations\[[^\]]+\]\.Music\s*==|Music\s*!=|SameMusic", sl))
    # Later shape (gaps pass): a flag that is exactly "score playing && same Music", and a top-level
    # "if (flag) { ... return; }" before the new StartLoop whose block starts and retires nothing.
    if not guard_same_music:
        code = strip_code(sl)
        flag = re.search(r"const bool (\w+)\s*=\s*Score\.IsValid\(\)\s*&&\s*Score->IsPlaying\(\)\s*&&\s*"
                         r"FCString::Strcmp\(\s*TidePcm::Locations\[Next\]\.Music\s*,\s*TidePcm::Locations\[Area\]\.Music\s*\)\s*==\s*0\s*;", code)
        if flag:
            start = code.find("StartLoop(TidePcm::Locations[Area].Music")
            for ret in re.finditer(r"\bif\s*\(\s*" + flag.group(1) + r"\s*\)\s*\{([^{}]*)\}", code):
                blk = ret.group(1)
                if (re.search(r"\breturn\s*;", blk) and not re.search(r"StartLoop|RetireLoop|\bScore\s*=", blk)
                        and depth_at(code, ret.start()) == 0 and not re.search(r"\bif\s*\([^()]*\)\s*$", code[:ret.start()])
                        and start != -1 and ret.start() < start):
                    guard_same_music = True
                    break
    restarts = "StartLoop(TidePcm::Locations[Area].Music" in sl and "RetireLoop(Score" in sl and not guard_same_music
    same = len(music) > 5 and music[4] == music[5]
    v = DISPROVED if restarts else PROVED
    return Result("AU-08", "audio", v,
                  f"street area 4 music '{music[4] if len(music) > 4 else '?'}', Old Chimes area 5 music '{music[5] if len(music) > 5 else '?'}' (same {same}); "
                  f"SetLocation starts a new score loop on any area change without a same-track guard: {restarts}",
                  "0 music restarts on boundary crossings", [at(TIDE, td, "constexpr FLocationMix Locations"), at(TIDE, td, "void UTideAudio::SetLocation")],
                  "Bench records show the room changing between stops, so the crossing occurs on the route.")


# ---------------------------------------------------------------- fidelity and performance

def fp02(r):
    hits = [p for p in r.glob("**/*.json") if "SK_Orso" in (r.root / p).read_text(encoding="utf-8", errors="replace")
            and re.search(r"skin|roundtrip|round-trip", (r.root / p).read_text(encoding="utf-8", errors="replace"), re.I)]
    return Result("FP-02", "fidelity_performance", UNKNOWN, f"round-trip comparator outputs for SK_Orso/SK_Oilskin in repo: {len(hits)}",
                  "comparator passes with --materials and --skin", [".agents/skills/unreal-import-fidelity/SKILL.md"],
                  "Comparator output is not committed.", missing=[] if hits else ["comparator output for SK_Orso and SK_Oilskin"])


def fp04(r):
    res = []
    for phase, packaged, rel, d in bench_runs(r):
        s = stops_by_name(d)["Orso's counter"]
        res.append((s["mapsResident"], s["maps"]))
    resident_all = all(a == b for a, b in res)
    sharp = [p for p in r.glob(D + "*") if re.search(r"(Orso|Moth).*(Sharp|Native)|(Sharp|Native).*(Orso|Moth)", p)]
    v = DISPROVED if not resident_all else (TESTED_ONLY if sharp else UNKNOWN)
    return Result("FP-04", "fidelity_performance", v, f"Orso-stop residency {res}; native-resolution sharpness evidence {len(sharp)}",
                  "resident == total at each stop plus a visible-sharpness check", [x[2] for x in BENCH],
                  "Full mip residency alone cannot establish visible sharpness.", missing=[] if sharp else ["native-resolution close captures"])


def fp05(r):
    mj, cs = r.json(MOTHJSON), r.text(CHEATSHEET)
    floor = int(req(re.search(r"Texture floor \| (\d+)", cs), "texture floor").group(1))
    small = []
    for e in mj.get("vendorMaps", []):
        name, size = e.split()
        w, h = map(int, size.split("x"))
        if min(w, h) < floor:
            small.append((name, size))
    v = DISPROVED if small else UNKNOWN
    return Result("FP-05", "fidelity_performance", v, f"vendor maps below {floor}: {len(small)} of {len(mj.get('vendorMaps', []))} (e.g. {small[:1]})",
                  f"minimum {floor} px; counter goods 1024-2048 px/m", [MOTHJSON + " vendorMaps", at(CHEATSHEET, cs, "Texture floor")],
                  f"Moth.json is from module {mj.get('module', '?')[:8]}; the vendor textures are content assets not changed by later source. px/m audit absent.")


def fp06(r):
    bc, cs = r.json(D + "BenchCompareChimes.json"), r.text(CHEATSHEET)
    thr = float(req(re.search(r"mean RGB < (\d+(?:\.\d+)?) of 255", cs), "frame-diff threshold").group(1))
    deltas = [(p, s["name"], s["meanDelta"]) for p in PHASES for s in bc[p]["stops"]]
    worst = max(deltas, key=lambda x: x[2])
    ok = len(deltas) == 27 and worst[2] < thr and abs(worst[2] - bc.get("worstMeanDelta", -1)) < 1e-9
    v = TESTED_ONLY if ok else (DISPROVED if worst[2] >= thr else UNKNOWN)
    return Result("FP-06", "fidelity_performance", v, f"{len(deltas)} matched frames; worst {worst[2]} at {worst[0]} {worst[1]}",
                  f"max < {thr:g}", [D + "BenchCompareChimes.json", at(CHEATSHEET, cs, "mean RGB")],
                  "One sampled frame per stop; consistency between builds, not fidelity.")


def review_records(r):
    found = []
    for p in r.glob("Docs/**/*.md") + r.glob("Docs/**/*.json"):
        txt = (r.root / p).read_text(encoding="utf-8", errors="replace")
        if re.search(r"(geometry|triangle)[- ]review (record|approved|signed)|\"geometryReview\"", txt, re.I):
            found.append(p)
    return found


def fp07(r):
    city, mj, doc = r.text(CITY), r.json(MOTHJSON), r.text(DOC)
    combined = req(re.search(r"([\d.]+) million combined", city), "combined trigger").group(1)
    trig = float(combined) * 1e6
    arrival = int(req(re.search(r"Arrival geometry with the tower families \| ([\d,]+) faces", doc), "arrival").group(1).replace(",", ""))
    vend_full = int(re.search(r"full (\d+)", mj["vendors"][0]).group(1))
    exceeded = [x for x in (("arrival", arrival), ("vendors LOD0", vend_full)) if x[1] > trig]
    reviews = review_records(r)
    v = DISPROVED if exceeded and not reviews else (PROVED if not exceeded or reviews else UNKNOWN)
    return Result("FP-07", "fidelity_performance", v, f"triggers exceeded {exceeded} (Moth.json skyline {mj['skyline']['geometryAfter']:,}); review records {reviews}",
                  f"a documented review per exceeded trigger (>{trig:,.0f} combined)", [at(CITY, city, "million combined"), at(DOC, doc, "Arrival geometry with"), MOTHJSON])


def fp08(r):
    city, doc, vp = r.text(CITY), r.text(DOC), r.json(D + "VendorPerf.json")
    pct = float(req(re.search(r"or a (\d+)% rise at one stop", city), "rise trigger").group(1))
    arrival = int(req(re.search(r"Arrival geometry with the tower families \| ([\d,]+) faces", doc), "arrival").group(1).replace(",", ""))
    line = vp["frameTimeMs"]["LodMoth"]["vendors"][0]
    lod2, lod1 = int(re.search(r"triangles (\d+)", line).group(1)), int(re.search(r"near (\d+)", line).group(1))
    r2, r1 = 100 * lod2 / arrival, 100 * lod1 / arrival
    reviews = review_records(r)
    v = DISPROVED if r2 > pct and not reviews else (PROVED if r2 <= pct else UNKNOWN)
    return Result("FP-08", "fidelity_performance", v, f"vendors alone: LOD2 {r2:.2f}%, LOD1 {r1:.2f}% of {arrival:,}; review records {reviews}",
                  f"rise <= {pct:g}% or reviewed", [at(CITY, city, "% rise"), at(DOC, doc, "Arrival geometry with"), D + "VendorPerf.json"],
                  "Spindle.md's '3%' limit is the agent's own; vendors-only is a lower bound on the pass's rise.")


def fp10(r):
    films, rel_, bs, po, doc = r.json(D + "Films.json"), r.json(D + "Release.json"), r.text(BENCHSRC), r.text(PORTER), r.text(DOC)
    route = re.findall(r'\{TEXT\("([^"]+)"\),([\d.]+),(-?\d)\}', bs)
    cart_start = next(float(s) for n, s, _ in route if n == "Ice cart")
    sha = {f["source"]: f["sha256"] for f in films["films"]}
    rows, okshape = [], True
    for phase, packaged, rel, d in bench_runs(r):
        okshape &= d["frames"] == d["seconds"] * d["rate"] == 3600 and d["rate"] == 12 and len(d["stops"]) == 9
        if not packaged:
            rows.append((phase, sha.get(d["film"]) == d["filmSha"]))
    verified = sorted(rel_.get("verified", [])) == sorted(f["name"] for f in films["films"])
    # When does the porter leave, in wall seconds after the visitor starts?
    cm = re.search(r"Carry=\(CartX\+([\d.]+)\)/PorterSpeed\*([\d.]+);", po)
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    carry, st, seen, _ = porter_schedule(num(r"CartX=(-?[\d.]+)", po, "CartX"), num(r"FarX=(-?[\d.]+)", po, "FarX"),
                                         float(cm.group(1)), float(cm.group(2)), num(r"Beat=([\d.]+)", po, "Beat"), speed)
    leave = seen[-1][1]
    morning = r.json(f"{D}BenchMorning.json")
    spawn = max(float(x[3]) for x in morning["audioStarts"])
    prev, wall = 0, 0.0
    for s in morning["stops"]:
        if s["name"] == "Ice cart":
            break
        wall += (s["frame"] - prev) * s["meanMs"] / 1000
        prev = s["frame"]
    delivery_at_cart = spawn + leave >= min(cart_start, wall)
    ok = okshape and all(x for _, x in rows) and verified and delivery_at_cart
    v = PROVED if ok else DISPROVED
    return Result("FP-10", "fidelity_performance", v,
                  f"3600 frames at 12 fps x9 stops in all 6 runs {okshape}; editor film sha == Films.json {rows}; release verified {verified}; "
                  f"porter gone by ~{spawn + leave:.1f} s wall (spawn <= {spawn:.2f} s + {leave:.1f} s) vs Ice cart stop at {cart_start:g} s film / ~{wall:.0f} s wall",
                  "one take >= 300 s, 9/9 stops in order, delivery shown, SHA-256 matches Films.json",
                  [D + "Films.json", D + "Release.json", at(BENCHSRC, bs, "Ice cart"), at(PORTER, po, "const double Carry=")] + [x[2] for x in BENCH],
                  "Film bytes are not in the repo, so hashes are compared record-to-record only. Pawn jumps per stop with Stream(true); "
                  "the camera is scripted. Counterexample: BenchMorning.json 'Ice cart' (frame 1176-1464) after the porter has left.")


def fp21(r):
    mods = {}
    for phase, packaged, rel, d in bench_runs(r):
        mods.setdefault("packaged" if packaged else "editor", set()).add(d["module"])
    mj = r.json(MOTHJSON)
    st = r.json(D + "Street.json") if r.has(D + "Street.json") else {}
    bench_mods = set().union(*mods.values())
    stale = [(MOTHJSON, mj.get("module", "")[:8])] if mj.get("module") not in bench_mods else []
    if st.get("module") and st["module"] not in bench_mods:
        stale.append((D + "Street.json", st["module"][:8]))
    g = r.git("diff", "--quiet", "5abdae9", "HEAD", "--", "Source")
    src_same = None if g is None or g[0] not in (0, 1) else g[0] == 0
    one_each = all(len(v) == 1 for v in mods.values())
    v = DISPROVED if stale else (PROVED if src_same and one_each else UNKNOWN)
    return Result("FP-21", "fidelity_performance", v,
                  f"bench modules {{{', '.join(k + ':' + next(iter(x))[:8] for k, x in mods.items())}}}; Source unchanged 5abdae9..HEAD {src_same}; "
                  f"cited records from other modules {stale}",
                  "every cited record from a build of this commit; appearance verdicts on the packaged build",
                  [x[2] for x in BENCH] + [MOTHJSON, D + "Street.json", "git diff 5abdae9 HEAD -- Source"],
                  "Module hashes are not stamped with a commit; the 5abdae9 link is by source identity.")


def fp14(r):
    doc = r.text(DOC)
    stops = re.search(r"restore_runtime\.py --verify` now stops at `([^`]+)`", doc)
    v = DISPROVED if stops else UNKNOWN
    return Result("FP-14", "fidelity_performance", v, f"recorded verify result: {'stops at ' + stops.group(1) if stops else 'none'}",
                  "restore_runtime.py --verify passes on a fresh clone", [at(DOC, doc, "restore_runtime.py --verify")],
                  "The repository's own record states the failure; a clean-machine log would supersede it.",
                  missing=[] if stops else ["clean-machine verify log"])


def fp15(r):
    doc, m = r.text(DOC), r.text(MOTH)
    holders = [(i + 1, l.strip()) for i, l in enumerate(doc.splitlines()) if re.fullmatch(r"[A-Z][A-Z_]+_TABLE", l.strip())]
    contra = []
    if "no daily routine yet; the game exposes no clock" in doc and "int MarketClock()" in m:
        contra.append((line_no(doc, "no daily routine yet"), "'no clock' vs MarketClock in Moth.inl"))
    if "skipped two times in three" in doc and re.search(r"%4\)\)", body(m, r"void TendMoth\(\)")):
        contra.append((line_no(doc, "two times in three"), "'two times in three' vs Key()%4 (3/4)"))
    for i, l in enumerate(doc.splitlines(), 1):
        if "no ice porter" in l and r.has(PORTER):
            contra.append((i, "'no ice porter' vs Porter.inl"))
    if r.has(RUN) and "Ice tally" in r.text(RUN):
        for i, l in enumerate(doc.splitlines(), 1):
            if "no delivery discrepancy" in l:
                contra.append((i, "'no delivery discrepancy' vs the ice tally in SpindleRun.inl"))
    k = len(holders) + len(contra)
    return Result("FP-15", "fidelity_performance", PROVED if k == 0 else DISPROVED,
                  f"placeholders {holders}; contradictions {contra}", "0 placeholders and 0 claims contradicting the code",
                  [DOC, MOTH])


DETERMINISTIC = [ch01, ch02a, ch04, ch06, ch07, ch08, ch10, ch11, ch12, ch14, ch15,
                 en01, en02, en03, en05, en16, en06, en07, en08, en09, en10,
                 sy01, sy02, sy03, sy06, sy07, sy08, sy09,
                 au01, au03, au04, au08,
                 fp02, fp04, fp05, fp06, fp07, fp08, fp10, fp21, fp14, fp15]
IDS = {f: f.__name__[:2].upper() + "-" + f.__name__[2:] for f in DETERMINISTIC}

# Obligations outside the deterministic set. Listed, never checked here. Their
# recorded verdicts come from the separate verification pass; the gate caps what
# it reports at TESTED_ONLY and does not re-derive any of them.
NOT_CHECKED = {
    "CH-02": "UNKNOWN", "CH-03": "TESTED_ONLY", "CH-05": "UNKNOWN", "CH-09": "UNKNOWN", "CH-13": "DISPROVED", "CH-16": "UNKNOWN",
    "EN-04": "DISPROVED", "EN-11": "DISPROVED", "EN-12": "UNKNOWN", "EN-13": "UNKNOWN", "EN-14": "UNKNOWN", "EN-15": "TESTED_ONLY",
    "EN-17": "UNKNOWN", "EN-18": "DISPROVED", "SY-04": "UNKNOWN", "SY-05": "UNKNOWN", "SY-10": "UNKNOWN",
    "AU-02": "UNKNOWN", "AU-05": "UNKNOWN", "AU-06": "DISPROVED", "AU-07": "UNKNOWN",
    "FP-01": "DISPROVED", "FP-03": "TESTED_ONLY", "FP-09": "UNKNOWN", "FP-11": "DISPROVED", "FP-12": "DISPROVED", "FP-13": "UNKNOWN",
    "FP-16": "UNKNOWN", "FP-17": "TESTED_ONLY", "FP-18": "UNKNOWN", "FP-19": "UNKNOWN", "FP-20": "UNKNOWN",
}


def run_checks(root, checks=None):
    r = Repo(root)
    out = []
    for f in checks or DETERMINISTIC:
        oid = IDS.get(f, f.__name__)
        try:
            res = f(r)
        except Missing as e:
            res = Result(oid, "", UNKNOWN, "evidence missing", "-", [str(e)], f"missing evidence file {e}", missing=[str(e)])
        except (Unparsed, KeyError, IndexError, ValueError, TypeError, AttributeError) as e:
            res = Result(oid, "", UNKNOWN, "evidence unparseable", "-", [], f"{type(e).__name__}: {e}", missing=[f"parse: {e}"])
        out.append(res)
    return out


def listed():
    rows = []
    for oid, rec in NOT_CHECKED.items():
        shown = TESTED_ONLY if rec == TESTED_ONLY else UNKNOWN
        rows.append(Result(oid, "", shown, f"not re-checked by this gate (recorded elsewhere: {rec})", "-", [],
                           mandatory=False, kind="empirical/human_judgment or outside the deterministic set"))
    rows.append(Result("AAA-REF", "quality", UNKNOWN, "comparison with the Kevin Ngo reference video (scale, texture, layered architecture, atmosphere)",
                       "human judgement; at most TESTED_ONLY, never PROVED", [], mandatory=False, kind="human_judgment"))
    return rows


def failing(results, strict=False):
    bad = {DISPROVED, UNKNOWN} | ({TESTED_ONLY} if strict else set())
    return [x for x in results if x.mandatory and x.kind == "deterministic" and x.verdict in bad]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", help="write results to this file")
    ap.add_argument("--root", default=".", help="repository root (default: current directory)")
    ap.add_argument("--strict", action="store_true", help="also fail on TESTED_ONLY")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if not (root / SRC).is_dir():
        print(f"aaa_gate: {root.resolve()} has no {SRC}; run from the repository root", file=sys.stderr)
        return 2
    head = Repo(root).git("rev-parse", "--short", "HEAD")
    print(f"AAA gate, Old Chimes deterministic obligations, commit {head[1].strip() if head and head[0] == 0 else 'unknown'}")
    res = run_checks(root)
    for x in res:
        print(f"{x.id:7} {x.verdict:11} measured: {x.measured} | threshold: {x.threshold} | source: {', '.join(x.sources)}"
              + (f" | note: {x.notes}" if x.notes else "") + (f" | missing: {', '.join(x.missing)}" if x.missing else ""))
    print("-- not checked by this gate (listed only) --")
    other = listed()
    for x in other:
        print(f"{x.id:7} {x.verdict:11} {x.measured} [{x.kind}]")
    counts = {v: sum(x.verdict == v for x in res) for v in (PROVED, DISPROVED, TESTED_ONLY, UNKNOWN)}
    bad = failing(res, a.strict)
    print(f"summary: {counts}; failing mandatory deterministic obligations {len(bad)}: {', '.join(x.id for x in bad)}")
    print("AAA: NOT DECLARED. This gate never declares AAA; the standing rule requires the owner's agreement.")
    if a.json:
        Path(a.json).write_text(json.dumps({"commit": head[1].strip() if head and head[0] == 0 else None,
                                            "deterministic": [dataclasses.asdict(x) for x in res],
                                            "listed": [dataclasses.asdict(x) for x in other],
                                            "summary": counts, "failing": [x.id for x in bad],
                                            "aaa_declared": False}, indent=2), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
