# Chapter 1: Origin and the First Vertical Slice

## Core Idea
The project began as a single `/goal`: build a triple-A single-player RPG with Unreal Engine 5, Blender and fal. A two-hour, $50 session produced *TORRID — The Last Rain*, a complete narrative vertical slice that still defines the world and premise.

## The Brief (owner's words, condensed)
- Tools: Unreal Engine 5, Blender, fal.
- Target: "a single player RPG of triple A quality."
- Inspirations: Fallout, Dishonored, BioShock, Disco Elysium, Skyrim, Outer Wilds, Baldur's Gate 3, Cyberpunk, Deus Ex.
- Quality inspiration: a Kevin Ngo post on X (the same reference returns in ch04 and ch05).

## What Happened
1. The agent first built with local assets while fal waited for credentials. Story tests reached every epilogue from all three backgrounds. Unreal rejected the installed C++ compiler, so a compatible one was set up inside the project.
2. The owner pasted a fal key into chat, promising to rotate it. The agent then followed fal's get-started guide and obtained a separate project credential through browser approval, and told the owner the pasted key could be revoked. **Rotation was never confirmed anywhere in the conversation.**
3. Spending approvals escalated: $0.50 for 19 Kokoro voice lines, then $3.50 for TRELLIS.2 models and dialogue, then "we have a $50 budget. use all of it by the end of 2 hours for this session."
4. The session ended with a packaged, offline Windows build and exactly $50.00 spent.

## The Premise
Seventeen years ago the great clock of Vey caught a storm in the act of falling. The city is now auctioning its last rain. The hospital needs clean water, the public gardens need a harvest, and both bids are identical. The player was the last person to touch the water before time stopped and holds the deciding vote. Inside the suspended storm a ferry, the *Little Mercy*, still carries forty-three people.

## First Build Contents
| System | Delivered |
|---|---|
| Backgrounds | City Clerk, Canal Rigger, Ward Medic |
| Locations | The Exchange (observatory, orrery), The Dry Quay, The Undercroft, The Little Mercy |
| Narrative | 166 story nodes, 399 choices, 7 endings, 12 epilogue variants |
| Mechanics | Investigation, stealth, copper economy, machinery puzzles, alternative routes, photography, journal, 3 save slots |
| Characters | Eight fal-generated 3D figures and sculptures; speaking cast Iona, Mara, Sef, the Keeper |
| Voice | 42 lines (Kokoro, later replaced) |
| Cinematics | 15 Veo 3.1 films, 72-second trailer |
| Audio | 75 stereo assets, seven-chapter soundtrack |
| Environment | ~2.06M triangles |

No combat existed yet. Conversations were illustrated, motion was procedural.

## The First $50
| fal model | Requests | Cost |
|---|---|---|
| Veo 3.1 cinematics | 15 | $46.40 |
| TRELLIS.2 textured 3D | 8 | $2.80 |
| Kokoro dialogue | 40 | $0.80 |
| Total | 63 | $50.00 |

Almost the whole budget went to pre-rendered film. The agent itself noted the cinematics looked better than real-time gameplay, a gap that drove later direction (ch04: "really think about what you spend money on").

## Verification Habit Established
32 automated gameplay and rendering scenarios plus four resolution checks, a clean launch from the extracted ZIP, and an explicit list of what was unverified (physical controller, long manual play). This reporting shape recurs in every later pass.

## Decisions and Patterns Set Here
- **Budget is a hard cap with a ledger.** Ask, quote, record each paid request.
- **Stop at the time limit and ask.** At two hours the agent stopped and offered extensions at $0 fal cost.
- **Honest assessment section.** The first report already says a finished commercial AAA RPG is a far larger production.
- **Credentials stay out of the package.** The game runs offline.

## Anti-patterns Visible in Hindsight
- **Spending on film instead of game assets**: $46.40 of $50 bought cinematics that never matched gameplay.
- **Pasting secrets into chat**: created a standing rotation reminder that was never closed.

## Key Takeaways
1. The premise, the four original locations and the principal cast (Iona, Mara, Sef, the Keeper) come from this session.
2. The original main game is still shipped as `Torrid.exe` and later work kept it intact.
3. Gaps named at the end — skeletal animation, facial performance, populated streets, deeper systems — set the agenda for everything after.

## Connects To
- **ch02**: the owner's first critique of this build (UI, voices, rain).
- **ch03**: world and lore expansion built on this premise.
- **cheatsheet**: budget ledger.
