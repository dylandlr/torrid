"""Check all four walkable areas against the pawn's station table.

python -B Tools/test_navigation.py
python -B Tools/test_navigation.py --exported   # require actual generated Quay data

No Unreal or Blender process is started. A conservative 20 cm lattice checks
free movement and interaction reach, including the competition for Focus when
two prompts overlap. Coordinates use Unreal centimetres, north then east.
This checks the authored collision model, not the rendered mesh or input timing.
"""
import argparse
from dataclasses import dataclass
import json
from math import hypot, sqrt
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Source" / "Torrid"
MODELS = ROOT / "Content" / "Models"
STEP = 20
MARGIN = 4
COURT = "Exchange"
DECK = "Ferry"
VAULT = "Cistern"
QUAY = "Quay"


@dataclass(frozen=True)
class Station:
    key: str
    n: float
    e: float
    z: float
    radius: float


def source(name):
    return (SRC / (name + ".cpp")).read_text(encoding="utf-8-sig")


def stations():
    pattern = re.compile(
        r'\{TEXT\("([\w]+)"\),\s*TEXT\("[^"]*"\),\s*(Loc\(|Point\(|\{)'
        r'([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)[})],\s*([\d.]+)\}')
    result = {room: [] for room in [COURT, DECK, VAULT, QUAY]}
    for name in ("Tide", "Market", "Vault"):
        for key, kind, x, y, z, size in pattern.findall(source(name)):
            a, b, h = float(x), float(y), float(z)
            if kind == "Loc(":
                room, n, e, z = QUAY, b * 100 - 35000, a * 100, h * 100
            elif kind == "Point(":
                room, n, e, z = VAULT, b * 100 - 300, a * 100, h * 100 - 6800
            else:
                room, n, e, z = DECK if a > 2500 else COURT, a, b, h
            result[room].append(Station(key, n, e, z, float(size)))
    assert [len(v) for v in result.values()] == [10, 3, 8, 8], result
    known = set()
    for name in ("story", "undercroft", "quay"):
        data = json.loads((ROOT / "Content" / "Story" / (name + ".json")).read_text(encoding="utf-8-sig"))
        known.update(data["nodes"])
    keys = [s.key for room in result.values() for s in room]
    assert len(keys) == len(set(keys)) and set(keys) <= known, set(keys) - known
    return result


def exported_areas():
    # Verify the runtime area visibility names in the packed mesh without
    # expanding any triangle buffers. A fresh collision export can otherwise
    # appear valid while an older Vey.tide still lacks the Quay geometry.
    names = set()
    with (MODELS / "Vey.tide").open("rb") as stream:
        magic, count = struct.unpack("<4si", stream.read(8))
        assert magic == b"VEY1" and 0 < count <= 230, (magic, count)
        for _ in range(count):
            name, style, x, y, z, size, packed = struct.unpack("<16si3fii", stream.read(40))
            key = name.rstrip(b"\x00").decode("ascii")
            names.add(key)
            assert 0 < size <= 128*1024*1024 and size % 216 == 0 and packed > 0, key
            stream.seek(packed, 1)
        assert stream.tell() == (MODELS / "Vey.tide").stat().st_size
    expected = {"Pavement", "Mercy", "Vault", "VaultBridge", "EastGate", "WestGate", "Quay"}
    assert expected <= names, f"Missing runtime mesh groups: {expected - names}"
    print("PASS  Runtime mesh groups include all four districts")


def market(require_export):
    # The navigation routines at the top of quay.py do not need Blender.
    sys.dont_write_bytecode = True
    import quay
    expected = json.loads(json.dumps({"walkways": quay.walkways(), "blocks": quay.blocks()}))
    path = MODELS / "Market.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for name, rows in expected.items():
            assert data[name] == rows, f"Stale Market.json {name}"
        print("PASS  Market.json matches the generator")
    else:
        assert not require_export, "Missing Content/Models/Market.json"
        print("NOTE  Market.json not present. Testing the generator's walkways and blocks only.")
        data = expected
    roads = [tuple(100 * v for v in row) for row in data["walkways"]]
    blocks = [(y*100-35000, x*100, r*100) for x, y, r in data["blocks"]]

    def floor(n, e):
        y = n + 35000
        for left, bottom, right, top, h0, h1 in roads:
            if left <= e <= right and bottom <= y <= top:
                return h0 + (h1 - h0) * (y - bottom) / (top - bottom)

    return floor, blocks


def cistern(west=False, east=False, span=False):
    # Mirror VaultMove at rest. The left service passage bypasses the sun gate.
    def floor(n, e):
        x, y, a = e, n + 300, abs(e)
        if ((a <= 260 and -2550 <= y <= -1720) or
            (a <= 1554 and -1855 <= y <= -1342) or
            (a <= 254 and -1440 <= y <= -448) or
            (a <= 157 and span and -510 <= y <= 862) or
            (a <= 550 and 843 <= y <= 1940)):
            return -6800
        if 938 <= a <= 1457 and -1450 <= y <= 548:
            if abs(y+700) < 85 and not (abs(a-1200) < 178 and (west if x < 0 else east)):
                return None
            return -6800
        if -1850 <= x <= -1395 and (-1152 <= y <= -950 or -350 <= y <= -148):
            return -6800
        if -1850 <= x <= -1640 and -1152 <= y <= -148:
            return -6800
    return floor


def court():
    obstacles = [(-773,-411,78), (-201,-777,78), (-510,730,78)]
    for side in [-1, 1]:
        obstacles.extend((n, 347*side, 71) for n in [-1175, -475])
        obstacles.extend((n, 1036*side, 94) for n in [-1300, -600, 100, 700])
        obstacles.append((-973,625*side,83))
    return obstacles


def flood(start, floor, obstacles):
    # With the four-centimetre margin, a 20 cm segment between adjacent
    # points cannot graze the smallest (64 cm) station circle in this game.
    def clear(n, e):
        return all((n-x)**2 + (e-y)**2 >= (r+MARGIN)**2 for x, y, r in obstacles)

    assert floor(*start) is not None and clear(*start), ("blocked spawn", start)
    queue = [start]
    checked = {start}
    visited = {}
    for p in queue:
        n, e = p
        z = floor(n, e)
        visited[p] = z
        for q in ((n+STEP,e), (n-STEP,e), (n,e+STEP), (n,e-STEP)):
            if q in checked:
                continue
            checked.add(q)
            h = floor(*q)
            if h is None or not clear(*q):
                continue
            assert abs(h - z) <= STEP * .5 + 1e-4, ("abrupt floor jump", p, q, z, h)
            queue.append(q)
    return visited


def visible(here, targets):
    """Aim precisely at a station. Require it to beat competing nearby prompts."""
    n, e, z = here
    near = []
    for s in targets:
        x, y, dz = s.n-n, s.e-e, s.z-z
        planar = hypot(x, y)
        distance = planar - s.radius
        if distance >= 195:
            continue
        length = sqrt(planar*planar + dz*dz)
        near.append((s.key, distance, (x/length, y/length, dz/length)))
    for key, distance, ray in near:
        if distance > 175 or abs(ray[2]) > .95:
            continue
        best, focus = -1, None
        for other, d, vec in near:
            cosine = sum(a*b for a, b in zip(ray, vec))
            if cosine > (.28 if d < 60 else .69) and cosine - d*.0015 > best:
                best, focus = cosine - d*.0015, other
        if focus == key:
            yield key


def check(room, start, targets, floor, blocks=(), forbidden=(), arrivals=()):
    blocked = [(s.n, s.e, s.radius) for s in targets] + list(blocks)
    visits = flood(start, floor, blocked)
    for n, e in arrivals:
        assert floor(n,e) is not None and all(hypot(n-x, e-y) >= r for x,y,r in blocked)
        assert any(hypot(n-x, e-y) <= STEP for x,y in visits), ("isolated return", n, e)
    located = {s.key: 0 for s in targets}
    for (n, e), height in visits.items():
        for key in visible((n,e,height+167), targets):
            located[key] += 1
    assert {key for key,count in located.items() if count == 0} == set(forbidden), (room, located)
    assert min(v for v in located.values() if v) >= 8, ("unreasonably narrow prompt", located)
    print(f"PASS  {room:30} {len(visits):6,} walkable samples, "
          f"{len(targets)-len(forbidden)} stations reachable, {len(forbidden)} gated")
    return visits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exported", action="store_true", help="require generated Market.json")
    args = parser.parse_args()
    points = stations()
    check(COURT, (-1300,0), points[COURT],
          lambda n,e: 0 if -1510 <= n <= 915 and -1100 <= e <= 1100 else None,
          court(), arrivals=[(240,550),(-1085,-579),(-1140,589)])
    check(DECK, (3900,340), points[DECK],
          lambda n,e: 620 if 3640 <= n <= 4160 and 280 <= e <= 1920 else None,
          [(3900,800,66), (3900,1480,66)])
    for west in (False,True):
        for east, span in ((False,False), (True,False), (True,True)):
            gated = ([] if east else ["moon"]) + ([] if span else ["keeper"])
            label = f"{VAULT} W={int(west)} E={int(east)} span={int(span)}"
            visits = check(label, (-2600,0), points[VAULT], cistern(west,east,span), forbidden=gated)
            assert ((-1000,-1200) in visits) == west
            assert ((-1000,1200) in visits) == east
            assert ((300,0) in visits) == span
    floor, blocks = market(args.exported)
    visits = check(QUAY, (-37500,0), points[QUAY], floor, blocks)
    assert (-35000,0) in visits and (-32800,0) in visits, "Either bridge is blocked"
    for east in (-800,800):
        assert [round(visits[(n,east)]) for n in (-34500,-34000,-33500)] == [0,190,380]
    if args.exported:
        exported_areas()
    print("PASS  29 distinct station IDs, both ramps, service bypass, three return positions")


if __name__ == "__main__":
    main()
