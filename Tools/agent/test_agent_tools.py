"""Tests for the token-saving agent tools. Run: python3 -m pytest Tools/agent -q"""
import base64
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "ProjectRoom"))

import logtail  # noqa: E402
import sweep_github  # noqa: E402
import token_ledger  # noqa: E402


def test_logtail_collapses_repeats_and_counts():
    lines = [f"[2026.12.18-01.00.{i:02d}][  1]LogTemp: Error: Missing asset /Game/A{i}.uasset\n" for i in range(50)]
    lines += ["LogInit: Warning: slow shader 12 ms\n"] * 5 + ["Build succeeded, 0 error(s)\n"]
    out = logtail.summarise(lines, tail=2, max_errors=30)
    assert "errors 50 (1 distinct shown)" in out
    assert "5x" in out
    assert out.rstrip().endswith("Build succeeded, 0 error(s)")


def test_ledger_ranks_by_cost_and_diffs():
    a = [{"title": "sweep", "model": "m", "context": 240000, "cache_read": 1e8, "cache_write": 1e6,
          "input": 0, "output": 1e5, "cost_usd": 60.0, "replies": 3},
         {"title": "work", "model": "m", "context": 100000, "cache_read": 1e7, "cache_write": 1e5,
          "input": 0, "output": 1e4, "cost_usd": 10.0, "replies": 1}]
    t = token_ledger.table(a)
    assert t.index("sweep") < t.index("work") and "86%" in t
    b = [dict(a[0], cost_usd=62.5, cache_read=1.05e8), a[1]]
    d = token_ledger.diff(a, b)
    assert "+2.50" in d and "work" not in d


def test_ledger_reads_get_session_shape():
    rec = {"ccr": {"title": "T", "configured_model": "x", "external_metadata": {
        "usage": {"cache_read_tokens": 5, "cache_write_tokens": 1, "input_tokens": 0,
                  "output_tokens": 2, "cost_usd": 1.5},
        "context_usage": {"used_tokens": 9}, "claude_reply_count": 4}}}
    r = token_ledger.row(rec["ccr"])
    assert r["cost_usd"] == 1.5 and r["context"] == 9 and r["model"] == "x"


def fake_runner(path):
    if path.endswith("commits/main"):
        return {"sha": "abcdef1234", "commit": {"message": "Land it\n\nbody",
                                                 "committer": {"date": "2026-12-22T18:05:00Z"}}}
    if "pulls" in path:
        return [{"number": 2, "state": "open", "merged_at": None, "title": "Open one", "draft": True,
                 "head": {"ref": "b2"}},
                {"number": 1, "state": "closed", "merged_at": "x", "title": "Done", "draft": False,
                 "head": {"ref": "b1"}}]
    if "releases" in path:
        return [{"tag_name": "draft-1", "draft": True}, {"tag_name": "spindle-2", "draft": False}]
    doc = {"items": [{"id": "a", "owner": "codex", "state": "working",
                      "heartbeat": "2026-12-22T12:00:00Z", "next": "x"}]}
    return {"content": base64.b64encode(json.dumps(doc).encode()).decode()}


def test_sweep_digest_ignores_heartbeat_age():
    now = datetime(2026, 12, 22, 18, 0, tzinfo=timezone.utc)
    f1 = sweep_github.build("o/r", fake_runner, now)
    f2 = sweep_github.build("o/r", fake_runner, datetime(2026, 12, 22, 19, 0, tzinfo=timezone.utc))
    assert f1["prs"] == "1 merged · 1 open" and f1["release"] == "spindle-2" and f1["main"] == "abcdef1"
    assert f1["handoff"][0]["heartbeat_h"] == 6.0 and f2["handoff"][0]["heartbeat_h"] == 7.0
    assert f1["digest"] == f2["digest"]
    assert len(json.dumps(f1)) < 2000
