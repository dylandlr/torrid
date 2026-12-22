# Story drafting with a local model

Torrid's story reaches the game one way: the authoring scripts (`Tools/upper_story.py`,
`Tools/water_story.py`, the Vey scripts) write `Content/Story/*.json`, and the game loads those.
That path is unchanged. This folder adds a drafting step in front of it.

| Provider | What it does | Cost |
| --- | --- | --- |
| `authored` (default) | Drafts nothing. Write records by hand or with the coding agent, as before. | none |
| `local` | Asks a model served on `127.0.0.1` for a draft, checks it against the record schema and saves it to `Saved/StoryDrafts`. | free, offline |

Nothing selects `local` unless you pass `--provider local` or set `TORRID_STORY_PROVIDER=local`.
The local provider refuses any address that is not this machine, so a typo cannot send the lore
pack to a paid API.

## Run it on the PC

```powershell
winget install llama.cpp                 # once; provides llama-server
Tools\StoryLocal.ps1                     # downloads and verifies the default model, serves it
python -B Tools/storygen/draft.py case --provider local --takes 3
```

`StoryLocal.ps1` keeps models in `%LOCALAPPDATA%\Torrid\Models`, checks each file's SHA-256 against
the Hub, and offloads every layer to the RTX 5070. With the Unreal editor open, add `-Fit` so
llama.cpp keeps only what fits in free VRAM and puts the rest on the CPU.

## Tasks

- `case`: a resident enquiry in the exact tuple shape of `upper_story.cases`.
- `voice`: new exchanges for an established speaker (Dita), conditioned on her shipped lines.
- `quest`: a Second Throat side quest with journal steps and quay barks.

Every draft is conditioned on `lore.py`: the house style, canon the model must not contradict, the
mysteries that stay open, and real lines from the shipped scripts. Accepted drafts are pasted into
the authoring scripts by hand, so `Tools/test_story.py` and the existing builders stay the gate.

## Arena

`arena.py` reruns the tasks plus a canon trap against each candidate server and writes an
anonymised packet for blind judging. Results and the rubric are in `ARENA.md`.

Tests: `python -B Tools/test_storygen.py` (offline, uses a fake server).
