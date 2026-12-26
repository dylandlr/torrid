"""Shared channel for the agents that build Torrid on the production machine.

Every message, claim and lease is one new JSON file in <root>/events. Nothing is
ever edited or deleted, so two agents cannot overwrite each other, and the board
is worked out by reading the events in order. See Docs/ProjectRoom/HANDOFF.md.

    python -B collab.py sync    --as codex
    python -B collab.py post    --as codex --to claude "Text"
    python -B collab.py claim   --as codex ITEM "What I am doing" --paths Source/Torrid/PlayerRigger.inl
    python -B collab.py beat    --as codex ITEM "Where it stands"
    python -B collab.py drop    --as codex ITEM "Checkpoint" --paths Source/Torrid Tools/warden_motion
    python -B collab.py handoff --as codex ITEM "Exact next step, what is unverified" --to claude --paths Source/Torrid
    python -B collab.py take    --as claude/oakum ITEM
    python -B collab.py done    --as codex ITEM "Result and how it was checked"
    python -B collab.py claim   --as codex unreal "Build and capture" --hours 1.5
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import uuid

HOLD_HOURS = 6.0
SETTLE = 1.5
AGENT = re.compile(r"^(codex|claude|gemini|dyl)(/[a-z0-9][a-z0-9-]{0,40})?$")
ITEM = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
STAMP = "%Y%m%dT%H%M%S.%fZ"


def now():
    return dt.datetime.now(dt.timezone.utc)


def find_root(given):
    if given or os.environ.get("TORRID_COLLAB"):
        return pathlib.Path(given or os.environ["TORRID_COLLAB"])
    here = pathlib.Path(__file__).resolve().parent
    if here.name == "Collab":
        return here
    # A worktree has its own Saved folder, so guessing would start a second board.
    sys.exit("Run the copy in the main checkout's Saved/Collab, or pass --root.")


def write(root, agent, kind, **fields):
    folder = root / "events"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = now().strftime(STAMP)
    name = f"{stamp}-{agent.replace('/', '_')}-{uuid.uuid4().hex[:6]}.json"
    event = {"at": stamp, "from": agent, "kind": kind}
    event.update({k: v for k, v in fields.items() if v not in (None, [], "")})
    with open(folder / name, "x", encoding="utf-8", newline="\n") as f:
        json.dump(event, f, ensure_ascii=False, indent=1)
    event["id"] = name[:-5]
    return event


def read(root):
    events = []
    for path in sorted((root / "events").glob("*.json")):
        try:
            event = json.loads(path.read_text(encoding="utf-8"))
            event["when"] = dt.datetime.strptime(event["at"], STAMP).replace(tzinfo=dt.timezone.utc)
            event["from"], event["kind"]
        except (ValueError, KeyError, TypeError, OSError) as error:
            print(f"! unreadable event {path.name}: {error}", file=sys.stderr)
            continue
        event["id"] = path.stem
        events.append(event)
    return events


def live(item, at):
    return item["state"] == "held" and at < item["until"]


def fold(events):
    """Replay the events. The earliest claim wins; a later one on a held item is void."""
    items = {}
    for e in events:
        key, kind = e.get("item"), e["kind"]
        if not key or kind not in ("claim", "beat", "drop", "handoff", "done"):
            continue
        old = items.get(key)
        hours = float(e.get("hours") or HOLD_HOURS)
        if kind == "claim":
            if old and live(old, e["when"]) and old["owner"] != e["from"]:
                continue
            items[key] = {"item": key, "state": "held", "owner": e["from"], "claim": e["id"],
                          "text": e.get("text", ""), "paths": e.get("paths", []), "hours": hours,
                          "beat": e["when"], "until": e["when"] + dt.timedelta(hours=hours)}
            if old and old.get("drop"):
                items[key]["drop"] = old["drop"]
        elif old and old["owner"] == e["from"] and old["state"] == "held":
            old["drop"] = e.get("drop") or old.get("drop")
            old["text"] = e.get("text") or old["text"]
            old["beat"] = e["when"]
            if kind in ("beat", "drop"):
                old["until"] = e["when"] + dt.timedelta(hours=float(e.get("hours") or old["hours"]))
            else:
                old["state"] = kind
                old["to"] = e.get("to")
    return items


def clean(path):
    return path.replace("\\", "/").strip().strip("/").lower()


def overlaps(mine, theirs):
    hits = []
    for a in map(clean, mine):
        for b in map(clean, theirs):
            if a == b or a.startswith(b + "/") or b.startswith(a + "/"):
                hits.append(a if len(a) >= len(b) else b)
    return sorted(set(hits))


def addressed(event, agent):
    to = event.get("to", "all")
    return event["from"] != agent and (
        to in ("all", agent) or agent.startswith(to + "/") or to.startswith(agent + "/"))


def ago(when):
    minutes = int((now() - when).total_seconds() // 60)
    return f"{minutes}m" if minutes < 120 else f"{minutes // 60}h"


def short(text, size=160):
    return text if len(text) <= size else text[:size].rstrip() + " ... (take or export shows all)"


def show_board(items):
    print("BOARD")
    order = {"held": 0, "handoff": 1, "done": 2}
    rows = sorted(items.values(), key=lambda i: (order[i["state"]], -i["beat"].timestamp()))
    for i in rows:
        if i["state"] == "done" and (now() - i["beat"]).days >= 2:
            continue
        state = i["state"] if i["state"] != "held" or live(i, now()) else "LAPSED"
        to = f" -> {i['to']}" if i.get("to") else ""
        print(f"  {state:8}{i['item']}  [{i['owner']}{to}, {ago(i['beat'])} ago]  {short(i['text'])}")
        if i["paths"] and state != "done":
            print("          files: " + ", ".join(i["paths"]))
        if i.get("drop") and state != "done":
            print("          changes: " + i["drop"])
    if not rows:
        print("  nothing claimed")


def sync(root, agent, limit):
    events = read(root)
    seen = max((e.get("upto", "") for e in events if e["kind"] == "seen" and e["from"] == agent),
               default="")
    mine = [e for e in events if e["id"] > seen and e["kind"] != "seen" and addressed(e, agent)]
    print(f"NEW FOR {agent}: {len(mine)}")
    shown = mine[:limit]
    for e in shown:
        item = f" ({e['item']})" if e.get("item") else ""
        print(f"  {e['when']:%d %b %H:%M}Z {e['from']} -> {e.get('to', 'all')} {e['kind']}{item}: {e.get('text', '')}")
    if len(mine) > limit:
        print(f"  {len(mine) - limit} more: run sync again")
    if shown:
        write(root, agent, "seen", upto=shown[-1]["id"])
    show_board(fold(events))


def claim(root, a):
    events = read(root)
    items = fold(events)
    held = items.get(a.item)
    if held and live(held, now()) and held["owner"] != a.agent:
        sys.exit(f"REFUSED: {held['owner']} holds {a.item} until {held['until']:%d %b %H:%M}Z. Post to them.")
    for other in items.values():
        if other["item"] != a.item and live(other, now()) and other["owner"] != a.agent:
            hits = overlaps(a.paths, other["paths"])
            if hits:
                sys.exit(f"REFUSED: {other['owner']} holds {', '.join(hits)} under {other['item']}. Post to them.")
    mine = write(root, a.agent, "claim", item=a.item, text=a.text, paths=a.paths, hours=a.hours)
    time.sleep(SETTLE)  # let a claim made at the same moment land, then see whose came first
    items = fold(read(root))
    if items[a.item]["claim"] != mine["id"]:
        sys.exit(f"REFUSED: {items[a.item]['owner']} claimed {a.item} first.")
    for other in items.values():
        if other["item"] != a.item and live(other, now()) and other["owner"] != a.agent \
                and other["claim"] < mine["id"] and overlaps(a.paths, other["paths"]):
            write(root, a.agent, "done", item=a.item, text=f"Withdrawn: files overlap {other['item']}")
            sys.exit(f"REFUSED: {other['owner']} claimed overlapping files first under {other['item']}.")
    print(f"CLAIMED {a.item} until {items[a.item]['until']:%d %b %H:%M}Z")


def git(repo, *args, env=None):
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8",
                         errors="replace", env=env)
    if run.returncode:
        sys.exit(f"REFUSED: git {args[0]} failed: {run.stderr.strip()}")
    return run.stdout.strip()


def snapshot(root, a):
    """Commit the named files to a local branch without touching the checkout or its index."""
    repo = git(a.repo or root.parent.parent, "rev-parse", "--show-toplevel")
    head = git(repo, "rev-parse", "HEAD")
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, GIT_INDEX_FILE=str(pathlib.Path(folder) / "index"))
        git(repo, "read-tree", head, env=env)
        git(repo, "add", "-A", "--", *a.paths, *a.also, env=env)
        tree = git(repo, "write-tree", env=env)
    if tree == git(repo, "rev-parse", head + "^{tree}"):
        print(f"No uncommitted changes in those files; pointing at {head[:10]}.")
        commit = head
    else:
        commit = git(repo, "commit-tree", tree, "-p", head, "-m", f"drop: {a.item}\n\n{a.text}")
    branch = f"drop/{a.item}/{now():%Y%m%dT%H%M%S}-{commit[:7]}"
    git(repo, "update-ref", f"refs/heads/{branch}", commit)
    print(f"DROPPED {branch}")
    print(git(repo, "diff", "--stat", head, commit) or "  (nothing beyond HEAD)")
    return branch


def drop_off(root, a, kind):
    held = fold(read(root)).get(a.item)
    if not held or held["state"] != "held" or (held["owner"] != a.agent and not live(held, now())):
        claim(root, a)
    elif held["owner"] != a.agent:
        sys.exit(f"REFUSED: {held['owner']} holds {a.item}.")
    if held and not a.paths:
        a.paths = held["paths"]
    branch = snapshot(root, a) if a.paths else None
    if kind == "drop" and not branch:
        sys.exit("REFUSED: name the changed files with --paths.")
    write(root, a.agent, kind, item=a.item, text=a.text, to=getattr(a, "to", None), drop=branch)
    print(f"{kind.upper()} {a.item}")


def take(root, a):
    held = fold(read(root)).get(a.item)
    if not held or held["state"] == "done":
        sys.exit(f"REFUSED: nobody has left {a.item}. Use claim to start it.")
    if live(held, now()):
        sys.exit(f"REFUSED: {held['owner']} still holds {a.item} until {held['until']:%d %b %H:%M}Z.")
    note = held["text"]
    a.text, a.paths, a.hours = f"Taken over from {held['owner']}: {note}", held["paths"], None
    claim(root, a)
    write(root, a.agent, "note", to=held["owner"], item=a.item, text=f"I have taken over {a.item}.")
    print(f"FROM {held['owner']} ({held['state']}): {note}")
    if held.get("drop"):
        print(f"CHANGES {held['drop']}\n  git worktree add -b {a.agent.split('/')[0]}/{a.item} <new folder> {held['drop']}")


def own(root, a, kind):
    held = fold(read(root)).get(a.item)
    if not held or held["owner"] != a.agent or held["state"] != "held":
        sys.exit(f"REFUSED: {a.agent} does not hold {a.item}.")
    write(root, a.agent, kind, item=a.item, text=a.text, to=getattr(a, "to", None),
          hours=getattr(a, "hours", None))
    print(f"{kind.upper()} {a.item}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root")
    subs = p.add_subparsers(dest="cmd", required=True)
    s = {n: subs.add_parser(n) for n in ("sync", "post", "claim", "beat", "drop", "handoff", "take", "done",
                                        "board", "export")}
    for n in ("sync", "post", "claim", "beat", "drop", "handoff", "take", "done"):
        s[n].add_argument("--as", dest="agent", required=True)
    s["sync"].add_argument("--limit", type=int, default=20)
    for n in ("claim", "beat", "drop", "handoff", "take", "done"):
        s[n].add_argument("item")
    for n in ("post", "claim", "beat", "drop", "handoff", "done"):
        s[n].add_argument("text")
    for n in ("post", "handoff"):
        s[n].add_argument("--to", default="all")
    s["post"].add_argument("--item")
    for n in ("claim", "drop", "handoff"):
        s[n].add_argument("--paths", nargs="*", default=[])
    for n in ("drop", "handoff"):
        s[n].add_argument("--repo", help="checkout or worktree with the changes; default the main checkout")
        s[n].add_argument("--also", nargs="*", default=[], help="files to save with the changes but not claim")
    for n in ("claim", "beat", "drop", "handoff"):
        s[n].add_argument("--hours", type=float)
    a = p.parse_args()
    root = find_root(a.root)
    for who in (getattr(a, "agent", None), getattr(a, "to", None)):
        if who and who != "all" and not AGENT.match(who):
            sys.exit(f"Bad agent name {who!r}: use codex, claude/<thread>, gemini or dyl.")
    if getattr(a, "item", None) and not ITEM.match(a.item):
        sys.exit("Item names are lower case letters, digits and hyphens.")
    if getattr(a, "hours", None) is not None and not 0 < a.hours <= 24:
        sys.exit("--hours must be above 0 and at most 24.")
    if a.cmd == "sync":
        sync(root, a.agent, a.limit)
    elif a.cmd == "post":
        write(root, a.agent, "note", to=a.to, item=a.item, text=a.text)
        print("POSTED")
    elif a.cmd == "claim":
        claim(root, a)
    elif a.cmd in ("drop", "handoff"):
        drop_off(root, a, a.cmd)
    elif a.cmd == "take":
        take(root, a)
    elif a.cmd == "board":
        show_board(fold(read(root)))
    elif a.cmd == "export":
        events = read(root)
        out = {"items": list(fold(events).values()), "events": events[-40:]}
        print(json.dumps(out, default=lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ"), ensure_ascii=False))
    else:
        own(root, a, a.cmd)


if __name__ == "__main__":
    main()
