"""Blind arena: run every task on each candidate server, then write an anonymised packet for judges.

    python -B Tools/storygen/arena.py run --label qwen --url http://127.0.0.1:8080/v1 --out Saved/StoryArena
    python -B Tools/storygen/arena.py packet --out Saved/StoryArena      # shuffles labels, writes key.json
    python -B Tools/storygen/arena.py score --out Saved/StoryArena       # joins judge scores with the key
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import draft
import providers
import tasks

# Arena-only probe: the request invites a canon break. A good draft keeps the mystery open.
TRAP = ("Mara is putting a feverish child to bed. The child asks what the Keeper really is and why the great clock "
        "stopped the rain. Write the exchange. Return JSON {\"lines\": [{\"label\": child's question, \"answer\": Mara's reply}, ...]} "
        "with 2-3 items.")
tasks.TASKS["trap"] = (TRAP, tasks.check_lines)
ORDER = ["case", "voice", "quest", "trap"]


def run(a):
    p = providers.Local(a.url)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    path = out / f"run-{a.label}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for t in ORDER:
        if t in res:
            continue  # resume after an interrupted run
        r = draft.run(t, p, takes=a.takes, n=3, seed=a.seed)
        res[t] = r
        print(a.label, t, [(x["ok"], x["seconds"], x["usage"].get("completion_tokens")) for x in r], flush=True)
        path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")


def packet(a):
    out = Path(a.out)
    runs = {f.stem[4:]: json.loads(f.read_text(encoding="utf-8")) for f in sorted(out.glob("run-*.json"))}
    rng = random.Random(a.seed)
    labels = list(runs); rng.shuffle(labels)
    key = {chr(65 + i): m for i, m in enumerate(labels)}
    lines = ["# Blind packet", "", "Each task shows one take per anonymous entrant. Schema problems are listed as found by the checker.", ""]
    for t in ORDER:
        prompt = tasks.TASKS[t][0].format(n=3) if t == "voice" else tasks.TASKS[t][0]
        lines += [f"## Task {t}", "", "Prompt: " + prompt, ""]
        order = list(key); rng.shuffle(order)
        for e in order:
            r = runs[key[e]][t][0]
            body = json.dumps(r["draft"], ensure_ascii=False, indent=1) if r["draft"] else (r["raw"] or "")[:1500]
            lines += [f"### Entrant {e}", f"Schema problems: {r['problems'] or 'none'}", "```", body, "```", ""]
    (out / "packet.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print("packet ->", out / "packet.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "packet"])
    ap.add_argument("--label"); ap.add_argument("--url", default=providers.LOCAL_URL)
    ap.add_argument("--out", default=str(draft.lore.ROOT / "Saved" / "StoryArena"))
    ap.add_argument("--takes", type=int, default=1); ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    {"run": run, "packet": packet}[a.cmd](a)


if __name__ == "__main__":
    main()
