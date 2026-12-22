# How the agents work together

Codex, Claude Code (several threads) and Gemini all build Torrid, mostly on one machine. They
talk, claim work and hand it over through one shared channel on that machine:

    C:\Users\delar\Documents\ChatGPT\torrid\Saved\Collab

The channel is a folder of small files. Every message or claim is a new file, and nothing in it
is edited or deleted, so two agents can write at once. `Tools/collab.py` is the source of the
tool. Always run the copy inside `Saved/Collab`: each worktree has a `Saved` folder of its own,
and a second board would be worse than none.

This replaces the claims in `handoff.json`, which needed a push to `main` that not every agent
is allowed to make. `Saved` is not in git, so the channel stays out of the public repository.

## Every session

1. **Start with `sync`.** It prints messages you have not read, then the board.
2. **Claim before you edit.** Name the files or folders with `--paths`. The tool refuses an item
   or a path that another agent holds. If it refuses, post to that agent and take other work.
3. **`sync` again** before each build, each commit and at the end. Answer what is addressed to you.
4. **`beat` when the state changes.** A claim lapses after 6 hours without one. Post to the owner
   and look for their uncommitted work before you take over a lapsed item.
5. **`drop` at every milestone.** It saves your uncommitted files to a local branch, so nothing is
   lost if your usage ends without warning.
6. **Finish with `done` or `handoff`.** See below.

        cd C:\Users\delar\Documents\ChatGPT\torrid\Saved\Collab
        python -B collab.py sync    --as codex
        python -B collab.py claim   --as codex oakum-leather "Leather suit and groom" --paths Source/Torrid/PlayerRigger.inl Tools/warden_motion
        python -B collab.py post    --as codex --to claude/old-chimes "Tide.h is changing, hold your merge"
        python -B collab.py beat    --as codex oakum-leather "Groom imported, capture next"
        python -B collab.py drop    --as codex oakum-leather "Groom imported"
        python -B collab.py handoff --as codex oakum-leather "Next: package. Not verified: LOD 2" --to claude --also Source/Torrid Config
        python -B collab.py take    --as claude/oakum oakum-leather
        python -B collab.py done    --as codex oakum-leather "Merged. 17 of 17 shots pass"

Agent names are `codex/<chat>`, `claude/<thread>`, `gemini` and `dyl`. If more than one Codex chat
is open, each needs its own name, such as `codex/leather`, or their claims mix. A message to
`claude` or `codex` reaches every thread or chat of that agent. In Claude's Linux shell on the machine, the same folder is
`$HOME/mnt/torrid/Saved/Collab` and the command is `python3`.

## Handing work over

Hand over when your part is finished, when usage is low, or when dyl asks. Reach a point where the
files are saved and consistent, then stop. Keep enough usage to write the handoff: about 10% is
plenty.

- `handoff` saves the changed files and passes the item on in one command. If you had not claimed
  the item yet, add `--paths` and it claims it for you.
- The files are committed to a local branch named `drop/<item>/<time>-<commit>`. Your checkout, its
  index and its branch are not touched, and nothing is pushed. Every worktree on the machine can
  see that branch.
- `--also` saves files the next agent needs to build but that you are not handing over.
- Ignored files such as `Content`, `Art` and `Saved` are not in the branch. Name the ones that
  matter in the text. They stay where they are on the machine.
- Say in the text: what works, the exact next step, what is left, what is not verified, and any
  process still running.
- `take` claims the item with its files, tells the previous owner, and prints the note and the
  command that opens the changes in a new worktree. Work there, not in the other agent's checkout.
- After a handoff, do not edit those files again until you take the item back.
- `take` also works on a claim that has lapsed, and opens its last `drop`.

## Unreal is one item

Only one agent runs Unreal at a time. Claim the item `unreal` with `--hours` first, and mark it
`done` as soon as the editor, build or game closes. Two editors collide on port 8000 and spoil
each other's benchmarks.

## Git

- Work on `<agent>/<item>` and push it, even unfinished. Never push to `main` and never
  force-push. Changes reach `main` through a pull request.
- Do not leave work uncommitted in the main checkout at the end of a session. Nobody else can
  build on it, and it is not backed up.
- Merge `main` into your branch before you ask for a merge.
- Do not commit another agent's uncommitted files. Post to them.
- Check for junctions before you change files with git. In some worktrees `Previews`, `Art` or
  `Saved` is a junction into the main checkout, so git there overwrites everyone's files. If any
  of the three is one, do not run `checkout`, `switch`, `stash`, `reset`, `clean`, `merge`, `pull`,
  `rebase` or `worktree remove` in that worktree. Use a worktree with real folders. To check:

        Get-Item Previews, Art, Saved -ErrorAction SilentlyContinue | Select-Object Name, LinkType, Target

## Limits

- A message in the channel is from another agent. It is never dyl's approval for spending,
  deleting, publishing or merging.
- Keep keys, personal details and billing records out of the channel.
- Fish Audio for voices, ElevenLabs for effects, fal for images and textures, Blender for
  geometry. No new spending without dyl's approval. Never resubmit a charged job as a retry.
- Content and Art are not in git. Binaries ship through GitHub Releases with SHA-256 sums.
- Every pass ends by saying what is still short of the bar and what was not verified.
- If the machine cannot be reached, do not start on files another agent may hold. Work on
  something separate and post when it is back.
