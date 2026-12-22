"""Draft a story record for review. Writes Saved/StoryDrafts/<task>-<stamp>.json only.

    python -B Tools/storygen/draft.py case                      # authored: explains, drafts nothing
    python -B Tools/storygen/draft.py case --provider local     # needs Tools/StoryLocal.ps1 running
    python -B Tools/storygen/draft.py voice --n 3 --provider local --takes 3

Accepted drafts are pasted into Tools/upper_story.py or Tools/water_story.py by hand, so the
existing build scripts and tests stay the single path into Content/Story.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lore
import providers
import tasks

OUT = lore.ROOT / "Saved" / "StoryDrafts"


def run(task, provider, takes=1, n=3, seed=None):
    prompt, check = tasks.TASKS[task]
    prompt = prompt.format(n=n) if task == "voice" else prompt
    system = lore.system_prompt()
    results = []
    for k in range(takes):
        t0 = time.time()
        raw, model, usage = provider.chat(system, prompt, seed=None if seed is None else seed + k)
        block = tasks.json_block(raw)
        try:
            data = json.loads(block) if block else None
        except json.JSONDecodeError:
            data = None
        problems = ["no JSON object"] if data is None else check(data)
        results.append(dict(take=k, model=model, seconds=round(time.time() - t0, 1), usage=usage,
                            ok=not problems, problems=problems, draft=data, raw=None if data else raw))
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task", choices=sorted(tasks.TASKS))
    ap.add_argument("--provider", help="authored (default) or local; or set TORRID_STORY_PROVIDER")
    ap.add_argument("--takes", type=int, default=1, help="independent drafts to compare")
    ap.add_argument("--n", type=int, default=3, help="exchanges for the voice task")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    try:
        provider = providers.choose(a.provider)
        results = run(a.task, provider, a.takes, a.n, a.seed)
    except providers.AuthoredOnly as e:
        print(e)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{a.task}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(dict(task=a.task, provider=provider.name, results=results),
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    good = sum(r["ok"] for r in results)
    print(f"{good}/{len(results)} drafts pass the schema check -> {path}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
