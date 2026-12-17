# Gate changes

Every change to Tools/aaa_gate.py after the contract was frozen is listed here, with its reason. An adversarial reviewer tried to bypass each change. Every bypass it found is now a failing test.

## 2026-12-17: gaps-pass shapes (claude/old-chimes-gaps f236fe1)

- **AU-08.** The gate now recognises the gaps-pass guard when all four of these hold:
  - The flag is exactly `Score.IsValid() && Score->IsPlaying() && Strcmp(Locations[Next].Music, Locations[Area].Music) == 0`.
  - `if (flag) { ... return; }` sits at the top level of SetLocation, before the new StartLoop.
  - The block contains no StartLoop, no RetireLoop and no `Score =`.
  - None of it is commented out or inside `#if 0`.

  Five broken shapes now fail with a test each: the guard commented out, the guard under `#if 0`, a flag forced to false, a restart inside the guard, and an unreachable guard. On the gaps branch, AU-08 is PROVED. The reviewer separately confirmed that no same-song crossing reaches StartLoop or RetireLoop(Score).
- **AU-01.** The loop count rule "exactly 3 loops" is now "every loop in MountMarketAudio, at least the original 3", because the gaps pass added loops.

  The 2D detector is stricter. It strips comments, then matches `Cue(`, `PlaySound*(`, `SpawnSound*(` and `CreateSound2D(` anywhere in MarketAudio.inl. Before, it matched only `\bCue(`, which missed `PlayCue(`.
- **EN-10.** No credit for the lattice crown style. The frozen threshold needs a neighbour conflict pass. The lattice also gives two tall lots in one 45 m cell the same style, and it gives some different cells the same index about 405 m apart. That is inside the 420 m street view, so the claim in BoroughTowers.inl that repeats are "452 m apart" is wrong.

  The lower-floor admission is now a pattern rather than one exact phrase: lower floors or storeys near "repeat", "unchanged" or "same".
- **CH-11 and self-evidence.** Docs/AAA/ and Saved/AAA/ are excluded from every evidence glob. CH-11 now needs a .log or .txt that holds `MOTH market Morning`, `Midday` and `Evening`. Before this, the gate accepted any file that quoted "MOTH market", which let a copy of the contract satisfy CH-11.
