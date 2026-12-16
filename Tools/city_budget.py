"""Report Greater Vey loads from the packaged camera survey. Standard library only.

From the repository root run python -B Tools/city_budget.py. Optional --baseline
takes a prior City.json. --check detects a stale output. --strict rejects missing
material files, incomplete service imports or plan overruns for a release gate.
"""
from argparse import ArgumentParser
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
CITY = ROOT / "Previews/City"
SERVICE = ROOT / "Art/Service"
ROLES = {"Dew": "Roof condenser", "Sweep": "Street scavenger",
         "Porter": "Freight", "Mole": "Underground maintenance"}
OUTSIDE = ("Dew", "Sweep", "Porter")
ROOSTS = {"Kettle Mile", "Crane Orchard", "Westing Yard", "Tern Gardens"}
# Review thresholds, not engine settings. See Docs/CityProduction.md.
STATIC = 1_600_000
PEAK = 2_400_000
BUDGET = 50_000
RIG = 2_000
LEADERS = 2
COACH = 85_000  # Includes the cabin.
WATER_BAY = 100_000  # One relief and one street dispenser.
CONTROLS = 1_500

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def require(condition, message):
    if not condition:
        raise ValueError(message)

@dataclass(frozen=True)
class Load:
    index: int
    name: str
    blocks: int
    lots: int
    infill: int
    close: int
    triangles: int
    routes: int
    shown: int

def survey(path):
    data = read(path)
    walkers = {int(i): (int(n), int(visible)) for i, n, visible in data["walkers"]}
    require(len(data["counts"]) == len(data["walkers"]) == len(walkers) == 16
            and set(walkers) == set(range(16)), "Expected 16 stops and their route samples")
    result = {}
    for entry in data["counts"]:
        i, name, blocks, lots, extra, near, tris = entry
        n = int(i)
        require(n in walkers and name == data["names"][n] and name not in result
                and not any(ch in name for ch in "|\n\r"), f"Invalid stop {name}")
        row = Load(n, name, int(blocks), int(lots), int(extra), int(near), int(tris), *walkers[n])
        require(0 < row.close <= row.blocks and row.triangles > 0
                and 0 <= row.infill <= row.lots and row.routes >= 0 and row.shown in (0, 1),
                f"Invalid counters for {name}")
        result[name] = row
    require(ROOSTS <= set(result) and "The Salt Apron" in result, "Station set changed. Review the map.")
    return result

def texture_audit(issues):
    folder = ROOT / "Art/Sirocco"
    names = set()
    ok = total = 0
    for row in read(folder / "Tiles.json"):
        name = row["name"]
        require(name not in names, f"Duplicate tile {name}")
        names.add(name)
        for slot in ("B", "N", "ORM"):
            item = f"T_Dust_{name}_{slot}"
            file = folder / (item + ".png")
            asset = ROOT / "Content/Workshop/Sirocco" / (item + ".uasset")
            if not file.is_file() or not asset.is_file() or not asset.stat().st_size:
                issues.append("Missing map or Unreal asset for " + item)
                continue
            buf = file.read_bytes()
            total += len(buf)
            if (buf[:8] != b"\x89PNG\r\n\x1a\n" or len(buf) < 24
                    or struct.unpack(">II", buf[16:24]) != (2048, 2048)
                    or sha256(buf).hexdigest() != row["maps"][slot]):
                issues.append("Review resolution or digest for " + item)
                continue
            ok += 1
    if len(names) != 8:
        issues.append("Check the changed material library size")
    return len(names), ok, total

def index(folder):
    if not (folder / "Index.json").is_file():
        return {}
    entries = read(folder / "Index.json")
    lookup = {e["code"]: e for e in entries}
    require(len(lookup) == len(entries), "Duplicate mesh entry in " + str(folder))
    return lookup

def flight(issues):
    meshes = index(ROOT / "Art/Flight/Native")
    parts = ("Carapace", "WingL", "WingR")
    tris = sum(int(meshes[part]["triangles"]) for part in parts)
    source = (ROOT / "Source/Torrid/StormRig.inl").read_text(encoding="utf-8-sig")
    match = re.search(r"static\s+constexpr\s+int\s+Count\s*=\s*(\d+)\s*;", source)
    require(match and tris > 0 and int(match.group(1)) == 12, "Review the changed flight rig")
    count = int(match.group(1))
    folder = ROOT / "Art/Copper/Native"
    check = folder / "Scouts.json"
    manifest = folder / "ScoutSources.json"
    verified = read(check) if check.is_file() else {}
    exported = {row["code"]: row for row in read(manifest)} if manifest.is_file() else {}
    if f"N<{LEADERS}?Sections[K]:Scouts[K]" not in source:
        issues.append("Review leader and scout assignments in StormRig.inl")
        return tris, tris, count
    scout = 0
    for part in parts:
        high = int(meshes[part]["triangles"])
        data = verified.get(part, {})
        original = exported.get(part, {})
        low = int(data.get("triangles", 0))
        fbx = folder / f"SM_Vey_Scout{part}.fbx"
        native = ROOT / "Content/Workshop/Flight" / f"SM_Vey_Scout{part}.uasset"
        if (0 < low < high and high == data.get("full") == original.get("full")
                and low == original.get("triangles")
                and data.get("material") == "/Game/Workshop/Sirocco/M_Vey_Cicada.M_Vey_Cicada"
                and 0 <= data.get("max_bounds_delta_cm", 1) < 1
                and native.is_file() and native.stat().st_size and fbx.is_file()
                and sha256(fbx.read_bytes()).hexdigest() == original.get("sha256")):
            scout += low
        else:
            # The runtime falls back to the corresponding full-detail section.
            issues.append(f"Verify scout {part}. Budgeting its full-detail geometry.")
            scout += high
    return tris, scout, count

def observed(issues):
    log = ROOT / "Saved/Logs/ServiceCheck.log"
    records = log.read_text(errors='replace') if log.exists() else ''
    measured = {}
    if 'VEY service pass 19' not in records or 'VEY service fail' in records:
        issues.append('Run the live ServiceCheck in a staged game')
    for k, n in re.findall(r'VEY detail rig (\d+) tris (\d+)', records):
        measured[int(k)] = max(measured.get(int(k),0),int(n))
    if set(measured)!=set(range(5)) or not all(measured.values()):
        issues.append('Incomplete counts for the chassis or clockwork')
    routes = set(re.findall(r'VEY service route (\d+) (\d+)', records))
    if len(routes)!=49: issues.append('Review coverage of the 49 service routes')
    return measured, len(routes)

def services(issues, measured):
    native = SERVICE / "Native"
    entries = index(native)
    verified = native / "Verified.json"
    checks = read(verified) if verified.is_file() else {}
    report, limits = [], {}
    for name, role in ROLES.items():
        row = entries.get(name)
        tris = int(row["triangles"]) if row else 0
        require(not row or tris > 0, "Invalid triangle count for " + name)
        detail = measured.get(list(ROLES).index(name),0)
        limits[name] = max(BUDGET, tris) + max(RIG, detail)
        rig_path = SERVICE / 'Rigged' / (name+'.json')
        rig = read(rig_path)
        train = ROOT / 'Content/Models/Works' / (name+'.train')
        cast = SERVICE / 'Rigged' / (name+'.glb')
        if sha256(train.read_bytes()).hexdigest()!=rig['sha'] or sha256(cast.read_bytes()).hexdigest()!=rig['glb']['sha']:
            issues.append(f"Check {name} drive export against its rig")
        finish = read(SERVICE / 'Alloy' / (name+'.json'))
        for kind,digest in finish['sha256'].items():
            src = SERVICE / 'Alloy' / (name+'_'+kind+'.png')
            ue = ROOT / 'Content/Workshop/Foundry' / (name+'_'+kind+'.uasset')
            if not ue.is_file() or sha256(src.read_bytes()).hexdigest()!=digest:
                issues.append(f"Check {name} alloy map {kind}")
        if finish['sha256']['Enamel']!=rig['base']:
            issues.append(f"Check {name} enamel against GLB")
        mesh = ROOT / "Content/Workshop/Service" / ("SM_Vey_" + name + ".uasset")
        glb = SERVICE / (name + ".glb")
        state = "Pending"
        if glb.exists() and name in checks:
            record = checks[name]
            digest = sha256(glb.read_bytes()).hexdigest()
            state = "Match" if digest == record.get("glb") else "Mismatch"
            if row and row.get("original") and row["original"] != digest:
                state = "Mismatch"
        mesh_present = mesh.is_file() and mesh.stat().st_size
        if state != "Match" or not mesh_present or not tris:
            issues.append(f"{name} needs an index, Unreal asset and matching verification record")
        if state == "Match":
            maps = checks[name].get("maps", {})
            if not maps:
                issues.append(f"Check the {name} material bindings. No per-model map hashes were recorded.")
            for file, expected in maps.items():
                item = native / file
                if (Path(file).name != file or not item.is_file()
                        or sha256(item.read_bytes()).hexdigest() != expected):
                    issues.append(f"Check {name} texture file {Path(file).name}")
        if tris > BUDGET:
            issues.append(f"Inspect {name} at {tris:,} triangles before adding rig geometry")
        report.append(f"| {name} | {role} | {format(tris, ',') if tris else 'Pending'} | "
                      f"{'Present' if mesh_present else 'Pending'} | {state} | {detail:,} | {limits[name]:,} |")
    return report, limits

def profile():
    # Report exactly the named test, never assume it matches the newest executable.
    path = ROOT / "Saved/Logs/ServicePerf.log"
    if path.is_file():
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        hit = re.search(r"median ([\d.]+) ms, p95 ([\d.]+) ms, worst ([\d.]+) ms", text)
        if hit and "final 450 of 600" in text and "1600 x 900" in text:
            return (f"ServicePerf.log, stationary 1600 × 900, last 450 of 600 frames. "
                    f"Median {hit[1]} ms · p95 {hit[2]} ms · worst {hit[3]} ms. "
                    "This historical sample excludes moving and streaming tests.")
    return "No matching historical ServicePerf.log sample found."

def render(path, baseline=None):
    loads = survey(path)
    prior = survey(baseline) if baseline else {}
    if prior:
        require(set(prior) == set(loads), "Baseline covers different stops")
    issues = []
    rows = sorted(loads.values(), key=lambda r: -r.triangles)
    sets, maps, size = texture_audit(issues)
    measured, covered = observed(issues)
    roles, limits = services(issues, measured)
    leader, scout, number = flight(issues)
    scouts = number - LEADERS
    drive = measured.get(4, 0)
    flock = (leader + drive) * LEADERS + (scout + drive) * scouts
    savings = (leader - scout) * scouts
    proposed = sum(limits[k] for k in OUTSIDE)
    def estimate(r):
        if r.name == "The Salt Apron":
            return r.triangles
        return (r.triangles + proposed + COACH + WATER_BAY + CONTROLS
                + (flock if r.name in ROOSTS else 0))
    busiest = max(rows, key=estimate)
    densest = max(rows, key=lambda r:r.lots)
    closest = max(rows, key=lambda r:r.close)
    lines = [
        "# Greater Vey · City production check",
        "",
        f"**{len(rows)} arrival samples** · City.json SHA-256 prefix `{sha256(path.read_bytes()).hexdigest()[:16]}`",
        "",
        "## Measured at arrival",
        "",
        f"Peak **{rows[0].name}** at {rows[0].triangles:,} block triangles. "
        f"Median {median(r.triangles for r in rows):,.0f}. "
        f"Most lots in **{densest.name}** ({densest.lots:,}). Most close blocks in **{closest.name}** ({closest.close}).",
        "",
        "The first seven numeric columns record loaded blocks, close blocks, building lots, extra lots, "
        "assigned routes, first resident visibility and block triangles. Close blocks and extra lots are subsets. "
        "Nearby arrivals can share blocks. Counts cover generated geometry and registered static exhibits. "
        "The budget estimate adds mobile machines, a hire coach and a water bay before culling. "
        "Other actors and draw costs are excluded.",
        "",
        "| Stop | Blocks | Close | Lots | Extra | Routes | Visible | Triangles | Budget estimate |" + (" Δ triangles |" if prior else ""),
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |" + (" ---: |" if prior else ""),
    ]
    for r in rows:
        if r.triangles > STATIC or estimate(r) > PEAK:
            issues.append("Profile geometry in " + r.name)
        if (r.routes, r.shown) != ((0,0) if r.name == "The Salt Apron" else (22,1)):
            issues.append("Review pedestrian assignments at " + r.name)
        delta = ""
        if prior:
            change = r.triangles - prior[r.name].triangles
            delta = f" {change:+,} |"
            if change > prior[r.name].triangles * .05:
                issues.append("Block geometry grew over 5% at " + r.name)
        lines.append(f"| {r.name} | {r.blocks} | {r.close} | {r.lots:,} | {r.infill} | "
                     f"{r.routes} | {r.shown} | {r.triangles:,} | {estimate(r):,} |" + delta)
    lines += [
        "",
        f"**Materials** · {maps}/{sets*3} baked maps pass PNG dimensions, map digest and Unreal file presence. "
        f"{sets} tile sets at 2048². Source PNGs occupy {size/2**20:.1f} MiB. GPU residency needs an in-game capture.",
        "",
        profile(),
        "",
        "## Service models and proposed limits",
        "",
        "| Model | Job | Indexed triangles | Unreal mesh | Verified GLB digest | Rig triangles | Planned with rig |",
        "| --- | --- | ---: | --- | --- | ---: | ---: |", *roles, "",
        f"Live coverage {covered}/49. Measured drive assembly {measured.get(4,0):,} triangles per cicada. "
        f"Allow {BUDGET:,} triangles per body plus the greater of {RIG:,} or the measured rig cost. "
        "Use the larger of the target and indexed body count when estimating load. "
        f"One Dew, Sweep and Porter outdoors add {proposed:,}. The isolated Mole reserves {limits['Mole']:,} below ground. "
        "A matching digest confirms source identity only.",
        "",
        f"Each urban arrival reserves {COACH:,} triangles for one coach including its cabin, "
        f"{WATER_BAY:,} for a water bay and {CONTROLS:,} for interactive parts. "
        "The Salt Apron has no urban service patrol, parked coach or water bay at arrival.",
        "",
        f"**Stress estimate** · At each of four roosts add {LEADERS} leaders at {leader:,} triangles "
        f"and {scouts} scouts at {scout:,}, plus {drive:,} per drive. "
        f"The flock adds {flock:,} without subtracting hidden docked copies. "
        f"Scout meshes save {savings:,} triangles per flock. "
        f"{busiest.name} peaks at **{estimate(busiest):,}**. "
        f"Proposed review thresholds are {STATIC:,} block triangles and {PEAK:,} combined. "
        "The estimate assumes the new service units are separate from block counts. The fitted joint liners are included in the rig count. "
        "Each nearby shell replaces its static casting. Its hidden gear train is excluded from the street estimate. "
        "Casing inspection presents one assembly in isolation away from the street camera.",
        "",
        "## Review queue",
        "",
        f"1. Record {busiest.name} through a complete launch while approaching a service machine.",
        f"2. Walk and drive the boundary of {closest.name}. Check frame times and reclaimed blocks.",
        f"3. Turn away from the tram in {densest.name}. Check repeated upper windows and sign silhouettes.",
        "",
        *(['- ' + issue for issue in issues] if issues else ['All configured file and count checks passed. Motion, image quality and frame time still need review.']),
    ]
    return "\n".join(lines) + "\n", issues

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=CITY / "City.json")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output", type=Path, default=CITY / "Production.md")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--check", action="store_true", help="Compare the report without writing")
    args = parser.parse_args()
    try:
        report, issues = render(args.input, args.baseline)
        if args.check:
            if args.output.read_text(encoding="utf-8-sig") != report:
                parser.error("Report stale. Regenerate with the same inputs.")
        else:
            require(args.output.suffix.lower() == ".md", "Choose a Markdown output file")
            args.output.write_text(report, encoding="utf-8")
        print(f"{args.output.name} | 16 arrivals | {len(issues)} review items")
        if args.strict and issues:
            parser.error(" | ".join(issues))
    except (OSError, TypeError, ValueError, KeyError, IndexError) as exc:
        parser.error(str(exc))
