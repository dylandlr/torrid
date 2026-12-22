#!/usr/bin/env python3
"""Rank Claude sessions by token spend, and diff two snapshots.

Input: a JSON file holding a list of session records, as the
claude-code-remote `get_session` tool returns them (the object under "ccr"),
or a bare list of {"title", "model", "context", "cache_read", "cache_write",
"input", "output", "cost_usd", "replies"} rows.

    python3 Tools/agent/token_ledger.py snapshot.json
    python3 Tools/agent/token_ledger.py --diff before.json after.json

The diff is the measurement step of the hill climb in Docs/Agents/TokenBudget.md:
take a snapshot, change one thing, take another, keep the change only if the
spend per unit of work went down.
"""
import argparse
import json
import sys


def row(rec):
    if "usage" not in rec and "cost_usd" in rec:
        return rec
    meta = rec.get("external_metadata", {})
    use = meta.get("usage", {})
    return {
        "title": rec.get("title", rec.get("id", "?")),
        "model": meta.get("last_served_model") or rec.get("configured_model"),
        "context": meta.get("context_usage", {}).get("used_tokens", 0),
        "cache_read": use.get("cache_read_tokens", 0),
        "cache_write": use.get("cache_write_tokens", 0),
        "input": use.get("input_tokens", 0),
        "output": use.get("output_tokens", 0),
        "cost_usd": use.get("cost_usd", 0.0),
        "replies": meta.get("claude_reply_count", 0),
    }


def load(path):
    data = json.load(open(path))
    if isinstance(data, dict):
        data = data.get("sessions", [data])
    return [row(r.get("ccr", r)) for r in data]


def table(rows):
    rows = sorted(rows, key=lambda r: -r["cost_usd"])
    total = sum(r["cost_usd"] for r in rows) or 1.0
    out = ["| Session | Model | Context k | Cache read M | Cache write M | Output k | Cost $ | Share |",
           "|---|---|--:|--:|--:|--:|--:|--:|"]
    for r in rows:
        out.append("| {} | {} | {:.0f} | {:.1f} | {:.2f} | {:.0f} | {:.2f} | {:.0%} |".format(
            r["title"][:40], r["model"], r["context"] / 1e3, r["cache_read"] / 1e6,
            r["cache_write"] / 1e6, r["output"] / 1e3, r["cost_usd"], r["cost_usd"] / total))
    cr = sum(r["cache_read"] for r in rows)
    out.append("")
    out.append(f"Total ${total:.2f}; cache reads {cr/1e6:.0f}M tokens, "
               f"output {sum(r['output'] for r in rows)/1e6:.2f}M tokens.")
    return "\n".join(out)


def diff(before, after):
    b = {r["title"]: r for r in before}
    out = ["| Session | Δ cost $ | Δ cache read M | Δ output k |", "|---|--:|--:|--:|"]
    for r in sorted(after, key=lambda r: -(r["cost_usd"] - b.get(r["title"], {}).get("cost_usd", 0))):
        o = b.get(r["title"], {"cost_usd": 0, "cache_read": 0, "output": 0})
        dc = r["cost_usd"] - o["cost_usd"]
        if abs(dc) < 0.005:
            continue
        out.append("| {} | {:+.2f} | {:+.1f} | {:+.0f} |".format(
            r["title"][:40], dc, (r["cache_read"] - o["cache_read"]) / 1e6, (r["output"] - o["output"]) / 1e3))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--diff", action="store_true", help="compare two snapshots: BEFORE AFTER")
    a = ap.parse_args(argv)
    if a.diff:
        if len(a.files) != 2:
            ap.error("--diff takes BEFORE AFTER")
        print(diff(load(a.files[0]), load(a.files[1])))
    else:
        print(table([r for f in a.files for r in load(f)]))


if __name__ == "__main__":
    sys.exit(main())
