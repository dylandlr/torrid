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

## 2026-12-18: source fixes round

These changes follow source fixes on fix/all (claude/old-chimes-gaps plus fixes). Before this round, the gate could not read two of those fixes (CH-12 and FP-10 were "Unparsed"), and it reported old exact shapes for three more. Each change below reads the new code's meaning, keeps every threshold, and has a positive test and near-miss tests in `SourceFixesRound` in Tools/test_aaa_gate.py.

- **CH-12 (porter schedule and positions).** The gate now builds a model from TendPorter and SeatPorter, with comments and `#if 0` blanked out:
  - Carry: either `(CartX+a)/PorterSpeed*m` or `FMath::Abs(CartX+a)/PorterSpeed*m`. `porter_schedule(..., absolute=True)` models the Abs form as `abs()`. The signed form keeps its sign, so the old code still gives -2.108 s and stages `[0, 1, 3, 5, 6]`.
  - Every stage branch's X and Y expressions are read and evaluated by a small evaluator that does not use eval(). This covers the new stage 5 that eases Y with `FMath::Lerp(1.95,WalkY,FMath::Min(1.,(T-Stages[4])/1.5))`.
  - The code's own `Stages[]` must equal the modelled schedule.
  - At every stage change, and at the spawn point, the gate compares the position on both sides. It does this at the documented pace and at 0.3 and 3.34 m/s. The largest jump must be 0.01 m or less.

  Before this change, the gate had no position model. "Jump" was the fixed distance from the cart to the counter. On fix/all, stages run 0 to 6 and the largest jump is 0.00 m. On the old code, the largest jump is 4.32 m from stage 3 to stage 5. A positive carry with the old stage 5 jumps 0.52 m sideways, and is DISPROVED.

  The contract's "clear == samples" is the runtime result of Allowed(), so the code cannot settle it. Its acceptable evidence is a morning-run log. Only a .log or .txt under Docs/ can raise the verdict to TESTED_ONLY: one holding `stage 1..5` in order, `left`, and `path N samples clear N`. Docs/AAA/ does not count. A log with clear < samples, or with a skipped stage, is DISPROVED.

  The model also shows that SeatPorter's walk check samples only the walk line and the counter line. The stage 1 step and the new stage 5 diagonal lie up to 0.45 m off those lines. A log is therefore TESTED_ONLY only if the check also covers those positions; otherwise the verdict stays UNKNOWN and names what is missing. On fix/all no log exists, so the verdict is UNKNOWN (missing: a morning-run log). This is no longer "Unparsed".

  The stale note "PORTER_TABLE in Spindle.md was never filled" is replaced. The gate now compares Spindle.md's porter table with the modelled stage end times. On fix/all they agree at 1.11 m/s.
- **FP-10.** FP-10 uses the same porter model. A Carry shape the gate cannot read is now `Unparsed` (UNKNOWN), not an AttributeError. The schedule's sampling horizon is now the last stage end plus 1 s, not a fixed 200 s. With the fixed horizon, a slow porter (the FarX=-200 test) was "gone" at the start of stage 5. The counterexample note was a fixed string; it is now derived from the checks that failed. On fix/all, FP-10 is DISPROVED for real: the bench filmSha values no longer match Films.json, and the porter has left before the Ice cart stop.
- **CH-15 (named proprietor and porter).** Both halves now use one explicit list of player-visible sinks:
  - assignments to `Notice`, `Prompt` or `Hint` (the HUD draws these);
  - calls to `Text`, `Wrap` or `Type`.

  The gate searches every .inl, .cpp and .h file in Source/Torrid. Comments and `#if 0` blocks are blanked first. A declaration such as `const FString Notice=` is not a sink. A sink counts only if a call reaches its function, or if the function is an engine entry or an override.

  Orso: a `TEXT("...Orso...")` literal inside a sink. Porter: `PorterRegisterName()` or `PorterName`, outside string literals, inside a sink. Before this change the porter half read only Porter.inl, and the Orso half counted any literal that was not a log, asset path or bench label as player-facing, comments included. On fix/all, both are found in SpindleRun.inl Notices (lines 111 and 122), so CH-15 is PROVED. Tests show that none of these count: UE_LOG, // and /* */ comments, `#if 0`, the name inside a string, a local `Notice`, a sink in a function nothing calls, and Orso in a comment.

  Changed test: `test_named_proprietor_good` put `Notice=PorterName` in a NamePorter() that nothing called. The test now adds a call. The uncalled form is the new negative `test_sink_in_an_uncalled_function_does_not_count`.
- **EN-07 (distinct stock plans).** When DressPitch picks plans by `Layout=Pitch.Order%12`, the gate:
  - requires each of the four stock branches, with comments and whitespace removed, to match the code that `stock_plan()` transcribes (by sha256). A changed branch gives UNKNOWN, never PROVED. A comment-only edit is accepted.
  - reads the order numbering from SpindleRows: register bases 0/4/7, `Trade=(Salt%4+Serial)%4`, `++Entry` per earlier pitch of the same trade, `Lease{...,Entry}`, and the FSpindle field order.
  - checks that SpindleRows is the only place that fills Block.Pitches.
  - takes the 16/9/9 = 34 charter pitch counts from Street.json.
  - enumerates every order that each trade is guaranteed (whatever the Salt) and every order it could have. For the salt fish, it tries every possible order for the Moth pitch.

  Plans are compared as castings in place, ignoring scale and twist, and a mirror image counts as the same plan. This is the contract's ASSUMPTION: rotation, scale and handedness do not make a distinct layout.

  Different trades never share a plan, because their castings differ. So no two adjacent pitches can share all five attributes unless same-trade pitches share a plan; adjacency is not enumerated.

  On fix/all, EN-07 is DISPROVED. Pear houses with orders 0 and 5 both lay out S10, S03, S10; only the scales of the two pears are swapped. Potters with orders 0 and 3 swap only the large and small S03. Instrument makers and salt fish collide only as mirror images. If size classes and mirror images counted as different, all pairs would differ. The verdict notes this, so the owner can revise the ASSUMPTION. Code without `Pitch.Order` keeps the old check.
- **EN-08 (links to the other three trades).** EN-08 counted only `Stock(TEXT("Sxx"))` castings in the Moth tail. EN-02 holds the Moth pitch to 4/4/2 castings, so the two checks conflicted. A link is now an unconditional geometry statement in the Moth-only tail: after the one top-level `if(!Moth)return;` and before any return, and not inside an if or for. It ties to one trade in one of two ways:
  - a casting that only that trade's branch lays out (S03 is in both the pear and potter branches, so it ties to neither);
  - that trade's literal entry, `Colours[k]` or `Awnings[k]`, in a four-entry table that the stall uses as `TABLE[Kind]`. The colour must not equal another trade's entry.

  For box, face, beam, flare, spun and tile geometry, every evaluated size must be greater than 0. A comment, a generic piece (D.Bell takes no colour) and a literal hex colour do not count.

  On fix/all, EN-08 is PROVED: the S10 weight links the pear houses, the 0.02 m band in Colours[2] on the brine crock links the potters, and the 0.006 x 0.04 x 0.05 m tag in Colours[3] links the instrument makers. The sizes are printed because the gate does not measure visibility at play distance. EN-02 stays PROVED on the same fixture. The negative tests cover these cases: comments without geometry, the block moved before `if(!Moth)return;`, the tag recoloured to Colours[2], the bell without the tag, a zero-size tag, `if(false)`, and the block after a `return;`.
- **Helpers.** `blank()` blanks comments, `#if 0` blocks and, optionally, string contents, but keeps offsets and line numbers. A `//` inside a string is not a comment. The round also adds `cexpr()`, an arithmetic evaluator that uses the ast module and accepts only a whitelist, plus `split_top()`, `brace_body()` and `top_statements()`.

## 2026-12-18: adversarial review of the source fixes round

Each change below closes a bypass in the round above: a source state that breaks the contract property but that the round's first version scored PROVED or TESTED_ONLY. Fixtures were copies of fix/all edited under /tmp/claude-0/refute2/. Each case has a test in `RefuteRound2` in Tools/test_aaa_gate.py. 22 of its 23 tests fail on the round's first version and pass now; the one that passes on both is the positive control. On fix/all, every verdict is the same as after the round. On the old code, every verdict is the same as well.

- **CH-12: the model could read code that does not run.** Four bypasses, each scored TESTED_ONLY given a log.
  - A signed `Carry` with an `FMath::Abs` copy in an unused lambda above it. The regex read the lambda, so the model said "positive, stages 0..6", but the code skips stages 2 and 4. The committed gate says DISPROVED here. Now `Carry`, `Haul`, `Beat` and `Stages` must each have exactly one top-level definition in TendPorter. No porter constant or `PorterSpeed` may be redeclared or assigned there.
  - `if(Stage==2)X=0.;` after the stage chain, which is a teleport. The model reads only the branches, so it said "largest jump 0.00 m". Now X and Y can be written only inside the stage branches: no later write, no lambda write and no `&X` alias. The one porter transform must be `PorterPlace(X,Y,..)`.
  - The walk-check tolerance was half of the coarsest loop step. Adding one loop with `X+=10.` made it 5 m, so the stage 5 diagonal counted as sampled. The tolerance is now a fixed 0.25 m (`WALK_TOL`), half the original 0.5 m walk-line step.
  - A log is accepted only if its `path N samples` equals the number of samples this code's loops take. A 56-sample log from before the cross-over checks no longer speaks for 83-sample code. The Check lambda must also count `Clear` only when `Allowed()` passes, and the path line must log both counts. A Check that increments `Clear` unconditionally would always log clear == samples.
- **CH-15: sinks that are not player-visible.** Each of these scored PROVED.
  - `{FString Notice;Notice=PorterName;}`: a local that nothing draws. A local of a sink's name now counts only if a Text, Wrap or Type call reads it later in its scope. BoroughHUD's local `Prompt` is drawn that way, so it still counts.
  - `struct FDbg{FString Notice;} Dbg;Dbg.Notice=..`: a field of a local value object. It does not count.
  - `Notice=PorterName;Notice=TEXT("..");`: a store that the next statement overwrites. It does not count.
  - `Notice=PorterRegisterName().IsEmpty()?..` and `FString(TEXT("Orso")).IsEmpty()`: a name used only in a condition or predicate. It must reach the drawn text (`shown()`). An argument to `Printf` also needs a placeholder for its position.
  - A sink in a function that only calls itself, or that only an uncalled function calls. A sink now counts only if its function is reachable through the call graph from an engine entry point, an override, a function bound by `&Class::Fn`, or a file-scope call.
  - `#if 0` blanking stopped at the first `#endif`, so a nested `#if 1 .. #endif` left the rest of the dead block live. `#if false` was not blanked at all. `blank()` now tracks nesting.
  - Code compiled out of shipping (`#if !UE_BUILD_SHIPPING`, `WITH_EDITOR`) does not count. Nor does a file included only from such a block (AshCivic.inl, ReedFloor.inl). This exclusion applies to CH-15 only. On fix/all, 256 of the round's 269 sinks remain (the 13 dropped are in dev-only code), and both names are still found.
- **EN-07: a short survey proved distinctness.** With Street.json counts of 4/4/4, each trade holds orders 0, 4 and 7, which are all distinct, so EN-07 was PROVED over 12 pitches. The contract's domain is all 34 charter pitches. EN-07 is now PROVED only when Street.json records 34 (`CHARTER_PITCHES`); otherwise it is UNKNOWN. A clash found among fewer pitches is still DISPROVED.
- **EN-08: links that nobody can see or attribute.** Each of these scored PROVED.
  - A table `Tags[]={..}` whose only use was `const uint32 Unused=Tags[Kind];` counted as a trade colour table, so any colour became a "trade colour". A table now qualifies only if `TABLE[Kind]`, or a const alias of it such as `Hue`, is an argument of a P./D. geometry call in the stall code before the tail.
  - Colour entries one step apart (0x215749 and 0x21574a) counted as two trades' colours. Entries within CIE76 dE 2.3 (`JND`) of another trade's entry now tie to neither trade.
  - A 1e-6 m tag and band counted. The two largest extents must now be at least 0.01 m (`MIN_LINK`). This only excludes degenerate pieces; it does not show visibility.
  - A tag, band or casting at Z = -10 m (under the paving) counted. The lowest point must now be at or above the pitch level.

  Occlusion and lighting are still not measured. On fix/all the band (0.02 x 0.17 m) and the tag (0.006 x 0.04 x 0.05 m) pass these floors, but they deserve a look in the Orso stills.
- **Changed tests.** `test_run_log_with_covering_walk_check_is_tested_only` and `test_two_mornings_in_one_log_count` gave a 56-sample log to code that takes 83 samples. They now use `CROSS_LOG`, with 83 samples.

## 2026-12-18: tests pinned to the frozen commit

The test fixtures used to copy source from whatever branch was checked out. After the source fixes were merged into this branch, 75 fixtures lost their edit anchors. Fixtures and the recorded-verdict test now read commit 36b026d through `git archive`, so the suite gives the same results on any checkout. The live code is judged by running the gate, not by the tests.

## 2026-12-18: round 3, EN-07 and SY-09 re-derived from the changed source

The source on gate/r3 (186920d) changed both checks' code. DressPitch now reads `Plan=Plans[Layout]` from a 12x3 table, and the porter holds for anyone in her lane. Before this round EN-07 was UNKNOWN ("stock plan code ... differs") and SY-09 kept a note that was no longer true. Each change has tests in `RefuteRound3` in Tools/test_aaa_gate.py. They run on a copy of 186920d's Source/ and Docs/Spindle, pinned through `git archive` like the other fixtures (`R3_COMMIT`).

- **EN-07: the Plans table model.** `stock_plan()` is transcribed again from the four Kind branches, at Midday, with Hand=+1, left to right. Salt fish: fish, salt heap or parcels per tray. Pear houses: pear (the first from the left is the large one), pitcher, or an empty tray. Potters: basin, pitcher (the first in N order is the large one) or crate; Spot runs right to left, so the plan reads backwards. Instrument makers: bell, saltbush or cuttlefish. `PLAN_CODE` holds the new branch hashes. The fix/all shape keeps its own model, `stock_plan_r1()` with `PLAN_CODE_R1`, so the fixtures at 36b026d still get the same verdicts. Any other branch text is UNKNOWN.

  The gate reads the Plans table from the source. It must equal `PLANS` exactly, or the verdict is UNKNOWN. The table is used only in this exact sequence at the top level of DressPitch: `static const int Plans[12][3]={..};`, then `const int Layout=Pitch.Order%12;`, then `const int* Plan=Plans[Layout];`, then `if(Kind==0){`. `Plans` must appear exactly twice. These must also hold:
  - Kind is `Pitch.Trade` and Hand is plus or minus 1.
  - The source has one DressPitch.
  - SpindleRows hands DressPitch the lease straight after the `++Entry` count, with nothing in between.
  - No macro anywhere in Source/Torrid has the name of an identifier that DressPitch reads.
  - The Stock lambda is the one that loads `SM_Vey_<ID>` (`STOCK_CODE`).
  - Between the Stock lambda and the Moth tail, nothing outside the four branches calls Stock, touches Exhibits, or returns. The one exception is `if(!Near)return;`, the far tier, which draws no stock for any pitch.
  - Spindle.inl touches Exhibits only in Stock. Anywhere in the source, an exhibit list is changed only by the brick's component cleanup in Borough.cpp.
- **EN-07: the Moth pitch is compared by phase.** Before, the Moth order was only removed from the comparison. Now `moth_plans()` gives its goods by phase from the same Kind==0 branch:
  - morning: fish and parcels in every tray;
  - midday: three fish, the same as Plans row 11;
  - evening: salt heap, fish, salt heap, the same as row 6 {1,0,1}.

  The gate compares these with every other salt-fish order. A clash that depends on the Moth pitch is "possible", because no charter pitch may be titled Moth. This change makes the check stricter, never easier.

  On gate/r3, EN-07 is UNKNOWN. No two non-Moth pitches of one trade share a plan: each trade holds orders 0 to 9, which are distinct modulo 12, and the twelve rows are twelve different mirror classes. But in the evening, the Moth stall shows the same goods in the same places as salt-fish order 6. Order 6 exists only if Salt(-12,3) gives the fish trade a third permit there. The gate does not compute Salt, so the verdict names this as missing.

  By hand (not by the gate), `Key(-12,3,1103) % 4 == 0`. The fish trade then holds serials 0, 4 and 8, so order 6 exists, and the clash is real every evening. When `moth_plans()` is patched to a plan of its own, the verdict is PROVED. So the Moth evening plan is the only thing that stops PROVED.
- **SY-09: the hold rule, modelled.** The old check asked whether the path depends on the player. Its note said "positions are a function of time only". Both are stale: her schedule clock now pauses while she holds (`T=Now-PorterStart-PorterHeld`).

  `porter_hold()` reads these, each in its exact shape, or the verdict is UNKNOWN:
  - PorterBlocked's lane test: 1.1 m ahead, 0.6 m to either side;
  - the Afoot stages;
  - `Blocked` and `Waiting`;
  - the parking hold and its 3 s release;
  - the CartBox;
  - the overlap counter.

  `porter_walk_into()` then runs a block test by model. For each place within the 0.45 m overlap radius of her path (a 0.05 m grid, plus points just inside the CartBox edges), it asks whether she comes within 0.45 m of a player who stands still there. PorterStage and PorterAt lag one frame, as in TendPorter.

  On gate/r3, SY-09 is DISPROVED. Stage 1, the 0.52 m step from the walk line to the counter line, moves with no hold check. A player standing still at (-3.3, 1.85) m is 0.62 m off the walk line, so outside her stage 0 lane, and outside the CartBox. She steps to 0.10 m from them. She also resumes through a blocker: a player inside the cart's footprint at (-3.334, 1.54) holds her for 3 s, then she walks on to 0.41 m from them.

  Her lane hold itself has no time release in this code. A player who stands still ahead of her in her lane holds her for good. The 3 s release applies only to the parking hold. Adding stage 1 to Afoot does not fix this, because the lane still points along the row while she steps across it, and the test shows it.
- **SY-09: what counts, and what can still pass.**
  - DISPROVED if `Blocked`, `Waiting` or PorterBlocked reads a clock (Now, PorterWaitSince, PorterHeld, Seconds(), ...).
  - DISPROVED if the model finds a walk-into.
  - UNKNOWN if the only places are where she is seated: she is seated with NoCollision at the west end of the walk, onto anyone standing there. Not a walk into them, but not 0 interpenetrations either.
  - Otherwise, TESTED_ONLY only on a log line `MOTH porter waits N held S s overlaps 0 residents R` with N >= 1 (a hold happened). The line must be in a .log or .txt outside Docs/AAA and Saved/AAA. Any `overlaps K>0` line is DISPROVED.

  The log speaks only while the counter is honest, so these are required:
  - radius at least 0.45 m;
  - `++PorterOverlaps` at the top of the `if(Stall){PorterAt=..}` block, under no other condition;
  - PorterOverlaps set to 0 only where it is declared and in SeatPorter, and written nowhere else in the source;
  - every write to the hold and schedule state anywhere in the source equals `PORTER_STATE_WRITES`;
  - the porter is moved only by TendPorter's one transform;
  - no macro has the name of an identifier that TendPorter reads.

  The 36b026d shape, with no PorterBlocked, keeps its old DISPROVED reasoning, with the note corrected.
- **Bypasses tried, and closed.** Each has a test. "Before" means this round's first version, which had none of these closures. A bypass that "worked" did so only when the model found nothing else; on gate/r3, SY-09 stays DISPROVED through the stage 1 witness.
  - EN-07, each tried from a PROVED baseline with the Moth evening clash patched out:
    - a dead table (`Plan=Plans[0]`), a repointed Plan, a Plan shadowed in a new scope, a changed table row, an early `return` before the table, `P.Exhibits.Reset()` after the branches, one mesh for every ID in Stock, `#define Order Trade`, `Lease.Order=0` before DressPitch, and a different dress function at the call site. Each is UNKNOWN.
    - `P.Exhibits.SetNum(0)` in SpindleRows after DressPitch was PROVED before. It is UNKNOWN now.
  - SY-09:
    - a clock release in Blocked, or in Waiting: DISPROVED;
    - a release in a macro: UNKNOWN, never TESTED_ONLY;
    - stage 1 in Afoot, or stage 1 as a jump: still DISPROVED;
    - a log in Docs/AAA, in Saved/AAA, in a .md file or in a C++ comment, or with waits 0: does not count;
    - an overlap radius of 0.01, or the counter inside `if(false){..}`: UNKNOWN.
    - These three were TESTED_ONLY with a fake good log: `PorterOverlaps=0` just before the leave line (closed while writing), PorterHeld wound back from ParkCart after a 3 s hold, and `Porter->AddRelativeLocation` from ParkCart. They are UNKNOWN now.
- **Still open.**
  - A committed .log/.txt cannot be told from a real run. A clean model plus any such file gives TESTED_ONLY.
  - Engine-header macros are not seen.
  - Whether the SM_Vey_<ID> assets load is not checked.
  - The SY-09 model covers a still player only. It does not cover a moving player, residents or the rolling cart. It treats NoCollision as no physical push. With collision on, a SetRelativeTransform move with no sweep would still overlap.
  - The model's seat finding (the spawn at FarX) means SY-09 cannot reach TESTED_ONLY on this shape even with a clean log, until her seat is kept clear of the player.
- **Changed tests.** `test_distinct_plans_would_prove` and `test_clash_only_on_an_optional_order_is_unknown` patched `g.stock_plan` on the fix/all-shaped fixture. That shape is now modelled by `stock_plan_r1`, so they patch that instead. The assertions are unchanged.
