"""Check the optional Undercroft graph and its handoffs to the Exchange.

The gates and wheels have no dependency on the player's progress upstairs.
The Keeper depends on the completed span and book, never on the current wheel
settings. Check those two subsystems separately and verify their boundary.
"""
from collections import defaultdict, deque
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "Content" / "Story"
JOBS = {"rigger", "medic", "clerk"}
NPC = {"Keeper", "Iona", "Mara", "Sef"}
WHEELS = {name: {name + str(i) for i in range(4)} for name in ("sun", "moon")}
SETTINGS = set.union(*WHEELS.values())
GEAR = SETTINGS | {"westopen", "eastopen"}
COMMIT = {"seed", "shelter"}
UPSTAIRS = {"warrant", "seen", "crumbs", "primed", "answered"}
COURT, VAULT = "@up", "@down"
STATIONS = {"return", "west", "east", "sun", "moon", "book", "bridge", "keeper"}
COURT_NODES = {"lift", "cis_notice", "plant", "roots"}


def unique(items):
    assert len(items) == len(dict(items)), "Duplicate key"
    return dict(items)


def read(filename):
    return json.loads((ROOT / filename).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def allowed(row, marks):
    return marks.issuperset(row.get("need", ())) and marks.isdisjoint(row.get("block", ()))


def choices(node, marks):
    visible = [(i, c) for i, c in enumerate(node["choices"]) if allowed(c, marks)]
    labels = [choice["label"] for _, choice in visible]
    assert 1 <= len(visible) <= 5 and len(labels) == len(set(labels)), (node, marks)
    return visible


def update(marks, changes):
    # Match the engine's mutually exclusive, zero-based detent flags.
    for flag in changes:
        for wheel in WHEELS.values():
            if flag in wheel:
                marks = marks - wheel
        marks = marks | {flag}
    return marks


def validate(data, base):
    nodes = data["nodes"]
    assert data["start"] == "lift" and STATIONS <= nodes.keys()
    assert not nodes.keys() & base["nodes"].keys(), "Duplicate node across story files"
    assert not data["objectives"] and data["journal"]
    assert {k for k, n in nodes.items() if "ending" in n} == {"roots"}
    assert nodes["roots"]["ending"] == "A Pear in Winter"
    lines = [n["text"] for n in nodes.values() if n["speaker"] in NPC]
    spoken = sum(map(len, lines))
    assert 4000 <= spoken <= 5300, spoken
    written, read_marks = set(), set()
    for name, node in nodes.items():
        assert node["speaker"] and 0 < len(node["text"]) < 245, name
        assert (len(node["choices"]) == 0) == (name == "roots"), name
        assert len(node["choices"]) <= 5, name
        for c in node["choices"]:
            assert 0 < len(c["label"]) <= 65, c
            assert c["to"] in nodes or c["to"] in {"", COURT, VAULT}, (name, c)
            assert set(c.get("need", ())).isdisjoint(c.get("block", ())), c
            written.update(c.get("set", ()))
            for rule in ("need", "block"):
                read_marks.update(c.get(rule, ()))
    for row in data["journal"]:
        assert 0 < len(row["text"]) <= 140, row
        for rule in ("need", "block"):
            read_marks.update(row.get(rule, ()))
    assert read_marks <= written | JOBS | UPSTAIRS, read_marks - written
    assert written == GEAR | COMMIT | {"span", "bookread", "primed", "answered", "salvage", "roots"}
    print(f"PASS  {len(lines)} NPC lines / {spoken:,} spoken characters / no base ID collisions")


def predecessors(parents, goals):
    reached, queue = set(goals), deque(goals)
    while queue:
        for prev in parents[queue.popleft()]:
            if prev not in reached:
                reached.add(prev)
                queue.append(prev)
    return reached


def test_area(data, base, keeper, coverage):
    nodes = data["nodes"]
    # The only additional persistent fact brought across the bridge is bookread.
    start = [(COURT, frozenset({job})) for job in JOBS] if not keeper else [
        (VAULT, frozenset({"span"}))]
    states = list(start)
    discovered = set(start)
    parents = defaultdict(list)
    done, can_return, solved, planted, assisted = (set() for _ in range(5))
    wheel_pairs = set()
    links = 0

    def connect(dst, after):
        nonlocal links
        following = (dst, after)
        if following not in discovered:
            states.append(following)
            discovered.add(following)
        parents[following].append(here)
        links += 1

    for here in states:
        name, marks = here
        assert not COMMIT <= marks, here
        for wheel in WHEELS.values():
            assert len(marks & wheel) <= 1, here
        if "shelter" in marks:
            assert {"seen", "salvage", "primed", "answered"} <= marks
            assisted.add(here)
        if "seed" in marks:
            planted.add(here)
        if name in (COURT, VAULT):
            active = {i for i, row in enumerate(data["journal"]) if allowed(row, marks)}
            assert len(active) <= 1, here
            coverage["notes"].update(active)
        if name == COURT:
            can_return.add(here)
            connect("lift", marks)
            if keeper:
                # Abstract only the independent, already tested Exchange actions.
                for flag in UPSTAIRS - marks:
                    if flag != "crumbs" or "seen" in marks:
                        connect(COURT, marks | {flag})
                if {"seed", "warrant", "seen"} <= marks:
                    connect("plant", marks)
                if {"shelter", "warrant"} <= marks:
                    assert any(c["to"] == "land" and allowed(c, marks)
                               for c in base["nodes"]["orrery"]["choices"])
            continue
        if name == VAULT:
            connect("return", marks)
            connect("book", marks)
            if keeper:
                connect("keeper", marks)
            else:
                # The west bypass is walkable even with both latches closed.
                for station in ("west", "east", "sun", "bridge"):
                    connect(station, marks)
                if "eastopen" in marks:
                    connect("moon", marks)
                else:
                    assert marks.isdisjoint(WHEELS["moon"])
                if "span" in marks:
                    assert "eastopen" in marks
                    solved.add(here)
                    wheel_pairs.add((next(iter(marks & JOBS)), "westopen" in marks,
                                     "bookread" in marks, frozenset(marks & SETTINGS)))
            continue

        node = nodes[name]
        coverage["nodes"].add(name)
        if name == "roots":
            assert {"roots", "seed", "warrant", "seen", "span"} <= marks, here
            done.add(here)
            continue
        location = COURT if name in COURT_NODES else VAULT
        visible = choices(node, marks)
        if name in WHEELS:
            assert {tuple(c.get("set", ())) for _, c in visible} == {
                (), *((name + str(i),) for i in range(4))}
        if name == "bridge" and "span" not in marks:
            pulls = [c for _, c in visible if c["label"] == "Pull the lever."]
            assert len(pulls) == 1, here
            assert ("span" in pulls[0].get("set", ())) == ({"sun2", "moon1"} <= marks)
        for index, choice in visible:
            coverage["choices"].add((name, index))
            conditions = set(choice.get("need", ())) | set(choice.get("block", ()))
            if keeper:
                assert conditions.isdisjoint(GEAR | JOBS)
            else:
                assert conditions.isdisjoint(UPSTAIRS | COMMIT)
            changes = choice.get("set", ())
            if "span" in changes:
                assert name == "bridge" and {"sun2", "moon1"} <= marks, here
            if COMMIT.intersection(changes):
                assert "span" in marks and marks.isdisjoint(COMMIT)
            if "shelter" in changes:
                assert "seen" in marks and not {"primed", "answered"} <= marks
            after = update(marks, changes)
            assert (marks - SETTINGS) <= after, here
            connect(choice["to"] or location, after)

    # No need to rely on Escape as a hidden route. Every nonterminal dialogue
    # can return to the court, however many stations the player revisits.
    assert predecessors(parents, can_return) == discovered - done
    if not keeper:
        assert predecessors(parents, solved) == discovered
        # The medic needs the ledger to unlatch the west gate, and can still
        # reach the wheel through the bypass without touching either one.
        expected = {(job, west, book, frozenset((sun, moon)))
                    for job in JOBS for west in (False, True) for book in (False, True)
                    for sun in WHEELS["sun"] for moon in WHEELS["moon"]
                    if not (west and not book and job == "medic")}
        assert expected == wheel_pairs, expected ^ wheel_pairs
    else:
        assert done and assisted
        assert predecessors(parents, done) == discovered - assisted
        assert predecessors(parents, planted) == discovered - assisted
        # Closing the offer before committing never spends the seed. The Keeper
        # declines to break it when the existing landing route is already ready.
        can_assist = predecessors(parents, assisted)
        for here in discovered - planted:
            if not {"primed", "answered"} <= here[1]:
                assert here in can_assist, here
    return len(discovered), links


def main():
    data = read("undercroft.json")
    base = read("story.json")
    validate(data, base)
    coverage = defaultdict(set)
    a, b = test_area(data, base, False, coverage)
    c, d = test_area(data, base, True, coverage)
    assert coverage["nodes"] == set(data["nodes"])
    assert coverage["notes"] == set(range(len(data["journal"])))
    all_choices = {(name, j) for name, row in data["nodes"].items()
                   for j in range(len(row["choices"]))}
    assert coverage["choices"] == all_choices, all_choices - coverage["choices"]
    print(f"PASS  {len(coverage['nodes'])} nodes / {len(all_choices)} choices / "
          f"{a+c:,} subsystem states / {b+d:,} transitions")
    print("PASS  three origins, west bypass, both gates, all wheel settings, permanent span")
    print("PASS  every unspent offer recoverable, both Keeper outcomes, return to Exchange")


if __name__ == "__main__":
    main()
