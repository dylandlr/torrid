# Torrid: rules for agents (kept short on purpose: every session loads this file)

Token budget and the reasons behind these rules: Docs/Agents/TokenBudget.md.

- Never read or grep the generated pages listed in `.ignore` (single lines up to 62 MB).
- Project history: use `.agents/skills/torrid-project-history/` (SKILL.md, then one chapter).
  Never page through the 16 MB `chatgpt-conversation-history-torrid-summary.txt`; grep it for one term if the skill lacks it.
- Logs: run `python3 Tools/agent/logtail.py <log>` and open the log only at the lines it prints.
- Read files with a line range or `head`/`tail`; list before you read; don't re-read a file you already have.
- Loops (hill climb, arena, judge, fix rounds): set the budget before round 1 (see TokenBudget.md) and stop on it.
- When your context passes ~150k tokens or a phase ends, write a handoff (what's done, what's next, branch, commit) and ask for a fresh thread instead of carrying on.
- Project Room sweep: `python3 Tools/ProjectRoom/sweep_github.py --state /mnt/project-files/project-room/sweep-digest.txt` gives every repo fact in one call.
