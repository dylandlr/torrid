#!/usr/bin/env python3
"""Summarise a long build or Unreal log before an agent reads it.

Agents on DylPC were reading whole UnrealBuildTool / editor / packaging logs
(often tens of thousands of lines) to find a handful of errors. Every one of
those lines then stays in the session's context and is re-read on every later
tool call. Run this instead and read its output; open the log itself only at
the line numbers it prints.

    python3 Tools/agent/logtail.py Saved/Logs/Torrid.log [--tail 40] [--max 30]

Prints: line count, error and warning counts, the first --max distinct error
lines (with line numbers, numbers and paths folded so repeats collapse), the
distinct warnings' top 10 by frequency, and the last --tail lines.
"""
import argparse
import re
import sys
from collections import Counter

ERR = re.compile(r"\b(error|fatal|assertion failed|exception|crash)\b|: E\d{4}:|LogWindows: Error", re.I)
WARN = re.compile(r"\bwarning\b", re.I)
FOLD = re.compile(r"0x[0-9a-f]+|\d+(\.\d+)?|[A-Z]:\\[^ :]+|/[^ :]+/[^ :]+")


def fold(line):
    line = re.sub(r"^\[[^\]]*\]\[[^\]]*\]", "", line)  # UE timestamp/frame prefix
    return FOLD.sub("#", line.strip())[:220]


def summarise(lines, tail=40, max_errors=30):
    errors, seen, warns = [], set(), Counter()
    n_err = n_warn = 0
    for i, line in enumerate(lines, 1):
        if ERR.search(line) and not re.search(r"\b0 error", line, re.I):
            n_err += 1
            k = fold(line)
            if k not in seen and len(errors) < max_errors:
                seen.add(k)
                errors.append(f"{i}: {line.rstrip()[:300]}")
        elif WARN.search(line):
            n_warn += 1
            warns[fold(line)] += 1
    out = [f"lines {len(lines)}  errors {n_err} ({len(seen)} distinct shown)  warnings {n_warn}"]
    if errors:
        out += ["", "-- errors (first occurrence) --"] + errors
    if warns:
        out += ["", "-- top warnings --"] + [f"{c}x {w}" for w, c in warns.most_common(10)]
    out += ["", f"-- last {tail} lines --"] + [l.rstrip()[:300] for l in lines[-tail:]]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--tail", type=int, default=40)
    ap.add_argument("--max", type=int, default=30)
    a = ap.parse_args(argv)
    with open(a.log, encoding="utf-8", errors="replace") as fh:
        print(summarise(fh.readlines(), a.tail, a.max))


if __name__ == "__main__":
    sys.exit(main())
