# The handoff protocol

Three agents work on Torrid: **Codex** on the production machine, **Claude Code** in a cloud
session with Remote Control onto that machine, and **Gemini**. Each runs out of usage at a
different time. This file is the baton, so whichever one has usage left can pick the work up
where the last one dropped it without asking a person what was going on.

The state lives in `handoff.json` beside this file, on `main`. The Project Room dashboard is a
view of that file; the file is the record.

## The five rules

1. **Read before you touch.** Open `Docs/ProjectRoom/handoff.json` on `main`. It names who holds
   what, the branch, the base commit, the next step and the remaining work.

2. **Claim in writing.** Set the item's `owner` to your agent name (`codex`, `claude-code` or
   `gemini`) and `claimed` to the current UTC time, commit that one file to `main` with the
   message `handoff: claim <item id>`, and push it before you do any other work. A claim is the
   only thing that may be committed straight to `main`.

3. **Work on a branch** named `<agent>/<item id>`. Push it even when it is unfinished, and record
   the branch and the head commit in the file. Never push anything but a claim to `main`.

4. **Hand off when usage runs low.** Push what you have, set `state` to `handoff`, fill `next`
   with the exact next step and `resume` with a prompt a fresh agent could follow with no other
   context, update `heartbeat`, then clear `owner`.

5. **Never take an item another agent holds** unless its `heartbeat` is more than six hours old.
   If you do take one over, say so in the commit message.

## Fields

| Field | Meaning |
| --- | --- |
| `id` | Stable slug. Branch names and commit messages use it. |
| `owner` | `codex`, `claude-code`, `gemini`, or `null` when unclaimed. |
| `state` | `unclaimed`, `working`, `handoff`, `blocked`, `done`. |
| `branch` / `base` / `head` | Where the work is and what it was cut from. |
| `claimed` / `heartbeat` | UTC times. Update `heartbeat` at every push. |
| `next` | The one step to do next, in a sentence. |
| `remaining` | The ordered list of what is left. |
| `resume` | A prompt a fresh agent can act on with no other context. |
| `needs` | What the item requires: `blender`, `unreal`, `production machine`, spend. |
| `done` | The condition that ends the item, written so it can be checked. |

## Rules that bind every agent

- Fish Audio for voices, ElevenLabs for effects, fal for images and textures, Blender for
  geometry. Never cross them.
- No new spending without dyl's explicit approval. Quote first, log it, and never resubmit a
  charged job as a retry.
- Never push to `main` except a claim. Fixes go forward on a branch.
- Content and Art are gitignored. Binaries ship through GitHub Releases with SHA-256 sums.
- Every pass ends by reporting what is still short of the bar and what was not verified.

## What each agent can reach

| | Codex | Claude Code | Gemini |
| --- | --- | --- | --- |
| The repository | yes | yes | yes |
| Blender, Unreal, packaging | on the machine | through Remote Control | only when run on the machine |
| Content and Art (gitignored) | local | through Remote Control | local |
| Paid generation | quote first | quote first | quote first |
| This board | reads and writes the JSON | reads and writes the JSON, republishes the page | reads and writes the JSON |
