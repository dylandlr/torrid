"""Explore all reachable (location, node, flags) states, including repeat visits.

Run with Python 3.11+ from any directory. Pass --routes to see shortest paths.
"""
import argparse
import json
from collections import deque
from pathlib import Path

STORY = Path(__file__).resolve().parents[1] / "Content" / "Story" / "story.json"
STATIONS = ("iona", "sef", "mara", "ledger", "pump", "bell", "lens", "orrery")
DECK = ("tiller", "pail", "coat")
ORIGINS = {"clerk", "rigger", "medic"}
ENDINGS = {
    "White Linen": {"clinic"},
    "A River for an Hour": {"canal"},
    "Soundings": {"clinic", "rescue"},
    "Rain in the Kitchens": {"canal", "rescue"},
    "The Long Watch": {"watch"},
    "Another Childhood": {"rewind"},
}
FINAL_FLAGS = set.union(*ENDINGS.values())


def unique_keys(items):
    data = {}
    for key, value in items:
        assert key not in data, f"Duplicate JSON key {key!r}"
        data[key] = value
    return data


def validate(story):
    """Check the UE runtime contract before traversing the graph."""
    nodes = story["nodes"]
    assert story["start"] == "origin" and set(STATIONS + DECK).issubset(nodes)
    written, read, branches = set(), set(), set()
    for name, node in nodes.items():
        assert node["speaker"] and 0 < len(node["text"]) <= 310, name
        assert bool(node.get("ending")) != bool(node["choices"]), name
        for index, choice in enumerate(node["choices"]):
            branches.add((name, index))
            assert 0 < len(choice["label"]) <= 65, (name, choice["label"])
            assert choice["to"] in nodes or choice["to"] in ("", "@deck"), (name, choice["to"])
            written.update(choice.get("set", ()))
    for group, limit in (("journal", 140), ("objectives", 69)):
        for row in story[group]:
            assert 0 < len(row["text"]) <= limit, row
            if group == "objectives":
                assert row["target"] in STATIONS, row
    rows = story["objectives"] + story["journal"]
    for node in nodes.values():
        rows.extend(node["choices"])
    for row in rows:
        assert set(row.get("need", ())).isdisjoint(row.get("block", ())), row
        for rule in ("need", "block", "set"):
            if rule in row:
                assert isinstance(row[rule], list) and len(set(row[rule])) == len(row[rule]), row
        read.update(row.get("need", ()))
        read.update(row.get("block", ()))
    assert read <= written, read - written
    assert written == read | FINAL_FLAGS, written ^ (read | FINAL_FLAGS)
    return branches, written


def backwards(parents, seeds):
    """Fixed point on the reverse graph. Cycles count only if an exit exists."""
    reached, queue = set(seeds), deque(seeds)
    while queue:
        for previous in parents[queue.popleft()]:
            if previous not in reached:
                reached.add(previous)
                queue.append(previous)
    return reached


def walk(story, show_routes=False):
    branches, flags = validate(story)
    nodes = story["nodes"]
    # A compact bit mask per state and integer graph edges keep traversal cheap
    # when the court can be revisited at any stage of the ferry puzzle.
    bit = {key: 1 << i for i, key in enumerate(sorted(flags))}

    def mask(keys):
        return sum(bit[k] for k in set(keys))

    def gates(row):
        return mask(row.get("need", ())), mask(row.get("block", ()))

    choices = {
        name: [(*gates(c), mask(c.get("set", ())), c["to"], c["label"])
               for c in node["choices"]]
        for name, node in nodes.items()
    }
    journal = [gates(row) for row in story["journal"]]
    hints = [(*gates(row), row["target"]) for row in story["objectives"]]
    home_entries = {i for i, row in enumerate(story["journal"])
                    if row["text"].startswith("The Way Home")}
    final_mask = mask(FINAL_FLAGS)
    both_clues = mask(("crumbs", "lining"))
    origin_mask = mask(ORIGINS)
    seen, mercy, gift = bit["seen"], bit["mercy"], bit["gift"]

    # State = (on deck, dialogue ID or empty for exploration, flags).
    start = (False, story["start"], 0)
    states = [start]
    ids = {start: 0}
    steps = [None]
    reverse, guided = [[]], [[]]
    terminals, exits, results = set(), set(), {}
    seen_nodes, seen_choices, objectives, entries = set(), set(), set(), set()
    after_quest, before_quest = set(), set()
    court_worlds, deck_worlds = set(), set()
    max_choices = max_entries = traversals = 0

    def connect(index, following, label, on_guide=True):
        nonlocal traversals
        j = ids.get(following)
        if j is None:
            j = len(states)
            ids[following] = j
            states.append(following)
            steps.append((index, label) if show_routes else None)
            reverse.append([])
            guided.append([])
        reverse[j].append(index)
        if on_guide:
            guided[j].append(index)
        traversals += 1

    # Appending each unseen state once gives BFS order and shortest sample paths.
    for i, here in enumerate(states):
        aboard, name, marks = here
        if i:
            assert (marks & origin_mask).bit_count() == 1, here
        if aboard:
            assert marks & seen and name not in STATIONS, here
        else:
            assert name not in DECK, here
        if marks & mercy:
            assert marks & both_clues == both_clues, here
        if marks & gift:
            assert marks & bit["fare"] and marks & bit["roll"], here
        if not name:
            exits.add(i)
            logs = {j for j, (need, block) in enumerate(journal)
                    if marks & need == need and not marks & block}
            entries.update(logs)
            assert len(home_entries & logs) == int(bool(marks & seen)), here
            max_entries = max(max_entries, len(logs))
            if aboard:
                deck_worlds.add(marks)
                # Reach the deck exit through normal exploration. This also
                # proves that no dialogue depends on a menu shortcut to escape.
                # Match ATidePawn::Refresh. Tab can always return, but the guided
                # traversal must solve the puzzle first once it is on the deck.
                target = next((station for station, fact in (
                    ("pail", "crumbs"), ("coat", "lining"), ("tiller", "mercy")
                ) if not marks & bit[fact]), None)
                connect(i, (False, "", marks), "Tab  /  Return to the observatory", target is None)
                for station in DECK:
                    connect(i, (True, station, marks), station, station == target)
            else:
                court_worlds.add(marks)
                for j, (need, block, target) in enumerate(hints):
                    if marks & need == need and not marks & block:
                        objectives.add(j)
                        break
                else:
                    raise AssertionError(f"No objective in {here}")
                for station in STATIONS:
                    connect(i, (False, station, marks), station, station == target)
            continue

        seen_nodes.add(name)
        if title := nodes[name].get("ending"):
            assert not aboard and marks & bit["warrant"] and marks & seen, here
            assert marks & final_mask == mask(ENDINGS[title]), here
            if marks & bit["rescue"]:
                assert marks & bit["primed"] and marks & bit["answered"], here
            if marks & bit["watch"]:
                assert marks & bit["stay"] and not marks & gift, here
            if marks & bit["rewind"]:
                assert marks & mercy, here
            assert name.endswith("_fare") == bool(marks & gift), here
            origin = next(job for job in ORIGINS if marks & bit[job])
            key = (origin, title, bool(marks & gift))
            results.setdefault(key, i)
            if marks & mercy:
                after_quest.add(key)
            elif not marks & both_clues:
                before_quest.add(key)
            terminals.add(i)
            continue
        assert not marks & final_mask, here
        labels = set()
        for j, (need, block, reward, to, label) in enumerate(choices[name]):
            if marks & need != need or marks & block:
                continue
            seen_choices.add((name, j))
            assert label not in labels, (here, label)
            labels.add(label)
            if reward & bit["crumbs"]:
                assert aboard and name == "pail", here
            if reward & bit["lining"]:
                assert aboard and name == "coat", here
            if reward & mercy:
                assert aboard and name == "course" and marks & both_clues == both_clues, here
                assert label == "Left, right, right.", here
            if to == "course":
                assert name in ("tiller", "recall", "shallows") and marks & both_clues == both_clues, here
            if to == "@deck":
                assert not aboard and name in ("lens", "ferry") and marks & seen, here
                connect(i, (True, "", marks | reward), label)
            else:
                connect(i, (aboard, to, marks | reward), label)
        assert 1 <= len(labels) <= 5, (here, labels)
        max_choices = max(max_choices, len(labels))

    assert deck_worlds == {m for m in court_worlds if m & seen}
    assert seen_nodes == set(nodes), set(nodes) - seen_nodes
    assert seen_choices == branches, branches - seen_choices
    assert entries == set(range(len(journal))), entries
    assert objectives == set(range(len(hints))), objectives
    expected = {(job, title, helped) for job in ORIGINS for title in ENDINGS
                for helped in (True, False) if not (helped and title == "The Long Watch")}
    assert expected == set(results), expected ^ set(results)
    assert after_quest == expected, expected ^ after_quest
    assert before_quest == {key for key in expected if key[1] != "Another Childhood"}
    # The marked stations alone must allow a conclusion, including when the
    # optional ferry puzzle was started. Every location also stays escapable.
    solved = backwards(guided, terminals)
    assert len(solved) == len(states), next(s for k, s in enumerate(states) if k not in solved)
    escaped = backwards(reverse, exits)
    assert len(escaped) + len(terminals) == len(states)
    print(f"PASS  {len(seen_nodes)} nodes / {len(seen_choices)} choices / "
          f"{len(states):,} reachable states / {traversals:,} transitions")
    print(f"PASS  {len(results)} origin and ending variants / {len(court_worlds):,} court and "
          f"{len(deck_worlds):,} ferry exploration states / "
          f"at most {max_choices} choices and {max_entries} journal entries")
    print("PASS  all original endings available before and after The Way Home")
    print("PASS  all nonterminal states can return to exploration and finish via objectives")
    if show_routes:
        for key, state in sorted(results.items()):
            path = []
            while steps[state]:
                state, label = steps[state]
                path.append(label)
            print(f"\n{key}")
            print("\n".join(reversed(path)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--routes", action="store_true")
    options = parser.parse_args()
    walk(json.loads(STORY.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys), options.routes)

