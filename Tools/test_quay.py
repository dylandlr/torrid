"""Play every reachable state of Small Change, including return visits and refusals.

Run with python -B Tools/test_quay.py from the project root. The temporary
heron alert can expire without changing persistent state. We model two ways
of entering the archive and separately verify routes requiring no stealth.
"""
from collections import defaultdict, deque
from functools import cache
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "Content" / "Story"
COURT, QUAY = "@court", "@market"
STATIONS = {"quay_lift", "fruit_handcart", "quay_ledger", "dyer", "winch",
            "signet", "watch_box", "shrine"}
JOBS = {"rigger", "clerk", "medic"}
PRIOR = {"mercy", "bookread"}
CLUES = {"qcase", "qsum", "qmarks", "qfile"}
COINS = {"qfruit": "fruit_handcart", "qcloth": "dyer", "qvotive": "shrine"}
COSTS = {"qfeed": 1, "qcopy": 2, "qpost": 1}
REPLIES = {"qregister": "q_trial", "qhide": "q_secret", "qpost": "q_spring"}
REWARDS = {"qregister": {"warrant"}, "qhide": {"method"}, "qpost": {"warrant", "method"}}
VIRTUAL = {"qpay1", "qpay2"}
OUTPUTS = {"warrant", "method"}
FLAGS = (CLUES | COINS.keys() | COSTS.keys() | REPLIES.keys() | OUTPUTS |
         {"heronsleep", "qproof", "qclosed", "qreply"})


def unique(items):
    result = dict(items)
    assert len(items) == len(result), "Duplicate JSON key"
    return result


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique)


def validate(data):
    nodes, journal = data["nodes"], data["journal"]
    assert data["start"] == "quay" and STATIONS <= nodes.keys() and journal
    base, vault = read("story")["nodes"], read("undercroft")["nodes"]
    assert not nodes.keys() & (base.keys() | vault.keys()), "Duplicate story node"
    external = [c for node in [*base.values(), *vault.values()] for c in node["choices"]]
    outside = {flag for c in external for flag in c.get("set", [])}
    assert JOBS | PRIOR <= outside and not outside & (FLAGS - OUTPUTS)
    assert any("warrant" in c.get("need", []) for c in base["orrery"]["choices"])
    assert any("method" in c.get("need", []) for c in base["pump"]["choices"])
    written, tested = set(), set()
    for name, node in nodes.items():
        assert "ending" not in node and node["speaker"]
        assert node["speaker"] not in {"Iona", "Sef", "Mara", "Keeper"}
        assert 0 < len(node["text"]) < 245, name
        assert 1 <= len(node["choices"]) <= 5, name
        for c in node["choices"]:
            assert 0 < len(c["label"]) <= 65, c
            assert c["to"] in nodes or c["to"] in {"", QUAY, COURT}, c
            if c["to"] in {QUAY, COURT}:
                assert name == ("quay" if c["to"] == QUAY else "quay_lift")
            assert set(c.get("need", [])).isdisjoint(c.get("block", [])), c
            written.update(c.get("set", []))
            tested.update(c.get("need", []))
            tested.update(c.get("block", []))
            for f in c.get("set", []):
                if f in COINS:
                    assert name == COINS[f] and f in c["block"], c
                if f in COSTS:
                    assert f"qpay{COSTS[f]}" in c["need"], c
    for entry in journal:
        assert 0 < len(entry["text"]) <= 140, entry
        tested.update(entry.get("need", []))
        tested.update(entry.get("block", []))
    assert written == FLAGS, written ^ FLAGS
    assert tested <= (FLAGS - OUTPUTS) | VIRTUAL | JOBS | PRIOR, tested
    assert {c["to"] for c in nodes["q_count"]["choices"] if "qproof" in c.get("set", [])} == {"q_names"}
    assert [c["label"] for c in nodes["q_count"]["choices"] if c.get("set")] == ["Fifteen."]


def cash(flags):
    return len(COINS.keys() & flags) - sum(price for k, price in COSTS.items() if k in flags)


@cache
def active(flags):
    # Mirror the game's derived spending predicates. Never save the predicates.
    balance = cash(flags)
    assert 0 <= balance <= 3 and flags.isdisjoint(VIRTUAL), flags
    return flags.union(f"qpay{i}" for i in range(1, min(balance, 2) + 1))


def shown(row, flags):
    return flags.issuperset(row.get("need", ())) and flags.isdisjoint(row.get("block", ()))


def choices(node, flags):
    current = active(flags)
    result = [(i, c) for i, c in enumerate(node["choices"]) if shown(c, current)]
    assert 1 <= len(result) <= 5, (node, flags)
    assert len({c["label"] for i, c in result}) == len(result)
    return result


def apply(name, flags, choice):
    new = frozenset(choice.get("set", ()))
    if new:
        assert flags.isdisjoint(new & (COINS.keys() | COSTS.keys() | {"qclosed"})), choice
        assert "qclosed" not in flags or new.isdisjoint(REPLIES)
        if "qreply" in new:
            assert name == "q_reply" and "qclosed" in flags
        if "qproof" in new:
            assert name == "q_count" and CLUES <= flags
        if "qfeed" in new:
            assert "qfile" not in flags and "heronsleep" in new
        if "heronsleep" in new:
            assert name == "q_decoy" and ("qfeed" in new or flags & (PRIOR | {"rigger"}))
        if "qcopy" in new:
            assert "qproof" in flags and "qfeed" not in flags
        if "qpost" in new:
            assert "qcopy" in flags and "qfeed" not in flags and cash(flags) == 1
        if "qclosed" in new:
            assert "qproof" in flags and "qclosed" not in flags
            outcome, = new & REPLIES.keys()
            assert new & OUTPUTS == REWARDS[outcome]
    return choice["to"] or (COURT if name == "quay" else QUAY), flags | new


def preceding(back, goals, avoid_stealth=False):
    """Flood backwards from a destination. The optional filter models a
    player who never approaches a guarded box until the bird is asleep."""
    reached = set(goals)
    todo = deque(reached)
    while todo:
        target = todo.popleft()
        guarded = target[0] == "watch_box" and target[1].isdisjoint({"heronsleep", "qfile"})
        for source in back[target]:
            if source in reached or (avoid_stealth and guarded and source[0] == QUAY):
                continue
            reached.add(source)
            todo.append(source)
    return reached


def explore(data, job, prior, coverage, journal_seen):
    nodes = data["nodes"]
    start = COURT, frozenset({job} | prior)
    states, back = [start], defaultdict(list)
    back[start] = []
    journals = set()
    goals = defaultdict(set)
    pending, can_appeal = set(), set()
    for state in states:
        name, flags = state
        if flags not in journals:
            journals.add(flags)
            active(flags)
            complete = flags & REPLIES.keys()
            assert len(complete) == int("qclosed" in flags)
            assert not ("qfeed" in flags and "qcopy" in flags)
            if complete:
                assert "qproof" in flags and flags & OUTPUTS == REWARDS[next(iter(complete))]
            else:
                assert flags.isdisjoint(OUTPUTS)
            visible = {i for i, e in enumerate(data["journal"]) if shown(e, active(flags))}
            journal_seen.update(visible)
            assert len(visible) <= 4
            if complete:
                assert len(visible) == 1
                note = data["journal"][next(iter(visible))]
                assert ("qreply" in flags) == ("qreply" in note["need"])
        if "qclosed" not in flags:
            pending.add(state)
            if "qfeed" not in flags:
                can_appeal.add(state)
        if name in REPLIES.values():
            assert "qreply" in flags and name == REPLIES[next(iter(flags & REPLIES.keys()))]
            goals[name].add(state)
        if name == COURT:
            goals[COURT].add(state)
            next_states = [("quay", flags)]
        elif name == QUAY:
            next_states = [(station, flags) for station in STATIONS]
        else:
            next_states = []
            for index, c in choices(nodes[name], flags):
                coverage.add((name, index))
                next_states.append(apply(name, flags, c))
        for target in next_states:
            if target not in back:
                states.append(target)
            back[target].append(state)
    # Return to the Exchange at any time, even if the alert never clears.
    assert len(preceding(back, goals[COURT], True)) == len(states)
    # Both local outcomes remain possible for every uncommitted player,
    # including those who cannot sneak. The post is lost only by paying the bird.
    for flag, reply in REPLIES.items():
        assert goals[reply]
        accessible = preceding(back, goals[reply], True)
        if flag == "qpost":
            assert (start in accessible) == (job == "rigger" or bool(prior))
            assert preceding(back, goals[reply]) & pending == can_appeal
        else:
            assert pending <= accessible
    return len(states)


def smoke(data, job):
    """Exact zero-based visible option numbers for an in-engine smoke test."""
    route = [
        ("quay", [0]), ("fruit_handcart", [0, 1]), ("fruit_handcart", [1, 0]),
        ("quay_ledger", [0, 1]), ("dyer", [0, 1]), ("winch", [1, 0, 0]),
        ("watch_box", [0, 1]), ("signet", [0, 1, 0, 0, 0, 0]), ("quay_lift", [0]),
    ]
    room, flags = COURT, frozenset({job})
    for name, sequence in route:
        assert name in ({"quay"} if room == COURT else STATIONS)
        for i in sequence:
            c = choices(data["nodes"][name], flags)[i][1]
            name, flags = apply(name, flags, c)
        assert name in (COURT, QUAY)
        room = name
    assert room == COURT and cash(flags) == 0
    assert {"warrant", "qclosed", "qregister", "heronsleep", "qfeed"} <= flags


def main():
    data = read("quay")
    validate(data)
    covered, journal_seen = set(), set()
    total = 0
    for job in sorted(JOBS):
        smoke(data, job)
        for prior in (set(), {"bookread"}, {"mercy"}, PRIOR):
            total += explore(data, job, prior, covered, journal_seen)
    all_choices = {(name, i) for name, node in data["nodes"].items() for i in range(len(node["choices"]))}
    assert all_choices == covered, all_choices - covered
    assert journal_seen == set(range(len(data["journal"])))
    print(f"PASS  {len(data['nodes'])} nodes / {len(covered)} choices / {len(journal_seen)} journal entries")
    print(f"PASS  {total:,} states over all three origins and four combinations of prior discoveries")
    print("PASS  wallet, guarded access, all three filings, matching shrine replies and return paths")


if __name__ == "__main__":
    main()
