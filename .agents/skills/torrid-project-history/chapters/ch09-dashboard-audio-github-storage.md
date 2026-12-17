# Chapter 9: Production Infrastructure — Dashboard, ElevenLabs, GitHub, Storage

## Core Idea
Late in the session the project gained its operating machinery: a live production dashboard, a full sound-effect replacement through ElevenLabs, a GitHub backup routine and rules for managing a chronically full disk.

## Live Production Dashboard ("live production room")
A local page plus a watcher process, refreshing every two seconds. It shows real exported frames and job activity, not a desktop stream.

It provides: live Blender renders and Unreal captures; frame progress, export history and verification results; draggable before/after comparisons; **art direction critiques explaining why a change was kept or rejected**; audio previews; history that survives restarts; later, Unreal packaging progress, in-dashboard playback of review films, recovery from Windows file locks and a mobile layout. Counts grew from 184 renders / 57 exports to 688 / 92.

The agent described using "hill-climbing and loop-engineering workflows" with the swarm: several candidate treatments, judged in Blender and Unreal, one selected, rejects retained.

Companion pages built over time: interactive 4K character comparison, sound review (original vs replacement vs Unreal mixer recording), street and interior comparisons, market atlas.

## ElevenLabs Sound Replacement
Owner connected ElevenLabs; the agent wrote the provider table into the permanent production instructions (see SKILL.md rule 3).

| Milestone | Replaced of 106 | Cumulative credits |
|---|---|---|
| First pass (switch, three bell effects) | 4 | 230 |
| Footsteps, cicada swarm, rain, opening | 33 | — |
| Automata (condenser, mole, porter) | 36 | 2,427 |
| Market, harbour, workshop | 50 | 3,567 |
| Merchants, mechanisms, alarm, lift, sluice | 88 | 4,539 |
| Regional pulses, resonance, moth call | **106** | **4,654** |

Final inventory: 157 original ElevenLabs recordings, 27 locally layered effects, 106 originals backed up. **233 speech recordings and 7 music tracks were protected and verified byte-for-byte throughout**; the packaged game was later checked at 346/346 files.

Practices worth keeping:
- Verify by recording Unreal's mixer output and correlating with the source (above 0.997, start within 39 ms).
- Listen and revise: city alarm changed from a modern siren to two pitched pressure calls; lift given pawls, cable and latch; sluice a heavier settling impact; sewing less impact, more leather and thread; porter given weight; quay footsteps de-repeated.
- Timing constraints survive replacement: the bell puzzle's answering signal stays at exactly 2.434 s.
- Layer variations locally instead of paying for more takes. The owner was asked whether to drop from four takes per effect to one; the reply is not shown in the transcript.
- The free generation queue went busy repeatedly; no upgrade was purchased; generation history is kept to avoid duplicate charges.

## GitHub Backup
Owner: "Save all our work from now on to github https://github.com/dylandlr/torrid". The repo is public. Asked how to handle ~19.4 GiB of art and content, the owner chose: publish runtime assets and the hand reference **if they fit the free allowance**.

Arrangement the agent built:
- Source, tools, tests, docs and review pages in git.
- Large binaries in **GitHub Releases** (per-file limit 2 GiB), keeping paid Git LFS disabled.
- A restore tool that verifies checksums and protects locally edited files; tested against the public download.
- Kept local only: credentials, personal saves, service billing records, historical working art, caches, packaged Windows builds.
- Standing instruction: commit and push after verification. It is a workflow step, not a background sync.

| Build / release | Commit |
|---|---|
| Mercer | first publication (5.91 GiB release, 1,263 runtime files) |
| Rill | `26a0861` |
| Inlay | `6de514f` |
| Lamplit Row (release "Oriel") | `2f0727f` |
| Relay | `d0977ee` |
| Nacre | `924a871` |
| Glint (release "Tessera") | `c43025d` |
| Gesso | `e801895` |
| Carillon | `3510e0d` |
| Westgate | `f3453c3` |

Runtime and reference file count verified by the restore manifest grew from 1,263 to 1,320.

## Storage Management
C: ran out repeatedly: 0.5 GB during the Six Islands build, 786 MB before Ash Stairs, then 149 GB after the owner freed space, then back down to roughly 2–6 GiB during the character and environment builds (briefly 23 GiB after a cleanup).

What was done, always with approval for anything beyond caches:
- Cleared old automated test PNG sequences under `Saved`.
- Retired named intermediate packages only after checking for `.sav` files and linked folders.
- On "remove any stale assets or downloads we no longer need. Do not remove anything we will need": removed 9.49 GiB (preview compiler cache, duplicate extracted audio, verified SDK installers, bytecode, temporary transfer archives). Unmatched downloads and unique historical assets were left alone.
- New packages share unchanged cooked archives with earlier ones through NTFS hard links (≈3.5 GiB saved for Mercer).
- When space is too tight to package, the current project runs through the installed editor via the **Walk Vey** launcher with a separate player profile.

## Approval Gates Seen
The project sandbox required approval to delete earlier work, and an automatic approval review twice blocked actions: uploading an unpublished portrait to fal, and rewriting shared pipeline tools.

## Key Takeaways
1. Keep the dashboard watcher and the matched-camera critique loop running for any visual work.
2. Speech and music are protected assets; verify them unchanged after audio work.
3. Push verified work; binaries to Releases; nothing secret or personal to the public repo.
4. Ask before deleting; check for saves first; prefer hard links and editor launchers when space is short.

## Connects To
- **ch08**: storage approvals during character builds.
- **ch10 / ch11**: builds published under this routine.
- **cheatsheet**: budget ledger.
