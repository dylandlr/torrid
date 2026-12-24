"""Old Chimes AAA gate: re-check the deterministic obligations against the checked-out commit.

Run from the repository root:

    python -B Tools/aaa_gate.py [--json out.json] [--root DIR] [--strict]

Every deterministic obligation is checked directly against the committed source
and records. Each line names the source files it read, the measured value and the
threshold. Verdicts follow the formal-verification vocabulary:

  PROVED       a sound code argument or exhaustive check over the stated domain
  DISPROVED    a concrete violation (file, value, frame) was found
  TESTED_ONLY  the code clauses hold but the runtime clause rests on recorded runs
  UNKNOWN      evidence is missing, unparseable or not in the repository

Missing evidence is UNKNOWN, never PROVED. Aesthetic comparison with the
reference video is a human judgement and is never PROVED here. This gate does not
and cannot declare AAA reached: that needs the owner's agreement.

Exit status: 1 if any mandatory deterministic obligation is DISPROVED or UNKNOWN
(missing or unparseable evidence); with --strict, TESTED_ONLY also fails. 0 otherwise.
Python 3.11 standard library only. The gate only reads files.
"""
from __future__ import annotations

import argparse
import calendar
import collections
import ast
import dataclasses
import hashlib
import itertools
import json
import math
import re
import subprocess
import sys
from pathlib import Path

PROVED, DISPROVED, TESTED_ONLY, UNKNOWN = "PROVED", "DISPROVED", "TESTED_ONLY", "UNKNOWN"

SRC = "Source/Torrid/"
MOTH = SRC + "Moth.inl"
PORTER = SRC + "Porter.inl"
VENDORS = SRC + "Vendors.inl"
AUDIO = SRC + "MarketAudio.inl"
RUN = SRC + "SpindleRun.inl"
SPINDLE = SRC + "Spindle.inl"
BENCHSRC = SRC + "Benchmark.inl"
TOWERS = SRC + "BoroughTowers.inl"
FACADES = SRC + "BoroughFacades.inl"
VISIT = SRC + "BoroughVisit.inl"
TIDE = SRC + "TideAudio.cpp"
BOROUGH = SRC + "Borough.cpp"
TAILOR = "Tools/moth_tailor.py"
MASKS = "Tools/moth_masks.py"
DOC = "Docs/Spindle.md"
D = "Docs/Spindle/"
MOTHJSON = D + "Moth.json"
CHEATSHEET = ".agents/skills/torrid-project-history/cheatsheet.md"
CITY = "Docs/CityProduction.md"
PHASES = ("Morning", "Midday", "Evening")
BENCH = [(p, ed, f"{D}Bench{p}{'Chimes' if ed else ''}.json") for p in PHASES for ed in (False, True)]


class Missing(Exception):
    """An evidence file the check needs is not in the checkout."""


class Unparsed(Exception):
    """The source no longer has the shape the check reads; the claim is left open."""


@dataclasses.dataclass
class Result:
    id: str
    area: str
    verdict: str
    measured: str
    threshold: str
    sources: list
    notes: str = ""
    mandatory: bool = True
    kind: str = "deterministic"
    missing: list = dataclasses.field(default_factory=list)


class Repo:
    def __init__(self, root):
        self.root = Path(root)
        self.read = set()
        self._runs = None

    def has(self, rel):
        return (self.root / rel).is_file()

    def text(self, rel):
        p = self.root / rel
        if not p.is_file():
            raise Missing(rel)
        self.read.add(rel)
        return p.read_text(encoding="utf-8", errors="replace")

    def json(self, rel):
        try:
            return json.loads(self.text(rel))
        except json.JSONDecodeError as e:
            raise Unparsed(f"{rel}: {e}")

    # The gate's own contract and verdicts (Docs/AAA/) quote the evidence strings it searches for,
    # so they must never count as evidence for themselves.
    SELF = ("Docs/AAA/", "Saved/AAA/")

    def glob(self, pattern):
        rels = (str(p.relative_to(self.root)).replace("\\", "/") for p in self.root.glob(pattern) if p.is_file())
        return sorted(rel for rel in rels if not rel.startswith(self.SELF))

    def git(self, *args):
        try:
            out = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.returncode, out.stdout


# ---------------------------------------------------------------- helpers


def strip_code(text):
    """Remove // and /* */ comments and #if 0 ... #endif blocks, so disabled code never counts."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return re.sub(r"^\s*#\s*if\s+0\b.*?^\s*#\s*endif[^\n]*", "", text, flags=re.S | re.M)


def depth_at(text, pos):
    """Brace depth of position pos inside text (0 = the function body's own level)."""
    return text.count("{", 0, pos) - text.count("}", 0, pos)


def req(cond, what):
    if not cond:
        raise Unparsed(what)
    return cond


def line_no(text, needle, start=0):
    i = text.find(needle, start)
    return None if i < 0 else text.count("\n", 0, i) + 1


def at(rel, text, needle):
    n = line_no(text, needle)
    return f"{rel}:{n}" if n else rel


def body(text, header):
    """Brace-matched body of the first definition matching the header regex."""
    m = req(re.search(header, text), f"definition {header!r}")
    i = req(text.find("{", m.end()) + 1, f"body of {header!r}")
    depth, j = 1, i
    while depth and j < len(text):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        j += 1
    req(depth == 0, f"unbalanced body {header!r}")
    return text[i:j - 1]


def num(pattern, text, what):
    m = req(re.search(pattern, text), what)
    return float(m.group(1))


_CTOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/', re.S)


# Preprocessor conditions under which code is compiled out of a shipping build (CH-15 'player-visible' only).
DEV_ONLY = r"!\s*UE_BUILD_SHIPPING(\s*\|\|\s*WITH_EDITOR)?|WITH_EDITOR"


def _spliced(text):
    """Refuse C++ text whose lines a compiler joins differently from the gate. A backslash at the end of a line splices
    the next line onto it (a '// ... \\' comment then swallows the next line, and an identifier split across the two
    lines is one name), and a block comment that runs over a line end inside a preprocessor directive carries the
    directive onto the comment's last line ('#if 0 /*' + '*/ || 1' is '#if 0 || 1', which is true). The gate reads
    lines one at a time, so with either it would read code the compiler does not see, or miss code it does: Unparsed.
    (Round 4: a fake '#if 0' around a live return in DressPitch's tail left EN-07 PROVED.)"""
    if re.search(r"\\[ \t]*\r?\n", text):
        raise Unparsed(f"a backslash line splice at line {text.count(chr(10), 0, re.search(r'[\\][ \t]*\r?\n', text).start()) + 1}")
    for m in _CTOKEN.finditer(text):
        s = m.group(0)
        if not s.startswith("/*") or "\n" not in s:
            continue
        line_start = text.rfind("\n", 0, m.start()) + 1
        line_end = text.find("\n", m.end())
        after = text[m.end():len(text) if line_end < 0 else line_end]
        if text[line_start:m.start()].lstrip().startswith("#") or after.lstrip().startswith("#"):
            raise Unparsed(f"a block comment carries a preprocessor directive over line {text.count(chr(10), 0, m.start()) + 1}")
    return text


def blank(text, strings=False, dead_if=r"0|false"):
    """Comments and #if 0 blocks (and, with strings=True, string-literal contents) become spaces.
    Unlike strip_code, offsets and line numbers are unchanged, and '//' inside a string is not a comment."""
    text = _spliced(text)

    def sub(m):
        s = m.group(0)
        if s.startswith('"'):
            return '"' + re.sub(r"[^\n]", " ", s[1:-1]) + '"' if strings else s
        return re.sub(r"[^\n]", " ", s)
    text = _CTOKEN.sub(sub, text)
    # '#if 0' / '#if false' blocks up to their own #else, #elif or #endif, counting nested #if lines (a
    # non-greedy match to the first #endif left the rest of an outer dead block live).
    out, stack = [], []  # one entry per open #if: True while its current branch is '#if 0' / '#if false'
    for line in text.split("\n"):
        d = re.match(r"\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)", line)
        if d and d.group(1).startswith("if"):
            stack.append(d.group(1) == "if" and re.fullmatch(r"\s*\(?\s*(%s)\s*\)?\s*(//.*)?" % dead_if, d.group(2)) is not None)
            dead = any(stack)
        elif d and stack and d.group(1) in ("elif", "else"):
            dead = any(stack)
            stack[-1] = False  # the next branch is not known to be dead
        elif d and stack and d.group(1) == "endif":
            dead = any(stack)
            stack.pop()
        else:
            dead = any(stack)
        out.append(re.sub(r"[^\n]", " ", line) if dead else line)
    return "\n".join(out)


def split_top(s, sep=","):
    """Split at sep outside (), [] and {}."""
    out, depth, cur = [], 0, []
    for ch in s:
        depth += (ch in "([{") - (ch in ")]}")
        if ch == sep and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur))
    return out


def brace_body(text, open_at):
    """Text inside the brace that opens at index open_at, and the index after its closing brace."""
    req(text[open_at] == "{", "brace")
    depth, j = 0, open_at
    while j < len(text):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        j += 1
        if depth == 0:
            return text[open_at + 1:j - 1], j
    raise Unparsed("unbalanced braces")


_CFUNCS = {"lerp": lambda a, b, t: a + (b - a) * t, "min": min, "max": max, "abs": abs}


def cexpr(src, env):
    """Evaluate a C++ arithmetic expression without eval(): numbers, names from env, + - * /, unary minus,
    Name[k] subscripts and FMath::Lerp/Min/Max/Abs. Anything else is Unparsed."""
    s = re.sub(r"FMath::(Lerp|Min|Max|Abs)\(", lambda m: m.group(1).lower() + "(", src.strip())
    s = re.sub(r"(\d\.?\d*)[fF]\b", r"\1", s)
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        raise Unparsed(f"expression {src!r}")
    # Round 5 (second refuter): C++ arithmetic on integer literals is integer arithmetic, so 2/3 is 0, not 0.667 (the
    # gate read '(T-Stages[0])*(2/3)' as a smooth move when the compiled code teleports). An integer literal (no '.', no
    # exponent) stays an int, int op int stays an int and int / int truncates toward zero, as in C++. Names from env are
    # read as doubles (every name the gate puts there is a double in the code it read); the result is a float.
    def cdiv(a, b):
        if isinstance(a, int) and isinstance(b, int):
            q = abs(a) // abs(b)
            return q if (a >= 0) == (b >= 0) else -q
        return a / b
    ops = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: cdiv}

    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.Name) and n.id in env and type(env[n.id]) in (int, float):
            return float(env[n.id])
        if isinstance(n, ast.UnaryOp) and type(n.op) in (ast.USub, ast.UAdd):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            try:
                return ops[type(n.op)](ev(n.left), ev(n.right))
            except ZeroDivisionError:
                raise Unparsed(f"division by zero in {src!r}")
        if (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and isinstance(env.get(n.value.id), (list, tuple))
                and isinstance(n.slice, ast.Constant) and type(n.slice.value) is int and 0 <= n.slice.value < len(env[n.value.id])):
            return float(env[n.value.id][n.slice.value])
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _CFUNCS and not n.keywords:
            v = _CFUNCS[n.func.id](*[ev(a) for a in n.args])
            return v if n.func.id != "lerp" else float(v)
        raise Unparsed(f"term {ast.dump(n)[:60]} in {src!r}")
    return float(ev(tree.body))


# ---------------------------------------------------------------- run evidence (round 5)
#
# The PC commits run logs under Docs/Spindle/Logs/<Run>/. Logs, bench JSON and import dumps record no commit (the bench
# and capture JSON carry a 'module' sha256 of the built binary, a build stamp the repository cannot map to a commit), so a
# run counts as evidence only through a committed manifest, Docs/Spindle/Logs/<Run>/run.json:
#
#   {"commit": "<40-hex commit the build and the tools ran from>", "dirty": false,
#    "build": "editor" | "packaged" | "import",
#    "contended": false,
#    "files":   {"<repo path>": "<git blob id, as `git hash-object <path>` prints>", ...},
#    "assets":  {"Content/...uasset": "<sha256 of the file's bytes>", ...},
#    "outputs": {"<name inside the run folder>": "<git blob id of the committed output>", ...}}
#
# A run is bound for a check only when: this checkout is a git work tree; the commit exists in it; dirty is false; every
# input file the check depends on is listed, its listed blob equals both the commit's blob and this checkout's file (so it
# is unchanged from the run's commit to HEAD), and (for the game) no Source/ file was added or removed between them;
# every asset the check depends on is listed with the sha256 Assets.json records at HEAD. Only the listed outputs whose
# blob matches, here and as committed at HEAD, are read; run.json itself must be committed as it is. A contended run (contended true, or any path segment 'Contended') never counts for timing.
# Anything under Docs/Spindle/Logs/ that no bound manifest lists is not evidence for anything, either way.
RUNS = "Docs/Spindle/Logs/"
MANIFEST = "run.json"
GAME_INPUT_DIRS = ("Source/", "Config/")
# Refuter round 5: Assets.json (the record of Content/, which is not in git) is a game input too, so a run made before
# the content changed is not bound after it.
GAME_INPUT_FILES = ("Torrid.uproject", "Assets.json")
# The engine's log stamp, UTC by default: [2026.12.18-04.41.25:584].
_STAMP = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):\d+\]", re.M)


def log_stamps(txt):
    """UTC epoch seconds of every engine-stamped line, in order."""
    return [calendar.timegm((int(a), int(b), int(c), int(d), int(e), int(f), 0, 0, 0)) for a, b, c, d, e, f in _STAMP.findall(txt)]
IMPORT_INPUTS = ("Tools/moth_tailor.py", "Tools/import_moth.py")
ASSETS = "Assets.json"


def legacy_evidence(paths):
    """Paths outside the run folders: the evidence scans read these as before; run folders count only when bound."""
    return [p for p in paths if not p.startswith(RUNS)]


def game_inputs(r):
    """Every input of the game build in this checkout: all of Source/ (one module: Borough.cpp includes the .inl files,
    so the gate cannot show an edit in one file leaves another's runtime unchanged, e.g. ParkCart's solid and SY-07's
    stand), Config/ and the project file."""
    out = [p for d in GAME_INPUT_DIRS for p in r.glob(d + "**/*")]
    return sorted(set(out) | {p for p in GAME_INPUT_FILES if r.has(p)})


def _blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class Runs:
    """The run folders under RUNS, their manifests and the binding test, cached per gate run."""

    def __init__(self, r):
        self.r = r
        self.trees = {}
        self.dirs = sorted({str(Path(p).parent).replace("\\", "/") for p in r.glob(RUNS + "**/*")})
        self.manifests = {}
        for d in self.dirs:
            rel = d + "/" + MANIFEST
            if r.has(rel):
                try:
                    m = json.loads((r.root / rel).read_text(encoding="utf-8"))
                    self.manifests[d] = m if isinstance(m, dict) else None
                except json.JSONDecodeError:
                    self.manifests[d] = None
        # Refuter round 5: an output blob listed by two run folders (one log filed as both the editor and the packaged run,
        # or as two of SY-07's three runs) is evidence for neither.
        seen = collections.Counter(b for m in self.manifests.values() if isinstance(m, dict)
                                   for b in set((m.get("outputs") or {}).values()) if isinstance(m.get("outputs"), dict))
        self.reused = {b for b, n in seen.items() if n > 1}
        top = r.git("rev-parse", "--show-toplevel")
        self.git = bool(top and top[0] == 0 and Path(top[1].strip()).resolve() == r.root.resolve())

    def unmanifested(self):
        return [d for d in self.dirs if d not in self.manifests]

    def tree(self, commit):
        if commit not in self.trees:
            out = self.r.git("ls-tree", "-r", "--full-tree", commit)
            self.trees[commit] = None if not out or out[0] != 0 else {
                line.split("\t", 1)[1]: line.split()[2] for line in out[1].splitlines() if "\t" in line}
        return self.trees[commit]

    def bind(self, d, inputs, assets=(), game=False):
        """(bound, reason): may the run in folder d speak for a check that reads inputs (and assets)?"""
        m = self.manifests.get(d)
        if m is None:
            return False, f"{d}: no committed {MANIFEST}" if d not in self.manifests else f"{d}/{MANIFEST} is not a JSON object"
        c = m.get("commit")
        if not (isinstance(c, str) and re.fullmatch(r"[0-9a-f]{40}", c)):
            return False, f"{d}/{MANIFEST}: commit is not a 40-hex id"
        if m.get("dirty") is not False:
            return False, f"{d}/{MANIFEST}: dirty is not false"
        if not self.git:
            return False, "this checkout is not a git work tree, so a run's commit cannot be checked"
        head, rel = self.tree("HEAD"), d + "/" + MANIFEST
        if head is None or head.get(rel) != _blob((self.r.root / rel).read_bytes()):
            return False, f"{rel} is not committed as it is here"
        tree = self.tree(c)
        if tree is None:
            return False, f"{d}/{MANIFEST}: commit {c[:8]} is not in this repository"
        # Refuter round 5: a commit (not a tree id), and one in HEAD's history (not a dangling or another branch's commit).
        kind, anc = self.r.git("cat-file", "-t", c), self.r.git("merge-base", "--is-ancestor", c, "HEAD")
        if not (kind and kind[0] == 0 and kind[1].strip() == "commit" and anc and anc[0] == 0):
            return False, f"{d}/{MANIFEST}: {c[:8]} is not a commit in HEAD's history"
        files = m.get("files") if isinstance(m.get("files"), dict) else {}
        if game:
            old = {p for p in tree if p.startswith(GAME_INPUT_DIRS) or p in GAME_INPUT_FILES}
            if old != set(inputs):
                diff = sorted(old ^ set(inputs))
                return False, f"{d}: game inputs added or removed since {c[:8]} ({diff[:2]})"
        for p in inputs:
            if p not in files:
                return False, f"{d}/{MANIFEST}: {p} not listed"
            here = _blob((self.r.root / p).read_bytes()) if self.r.has(p) else None
            if not (files[p] == tree.get(p) == here):
                return False, f"{d}: {p} differs between {c[:8]} and this checkout (or from the manifest)"
        if assets:
            have = assets_json(self.r)
            listed = m.get("assets") if isinstance(m.get("assets"), dict) else {}
            for a in assets:
                if a not in have:
                    return False, f"{a} is not in {ASSETS}"
                if listed.get(a) != have[a]:
                    return False, f"{d}/{MANIFEST}: {a} not listed with {ASSETS}'s sha256"
        return True, ""

    def outputs(self, inputs, assets=(), game=False, timing=False, build=None):
        """Bound outputs: [(folder, rel, text, manifest)], and the reasons the other run folders were not bound."""
        got, why = [], []
        for d in self.dirs:
            ok, reason = self.bind(d, inputs, assets, game)
            if not ok:
                why.append(reason)
                continue
            m = self.manifests[d]
            if build is not None and m.get("build") != build:
                continue
            contended = contended_run(d, m)
            if timing and contended:
                why.append(f"{d}: contended, never evidence for timing")
                continue
            for name, blob in sorted((m.get("outputs") or {}).items()):
                rel = d + "/" + name
                if ("/" in name or not self.r.has(rel) or _blob((self.r.root / rel).read_bytes()) != blob
                        or (self.tree("HEAD") or {}).get(rel) != blob):
                    why.append(f"{rel}: not present or not the listed output")
                    continue
                if blob in self.reused:
                    why.append(f"{rel}: the same output is listed by another run folder")
                    continue
                txt = self.r.text(rel)
                # Refuter round 5: a run made from the commit cannot have started before the commit existed. An output
                # without the engine's stamps cannot be placed in time and is not read.
                ct, stamps = self.r.git("show", "-s", "--format=%ct", m["commit"]), log_stamps(txt)
                if not stamps or not (ct and ct[0] == 0) or stamps[0] < int(ct[1].strip()):
                    why.append(f"{rel}: " + ("no engine time stamps" if not stamps else f"starts before commit {m['commit'][:8]} was made"))
                    continue
                got.append((d, rel, txt, m))
        return got, why


# Gate round 9: since 1f9d073, Tools/run_manifest.py leaves a watched process out of 'contended' when it used less than
# idleCpuSeconds (1 s) of CPU while the run watched it, and records each one in the invocation's contention 'others' with
# idle and cpuSeconds. The gate still reads 'contended' false as the only way into timing, and now also holds the record
# to that rule: a run is contended unless 'contended' is false, no path segment says Contended, no invocation says it
# was contended, and every other watched process an invocation lists is marked idle with a measured cpuSeconds below
# the threshold (at most 1 s). A record from before 1f9d073 that lists any other process stays contended.
IDLE_CPU_MAX = 1.


def contended_run(d, m):
    """True unless the manifest m of folder d shows an uncontended run by the rule above."""
    if m.get("contended") is not False or any("contended" in s.lower() for s in d.split("/")):
        return True
    for inv in m.get("invocations") or []:
        if not isinstance(inv, dict):
            return True
        if inv.get("contended") is True:
            return True
        c = inv.get("contention")
        if c is None:
            continue
        if not isinstance(c, dict) or c.get("contended") is True:
            return True
        limit = c.get("idleCpuSeconds")
        limit = min(IDLE_CPU_MAX, limit) if isinstance(limit, (int, float)) and not isinstance(limit, bool) else IDLE_CPU_MAX
        for o in c.get("others") or []:
            cpu = o.get("cpuSeconds") if isinstance(o, dict) else None
            if not (isinstance(o, dict) and o.get("idle") is True and isinstance(cpu, (int, float)) and not isinstance(cpu, bool)
                    and 0 <= cpu < limit):
                return True
    return False


def bound_output(r, d, m, name):
    """The text of a bound folder's listed output that carries no engine stamps (a record such as BenchMorning.json), when
    its bytes are the listed blob and the committed one; else None. The folder must already be bound (Runs.outputs)."""
    rel = d + "/" + name
    blob = (m.get("outputs") or {}).get(name) if isinstance(m.get("outputs"), dict) else None
    rf = run_folders(r)
    if not blob or "/" in name or not r.has(rel) or _blob((r.root / rel).read_bytes()) != blob or (rf.tree("HEAD") or {}).get(rel) != blob:
        return None
    return r.text(rel)


def run_folders(r):
    if r._runs is None:
        r._runs = Runs(r)
    return r._runs


def assets_json(r):
    """Content path -> sha256 from Assets.json at HEAD (empty when absent)."""
    if not r.has(ASSETS):
        return {}
    d = r.json(ASSETS)
    return {k: v for a in (d.get("archives") or {}).values() for k, v in (a.get("files") or {}).items()}


def game_outputs(r, timing=False, assets=(), build=None):
    rf = run_folders(r)
    return rf.outputs(game_inputs(r), assets=assets, game=True, timing=timing, build=build)


def unbound_note(why):
    why = sorted(set(why))
    none = [w for w in why if w.endswith(f": no committed {MANIFEST}")]
    if none and len(none) == len(why):
        return f"no run.json in any of the {len(none)} run folders"
    return "; ".join(why[:2]) + (f"; {len(why) - 2} more" if len(why) > 2 else "")


def bench_runs(r):
    runs = []
    for phase, packaged, rel in BENCH:
        d = r.json(rel)
        runs.append((phase, packaged, rel, d))
    return runs


_STOP = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*BENCH stop (\d+) (.+?) frame (\d+) stand ([01]) counter ([01]) "
                   r"prompt ([01]) receipts (\d+) maps (\d+)/(\d+) ", re.M)
_AUDIO = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*BENCH audio (\d+) (.*?)\r?$", re.M)
_DONE = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*BENCH complete frames (\d+) receipts (\d+) phase (Morning|Midday|Evening)\b", re.M)


def bench_log(txt):
    """A whole bench run read from its log (Benchmark.inl's BENCH stop/audio/complete lines), shaped like Bench*.json's
    stops; None unless it completed with stops 0..8 each logged once."""
    done = _DONE.findall(txt)
    stops = _STOP.findall(txt)
    if len(done) != 1 or [int(x[0]) for x in stops] != list(range(9)):
        return None
    audio = {int(i): a for i, a in _AUDIO.findall(txt)}
    return {"phase": done[0][2], "frames": int(done[0][0]),
            "stops": [{"index": int(i), "name": n, "frame": int(f), "stand": st == "1", "counterSolid": c == "1",
                       "prompt": pr == "1", "receipts": int(rc), "mapsResident": int(a), "maps": int(b), "audio": audio.get(int(i), "")}
                      for i, n, f, st, c, pr, rc, a, b in stops]}


# Gate round 7: the frame times a bench logs at each stop (Benchmark.inl's 'ms <mean> p95 <p95>'). Only a bound run folder
# that is not contended (run.json 'contended' false, no Contended segment) counts for timing, so they are read only from
# game_outputs(timing=True). No deterministic obligation has a frame-time threshold (FP-13 is the owner's empirical one,
# and the capture ms of a 12 fps film is not frame time); they are listed in the run-folder report only.
_STOP_MS = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*BENCH stop (\d+) (.+?) frame \d+ .*? ms (-?[\d.]+) p95 (-?[\d.]+) notice", re.M)


def bench_frame_times(r):
    """{rel: (phase, [mean ms per stop], p95 max)} from whole bench logs in bound, uncontended run folders, and the reasons
    the others are not read for timing."""
    timed, why = game_outputs(r, timing=True)
    out = {}
    for _, rel, txt, _ in timed:
        d = bench_log(txt)
        ms = _STOP_MS.findall(txt)
        if d and [int(i) for i, *_ in ms] == list(range(9)):
            out[rel] = (d["phase"], [float(a) for _, _, a, _ in ms], max(float(b) for *_, b in ms))
    return out, why


def bench_runs_bound(r):
    """bench_runs(), with each build's canonical Bench*.json replaced by bound bench logs of that build when bound logs
    cover all three phases (round 5). Returns (runs, which builds came from bound logs, why other run folders were not
    bound). Bound logs are never used for timing here: SY-07 and AU-03 read stands, counters and rooms only."""
    runs = bench_runs(r)
    bound, why = game_outputs(r)
    used = {}
    for kind, packaged in (("editor", False), ("packaged", True)):
        # Refuter round 5: the log must agree with its declared build (an editor run loads UnrealEditor modules).
        logs = [(rel, bench_log(txt)) for _, rel, txt, m in bound if m.get("build") == kind and rel.endswith(".log")
                and ("UnrealEditor" in txt) == (kind == "editor")]
        logs = [(rel, d) for rel, d in logs if d]
        if {d["phase"] for _, d in logs} == set(PHASES):
            runs = [x for x in runs if x[1] != packaged] + [(d["phase"], packaged, rel, d) for rel, d in logs]
            used[kind] = [rel for rel, _ in logs]
    return runs, used, why


def stops_by_name(d):
    return {s["name"]: s for s in d["stops"]}


def stop_lines(text, name):
    return [i + 1 for i, l in enumerate(text.splitlines()) if name in l]


# ---------------------------------------------------------------- characters

def ch01(r):
    m, a, run = r.text(MOTH), r.text(AUDIO), r.text(RUN)
    mp = body(m, r"const FSpindle\* MothPitch\(\)const")
    sm = body(m, r"void SeatMoth\(\)")
    clauses = {
        "near tier only (B->LOD!=2 -> nullptr)": "B->LOD!=2" in mp and "Find({-12,4})" in mp and "Moth Salt Fish" in mp,
        "control places nobody (EmptyFair return)": bool(re.search(r"if\(EmptyFair \|\| OrsoFailed\)return;", sm)),
        "single slot, retired before respawn": "TWeakObjectPtr<USkeletalMeshComponent> Orso;" in m
        and 0 <= sm.find("RetireMoth();") < sm.find("NewObject<USkeletalMeshComponent>"),
        "retired with the block": bool(re.search(r"if\(!Stall \|\| !B \|\| !B->Mesh\)\{if\(Orso\.IsValid\(\) \|\| OrsoStand\)RetireMoth\(\);return;\}", sm))
        and "C->SetupAttachment(B->Mesh)" in sm,
        "vendor side 1.02 m, facing street": "Inward*1.02" in sm and "Z(-Stall->Axis,0)" in sm,
    }
    code_ok = all(clauses.values())
    # The bench path returns before CheckFair's Fail("proprietor")/Fail("moth rig");
    # binding in bench runs is shown instead by the market loops, which need Orso.
    bench_skips_fail = "if(BenchReview){RunBench();return;}" in run
    audio_needs_orso = "!Orso.IsValid()" in body(a, r"void MountMarketAudio\(\)")
    seen = []
    for phase, packaged, rel, d in bench_runs(r):
        s = stops_by_name(d)
        bound = bool(d.get("audioStarts")) and audio_needs_orso
        extra = s["Orso's counter"]["maps"] - s["Market row"]["maps"]
        seen.append((phase, "packaged" if packaged else "editor", bound, extra))
    runs_ok = all(b for _, _, b, _ in seen)
    measured = (f"code clauses {sum(clauses.values())}/{len(clauses)}; runs with Orso bound "
                f"{sum(b for _, _, b, _ in seen)}/6 (audio loops started, MarketAudio.inl requires Orso); "
                f"Orso-stop minus row-stop maps {[e for *_, e in seen]}")
    notes = ("Correction to the acceptable-evidence text: SpindleRun.inl routes -SpindleBench runs to RunBench "
             "before the Fail(\"proprietor\")/Fail(\"moth rig\") checks" if bench_skips_fail else "")
    notes += "; Orso exists only at LOD 2, so 'persistent' holds within near-tier streaming only."
    if not code_ok:
        v = DISPROVED
        notes += " Failing clauses: " + ", ".join(k for k, ok in clauses.items() if not ok)
    else:
        v = TESTED_ONLY if runs_ok else UNKNOWN
    return Result("CH-01", "characters", v, measured,
                  "one Orso per near-tier load in all three phases; zero in EmptyFair; zero off LOD 2",
                  [at(MOTH, m, "MothPitch()const"), at(MOTH, m, "void SeatMoth()"), at(RUN, run, "if(BenchReview)"),
                   at(AUDIO, a, "!Orso.IsValid()")] + [x[2] for x in BENCH], notes)


def ch02a(r):
    mj, t, m = r.json(MOTHJSON), r.text(TAILOR), r.text(MOTH)
    maps = []
    for e in req(mj.get("maps"), "Moth.json maps"):
        parts = e.split()
        maps.append((parts[1], parts[2]))
    unique4k = [n for n, s in maps if re.search(r"orso|moth", n, re.I) and s == "4096x4096"]
    brine = sorted({n for n, s in maps if n in ("SkinBase", "StromaBase", "StrandMasks", "VeilBase") and s == "4096x4096"})
    reuse_mesh = "face=bpy.data.objects['SK_Rigger_Flax']" in t and "face.name=mesh.name='SK_Orso'" in t
    rigger = "SK_Rigger_%s" in m
    measured = (f"Orso-unique 4096^2 maps {len(unique4k)}; Brine 4096^2 maps bound {brine}; "
                f"SK_Orso is Brine's SK_Rigger_Flax mesh renamed: {reuse_mesh}; Brine Rigger garments worn: {rigger}")
    v = DISPROVED if not unique4k and reuse_mesh else UNKNOWN
    return Result("CH-02a", "characters", v, measured,
                  ">=1 Orso-unique 4096^2 skin colour map plus eye and hair assets differing from Brine's",
                  [MOTHJSON, at(TAILOR, t, "SK_Rigger_Flax"), at(TAILOR, t, "face.name"), at(MOTH, m, "SK_Rigger_%s")],
                  f"Moth.json is from module {mj.get('module', '?')[:8]} (pre-porter); the code path (moth_tailor.py) is unchanged on this commit.")


def ch04(r):
    m, vd, po, doc = r.text(MOTH), r.text(VENDORS), r.text(PORTER), r.text(DOC)
    sm = body(m, r"void SeatMoth\(\)")
    parts = re.findall(r'TEXT\("(\w+)"\)', req(re.search(r"for\(const TCHAR\* Part:\{([^}]*)\}\)", sm), "Orso garment list").group(1))
    orso = len(parts) + (1 if "Wear(Apron" in sm else 0)
    leader = "SetLeaderPoseComponent(C)" in sm
    mara_gate = "if(!Her)for(const TCHAR* Part:" in vd
    mara_garments = 0 if mara_gate else None
    porter_garments = po.count("SetLeaderPoseComponent")
    porter_mara = "SK_EX_Mara" in po
    mm = re.search(r"(\d+) Sef, (\d+) Mara", doc)
    nmara = int(mm.group(2)) if mm else None
    measured = (f"Orso separate garments {orso}/6 (leader pose {leader}); Mara vendors {nmara} with "
                f"{mara_garments} garment components; porter (SK_EX_Mara {porter_mara}) garment components {porter_garments}")
    ok_orso = orso == 6 and leader
    v = DISPROVED if (mara_garments == 0 or (porter_mara and porter_garments == 0)) else (PROVED if ok_orso else DISPROVED)
    return Result("CH-04", "characters", v, measured,
                  "every placed character wears separate garment geometry (rule 8); Orso 6/6",
                  [at(MOTH, m, "SK_Rigger_%s"), at(VENDORS, vd, "if(!Her)for"), at(PORTER, po, "SK_EX_Mara"), at(DOC, doc, "Sef, ")],
                  "Orso clause holds (6/6). Fails for Mara vendors and the porter unless the owner scopes rule 8 to principals.")


def ch06(r):
    m = r.text(MOTH)
    sm = body(m, r"void SeatMoth\(\)")
    morph = "Body->GetMorphTargets().Num()!=38" in sm
    length = "FMath::IsNearlyEqual(Reel->GetPlayLength(),15.f,.02f)" in sm
    stops_on_fail = bool(re.search(r"OrsoFailed=true;\s*UE_LOG\(LogTemp,Error,TEXT\(\"MOTH failed binding", sm))
    bones_asserted = bool(re.search(r"GetNumBones\(\)\s*(!=|==)\s*64", m))
    runs = bench_runs(r)
    bound = sum(bool(d.get("audioStarts")) for *_, d in runs)
    mj = r.json(MOTHJSON) if r.has(MOTHJSON) else {}
    rig = (mj.get("rig") or ["(none)"])[0]
    code_ok = morph and length and stops_on_fail
    measured = (f"bind asserts morphs==38 {morph}, |len-15|<=0.02 {length}, failure unbinds {stops_on_fail}; "
                f"bones asserted {bones_asserted}; runs past bind {bound}/6; Moth.json rig '{rig[:60]}'")
    v = DISPROVED if not code_ok else (TESTED_ONLY if bound == 6 else UNKNOWN)
    return Result("CH-06", "characters", v, measured, "morphs == 38, |length-15| <= 0.02; bones 64 (logged only)",
                  [at(MOTH, m, "GetMorphTargets().Num()!=38"), MOTHJSON] + [x[2] for x in BENCH],
                  "Bones: 64 appears only in Moth.json from an earlier module; not asserted in code. Art/Moth/imported.json is gitignored.")


def ch07(r):
    t, m, doc = r.text(TAILOR), r.text(MOTH), r.text(DOC)
    frames = int(num(r"for frame in range\((\d+)\)", t, "frame range"))
    seglen = int(num(r"action=frame//(\d+)%5", t, "segment frames"))
    fps = num(r"S\.render\.fps=(\d+)", t, "fps")
    work = req(re.search(r"const int Work\[3\]\[3\]=\{\{(\d),(\d),(\d)\},\{(\d),(\d),(\d)\},\{(\d),(\d),(\d)\}\};", m), "Work table")
    table = [list(map(int, work.groups()[i:i + 3])) for i in (0, 3, 6)]
    greet = int(num(r"MothGreeting=(\d+)", m, "MothGreeting"))
    action = num(r"MothAction=([\d.]+)", m, "MothAction")
    expected = [[0, 1, 0], [1, 2, 3], [4, 1, 4]]
    ok = table == expected and greet == 3 and seglen / fps == 3.0 == action and frames // seglen == 5
    doc_says_evening_only_close = "closing up" in doc and 1 in table[2]
    measured = (f"actions {frames // seglen} x {seglen} frames at {fps:g} fps = {seglen / fps:g} s; "
                f"Work {table}; greeting index {greet}")
    return Result("CH-07", "characters", PROVED if ok else DISPROVED, measured,
                  "5 actions of 90 frames (3 s); Morning {0,1,0}, Midday {1,2,3}, Evening {4,1,4}; greeting 3",
                  [at(TAILOR, t, "action=frame//"), at(MOTH, m, "const int Work[3][3]"), at(MOTH, m, "MothGreeting=")],
                  "Names map to indices only through comments. Evening includes index 1 (wrapping)" +
                  (", contrary to Spindle.md's evening description." if doc_says_evening_only_close else "."))


def ch08(r):
    t = r.text(TAILOR)
    targets = set(re.findall(r"keyframe_insert\('([^']+)'", t))
    clears = "shape_keys.animation_data_clear()" in t
    armature_only = "output('A_Counter',None)" in t and "{'ARMATURE','MESH'} if obj else {'ARMATURE'}" in t
    flex = req(re.search(r"\[(-?\d+(?:,-?\d+){4})\]\[action\]\+4\*wave", t), "finger flex table").group(1)
    flex = [int(x) for x in flex.split(",")]
    morph_curves = 0 if (targets == {"rotation_quaternion"} and clears and armature_only) else None
    sources = [at(TAILOR, t, "shape_keys.animation_data_clear()"), at(TAILOR, t, "keyframe_insert"), at(TAILOR, t, "output('A_Counter',None)")]
    notes = (f"Hands clause holds ({len(set(flex))} distinct flex values). Assumes the imported A_Counter is this script's "
             "output (cuts.json/imported.json are gitignored).")
    miss, dump = [], ""
    if morph_curves is None:
        # Round 5: the bake keys the shape keys now, so the script alone cannot say what the imported A_Counter holds. The
        # curve dump Tools/import_moth.py logs (MOTH_CURVES A_Counter {curve: peak |value| in the greeting window}) counts
        # from an import run bound to these two scripts; a dump from other scripts (A_CounterReadback.txt, a Blender
        # readback by no committed script) does not.
        segs = int(num(r"action=frame//(\d+)%5", t, "segment frames")), num(r"S\.render\.fps=(\d+)", t, "fps")
        im = r.text(IMPORT_INPUTS[1])
        win = req(re.search(r"if ([\d.]+)<=when<([\d.]+)\]", im), "import_moth.py greeting window").groups()
        req((float(win[0]), float(win[1])) == (3 * segs[0] / segs[1], 4 * segs[0] / segs[1]), "import_moth.py samples segment 3")
        bound, why = run_folders(r).outputs(list(IMPORT_INPUTS), build="import")
        peaks = []
        for _, rel, txt, _ in bound:
            for cm in re.finditer(r"MOTH_CURVES A_Counter (\{[^\n]*\})[ \t]*\r?\n(?:[^\n]*\n)*?[^\n]*MOTH_LOADED A_Counter\b(?:[^\n]*\n)*?[^\n]*MOTH_OK\b", txt):
                try:
                    vals = json.loads(cm.group(1))
                except json.JSONDecodeError:
                    continue
                peaks.append((rel, {k: float(x) for k, x in vals.items()}))
        sources += [at(IMPORT_INPUTS[1], im, "MOTH_CURVES")] + [p for p, _ in peaks]
        if peaks:
            rel, pk = peaks[-1]
            live = sorted(k for k, x in pk.items() if abs(x) > 0)
            morph_curves = len(live)
            dump = f"; bound import run {rel}: {len(pk)} curves, non-zero in {win[0]}-{win[1]} s: {live}"
            if any(len([k for k, x in q.items() if abs(x) > 0]) == 0 for _, q in peaks):
                morph_curves = 0
        else:
            miss = ["a curve dump of the imported A_Counter (Tools/import_moth.py's MOTH_CURVES line, then MOTH_LOADED "
                    "A_Counter and MOTH_OK) in a run folder whose run.json binds it to Tools/moth_tailor.py and "
                    "Tools/import_moth.py as they are here" + (f" ({unbound_note(why)})" if why else "")]
    measured = (f"keyed channels {sorted(targets)}; shape keys cleared {clears}; A_Counter exported armature-only "
                f"{armature_only}; morph curves in segment 3 = {morph_curves}{dump}; finger flex per action {flex}")
    hands = len(set(flex)) > 1
    v = DISPROVED if morph_curves == 0 or not hands else (TESTED_ONLY if morph_curves else UNKNOWN)
    return Result("CH-08", "characters", v, measured, ">=1 non-zero morph curve in segment 3; finger curl varies per action",
                  sources, notes, missing=miss)


def ch10(r):
    m, run, doc = r.text(MOTH), r.text(RUN), r.text(DOC)
    tm = body(m, r"void TendMoth\(\)")
    forced = "if(Customer && Segment!=MothGreeting)Orso->SetPosition(float(MothGreeting*MothAction+Rest),false);" in tm
    repick = req(re.search(r"else if\(!Customer && !Fits && \(Key\([^;]*?%(\d+)\)\)", tm), "re-pick").group(1)
    work = re.search(r"\{\{\d,\d,\d\},\{(\d),(\d),(\d)\}", tm)
    midday_has_greet = work and "3" in work.groups()
    test = "SetPosition(2.99f,false);OrsoSegment=0." in run and "SetPosition(3.01f,false)" in run \
        and "!=MothGreeting){Fail(TEXT(\"moth greeting\"))" in run
    # Replay the forced cut: segment 0 -> 1 at 3.01 s with a customer present.
    at_, seg_prev, greet, act = 3.01, 0.0, 3, 3.0
    seg = at_ // act
    landed = greet * act + (at_ - seg * act) if seg != seg_prev else at_
    p_skip = (int(repick) - 1) / int(repick)
    doc_two_in_three = "skipped two times in three" in doc
    ok = forced and test and midday_has_greet and 9.0 <= landed < 12.0
    measured = (f"forced cut lands at {landed:.2f} s; re-pick probability away from a customer {int(repick) - 1}/{repick}; "
                f"midday set contains greeting {bool(midday_has_greet)}; test asserts landing {test}")
    return Result("CH-10", "characters", PROVED if ok else DISPROVED, measured, "forced cut in [9,12) s in every phase",
                  [at(MOTH, m, "if(Customer && Segment!=MothGreeting)"), at(RUN, run, "SetPosition(2.99f")],
                  ("Spindle.md says 'skipped two times in three'; code gives "
                   f"{p_skip:.2f}." if doc_two_in_three else ""))


def ch11(r):
    m = r.text(MOTH)
    day = num(r"MarketDay=([\d.]+);", m, "MarketDay")
    start_third = "MarketStart=FPlatformTime::Seconds()-MarketDay/3.;" in m
    clock = "Day<1./3.?MarketMorning:Day<2./3.?MarketMidday:MarketEvening" in m
    logs = "UE_LOG(LogTemp,Display,TEXT(\"MOTH market %s\"),MarketName(Phase));" in m
    req(start_third and clock, "MarketClock shape")

    def phase(t):
        x = ((t + day / 3) % day) / day
        return "Morning" if x < 1 / 3 else "Midday" if x < 2 / 3 else "Evening"
    seq = [phase(t) for t in (0, 239.9, 240, 479.9, 480)]
    code_ok = seq == ["Midday", "Midday", "Evening", "Evening", "Morning"] and logs
    # A run log, not a quote: a .log or .txt holding the logged turn line for all three phases. Round 5: files under the
    # run folders count only through a bound manifest, and there only as a whole unswitched run: no -MarketPhase on its
    # command line and the turns logged Midday, Evening, Morning in that order (the clock starts at midday).
    # Refuter round 5: unbound files outside the run folders no longer count (a quoted line in any .txt under Docs/ did).
    bound, why = game_outputs(r)
    evidence = [rel for _, rel, txt, _ in bound if unswitched_day(txt, day)]
    measured = f"phase at t=0/239.9/240/479.9/480 s: {seq}; 'MOTH market' logged at turns {logs}; unswitched-run logs in repo {len(evidence)}"
    if not code_ok:
        v, miss = DISPROVED, []
    else:
        v, miss = (TESTED_ONLY, []) if evidence else (UNKNOWN, ["log of an unswitched run >= 480 s"])
    if miss:
        miss = ["log of an unswitched run >= 480 s, in a run folder bound by its run.json to this source"
                + (f" (run folders not bound: {unbound_note(why)})" if why else "")]
    res = Result("CH-11", "characters", v, measured, "all three phases in one continuous run, 'MOTH market' at each turn",
                 [at(MOTH, m, "MarketStart="), at(MOTH, m, "int MarketClock()")],
                 "Code clauses hold. Clock is wall time (FPlatformTime): pauses and menus advance it.", missing=miss)
    return res


def unswitched_day(txt, day=720.):
    """A whole run log of a market day: launched without -MarketPhase, turns logged Midday -> Evening -> Morning, each
    turn engine-stamped and at least a third of MarketDay (less 1 s) after the one before (refuter round 5: >= 480 s)."""
    if re.search(r"-MarketPhase\b", txt) or not re.search(r"(?:Command Line:|commandline=)", txt):
        return False
    turns = [(log_stamps(a)[0] if log_stamps(a) else None, b) for a, b in re.findall(
        r"^((?:\[[^\]\n]*\])*)[ \t]*LogTemp:[ \t]*Display:[ \t]*MOTH market (Morning|Midday|Evening)[ \t]*\r?$", txt, re.M)]
    return any([b for _, b in turns[i:i + 3]] == ["Midday", "Evening", "Morning"] and None not in [t for t, _ in turns[i:i + 3]]
               and all(turns[i + j + 1][0] - turns[i + j][0] >= day / 3 - 1 for j in (0, 1)) for i in range(len(turns)))


def porter_schedule(cart_x, far_x, carry_add, carry_mul, beat, speed, step=1 / 120, horizon=None, absolute=False):
    """Stage end times and the stages TendPorter's while loop reaches. absolute=True models
    Carry=FMath::Abs(CartX+a)/v*m; the signed form keeps its sign (negative for CartX < -a)."""
    haul = (cart_x - far_x) / speed
    carry = (abs(cart_x + carry_add) if absolute else (cart_x + carry_add)) / speed * carry_mul
    st = [haul, haul + 1.5, haul + 1.5 + carry, haul + 1.5 + carry + beat,
          haul + 1.5 + carry + beat + carry, haul + 1.5 + carry + beat + carry + haul]
    seen, t = [], 0.0
    horizon = max(st) + 1.0 if horizon is None else horizon  # sample past the last stage end, however slow the pace
    while t < horizon:
        s = 0
        while s < 6 and t >= st[s]:
            s += 1
        if not seen or seen[-1][0] != s:
            seen.append((s, round(t, 2)))
        t += step
    beat_len = next((b[1] for a, b in zip(seen, seen[1:]) if a[0] == 3), None)
    beat_start = next((a[1] for a in seen if a[0] == 3), None)
    return carry, st, seen, (None if beat_len is None else round(beat_len - beat_start, 2))


EXCHANGE = SRC + "Exchange.inl"
# Round 5: TendPorter's Beat is ExchangeBeat() (Exchange.inl), CheckExchange()?ExchangeHold:4.5. CheckExchange latches
# its answer (whether both voice takes are on disk) the first time it is asked, so Beat is one constant per process, but
# which one the repository cannot say: the model runs the schedule at both. Both functions are pinned as read on e22c58a.
EXCHANGE_PINS = {r"bool CheckExchange\(\)": "6e059e8b1a9e00c2", r"double ExchangeBeat\(\)": "ee9a1143771dc089"}
EXCHANGE_WRITES = ["ExchangeChecked=false", "ExchangeChecked=true", "ExchangeReady=false", "ExchangeReady=true"]


def exchange_beats(ex, srcs=()):
    """The values Beat=ExchangeBeat() can take, read from Exchange.inl (comments blanked): (held, fallback)."""
    code = blank(ex)
    req(not _DIRECTIVE.search(ex), "Exchange.inl holds no preprocessor directive")
    for h, fp in EXCHANGE_PINS.items():
        req(_fp(body(code, h)) == fp, f"{h.split(chr(92))[0].split()[-1]} as read on e22c58a (changed: re-read it)")
    m = req(re.fullmatch(r"returnCheckExchange\(\)\?(\w+):([\d.]+);", re.sub(r"\s+", "", body(code, r"double ExchangeBeat\(\)"))),
            "ExchangeBeat: CheckExchange()?<constant>:<number>")
    req(len(re.findall(r"\b%s\s*=" % m.group(1), code)) == 1, f"{m.group(1)} defined once")
    hold = cexpr(req(re.search(r"\bstatic constexpr double [^;]*\b%s=([\d.]+)[,;]" % m.group(1), code), m.group(1)).group(1), {})
    # The latch: ExchangeChecked and ExchangeReady are written only as read on e22c58a, anywhere in the source: their
    # declaration (ExchangeReady, the first name on its line, is not listed) and the pinned CheckExchange.
    writes = porter_state_writes(srcs, r"ExchangeChecked|ExchangeReady")
    req(writes == EXCHANGE_WRITES, f"ExchangeChecked/ExchangeReady written only in CheckExchange ({sorted(set(writes) ^ set(EXCHANGE_WRITES))[:2]})")
    return (hold, float(m.group(2)))


def porter_model(po, ex=None, srcs=()):
    """Read TendPorter/SeatPorter (comments and #if 0 blanked) into a small model: constants, the Carry
    form, the Stages[] expressions, each stage branch's X and Y expressions, the spawn point and the walk check.
    ex: Exchange.inl's text, needed when Beat is ExchangeBeat() (round 5); srcs: every source text, for its latch."""
    code = blank(po)
    tp = body(code, r"void TendPorter\(\)")
    sp = body(code, r"void SeatPorter\(\)")
    env = {}
    for part in split_top(req(re.search(r"static constexpr double ([^;]+);", code), "porter constants").group(1)):
        name, val = req(re.fullmatch(r"\s*(\w+)\s*=\s*(.+?)\s*", part, re.S), "porter constant").groups()
        env[name] = cexpr(val, {})
    req(all(k in env for k in ("CartX", "FarX", "WalkY")), "CartX/FarX/WalkY")
    # Each schedule name is defined exactly once in TendPorter, at its top level, and no constant or the pace is
    # redeclared there: otherwise the model could read a definition (say, an Abs Carry in a lambda) that is not the one used.
    for name in ("Carry", "Haul", "Beat", "Stages"):
        defs = [m for m in re.finditer(r"\b%s\s*(?:\[\s*\])?\s*=(?!=)" % name, tp)]
        req(len(defs) == 1 and depth_at(tp, defs[0].start()) == 0, f"one top-level definition of {name} in TendPorter")
    fixed = "|".join(list(env) + ["PorterSpeed"])
    req(not re.search(r"(?<![\w.>])(?:%s)\s*(?:[-+*/]?=(?!=))" % fixed, tp)
        and not re.search(r"\b(?:double|float|auto|int)\s*[&*]?\s*(?:%s)\b" % fixed, tp),
        "no porter constant or PorterSpeed redeclared or assigned in TendPorter")
    cm = req(re.search(r"\bconst double Carry=(FMath::Abs)?\(CartX\+([\d.]+)\)/PorterSpeed\*([\d.]+);", tp), "Carry formula")
    haul = req(re.search(r"\bconst double Haul=([^;]+);", tp), "Haul").group(1)
    if re.search(r"\bconst double Beat=ExchangeBeat\(\);", tp):
        req(ex is not None, "Exchange.inl for Beat=ExchangeBeat()")
        beats = exchange_beats(ex, srcs)
    else:
        beats = (num(r"\bconst double Beat=([\d.]+);", tp, "Beat"),)
    beat = beats[0]
    stages = split_top(req(re.search(r"\bconst double Stages\[\]=\{([^}]*)\};", tp), "Stages[]").group(1))
    req(len(stages) == 6 and "while(Stage<6 && T>=Stages[Stage])++Stage;" in tp, "stage selection")
    x0, y0 = req(re.search(r"\bdouble X=([^,;]+),Y=([^,;]+),", tp), "default position").groups()
    pos, end = {}, 0
    for m in re.finditer(r"(?:\belse\s+)?\bif\(Stage==(\d)\)\{", tp):
        text, end = brace_body(tp, m.end() - 1)
        x, y = x0, y0
        for st in split_top(text, ";"):
            st = st.strip()
            req(not re.search(r"\b[XY]\s*(\+=|-=|\*=|/=|\+\+|--)|(\+\+|--)\s*[XY]\b", st), f"stage {m.group(1)} updates X/Y in place")
            a = re.fullmatch(r"([XY])=(?!=)(.+)", st, re.S)
            if a:
                x, y = (a.group(2), y) if a.group(1) == "X" else (x, a.group(2))
            else:
                req(not re.search(r"(?<![\w.>])[XY]\s*=(?!=)", st), f"stage {m.group(1)} assigns X/Y inside {st[:40]!r}")
        pos[int(m.group(1))] = (x, y)
    req(sorted(pos) == [0, 1, 2, 3, 4, 5], "stage branches 0..5")
    lm = req(re.match(r"\s*else\s*\{([^{}]*)\}", tp[end:]), "stage 6 branch")
    last = lm.group(1)
    req("SetVisibility(false" in last, "stage 6 hides the porter")
    # Outside the stage branches X and Y are only declared and then drawn once: no later write (a teleport after
    # the chain), no write from a lambda, no alias, and the one transform uses PorterPlace(X,Y,..) unchanged.
    first = re.search(r"(?:\belse\s+)?\bif\(Stage==0\)\{", tp).start()
    outside = tp[:first] + " " * (end + lm.end() - first) + tp[end + lm.end():]
    decl = req(re.search(r"\bdouble X=[^,;]+,Y=[^,;]+,", outside), "default position")
    rest = outside[:decl.start()] + " " * len(decl.group(0)) + outside[decl.end():]
    req(not re.search(r"(?<![\w.>])[XY]\s*(?:\+=|-=|\*=|/=|\+\+|--|=(?!=))|(?:\+\+|--)\s*[XY]\b|&\s*[XY]\b", rest),
        "X/Y written only in the stage branches")
    req(len(re.findall(r"\bPorter->SetRelativeTransform\(", tp)) == 1 and "Porter->SetRelativeTransform(PorterPlace(X,Y," in tp,
        "one porter transform, PorterPlace(X,Y,..)")
    spawn = req(re.search(r"C->SetRelativeTransform\(PorterPlace\(([^,]+),([^,]+),", sp), "spawn point").groups()
    checks = re.findall(r"for\(double X=([^;]+);X<=([^;]+);X\+=([\d.]+)\)Check\(X,([^)]+)\);", sp)
    # The walk check itself: Samples and Clear count only in this lambda, Clear only when Allowed() passes, and the
    # path line logs both. Anything else could log 'clear == samples' without testing anything.
    flat = re.sub(r"\s+", "", sp)
    req("autoCheck=[&](doubleX,doubleY){++Samples;if(Allowed(Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y,false))++Clear;" in flat
        and flat.count("Samples") == 3 and flat.count("Clear") == 3 and "intSamples=0,Clear=0;" in flat
        and "samplesclear%d\"),*PorterName,PorterSpeed,Samples,Clear);" in flat, "walk check counts Allowed() results")
    return {"env": env, "absolute": bool(cm.group(1)), "add": float(cm.group(2)), "mul": float(cm.group(3)),
            "haul": haul, "beat": beat, "beats": beats, "stages": stages, "pos": pos, "spawn": spawn, "checks": checks}


def source_texts(r):
    return [r.text(rel) for rel in r.glob(SRC + "*") if rel.endswith((".inl", ".cpp", ".h"))]


# Round 5 (second refuter). CH-12 and FP-10 read the porter's model without the guards SY-09 had: a '#define
# ExchangeBeat() .5' round SpindleRun.inl's include of Porter.inl made TendPorter's beat 0.5 s while the gate modelled 11
# or 4.5. Every model read now passes the preprocessor guard (no directive in the modelled files, each included once
# outside any #if, Exchange.inl too) and no macro anywhere under Source/ is named like an identifier of Porter.inl or
# Exchange.inl.
def porter_source_guard(r):
    preproc_guard(r)
    names = set(re.findall(r"\b[A-Za-z_]\w*\b", blank(r.text(PORTER))))
    if (r.root / EXCHANGE).exists():
        ex = uncomment(r.text(EXCHANGE))
        d = [m.group(0).strip() for m in _DIRECTIVE.finditer(ex)]
        req(not d, f"{EXCHANGE} holds no preprocessor directive ({d[:2]})")
        files = {rel: uncomment(r.text(rel)) for rel in cpp_files(r)}
        inc = [(rel, m.start()) for rel, t in files.items()
               for m in re.finditer(r'^[ \t]*#[ \t]*include[ \t]*[<"](?:[^">\n]*/)?Exchange\.inl[">]', t, re.M)]
        req(len(inc) == 1 and cond_depth(files[inc[0][0]], inc[0][1]) == 0, f"Exchange.inl included once, outside any #if ({len(inc)})")
        names |= set(re.findall(r"\b[A-Za-z_]\w*\b", blank(r.text(EXCHANGE))))
    macros = sorted(macro_names(r) & names)
    req(not macros, f"no macro named like an identifier of the porter's or the exchange's code ({macros[:3]})")


# The porter's code as read by hand on e22c58a, pinned whole (comments blanked, whitespace removed). The walk check's
# own 'for(double X=..;X<=..;X+=..)Check(X,..);' loops are left out of the Porter.inl print, so a walk check that samples
# more positions (the PC's CH-12 task) keeps the pin; walk_check_gap() reads those loops. Before, CH-12 and FP-10 pinned
# nothing and SY-09 pinned 19 functions of Porter.inl while the helpers they call were free: mirroring PorterLocal hid
# the player from every sweep and the overlap counter, and a condition added round Porter->SetVisibility in
# Exchange.inl left her invisible after her line, with no verdict or measured text changing.
# The 'static constexpr double' constant lists are left out too: the CH-12 and SY-09 models read them as numbers.
_CONSTS = re.compile(r"staticconstexprdouble[^;{}]*;")
_WALK_LOOP = re.compile(r"for\(doubleX=[^;]+;X<=[^;]+;X\+=[\d.]+\)Check\(X,[^()]+\);")
PORTER_FILE_PINS_R5 = {"Porter.inl (walk-check loops and constants aside)": "7475b8b14649c8bf", "Exchange.inl": "6750212f087700b9",
                       "TendMoth": "6a3a1512926011b2", "MothPitch": "6fcec681541bc60b"}
PORTER_HELPERS_R5 = ("staticdoubleDot(VA,VB){returnA.X*B.X+A.Y*B.Y;}", "staticVLeft(VD){returnV(-D.Y,D.X);}")


def porter_pins_r5(r):
    """The pieces of porter code that differ from the e22c58a read (empty when all match)."""
    got = {}
    try:
        got["Porter.inl (walk-check loops and constants aside)"] = _fp(_CONSTS.sub("", _WALK_LOOP.sub("", re.sub(r"\s+", "", blank(r.text(PORTER))))))
        got["Exchange.inl"] = _fp(blank(r.text(EXCHANGE))) if (r.root / EXCHANGE).exists() else None
        m = blank(r.text(MOTH))
        got["TendMoth"] = _fp(body(m, r"void TendMoth\(\)"))
        got["MothPitch"] = _fp(body(m, r"const FSpindle\* MothPitch\(\)const"))
    except Unparsed:
        pass
    off = [k for k, v in PORTER_FILE_PINS_R5.items() if got.get(k) != v]
    defs = [re.sub(r"\s+", "", m.group(0)) for rel in cpp_files(r)
            for m in re.finditer(r"(?:\b(?:static|inline|constexpr|FORCEINLINE)\s+)*\b(?:double|V|FVector2D|auto)\s+(?:Dot|Left)\s*\([^)]*\)\s*\{[^{}]*\}", blank(r.text(rel)))]
    if sorted(defs) != sorted(PORTER_HELPERS_R5):
        off.append("Dot/Left (Borough.cpp)")
    return off


# Gate round 6: the porter's code as read on the round-10 tip (fix10/porter c0dfd83 merged into gate/r6), pinned whole
# like the round-5 read: Porter.inl (its walk-check loops and its plain 'static constexpr double' lists aside, which the
# models read as numbers; the constants no model reads are pinned by value, porter_unread_consts_r6), Exchange.inl, PorterBlock.inl (the scripted block test whose log SY-09 reads), TendMoth,
# MothPitch and Dot/Left. Every statement outside those three files that names the porter's state or calls is pinned
# too (the bench's porter hold, the market audio's cart loop, the residents' PorterAside, the stall's RetirePorter and
# TendPorter calls): before, an edit outside Porter.inl could move or hide her without changing any pin.
PORTER_FILE_PINS_R6 = {"Porter.inl (walk-check loops and constants aside)": "71b4a7e11639dcf1", "Exchange.inl": "6750212f087700b9",
                       "PorterBlock.inl": "dc413d6de6aba3d8", "TendMoth": "6a3a1512926011b2", "MothPitch": "6fcec681541bc60b",
                       "porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl": "928872993d46c751",
                       "Porter.inl constants no model reads": "a47ccb21370c1a7e"}
PORTER_BLOCK = SRC + "PorterBlock.inl"
_PORTER_NAMES_R6 = re.compile(r"\b(?:Porter\w*|Cart(?:At|Yaw|Way|Room|Shown|Box|Gap|Clear|FreesPlayer|LeavesWay|X|Y|Side|Handles|Tail|Cell|Margin|Wide)?|"
                              r"IceCarried|IceLanded|RoundOffset|GiveWay\w*|StepNears|StepAside|PutCart|ParkCart|TendPorter|SeatPorter|"
                              r"RetirePorter|DrawCart|DrawIce|HeldBy\w*|FPorter\w*)\b")


def porter_outside_r6(r, names=None):
    """Each statement outside Porter.inl, Exchange.inl and PorterBlock.inl (comments and string contents blanked,
    whitespace removed) that names the porter's state, her calls or the block test's, prefixed with its file and the
    headers of every block it sits in (the function, each 'if', loop or 'else' round it). Refuter round 6: each
    occurrence is kept, duplicates too, and the enclosing headers with it. Before, the list was a set of bare
    statements, so a second 'RetirePorter();' in a file that already had one, or an existing statement moved under a
    new 'if(...){...}', changed no pin."""
    out = []
    for rel in cpp_files(r):
        if rel in (PORTER, EXCHANGE, PORTER_BLOCK):
            continue
        t = re.sub(r"\s+", "", blank(r.text(rel), strings=True))
        hits = [m for m in (names or _PORTER_NAMES_R6).finditer(t)]
        if not hits:
            continue
        cut = lambda i: max(t.rfind(";", 0, i), t.rfind("{", 0, i), t.rfind("}", 0, i)) + 1  # noqa: E731
        stack, opens, j = [], {}, 0
        for m in hits:
            while j < m.start():
                if t[j] == "{":
                    stack.append(j)
                elif t[j] == "}" and stack:
                    stack.pop()
                j += 1
            opens[m.start()] = list(stack)
        for m in hits:
            a = cut(m.start())
            z = t.find(";", m.end())
            heads = [t[cut(b):b] for b in opens[m.start()]]
            out.append(rel.rsplit("/", 1)[-1] + ":" + "".join(h + "{>" for h in heads) + t[a:(len(t) if z < 0 else z + 1)])
    return sorted(out)


# Refuter round 6: the 'static constexpr double' lists are cut from the Porter.inl pin because the models read them as
# numbers, but rounds 7 to 10 added constants no model reads (the way round's pace, ease, retry and widths' timers,
# the residents' give-way, CartLeavesWay's cells, the seat-past delay). A change to PorterRoundPace (how fast she
# steps out sideways) or PorterRoundEase (how fast she eases back) changed no pin. Those are pinned here by value.
PORTER_READ_CONSTS_R6 = ("CartX", "CartY", "WalkY", "FarX", "CartSide", "CartHandles", "CartTail", "IceSide", "IceNear", "IceFar",
                         "PorterPad", "PorterClear")


def porter_unread_consts_r6(text):
    """Porter.inl's 'static constexpr double' declarations (comments blanked, whitespace removed) that no round-6 model
    reads, as 'name=value' strings, sorted, duplicates kept."""
    out = []
    for decl in _CONSTS.findall(re.sub(r"\s+", "", blank(text))):
        for part in split_top(decl[len("staticconstexprdouble"):-1]):
            if part.split("=", 1)[0] not in PORTER_READ_CONSTS_R6:
                out.append(part)
    return sorted(out)


def porter_pins_r6(r, pins=None, names=None):
    """The pieces of porter code that differ from the round-10 read (empty when all match). pins: another read's prints
    in the same pieces (the round-11 read, porter_pins_r7; the round-14 read, porter_pins_r8, with names, the names an
    outside statement is pinned by)."""
    pins = PORTER_FILE_PINS_R6 if pins is None else pins
    got = {}
    try:
        got["Porter.inl (walk-check loops and constants aside)"] = _fp(_CONSTS.sub("", _WALK_LOOP.sub("", re.sub(r"\s+", "", blank(r.text(PORTER))))))
        got["Exchange.inl"] = _fp(blank(r.text(EXCHANGE))) if (r.root / EXCHANGE).exists() else None
        got["PorterBlock.inl"] = _fp(blank(r.text(PORTER_BLOCK))) if (r.root / PORTER_BLOCK).exists() else None
        m = blank(r.text(MOTH))
        got["TendMoth"] = _fp(body(m, r"void TendMoth\(\)"))
        got["MothPitch"] = _fp(body(m, r"const FSpindle\* MothPitch\(\)const"))
        got["porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl"] = _fp("\n".join(porter_outside_r6(r, names)))
        got["Porter.inl constants no model reads"] = _fp("\n".join(porter_unread_consts_r6(r.text(PORTER))))
    except Unparsed:
        pass
    off = [k for k, v in pins.items() if got.get(k) != v]
    defs = [re.sub(r"\s+", "", m.group(0)) for rel in cpp_files(r)
            for m in re.finditer(r"(?:\b(?:static|inline|constexpr|FORCEINLINE)\s+)*\b(?:double|V|FVector2D|auto)\s+(?:Dot|Left)\s*\([^)]*\)\s*\{[^{}]*\}", blank(r.text(rel)))]
    if sorted(defs) != sorted(PORTER_HELPERS_R5):
        off.append("Dot/Left (Borough.cpp)")
    return off


# Gate round 7: the porter's code as read on the round-11 tip (842c506: eb8d4d5's way round with PorterRoundSlack, its
# corner steps and PorterRoundTail, PorterLeave with end/off/short/gaveup, PorterStillHeld with PorterHoldMost 15 s and
# PorterRestAfter 8 s; ef8ab37's clip hold; 288dab7's braced bench log), in the same pieces as the round-10 read. The
# game inputs of 842c506 and of the gate/r7 tip (4454043) are the same files. The round-11 constants no model reads
# (PorterHoldMost, PorterRestAfter, PorterRoundSlack, PorterRoundTail, PorterLeaveShort among them) are pinned by value
# like the round-10 ones, so a change to the hold bound or the slack is UNKNOWN until the gate is re-read.
PORTER_LEAVE_R7 = r"void PorterLeave\(double Now,const TCHAR\* How\)"
PORTER_FILE_PINS_R7 = {"Porter.inl (walk-check loops and constants aside)": "6df7740f48a6ecbc", "Exchange.inl": "6750212f087700b9",
                       "PorterBlock.inl": "64d3c00ce8dd4f1f", "TendMoth": "6a3a1512926011b2", "MothPitch": "6fcec681541bc60b",
                       "porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl": "a23b12541da15ed8",
                       "Porter.inl constants no model reads": "2ad2dfa684aa1ebf"}


def porter_pins_r7(r):
    """The pieces of porter code that differ from the round-11 read (empty when all match)."""
    return porter_pins_r6(r, PORTER_FILE_PINS_R7)


def porter_read_r7(r):
    """Whether the porter code has the round-11 shape (PorterLeave defined), so the round-11 read is the one it must match."""
    return bool(re.search(PORTER_LEAVE_R7, blank(r.text(PORTER))))


# Gate round 8: the porter's code as read on the round-14 tip (a9dbfca: a8ce6a9's PorterGround, which draws her and the
# cart at the ground's height under them and hides the carried ice while she pulls; 4352295's rolling cart, which ParkCart
# moves to its place over RollLength seconds, a step only where the cart stays CartRollClear from the player and every
# resident, and makes solid only once it stands there). The pieces are round 7's. The names an outside statement is
# pinned by add the roll's state (CartRolling, RollFrom, RollYawFrom, RollDone, RollLength, RollLast) and CartRollClear,
# which the round-6 names did not match: before, a 'CartRolling=false;' in Benchmark.inl would have changed no pin.
# CartRollClear is pinned by value with the other constants no model reads, and SY-09's roll read also reads it.
PORTER_GROUND_R8 = r"FTransform PorterGround\(double X,double Y,double Yaw\)const"
PORTER_FILE_PINS_R8 = {"Porter.inl (walk-check loops and constants aside)": "a0123c6a6a4fec27", "Exchange.inl": "6750212f087700b9",
                       "PorterBlock.inl": "64d3c00ce8dd4f1f", "TendMoth": "6a3a1512926011b2", "MothPitch": "6fcec681541bc60b",
                       "porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl": "a23b12541da15ed8",
                       "Porter.inl constants no model reads": "6e024bc57935642a"}
ROLL_STATE_R8 = r"CartRolling|RollFrom|RollYawFrom|RollDone|RollLength|RollLast"
_PORTER_NAMES_R8 = re.compile(_PORTER_NAMES_R6.pattern[:-3] + r"|CartRolling|CartRollClear|RollFrom|RollYawFrom|RollDone|RollLength|RollLast)\b")


def porter_pins_r8(r):
    """The pieces of porter code that differ from the round-14 read (empty when all match)."""
    return porter_pins_r6(r, PORTER_FILE_PINS_R8, _PORTER_NAMES_R8)


def porter_read_r8(code):
    """Whether blanked porter code has the round-14 shape (PorterGround defined), so the round-14 read is the one it must match."""
    return bool(re.search(PORTER_GROUND_R8, code))


# Gate round 10: the porter's code as read on b56a353 (the round-14 tip with the rolling cart solid where it is drawn,
# RollSolid/RollSolidOn/DropRollSolid/CartBoxAt/CartLeavesWayAt, and the ways round the cart read again when the solids
# near its place change, CartSign/CartNearSign/TendCartWay). Only Porter.inl's print moved; the names an outside
# statement is pinned by add the new state and calls (none is named outside Porter.inl today, so that print is round
# 8's). Round 8's read is kept and still judges a tree of its shape (PorterGround without TendCartWay).
PORTER_WAY_R10 = r"void TendCartWay\(const FSpindle& Stall\)"
PORTER_FILE_PINS_R10 = {**PORTER_FILE_PINS_R8, "Porter.inl (walk-check loops and constants aside)": "f15c65bbe957a744"}
_PORTER_NAMES_R10 = re.compile(_PORTER_NAMES_R8.pattern[:-3] + r"|RollSolidOn|RollSolid|CartSign|CartNearSign|TendCartWay|DropRollSolid|"
                               r"CartLeavesWayAt|CartBoxAt|IsRollSolid|SameSolid)\b")


def porter_pins_r10(r):
    """The pieces of porter code that differ from the b56a353 read (empty when all match)."""
    return porter_pins_r6(r, PORTER_FILE_PINS_R10, _PORTER_NAMES_R10)


def porter_read_r10(code):
    """Whether blanked porter code has b56a353's shape (TendCartWay defined), so the solid-roll read is the one it must match."""
    return bool(re.search(PORTER_WAY_R10, code))


# Gate round 11: the porter's code as read after cdaf43d, e19a818 and 0c2b142 (merged at e54e1a3; the fix line at 6a26a0b):
# CartLeavesWayAt's parameter renamed FillRoom (no FRun::Room hidden); its Near and CartNearSign leave out a copy of the
# box tested (SameSolid) and cut blocks 156 m from it, as Allowed() does; CartSignRead says the signature has been read;
# TendCartWay re-reads a held roll's RollSolid; CartRollClear 0.32 m; a held roll step drops its solid. The pieces are
# round 10's; Porter.inl's print and the constants print moved; the names an outside statement is pinned by add
# CartSignRead (no file outside Porter.inl names it, so that print is round 8's). Round 10's read is kept and still
# judges a tree of b56a353's shape (TendCartWay without CartSignRead).
PORTER_SIGN_READ_R11 = r"\bbool\s+CartSignRead\s*=\s*false\s*;"
PORTER_FILE_PINS_R11 = {**PORTER_FILE_PINS_R10, "Porter.inl (walk-check loops and constants aside)": "faac8f078470c9fb",
                        "Porter.inl constants no model reads": "8938cbd871d7080d"}
_PORTER_NAMES_R11 = re.compile(_PORTER_NAMES_R10.pattern[:-3] + r"|CartSignRead)\b")


def porter_pins_r11(r):
    """The pieces of porter code that differ from the 0c2b142 read (empty when all match)."""
    return porter_pins_r6(r, PORTER_FILE_PINS_R11, _PORTER_NAMES_R11)


def porter_read_r11(code):
    """Whether blanked porter code has 0c2b142's shape (TendCartWay and a CartSignRead flag), so the held-roll read is the
    one it must match."""
    return porter_read_r10(code) and bool(re.search(PORTER_SIGN_READ_R11, code))


# Gate round 12 (d14bf47): ParkCart's first return is split, so a roll held before it may move at all (CartClear, someone
# too near the parked place, or CartWay, no way round it there) drops the roll's solid as a held step does since 0c2b142.
# Nothing else in Porter.inl changed; every other print is round 11's. The 0c2b142 read still judges a tree of its shape.
PORTER_HELD_START_R12 = r"if\s*\(\s*!\s*CartClear\s*\(\s*\*\s*Stall\s*\)\s*\|\|\s*!\s*CartWay\s*\)\s*\{\s*DropRollSolid\s*\(\s*\)\s*;\s*return\s*;\s*\}"
PORTER_FILE_PINS_R12 = {**PORTER_FILE_PINS_R11, "Porter.inl (walk-check loops and constants aside)": "2bd2545f1139e41e"}


def porter_pins_r12(r):
    """The pieces of porter code that differ from the d14bf47 read (empty when all match)."""
    return porter_pins_r6(r, PORTER_FILE_PINS_R12, _PORTER_NAMES_R11)


def porter_read_r12(code):
    """Whether blanked porter code has d14bf47's shape (0c2b142's, with a roll held before it moves dropping its solid)."""
    return porter_read_r11(code) and bool(re.search(PORTER_HELD_START_R12, code))


# Gate round 13 (3eab9cc, Finish5): her and the cart's height is the paving's, not the grade's. PorterGround sets
# PorterPlace's height from PorterFloor, the grade plus 0.14 m inside a block's kerbs (OnWalk), as the player's floor is
# (RiggerFloorZ); X, Y and Yaw still pass unchanged, so every pitch-local pose the models read is the one drawn. The
# same commit splays DrawCart's shafts to 0.41 m at the handles; cart_footprint (DrawCart's pieces) still lies inside
# CartGap's footprint (0.44 m with the shafts' radius). Nothing else in Porter.inl changed.
PORTER_FLOOR_R13 = r"double PorterFloor\(const V& Q\)const"
FLOOR_R13 = "returnHeight(Q)+(OnWalk(Q)?.14:0.);"
GROUND_R13 = "constVQ=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;returnPorterPlace(X,Y,Yaw,PorterFloor(Q)-Height(PorterCentre));"
PORTER_FILE_PINS_R13 = {**PORTER_FILE_PINS_R12, "Porter.inl (walk-check loops and constants aside)": "e132ebfe2e713047"}


def porter_pins_r13(r):
    """The pieces of porter code that differ from the 3eab9cc read (empty when all match)."""
    return porter_pins_r6(r, PORTER_FILE_PINS_R13, _PORTER_NAMES_R11)


def porter_read_r13(code):
    """Whether blanked porter code has 3eab9cc's shape (d14bf47's, with PorterFloor giving the paving's height)."""
    return porter_read_r12(code) and bool(re.search(PORTER_FLOOR_R13, code))


def porter_read_name(code):
    """The read a blanked Porter.inl's shape calls for, as the notes name it."""
    if re.search(PORTER_LEAVE_R7, code):
        if porter_read_r8(code):
            if porter_read_r11(code):
                if porter_read_r13(code):
                    return "the paving-floor tip (3eab9cc)"
                return "the held-start tip (d14bf47)" if porter_read_r12(code) else "the round-14 held-roll tip (0c2b142)"
            return "the round-14 solid-cart tip (b56a353)" if porter_read_r10(code) else "the round-14 tip"
        return "the round-11 tip"
    return "the round-10 tip" if re.search(PORTER_TIMES_R6, code) else "e22c58a"


def porter_pins(r):
    """The porter code's differences from the read its shape calls for: 0c2b142's read when CartSignRead is declared too,
    b56a353's read when TendCartWay() and PorterGround() are defined, the round-14 read when PorterGround() is,
    the round-11 read when PorterLeave() is, the round-10 read when PorterStages() is, else the e22c58a read. Empty when
    the code is exactly a pinned read."""
    try:
        code = blank(r.text(PORTER))
        r7 = bool(re.search(PORTER_LEAVE_R7, code))
        r6 = bool(re.search(PORTER_TIMES_R6, code))
    except Unparsed:
        return ["Porter.inl (unreadable)"]
    if r7 and porter_read_r8(code):
        if porter_read_r11(code):
            if porter_read_r13(code):
                return porter_pins_r13(r)
            return porter_pins_r12(r) if porter_read_r12(code) else porter_pins_r11(r)
        return porter_pins_r10(r) if porter_read_r10(code) else porter_pins_r8(r)
    return porter_pins_r7(r) if r7 else porter_pins_r6(r) if r6 else porter_pins_r5(r)


# Gate round 6. Rounds 7 to 10 moved the porter's schedule out of TendPorter: PorterStages() builds the stage table and
# PorterScheduled(T,Times) gives her pose at schedule time T; TendPorter adds the offset of a way round (RoundOffset) and
# takes one stage a tick. The round-6 read is of that shape, on the merged tip of round 10 (gate/r6 at c0dfd83's porter).
PORTER_TIMES_R6 = r"FPorterTimes PorterStages\(\)"
PORTER_SCHEDULED_R6 = r"FPorterPose PorterScheduled\(double T,const FPorterTimes& Times\)const"
STAGES_R6 = ("constdoubleHaul=(CartX-FarX)/PorterSpeed;constdoubleCarry=FMath::Abs(CartX+1.35)/PorterSpeed*1.2;"
             "constdoubleBeat=ExchangeBeat();constdoubleTable[]={Haul,Haul+1.5,Haul+1.5+Carry,Haul+1.5+Carry+Beat,"
             "Haul+1.5+Carry+Beat+Carry,Haul+1.5+Carry+Beat+Carry+Haul};FPorterTimesTimes;for(intI=0;I<6;++I)Times.End[I]=Table[I];"
             "returnTimes;")
# TendPorter's own use of the schedule, as read on the round-10 tip: the table, the stage reached at T, one stage a tick
# (the time skipped is added to PorterHeld when she moves), the pose with the way round's offset, and the one transform.
TEND_SCHEDULE_R6 = (
    "constFPorterTimesTimes=PorterStages();constdouble*Stages=Times.End;",
    "doubleT=Now-PorterStart-PorterHeld-(Stepping?Lapse:0.);intStage=0;while(Stage<6&&T>=Stages[Stage])++Stage;",
    "doubleSkipped=0.;if(Stage>PorterStage+1){Skipped=T-Stages[PorterStage];T=Stages[PorterStage];Stage=PorterStage+1;}",
    "FPorterPosePose=PorterScheduled(T,Times);constVOff=RoundOffset(RoundNow,T);Pose.X+=Off.X;Pose.Y+=Off.Y;"
    "constdoubleX=Pose.X,Y=Pose.Y,Yaw=Pose.Yaw;",
    "Porter->SetRelativeTransform(PorterPlace(X,Y,Yaw-90.));PorterAt=Next;PorterPose=Pose;",
    "if(Skipped>0.){PorterHeld+=Skipped;",
)
ROUND_OFFSET_R6 = ("if(!Round.On)returnV::ZeroVector;if(Round.Stepped<1.)returnRound.From+(Round.To-Round.From)*Round.Stepped;"
                   "if(When<=Round.Back)returnRound.To;returnRound.To*FMath::Max(0.,1.-(When-Round.Back)/Round.Ease);")


# Gate round 7: how she leaves on the round-11 tip, as read there (comments blanked, whitespace removed, strings kept).
# Stage 6 calls PorterLeave, off (a way round's offset still on) or at her lane end; one still holder's holds add up in
# PorterStillHeld (reset only when another holds her or they move more than PorterStillMove); after PorterRestAfter of
# them she sets the ice down, after PorterHoldMost she gives up her round, and on her way out within PorterLeaveShort of
# her lane end she leaves short of it when no way round is found. Either early leave returns before anything is drawn.
STAGE6_R7 = ('if(Stage>=6){constdoubleOffLane=FMath::Abs(PorterPose.Y-WalkY);constboolBeside=PorterRound.On&&OffLane>=.01;'
             'if(Beside){UE_LOG(LogTemp,Display,TEXT("MOTHporterleaves%.2fmoffherlaneendpast%satstage%d"),OffLane,'
             '*PorterHolderName(PorterRound.By),PorterRound.Stage);}PorterLeave(Now,Beside?TEXT("off"):TEXT("end"));return;}')
LEAVE_R7 = ('if(PorterRound.On&&PorterRound.Stepped>=1.){++PorterRounds;UE_LOG(LogTemp,Display,TEXT("MOTHportersteppedround%satstage%dafter%.2fs"),'
            '*PorterHolderName(PorterRound.By),PorterRound.Stage,Now-PorterRound.Began);}PorterRound.On=false;'
            'if(PorterPose.Pulls&&Cart&&!PorterParked){Cart->DestroyComponent();Cart=nullptr;CartShown=false;}'
            'Porter->SetVisibility(false,true);PorterStage=-1;PorterGone=true;PorterWaiting=false;PorterLeftAs=How;'
            'UE_LOG(LogTemp,Display,TEXT("MOTHporterwaits%dheld%.1fsoverlaps%dresidents%d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);'
            'UE_LOG(LogTemp,Display,TEXT("MOTHporter%sleft"),*PorterName);')
STILL_R7 = ('constTCHAR*Leaves=nullptr;if(Blocked&&Stall){constVWho=PorterHolderAt(By);'
            'constboolSame=By.Kind==PorterStillBy.Kind&&By.Index==PorterStillBy.Index&&(Who-PorterStillAt).Size()<=PorterStillMove;'
            'if(!Same){PorterStillBy=By;PorterStillAt=Who;PorterStillHeld=0.;}'
            'if(!PorterWaiting||!Same){PorterStillSince=Now;PorterRoundNext=0.;PorterRoundMissed=false;}'
            'elseif(Now-PorterStillSince>=PorterRoundAfter&&Now>=PorterRoundNext){PorterRoundNext=Now+PorterRoundRetry;'
            'if(PorterPlanRound(*Stall,Now-PorterStart-PorterHeld,By,Who)){UE_LOG(LogTemp,Display,TEXT("MOTHporterstepsround%satstage%dby%.2fm,backat%.1fs"),'
            '*PorterHolderName(By),PorterStage,PorterRound.To.Size(),PorterRound.Back);}'
            'else{if(!PorterRoundMissed){PorterRoundMissed=true;UE_LOG(LogTemp,Display,TEXT("MOTHporterfindsnowayround%satstage%d"),*PorterHolderName(By),PorterStage);}'
            'if(PorterStage>=3&&PorterPose.X<=FarX+PorterLeaveShort){UE_LOG(LogTemp,Display,TEXT("MOTHporterleavesshortofherlaneendby%.2fmfor%satstage%d"),'
            'PorterPose.X-FarX,*PorterHolderName(By),PorterStage);Leaves=TEXT("short");}}}'
            'PorterStillHeld+=Lapse;'
            'if(!PorterResting&&PorterPose.Carries&&PorterStillHeld>=PorterRestAfter){PorterResting=true;++PorterRests;'
            'if(IceCarried)IceCarried->SetVisibility(false);UE_LOG(LogTemp,Display,TEXT("MOTHportersetstheicedownfor%satstage%dafter%.2fs"),'
            '*PorterHolderName(By),PorterStage,PorterStillHeld);}'
            'if(!Leaves&&PorterStillHeld>=PorterHoldMost){UE_LOG(LogTemp,Display,TEXT("MOTHportergivesupherroundfor%satstage%dafter%.2fsheld"),'
            '*PorterHolderName(By),PorterStage,PorterStillHeld);Leaves=TEXT("gaveup");}}'
            'if(Leaves){UE_LOG(LogTemp,Display,TEXT("MOTHporterheldby%satstage%dfor%.2fs"),*PorterHolderName(PorterBy),PorterStage,PorterByFor);'
            'UE_LOG(LogTemp,Display,TEXT("MOTHporterwaits%dheld%.1fs"),PorterWaits,PorterHeld);PorterByFor=0.;PorterLast=Now;'
            'PorterLeave(Now,Leaves);return;}'
            'PorterWaiting=Waiting;PorterLast=Now;Walking(Stride&&!Waiting);if(!Waiting){')
# Where the state the leave rules read is written, anywhere under Source/ (porter_state_writes), as read on the round-11 tip.
STILL_WRITES_R7 = sorted(["PorterStillHeld=0.", "PorterStillHeld=0.", "PorterStillHeld=0.", "PorterStillHeld=0.", "PorterStillHeld+=",
                          "PorterStillBy=By", "PorterStillBy=FPorterHold()", "PorterStillAt=Who",
                          "PorterLeftAs=How", "PorterLeftAs=TEXT(\"none\")", "PorterLeftAs=TEXT(\"none\")", "PorterLeftAs=TEXT(\"none\")"])


def porter_consts(code):
    """Every 'static constexpr double' name=number of a porter text (comments blanked), each declared once."""
    k = {}
    for decl in re.findall(r"staticconstexprdouble((?:\w+=-?[\d.]+,)*\w+=-?[\d.]+);", re.sub(r"\s+", "", code)):
        for part in decl.split(","):
            n, v_ = part.split("=")
            req(n not in k, f"{n} declared once")
            k[n] = float(v_)
    return k


def _unconditional_returns(flat):
    """Offsets of the 'return' statements in a flattened function prefix that run whenever control gets there: a statement
    'return' whose enclosing blocks are all bare '{...}' blocks (opened after ';', '{', '}' or at the start) or the body
    of a do or a try, not the body of an if, else, for, while, switch, lambda or other construct. (A goto is not read.)"""
    opens, out = [], []
    for j, ch in enumerate(flat):
        if ch == "{":
            opens.append(j)
        elif ch == "}" and opens:
            opens.pop()
        elif flat.startswith("return", j) and (j == 0 or flat[j - 1] in ";{}") and not re.match(r"\w", flat[j + 6:j + 7]):
            if all(o == 0 or flat[o - 1] in ";{}" or re.search(r"(?:^|[;{}])(?:do|try)$", flat[:o]) for o in opens):
                out.append(j)
    return out


def porter_leave_r7(code, flat_tp, srcs=()):
    """The round-11 leave rules, read exactly as on the round-11 tip: stage 6 leaves through PorterLeave, PorterLeave hides
    her (and destroys the cart only if she pulls it unparked) and moves nothing, and the one early exit (short or gaveup)
    returns before anything is drawn. Returns the numbers the notes and SY-09's liveness argument quote."""
    req(STAGE6_R7 in flat_tp, "stage 6: she leaves through PorterLeave, at her lane end or off it")
    req(re.sub(r"\s+", "", body(code, PORTER_LEAVE_R7)) == LEAVE_R7, "PorterLeave: hides her and a cart she pulls unparked, moves nothing")
    req(STILL_R7 in flat_tp, "TendPorter: one still holder's holds add up; short or gaveup returns before anything is drawn")
    # Refuter round 7: each read block stands at TendPorter's own level, with no unconditional return before it there (a
    # copy inside a dead branch, or after an early return, is not the code that runs). 'if(...)return;' is conditional.
    unstr = lambda t: re.sub(r'"(?:\\.|[^"\\])*"', '""', t)
    for name, block in (("stage 6", STAGE6_R7), ("the still-holder block", STILL_R7)):
        pre = unstr(flat_tp[:flat_tp.find(block)])
        req(depth_at(pre, len(pre)) == 0, f"TendPorter: {name} at the function's own level")
        req(not _unconditional_returns(pre), f"TendPorter: no unconditional return at the function's own level before {name}")
    req(flat_tp.count("Leaves=") == 3 and flat_tp.count("PorterLeave(") == 2, "Leaves set only to short or gaveup; PorterLeave called twice")
    calls = sum(len(re.findall(r"\bPorterLeave\s*\(", blank(t))) for t in srcs) if srcs else 3
    req(calls == 3, f"PorterLeave defined once and called only from TendPorter ({calls} names under Source/)")
    if srcs:
        writes = porter_state_writes(srcs, r"PorterStillHeld|PorterStillBy|PorterStillAt|PorterLeftAs")
        req(writes == STILL_WRITES_R7, f"PorterStillHeld/By/At and PorterLeftAs written only as read ({sorted(set(writes) ^ set(STILL_WRITES_R7))[:3]})")
    k = porter_consts(code)
    for n in ("PorterHoldMost", "PorterRestAfter", "PorterLeaveShort", "PorterStillMove", "PorterRoundAfter", "PorterRoundRetry"):
        req(n in k, n)
    return {"most": k["PorterHoldMost"], "rest": k["PorterRestAfter"], "short": k["PorterLeaveShort"], "still": k["PorterStillMove"],
            "after": k["PorterRoundAfter"], "retry": k["PorterRoundRetry"]}


def _stage_branches(fn, first_decl):
    """The stage branches of a schedule function: {stage: (X expr, Y expr, statements)}, read like porter_model() reads
    TendPorter's, and the text after the last 'if' branch (its final else)."""
    x0, y0 = req(re.search(first_decl, fn), "default position").groups()
    pos, end = {}, 0
    for m in re.finditer(r"(?:\belse\s+)?\bif\(Stage==(\d)\)\{", fn):
        text, end = brace_body(fn, m.end() - 1)
        x, y = x0, y0
        for st in split_top(text, ";"):
            st = st.strip()
            req(not re.search(r"\b[XY]\s*(\+=|-=|\*=|/=|\+\+|--)|(\+\+|--)\s*[XY]\b", st), f"stage {m.group(1)} updates X/Y in place")
            a = re.fullmatch(r"([XY])=(?!=)(.+)", st, re.S)
            if a:
                x, y = (a.group(2), y) if a.group(1) == "X" else (x, a.group(2))
            else:
                req(not re.search(r"(?<![\w.>])[XY]\s*=(?!=)", st), f"stage {m.group(1)} assigns X/Y inside {st[:40]!r}")
        pos[int(m.group(1))] = (x, y, text)
    return pos, end


# Gate round 8 (a8ce6a9): what stands on the street is drawn at the ground's height under it. PorterGround passes its
# X, Y and Yaw to PorterPlace unchanged and sets only PorterPlace's height, the ground at the pitch-local place less the
# ground at the pitch centre her frame stands on. PorterPlace turns (X, Y, H) by PorterFrame, a yaw and a move (SeatPorter,
# pinned), so H moves her and the cart only up and down: every pitch-local X, Y and Yaw the models read is the one drawn.
GROUND_R8 = "constVQ=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;returnPorterPlace(X,Y,Yaw,Height(Q)-Height(PorterCentre));"
PLACE_R8 = "FTransformPorterPlace(doubleX,doubleY,doubleYaw,doubleH=0.)const{returnFTransform(FRotator(0,Yaw,0),Z(X,Y,H)*100.)*PorterFrame;}"
GROUND_WRITES_R8 = sorted(["PorterAxis=Stall->Axis", "PorterAxis=V(1.", "PorterCentre=Stall->Centre"])  # a declaration's first name is not listed


def ground_r8(code, srcs=()):
    """The round-14 ground rule, read exactly: PorterGround hands X, Y and Yaw to PorterPlace unchanged; PorterPlace is
    as read since e22c58a; SeatPorter makes her frame with a yaw only, and sets PorterCentre and PorterAxis from the
    same pitch; and with the source texts, those two are written nowhere else."""
    flat = re.sub(r"\s+", "", code)
    ground = re.sub(r"\s+", "", body(code, PORTER_GROUND_R8))
    if re.search(PORTER_FLOOR_R13, code):
        req(ground == GROUND_R13, "PorterGround: PorterPlace with X, Y and Yaw unchanged, only the height set (PorterFloor)")
        req(re.sub(r"\s+", "", body(code, PORTER_FLOOR_R13)) == FLOOR_R13 and flat.count("doublePorterFloor(") == 1,
            "PorterFloor: the grade plus 0.14 m inside a block's kerbs")
    else:
        req(ground == GROUND_R8, "PorterGround: PorterPlace with X, Y and Yaw unchanged, only the height set")
    req(PLACE_R8 in flat and flat.count("FTransformPorterPlace(") == 1, "PorterPlace: pitch-local metres and yaw, turned by PorterFrame")
    sp = re.sub(r"\s+", "", body(code, r"void SeatPorter\(\)"))
    req("PorterFrame=FTransform(FRotator(0,Z(Stall->Axis,0).Rotation().Yaw,0),Z(Stall->Centre-B->Site,Height(Stall->Centre))*100.);"
        "PorterCentre=Stall->Centre;PorterAxis=Stall->Axis;" in sp, "SeatPorter: her frame a yaw and a move, PorterCentre and PorterAxis from the same pitch")
    req(len(re.findall(r"(?<![\w.>])PorterFrame\s*=(?!=)", flat)) == 1, "PorterFrame set only in SeatPorter")
    if srcs:
        writes = porter_state_writes(srcs, r"PorterCentre|PorterAxis")
        req(writes == GROUND_WRITES_R8, f"PorterCentre and PorterAxis written only as read ({sorted(set(writes) ^ set(GROUND_WRITES_R8))[:3]})")


def porter_model_r6(po, ex, srcs=()):
    """porter_model() for the round-6 shape: the table read from PorterStages(), the positions from PorterScheduled(), the
    seat, the walk check and TendPorter's use of them. The same keys as porter_model(), and yaw, pulls and carries for
    each stage (SY-09's hold model reads them)."""
    code = blank(po)
    env = {}
    consts = req(re.search(r"static constexpr double (CartX=[^;]+);", code), "porter constants").group(1)
    for part in split_top(consts):
        name, val = req(re.fullmatch(r"\s*(\w+)\s*=\s*(.+?)\s*", part, re.S), "porter constant").groups()
        env[name] = cexpr(val, {})
    req(all(k in env for k in ("CartX", "CartY", "FarX", "WalkY")), "CartX/CartY/FarX/WalkY")
    for n in env:
        req(len(re.findall(r"(?<![\w.>])%s\s*(?:[-+*/]?=(?!=)|\+\+|--)|(?:\+\+|--|&)\s*%s\b" % (n, n), code)) == 1, f"{n}: one constant")
    tables = re.sub(r"\s+", "", body(code, PORTER_TIMES_R6))
    req(tables == STAGES_R6, "PorterStages: the stage table as read on the round-10 tip")
    req(len(re.findall(r"\bPorterStages\s*\(", code)) == 3, "PorterStages defined once and called by TendPorter and PorterPlanRound only")
    ps = body(code, PORTER_SCHEDULED_R6)
    flat_ps = re.sub(r"\s+", "", ps)
    req(flat_ps.startswith("constdouble*Stages=Times.End;intStage=0;while(Stage<6&&T>=Stages[Stage])++Stage;"
                           "constdoubleHaul=Stages[0],Carry=Stages[2]-Stages[1];doubleX=FarX,Y=WalkY,Yaw=0.;"
                           "boolPulling=false,Carrying=true;if(Stage==0){")
        and flat_ps.endswith("return{X,Y,Yaw,Pulling,Carrying};"), "PorterScheduled: the stage, Haul and Carry from the table, then the branches")
    pos3, end = _stage_branches(ps, r"\bdouble X=([^,;]+),Y=([^,;]+),")
    req(sorted(pos3) == [0, 1, 2, 3, 4, 5], "stage branches 0..5")
    last = req(re.match(r"\s*else\s*\{([^{}]*)\}\s*return\s*\{X,Y,Yaw,Pulling,Carrying\};\s*$", ps[end:]), "stage 6 branch").group(1)
    pos = {s: (x, y) for s, (x, y, _) in pos3.items()}
    yaw, pulls, carries = {}, {}, {}
    for s, (_, _, text) in pos3.items():
        y_ = re.findall(r"(?<!\w)Yaw=([-\d.]+);", text)
        yaw[s] = float(y_[0]) if y_ else 0.
        req(not re.search(r"\b(Pulling|Carrying)=(?!false;|true;)", text), f"stage {s}: Pulling/Carrying set to literals")
        pulls[s] = "Pulling=true" in text
        carries[s] = "Carrying=false" not in text
    tp = body(code, r"void TendPorter\(\)")
    flat_tp = re.sub(r"\s+", "", tp)
    r7 = bool(re.search(PORTER_LEAVE_R7, code))
    ground = r7 and porter_read_r8(code)
    if ground:
        ground_r8(code, srcs)
    place = "PorterGround(" if ground else "PorterPlace("
    for x in TEND_SCHEDULE_R6:
        x = x.replace("Porter->SetRelativeTransform(PorterPlace(", "Porter->SetRelativeTransform(" + place)
        req(x in flat_tp, f"TendPorter: {x[:60]}")
    if r7:
        leave = porter_leave_r7(code, flat_tp, srcs)
    else:
        req(re.search(r"if\(Stage>=6\)\{.*?Porter->SetVisibility\(false,true\);PorterStage=-1;PorterGone=true;.*?return;\}", flat_tp),
            "stage 6 hides her and ends her walk")
    req(len(re.findall(r"\bPorter->SetRelativeTransform\(", tp)) == 1, "one porter transform")
    req(re.sub(r"\s+", "", body(code, r"static V RoundOffset\(const FPorterRound& Round,double When\)")) == ROUND_OFFSET_R6,
        "RoundOffset: out, held, eased back linearly")
    beats = exchange_beats(ex, srcs)
    sp = body(code, r"void SeatPorter\(\)")
    flat = re.sub(r"\s+", "", sp)
    req("constdoubleSeatTime=FPlatformTime::Seconds();doubleSeatX=FarX;" in flat
        and f"C->SetRelativeTransform({place}SeatX,WalkY,-90.));" in flat
        and "PorterLast=FPlatformTime::Seconds();PorterStart=PorterLast-(SeatX-FarX)/PorterSpeed;PorterStage=0;" in flat
        and "PorterPose={SeatX,WalkY,0.,true,true};PutCart(SeatX-1.25,WalkY,90.,true);" in flat,
        "SeatPorter: seated at SeatX (FarX, or further along her haul) with her clock started as if she had walked there")
    checks = re.findall(r"for\(double X=([^;]+);X<=([^;]+);X\+=([\d.]+)\)Check\(X,([^)]+)\);", sp)
    req("autoCheck=[&](doubleX,doubleY){++Samples;if(Allowed(Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y,false))++Clear;" in flat
        and flat.count("Samples") == 3 and flat.count("Clear") == 3 and "intSamples=0,Clear=0;" in flat
        and "samplesclear%d\"),*PorterName,PorterSpeed,Samples,Clear);" in flat, "walk check counts Allowed() results")
    req("Carrying=false" in last, "stage 6 carries nothing")
    return {"env": env, "absolute": True, "add": 1.35, "mul": 1.2, "haul": "(CartX-FarX)/PorterSpeed", "beat": beats[0], "beats": beats,
            "stages": ["Haul", "Haul+1.5", "Haul+1.5+Carry", "Haul+1.5+Carry+Beat", "Haul+1.5+Carry+Beat+Carry",
                       "Haul+1.5+Carry+Beat+Carry+Haul"],
            "pos": pos, "spawn": ("FarX", "WalkY"), "checks": checks, "yaw": yaw, "pulls": pulls, "carries": carries,
            "shape": "r7" if r7 else "r6", "leave": leave if r7 else None, "ground": ground}


def read_porter_model(r, po):
    """porter_model() with Exchange.inl and the source texts when TendPorter's Beat is ExchangeBeat()."""
    porter_source_guard(r)
    if re.search(PORTER_TIMES_R6, blank(po)):
        return porter_model_r6(po, r.text(EXCHANGE), source_texts(r))
    if re.search(r"\bconst double Beat=ExchangeBeat\(\);", blank(po)):
        return porter_model(po, r.text(EXCHANGE), source_texts(r))
    return porter_model(po)


def porter_run(model, speed, beat=None):
    """The schedule and the position function at one pace (and one Beat, default the model's first), cross-checked
    against the code's own Stages[]."""
    beat = model["beat"] if beat is None else beat
    env = dict(model["env"], PorterSpeed=speed)
    carry, st, seen, beat_len = porter_schedule(env["CartX"], env["FarX"], model["add"], model["mul"], beat, speed,
                                                absolute=model["absolute"])
    env.update(Haul=cexpr(model["haul"], env), Carry=carry, Beat=beat)
    req(abs(env["Haul"] - (env["CartX"] - env["FarX"]) / speed) < 1e-9, "Haul is (CartX-FarX)/PorterSpeed")
    code_st = [cexpr(s, env) for s in model["stages"]]
    req(all(abs(a - b) < 1e-9 for a, b in zip(code_st, st)), "Stages[] matches the modelled schedule")
    env["Stages"] = st

    def stage(t):
        s = 0
        while s < 6 and t >= st[s]:
            s += 1
        return s

    def where(s, t):
        e = dict(env, T=t)
        return cexpr(model["pos"][s][0], e), cexpr(model["pos"][s][1], e)
    # Positions at every stage change, from both sides: the left limit of the old stage and the new stage's value.
    jumps = []
    for b in sorted(set(st)):
        s0, s1 = stage(b - 1e-9 * max(1.0, b)), stage(b)
        if s0 != s1 and s1 < 6:
            (ax, ay), (bx, by) = where(s0, b), where(s1, b)
            jumps.append((round(((ax - bx) ** 2 + (ay - by) ** 2) ** .5, 3), s0, s1, round(b, 2)))
    sx, sy = (cexpr(v, env) for v in model["spawn"])
    x0, y0 = where(0, 0.0)
    jumps.append((round(((sx - x0) ** 2 + (sy - y0) ** 2) ** .5, 3), "spawn", 0, 0.0))
    return {"carry": carry, "st": st, "seen": seen, "beat_len": beat_len, "jumps": jumps, "stage": stage, "where": where, "env": env}


WALK_TOL = .25


def walk_check_gap(model, run):
    """Largest distance from a modelled position (stages 0-5, every 1/60 s) to the nearest point the
    SeatPorter walk check samples, and the stages where positions are off the check's lines."""
    env = run["env"]
    pts, steps = [], []
    for a, b, step, y in model["checks"]:
        x, hi, dy, stp = cexpr(a, env), cexpr(b, env), cexpr(y, env), float(step)
        steps.append(stp)
        while x <= hi:
            pts.append((x, dy))
            x += stp
    req(pts, "walk check loops")
    # A fixed tolerance: half the original 0.5 m walk-line step. Deriving it from the code's own steps let one
    # coarse loop (X+=10.) widen it until every position counted as sampled.
    tol = WALK_TOL
    worst, off, t = 0.0, set(), 0.0
    while t < run["st"][5]:
        s = run["stage"](t)
        px, py = run["where"](s, t)
        d = min(((px - qx) ** 2 + (py - qy) ** 2) ** .5 for qx, qy in pts)
        worst = max(worst, d)
        if d > tol + 1e-9:
            off.add(s)
        t += 1 / 60
    return len(pts), tol, round(worst, 2), sorted(off)


def porter_logs(r):
    """Run logs with the porter's stage, leave and walk-check lines: (path, stages, left, path lines, bound, text). Round 5
    (second refuter): only logs in a bound run folder are evidence for CH-12; the .log/.txt files elsewhere under Docs/
    are read as before, but only for counterexamples (a planted unbound log made CH-12 TESTED_ONLY)."""
    out = []
    bound, _ = game_outputs(r)
    texts = [(p, (r.root / p).read_text(encoding="utf-8", errors="replace"), False) for p in legacy_evidence(r.glob("Docs/**/*"))
             if p.endswith((".log", ".txt"))] + [(rel, txt, True) for _, rel, txt, _ in bound if rel.endswith((".log", ".txt"))]
    for p, txt, b in texts:
        stages = [int(s) for s in re.findall(r"\bMOTH porter .+? stage (\d) at\b", txt)]
        path = re.findall(r"\bMOTH porter .+? speed [\d.]+ path (\d+) samples clear (\d+)", txt)
        if stages or path:
            out.append((p, stages, bool(re.search(r"\bMOTH porter .+? left\b", txt)), [(int(a), int(b_)) for a, b_ in path], b, txt))
    return out


def porter_seatings(txt):
    """A porter log split at its seatings: SeatPorter logs the path line when she is seated, TendPorter logs each stage
    with its schedule time T (held time excluded) and 'left' at stage 6. A seating is 'cut' when a new path line comes
    before 'left' (she was retired and seated again: the block left LOD 2 or was rebuilt), 'open' when the log ends first."""
    seats, cur = [], None
    # Gate round 7: her round-11 lines for leaving early (short of her lane end, or giving up her round) and beside it
    # are kept with the seating as 'how': a seating that leaves short or gives up is not a whole morning, whatever its
    # stage lines say (a give-up is not a delivery).
    for m in re.finditer(r"\bMOTH porter (?:.+? speed ([\d.]+) path (\d+) samples clear (\d+)|.+? stage (\d) at ([\d.]+) s|"
                         r"(gives up her round) for .+|(leaves short) of her lane end .+|leaves [\d.]+ m (off) her lane end .+|(?!waits )\S.*? left)[ \t]*\r?$",
                         txt, re.M):
        if m.group(1):
            if cur:
                cur["end"] = "cut"
                seats.append(cur)
            cur = {"speed": float(m.group(1)), "path": (int(m.group(2)), int(m.group(3))), "stages": [], "end": "open", "how": []}
        elif m.group(4):
            if cur is None:
                cur = {"speed": None, "path": None, "stages": [], "end": "open", "how": []}
            cur["stages"].append((int(m.group(4)), float(m.group(5))))
        elif m.group(6) or m.group(7) or m.group(8):
            if cur is None:
                cur = {"speed": None, "path": None, "stages": [], "end": "open", "how": []}
            cur["how"].append("gaveup" if m.group(6) else "short" if m.group(7) else "off")
        elif cur is not None:
            cur["end"] = "left"
            seats.append(cur)
            cur = None
    if cur:
        seats.append(cur)
    return seats


def seating_timing(model, seat):
    """Whether a seating's logged stage times fit the schedule at its logged speed (printed to 0.01 m/s, so +-0.005) for
    some value of Beat: stage k is logged when T first reaches Stages[k-1], and T excludes held time, so each logged time
    lies in [Stages[k-1], Stages[k]) (0.05 s for the printed rounding, 0.25 s past the end for a frame). Returns
    (ok, why). Before, the times were never read, so a 0.5 s beat logged as stages 3 and 4 counted."""
    v = seat["speed"]
    if v is None or v <= .01 or not seat["stages"]:
        return False, "no speed or no stages"
    whys = []
    for b in model["beats"]:
        lo, hi = porter_run(model, v + .005, b)["st"], porter_run(model, v - .005, b)["st"]
        bad = [(k, t) for k, t in seat["stages"] if not (1 <= k <= 5 and lo[k - 1] - .05 <= t < hi[k] + .25)]
        if not bad:
            return True, ""
        k, t = bad[0]
        whys.append(f"Beat {b:g}: stage {k} at {t} s, modelled {lo[k - 1]:.2f}-{hi[k]:.2f} s" if 1 <= k <= 5 else f"stage {k}")
    return False, "; ".join(whys)


def ch12(r):
    po, doc = r.text(PORTER), r.text(DOC)
    model = read_porter_model(r, po)
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    run = porter_run(model, speed)
    stages = [s for s, _ in run["seen"]]
    logs = porter_logs(r)
    seats = [(p, s) for p, *_, b, txt in logs if b for s in porter_seatings(txt)]
    # Stage order and continuity hold for every pace if they hold at these (the stage ends scale with 1/v), and at every
    # value Beat can take (round 5: ExchangeBeat() is 11 s with both voice takes on disk, else 4.5 s). The pace is the
    # hurry clip's (PorterSpeed=1.0028/max(.3, PlayLength)), which the repository does not hold: Spindle.md's figure is a
    # label, not the code's. Round 5 (second refuter): the walk check's reach is measured at every pace and Beat too (it
    # was measured at Spindle.md's pace and the first Beat only), and at each speed a bound log reports.
    paces = sorted({speed, .3, 1.0028 / .3} | {s["speed"] for _, s in seats if s["speed"] and s["speed"] > .01})
    runs = [porter_run(model, v, b) for v in paces for b in model["beats"]]
    in_order = all([s for s, _ in x["seen"]] == [0, 1, 2, 3, 4, 5, 6] for x in runs)
    worst = max((j for x in runs for j in x["jumps"]), key=lambda j: j[0])
    continuous = worst[0] <= .01
    gaps = [walk_check_gap(model, x) for x in runs]
    nsamp, tol = gaps[0][0], gaps[0][1]
    gap, off = max(x[2] for x in gaps), sorted({s for x in gaps for s in x[3]})
    shortest = min(min(b_ - a_ for a_, b_ in zip([0.] + x["st"], x["st"])) for x in runs)
    cx, add = model["env"]["CartX"], model["add"]
    form = f"{'abs' if model['absolute'] else ''}({cx}+{add:g})/v*{model['mul']:g}"
    sign = "positive" if model["absolute"] and cx + add != 0 else f"sign of {cx + add:.2f}"
    where = (f"stage {worst[1]}->{worst[2]} at {worst[3]} s" if not continuous
             else f"over {sum(len(x['jumps']) for x in runs)} stage changes incl. spawn")
    code = blank(po)
    flat_tp, flat_sp = re.sub(r"\s+", "", body(code, r"void TendPorter\(\)")), re.sub(r"\s+", "", body(code, r"void SeatPorter\(\)"))
    evening = "if(GMarketPhase==MarketEvening)return;" in flat_sp and flat_sp.find("if(GMarketPhase==MarketEvening)return;") < flat_sp.find("Cart=PorterPiece(")
    ice = "if(Stage==3&&!IceLanded){if(auto*B=Blocks.Find({-12,4})){IceLanded=PorterPiece(" in flat_tp
    midday = "if(Cart&&!PorterParked&&(GMarketPhase==MarketMidday||" in flat_tp
    pins = porter_pins(r)
    r6 = model.get("shape") in ("r6", "r7")
    r7 = model.get("shape") == "r7"
    read = porter_read_name(code) if r6 else "e22c58a"
    measured = (f"Carry={form} = {run['carry']:.3f} s at v={speed} ({sign} for every v>0); "
                f"stages reached {stages}; beat {run['beat_len']} s (Beat {model['beat']:g}"
                + (f"; ExchangeBeat() {' or '.join(f'{b:g}' for b in model['beats'])} s, both modelled" if len(model["beats"]) > 1 else "") + "); "
                f"largest position jump {worst[0]:.2f} m ({where}; paces {[round(v, 2) for v in paces]} m/s); "
                f"walk check {nsamp} samples, positions more than {tol:g} m off its lines in stages {off} (worst {gap} m over every pace and Beat); "
                f"code read: no cart built in the evening {evening}, ice set down at stage 3 {ice}, cart parked at midday {midday}; "
                f"code as read on {read} {not pins}" + (f" (differs: {pins})" if pins else ""))
    why = game_outputs(r)[1] if r.glob(RUNS + "**/*") else []

    def mornings(s):  # unbound logs (counterexamples only): a new run starts when the stage number does not rise
        out = []
        for k in s:
            if not out or k <= out[-1][-1]:
                out.append([])
            out[-1].append(k)
        return out
    other = [(p, a) for p, *_, path, b, _ in logs for a, _ in path if a != nsamp]
    short = [(p, a, b_) for p, *_, path, b, _ in logs for a, b_ in path if b_ < a]
    # A skipped or repeated stage contradicts the model; a run cut short before stage 5 is only incomplete.
    broken = [(p, s) for p, s, *_ in logs if any(m != list(range(1, len(m) + 1)) or len(m) > 5 for m in mornings(s))]
    broken += [(p, [k for k, _ in s["stages"]]) for p, s in seats if [k for k, _ in s["stages"]] != list(range(1, len(s["stages"]) + 1))]
    # Bound seatings: complete ones must fit the schedule's times; a log that re-seats her (a cut seating) is not counted.
    timing = [(p, seating_timing(model, s)) for p, s in seats if s["stages"]]
    late = [(p, w) for p, (ok, w) in timing if not ok]
    # A seating that left short of her lane end or gave up her round (round 11) is not a whole morning: not a delivery.
    early = [(p, s) for p, s in seats if set(s.get("how", [])) & {"short", "gaveup"}]
    complete = [(p, s) for p, s in seats if s["end"] == "left" and [k for k, _ in s["stages"]] == [1, 2, 3, 4, 5] and s["path"]
                and not set(s.get("how", [])) & {"short", "gaveup"}]
    cut = sorted({p for p, s in seats if s["end"] == "cut"})
    full = sorted({p for p, s in complete if p not in cut and s["path"][0] == nsamp})
    miss = []
    if not (in_order and continuous):
        v = DISPROVED
    elif short or broken or late:
        v = DISPROVED
    elif not full:
        v = UNKNOWN
        miss = [f"morning-run log with 'MOTH porter ... stage 1..5', '... left' and 'path {nsamp} samples clear {nsamp}', its stage "
                f"times on the schedule at its logged speed, in a run folder whose run.json binds it to this source"
                + (f" (log {other[0][0]} has {other[0][1]} samples, not this code's {nsamp})" if other else "")
                + (f" (logs {cut[:2]} re-seat her mid-morning and are not counted)" if cut else "")
                + (f" ({unbound_note(why)})" if why else "")]
        if off:  # round 5: a log alone would not close it, so say so now
            miss.append(f"a walk check that samples the stage {off} positions (it checks only the walk and counter lines)")
    elif off:
        v = UNKNOWN
        miss = [f"a walk check that samples the stage {off} positions (it checks only the walk and counter lines)"]
    else:
        v = TESTED_ONLY
    if v != DISPROVED and pins:
        v = UNKNOWN
        miss.append(f"the gate re-read for this porter code ({', '.join(pins)} differ from the {read} read; the pins guard what the "
                    "model does not read: the helpers, the exchange's visibility calls, the cart's evening and midday rules, the ice)")
    table = re.findall(r"^\| (\d) \|.*\| ([\d.]+) s \|\s*$", doc, re.M)
    if "PORTER_TABLE" in doc:
        tnote = "PORTER_TABLE in Spindle.md is still a placeholder"
    elif table:
        agree = all(abs(float(t) - run["st"][int(k)]) < .01 for k, t in table)
        tnote = f"Spindle.md porter table {'agrees with' if agree else 'differs from'} the modelled stage ends at {speed} m/s"
    else:
        tnote = "Spindle.md has no porter table"
    if r6:
        # Round 6: TendPorter takes one stage a tick (round 8), so the stage-entry code runs for every stage whatever the
        # frame length; a way round (round 10) adds an offset that moves continuously (RoundOffset, pinned), off the lines
        # the walk check samples; its places are tested by PorterPlanRound's own footing test, which logs nothing.
        order = ("Code read proves the order for any frame length: TendPorter takes at most one stage a tick (a longer frame "
                 "starts the next stage from its start and adds the time skipped to PorterHeld), so the stage-entry code "
                 "(ParkCart, StartExchange, the ice) runs for every stage. Positions are continuous on the schedule; a way round "
                 "(PorterPlanRound) adds an offset of up to 1.2 m across her line that RoundOffset moves continuously (out with "
                 "her clock standing, held, eased back), and those places are off the lines the walk check samples: the plan "
                 "tests their footing itself, unlogged. She can be seated past a taken seat (PorterSeatPast) with her clock "
                 "started as if she had walked there, which keeps her schedule position continuous. ")
        if r7:
            lv = model["leave"]
            order += (f"Round 11: she leaves through PorterLeave, hidden where she stands (with a cart she pulls unparked), at stage 6 "
                      f"at her lane end or beside it (a way round's offset kept to the row's end), and before stage 6 in two ways: "
                      f"after {lv['most']:g} s in all held by one still holder (within {lv['still']:g} m) she gives up her round, at "
                      f"any stage, before the ice is set down if that is before stage 3; on her way out (stage 3 on) within "
                      f"{lv['short']:g} m of her lane end she leaves short of it when no way round is found. So the stage order "
                      "0..6 is proved for every morning in which neither happens; one that ends either way is not a whole "
                      "morning (a give-up is not a delivery) and is not counted, and a vanishing short of her lane end is "
                      "FP-11's to judge. ")
        if model.get("ground"):
            order += ("Round 14 draws her at the ground's height under her (PorterGround hands X, Y and Yaw to PorterPlace "
                      "unchanged and sets only the height), so the positions read here are the ones drawn; the cart now rolls to "
                      "its place after stage 1 begins (ParkCart), which moves no stage. ")
            if porter_read_r10(code):
                order += ("Since b56a353 the rolling cart is solid where it is drawn and the ways round it are read again "
                          "each frame the cart exists (TendCartWay, before her walk in TendPorter); neither writes her stage, "
                          "her clock or her pose. ")
            if porter_read_r11(code):
                order += ("Since 0c2b142 a held roll step drops the cart's solid and TendCartWay also re-reads a held "
                          "roll's solid; neither writes her stage, her clock or her pose. ")
            if porter_read_r12(code):
                order += ("Since d14bf47 a roll held before it moves (CartClear or CartWay) drops its solid too; that writes "
                          "neither her stage, her clock nor her pose. ")
            if porter_read_r13(code):
                order += ("Since 3eab9cc she and the cart stand at the paving's height (PorterFloor: 0.14 m above the grade "
                          "inside the kerbs); only the height drawn changed. ")
    else:
        order = (f"Code read proves the order and continuity for frames shorter than the shortest stage ({shortest:.2f} s "
                 "at these paces): TendPorter's while loop can move several stages in one tick and runs the stage-entry code (ParkCart, "
                 "StartExchange, the ice) only for the stage it lands on, so a longer frame skips stages. ")
    notes = (f"{tnote}. " + order + "'clear == samples' is the "
             f"runtime Allowed() result, so only a bound morning-run log can carry it (logs found {len(logs)}, bound "
             f"{len({p for p, *_ in seats})}; whole mornings in them {len(complete)}, from {len(full)} log(s) with this walk check's samples). Stage 0 and 6 are not logged as 'stage' lines: SeatPorter sets stage 0 and stage 6 "
             "logs 'left'. Porter reuses SK_EX_Mara.")
    if early:
        notes += (f" Bound seatings that left early, not counted as whole mornings: "
                  + "; ".join(f"{p} ({', '.join(s['how'])})" for p, s in early[:3]) + ".")
    if short:
        notes += f" Counterexample: {short[0][0]} path {short[0][1]} samples clear {short[0][2]}."
    elif broken:
        notes += f" Counterexample: {broken[0][0]} logs stages {broken[0][1]}."
    elif late:
        notes += f" Counterexample: {late[0][0]} (bound) logs stage times off the schedule: {late[0][1]}."
    return Result("CH-12", "characters", v, measured, "stages 0..6 in order, continuous positions, clear == samples",
                  [at(PORTER, po, "const double Carry="), at(PORTER, po, "static constexpr double CartX"), at(PORTER, po, "Check(X,WalkY)"),
                   at(DOC, doc, "m/s")], notes, missing=miss)


def ch14(r):
    vp, cs, doc = r.json(D + "VendorPerf.json"), r.text(CHEATSHEET), r.text(DOC)
    line = req(vp.get("frameTimeMs", {}).get("LodMoth", {}).get("vendors"), "VendorPerf LodMoth")[0]
    n, lod2, lod1, lod0 = (int(x) for x in req(re.search(r"^(\d+) triangles (\d+) .* near (\d+) full (\d+)", line), "vendor line").groups())
    band = req(re.search(r"background (\d+)\D(\d+)K", cs), "background band")
    lo, hi = int(band.group(1)) * 1000, int(band.group(2)) * 1000
    per = re.search(r"Sef with clothes / Mara \| ([\d,]+) / ([\d,]+)", doc)
    avg1, avg2 = lod1 / n, lod2 / n
    measured = (f"{n} vendors: LOD1 avg {avg1:,.0f}, LOD2 avg {avg2:,.0f}, LOD0 per rig "
                f"{per.group(1) + ' / ' + per.group(2) if per else '?'}; Orso and porter triangle counts: none in repo")
    v = DISPROVED if avg1 > hi else UNKNOWN
    return Result("CH-14", "characters", v, measured, f"background band {lo:,}-{hi:,} at the LOD drawn at gameplay distance (LOD1 at the ~6 m stall view)",
                  [D + "VendorPerf.json", at(CHEATSHEET, cs, "Proposed NPC tiers"), at(DOC, doc, "Sef with clothes")],
                  "ASSUMPTION: bands are proposed, not owner-approved. LOD1 average above the band means at least one vendor is above it. Orso/porter UNKNOWN.")


# Player-visible sinks. Notice, Prompt and Hint are the HUD text fields (BoroughVisit.inl draws R.Notice and
# Prompt, NinthBell.cpp draws B.Hint); Text and Wrap draw HUD text; Type letters a pitch sign.
SINK = re.compile(r"\b(Notice|Prompt|Hint)\s*(?:\+=|=(?!=))|\b(Text|Wrap|Type)\s*\(")
ENGINE_ENTRY = {"Tick", "DrawHUD", "BeginPlay", "EndPlay", "PostInitializeComponents", "SetupPlayerInputComponent", "NativeTick"}
CONTROL = {"if", "for", "while", "switch", "catch", "return", "sizeof", "else", "do"}


def _prev_word(b, i):
    j = i - 1
    while j >= 0 and b[j].isspace():
        j -= 1
    k = j
    while k >= 0 and (b[k].isalnum() or b[k] == "_"):
        k -= 1
    return b[k + 1:j + 1], (b[j] if j >= 0 else "")


def enclosing_function(b, pos):
    """Name of the innermost named function around pos (lambdas and control blocks are looked through), or None."""
    depth, i = 0, pos - 1
    while i >= 0:
        ch = b[i]
        if ch == "}":
            depth += 1
        elif ch == "{":
            if depth:
                depth -= 1
            else:
                k = max(b.rfind(";", 0, i), b.rfind("{", 0, i), b.rfind("}", 0, i))
                head = " ".join(b[k + 1:i].split())
                m = re.search(r"(?:^|[\s*&:>])(\w+)\s*\(([^\[\]]*)\)\s*((?:const|override|noexcept|\s)*)$", head)
                if m and m.group(1) not in CONTROL and not re.match(r"(if|for|while|switch|else|do)\b", head) and "[" not in head:
                    return m.group(1), "override" in m.group(3)
        i -= 1
    return None


def is_call(b, i):
    word, ch = _prev_word(b, i)
    if word:
        return word in ("return", "else")
    if ch == ":" and b[:i].rstrip().endswith("::"):
        return False
    return ch in ".>(),=!|&?:;{}+-/%<[" and not (ch in "&*" and not b[:i].rstrip().endswith("&&"))


def function_spans(b):
    """(open, close, name, override) of every named function body in b; lambdas and control blocks are not named."""
    spans, stack = [], []
    for i, ch in enumerate(b):
        if ch == "{":
            k = max(b.rfind(";", 0, i), b.rfind("{", 0, i), b.rfind("}", 0, i))
            head = " ".join(b[k + 1:i].split())
            m = re.search(r"(?:^|[\s*&:>])(\w+)\s*\(([^\[\]]*)\)\s*((?:const|override|noexcept|\s)*)$", head)
            named = m and m.group(1) not in CONTROL and not re.match(r"(if|for|while|switch|else|do)\b", head) and "[" not in head
            stack.append((i, m.group(1) if named else None, bool(named and "override" in m.group(3))))
        elif ch == "}" and stack:
            o, name, ov = stack.pop()
            if name:
                spans.append((o, i, name, ov))
    return sorted(spans)


def _innermost(spans, pos):
    best = None
    for o, c, name, ov in spans:
        if o > pos:
            break
        if o < pos < c:
            best = (o, c, name, ov)
    return best


def _in_scope_decl(b, lo, pos, name, value_only=False):
    """If name is declared as a local between lo and pos in a block that still encloses pos, the index where
    that block closes; else None. value_only: only a value object (not a reference or pointer) counts."""
    pat = r"(?:\b(?!return\b|else\b|new\b|delete\b)[\w:>]+\s*([&*]?)\s*|\}\s*)\b%s\b\s*(?=[;=,{(\[])" % re.escape(name)
    for m in re.finditer(pat, b[lo:pos]):
        if value_only and m.group(1):
            continue
        before = b[lo:lo + m.start()].rstrip()
        if before.endswith((".", "->", "::")):
            continue
        d, k = 0, lo + m.end()
        while k < len(b):
            d += {"{": 1, "}": -1}.get(b[k], 0)
            if d < 0:
                break
            k += 1
        if k > pos:
            return k
    return None


_FMT = re.compile(r"%(?!%)[-+ #0]*\d*(?:\.\d+)?[a-zA-Z]")


def shown(stmt, bare_stmt, a, z):
    """Whether the term stmt[a:z] reaches the displayed text: not a condition, comparison or predicate
    (Name.IsEmpty(), Name==X, Name?A:B) and, as a Printf argument, matched by a placeholder."""
    j = z
    while j < len(bare_stmt) and bare_stmt[j] in " )\t\n":
        j += 1
    if j < len(bare_stmt) and bare_stmt[j] not in ",;+:":
        return False
    i = a - 1
    while i >= 0 and bare_stmt[i] in " (*\t\n":
        i -= 1
    if i >= 0 and (bare_stmt[i] in "!<>" or bare_stmt[max(0, i - 1):i + 1] in ("==", "!=")):
        return False
    for m in re.finditer(r"\bPrintf\s*\(", bare_stmt[:a]):
        depth, k = 0, m.end() - 1
        while k < len(bare_stmt):
            depth += (bare_stmt[k] == "(") - (bare_stmt[k] == ")")
            k += 1
            if depth == 0:
                break
        if not (m.end() <= a and z <= k):
            continue
        args = split_top(bare_stmt[m.end():k - 1])
        offs, o = [], m.end()
        for x in args:
            offs.append(o)
            o += len(x) + 1
        idx = max(n for n, o in enumerate(offs) if o <= a)
        if idx > 0:
            fmt = "".join(re.findall(r'TEXT\("((?:\\.|[^"\\])*)"\)', stmt[offs[0]:offs[0] + len(args[0])]))
            if idx > len(_FMT.findall(fmt)):
                return False
    return True


def player_sinks(r):
    """Every reachable player-visible sink statement in Source/Torrid as (rel, line, sink, statement, bare statement).
    Comments and #if 0 are blanked. Not sinks: a declaration ('const bool Prompt='), an assignment to a local of
    the same name ('FString Notice; Notice=..') or to a field of a local value object ('FDbg Dbg; Dbg.Notice='),
    a store that the next statement overwrites, and a sink in a function that no engine entry point, override or
    bound function reaches through the call graph (a call only from itself or from dead code does not count)."""
    files = {rel: r.text(rel) for rel in r.glob(SRC + "*") if rel.endswith((".inl", ".cpp", ".h"))}
    # Code a shipping build compiles out (#if !UE_BUILD_SHIPPING, #if WITH_EDITOR) is not player-visible, nor is a
    # file that is only ever included from such a block (ServiceTest.inl, ReedRun.inl, ...).
    dead_if = r"0|false|" + DEV_ONLY
    live_inc = {m.group(1) for t in files.values() for m in re.finditer(r'^\s*#\s*include\s+"([^"]+)"', blank(t, dead_if=dead_if), re.M)}
    any_inc = {m.group(1) for t in files.values() for m in re.finditer(r'^\s*#\s*include\s+"([^"]+)"', t, re.M)}
    files = {rel: t for rel, t in files.items() if rel.split("/")[-1] in live_inc or rel.split("/")[-1] not in any_inc}
    code = {rel: blank(t, dead_if=dead_if) for rel, t in files.items()}
    bare = {rel: blank(t, strings=True, dead_if=dead_if) for rel, t in files.items()}
    spans = {rel: function_spans(b) for rel, b in bare.items()}
    edges, roots = {}, set(ENGINE_ENTRY)
    for rel, b in bare.items():
        roots |= {name for *_, name, ov in spans[rel] if ov}
        roots |= set(re.findall(r"&\s*\w+::(\w+)\b", b))
        for m in re.finditer(r"\b(\w+)\s*\(", b):
            if is_call(b, m.start()):
                fn = _innermost(spans[rel], m.start())
                if fn is None:
                    roots.add(m.group(1))
                elif fn[2] != m.group(1):
                    edges.setdefault(fn[2], set()).add(m.group(1))
    reach, todo = set(), list(roots)
    while todo:
        f = todo.pop()
        if f not in reach:
            reach.add(f)
            todo += edges.get(f, ())
    out = []
    for rel in files:
        c, b = code[rel], bare[rel]
        for m in SINK.finditer(b):
            word, _ = _prev_word(b, m.start())
            if word and word not in ("return", "else"):
                continue  # a declaration or a definition: 'const FString Notice=', 'void Text('
            if m.group(2) and not is_call(b, m.start()):
                continue
            depth, j = 0, m.end()
            while j < len(b) and not (b[j] == ";" and depth == 0):
                depth += (b[j] in "([{") - (b[j] in ")]}")
                j += 1
            fn = _innermost(spans[rel], m.start())
            if fn is not None and not (fn[3] or fn[2] in reach):
                continue
            lo = fn[0] if fn else 0
            if m.group(1):
                name = m.group(1)
                q = re.search(r"(\w+)\s*(?:\.|->)\s*$", b[max(0, m.start() - 80):m.start()])
                # A local of the sink's name (or a local value object holding the field) is drawn only if a
                # Text/Wrap/Type call reads it later in its scope, as BoroughHUD does with its local Prompt.
                local = q.group(1) if q else name
                scope = _in_scope_decl(b, lo, m.start(), local, value_only=bool(q))
                if scope is not None and not re.search(r"\b(?:Text|Wrap|Type)\s*\([^;]*\b%s\b" % re.escape(local), b[j:scope]):
                    continue
                target = (re.escape(q.group(1)) + r"\s*(?:\.|->)\s*" if q else "") + name
                if re.match(r"\s*%s\s*=(?!=)" % target, b[j + 1:]):
                    continue  # overwritten by the very next statement
            out.append((rel, c.count("\n", 0, m.start()) + 1, m.group(1) or m.group(2), c[m.start():j], b[m.start():j]))
    return out


def ch15(r):
    hits = []
    for rel in r.glob(SRC + "*"):
        if not rel.endswith((".inl", ".cpp", ".h")):
            continue
        txt = r.text(rel)
        for i, l in enumerate(txt.splitlines(), 1):
            for lit in re.findall(r'TEXT\("([^"]*)"\)', l):
                if "Orso" in lit:
                    kind = ("log" if "UE_LOG" in l else "asset path" if "/Game/" in lit
                            else "bench label" if rel.endswith("Benchmark.inl") else "other")
                    hits.append((rel, i, lit, kind))
    sinks = player_sinks(r)
    # Orso: a TEXT literal naming him inside a sink statement. Porter: her register name (the
    # PorterRegisterName() call or the PorterName field, outside string literals) inside a sink statement.
    # The name must reach the drawn text: not only feed a condition, comparison or predicate, and as a Printf
    # argument it needs a placeholder (shown()).
    player = [(rel, n, s) for rel, n, s, stmt, bare_ in sinks
              if any("Orso" in t.group(1) and shown(stmt, bare_, t.start(), t.end()) for t in re.finditer(r'TEXT\("([^"]*)"\)', stmt))]
    porter_player = [(rel, n, s) for rel, n, s, stmt, bare_ in sinks
                     if any(shown(stmt, bare_, t.start(), t.end()) for t in re.finditer(r"\bPorterRegisterName\s*\(\s*\)|\bPorterName\b", bare_))]
    porter_uses = []
    po = r.text(PORTER)
    for i, l in enumerate(po.splitlines(), 1):
        if "PorterName" in l and "FString PorterName" not in l:
            porter_uses.append((i, "log" if "UE_LOG" in l else "assign" if "PorterName=" in l else "other"))
    short = lambda xs: [f"{rel.split('/')[-1]}:{n} {s}" for rel, n, s in xs]
    measured = (f"'Orso' literals {len(hits)} ({', '.join(sorted({h[3] for h in hits}))}); in player-visible sinks {len(player)} {short(player)}; "
                f"porter register name in player-visible sinks {len(porter_player)} {short(porter_player)}; "
                f"Porter.inl name uses {[(i, k) for i, k in porter_uses]}")
    v = PROVED if player and porter_player else DISPROVED
    return Result("CH-15", "characters", v, measured, ">=1 player-visible string names Orso (and the porter)",
                  [SRC + "*.inl/.cpp/.h (sinks: Notice/Prompt/Hint assignments, Text/Wrap/Type calls)", at(PORTER, po, "PorterName=")],
                  "ASSUMPTION about 'named'. The sign 'Moth Salt Fish' carries the surname only. UE_LOG, comments, #if 0/false, "
                  "code compiled out of shipping (#if !UE_BUILD_SHIPPING, WITH_EDITOR), declarations, undrawn locals, fields of "
                  "local objects, stores the next statement overwrites, names used only in a condition or without a Printf "
                  "placeholder, and sinks no engine entry reaches through the call graph do not count. Names that reach a sign "
                  "only through a data table (Houses[]) are not traced, which can only under-count.")


# ---------------------------------------------------------------- environment

def en01(r):
    sp, m, po = r.text(SPINDLE), r.text(MOTH), r.text(PORTER)
    dp = body(sp, r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)")
    tail = req(dp.split("if(!Moth)return;", 1), "Moth tail")[-1]
    marks = {
        "stock": 'Stock(TEXT("S02")' in dp,
        "brass balance": "// Brass balance" in tail and "Stock(TEXT(\"S10\")" in tail,
        "brine decal": "M_Brine_Decal" in m,
        "salt decal": "M_Salt_Decal" in m,
        "swept walk + broom": "// The swept walk" in tail and "// Broom against the post" in tail,
        "patched valance": "Ochre patch sewn over a tear" in tail,
        "ice cart (not evening)": "DrawCart(P)" in po and "if(GMarketPhase==MarketEvening)return;" in po,
        "refuse basket": "refuse basket" in tail,
        "worn lip band": "front lip" in tail,
        "brine helper": "BuildHelper(*Stall,*B);" in m,
    }
    k = sum(marks.values())
    v = TESTED_ONLY if k == 10 else DISPROVED
    return Result("EN-01", "environment", v, f"elements in code {k}/10" + ("" if k == 10 else f"; missing {[a for a, b in marks.items() if not b]}"),
                  "10 of 10 at the Moth pitch (cart absent in evening by design)",
                  [at(SPINDLE, sp, "static void DressPitch"), at(MOTH, m, "void DressDecals"), at(PORTER, po, "static void DrawCart")],
                  "Code presence only; visible presence rests on MothMorning.webp and Bench*Orso*.webp stills. Only the Moth pitch is dressed.")


def moth_castings(dp):
    cond = req(re.search(r'if\(([^()]*)\)\s*Stock\(TEXT\("S02"\)', dp), "S02 condition").group(1)
    tail = dp.split("if(!Moth)return;", 1)[1]
    extra = len(re.findall(r"\bStock\(TEXT\(", tail))
    out = []
    for phase in range(3):
        n = sum(condition(cond, {"Moth": True, "Phase": phase, "MarketEvening": 2, "N": k}) for k in (-1, 0, 1))
        out.append(n + extra)
    return out


def condition(expr, env):
    """Evaluate a C++ disjunction of simple terms (!X, A<B, A==B, A!=B) without eval()."""
    def val(tok):
        tok = tok.strip()
        return int(tok) if re.fullmatch(r"-?\d+", tok) else env[tok]
    def term(t):
        t = t.strip()
        if t.startswith("!"):
            return not val(t[1:])
        m = req(re.fullmatch(r"(\w+)\s*(<=|>=|==|!=|<|>)\s*(-?\w+)", t), f"term {t!r}")
        a, op, b = val(m.group(1)), m.group(2), val(m.group(3))
        return {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b, "==": a == b, "!=": a != b}[op]
    return any(term(t) for t in expr.split("||"))


def en02(r):
    sp = r.text(SPINDLE)
    dp = body(sp, r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)")
    cast = moth_castings(dp)
    parcels = "if(Moth && Phase==MarketMorning)for(int J=0;J<3;++J)" in dp
    salt = "if(Moth && Phase==MarketEvening && N!=0)" in dp
    rec = ""
    if r.has(MOTHJSON):
        mj = r.json(MOTHJSON)
        got = {}
        for key, val in [("Midday", mj.get("dressing"))] + [(p, mj.get("phases", {}).get(p, {}).get("dressing")) for p in ("Morning", "Evening")]:
            if val:
                got[key] = int(re.search(r"castings (\d+)", val[0]).group(1))
        rec = f"; Moth.json castings {got}"
    ok = cast == [4, 4, 2] and parcels and salt
    return Result("EN-02", "environment", PROVED if ok else DISPROVED,
                  f"castings Morning/Midday/Evening {cast}; morning parcels {parcels}; evening salt heaps {salt}{rec}",
                  "castings 4 / 4 / 2 with parcels in the morning and salt in the evening",
                  [at(SPINDLE, sp, 'Stock(TEXT("S02")'), at(SPINDLE, sp, "if(!Moth)return;")])


def en03(r):
    m, mk = r.text(MOTH), r.text(MASKS)
    dd = body(m, r"void DressDecals\(const FSpindle& Stall,const FBrick& B\)")
    lays = len(re.findall(r"\bLay\((Brine|Salt),", dd))
    decal = "NewObject<UDecalComponent>" in dd
    size = int(req(re.search(r"^N=(\d+)", mk, re.M), "mask size").group(1))
    ok = lays == 4 and decal and size == 2048
    return Result("EN-03", "environment", TESTED_ONLY if ok else DISPROVED,
                  f"decal components {lays}; UDecalComponent {decal}; mask size {size}; added triangles 0 (decals)",
                  "4 deferred decal components, 2K masks, 0 added triangles",
                  [at(MOTH, m, "void DressDecals"), at(MASKS, mk, "N=")],
                  "Materials load at run time (code logs 'MOTH decals missing' otherwise); GPU cost unmeasured; DECAL_TABLE unfilled.")


def en05(r):
    m = r.text(MOTH)
    teeth = req(re.search(r"const int Teeth=I\?(\d+):(\d+);", m), "teeth")
    big, small = int(teeth.group(1)), int(teeth.group(2))
    ph = body(m, r"void PoseHelper\(\)")
    k0 = req(re.search(r"Helper\[0\]->SetRelativeTransform\(FTransform\(FQuat\(Z::ForwardVector,(-?)HelperTheta(?:\*([\d.]+))?\)", ph), "pinion pose")
    k1 = req(re.search(r"Helper\[1\]->SetRelativeTransform\(FTransform\(FQuat\(Z::ForwardVector,(-?)HelperTheta(?:\*([\d.]+))?\)", ph), "wheel pose")
    f = lambda g: (-1 if g.group(1) else 1) * (float(g.group(2)) if g.group(2) else 1.0)
    ratio = f(k1) / f(k0)
    writers = [l for l in m.splitlines() if re.search(r"\bHelperTheta\s*=(?!=)", l) and not l.strip().startswith("double ")]
    ok = ratio == -small / big and len(writers) == 1
    return Result("EN-05", "environment", PROVED if ok else DISPROVED,
                  f"wheel/pinion angle ratio {ratio:g}; teeth {small}/{big}; single writer of HelperTheta {len(writers) == 1}",
                  f"ratio exactly -{small}/{big} on every call, from one shaft angle",
                  [at(MOTH, m, "void PoseHelper()"), at(MOTH, m, "const int Teeth")])


_LITERAL = re.compile(r'"(?:\\.|[^"\\\n])*"')


def literal_groups(code):
    """The string literals of C++ text (comments already blanked) as the compiler joins them: adjacent literals ("a" "b",
    TEXT("a") TEXT("b"), TEXT("a" "b")) are one string. [(start, end, value)]."""
    out, last = [], None
    for m in _LITERAL.finditer(code):
        if last is not None and re.fullmatch(r"\s*(?:\)\s*TEXT\s*\(\s*)?", code[last.end():m.start()]):
            out[-1] = (out[-1][0], m.end(), out[-1][2] + m.group(0)[1:-1])
        else:
            out.append((m.start(), m.end(), m.group(0)[1:-1]))
        last = m
    return out


def joined_literals(code):
    return [v for _, _, v in literal_groups(code)]


def helper_loops(a):
    """Names of the loops MarketAudio.inl starts on the helper: StartLoop(TEXT(<joined literal>),Helper[..."""
    out = []
    for st, en, val in literal_groups(a):
        if re.search(r"\bStartLoop\s*\(\s*TEXT\s*\(\s*$", a[:st]) and re.match(r"\s*\)\s*,\s*Helper\s*\[", a[en:]):
            out.append(val)
    return out


# EN-16 as read by hand on e22c58a (comments blanked, whitespace removed): TurnHelper takes its pump, rest and shaft speed
# from GMarketPhase; InspectHelper shows the helper's duty for the phase; WorkBrineValve is G at the helper.
EN16_PINS = {r"void TurnHelper\(\)": "d1a12a6682ce1083", r"void InspectHelper\(\)": "55ed3b07d13db2bb",
             r"bool WorkBrineValve\(\)": "64361431969494fc"}
EN16_INSPECT = "if(!R.Watch&&InspectKey&&R.NearPitch()&&R.Helper.Num()==2&&R.LooksAt(R.Helper[1],1.9)){R.InspectHelper();returntrue;}"
EN16_VALVE = "if(Helper.Num()==2&&LooksAt(Helper[1],1.9))returnWorkBrineValve();"


def en16(r):
    m, a = blank(r.text(MOTH)), blank(r.text(AUDIO))
    th = body(m, r"void TurnHelper\(\)")
    # Round 5: the helper's loop is WorksMole. It is its own only if no other code names that sound. Round 5 (second
    # refuter): literals are read as the compiler joins them (TEXT("Works" "Mole") is "WorksMole", and hid the service
    # run's use), and a sound name can be built at run time (TEXT("Works")+Codes[K], a Printf): when any literal anywhere
    # under Source/ is a part (3+ characters) of the name, the name's being the helper's own cannot be established.
    own = helper_loops(a)
    req(len(own) == 1, "one helper loop")
    name = own[0]
    lits = {rel: joined_literals(blank(r.text(rel))) for rel in cpp_files(r)}
    others = sorted(rel for rel, ls in lits.items() if rel != AUDIO and name in ls)
    loops_here = sum(1 for st, en, val in literal_groups(a) if val == name and re.search(r"\bStartLoop\s*\(\s*TEXT\s*\(\s*$", a[:st]))
    shared = bool(others) or loops_here != 1 or lits.get(AUDIO, []).count(name) != 1 + len(re.findall(r'Loop\.Name\s*[!=]=\s*TEXT\("%s"\)' % re.escape(name), a))
    frags = sorted({(rel, piece) for rel, ls in lits.items() for lit in ls for piece in re.split(_FMT, lit)
                    if piece != name and len(piece) >= 3 and piece in name})
    config = [rel for rel in r.glob("Config/**/*") if name in r.text(rel)]
    run, vis = blank(r.text(RUN)), blank(r.text(VISIT))
    def opt_body(text, h):
        try:
            return body(text, h)
        except Unparsed:
            return None
    rp = re.sub(r"\s+", "", opt_body(run, r"bool ReadPitch\(\)") or "")
    bi = re.sub(r"\s+", "", opt_body(vis, r"bool ATidePawn::BoroughInput\(") or "")
    pinned = {h: (x := opt_body(m, h)) is not None and _fp(x) == fp for h, fp in EN16_PINS.items()}
    calls = len(re.findall(r"\bInspectHelper\s*\(", blank(r.text(VISIT), strings=True) + blank(r.text(RUN), strings=True)))
    # Each feature is present (the code as read on e22c58a), absent (what the feature needs is not in the code at all:
    # comments and string literals do not count) or unknown (changed code the gate has not re-read). Before, every
    # feature was a regular expression over raw text: a comment '// was GMarketPhase' kept the schedule, a commented-out
    # inspect call and the inspect prompt string kept the inspection view, and an early 'return;' went unseen.
    have = {
        "job": True if pinned[r"void TurnHelper\(\)"] and pinned[r"bool WorkBrineValve\(\)"] else None,
        "schedule": True if pinned[r"void TurnHelper\(\)"] else (False if not re.search(r"\bGMarketPhase\b|\bMarketClock\b", th) else None),
        "own sound": False if shared else (None if frags or config else True),
        "player interaction": True if EN16_VALVE in rp and pinned[r"bool WorkBrineValve\(\)"] else
                              (False if "WorkBrineValve()" not in rp and not re.search(r"\bHelper\b", bi) else None),
        "inspection view": True if EN16_INSPECT in bi and pinned[r"void InspectHelper\(\)"] else (False if not calls else None),
    }
    k = sum(x is True for x in have.values())
    v = PROVED if k == 5 else (DISPROVED if False in have.values() else UNKNOWN)
    miss = [f"the gate re-read for the helper's {x} (code changed from the e22c58a read)" for x, y in have.items() if y is None and x != "own sound"]
    if have["own sound"] is None:
        miss.append(f"a helper loop name no other code can build: literals that are parts of {name!r}: {[p for _, p in frags][:4]}"
                    + (f"; named in {config[:2]}" if config else ""))
    return Result("EN-16", "environment", v,
                  f"present {k}/5 {have}; helper loop {name}, also named in {others[:3]}"
                  + (f", started {loops_here} times in MarketAudio.inl" if loops_here != 1 else "")
                  + (f"; literals that are parts of the name {sorted({p for _, p in frags})[:4]}" if frags else ""),
                  "job, phase schedule, own sound, interaction, inspection view: 5/5",
                  [at(MOTH, r.text(MOTH), "void TurnHelper()"), at(AUDIO, r.text(AUDIO), "Helper[")] + [at(x, r.text(x), name) for x in others[:3]] + [VISIT, RUN],
                  "A sound is its own only by name: a redirector or a config mapping two names to one asset is not read.", missing=miss)


def en06(r):
    vd, st = r.text(VENDORS), r.json(D + "Street.json")
    sv = body(vd, r"void SeatVendors\(\)")
    skip = 'if(Item.Title.StartsWith(TEXT("Moth Salt Fish")))continue;' in sv
    lod = "B->LOD!=2" in sv
    turn = "Dt*140." in body(vd, r"void TendVendors\(\)")
    main = next((int(x.split()[3]) for x in st.get("markets", []) if x.startswith("-12 4 ")), None)
    seated = None
    if r.has(MOTHJSON):
        seated = int(re.match(r"(\d+)", r.json(MOTHJSON)["vendors"][0]).group(1))
    code_ok = skip and lod and turn and main is not None
    expected = main - 1 if main else None
    v = DISPROVED if not code_ok else (TESTED_ONLY if seated == expected == 15 else UNKNOWN)
    return Result("EN-06", "environment", v,
                  f"pitches on (-12,4) {main}; code seats every non-Moth pitch -> {expected}; recorded seated {seated}; turn 140 deg/s {turn}",
                  "15 of 15 on the main parcel", [at(VENDORS, vd, "Moth Salt Fish"), D + "Street.json", MOTHJSON],
                  "Vendor title goes to the log only. Pitches on (-12,3)/(-11,3) have no vendors (scope ambiguity). Seated count is from Moth.json (older module).")


def trade_stock(dp):
    seg = dp[dp.index("if(Kind==0)"):dp.index("// The tin measure rack")]
    parts = re.split(r"\belse if\(Kind==(\d)\)|\belse\s*\n", seg)
    branches = {0: re.findall(r'Stock\(TEXT\("(\w+)"\)', parts[0])}
    rest = [p for p in parts[1:] if p is not None]
    i = 0
    while i < len(rest):
        if rest[i].strip().isdigit():
            branches[int(rest[i])] = re.findall(r'Stock\(TEXT\("(\w+)"\)', rest[i + 1])
            i += 2
        else:
            branches[3] = re.findall(r'Stock\(TEXT\("(\w+)"\)', rest[i])
            i += 1
    seeded_ids = bool(re.search(r"Stock\((?!TEXT\()", seg))
    return branches, seeded_ids


def kind_branches(dp):
    """The four per-trade stock branches of DressPitch (dp already blanked): {0: text, 1: text, 2: text, 3: text}."""
    out, pos = {}, req(dp.find("if(Kind==0)") + 1, "if(Kind==0)") - 1
    for k, pat in enumerate((r"if\(Kind==0\)\s*\{", r"\s*else if\(Kind==1\)\s*\{", r"\s*else if\(Kind==2\)\s*\{", r"\s*else\s*\{")):
        m = req(re.compile(pat).match(dp, pos), f"stock branch {k}")
        out[k], pos = brace_body(dp, m.end() - 1)
    return out


# sha256[:16] of each stock branch with comments and all whitespace removed. Two code shapes are modelled, each
# transcribed exactly; any other branch text leaves EN-07 UNKNOWN until the model is re-derived from the new code.
# gate/r3 (186920d): each branch reads Plan=Plans[Layout] from the 12x3 table PLANS below; stock_plan() models it.
PLAN_CODE = {0: "87e949e1b34f97a0", 1: "7cdc6f00584b3991", 2: "4877702796fe4e25", 3: "ead66df3a2750f39"}
# Gate round 8 (3ababef): the same shape with the salt heap of the Kind==0 branch drawn by a local lambda, SaltHeap (three
# D.Flare tiers and six small P.Box crystals, no casting, no Stock, no return), called in exactly the two places the one
# D.Flare was: an evening Moth side tray (N!=0) and a non-Moth tray whose plan says 1 (Good==1), at the same centre, with
# the slot N as its only other argument. So every salt heap at slot N is the same drawing, and stock_plan() still models
# it as 'salt heap'. Only branch 0 changed; branches 1 to 3 are PLAN_CODE's.
PLAN_CODE_R8 = {**PLAN_CODE, 0: "6bda391fe675650a"}
# fix/all (2026-12-18): per-trade arithmetic on Layout (Odd, Heap, Best, Fill, Basin, Flip, Twin, Bell, Pick); stock_plan_r1().
PLAN_CODE_R1 = {0: "836d3411d973607d", 1: "b285f2992e845a87", 2: "dad61a5724806b0b", 3: "332d5c09349de6e1"}
# The Stock lambda both shapes share: a casting is SM_Vey_<ID>, so the ID names the goods. Hashed like the branches.
STOCK_CODE = "5260199b1bc177db"
# 'static const int Plans[12][3]' in DressPitch, as stock_plan() reads it. The source must hold exactly this table.
PLANS = ((0, 1, 2), (0, 0, 1), (1, 0, 2), (0, 2, 0), (0, 1, 1), (0, 0, 2),
         (1, 0, 1), (0, 2, 1), (0, 1, 0), (0, 2, 2), (2, 0, 2), (0, 0, 0))


def stock_plan(kind, layout):
    """Goods of a non-Moth pitch (Phase is Midday) per place, left to right in pitch-local X with Hand=+1,
    as (goods, scale). Transcribed from DressPitch on gate/r3: Plan=Plans[Layout], Layout=Pitch.Order%12;
    Twist only turns each piece. Goods that are not castings are named: salt heap, parcels, empty tray, crate."""
    plan = PLANS[layout]
    if kind == 0:  # X=N*.844, N=-1..1 reads Plan[N+1]: 0 fish S02 at 1.21-.12*N, 1 salt heap (D.Flare), 2 parcels
        return tuple(("S02", round(1.21 - .12 * n, 2)) if plan[n + 1] == 0 else ("salt heap", 1.0) if plan[n + 1] == 1
                     else ("parcels", 1.0) for n in (-1, 0, 1))
    if kind == 1:  # X=N*.81 reads Plan[N+1]: 0 pear S10 (the first from the left 1.97, later 1.6), 1 pitcher S03 1.32, 2 tray left empty
        out, best = [], True
        for n in (-1, 0, 1):
            g = plan[n + 1]
            if g == 0:
                out.append(("S10", 1.97 if best else 1.6))
                best = False
            else:
                out.append(("S03", 1.32) if g == 1 else ("empty tray", 1.0))
        return tuple(out)
    if kind == 2:  # Spot={Hand*.914,0,-Hand*.882}, N=0..2 reads Plan[N]: 0 basin S01 (1.48 at N==1, else 1.16),
        # 1 pitcher S03 (the first in N order 1.39, later 1.11), 2 straw crate (boxes and a flare)
        spot, large = {}, True
        for n in range(3):
            g = plan[n]
            if g == 0:
                spot[n] = ("S01", 1.48 if n == 1 else 1.16)
            elif g == 1:
                spot[n] = ("S03", 1.39 if large else 1.11)
                large = False
            else:
                spot[n] = ("crate", 1.0)
        return tuple(spot[i] for i in (2, 1, 0))  # X order with Hand=+1: -.882, 0, .914
    # Spot={-.815*Hand,0,Hand*.87}, N=0..2 reads Plan[N]: 0 bell S07 1.34, 1 saltbush S05 1.12, 2 cuttlefish S09 1.05
    return tuple(("S07", 1.34) if g == 0 else ("S05", 1.12) if g == 1 else ("S09", 1.05) for g in plan)


def moth_plans():
    """The Moth pitch's goods by phase from the Kind==0 branch alone (both shapes, pinned by PLAN_CODE): Fish=Moth||...,
    so every tray holds fish; the morning adds parcels to each tray; in the evening only the centre fish stays, salt on
    the others. Goods the Moth-only tail adds (moth_tail) are joined to these in en07."""
    return {"morning": (("S02+parcels", 1.33), ("S02+parcels", 1.21), ("S02+parcels", 1.09)),
            "midday": (("S02", 1.33), ("S02", 1.21), ("S02", 1.09)),
            "evening": (("salt heap", 1.0), ("S02", 1.21), ("salt heap", 1.0))}


# sha256[:16] of DressPitch's Moth-only tail (from the top-level 'if(!Moth)return;' to the end of the body, comments
# blanked, all whitespace removed), with the tray goods moth_tail() must read from it. Each tail was read by hand. Any
# other tail leaves EN-07 UNKNOWN until moth_tail() is re-derived, so an edit cannot add, move or hide goods unseen.
MOTH_TAIL_CODE = {
    "52a68678a5d75430": ("36b026d", ()),
    "6ff6e405e4dcdce4": ("gate/r3 186920d", ()),
    "d4fb72b247055147": ("a68737b", ("salt cod",)),
}
# The one tail loop read as goods: 'for(int K=0;K<N-Phase;++K){const double ..;P.Box(..);P.Quad(..);}' (whitespace removed).
_COD = re.compile(r"for\(int(\w+)=0;\1<(\d+)-Phase;\+\+\1\)\{constdouble([^;{}]+);((?:P\.(?:Box|Quad)\([^;]*\);)+)\}")


def _mod_ternary(expr, var, value):
    """'(K%2?a:b)' with the loop variable K known: the branch it takes. Other ternaries stay and cexpr refuses them."""
    def pick(m):
        return "(" + (m.group(3) if int(value) % int(m.group(2)) else m.group(4)) + ")"
    return re.sub(r"\((%s)%%(\d+)\?([^:()?]+):([^:()?]+)\)" % re.escape(var), pick, expr)


def moth_tail(code, dpb):
    """The goods the Moth-only tail lays in the trays, by phase: {"morning": {slot: [goods]}, ...}, slot 0..2 left to
    right like moth_plans(), and the reasons any candidate item did not count. code is Spindle.inl blanked; dpb is
    DressPitch's body in it. Unparsed unless the tail is one whose fingerprint is in MOTH_TAIL_CODE and parses to the
    goods recorded there.

    An item counts in a phase only if, for every piece the loop draws in that phase: it is drawn at all (N-Phase >= 1);
    it is a P.Box or P.Quad whose two largest extents are at least MIN_LINK (a Quad also has a non-zero normal, as
    FPen::Quad requires to draw it); its lowest point is at or above the tray top (Tray's Spun, Tall+0.061 for the fish
    trade); and its footprint lies within the centre tray's radius. The loop must be a top-level statement of the tail
    with nothing before it in the tail that returns, jumps or changes the pen's basis, so it is drawn whenever the
    stock is (the same Near gate) for the Moth pitch."""
    cuts = [m for m in re.finditer(r"\bif\(!Moth\)return;", dpb) if depth_at(dpb, m.start()) == 0]
    req(len(cuts) == 1 and len(re.findall(r"\bif\s*\(\s*!\s*Moth\s*\)", dpb)) == 1, "one top-level if(!Moth)return;")
    tail = dpb[cuts[0].start():]
    fp = hashlib.sha256(re.sub(r"\s+", "", tail).encode()).hexdigest()[:16]
    req(fp in MOTH_TAIL_CODE, f"Moth tail {fp} is not one the gate has read (re-derive moth_tail)")
    shape, expect = MOTH_TAIL_CODE[fp]
    enum = req(re.search(r"\benum EMarketPhase\s*\{([^}]*)\};", code), "enum EMarketPhase")
    names = [x.strip() for x in enum.group(1).split(",") if x.strip()]
    req(names == ["MarketMorning", "MarketMidday", "MarketEvening"], "phases Morning=0, Midday=1, Evening=2")
    phases = {n[len("Market"):].lower(): i for i, n in enumerate(names)}
    tray = req(re.search(r"autoTray=\[&\]\(doubleX,doubleR,uint32C\)\{D\.Spun\(\{X,0,Tall\},\{X,0,Tall\+([\d.]+)\},R\*[\d.]+,R,C,\d+\);",
                         re.sub(r"\s+", "", dpb)), "Tray: a Spun from Tall to its top")
    top = float(tray.group(1))
    k0 = kind_branches(dpb)[0]
    slot = req(re.search(r"\bTray\(N\*([\d.]+),([\d.]+),0x[0-9a-fA-F]+\);", k0), "fish trays at N*pitch, radius")
    req("for(int N=-1;N<=1;++N)" in k0, "three fish trays, N=-1..1")
    radius = float(slot.group(2))  # the centre tray (N=0) sits at X=0
    env0 = {"Tall": num(r"\bconst double Tall=Kind==0\?([\d.]+):", dpb, "Tall for the salt fish")}
    goods = {ph: {} for ph in phases}
    why, found = [], []
    for _, st in top_statements(tail[len("if(!Moth)return;"):]):
        flat = re.sub(r"\s+", "", st)
        m = _COD.fullmatch(flat)
        if not m:
            # Anything before an item that leaves, jumps or moves the pen makes the item conditional or misplaced.
            if re.search(r"\b(?:return|goto|throw|break|continue|longjmp|exit)\b|\bBasis\s*\(", flat):
                break
            continue
        var, n0, decl, calls = m.group(1), int(m.group(2)), m.group(3), m.group(4)
        found.append("salt cod")
        for ph, p in phases.items():
            count = n0 - p
            if count < 1:
                why.append(f"salt cod not drawn in the {ph} ({n0}-Phase = {count})")
                continue
            ok = True
            for k in range(count):
                env = dict(env0, **{var: k})
                for part in split_top(decl):
                    nm, ex = part.split("=", 1)
                    env[nm] = cexpr(_mod_ternary(ex, var, k), env)
                for c in re.finditer(r"P\.(Box|Quad)\(([^;]*)\);", calls):
                    args = split_top(c.group(2))
                    if c.group(1) == "Box":
                        x, y, h, w, d, t = (cexpr(_mod_ternary(a, var, k), env) for a in args[:6])
                        pts, dims, low = [(x + sx * w / 2, y + sy * d / 2) for sx in (-1, 1) for sy in (-1, 1)], (w, d, t), h - t / 2
                        flat_ok = min(w, d, t) > 0
                    else:
                        q = [[cexpr(_mod_ternary(v, var, k), env) for v in split_top(a.strip()[1:-1])] for a in args[:4]]
                        req(all(len(v) == 3 for v in q), "Quad corners")
                        u = [q[1][i] - q[0][i] for i in range(3)]
                        v_ = [q[2][i] - q[0][i] for i in range(3)]
                        nrm = (u[1] * v_[2] - u[2] * v_[1], u[2] * v_[0] - u[0] * v_[2], u[0] * v_[1] - u[1] * v_[0])
                        pts = [(a[0], a[1]) for a in q]
                        dims = tuple(max(a[i] for a in q) - min(a[i] for a in q) for i in range(3))
                        low, flat_ok = min(a[2] for a in q), sum(c_ * c_ for c_ in nrm) > 1e-12
                    if not flat_ok or sorted(dims)[-2] < MIN_LINK:
                        ok = False
                        why.append(f"salt cod piece {c.group(1)} K={k} in the {ph} is degenerate {tuple(round(z, 3) for z in dims)}")
                    if low < env0["Tall"] + top - 1e-9:
                        ok = False
                        why.append(f"salt cod piece {c.group(1)} K={k} in the {ph} sits {env0['Tall'] + top - low:.3f} m below the tray top")
                    if any(math.hypot(px, py) > radius + 1e-9 for px, py in pts):
                        ok = False
                        why.append(f"salt cod piece {c.group(1)} K={k} in the {ph} reaches outside the centre tray (r {radius:g} m)")
            if ok:
                goods[ph].setdefault(1, []).append("salt cod")
    req(tuple(found) == expect, f"Moth tail {shape}: parsed tray goods {found} differ from the recorded {list(expect)}")
    return shape, goods, why


def stock_plan_r1(kind, layout):
    """The fix/all shape (PLAN_CODE_R1): goods per slot, left to right with Hand=+1, as (goods, scale)."""
    L = layout
    if kind == 0:  # Odd=Layout%3-1; Heap=Layout/3%2==0; Fish=(Layout<6)==(N!=Odd); salt heap or parcels on the others
        odd, heap = L % 3 - 1, (L // 3) % 2 == 0
        return tuple(("S02", round(1.21 - .12 * n, 2)) if (L < 6) == (n != odd) else ("salt heap" if heap else "parcels", 1.0)
                     for n in (-1, 0, 1))
    if kind == 1:  # Best=Layout%3-1, Fill=Layout/3; best pear S10 1.97; Pitcher=Fill==2||(Fill<2&&(Slot==0)==(Fill==0))
        best, fill, slot, out = L % 3 - 1, L // 3, 0, []
        for n in (-1, 0, 1):
            if n == best:
                out.append(("S10", 1.97))
                continue
            pitcher = fill == 2 or (fill < 2 and (slot == 0) == (fill == 0))
            slot += 1
            out.append(("S03", 1.32) if pitcher else ("S10", 1.6))
        return tuple(out)
    spot = {}
    if kind == 2:  # Spot={Hand*.914,0,-Hand*.882}; Basin=Layout%3; Flip=Layout/3%2==1; Twin=Layout>=6
        basin, flip, twin = L % 3, (L // 3) % 2 == 1, L >= 6
        spot[(basin + (2 if flip else 1)) % 3] = ("S03", 1.39)
        spot[basin] = ("S01", 1.48 if basin == 1 else 1.16)
        spot[(basin + (1 if flip else 2)) % 3] = ("S01", 1.02) if twin else ("S03", 1.11)
        return tuple(spot[i] for i in (2, 1, 0))  # X order with Hand=+1: -.882, 0, .914
    bell, pick = L % 3, L // 3  # Spot={-.815*Hand,0,Hand*.87}; Fore=Pick%2; Aft=Pick%3==0?1:0; Pair={S05,S09}
    fore, aft, pair, grow = pick % 2, 1 if pick % 3 == 0 else 0, ("S05", "S09"), (1.12, 1.05)
    spot[bell] = ("S07", 1.34)
    spot[(bell + 1) % 3] = (pair[fore], grow[fore])
    spot[(bell + 2) % 3] = (pair[aft], grow[aft])
    return tuple(spot[i] for i in (0, 1, 2))


def plan_strict(plan):
    """The contract's reading: goods by casting in place; scale and twist ignored; a mirror image is the same plan."""
    ids = tuple(g for g, _ in plan)
    return min(ids, ids[::-1])


CHARTER_PITCHES = 34  # OldChimesContract.json EN-07 domain: "All 34 charter pitches"


def charter_orders(r, sp):
    """Register orders per trade for the 34 charter pitches, read from SpindleRows and Street.json counts.
    Returns ({trade: guaranteed orders}, {trade: possible orders}, main fish orders, counts)."""
    rows = re.sub(r"\s+", "", body(sp, r"static void SpindleRows\("))
    for line in ("constboolMain=ParcelI==-12&&ParcelJ==4;", "constboolChartered=Main||(ParcelJ==3&&(ParcelI==-12||ParcelI==-11));",
                 "constintSerial=Taken.Num();", "constintTrade=(Salt%4+Serial)%4;",
                 "for(constauto&Other:Block.Pitches)if(Other.Trade==Trade)++Entry;", "FSpindleLease{Room.Mid,U,Trade,Seed,Sign,Entry};",
                 "Block.Pitches.Add(Lease);"):
        req(line in rows, f"SpindleRows: {line}")
    lim = req(re.search(r"constintLimit=Main\?(\d+):Chartered\?(\d+):", rows), "permit limits")
    base = req(re.search(r"intEntry=Main\?(\d+):Chartered\?\(ParcelI==-12\?(\d+):(\d+)\):", rows), "register bases")
    bo = re.sub(r"\s+", "", blank(r.text(BOROUGH)))
    req("structFSpindle{VCentre,Axis;intTrade,Seed;FStringTitle;intOrder=0;};" in bo, "FSpindle field order")
    adds = sum(len(re.findall(r"\bPitches\.(?:Add|Emplace|Insert|Append)\w*\(", blank(r.text(rel))))
               for rel in r.glob(SRC + "*") if rel.endswith((".inl", ".cpp", ".h")))
    req(adds == 1, "Block.Pitches filled only by SpindleRows")
    counts = {}
    for x in r.json(D + "Street.json").get("markets", []):
        m = re.match(r"(-?\d+) (-?\d+) pitches (\d+)", x)
        if m:
            counts[(int(m.group(1)), int(m.group(2)))] = int(m.group(3))
    parcels = {(-12, 4): (int(base.group(1)), int(lim.group(1))), (-12, 3): (int(base.group(2)), int(lim.group(2))),
               (-11, 3): (int(base.group(3)), int(lim.group(2)))}
    req(all(k in counts and counts[k] <= parcels[k][1] for k in parcels), "Street.json charter pitch counts")
    sure, maybe = {t: [] for t in range(4)}, {t: [] for t in range(4)}
    for k, (b0, _) in parcels.items():
        n = counts[k]
        for t in range(4):  # Trade=(Salt%4+Serial)%4: each trade holds n//4 or n//4+1 of n permits, numbered from the base
            sure[t] += range(b0, b0 + n // 4)
            maybe[t] += range(b0, b0 + -(-n // 4))
    main_fish = list(range(parcels[(-12, 4)][0], parcels[(-12, 4)][0] + -(-counts[(-12, 4)] // 4)))
    return sure, maybe, main_fish, {k: counts[k] for k in parcels}


DRESS = r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)"


def plans_table(dpb):
    """gate/r3 shape: the Plans table, Layout and Plan declared together and read only by the stock branches.
    Returns the table as parsed. Anything else is Unparsed, so the model never reads a table the code does not use."""
    flat = re.sub(r"\s+", "", dpb)
    m = req(re.search(r"staticconstintPlans\[12\]\[3\]=\{((?:\{-?\d+,-?\d+,-?\d+\},?){12})\};", flat), "static const int Plans[12][3]")
    table = tuple(tuple(int(x) for x in row) for row in re.findall(r"\{(-?\d+),(-?\d+),(-?\d+)\}", m.group(1)))
    # Declared at the body's top level and followed at once by Layout, Plan and the stock branches: no return, scope
    # or condition between the table and its use, and no second Plans (say a live one in another #if branch).
    req(flat[m.end():].startswith("constintLayout=Pitch.Order%12;constint*Plan=Plans[Layout];if(Kind==0){"),
        "Plans, Layout, Plan and the stock branches in sequence")
    decl = req(re.search(r"\bstatic\s+const\s+int\s+Plans\b", dpb), "Plans declaration")
    req(depth_at(dpb, decl.start()) == 0, "Plans at DressPitch top level")
    req(len(re.findall(r"\bPlans\b", dpb)) == 2, "Plans declared once and read once (Plans[Layout])")
    return table


# ---------------------------------------------------------------- round 4 hardening: what the compiler sees


def cpp_files(r):
    """Every C++ file under Source/ (any depth): .h, .hpp, .inl, .cpp."""
    return [rel for rel in r.glob("Source/**/*") if rel.endswith((".h", ".hpp", ".inl", ".cpp"))]


def uncomment(text):
    """Comments blanked, every preprocessor branch kept (blank() with no branch taken as dead)."""
    return blank(text, dead_if=r"(?!)")


_DIRECTIVE = re.compile(r"^[ \t]*#[ \t]*(\w*)(.*)$", re.M)


def cond_depth(text, pos):
    """How many #if/#ifdef/#ifndef blocks are open at pos (text already uncommented)."""
    depth = 0
    for m in _DIRECTIVE.finditer(text, 0, pos):
        if m.group(1) in ("if", "ifdef", "ifndef"):
            depth += 1
        elif m.group(1) == "endif":
            depth -= 1
    return depth


# The files whose code the EN-07 and SY-09 models read. None of them may hold a preprocessor directive, and each is
# included exactly once, outside any #if, so the code the gate reads is the code the compiler builds.
MODELLED_INL = (SPINDLE, MOTH, PORTER)


def macro_names(r):
    """Every macro name #defined or #undefined anywhere under Source/ (dead #if branches included: the gate does not
    decide which branch is built), and every name a *.Build.cs / *.Target.cs passes as a preprocessor definition."""
    names = set()
    for rel in cpp_files(r):
        names |= set(re.findall(r"^[ \t]*#[ \t]*(?:define|undef)[ \t]+(\w+)", uncomment(r.text(rel)), re.M))
    for rel in r.glob("Source/**/*.cs"):
        for line in r.text(rel).splitlines():
            if "Definitions" in line:
                names |= {m for m in re.findall(r'"([A-Za-z_]\w*)', line)}
    return names


def preproc_guard(r):
    """Round 4. The gate read DressPitch and the porter's code as written, but '#ifdef NEVER' (or '#if defined(X)',
    '#if !1', ...) around a modelled body, with an '#else' the compiler takes, made it model code that is never built.
    So: the modelled files hold no directive at all, and each (and SpindleRun.inl, which includes two of them) is
    included once, outside any #if."""
    for rel in MODELLED_INL:
        d = [m.group(0).strip() for m in _DIRECTIVE.finditer(uncomment(r.text(rel)))]
        req(not d, f"{rel} holds no preprocessor directive ({d[:2]})")
    files = {rel: uncomment(r.text(rel)) for rel in cpp_files(r)}
    for name in [x.rsplit("/", 1)[1] for x in MODELLED_INL] + [RUN.rsplit("/", 1)[1]]:
        inc = [(rel, m.start()) for rel, t in files.items()
               for m in re.finditer(r'^[ \t]*#[ \t]*include[ \t]*[<"](?:[^">\n]*/)?%s[">]' % re.escape(name), t, re.M)]
        req(len(inc) == 1 and cond_depth(files[inc[0][0]], inc[0][1]) == 0, f"{name} included once, outside any #if ({len(inc)})")
    computed = [rel for rel, t in files.items() if re.search(r'^[ \t]*#[ \t]*include[ \t]*[^<"\s]', t, re.M)]
    req(not computed, f"no computed #include ({computed[:2]})")
    run = [m.group(0).strip() for m in _DIRECTIVE.finditer(files[RUN]) if m.group(1) != "include"]
    req(cond_depth(files[RUN], len(files[RUN])) == 0 and all(x.startswith("#if !UE_BUILD_SHIPPING") or x == "#endif" for x in run),
        "SpindleRun.inl: only its include lines and balanced '#if !UE_BUILD_SHIPPING' blocks")


def _fp(text):
    return hashlib.sha256(re.sub(r"\s+", "", text).encode()).hexdigest()[:16]


# When the Moth plan counts procedural tray goods (the a68737b salt cod), the proof rests on more than the tail: on the
# rest of DressPitch (nothing may move the pen's basis, Alt, Contour or the phase before the tail), on SpindleRows
# after the call (nothing may drop the faces DressPitch drew), and on FPen and FBatch (Box, Quad, World, Map, Finish:
# nothing may skip a colour, a style or a height). Each is pinned by its fingerprint (comments blanked, whitespace
# removed), read by hand on a68737b. Any edit leaves EN-07 UNKNOWN until it is read again.
# Gate round 8 (3ababef): DressPitch's only change is the salt heap of the Kind==0 branch, now the local lambda SaltHeap:
# three D.Flare and six P.Box calls at literal heights and places, writing only its own locals (HeapA, HeapR, J), with no
# basis, Alt, Contour or phase change and no return. Read by hand on a9dbfca and accepted beside the a68737b print.
COD_PINS = {
    "DressPitch": ("d660ab7304309b7d", "e74e93040afcaa9b"),
    "SpindleRows": ("076c3eb3a4f5fac3",),
    "FPen": ("edbef8f2edeb500d",),
    "FBatch": ("a282827235318b1e",),
}
# Every place in Source/ that can change or remove geometry already in a pen's batches, or write memory by address:
# FBatch members not just read, counted or added to (Points, Normals, Indices, UV, Surface, Light, Colors, Tangents);
# a '.B' / '->B' batch array used other than as B[i].Member; raw memory calls and pointer offsets. On a68737b these are
# 121 statements (mesh uploads, UV/normal fixes on freshly added vertices, unrelated J.B / V.B vectors, file readers),
# pinned as one fingerprint with per-file counts. Any added or changed one leaves EN-07 (with the cod) and SY-09 UNKNOWN.
# a233e44 (main 12ca28f's procedural steam, TidePcm::Synthesize) adds 5, read by hand there: four FMemory::Memcpy into
# the RIFF header of Out (offsets 0, 4, 8 and 40; 4 + 4 + 32 + 4 bytes, all below HeaderBytes 44) and one int16 view
# of Out past the header, written at [2I] and [2I+1] for I < Frames, after Out.SetNumUninitialized(HeaderBytes + Frames *
# FrameBytes). Every write lands in Out's own buffer: harmless PCM writes. 126 statements (17 raw memory) from a233e44.
# Both readings are accepted, each by its exact fingerprint and per-file counts (the earlier one is the source as it
# stood before the steam; a tree matching it is exactly what was read then).
# The pin is a reading of the source as a program, so every C++ file's braces must balance (comments, strings and
# characters blanked): a file that does not is not a program, and its statements are not read as one.
_BATCH_MEMBER = r"(?:\.|->)\s*(?:Points|Normals|Indices|UV|Surface|Light|Colors|Tangents)\b"
_BATCH_SAFE = (r"\s*(?:\.\s*(?:Num|Add|Emplace|AddUnique|Reserve|IsEmpty|IsValidIndex|Append)\s*\(|"
               r"\[[^\]\[]*\](?!\s*(?:[-+*/%&|^]?=(?!=)|\+\+|--)))")
_BATCH_ARRAY = (r"(?:\.|->)\s*B\s*\[[^\]]*\]\s*(?:=(?!=)|\.\s*(?!Points|Normals|Indices|UV|Surface|Light|Colors|Tangents)\w+)"
                r"|(?:\.|->)\s*B\s*[;,)+\-]")
_RAW_MEMORY = (r"FMemory::Mem\w+|\bmem(?:set|cpy|move)\b|reinterpret_cast|\bstd::(?:fill|copy)\w*|"
               r"\(\s*&\s*[\w.>-]+\s*\)\s*\[|(?<![&\w)\]])&\s*[\w.>-]+\s*[-+]\s*\w|"
               r"\(\s*[\w:<>]+\s*\*+\s*\)\s*(?:this\b|&)|static_cast\s*<[^<>;]*\*\s*>\s*\(\s*(?:this\b|&)|"
               # Refuter round 7: any C-style pointer cast and any const_cast (none in Source/ on a68737b or a233e44).
               r"\(\s*(?:const\s+)?[\w:<>]+(?:\s+const)?\s*\*+\s*\)\s*[\w(*]|\bconst_cast\s*<")
GEOMETRY_SITES = ("7bb659fc5faeff57", {SRC + k: n for k, n in {
    "AshMarket.inl": 3,
    "Borough.cpp": 9,
    "BoroughAllotment.inl": 8,
    "BoroughCaseStock.inl": 14,
    "BoroughFacades.inl": 3,
    "BoroughRoomCraft.inl": 5,
    "BoroughRooms.inl": 5,
    "BoroughWalkers.inl": 2,
    "Citizens.cpp": 1,
    "CopperCoachRun.inl": 1,
    "Figures.cpp": 1,
    "HarbourLife.cpp": 4,
    "Optics.cpp": 1,
    "Rounds.cpp": 3,
    "ServiceChassis.inl": 14,
    "ServiceRoutes.inl": 8,
    "ServiceRun.inl": 9,
    "ServiceTest.inl": 2,
    "Spindle.inl": 1,
    "TideAudio.cpp": 12,
    "WellMeter.inl": 9,
    "WorksTrain.inl": 11,
}.items()})


# The raw memory sites alone (SY-09: a counter can be reset through a neighbouring field's address).
MEMORY_SITES = ("6607505980df0aaf", {SRC + "AshMarket.inl": 3, SRC + "BoroughCaseStock.inl": 1, SRC + "Figures.cpp": 1, SRC + "TideAudio.cpp": 12})
# The a68737b readings (TideAudio.cpp 7 before the procedural steam).
GEOMETRY_SITES_A68737B = ("b15722287686c1fa", {**GEOMETRY_SITES[1], SRC + "TideAudio.cpp": 7})
MEMORY_SITES_A68737B = ("33159adb7694532e", {**MEMORY_SITES[1], SRC + "TideAudio.cpp": 7})
# Gate round 9: main 20b769d's rain score ("The Measure of Rain"), merged at 6abd9dc and read by hand on d5d6cd4. It adds
# three sites, each read in full with the code around it:
#   RainScore.h WordAt: std::memcpy(&Value,Data,4) writes the 4 bytes of a local uint32_t, its exact size.
#   RainScore.h Player::MixTrack: std::memcpy(Pair,Data+4*F,4) writes a local int16_t Pair[2], its exact size.
#   TideAudio.cpp FTideOrchestra::Fill: reinterpret_cast<const uint8*>(Buffer) is a read-only view of the local
#     int16 Buffer[2048] handed to QueueAudio for Count*4 bytes, Count <= 1024: within Buffer.
# The reads behind them stay inside the bank: Player::Open refuses a bank unless the page directory numbers its blocks
# 1..Pages in order and Pages*4*Page equals the PCM payload between the 12-byte header and the directory, so every
# Block-1 is a whole page inside it, and a track's directory index Index+(Cursor/Page)*Desks+D stays below its own
# entries because Cursor < Frames. Writes the pattern does not match were read too: Render writes Frames*2 int16 to
# Output (Fill passes Count <= 1024 into Buffer[2048]); MixTrack adds into the local float Stereo[2*64] at most 64
# frames, advancing Out by 2*N for N frames; Arrange indexes Places[Area] with Area < 6, Waves[Flight-1] with Flight 1..3
# (two bits), and Music[C], Stem[D] below Count and Desks. Every write lands in a local, in FTideOrchestra (held alive by
# the procedural wave's lambda) or in UTideAudio's own new members (Orchestra, TrialVoice, Flight, bConversationPage);
# the game thread hands the scene over in one std::atomic word. None reaches porter, cart, collision or pen state.
# Accepted beside the earlier readings: 129 statements (20 raw memory), RainScore.h 2 and TideAudio.cpp 13.
GEOMETRY_SITES_RAIN = ("4ef85d6f3a43e6cc", {**GEOMETRY_SITES[1], SRC + "RainScore.h": 2, SRC + "TideAudio.cpp": 13})
MEMORY_SITES_RAIN = ("64ef3b57daa79ece", {**MEMORY_SITES[1], SRC + "RainScore.h": 2, SRC + "TideAudio.cpp": 13})


def geometry_sites(r, memory_only=False):
    """The pinned sites above: [(file, statement)], whitespace removed, sorted. memory_only: raw memory sites alone."""
    out = []
    for rel in cpp_files(r):
        t = uncomment(r.text(rel))

        def stmt(m):
            a = max(t.rfind(";", 0, m.start()), t.rfind("{", 0, m.start()), t.rfind("}", 0, m.start())) + 1
            b = t.find(";", m.end())
            return re.sub(r"\s+", "", t[a:len(t) if b < 0 else b])
        if not memory_only:
            out += [(rel, stmt(m)) for m in re.finditer(_BATCH_MEMBER, t) if not re.match(_BATCH_SAFE, t[m.end():])]
            out += [(rel, stmt(m)) for m in re.finditer(_BATCH_ARRAY, t)]
        out += [(rel, stmt(m)) for m in re.finditer(_RAW_MEMORY, t)]
    return sorted(out)


def unbalanced_braces(r):
    """C++ files whose braces do not balance once comments, strings and characters are blanked: [(file, surplus)]."""
    out = []
    for rel in cpp_files(r):
        t = re.sub(r"'(?:\\.|[^'\\\n])'", "' '", blank(r.text(rel), strings=True))
        if t.count("{") != t.count("}"):
            out.append((rel, t.count("{") - t.count("}")))
    return out


def require_geometry_sites(r, why, memory_only=False):
    bad = unbalanced_braces(r)
    req(not bad, f"{why}: braces do not balance in {bad[:4]} (the source as committed is not a program, so its statements "
        "that can write memory by address cannot be read as the program's; fix the file)")
    sites = geometry_sites(r, memory_only)
    fp = hashlib.sha256("\n".join(f"{a}\t{b}" for a, b in sites).encode()).hexdigest()[:16]
    per = collections.Counter(a for a, _ in sites)
    readings = ((MEMORY_SITES_RAIN, MEMORY_SITES, MEMORY_SITES_A68737B) if memory_only
                else (GEOMETRY_SITES_RAIN, GEOMETRY_SITES, GEOMETRY_SITES_A68737B))
    if any(fp == p[0] and dict(per) == p[1] for p in readings):
        return
    want = readings[0][1]
    changed = sorted(k for k in set(per) | set(want) if per.get(k, 0) != want.get(k, 0))
    req(False, f"{why}: the statements that can {'' if memory_only else 'change pen geometry or '}write memory by address differ "
        f"from the {sum(want.values())} read on d5d6cd4 (and earlier on a68737b and a233e44) (files {changed[:4] or 'same counts, changed text'}; re-read them)")


def market_phase_writes(r):
    """Round 4: GMarketPhase is only ever 0, 1 or 2. It is written in three places (its declaration, ReadMarketPhase and
    TurnMarket), each from a value that is one of the three phase names; every other use reads it."""
    req(re.search(r"\benum EMarketPhase\s*\{\s*MarketMorning\s*,\s*MarketMidday\s*,\s*MarketEvening\s*\}\s*;", blank(r.text(SPINDLE))),
        "enum EMarketPhase { MarketMorning, MarketMidday, MarketEvening }")
    writes, bad = [], []
    for rel in cpp_files(r):
        t = blank(r.text(rel), strings=True)
        for m in re.finditer(r"\bGMarketPhase\b", t):
            before = re.sub(r"\s+", "", t[max(0, m.start() - 40):m.start()])[-2:]
            after = re.sub(r"\s+", "", t[m.end():m.end() + 40])[:2]
            if re.match(r"=(?!=)", after):
                a = max(t.rfind(";", 0, m.start()), t.rfind("{", 0, m.start()), t.rfind("}", 0, m.start())) + 1
                writes.append(re.sub(r"\s+", " ", t[a:t.find(";", m.end())]).strip())
            elif not (re.search(r"(?:==|!=|[(\[?,:]|(?<![=!<>+\-*/%&|^])=)$", before) and re.match(r"(?:==|!=|[)\];:,])", after)):
                bad.append(f"{rel}: {re.sub(chr(92) + 's+', ' ', t[max(0, m.start() - 20):m.end() + 12])}")
    req(not bad, f"GMarketPhase only read outside its three writes ({bad[:2]})")
    req(sorted(writes) == ["GMarketPhase=Phase", "GMarketPhase=Phase", "static int GMarketPhase=MarketMidday"],
        f"GMarketPhase written only as read on a68737b ({writes[:3]})")
    mo = re.sub(r"\s+", "", blank(r.text(MOTH)))
    req("staticintReadMarketPhase(){FStringName;if(!FParse::Value(FCommandLine::Get(),TEXT(\"MarketPhase=\"),Name))return-1;"
        "constintPhase=Name.StartsWith(TEXT(\"Morn\"))?MarketMorning:Name.StartsWith(TEXT(\"Even\"))?MarketEvening:MarketMidday;"
        "GMarketPhase=Phase;returnPhase;}" in mo, "ReadMarketPhase sets a phase name")
    req("intMarketClock()const{if(MarketFixed>=0)returnMarketFixed;constdoubleDay=FMath::Fmod(FPlatformTime::Seconds()-MarketStart,MarketDay)/MarketDay;"
        "returnDay<1./3.?MarketMorning:Day<2./3.?MarketMidday:MarketEvening;}" in mo, "MarketClock returns MarketFixed or a phase name")
    req("voidTurnMarket(){constintPhase=MarketClock();if(Phase==GMarketPhase)return;GMarketPhase=Phase;" in mo, "TurnMarket sets MarketClock()")
    fixed = []
    for rel in cpp_files(r):
        t = blank(r.text(rel), strings=True)
        for m in re.finditer(r"\bMarketFixed\b", t):
            before = re.sub(r"\s+", "", t[max(0, m.start() - 40):m.start()])
            after = re.sub(r"\s+", "", t[m.end():m.end() + 40])
            if re.match(r"(?:[-+*/%&|^]?=(?!=)|\+\+|--)", after) or re.search(r"(?:\+\+|--|(?<![&\w)])&)$", before):
                fixed.append(re.sub(r"\s+", "", t[m.start():t.find(";", m.end())]))
    req(fixed == ["MarketFixed=ReadMarketPhase()"], f"MarketFixed set only from ReadMarketPhase ({fixed[:3]})")


def cod_pins(r, code, dpb):
    """Round 4: what the salt cod's proof rests on outside the tail. Unparsed unless all of it is as read on a68737b."""
    bo = blank(r.text(BOROUGH))
    req(len(re.findall(r"\bstruct\s+FPen\s*\{", bo)) == 1 and len(re.findall(r"\bstruct\s+FBatch\s*\{", bo)) == 1, "one FPen, one FBatch")
    bodies = {"DressPitch": dpb, "SpindleRows": body(code, r"static void SpindleRows\("),
              "FPen": body(bo, r"\bstruct\s+FPen\s*(?=\{)"), "FBatch": body(bo, r"\bstruct\s+FBatch\s*(?=\{)")}
    raw = uncomment(r.text(BOROUGH))
    for name in ("FPen", "FBatch"):
        at_ = re.search(r"\bstruct\s+%s\s*\{" % name, raw)
        end = brace_body(raw, raw.index("{", at_.start()))[1]
        req(cond_depth(raw, at_.start()) == 0 and not _DIRECTIVE.search(raw, at_.start(), end), f"{name} outside any #if, with no directive in it")
    changed = [k for k, t in bodies.items() if _fp(t) not in COD_PINS[k]]
    req(not changed, f"the salt cod is drawn through {changed}, changed since it was read (re-read the pen path before counting the cod)")
    market_phase_writes(r)
    require_geometry_sites(r, "the salt cod")


def en07(r):
    sp = r.text(SPINDLE)
    preproc_guard(r)
    dp = body(sp, DRESS)
    names = {0: "salt fish", 1: "pear houses", 2: "potters", 3: "instrument makers"}
    if "Pitch.Order" not in strip_code(dp):
        branches, seeded = trade_stock(dp)
        fixed = all(branches.get(k) for k in (1, 2, 3)) and not seeded
        measured = f"per-trade item sets {dict(sorted(branches.items()))}; IDs depend on seed: {seeded}"
        return Result("EN-07", "environment", DISPROVED if fixed else UNKNOWN, measured,
                      "same-trade pitches differ in item set or arrangement (not only twist/handedness)",
                      [at(SPINDLE, sp, "if(Kind==0)"), at(SPINDLE, sp, "else if(Kind==1)")],
                      "Counterexample: any two pear-house pitches carry the identical set " + str(branches.get(1)) +
                      ". ASSUMPTION: rotation/scale jitter is not a distinct layout.")
    code = blank(sp)
    dpb = body(code, DRESS)
    req(re.search(r"\bconst int Layout=Pitch\.Order%12;", dpb) and len(re.findall(r"\bLayout\s*=(?!=)", dpb)) == 1, "Layout=Pitch.Order%12")
    req("const int Kind=Pitch.Trade,Seed=Pitch.Seed;" in dpb and "const double Hand=Seed%2?-1.:1.;" in dpb, "Kind=Pitch.Trade, Hand=+-1")
    req("const bool Moth=Pitch.Title.StartsWith(TEXT(\"Moth Salt Fish\"));" in dpb and "const int Phase=Moth?GMarketPhase:MarketMidday;" in dpb,
        "non-Moth pitches dress at midday")
    # One DressPitch in the source, called with the lease just added to the block; no macro may rename anything it reads.
    srcs = {rel: blank(r.text(rel)) for rel in r.glob(SRC + "*") if rel.endswith((".inl", ".cpp", ".h"))}
    req(sum(len(re.findall(r"\bvoid\s+DressPitch\s*\(", t)) for t in srcs.values()) == 1, "one DressPitch definition")
    idents = set(re.findall(r"\b[A-Za-z_]\w*\b", dpb))
    macros = sorted(macro_names(r) & idents)
    req(not macros, f"no macro named like an identifier DressPitch reads ({macros[:3]})")
    # The castings a pitch shows are the Stock lambda's P.Exhibits.Add calls: nothing else in Spindle.inl touches
    # Exhibits, and nowhere in the source is an exhibit list changed except the brick's own component cleanup.
    req(len(re.findall(r"\bExhibits\b", blank(sp, strings=True))) == 1, "Spindle.inl touches Exhibits only in Stock")
    edits = [(rel, m.group(0)) for rel, t in srcs.items() for m in re.finditer(
        r"Exhibits\s*(?:\[[^\]]*\])?\s*(?:=(?!=)|\+=)|Exhibits\s*(?:\[[^\]]*\])?\s*(?:\.|->)\s*(?!Add\b|Num\b|IsValidIndex\b|Contains\b)\w+\s*\("
        r"|&\s*(?:\w+\s*(?:\.|->)\s*)?Exhibits\b|Swap\(\s*(?:\w+\s*(?:\.|->)\s*)?Exhibits", t)]
    req(len(edits) == 1 and edits[0][0] == BOROUGH and "Exhibit->DestroyComponent();Exhibits.Reset();" in re.sub(r"\s+", "", srcs[BOROUGH]),
        f"exhibit lists changed only by the brick's component cleanup ({edits[:3]})")
    stock = dpb.find("auto Stock=[&]")
    req(stock >= 0 and dpb.count("auto Stock=") == 1, "one Stock lambda")
    stock_end = brace_body(dpb, dpb.index("{", stock))[1]
    req(hashlib.sha256(re.sub(r"\s+", "", dpb[stock:stock_end]).encode()).hexdigest()[:16] == STOCK_CODE,
        "Stock lambda loads SM_Vey_<ID> (changed: re-derive the model)")
    kb = kind_branches(dpb)
    got = {k: hashlib.sha256(re.sub(r"\s+", "", t).encode()).hexdigest()[:16] for k, t in kb.items()}
    if got in (PLAN_CODE, PLAN_CODE_R8):
        shape, table = "Plans table", plans_table(dpb)
        req(table == PLANS, f"Plans table in the source differs from the modelled table: {table}")
        model = lambda k, L: stock_plan(k, L)  # noqa: E731 (looked up at call time)
    elif got == PLAN_CODE_R1:
        shape, model = "fix/all arithmetic", (lambda k, L: stock_plan_r1(k, L))  # noqa: E731
        req(not re.search(r"\bPlans?\b", dpb), "no Plan table in the fix/all shape")
    else:
        changed = [names[k] for k in got if got[k] != PLAN_CODE[k]]
        raise Unparsed(f"stock plan code for {changed} differs from the transcribed model (re-derive stock_plan)")
    # Between the Stock lambda and the Moth-only tail, goods come only from the four branches: no casting added and
    # no exhibit removed or replaced outside them, so the branches are the whole stock of a non-Moth pitch.
    first = dpb.index("if(Kind==0)")
    tail = req(dpb.find("if(!Moth)return;") + 1, "if(!Moth)return;") - 1
    pos = first
    for pat in (r"if\(Kind==0\)\s*\{", r"\s*else if\(Kind==1\)\s*\{", r"\s*else if\(Kind==2\)\s*\{", r"\s*else\s*\{"):
        pos = brace_body(dpb, re.compile(pat).match(dpb, pos).end() - 1)[1]
    outside = dpb[:stock] + " " * (stock_end - stock) + dpb[stock_end:first] + " " * (pos - first) + dpb[pos:tail]
    for lam in re.finditer(r"\[[&=]?\]\s*\([^()]*\)\s*(?:->\s*\w+\s*)?\{", outside):  # a lambda's own return is not DressPitch's
        e = brace_body(outside, lam.end() - 1)[1]
        outside = outside[:lam.start()] + " " * (e - lam.start()) + outside[e:]
    # The one early return allowed: the far tier (LOD 1) draws no stock at all, for every pitch alike.
    req("const bool Near=P.BlockData.LOD==2;" in dpb and outside.count("if(!Near)return;") <= 1, "Near is the LOD 2 tier")
    # ... and it comes before the stock, so the stock and the Moth tail's goods share the one Near gate.
    req("if(!Near)return;" not in dpb[pos:tail] and not re.search(r"\bBasis\s*\(", dpb[pos:tail]),
        "no Near return or basis change between the stock and the Moth tail")
    outside = outside.replace("if(!Near)return;", "")
    req(not re.search(r"\bStock\s*\(|\bExhibits\b|\breturn\b|\bgoto\b|\bthrow\b", outside), "goods only from the stock branches; no early return")
    req(depth_at(dpb, first) == 0 and depth_at(dpb, tail) == 0, "stock branches and Moth tail at top level")
    sure, maybe, main_fish, counts = charter_orders(r, code)
    rows = re.sub(r"\s+", "", body(code, r"static void SpindleRows\("))
    req("++Entry;FSpindleLease{Room.Mid,U,Trade,Seed,Sign,Entry};Block.Pitches.Add(Lease);if(Control)continue;DressPitch(P,Lease);" in rows
        and re.search(r"intEntry=[^;]+;for\(constauto&Other:Block\.Pitches\)if\(Other\.Trade==Trade\)\+\+Entry;FSpindleLease", rows),
        "DressPitch gets the lease with its register Entry unchanged")
    # Different trades never share a plan: their castings differ (S02 / S10+S03 / S01+S03 / S07+S05+S09).
    cross = [(a, b) for a, b in itertools.combinations(range(4), 2)
             if {plan_strict(model(a, L)) for L in range(12)} & {plan_strict(model(b, L)) for L in range(12)}]
    req(not cross, f"trades {cross} share a stock plan")

    def pairs(orders, key):
        return [(a, b) for a, b in itertools.combinations(sorted(set(orders)), 2) if key(model(t, a % 12)) == key(model(t, b % 12))]
    # The Moth pitch is the one salt-fish permit whose title starts 'Moth Salt Fish'. Its goods follow the phase, not
    # its Layout (moth_plans), so it is compared by phase with every other salt-fish order it might meet.
    tail_shape, tail_goods, tail_why = moth_tail(code, dpb)
    if any(tail_goods.values()):
        # The cod counts only while the code it is drawn through is as read; otherwise it is left out (as if not drawn),
        # which can only bring back a clash, never remove one.
        try:
            cod_pins(r, code, dpb)
        except Unparsed as e:
            tail_why.insert(0, f"salt cod not counted: {e}")
            tail_goods = {ph: {} for ph in tail_goods}
    mplans = {ph: tuple((g + "".join("+" + x for x in tail_goods.get(ph, {}).get(i, [])), sc) for i, (g, sc) in enumerate(mp))
              for ph, mp in moth_plans().items()}

    def moth_hits(orders, m):
        return [(f"Moth {ph}", o) for ph, mp in mplans.items() for o in sorted(set(orders))
                if o != m and plan_strict(mp) == plan_strict(model(0, o % 12))]
    robust, possible, lenient, moth_possible = {}, {}, 0, []
    for t in range(4):
        # The Moth pitch may hold any main-parcel fish order, or (None) no charter pitch is titled Moth.
        moths = [None] + main_fish if t == 0 else [None]
        found = {m: pairs([o for o in sure[t] if o != m], plan_strict) + (moth_hits(sure[t], m) if t == 0 and m is not None else [])
                 for m in moths}
        common = sorted(set.intersection(*(set(x) for x in found.values())))
        if common:
            robust[names[t]] = common[:3]
        elif all(found.values()):
            robust[names[t]] = {f"Moth order {m}": x[0] for m, x in found.items() if m is not None}
        pm = pairs(maybe[t], plan_strict)
        if t == 0:
            moth_possible = sorted({h for m in main_fish for h in moth_hits(maybe[t], m)})
            pm += moth_possible
        if pm:
            possible[names[t]] = pm[:3]
        lenient += len(pairs(maybe[t], lambda p: p))
    total = sum(counts.values())
    measured = (f"{shape}; {total} charter pitches (Street.json counts {dict((f'{i},{j}', n) for (i, j), n in counts.items())}); "
                f"orders per trade {dict((names[t], sorted(set(maybe[t]))) for t in range(4))}; "
                f"same-trade order pairs with the same castings in the same places (scale/twist ignored, mirror = same) "
                f"for every Salt and Moth order {robust}; for some Salt {possible}; "
                f"pairs alike when size classes and mirror images count as different {lenient}; "
                f"Moth tail {tail_shape}, goods by phase {dict((ph, tuple(g for g, _ in mp)) for ph, mp in mplans.items())}"
                f"{' (not counted: ' + '; '.join(tail_why[:3]) + ')' if tail_why else ''}; "
                f"Moth pitch by phase against other salt-fish orders {moth_possible}")
    if robust:
        v, miss = DISPROVED, []
    elif total != CHARTER_PITCHES:
        # The contract's domain is all 34 charter pitches. Street.json is a recorded survey; a record with fewer
        # pitches would let a smaller set of orders (say 0, 4, 7 per trade) pass as 'all distinct'. A clash found
        # among fewer pitches is still a clash, so only PROVED is held back.
        v, miss = UNKNOWN, [f"Street.json survey of all {CHARTER_PITCHES} charter pitches (it records {total})"]
    elif possible:
        v, miss = UNKNOWN, ["Salt of parcels (-12,3) and (-11,3): which trade holds a third permit"]
        if moth_possible:
            miss.append(f"whether salt-fish order(s) {sorted({o for _, o in moth_possible})} exist and a 'Moth Salt Fish' pitch "
                        f"is on the charter: the Moth pitch's {sorted({p for p, _ in moth_possible})} goods match their plan")
    else:
        v, miss = PROVED, []
    note = ("ASSUMPTION (contract): scale, twist and handedness do not make a distinct layout. "
            "Adjacency is not enumerated: different trades never share a plan, so two neighbours share all five "
            "attributes only if same-trade pitches share a plan. Not checked: that each SM_Vey_<ID> asset loads "
            "(a missing one logs 'SPINDLE missing goods' and drops that piece), and engine-header macros. Stock is drawn "
            "at the near tier (LOD 2) only; the far tier returns before it for every pitch alike. The Moth pitch's goods are "
            "the Kind==0 branch's by phase (moth_plans) plus the tray goods its Moth-only tail draws (moth_tail: an "
            "unconditional, reachable, non-degenerate item on or above the centre tray counts in that slot); the tail is "
            "pinned by its fingerprint, so any edit to it is UNKNOWN until re-derived. The Moth pitch is compared with every "
            "salt-fish order any Salt could give (orders 0 to 9 of every trade, order 6 included). The salt cod is procedural "
            "geometry, not a Stock() casting; it is counted as an item of the Moth plan under the contract's 'different "
            "item set or arrangement'. Because it is drawn geometry, counting it also needs the pen path it is drawn "
            "through: the whole of DressPitch, SpindleRows, FPen and FBatch are pinned by fingerprint, GMarketPhase is "
            "shown to take only the three phase values, the modelled files hold no preprocessor directive and are "
            "included once outside any #if, and every statement in Source/ that can change pen geometry already drawn or "
            "write memory by address is pinned (121 on a68737b, 126 since a233e44's procedural steam, 129 since the rain score merged at 6abd9dc). Not checked: helpers outside FPen (Left, Height, the V "
            "and Z types), the style-7 material and the assets, engine code, and memory writes the lexical scan cannot "
            "recognise. ASSUMPTION: the cod is visible at play distance. Only its size (MIN_LINK) is checked; the evening "
            "cod's top is 0.010 m below the tray's rim and 0.073 m inside it, so from the street side the rim hides "
            "none of it above about 8 degrees of depression and all of it only below about 2 degrees; views from behind "
            "the upright fish are not checked.")
    if moth_possible:
        ph, o = moth_possible[0]
        note = (f"Possible clash: the {ph} goods {mplans[ph.split()[1]]} equal salt-fish order {o}'s plan "
                f"{model(0, o % 12)}; order {o} exists only if its parcel's Salt gives the fish trade a third permit. " + note)
    # Prefer a counterexample that needs only 'scale is not a layout' (identical castings, same places, no mirror).
    plain = [(k, a, b) for k in (1, 2, 3, 0) if names[k] in robust and isinstance(robust[names[k]], list)
             for a, b in robust[names[k]] if isinstance(a, int) and [g for g, _ in model(k, a)] == [g for g, _ in model(k, b)]]
    if plain:
        k, a, b = plain[0]
        note = (f"Counterexample: {names[k]} orders {a} and {b} carry the same castings in the same places, "
                f"{model(k, a)} vs {model(k, b)} (goods, scale, left to right); they differ only in scale and twist. " + note)
    if v == DISPROVED and not lenient:
        note += (" Every same-trade pair differs once size classes and mirror images count as different, so this "
                 "verdict rests on the contract's ASSUMPTION; the owner can revise it.")
    return Result("EN-07", "environment", v, measured,
                  "same-trade pitches differ in item set or arrangement (not only twist/handedness); no two adjacent pitches share all five attributes",
                  [at(SPINDLE, sp, "const int Layout=Pitch.Order%12;"), at(SPINDLE, sp, "static const int Plans[12][3]"),
                   at(SPINDLE, sp, "int Entry=Main?"), at(BOROUGH, r.text(BOROUGH), "int Order=0;"), D + "Street.json"], note, missing=miss)


def top_statements(text):
    """(offset, statement) for each statement at brace depth 0; a compound statement (for/if with a block) is one."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if ch == "}" and depth == 0 and not text[i + 1:].lstrip().startswith((";", ",", ")")):
                out.append((start, text[start:i + 1]))
                start = i + 1
        elif ch == ";" and depth == 0:
            out.append((start, text[start:i + 1]))
            start = i + 1
    return [(s + len(t) - len(t.lstrip()), t.strip()) for s, t in out if t.strip()]


# Procedural geometry calls whose size the gate can read: (dims from the evaluated arguments, colour argument index).
GEOMETRY = {
    "P.Box": (lambda a: (a[3], a[4], a[5]), 6),
    "P.Face": (lambda a: (a[3], a[4]), 5),
    "P.Beam": (lambda a: (sum((p - q) ** 2 for p, q in zip(a[0], a[1])) ** .5, a[2]), 3),
    "D.Flare": (lambda a: (abs(a[3] - a[2]), 2 * max(a[4], a[5])), 6),
    "D.Spun": (lambda a: (sum((p - q) ** 2 for p, q in zip(a[0], a[1])) ** .5, 2 * max(a[2], a[3])), 4),
    "D.Tile": (lambda a: (a[3], a[4]), 5),
}


# Lowest point (pitch-local Z) of each GEOMETRY call, from the same evaluated arguments.
GEOMETRY_LOW = {
    "P.Box": lambda a: a[2], "P.Face": lambda a: a[2], "D.Tile": lambda a: a[2],
    "P.Beam": lambda a: min(a[0][2], a[1][2]), "D.Spun": lambda a: min(a[0][2], a[1][2]),
    "D.Flare": lambda a: min(a[2], a[3]),
}
MIN_LINK = .01  # m; ASSUMPTION: only excludes degenerate pieces, it does not establish visibility at play distance
JND = 2.3       # CIE76 delta E of a just-noticeable colour difference


def delta_e(a, b):
    """CIE76 colour difference of two 0xRRGGBB sRGB colours (D65)."""
    def lab(c):
        rgb = [((c >> s) & 255) / 255 for s in (16, 8, 0)]
        r_, g_, b_ = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in rgb]
        xyz = (.4124 * r_ + .3576 * g_ + .1805 * b_) / .95047, .2126 * r_ + .7152 * g_ + .0722 * b_, (.0193 * r_ + .1192 * g_ + .9505 * b_) / 1.08883
        f = [t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116 for t in xyz]
        return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])
    return sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** .5


def en08(r):
    sp = r.text(SPINDLE)
    names = {1: "pear houses", 2: "potters", 3: "instrument makers"}
    code = blank(sp)
    header = r"static void DressPitch\(FPen& P,const FSpindle& Pitch\)"
    dp, raw = body(code, header), body(sp, header)
    req('const bool Moth=Pitch.Title.StartsWith(TEXT("Moth Salt Fish"));' in dp, "Moth flag")
    cuts = [m for m in re.finditer(r"\bif\(!Moth\)return;", dp) if depth_at(dp, m.start()) == 0]
    req(len(cuts) == 1, "one top-level if(!Moth)return;")
    head, tail, tail_raw = dp[:cuts[0].start()], dp[cuts[0].end():], raw[cuts[0].end():]
    req(all(st == "if(!Near)return;" for _, st in top_statements(head) if re.search(r"\breturn\b", st) and not st.startswith(("auto ", "const "))),
        "no other top-level return before the Moth tail")
    # Trade goods: every stock ID a trade's branch lays out; a casting links only the trade that alone sells it.
    goods = {k: set(re.findall(r'TEXT\("(S\d+)"\)', t)) for k, t in kind_branches(dp).items()}
    only = {k: goods[k] - set().union(*(goods[j] for j in goods if j != k)) for k in names}
    # Trade colour tables: four entries whose Kind entry paints the trade's own stall before the tail, i.e.
    # TABLE[Kind], or a const alias of it (Hue=Colours[Kind]), is an argument of a P./D. geometry call there.
    # A table only indexed by Kind (const uint32 Unused=Tags[Kind];) is not a trade colour anyone sees.
    tables = {}
    for m in re.finditer(r"\bconst uint32 (\w+)\[\]=\{([^}]*)\};", head):
        vals = [int(x.strip(), 16) for x in m.group(2).split(",") if re.fullmatch(r"\s*0x[0-9a-fA-F]+\s*", x)]
        refs = [re.escape(m.group(1)) + r"\[Kind\]"] + re.findall(r"\b(\w+)=%s\[Kind\]" % re.escape(m.group(1)), head)
        if len(vals) == 4 and any(re.search(r"\b[PD]\.\w+\([^;]*(?<![\w.])%s(?!\w)" % x, head) for x in refs):
            tables[m.group(1)] = vals
    env = {"Tall": num(r"\bconst double Tall=Kind==0\?([\d.]+):", dp, "Tall for the salt fish")}
    links = {n: [] for n in names.values()}
    other = []
    for _, st in top_statements(tail):
        if re.search(r"\breturn\b", st):
            break  # nothing after a return in the tail counts
        d = re.fullmatch(r"const double (.+);", st, re.S)
        if d:
            for part in split_top(d.group(1)):
                n, v = part.split("=", 1)
                try:
                    env[n.strip()] = cexpr(v, env)
                except Unparsed:
                    pass
            continue
        call = re.match(r"(P\.\w+|D\.\w+|Stock)\(", st)
        if not call or not st.endswith(");"):
            continue  # conditional or looped geometry, lambdas and declarations are not counted
        args = split_top(st[call.end():-2])
        if call.group(1) == "Stock":
            sid = re.fullmatch(r'\s*TEXT\("(S\d+)"\)\s*', args[0])
            try:
                scale, low = cexpr(args[4], env), cexpr(args[3], env)
            except (Unparsed, IndexError):
                scale, low = 0, -1
            for k in names:
                if sid and sid.group(1) in only[k] and scale > 0 and low >= 0:
                    links[names[k]].append(f"casting {sid.group(1)} (only the {names[k]} sell it)")
            continue
        if call.group(1) not in GEOMETRY:
            other.append(call.group(1))
            continue
        dims_of, ci = GEOMETRY[call.group(1)]
        colour = re.fullmatch(r"\s*(\w+)\[(\d)\]\s*", args[ci]) if len(args) > ci else None
        if not colour or colour.group(1) not in tables or int(colour.group(2)) not in names:
            continue
        k, value = int(colour.group(2)), tables[colour.group(1)][int(colour.group(2))]
        if any(delta_e(t[j], value) < JND for t in tables.values() for j in range(4) if j != k):
            continue  # the colour is also another trade's (or cannot be told from it): it ties to neither
        try:
            vals = [[cexpr(x, env) for x in split_top(a.strip()[1:-1])] if a.strip().startswith("{") else cexpr(a, env) for a in args[:ci]]
            dims, low = dims_of(vals), GEOMETRY_LOW[call.group(1)](vals)
        except (Unparsed, IndexError, TypeError):
            continue
        # Every extent above zero, the two largest at least MIN_LINK (a degenerate or sub-centimetre piece is no
        # visible link), and not below the pitch level (a piece buried under the paving is not seen).
        if min(dims) > 0 and sorted(dims)[-2] >= MIN_LINK and low >= 0:
            links[names[k]].append(f"{call.group(1)} in {colour.group(1)}[{k}] {'x'.join(f'{x:.3g}' for x in dims)} m")
    mentioned = sorted({n for n, w in (("pear houses", "pear"), ("potters", "potter"), ("instrument makers", "instrument"))
                        for c in re.findall(r"//[^\n]*|/\*.*?\*/", tail_raw, re.S) if w in c.lower()})
    k = sum(bool(x) for x in links.values())
    measured = (f"fish-trade links {k}/3 {links}; trade colour tables {sorted(tables)}; "
                f"guilds named in Moth-tail comments {mentioned} (comments are not links); untied tail calls {sorted(set(other))}")
    return Result("EN-08", "environment", PROVED if k == 3 else DISPROVED, measured,
                  "at least one concrete link to each of the other three trades",
                  [at(SPINDLE, sp, "if(!Moth)return;"), at(SPINDLE, sp, "const uint32 Colours[]"), at(SPINDLE, sp, "// Brass balance")],
                  "A link is unconditional geometry in the Moth-only tail (after the top-level if(!Moth)return;, before any return) "
                  "tied to one trade by a casting only that trade sells or by that trade's entry in a colour table whose Kind entry "
                  "paints the trade's own stall, and not within a just-noticeable difference (CIE76 dE < 2.3) of another trade's colour; "
                  "a comment, a generic piece (D.Bell has no colour argument), a piece below the pitch level, or a piece whose two "
                  f"largest extents are not both >= {MIN_LINK:g} m does not count. Visibility at play distance (occlusion, lighting) "
                  "is not measured; sizes are listed, and the Orso stills are the check for that.")


def tower_attrs(fa):
    massing = {}
    for fam in ("Condenser", "Pressure", "Store", "Bell"):
        mm = req(re.search(r"Family==Tower%s\)\{([^}]*)\}" % fam, fa), f"massing {fam}").group(1)
        tiers = int(req(re.search(r"Tiers=(\d)", mm), f"tiers {fam}").group(1))
        sb = re.search(r"Setback=([\d.]+)", mm)
        massing[fam] = (tiers, float(sb.group(1)) if sb else None)
    return massing


def window_count(fam, w, n, front):
    c = max(3, min(7 if front else 5, int(w / (2.16 + .213 * (n % 4)))))
    if fam == 0:
        c = max(6, min(12, int(w / 1.25)))
    elif fam == 1:
        c = max(4, min(9, int(w / 1.7)))
    elif fam == 2:
        c = max(2, min(4, int(w / 4.3)))
    return c


def en09(r):
    tw, fa, bo = r.text(TOWERS), r.text(FACADES), r.text(BOROUGH)
    fam = body(tw, r"static int VeyTowerFamily\(const FLot& L\)")
    cover = "if(Plain || L.Floors<17)return TowerNone;" in fam and "return (L.Seed/53)%4;" in fam
    nonneg = "&0x7fffffffU" in bo and "int Seed=Key(" in bo
    mass = tower_attrs(fa)
    req("Family==TowerCondenser)Count=FMath::Clamp(int(W/1.25),6,12)" in fa, "window rhythm table")
    win_equal = []
    for a, b in itertools.combinations(range(4), 2):
        for wi in range(200, 4001):
            w = wi / 100
            if any(window_count(a, w, n, f) == window_count(b, w, n, f) for n in range(4) for f in (0, 1)):
                win_equal.append((a, b, w))
                break
    fams = list(mass)
    same_tiers = [(x, y) for x, y in itertools.combinations(fams, 2) if mass[x][0] == mass[y][0]]
    ok = cover and nonneg and not win_equal and not same_tiers
    measured = (f"coverage of Floors>=17 with Seed>=0: {cover and nonneg}; massing (tiers, setback) {mass}; "
                f"window-count collisions over W 2-40 m {win_equal}; pairs with equal tier/setback count {same_tiers}")
    return Result("EN-09", "environment", PROVED if ok else DISPROVED, measured,
                  "every tall lot assigned; all 5 attributes differ for each of the 6 family pairs",
                  [at(TOWERS, tw, "static int VeyTowerFamily"), at(FACADES, fa, "Family==TowerCondenser){Tiers"),
                   at(FACADES, fa, "Family==TowerCondenser)Count"), at(BOROUGH, bo, "int Seed=Key(")],
                  "ASSUMPTION: 'setbacks' compared as the number of setback steps. Spindle.md also records the lower floors unchanged.")


def en10(r):
    tw, doc = r.text(TOWERS), r.text(DOC)
    sig = req(re.search(r"static int VeyTowerFamily\(([^)]*)\)", tw), "VeyTowerFamily signature").group(1)
    fam = body(tw, r"static int VeyTowerFamily\([^)]*\)")
    neighbour = "," in sig or bool(re.search(r"Neighbo|Adjacent|Lots\[", fam))
    # Gaps pass: a lattice crown style. Reported only. The frozen threshold needs a neighbour
    # conflict pass, and the lattice repeats a style inside one 45 m cell and between some cells
    # about 405 m apart, inside a 420 m street view.
    lattice = bool(re.search(r"static int VeyTowerStyle\(const FLot& L\)", tw))
    lower = bool(re.search(r"lower (floors?|storeys?|stories)[^.]{0,60}\b(repeat|unchanged|same)|(repeat|unchanged|same)[^.]{0,40}lower (floors?|storeys?|stories)", doc, re.I))
    v = PROVED if neighbour and not lower else DISPROVED
    return Result("EN-10", "environment", v,
                  f"family function inputs ({sig}); neighbour conflict pass {neighbour}; lattice crown style {lattice}; lower floors unchanged per Spindle.md {lower}",
                  "0 adjacent same-family pairs via a neighbour conflict pass; lower floors vary",
                  [at(TOWERS, tw, "static int VeyTowerFamily"), at(DOC, doc, "lower floors")],
                  "Without a conflict pass adjacent repeats occur by seed chance; the view-shed enumeration is not in the repo.")


# ---------------------------------------------------------------- systems

def sy01(r):
    run = r.text(RUN)
    rp = body(run, r"bool ReadPitch\(\)")
    tally_cond = ('Stall->Title.StartsWith(TEXT("Moth Salt Fish")) && (Clippings.Contains(Flag) || Pawn->Has(Flag)) '
                  '&& !Clippings.Contains(Tally) && !Pawn->Has(Tally)') in rp
    returns_first = rp.find("return true;", rp.find("Clippings.Add(Tally);")) < rp.find("Clippings.Add(Flag);")
    nums = list(map(int, re.findall(r"Paid for (\d+) litres\. The porter's chit says (\d+)\. The drum took (\d+)", rp)[0]))
    imp = body(run, r"int Impressions\(\)const")
    counts_only = 'spindle_docket_%d' in imp and "I<4" in imp and "tally" not in imp
    deduction = "The fifty litres missing from Moth's ice" in run
    ok = tally_cond and returns_first and nums == [240, 240, 190] and counts_only and deduction and nums[0] - nums[2] == 50
    return Result("SY-01", "systems", PROVED if ok else DISPROVED,
                  f"tally once-guard {tally_cond}; returns before counting {returns_first}; figures {nums}; "
                  f"Impressions counts docket flags only {counts_only}; deduction 50 L line {deduction}",
                  "tally shown once; Impressions unchanged; deduction contains the 50 L line",
                  [at(RUN, run, "Ice tally"), at(RUN, run, "int Impressions()const"), at(RUN, run, "fifty litres")])


def sy02(r):
    run = r.text(RUN)
    imp = body(run, r"int Impressions\(\)const")
    rp = body(run, r"bool ReadPitch\(\)")
    req("Total+=Clippings.Contains(Flag)||Pawn->Has(Flag);" in imp and "for(int I=0;I<4;++I)" in imp, "Impressions shape")
    req('FString::Printf(TEXT("spindle_docket_%d"),Stall->Trade)' in rp and "if(After==4)VerdictAfter=6.;" in rp, "ReadPitch shape")
    # Model: flags are a set; reading adds trade flag (or the tally once); a deduction fires at 4.
    passed = total = 0
    for order in itertools.permutations(range(4)):
        for dups in itertools.product((1, 2), repeat=4):
            flags, fired = set(), False
            for trade, times in zip(order, dups):
                for _ in range(times):
                    flags.add(trade)
                    fired |= len(flags) == 4
            total += 1
            passed += len(flags) == 4 and fired
    perms = len(list(itertools.permutations(range(4))))
    return Result("SY-02", "systems", PROVED if passed == total else DISPROVED,
                  f"{perms} orders x 16 duplicate patterns: {passed}/{total} reach 4 receipts and the deduction",
                  "24 of 24 orders with any duplicates", [at(RUN, run, "int Impressions()const"), at(RUN, run, "bool ReadPitch()")],
                  "Model of Impressions()/ReadPitch(): receipts are the set of spindle_docket_<trade> flags.")


def sy03(r):
    vs = r.text(VISIT)
    key = "Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)"
    op = bool(re.search(re.escape(key) + r"\)\s*\n\s*if\(auto\* D=R\.NearCopper\(\)\)\{R\.Operate\(\*D\);", vs))
    rd = bool(re.search(r"\(" + re.escape(key) + r"\) && \(R\.CallBell\(\) \|\| R\.ReadPitch\(\)\)", vs))
    bottom = "FaceButton_Bottom" in "\n".join(l for l in vs.splitlines() if "ReadPitch" in l or "Operate" in l)
    ok = op and rd and not bottom
    return Result("SY-03", "systems", PROVED if ok else DISPROVED,
                  f"G/FaceButton_Left -> Operate {op}; -> ReadPitch {rd}; FaceButton_Bottom on these lines {bottom}",
                  "both keys route to Operate and ReadPitch", [at(VISIT, vs, "R.ReadPitch()")],
                  "Keys are polled in code, not bound in DefaultInput.ini. FaceButton_Left is Xbox X.")


def sy06(r):
    m = r.text(MOTH)
    tm = body(m, r"void TurnMarket\(\)")
    keys = re.findall(r"FIntPoint\((-?\d+),(-?\d+)\)", tm)
    touches = bool(re.search(r"Checkpoint|Save|StoryTime|Clock\(", tm.replace("MarketClock()", "")))
    ok = sorted(keys) == sorted([("-12", "4"), ("-12", "3"), ("-11", "3")]) and not touches
    res = ch11(r)
    # Gate round 7: the bound unswitched day also logs what each turn retires ('MOTH market retire <x>,<y> ...'); a key
    # other than the three charter blocks in one is a counterexample.
    day = num(r"MarketDay=([\d.]+);", m, "MarketDay")
    bound, _ = game_outputs(r)
    days = [(rel, txt) for _, rel, txt, _ in bound if unswitched_day(txt, day)]
    logged = sorted({k for _, txt in days for k in re.findall(
        r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*MOTH market retire (-?\d+),(-?\d+)\b", txt, re.M)})
    extra = [k for k in logged if k not in {("-12", "4"), ("-12", "3"), ("-11", "3")}]
    v = DISPROVED if not ok or extra else (UNKNOWN if res.verdict == UNKNOWN else res.verdict)
    note = ("Code clauses hold; " + (f"the bound unswitched day{'s' if len(days) > 1 else ''} ({', '.join(rel for rel, _ in days)}) "
                                     f"retire{'s' if len(days) == 1 else ''} {logged} at its turns" if days else "no bound log of an unswitched run")
            + ". Story time and saves are read from the code only.")
    if extra:
        note += f" Counterexample: a bound unswitched day retires {extra}."
    return Result("SY-06", "systems", v, f"retired keys {keys}; touches story time/save {touches}; turns {res.measured.split(';')[0]}; "
                  f"retired in bound unswitched days {logged}",
                  "turns at 240 s and 480 s; only (-12,4), (-12,3), (-11,3) retire", [at(MOTH, m, "void TurnMarket()")],
                  note, missing=res.missing)


def sy07(r):
    fails, counter, nonvac = [], 0, 0
    runs, used, why = bench_runs_bound(r)
    for phase, packaged, rel, d in runs:
        for s in d["stops"]:
            if not s["stand"]:
                fails.append(f"{rel} stop {s['index']} {s['name']} frame {s['frame']} stand false")
        for s in d["stops"]:
            if s["name"] in ("Orso's counter", "Pear house", "Pottery", "Instruments"):
                nonvac += 1
                counter += bool(s["counterSolid"])
    stand_pass = sum(len(d["stops"]) for *_, d in runs) - len(fails)
    total = sum(len(d["stops"]) for *_, d in runs)
    # Gate round 13: every phase on each build, rather than exactly three runs a build. Round 16 adds a fourth bound
    # editor run (the wet Evening bench, -WetStreets, Round16/WetEvening); its stops are judged like every other run's,
    # so an extra run can only add a counterexample, never hide one.
    phases = {k: {x[0] for x in runs if x[1] == (k == "packaged")} for k in ("editor", "packaged")}
    every = all(len(phases[k]) == 3 for k in phases)
    v = DISPROVED if fails else (TESTED_ONLY if every and nonvac == 4 * len(runs) else UNKNOWN)
    return Result("SY-07", "systems", v, f"stand {stand_pass}/{total} over {len(runs)} runs; counter centre blocked {counter}/{nonvac} non-vacuous"
                  + (f"; from bound run logs: {used}" if used else ""),
                  "stand 27/27 per build; counter 12/12", [x[2] for x in runs] + [BENCHSRC + ":156-157"],
                  ("Smallest counterexample: " + fails[0] + ". " if fails else "") +
                  "'stand' is Allowed(Here) at a scripted point, not physics collision."
                  + ("" if used else " Run folders under Docs/Spindle/Logs are not read: " + unbound_note(why) + "." if why else ""))


def sy08(r):
    ok, total, bad = 0, 0, []
    for phase, packaged, rel, d in bench_runs(r):
        prev = None
        for s in d["stops"]:
            if s["name"] in ("Orso's counter", "Pear house", "Pottery", "Instruments"):
                total += 1
                rise = prev is None or s["receipts"] >= prev
                if s["prompt"] and rise and s["receipts"] >= 1:
                    ok += 1
                else:
                    bad.append(f"{rel} {s['name']}")
                prev = s["receipts"]
    v = TESTED_ONLY if ok == total == 24 else DISPROVED
    return Result("SY-08", "systems", v, f"trade stops with expected-trade prompt and docket read {ok}/{total} (12 per build)",
                  "12 of 12 non-vacuous per build", [x[2] for x in BENCH] + [BENCHSRC + ":155"],
                  ("Failures: " + "; ".join(bad[:3]) + ". " if bad else "") +
                  "Prompt is Near->Trade==Stop.Trade, not a visible UI prompt; true by definition at non-counter stops.")


PORTER_STATE = r"PorterHeld|PorterStart|PorterWaitSince|PorterLast|PorterStage|PorterAt|PorterWaiting"
# Every write to the porter's hold and schedule state in the source on gate/r3 (whitespace removed, declarations not
# included). Any other write, anywhere (a helper that winds PorterHeld back after 3 s, say), is not modelled.
PORTER_STATE_WRITES = sorted([
    "PorterLast=0.", "PorterWaitSince=0.", "PorterHeld=0.",  # declarations after the first name on their line
    "PorterStage=-1", "PorterWaiting=false",  # RetirePorter
    "PorterStart=FPlatformTime::Seconds()", "PorterLast=PorterStart", "PorterStage=0", "PorterHeld=0.",  # SeatPorter
    "PorterAt=Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY",
    "PorterWaitSince=Now", "PorterHeld+=", "PorterWaiting=Waiting", "PorterLast=Now", "PorterStage=-1",  # TendPorter
    "PorterStage=Stage", "PorterAt=Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y"])


def porter_hold_r3(code):
    """The porter's hold rule on gate/r3 (Porter.inl, comments and #if 0 blanked), read into numbers: the lane test
    in PorterBlocked, the stages that test it (Afoot), the parking hold and its time release, the CartBox, and the
    overlap counter. Unparsed unless the code has exactly this shape, so a model is never read from other code."""
    pb = re.sub(r"\s+", "", body(code, r"bool PorterBlocked\(const V& At,const V& Forward\)const"))
    lane = req(re.match(r"constVLane=Forward\.GetSafeNormal\(\);autoAhead=\[&\]\(constV&Who,doubleReach\)\{constVD=Who-At;"
                        r"constdoubleAlong=Dot\(D,Lane\);returnAlong>0\.&&Along<Reach&&FMath::Abs\(Dot\(D,Left\(Lane\)\)\)<([\d.]+);\};"
                        r"if\(Ahead\(Here,([\d.]+)\)\)returntrue;", pb), "PorterBlocked: the player ahead in her lane")
    tp = re.sub(r"\s+", "", body(code, r"void TendPorter\(\)"))
    afoot = req(re.search(r"constboolAfoot=((?:PorterStage==\d\|\|)*PorterStage==\d);", tp), "Afoot stages")
    blocked = req(re.search(r"constboolBlocked=([^;]*);", tp), "Blocked").group(1)
    parking = req(re.search(r"constboolParking=Stall&&PorterStage==0&&Now-PorterStart-PorterHeld>=Stages\[0\]&&CartBox\(\*Stall\)"
                            r"\.Contains\(Here\)(&&!\(PorterWaiting&&Now-PorterWaitSince>([\d.]+)\))?;", tp), "Parking")
    for line in ("constboolWaiting=Blocked||Parking;",
                 "if(Waiting){if(!PorterWaiting){++PorterWaits;PorterWaitSince=Now;}PorterHeld+=Now-PorterLast;}",
                 "PorterWaiting=Waiting;PorterLast=Now;constdoubleT=Now-PorterStart-PorterHeld;",
                 "PorterAt=Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y;"):
        req(line in tp, f"TendPorter: {line}")
    # The clock pauses only for a hold: no other write to PorterHeld, PorterStart or PorterWaitSince while she walks.
    req(len(re.findall(r"\bPorter(?:Held|Start|WaitSince)(?:\+=|-=|=(?!=))", tp)) == 2, "hold clock written only by the hold")
    # The overlap test runs every frame she is placed: in the top-level 'if(Stall){PorterAt=..;..}' block after the move.
    blk = req(re.search(r"if\(Stall\)\{PorterAt=Stall->Centre\+Stall->Axis\*X\+Left\(Stall->Axis\)\*Y;", tp), "if(Stall){PorterAt=..}")
    req(depth_at(tp, blk.start()) == 0, "overlap block at TendPorter top level")
    inner = brace_body(tp, blk.end() - len("PorterAt=Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y;") - 1)[0]
    over = req(re.search(r"(?:^|;|\})if\(\(Here-PorterAt\)\.Size\(\)<([\d.]+)\)\+\+PorterOverlaps;", inner), "overlap counter")
    req(depth_at(inner, over.start()) == 0, "overlap counter not nested in another condition")
    flat = re.sub(r"\s+", "", code)
    writes = re.findall(r"PorterOverlaps(?:\+\+|\+=|-=|--|=(?!=)[^,;]*)|(?:\+\+|--)PorterOverlaps|&PorterOverlaps", flat)
    req(writes.count("++PorterOverlaps") == 1 and writes.count("PorterOverlaps=0") == 2 and len(writes) == 3
        and "intPorterOverlaps=0," in flat and "PorterOverlaps=0;" in re.sub(r"\s+", "", body(code, r"void SeatPorter\(\)")),
        "PorterOverlaps counted only by the overlap test, set to 0 only where declared and when she is seated")
    req('"MOTHporterwaits%dheld%.1fsoverlaps%dresidents%d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);' in flat,
        "the leave line logs PorterOverlaps")
    box = req(re.search(r"FObstacleCartBox\(constFSpindle&Stall\)const\{return\{Stall\.Centre\+Stall\.Axis\*CartX\+Left\(Stall\.Axis\)\*CartY,"
                        r"Stall\.Axis,V\(([^,()]+),([^,()]+)\)\};\}", flat), "CartBox")
    return {"lane": float(lane.group(1)), "reach": float(lane.group(2)),
            "afoot": {int(k) for k in re.findall(r"PorterStage==(\d)", afoot.group(1))}, "blocked": blocked,
            "release": float(parking.group(2)) if parking.group(1) else None, "radius": float(over.group(1)),
            "box": (cexpr(box.group(1), {}), cexpr(box.group(2), {}))}


def porter_walk_into_r3(run, hold, dt=1 / 20):
    """Static-player block test by model (gate/r3 shape): for every place within the overlap radius of her path (0.05 m grid), does
    she come within the radius of a player who stands still there? She holds for good (Blocked has no release) while
    the player is ahead in her lane on an Afoot stage; before parking she holds while the player is in CartBox, and
    walks on after 'release' seconds. PorterStage and PorterAt lag one frame, as in TendPorter. Returns one witness per
    place, at its closest approach before any lasting hold: (x, y, distance, stage, held first, already within the
    radius on her first step, i.e. she is seated onto the player), pitch-local metres."""
    env, st = run["env"], run["st"]
    cx, cy, hx, hy = env["CartX"], env.get("CartY", 0.), hold["box"][0], hold["box"][1]
    path, t = [], 0.0
    while t < st[5]:
        s = run["stage"](t)
        path.append((t, s) + run["where"](s, t))
        t += dt
    cells = collections.defaultdict(list)
    for i, (_, _, x, y) in enumerate(path):
        cells[(math.floor(x / 1.3), math.floor(y / 1.3))].append(i)
    i0 = next(i for i, p in enumerate(path) if p[0] >= st[0])
    rad, g = hold["radius"], .05
    cand = set()
    for _, _, x, y in path:
        for gx in range(math.floor((x - rad) / g), math.ceil((x + rad) / g) + 1):
            for gy in range(math.floor((y - rad) / g), math.ceil((y + rad) / g) + 1):
                if (gx * g - x) ** 2 + (gy * g - y) ** 2 < rad * rad:
                    cand.add((round(gx * g, 3), round(gy * g, 3)))
    # Places just inside the CartBox edges, which a grid can step over: there the parking hold, then its release, decide.
    for k in range(-20, 21):
        fx = cx + hx * k / 20.5
        cand |= {(round(fx, 3), round(cy + sy * (hy - .005), 3)) for sy in (-1, 1)}
    out = []
    for px, py in sorted(cand):
        in_box = abs(px - cx) < hx and abs(py - cy) < hy
        near = {i for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                for i in cells.get((math.floor(px / 1.3) + dx, math.floor(py / 1.3) + dy), ())}
        held, best = False, None
        for i in sorted(near | {i0}):
            if i == 0:
                continue
            _, s0, ax, ay = path[i - 1]
            sign = 1 if s0 < 4 else -1
            along, side = (px - ax) * sign, abs(py - ay)
            if s0 in hold["afoot"] and 0 < along < hold["reach"] and side < hold["lane"]:
                break  # held for as long as the player stands there
            if s0 == 0 and path[i][0] >= st[0] and in_box:
                if hold["release"] is None:
                    break
                held = True  # parking hold, then she walks on after the release time
            _, s1, bx, by = path[i]
            d = math.hypot(px - bx, py - by)
            if d < rad and (best is None or d < best[2]):
                best = (round(px, 3), round(py, 3), round(d, 2), s1, held, best[5] if best else i == 1)
        if best:
            out.append(best)
    return out


PB_R3 = r"bool PorterBlocked\(const V& At,const V& Forward\)const"
PB = r"bool PorterBlocked\(const V& From,const V& To\)const"
# a68737b: the hold, seat, parking and schedule state, with the cart's parking and her seating flags. Every write anywhere
# in the source (whitespace removed, declarations after the first name on their line included) must be one of these.
PORTER_STATE_R4 = PORTER_STATE + r"|PorterDue|PorterParked|PorterGone"
PORTER_STATE_WRITES_R4 = sorted([
    "PorterLast=0.", "PorterWaitSince=0.", "PorterHeld=0.", "PorterDue=false",  # declarations
    "PorterParked=false", "PorterGone=false",
    "PorterStage=-1", "PorterWaiting=false", "PorterParked=false", "PorterGone=false", "PorterDue=false",  # RetirePorter
    "PorterDue=!PorterSeatFree(Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY)",  # SeatPorter
    "PorterStart=FPlatformTime::Seconds()", "PorterLast=PorterStart", "PorterStage=0", "PorterHeld=0.",
    "PorterAt=Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY",
    "PorterParked=true",  # ParkCart
    "PorterStage=-1", "PorterGone=true", "PorterWaitSince=Now", "PorterHeld+=", "PorterWaiting=Waiting",  # TendPorter
    "PorterLast=Now", "PorterStage=Stage", "PorterAt=Next"])
# The three places the cart is put, whitespace removed: drawn at the walk's west end (morning) or parked (midday), parked
# by ParkCart, and pulled behind her on stage 0. porter_hold() reads the numbers from these; any other cart move is UNKNOWN.
CART_MOVES = ["Cart->SetRelativeTransform(PorterPlace(Morning?FarX-1.25:CartX,Morning?WalkY:CartY,Morning?90.:0.))",
              "Cart->SetRelativeTransform(PorterPlace(CartX,CartY,0.))", "Cart->SetRelativeTransform(PorterPlace(X-1.25,Y,90.))"]


def porter_state_writes(texts, state=PORTER_STATE):
    pat = re.compile(r"(?<![\w&.>])(%s)(\+=|-=|\*=|/=|=(?!=)[^,;]*|\+\+|--)|(?:\+\+|--|(?<!&)&(?!&))(%s)\b" % (state, state))
    return sorted(m.group(0) for t in texts for m in pat.finditer(re.sub(r"\s+", "", blank(t))))


def _unit(v):
    n = math.sqrt(sum(c * c for c in v))
    req(n > 1e-12, "zero-length cart piece")
    return [c / n for c in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def cart_parts(code):
    """DrawCart's pieces as footprints in the cart's own frame, metres: [(x0, x1, y0, y1, what)]. Each is the exact
    axis-aligned bound of the piece as FPen/FKerbDetail draw it: P.Box (centred, W x D), P.Beam (a square prism of side
    W along its segment; side axes as FPen::Beam picks them), D.Spun (a frustum of the larger radius along its
    segment). Unparsed on any other statement, so an added piece cannot go unseen."""
    dc = re.sub(r"\s+", "", body(code, r"static void DrawCart\(FPen& P\)"))
    out = []

    def piece(st, env):
        m = req(re.fullmatch(r"(P\.Box|P\.Beam|D\.Spun)\((.*)\);", st), f"DrawCart statement {st[:40]!r}")
        args = split_top(m.group(2))

        def vec(a):
            v = [cexpr(x, env) for x in split_top(req(re.fullmatch(r"\{(.*)\}", a), "vector").group(1))]
            req(len(v) == 3, "3-vector")
            return v
        if m.group(1) == "P.Box":
            x, y, _, w, d, _ = (cexpr(a, env) for a in args[:6])
            out.append((x - abs(w) / 2, x + abs(w) / 2, y - abs(d) / 2, y + abs(d) / 2, "box"))
            return
        a, b, size = vec(args[0]), vec(args[1]), [cexpr(x, env) for x in args[2:4 if m.group(1) == "D.Spun" else 3]]
        u = _unit([q - p for p, q in zip(a, b)])
        if m.group(1) == "P.Beam":  # R=U x (|U.Z|<.95 ? Up : Forward), S=U x R, half side W/2
            r_ = _unit(_cross(u, [0, 0, 1] if abs(u[2]) < .95 else [1, 0, 0]))
            s_ = _cross(u, r_)
            ex, ey = (abs(size[0]) / 2 * (abs(r_[i]) + abs(s_[i])) for i in (0, 1))
        else:  # a ring of radius r about U: half extent r*sqrt(1-U_i^2) on axis i
            rad = max(abs(size[0]), abs(size[1]))
            ex, ey = (rad * math.sqrt(max(0., 1 - u[i] ** 2)) for i in (0, 1))
        out.append((min(a[0], b[0]) - ex, max(a[0], b[0]) + ex, min(a[1], b[1]) - ey, max(a[1], b[1]) + ey, m.group(1)[2:].lower()))
    for _, st in top_statements(dc):
        if re.fullmatch(r"constexpruint32(?:\w+=0x[0-9a-fA-F]+,)*\w+=0x[0-9a-fA-F]+;|FKerbDetailD\(P,\d+\);", st):
            continue
        loop = re.fullmatch(r"for\(doubleS:\{([^{}]*)\}\)(.*)", st)
        if loop:
            inner = loop.group(2)
            parts = [x for _, x in top_statements(inner[1:-1])] if inner.startswith("{") else [inner]
            for s in (cexpr(v, {}) for v in split_top(loop.group(1))):
                for x in parts:
                    piece(x, {"S": s})
        else:
            piece(st, {})
    req(len(out) >= 1, "DrawCart pieces")
    return out


def porter_hold(code):
    """The porter's hold rule on a68737b (Porter.inl, comments and #if 0 blanked), read into numbers: PorterBlocked's
    swept step (how far ahead it sweeps, the reach, the 'nearer than she already is' rule), PorterSeatFree's seat
    radius, the parking hold and its release, the CartBox, the cart's pieces and the places it is put, and the overlap
    counter. Unparsed unless the code has exactly this shape, so a model is never read from other code."""
    flat = re.sub(r"\s+", "", code)
    pb = re.sub(r"\s+", "", body(code, PB))
    m = req(re.fullmatch(
        r"constVStep=To-From;constdoubleLen=Step\.Size\(\);if\(Len<([\d.]+e-\d+)\)returnfalse;constVSweep=Step\+Step/Len\*([\d.]+);"
        r"autoNearer=\[&\]\(constV&Who\)\{constdoubleU=FMath::Clamp\(Dot\(Who-From,Sweep\)/Sweep\.SizeSquared\(\),0\.,1\.\);"
        r"constdoubleD=\(Who-\(From\+Sweep\*U\)\)\.Size\(\);returnD<([\d.]+)(&&D<\(Who-From\)\.Size\(\))?;\};"
        r"if\(Nearer\(Here\)\)returntrue;for\(intI=0;I<Pawn->StreetPeople\.Num\(\);\+\+I\)"
        r"if\(PorterResident\(I\)&&Nearer\(PorterResidentAt\(I\)\)\)returntrue;"
        r"for\(constauto&Vendor:Vendors\)if\(Nearer\(Vendor\.Foot\)\)returntrue;returnfalse;", pb),
        "PorterBlocked: her step swept ahead against the player, residents and vendors")
    sf = re.sub(r"\s+", "", body(code, r"bool PorterSeatFree\(const V& Seat\)const"))
    seat = req(re.fullmatch(r"if\(\(Here-Seat\)\.Size\(\)<([\d.]+)\)returnfalse;for\(intI=0;I<Pawn->StreetPeople\.Num\(\);\+\+I\)"
                            r"if\(PorterResident\(I\)&&\(PorterResidentAt\(I\)-Seat\)\.Size\(\)<[\d.]+\)returnfalse;returntrue;", sf),
               "PorterSeatFree: the player within a radius of her seat")
    sp = re.sub(r"\s+", "", body(code, r"void SeatPorter\(\)"))
    seq = ["constboolFresh=PorterStand!=B->Mesh||PorterPhase!=GMarketPhase;if(!Fresh&&!PorterDue)return;",
           "Cart=PorterPiece([](FPen&P){DrawCart(P);},B->Mesh);",
           "PorterDue=!PorterSeatFree(Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY);if(PorterDue)return;",
           "C->SetRelativeTransform(PorterPlace(FarX,WalkY,0.));", "C->SetCollisionEnabled(ECollisionEnabled::NoCollision);",
           "PorterAt=Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY;"]
    at_ = [sp.find(x) for x in seq]
    req(all(i >= 0 for i in at_) and at_ == sorted(at_) and depth_at(sp, at_[2]) == 0 and sp.count("PorterSeatFree") == 1,
        "SeatPorter: seated only once her seat is free, at the seat it checked")
    spawn = req(re.search(r"Cart->SetRelativeTransform\(PorterPlace\(Morning\?([^:?]+):CartX,Morning\?([^:?]+):CartY,Morning\?([\d.]+):0\.\)\);", sp),
                "the morning cart's first place")
    req(re.sub(r"\s+", "", body(code, r"void ParkCart\(\)")) ==
        "if(!Cart||PorterParked)return;auto*B=Blocks.Find({-12,4});constFSpindle*Stall=MothPitch();if(Stall&&CartBox(*Stall).Contains(Here))return;"
        "Cart->SetRelativeTransform(PorterPlace(CartX,CartY,0.));if(B&&Stall)B->Solid.Add(CartBox(*Stall));PorterParked=true;",
        "ParkCart: parks unless the player is in CartBox")
    req("FTransformPorterPlace(doubleX,doubleY,doubleYaw,doubleH=0.)const{returnFTransform(FRotator(0,Yaw,0),Z(X,Y,H)*100.)*PorterFrame;}" in flat,
        "PorterPlace: pitch-local metres and yaw")
    req("FBrickBlank;FPenPen(Blank);Draw(Pen);Pen.Finish(Pawn,V::ZeroVector);" in flat, "PorterPiece draws in its own frame")
    tp = re.sub(r"\s+", "", body(code, r"void TendPorter\(\)"))
    req(tp.startswith("SeatPorter();if(Cart&&!PorterParked&&(GMarketPhase==MarketMidday||PorterStage>=1||PorterGone))ParkCart();"
                      "if(!Porter.IsValid()||PorterStage<0)return;"), "TendPorter: seat, park, then walk")
    parking = req(re.search(r"constboolParking=Stall&&PorterStage==0&&Stage>=1&&CartBox\(\*Stall\)\.Contains\(Here\)"
                            r"(&&!\(PorterWaiting&&Now-PorterWaitSince>([\d.]+)\))?;", tp), "Parking")
    seq = ["constdoubleT=Now-PorterStart-PorterHeld;intStage=0;while(Stage<6&&T>=Stages[Stage])++Stage;",
           "boolPulling=false,Carrying=true,Stride=false;if(Stage==0){X=FMath::Lerp(FarX,CartX,T/Haul);Pulling=true;Stride=true;}",
           "constVNext=Stall?Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y:PorterAt;constboolBlocked=Stall&&PorterBlocked(PorterAt,Next);",
           parking.group(0),
           "constboolWaiting=Blocked||Parking;if(Waiting){if(!PorterWaiting){++PorterWaits;PorterWaitSince=Now;}PorterHeld+=Now-PorterLast;}",
           "PorterWaiting=Waiting;PorterLast=Now;Walking(Stride&&!Waiting);if(!Waiting){"]
    at_ = [tp.find(x) for x in seq]
    req(all(i >= 0 for i in at_) and at_ == sorted(at_) and all(depth_at(tp, i) == 0 for i in at_),
        "TendPorter: the schedule's next place, then the hold test on it, then the move")
    req(re.findall(r"Pulling(?:[-+*/|&^]?=(?!=))(\w*)", tp) == ["false", "true"] and "&Pulling" not in tp.replace("&&Pulling", ""),
        "she pulls the cart on stage 0 only")
    walk, end = brace_body(tp, at_[-1] + len(seq[-1]) - 1)
    pull = req(re.fullmatch(
        r"if\(Stage!=PorterStage\)\{if\(Stage==1&&Cart\)ParkCart\(\);if\(Stage==3&&!IceLanded\)\{if\(auto\*B=Blocks\.Find\(\{-12,4\}\)\)\{"
        r"IceLanded=PorterPiece\(\[\]\(FPen&P\)\{DrawIce\(P,[\d.]+\);\},B->Mesh\);IceLanded->SetRelativeTransform\([^;]*\);\}\}"
        r"UE_LOG\(LogTemp,Display,TEXT\(\"MOTHporter%sstage%dat%\.1fs\"\),\*PorterName,Stage,T\);PorterStage=Stage;\}"
        r"PorterBeat=Stage==3;Porter->SetRelativeTransform\(PorterPlace\(X,Y,Yaw-90\.\)\);PorterAt=Next;"
        r"if\(IceCarried\)IceCarried->SetVisibility\(Carrying\);if\(Pulling&&Cart\)Cart->SetRelativeTransform\(PorterPlace\(X([-+][\d.]+),Y,([\d.]+)\)\);",
        walk), "the move: stage change, her transform, PorterAt=Next, the cart behind her")
    over = req(re.fullmatch(r"if\(Stall\)\{for\(intI=0;I<Pawn->StreetPeople\.Num\(\);\+\+I\)if\(PorterResident\(I\)&&\(PorterResidentAt\(I\)-PorterAt\)"
                            r"\.Size\(\)<[\d.]+\)\+\+PorterBrushes;if\(\(Here-PorterAt\)\.Size\(\)<([\d.]+)\)\+\+PorterOverlaps;\}", tp[end:]),
               "overlap counter: every frame, held or not, after the move, at TendPorter's end")
    writes = re.findall(r"PorterOverlaps(?:\+\+|\+=|-=|--|=(?!=)[^,;]*)|(?:\+\+|--)PorterOverlaps|&PorterOverlaps", flat)
    req(writes.count("++PorterOverlaps") == 1 and writes.count("PorterOverlaps=0") == 2 and len(writes) == 3
        and "intPorterOverlaps=0," in flat and "PorterOverlaps=0;" in sp,
        "PorterOverlaps counted only by the overlap test, set to 0 only where declared and when she is seated")
    req('"MOTHporterwaits%dheld%.1fsoverlaps%dresidents%d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);' in flat,
        "the leave line logs PorterOverlaps")
    box = req(re.search(r"FObstacleCartBox\(constFSpindle&Stall\)const\{return\{Stall\.Centre\+Stall\.Axis\*CartX\+Left\(Stall\.Axis\)\*CartY,"
                        r"Stall\.Axis,V\(([\d.]+)\*\.5\+([\d.]+),([\d.]+)\*\.5\+([\d.]+)\)\};\}", flat), "CartBox")
    req(box.group(2) == box.group(4), "CartBox padded alike on both axes")
    # Round 4 (refuter): the ice block she carries. DrawIce's boxes on her rig at a fixed offset (cm), turned with her
    # (the rig faces its local +Y; her transform is PorterPlace(X,Y,Yaw-90)), shown on the stages that carry it.
    req("if(GMarketPhase==MarketEvening)return;Cart=PorterPiece(" in sp and "if(!Morning){ParkCart();return;}}PorterDue=" in sp,
        "SeatPorter: no cart in the evening; at midday the cart is drawn at its parked place and parked")
    ice = req(re.search(r"Porter=C;IceCarried=PorterPiece\(\[\]\(FPen&P\)\{DrawIce\(P,([\d.]+)\);\},C\);"
                        r"IceCarried->SetRelativeTransform\(FTransform\(FRotator\(0,0,0\),Z\(([-\d.]+),([-\d.]+),([-\d.]+)\)\)\);", sp),
              "the carried ice: DrawIce on her rig at a fixed offset, not turned")
    ox, oy = float(ice.group(2)) / 100., float(ice.group(3)) / 100.
    ice_parts = []
    for _, st in top_statements(re.sub(r"\s+", "", body(code, r"static void DrawIce\(FPen& P,double Size\)"))):
        b = req(re.fullmatch(r"P\.Box\((.*)\);", st), f"DrawIce statement {st[:40]!r}")
        x, y, _, w, d = (cexpr(a, {"Size": float(ice.group(1))}) for a in split_top(b.group(1))[:5])
        ice_parts.append((x - abs(w) / 2 + ox, x + abs(w) / 2 + ox, y - abs(d) / 2 + oy, y + abs(d) / 2 + oy, "ice"))
    req(ice_parts, "DrawIce pieces")
    req("doubleX=FarX,Y=WalkY,Yaw=0.;boolPulling=false,Carrying=true,Stride=false;if(Stage==0){" in tp, "her yaw 0 and the ice carried unless a stage says otherwise")
    yaw, carry = {}, {}
    for b in re.finditer(r"(?:else)?if\(Stage==(\d)\)\{([^{}]*)\}", tp):
        y_ = re.findall(r"(?<!\w)Yaw=([-\d.]+);", b.group(2))
        yaw[int(b.group(1))] = float(y_[0]) if y_ else 0.
        carry[int(b.group(1))] = "Carrying=false" not in b.group(2)
    req(sorted(yaw) == [0, 1, 2, 3, 4, 5], "a yaw for each stage")
    req(len(re.findall(r"(?<![\w.])Yaw(?:[-+*/]?=(?!=)|\+\+|--)", tp)) == 1 + sum(1 for b in re.finditer(r"(?:else)?if\(Stage==\d\)\{[^{}]*\bYaw=", tp))
        and len(re.findall(r"(?<![\w.])Carrying(?:[-+*/|&]?=(?!=))", tp)) == 1 + sum(not c for c in carry.values())
        and not re.search(r"&(?:Yaw|Carrying)\b", tp.replace("&&", "")), "Yaw and Carrying set only by the stage table")
    return {"ahead": float(m.group(2)), "reach": float(m.group(3)), "nearer": bool(m.group(4)), "eps": float(m.group(1)),
            "ice": ice_parts, "yaw": yaw, "carry": carry,
            "seat": float(seat.group(1)), "release": float(parking.group(2)) if parking.group(1) else None,
            "radius": float(over.group(1)), "pad": float(box.group(2)),
            "box": (float(box.group(1)) * .5 + float(box.group(2)), float(box.group(3)) * .5 + float(box.group(4))),
            "cart_spawn": (spawn.group(1), spawn.group(2), float(spawn.group(3))), "cart_pull": (float(pull.group(1)), float(pull.group(2))),
            "parts": cart_parts(code)}


def porter_blocked(a, b, p, hold):
    """PorterBlocked(From=a, To=b) for a still player at p, as the code computes it (pitch-local metres)."""
    sx, sy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(sx, sy)
    if n < hold["eps"]:
        return False
    wx, wy = sx + sx / n * hold["ahead"], sy + sy / n * hold["ahead"]
    u = min(1., max(0., ((p[0] - a[0]) * wx + (p[1] - a[1]) * wy) / (wx * wx + wy * wy)))
    d = math.hypot(p[0] - (a[0] + wx * u), p[1] - (a[1] + wy * u))
    return d < hold["reach"] and (not hold["nearer"] or d < math.hypot(p[0] - a[0], p[1] - a[1]))


def _placed(parts, ox, oy, yaw):
    """Cart pieces in pitch-local metres for a cart at (ox, oy) turned by yaw (a multiple of 90 degrees)."""
    q = round(yaw / 90.)
    req(abs(yaw - 90. * q) < 1e-9, f"cart yaw {yaw} is a multiple of 90")
    out = []
    for x0, x1, y0, y1, w in parts:
        # yaw 90 maps the cart's (x, y) to pitch (-y, x): FRotator yaw turns +X towards +Y, as Left() does.
        corners = [(x, y) for x in (x0, x1) for y in (y0, y1)]
        for _ in range(q % 4):
            corners = [(-y, x) for x, y in corners]
        xs, ys = [c[0] + ox for c in corners], [c[1] + oy for c in corners]
        out.append((min(xs), max(xs), min(ys), max(ys), w))
    return out


def _cart_gap(p, rects):
    return min(math.hypot(max(r[0] - p[0], 0., p[0] - r[1]), max(r[2] - p[1], 0., p[1] - r[3])) for r in rects)


def porter_walk_into(run, hold, dt=1 / 20):
    """Still-player block test by model, on the a68737b rule. For every place within the overlap radius of her path and
    every place within the player's padding (CartBox's 0.22 m) of anywhere the cart is put or pulled (0.05 m grid, plus
    points just inside the CartBox edges), a player stands still there from before she is seated. Frame by frame
    (dt), as TendPorter does it: she is seated only if no one is within the seat radius (else never; the cart stays
    where it was drawn); each frame her schedule's next place is tried with PorterBlocked(PorterAt,Next) and taken only
    if it passes, else she holds (her clock pauses, so the next frame tries the same step: with a still player, a
    swept-step hold is for good); the parking hold waits while the player is in CartBox and, after its release, gives
    up only the parking; PorterStage and PorterAt are last frame's. The cart is pulled at her X+offset on stage 0
    (swept between frames), parked at (CartX, CartY) once she has taken a stage 1 step unless the player is in CartBox,
    and otherwise left where it is. A cart piece counts as reaching the player when the player's point is within the
    padding of the piece's footprint.

    Returns one witness per place and kind, at the closest approach: (x, y, distance, stage, after the parking hold,
    kind). kind: 'walk' (she comes within the overlap radius after her first step), 'seated' (within it on her first
    step), 'cart pass' (the pulled cart reaches the player), 'cart parked' (parking puts the cart on the player),
    'cart spawn' (the cart is drawn on the player before she is seated), 'cart midday' (the cart is drawn at its parked
    place on the player when a midday starts), 'ice' (the ice block she carries reaches the player as she steps or turns),
    'ice seated' (the ice is on the player from her first frame)."""
    env, st = run["env"], run["st"]
    seat = run["where"](0, 0.0)
    path, t = [], 0.0
    while run["stage"](t) < 6:
        s = run["stage"](t)
        path.append((t, s) + tuple(run["where"](s, t)))
        t += dt
    req(len(path) > 2, "porter path")
    k1 = next((k for k, p in enumerate(path) if p[1] >= 1), len(path))
    pull_y = {round(p[3], 9) for p in path[:k1]}
    req(len(pull_y) == 1, "stage 0 runs along one line")
    off, pull_yaw = hold["cart_pull"]
    ce = dict(env)
    spawn = (cexpr(hold["cart_spawn"][0], ce), cexpr(hold["cart_spawn"][1], ce), hold["cart_spawn"][2])
    parts, pad, rad, (hx, hy) = hold["parts"], hold["pad"], hold["radius"], hold["box"]
    cx, cy = env["CartX"], env["CartY"]
    spawn_r = _placed(parts, *spawn)
    parked_r = _placed(parts, cx, cy, 0.)

    def pulled(j):  # the cart's footprint swept over stage-0 frames 0..j (it moves along X only)
        a = _placed(parts, path[0][2] + off, path[0][3], pull_yaw)
        b = _placed(parts, path[j][2] + off, path[j][3], pull_yaw)
        return [(min(r[0], q[0]), max(r[1], q[1]), min(r[2], q[2]), max(r[3], q[3]), r[4]) for r, q in zip(a, b)]
    full_pull = pulled(max(k1 - 1, 0))
    # The carried ice (round 4, refuter): on her rig, turned with her, on the stages that carry it. Between two frames of
    # one stage she moves along one axis, so the bound of the two placements is the swept footprint; at a stage change
    # she turns at once, so only the new placement counts.
    ice_local, ice_sw = hold.get("ice", []), [None] * len(path)
    if ice_local:
        prev = None
        for k, (_, s_, x, y) in enumerate(path):
            cur = _placed(ice_local, x, y, hold["yaw"][s_] - 90.) if hold["carry"][s_] else None
            if cur and prev and path[k - 1][1] == s_:
                req(abs(x - path[k - 1][2]) < 1e-12 or abs(y - path[k - 1][3]) < 1e-12, f"stage {s_} moves along one axis while she carries the ice")
                ice_sw[k] = [(min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]), a[4]) for a, b in zip(prev, cur)]
            else:
                ice_sw[k] = cur
            prev = cur
    step = max(math.hypot(b[2] - a[2], b[3] - a[3]) for a, b in zip(path, path[1:]))
    bound = max(step + hold["ahead"] + hold["reach"], rad) + .01
    size = max(1.3, bound)
    cells = collections.defaultdict(list)
    for k, (_, _, x, y) in enumerate(path):
        cells[(math.floor(x / size), math.floor(y / size))].append(k)
    g = .05
    cand = set()

    def grid(x0, x1, y0, y1, keep):
        for gx in range(math.floor(x0 / g), math.ceil(x1 / g) + 1):
            for gy in range(math.floor(y0 / g), math.ceil(y1 / g) + 1):
                if keep(gx * g, gy * g):
                    cand.add((round(gx * g, 3), round(gy * g, 3)))
    for _, _, x, y in path:
        grid(x - rad, x + rad, y - rad, y + rad, lambda px, py: (px - x) ** 2 + (py - y) ** 2 < rad * rad)
    for rects in [spawn_r, parked_r, full_pull] + [x for x in ice_sw if x]:
        for r in rects:
            grid(r[0] - pad, r[1] + pad, r[2] - pad, r[3] + pad, lambda px, py, r=r: _cart_gap((px, py), [r]) < pad)
    for k in range(-20, 21):  # just inside the CartBox edges, which a grid can step over
        fx = cx + hx * k / 20.5
        cand |= {(round(fx, 3), round(cy + sy * (hy - .005), 3)) for sy in (-1, 1)}
    out = []
    for px, py in sorted(cand):
        p = (px, py)
        in_box = abs(px - cx) < hx and abs(py - cy) < hy
        gap = _cart_gap(p, spawn_r)
        if gap < pad:
            out.append((px, py, round(gap, 2), -1, False, "cart spawn"))
        gm = _cart_gap(p, parked_r)
        if gm < pad:  # at midday (and when the phase turns to it) the cart is drawn at its parked place, whoever stands there
            out.append((px, py, round(gm, 2), -1, False, "cart midday"))
        if math.hypot(px - seat[0], py - seat[1]) < hold["seat"]:
            continue  # never seated while the player stands here; the cart stays where it was drawn
        near = sorted({k for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                       for k in cells.get((math.floor(px / size) + dx, math.floor(py / size) + dy), ())})
        stop = len(path)
        for k in near:
            if k and porter_blocked(path[k - 1][2:], path[k][2:], p, hold):
                stop = k
                break
        if k1 < stop and in_box and hold["release"] is None:
            stop = k1  # held before parking for as long as the player is in CartBox
        held_at = k1 if in_box else None  # a parking hold at k1, then (with a release) on as if never held
        best = None
        for k in near:
            if k >= stop:
                break
            d = math.hypot(px - path[k][2], py - path[k][3])
            if d < rad and (best is None or d < best[2]):
                best = (px, py, round(d, 2), path[k][1], held_at is not None and k >= held_at, "seated" if k == 0 else "walk")
        if best:
            out.append(best)
        for k in near:
            if k >= stop:
                break
            if ice_sw[k]:
                gi = _cart_gap(p, ice_sw[k])
                if gi < pad:
                    out.append((px, py, round(gi, 2), path[k][1], False, "ice seated" if k == 0 else "ice"))
                    break
        if gap < pad:
            continue  # the cart was already on them before it moved
        j = min(stop, k1) - 1
        if j >= 0:
            gp = _cart_gap(p, pulled(j))
            if gp < pad:
                out.append((px, py, round(gp, 2), 0, False, "cart pass"))
                continue
        if k1 < stop and not in_box:
            gk = _cart_gap(p, parked_r)
            if gk < pad:
                out.append((px, py, round(gk, 2), 1, False, "cart parked"))
    return out


def run_texts(r):
    """Run logs anywhere in the repository except the gate's own folders (Docs/AAA, Saved/AAA): .log and .txt, in any
    letter case (round 4: a failing 'real.LOG' was skipped while a passing 'a.txt' counted)."""
    bound, _ = game_outputs(r)
    return [(p, (r.root / p).read_text(encoding="utf-8", errors="replace")) for p in legacy_evidence(r.glob("**/*"))
            if p.lower().endswith((".log", ".txt"))] + [(rel, txt) for _, rel, txt, _ in bound if rel.lower().endswith((".log", ".txt"))]


# The porter's leave line as the engine writes it: a whole line, after the optional '[time][frame]' stamps and the
# 'LogTemp: Display: ' category. A quotation of it inside other text ("expected NOT: MOTH porter waits ...") is not a run.
LEAVE_LINE = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*(?:Log\w+:[ \t]*(?:\w+:[ \t]*)?)?MOTH porter waits (\d+) held ([\d.]+) s overlaps (\d+) residents (\d+)[ \t]*\r?$", re.M)
# Round 4: the contract's property is 'neither pass through the player nor trap the player'. The gate has no model of
# trapping (the parked CartBox is a solid; the porter and the moving cart are not), and the leave line counts only
# overlaps, so a clean model and a clean log are not enough for TESTED_ONLY.
TRAP_MISSING = ("a trapping argument or test: that the parked cart's CartBox (a solid) with the stall's own solids never "
                "encloses a player, and that she and the moving cart never pin one (the contract's second clause)")
# a68737b: SeatPorter, TendPorter and PorterPiece are pinned whole (comments blanked, whitespace removed). porter_hold()
# reads their numbers, but a statement it does not look for (a local 'const double FarX=-60.;' shadowing the seat,
# a scale on the rig or a piece) would change what is built without changing what it reads.
PORTER_PINS = {r"void SeatPorter\(\)": "059794372b3f43c2", r"void TendPorter\(\)": "a45a589a9c5d8f34",
               r"UProceduralMeshComponent\* PorterPiece\(": "d53e4f940d84fe6c"}
# Every call on the cart, the carried ice and the porter's rig anywhere in the source, whitespace removed. Any other
# (SetRelativeScale3D, ResetRelativeTransform, MoveComponent, SetWorldScale3D, ...) is UNKNOWN.
COMPONENT_CALLS = sorted(CART_MOVES + [
    "IceCarried->SetRelativeTransform(FTransform(FRotator(0,0,0),Z(0,34.,96.)))", "IceCarried->SetVisibility(Carrying)",
    "Porter->GetAnimationMode()", "Porter->PlayAnimation(Want,true)", "Porter->SetVisibility(false,true)",
    "Porter->SetRelativeTransform(PorterPlace(X,Y,Yaw-90.))", "Porter->DestroyComponent()"])


def sy09_r4(r, po, code, nocol, srcs):
    """SY-09 on the a68737b shape: her next step swept against the player, the seat kept clear, the cart modelled."""
    flats = [re.sub(r"\s+", "", blank(t)) for t in srcs]
    for h, fp in PORTER_PINS.items():
        req(_fp(body(code, h)) == fp, f"{h.split(chr(92))[0].split()[-1]} as read on a68737b (changed: re-read it)")
    # Every call on the cart, the carried ice or her rig (round 4: a rescale or reset of the cart went unseen).
    calls = sorted(m.group(0) for t in flats for m in re.finditer(
        r"(?<![\w>.])(?:Cart|IceCarried|Porter)(?:\.Get\(\))?->\w+(?:\((?:[^;()]|\((?:[^;()]|\([^;()]*\))*\))*\))?", t))
    req([c for c in calls if not c.startswith("Porter->AnimationData")] == COMPONENT_CALLS,
        f"the cart, the carried ice and her rig are moved only as modelled ({sorted(set(calls) ^ set(COMPONENT_CALLS))[:2]})")
    req(sum(len(re.findall(r"(?<!&)&Cart\b", t)) for t in flats) == 1 and not any(re.search(r"(?<![=!<>])=Cart[;,)]", t) for t in flats),
        "no alias of the cart pointer (only RetirePorter's destroy list takes its address)")
    req(sum(len(re.findall(r"(?<!&)&IceCarried\b", t)) for t in flats) == 1 and not any(re.search(r"(?<![=!<>])=IceCarried[;,)]", t) for t in flats)
        and not any(re.search(r"(?<![\w>.])(?:Porter|Cart|IceCarried)\.Get\(\)", t) for t in flats),
        "no alias of the ice or the rig")
    args = []
    for t in flats:
        for m in re.finditer(r"(?<=[(,])(?:Cart|IceCarried)(?=[,)])", t):
            if re.search(r"(?<![\w>.])(?:if|while)\($", t[:m.start()]):
                continue  # a test of the pointer
            a = max(t.rfind(";", 0, m.start()), t.rfind("{", 0, m.start()), t.rfind("}", 0, m.start())) + 1
            args.append(t[a:t.find(";", m.end())])
    req(args == ['if(Cart)Ok&=StartLoop(TEXT("WorksPorter"),Cart,Z(0,0,40.),0.f,true)'],
        f"the cart and the ice passed to no function but the porter's audio loop ({args[:2]})")
    # A counter reset through a neighbouring field's address ((&PorterBrushes)[-1]=0): no address of porter state, and the
    # raw memory calls in the source are the ones read on a68737b.
    addr = [m.group(0) for t in flats for m in re.finditer(r"(?<![&\w)\]])&(?:this->)?Porter\w*", t)]
    req(not addr, f"no address of porter state ({addr[:2]})")
    require_geometry_sites(r, "SY-09", memory_only=True)
    hold = porter_hold(code)
    req(hold["radius"] >= .45, f"overlap radius {hold['radius']} m is at least the 0.45 m it was set at")
    model = porter_model(po)
    req("CartY" in model["env"], "CartY")
    req(tuple(model["spawn"]) == ("FarX", "WalkY"), "she is seated at the seat PorterSeatFree checks")
    doc = r.text(DOC)
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    run = porter_run(model, speed)
    hits = porter_walk_into(run, hold)
    kinds = {k: [h for h in hits if h[5] == k] for k in ("walk", "seated", "cart pass", "cart parked", "cart spawn", "cart midday",
                                                         "ice", "ice seated")}
    after_hold = [h for h in kinds["walk"] if h[4]]
    parts = hold["parts"]
    fx = (round(min(p[0] for p in parts), 3), round(max(p[1] for p in parts), 3))
    fy = (round(min(p[2] for p in parts), 3), round(max(p[3] for p in parts), 3))
    walk_y = model["env"]["WalkY"]
    runs = [(p, int(a), float(b), int(c), int(d)) for p, txt in run_texts(r) for a, b, c, d in LEAVE_LINE.findall(txt)]
    bad = [x for x in runs if x[3] > 0]
    good = [x for x in runs if x[3] == 0 and x[1] >= 1]
    measured = (f"porter NoCollision {nocol}; holds when her next step, swept {hold['ahead']:g} m further, would come within "
                f"{hold['reach']:g} m of the player{' and nearer than she already is' if hold['nearer'] else ''} (no time release); "
                f"seated only with no one within {hold['seat']:g} m of her seat; parking hold while the player is in CartBox, "
                f"released after {hold['release']} s (parking only); cart (NoCollision) {len(parts)} pieces, footprint x {fx} y {fy} m "
                f"in its own frame, pulled at X{hold['cart_pull'][0]:+g} turned {hold['cart_pull'][1]:g} deg, player padding "
                f"{hold['pad']:g} m (CartBox's); modelled still-player places she comes within {hold['radius']:g} m of: "
                f"{len(kinds['walk'])} walking ({len(after_hold)} after the parking hold), {len(kinds['seated'])} seated onto; "
                f"places the cart reaches: {len(kinds['cart pass'])} pulled through, {len(kinds['cart parked'])} parked onto, "
                f"{len(kinds['cart spawn'])} drawn onto before she is seated, {len(kinds['cart midday'])} drawn onto when a midday starts; "
                f"places the carried ice reaches: {len(kinds['ice'])} as she steps or turns, {len(kinds['ice seated'])} from her first frame; "
                f"run logs with the leave line {len(runs)} (overlaps 0 with a hold: {len(good)}; overlaps > 0: {len(bad)})")
    gaps = ("Code reading can at best show that avoidance exists; 0 interpenetrations rests on a scripted block test. "
            "Her positions follow her schedule clock, which pauses while she holds (T=Now-PorterStart-PorterHeld). Her own "
            "hold cannot let a step end nearer than the reach to a player who stands still: a step that would is not "
            "taken, whatever the frame time; the model checks this at 20 frames/s. Her own reach is a point with the "
            "0.45 m overlap radius; the ice block she carries (DrawIce on her rig, 0.21 to 0.47 m in front of her, "
            "turned with her: in stage 1 she faces +Y while stepping towards the counter) and the cart are modelled by "
            "their footprint bounds, the player as a point padded by CartBox's 0.22 m. A midday (and the turn to it) "
            "draws the cart at its parked place at once; a block reload in the morning seats her afresh, which is the "
            "morning start modelled here. Not modelled: a moving player, residents and vendors (who do not avoid "
            "her), the cart's own collision with a player who walks into it (NoCollision: the parked cart's handles reach "
            "past CartBox, and a moving player can walk through any of it), and whether she or the cart can trap the "
            "player (the contract's second clause). The leave line counts only her centre against the player (0.45 m), "
            "not the cart or the ice, and is written only when a walk ends: a reseating (MothPitch() is null whenever the "
            "block is not at LOD 2) drops an unfinished walk's count. ")
    miss = []
    if kinds["walk"] or kinds["cart pass"] or kinds["cart parked"] or kinds["ice"]:
        v = DISPROVED
        notes = "Counterexample: "
        if kinds["cart pass"]:
            mid = (model["env"]["FarX"] + model["env"]["CartX"]) / 2  # the clearest: furthest off her line, mid-walk
            x, y, d, _, _, _ = max(kinds["cart pass"], key=lambda h: (round(abs(h[1] - walk_y), 3), -abs(h[0] - mid)))
            notes += (f"a player standing still at ({x}, {y}) m (pitch-local: along the row, across it), {abs(y - walk_y):.2f} m "
                      f"beside her stage 0 walk line, never holds her (her swept step stays {hold['reach']:g} m clear), "
                      f"and the NoCollision cart she pulls passes {d} m from their point, inside the {hold['pad']:g} m "
                      f"padding: the cart passes through them. ")
        if kinds["cart parked"]:
            hx, hy = hold["box"]  # the clearest: furthest outside CartBox
            x, y, d, _, _, _ = max(kinds["cart parked"], key=lambda h: (max(abs(h[0] - model["env"]["CartX"]) - hx,
                                                                            abs(h[1] - model["env"]["CartY"]) - hy), -h[2]))
            notes += (f"Parking puts the cart on a player standing still at ({x}, {y}) m, outside CartBox ({d} m from a "
                      f"cart piece): ParkCart checks only CartBox, and the handles reach past it. ")
        if kinds["ice"]:
            x, y, d, s, _, _ = max(kinds["ice"], key=lambda h: (round(abs(h[1] - walk_y), 3), -abs(h[0] - model["env"]["CartX"])))
            notes += (f"The ice block she carries reaches a player standing still at ({x}, {y}) m in stage {s}, {d} m from its "
                      f"footprint: her hold checks only her own point, and the ice turns with her. ")
        if kinds["walk"]:
            x, y, d, s, _, _ = min(kinds["walk"], key=lambda h: h[2])
            notes += f"She walks to {d} m of a player standing still at ({x}, {y}) m in stage {s}. "
        if after_hold:
            x, y, d, s, _, _ = min(after_hold, key=lambda h: h[2])
            notes += f"She resumes through a blocker after the parking hold: ({x}, {y}) m reached at {d} m in stage {s}. "
        notes += gaps
    elif bad:
        v, notes = DISPROVED, f"Counterexample: {bad[0][0]} logs overlaps {bad[0][3]}. " + gaps
    elif kinds["seated"] or kinds["cart spawn"] or kinds["ice seated"] or kinds["cart midday"]:
        # Placed onto someone standing there when she, the ice or the cart first appears: not a walk into them, but not 0
        # interpenetrations either. Held back from TESTED_ONLY, not called a counterexample.
        w = (kinds["seated"] or kinds["ice seated"] or kinds["cart spawn"] or kinds["cart midday"])[0]
        v, notes = UNKNOWN, gaps
        miss = [f"her seat, the ice she carries and the cart's first places (morning and midday) kept clear of a player "
                f"standing there (e.g. at ({w[0]}, {w[1]}) m), or a test that shows they are", TRAP_MISSING]
    elif good:
        v = UNKNOWN
        notes = gaps + f"Run log {good[0][0]}: waits {good[0][1]}, overlaps 0, residents {good[0][4]}. The log is not tied to this code's commit."
        miss = [TRAP_MISSING]
    else:
        v, notes = UNKNOWN, gaps
        miss = ["a scripted block-test log (.log/.txt outside Docs/AAA and Saved/AAA) with 'MOTH porter waits N held S s "
                "overlaps 0 residents R', N >= 1", TRAP_MISSING]
    return Result("SY-09", "systems", v, measured, "0 interpenetrations in a scripted block test",
                  [at(PORTER, po, "bool PorterBlocked("), at(PORTER, po, "bool PorterSeatFree("), at(PORTER, po, "const bool Parking="),
                   at(PORTER, po, "static void DrawCart("), at(PORTER, po, "if(Pulling && Cart)"), at(PORTER, po, "++PorterOverlaps")],
                  notes, missing=miss)


# ---- SY-09 on the e22c58a shape (round 5)
#
# Round 5 (1baaca7, 98b3d27): her hold also sweeps what moves with her (PorterSweeps: the cart she pulls and the ice she
# carries, turning with her, kept PorterPad from the player), she is seated only when her seat and the cart's and the
# ice's first places are clear (PorterSeatFree), and the cart is shown, parked and made solid only where it leaves the
# player PorterClear and closes no way (CartClear: CartGap, CartFreesPlayer, CartWay from CartLeavesWay). Every function
# the model reads is pinned whole as read on e22c58a (comments blanked, whitespace removed): any edit is UNKNOWN.
PORTER_PINS_R5 = {
    r"void SeatPorter\(\)": "50c7b0a3b3dc06af", r"void TendPorter\(\)": "ee124377d1cf942d",
    r"UProceduralMeshComponent\* PorterPiece\(": "d53e4f940d84fe6c",
    r"bool PorterBlocked\(const V& From,const V& To\)const": "f6db63ea5d319208",
    r"bool PorterSeatFree\(const FSpindle& Stall\)const": "eccda7e781dbc288",
    r"bool PorterSweeps\(const FSpindle& Stall,const FPorterPose& From,const FPorterPose& To\)const": "8dc9b033e2e39f1c",
    r"static double PorterBodyGap\(const V& P,const FPorterPose& Pose\)": "acc285777a9ed4c0",
    r"static double PorterRectGap\(": "9dc5e82ed9cc4c7c", r"void ParkCart\(\)": "a8039a0d82618156",
    r"bool CartClear\(const FSpindle& Stall\)": "5dc14a96f8acaf94", r"void PutCart\(double X,double Y,double Yaw,bool Show\)": "45630209453e2984",
    r"FObstacle CartBox\(const FSpindle& Stall\)const": "a117512136626c81",
    r"bool CartFreesPlayer\(const FSpindle& Stall\)const": "88747e30d3f354bf",
    r"bool CartLeavesWay\(const FSpindle& Stall\)": "4bc7fc8e9f10f4a4", r"void RetirePorter\(\)": "5f5db12421a71cdc",
    r"FTransform PorterPlace\(": "ef390e7fc1c772ce", r"static void DrawCart\(FPen& P\)": "c331de9223881ec6",
    r"static void DrawIce\(FPen& P,double Size\)": "dbe19e19bf3f59ea", r"void Walking\(bool On\)": "5e8cacd4a321ee0f"}
PB_SEAT_R5 = r"bool PorterSeatFree\(const FSpindle& Stall\)const"
PORTER_SWEEPS = r"bool PorterSweeps\(const FSpindle& Stall,const FPorterPose& From,const FPorterPose& To\)const"
# Every write to her hold, seat, parking and schedule state and to the cart's shown pose, anywhere in the source, as on
# e22c58a (whitespace removed; a declaration's first name on its line, and brace initialisers, are not listed).
PORTER_STATE_R5 = PORTER_STATE_R4 + r"|PorterPose|CartShown|CartAt|CartYaw|CartWay"
PORTER_STATE_WRITES_R5 = sorted([
    "CartAt=V(X", "CartAt=V::ZeroVector", "CartShown=Show", "CartShown=false", "CartShown=false", "CartWay=-1",
    "CartWay=CartLeavesWay(Stall)?1:0", "CartYaw=Yaw", "PorterAt=Next", "PorterAt=Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY",
    "PorterDue=!PorterSeatFree(*Stall)", "PorterDue=false", "PorterDue=false", "PorterGone=false", "PorterGone=false", "PorterGone=true",
    "PorterHeld+=", "PorterHeld=0.", "PorterHeld=0.", "PorterLast=0.", "PorterLast=Now", "PorterLast=PorterStart", "PorterParked=false",
    "PorterParked=false", "PorterParked=true", "PorterPose=Pose", "PorterPose={FarX", "PorterStage=-1", "PorterStage=-1", "PorterStage=0",
    "PorterStage=Stage", "PorterStart=FPlatformTime::Seconds()", "PorterWaitSince=0.", "PorterWaitSince=Now", "PorterWaiting=Waiting",
    "PorterWaiting=false"])
# Every call on the cart, the carried ice and her rig anywhere in the source (e22c58a: the cart moves only in PutCart; the
# counter exchange in Exchange.inl hides her rig while a poseable copy attached to it speaks).
COMPONENT_CALLS_R5 = sorted([
    "Cart->SetRelativeTransform(PorterPlace(X,Y,Yaw))", "Cart->SetVisibility(Show)",
    "IceCarried->SetRelativeTransform(FTransform(FRotator(0,0,0),Z(0,34.,96.)))", "IceCarried->SetVisibility(Carrying)",
    "Porter->DestroyComponent()", "Porter->GetAnimationMode()", "Porter->GetSkeletalMeshAsset()", "Porter->PlayAnimation(Want,true)",
    "Porter->SetRelativeTransform(PorterPlace(X,Y,Yaw-90.))", "Porter->SetVisibility(false,false)", "Porter->SetVisibility(false,true)",
    "Porter->SetVisibility(true,false)", "Porter->SetVisibility(true,false)"])
PORTER_GET_R5 = sorted(["constZAt=L.Porter?MouthOf(Porter.Get(),TEXT(\"head\")):MouthOf(Orso.Get(),TEXT(\"head\"));",
                        "Face->SetupAttachment(Porter.Get());", "PorterFace->CopyPoseFromSkeletalComponent(Porter.Get());"])
PUT_CART_R5 = sorted(["PutCart(Morning?FarX-1.25:CartX,Morning?WalkY:CartY,Morning?90.:0.,false)", "PutCart(FarX-1.25,WalkY,90.,true)",
                      "PutCart(CartX,CartY,0.,true)", "PutCart(X-1.25,Y,90.,true)"])
# Trapping (the contract's second clause) on e22c58a. The cart is a solid only once parked, and ParkCart parks only where
# CartLeavesWay found, on a 5 cm grid 2.5 m round CartBox against the solids Allowed() reads, every free cell next to the
# box connected round it (so a way that crossed its place still runs round it), and CartFreesPlayer found it leaves the
# player a way at least 2*CartWide wide where they had one. That argument is sound as far as it goes, but the gate cannot
# finish it: the solids are runtime state (Blocks, East/North); CartWay and CartRoom are read once a seating while a
# neighbouring block's solids can stream in or change LOD later without a re-check; the grid is 4-connected at 5 cm
# against rotated solids; Allowed() also refuses coach positions (CoachBlocks), which the flood ignores.
TRAP_MISSING_R5 = ("trapping: a scripted test in a bound run that parks the cart with the player standing at each place round "
                   "CartBox and shows a way out from each (or a log of CartLeavesWay's flood with the solids it read), and "
                   "a re-check of CartWay/CartRoom when a block within CartMargin of the cart changes LOD (the gate cannot "
                   "see the runtime solids, and the cached check can go stale)")


def porter_hold_r5(code):
    """The e22c58a hold, seat, sweep and parking rules (Porter.inl, comments and #if 0 blanked), read into numbers. All
    the functions read are pinned whole (PORTER_PINS_R5), so the regular expressions below read numbers from known text."""
    for h, fp in PORTER_PINS_R5.items():
        req(_fp(body(code, h)) == fp, f"{h.split(chr(92))[0].split()[-1]} as read on e22c58a (changed: re-read it)")
    flat = re.sub(r"\s+", "", code)
    fb = lambda h: re.sub(r"\s+", "", body(code, h))  # noqa: E731
    k = {}
    for decl in re.findall(r"staticconstexprdouble((?:\w+=-?[\d.]+,)*\w+=-?[\d.]+);", flat):
        for part in decl.split(","):
            n, v_ = part.split("=")
            req(n not in k, f"{n} declared once")
            k[n] = float(v_)
    for n in ("CartX", "CartY", "WalkY", "FarX", "CartSide", "CartHandles", "CartTail", "IceSide", "IceNear", "IceFar", "PorterPad", "PorterClear"):
        req(n in k and len(re.findall(r"(?<![\w.>])%s\s*(?:[-+*/]?=(?!=)|\+\+|--)|(?:\+\+|--|&)\s*%s\b" % (n, n), code)) == 1, f"{n}: one constant")
    pb = re.fullmatch(
        r"constVStep=To-From;constdoubleLen=Step\.Size\(\);if\(Len<([\d.]+e-\d+)\)returnfalse;constVSweep=Step\+Step/Len\*([\d.]+);"
        r"autoNearer=\[&\]\(constV&Who\)\{constdoubleU=FMath::Clamp\(Dot\(Who-From,Sweep\)/Sweep\.SizeSquared\(\),0\.,1\.\);"
        r"constdoubleD=\(Who-\(From\+Sweep\*U\)\)\.Size\(\);returnD<([\d.]+)&&D<\(Who-From\)\.Size\(\);\};"
        r"if\(Nearer\(Here\)\)returntrue;.*returnfalse;", fb(r"bool PorterBlocked\(const V& From,const V& To\)const"))
    req(pb, "PorterBlocked: her step swept ahead against the player")
    sw = fb(PORTER_SWEEPS)
    swm = req(re.fullmatch(
        r"if\(!To\.Pulls&&!To\.Carries\)returnfalse;constVStep\(To\.X-From\.X,To\.Y-From\.Y\);"
        r"constdoubleLen=Step\.Size\(\),Turn=FMath::FindDeltaAngleDegrees\(From\.Yaw,To\.Yaw\);"
        r"constVReach=Len<([\d.]+e-\d+)\?V::ZeroVector:Step\*\(\(Len\+([\d.]+)\)/Len\);"
        r"constintTurns=FMath::CeilToInt\(FMath::Abs\(Turn\)/([\d.]+)\),Steps=FMath::CeilToInt\(Reach\.Size\(\)/([\d.]+)\);"
        r"autoNearer=\[&\]\(constV&Who\)\{FPorterPoseAt=To;At\.X=From\.X;At\.Y=From\.Y;At\.Yaw=From\.Yaw;constdoubleWas=PorterBodyGap\(Who,At\);"
        r"doubleGap=Was;for\(intK=1;K<=Turns;\+\+K\)\{At\.Yaw=From\.Yaw\+Turn\*K/Turns;Gap=FMath::Min\(Gap,PorterBodyGap\(Who,At\)\);\}"
        r"At\.Yaw=To\.Yaw;for\(intK=1;K<=Steps;\+\+K\)\{At\.X=From\.X\+Reach\.X\*K/Steps;At\.Y=From\.Y\+Reach\.Y\*K/Steps;"
        r"Gap=FMath::Min\(Gap,PorterBodyGap\(Who,At\)\);\}returnGap<PorterPad&&Gap<Was;\};"
        r"if\(Nearer\(PorterLocal\(Stall,Here\)\)\)returntrue;.*returnfalse;", sw), "PorterSweeps: the cart and the ice swept against the player")
    bg = req(re.fullmatch(r"returnFMath::Min\(Pose\.Pulls\?CartGap\(P,Pose\.X-([\d.]+),Pose\.Y,([\d.]+)\):1\.e9,"
                          r"Pose\.Carries\?IceGap\(P,Pose\.X,Pose\.Y,Pose\.Yaw\):1\.e9\);",
                          fb(r"static double PorterBodyGap\(const V& P,const FPorterPose& Pose\)")), "PorterBodyGap")
    req("staticdoubleCartGap(constV&P,doubleX,doubleY,doubleYaw){returnPorterRectGap(P,V(X,Y),Yaw,-CartSide,CartSide,CartHandles,CartTail);}" in flat
        and "staticdoubleIceGap(constV&P,doubleX,doubleY,doubleYaw){returnPorterRectGap(P,V(X,Y),Yaw-90.,-IceSide,IceSide,IceNear,IceFar);}" in flat,
        "CartGap and IceGap: the code's footprints")
    req(fb(r"static double PorterRectGap\(") == "constVD=(P-Mid).GetRotated(-Yaw);returnFMath::Sqrt(FMath::Square(FMath::Max3(X0-D.X,0.,D.X-X1))"
        "+FMath::Square(FMath::Max3(Y0-D.Y,0.,D.Y-Y1)));", "PorterRectGap: distance to a turned rectangle")
    seat = req(re.match(r"constVSeat=Stall\.Centre\+Stall\.Axis\*FarX\+Left\(Stall\.Axis\)\*WalkY;constFPorterPoseFirst\{FarX,WalkY,([-\d.]+),true,true\};"
                        r"autoClear=\[&\]\(constV&Who\)\{return\(Who-Seat\)\.Size\(\)>=([\d.]+)&&PorterBodyGap\(PorterLocal\(Stall,Who\),First\)>=PorterPad;\};"
                        r"if\(!Clear\(Here\)\)returnfalse;", fb(PB_SEAT_R5)), "PorterSeatFree: her seat and the first poses clear")
    clear = req(re.fullmatch(r"if\(CartWay<0\)\{CartWay=CartLeavesWay\(Stall\)\?1:0;if\(!CartWay\)UE_LOG\(LogTemp,Warning,TEXT\(\"[^\"]*\"\)\);\}"
                             r"returnCartGap\(PorterLocal\(Stall,Here\),CartX,CartY,0\.\)>=PorterClear&&CartFreesPlayer\(Stall\);",
                             fb(r"bool CartClear\(const FSpindle& Stall\)")), "CartClear")
    req(fb(r"void ParkCart\(\)") == "if(!Cart||PorterParked)return;auto*B=Blocks.Find({-12,4});constFSpindle*Stall=MothPitch();"
        "if(!B||!Stall||!CartClear(*Stall)||!CartWay)return;PutCart(CartX,CartY,0.,true);B->Solid.Add(CartBox(*Stall));PorterParked=true;",
        "ParkCart: parks and shows the cart only when CartClear and CartWay")
    req(fb(r"void PutCart\(double X,double Y,double Yaw,bool Show\)") ==
        "Cart->SetRelativeTransform(PorterPlace(X,Y,Yaw));Cart->SetVisibility(Show);CartAt=V(X,Y);CartYaw=Yaw;CartShown=Show;", "PutCart")
    sp, tp = fb(r"void SeatPorter\(\)"), fb(r"void TendPorter\(\)")
    for x in ("Cart=PorterPiece([](FPen&P){DrawCart(P);},B->Mesh);constboolMorning=GMarketPhase==MarketMorning;"
              "PutCart(Morning?FarX-1.25:CartX,Morning?WalkY:CartY,Morning?90.:0.,false);if(!Morning){ParkCart();return;}}"
              "PorterDue=!PorterSeatFree(*Stall);if(PorterDue)return;",
              "C->SetRelativeTransform(PorterPlace(FarX,WalkY,-90.));C->SetCollisionEnabled(ECollisionEnabled::NoCollision);",
              "PorterPose={FarX,WalkY,0.,true,true};PutCart(FarX-1.25,WalkY,90.,true);"):
        req(x in sp, f"SeatPorter: {x[:50]}")
    req(tp.startswith("SeatPorter();if(Cart&&!PorterParked&&(GMarketPhase==MarketMidday||PorterStage>=1||PorterGone))ParkCart();"
                      "if(!Porter.IsValid()||PorterStage<0)return;"), "TendPorter: seat, park, then walk")
    parking = req(re.search(r"constboolParking=Stall&&PorterStage==0&&Stage>=1&&!CartClear\(\*Stall\)&&!\(PorterWaiting&&Now-PorterWaitSince>([\d.]+)\);", tp), "Parking")
    for x in ("constFPorterPosePose{X,Y,Yaw,Pulling,Carrying};constboolBlocked=Stall&&(PorterBlocked(PorterAt,Next)||PorterSweeps(*Stall,PorterPose,Pose));",
              "constboolWaiting=Blocked||Parking;if(Waiting){if(!PorterWaiting){++PorterWaits;PorterWaitSince=Now;}PorterHeld+=Now-PorterLast;}",
              "if(Stage==1&&Cart)ParkCart();", "PorterAt=Next;PorterPose=Pose;if(IceCarried)IceCarried->SetVisibility(Carrying);if(Pulling&&Cart)PutCart(X-1.25,Y,90.,true);"):
        req(x in tp, f"TendPorter: {x[:50]}")
    over = req(re.search(r"autoTouches=\[&\]\(constV&Who\)\{constVL=PorterLocal\(\*Stall,Who\);return\(Who-PorterAt\)\.Size\(\)<([\d.]+)\|\|"
                         r"PorterBodyGap\(L,PorterPose\)<([\d.]+)\|\|\(Cart&&CartShown&&CartGap\(L,CartAt\.X,CartAt\.Y,CartYaw\)<([\d.]+)\);\};"
                         r"for\(intI=0;I<Pawn->StreetPeople\.Num\(\);\+\+I\)if\(PorterResident\(I\)&&Touches\(PorterResidentAt\(I\)\)\)\+\+PorterBrushes;"
                         r"if\(Touches\(Here\)\)\+\+PorterOverlaps;\}$", tp), "overlap counter: her point, the ice and the cart, every frame")
    req(over.group(2) == over.group(3), "one player padding for the ice and the cart")
    writes = re.findall(r"PorterOverlaps(?:\+\+|\+=|-=|--|=(?!=)[^,;]*)|(?:\+\+|--)PorterOverlaps|&PorterOverlaps", flat)
    req(writes.count("++PorterOverlaps") == 1 and writes.count("PorterOverlaps=0") == 2 and len(writes) == 3 and "PorterOverlaps=0;" in sp,
        "PorterOverlaps counted only by the overlap test, set to 0 only where declared and when she is seated")
    req('"MOTHporterwaits%dheld%.1fsoverlaps%dresidents%d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);' in flat,
        "the leave line logs PorterOverlaps")
    # The stage table: her yaw, what she pulls and carries. Set nowhere else (TendPorter is pinned).
    req("doubleX=FarX,Y=WalkY,Yaw=0.;boolPulling=false,Carrying=true,Stride=false;if(Stage==0){" in tp, "her yaw 0, the ice carried, nothing pulled unless a stage says so")
    yaw, carry, pull = {}, {}, {}
    for b in re.finditer(r"(?:else)?if\(Stage==(\d)\)\{([^{}]*)\}", tp):
        y_ = re.findall(r"(?<!\w)Yaw=([-\d.]+);", b.group(2))
        yaw[int(b.group(1))] = float(y_[0]) if y_ else 0.
        carry[int(b.group(1))] = "Carrying=false" not in b.group(2)
        pull[int(b.group(1))] = "Pulling=true" in b.group(2)
    req(sorted(yaw) == [0, 1, 2, 3, 4, 5], "a yaw for each stage")
    off, pyaw = float(bg.group(1)), float(bg.group(2))
    req((off, pyaw) == (1.25, 90.) and "PutCart(X-1.25,Y,90.,true)" in tp and "PutCart(FarX-1.25,WalkY,90.,true)" in sp,
        "the cart is drawn where PorterBodyGap sweeps it, 1.25 m behind her, turned 90")
    # The code's footprints must hold what is drawn: DrawCart's pieces and DrawIce's boxes on her rig.
    parts = cart_parts(code)
    req(min(p[0] for p in parts) >= -k["CartSide"] - 1e-9 and max(p[1] for p in parts) <= k["CartSide"] + 1e-9
        and min(p[2] for p in parts) >= k["CartHandles"] - 1e-9 and max(p[3] for p in parts) <= k["CartTail"] + 1e-9,
        "DrawCart's pieces lie inside CartGap's footprint")
    ice = req(re.search(r"Porter=C;IceCarried=PorterPiece\(\[\]\(FPen&P\)\{DrawIce\(P,([\d.]+)\);\},C\);"
                        r"IceCarried->SetRelativeTransform\(FTransform\(FRotator\(0,0,0\),Z\(([-\d.]+),([-\d.]+),([-\d.]+)\)\)\);", sp), "the carried ice")
    ox, oy = float(ice.group(2)) / 100., float(ice.group(3)) / 100.
    ice_parts = []
    for _, st in top_statements(fb(r"static void DrawIce\(FPen& P,double Size\)")):
        b = req(re.fullmatch(r"P\.Box\((.*)\);", st), f"DrawIce statement {st[:40]!r}")
        x, y, _, w, d = (cexpr(a, {"Size": float(ice.group(1))}) for a in split_top(b.group(1))[:5])
        ice_parts.append((x - abs(w) / 2 + ox, x + abs(w) / 2 + ox, y - abs(d) / 2 + oy, y + abs(d) / 2 + oy, "ice"))
    req(min(p[0] for p in ice_parts) >= -k["IceSide"] - 1e-9 and max(p[1] for p in ice_parts) <= k["IceSide"] + 1e-9
        and min(p[2] for p in ice_parts) >= k["IceNear"] - 1e-9 and max(p[3] for p in ice_parts) <= k["IceFar"] + 1e-9,
        "DrawIce's boxes on her rig lie inside IceGap's footprint")
    return {"k": k, "eps": float(pb.group(1)), "ahead": float(pb.group(2)), "reach": float(pb.group(3)), "nearer": True,
            "sw_eps": float(swm.group(1)), "sw_ahead": float(swm.group(2)), "turn_step": float(swm.group(3)), "sw_step": float(swm.group(4)),
            "pull": (off, pyaw), "seat": float(seat.group(2)), "seat_yaw": float(seat.group(1)), "release": float(parking.group(1)),
            "radius": float(over.group(1)), "pad": k["PorterPad"], "pad_player": float(over.group(2)), "parts": parts, "ice": ice_parts,
            "yaw": yaw, "carry": carry, "pulls": pull}


def _rect_gap(p, mid, yaw, x0, x1, y0, y1):
    """PorterRectGap: (P-Mid).GetRotated(-Yaw), then the distance to the box X0..X1 by Y0..Y1."""
    a = math.radians(-yaw)
    dx, dy = p[0] - mid[0], p[1] - mid[1]
    lx, ly = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    return math.hypot(max(x0 - lx, 0., lx - x1), max(y0 - ly, 0., ly - y1))


def _delta_deg(a, b):
    """FMath::FindDeltaAngleDegrees(A, B): B - A wrapped to [-180, 180]."""
    d = (b - a) % 360.
    return d - 360. if d > 180. else d


def porter_walk_into_r5(run, hold, dt=1 / 20, t0=0.0, seat_x=None, only=None):
    """Still-player block test by model, on the e22c58a rule. A player stands still at each place (0.05 m grid, every
    place within the overlap radius of her path or within the player padding of any place the cart or the ice is drawn)
    from before the morning starts. As TendPorter does it: she is seated only if PorterSeatFree (her seat 0.6 m, the cart
    and the ice at their first pose PorterPad, by the code's footprints), else never (the cart stays hidden); each frame
    the schedule's next pose is tried with PorterBlocked(PorterAt,Next) || PorterSweeps(PorterPose,Pose), sampled exactly
    as the code samples it, and taken only if both pass, else she holds for good (her clock pauses, so the next frame
    tries the same move); the parking hold waits while CartClear fails and gives up only the parking after 'release'
    seconds. CartFreesPlayer and CartWay read runtime solids, so both outcomes are modelled: (A) the cart parks once its
    footprint is PorterClear from the player, (B) it never parks and stays where she left it. Contact is measured on what
    is drawn, not on the code's footprints: DrawCart's pieces and DrawIce's boxes (swept between frames of one stage, as
    they move), against the player point padded by the overlap counter's 0.22 m, and her centre against its 0.45 m.

    Returns [(x, y, gap, stage, scenario, kind)]: kind 'walk', 'ice', 'cart pass', 'cart parked', 'cart midday', 'seated'
    (anything already within reach on her first frame).

    Round 6: with seat_x she is seated at seat_x (her clock at t0, as if she had walked there) and only the places in
    only are tried, each as if her seat had been taken by that player (PorterSeatPast); the midday cart is not tried
    again there. Without them it is the e22c58a test unchanged."""
    k = hold["k"]
    env, st = run["env"], run["st"]
    pad, rad, padp = hold["pad"], hold["radius"], hold["pad_player"]
    off, pyaw = hold["pull"]
    side, back, tail = k["CartSide"], k["CartHandles"], k["CartTail"]
    poses, t = [], t0
    while run["stage"](t) < 6:
        s = run["stage"](t)
        x, y = run["where"](s, t)
        poses.append((x, y, hold["yaw"][s], hold["pulls"][s], hold["carry"][s], s))
        t += dt
    req(len(poses) > 2, "porter path")
    first = (env["FarX"] if seat_x is None else seat_x, env["WalkY"], hold["seat_yaw"], True, True, 0)

    def code_gap(p, ps):
        g_ = 1e9
        if ps[3]:
            g_ = min(g_, _rect_gap(p, (ps[0] - off, ps[1]), pyaw, -side, side, back, tail))
        if ps[4]:
            g_ = min(g_, _rect_gap(p, (ps[0], ps[1]), ps[2] - 90., -k["IceSide"], k["IceSide"], k["IceNear"], k["IceFar"]))
        return g_

    def sweep_samples(a, b):
        """The poses PorterSweeps(From=a, To=b) measures, in its order: (x, y, yaw, pulls, carries); None if it returns
        false at once."""
        if not b[3] and not b[4]:
            return None
        sx, sy = b[0] - a[0], b[1] - a[1]
        ln, turn = math.hypot(sx, sy), _delta_deg(a[2], b[2])
        rx, ry = (0., 0.) if ln < hold["sw_eps"] else (sx * (ln + hold["sw_ahead"]) / ln, sy * (ln + hold["sw_ahead"]) / ln)
        turns, steps = math.ceil(abs(turn) / hold["turn_step"]), math.ceil(math.hypot(rx, ry) / hold["sw_step"])
        out = [(a[0], a[1], a[2], b[3], b[4])]
        out += [(a[0], a[1], a[2] + turn * q / turns, b[3], b[4]) for q in range(1, turns + 1)]
        out += [(a[0] + rx * q / steps, a[1] + ry * q / steps, b[2], b[3], b[4]) for q in range(1, steps + 1)]
        return out

    def sweeps(p, samples):  # PorterSweeps for a still player at p: Gap<PorterPad && Gap<Was
        was = code_gap(p, samples[0])
        gap = min([was] + [code_gap(p, x) for x in samples[1:]])
        return gap < pad and gap < was

    def rect_box(mid, yaw, x0, x1, y0, y1):
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        xs = [mid[0] + lx * c - ly * s_ for lx in (x0, x1) for ly in (y0, y1)]
        ys = [mid[1] + lx * s_ + ly * c for lx in (x0, x1) for ly in (y0, y1)]
        return (min(xs), max(xs), min(ys), max(ys))

    def pose_boxes(ps):
        out = []
        if ps[3]:
            out.append(rect_box((ps[0] - off, ps[1]), pyaw, -side, side, back, tail))
        if ps[4]:
            out.append(rect_box((ps[0], ps[1]), ps[2] - 90., -k["IceSide"], k["IceSide"], k["IceNear"], k["IceFar"]))
        return out

    def union(boxes, grow):
        return (min(q[0] for q in boxes) - grow, max(q[1] for q in boxes) + grow, min(q[2] for q in boxes) - grow, max(q[3] for q in boxes) + grow)

    def placed(parts, x, y, yaw):
        return _placed(parts, x, y, yaw)

    def cart_at(ps):
        return placed(hold["parts"], ps[0] - off, ps[1], pyaw)

    def ice_at(ps):
        return placed(hold["ice"], ps[0], ps[1], ps[2] - 90.) if ps[4] else None

    def bound2(a, b):
        return [(min(r[0], q[0]), max(r[1], q[1]), min(r[2], q[2]), max(r[3], q[3]), r[4]) for r, q in zip(a, b)]
    # Drawn footprints per frame (swept from the frame before within one stage), and the cart's last pulled place.
    drawn_cart, drawn_ice = [], []
    for i, ps in enumerate(poses):
        prev = poses[i - 1] if i else None
        same = prev is not None and prev[5] == ps[5]
        c = cart_at(ps) if ps[3] else None
        drawn_cart.append(bound2(cart_at(prev), c) if c and same and prev[3] else c)
        ic = ice_at(ps)
        if ic and same and prev[4]:
            req(abs(ps[0] - prev[0]) < 1e-12 or abs(ps[1] - prev[1]) < 1e-12, f"stage {ps[5]} moves along one axis while she carries the ice")
            ic = bound2(ice_at(prev), ic)
        drawn_ice.append(ic)
    k1 = next((i for i, ps in enumerate(poses) if not ps[3]), len(poses))
    req(k1 > 0 and all(ps[3] for ps in poses[:k1]) and not any(ps[3] for ps in poses[k1:]), "she pulls the cart on stage 0 only")
    parked = placed(hold["parts"], env["CartX"], env["CartY"], 0.)
    # Per frame, what the rule measures (candidate-independent) and the box outside which neither test can hold her: the
    # swept footprints' box grown by PorterPad, and PorterBlocked's swept segment grown by its reach. The same for what
    # is drawn (contact). A 0.5 m grid indexes both, so each place is tested only on frames that can touch it.
    samples, block_box, touch_box = [], [], []
    for i, ps in enumerate(poses):
        a = poses[i - 1] if i else first
        sm = sweep_samples(a, ps)
        samples.append(sm)
        boxes = []
        if sm:
            boxes.append(union([q for x in (sm[0], sm[-1]) + tuple(sm[1:-1] if sm[0][2] != ps[2] else ()) for q in pose_boxes(x)], pad))
        sx, sy = ps[0] - a[0], ps[1] - a[1]
        ln = math.hypot(sx, sy)
        if ln >= hold["eps"]:
            ex, ey = a[0] + sx + sx / ln * hold["ahead"], a[1] + sy + sy / ln * hold["ahead"]
            boxes.append((min(a[0], ex) - hold["reach"], max(a[0], ex) + hold["reach"], min(a[1], ey) - hold["reach"], max(a[1], ey) + hold["reach"]))
        block_box.append(union(boxes, 0.) if boxes else None)
        tb = [(ps[0] - rad, ps[0] + rad, ps[1] - rad, ps[1] + rad)]
        tb += [union([q[:4] for q in rects], padp) for rects in (drawn_cart[i], drawn_ice[i]) if rects]
        touch_box.append(union(tb, 0.))
    cell = .5

    def index(boxes):
        ix = collections.defaultdict(list)
        for i, bx in enumerate(boxes):
            if bx is None:
                continue
            for cx_ in range(math.floor(bx[0] / cell), math.floor(bx[1] / cell) + 1):
                for cy_ in range(math.floor(bx[2] / cell), math.floor(bx[3] / cell) + 1):
                    ix[(cx_, cy_)].append(i)
        return ix
    bix, tix = index(block_box), index(touch_box)

    def inside(p, bx):
        return bx[0] <= p[0] <= bx[1] and bx[2] <= p[1] <= bx[3]
    g = .05
    cand = set()

    def grid(x0, x1, y0, y1, keep):
        for gx in range(math.floor(x0 / g), math.ceil(x1 / g) + 1):
            for gy in range(math.floor(y0 / g), math.ceil(y1 / g) + 1):
                if keep(gx * g, gy * g):
                    cand.add((round(gx * g, 3), round(gy * g, 3)))
    for ps in (poses if only is None else ()):  # round 6: with only, the places are given
        grid(ps[0] - rad, ps[0] + rad, ps[1] - rad, ps[1] + rad, lambda px, py, ps=ps: (px - ps[0]) ** 2 + (py - ps[1]) ** 2 < rad * rad)
    # Within one stage the cart and the ice move along one axis, so the union of a piece's drawn places is the bound of
    # its first and last: the candidates are the grid points within the padding of those swept pieces.
    per_stage = {}
    for i, ps in enumerate(poses):
        for what, rects in (("cart", drawn_cart[i]), ("ice", drawn_ice[i])):
            if rects:
                kk = (ps[5], what)
                per_stage[kk] = bound2(per_stage[kk], rects) if kk in per_stage else rects
    for rects in ([parked] + list(per_stage.values()) if only is None else ()):
        for rr in rects:
            grid(rr[0] - padp, rr[1] + padp, rr[2] - padp, rr[3] + padp, lambda px, py, rr=rr: _cart_gap((px, py), [rr]) < padp)
    seat = first[:2]
    out = []
    for p in sorted(cand if only is None else set(only)):
        px, py = p
        key = (math.floor(px / cell), math.floor(py / cell))
        gm = _cart_gap(p, parked)
        clear_a = _rect_gap(p, (env["CartX"], env["CartY"]), 0., -side, side, back, tail) >= k["PorterClear"]
        if clear_a and gm < padp and only is None:  # the midday cart (and the parked one, A) is shown only where CartClear holds
            out.append((px, py, round(gm, 2), -1, "A", "cart midday"))
        if math.hypot(px - seat[0], py - seat[1]) < hold["seat"] or code_gap(p, first) < pad:
            continue  # never seated while the player stands here; the cart stays hidden
        stop = len(poses)
        for i in sorted(set(bix.get(key, ()))):
            if not inside(p, block_box[i]):
                continue
            a = poses[i - 1] if i else first
            if porter_blocked(a[:2], poses[i][:2], p, hold) or (samples[i] and sweeps(p, samples[i])):
                stop = i
                break
        hits = []
        for i in sorted(set(tix.get(key, ()))):
            if i >= stop:
                break
            if not inside(p, touch_box[i]):
                continue
            ps = poses[i]
            d = math.hypot(px - ps[0], py - ps[1])
            if d < rad:
                hits.append((d, ps[5], "seated" if i == 0 else "walk"))
            if drawn_ice[i]:
                gi = _cart_gap(p, drawn_ice[i])
                if gi < padp:
                    hits.append((gi, ps[5], "seated" if i == 0 else "ice"))
            if drawn_cart[i]:
                gc = _cart_gap(p, drawn_cart[i])
                if gc < padp:
                    hits.append((gc, ps[5], "seated" if i == 0 else "cart pass"))
        for d, s_, kind in hits:  # the same in A and B: parking changes when she walks on, not where
            out.append((px, py, round(d, 2), s_, "A+B", kind))
        if k1 < stop and clear_a and gm < padp:
            out.append((px, py, round(gm, 2), 1, "A", "cart parked"))
    return out


_R5_CACHE = {}


def porter_hits_r5(model, hold, speed):
    """porter_walk_into_r5 at every value Beat can take, cached on what it reads (the tests run it on one fixture often)."""
    key = (repr(sorted((k_, v_) for k_, v_ in hold.items())), repr(sorted((k_, repr(v_)) for k_, v_ in model.items())), speed)
    if key not in _R5_CACHE:
        hits = []
        for b in model["beats"]:
            hits += porter_walk_into_r5(porter_run(model, speed, b), hold)
        _R5_CACHE[key] = sorted(set(hits))
    return _R5_CACHE[key]


def sy09_r5(r, po, code, nocol, srcs):
    """SY-09 on the e22c58a shape: her step and what moves with her swept, the seat and the cart's places kept clear."""
    flats = [re.sub(r"\s+", "", blank(t)) for t in srcs]
    seen = "".join(body(code, h) for h in PORTER_PINS_R5)
    macros = sorted(macro_names(r) & set(re.findall(r"\b[A-Za-z_]\w*\b", seen)))
    req(not macros, f"no macro named like an identifier the porter code reads ({macros[:3]})")
    writes = porter_state_writes(srcs, PORTER_STATE_R5)
    req(writes == PORTER_STATE_WRITES_R5, f"porter hold/schedule/cart state written only as modelled ({sorted(set(writes) ^ set(PORTER_STATE_WRITES_R5))[:3]})")
    calls = sorted(m.group(0) for t in flats for m in re.finditer(
        r"(?<![\w>.])(?:Cart|IceCarried|Porter)(?:\.Get\(\))?->\w+(?:\((?:[^;()]|\((?:[^;()]|\([^;()]*\))*\))*\))?", t))
    req([c for c in calls if not c.startswith("Porter->AnimationData")] == COMPONENT_CALLS_R5,
        f"the cart, the carried ice and her rig are moved only as modelled ({sorted(set(calls) ^ set(COMPONENT_CALLS_R5))[:2]})")
    gets = []
    for t in flats:
        for m in re.finditer(r"(?<![\w>.])(Porter|Cart|IceCarried)\.Get\(\)", t):
            a = max(t.rfind(";", 0, m.start()), t.rfind("{", 0, m.start()), t.rfind("}", 0, m.start())) + 1
            gets.append(t[a:t.find(";", m.end()) + 1])
    req(sorted(gets) == PORTER_GET_R5, f"her rig is read through .Get() only by the counter exchange ({sorted(set(gets) ^ set(PORTER_GET_R5))[:2]})")
    req(sum(len(re.findall(r"(?<!&)&Cart\b", t)) for t in flats) == 1 and not any(re.search(r"(?<![=!<>])=Cart[;,)]", t) for t in flats)
        and sum(len(re.findall(r"(?<!&)&IceCarried\b", t)) for t in flats) == 1 and not any(re.search(r"(?<![=!<>])=IceCarried[;,)]", t) for t in flats),
        "no alias of the cart or the ice (only RetirePorter's destroy list takes their address)")
    args = []
    for t in flats:
        for m in re.finditer(r"(?<=[(,])(?:Cart|IceCarried)(?=[,)])", t):
            if re.search(r"(?<![\w>.])(?:if|while)\($", t[:m.start()]):
                continue
            a = max(t.rfind(";", 0, m.start()), t.rfind("{", 0, m.start()), t.rfind("}", 0, m.start())) + 1
            args.append(t[a:t.find(";", m.end())])
    req(args == ['if(Cart)Ok&=StartLoop(TEXT("WorksPorter"),Cart,Z(0,0,40.),0.f,true)'],
        f"the cart and the ice passed to no function but the porter's audio loop ({args[:2]})")
    puts = sorted(m.group(0) for t in flats for m in re.finditer(r"(?<![\w>.])PutCart\([^;]*\)(?=;)", t))
    req(puts == PUT_CART_R5, f"the cart is put only where modelled ({sorted(set(puts) ^ set(PUT_CART_R5))[:2]})")
    addr = [m.group(0) for t in flats for m in re.finditer(r"(?<![&\w)\]])&(?:this->)?(?:Porter|Cart)\w*", t)]
    req(sorted(addr) == ["&Cart"], f"no address of porter or cart state ({[a for a in addr if a != '&Cart'][:2]})")
    moves = [m.group(1) for t in srcs for m in re.finditer(r"\bPorter\s*(?:\.\s*Get\s*\(\s*\)\s*)?->\s*(\w+)\s*\(", blank(t))]
    req(moves.count("SetRelativeTransform") == 1, "the porter is moved only by TendPorter's one transform")
    req(not any(re.search(r"PorterOverlaps\s*(?:\+\+|--|[-+*/]?=(?!=))|(?:\+\+|--|&)\s*PorterOverlaps", blank(r.text(rel)))
                for rel in r.glob(SRC + "*") if rel != PORTER and rel.endswith((".inl", ".cpp", ".h"))), "PorterOverlaps written only in Porter.inl")
    require_geometry_sites(r, "SY-09", memory_only=True)
    hold = porter_hold_r5(code)
    # Round 5 (second refuter): the pinned functions call helpers that were free (PorterLocal mirrored across the row hid
    # the player from every sweep, the seat and parking checks and the overlap counter), and Exchange.inl shows and hides
    # her rig: the whole of Porter.inl and Exchange.inl, TendMoth, MothPitch and Dot/Left are pinned as read on e22c58a.
    pins = porter_pins_r5(r)
    req(not pins, f"porter code as read on e22c58a ({', '.join(pins)} changed: re-read it)")
    req(hold["radius"] >= .45 and hold["pad_player"] >= .22, f"overlap radius {hold['radius']} m and padding {hold['pad_player']} m at least as set")
    model = read_porter_model(r, po)
    req(tuple(model["spawn"]) == ("FarX", "WalkY") and "CartY" in model["env"], "she is seated at the seat PorterSeatFree checks")
    req(all(abs(model["env"][n] - hold["k"][n]) < 1e-12 for n in ("CartX", "CartY", "WalkY", "FarX")), "one set of porter constants")
    doc = r.text(DOC)
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    # Round 5 (second refuter): at every pace the code can take, not only Spindle.md's label: PorterSpeed is
    # 1.0028/max(.3, PlayLength), so at most 1.0028/.3 m/s, and a slower pace only samples the same poses more finely.
    paces = sorted({speed, .3, 1.0028 / .3})
    hits = sorted({h for v_ in paces for h in porter_hits_r5(model, hold, v_)})
    kinds = {k_: [h for h in hits if h[5] == k_] for k_ in ("walk", "ice", "cart pass", "cart parked", "cart midday", "seated")}
    parts = hold["parts"]
    fx = (round(min(p[0] for p in parts), 3), round(max(p[1] for p in parts), 3))
    fy = (round(min(p[2] for p in parts), 3), round(max(p[3] for p in parts), 3))
    bound, why = game_outputs(r)
    runs = [(rel, int(a), float(b), int(c), int(d)) for _, rel, txt, _ in bound if rel.lower().endswith((".log", ".txt"))
            for a, b, c, d in LEAVE_LINE.findall(txt)]
    unbound_logs = [(p, int(a), int(c)) for p, txt in run_texts(r) for a, b, c, d in LEAVE_LINE.findall(txt) if p not in {x[0] for x in runs}]
    unbound_logs += [(p, int(a), int(c)) for p in r.glob(RUNS + "**/*") if p.lower().endswith((".log", ".txt"))
                     and p not in {x[0] for x in runs} for a, b, c, d in LEAVE_LINE.findall((r.root / p).read_text(encoding="utf-8", errors="replace"))]
    bad = [x for x in runs if x[3] > 0]
    good = [x for x in runs if x[3] == 0 and x[1] >= 1]
    k = hold["k"]
    measured = (f"porter NoCollision {nocol}; holds (no time release) when her next step, swept {hold['ahead']:g} m further, comes within "
                f"{hold['reach']:g} m of the player and nearer, or when the cart she pulls or the ice she carries, swept "
                f"{hold['sw_ahead']:g} m further in {hold['sw_step']:g} m and {hold['turn_step']:g} deg samples, comes within PorterPad "
                f"{hold['pad']:g} m and nearer; seated only with the player {hold['seat']:g} m from her seat and PorterPad from the cart "
                f"and the ice at their first pose; the cart shown, parked and solid only {k['PorterClear']:g} m clear (CartClear), "
                f"parking hold given up {hold['release']:g} s after the hold began (PorterWaitSince: any hold, so after a resident's hold "
                f"of {hold['release']:g} s she does not hold for parking at all; the model starts it at the parking); code footprints hold the drawing: cart "
                f"{len(parts)} pieces x {fx} y {fy} m inside +-{k['CartSide']:g} x [{k['CartHandles']:g}, {k['CartTail']:g}], ice inside "
                f"+-{k['IceSide']:g} x [{k['IceNear']:g}, {k['IceFar']:g}]; Beat {' and '.join(f'{b:g}' for b in model['beats'])} s modelled; "
                f"paces {[round(v_, 2) for v_ in paces]} m/s; modelled still-player places reached (drawn geometry, {hold['pad_player']:g} m padding; her centre {hold['radius']:g} m): "
                f"{len(kinds['walk'])} by her, {len(kinds['ice'])} by the ice, {len(kinds['cart pass'])} by the pulled cart, "
                f"{len(kinds['cart parked'])} parked onto, {len(kinds['cart midday'])} drawn onto at midday, {len(kinds['seated'])} on her first frame; "
                f"bound run logs with the leave line {len(runs)} (overlaps 0 with a hold: {len(good)}; overlaps > 0: {len(bad)}); "
                f"leave lines in unbound logs {len(unbound_logs)} (not evidence)")
    gaps = ("Code reading can at best show that avoidance exists; 0 interpenetrations rests on a scripted block test. Modelled: a player "
            "who stands still, at 20 frames/s, with CartFreesPlayer/CartWay either letting the cart park once it is PorterClear (A) or "
            "never (B), the drawn cart and ice swept between frames of one stage. Not modelled: a moving player (she, the cart and the ice "
            "are NoCollision; the overlap counter, now counting her point, the ice and the cart with 0.22 m, is the runtime check), "
            "residents and vendors, the landed ice block on the counter (placed at stage 3 without a check; not the porter or the moving "
            "cart), and the poseable copy the counter exchange attaches to her (it follows her pose). Her body is a point with a "
            "0.45 m reach, not checked against the Mara mesh as the cart is against DrawCart. Once she has left (stage 6) TendPorter "
            "returns before the overlap counter, so a cart left unparked on the walk (CartWay or CartClear refused it) is shown and "
            "not solid with nothing counting a player inside it. A frame longer than the shortest stage skips stages (TendPorter's "
            "while loop), and the stage-1 entry that parks the cart with them. ")
    miss = []
    walked = kinds["walk"] + kinds["ice"] + kinds["cart pass"] + kinds["cart parked"]
    placed_on = kinds["cart midday"] + kinds["seated"]
    src = [at(PORTER, po, "bool PorterBlocked("), at(PORTER, po, "bool PorterSweeps("), at(PORTER, po, "bool PorterSeatFree("),
           at(PORTER, po, "bool CartClear("), at(PORTER, po, "bool CartLeavesWay("), at(PORTER, po, "const bool Parking="),
           at(PORTER, po, "static void DrawCart("), at(PORTER, po, "++PorterOverlaps"), at(EXCHANGE, r.text(EXCHANGE), "double ExchangeBeat()")]
    if walked:
        x, y, d, s, sc, kind = min(walked, key=lambda h: h[2])
        v = DISPROVED
        notes = (f"Counterexample: a player standing still at ({x}, {y}) m (pitch-local) is reached by {kind} at {d} m in stage {s} "
                 f"(scenario {sc}). " + gaps)
    elif bad:
        v, notes = DISPROVED, f"Counterexample: {bad[0][0]} (bound run) logs overlaps {bad[0][3]}. " + gaps
    elif placed_on:
        w = placed_on[0]
        v, notes = UNKNOWN, gaps
        miss = [f"the cart's and her first places kept clear of a player standing there (e.g. at ({w[0]}, {w[1]}) m), or a test that shows they are",
                TRAP_MISSING_R5]
    elif good:
        v = UNKNOWN
        notes = gaps + f"Bound run log {good[0][0]}: waits {good[0][1]}, overlaps 0, residents {good[0][4]}."
        miss = [TRAP_MISSING_R5]
    else:
        v, notes = UNKNOWN, gaps
        miss = ["a scripted block-test log of this source (the player standing in her path, at the cart's and the ice's reach, and at "
                "the parking place) in a run folder whose run.json binds it, with 'MOTH porter waits N held S s overlaps 0 residents R', "
                "N >= 1" + (f" ({unbound_note(why)})" if why else ""), TRAP_MISSING_R5]
    if v == UNKNOWN:  # round 5 (second refuter): the runtime counter stops when she leaves, the cart may not have
        miss.append("a block test that also stands the player inside a cart left unparked on the walk after she has gone "
                    "(TendPorter returns before its overlap counter at stage 6)")
    return Result("SY-09", "systems", v, measured, "0 interpenetrations in a scripted block test", src, notes, missing=miss)


# ---------------------------------------------------------------- SY-09, round 6 (the round-10 porter)
#
# Rounds 7 to 10 changed the hold's shape: PorterBlocked(Stall,From,To,PoseFrom,PoseTo) returns who holds her (the
# player first, then vendors, then residents), her own step is StepNears and what moves with her PorterSweeps(From,To,
# Who,Ahead); residents step aside (StepAside); a still holder is walked round (PorterPlanRound) after 2.5 s; a taken
# seat moves her seat along her haul (PorterSeatPast); she takes one stage a tick. The round-6 model reads that shape,
# pinned whole as read on the round-10 tip (porter_pins_r6), and argues safety against a player who stands still in two
# parts: the schedule's own places by the e22c58a simulation (porter_walk_into_r5, her seat moved as the code moves it),
# and a way round by the hold's structure, since every place a plan picks is drawn only after the same hold passes.
PB_R6 = r"FPorterHold PorterBlocked\(const FSpindle& Stall,const V& From,const V& To,const FPorterPose& PoseFrom,const FPorterPose& PoseTo\)const"
# What TendPorter does with the hold, as read on the round-10 tip (whitespace removed): the move tried is the move drawn.
TEND_HOLD_R6 = (
    "constVNext=Stall?Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y:PorterAt;",
    "constFPorterHoldBy=Stall?PorterBlocked(*Stall,PorterAt,Next,PorterPose,Pose):FPorterHold();constboolBlocked=By.Kind!=HeldByNoOne;",
    "constboolParkWait=Stall&&PorterStage==0&&Stage>=1&&!CartClear(*Stall);",
    "constboolWaiting=Blocked||Parking;",
    "if(!Waiting){if(Stage!=PorterStage){if(Stage==1&&Cart)ParkCart();",
    "Porter->SetRelativeTransform(PorterPlace(X,Y,Yaw-90.));PorterAt=Next;PorterPose=Pose;if(IceCarried)IceCarried->SetVisibility(Carrying);"
    "if(Pulling&&Cart)PutCart(X-1.25,Y,90.,true);",
)
# The 'Known' points of the block test (PorterBlock.inl's BlockKnown, pitch-local metres): each names a counterexample an
# earlier gate model found. A bound block test must cover them.
TRAP_CODE_R6 = ("a re-check of CartWay/CartRoom when a block within CartMargin of the cart changes LOD (CartWay is still read "
                "once a seating, from the solids of that moment, so a block that streams in or changes LOD later is never "
                "re-checked; the block test rebuilds the Moth block afresh for every point and cannot show this)")
AFTER_LEAVE_R6 = ("a block test that also stands the player inside a cart left unparked on the walk after she has gone "
                  "(TendPorter still returns before its overlap counter at stage 6)")


AFTER_LEAVE_R8 = ("a block test that also stands the player inside a cart left unparked, or held mid-roll, on the walk after she has "
                  "gone (TendPorter still returns before its overlap counter at stage 6, and ParkCart rolls the cart on after she has left)")


# Gate round 10 (b56a353): the solid roll and the re-read ways, in SY-09's note and missing list.
SOLID_ROLL_NOTE_R10 = (
    "since b56a353 the cart is solid where it is drawn while it rolls: each applied step that does not end the roll draws it "
    "(PutCart), drops the previous step's solid (DropRollSolid: every entry of the Moth block's solids equal, field for field, to "
    "RollSolid) and adds CartBoxAt at the drawn pose and yaw, the drawn footprint padded {pad:g} m on both axes, only if "
    "CartLeavesWayAt holds for that box against the solids without it (the roll's own solid left out; the parked CartBox is not "
    "yet added); otherwise that step is passable, as before. A held step returns before all of this, so a held roll keeps the "
    "transient solid of the pose it is drawn at. The end of the roll and RetirePorter drop it, and only then is the parked "
    "CartBox added, so at most one cart solid stands at a time and it stands where the cart is drawn (a Moth block rebuilt "
    "under it is a new mesh, which re-seats her). The solid is found again by exact float equality with the stored copy, "
    "which TArray::Add keeps bit for bit; at yaw 0 CartBoxAt is round 8's CartBox exactly (GetRotated(0) turns by cos 1, "
    "sin 0). A roll step's way check is CartLeavesWayAt without the CartRoom pass, so a transient solid may leave the player "
    "only a way narrower than CartWide (CartFreesPlayer is asked only before parking). TendCartWay keeps CartSign, a 32-bit "
    "hash of the LOD 1+ solids within CartLeavesWayAt's reach of the parked CartBox (the roll's solid and the parked CartBox "
    "left out); on a change, an unparked cart's CartWay is read again before it parks, and a parked cart whose CartBox would "
    "now close a way loses its solid (CartWay 0: shown and passable for the rest of the seating, its solid never put back). "
    "Not covered by that: a change the hash does not see (a collision, 1 in 2^32 a change); a reading after an empty "
    "neighbourhood (CartSign 0 doubles as 'not yet read', so the next reading is taken as a first one and re-checks "
    "nothing); the transient solid of a held roll (its neighbourhood is not in the signature, and it is never tested "
    "again); and the parked re-test itself (see the missing list). Cost: CartNearSign walks every solid of every LOD 1+ "
    "block each frame the cart exists (no distance cut by block), and each applied roll step runs a whole CartLeavesWayAt "
    "({nx} x {ny} = {cells} cells, each against every solid near) once a frame for the length of the roll, where round 8 "
    "ran it once a seating. ")
CORNER_NOTE_R10 = (
    "CartRollClear {clear:g} m is a Euclidean gap from the drawn footprint, but the solid is that footprint padded {pad:g} m "
    "along each of its axes, whose corners reach {corner:.3f} m: a step can be taken with a still player inside the new "
    "solid at a corner (within {pad:g} m on both axes and at least {clear:g} m away, e.g. 0.215 m and 0.215 m, 0.304 m). "
    "The overlap counter ({pad_player:g} m, Euclidean) does not count that, and Step lets the player out by any step that "
    "ends outside, but Allowed() refuses their point while that solid stands: a block-test point that ends there logs "
    "stand=0 and trapped=1. ")
TRAP_CODE_R10 = (
    "a parked re-check that is the parking test: TendCartWay runs CartLeavesWayAt(CartBox,false) with the parked cart's own "
    "solid still among the solids it tests against (CartLeavesWayAt leaves out only the roll's solid), and the box's -X and "
    "-Y edges lie exactly on its {nx} x {ny} grid (CartMargin is a whole number of CartCell), so the cells on those edges are "
    "solid or free by the rounding of the stall's axis; a free cell beside the box that is marked solid drops out of the "
    "ring, and a side all of whose cells are marked so is not checked at all, so a way closed on that side is not seen; and "
    "a re-check of a held roll's transient solid when the solids round it change (the signature reads the parking place "
    "only, and an unparked cart only has CartWay reset)")
TRAP_CODE_R10B = (
    "a parked re-check that is the parking test: TendCartWay runs CartLeavesWayAt(CartBox,false) with the parked cart's own "
    "solid still among the solids it tests against (CartLeavesWayAt leaves out only the roll's solid); and a re-check of a "
    "held roll's transient solid when the solids round it change (the signature reads the parking place only)")
CORNER_R10 = ("a roll step that never puts its solid round a still player: CartRollClear ({clear:g} m) at least the solid's "
              "corner reach ({corner:.3f} m, the {pad:g} m pad on both axes), or the step tested against the padded box itself")
AFTER_LEAVE_R10 = ("a block test that also stands the player at a cart left unparked on the walk after she has gone: left where "
                   "she let it go (never solid), or held mid-roll (solid only where that step passed CartLeavesWayAt) "
                   "(TendPorter still returns before its overlap counter at stage 6, and ParkCart rolls the cart on after she has left)")


# Gate round 11 (0c2b142): the held roll, the re-read ways and the after-she-has-gone evidence, in SY-09's note and
# missing list.
SOLID_ROLL_NOTE_R11 = (
    "since b56a353 the cart is solid where it is drawn while it rolls: each applied step that does not end the roll draws it "
    "(PutCart), drops the previous step's solid (DropRollSolid: every entry of the Moth block's solids equal, field for field, to "
    "RollSolid) and adds CartBoxAt at the drawn pose and yaw, the drawn footprint padded {pad:g} m on both axes, only if "
    "CartLeavesWayAt holds for that box against the solids without it; otherwise that step is passable. Since 0c2b142 a step "
    "held by CartRollClear (the player or a resident within {clear:g} m of the pose it would draw) drops the solid before it "
    "returns, so a roll held that way leaves the cart passable where it stands. A roll held by ParkCart's first gate (CartClear: "
    "the player within PorterClear {porter_clear:g} m of the parked footprint, or CartFreesPlayer false; or CartWay 0) returns "
    "before that, keeping the last step's solid; for a player who stands still that gate does not change during a roll (it "
    "passed when the roll began, and Here, CartRoom and CartWay stay as they were unless the solids round the parked place "
    "change), so in a block test a held roll is passable, but a player who walks to within PorterClear of the parked place "
    "mid-roll holds it with its solid up. The end of the roll and RetirePorter drop the transient solid, and only then is the "
    "parked CartBox added, so at most one cart solid stands at a time and it stands where the cart is drawn. CartLeavesWayAt and "
    "CartNearSign leave out the roll's own solid and any copy of the box tested (SameSolid), so the parked re-check in "
    "TendCartWay is the parking test (the parked CartBox no longer tests against itself) and a held roll's solid, re-read there "
    "too, is tested as its step tested it; both read the LOD 1+ blocks whose site is within {cut:g} m of the box's centre, as "
    "Allowed() reads those within {cut:g} m of each point (a block whose site is within the grid's reach, {reach:.2f} m, of "
    "{cut:g} m from the centre could be read by one and not the other; that matters only if one of its solids reaches into "
    "the grid, at least {cut_less:.1f} m from its own site, which the gate does not bound). CartSignRead says the signature has been "
    "read, so an empty neighbourhood (CartSign 0) is no longer taken as a first reading. On a change of that signature an "
    "unparked cart's CartWay is read again before it parks, a held roll's solid that would now close a way is taken away, and "
    "a parked cart whose CartBox would now close a way loses its solid (CartWay 0: shown and passable for the rest of the "
    "seating). Not covered by that: a change the hash does not see (a collision, 1 in 2^32 a change), and solids near a held "
    "roll's pose but beyond the parked place's reach (the signature reads the parked place only; see the missing list). A roll "
    "step's way check skips the CartRoom pass, so a transient solid may leave the player only a way narrower than CartWide "
    "(CartFreesPlayer is asked only before parking). Cost: CartNearSign walks the solids of every LOD 1+ block within {cut:g} m "
    "each frame the cart exists, and each applied roll step runs a whole CartLeavesWayAt ({nx} x {ny} = {cells} cells, each "
    "against every solid near) once a frame for the length of the roll. ")
TRAP_CODE_R11 = (
    "a re-check of a held roll's transient solid against every solid its own way check reads: a roll held by ParkCart's "
    "CartClear/CartWay gate (a player within PorterClear of the parked footprint mid-roll, or CartWay read 0 again) keeps its "
    "last step's solid, and TendCartWay re-reads it only when CartNearSign, which reads the solids round the parked place, "
    "changes; solids round the held pose, up to the length of the roll away from the parked place, are not in the signature "
    "(a step solid of that kind, held then by CartRollClear, which now drops it, closed her way round the player at e19a818's "
    "point 3)")
CORNER_OK_R11 = (
    "CartRollClear {clear:g} m is at least the solid's corner reach ({corner:.3f} m, the {pad:g} m pad on both axes), and "
    "FObstacle::Contains is strict, so no step puts its solid round a player who stood still; the parked solid is added only "
    "with the player {porter_clear:g} m clear (CartClear). ")
# Gate round 12 (d14bf47): the first gate's hold drops the solid too, so no held roll keeps one and TRAP_CODE_R11 closes.
_HELD_START_OLD_R11 = (
    "A roll held by ParkCart's first gate (CartClear: "
    "the player within PorterClear {porter_clear:g} m of the parked footprint, or CartFreesPlayer false; or CartWay 0) returns "
    "before that, keeping the last step's solid; for a player who stands still that gate does not change during a roll (it "
    "passed when the roll began, and Here, CartRoom and CartWay stay as they were unless the solids round the parked place "
    "change), so in a block test a held roll is passable, but a player who walks to within PorterClear of the parked place "
    "mid-roll holds it with its solid up. ")
_HELD_START_R12 = (
    "Since d14bf47 a roll held by ParkCart's first gate (CartClear: the player within PorterClear {porter_clear:g} m of the "
    "parked footprint, or CartFreesPlayer false; or CartWay 0) drops the solid as well before it returns, so every held roll "
    "is passable where it stands and a roll's solid stands only where the cart was drawn by a step that was not held. ")
AFTER_LEAVE_R11 = ("a block test that also stands the player at a cart left unparked on the walk after she has gone, {missing} "
                   "(TendPorter still returns before its overlap counter at stage 6, and ParkCart rolls the cart on after she has left)")


def after_leave_seen(blocks):
    """Gate round 11: the points of bound, safe block tests where every point left, at which the cart was left unparked after
    she had gone and the trap line still found the player free: 'held', a roll began and was held to the end of the point
    (no 'parked after rolling' after it, parked=0); 'unrolled', the cart was shown (cart= a distance), let go (stage 1
    reached) and never rolled (left where she let it go). Each with left=1 and trapped=0. The harness ends a point she left only once the cart parked
    or 2 s after she left, and BlockMeasure still sweeps the cart while she is hidden, so the point's line and its trap
    line cover the cart after she has gone."""
    held, unrolled = [], []
    for rel, b_, (s_, l_, t_, j) in blocks:
        if not l_:
            continue
        for p in b_["points"]:
            # Stage 1 reached: she let the cart go (PorterLeave destroys a cart she still pulls, so before that there is
            # no cart left behind).
            if not (p["left"] and p["stage"] >= 1 and not p["parked"] and p["trap"] and not p["trap"]["trapped"]
                    and not p["trap"]["parked"] and p["trap"]["after"] != 0 and p["cart"] is not None):
                continue
            if p["rolls"] and p["roll_held"]:
                held.append((rel, p["i"], p["x"], p["y"], p["cart"]))
            elif not p["rolls"]:
                unrolled.append((rel, p["i"], p["x"], p["y"], p["cart"]))
    return held, unrolled


def after_leave_note(held, unrolled):
    """Gate round 11: SY-09's note on the bound points that stood the player at a cart left unparked after she had gone."""
    if not held and not unrolled:
        return ""
    say = lambda xs: "; ".join(f"{rel} point {i} ({x:g}, {y:g}; the cart came {c:g} m from the player over the point)" for rel, i, x, y, c in xs[:3])  # noqa: E731
    return ("After she has gone (bound block tests where every point left; each point ends 2 s after she left unless the cart "
            "parks, the cart still swept, then its trap line): "
            + (f"a cart held mid-roll at {say(held)}" if held else "")
            + ("; " if held and unrolled else "")
            + (f"a cart left where she let it go, never rolled, at {say(unrolled)}" if unrolled else "")
            + "; at each the player stood still, parked=0 and trapped=0. These are the places run, for 2 s after she left, not "
              "every place or a longer wait. ")


def porter_hold_r6(code, model):
    """The round-10 hold, seat, sweep, parking and overlap rules (Porter.inl, comments and #if 0 blanked) read into the
    numbers porter_walk_into_r5 takes, and the seat-past rule. Porter.inl is pinned whole (porter_pins_r6), so these
    read numbers from known text; each also fails cleanly if the text moves."""
    flat = re.sub(r"\s+", "", code)
    fb = lambda h: re.sub(r"\s+", "", body(code, h))  # noqa: E731
    k = {}
    for decl in re.findall(r"staticconstexprdouble((?:\w+=-?[\d.]+,)*\w+=-?[\d.]+);", flat):
        for part in decl.split(","):
            n, v_ = part.split("=")
            req(n not in k, f"{n} declared once")
            k[n] = float(v_)
    for n in ("CartX", "CartY", "WalkY", "FarX", "CartSide", "CartHandles", "CartTail", "IceSide", "IceNear", "IceFar", "PorterPad", "PorterClear"):
        req(n in k and len(re.findall(r"(?<![\w.>])%s\s*(?:[-+*/]?=(?!=)|\+\+|--)|(?:\+\+|--|&)\s*%s\b" % (n, n), code)) == 1, f"{n}: one constant")
    # Gate round 7 (round 11): StepNears and PorterSweeps take the hold's reach and pad as a last parameter whose default is
    # the hold's own (0.55 m, PorterPad); the way round passes PorterRoundSlack more. PorterBlocked's player line (read
    # below) passes four arguments, so the hold is the default: the parameter is read as that default.
    sn_head = r"static bool StepNears\(const V& From,const V& To,const V& Who,double Ahead(?:,double HoldReach=([\d.]+))?\)"
    snh = req(re.search(sn_head, code), "StepNears")
    sn_text = fb(sn_head)
    if snh.group(1) is not None:
        req(sn_text.count("HoldReach") == 1 and sn_text.endswith("returnD<HoldReach&&D<(Who-From).Size();"), "StepNears: HoldReach only in its return")
        sn_text = sn_text.replace("returnD<HoldReach&&", f"returnD<{snh.group(1)}&&")
    sn = req(re.fullmatch(
        r"constVStep=To-From;constdoubleLen=Step\.Size\(\);if\(Len<([\d.]+e-\d+)\)returnfalse;constVSweep=Step\+Step/Len\*Ahead;"
        r"constdoubleU=FMath::Clamp\(Dot\(Who-From,Sweep\)/Sweep\.SizeSquared\(\),0\.,1\.\);"
        r"constdoubleD=\(Who-\(From\+Sweep\*U\)\)\.Size\(\);returnD<([\d.]+)&&D<\(Who-From\)\.Size\(\);",
        sn_text), "StepNears: her step swept ahead, held only nearer")
    pb = req(re.match(r"if\(StepNears\(From,To,Here,([\d.]+)\)\|\|PorterSweeps\(PoseFrom,PoseTo,PorterLocal\(Stall,Here\),([\d.]+)\)\)"
                      r"return\{HeldByPlayer,-1\};", fb(PB_R6)), "PorterBlocked: the player first, her step and what moves with her")
    req(pb.group(1) == pb.group(2), "one look-ahead for her step and the sweep")
    sw_head = r"static bool PorterSweeps\(const FPorterPose& From,const FPorterPose& To,const V& Who,double Ahead(,double HoldPad=PorterPad)?\)"
    swh = req(re.search(sw_head, code), "PorterSweeps")
    sw_text = fb(sw_head)
    if swh.group(1):
        req(sw_text.count("HoldPad") == 1 and sw_text.endswith("returnGap<HoldPad&&Gap<Was;"), "PorterSweeps: HoldPad only in its return")
        sw_text = sw_text.replace("returnGap<HoldPad&&", "returnGap<PorterPad&&")
    swm = req(re.fullmatch(
        r"if\(!To\.Pulls&&!To\.Carries\)returnfalse;constVStep\(To\.X-From\.X,To\.Y-From\.Y\);"
        r"constdoubleLen=Step\.Size\(\),Turn=FMath::FindDeltaAngleDegrees\(From\.Yaw,To\.Yaw\);"
        r"constVReach=Len<([\d.]+e-\d+)\?V::ZeroVector:Step\*\(\(Len\+Ahead\)/Len\);"
        r"constintTurns=FMath::CeilToInt\(FMath::Abs\(Turn\)/([\d.]+)\),Steps=FMath::CeilToInt\(Reach\.Size\(\)/([\d.]+)\);"
        r"FPorterPoseAt=To;At\.X=From\.X;At\.Y=From\.Y;At\.Yaw=From\.Yaw;constdoubleWas=PorterBodyGap\(Who,At\);"
        r"doubleGap=Was;for\(intK=1;K<=Turns;\+\+K\)\{At\.Yaw=From\.Yaw\+Turn\*K/Turns;Gap=FMath::Min\(Gap,PorterBodyGap\(Who,At\)\);\}"
        r"At\.Yaw=To\.Yaw;for\(intK=1;K<=Steps;\+\+K\)\{At\.X=From\.X\+Reach\.X\*K/Steps;At\.Y=From\.Y\+Reach\.Y\*K/Steps;"
        r"Gap=FMath::Min\(Gap,PorterBodyGap\(Who,At\)\);\}returnGap<PorterPad&&Gap<Was;",
        sw_text),
        "PorterSweeps: the cart and the ice swept, held only nearer")
    bg = req(re.fullmatch(r"returnFMath::Min\(Pose\.Pulls\?CartGap\(P,Pose\.X-([\d.]+),Pose\.Y,([\d.]+)\):1\.e9,"
                          r"Pose\.Carries\?IceGap\(P,Pose\.X,Pose\.Y,Pose\.Yaw\):1\.e9\);",
                          fb(r"static double PorterBodyGap\(const V& P,const FPorterPose& Pose\)")), "PorterBodyGap")
    req("staticdoubleCartGap(constV&P,doubleX,doubleY,doubleYaw){returnPorterRectGap(P,V(X,Y),Yaw,-CartSide,CartSide,CartHandles,CartTail);}" in flat
        and "staticdoubleIceGap(constV&P,doubleX,doubleY,doubleYaw){returnPorterRectGap(P,V(X,Y),Yaw-90.,-IceSide,IceSide,IceNear,IceFar);}" in flat,
        "CartGap and IceGap: the code's footprints")
    req(fb(r"static double PorterRectGap\(") == "constVD=(P-Mid).GetRotated(-Yaw);returnFMath::Sqrt(FMath::Square(FMath::Max3(X0-D.X,0.,D.X-X1))"
        "+FMath::Square(FMath::Max3(Y0-D.Y,0.,D.Y-Y1)));", "PorterRectGap: distance to a turned rectangle")
    seat = req(re.match(r"constVSeat=Stall\.Centre\+Stall\.Axis\*Along\+Left\(Stall\.Axis\)\*WalkY;constFPorterPoseFirst\{Along,WalkY,([-\d.]+),true,true\};"
                        r"autoClear=\[&\]\(constV&Who\)\{return\(Who-Seat\)\.Size\(\)>=([\d.]+)&&PorterBodyGap\(PorterLocal\(Stall,Who\),First\)>=PorterPad;\};"
                        r"if\(!Clear\(Here\)\)returnfalse;", fb(r"bool PorterSeatFree\(const FSpindle& Stall,double Along\)const")),
               "PorterSeatFree: her seat and the first poses clear")
    past = req(re.fullmatch(
        r"autoAt=\[&\]\(doubleAlong\)\{returnStall\.Centre\+Stall\.Axis\*Along\+Left\(Stall\.Axis\)\*WalkY;\};"
        r"for\(doubleAlong=FarX\+([\d.]+);Along<=CartX-([\d.]+);Along\+=([\d.]+)\)\{if\(!PorterSeatFree\(Stall,Along\)\|\|!Allowed\(At\(Along\),false\)\)continue;"
        r"constFPorterPoseSeat\{Along,WalkY,0\.,true,true\},Onward\{Along\+([\d.]+),WalkY,0\.,true,true\};"
        r"if\(PorterBlocked\(Stall,At\(Along\),At\(Along\+\4\),Seat,Onward\)\.Kind!=HeldByPlayer\)returnAlong;\}returnCartX;",
        fb(r"double PorterSeatPast\(const FSpindle& Stall\)")), "PorterSeatPast: the first free place along her haul")
    ground = porter_read_r8(code)
    solid = ground and porter_read_r10(code)
    roll = None
    if ground:
        roll = ((cart_roll_r11(code, k, held_start=porter_read_r12(code)) if porter_read_r11(code) else cart_roll_r10(code, k))
                if solid else cart_roll_r8(code, k))
    else:
        req(fb(r"void ParkCart\(\)") == "if(!Cart||PorterParked)return;auto*B=Blocks.Find({-12,4});constFSpindle*Stall=MothPitch();"
            "if(!B||!Stall||!CartClear(*Stall)||!CartWay)return;PutCart(CartX,CartY,0.,true);B->Solid.Add(CartBox(*Stall));PorterParked=true;",
            "ParkCart: parks and shows the cart only when CartClear and CartWay")
    req(re.fullmatch(r"if\(CartWay<0\)\{CartWay=CartLeavesWay\(Stall\)\?1:0;if\(!CartWay\)UE_LOG\(LogTemp,Warning,TEXT\(\"[^\"]*\"\)\);\}"
                     r"returnCartGap\(PorterLocal\(Stall,Here\),CartX,CartY,0\.\)>=PorterClear&&CartFreesPlayer\(Stall\);",
                     fb(r"bool CartClear\(const FSpindle& Stall\)")), "CartClear")
    tp = fb(r"void TendPorter\(\)")
    # Gate round 10 (b56a353): the ways round the cart read again each frame it exists (TendCartWay), after the parking.
    way = TEND_WAY_R10 if solid else ""
    req(tp.startswith("SeatPorter();StepAside();if(Cart&&!PorterParked&&(GMarketPhase==MarketMidday||PorterStage>=1||PorterGone))ParkCart();"
                      + way + "if(!Porter.IsValid()||PorterStage<0)return;"),
        "TendPorter: seat, residents aside, park" + (", the ways round the cart read again" if solid else "") + ", then walk")
    for x in TEND_HOLD_R6:
        if ground:  # round 14: drawn at the ground's height; the ice in her hands hidden while she pulls (it rides in the bed)
            x = x.replace("Porter->SetRelativeTransform(PorterPlace(", "Porter->SetRelativeTransform(PorterGround(").replace(
                "IceCarried->SetVisibility(Carrying);", "IceCarried->SetVisibility(Carrying&&!Pulling);")
        req(x in tp, f"TendPorter: {x[:60]}")
    parking = req(re.search(r"constboolParking=ParkWait&&Now-PorterParkSince<=([\d.]+);", tp), "Parking")
    over = req(re.search(r"autoTouches=\[&\]\(constV&Who\)\{constVL=PorterLocal\(\*Stall,Who\);return\(Who-PorterAt\)\.Size\(\)<([\d.]+)\|\|"
                         r"PorterBodyGap\(L,PorterPose\)<([\d.]+)\|\|\(Cart&&CartShown&&CartGap\(L,CartAt\.X,CartAt\.Y,CartYaw\)<([\d.]+)\);\};", tp),
               "overlap counter: her point, the ice and the cart")
    req(over.group(2) == over.group(3), "one player padding for the ice and the cart")
    req("if(CountsNow&&Touches(Here))++PorterOverlaps;" in tp, "the player's overlap frames counted once an engine frame")
    off, pyaw = float(bg.group(1)), float(bg.group(2))
    req((off, pyaw) == (1.25, 90.), "the cart is drawn where PorterBodyGap sweeps it, 1.25 m behind her, turned 90")
    parts = cart_parts(code)
    req(min(p[0] for p in parts) >= -k["CartSide"] - 1e-9 and max(p[1] for p in parts) <= k["CartSide"] + 1e-9
        and min(p[2] for p in parts) >= k["CartHandles"] - 1e-9 and max(p[3] for p in parts) <= k["CartTail"] + 1e-9,
        "DrawCart's pieces lie inside CartGap's footprint")
    sp = fb(r"void SeatPorter\(\)")
    ice = req(re.search(r"Porter=C;IceCarried=PorterPiece\(\[\]\(FPen&P\)\{DrawIce\(P,([\d.]+)\);\},C\);"
                        r"IceCarried->SetRelativeTransform\(FTransform\(FRotator\(0,0,0\),Z\(([-\d.]+),([-\d.]+),([-\d.]+)\)\)\);", sp), "the carried ice")
    ox, oy = float(ice.group(2)) / 100., float(ice.group(3)) / 100.
    ice_parts = []
    for _, st in top_statements(fb(r"static void DrawIce\(FPen& P,double Size\)")):
        b = req(re.fullmatch(r"P\.Box\((.*)\);", st), f"DrawIce statement {st[:40]!r}")
        x, y, _, w, d = (cexpr(a, {"Size": float(ice.group(1))}) for a in split_top(b.group(1))[:5])
        ice_parts.append((x - abs(w) / 2 + ox, x + abs(w) / 2 + ox, y - abs(d) / 2 + oy, y + abs(d) / 2 + oy, "ice"))
    req(min(p[0] for p in ice_parts) >= -k["IceSide"] - 1e-9 and max(p[1] for p in ice_parts) <= k["IceSide"] + 1e-9
        and min(p[2] for p in ice_parts) >= k["IceNear"] - 1e-9 and max(p[3] for p in ice_parts) <= k["IceFar"] + 1e-9,
        "DrawIce's boxes on her rig lie inside IceGap's footprint")
    return {"k": k, "eps": float(sn.group(1)), "ahead": float(pb.group(1)), "reach": float(sn.group(2)), "nearer": True,
            "sw_eps": float(swm.group(1)), "sw_ahead": float(pb.group(2)), "turn_step": float(swm.group(2)), "sw_step": float(swm.group(3)),
            "pull": (off, pyaw), "seat": float(seat.group(2)), "seat_yaw": float(seat.group(1)), "release": float(parking.group(1)),
            "radius": float(over.group(1)), "pad": k["PorterPad"], "pad_player": float(over.group(2)), "parts": parts, "ice": ice_parts,
            "yaw": dict(model["yaw"]), "carry": dict(model["carries"]), "pulls": dict(model["pulls"]),
            "past": (float(past.group(1)), float(past.group(2)), float(past.group(3)), float(past.group(4))), "roll": roll}


# Gate round 8 (4352295): the rolling cart, read exactly (comments blanked, whitespace removed, strings kept). The numbers
# are read from the text: the start tolerances, the shortest roll, the roll's pace and the longest step. The order is
# the property: ParkCart returns unless CartClear and CartWay hold (every call, as before); a roll starts only from a
# shown cart away from its place; each step's pose is tested against the player and every resident with CartGap, the
# code footprint DrawCart lies inside, and the step is taken (drawn, PutCart) only if both are CartRollClear clear, else
# ParkCart returns with the cart where it was; the solid CartBox is added and PorterParked set only after the step that
# ends the roll, whose pose is the parked one (SmoothStep(0,1,1) is 1), or with no roll at all, at the parked place.
ROLL_R8 = (r"if\(!Cart\|\|PorterParked\)return;auto\*B=Blocks\.Find\(\{-12,4\}\);constFSpindle\*Stall=MothPitch\(\);"
           r"if\(!B\|\|!Stall\|\|!CartClear\(\*Stall\)\|\|!CartWay\)return;constdoubleNow=FPlatformTime::Seconds\(\);"
           r"if\(CartShown&&!CartRolling&&\(\(CartAt-V\(CartX,CartY\)\)\.Size\(\)>([\d.]+)\|\|FMath::Abs\(CartYaw\)>([\d.]+)\)\)\{"
           r"CartRolling=true;RollFrom=CartAt;RollYawFrom=CartYaw;RollDone=0\.;RollLast=Now;"
           r"RollLength=FMath::Max\(([\d.]+),\(CartAt-V\(CartX,CartY\)\)\.Size\(\)/([\d.]+)\);"
           r"UE_LOG\(LogTemp,Display,TEXT\(\"MOTHportercartrolls%\.2fmtoitsplaceover%\.1fs\"\),\(CartAt-V\(CartX,CartY\)\)\.Size\(\),RollLength\);\}"
           r"if\(CartRolling\)\{constdoubleRollStep=FMath::Min\(Now-RollLast,([\d.]+)\),RollTo=FMath::Min\(RollDone\+RollStep,RollLength\);"
           r"RollLast=Now;constdoubleRollEase=FMath::SmoothStep\(0\.,1\.,RollTo/RollLength\);"
           r"constVRollAt=FMath::Lerp\(RollFrom,V\(CartX,CartY\),RollEase\);constdoubleRollYaw=FMath::Lerp\(RollYawFrom,0\.,RollEase\);"
           r"boolRollBlocked=CartGap\(PorterLocal\(\*Stall,Here\),RollAt\.X,RollAt\.Y,RollYaw\)<CartRollClear;"
           r"for\(intI=0;I<Pawn->StreetPeople\.Num\(\)&&!RollBlocked;\+\+I\)"
           r"if\(PorterResident\(I\)&&CartGap\(PorterLocal\(\*Stall,PorterResidentAt\(I\)\),RollAt\.X,RollAt\.Y,RollYaw\)<CartRollClear\)RollBlocked=true;"
           r"if\(RollBlocked\)return;RollDone=RollTo;if\(RollTo<RollLength\)\{PutCart\(RollAt\.X,RollAt\.Y,RollYaw,true\);return;\}"
           r"CartRolling=false;UE_LOG\(LogTemp,Display,TEXT\(\"MOTHportercartparkedafterrolling\"\)\);\}"
           r"PutCart\(CartX,CartY,0\.,true\);B->Solid\.Add\(CartBox\(\*Stall\)\);PorterParked=true;")
PUT_CART_R8 = "Cart->SetRelativeTransform(PorterGround(X,Y,Yaw));Cart->SetVisibility(Show);CartAt=V(X,Y);CartYaw=Yaw;CartShown=Show;"
PUT_CARTS_R8 = sorted(["PutCart(Morning?FarX-1.25:CartX,Morning?WalkY:CartY,Morning?90.:0.,false)", "PutCart(SeatX-1.25,WalkY,90.,true)",
                       "PutCart(RollAt.X,RollAt.Y,RollYaw,true)", "PutCart(CartX,CartY,0.,true)", "PutCart(X-1.25,Y,90.,true)"])
# Where the roll's state is written, anywhere under Source/ (porter_state_writes; a declaration's first name is not listed).
ROLL_WRITES_R8 = sorted(["CartRolling=false", "CartRolling=false", "CartRolling=true", "RollDone=0.", "RollDone=0.", "RollDone=RollTo",
                         "RollFrom=CartAt", "RollLast=0.", "RollLast=Now", "RollLast=Now", "RollLength=0.", "RollLength=FMath::Max(2.",
                         "RollYawFrom=CartYaw"])


def cart_roll_r8(code, k, srcs=()):
    """The round-14 ParkCart and PutCart, read exactly (ROLL_R8, PUT_CART_R8), with the five numbers of the roll and
    CartRollClear. With the source texts: the cart is put only at the five places read (the roll's pose among them), the
    roll's state is written only as read, and the solid CartBox is added in one place, ParkCart's last lines."""
    fb = lambda h: re.sub(r"\s+", "", body(code, h))  # noqa: E731
    m = req(re.fullmatch(ROLL_R8, fb(r"void ParkCart\(\)")),
            "ParkCart: the cart rolls only a step CartRollClear clear of the player and every resident, solid only once parked, "
            "and only when CartClear and CartWay")
    req(fb(r"void PutCart\(double X,double Y,double Yaw,bool Show\)") == PUT_CART_R8,
        "PutCart: the cart drawn at (X, Y, Yaw) on the ground, its pose kept for the overlap counter")
    req("CartRollClear" in k, "CartRollClear")
    if srcs:
        flats = [re.sub(r"\s+", "", blank(t)) for t in srcs]
        puts = sorted(x.group(0) for t in flats for x in re.finditer(r"(?<![\w>.])PutCart\([^;]*\)(?=;)", t))
        req(puts == PUT_CARTS_R8, f"the cart is put only where read ({sorted(set(puts) ^ set(PUT_CARTS_R8))[:2]})")
        writes = porter_state_writes(srcs, ROLL_STATE_R8)
        req(writes == ROLL_WRITES_R8, f"the roll's state written only as read ({sorted(set(writes) ^ set(ROLL_WRITES_R8))[:3]})")
        solids = sum(len(re.findall(r"Solid\.Add\(CartBox\(", t)) for t in flats)
        req(solids == 1, f"the cart's solid added only at the end of ParkCart ({solids} places)")
    near, turn, least, pace, step = (float(x) for x in m.groups())
    # The longest drawn step: SmoothStep's slope is at most 1.5, so a step of at most 'step' seconds moves the cart at most
    # 1.5*step*D/RollLength <= 1.5*step*pace along its line (RollLength >= D/pace), and turns it at most 1.5*step*90/least
    # degrees (from a yaw of 90 or 0: PutCart's other places).
    return {"clear": k["CartRollClear"], "near": near, "turn": turn, "least": least, "pace": pace, "step": step,
            "move": 1.5 * step * pace, "turn_step": 1.5 * step * 90. / least}


# Gate round 10 (b56a353): the rolling cart solid where it is drawn, and the ways round it read again. Read exactly
# (comments blanked, whitespace removed, strings kept), each piece on its own, so an edit is refused with the pins
# bypassed too. ParkCart is round 8's (ROLL_R8) with two changes: an applied step that does not end the roll draws the
# cart (PutCart), drops the previous transient solid (DropRollSolid) and adds the drawn footprint's box (CartBoxAt at the
# drawn pose and yaw) to the Moth block's solids only if CartLeavesWayAt holds for it; the end of the roll drops the
# transient solid before the parked CartBox is added, and records CartSign. A held step returns before any of this, so
# the transient solid stays where the cart is drawn.
_ROLL_STEP_R8 = r"if\(RollTo<RollLength\)\{PutCart\(RollAt\.X,RollAt\.Y,RollYaw,true\);return;\}"
_ROLL_STEP_R10 = (r"if\(RollTo<RollLength\)\{PutCart\(RollAt\.X,RollAt\.Y,RollYaw,true\);DropRollSolid\(\);"
                  r"constFObstacleStepBox=CartBoxAt\(\*Stall,RollAt,RollYaw\);"
                  r"if\(CartLeavesWayAt\(StepBox,false\)\)\{B->Solid\.Add\(StepBox\);RollSolid=StepBox;RollSolidOn=true;\}return;\}")
_ROLL_END_R8 = r"PutCart\(CartX,CartY,0\.,true\);B->Solid\.Add\(CartBox\(\*Stall\)\);PorterParked=true;"
_ROLL_END_R10 = r"DropRollSolid\(\);PutCart\(CartX,CartY,0\.,true\);B->Solid\.Add\(CartBox\(\*Stall\)\);PorterParked=true;CartSign=CartNearSign\(\*Stall\);"
ROLL_R10 = ROLL_R8.replace(_ROLL_STEP_R8, _ROLL_STEP_R10).replace(_ROLL_END_R8, _ROLL_END_R10)
TEND_WAY_R10 = "if(Cart)if(constFSpindle*WayStall=MothPitch())TendCartWay(*WayStall);"
# The pieces, flattened. CartBoxAt's two pads are read as numbers (both must be the same), the rest is exact.
SOLID_PIECES_R10 = {
    r"FObstacle CartBox\(const FSpindle& Stall\)const": "returnCartBoxAt(Stall,V(CartX,CartY),0.);",
    r"static bool SameSolid\(const FObstacle& A,const FObstacle& B\)": "returnA.Mid==B.Mid&&A.X==B.X&&A.Half==B.Half;",
    r"bool IsRollSolid\(const FObstacle& O\)const": "returnRollSolidOn&&SameSolid(O,RollSolid);",
    r"void DropRollSolid\(\)": ("if(RollSolidOn)if(auto*B=Blocks.Find({-12,4}))B->Solid.RemoveAll([&](constFObstacle&O){returnSameSolid(O,RollSolid);});"
                                "RollSolidOn=false;"),
    r"uint32 CartNearSign\(const FSpindle& Stall\)const": (
        "constFObstacleBox=CartBox(Stall);uint32Sign=0;for(constauto&Pair:Blocks)if(Pair.Value.LOD>=1)for(constauto&O:Pair.Value.Solid)"
        "if(!IsRollSolid(O)&&!SameSolid(O,Box)&&(O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+CartMargin*1.5)"
        "Sign=HashCombine(Sign,HashCombine(GetTypeHash(O.Mid),HashCombine(GetTypeHash(O.X),GetTypeHash(O.Half))));returnSign;"),
    PORTER_WAY_R10: (
        "constuint32Now=CartNearSign(Stall);if(Now==CartSign)return;constboolWas=CartSign!=0;CartSign=Now;if(!Was)return;"
        "if(!PorterParked){CartWay=-1;return;}if(CartWay==0||CartLeavesWayAt(CartBox(Stall),false))return;CartWay=0;"
        "if(auto*B=Blocks.Find({-12,4})){constFObstacleBox=CartBox(Stall);B->Solid.RemoveAll([&](constFObstacle&O){returnSameSolid(O,Box);});}"
        "UE_LOG(LogTemp,Warning,TEXT(\"MOTHportercartwouldnowcloseaway(thesolidsrounditchanged);itssolidistakenaway\"));"),
    r"bool CartLeavesWay\(const FSpindle& Stall\)": "returnCartLeavesWayAt(CartBox(Stall),true);",
}
CART_BOX_AT_R10 = (r"constVBoxMid=At\+V\(0\.,\(CartHandles\+CartTail\)\*\.5\)\.GetRotated\(Yaw\),BoxDir=V\(1\.,0\.\)\.GetRotated\(Yaw\);"
                   r"return\{Stall\.Centre\+Stall\.Axis\*BoxMid\.X\+Left\(Stall\.Axis\)\*BoxMid\.Y,Stall\.Axis\*BoxDir\.X\+Left\(Stall\.Axis\)\*BoxDir\.Y,"
                   r"V\(CartSide\+([\d.]+),\(CartTail-CartHandles\)\*\.5\+([\d.]+)\)\};")
# CartLeavesWayAt, flattened: round 8's CartLeavesWay grid with the box a parameter, the roll's own solid left out of the
# solids it is tested against, and CartRoom written only with Room.
LEAVES_WAY_AT_R10 = "0bb1756d140a9b5a"
LEAVES_WAY_AT_HEAD_R10 = r"bool CartLeavesWayAt\(const FObstacle& Box,bool Room\)"
RETIRE_SOLID_R10 = "DropRollSolid();CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;"
# Where the solids' state and CartWay are written, anywhere under Source/ (a declaration's first name is not listed).
SOLID_STATE_R10 = r"RollSolidOn|RollSolid|CartSign|CartWay"
SOLID_WRITES_R10 = sorted(["CartSign=0", "CartSign=CartNearSign(*Stall)", "CartSign=Now", "CartWay=-1", "CartWay=-1", "CartWay=0",
                           "CartWay=CartLeavesWay(Stall)?1:0", "RollSolid=StepBox", "RollSolidOn=false", "RollSolidOn=true"])
# How often each name appears under Source/ (flattened, comments blanked): the definition and every call.
SOLID_NAMES_R10 = {"TendCartWay(": 2, "CartNearSign(": 3, "DropRollSolid(": 4, "CartLeavesWayAt(": 4, "CartBoxAt(": 3,
                   "SameSolid(": 5, "IsRollSolid(": 3, ".RemoveAll(": 2, "Solid.Add(StepBox)": 1}


def cart_roll_r10(code, k, srcs=()):
    """b56a353's ParkCart (ROLL_R10, round 8's roll with the transient solid), PutCart, and the solid and way pieces read
    exactly; with the source texts: round 8's puts and roll writes, the solids' state written only as read, each new call
    only where read, CartBox's solid added in one place. Returns round 8's roll numbers with the solid's pad and grid."""
    fb = lambda h: re.sub(r"\s+", "", body(code, h))  # noqa: E731
    req(ROLL_R10 != ROLL_R8 and ROLL_R10.count("DropRollSolid") == 2, "the solid roll read built from round 8's")
    m = req(re.fullmatch(ROLL_R10, fb(r"void ParkCart\(\)")),
            "ParkCart: the cart rolls only a step CartRollClear clear of the player and every resident, solid where it is drawn only "
            "where CartLeavesWayAt holds, the previous step's solid dropped first, the parked solid only once parked, and only when "
            "CartClear and CartWay")
    req(fb(r"void PutCart\(double X,double Y,double Yaw,bool Show\)") == PUT_CART_R8,
        "PutCart: the cart drawn at (X, Y, Yaw) on the ground, its pose kept for the overlap counter")
    for head, text in SOLID_PIECES_R10.items():
        name = re.search(r"(\w+)\\\(", head).group(1)
        req(fb(head) == text, f"{name}: as read on b56a353")
    pad = req(re.fullmatch(CART_BOX_AT_R10, fb(r"static FObstacle CartBoxAt\(const FSpindle& Stall,const V& At,double Yaw\)")),
              "CartBoxAt: the footprint CartGap reads at (At, Yaw), padded alike on both axes")
    req(pad.group(1) == pad.group(2), "CartBoxAt: one pad on both axes")
    req(_fp(fb(LEAVES_WAY_AT_HEAD_R10)) == LEAVES_WAY_AT_R10,
        "CartLeavesWayAt: round 8's grid with the box a parameter, the roll's solid left out, CartRoom only with Room")
    req(RETIRE_SOLID_R10 in fb(r"void RetirePorter\(\)"), "RetirePorter drops the roll's solid and the signature")
    req("CartRollClear" in k and all(n in k for n in ("CartCell", "CartMargin", "CartWide", "CartSide", "CartHandles", "CartTail")),
        "the cart's constants")
    if srcs:
        flats = [re.sub(r"\s+", "", blank(t)) for t in srcs]
        puts = sorted(x.group(0) for t in flats for x in re.finditer(r"(?<![\w>.])PutCart\([^;]*\)(?=;)", t))
        req(puts == PUT_CARTS_R8, f"the cart is put only where read ({sorted(set(puts) ^ set(PUT_CARTS_R8))[:2]})")
        writes = porter_state_writes(srcs, ROLL_STATE_R8)
        req(writes == ROLL_WRITES_R8, f"the roll's state written only as read ({sorted(set(writes) ^ set(ROLL_WRITES_R8))[:3]})")
        writes = porter_state_writes(srcs, SOLID_STATE_R10)
        req(writes == SOLID_WRITES_R10, f"the solids' state and CartWay written only as read ({sorted(set(writes) ^ set(SOLID_WRITES_R10))[:3]})")
        solids = sum(len(re.findall(r"Solid\.Add\(CartBox\(", t)) for t in flats)
        req(solids == 1, f"the cart's solid added only at the end of ParkCart ({solids} places)")
        for name, n in SOLID_NAMES_R10.items():
            got = sum(t.count(name) for t in flats)
            req(got == n, f"{name.rstrip('(')} named {n} times under Source/ ({got})")
    near, turn, least, pace, step = (float(x) for x in m.groups())
    p = float(pad.group(1))
    half = (k["CartSide"] + p, (k["CartTail"] - k["CartHandles"]) * .5 + p)
    g_, m_ = k["CartCell"], k["CartMargin"]
    grid = (math.ceil((half[0] + m_) * 2. / g_) + 1, math.ceil((half[1] + m_) * 2. / g_) + 1)
    # The box's -X and -Y edges fall on grid lines when CartMargin is a whole number of cells (cell I is at I*G-Half-M).
    on_grid = abs(m_ / g_ - round(m_ / g_)) < 1e-9
    return {"clear": k["CartRollClear"], "near": near, "turn": turn, "least": least, "pace": pace, "step": step,
            "move": 1.5 * step * pace, "turn_step": 1.5 * step * 90. / least, "solid": True, "pad": p,
            "corner": p * math.sqrt(2.), "grid": grid, "edges_on_grid": on_grid}


# Gate round 11 (cdaf43d, e19a818, 0c2b142): the held roll and the re-read ways, read exactly like round 10's pieces.
# ParkCart is round 10's (ROLL_R10) with two changes: a step held by CartRollClear drops the transient solid before it
# returns, and the end of the roll also sets CartSignRead. CartNearSign and CartLeavesWayAt's Near leave out a copy of the
# box tested (SameSolid) and blocks whose site is more than the cut from it; TendCartWay records the first reading by
# CartSignRead and re-reads a held roll's solid before the unparked and parked branches; RetirePorter clears CartSignRead.
_ROLL_HELD_R10 = r"if\(RollBlocked\)return;"
_ROLL_HELD_R11 = r"if\(RollBlocked\)\{DropRollSolid\(\);return;\}"
_ROLL_END_R11 = _ROLL_END_R10 + r"CartSignRead=true;"
ROLL_R11 = ROLL_R10.replace(_ROLL_HELD_R10, _ROLL_HELD_R11).replace(_ROLL_END_R10, _ROLL_END_R11)
# Gate round 12 (d14bf47): the roll held before it moves (CartClear, CartWay) drops its solid too.
_ROLL_START_R11 = r"if\(!B\|\|!Stall\|\|!CartClear\(\*Stall\)\|\|!CartWay\)return;"
_ROLL_START_R12 = r"if\(!B\|\|!Stall\)return;if\(!CartClear\(\*Stall\)\|\|!CartWay\)\{DropRollSolid\(\);return;\}"
ROLL_R12 = ROLL_R11.replace(_ROLL_START_R11, _ROLL_START_R12)
TEND_WAY_HEAD_R11 = PORTER_WAY_R10
NEAR_SIGN_HEAD_R11 = r"uint32 CartNearSign\(const FSpindle& Stall\)const"
# CartNearSign and the Near list of CartLeavesWayAt, flattened, with the block cut as a number (the same in both).
NEAR_SIGN_R11 = (r"constFObstacleBox=CartBox\(Stall\);uint32Sign=0;for\(constauto&Pair:Blocks\)"
                 r"if\(Pair\.Value\.LOD>=1&&\(Pair\.Value\.Site-Box\.Mid\)\.SizeSquared\(\)<=(\d+)\*(\d+)\)for\(constauto&O:Pair\.Value\.Solid\)"
                 r"if\(!IsRollSolid\(O\)&&!SameSolid\(O,Box\)&&\(O\.Mid-Box\.Mid\)\.Size\(\)<O\.Half\.Size\(\)\+Box\.Half\.Size\(\)\+CartMargin\*1\.5\)"
                 r"Sign=HashCombine\(Sign,HashCombine\(GetTypeHash\(O\.Mid\),HashCombine\(GetTypeHash\(O\.X\),GetTypeHash\(O\.Half\)\)\)\);returnSign;")
NEAR_LIST_R11 = (r"TArray<constFObstacle\*>Near;for\(constauto&Pair:Blocks\)if\(Pair\.Value\.LOD>=1\)"
                 r"if\(\(Pair\.Value\.Site-Box\.Mid\)\.SizeSquared\(\)<=(\d+)\*(\d+)\)for\(constauto&O:Pair\.Value\.Solid\)"
                 r"if\(!IsRollSolid\(O\)&&!SameSolid\(O,Box\)&&\(O\.Mid-Box\.Mid\)\.Size\(\)<O\.Half\.Size\(\)\+Box\.Half\.Size\(\)\+M\*1\.5\)Near\.Add\(&O\);")
TEND_WAY_R11 = (
    "constuint32Now=CartNearSign(Stall);if(CartSignRead&&Now==CartSign)return;constboolWas=CartSignRead;CartSign=Now;CartSignRead=true;"
    "if(!Was)return;if(RollSolidOn&&!CartLeavesWayAt(RollSolid,false)){DropRollSolid();"
    "UE_LOG(LogTemp,Warning,TEXT(\"MOTHporterrollingcartwouldnowcloseaway(thesolidsrounditchanged);itssolidistakenaway\"));}"
    "if(!PorterParked){CartWay=-1;return;}if(CartWay==0||CartLeavesWayAt(CartBox(Stall),false))return;CartWay=0;"
    "if(auto*B=Blocks.Find({-12,4})){constFObstacleBox=CartBox(Stall);B->Solid.RemoveAll([&](constFObstacle&O){returnSameSolid(O,Box);});}"
    "UE_LOG(LogTemp,Warning,TEXT(\"MOTHportercartwouldnowcloseaway(thesolidsrounditchanged);itssolidistakenaway\"));")
SOLID_PIECES_R11 = {h: t for h, t in SOLID_PIECES_R10.items() if h not in (NEAR_SIGN_HEAD_R11, TEND_WAY_HEAD_R11)}
SOLID_PIECES_R11[TEND_WAY_HEAD_R11] = TEND_WAY_R11
# CartLeavesWayAt, flattened: round 10's with the parameter FillRoom and the Near list above.
LEAVES_WAY_AT_R11 = "1352f8600eeccf17"
LEAVES_WAY_AT_HEAD_R11 = r"bool CartLeavesWayAt\(const FObstacle& Box,bool FillRoom\)"
RETIRE_SOLID_R11 = "DropRollSolid();CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;CartSignRead=false;"
SOLID_STATE_R11 = r"RollSolidOn|RollSolid|CartSignRead|CartSign|CartWay"
SOLID_WRITES_R11 = sorted(["CartSign=0", "CartSign=CartNearSign(*Stall)", "CartSign=Now", "CartSignRead=false", "CartSignRead=true",
                           "CartSignRead=true", "CartWay=-1", "CartWay=-1", "CartWay=0", "CartWay=CartLeavesWay(Stall)?1:0",
                           "RollSolid=StepBox", "RollSolidOn=false", "RollSolidOn=true"])
SOLID_NAMES_R11 = {"TendCartWay(": 2, "CartNearSign(": 3, "DropRollSolid(": 6, "CartLeavesWayAt(": 5, "CartBoxAt(": 3,
                   "SameSolid(": 6, "IsRollSolid(": 3, ".RemoveAll(": 2, "Solid.Add(StepBox)": 1, "CartSignRead": 6}
# Allowed() (Borough.cpp), the outdoor test the way checks mirror: the LOD 1+ blocks within the cut of the point, a point
# refused when strictly inside a solid (FObstacle::Contains).
ALLOWED_R11 = (r"if\(FMath::Abs\(Q\.X\)>East\|\|FMath::Abs\(Q\.Y\)>North\)returnfalse;for\(auto&Pair:Blocks\)\{constFBrick&B=Pair\.Value;"
               r"if\(B\.LOD<1\|\|\(B\.Site-Q\)\.SizeSquared\(\)>(\d+)\*(\d+)\)continue;for\(auto&O:B\.Solid\)if\(O\.Contains\(Q\)\)returnfalse;\}returntrue;$")
CONTAINS_R11 = "A-=Mid;returnFMath::Abs(Dot(A,X))<Half.X&&FMath::Abs(Dot(A,Left(X)))<Half.Y;"


def cart_roll_r11(code, k, srcs=(), borough=None, held_start=False):
    """0c2b142's ParkCart (ROLL_R11: round 10's roll, a held step dropping its solid), PutCart, and the solid and way pieces
    read exactly; CartNearSign and CartLeavesWayAt's Near read with their block cut, which must be Allowed()'s (borough, the
    Borough.cpp text, when given). With the source texts: round 8's puts and roll writes, the solids' state written only as
    read, each new name only where read, CartBox's solid added in one place. Returns round 10's numbers with the cut."""
    fb = lambda h: re.sub(r"\s+", "", body(code, h))  # noqa: E731
    req(ROLL_R11 != ROLL_R10 and ROLL_R11.count("DropRollSolid") == 3 and ROLL_R11.count("CartSignRead") == 1,
        "the held-roll read built from round 10's")
    req(ROLL_R12 != ROLL_R11 and ROLL_R12.count("DropRollSolid") == 4, "the held-start read built from round 11's")
    m = req(re.fullmatch(ROLL_R12 if held_start else ROLL_R11, fb(r"void ParkCart\(\)")),
            "ParkCart: the cart rolls only a step CartRollClear clear of the player and every resident, a held step dropping its "
            "solid, solid where it is drawn only where CartLeavesWayAt holds, the previous step's solid dropped first, the parked "
            "solid only once parked, and only when CartClear and CartWay")
    req(fb(r"void PutCart\(double X,double Y,double Yaw,bool Show\)") == PUT_CART_R8,
        "PutCart: the cart drawn at (X, Y, Yaw) on the ground, its pose kept for the overlap counter")
    for head, text in SOLID_PIECES_R11.items():
        name = re.search(r"(\w+)\\\(", head).group(1)
        req(fb(head) == text, f"{name}: as read on 0c2b142")
    sign = req(re.fullmatch(NEAR_SIGN_R11, fb(NEAR_SIGN_HEAD_R11)),
               "CartNearSign: the solids round the parked place, the roll's own and a copy of the parked box left out")
    pad = req(re.fullmatch(CART_BOX_AT_R10, fb(r"static FObstacle CartBoxAt\(const FSpindle& Stall,const V& At,double Yaw\)")),
              "CartBoxAt: the footprint CartGap reads at (At, Yaw), padded alike on both axes")
    req(pad.group(1) == pad.group(2), "CartBoxAt: one pad on both axes")
    lw = fb(LEAVES_WAY_AT_HEAD_R11)
    req(_fp(lw) == LEAVES_WAY_AT_R11,
        "CartLeavesWayAt: round 10's grid with FillRoom, the roll's solid and a copy of the box left out, blocks cut by distance")
    near = req(re.search(NEAR_LIST_R11, lw), "CartLeavesWayAt: the roll's own solid and a copy of the box tested left out of Near")
    cut = {sign.group(1), sign.group(2), near.group(1), near.group(2)}
    req(len(cut) == 1, f"one block cut in CartNearSign and CartLeavesWayAt ({sorted(cut)})")
    if borough is not None:
        bc = re.sub(r"\s+", "", blank(borough))
        allowed = req(re.search(ALLOWED_R11, re.sub(r"\s+", "", body(blank(borough), r"bool Allowed\(V Q,bool Indoors\)const"))),
                      "Allowed(): the LOD 1+ blocks within a cut of the point, refused strictly inside a solid")
        req({allowed.group(1), allowed.group(2)} == cut, f"CartLeavesWayAt's block cut is Allowed()'s ({allowed.group(1)} m)")
        req(re.sub(r"\s+", "", body(blank(borough), r"bool Contains\(V A\)const")) == CONTAINS_R11 and bc.count("boolContains(VA)const") == 1,
            "FObstacle::Contains: strictly inside the turned box")
    req(RETIRE_SOLID_R11 in fb(r"void RetirePorter\(\)"), "RetirePorter drops the roll's solid, the signature and its flag")
    req("CartRollClear" in k and "PorterClear" in k and all(n in k for n in ("CartCell", "CartMargin", "CartWide", "CartSide", "CartHandles", "CartTail")),
        "the cart's constants")
    if srcs:
        flats = [re.sub(r"\s+", "", blank(t)) for t in srcs]
        puts = sorted(x.group(0) for t in flats for x in re.finditer(r"(?<![\w>.])PutCart\([^;]*\)(?=;)", t))
        req(puts == PUT_CARTS_R8, f"the cart is put only where read ({sorted(set(puts) ^ set(PUT_CARTS_R8))[:2]})")
        writes = porter_state_writes(srcs, ROLL_STATE_R8)
        req(writes == ROLL_WRITES_R8, f"the roll's state written only as read ({sorted(set(writes) ^ set(ROLL_WRITES_R8))[:3]})")
        writes = porter_state_writes(srcs, SOLID_STATE_R11)
        req(writes == SOLID_WRITES_R11, f"the solids' state and CartWay written only as read ({sorted(set(writes) ^ set(SOLID_WRITES_R11))[:3]})")
        solids = sum(len(re.findall(r"Solid\.Add\(CartBox\(", t)) for t in flats)
        req(solids == 1, f"the cart's solid added only at the end of ParkCart ({solids} places)")
        for name, n in SOLID_NAMES_R11.items():
            n += 1 if held_start and name == "DropRollSolid(" else 0
            got = sum(t.count(name) for t in flats)
            req(got == n, f"{name.rstrip('(')} named {n} times under Source/ ({got})")
    near_, turn, least, pace, step = (float(x) for x in m.groups())
    p = float(pad.group(1))
    half = (k["CartSide"] + p, (k["CartTail"] - k["CartHandles"]) * .5 + p)
    g_, m_ = k["CartCell"], k["CartMargin"]
    grid = (math.ceil((half[0] + m_) * 2. / g_) + 1, math.ceil((half[1] + m_) * 2. / g_) + 1)
    on_grid = abs(m_ / g_ - round(m_ / g_)) < 1e-9
    c = float(next(iter(cut)))
    # The farthest grid cell from the box's centre: cell I is at I*G-Half-M, I up to NX-1 <= 2*(Half+M)/G+1.
    reach = math.hypot(half[0] + m_ + g_, half[1] + m_ + g_)
    return {"clear": k["CartRollClear"], "near": near_, "turn": turn, "least": least, "pace": pace, "step": step,
            "move": 1.5 * step * pace, "turn_step": 1.5 * step * 90. / least, "solid": True, "pad": p,
            "corner": p * math.sqrt(2.), "grid": grid, "edges_on_grid": on_grid, "held_drops": True, "held_start": held_start, "cut": c,
            "reach": reach, "cut_less": c - 2. * reach, "porter_clear": k["PorterClear"]}


def porter_seat_past(p, hold, env):
    """PorterSeatPast for a still player at p (pitch-local): the first place along her haul where her seat is free and her
    first step is not held for the player, or None (she is not seated; the cart stays hidden). Allowed() is read at run
    time and is taken to pass at every place: a place it refuses only moves her seat further along, where the same test
    is made."""
    k = hold["k"]
    off, pyaw = hold["pull"]
    start, short, step, onward = hold["past"]
    i = 0
    while True:
        along = env["FarX"] + start + i * step
        if along > env["CartX"] - short + 1e-9:
            return None
        i += 1
        gap = min(_rect_gap(p, (along - off, env["WalkY"]), pyaw, -k["CartSide"], k["CartSide"], k["CartHandles"], k["CartTail"]),
                  _rect_gap(p, (along, env["WalkY"]), hold["seat_yaw"] - 90., -k["IceSide"], k["IceSide"], k["IceNear"], k["IceFar"]))
        if math.hypot(p[0] - along, p[1] - env["WalkY"]) < hold["seat"] or gap < k["PorterPad"]:
            continue
        a, b = (along, env["WalkY"]), (along + onward, env["WalkY"])
        if porter_blocked(a, b, p, hold):
            continue
        # PorterSweeps for the step Seat -> Onward (no turn): the cart and the ice swept PorterSweeps' look-ahead further.
        ln = onward + hold["sw_ahead"]
        steps = math.ceil(ln / hold["sw_step"])
        def g_at(x):  # noqa: E306
            return min(_rect_gap(p, (x - off, env["WalkY"]), pyaw, -k["CartSide"], k["CartSide"], k["CartHandles"], k["CartTail"]),
                       _rect_gap(p, (x, env["WalkY"]), hold["seat_yaw"] - 90., -k["IceSide"], k["IceSide"], k["IceNear"], k["IceFar"]))
        was = g_at(along)
        swept = min([was] + [g_at(along + ln * q / steps) for q in range(1, steps + 1)])
        if swept < k["PorterPad"] and swept < was:
            continue
        return along


_R6_CACHE = {}


def porter_hits_r6(model, hold, speed):
    """The still-player test on the round-10 schedule at every Beat: her seat at FarX (porter_walk_into_r5), and for each
    place that takes her seat, the seat PorterSeatPast gives her, with her clock started as the code starts it."""
    key = (repr(sorted((k_, repr(v_)) for k_, v_ in hold.items())), repr(sorted((k_, repr(v_)) for k_, v_ in model.items())), speed)
    if key in _R6_CACHE:
        return _R6_CACHE[key]
    env, k = model["env"], hold["k"]
    off, pyaw = hold["pull"]
    g = .05
    taken = []
    x0, x1 = env["FarX"] - off - abs(k["CartHandles"]) - k["PorterPad"] - .1, env["FarX"] + hold["seat"] + k["IceFar"] + .1
    y0, y1 = env["WalkY"] - hold["seat"] - .2, env["WalkY"] + hold["seat"] + .2
    for gx in range(math.floor(x0 / g), math.ceil(x1 / g) + 1):
        for gy in range(math.floor(y0 / g), math.ceil(y1 / g) + 1):
            p = (round(gx * g, 3), round(gy * g, 3))
            gap = min(_rect_gap(p, (env["FarX"] - off, env["WalkY"]), pyaw, -k["CartSide"], k["CartSide"], k["CartHandles"], k["CartTail"]),
                      _rect_gap(p, (env["FarX"], env["WalkY"]), hold["seat_yaw"] - 90., -k["IceSide"], k["IceSide"], k["IceNear"], k["IceFar"]))
            if math.hypot(p[0] - env["FarX"], p[1] - env["WalkY"]) < hold["seat"] or gap < k["PorterPad"]:
                taken.append(p)
    groups = collections.defaultdict(list)
    for p in taken:
        a = porter_seat_past(p, hold, env)
        if a is not None:
            groups[a].append(p)
    hits = []
    for b in model["beats"]:
        run = porter_run(model, speed, b)
        hits += porter_walk_into_r5(run, hold)
        for a, ps in groups.items():
            hits += porter_walk_into_r5(run, hold, t0=(a - env["FarX"]) / speed, seat_x=a, only=ps)
    out = (sorted(set(hits)), len(taken), sorted(groups))
    _R6_CACHE[key] = out
    return out


# The scripted block test's log (PorterBlock.inl): whole engine lines 'PORTERBLOCK <kind> key=value ...' in a fixed order.
_PB = r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*PORTERBLOCK "
_PB_BEGIN = re.compile(_PB + r"begin sha=(\S+) points=(\d+) from=(\d+) to=(\d+) timeout=([\d.]+) stuck=([\d.]+) phase=(\w+)(?: format=(\d+))?[ \t]*\r?$", re.M)
_PB_PLACE = re.compile(_PB + r"place i=(\d+) x=(-?[\d.]+) y=(-?[\d.]+) wx=\S+ wy=\S+ stand=([01])[ \t]*\r?$", re.M)
_PB_POINT = re.compile(_PB + r"point i=(\d+) x=(-?[\d.]+) y=(-?[\d.]+) stand=([01]) seated=([01]) stage=(-?\d+) waits=(\d+) held=([\d.]+)"
                       r"(?: rounds=(\d+) rests=(\d+))?(?: leave=(\w+))? left=([01]) parked=([01]) end=(\w+) body=(\S+) cart=(\S+) ice=(\S+) overlaps=(\S+) "
                       r"residents=(\d+) secs=([\d.]+)[ \t]*\r?$", re.M)
_PB_TRAP = re.compile(_PB + r"trap i=(\d+) parked=([01]) before=(\d+) after=(\d+) arrived=(\d+) trapped=([01])[ \t]*\r?$", re.M)
_PB_DONE = re.compile(_PB + r"complete points=(\d+) overlaps=(\d+) trapped=(\d+)[ \t]*\r?$", re.M)
_PB_ANY = re.compile(r"PORTERBLOCK (\w+)")
_MOTH = r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*MOTH porter "
_STEPPED = re.compile(_MOTH + r"stepped round (?:player|vendor \d+|resident \d+ \S+) at stage [0-6] after [\d.]+ s[ \t]*\r?$", re.M)
_RESTS = re.compile(_MOTH + r"sets the ice down for (?:player|vendor \d+|resident \d+ \S+) at stage [0-6] after [\d.]+ s[ \t]*\r?$", re.M)
# Gate round 7: her own line for each way of leaving other than at her lane end (Porter.inl, round 11).
_LEAVES = {"off": re.compile(_MOTH + r"leaves \d+\.\d\d m off her lane end past (?:player|vendor \d+|resident \d+ \S+) at stage [0-6][ \t]*\r?$", re.M),
           "short": re.compile(_MOTH + r"leaves short of her lane end by -?\d+\.\d\d m for (?:player|vendor \d+|resident \d+ \S+) at stage [0-6][ \t]*\r?$", re.M),
           "gaveup": re.compile(_MOTH + r"gives up her round for (?:player|vendor \d+|resident \d+ \S+) at stage [0-6] after [\d.]+ s held[ \t]*\r?$", re.M)}
_LEAVE_WORDS = ("none", "end", "off", "short", "gaveup")
# Gate round 9: ParkCart's two roll lines (Porter.inl, round 14). A point whose segment holds a roll line and no parked
# line after it ended with the roll held: the cart shown where it stood, not solid and unparked. Read for SY-09's note.
_ROLL = re.compile(r"^(?:\[([^\]\n]*)\])?(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*MOTH porter cart rolls (\d+\.\d\d) m to its "
                   r"place over (\d+\.\d) s[ \t]*\r?$", re.M)
_ROLL_PARKED = re.compile(_MOTH + r"cart parked after rolling[ \t]*\r?$", re.M)


def _near_value(v):
    """A body=/cart=/ice= field: metres, None for 'none', or -1 (nearer than anything) when it is neither."""
    return None if v == "none" else float(v) if re.fullmatch(r"-?\d+\.\d+", v) else -1.


def porter_block_log(txt):
    """A block-test log read strictly: None if it holds no begin line; else a dict with the begin fields, the points (each
    with its trap line and the way-round and set-down lines logged between its place line and its point line), the
    complete line, and 'errors', the reasons it cannot be read as one whole run."""
    begins = _PB_BEGIN.findall(txt)
    if not begins and "PORTERBLOCK" not in txt:
        return None
    err = []
    if len(begins) != 1:
        return {"errors": [f"{len(begins)} begin lines"], "points": [], "sha": None}
    sha, n, a, z, timeout, stuck, phase, fmt = begins[0]
    places = list(_PB_PLACE.finditer(txt))
    points = list(_PB_POINT.finditer(txt))
    traps = {int(m.group(1)): m for m in _PB_TRAP.finditer(txt)}
    done = _PB_DONE.findall(txt)
    kinds = collections.Counter(m.group(1) for m in _PB_ANY.finditer(txt))
    if kinds.get("fail"):
        err.append("a fail line")
    if len(done) != 1:
        err.append(f"{len(done)} complete lines")
    # Every PORTERBLOCK line must be one the strict patterns read: a point line in another shape is not skipped.
    if kinds.get("point", 0) != len(points) or kinds.get("trap", 0) != len(traps) or kinds.get("place", 0) != len(places):
        err.append("a PORTERBLOCK line in an unknown shape")
    idx = [int(m.group(1)) for m in points]
    if idx != list(range(int(a), int(z))):
        err.append(f"points {idx[:3]}.. are not {a}..{int(z) - 1} in order")
    if done and int(done[0][0]) != len(points):
        err.append("the complete line's count differs from the point lines")
    shapes = {m.group(9) is not None for m in points}
    if len(shapes) > 1:
        err.append("point lines with and without rounds=/rests=")
    # Gate round 7: format=11 on the begin line (round 11's harness) means leave= on every point line, after rounds= and
    # rests=; a log without it cannot carry leave= at all. A format this gate does not know is not read.
    leaves = {m.group(11) is not None for m in points}
    if fmt and fmt != "11":
        err.append(f"format={fmt} is not a format this gate reads")
    if fmt == "11" and (leaves != {True} or shapes != {True}):
        err.append("a format=11 log with point lines without leave= (or rounds=/rests=)")
    if not fmt and True in leaves:
        err.append("leave= on point lines without format=11 on the begin line")
    rows = []
    for m in points:
        i = int(m.group(1))
        pl = [p for p in places if int(p.group(1)) == i and p.start() < m.start()]
        seg = txt[pl[-1].end():m.start()] if pl else ""
        t = traps.get(i)
        rolls, roll_ends = list(_ROLL.finditer(seg)), [m_.start() for m_ in _ROLL_PARKED.finditer(seg)]
        rows.append({"i": i, "x": float(m.group(2)), "y": float(m.group(3)), "stand": m.group(4) == "1", "seated": m.group(5) == "1",
                     "stage": int(m.group(6)), "waits": int(m.group(7)), "held": float(m.group(8)),
                     "rounds": None if m.group(9) is None else int(m.group(9)), "rests": None if m.group(10) is None else int(m.group(10)),
                     "leave": m.group(11), "left": m.group(12) == "1", "parked": m.group(13) == "1", "end": m.group(14),
                     "overlaps": None if m.group(18) == "none" else int(m.group(18)) if m.group(18).isdigit() else -1,
                     **{k_: _near_value(m.group(g_)) for k_, g_ in (("body", 15), ("cart", 16), ("ice", 17))},
                     "stepped": len(_STEPPED.findall(seg)), "rests_logged": len(_RESTS.findall(seg)), "placed": bool(pl),
                     "rolls": [(m_.group(1), float(m_.group(2))) for m_ in rolls],
                     "roll_held": bool(rolls) and not any(e_ > rolls[-1].start() for e_ in roll_ends),
                     "leave_lines": {k_: len(p_.findall(seg)) for k_, p_ in _LEAVES.items()},
                     "trap": None if t is None else {"parked": t.group(2) == "1", "before": int(t.group(3)), "after": int(t.group(4)),
                                                     "trapped": t.group(6) == "1"}})
        if t is None:
            err.append(f"point {i} has no trap line")
    # Refuter round 6: the harness writes left=1 exactly when it ends a seated point 'left', and its complete line sums
    # the seated points' overlaps and counts the trapped points. A log whose lines disagree is not one run of it: before,
    # 'left=0 ... end=left' counted as left, and a complete line with overlaps the point lines did not show was read.
    odd = [r_["i"] for r_ in rows if (r_["end"] == "left") != r_["left"] or (r_["left"] and not r_["seated"])]
    if odd:
        err.append(f"left= and end= disagree at points {odd[:3]}")
    # Round 11: leave= is none exactly when she did not leave, and an off, short or gaveup leave has exactly its own line
    # between the point's place line and its point line, the others none (porter_block.py holds the log to the same).
    bad = [r_["i"] for r_ in rows if r_["leave"] is not None and (r_["leave"] not in _LEAVE_WORDS or (r_["leave"] == "none") != (not r_["left"])
                                                                 or any(n_ != int(r_["leave"] == k_) for k_, n_ in r_["leave_lines"].items()))]
    if bad:
        err.append(f"leave= disagrees with left= or with her own leave lines at points {bad[:3]}")
    if len(done) == 1:
        tot = sum(r_["overlaps"] for r_ in rows if r_["seated"] and r_["overlaps"] is not None)
        ntrap = sum(1 for r_ in rows if r_["trap"] and r_["trap"]["trapped"])
        if (int(done[0][1]), int(done[0][2])) != (tot, ntrap):
            err.append(f"the complete line's overlaps and trapped ({done[0][1]}, {done[0][2]}) differ from the point and trap lines ({tot}, {ntrap})")
    return {"sha": sha, "points": rows, "phase": phase, "stuck": float(stuck), "timeout": float(timeout), "errors": err,
            "complete": tuple(int(x) for x in done[0]) if len(done) == 1 else None,
            "format": ("round 11" if fmt == "11" and shapes == {True} and leaves == {True} else "mixed" if fmt or True in leaves
                       else "round 10" if shapes == {True} else "round 8" if shapes == {False} else "mixed")}


def block_known(r):
    """PorterBlock.inl's BlockKnown points (pitch-local metres), or [] if it is not in the source."""
    if not r.has(PORTER_BLOCK):
        return []
    m = re.search(r"static constexpr double BlockKnown\[\]\[2\]=\{(.*?)\};", blank(r.text(PORTER_BLOCK)), re.S)
    return [(float(a), float(b)) for a, b in re.findall(r"\{(-?[\d.]+),(-?[\d.]+)\}", re.sub(r"\s+", "", m.group(1)))] if m else []


# porter_block.py's BODY and PAD: her centre within the hold radius, or the cart or ice within the player's padding.
BLOCK_BODY, BLOCK_PAD = .45, .22


def block_judgement(d, commit, known, cartbox, want="round 10"):
    """What a block-test log shows, as (safe, live, trap, why): safe when it is one whole run of this harness's format
    with overlaps 0 at every seated point; live when every point also ends 'left' (a stuck, timed-out or unseated point is
    never liveness evidence: she did not pass the player there); trap when every trap line has trapped=0, the cart parked
    at one point or more, and parked points stand on all four sides of CartBox. why lists what fails, in order."""
    why = list(d["errors"])
    if d["sha"] != commit:
        why.append(f"begin sha {str(d['sha'])[:8]} is not the run's commit {commit[:8]}")
    if d.get("phase") != "Morning":
        why.append("not a morning")
    if d.get("format") != want:
        why.append(f"{d.get('format')} point lines (this harness logs {'format=11 and leave=, ' if want == 'round 11' else ''}rounds= and rests= on every point)")
    pts = d["points"]
    have = {(round(p["x"], 3), round(p["y"], 3)) for p in pts}
    lost = [q for q in known if (round(q[0], 3), round(q[1], 3)) not in have]
    if lost:
        why.append(f"Known points not run: {lost[:2]}")
    bad_count = [p["i"] for p in pts if p["rounds"] is not None and (p["rounds"] != p["stepped"] or p["rests"] != p["rests_logged"])]
    if bad_count:
        why.append(f"rounds=/rests= disagree with the logged ways round and set-downs at points {bad_count[:3]}")
    whole = not why
    over = [p["i"] for p in pts if p["seated"] and p["overlaps"] != 0]
    # Refuter round 7: the harness's own rule (porter_block.py passesThrough): a seated point also passes through the
    # player when her centre comes within BLOCK_BODY or the cart or the ice she carries within BLOCK_PAD ('none' is not
    # near: nothing of hers came by). Before, only the overlap count was read.
    near = [p["i"] for p in pts if p["seated"] and any(v is not None and v < lim for v, lim in
                                                         ((p.get("body"), BLOCK_BODY), (p.get("cart"), BLOCK_PAD), (p.get("ice"), BLOCK_PAD)))]
    safe = whole and not over and not near and d["complete"] is not None and d["complete"][1] == 0
    notleft = [(p["i"], p["end"]) for p in pts if p["end"] != "left"]
    # Round 11: a point she left by giving up her round (after PorterHoldMost seconds held) still ends 'left': for
    # liveness she did not hold for ever, so it counts, and it is listed; it is never a delivery (CH-12, FP-10).
    gaveup = [p["i"] for p in pts if p.get("leave") == "gaveup"]
    live = safe and not notleft
    traps = [p["trap"] for p in pts if p["trap"]]
    trapped = [p["i"] for p in pts if p["trap"] and p["trap"]["trapped"]]
    sides = set()
    for p in pts:
        if p["trap"] and p["trap"]["parked"] and not p["trap"]["trapped"]:
            x0, x1, y0, y1 = cartbox
            sides |= ({"W"} if p["x"] < x0 else set()) | ({"E"} if p["x"] > x1 else set()) | ({"S"} if p["y"] < y0 else set()) | ({"N"} if p["y"] > y1 else set())
    trap = live and len(traps) == len(pts) and not trapped and d["complete"][2] == 0 and sides == {"W", "E", "S", "N"}
    return safe, live, trap, {"errors": why, "overlaps": over, "near": near, "notleft": notleft, "trapped": trapped, "sides": sorted(sides), "gaveup": gaveup,
                              "short": [p["i"] for p in pts if p.get("leave") == "short"], "off": [p["i"] for p in pts if p.get("leave") == "off"],
                              "held": max((p["held"] for p in pts if p["seated"]), default=None)}


def held_roll_note(blocks, solid=False):
    """Gate round 9: the held rolls a bound, safe block test shows (SY-09's note): points that began a roll and logged no
    'parked after rolling' after it before the point ended, with the point's parked= 0. Evidence that the case occurs and
    that the point stayed safe while she was there; not a test of a player inside the cart after she has gone."""
    seen = [(rel, p) for rel, b_, (s_, *_rest) in blocks if s_ for p in b_["points"] if p.get("roll_held") and not p["parked"]]
    if not seen:
        return ""
    return ("; a bound block test shows it: " + "; ".join(
        f"{rel} point {p['i']} ({p['x']:g}, {p['y']:g}): the cart began a {p['rolls'][-1][1]:.2f} m roll"
        + (f" at {re.sub(r'^(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):\d+$', r'\1-\2-\3 \4:\5:\6Z', p['rolls'][-1][0])}"
           if p["rolls"][-1][0] else "")
        + f" and no 'parked after rolling' line followed before the point ended (parked=0, cart= {p['cart']} m, overlaps {p['overlaps']})"
        for rel, p in seen[:3]) + ". The roll was held to the end of the point, by CartRollClear or by the CartClear/CartWay "
        "gate that runs before it (the log does not say which), and the cart stayed shown and unparked, "
        + ("passable if CartRollClear held it (0c2b142 drops the solid then; for a player who stands still the CartClear/CartWay "
           "gate does not change mid-roll unless the solids round the parked place change), else solid where it stood if that "
           "step passed CartLeavesWayAt" if solid == "held" else
           "solid where it stood if that step passed CartLeavesWayAt, else passable (the log does not say which)" if solid else "passable")
        + "; this shows the case occurs and stayed safe while she was there, not a player standing inside that cart after she has gone")


# Gate round 7: what the round-11 code proves about leaving and liveness (porter_leave_r7 reads it exactly).
LIVENESS_R7 = (
    "Leaving, by code read (round 11): she leaves only through PorterLeave, which hides her where she stands with the ice she "
    "carries and destroys a cart she pulls unparked: it moves nothing, and an early leave (short or gaveup) returns before "
    "anything is drawn, so every drawn move is still one PorterBlocked tried, and the still-player simulation, which lets her "
    "hold for ever, covers every place she can reach. Liveness against one still holder, proved by code read: the holds of one "
    "holder who stays within {still:g} m of where they first held her add up in PorterStillHeld whatever breaks them (a way "
    "round, steps between holds), reset only when another holds her or they move; at {most:g} s she gives up her round and "
    "leaves (the ice set down at {rest:g} s), so if no one else holds her in between, that holder costs her at most {most:g} s "
    "of holds and a frame, the parking hold at most {release:g} s, and at most {rounds} step-outs of a way round with her clock "
    "standing (the first planned only after {after:g} s of one hold, the next {retry:g} s later in the same hold or {after:g} s into the next). Not bounded by it: holds that alternate between two "
    "holders, and a holder who moves more than {still:g} m between holds. A give-up is not a delivery: CH-12 and FP-10 do not "
    "count it. Whether she finds a way round, so that she leaves at her lane end rather than by giving up, rests on the "
    "runtime solids: TESTED_ONLY by a bound block test. ")


def step_outs_r7(lv):
    """Refuter round 7: the most ways round she can plan against one still holder before she gives up. A plan needs
    PorterRoundAfter seconds of one hold, then comes again every PorterRoundRetry seconds while that hold lasts, and a new
    hold starts the PorterRoundAfter wait again; PorterStillHeld is at least the hold's time at every plan and below
    PorterHoldMost (she gives up the tick it reaches it), so plan k needs after + k * min(after, retry) < most."""
    if lv["most"] <= lv["after"]:
        return 0
    return math.ceil((lv["most"] - lv["after"]) / min(lv["after"], lv["retry"]))


def sy09_r6(r, po, code, nocol, srcs):
    """SY-09 on the round-10 shape: the hold (her step, the cart and the ice swept against the player first), a taken seat
    moved along her haul, residents aside, a still holder walked round, one stage a tick."""
    r7 = bool(re.search(PORTER_LEAVE_R7, code))
    seen = "".join(body(code, h) for h in (PB_R6, r"void TendPorter\(\)", r"void SeatPorter\(\)", r"bool PorterPlanRound\(")
                   + ((PORTER_LEAVE_R7,) if r7 else ()))
    macros = sorted(macro_names(r) & set(re.findall(r"\b[A-Za-z_]\w*\b", seen)))
    req(not macros, f"no macro named like an identifier the porter code reads ({macros[:3]})")
    r8 = r7 and porter_read_r8(code)
    r10 = r8 and porter_read_r10(code)
    r11 = r10 and porter_read_r11(code)
    r12 = r11 and porter_read_r12(code)
    r13 = r12 and porter_read_r13(code)
    pins = (porter_pins_r13(r) if r13 else porter_pins_r12(r) if r12 else porter_pins_r11(r) if r11 else porter_pins_r10(r) if r10 else porter_pins_r8(r) if r8 else porter_pins_r7(r) if r7
            else porter_pins_r6(r))
    read = porter_read_name(code)
    req(not pins, f"porter code as read on {read} ({', '.join(pins)} changed: re-read it)")
    require_geometry_sites(r, "SY-09", memory_only=True)
    model = read_porter_model(r, po)
    req(model.get("shape") == ("r7" if r7 else "r6"), "the round-11 schedule" if r7 else "the round-10 schedule")
    hold = porter_hold_r6(code, model)
    req(hold["radius"] >= .45 and hold["pad_player"] >= .22, f"overlap radius {hold['radius']} m and padding {hold['pad_player']} m at least as set")
    roll = None
    if r8:
        # Gate round 8: the rolling cart. Every pose it is drawn at on its roll was tested with CartGap (the code footprint
        # DrawCart lies inside, checked above) against the player's place that frame; so for a player who stands still the
        # drawn cart is at least CartRollClear from them, which must be at least the overlap counter's padding.
        roll = (cart_roll_r11(code, hold["k"], srcs, r.text(BOROUGH), held_start=r12) if r11 else cart_roll_r10(code, hold["k"], srcs) if r10
                else cart_roll_r8(code, hold["k"], srcs))
        req(roll["clear"] >= hold["pad_player"], f"CartRollClear {roll['clear']:g} m at least the player padding {hold['pad_player']:g} m")
        if roll.get("solid"):
            # Gate round 10: the transient solid is the drawn footprint padded like every solid, by the player's padding.
            req(abs(roll["pad"] - hold["pad_player"]) < 1e-12, f"the roll's solid padded {roll['pad']:g} m, the player padding {hold['pad_player']:g} m")
    req(all(abs(model["env"][n] - hold["k"][n]) < 1e-12 for n in ("CartX", "CartY", "WalkY", "FarX")), "one set of porter constants")
    # The way round's slack: PorterSweeps samples the cart and the ice 0.02 m and 2 degrees apart, so a drawn place lies
    # within half a step of a sample; the ice is the only piece that turns (PorterBodyGap draws the cart at 90 whatever her
    # yaw), its far corner at most hypot(IceSide, IceFar) from her. That slack must sit inside PorterPad less the
    # counter's padding for the hold's 'never nearer' rule to keep a still player out of what is drawn.
    k = hold["k"]
    slack = hold["sw_step"] / 2 + math.hypot(k["IceSide"], k["IceFar"]) * math.radians(hold["turn_step"]) / 2
    req(slack < hold["pad"] - hold["pad_player"], f"sweep slack {slack:.3f} m inside PorterPad less the player padding")
    doc = r.text(DOC)
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    paces = sorted({speed, .3, 1.0028 / .3})
    hits, taken, seats = [], 0, set()
    for v_ in paces:
        h_, n_, s_ = porter_hits_r6(model, hold, v_)
        hits += h_
        taken = max(taken, n_)
        seats |= set(s_)
    hits = sorted(set(hits))
    kinds = {k_: [h for h in hits if h[5] == k_] for k_ in ("walk", "ice", "cart pass", "cart parked", "cart midday", "seated")}
    # Bound evidence: the block test and the leave line, from run folders bound to this source.
    bound, why = game_outputs(r)
    known = block_known(r)
    cb = (k["CartX"] - k["CartSide"] - .22, k["CartX"] + k["CartSide"] + .22, k["CartY"] + k["CartHandles"] - .22, k["CartY"] + k["CartTail"] + .22)
    blocks = []
    # The format this source's harness logs: round 11's begin line carries format=11 (and its point lines leave=).
    want = "round 11" if re.search(r'phase=%s format=11"', blank(r.text(PORTER_BLOCK))) else "round 10"
    for d_, rel, txt, m_ in bound:
        if rel.lower().endswith((".log", ".txt")) and (b_ := porter_block_log(txt)) is not None:
            blocks.append((rel, b_, block_judgement(b_, m_["commit"], known, cb, want)))
    leaves = [(rel, int(a), int(c)) for _, rel, txt, _ in bound if rel.lower().endswith((".log", ".txt")) for a, b, c, d in LEAVE_LINE.findall(txt)]
    over_logs = [x for x in leaves if x[2] > 0]
    over_block = [(rel, j["overlaps"]) for rel, b_, (s_, l_, t_, j) in blocks if not j["errors"] and j["overlaps"]]
    near_block = [(rel, j["near"]) for rel, b_, (s_, l_, t_, j) in blocks if not j["errors"] and j["near"]]
    trapped_block = [(rel, j["trapped"]) for rel, b_, (s_, l_, t_, j) in blocks if not j["errors"] and j["trapped"]]
    stuck_block = [(rel, j["notleft"]) for rel, b_, (s_, l_, t_, j) in blocks if s_ and j["notleft"]]
    live = [rel for rel, b_, (s_, l_, t_, j) in blocks if l_]
    trap_ok = [rel for rel, b_, (s_, l_, t_, j) in blocks if t_]
    unread = [(rel, j["errors"][0]) for rel, b_, (s_, l_, t_, j) in blocks if j["errors"]]
    gave = [(rel, j["gaveup"]) for rel, b_, (s_, l_, t_, j) in blocks if l_ and j["gaveup"]]
    lv = model.get("leave")
    measured = (f"porter NoCollision {nocol}; holds (no time release) when her next step, swept {hold['ahead']:g} m further, comes within "
                f"{hold['reach']:g} m of the player and nearer, or when the cart she pulls or the ice she carries, swept {hold['sw_ahead']:g} m "
                f"further in {hold['sw_step']:g} m and {hold['turn_step']:g} deg samples, comes within PorterPad {hold['pad']:g} m and nearer, "
                f"the player asked first; every drawn move (her rig, the pulled cart, the carried ice) is the move that hold tried; "
                f"seated only with the player {hold['seat']:g} m from her seat and PorterPad from the cart and the ice, a taken seat moved "
                f"along her haul ({taken} still-player places take it; seats used {[round(a, 2) for a in seats]}); "
                + (f"the cart rolled to its place (RollLength at least {roll['least']:g} s at {roll['pace']:g} m/s, a drawn step at most "
                   f"{roll['move']:.2f} m and {roll['turn_step']:.2f} deg), each roll pose drawn only {roll['clear']:g} m clear of the player and "
                   f"every resident (CartRollClear, against the {hold['pad_player']:g} m padding), "
                   + (f"solid where it is drawn (the footprint padded {roll['pad']:g} m, corners {roll['corner']:.3f} m) only where "
                      f"CartLeavesWayAt holds for that pose, the previous step's solid dropped first, the ways round its place read again "
                      f"when the solids near it change (TendCartWay), " if roll.get("solid") else "")
                   + f"parked and solid only at its place {k['PorterClear']:g} m clear (CartClear) with CartWay, " if roll else
                   f"the cart shown, parked and solid only {k['PorterClear']:g} m clear (CartClear), ")
                + f"parking hold {hold['release']:g} s from the parking; one stage a tick; "
                f"a still holder walked round after {k.get('PorterRoundAfter', float('nan')):g} s, each step of it tried by the same hold; "
                f"sweep slack {slack:.3f} m a move against {hold['pad'] - hold['pad_player']:.2f} m (PorterPad less the {hold['pad_player']:g} m padding); Beat "
                f"{' and '.join(f'{b:g}' for b in model['beats'])} s; paces {[round(v_, 2) for v_ in paces]} m/s; modelled still-player "
                f"places reached on her schedule: {len(kinds['walk'])} by her, {len(kinds['ice'])} by the ice, {len(kinds['cart pass'])} by "
                f"the pulled cart, {len(kinds['cart parked'])} parked onto, {len(kinds['cart midday'])} drawn onto at midday, "
                f"{len(kinds['seated'])} on her first frame; bound block-test logs {len(blocks)} (whole and safe {sum(1 for *_, j in blocks if j[0])}, "
                f"every point left {len(live)}" + (f" (by giving up her round at some point {len(gave)})" if r7 else "") + f", trap shown {len(trap_ok)}); "
                + "".join(f"{rel}: leaves end {len([p for p in b_['points'] if p.get('leave') == 'end'])}, off {j['off']}, short {j['short']}, "
                          f"gave up {j['gaveup']}, most held {j['held']} s; " for rel, b_, (s_, l_, t_, j) in blocks if s_ and r7)
                + f"bound leave lines {len(leaves)} (overlaps > 0: {len(over_logs)})")
    gaps = ("Safety against a player who stands still, by code read: the hold tests the very move that is drawn, and it never lets "
            "her come within 0.55 m of the player unless she is no nearer than she was (exact: her step is a segment), nor the "
            "cart or the ice within PorterPad unless no nearer (sampled: each move may lose up to the sweep slack, and the gate "
            "does not bound that loss over several moves in a row, so this part is argued, not proved); she starts 0.6 m and "
            "PorterPad clear (her seat, or the seat moved past them). So a way round, whatever places it picks, is held to the "
            "same rule as the schedule: the schedule's own places are simulated, the plan's are covered only by the hold. "
            + (LIVENESS_R7.format(release=hold["release"], rounds=step_outs_r7(lv), **lv) if r7 else
               "Liveness is not provable from the source: PorterPlanRound reads the runtime solids and can find no way round (in her "
               "last 0.75 m to the counter, the path the narrowest way round needs to ease back, it plans none; on her way out the "
               "only fallback is to wait); then she waits for good, holding, which the block test logs as 'stuck'. The 20 s set-down timer restarts with "
               "every new holder, so a hold that switches between holders never reaches it. ") +
            "Not modelled: a moving player (the overlap "
            "counter is the runtime check), residents and vendors (they only hold her; residents step aside), the landed ice on the "
            "counter (placed at stage 3 without a check), and the poseable copy the exchange attaches to her. Her body is a point with "
            "a 0.45 m reach. ")
    if roll:
        gaps += (f"The rolling cart (round 14), by code read: ParkCart returns unless CartClear and CartWay hold, on every call. It draws "
                 f"a roll pose (PutCart) only after testing that very pose with CartGap, the footprint DrawCart lies inside, against the "
                 f"player's place that frame and every resident's, and finding both at least CartRollClear {roll['clear']:g} m clear, "
                 f"more than the {hold['pad_player']:g} m padding; otherwise it returns and the cart stays where it was. So a player "
                 f"who stands still is never inside a drawn roll pose. The solid CartBox is added, and PorterParked set, only after "
                 f"the step to the parked pose (or, with no roll, at the parked place itself), which CartClear keeps "
                 f"{k['PorterClear']:g} m clear; "
                 + ((SOLID_ROLL_NOTE_R11.replace(_HELD_START_OLD_R11, _HELD_START_R12) if roll.get("held_start")
                     else SOLID_ROLL_NOTE_R11 if roll.get("held_drops") else SOLID_ROLL_NOTE_R10).format(
                        **roll, pad_player=hold["pad_player"], cells=roll["grid"][0] * roll["grid"][1], nx=roll["grid"][0], ny=roll["grid"][1])
                    + (CORNER_NOTE_R10.format(**roll, pad_player=hold["pad_player"]) if roll["clear"] < roll["corner"]
                       else CORNER_OK_R11.format(**roll) if roll.get("held_drops") else "")
                    if roll.get("solid") else
                    "while it rolls, or is held mid-roll, the cart is shown and not solid, so it cannot "
                    "trap anyone, and a moving player can walk into it, as into any of the NoCollision cart. ")
                 + f"The still-player "
                 f"simulation models the parked pose (A) and the cart left where she let it go (B); the roll poses between them are "
                 f"covered by the code's own test, not simulated. The test is of each drawn pose, not of the path between two "
                 f"(at most {roll['move']:.2f} m and {roll['turn_step']:.2f} deg apart). A roll held for good leaves the cart "
                 f"unparked{held_roll_note(blocks, "held" if roll.get("held_drops") else bool(roll.get("solid")))}. "
                 + (after_leave_note(*after_leave_seen(blocks)) if roll.get("held_drops") else "")
                 + f"Her rig and the cart are drawn at the ground's height under them (PorterGround), which moves them "
                 f"only up and down: the pitch-local places, yaws and sweeps are unchanged. ")
    src = [at(PORTER, po, "FPorterHold PorterBlocked("), at(PORTER, po, "static bool PorterSweeps("), at(PORTER, po, "static bool StepNears("),
           at(PORTER, po, "double PorterSeatPast("), at(PORTER, po, "bool PorterPlanRound("), at(PORTER, po, "bool CartLeavesWay("),
           at(PORTER, po, "const bool Parking="), at(PORTER, po, "++PorterOverlaps"), at(PORTER_BLOCK, r.text(PORTER_BLOCK), "void BlockReport(")] \
        + ([at(PORTER, po, "void PorterLeave("), at(PORTER, po, "PorterStillHeld+=Lapse")] if r7 else []) \
        + ([at(PORTER, po, "bool RollBlocked="), at(PORTER, po, "B->Solid.Add(CartBox(*Stall));")] if roll else []) \
        + ([at(PORTER, po, "B->Solid.Add(StepBox);"), at(PORTER, po, "void TendCartWay(")] if roll and roll.get("solid") else [])
    walked = kinds["walk"] + kinds["ice"] + kinds["cart pass"] + kinds["cart parked"]
    placed_on = kinds["cart midday"] + kinds["seated"]
    miss = []
    extra = ""
    if stuck_block:
        extra += (f"Liveness counterexample (bound): {stuck_block[0][0]} ends {stuck_block[0][1][:3]} (point, end): she never passed "
                  "the player there, so the log is not liveness evidence. ")
    if unread:
        extra += f"Bound block-test log not read as one whole run: {unread[0][0]}: {unread[0][1]}. "
    seen_rels = {rel for rel, *_ in blocks}
    loose = [(p_, b_) for p_ in r.glob(RUNS + "**/*") if p_.lower().endswith((".log", ".txt")) and p_ not in seen_rels
             and (b_ := porter_block_log((r.root / p_).read_text(encoding="utf-8", errors="replace"))) is not None]
    if loose:
        extra += ("Unbound block-test logs, evidence for nothing here (a stuck or unseated point in one is a liveness "
                  "counterexample only for the commit it ran): " + "; ".join(f"{p_}: {block_summary(b_)}" for p_, b_ in loose[:2]) + ". ")
    if walked:
        x, y, d, s, sc, kind = min(walked, key=lambda h: h[2])
        v = DISPROVED
        notes = f"Counterexample: a player standing still at ({x}, {y}) m (pitch-local) is reached by {kind} at {d} m in stage {s} (scenario {sc}). " + gaps
    elif over_logs or over_block:
        v = DISPROVED
        w = over_logs[0] if over_logs else over_block[0]
        notes = f"Counterexample: {w[0]} (bound run) logs overlaps at {w[1:]}. " + gaps
    elif near_block:
        v = DISPROVED
        notes = (f"Counterexample: {near_block[0][0]} (bound run) logs her centre within {BLOCK_BODY:g} m, or the cart or the ice "
                 f"within {BLOCK_PAD:g} m, of the player at seated points {near_block[0][1][:3]} (porter_block.py's passesThrough). " + gaps)
    elif trapped_block:
        v = DISPROVED
        notes = f"Counterexample: {trapped_block[0][0]} (bound run) logs the player trapped at points {trapped_block[0][1][:3]}. " + gaps
    elif live and trap_ok and not placed_on and roll and roll.get("held_drops") and roll.get("held_start") \
            and roll["clear"] >= roll["corner"] and all(after_leave_seen(blocks)):
        # Gate round 13: every item the missing list below can name is met (a bound whole block test where every point
        # left, the trap shown on all four sides, the held-start code, the corner, a cart left and a cart held after she
        # went), so the verdict is the one the notes have always named: safety argued by code read (the sampled sweep's
        # slack over several moves is not bounded), liveness and trapping TESTED_ONLY by the bound runs.
        v, notes = TESTED_ONLY, gaps
    else:
        v, notes = UNKNOWN, gaps
        if placed_on:
            w = placed_on[0]
            miss.append(f"the cart's and her first places kept clear of a player standing there (e.g. at ({w[0]}, {w[1]}) m), or a test that shows they are")
        if not live:
            miss.append("a scripted block-test log of this source in a run folder whose run.json binds it: one whole run "
                        "('PORTERBLOCK begin sha=<the run's commit> ... phase=Morning" + (" format=11" if r7 else "") + "', a point and a trap line for each point, "
                        "'complete points=N overlaps=0 trapped=0'), covering the Known points, every point 'end=left' with "
                        f"overlaps=0, body= at least {BLOCK_BODY:g} m and cart= and ice= at least {BLOCK_PAD:g} m (or none), and rounds=/rests= equal to its 'stepped round'/'sets the ice down' lines"
                        + (f" ({unbound_note(why)})" if why else ""))
        if not trap_ok:
            # Gate round 11: name the sides a bound block test where every point left has shown (a parked point, trapped=0).
            shown = sorted({x for rel, b_, (s_, l_, t_, j) in blocks if l_ for x in j["sides"]}, key="WESN".index)
            lacking = [x for x in "WESN" if x not in shown]
            miss.append("trapping by test: in a bound block test, the cart parked (parked=1) with the player standing on each "
                        "side of CartBox, and trapped=0 at every point"
                        + (f" (bound block tests where every point left show {', '.join(shown)}; none on {', '.join(lacking)})"
                           if live and shown and lacking else ""))
        if roll and roll.get("held_drops"):
            # Gate round 11 (0c2b142): the parked re-check is the parking test now; a roll held by the CartClear/CartWay gate
            # still keeps a solid re-read only through the parked place's signature (TRAP_CODE_R11). The corner item follows
            # the numbers, as in round 10. The after-she-has-gone item closes on bound evidence of both kinds of cart.
            if not roll.get("held_start"):
                miss.append(TRAP_CODE_R11)
            if roll["clear"] < roll["corner"]:
                miss.append(CORNER_R10.format(**roll))
            held, unrolled = after_leave_seen(blocks)
            want_ = [w_ for w_, have_ in (("left where she let it go (never solid)", unrolled),
                                          ("held mid-roll (passable when CartRollClear holds it)", held)) if not have_]
            if want_:
                miss.append(AFTER_LEAVE_R11.format(missing=" and ".join(want_)))
        elif roll and roll.get("solid"):
            # Gate round 10 (b56a353): the re-check on a LOD change is code now, but not the parking test (TRAP_CODE_R10);
            # a step can put the transient solid round a still player's corner (CORNER_R10) while CartRollClear is below
            # the solid's corner reach.
            miss += [TRAP_CODE_R10.format(nx=roll["grid"][0], ny=roll["grid"][1]) if roll["edges_on_grid"] else TRAP_CODE_R10B]
            if roll["clear"] < roll["corner"]:
                miss.append(CORNER_R10.format(**roll))
            miss.append(AFTER_LEAVE_R10)
        else:
            miss += [TRAP_CODE_R6, AFTER_LEAVE_R8 if roll else AFTER_LEAVE_R6]
    return Result("SY-09", "systems", v, measured, "0 interpenetrations in a scripted block test", src, extra + notes, missing=miss)


def sy09(r):
    po = r.text(PORTER)
    preproc_guard(r)
    code = blank(po)
    nocol = "C->SetCollisionEnabled(ECollisionEnabled::NoCollision);" in body(code, r"void SeatPorter\(\)")
    tp = body(code, r"void TendPorter\(\)")
    srcs = [r.text(rel) for rel in r.glob(SRC + "*") if rel.endswith((".inl", ".cpp", ".h"))]
    if not re.search(r"\bPorterBlocked\s*\(", tp):
        # 36b026d shape: no hold at all. Her positions are a function of the time since she was seated.
        uses_player = bool(re.search(r"\bHere\b|Allowed\(", tp))
        v = DISPROVED if nocol and not uses_player else UNKNOWN
        return Result("SY-09", "systems", v, f"porter NoCollision {nocol}; no hold rule; path depends on player {uses_player}",
                      "0 interpenetrations in a scripted block test", [at(PORTER, po, "NoCollision"), at(PORTER, po, "void ParkCart()")],
                      "No avoidance: her positions are a function of the time since she was seated, so a player standing on "
                      "the walk line is passed through.")
    # Four hold shapes are modelled, each exactly: gate/r3 (186920d), a lane ahead of her; a68737b, her next step swept;
    # e22c58a (round 5), her step and what moves with her swept; the round-10 tip (gate round 6), the same hold with
    # holders named, residents aside, a taken seat moved and a way round a still holder.
    if re.search(PB_R6, code):
        return sy09_r6(r, po, code, nocol, srcs)
    if re.search(PORTER_SWEEPS, code):
        return sy09_r5(r, po, code, nocol, srcs)
    r4 = bool(re.search(PB, code))
    pbh = PB if r4 else PB_R3
    seen = tp + body(code, pbh)
    if r4:  # the seat, the parking and the cart's drawing decide where she and the cart go too
        seen += "".join(body(code, h) for h in (r"bool PorterSeatFree\(const V& Seat\)const", r"void SeatPorter\(\)",
                                                 r"void ParkCart\(\)", r"static void DrawCart\(FPen& P\)"))
    # A macro can hide a release or rename what the model reads; with one, the code is not what it reads as.
    idents = set(re.findall(r"\b[A-Za-z_]\w*\b", seen))
    macros = sorted(macro_names(r) & idents)
    req(not macros, f"no macro named like an identifier TendPorter reads ({macros[:3]})")
    expect = PORTER_STATE_WRITES_R4 if r4 else PORTER_STATE_WRITES
    writes = porter_state_writes(srcs, PORTER_STATE_R4 if r4 else PORTER_STATE)
    req(writes == expect, f"porter hold/schedule state written only as modelled ({sorted(set(writes) ^ set(expect))[:3]})")
    moves = [m.group(1) for t in srcs for m in re.finditer(r"\bPorter\s*(?:\.\s*Get\s*\(\s*\)\s*)?->\s*(\w+)\s*\(", blank(t))]
    req(moves.count("SetRelativeTransform") == 1 and not [x for x in moves if re.match(
        r"Set\w*(?:Location|Rotation|Transform|Scale3D|Scale)|Reset\w*|MoveComponent|Add\w*|Attach\w*|Teleport\w*|K2_\w+|Detach\w*|"
        r"SetupAttachment|SetAbsolute|SetMobility", x) and x != "SetRelativeTransform"], "the porter is moved only by TendPorter's one transform")
    req(not any(re.search(r"PorterOverlaps\s*(?:\+\+|--|[-+*/]?=(?!=))|(?:\+\+|--|&)\s*PorterOverlaps", blank(r.text(rel)))
                for rel in r.glob(SRC + "*") if rel != PORTER and rel.endswith((".inl", ".cpp", ".h"))),
        "PorterOverlaps written only in Porter.inl")
    bl = re.sub(r"\s+", "", req(re.search(r"\bconst bool Blocked=([^;]*);", tp), "Blocked").group(1))
    wt = re.sub(r"\s+", "", req(re.search(r"\bconst bool Waiting=([^;]*);", tp), "Waiting").group(1))
    pbb = re.sub(r"\s+", "", body(code, pbh))
    clock = r"\bNow\b|PorterWaitSince|PorterHeld|PorterLast|PorterStart|\bT\b|\bDt\b|Seconds\(|PorterWaits|GetWorld"
    gates = [("Blocked", bl), ("Waiting", wt), ("PorterBlocked", pbb)]
    if r4:
        gates.append(("PorterSeatFree", re.sub(r"\s+", "", body(code, r"bool PorterSeatFree\(const V& Seat\)const"))))
    timed = next((f"{n}={x}" for n, x in gates if re.search(clock, x)), None)
    if timed:  # the lane hold itself ends on a clock: a player who stands still in her lane is walked into
        return Result("SY-09", "systems", DISPROVED, f"porter NoCollision {nocol}; lane hold {timed[:160]} reads a clock",
                      "0 interpenetrations in a scripted block test", [at(PORTER, po, "const bool Blocked=")],
                      "Counterexample: a player who stands still ahead of her in her lane is held for, then walked through, "
                      "once the clock in Blocked runs out.")
    if r4:
        return sy09_r4(r, po, code, nocol, srcs)
    hold = porter_hold_r3(code)
    req(hold["blocked"] == "Stall&&Afoot&&PorterBlocked(PorterAt,PorterStage<4?Stall->Axis:-Stall->Axis)", "Blocked: the lane test on Afoot stages")
    req(hold["radius"] >= .45, f"overlap radius {hold['radius']} m is at least the 0.45 m it was set at")
    model = porter_model(po)
    env = model["env"]
    req("CartY" in env, "CartY")
    doc = r.text(DOC)
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    run = porter_run(model, speed)
    moving = sorted(s for s in range(6) if run["where"](s, (st0 := (run["st"][s - 1] if s else 0.))) !=
                    run["where"](s, (st0 + run["st"][s]) / 2))
    unchecked = [s for s in moving if s not in hold["afoot"]]
    allhits = porter_walk_into_r3(run, hold)
    seated_on = [h for h in allhits if h[5]]  # seated onto a player who stands where she appears: not a walk into them
    hits = [h for h in allhits if not h[5]]
    after_hold = [h for h in hits if h[4]]
    by_stage = collections.Counter(h[3] for h in hits)
    # Runtime evidence: the leave line of a morning run with at least one hold (a block test, not an empty walk).
    runs = [(p, int(a), float(b), int(c), int(d)) for p, txt in run_texts(r) for a, b, c, d in LEAVE_LINE.findall(txt)]
    bad = [x for x in runs if x[3] > 0]
    good = [x for x in runs if x[3] == 0 and x[1] >= 1]
    measured = (f"porter NoCollision {nocol}; holds for the player ahead within {hold['reach']:g} m in a lane +-{hold['lane']:g} m on stages "
                f"{sorted(hold['afoot'])} (no time release); moving stages {moving}, of which not hold-checked {unchecked}; "
                f"parking hold while the player is in CartBox, released after {hold['release']} s; "
                f"modelled still-player places she comes within {hold['radius']:g} m of: {len(hits)} "
                f"walking into them (by stage {dict(sorted(by_stage.items()))}, {len(after_hold)} after the parking hold), "
                f"seated onto them {len(seated_on)}; "
                f"run logs with the leave line {len(runs)} (overlaps 0 with a hold: {len(good)}; overlaps > 0: {len(bad)})")
    notes = notes_tail = ("Code reading can at best show that avoidance exists; 0 interpenetrations rests on a scripted block test. "
             "Her positions follow her schedule clock, which pauses while she holds (T=Now-PorterStart-PorterHeld), "
             "so they are no longer a function of time alone. The model covers a player who stands still; a moving "
             "player, residents (who do not avoid her) and the cart while it rolls are not modelled. ")
    if seated_on:
        notes = notes_tail = notes + (f"She is seated (NoCollision) at the west end of the walk whoever stands there: "
                                      f"{len(seated_on)} still-player places are inside her from her first step. ")
    miss = []
    if hits:
        x, y, d, s, _, _ = min(hits, key=lambda h: (h[3] not in unchecked, h[2]))  # the clearest: unchecked stage, closest
        v = DISPROVED
        notes = (f"Counterexample: a player standing still at ({x}, {y}) m (pitch-local: along the row, across it) is reached "
                 f"at {d} m in stage {s}" +
                 (f"; stage(s) {unchecked} move with no hold check (the stage 1 step from the walk to the counter line)" if unchecked else "") +
                 ". ")
        if after_hold:
            x, y, d, s, _, _ = min(after_hold, key=lambda h: h[2])
            notes += (f"She also resumes through a blocker: a player standing in the cart's footprint at ({x}, {y}) m holds her "
                      f"{hold['release']:g} s before parking, then she walks on and reaches them at {d} m in stage {s}. ")
        notes += ("Her lane hold (Blocked) has no time release in this code; a sidestep after a 3 s hold exists only on an "
                  "unmerged branch. " + notes_tail)
    elif bad:
        v = DISPROVED
        notes = f"Counterexample: {bad[0][0]} logs overlaps {bad[0][3]}. " + notes
    elif seated_on:
        # She is seated with NoCollision where she starts; a player standing there is inside her. Not a walk into
        # them, but not 0 interpenetrations either: held back from TESTED_ONLY, not called a counterexample.
        v = UNKNOWN
        miss = [f"her seat kept clear of a player standing there (e.g. at ({seated_on[0][0]}, {seated_on[0][1]}) m), or a test that shows it is",
                TRAP_MISSING]
    elif good:
        v = UNKNOWN
        notes += f"Run log {good[0][0]}: waits {good[0][1]}, overlaps 0, residents {good[0][4]}. The log is not tied to this code's commit."
        miss = [TRAP_MISSING]
    else:
        v = UNKNOWN
        miss = ["a scripted block-test log (.log/.txt outside Docs/AAA and Saved/AAA) with 'MOTH porter waits N held S s "
                "overlaps 0 residents R', N >= 1", TRAP_MISSING]
    return Result("SY-09", "systems", v, measured, "0 interpenetrations in a scripted block test",
                  [at(PORTER, po, "bool PorterBlocked("), at(PORTER, po, "const bool Afoot="), at(PORTER, po, "const bool Parking="),
                   at(PORTER, po, "else if(Stage==1)"), at(PORTER, po, "++PorterOverlaps")], notes, missing=miss)


# ---------------------------------------------------------------- audio

def au01(r):
    a, td = r.text(AUDIO), r.text(TIDE)
    mm = body(a, r"void MountMarketAudio\(\)")
    loops = re.findall(r"StartLoop\(TEXT\(\"(\w+)\"\)", mm)
    via = "Pawn->Sound->LoopOn(Name,Mount,Offset,Level,Machine)" in a
    lo = body(td, r"UAudioComponent\* UTideAudio::LoopOn\(")
    emit = "Emit(Wave, bMachine ? ESpace::Machine : ESpace::Swarm, Offset, Parent, Level)" in lo
    em = body(td, r"UAudioComponent\* UTideAudio::Emit\(")
    flags = {f: f in em for f in ("A.bSpatialize = true;", "SPATIALIZATION_Default", "A.bAttenuateWithLPF = true;",
                                   "A.bEnableOcclusion = true;", "A.bEnableReverbSend = true;")}
    two_d = bool(re.search(r"Cue\(|PlaySound\w*\(|SpawnSound\w*\(|CreateSound2D\(", strip_code(a)))
    starts = {}
    for phase, packaged, rel, d in bench_runs(r):
        starts[rel.split("/")[-1]] = len(d.get("audioStarts", []))
    ok = via and emit and all(flags.values()) and not two_d and len(loops) >= 3  # every loop in MountMarketAudio, at least the original 3
    return Result("AU-01", "audio", PROVED if ok else DISPROVED,
                  f"loops {loops} (cart loop only when Cart exists); LoopOn->Emit {emit}; attenuation {sum(flags.values())}/5; 2D calls {two_d}; recorded starts {starts}",
                  "every market loop (at least the original 3; 2 in the evening) on the spatial path; none 2D",
                  [at(AUDIO, a, "StartLoop(TEXT"), at(TIDE, td, "UTideAudio::LoopOn"), at(TIDE, td, "A.bSpatialize = true;")])


def au03(r):
    a = r.text(AUDIO)
    radius = re.search(r"\(Here-Stall->Centre\)\.Size\(\)<([\d.]+)", a)
    bad = []
    runs, used, why = bench_runs_bound(r)
    for phase, packaged, rel, d in runs:
        for s in d["stops"]:
            if s["name"] in ("Orso's counter", "Pear house", "Pottery", "Instruments", "Market row") and "room Old Chimes" not in s["audio"]:
                bad.append(f"{rel} stop {s['index']} {s['name']} frame {s['frame']}: '{s['audio'].split(';')[-1].strip()}'")
    v = DISPROVED if radius or bad else TESTED_ONLY
    return Result("AU-03", "audio", v,
                  f"switch rule: {'radius ' + radius.group(1) + ' m from the Moth stall' if radius else 'not a radius'}; market stops outside the room {len(bad)}"
                  + (f"; from bound run logs: {used}" if used else ""),
                  "room 'Old Chimes' at every market stop and 'street' beyond; boundary matches the parcels",
                  [at(AUDIO, a, "Size()<"), BENCHSRC + ":89-92 (Instruments is FindPitch on block (-12,4))"] + [x[2] for x in runs],
                  ("Smallest counterexample: " + bad[0] + "." if bad else "")
                  + ("" if used else " Run folders under Docs/Spindle/Logs are not read: " + unbound_note(why) + "." if why else ""))


def au04(r):
    a, po = r.text(AUDIO), r.text(PORTER)
    header = "Three installed ElevenLabs masters, never regenerated" in a
    voices = bool(re.search(r"Speak|Speech|Voice\w*\(|FishAudio|Fish Audio", a + po, re.I) and re.search(r"Speak\(|FishAudio", a + po))
    ledgers = r.glob("**/*.ledger.json")
    miss = ["provider statement of charges (a *.ledger.json in the repository is not read as one)"] if ledgers else ["*.ledger.json / provider ledger (gitignored)"]
    # Refuter round 5: spend cannot be established from the repository, and any file named *.ledger.json (an empty one
    # did) is not a provider ledger, so ledgers never raise AU-04 above UNKNOWN.
    v = DISPROVED if voices or not header else UNKNOWN
    # Owner attestation (2026-12-22): the contract's spend clause has no repository evidence, so the owner's own
    # statement, asked for in exactly these words and recorded with where and when it was said, raises AU-04 to
    # TESTED_ONLY at most, never PROVED. ASSUMPTION: the record is the owner's; a planted record cannot be told apart
    # from a real one by this gate, so the source message is named for a human to check.
    att = owner_attestation(r, "AU-04", OWNER_SPEND_WORDS)
    note = "Spend cannot be established from the repository."
    if v == UNKNOWN and att:
        v, miss = TESTED_ONLY, []
        note += f" Owner attestation {att['owner']} at {att['at']} ({att['where']}): '{att['said']}'. Not checked against provider statements."
    return Result("AU-04", "audio", v, f"SFX header says installed ElevenLabs masters {header}; voice calls in pass {voices}; ledgers in repo {len(ledgers)}; owner attestation {bool(att)}",
                  "0 routing violations; 0 unapproved charges", [at(AUDIO, a, "ElevenLabs"), ".gitignore (AGENTS.md, *.ledger.json)"] + ([OWNER_RECORDS] if att else []),
                  note, missing=miss)


OWNER_RECORDS = "Docs/Owner/Attestations.json"
OWNER_SPEND_WORDS = "no unapproved spend on Old Chimes"


def owner_attestation(r, ob, words):
    """The owner's recorded statement for one obligation, or None. Only an exact, complete record counts: the
    obligation id, the owner 'dyl', the exact words asked for, an ISO time and where it was said."""
    if not r.has(OWNER_RECORDS):
        return None
    try:
        recs = r.json(OWNER_RECORDS)
    except Unparsed:
        return None
    for rec in recs if isinstance(recs, list) else []:
        if (isinstance(rec, dict) and rec.get("obligation") == ob and rec.get("owner") == "dyl" and rec.get("said") == words
                and isinstance(rec.get("where"), str) and rec["where"].strip()
                and isinstance(rec.get("at"), str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", rec["at"])):
            return rec
    return None


def au08(r):
    td = r.text(TIDE)
    table = req(re.search(r"constexpr FLocationMix Locations\[\] = \{(.*?)\};", td, re.S), "Locations table").group(1)
    music = re.findall(r'^\s*\{TEXT\("(\w+)"\), TEXT\("\w+"\), \{', table, re.M)
    sl = body(td, r"void UTideAudio::SetLocation\(int32 InLocation\)")
    guard_same_music = bool(re.search(r"Locations\[[^\]]+\]\.Music\s*==|Music\s*!=|SameMusic", sl))
    # Later shape (gaps pass): a flag that is exactly "score playing && same Music", and a top-level
    # "if (flag) { ... return; }" before the new StartLoop whose block starts and retires nothing.
    if not guard_same_music:
        code = strip_code(sl)
        flag = re.search(r"const bool (\w+)\s*=\s*Score\.IsValid\(\)\s*&&\s*Score->IsPlaying\(\)\s*&&\s*"
                         r"FCString::Strcmp\(\s*TidePcm::Locations\[Next\]\.Music\s*,\s*TidePcm::Locations\[Area\]\.Music\s*\)\s*==\s*0\s*;", code)
        if flag:
            start = code.find("StartLoop(TidePcm::Locations[Area].Music")
            for ret in re.finditer(r"\bif\s*\(\s*" + flag.group(1) + r"\s*\)\s*\{([^{}]*)\}", code):
                blk = ret.group(1)
                if (re.search(r"\breturn\s*;", blk) and not re.search(r"StartLoop|RetireLoop|\bScore\s*=", blk)
                        and depth_at(code, ret.start()) == 0 and not re.search(r"\bif\s*\([^()]*\)\s*$", code[:ret.start()])
                        and start != -1 and ret.start() < start):
                    guard_same_music = True
                    break
    restarts = "StartLoop(TidePcm::Locations[Area].Music" in sl and "RetireLoop(Score" in sl and not guard_same_music
    same = len(music) > 5 and music[4] == music[5]
    v = DISPROVED if restarts else PROVED
    return Result("AU-08", "audio", v,
                  f"street area 4 music '{music[4] if len(music) > 4 else '?'}', Old Chimes area 5 music '{music[5] if len(music) > 5 else '?'}' (same {same}); "
                  f"SetLocation starts a new score loop on any area change without a same-track guard: {restarts}",
                  "0 music restarts on boundary crossings", [at(TIDE, td, "constexpr FLocationMix Locations"), at(TIDE, td, "void UTideAudio::SetLocation")],
                  "Bench records show the room changing between stops, so the crossing occurs on the route." + orchestra_note(r, sl))


def orchestra_note(r, sl):
    """Gate round 9: what SetLocation does when main 20b769d's orchestra plays the score (read, not scored)."""
    code = strip_code(sl)
    rain = r.text(SRC + "RainScore.h") if r.has(SRC + "RainScore.h") else ""
    if not (re.search(r"\bif\s*\(\s*Orchestra\s*\)\s*\{\s*Mix\(\s*[\d.]+f?\s*\)\s*;\s*return\s*;\s*\}", code)
            and code.find("if(Orchestra)") < code.find("StartLoop(") and "constCuePlace=Area==2?Vault:Streets;" in re.sub(r"\s+", "", blank(rain))):
        return ""
    return (" With the rain score's orchestra (when RainScore.bank opens), SetLocation starts no loop: it hands the area to the "
            "player and returns, and the player keeps one cue, Streets, for every area but the vault (2), with its cursor running, "
            "so crossing from the street (4) into Old Chimes (5) changes the desks' levels and restarts nothing.")


# ---------------------------------------------------------------- fidelity and performance

def fp02(r):
    hits = [p for p in legacy_evidence(r.glob("**/*.json")) if "SK_Orso" in (r.root / p).read_text(encoding="utf-8", errors="replace")
            and re.search(r"skin|roundtrip|round-trip", (r.root / p).read_text(encoding="utf-8", errors="replace"), re.I)]
    return Result("FP-02", "fidelity_performance", UNKNOWN, f"round-trip comparator outputs for SK_Orso/SK_Oilskin in repo: {len(hits)}",
                  "comparator passes with --materials and --skin", [".agents/skills/unreal-import-fidelity/SKILL.md"],
                  "Comparator output is not committed.", missing=[] if hits else ["comparator output for SK_Orso and SK_Oilskin"])


def fp04(r):
    res = []
    for phase, packaged, rel, d in bench_runs(r):
        s = stops_by_name(d)["Orso's counter"]
        res.append((s["mapsResident"], s["maps"]))
    resident_all = all(a == b for a, b in res)
    sharp = [p for p in r.glob(D + "*") if re.search(r"(Orso|Moth).*(Sharp|Native)|(Sharp|Native).*(Orso|Moth)", p)]
    v = DISPROVED if not resident_all else (TESTED_ONLY if sharp else UNKNOWN)
    return Result("FP-04", "fidelity_performance", v, f"Orso-stop residency {res}; native-resolution sharpness evidence {len(sharp)}",
                  "resident == total at each stop plus a visible-sharpness check", [x[2] for x in BENCH],
                  "Full mip residency alone cannot establish visible sharpness.", missing=[] if sharp else ["native-resolution close captures"])


def fp05(r):
    mj, cs = r.json(MOTHJSON), r.text(CHEATSHEET)
    floor = int(req(re.search(r"Texture floor \| (\d+)", cs), "texture floor").group(1))
    small = []
    for e in mj.get("vendorMaps", []):
        name, size = e.split()
        w, h = map(int, size.split("x"))
        if min(w, h) < floor:
            small.append((name, size))
    measured = f"vendor maps below {floor}: {len(small)} of {len(mj.get('vendorMaps', []))} (e.g. {small[:1]})"
    sources = [MOTHJSON + " vendorMaps", at(CHEATSHEET, cs, "Texture floor")]
    notes = f"Moth.json is from module {mj.get('module', '?')[:8]}; the vendor textures are content assets not changed by later source. px/m audit absent."
    # Round 5: a run bound to this source, whose vendor textures are the ones Assets.json records at HEAD, supersedes
    # Moth.json for the vendor maps. Its size per map is the smaller of the 'MOTH vendor map' line (itself the smaller
    # of source and built) and, in an editor run, the forced build's 'after' size.
    rf = run_folders(r)
    bound, why = game_outputs(r)
    runs = []
    for d, rel, txt, m in bound:
        maps = {}
        for name, w, h in re.findall(r"MOTH vendor map (\w+) (\d+)x(\d+)\s*$", txt, re.M):
            maps[name] = min(maps.get(name, 10 ** 9), int(w), int(h))
        for name, w, h in re.findall(r"MOTH vendor build (\w+) before \d+x\d+ \d+ mips pending \d after (\d+)x(\d+) ", txt):
            maps[name] = min(maps.get(name, 10 ** 9), int(w), int(h))
        paths = {n: "Content/" + p_ + ".uasset" for n, p_ in re.findall(r"MOTH vendor mips (\w+) source .*? /Game/(\S+)\.\1\s*$", txt, re.M)}
        count = re.findall(r"MOTH vendors \d+ triangles \d+ maps (\d+) ", txt)
        if not maps:
            continue
        if (set(paths) != set(maps) or len(count) < 1 or any(int(c) != len(maps) for c in count)
                or not {e.split()[0] for e in mj.get("vendorMaps", [])} <= set(maps)):  # refuter round 5: no partial runs
            why.append(f"{rel}: vendor map lines incomplete")
            continue
        ok, reason = rf.bind(d, game_inputs(r), assets=sorted(paths.values()), game=True)
        if not ok:
            why.append(reason)
            continue
        runs.append((rel, maps))
    v = DISPROVED if small else UNKNOWN
    miss = []
    if runs:
        low = sorted({(n, x) for _, mp in runs for n, x in mp.items() if x < floor})
        measured = (f"vendor maps below {floor} in bound runs: {len(low)} of {len(runs[0][1])} ({[rel for rel, _ in runs]}; e.g. {low[:1]})"
                    f"; Moth.json (module {mj.get('module', '?')[:8]}, superseded) {len(small)}")
        sources += [rel for rel, _ in runs]
        notes = "Vendor maps from runs bound to this source and to Assets.json's textures. px/m audit absent; Orso, porter, dressing, decal and tower maps not audited."
        v = DISPROVED if low else UNKNOWN
        if not low:
            miss = ["texture dimension and UV-density (px/m) audit of every map on the route beyond the vendors' (Orso, porter, dressing, decals, towers), counter goods 1024-2048 px/m"]
    elif why:
        notes += " Run folders under Docs/Spindle/Logs are not read: " + unbound_note(why) + "."
    return Result("FP-05", "fidelity_performance", v, measured,
                  f"minimum {floor} px; counter goods 1024-2048 px/m", sources, notes, missing=miss)


def fp06(r):
    bc, cs = r.json(D + "BenchCompareChimes.json"), r.text(CHEATSHEET)
    thr = float(req(re.search(r"mean RGB < (\d+(?:\.\d+)?) of 255", cs), "frame-diff threshold").group(1))
    deltas = [(p, s["name"], s["meanDelta"]) for p in PHASES for s in bc[p]["stops"]]
    worst = max(deltas, key=lambda x: x[2])
    ok = len(deltas) == 27 and worst[2] < thr and abs(worst[2] - bc.get("worstMeanDelta", -1)) < 1e-9
    v = TESTED_ONLY if ok else (DISPROVED if worst[2] >= thr else UNKNOWN)
    return Result("FP-06", "fidelity_performance", v, f"{len(deltas)} matched frames; worst {worst[2]} at {worst[0]} {worst[1]}",
                  f"max < {thr:g}", [D + "BenchCompareChimes.json", at(CHEATSHEET, cs, "mean RGB")],
                  "One sampled frame per stop; consistency between builds, not fidelity.")


# Round 5 (second refuter): one sentence ("Geometry review approved.") in any .md under Docs/ moved FP-07 and FP-08 from
# DISPROVED to UNKNOWN. A review record is now a committed JSON file under Docs/ (not the gate's own Docs/AAA/) holding
#   {"geometryReview": [{"trigger": "<name>", "measured": <the exact count reviewed>, "reviewer": "...",
#                        "date": "YYYY-MM-DD", "decision": "..."}, ...]}
# one entry per exceeded trigger, each naming the count the gate measures now (a review of another count is not a review
# of this one). In a git work tree the file must be committed as it is at HEAD. Prose does not count.
def review_records(r, triggers):
    """{trigger name: [files reviewing it at the measured count]} for the given {name: measured count}."""
    rf = run_folders(r)
    head = rf.tree("HEAD") if rf.git else None
    got = {k: [] for k in triggers}
    for p in legacy_evidence(r.glob("Docs/**/*.json")):
        raw = (r.root / p).read_bytes()
        if head is None or head.get(p) != _blob(raw):
            continue
        try:
            d = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        ents = d.get("geometryReview") if isinstance(d, dict) else None
        for e in (ents if isinstance(ents, list) else [ents] if isinstance(ents, dict) else []):
            if not isinstance(e, dict) or e.get("trigger") not in triggers:
                continue
            ok = (type(e.get("measured")) is int and e["measured"] == triggers[e["trigger"]]
                  and all(isinstance(e.get(k), str) and e[k].strip() for k in ("reviewer", "decision"))
                  and isinstance(e.get("date"), str) and re.fullmatch(r"\d{4}-\d\d-\d\d", e["date"]))
            if ok:
                got[e["trigger"]].append(p)
    return got


def fp07(r):
    city, mj, doc = r.text(CITY), r.json(MOTHJSON), r.text(DOC)
    combined = req(re.search(r"([\d.]+) million combined", city), "combined trigger").group(1)
    trig = float(combined) * 1e6
    arrival = int(req(re.search(r"Arrival geometry with the tower families \| ([\d,]+) faces", doc), "arrival").group(1).replace(",", ""))
    vend_full = int(re.search(r"full (\d+)", mj["vendors"][0]).group(1))
    exceeded = [x for x in (("arrival", arrival), ("vendors LOD0", vend_full)) if x[1] > trig]
    got = review_records(r, dict(exceeded))
    reviews = sorted({p for ps in got.values() for p in ps})
    # Refuter round 5: a review record is a human claim, so it lifts an exceeded trigger to UNKNOWN, never to PROVED; and
    # (second refuter) only a structured, committed record per exceeded trigger at its measured count counts.
    v = PROVED if not exceeded else (UNKNOWN if all(got.values()) else DISPROVED)
    return Result("FP-07", "fidelity_performance", v, f"triggers exceeded {exceeded} (Moth.json skyline {mj['skyline']['geometryAfter']:,}); review records {reviews}",
                  f"a documented review per exceeded trigger (>{trig:,.0f} combined)", [at(CITY, city, "million combined"), at(DOC, doc, "Arrival geometry with"), MOTHJSON])


def fp08(r):
    city, doc, vp = r.text(CITY), r.text(DOC), r.json(D + "VendorPerf.json")
    pct = float(req(re.search(r"or a (\d+)% rise at one stop", city), "rise trigger").group(1))
    arrival = int(req(re.search(r"Arrival geometry with the tower families \| ([\d,]+) faces", doc), "arrival").group(1).replace(",", ""))
    line = vp["frameTimeMs"]["LodMoth"]["vendors"][0]
    lod2, lod1 = int(re.search(r"triangles (\d+)", line).group(1)), int(re.search(r"near (\d+)", line).group(1))
    r2, r1 = 100 * lod2 / arrival, 100 * lod1 / arrival
    got = review_records(r, {"vendors LOD2 rise": lod2})
    reviews = sorted({p for ps in got.values() for p in ps})
    v = PROVED if r2 <= pct else (UNKNOWN if reviews else DISPROVED)
    return Result("FP-08", "fidelity_performance", v, f"vendors alone: LOD2 {r2:.2f}%, LOD1 {r1:.2f}% of {arrival:,}; review records {reviews}",
                  f"rise <= {pct:g}% or reviewed", [at(CITY, city, "% rise"), at(DOC, doc, "Arrival geometry with"), D + "VendorPerf.json"],
                  "Spindle.md's '3%' limit is the agent's own; vendors-only is a lower bound on the pass's rise.")


def film_record_history(r, films_rel, bench_rels):
    """Round 5 (second refuter). Every commit in HEAD's history that touched Films.json or the editor Bench*.json records,
    read for the release Films.json names now: [(commit, record)] where a bench record's filmSha differed from Films.json's
    sha256 for the same film. None when this checkout is not a git work tree. The film bytes are not in the repository, so
    the hashes are compared record to record: one hand edit (a bench filmSha copied from Films.json, or Films.json's
    sha256 copied from the bench) made them agree and turned FP-10 from DISPROVED to UNKNOWN, and with a doc edit to
    PROVED. A published release's films do not change, so a mismatch once committed for this release stands until a new
    release (a new name in Films.json) is hashed from the films that were run."""
    if not run_folders(r).git:
        return None
    cur = r.json(films_rel).get("release")
    log = r.git("log", "--format=%H", "HEAD", "--", films_rel, *bench_rels)
    if not log or log[0] != 0:
        return None

    def show(c, rel):
        o = r.git("show", f"{c}:{rel}")
        if not o or o[0] != 0:
            return None
        try:
            return json.loads(o[1])
        except json.JSONDecodeError:
            return None
    found = []
    for c in log[1].split():
        films = show(c, films_rel)
        if not isinstance(films, dict) or films.get("release") != cur:
            continue
        sha = {f.get("source"): f.get("sha256") for f in films.get("films", []) if isinstance(f, dict)}
        for rel in bench_rels:
            d = show(c, rel)
            if isinstance(d, dict) and d.get("film") in sha and sha[d["film"]] != d.get("filmSha"):
                found.append((c[:8], rel.rsplit("/", 1)[-1]))
    return found


def porter_at_stop(txt, stop):
    """In a whole bench log, the porter when the bench logged the named stop: 'on' (seated and not yet gone), 'gone'
    (seated, then left) or None (no such stop, or never seated before it)."""
    m = next((x for x in _STOP.finditer(txt) if x.group(2) == stop), None)
    if not m:
        return None
    before = txt[:m.start()]
    seated = [x.end() for x in re.finditer(r"\bMOTH porter .+? speed [\d.]+ path \d+ samples clear \d+", before)]
    if not seated:
        return None
    return "gone" if re.search(r"\bMOTH porter (?!waits )\S.*? left[ \t]*\r?$", before[seated[-1]:], re.M) else "on"


# Gate round 7: the round-11 bench's own record of the delivery in frame (Benchmark.inl's BenchReport at the Ice cart stop)
# and its bench-only hold of her seating (BenchHoldPorter, released at most BenchPorterLead s of film before that stop).
_BENCH_PORTER = r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*(?:Display|Warning):[ \t]*BENCH porter "
_FRAMED1 = re.compile(_BENCH_PORTER + r"delivery framed 1: set down in stop (\d+) (.+?) at (-?[\d.]+) s of film, the camera settled at "
                      r"(-?[\d.]+) s, stage (-?\d) at its end[ \t]*\r?$", re.M)
_FRAMED_ANY = re.compile(r"BENCH porter delivery framed (\S+)")
_BENCH_STAGE = re.compile(_BENCH_PORTER + r"stage (-?\d) at frame (\d+) in stop (\d+) (.+?)(?: \(left\))?[ \t]*\r?$", re.M)
_BENCH_RELEASE = re.compile(_BENCH_PORTER + r"seating released \(bench only\) at frame (\d+)", re.M)


def bench_framed(txt, route, travel, rate):
    """Whether a whole morning bench log of the round-11 bench shows the delivery framed: ('framed', why) when its one
    'delivery framed 1' line agrees with the bench's own stage lines and route (the stop is the Ice cart stop, the camera
    settled BenchTravel after it began, the set-down is the first stage-3-or-later line after her release, in that stop,
    after the camera settled and before the next stop, at its frame over the rate), ('not framed', why) for a 'framed 0'
    line, and (None, why) when the lines are missing or disagree. route: [(name, start)] in order."""
    marks = _FRAMED_ANY.findall(txt)
    if not marks:
        return None, "no 'BENCH porter delivery framed' line"
    if len(marks) != 1:
        return None, f"{len(marks)} 'delivery framed' lines"
    if marks[0].rstrip(":") == "0":
        return "not framed", "the bench logs 'delivery framed 0'"
    m = _FRAMED1.search(txt)
    if not m or marks[0] != "1:":
        return None, "a 'delivery framed' line in another shape"
    names = [n for n, _ in route]
    if "Ice cart" not in names:
        return None, "no Ice cart stop on the route"
    k = names.index("Ice cart")
    start, nxt = route[k][1], (route[k + 1][1] if k + 1 < len(route) else float("inf"))
    stop, name, at_, settled = int(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4))
    rel = _BENCH_RELEASE.search(txt)
    if not rel or rel.start() > m.start():
        return None, "no bench release of her seating before it"
    first = next((x for x in _BENCH_STAGE.finditer(txt, rel.end()) if int(x.group(1)) >= 3), None)
    why = []
    if (stop, name) != (k, "Ice cart"):
        why.append(f"stop {stop} {name} is not the route's Ice cart stop {k}")
    if abs(settled - (start + travel)) > .05:
        why.append(f"settled at {settled} s, not {start + travel:g} s")
    if not (settled - .05 <= at_ < nxt):
        why.append(f"set down at {at_} s, outside the settled stop")
    if first is None or first.start() > m.start() or int(first.group(3)) != k or abs(int(first.group(2)) / rate - at_) > .05:
        why.append("the set-down second does not match the bench's own first stage 3 line")
    return (None, "; ".join(why)) if why else ("framed", f"set down at {at_:g} s of film, the camera settled at {settled:g} s")


def fp10(r):
    films, rel_, bs, po, doc = r.json(D + "Films.json"), r.json(D + "Release.json"), r.text(BENCHSRC), r.text(PORTER), r.text(DOC)
    route = re.findall(r'\{TEXT\("([^"]+)"\),([\d.]+),(-?\d)\}', bs)
    cart_start = next(float(s) for n, s, _ in route if n == "Ice cart")
    sha = {f["source"]: f["sha256"] for f in films["films"]}
    rows, okshape = [], True
    for phase, packaged, rel, d in bench_runs(r):
        okshape &= d["frames"] == d["seconds"] * d["rate"] == 3600 and d["rate"] == 12 and len(d["stops"]) == 9
        if not packaged:
            rows.append((phase, sha.get(d["film"]) == d["filmSha"]))
    verified = sorted(rel_.get("verified", [])) == sorted(f["name"] for f in films["films"])
    history = film_record_history(r, D + "Films.json", [rel for _, packaged, rel in BENCH if not packaged])
    morning = r.json(f"{D}BenchMorning.json")
    spawn = max(float(x[3]) for x in morning["audioStarts"])
    cart = next((s for s in morning["stops"] if s["name"] == "Ice cart"), None)
    # Round 7: the round-11 bench holds her seating (bench only) until shortly before the Ice cart stop, so the model's
    # leave timed from the first audio start does not apply; and the per-stop frame times that turned film into wall
    # seconds come from contended runs, which never count for timing. With the hold neither is read.
    bcode = blank(bs)
    bench_hold = "void BenchHoldPorter()" in bcode and "PorterFailed=true;BenchPorterHold=1;" in re.sub(r"\s+", "", bcode)
    framing = "BENCH porter delivery framed 1:" in bcode
    prev, wall = 0, 0.0
    if not bench_hold:
        for s in morning["stops"]:
            if s["name"] == "Ice cart":
                break
            wall += (s["frame"] - prev) * s["meanMs"] / 1000
            prev = s["frame"]
    # When does the porter leave, in wall seconds after the visitor starts? The same porter model as CH-12, at the pace
    # Spindle.md documents (the code's pace follows the hurry clip, which the repository does not hold). Round 5 (second
    # refuter): the model only ever disproves. 'Not gone yet' is not 'shown' (and a doc edit to 0.40 m/s made it PROVED);
    # a counterexample must hold whichever Beat runs, so it takes the latest leave; and her hold excuses an early leave
    # only when the hold is live, that is, the porter code is the pinned e22c58a read (a 'Stall && false && ...' left the
    # text 'PorterBlocked(' in place and FP-10 UNKNOWN when she left before the stop).
    speed = float(m.group(1)) if (m := re.search(r"\(([\d.]+) m/s\)", doc)) else 1.11
    parse, late, held, leave = None, False, False, None
    try:
        model = read_porter_model(r, po)
        leaves = []
        for b in model["beats"]:
            seen = porter_run(model, speed, b)["seen"]
            req(seen and seen[-1][0] == 6, "porter leaves within the modelled horizon")
            leaves.append(seen[-1][1])
        leave = max(leaves)
        late = spawn + leave < min(cart_start, wall) and cart is not None and not bench_hold
        has_hold = bool(re.search(r"\bPorterBlocked\s*\(", body(blank(po), r"void TendPorter\(\)")))
        held = has_hold and not porter_pins(r)
        if late and has_hold and not held:
            parse = "her hold rule is not a pinned read (e22c58a or the round-10 tip), so whether it is live is unknown"
    except Unparsed as e:
        parse = str(e)
    # Delivery shown: a bound morning bench log of this source in which she is seated and not yet gone at the Ice cart stop.
    # A bound one where she has already left is a counterexample (the CombinedTip morning bench, unbound, is one: she
    # leaves at 04:43:07, the Ice cart stop is logged at 04:44).
    bound, why = game_outputs(r)
    mornings_ = [(rel, txt) for _, rel, txt, m_ in bound if rel.endswith(".log") and (d := bench_log(txt))
                 and d["phase"] == "Morning" and ("UnrealEditor" in txt) == (m_.get("build") == "editor")]
    at_stop = [(rel, porter_at_stop(txt, "Ice cart")) for rel, txt in mornings_]
    gone = [rel for rel, w in at_stop if w == "gone"]
    # Round 7: a bench that logs whether the delivery was framed shows it only with its own 'framed 1' line, consistent
    # with its stage lines and route; 'framed 0' (bound) is a counterexample; a missing or inconsistent line shows nothing.
    route_t = [(n, float(t)) for n, t, _ in route]
    travel = num(r"static constexpr double BenchTravel=([\d.]+);", bs, "BenchTravel") if framing else None
    rate = int(num(r"static constexpr int BenchRate=(\d+)", bs, "BenchRate")) if framing else None
    framed = {rel: bench_framed(txt, route_t, travel, rate) for rel, txt in mornings_} if framing else {}
    # The delivery is shown in a film only if the log is that film's run: with the framing record, the bound folder's own
    # BenchMorning.json must record the same film (filmSha) as Docs/Spindle/BenchMorning.json, the record FP-10 holds to Films.json.
    folders = {rel: (d_, m_) for d_, rel, _, m_ in bound}

    def same_film(rel):
        j = bound_output(r, *folders[rel], "BenchMorning.json")
        try:
            return j is not None and morning.get("filmSha") is not None and json.loads(j).get("filmSha") == morning.get("filmSha")
        except (json.JSONDecodeError, AttributeError):
            return False
    shown = [rel for rel, w in at_stop if w == "on" and (not framing or (framed[rel][0] == "framed" and same_film(rel)))]
    other_film = [rel for rel, w in at_stop if w == "on" and framing and framed[rel][0] == "framed" and not same_film(rel)]
    unframed = [rel for rel, (f_, _) in framed.items() if f_ == "not framed"]
    unbound_gone = [p for p in r.glob(RUNS + "**/*.log") if p not in {x for x, _ in at_stop}
                    and (t_ := (r.root / p).read_text(encoding="utf-8", errors="replace")) and bench_log(t_)
                    and porter_at_stop(t_, "Ice cart") == "gone"]
    fails = ([] if okshape else ["frame/stop shape"]) + [f"Bench{p}.json filmSha differs from Films.json" for p, x in rows if not x] \
        + ([] if verified else ["Release.json verified list"]) \
        + [f"{rel} filmSha differed from Films.json for release {films.get('release')} at {c}" for c, rel in (history or [])][:3] \
        + ([f"BenchMorning.json 'Ice cart' (frame {prev}-{cart['frame']}) after the porter has left"] if late and not held and not parse else []) \
        + [f"{rel} (bound): the porter has left before the Ice cart stop" for rel in gone[:2]] \
        + [f"{rel} (bound): the bench logs the delivery not framed at the Ice cart stop" for rel in unframed[:2]]
    if fails:
        v, miss = DISPROVED, []
    elif parse or not shown or history is None:
        v = UNKNOWN
        miss = ([f"parse: {parse}"] if parse else []) \
            + ([] if shown else ["a morning bench log of this source (bound by run.json) with the porter seated and not yet gone at the "
                                 "Ice cart stop" + (" and its 'delivery framed 1' line consistent with its stage lines" if framing else "")
                                 + (f" ({unbound_note(why)})" if why else "")]) \
            + (["a git work tree, to read the history of the film records"] if history is None else [])
    else:
        v, miss = TESTED_ONLY, []
    note = ""
    # Gate round 8 (10c323a): the release is no longer a fixed lead in film seconds. It aims the set-down BenchPorterAim s
    # of film after the camera settles, from BenchPorterHaul s of wall time scaled by a running mean of the measured frame
    # times, so how far before the stop she is released depends on the run's frame times; at the latest at the stop.
    flat_b = re.sub(r"\s+", "", bcode)
    aimed = ("constdoubleFilmPerWall=BenchFrameMs>0.?(1000./BenchRate)/BenchFrameMs:1.;"
             "constdoubleReleaseAt=BenchRoute[IceStop].Start+BenchTravel+BenchPorterAim-BenchPorterHaul*FilmPerWall;"
             "if(BenchPorterHold==1&&(Index>=IceStop||(T>=ReleaseAt&&(BenchDuckDone||!BenchMeter))))BenchReleasePorter(N,T);") in flat_b
    if bench_hold:
        when = ("until the film reaches ReleaseAt = the stop's start + BenchTravel + BenchPorterAim - BenchPorterHaul x the film "
                "seconds a wall second buys at the frame times measured so far (a running average, BenchFrameMs, each frame weighted 0.1), once the duck "
                "reading is done or the meter is off, and at the latest when the stop begins: so how long before the stop she is released depends "
                "on the run's frame times, and she can be released well before it when frames are short"
                if aimed else "until at most BenchPorterLead s of film before the Ice cart stop")
        note = (f" The bench holds her seating (bench only, BenchHoldPorter) {when}; in play she is seated when the Moth "
                "block is built. Whether a delivery timed by that hold counts as "
                "'the delivery route in action' is the owner's judgement. A bound 'framed 1' line is the bench's own reading: it "
                "says the ice was set down while the camera held the Ice cart stop, not that she is unoccluded in the frame. "
                "It belongs to the bench film of its run, which must also be the released film for this obligation.")
    if late and held:
        note = (f" Her unheld schedule leaves before the Ice cart stop (frame {prev}-{cart['frame']}); her hold can only delay "
                "her, so that is not a counterexample by itself.")
    return Result("FP-10", "fidelity_performance", v,
                  f"3600 frames at 12 fps x9 stops in all 6 runs {okshape}; editor film sha == Films.json {rows}; release verified {verified}; "
                  f"record history mismatches for this release {history if history is None else len(history)}; "
                  + ("porter seated by the bench's own hold (bench only), not at spawn, so the model's leave from spawn and the "
                     "contended runs' frame times are not read; " if bench_hold and leave is not None else
                     f"porter gone by ~{spawn + leave:.1f} s wall at Spindle.md's {speed} m/s (spawn <= {spawn:.2f} s + {leave:.1f} s, the later Beat) "
                     if leave is not None else "porter model unread ") +
                  (f"Ice cart stop at {cart_start:g} s film; " if bench_hold else f"vs Ice cart stop at {cart_start:g} s film / ~{wall:.0f} s wall; ") +
                  f"bound morning bench logs with her on the route at the stop {sum(1 for _, w in at_stop if w == 'on')}, "
                  + (f"with the delivery framed {[(rel.rsplit('/', 2)[-2], w_) for rel, (f_, w_) in framed.items() if f_ == 'framed']}, "
                     f"not framed {len(unframed)}, unread {[(rel, w_) for rel, (f_, w_) in framed.items() if f_ is None][:2]}, "
                     f"framed but of another film than BenchMorning.json's {other_film[:2]}, " if framing else "")
                  + f"gone {len(gone)}; unbound bench logs where she has gone before it {unbound_gone[:2]} (not evidence)",
                  "one take >= 300 s, 9/9 stops in order, delivery shown, SHA-256 matches Films.json",
                  [D + "Films.json", D + "Release.json", at(BENCHSRC, bs, "Ice cart"), at(PORTER, po, "const double Carry=")] + [x[2] for x in BENCH],
                  "Film bytes are not in the repo, so hashes are compared record-to-record only, and never credited beyond TESTED_ONLY. "
                  "Pawn jumps per stop with Stream(true); the camera is scripted. The modelled leave is at Spindle.md's pace, a label: "
                  "it can disprove, never show the delivery." + (" Counterexamples: " + "; ".join(fails) + "." if fails else "") + note,
                  missing=miss)


def fp21(r):
    mods = {}
    for phase, packaged, rel, d in bench_runs(r):
        mods.setdefault("packaged" if packaged else "editor", set()).add(d["module"])
    mj = r.json(MOTHJSON)
    st = r.json(D + "Street.json") if r.has(D + "Street.json") else {}
    bench_mods = set().union(*mods.values())
    stale = [(MOTHJSON, mj.get("module", "")[:8])] if mj.get("module") not in bench_mods else []
    if st.get("module") and st["module"] not in bench_mods:
        stale.append((D + "Street.json", st["module"][:8]))
    g = r.git("diff", "--quiet", "5abdae9", "HEAD", "--", "Source")
    src_same = None if g is None or g[0] not in (0, 1) else g[0] == 0
    one_each = all(len(v) == 1 for v in mods.values())
    v = DISPROVED if stale else (PROVED if src_same and one_each else UNKNOWN)
    return Result("FP-21", "fidelity_performance", v,
                  f"bench modules {{{', '.join(k + ':' + '/'.join(sorted(y[:8] for y in x)) for k, x in mods.items())}}}; Source unchanged 5abdae9..HEAD {src_same}; "
                  f"cited records from other modules {stale}",
                  "every cited record from a build of this commit; appearance verdicts on the packaged build",
                  [x[2] for x in BENCH] + [MOTHJSON, D + "Street.json", "git diff 5abdae9 HEAD -- Source"],
                  "Module hashes are not stamped with a commit; the 5abdae9 link is by source identity.")


def fp14(r):
    doc = r.text(DOC)
    stops = re.search(r"restore_runtime\.py --verify` now stops at `([^`]+)`", doc)
    v = DISPROVED if stops else UNKNOWN
    return Result("FP-14", "fidelity_performance", v, f"recorded verify result: {'stops at ' + stops.group(1) if stops else 'none'}",
                  "restore_runtime.py --verify passes on a fresh clone", [at(DOC, doc, "restore_runtime.py --verify")],
                  "The repository's own record states the failure; a clean-machine log would supersede it.",
                  missing=[] if stops else ["clean-machine verify log"])


def fp15(r):
    doc, m = r.text(DOC), r.text(MOTH)
    holders = [(i + 1, l.strip()) for i, l in enumerate(doc.splitlines()) if re.fullmatch(r"[A-Z][A-Z_]+_TABLE", l.strip())]
    contra = []
    if "no daily routine yet; the game exposes no clock" in doc and "int MarketClock()" in m:
        contra.append((line_no(doc, "no daily routine yet"), "'no clock' vs MarketClock in Moth.inl"))
    if "skipped two times in three" in doc and re.search(r"%4\)\)", body(m, r"void TendMoth\(\)")):
        contra.append((line_no(doc, "two times in three"), "'two times in three' vs Key()%4 (3/4)"))
    for i, l in enumerate(doc.splitlines(), 1):
        if "no ice porter" in l and r.has(PORTER):
            contra.append((i, "'no ice porter' vs Porter.inl"))
    if r.has(RUN) and "Ice tally" in r.text(RUN):
        for i, l in enumerate(doc.splitlines(), 1):
            if "no delivery discrepancy" in l:
                contra.append((i, "'no delivery discrepancy' vs the ice tally in SpindleRun.inl"))
    k = len(holders) + len(contra)
    return Result("FP-15", "fidelity_performance", PROVED if k == 0 else DISPROVED,
                  f"placeholders {holders}; contradictions {contra}", "0 placeholders and 0 claims contradicting the code",
                  [DOC, MOTH])


# ---------------------------------------------------------------- run folders (round 6)
#
# What each run folder under Docs/Spindle/Logs/ would show, printed after the verdicts. The binding rules are the ones
# above, unchanged: a folder that does not bind is evidence for nothing, and this report says why it does not bind and,
# separately, what its logs hold, so the PC knows what a bound run of this source must show. A format-1 manifest
# (Tools/run_manifest.py) carries the gate's fields (build, files, outputs) only when its runner called bind(); its
# kept files are read here from its invocations' outputs too, for the report only.
_DUCK = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*BENCH duck rest [\d.]+ margin over score and rest (-?[\d.]+) dB", re.M)
_ORCHESTRA = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*TORRID SCORE orchestra online, \d+ bytes[ \t]*\r?$", re.M)
_DUCK_UNEVEN = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Warning:[ \t]*BENCH duck uneven", re.M)
_SEATED = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*MOTH porter .+? speed [\d.]+ path \d+ samples clear \d+[ \t]*\r?$", re.M)
_LEFT = re.compile(r"^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*Display:[ \t]*MOTH porter (?!waits )\S.*? left[ \t]*\r?$", re.M)


def folder_files(m):
    """The files a manifest names as kept in its folder: the gate's 'outputs', and a format-1 record's invocation outputs."""
    names = set((m.get("outputs") or {}) if isinstance(m.get("outputs"), dict) else ())
    for inv in m.get("invocations") or []:
        for o in (inv.get("outputs") or []) if isinstance(inv, dict) else []:
            if isinstance(o, dict) and isinstance(o.get("file"), str) and "/" not in o["file"]:
                names.add(o["file"])
    return sorted(names)


def block_summary(d):
    """A block-test log in a few words: points, overlaps, traps, parking and how each point ended."""
    pts = d["points"]
    ends = collections.Counter(p["end"] for p in pts)
    seated = [p for p in pts if p["seated"]]
    over = sum(p["overlaps"] or 0 for p in seated)
    trapped = sum(1 for p in pts if p["trap"] and p["trap"]["trapped"])
    parked = sum(1 for p in pts if p["parked"])
    return (f"block test at {str(d['sha'])[:8]} ({d.get('format')} lines): {len(pts)} points, {len(seated)} seated, overlaps "
            f"{over} where seated, trapped {trapped}, cart parked at {parked} (with none parked the trap check is vacuous), "
            f"ends {dict(sorted(ends.items()))}"
            + (f", leaves {dict(sorted(collections.Counter(p['leave'] for p in pts).items()))}" if any(p.get("leave") for p in pts) else "")
            + (f"; not one whole run: {d['errors'][0]}" if d["errors"] else ""))


def _stamp_ms(line):
    """UTC seconds, with milliseconds, of an engine-stamped line, or None."""
    m = re.match(r"\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d+)\]", line)
    if not m:
        return None
    a, b, c, d, e, f, ms = (int(x) for x in m.groups())
    return calendar.timegm((a, b, c, d, e, f, 0, 0, 0)) + ms / 1000.


def bench_summary(txt, timing=None):
    """A bench log in a few words: phase, the porter's morning and the duck at Orso's counter. timing: the frame times
    bench_frame_times read for this log (bound and uncontended), or None when the folder does not count for timing."""
    d = bench_log(txt)
    if d is None:
        return None
    out = [f"{d['phase']} bench, {d['frames']} frames"]
    out.append(f"frame times mean ms per stop {[round(x) for x in timing[1]]}, p95 max {timing[2]:g}" if timing
               else "frame times not read (not a bound, uncontended run: never timing)")
    seats, left = _SEATED.findall(txt), _LEFT.findall(txt)
    if seats:
        st, lt = _stamp_ms(seats[0]), (_stamp_ms(left[0]) if left else None)
        leave = LEAVE_LINE.findall(txt)
        out.append(f"porter seated {len(seats)}x, " + (f"left {lt - st:.1f} s after her first seating (engine stamps)" if st is not None and lt is not None else "not left")
                   + (f", leave line waits {leave[-1][0]} held {leave[-1][1]} s overlaps {leave[-1][2]}" if leave else "")
                   + f", at the Ice cart stop {porter_at_stop(txt, 'Ice cart')}")
    duck = _DUCK.findall(txt)
    if duck:
        # Gate round 9: since main 20b769d (the rain score) the score is the orchestra (RainScore.h's player over
        # RainScore.bank), not the location loops, whenever the bank opens; DuckScore's ScoreDuck reaches it as the bus's
        # LocalGain, without the location's Level. A margin is said to be against the orchestra only when the log says it
        # came online; otherwise it was measured against the old loops (or a bank that failed to open).
        orch = bool(_ORCHESTRA.search(txt))
        out.append(f"duck margin over score and rest {', '.join(duck)} dB" + (" (uneven bell and lift cues warned)" if _DUCK_UNEVEN.search(txt) else "")
                   + (" against the orchestra score" if orch else " against the location loops (no 'TORRID SCORE orchestra online' line)"))
    return "; ".join(out)


def run_folder_report(r):
    """One line per run folder: its manifest, whether it binds for the game checks (and why not), and what its logs hold."""
    rf = run_folders(r)
    inputs = game_inputs(r)
    times, _ = bench_frame_times(r)
    lines = []
    for d in rf.dirs:
        if d not in rf.manifests:
            continue
        m = rf.manifests[d]
        if m is None:
            lines.append(f"{d}: run.json is not a JSON object")
            continue
        ok, why = rf.bind(d, inputs, game=True)
        contended = contended_run(d, m)
        head = (f"{d}: commit {str(m.get('commit'))[:8]}, dirty {m.get('dirty')}, contended {m.get('contended')}"
                f"{' (never timing)' if contended else ''}, build {m.get('build')}, files listed {len(m['files']) if isinstance(m.get('files'), dict) else 'none'}; "
                + ("bound for the game checks" if ok else f"not bound: {why}"))
        what = []
        named = folder_files(m)
        here = sorted(p[len(d) + 1:] for p in r.glob(d + "/*") if p[len(d) + 1:] != MANIFEST)
        unlisted = [n for n in here if n not in named]
        if unlisted:
            head += f"; holds files its run.json does not list, never evidence: {unlisted}"
        # Gate round 9: say when the runner itself recorded a failure (a format-1 invocation's status), so a bound folder
        # such as a market day stopped by hand is not read as a finished run. Binding is unchanged: a failed run can still
        # hold a counterexample, and each check reads only what its own patterns find (a stopped day has no 480 s span).
        failed = [inv for inv in m.get("invocations") or [] if isinstance(inv, dict) and inv.get("status") not in (None, "ok")]
        if failed:
            head += (f"; runner status {failed[0].get('status')} (exit {failed[0].get('exitCode')}): "
                     f"{str(failed[0].get('error'))[:160]}")
        for name in named + unlisted:
            rel = d + "/" + name
            if not r.has(rel) or not name.lower().endswith((".log", ".txt")):
                continue
            txt = r.text(rel)
            tag = " (unlisted)" if name in unlisted else ""
            b = porter_block_log(txt)
            if b is not None:
                what.append(f"{name}{tag}: {block_summary(b)}")
                continue
            s = bench_summary(txt, times.get(rel) if not unlisted or name not in unlisted else None)
            if s:
                what.append(f"{name}{tag}: {s}")
                continue
            maps = re.findall(r"MOTH vendor map (\w+) (\d+)x(\d+)\s*$", txt, re.M)
            if maps:
                low = min(maps, key=lambda x: int(x[1]) * int(x[2]))
                what.append(f"{name}{tag}: spindle check, {len(maps)} 'MOTH vendor map' lines (smallest {low[0]} {low[1]}x{low[2]}); "
                            "FP-05 reads them only from a bound run that also lists the vendor textures in assets")
        lines.append(head + ("; holds " + " | ".join(what) if what else ""))
    return lines


DETERMINISTIC = [ch01, ch02a, ch04, ch06, ch07, ch08, ch10, ch11, ch12, ch14, ch15,
                 en01, en02, en03, en05, en16, en06, en07, en08, en09, en10,
                 sy01, sy02, sy03, sy06, sy07, sy08, sy09,
                 au01, au03, au04, au08,
                 fp02, fp04, fp05, fp06, fp07, fp08, fp10, fp21, fp14, fp15]
IDS = {f: f.__name__[:2].upper() + "-" + f.__name__[2:] for f in DETERMINISTIC}

# Obligations outside the deterministic set. Listed, never checked here. Their
# recorded verdicts come from the separate verification pass; the gate caps what
# it reports at TESTED_ONLY and does not re-derive any of them.
NOT_CHECKED = {
    "CH-02": "UNKNOWN", "CH-03": "TESTED_ONLY", "CH-05": "UNKNOWN", "CH-09": "UNKNOWN", "CH-13": "DISPROVED", "CH-16": "UNKNOWN",
    "EN-04": "DISPROVED", "EN-11": "DISPROVED", "EN-12": "UNKNOWN", "EN-13": "UNKNOWN", "EN-14": "UNKNOWN", "EN-15": "TESTED_ONLY",
    "EN-17": "UNKNOWN", "EN-18": "DISPROVED", "SY-04": "UNKNOWN", "SY-05": "UNKNOWN", "SY-10": "UNKNOWN",
    "AU-02": "UNKNOWN", "AU-05": "UNKNOWN", "AU-06": "DISPROVED", "AU-07": "UNKNOWN",
    "FP-01": "DISPROVED", "FP-03": "TESTED_ONLY", "FP-09": "UNKNOWN", "FP-11": "DISPROVED", "FP-12": "DISPROVED", "FP-13": "UNKNOWN",
    "FP-16": "UNKNOWN", "FP-17": "TESTED_ONLY", "FP-18": "UNKNOWN", "FP-19": "UNKNOWN", "FP-20": "UNKNOWN",
}


def run_checks(root, checks=None):
    r = Repo(root)
    out = []
    for f in checks or DETERMINISTIC:
        oid = IDS.get(f, f.__name__)
        try:
            res = f(r)
        except Missing as e:
            res = Result(oid, "", UNKNOWN, "evidence missing", "-", [str(e)], f"missing evidence file {e}", missing=[str(e)])
        except (Unparsed, KeyError, IndexError, ValueError, TypeError, AttributeError) as e:
            res = Result(oid, "", UNKNOWN, "evidence unparseable", "-", [], f"{type(e).__name__}: {e}", missing=[f"parse: {e}"])
        out.append(res)
    return out


def listed():
    rows = []
    for oid, rec in NOT_CHECKED.items():
        shown = TESTED_ONLY if rec == TESTED_ONLY else UNKNOWN
        rows.append(Result(oid, "", shown, f"not re-checked by this gate (recorded elsewhere: {rec})", "-", [],
                           mandatory=False, kind="empirical/human_judgment or outside the deterministic set"))
    rows.append(Result("AAA-REF", "quality", UNKNOWN, "comparison with the Kevin Ngo reference video (scale, texture, layered architecture, atmosphere)",
                       "human judgement; at most TESTED_ONLY, never PROVED", [], mandatory=False, kind="human_judgment"))
    return rows


def failing(results, strict=False):
    bad = {DISPROVED, UNKNOWN} | ({TESTED_ONLY} if strict else set())
    return [x for x in results if x.mandatory and x.kind == "deterministic" and x.verdict in bad]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", help="write results to this file")
    ap.add_argument("--root", default=".", help="repository root (default: current directory)")
    ap.add_argument("--strict", action="store_true", help="also fail on TESTED_ONLY")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if not (root / SRC).is_dir():
        print(f"aaa_gate: {root.resolve()} has no {SRC}; run from the repository root", file=sys.stderr)
        return 2
    head = Repo(root).git("rev-parse", "--short", "HEAD")
    print(f"AAA gate, Old Chimes deterministic obligations, commit {head[1].strip() if head and head[0] == 0 else 'unknown'}")
    res = run_checks(root)
    for x in res:
        print(f"{x.id:7} {x.verdict:11} measured: {x.measured} | threshold: {x.threshold} | source: {', '.join(x.sources)}"
              + (f" | note: {x.notes}" if x.notes else "") + (f" | missing: {', '.join(x.missing)}" if x.missing else ""))
    try:
        folders = run_folder_report(Repo(root))
    except (Missing, Unparsed, KeyError, IndexError, ValueError, TypeError, AttributeError) as e:
        folders = [f"run folders unreadable: {type(e).__name__}: {e}"]
    print("-- run folders (what each holds; only a bound folder is evidence) --")
    for line in folders:
        print(line)
    print("-- not checked by this gate (listed only) --")
    other = listed()
    for x in other:
        print(f"{x.id:7} {x.verdict:11} {x.measured} [{x.kind}]")
    counts = {v: sum(x.verdict == v for x in res) for v in (PROVED, DISPROVED, TESTED_ONLY, UNKNOWN)}
    bad = failing(res, a.strict)
    print(f"summary: {counts}; failing mandatory deterministic obligations {len(bad)}: {', '.join(x.id for x in bad)}")
    print("AAA: NOT DECLARED. This gate never declares AAA; the standing rule requires the owner's agreement.")
    if a.json:
        Path(a.json).write_text(json.dumps({"commit": head[1].strip() if head and head[0] == 0 else None,
                                            "deterministic": [dataclasses.asdict(x) for x in res],
                                            "listed": [dataclasses.asdict(x) for x in other],
                                            "summary": counts, "failing": [x.id for x in bad], "runFolders": folders,
                                            "aaa_declared": False}, indent=2), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
