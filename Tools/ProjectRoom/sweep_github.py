#!/usr/bin/env python3
"""One-call GitHub digest for the Project Room sweep.

The hourly sweep used to make four or more raw `gh api` calls and read every
response into a ~240k-token conversation. This script makes those calls itself
and prints one compact JSON object (well under 2 KB) with exactly the repo facts
live/status needs, plus the handoff items' owners, states and heartbeat ages.

With --state FILE it also remembers a digest of those facts and prints
"unchanged": true when nothing moved since the last run, so the sweep can skip
its live/status and live/handoff writes (and the db_get reads before them).

Usage:
    python3 Tools/ProjectRoom/sweep_github.py [--repo dylandlr/torrid] \
        [--state /mnt/project-files/project-room/sweep-digest.txt]
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone


def gh(path, runner=None):
    """Return parsed JSON from `gh api PATH`. runner is injectable for tests."""
    if runner is not None:
        return runner(path)
    out = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def age_hours(stamp, now):
    if not stamp:
        return None
    t = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return round((now - t).total_seconds() / 3600, 1)


def build(repo, runner=None, now=None):
    now = now or datetime.now(timezone.utc)
    head = gh(f"repos/{repo}/commits/main", runner)
    pulls = gh(f"repos/{repo}/pulls?state=all&per_page=100", runner)
    releases = gh(f"repos/{repo}/releases?per_page=10", runner)
    open_prs = [p for p in pulls if p["state"] == "open"]
    merged = [p for p in pulls if p.get("merged_at")]
    published = [r for r in releases if not r.get("draft")]
    rel = published[0]["tag_name"] if published else None
    sha = head["sha"][:7]
    when = datetime.fromisoformat(head["commit"]["committer"]["date"].replace("Z", "+00:00"))

    handoff = []
    try:
        meta = gh(f"repos/{repo}/contents/Docs/ProjectRoom/handoff.json?ref=main", runner)
        import base64
        doc = json.loads(base64.b64decode(meta["content"]))
        for it in doc.get("items", []):
            handoff.append({
                "id": it.get("id"),
                "owner": it.get("owner"),
                "state": it.get("state"),
                "heartbeat_h": age_hours(it.get("heartbeat"), now),
                "next": (it.get("next") or "")[:140],
            })
    except Exception as exc:  # report, never guess
        handoff = {"error": str(exc)[:200]}

    facts = {
        "main": sha,
        "mainUrl": f"https://github.com/{repo}/commit/{sha}",
        "mainWhen": when.strftime("%d %b, %H:%M UTC"),
        "mainMsg": head["commit"]["message"].splitlines()[0][:120],
        "prs": f"{len(merged)} merged · {len(open_prs)} open",
        "open": [{"n": p["number"], "t": p["title"][:90], "b": p["head"]["ref"], "draft": p["draft"]}
                 for p in open_prs],
        "release": rel,
        "releaseUrl": f"https://github.com/{repo}/releases/tag/{rel}" if rel else None,
        "handoff": handoff,
    }
    # heartbeat ages change every run; keep them out of the digest
    stable = dict(facts, handoff=[{k: v for k, v in h.items() if k != "heartbeat_h"} for h in handoff]
                  if isinstance(handoff, list) else handoff)
    facts["digest"] = hashlib.sha1(json.dumps(stable, sort_keys=True).encode()).hexdigest()[:12]
    return facts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="dylandlr/torrid")
    ap.add_argument("--state", help="file holding the last digest; enables 'unchanged'")
    a = ap.parse_args(argv)
    facts = build(a.repo)
    if a.state:
        try:
            prev = open(a.state).read().strip()
        except OSError:
            prev = ""
        facts["unchanged"] = prev == facts["digest"]
        with open(a.state, "w") as fh:
            fh.write(facts["digest"])
    json.dump(facts, sys.stdout, ensure_ascii=False, separators=(",", ":"))
    print()


if __name__ == "__main__":
    main()
