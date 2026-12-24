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

## 2026-12-18: round 4, EN-07 reads the Moth tail, SY-09 models the swept step and the cart

The source changed both checks' code again. 42441d7 gives the Moth stall split salt cod in the centre tray, drawn in the Moth-only tail of DressPitch. 4332688 holds the porter on a swept check of her next step and seats her only when her seat is clear. Before this round, on a68737b, EN-07 was UNKNOWN: the gate's fixed `moth_plans()` did not see the cod, so it still found the evening clash with salt-fish order 6. SY-09 was UNKNOWN because the gate could not parse the new `PorterBlocked`. Each change has tests in `RefuteRound4` in Tools/test_aaa_gate.py. They run on a copy of a68737b's Source/ and Docs/Spindle, pinned through `git archive` like the other fixtures (`R4_COMMIT`).

- **EN-07: the Moth tail is read, not assumed.** `moth_plans()` still gives the Kind==0 branch's goods by phase, which `PLAN_CODE` pins. The new `moth_tail()` reads the goods the tail adds to the trays, and `en07` joins them to the plans by slot.
  - The tail, from the top-level `if(!Moth)return;` to the end of DressPitch, must have a fingerprint in `MOTH_TAIL_CODE`. Each fingerprint records the goods the parser must find there. The 36b026d and 186920d tails record none, and the a68737b tail records the salt cod. Any other tail, or a parse that disagrees with the record, is UNKNOWN. So any edit to the tail leaves EN-07 UNKNOWN until it is re-derived.
  - The parser accepts one loop shape as goods: `for(int K=0;K<N-Phase;++K){const double ..;P.Box(..);P.Quad(..);}`. It evaluates every piece for every K in each phase. Phases come from `enum EMarketPhase`: Morning 0, Midday 1, Evening 2. The item counts in a phase only if all of these hold:
    - N-Phase >= 1, so the loop draws it in that phase;
    - every piece's two largest extents are at least 0.01 m (`MIN_LINK`), and a Quad's normal is not zero, which FPen::Quad needs to draw it;
    - every piece's lowest point is at or above the tray top, read from `Tray` (Tall+0.061);
    - every corner lies within the centre tray's radius, read from the fish branch (0.388 m at X=0);
    - the loop is a top-level statement of the tail, with nothing before it that returns, jumps or calls `Basis(`.
  - DressPitch must also have no `if(!Near)return;` and no basis change between the stock branches and the tail. So the cod is drawn at LOD 2 whenever the stock is: they share the one Near gate.
  - On a68737b the cod counts in every phase: 3, 2 and 1 pieces. The Moth plans are then:
    - morning: parcels-and-fish, fish with parcels and salt cod, parcels-and-fish;
    - midday: fish, fish with salt cod, fish;
    - evening: salt heap, fish with salt cod, salt heap.

    None of them equals any salt-fish plan, mirror or not, for any order 0 to 11. That covers every order a Salt could give (0 to 9), order 6 included. **EN-07 is PROVED.** The note says that the cod is procedural geometry, not a Stock() casting. It counts as an item under the contract's "different item set or arrangement".
  - Each requirement has a test that breaks only that requirement. In each, the cod is not counted, and the evening clash with order 6 comes back (UNKNOWN). The breaks are: a phase with no cod, a degenerate piece, a piece below the tray, a piece outside the centre tray, the loop under an `if`, an early return before it, and a basis change before it. A tail edit whose fingerprint is unknown is UNKNOWN. So is a parse that disagrees with the record, and a far-tier return moved between the stock and the tail. The 36b026d and 186920d tails read no tray goods, so their verdicts are unchanged.
- **SY-09: the a68737b hold rule, modelled.** The round 3 model is kept as `porter_hold_r3()` and `porter_walk_into_r3()`, for the 186920d shape only. `sy09` picks the model from PorterBlocked's signature. The new `porter_hold()` reads each of these in its exact shape, or the verdict is UNKNOWN:
  - PorterBlocked: the step swept 0.45 m further ahead; a hold when a point of the sweep would come within 0.55 m and nearer than she already is; the 1e-6 no-step cut.
  - PorterSeatFree: 0.6 m.
  - SeatPorter's order: draw the cart, check the seat, seat her at the point it checked.
  - ParkCart: it parks unless the player is in CartBox.
  - TendPorter: the next place from the schedule, then the hold test on it, then the move, with `PorterAt=Next`, then the cart pulled at X-1.25, turned 90 degrees.
  - The parking hold and its 3 s release.
  - CartBox, padded 0.22 m.
  - The overlap counter.
  - The cart's footprint, from DrawCart's pieces: `cart_parts()` gives the exact bounds of each P.Box, P.Beam and D.Spun. Any other statement is UNKNOWN.

  These must also hold:
  - Every write to the hold, seat, schedule and parking state anywhere in the source equals `PORTER_STATE_WRITES_R4`.
  - The cart is put only by the three moves in `CART_MOVES`, with no alias of its pointer.
  - No clock is read in Blocked, Waiting, PorterBlocked or PorterSeatFree. A clock read there is DISPROVED.
  - No macro has the name of an identifier that TendPorter, PorterBlocked, PorterSeatFree, SeatPorter, ParkCart or DrawCart reads.

  `porter_walk_into()` runs the still-player model frame by frame (20 frames/s), as TendPorter does it, including the one-frame lag of PorterStage and PorterAt. It tries every place within 0.45 m of her path. It also tries every place within the 0.22 m padding of anywhere the cart is drawn, pulled or parked, and points just inside the CartBox edges.
  - She is seated only once no one is within 0.6 m of her seat.
  - A swept-step hold on a still player is for good, because her clock pauses and the same step is tried again.
  - The parking hold gives up only the parking.
  - The cart is drawn at FarX-1.25 before she is seated. It is pulled behind her on stage 0, swept between frames, and parked at (CartX, CartY) unless the player is in CartBox.
- **SY-09 on a68737b is DISPROVED, by the cart.** Her own hold is clean: no still player, at any of the three paces, comes within 0.45 m of her. No step she takes can end nearer than 0.55 m, and the seat check keeps 0.6 m. But the cart is NoCollision and wider than her reach:
  - A player standing still at (-15.15, 3.1) m is 0.63 m beside the walk line. They never hold her, and the cart she pulls passes 0.19 m from them, inside the 0.22 m padding. The cart's wheels reach 0.44 m either side of her line. This is the "about 0.56 m beside the walk line" gap.
  - Parking puts the cart on a player who stands outside CartBox: the handles reach 1.515 m from the cart's centre, past CartBox's 1.095 m. An example is (-3.65, -1.25) m.

  1882 places are pulled through and 255 are parked onto. 1269 places have the cart drawn onto them before she is seated. Those last ones are counted like a seating onto a player: on their own they would hold the verdict at UNKNOWN, not DISPROVED. A test shows that even a 10 cm token cart trails 1.25 m behind her and rolls through a player on her line just behind her seat.
- **SY-09: the verdict rules, in the round 3 spirit.** DISPROVED for any of these: a walk-into, the cart pulled through a still player, the cart parked onto one, a clock in the hold, or a log with `overlaps K>0`. UNKNOWN if the only findings are placings at spawn: her seat, or the cart drawn before she is seated. Otherwise TESTED_ONLY only on a `MOTH porter waits N held S s overlaps 0 residents R` line with N >= 1, in a .log or .txt outside Docs/AAA and Saved/AAA. With no such line it is UNKNOWN.
- **Still open, and said in the SY-09 note.**
  - A moving player. A player can walk through the NoCollision cart, both while it rolls and at the parked handles outside CartBox.
  - Residents and vendors.
  - Trapping, the contract's second clause.
  - A fresh seating when the block reloads or the phase changes.
  - The player is a point padded by CartBox's 0.22 m. Her own contact is the overlap counter's 0.45 m.
  - The cart is modelled by bounding each piece, so the gap between the handle shafts counts as cart, within 0.015 m on the slanted shafts.
  - A committed log still cannot be told from a real run.
- **Changed tests.** Three R3 tests patched `g.porter_walk_into` to stand for "the model finds nothing". The round 3 model is now `porter_walk_into_r3`, so they patch that instead. The assertions are unchanged.

## 2026-12-18: round 4, hardening after the refuters

Two refuters attacked the round 4 gate (42250cc). Against EN-07, 13 of 23 attacks got through: EN-07 stayed PROVED while the C++ hid, sank, moved or dropped the salt cod. Every edit made inside the pinned Moth tail was blocked. Against SY-09, no attack made the verdict better than DISPROVED. But five kinds of edit got past the parser, and the model missed one real counterexample: the ice block she carries. Each fix below has a test in `RefuteRound4Hardening`, on the a68737b fixture, using the refuter's own patch. Each of those tests fails on 42250cc.

- **The preprocessor and line splices (EN-07 attacks 9, 19, 20 and 11; SY-09 attack 6).**
  - `blank()` read `#if 0 /*` + `*/ || 1` as `#if 0`. The compiler reads it as `#if 0 || 1`, which is true, so a live `return` or `#define` hid in a block the gate blanked.
  - `blank()` now refuses two things (`_spliced()`): a block comment that carries a directive over a line end, and any backslash line splice. Either is UNKNOWN.
  - The gate also read code under `#ifdef NEVER` / `#if defined(X)` as live, while the compiler built the `#else` branch. This hit the DressPitch tail and PorterBlocked/PorterSeatFree.
  - `preproc_guard()`, run by EN-07 and SY-09, now requires:
    - Spindle.inl, Moth.inl and Porter.inl hold no preprocessor directive at all;
    - each of them, and SpindleRun.inl, is included exactly once, outside any `#if`;
    - no `#include` is computed;
    - SpindleRun.inl has nothing but its includes and balanced `#if !UE_BUILD_SHIPPING` blocks.
  - The macro checks now use `macro_names()`. It covers every `#define`/`#undef` under Source/, at any depth and in dead branches too, and every name a `*.Build.cs`/`*.Target.cs` passes as a definition.
- **EN-07: the salt cod counts only while the code it is drawn through is as read (attacks 10, 16, 17, 12, 13, 18, 15b).** Before, the only check between the stock and the tail was the text `Basis(`. `P.Alt-=5.`, `P.Base+=U*50.`, `P.Contour=...`, or a `const_cast` of `Phase` sank, moved or removed the cod. A colour or style skip in `FPen::Quad`, or `P.B[7].Indices.Reset()` after the `DressPitch` call, dropped it, and EN-07 stayed PROVED. Now, whenever the tail's goods count, `cod_pins()` requires all of these:
  - the whole of DressPitch, SpindleRows, the FPen struct (Box, Quad, World, Map, Finish) and the FBatch struct match the fingerprints read on a68737b (`COD_PINS`), and FPen and FBatch sit outside any `#if`;
  - `market_phase_writes()`: GMarketPhase is written only by its declaration, ReadMarketPhase and TurnMarket, each from a phase name or MarketClock(). MarketClock and ReadMarketPhase are pinned, MarketFixed is set only from ReadMarketPhase, and every other use of GMarketPhase reads it. This closes attack 14 (`GMarketPhase=Phase+(Phase==MarketEvening)`);
  - `require_geometry_sites()`: every statement under Source/ that can change pen geometry already drawn, or write memory by address, matches the 121 read on a68737b (`GEOMETRY_SITES`, one fingerprint and per-file counts). These are FBatch members used other than to read, count or add, a `.B` array used other than as `B[i].Member`, `FMemory::Mem*`/`memset`/`memcpy`/`reinterpret_cast`, pointer offsets, and C-style casts of `this` or of an address.

  If any of these fails, the cod is left out (as if not drawn) and the reason opens the "not counted" list. Leaving it out can only bring back the order 6 clash, so the verdict is UNKNOWN, never better. The EN-07 note now lists what the cod's proof rests on and what is not checked. That is helpers outside FPen (Left, Height, the V and Z types), the style-7 material and assets, engine code, and memory writes the lexical scan cannot recognise. It also states the visibility ASSUMPTION with numbers. The evening cod's top is 0.010 m below the rim and 0.073 m inside it, so from the street side the rim hides none of it above about 8 degrees of depression, and all of it only below about 2 degrees.
- **SY-09: logs (attack 1).** `run_texts()` matches `.log`/`.txt` in any letter case, so a failing `real.LOG` is no longer skipped. `LEAVE_LINE` must be a whole line, optionally after the engine's `[time][frame]` stamps and its `LogTemp: Display:` category. A quoted leave line inside prose is not a run.
- **SY-09: what the model reads is what is built (attacks 5b/c, 7, 8).**
  - No address of any `Porter*` member may be taken anywhere. The raw memory sites must match the 12 read on a68737b (`MEMORY_SITES`). This closes `(&PorterBrushes)[-1]=0;` and `FMemory::Memzero(&PorterBrushes-1,...)`.
  - Every call on the cart, the carried ice and her rig, anywhere in the source, must be one of `COMPONENT_CALLS`. A rescale, reset or `MoveComponent` is UNKNOWN, and so is `.Get()` on them.
  - The cart and the ice may be passed to no function but the porter's audio loop.
  - The porter's own move check now also catches Scale, Reset, MoveComponent, SetupAttachment and `Porter.Get()->`.
  - SeatPorter, TendPorter and PorterPiece are pinned whole (`PORTER_PINS`). A shadowing local such as `const double FarX=-60.;` or `WalkY=3.6`, or a scale on a piece, is UNKNOWN.
- **SY-09: model errors fixed.**
  - **The carried ice.** `porter_hold()` now reads:
    - DrawIce's boxes;
    - IceCarried's fixed offset on her rig (`Z(0,34.,96.)` cm, not turned);
    - the stage table's Yaw and Carrying, set nowhere else.

    `porter_walk_into()` places the ice on her rig, turned with her (rig yaw = Yaw-90, the rig faces its local +Y), on the stages that carry it. It sweeps the ice between frames of one stage and turns it at once at a stage change. New kinds:
    - `ice`: it reaches a still player as she steps or turns. This is DISPROVED.
    - `ice seated`: it is on the player from her first frame. This is a placing, so UNKNOWN on its own.

    On a68737b, 24 places are reached as she steps or turns. An example is (-3.3, 3.1) m: 0.63 m off her line, she faces +Y in stage 1 while stepping towards the counter, and the ice comes within 0.18 m. Another 33 are reached from her first frame, for example (-26.45, 2.2) m. That place is outside the 0.6 m seat check, but 0.13 m from the ice. The seat pose (rig yaw 0) is never drawn: TendPorter moves her in the same tick that seats her.
  - **The midday seating.** A midday, and the turn to it, draws the cart at its parked place at once. The new kind `cart midday` is a placing, so UNKNOWN on its own. There are 1264 places, the handles at (-3.65, -1.25) m among them. A morning block reload seats her afresh, which is the morning start already modelled.
  - **Trapping.** The contract's property is "neither pass through the player nor trap the player". Neither the model nor the leave line covers trapping. So a clean model with a clean log is now UNKNOWN, with `TRAP_MISSING` in missing, on the a68737b and 186920d shapes alike. **TESTED_ONLY is no longer reachable for SY-09.** Every UNKNOWN branch also lists trapping.
  - The note now says that the leave line counts only her centre (0.45 m), not the cart or the ice. It also says the line is written only when a walk ends: a reseating (MothPitch() is null whenever the block is not at LOD 2) drops an unfinished walk's count.
- **Verdicts on a68737b:** EN-07 is PROVED, unchanged. SY-09 is DISPROVED, unchanged, now by the cart (1882 pulled through, 255 parked onto) and by the ice (24). The summary line is unchanged.
- **Still open.**
  - EN-07: helpers outside FPen; the style-7 material and the assets; engine code; and writes through pointers the lexical scan cannot recognise, such as an alias made in one statement and written through in another.
  - Visibility is an assumption, not a check.
  - SY-09: a moving player; residents and vendors; trapping; and a committed log still cannot be told from a real run.
  - The morning-start and midday placings are classed UNKNOWN, not DISPROVED. They happen deterministically each market day, so this is the cautious side of a judgement call.
- **Changed tests.**
  - `RefuteRound3.test_block_test_log_with_no_overlap_is_tested_only` and `RefuteRound4.test_clean_model_and_a_good_log_is_tested_only` now expect UNKNOWN with `TRAP_MISSING`. Both are renamed `..._is_unknown_without_trapping`. The fixtures are unchanged; only the expected verdict follows the trapping rule above.
  - `RefuteRound4.edited_tail()` also registers the edited DressPitch in `COD_PINS`, as it already registered the tail in `MOTH_TAIL_CODE`. The tests that use it still test only the tail parser. Their assertions are unchanged.

## 2026-12-18: round 5, Beat from Exchange.inl, SY-09 on e22c58a, run folders bound by run.json

Gate run on e22c58a before this round: PROVED 14, DISPROVED 12, TESTED_ONLY 7, UNKNOWN 9. Three UNKNOWNs came from parse failures:
- CH-12: `Unparsed: Beat`. TendPorter now reads `const double Beat=ExchangeBeat();`.
- FP-10: `Unparsed: Beat`, for the same reason.
- SY-09: `Unparsed: definition 'bool PorterSeatFree\(const V& Seat\)const'`. Porter.inl changed shape.

CH-08 was UNKNOWN too, but not from a parse failure: the bake now keys the shape keys.

After this round: PROVED 14, DISPROVED 13, TESTED_ONLY 7, UNKNOWN 8, with 21 failing (the list is unchanged). One verdict changed:

| Obligation | Before | After | Why |
|---|---|---|---|
| FP-10 | UNKNOWN (parse) | DISPROVED | It now parses. The canonical Bench{Morning,Midday,Evening}.json `filmSha` differ from Films.json, so the films are not the recorded ones. |

CH-12 and SY-09 now parse, but stay UNKNOWN with evidence missing. EN-16 stays DISPROVED with a corrected measurement. CH-08, CH-11 and SY-06 stay UNKNOWN, with missing text that names the binding.

### Changes, with reasons

- **ExchangeBeat (CH-12, FP-10).** `exchange_beats()` reads Exchange.inl. The rules:
  - It holds no preprocessor directive.
  - `CheckExchange` and `ExchangeBeat` are pinned whole (`EXCHANGE_PINS`, fingerprints from e22c58a).
  - ExchangeBeat must be `return CheckExchange()?<constant>:<number>;`, with the constant defined once.
  - ExchangeChecked and ExchangeReady are written nowhere but in CheckExchange's latch (`EXCHANGE_WRITES`).

  It returns (11, 4.5). CheckExchange latches once per process, depending on whether both voice takes are on disk. The repository cannot say which value a run gets, so `porter_model()` keeps `beats` and every schedule is run at both. Reason: modelling only one of them would be easier than the contract.
- **CH-12.** It runs every pace at both beats. The stages, the continuity and the carry sign still hold. It adds a second missing item: the walk check (56 samples) samples only the walk and counter lines, and positions in stages 1 and 5 are up to 0.45 m off them. Reason: a clean check log would not cover those stages.
- **FP-10.** If TendPorter calls PorterBlocked, "the porter has left before the Ice cart stop" is no longer a counterexample on its own. She can only be delayed, so it becomes a note, and a missing item while the verdict is UNKNOWN. Reason: the departure time is a lower bound, not a fact. The film mismatch still disproves FP-10.
- **SY-09 on the e22c58a shape (`sy09_r5`).** It is selected when PorterSweeps exists. The 186920d and a68737b shapes keep their old paths and verdicts.
  - **Pins.** 19 functions are pinned whole (`PORTER_PINS_R5`): SeatPorter, TendPorter, PorterPiece, PorterBlocked, PorterSeatFree, PorterSweeps, PorterBodyGap, PorterRectGap, ParkCart, CartClear, PutCart, CartBox, CartFreesPlayer, CartLeavesWay, RetirePorter, PorterPlace, DrawCart, DrawIce and Walking.
  - **Guards.** As in round 4: macros, every write to the porter state (`PORTER_STATE_WRITES_R5`), every call on her rig, the cart and the ice (`COMPONENT_CALLS_R5`), the three `.Get()` reads in Exchange.inl (`PORTER_GET_R5`), no aliases, no arguments but the audio loop, the four `PutCart` calls (`PUT_CART_R5`), no addresses, a single transform, PorterOverlaps written only in Porter.inl, and the raw memory sites.
  - **`porter_hold_r5()`.** It reads the constants once each and the exact rule shapes:
    - PorterBlocked: 0.45 m ahead, 0.55 m reach, "and nearer".
    - PorterSweeps: 0.45 m ahead, 0.02 m and 2-degree samples, PorterPad 0.35 m, "and nearer", on the code's cart and ice footprints.
    - The seat: 0.6 m from the player, and PorterPad from the cart and the ice at their first pose.
    - CartClear (PorterClear 0.45 m), ParkCart, the parking release (3 s, parking only), the stage yaw, carry and pull tables, and the pull offset (1.25 m, 90 degrees).
    - The overlap counter: 0.45 m, 0.22 m and 0.22 m.

    It also checks that every DrawCart piece and every DrawIce box lies inside the footprint the code tests. Reason: otherwise the hold could test a smaller cart than the one drawn.
  - **`porter_walk_into_r5()`.** A still player is placed on a 0.05 m grid. The model applies the seat check, then each frame's PorterBlocked or PorterSweeps, sampled exactly as the code samples them (a blocked move holds for good), then the parking hold. It covers parking both ways: (A) the cart parks once it is PorterClear, (B) it never parks. Contact is measured on the drawn pieces, swept within a stage, at both beats. On e22c58a there are 0 contacts of any kind.

    The test model shows a weakened hold is caught: PorterPad 0 finds the pulled cart and the ice, and a source PorterPad of 0.1 is DISPROVED.
  - **Verdict.**
    - A contact by her, the ice, the pulled cart or the parked cart is DISPROVED.
    - A bound log with overlaps > 0 is DISPROVED.
    - A placing (first frame, midday) is UNKNOWN.
    - Otherwise UNKNOWN, with missing: a scripted block-test log in a bound run folder, plus `TRAP_MISSING_R5`.

    TESTED_ONLY is not reachable until trapping is established. Reason: the contract says "neither pass through the player nor trap the player". CartFreesPlayer and CartLeavesWay flood over runtime solids the gate cannot see. The CartWay/CartRoom cache can go stale when a neighbouring block changes LOD. The flood ignores CoachBlocks.
- **EN-16.** The helper's loop is read from the blanked code, and there must be exactly one. Its uses are then counted in every other source file. Result: WorksMole is the helper's loop, but ServiceRun.inl:135 also cues it for service job K=3, so the sound is not the helper's own. EN-16 stays DISPROVED, now with the right label. A test renames the ServiceRun use, and the measurement then reads 5/5.

### Evidence binding: run folders under Docs/Spindle/Logs/

The new logs under `CombinedTip/` (with `Contended/` and `Occlusion/`) and `Round2Baseline/` record no commit. The bench and capture JSON carry only a `module` sha256 of the built binary, which the repository cannot map to a commit. The commit messages claim "built at af6a055" and the combined tip (parent 4fb9e23), but a commit message is not evidence. None of the 4 run folders has a manifest, so **none of them counts for anything**. The gate reports `no run.json in any of the 4 run folders` wherever a check would have read them. No manifest was invented for them.

**Format.** The PC writes and commits `Docs/Spindle/Logs/<Run>/run.json`, one per folder holding files (a subfolder such as `Contended/` needs its own):

```json
{"commit": "<40-hex commit the build and tools ran from>", "dirty": false,
 "build": "editor" | "packaged" | "import",
 "contended": false,
 "files":   {"<repo path>": "<git blob id, as `git hash-object <path>` prints>", "...": "..."},
 "assets":  {"Content/<path>.uasset": "<sha256 of the file's bytes>", "...": "..."},
 "outputs": {"<file name in this folder>": "<git blob id>", "...": "..."}}
```

**Rules (`Runs.bind`, `Runs.outputs`).** A run binds only when all of these hold:
- The checkout is a git work tree.
- run.json is committed exactly as it is on disk.
- `commit` is 40-hex and present in this repository.
- `dirty` is `false`.
- Every input the check depends on is listed, and its listed blob equals its blob at `commit` and in this checkout. So the input is unchanged from the run's commit to HEAD.
- For game checks, the set of Source/ and Config/ files and Torrid.uproject at `commit` equals the checkout's set, so nothing was added or removed.
- Every asset the check depends on is listed with the sha256 Assets.json records at HEAD.

Only listed outputs are read: a plain file name, whose blob matches both on disk and at HEAD.

Relevance:
- **Game checks** (CH-11, SY-06, CH-12, SY-09, SY-07, AU-03, FP-05) depend on all of Source/, Config/ and Torrid.uproject. Source is one module (Borough.cpp includes every .inl), so the gate cannot show that an edit to one file leaves another's runtime unchanged.
- **CH-08** depends on Tools/moth_tailor.py and Tools/import_moth.py.
- **FP-05** also depends on the vendor textures named by the log's `MOTH vendor mips ... /Game/...` lines, hashed against Assets.json.

**Contended runs never count for timing.** A run is contended unless `contended` is explicitly `false`, and always when any path segment is `Contended`. Today no check reads timing from run folders. SY-07 and AU-03 read stands, counters and rooms only.

Anything under `Docs/Spindle/Logs/` that no bound manifest lists is not evidence, either way. All the older evidence scans (CH-11's glob, porter logs, run texts, FP-02, review records) now exclude that folder, and SY-09 reports leave lines found there as "not evidence".

**What a bound run proves, per check:**
- **CH-11 and SY-06:** a bound log of an unswitched day gives TESTED_ONLY. That means no `-MarketPhase`, a `Command Line:` or `commandline=` line, and the turns `MOTH market Midday`, `Evening`, `Morning` logged in that order as whole lines (so at least 480 s).
- **CH-08:** a bound import log with `MOTH_CURVES A_Counter {json}`, then `MOTH_LOADED A_Counter`, then `MOTH_OK`.
  - It also checks that import_moth.py's window (`9<=when<12`) is the script's segment 3.
  - Any non-zero curve gives TESTED_ONLY, and all zero gives DISPROVED.
  - `A_CounterReadback.txt` is not counted, because no committed script produced it.
- **SY-07 and AU-03:** bound bench logs are read through `bench_log()` (`BENCH stop`, `BENCH audio` and `BENCH complete`; stops 0..8, each logged once). When bound logs cover all three phases of a build (`build` editor or packaged), they replace that build's canonical JSON. SY-07 TESTED_ONLY still needs 3+3 runs and 24 non-vacuous counter checks.
- **FP-05:** a bound run's `MOTH vendor map` and forced-build `after` sizes give the minimum per map. The map count must match the `MOTH vendors ... maps N` line, and the textures must bind by hash. Such a run supersedes Moth.json. If no map falls below the floor, FP-05 is UNKNOWN, with the px/m and other-maps audit missing. A small map gives DISPROVED.
- **CH-12 and SY-09:** they read their logs only from bound game outputs.

### Still open

- **SY-09:**
  - trapping;
  - the stale CartWay/CartRoom cache;
  - CoachBlocks are absent from the flood;
  - a moving player;
  - residents and vendors;
  - IceLanded is placed without a check;
  - the poseable copy follows her pose.
- **CH-12:** the walk check does not sample stages 1 and 5.
- **Legacy logs** outside Docs/Spindle/Logs/ are still read unbound, as in rounds 1 to 4.
- **The PC tip 4fb9e23** has the 057f2d3 porter (its TendPorter differs from the r5 pin). That shape is not modelled, so SY-09 on it stays UNKNOWN.

### Tests

The fixtures are pinned to e22c58a (`R5_COMMIT`, `BASE_R5`).

- **`RefuteRound5`:**
  - the beats;
  - a pin edit and an extra latch write are UNKNOWN;
  - CH-12 parses at both beats;
  - FP-10 is disproved by the films;
  - SY-09 is clean but UNKNOWN; a pin edit, a PorterPad of 0.1 and an extra PutCart each change it; the weakened model is caught;
  - unbound logs are ignored;
  - EN-16 shared and own.
- **`BindingRound5`** (a git work tree built from the e22c58a files, with test manifests in a temp dir only):
  - CH-11 bound, switched, short, no command line;
  - dirty, unknown or short commit, wrong blob, unlisted input, uncommitted manifest or output, source edited or file added after the run, not a git tree;
  - CH-08 non-zero, zero, script changed;
  - FP-05 clean, small, asset mismatch;
  - SY-07 one build, then both builds, a stand failure;
  - AU-03 clean and a room failure;
  - contended excluded for timing.
- **`Round5Verdicts`:** the full verdict table on e22c58a, with no `Unparsed`.

The suite has 237 tests.

## 2026-12-18: round 5, hardening after the binding refuter

Each change closes a way that forged, misplaced or reused run evidence made a verdict better than the truth.

- **Reused outputs.** An output blob that two run folders list is read in neither. Before, one set of editor bench logs filed again as "packaged" turned SY-07 and AU-03 from DISPROVED to TESTED_ONLY.
- **Declared build.** A bench log counts for the editor build only if it loads UnrealEditor modules, and for the packaged build only if it does not.
- **Time.** A bound output is read only if its first engine time stamp (UTC) is not earlier than the committer time of the manifest's commit. An output with no stamps is not read. The CombinedTip bench logs (04:41Z) and MothImport.log (05:02Z) both start before 4fb9e23 was committed (05:06Z), so neither can be bound to it.
- **Commit.** The manifest's `commit` must be a commit object in HEAD's history. A tree id, or a dangling commit with HEAD's tree, was accepted before.
- **Content.** Assets.json is a game input, so it must be listed in `files` and be unchanged from the run's commit to HEAD. Before, only FP-05 bound any content.
- **CH-08.** Only a run folder whose `build` is "import" is read.
- **CH-11 and SY-06.** Unbound .log and .txt files outside the run folders no longer count. Before, one quoted line in any .txt under Docs/ (even one with -MarketPhase in it) gave TESTED_ONLY, which was easier than the bound rule. A bound day now needs every turn stamped, with at least MarketDay/3 - 1 s between turns, so the run lasts at least 480 s.
- **FP-05.** A bound vendor run replaces Moth.json only if it reports every map that Moth.json lists. Before, a run that reported one 2048 px map turned FP-05 from DISPROVED to UNKNOWN.
- **Contended.** A folder segment containing "contended" in any letter case marks the run as contended.

- **FP-07 and AU-04 (outside the run folders).** One sentence ("Geometry review approved.") in any .md under Docs/ turned FP-07 from DISPROVED to PROVED. An empty `x.ledger.json` turned AU-04 from UNKNOWN to TESTED_ONLY. A review record now lifts an exceeded trigger only to UNKNOWN, and AU-04 never goes above UNKNOWN, because spend cannot be established from the repository.

`LaterShapes.test_run_log_with_all_three_turns_counts` now expects UNKNOWN. `BindingRound5`'s fixture commits are dated 2026-12-01, and its packaged bench logs are distinct, non-editor copies. `BindingRefuteRound5` (10 tests) and `RecordsRefuteRound5` (2 tests) add one test for each blocked attack. All 12 fail on 5a07474. The suite has 249 tests.

## 2026-12-18: round 5, closing the second refuters' bypasses

Two refuters attacked the round. The binding refuter's patch is the section above (commit 067bea8); two of its attacks still worked on it. The model refuter found 10 of 11 attacks working on 5a07474, and the porter review found three defects in the round-5 porter that bear on the models. Every change below makes the gate harder, never easier. On the committed tree no verdict changed: the summary is still PROVED 14, DISPROVED 13, TESTED_ONLY 7, UNKNOWN 8, with 21 mandatory obligations failing.

**Shared by CH-12, FP-10 and SY-09**

- **C++ integer division (`cexpr`).** An integer literal stays an int, and int / int truncates toward zero. Before, every literal became a float, so `(T-Stages[0])*(2/3)` read as a smooth stage 1 while the compiled code holds her still and then teleports her 0.52 m. CH-12 is now DISPROVED for that edit. Names from env are still read as doubles, since every name the gate puts there is a double in the code it reads.
- **Preprocessor guard on every porter model read (`porter_source_guard`).** CH-12 and FP-10 had no guard. A `#define ExchangeBeat() .5` round SpindleRun.inl's include of Porter.inl gave her a 0.5 s beat while the gate modelled 11 or 4.5 s. Now Porter.inl and Exchange.inl hold no directive, each is included once outside any `#if`, and no macro under Source/ is named like an identifier in either file.
- **Whole-code pins (`porter_pins_r5`).** These are fingerprints of the code as read on e22c58a: all of Porter.inl (minus the walk-check `for(..)Check(X,..);` loops and the `static constexpr double` constant lists, which the models read), all of Exchange.inl, TendMoth, MothPitch, and the Dot/Left definitions. Before, SY-09 pinned 19 functions but not the helpers they call, so mirroring PorterLocal across the row hid the player from every sweep, the seat and parking checks, and the overlap counter, while SY-09 still reported 0 contacts. A condition added round `Porter->SetVisibility(true,false)` in Exchange.inl kept her hidden after her line, and CH-12 still reached TESTED_ONLY. When a pin differs, SY-09 cannot be parsed, and CH-12 can be at best UNKNOWN (a counterexample still makes it DISPROVED).
- **Every pace.** PorterSpeed is `1.0028/max(.3, PlayLength)` of the hurry clip, which is not in the repository, so Spindle.md's 1.11 m/s is only a label. CH-12 now measures the walk-check gap at 0.3 m/s, Spindle.md's pace, 1.0028/0.3 m/s, and every speed a bound log reports, each at both Beat values. Before, it measured only Spindle.md's pace and the first Beat. SY-09 runs its still-player model at the same three paces.

**CH-12**

- **Bound logs only.** Only bound logs are evidence for TESTED_ONLY. Before, any .log or .txt under Docs/ counted, so a planted PorterMorning.log plus three extra walk-check loops reached TESTED_ONLY while she teleported. Unbound logs can still give counterexamples.
- **Seatings and times.** A bound log is split at its seatings (`porter_seatings`). Each logged stage time must lie in [Stages[k-1], Stages[k]) at the log's own speed, within 0.005 m/s for the print rounding, 0.05 s for the time rounding, and 0.25 s for a frame, for one of the Beat values. If not, the result is DISPROVED. Before, a log with a 0.5 s beat counted.
- **Re-seats.** A log in which she is seated again before 'left' is not counted. The review confirms re-seats are real: the block leaves LOD 2 or is rebuilt, and the walk and exchange replay. Before, the cut-off first run was only "incomplete", and the second made the log full.
- **Contract clauses now in the measured text.** The text now states that no cart is built in the evening, that the ice is set down at stage 3, and that the cart is parked at midday. The pins guard these clauses; before, nothing read them.
- **Skipped stages (note, from the review).** TendPorter's while loop can move her several stages in one tick, and the stage-entry code runs only for the stage she lands on. So a frame longer than the shortest stage (0.70 s at 3.34 m/s) skips stages and the exchange, the ice, or the parking with them. The code-read order holds only for shorter frames. CH-12 was already UNKNOWN, and the note says so.

**FP-10**

- **The model only disproves.** A model saying she is not gone yet is not proof that the delivery is shown. Before, editing Spindle.md to "(0.40 m/s)" and copying the bench filmSha values into Films.json gave PROVED with no C++ change. Only a bound morning bench log showing her seated and not yet gone at the Ice cart stop shows the delivery, and FP-10 then reaches at most TESTED_ONLY, because film bytes are compared record to record only. A bound log in which she has already left is a counterexample. The CombinedTip morning bench is one, but it is unbound: she leaves at 04:43:07, and the Ice cart stop is logged at 04:44.
- **Record history (`film_record_history`).** If any commit in HEAD's history shows an editor Bench*.json filmSha that differs from Films.json's sha256 for the release Films.json names now, that is a counterexample. Before, one hand edit made the records agree: either a bench filmSha copied from Films.json (the binding refuter's A7, DISPROVED to UNKNOWN) or Films.json copied from the bench (the model refuter's attacks 8 and 9). A published release's films do not change, so a fix is a new release name, hashed from the films that were run.
- **Hold and Beat.** Her hold excuses an early leave only when the hold is live, which means the porter code matches the pinned read. Before, `Stall && false && (PorterBlocked(...` left the text in place. A disproof also takes the later leave across the Beat values, because it must hold whichever Beat runs. A porter model that fails to parse no longer hides the record counterexamples.

**EN-16**

- **Joined literals.** String literals are read as the compiler joins them. `TEXT("Works" "Mole")` hid the service run's use and turned EN-16 from DISPROVED to PROVED.
- **Fragments.** A literal anywhere under Source/ that is a part of the loop's name (3 or more characters) could build the name at run time, for example `TEXT("Works")+Codes[K]` or a Printf. If one exists, the sound is not established as the helper's own, and that feature is unknown. On e22c58a, 'Mole' (the service jobs' codes) and 'Works' are such literals.
- **Present, absent or unknown.** Each feature is present (the code matches the e22c58a read, which is pinned), absent (the code needs it and it is missing, with comments and strings ignored), or unknown. Before, every feature was a regular expression over raw text. A comment `// was GMarketPhase` kept the schedule. A commented-out inspect call, plus the inspect prompt string, kept the inspection view. An early `return;` in InspectHelper was not seen.

**FP-07 and FP-08 (the binding refuter's A13)**

- **Review records.** A review record is a committed JSON file under Docs/ (not Docs/AAA/) with a `"geometryReview"` entry per exceeded trigger. Each entry has `trigger`, `measured` (the exact count the gate measures now), `reviewer`, `date` and `decision`. The trigger names are "arrival", "vendors LOD0" and "vendors LOD2 rise". Before, one sentence in any .md moved both checks from DISPROVED to UNKNOWN. A record can still only lift a trigger to UNKNOWN.

**SY-09 text (from the refuters and the review)**

The measured text no longer says the parking hold is released "after 3 s (parking only)". The code times it from any hold (PorterWaitSince), so after a resident's hold of 3 s she does not hold for parking at all. The notes now add three things the model does not cover:
- her body is a point with a 0.45 m reach, not checked against the Mara mesh;
- after she leaves, TendPorter returns before the overlap counter, so a player inside a shown, unparked cart is never counted (this is now also a missing item);
- a long frame skips the stage-1 parking.

The review's third finding: TendMoth runs more than once in some frames, so `overlaps N` is not a frame count. This does not change a test that requires 0.

**Tests**

Existing tests that encoded the old rules were updated: unbound CH-12 logs now give UNKNOWN; FP-10 with FarX=-200 gives UNKNOWN; an Exchange.inl pin edit leaves FP-10 DISPROVED on its records; EN-16 with the service run's use renamed gives UNKNOWN; a review sentence gives DISPROVED.

There are four new classes, with 23 tests:
- `PorterRefuteRound5b` (11);
- `FilmRefuteRound5b` (4);
- `HelperRefuteRound5b` (4);
- `ReviewRefuteRound5b` (4).

20 of the new tests fail on 067bea8. The other three are positive controls: a bound, covered morning is TESTED_ONLY; a distinct helper-loop name is PROVED; a structured review record is UNKNOWN. The suite has 272 tests.

**Still open (not closable from the repository)**

- Hand-forged log lines and stamps, and a false `dirty:false`.
- A structured review record committed by someone who did no review.
- A sound redirector or config mapping two names to one asset.
- Content-driven values: the hurry clip's length, and the voice takes' presence for Beat.
- Legacy unbound logs can still give counterexamples (they make verdicts only worse).

## 2026-12-18: round 6, the round-10 porter and the round 8 run folders

Rounds 7 to 10 on the fix line changed the porter's code shape. Residents now give way to her (round 7). She takes one stage a tick, her parking hold is timed from the parking, and her overlap frames are counted once an engine frame (round 8). A taken seat moves her seat along her haul, and a holder who stands still is walked round (round 10). The schedule moved out of TendPorter into PorterStages() and PorterScheduled(T,Times). On 1d8e7bc the gate could read none of this: CH-12 stopped at "one top-level definition of Carry in TendPorter", SY-09 at the round-3 PorterBlocked header, and FP-10 reported "porter model unread". Round 6 reads the merged tip (gate/r6 = 1d8e7bc with fix10/porter c0dfd83 merged in, 729c3a9).

No verdict changed. The summary is still PROVED 15, DISPROVED 12, TESTED_ONLY 7, UNKNOWN 8, with 20 mandatory obligations failing. CH-12 and SY-09 are UNKNOWN as before, but now for stated reasons rather than "evidence unparseable"; FP-10 is DISPROVED as before, on its film records, with the porter model read.

**Shared by CH-12, FP-10 and SY-09**

- **A round-10 model (`porter_model_r6`).** When Porter.inl defines `FPorterTimes PorterStages()`, the table is read from it and must be exactly the read text (Haul, `Carry=FMath::Abs(CartX+1.35)/PorterSpeed*1.2`, `Beat=ExchangeBeat()`, the six stage ends). Positions and her yaw, what she pulls and what she carries are read from each stage branch of PorterScheduled, which must take Haul and Carry from the table. TendPorter must use them as read: the pose is `PorterScheduled(T,Times)` plus `RoundOffset(RoundNow,T)`, the one transform draws that pose, the stage rises by one a tick at most and the time skipped is added to PorterHeld, and stage 6 hides her. The seat is SeatX (FarX, or further along her haul), with her clock started as if she had walked there, so her first position is still on the schedule. The model returns the same keys as before, so the schedule, jump and walk-check code is shared with the older shapes.
- **Pins for the round-10 read (`porter_pins_r6`).** As in round 5, the code is pinned whole: Porter.inl (less its walk-check loops and plain constant lists), Exchange.inl, TendMoth, MothPitch and Dot/Left. Two pins are new. PorterBlock.inl is pinned, because SY-09 now reads its log, and a log means only what the harness that wrote it does. Every statement outside Porter.inl, Exchange.inl and PorterBlock.inl that names the porter's state or calls is pinned as one list. Before, an edit outside Porter.inl (for example a `PorterHeld=0.;` in the bench's porter hold) changed no pin. `porter_pins` picks the read that the code's shape calls for, so the round-5 fixtures still meet the e22c58a pins.

**CH-12**

- The model reads the round-10 shape (above). The stage order now holds for any frame length, because TendPorter takes one stage a tick, so the stage-entry code (ParkCart, StartExchange, the ice) runs for every stage. The note says so, and it no longer warns that a long frame skips stages.
- A way round adds an offset of up to 1.2 m across her line. RoundOffset (pinned) moves it continuously: out with her clock standing, held, then eased back. Those places are off the lines the walk check samples. The plan tests their footing itself, and logs nothing, so the note says they are not walk-checked. The missing item for stages 1 and 5 (positions more than 0.25 m off the walk check's lines) stands.
- CH-12 stays UNKNOWN: no bound morning log of this source exists.

**SY-09**

- **The round-10 hold (`sy09_r6`, `porter_hold_r6`).** The hold is read into the same numbers as round 5: her step swept 0.45 m ahead and held within 0.55 m only when nearer (StepNears); the cart and the ice swept 0.45 m ahead in 0.02 m and 2 degree samples and held within PorterPad only when nearer (PorterSweeps); the player asked first; her seat 0.6 m and PorterPad clear; the drawn cart and ice inside the code's footprints. The gate also checks that every drawn move (her rig, the pulled cart, the carried ice) is inside `if(!Waiting)`, after PorterBlocked has tried exactly that move. A change to any of this leaves SY-09 unparsed.
- **Her schedule, simulated.** The round-5 still-player simulation runs on the round-10 schedule at 0.3, 1.11 and 3.34 m/s and at both Beat values. Round 6 adds the seat moved past a taken seat. For each place that takes her seat (1,936 places on a 0.05 m grid), the gate finds the seat PorterSeatPast gives her, and simulates her from there with her clock started as the code starts it. Allowed() is taken to pass at every seat place; a place it refused would only move her seat further along, where the same test is made. No place is reached by her, the ice or the cart, on either side of the parking.
- **A way round, argued.** The places a plan picks are drawn only after the same hold passes, so the plan is held to the schedule's rule. Her own step is a segment, so her distance from a still player is exact. The cart and the ice are sampled, so each move may lose up to the sweep slack (0.019 m against the 0.13 m between PorterPad and the counter's 0.22 m padding). The gate does not bound that loss over several moves in a row, so this part is argued and not proved. The notes say so.
- **Liveness is not provable from the source.** PorterPlanRound reads the runtime solids and can find no way round. It plans none in her last 0.75 m to the counter. On her way out, waiting is the only fallback. The 20 s set-down timer restarts with every new holder. When no plan is found she waits for good, which the block test logs as "stuck". The contract's SY-09 threshold is interpenetrations, not liveness, so a stuck point cannot disprove SY-09. It is not evidence either, since she never passed the player there. A bound stuck point is therefore named as a liveness counterexample in the notes, and SY-09 stays UNKNOWN.
- **The block test's log (`porter_block_log`, `block_judgement`).** A PorterBlock.log counts only from a bound run folder, and only as one whole run of this harness: one begin line whose sha is the run's commit and whose phase is Morning; point lines i = from .. to-1 in order, each with its trap line; one complete line whose count matches; no fail line; every PORTERBLOCK line in a known shape; every point line carrying rounds= and rests= (the round-8 shape, without them, is not this harness's log); rounds= and rests= equal to the "stepped round" and "sets the ice down" lines logged for that point; and the Known points (BlockKnown) all run. Such a log is safety evidence when every seated point has overlaps=0. It is liveness evidence only when every point also ends "left". It shows trapping is absent only when every trap line has trapped=0 and the cart parked at points on all four sides of CartBox (with no cart parked, the trap check is vacuous). A bound log with overlaps or a trapped point is a counterexample (DISPROVED).
- **Still missing, so SY-09 cannot pass a block test alone.** CartWay and CartRoom are still read once a seating, so a block that streams in or changes LOD later is never re-checked. The block test rebuilds the Moth block for every point and cannot show this. Round 5 required this re-check, and round 6 keeps it. After she leaves, TendPorter still returns before its overlap counter. Both stay as missing items. With a perfect bound block test of this source, SY-09 would be UNKNOWN on these two items alone.

**Run folders (Round7, Round8, Round8Bench)**

The binding rules are unchanged. A new section of the gate's output, after the verdicts, lists each run folder: its commit, dirty and contended flags, whether it binds for the game checks and why not, any files it holds that its run.json does not list, and what its logs hold. It reads format-1 manifests (Tools/run_manifest.py) through their invocations' outputs, for the report only. None of this is evidence: only a bound folder is.

- **Round7** (146fd82, a spindle check) and **Round8** (723d022, a spindle check) do not bind. Source/Torrid/MarketDay.inl was added after their commits, and neither manifest lists `files` (their runners never called bind()). Round8's run.json does not list PorterBlock.log or PorterBlock.json at all, so those are never evidence, whatever their content.
- **Round8Bench** (723d022, three benches) does not bind: dirty is true (the tree was dirty only under Docs/, but the rule is dirty false). It is contended too, so it would never count for timing even if it bound.
- **What they would show if bound to their own commit.** These are not findings about this source.
  - The round 8 block test: 8 points, 6 seated, overlaps 0 where seated, trapped 0, the cart parked at none (so its trap check is vacuous), and ends 1 left, 5 stuck, 2 unseated. That is safety where tested, and a liveness counterexample, for the 723d022 code, which had no way round.
  - The Morning bench: the porter seated once, leaving 59.5 s after her seating, leave line overlaps 0, and gone by the Ice cart stop. That would be an FP-10 counterexample at 723d022.
  - The duck margins over score and rest: 10.9 dB (Morning), 11.2 dB (Midday) and 12.1 dB (Evening), with uneven bell and lift cues warned at Midday and Evening. No deterministic AU obligation has a dB threshold. AU-07, the only one about balance against the score, is the owner's judgement. So the margins are recorded, not scored.
  - The spindle checks hold 24 "MOTH vendor map" lines (the smallest is 1024x1024). FP-05 would read them only from a bound run that also lists the vendor textures in `assets`.

**Tests**

The fixtures use the merge commit 729c3a9 (R6_COMMIT). There are three new classes, with 21 tests:
- `RefuteRound6` (11): the round-10 schedule and its stage times; CH-12 and FP-10 read it; an outside write (`PorterHeld=0.;` in the bench) and a harness edit (BlockStuck) each unpin SY-09; the clean model, with the round 8 block test reported and not counted; a weakened hold is found by the simulation; the seat moved past a taken seat; the round 8 log read strictly; the strict log shapes; and the run-folder report.
- `BindingRound6` (9): a whole bound block test is read but leaves SY-09 UNKNOWN on the code items; a stuck, timed-out or unseated point is not liveness evidence; a bound overlap or trapped point disproves; a log in the round-8 shape, from another commit, with rounds= and no "stepped round" lines, or without the Known points, is not read; without parked points on every side the trap item stays; an unlisted PorterBlock.log in a bound folder is not read; a run.json without `files` (format 1 without bind(), or one input left out) does not bind; a run dirty only under Docs/ does not bind; and a contended run, or one whose contention is unknown, never counts for timing.
- `Round6Verdicts` (1): the recorded verdicts on the R6_COMMIT files.

The suite has 293 tests.

**Refuter round 6**

A refuter tried to break the round-6 gate. It found three holes, all in what the gate pins or reads. None changes a verdict on this source: the summary is the same, PROVED 15, DISPROVED 12, TESTED_ONLY 7, UNKNOWN 8, with 20 mandatory obligations failing.

- **Constants no model reads were not pinned.** The Porter.inl pin leaves out the `static constexpr double` lists because the models read them as numbers. Rounds 7 to 10 added fifteen constants that no model reads: the way round's PorterRoundPace, PorterRoundEase, PorterRoundAfter, PorterRoundRetry, PorterRoundAhead, PorterRestAfter and PorterStillMove; the residents' GiveWayAhead, GiveWaySpeed, GiveWayReach and GiveWayClear; CartLeavesWay's CartCell, CartMargin and CartWide; and PorterSeatAfter. Setting PorterRoundPace to 600 makes her step 1.2 m sideways in one tick, yet no pin changed and CH-12 still reported a largest position jump of 0.00 m. These constants are now pinned by value (`porter_unread_consts_r6`, the pin "Porter.inl constants no model reads"). The twelve the models read (CartX, CartY, WalkY, FarX, the cart and ice footprints, PorterPad and PorterClear) are still read as numbers, and a new constant in any list changes the pin.
- **The outside statements were a set of bare statements.** `porter_outside_r6` kept each statement once and without what encloses it. A second `RetirePorter();` in Moth.inl, which already has one in RetireMoth, changed no pin, though it would retire her mid-walk. Nor did an existing statement put under a new braced condition, such as the bench's `PorterFailed=false;` inside `if(N>1){...}`. Each occurrence is now kept, duplicates too, with the headers of every block round it (the function, and each `if`, loop or `else`).
- **A block-test log's lines were not checked against each other.** A point line with `left=0 ... end=left` counted as left, since only `end=` was read. A complete line whose overlaps or trapped count differed from the point and trap lines was read as one whole run. The harness writes `left=1` exactly when it ends a seated point "left", and its complete line sums the seated points' overlaps and counts the trapped points. A log that disagrees with this is now not one whole run of it, so it is not read.

Four new tests in `RefuteRound6Holes` cover these. The suite has 297 tests.

Checked and found sound: the round-10 schedule, stage table and stage branches as read against Porter.inl; one stage a tick; the seat moved past a taken seat (PorterSeatPast returns CartX when no place is free, which the gate models as not seated); the sweep slack (0.019 m is conservative, since the drawn pose's yaw is sampled exactly); the binding rules, which are unchanged; and the run-folder report, which feeds no verdict. SY-09 cannot pass on the round-10 shape whatever a bound log shows, because the two code items (the CartWay re-check and the overlap counter after she leaves) are always missing.

## 2026-12-22: round 7, the round-11 porter and the round 11 run folders

Round 11 (077afd7 and f301dd1 on the fix line, eb8d4d5 here) rewrote how the porter leaves. Her way round asks PorterRoundSlack (0.01 m) more of the hold's tests, cuts its steps at every corner of her path and checks PorterRoundTail (3 m) after it. She leaves through a new PorterLeave: at her lane end (end), beside it with a way round still on (off), short of it within PorterLeaveShort (3 m) on her way out when no way round is found (short), or after PorterHoldMost (15 s) of holds by one still holder (gaveup). Round 10 had added the clip hold (ef8ab37), and 288dab7 braced a bench log line. On 4454043 the gate could not read any of this. CH-12 stopped at "stage 6 hides her and ends her walk", SY-09 at its round-10 pins, and FP-10 reported "porter model unread". Round 7 reads the round-11 tip. Its game inputs equal 842c506's, the commit every round 11 run was built from. The gate checked this file by file: all 121 `files` blob ids in each Round11* run.json equal this checkout's.

The summary is unchanged: PROVED 15, DISPROVED 12, TESTED_ONLY 9, UNKNOWN 6, with the same 18 mandatory obligations failing. CH-12 and SY-09 are UNKNOWN for stated reasons rather than "evidence unparseable".

**Shared by CH-12, FP-10 and SY-09**

- **Pins for the round-11 read (`porter_pins_r7`).** These are the same seven pieces as round 6, printed on the round-11 tip. `porter_pins` picks the round-11 read when Porter.inl defines `PorterLeave`, the round-10 read when it defines `PorterStages`, and the e22c58a read otherwise. The new constants (PorterHoldMost, PorterRestAfter now 8, PorterRoundSlack, PorterRoundTail and PorterLeaveShort) are not read as model inputs. They sit in the "constants no model reads" pin, so changing any of them makes the porter verdicts UNKNOWN until the gate is re-read. Outside Porter.inl, only the braced bench line changed.
- **How she leaves (`porter_leave_r7`).** The read is exact (comments blanked, whitespace removed). It checks five things:
  - Stage 6 calls `PorterLeave(Now, Beside ? "off" : "end")`.
  - PorterLeave hides her. It destroys the cart only if she pulls it unparked, and it sets no transform.
  - The still-holder block holds as read. PorterStillHeld adds every blocked frame. It resets only when another holder holds her or the holder moves more than PorterStillMove. "short" is set only on her way out (stage 3 or later, within PorterLeaveShort, no way round). "gaveup" is set at PorterHoldMost.
  - `if(Leaves){...PorterLeave(Now,Leaves);return;}` comes before `if(!Waiting){`, so an early leave draws nothing.
  - PorterLeave is called only from TendPorter, twice. PorterStillHeld, PorterStillBy, PorterStillAt and PorterLeftAs are written only as read, anywhere under Source/.
- **The model (`porter_model_r6`, shape "r7").** The schedule, PorterScheduled and TendPorter's use of them are unchanged and read as in round 6. The model now carries the leave numbers.

**CH-12**

- The note now says what round 11 changed. The order 0..6 is proved for every morning in which she neither gives up nor leaves short. A morning that ends either way is not a whole morning, and vanishing short of her lane end is FP-11's to judge.
- `porter_seatings` keeps her "gives up her round", "leaves short of her lane end" and "leaves ... off her lane end" lines with the seating. A seating that gave up or left short is never a complete morning, whatever its stage lines say, because a give-up is not a delivery. An "off" leave is at stage 6 and still counts. The note names any early seatings and counts the whole mornings.
- On this checkout the bound logs hold 10 whole mornings in Round11, Round11Day and Round11Morning, each with `path 56 samples clear 56` and stage times on the schedule. CH-12 is UNKNOWN on one item only: the walk check does not sample the stage 1 and 5 positions (up to 0.49 m off its lines). That item was already missing in round 6.

**SY-09**

- **The hold.** StepNears and PorterSweeps now take the reach and the pad as a last parameter. Its default is the hold's own: 0.55 m, and PorterPad (0.35 m). The way round passes PorterRoundSlack more. The gate reads the parameter as its default, and only when it appears once, in the return. PorterBlocked's player line must still pass four arguments, so the hold uses the default. The numbers are unchanged, and so is the still-player simulation: 0 places reached at 0.3, 1.11 and 3.34 m/s and at both Beat values, with 1,936 seat-taking places moved past.
- **Safety of leaving (code read).** Leaving moves nothing, and an early leave returns before anything is drawn. So every drawn move is still the move PorterBlocked tried. The simulation lets her hold for ever, which covers every place she can reach when she would instead give up.
- **Liveness against a still holder (code read).** One holder who stays within 0.05 m costs her at most 15 s of holds and a frame, provided no one else holds her in between. She then gives up and leaves, and the ice is set down at 8 s. On top of that come at most 3 s of parking hold and at most 7 step-outs of a way round: the first is planned only after 2.5 s of one hold, the next 2 s later in the same hold or 2.5 s into the next (corrected in the refuter round below; this line first said 6). The notes say what this bound does not cover: holds that alternate between two holders, and a holder who moves more than 0.05 m. Whether she gets round without giving up rests on the runtime solids, so it is TESTED_ONLY by a bound block test. A give-up counts for liveness, because she did not hold for ever. The measured text lists each give-up. CH-12 and FP-10 never count a give-up as a delivery.
- **The block test's log, format 11 (`porter_block_log`, `block_judgement`).** The begin line may carry `format=11`. A format-11 log must have `leave=` (and `rounds=`/`rests=`) on every point line. A log without `format=11` must not carry `leave=`. A format number the gate does not know is not read. The word in `leave=` must be one of none, end, off, short and gaveup, and it must be none exactly when the point did not leave. Each off, short or gaveup leave must have exactly one of her own lines for it between the point's place line and its point line. The other words must have none. The harness this source builds logs `format=11` (read from PorterBlock.inl), so only a round-11 log is this harness's.
- **The bound Round11 block test.** It is built at 842c506, with begin sha 842c506 (the run's commit), format 11, and all 8 Known points. It reads as one whole run and is safe: overlaps 0 at every point, and the nearest approaches were body 0.570 m, cart 0.425 m and ice 0.429 m. Every point ends left: 7 at her lane end and point 5 off it (0.19 m, with its own line). None gave up or left short, and the most held was 10.1 s. Trapped is 0, but the cart parked only at points west and north of CartBox, so the trap check is not shown on all four sides.
- **Verdict.** SY-09 stays UNKNOWN. Three items are still missing: the trap check on the east and south sides of CartBox (a test item); the CartWay re-check when a block changes LOD (a code item, unchanged); and the cart left unparked after she has gone. PorterLeave destroys only a cart she pulls, and she pulls only in stage 0. If parking fails, the cart stays unparked on the walk through stages 1 to 6. After she leaves, TendPorter returns before its overlap counter (a code item, unchanged).

**FP-10**

- **The bench's porter hold.** The bench holds her seating (BenchHoldPorter, bench only) until at most 9 s of film before the Ice cart stop, as it already did on the round-10 tip. The model's leave, timed from the first audio start, therefore does not apply. The old measured text ("porter gone by ~194.7 s wall ... ~138 s wall") also turned film into wall seconds using the per-stop frame times of contended runs. With the hold present, neither the spawn-based leave nor the frame times are read. The note states the hold, and says whether a delivery timed by it counts as "the delivery route in action" is the owner's judgement. RefuteRound6's FP-10 test now expects this text.
- **Delivery framed (`bench_framed`).** When the bench logs whether the delivery was framed, a bound morning bench log shows the delivery only if three conditions hold:
  - She is on the route at the Ice cart stop.
  - Its one "delivery framed 1" line agrees with the bench's own lines and route: the stop is the route's Ice cart stop, the camera settled at its start plus BenchTravel, the set-down lies inside the settled stop, and the set-down second is the frame of the first stage-3-or-later line after her release, divided by BenchRate.
  - The run folder's own bound BenchMorning.json records the same film (filmSha) as Docs/Spindle/BenchMorning.json, the record FP-10 holds to Films.json. JSON outputs carry no engine stamps, so `bound_output` reads them by blob.

  A bound "framed 0" is a counterexample. A missing, doubled or inconsistent line shows nothing.
- **Round11Morning shows the delivery framed:** set down at 108.5 s of film, with the camera settled at 102.5 s. FP-10 stays DISPROVED. Release spindle-2's films come from the round 10 benches, so the three Bench*.json filmSha values (round 11's films) differ from Films.json, and the history records the mismatch for spindle-2 at 8bef0189. That clause is untouched.

**SY-06**

- The bound unswitched day's `MOTH market retire x,y` lines are now read. If a key other than (-12,4), (-12,3) and (-11,3) is retired in a bound unswitched day, SY-06 is DISPROVED. Round11Day retires exactly those three, so SY-06 stays TESTED_ONLY. The stale note ("no committed log of an unswitched run") now names the bound day.

**Timing**

- `bench_frame_times` reads the per-stop frame times ("ms <mean> p95 <p95>") only from `game_outputs(timing=True)`: bound folders whose contended flag is explicitly false and that have no Contended path segment. No deterministic obligation has a frame-time threshold. FP-13 is the owner's empirical obligation, and the capture ms of a 12 fps film is not frame time. So the times appear in the run-folder report only. Every Round11 bench is contended (an idle Blender window was open), so the report says "frame times not read".

**Other obligations the round 11 folders bind to**

- These already read the bound Round11 benches and are unchanged: SY-07 and AU-03 (stands, counters and rooms from the bound logs), and CH-11 (Round11Day).
- The duck margins are 12.9, 10.6 and 12.7 dB, with uneven bell strikes warned. They are listed in the run-folder report and not scored, because no deterministic AU obligation has a dB threshold. AU-07, the only obligation about balance against the score, is the owner's judgement.

**Tests**

The fixtures use R7_COMMIT (4454043). There are 19 new tests in three classes.
- `RefuteRound7` (9): the round-11 model and leave numbers; CH-12 and SY-09 parse it; FP-10 reads the bench hold and no wall time; changing PorterHoldMost, PorterRestAfter, PorterRoundSlack or PorterLeaveShort unpins; three leave-rule edits (the early leave after the draw, the hold total reset on every hold, the pulled cart left standing) unpin; the exact leave read fails on its own, without the pins; the Round11 log reads as one whole round-11 run and is not this harness's when judged as round 10; and eight bad round-11 log shapes.
- `BindingRound7` (9):
  - the Round11 log bound, which is read but leaves the code items missing;
  - a gaveup point, which counts for liveness and is listed;
  - a round-11 log missing `leave=`, which is rejected;
  - a morning that gives up or leaves short, which is not a delivery (CH-12), while "off" is;
  - a bench folder whose files differ, which does not bind;
  - a contended bench (contended true, unknown, or under Contended/), which never counts for frame times;
  - the framed line, read and cross-checked (a hand-edited second, a moved settle, two lines);
  - framed 0, which disproves, and a framed log of another film, which shows nothing;
  - a bound day retiring another block, which disproves SY-06.
- `Round7Verdicts` (1): the recorded verdicts on the R7_COMMIT files.

## 2026-12-22: refuter round 7, and the merge of a233e44

These come from attacking the round-7 change above, and from merging a233e44 (the Old Chimes fix line with main 12ca28f) into gate/r7. No rule was loosened.

**Holes found in the round-7 change, and fixed**

- **Block-test safety read only the overlap count.** The harness's own rule (Tools/porter_block.py, `passesThrough`) also counts a seated point as passing through the player when her centre comes within 0.45 m, or the cart or the ice she carries within the player's 0.22 m padding. The gate now reads `body=`, `cart=` and `ice=` on every point line and applies the same rule (`BLOCK_BODY`, `BLOCK_PAD`; `none` means nothing of hers came by; a value that is neither a number nor `none` counts as near). A bound log with such a point makes SY-09 DISPROVED. The bound Round11 test is still safe: its nearest values are body 0.570, cart 0.425 and ice 0.429.
- **The step-out bound in SY-09's liveness note was wrong.** It said at most 6 (15 s / 2.5 s). Within one hold she plans again every PorterRoundRetry (2 s), so plans can come at 2.5, 4.5, ... 14.5 s of one holder's holds: at most 7. `step_outs_r7` now computes ceil((PorterHoldMost - PorterRoundAfter) / min(PorterRoundAfter, PorterRoundRetry)). The note text says how plans are spaced.
- **The stage-6 and still-holder reads were substring checks only.** A copy inside `if(false){...}`, or after an unconditional `return;` (bare, in a bare block, or in `do{...}while(false)`), passed the read. Each block must now stand at TendPorter's own level, with no unconditional return before it there (`_unconditional_returns`). A conditional `if(...)return;` is allowed, which is what the real code has. The pins already caught these edits, so this hardens the read for a future re-derivation; no verdict changes.
- **Writes by address through a C-style pointer cast or `const_cast` were not sites.** `_RAW_MEMORY` now includes them. There are none in Source/ on a68737b or a233e44, so both readings keep their fingerprints.

**Holes looked for and not found**

- Pins that miss new constants: every round-11 constant (PorterHoldMost, PorterRestAfter, PorterLeaveShort, PorterStillMove, PorterRoundAfter, PorterRoundRetry, PorterRoundSlack, PorterRoundTail) is either pinned by value ("Porter.inl constants no model reads") or read by the model. Constants declared any other way stay in the Porter.inl print.
- Statements deduplicated out of their context: `STILL_WRITES_R7` is a multiset without places, but each place is inside a pinned piece (Porter.inl, or the outside-porter print), so moving a write changes a pin.
- Binding bypasses: `bound_output` reads a bound folder's BenchMorning.json only when its bytes are both the listed blob and the committed one; frame times come only from `game_outputs(timing=True)`.

**Left as is (not reachable on this source)**

- On the old porter shapes (no bench hold), FP-10 still turns BenchMorning.json's per-stop `meanMs` into wall seconds for its spawn-timed leave. That record carries no contention flag. It is used only to disprove, through min(Ice cart film time, wall), and the round-11 source has the bench hold, so it is not read.
- `porter_state_writes` does not see `this->X =` writes. The outside-porter pin covers them.

**Merge of a233e44 (main 12ca28f's procedural steam)**

- `TidePcm::Synthesize` in Source/Torrid/TideAudio.cpp adds five statements that write memory by address. I read them by hand. There are four `FMemory::Memcpy` calls into Out's RIFF header, at offsets 0, 4, 8 and 40 (4, 4, 32 and 4 bytes, all below HeaderBytes 44). The fifth is an int16 view of Out past the header, written at [2I] and [2I+1] for I < Frames, after `Out.SetNumUninitialized(HeaderBytes + Frames * FrameBytes)`. Every write lands in Out's own buffer, so they are harmless PCM writes. New readings: geometry sites `7bb659fc5faeff57` (126 statements, TideAudio.cpp 12) and memory sites `6607505980df0aaf` (17, TideAudio.cpp 12). The a68737b readings (`b15722287686c1fa` and `33159adb7694532e`, TideAudio.cpp 7) remain accepted for trees that match them exactly, fingerprint and per-file counts.
- **The merged TideAudio.cpp is not a program.** Merge 5a8ebe0 dropped the `}` that closed the drum-loop function after `return Bytes;` (line 396). So Synthesize sits inside that function, and namespace TidePcm never closes: the file has one more `{` than `}`, and it cannot compile. main 12ca28f and 4454043 both balance. The gate now requires every C++ file's braces to balance (comments, strings and characters blanked) before it reads any statement that writes memory by address. So on a233e44, EN-07 stays UNKNOWN: the salt cod is not counted, and the conditional Salt clash remains. SY-09 is "evidence unparseable" with that reason. With the brace put back, EN-07 is PROVED again on the new pins (checked in a scratch tree, and by test).
- CH-11 and SY-06 are UNKNOWN on a233e44 because the Round11 folders' run.json game-input blobs no longer equal the checkout's. That is correct: they need a fresh PC run on the merged source. The binding is unchanged.

**Tests**

There are 7 new tests in two classes.
- `RefuteRound7b` (6):
  - the step-out bound (7, 6, 5 and 0 for four constant sets), and the note says 7;
  - the stage-6 and still-holder blocks must run (if(false), a bare return, a return in a bare block, a do-while);
  - unbalanced braces stop the memory read, and braces in comments, strings and characters do not;
  - the merged steam file unbalanced, which leaves EN-07 not PROVED and SY-09 unparseable;
  - the steam file fixed, which matches the new reading and gives EN-07 PROVED, while an added or moved Memcpy, or a changed cast, matches neither reading;
  - C-style and const casts are memory sites.
- `BindingRefute7` (1): a seated point with body below 0.45 m, cart or ice below 0.22 m, a negative value or a non-number is not safe, and SY-09 is DISPROVED; 0.45, 0.22 and `none` are safe.


## Owner attestation for AU-04 (2026-12-22)

The spend clause of AU-04 has no repository evidence: the provider ledgers are gitignored. On 2026-12-22 22:25Z the owner wrote, in the words they were asked for, "no unapproved spend on Old Chimes". It is recorded in `Docs/Owner/Attestations.json` with where and when it was said. `owner_attestation` accepts only an exact, complete record (obligation, owner `dyl`, the exact words, an ISO time, a non-empty source). Such a record lifts AU-04 from UNKNOWN to TESTED_ONLY, never to PROVED, and never over a routing violation, which still disproves it. ASSUMPTION: the record is the owner's. The gate cannot tell a planted record from a real one, so the source message is named for a human to check. The file sits outside `Docs/AAA/`, because the gate never reads its own folder as evidence. Tests: `OwnerAttestation` (4). The gate reads 15 PROVED, 12 DISPROVED, 8 TESTED_ONLY, 7 UNKNOWN, with 19 failing on this tree. Round 12's evidence doesn't bind here, because 10c323a changed Benchmark.inl after it was built.

## 2026-12-23: round 8, the rolling cart, ground-following porter and heaped salt

Three game commits since round 7 changed code the gate pins. On a9dbfca the gate read CH-12, SY-09 and EN-07 as "evidence unparseable", and FP-10 reported "porter model unread". Round 8 re-reads each change by hand and re-pins it. Earlier pins are kept, so a tree that matches an earlier read is still judged by that read.

Summary before: PROVED 14, DISPROVED 12, TESTED_ONLY 8, UNKNOWN 8, with 20 mandatory obligations failing. After: PROVED 15, DISPROVED 12, TESTED_ONLY 8, UNKNOWN 7, with 19 failing.

**What changed in the source**

- **a8ce6a9 (Porter.inl).** New members PorterCentre and PorterAxis are set in SeatPorter from the same pitch as PorterFrame. A new `PorterGround(X,Y,Yaw)` returns `PorterPlace(X,Y,Yaw,Height(Q)-Height(PorterCentre))`, where Q is the pitch-local (X,Y) on the pitch. PutCart, the seat transform and TendPorter's per-frame transform now use PorterGround. IceLanded still uses PorterPlace with .938. The ice in her hands is now `SetVisibility(Carrying && !Pulling)`, because it rides in the cart bed while she pulls.
- **3ababef (Spindle.inl).** The salt heap in the Kind==0 branch is now a local lambda, SaltHeap: three D.Flare tiers and six small P.Box crystals. It is called in exactly the two places the single D.Flare was: evening Moth side trays (N!=0), and non-Moth trays whose plan says 1 (Good==1). The centre is the same, and the slot N is its only other argument.
- **4352295 (Porter.inl).** ParkCart no longer jumps a shown cart onto its parking pose. If the cart is shown away from (CartX,CartY,0), more than 0.02 m or 0.5 deg off, ParkCart starts a roll (CartRolling, RollFrom, RollYawFrom, RollDone, RollLast). The roll lasts RollLength = max(2, distance/0.8) s. Each call advances it by min(dt, 0.1) s along a SmoothStep lerp of position and yaw. The step is taken (PutCart) only if CartGap from the player and from every resident to the cart at the new pose is at least CartRollClear (0.3 m). Otherwise ParkCart returns and the cart holds where it was. The solid CartBox is added, and PorterParked set, only after the step that ends the roll, at the parked pose. The existing gate, `if(!B||!Stall||!CartClear(*Stall)||!CartWay)return;`, still runs first on every call. RetirePorter (called by SeatPorter) resets CartRolling.
- **10c323a, b3db91f and 6a799a6 (Benchmark.inl, MarketAudio.inl).** These landed after round 7 (5c26fa6), as did 81377fa, which closes the brine drum function in TideAudio.cpp so the braces balance again. None of them breaks a pin: on a9dbfca, before this round, only CH-12, SY-09 and EN-07 were unparseable. The porter outside-statement print is unchanged, because the bench's names (BenchPorterHold and the like) are not porter names. One thing was stale: FP-10's note said the bench releases her "at most BenchPorterLead s of film before the Ice cart stop". 10c323a replaced that rule with `ReleaseAt = Start + BenchTravel + BenchPorterAim - BenchPorterHaul * FilmPerWall`, where FilmPerWall comes from a running average of frame times. The release is still gated by the duck reading or the meter being off, and happens at the latest at the stop. So how early she is released depends on the run's frame times. With short frames she can be released well before the stop. FP-10 now reads that exact line and describes it. With any other release rule it falls back to the old wording. No verdict depends on it.

**What I re-read**

All of Porter.inl's diff since 5c26fa6: PorterGround, PutCart, SeatPorter, ParkCart, RetirePorter and TendPorter's draw block. I also re-read Spindle.inl's Kind==0 branch and the rest of DressPitch, and Benchmark.inl's release.

- **PorterGround.** It hands X, Y and Yaw to PorterPlace unchanged. PorterPlace turns Z(X,Y,H) (Z is FVector) by PorterFrame, which SeatPorter builds from a pure yaw rotator and a move. So H moves her and the cart only along the pitch's up axis. Every pitch-local X, Y and Yaw that the sweeps, the gaps and the overlap counter read is still the drawn one. The model holds.
- **The hidden carried ice.** Hiding the ice only removes drawn geometry. The sweeps (PorterBodyGap on Pose.Carries) and the overlap counter still reckon the ice wherever she would carry it. That is conservative, so the model holds.
- **SaltHeap.** It draws only through D.Flare and P.Box at literal heights. It writes only its own locals, calls no Stock, touches no Exhibits, changes no basis, Alt, Contour or phase, and has no return. Every heap at slot N is the same drawing, at the Moth pitch and at every other pitch. stock_plan()'s "salt heap" label still names one thing, and moth_plans() is unchanged. The model holds.
- **The roll.** It changes what SY-09 reasons about. The cart is now drawn at intermediate poses after stage 1, and it is not solid until it is parked. The model is extended below. The old ParkCart read cannot be reused.

**Re-pins (old -> new)**

- `PORTER_FILE_PINS_R8` (the round-14 read), chosen by `porter_pins` when Porter.inl defines `PorterGround` (`porter_read_r8`).
  - "Porter.inl (walk-check loops and constants aside)": 6df7740f48a6ecbc -> a0123c6a6a4fec27.
  - "Porter.inl constants no model reads": 2ad2dfa684aa1ebf -> 6e024bc57935642a. The only change is the new `CartRollClear=.3`, which is pinned by value. SY-09's roll read also reads it.
  - "porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl": a23b12541da15ed8, unchanged. It is now printed with `_PORTER_NAMES_R8`, which adds CartRolling, CartRollClear, RollFrom, RollYawFrom, RollDone, RollLength and RollLast. The round-6 names did not match these, so an outside `CartRolling=false;` would have changed no pin. No file outside Porter.inl names them today, so the print is the same.
  - Exchange.inl 6750212f087700b9, PorterBlock.inl 64d3c00ce8dd4f1f, TendMoth 6a3a1512926011b2 and MothPitch 6fcec681541bc60b are unchanged.
  - `PORTER_FILE_PINS_R7` and older are kept, and still judge trees of their own shape.
- `PLAN_CODE_R8`: branch 0 (salt fish) 87e949e1b34f97a0 -> 6bda391fe675650a. Branches 1 to 3 are PLAN_CODE's. Both PLAN_CODE and PLAN_CODE_R8 select the Plans-table model.
- `COD_PINS["DressPitch"]`: d660ab7304309b7d, plus e74e93040afcaa9b, which is the same DressPitch with SaltHeap. Without this second print, EN-07 came out UNKNOWN on the salt cod (not counted, so the Moth-evening clash with order 6 came back) rather than PROVED.

**Model changes**

- **Shared (`porter_model_r6`, `ground_r8`).** On the round-14 shape, TEND_SCHEDULE_R6's transform and SeatPorter's seat transform are read with PorterGround in place of PorterPlace. PorterGround's body must be exactly `constVQ=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;returnPorterPlace(X,Y,Yaw,Height(Q)-Height(PorterCentre));`. PorterPlace must be the e22c58a text, defined once. SeatPorter must build PorterFrame from a yaw-only rotator and set PorterCentre and PorterAxis from the same Stall, and PorterFrame must be set nowhere else. Under Source/, PorterCentre and PorterAxis must be written only as read. The model carries `ground: True`.
- **SY-09 (`cart_roll_r8`).** ParkCart is read exactly (`ROLL_R8`, comments blanked, whitespace removed). Its five numbers are taken from the text: 0.02 m, 0.5 deg, 2 s, 0.8 m/s and 0.1 s. PutCart is read exactly (`PUT_CART_R8`): PorterGround(X,Y,Yaw), with CartAt and CartYaw set to the drawn pose. With the source texts, three more things must hold:
  - The cart is put only at the five places read: hidden at seating, seated, the roll pose, parked, and pulled.
  - The roll's state is written only as read (`ROLL_WRITES_R8`).
  - `Solid.Add(CartBox(` appears once under Source/, in ParkCart.

  On top of the round-7 checks, SY-09 also requires CartRollClear >= the overlap counter's player padding (0.22 m).

  What is proved by code read: every pose the cart is drawn at on its roll was tested with CartGap against the player's place that frame and against every resident's. CartGap is the footprint DrawCart lies inside, as checked since round 6. Each tested pose was at least 0.3 m clear, more than the 0.22 m padding, so a player who stands still is never inside a drawn roll pose. A step that is held leaves the cart where it was, shown and not solid. The solid is added only after the step to the parked pose, or with no roll at all at the parked place, and CartClear (0.45 m) and CartWay still gate that.

  The still-player simulation still models (A) the parked pose and (B) the cart left where she let it go. The poses between are covered by the code's own test, not simulated. This is stated in the note, with what it does not cover:
  - The test is of each drawn pose, not of the path between two. They are at most 0.12 m and 6.75 deg apart, from SmoothStep's slope of 1.5.
  - A moving player can walk into the shown, non-solid cart, as before.
  - A roll held for good leaves the cart unparked.

  The missing item for after she leaves now reads "a cart left unparked, or held mid-roll, on the walk after she has gone". ParkCart keeps rolling the cart after she has left, while TendPorter returns before its overlap counter (`AFTER_LEAVE_R8`).
- **CH-12.** The note adds that round 14 draws her at the ground's height, so the positions read are the ones drawn, and that the cart now rolls after stage 1 begins, which moves no stage. The read name is "the round-14 tip".
- **EN-07.** No model change.

**Per-obligation flip list (a9dbfca, before -> after)**

- EN-07: UNKNOWN (evidence unparseable: PLAN_CODE[0]) -> PROVED. This is the round-7 proof on the new pins, with the salt cod counted: Moth evening is ('salt heap', 'S02+salt cod', 'salt heap'), and there is no same-trade clash.
- CH-12: UNKNOWN (evidence unparseable: TendPorter transcription) -> UNKNOWN, for stated reasons. The code is read ("code as read on the round-14 tip True"), the stage order 0..6 is proved, and the largest position jump is 0.00 m. Two items are missing:
  - A bound morning-run log. The Round11 folders were built at 842c506 and no longer bind, because Porter.inl changed.
  - A walk check that samples the stage 1 and 5 positions. This was already missing in round 7.
- SY-09: UNKNOWN (evidence unparseable: Porter.inl pins) -> UNKNOWN, for stated reasons. The model reads the roll, and finds 0 still-player places reached by her, the ice, the pulled cart, the parked cart, the midday cart or her first frame. Four items are missing:
  - A bound block test of this source. Round11's no longer binds.
  - The trap check on all four sides.
  - The CartWay re-check on a LOD change.
  - The cart left unparked or mid-roll after she has gone.
- FP-10: DISPROVED -> DISPROVED, for the film-sha clauses. The porter model is now read, so "porter model unread" is gone from the measured text, and the note describes the 10c323a release.
- No other obligation's verdict, measured text or missing list changed.

**Tests**

The fixtures use R8_COMMIT (a9dbfca). There are 15 new tests in two classes.

- `RefuteRound8` (14):
  - The round-14 model and roll numbers.
  - CH-12 and SY-09 parse it.
  - FP-10 reads the model and the aimed release, and does not claim it for another rule.
  - EN-07 is PROVED with the heaped salt.
  - Three salt-heap edits leave EN-07 UNKNOWN: a casting in the heap, no heap at the other pitches, and a heap that differs by pitch.
  - A pen write before the tail leaves the cod uncounted.
  - Eight roll breaks fail `cart_roll_r8` without the pins, and none passes SY-09 even with the pins bypassed: no hold, the player not tested, the residents not tested, the step drawn before the test, the solid at the roll's start, the solid on each step, a halved gap, and no CartClear.
  - CartRollClear below the padding is refused.
  - An outside write of the roll's state unpins (the round-6 names would miss it), and so does a second solid or PutCart elsewhere.
  - Four PorterGround and draw edits fail the model with the pins bypassed: moved along the row, turned, a tilted frame, and the ice shown while pulling. PorterCentre written elsewhere also fails.
  - A Porter.inl without PorterGround is judged by the round-11 read.
- `Round8Verdicts` (1): the recorded verdicts on the R8_COMMIT files. These are round 7's, plus AU-04 TESTED_ONLY from the owner's record.

The suite has 342 tests.

## 2026-12-23: round 9, the rain score merge and round 14's block test

Since round 8 (370a3e0) the fix line merged main 20b769d, the rain score "The Measure of Rain" (6abd9dc, then 3584aa2 kept one `float ScoreDuck` in TideAudio.h), recorded round 13, 13b and 14 runs, and changed Tools/run_manifest.py's watcher (1f9d073). On d5d6cd4 the unchanged gate read EN-07 UNKNOWN and SY-09 "evidence unparseable". Round 9 reads the merged audio by hand and re-pins it. Earlier readings are kept, so a tree that matches one of them is still judged by it.

Summary on 370a3e0 (round 8): PROVED 15, DISPROVED 12, TESTED_ONLY 8, UNKNOWN 7, 19 failing. On d5d6cd4 before this round: 14, 10, 10, 8, 18 failing. After: PROVED 15, DISPROVED 10, TESTED_ONLY 10, UNKNOWN 7, with 17 failing: CH-02a, CH-04, CH-08, CH-11, CH-12, CH-14, EN-10, SY-06, SY-09, FP-02, FP-04, FP-05, FP-07, FP-08, FP-10, FP-21, FP-14.

**What changed in the source**

- New Source/Torrid/RainScore.h: a five-stem player over RainScore.bank (Content, not in git). The game thread packs the scene into one `std::atomic<uint32_t>`; the audio render thread arranges and mixes.
- TideAudio.cpp: FTideOrchestra (the bank, the player, trace counters) feeds a USoundWaveProcedural. StartScore starts it unless `-LegacyScore` or the bank fails to open. With it on, Mix hands the scene (area, flight, dialogue, speech, call, quiet, finale, ScoreDuck) to the player and returns, and SetLocation returns before StartLoop. SetLocation's same-area return now also needs `!Rooms.IsEmpty()`. SetQuiet takes a conversation flag; trial calls duck the score.
- TideAudio.h: the orchestra members and `SetQuiet(bool, bool = false)`. Tide.cpp passes the conversation flag.

**Why EN-07 was UNKNOWN**

Not DressPitch or COD_PINS: Spindle.inl did not change, and DressPitch, SpindleRows, FPen and FBatch print as round 8 read them. The salt cod's pen path also pins every statement in Source/ that can change pen geometry or write memory by address (`require_geometry_sites`). The merge added three, so the cod was not counted, and the Moth evening goods ('salt heap', 'S02', 'salt heap') equalled salt-fish order 6's plan: the conditional clash came back. With the new reading the cod is counted and EN-07 is PROVED again, as in round 8.

**The three new sites, read by hand (and what the scan does not match)**

- RainScore.h `WordAt`: `std::memcpy(&Value, Data, 4)` writes the 4 bytes of a local `uint32_t`.
- RainScore.h `Player::MixTrack`: `std::memcpy(Pair, Data+4*F, 4)` writes a local `int16_t Pair[2]`.
- TideAudio.cpp `FTideOrchestra::Fill`: `reinterpret_cast<const uint8*>(Buffer)` is a read-only view of the local `int16 Buffer[2048]`, passed to QueueAudio for Count*4 bytes with Count <= 1024.
- The reads behind them stay in the bank. `Player::Open` refuses a bank unless the directory numbers its blocks 1..Pages in order and Pages pages fill the payload between the 12-byte header and the directory exactly. So each page read (Block-1)*Page+Within, F < Page-Within, is inside the payload, and a directory index Index+(Cursor/Page)*Desks+D stays inside its track's entries because Cursor < Frames.
- Writes the lexical scan does not match, read too: Render writes Frames*2 int16 to Output (Fill passes Count <= 1024 into Buffer[2048]); MixTrack adds into the local `float Stereo[128]`, at most 64 frames, advancing Out by 2*N; Arrange indexes Places[Area] with Area < 6, Waves[Flight-1] with a two-bit Flight of 1..3, and Music[C], Stem[D] below Count and Desks. Every write lands in a local, in FTideOrchestra (kept alive by the wave's lambda) or in UTideAudio's new members. None reaches porter, cart, collision or pen state. The pin still cannot see a future plain pointer write; EN-07's note already says so ("memory writes the lexical scan cannot recognise").

**Re-pins (old -> new)**

- `MEMORY_SITES_RAIN`: 6607505980df0aaf (17 statements, TideAudio.cpp 12) -> 64ef3b57daa79ece (20; RainScore.h 2, TideAudio.cpp 13).
- `GEOMETRY_SITES_RAIN`: 7bb659fc5faeff57 (126) -> 4ef85d6f3a43e6cc (129; RainScore.h 2, TideAudio.cpp 13).
- The a233e44 and a68737b readings stay accepted, each by its exact fingerprint and per-file counts. No other pin moved: the porter pins (Porter.inl, PorterBlock.inl, Exchange.inl, the outside print), PLAN_CODE_R8 and COD_PINS print as round 8 read them.

**SY-09**

- From "evidence unparseable" to UNKNOWN for stated reasons. The model and the still-player simulation are round 8's (0 places reached).
- Round14/PorterBlock.log is bound: built at 3584aa2, whose 125 game inputs equal d5d6cd4's blob for blob. It is one whole round-11-format run of all 8 Known points, begin sha the run's commit. It is safe: overlaps 0 at every point, nearest body 0.570 m, cart 0.301 m, ice 0.430 m. Every point left: 7 at her lane end, point 5 off it. None gave up or left short; most held 9.4 s. Its run.json says contended True only because of an idle UnrealEditor; the block test is not timing evidence, so that changes nothing.
- The held roll round 8 listed as not covered: at 03:45:04Z (point 3, -3.3, 1.85) the cart began a 3.32 m roll and no "parked after rolling" line followed before the point ended (parked=0, cart= 0.301 m, overlaps 0). The gate now reads this from the log (`rolls`, `roll_held` per point; `held_roll_note`) and puts it in SY-09's note. The log cannot say whether CartRollClear or the CartClear/CartWay gate held it. It shows that the case happens and that the point stayed safe while she was there. It is not a test of the player standing inside that cart after she has gone, so that item stays missing.
- Missing, three items: the trap check on all four sides (the cart parked only at points west and north of CartBox; trap shown 0); the CartWay re-check on a LOD change (code item, unchanged); a block test that stands the player inside a cart left unparked or held mid-roll after she has gone (code item, unchanged).

**Per-obligation flips**

Against round 8's result (370a3e0):
- SY-07: DISPROVED -> TESTED_ONLY. AU-03: DISPROVED -> TESTED_ONLY. This is why DISPROVED fell from 12 to 10. Both read the committed Docs/Spindle/Bench*.json records (no Bench folder is bound). The three Chimes records were replaced by round 13b's packaged benches (fd507d2, 4dfd274, d3ecebe; module 8e910a7f, a package built from 24bf1fc). Round 8's counterexamples were in the 5abdae9 package's records (module 0a2731fb): Skyline stand false and Instruments 'room street' in all three phases. The new records hold every stand (54/54) and the room at every market stop. BenchMorning.json is now round 14pre's editor Morning (77339a7, module e508a252); Midday and Evening are round 12's (7e14bf70). The flip is the gate's rule applied to newer records, not a change of rule, so I kept it. None of these records was built from d5d6cd4: they are TESTED_ONLY on earlier builds, and FP-21 stays DISPROVED for exactly that (records from other modules).
- EN-07: PROVED -> UNKNOWN (d5d6cd4, before) -> PROVED (after). The reason is above.
- SY-09: UNKNOWN -> "evidence unparseable" -> UNKNOWN. The block-test item is closed; three items remain.
- No other verdict changed. Measured text that changed without a flip: AU-01 recorded starts (17/17, 9/9, 8/8 from the new records; its source lines moved in TideAudio.cpp); AU-08 source lines moved, and a note on the orchestra (below); FP-04 residency from the new records; FP-10 now counts 24 history mismatches for release spindle-2, the latest at 77339a74; CH-12's missing item names the Round14 block log as not a morning (it re-seats her for every point); CH-08, CH-11, SY-06 and FP-05 count more unbound run folders.

**FP-21's printed modules**

`fp21` printed one module per build with `next(iter(set))`. With two editor modules (e508a252 and 7e14bf70), the printed one depended on Python's string hash seed: the saved round-14 output said 7e14bf70, a rerun said e508a252. It now prints all of them, sorted: `editor:7e14bf70/e508a252`. The verdict was always DISPROVED.

**Audio after the merge (AU-01, AU-03, AU-08, the duck)**

- AU-01, AU-03 and AU-08 read the merged TideAudio.cpp. AU-08 stays PROVED on the bSameSong guard. A new note, read only when the code has exactly this shape: with the orchestra, SetLocation starts no loop, and the player keeps one cue (Streets) for every area but the vault, so the street-to-Old-Chimes crossing changes desk levels and restarts nothing.
- The duck: DuckScore still sets ScoreDuck (clamped to 0..1). With the orchestra it reaches the player as the bus's LocalGain, without the location's Level that ScoreLevel applied to the loops. So every committed duck margin (rounds 10 to 14pre) was measured against the old location loops, none against the score that now plays. The run-folder report now says which: "against the orchestra score" only when the log has "TORRID SCORE orchestra online". No bench log has that line. Margins against the merged score need new benches (Morning, Midday, Evening) on 3584aa2 or later, and CH-11 and SY-06 need a new unswitched market day. No deterministic AU obligation has a dB threshold; AU-07 is the owner's.

**Run folders and the watcher**

- Tools/run_manifest.py (1f9d073) now watches Torrid*.exe too. It leaves out of 'contended' a watched process that used less than 1 CPU-second while watched, recording idle and cpuSeconds per entry in each invocation's contention 'others'. No test in the repository pins run_manifest.py's behaviour (none of Tools/test_*.py imports it). The gate reads 'contended' false as the only way into frame times, and no verdict uses frame times. Round 9 holds the record to the watcher's own rule (`contended_run`): a run is contended unless 'contended' is false, no path segment says Contended, no invocation says contended, and every other process an invocation lists is marked idle with a measured cpuSeconds of at least 0 and below its threshold, capped at 1 s. A record from before 1f9d073 that lists any other process stays contended. This is stricter, not looser. No folder bound today is uncontended, so nothing changes on this tree.
- Round14/Stopped/Round14Day (stopped after about 2 minutes) binds: built at 65e8ffd, inputs equal. It counts for nothing. Removing the folder changes no verdict or measured text, only the "N more" counts in four missing lists, because it holds no 480 s span, no porter seating and no bench. I did not add a rule that drops stopped folders, since a stopped run can still hold a counterexample. The run-folder report now prints the runner's own status for every folder whose invocation did not end "ok", so it reads "runner status failed (exit 4294967295): checks failed: ...". Round14pre is history built before the merge and does not bind (RainScore.h was added since).

**Tests**

The fixtures use R9_COMMIT (d5d6cd4). There are 11 new tests in three classes.
- `RefuteRound9` (9):
  - The rain reading is accepted, with exactly the three statements; EN-07 is PROVED with the cod; SY-09 parses.
  - Six refuters fail both pins, leave EN-07 not PROVED and SY-09 unparseable: WordAt copying 8 bytes; a PCM pair copied over the bus ramp; Fill writing through a non-const view; Render clearing more than its output; a C-style cast write into the bank; a second WordAt copy.
  - The reading needs its own per-file counts, and the old counts with the new statements are refused.
  - The held roll read from round 14's log: point 3 only; an unsafe log shows nothing; a parked line after the roll means it was not held.
  - `contended_run`: idle entries pass; a missing idle, a cpuSeconds of None, 1.0, -1 or a bool, a claimed 5 s threshold, an invocation or top level saying contended, and a Contended segment all count as contended.
  - The duck margin names its score.
  - The report gives the stopped day's runner status.
  - AU-08's orchestra note, and its absence on R8 and on a cue-per-area edit.
  - FP-21 prints every module.
- `BindingRound9` (1): round 14's block log bound in a git tree. SY-09 stays UNKNOWN with the held roll in its note; the block-test item is gone and the after-she-has-gone item stays.
- `Round9Verdicts` (1): the recorded verdicts on the R9_COMMIT files. These are round 8's, with SY-07 and AU-03 TESTED_ONLY.

The suite has 353 tests.

## 2026-12-23: round 10, the solid rolling cart and the re-read ways

Since round 9 (673fd39) one game commit changed code the gate pins: b56a353 (Porter.inl only), merged into the fix line at 4c2bcc9. It was made to close two of SY-09's open items from round 9. It has not been compiled or run. On 4c2bcc9 the round-9 gate read SY-09 as "evidence unparseable" (Porter.inl's print moved) and CH-12 as "code as read on the round-14 tip False". Round 10 re-reads the change by hand and re-pins it. Round 8's read is kept, so a tree without TendCartWay is still judged by it.

Summary before (4c2bcc9, round-9 gate): PROVED 15, DISPROVED 10, TESTED_ONLY 10, UNKNOWN 7, 17 failing. After: the same counts and the same 17 failing (CH-02a, CH-04, CH-08, CH-11, CH-12, CH-14, EN-10, SY-06, SY-09, FP-02, FP-04, FP-05, FP-07, FP-08, FP-10, FP-21, FP-14). No verdict flips.

**What changed in the source (b56a353)**

- **The cart is solid where it is drawn while it rolls.** Each applied roll step that does not end the roll draws the cart (PutCart), then calls DropRollSolid, which removes from block (-12,4)'s Solid every entry equal field for field (SameSolid, exact float equality) to RollSolid. It then builds StepBox = CartBoxAt(*Stall, RollAt, RollYaw), the drawn footprint padded 0.22 m on both axes. If CartLeavesWayAt(StepBox, false) holds, StepBox is added and stored in RollSolid/RollSolidOn. Otherwise that step is passable. Steps are still taken only when CartGap from the player and every resident is at least CartRollClear (0.3 m). At the end of the roll the transient solid is dropped, the parked CartBox is added, and CartSign is recorded. RetirePorter drops the transient solid too and zeroes CartSign.
- **CartLeavesWayAt.** CartLeavesWay(Stall) is now CartLeavesWayAt(CartBox(Stall), true). Room gates the CartRoom fill. The roll's own solid (IsRollSolid) is left out of Near. CartBox is now CartBoxAt at (CartX, CartY, 0). That is round 8's box bit for bit, because GetRotated(0) turns by cos 1 and sin 0.
- **TendCartWay.** TendPorter calls it every frame the cart exists, after ParkCart and before her walk. CartNearSign hashes (HashCombine of GetTypeHash of Mid, X and Half) the LOD 1+ solids within CartLeavesWayAt's Near reach of the parked CartBox. The roll's solid and the parked CartBox are left out. When the hash changes, an unparked cart gets CartWay = -1, so CartClear reads it again before parking. A parked cart whose CartBox now fails CartLeavesWayAt(CartBox, false) gets CartWay = 0, its solid is removed, and a warning is logged. The first reading (CartSign == 0) only records.

**What I re-read, and what holds**

- ParkCart, PutCart, CartBox, CartBoxAt, SameSolid, IsRollSolid, DropRollSolid, CartNearSign, TendCartWay, CartLeavesWay, CartLeavesWayAt, RetirePorter, TendPorter's head, SeatPorter, and Borough.cpp's Stream, Allowed and Step.
- At most one cart solid stands at a time, and it stands where the cart is drawn. A held step returns before PutCart and before the drop, so a held roll keeps the solid of the pose it is drawn at. The only path that adds StepBox drops the previous one first. The end of the roll drops it before adding CartBox, and RetirePorter drops it. A Moth block rebuilt at another LOD is a new FBrick with a new mesh: SeatPorter sees `PorterStand != B->Mesh` and re-seats her (RetirePorter), so no stale RollSolidOn survives a rebuild that matters, and DropRollSolid on the new block removes nothing.
- The transient solid is the footprint CartGap tests, padded 0.22 m. CartBoxAt turns the offset and the axis by Yaw exactly as PorterRectGap does.
- The way check of a roll step is a fresh full scan. It runs against the solids without the transient one, and the parked CartBox is not yet present.
- For the parked cart, CartNearSign covers exactly the solids that CartLeavesWayAt's Near filter reads. Both use the same reach and LOD >= 1.

**What it adds, or does not cover (stated in SY-09)**

1. **The corner.** CartRollClear 0.3 m is a Euclidean gap from the footprint. The solid is the footprint padded 0.22 m along each of its axes, so its corners reach 0.22·√2 = 0.311 m. A step can be taken with a still player inside the new solid at a corner, within 0.22 m on both axes and at least 0.3 m away (for example 0.215 m and 0.215 m, Euclidean 0.304 m). So b56a353's own premise, "the player is outside the new solid", is false there. The overlap counter (Euclidean, 0.22 m) does not count it, and Step lets the player out by any sub-step that ends outside. But Allowed() refuses their point while that solid stands. A block-test point that ends there logs stand=0 and BlockExits returns 0, so the point logs trapped=1 and the gate reads DISPROVED from a bound log. New missing item CORNER_R10, computed from the read numbers: it goes away when CartRollClear >= pad·√2.
2. **The parked re-check is not the parking test.** TendCartWay calls CartLeavesWayAt(CartBox, false) while the parked CartBox is still in the Moth block's Solid, and CartLeavesWayAt leaves out only the roll's solid. So the cart's own solid is among the solids it tests against. The box's -X and -Y edges fall exactly on the 128 x 156 grid, because CartMargin 2.5 is 50 CartCell, so cell 50 sits at L = -Half. Whether a cell on those edges is "inside" the self-solid then depends on the rounding of Stall.Axis. A free cell beside the box that is marked solid drops out of the ring of cells that must stay connected. I replayed the grid in Python doubles with these numbers, for random axes and centres near block (-12,4). It marked 1 to 75 of the 160 ring cells solid. For some axes it marked every one of the 54 west-edge cells, and up to 27 south-edge cells. A side with no ring cells is not checked, so a way the cart closes on that side is not seen. This cuts both ways. A spurious failure takes the solid away, which is safe. A missed closure keeps it, which is unsafe. Whether the real Moth stall's axis does this is not knowable without its floats. It goes in TRAP_CODE_R10.
3. **The transient solid of a held roll is never re-checked.** The signature reads the parking place only, and an unparked cart only has CartWay reset. A held mid-roll solid can stand up to about 3 m from the parking place, and nothing tests it again when the solids round it change. Also in TRAP_CODE_R10.
4. **The roll step skips the CartRoom pass.** A transient solid can leave the player a way narrower than CartWide (CartFreesPlayer is asked only before parking). This narrows the way but does not trap.
5. **CartSign 0.** Zero means both "not yet read" and an empty neighbourhood. A change through an empty set is read as a first reading and re-checks nothing. The Moth block's own counters and posts are near the place, and a Moth rebuild re-seats her, so the set should not empty while she is seated. The gate cannot check that without runtime solids.
6. **Hash collision.** A change that hashes the same is missed, about 1 in 2^32 per change. Order-only changes, such as a re-ordered TMap iteration, give spurious re-reads, which are harmless.
7. **Once CartWay is 0 after parking, the solid is never put back.** The cart stays shown and passable for the seating. That is safe.
8. **Cost.** CartNearSign walks every solid of every LOD 1+ block each frame the cart exists, with no per-block distance cut. Allowed() has one (156 m). Each applied roll step now runs a whole CartLeavesWayAt: 128 x 156 = 19,968 cells, each tested against every Near solid, plus a flood, with five TArray allocations. That happens once a frame for the length of a roll (2 to about 4 s), where round 8 ran it once a seating. It is bounded but heavy, and it happens during the Morning bench film.

**Round 9's three missing SY-09 items**

- **The CartWay re-check on a LOD change:** addressed by code (TendCartWay), but not closed. It stays as TRAP_CODE_R10, for items 2 and 3 above.
- **The trap check on all four sides:** still needs run evidence. Round 14's block test is to add points east and south of the parked cart, and none is bound. The trap line also now covers a held roll's transient solid, because BlockExits reads Allowed().
- **The cart left unparked or held mid-roll after she has gone:** still needs run evidence, reworded as AFTER_LEAVE_R10. A cart held mid-roll is now solid if that step passed the way check, so a moving player cannot walk into it. A cart never rolled (left where she let it go) is never solid. TendPorter still returns before the overlap counter at stage 6.
- **The block-test item is open again.** Round14/PorterBlock.log was built at 3584aa2, and Porter.inl differs on this tree, so it no longer binds.

**Code review of b56a353 (not fixed here; Source/ is not changed)**

- **Compile error.** Porter.inl:519 `bool CartLeavesWayAt(const FObstacle& Box,bool Room)`: the parameter `Room` shadows the member `FInside Room` of FRun (Borough.cpp:965). Porter.inl is included inside FRun through SpindleRun.inl, which Borough.cpp:992 includes. Both targets use BuildSettingsVersion.Latest, whose default makes shadowing an error (C4458). No other FRun method in the tree has a parameter named like an FRun member.
- **Logic.** Porter.inl:476 (TendCartWay) runs the parked re-check with the cart's own solid in Near, because Porter.inl:524 excludes only IsRollSolid (item 2).
- **Logic.** Porter.inl:563 CartRollClear 0.3 < 0.311 against the square-padded StepBox added at Porter.inl:596 (item 1).
- **Per-frame cost.** Porter.inl:461 is a full solid scan each frame. Porter.inl:596 runs a full grid per applied roll step (item 8). Neither is unbounded.

**Re-pins (old -> new)**

- `PORTER_FILE_PINS_R10`, chosen by `porter_pins` when Porter.inl defines TendCartWay (`porter_read_r10`):
  - "Porter.inl (walk-check loops and constants aside)": a0123c6a6a4fec27 -> f15c65bbe957a744.
  - "porter state and calls outside ...": a23b12541da15ed8, unchanged. It is now printed with `_PORTER_NAMES_R10`, which adds RollSolidOn, RollSolid, CartSign, CartNearSign, TendCartWay, DropRollSolid, CartLeavesWayAt, CartBoxAt, IsRollSolid and SameSolid. The round-8 names match none of these, so an outside `RollSolidOn=false;` changed no pin. No file outside Porter.inl names them today.
  - The constants print 6e024bc57935642a and the other pieces are unchanged. `PORTER_FILE_PINS_R8` and older are kept.
- New exact reads (`cart_roll_r10`):
  - ROLL_R10 is ROLL_R8 with the step and end rewritten.
  - PutCart is round 8's.
  - SOLID_PIECES_R10 holds CartBox, SameSolid, IsRollSolid, DropRollSolid, CartNearSign, TendCartWay and CartLeavesWay, exactly.
  - CartBoxAt is read with its two pads, which must be equal. SY-09 also requires the pad to equal the overlap counter's 0.22 m.
  - CartLeavesWayAt is pinned by its flattened print 0bb1756d140a9b5a (`LEAVES_WAY_AT_R10`).
  - RetirePorter must contain `DropRollSolid();...CartWay=-1;CartRoom.Reset();CartSign=0;`.
  - TendPorter's head must call TendCartWay right after ParkCart.
  - With the source texts:
    - round 8's puts and roll writes;
    - RollSolidOn, RollSolid, CartSign and CartWay written only as read (`SOLID_WRITES_R10`);
    - `Solid.Add(CartBox(` once;
    - each new name a fixed number of times under Source/ (`SOLID_NAMES_R10`, which includes `.RemoveAll(` 2 and `Solid.Add(StepBox)` 1).

**Per-obligation changes (4c2bcc9, before -> after)**

- SY-09: UNKNOWN ("evidence unparseable: porter code as read on the round-14 tip") -> UNKNOWN, for stated reasons. Against round 9 (673fd39), still UNKNOWN. The model reads the solid roll, and the still-player simulation still finds 0 places reached. The missing list now holds:
  - a bound block test of this source (re-opened, because Round14 no longer binds);
  - trapping by test on each side;
  - TRAP_CODE_R10, replacing TRAP_CODE_R6;
  - CORNER_R10 (new);
  - AFTER_LEAVE_R10, replacing AFTER_LEAVE_R8.

  The note describes items 1 to 8.
- CH-12: UNKNOWN -> UNKNOWN. The measured text now reads "code as read on the round-14 solid-cart tip (b56a353) True" (it was False), and the "gate re-read" missing item is gone. The note adds that the solid roll and TendCartWay write neither her stage, nor her clock, nor her pose.
- No other obligation's verdict, measured text or missing list changed.

**Tests**

The fixtures use R10_COMMIT (4c2bcc9). There are 11 new tests in three classes.

- `RefuteRound10` (9):
  - The model and the solid roll's numbers. Round 8's exact roll read refuses b56a353's ParkCart.
  - SY-09 states the solid roll and its gaps.
  - CH-12 parses.
  - 16 `SOLID_BREAKS` fail the read without the pins, and none passes SY-09 even with the pins bypassed:
    - a solid without the way check;
    - the previous solid kept;
    - the transient solid kept at the end;
    - a solid where the cart is not drawn;
    - a solid before the step test;
    - TendCartWay that never re-reads;
    - a parked re-check that keeps the solid;
    - a parked re-check that never runs;
    - no signature at parking;
    - a blind signature;
    - the roll's solid tested against itself;
    - a roll step that writes CartRoom;
    - unequal pads;
    - RetirePorter that keeps the solid;
    - DropRollSolid that keeps its flag;
    - no TendCartWay call.
  - The corner item follows the numbers: gone at 0.32 m, kept at 0.31 m. A 0.1 m pad is refused.
  - Outside writes and calls of the solid's state unpin. The round-8 names would miss them.
  - A second StepBox solid, a second RemoveAll or a second TendCartWay call is refused.
  - A Porter.inl without TendCartWay is judged by round 8's read, and round 8's tree is still read as round 8 read it.
- `BindingRound10` (1): round 14's block log re-bound to this source. Its held-roll note says the cart may be solid where it stood, and the after-she-has-gone item stays missing.
- `Round10Verdicts` (1): the recorded verdicts on the R10_COMMIT files, which are round 9's.

The suite has 364 tests.

## 2026-12-23: round 11, the held roll, the re-read ways and round 14's block test on 0c2b142

Since round 10 (d01293e) three game commits changed Porter.inl: cdaf43d, e19a818 (a comment) and 0c2b142, merged at e54e1a3 and on the fix line at 6a26a0b. The round-14 runs Round14Block (block test, 10 points) and Round14Day (600 s market day) were recorded on that source. Round14/BlockE19 and Round14/Stopped/Round14Day-e19a818 are kept as history of the e19a818 build. On 6a26a0b the round-10 gate read SY-09 as "evidence unparseable" (Porter.inl's print and the constants print moved) and CH-12's code read as False. Round 11 re-reads the change by hand and re-pins it. Round 10's read is kept, so a tree of b56a353's shape (TendCartWay without CartSignRead) is still judged by it.

Summary on d01293e's own tree (round 10): PROVED 15, DISPROVED 10, TESTED_ONLY 10, UNKNOWN 7, 17 failing. On 6a26a0b with the round-10 gate (before): PROVED 15, DISPROVED 10, TESTED_ONLY 12, UNKNOWN 5, 15 failing: CH-02a, CH-04, CH-08, CH-12, CH-14, EN-10, SY-09, FP-02, FP-04, FP-05, FP-07, FP-08, FP-10, FP-21, FP-14. After: the same counts and the same 15 failing. No verdict flips in this round's code.

**Flips since round 10 that came from the evidence, not from this round's code**

- CH-11: UNKNOWN -> TESTED_ONLY. SY-06: UNKNOWN -> TESTED_ONLY. Round14Day (commit 255f869, whose 125 game inputs equal 6a26a0b's blob for blob) is a bound unswitched day: the phase turns at 240 s and 480 s with 'MOTH market' logged, and only (-12,4), (-12,3), (-11,3) retire. The run is contended (a stuck foreign UnrealEditor, about one core). That does not matter here: the turns are on the wall clock, and neither check reads frame times. The round-10 gate already gives both on this tree.

**What changed in the source (read by hand, Porter.inl)**

- CartLeavesWayAt's parameter is now FillRoom, so it no longer hides FRun::Room (round 10's compile error is gone).
- CartLeavesWayAt's Near list (Porter.inl:533) and CartNearSign (Porter.inl:458) leave out the roll's own solid (IsRollSolid) and any solid equal field for field to the box being tested (SameSolid). Both read only the LOD 1+ blocks whose Site is within 156 m of the box's centre (`<=156*156`), as Allowed() reads those within 156 m of each point (Borough.cpp:1041, `>156*156` skipped).
- `bool CartSignRead` records that the signature has been read: TendCartWay records the first reading by the flag, not by CartSign != 0. ParkCart sets it at parking, and RetirePorter clears it.
- TendCartWay (Porter.inl:469), on a change of the signature, first re-reads a held roll's solid: `if(RollSolidOn && !CartLeavesWayAt(RollSolid,false))` drops it and warns. Then come round 10's unparked branch (CartWay=-1) and parked branch.
- CartRollClear is 0.32 m (Porter.inl:575).
- In ParkCart a step held by CartRollClear now runs `if(RollBlocked){DropRollSolid();return;}` (Porter.inl:602): the transient solid is dropped before it returns.

**What holds (checked by the new read)**

- **Clearance against the padded corner.** CartRollClear 0.32 >= 0.22*sqrt(2) = 0.311. FObstacle::Contains is strict (read exactly). So a step is taken only with a player who stood still at least 0.32 m from the drawn footprint, and that player is outside the solid the step adds. CORNER_R10 is gone from the missing list, and the corner note is replaced by CORNER_OK_R11. The item still follows the numbers: at 0.31 m it comes back.
- **The parked re-check is the parking test.** With the copy of the parked CartBox left out, TendCartWay's CartLeavesWayAt(CartBox,false) reads the same solids as the parking test CartClear ran, without the CartRoom pass. Round 10's TRAP_CODE_R10 first half (the cart tested against its own solid, and the -X/-Y edge cells marked by the stall axis's rounding) no longer applies.
- **The re-check of a held roll excludes the cart's own solid.** CartLeavesWayAt(RollSolid,false) leaves out RollSolid twice (IsRollSolid and SameSolid). So it is the test the step ran after DropRollSolid.
- **CartSign 0** is no longer ambiguous (CartSignRead). Round 10's item 5 is gone.
- **The block cut** is the same number in CartNearSign, CartLeavesWayAt and Allowed(). The read requires that. Round 10's cost item 8 is lighter: blocks beyond 156 m are skipped.

**What it does not cover (stated in SY-09)**

1. **A roll held by ParkCart's first gate keeps its solid.** `if(!B || !Stall || !CartClear(*Stall) || !CartWay)return;` (Porter.inl:581) runs before the RollBlocked drop (Porter.inl:602). A roll held there keeps its last step's solid. That happens when the player is within PorterClear 0.45 m of the parked footprint, or CartFreesPlayer is false, or CartWay is 0. So the claim "the held roll never leaves a solid up" holds only for holds by CartRollClear.
   - For a player who stands still the gate cannot change mid-roll. It passed when the roll began, and Here, CartRoom and CartWay stay as they were unless the signature changes and CartWay is re-read. So in a block test a held roll is passable.
   - A player who walks to within PorterClear of the parked place mid-roll and stands there holds the roll with its solid up. That is the kind of solid that closed her way round the player at e19a818's point 3 (held there by CartRollClear, which 0c2b142 now drops).
   - It is safe in the contract's sense. The solid passed CartLeavesWayAt when it was put down, and the player was at least 0.32 m from it.
   - But it is re-read only when CartNearSign changes, and CartNearSign reads the solids round the parked place, not round the held pose (up to the roll's length away).
   - This is the remaining code item, TRAP_CODE_R11. It replaces TRAP_CODE_R10.
2. **The block cut is by the box's centre; Allowed()'s is by each point.** A block whose site is within the grid's reach (5.06 m) of 156 m could be read by one and not the other. That matters only if one of its solids reaches into the grid, at least 145.9 m from its own site. The gate does not bound that; the note says so.
3. A hash collision (1 in 2^32 a change) and the narrower way a roll step may leave (no CartRoom pass) are unchanged from round 10.

**Round 14's evidence**

- **Round14Block binds.** Built at e54e1a3, game inputs equal 6a26a0b's. It is one whole format-11 run:
  - 10 points: the 8 Known points, plus (-2.35, 0.1) and (-3.3, -1.85) beside the parked cart.
  - Overlaps 0 at every point, nearest body 0.570 m, cart 0.320 m. Every point left: 9 at her lane end, point 5 off it. None gave up. Most held was 13.1 s.
  - Every trap line has trapped=0 with all four exits arrived. The cart parked at points 0, 2, 5, 6, 7 and 9.
  - It is contended (the stuck foreign UnrealEditor). The block test is not timing evidence, so that changes nothing for SY-09. No timing verdict reads it.
- **Round14Day binds** (above). It is contended too, so it is never timing evidence.
- **History that does not bind.** Round14/BlockE19 (50f4851, e19a818's Porter.inl), Round14/Stopped/Round14Day-e19a818 (6fafb10), Round14/Stopped/Round14Day (65e8ffd) and Round14/Block3584 do not bind: "Source/Torrid/Porter.inl differs". They are listed only as unbound folders and counted for nothing. A new test checks this on a sparse clone of 6a26a0b. BlockE19's point 3 is the e19a818 failure: she gave up at stage 4 after 20 s held (0c2b142's comment puts that down to the held roll's solid closing her way round the player).

**SY-09 (decided: still UNKNOWN; it parses again)**

- 6a26a0b, round-10 gate: UNKNOWN ("evidence unparseable"). After: UNKNOWN for stated reasons.
- Closed by bound evidence:
  - **The block-test item.** Round14Block binds, is whole and safe, and every point left.
  - **The after-she-has-gone item** (AFTER_LEAVE_R10). The new `after_leave_seen` reads points from bound live logs where she had left (left=1, stage 1 reached so she had let go), the cart was not parked, it was shown (cart= a distance), and the trap line found the player free (trapped=0, after != 0).
    - Point 3 (-3.3, 1.85): a held roll. The cart began a 3.31 m roll, and no 'parked after rolling' line followed. She left at 08:14:38.9; the point and its trap line ended 2 s later.
    - Points 1, 4 and 8: a cart left where she let it go and never rolled.
    - The note says these are the places run, for 2 s after she left.
    - If either kind is missing, AFTER_LEAVE_R11 names the missing kind.
- Closed by code:
  - CORNER_R10.
  - The parked half of TRAP_CODE_R10.
- Still missing, two items:
  1. **Trapping by test on every side.** The parked points in Round14Block stand west (0, 5, 6, 7), north (0, 2, 5, 6, 7) and south (9) of CartBox (x -3.96..-2.64, y -1.285..1.445), and none east. At (-2.35, 0.1) the cart did not park (parked=0, and no roll began). The missing line now names the sides shown and the side lacking. Needed: a bound block test with a point east of x = -2.64 at which the cart parks and trapped=0.
  2. **TRAP_CODE_R11.** Code that re-reads a held roll's solid against the solids round the held pose, or drops it at the CartClear/CartWay gate too. For example, `DropRollSolid()` before that gate's return while CartRolling.

**Game-code findings (not fixed here; Source/ is not changed)**

- Porter.inl:581 returns before Porter.inl:602. A roll held by CartClear (a moving player within PorterClear of the parked footprint) or by CartWay 0 keeps its last step's solid. The comment at Porter.inl:599 ("Held, the cart is passable again") is true only for holds by CartRollClear.
- Porter.inl:458 (CartNearSign) reads round the parked CartBox only. So TendCartWay's new re-check of RollSolid (Porter.inl:478) runs only when solids round the parked place change, not when solids round the held pose change.
- No other defect found in the re-read pieces.

**Re-pins (old -> new)**

- `PORTER_FILE_PINS_R11`, chosen by `porter_pins` when Porter.inl also declares `bool CartSignRead=false;` (`porter_read_r11`):
  - "Porter.inl (walk-check loops and constants aside)": f15c65bbe957a744 -> faac8f078470c9fb.
  - "Porter.inl constants no model reads": 6e024bc57935642a -> 8938cbd871d7080d (CartRollClear .3 -> .32).
  - "porter state and calls outside ...": a23b12541da15ed8, unchanged. It is now printed with `_PORTER_NAMES_R11`, which adds CartSignRead.
  - The other pieces are unchanged. `PORTER_FILE_PINS_R10` and older are kept.
- New exact reads (`cart_roll_r11`):
  - ROLL_R11 is ROLL_R10 with `if(RollBlocked){DropRollSolid();return;}` and `CartSignRead=true;` at the end.
  - TEND_WAY_R11 (TendCartWay exact).
  - CartNearSign and CartLeavesWayAt's Near list are read by pattern with their block cut, which must be one number in both and equal to Allowed()'s.
  - CartLeavesWayAt is pinned by its flattened print 1352f8600eeccf17 (`LEAVES_WAY_AT_R11`, head with FillRoom).
  - Allowed()'s outdoor test and FObstacle::Contains are read exactly from Borough.cpp (`ALLOWED_R11`, `CONTAINS_R11`).
  - RetirePorter must contain `DropRollSolid();CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;CartSignRead=false;`.
  - With the source texts:
    - `SOLID_WRITES_R11`, which adds CartSignRead=false and CartSignRead=true (twice);
    - `SOLID_NAMES_R11`, with DropRollSolid 6, CartLeavesWayAt 5, SameSolid 6 and CartSignRead 6, the rest as round 10.

**Per-obligation changes (6a26a0b, round-10 gate -> round-11 gate)**

- SY-09: UNKNOWN ("evidence unparseable: porter code as read on the round-14 solid-cart tip") -> UNKNOWN, for the two stated items above.
- CH-12: UNKNOWN -> UNKNOWN. The measured text now reads "code as read on the round-14 held-roll tip (0c2b142) True", and the note says the held-roll changes write neither her stage, her clock nor her pose. Its other missing item (a walk check of the stage 1 and 5 positions) is unchanged.
- No other obligation's verdict, measured text or missing list changed.

**Tests**

The fixtures use R11_COMMIT (6a26a0b), extracted with only the paths the gate reads. There are 17 new tests in four classes.

- `RefuteRound11` (13):
  - The model reads the held roll: its numbers, the cut and the reach. Rounds 10's and 8's exact reads refuse 0c2b142's ParkCart.
  - SY-09 states the held roll and its gaps.
  - CH-12 parses.
  - 31 breaks: 19 `HELD_BREAKS` plus round 10's 12 `SOLID_BREAKS` whose anchor is still in the text.
    - Each fails the read without the pins, and none passes SY-09 even with the pins bypassed.
    - Among them: a held step that keeps its solid or still steps; a re-check against the cart's own solid; the cuts narrowed or LOD 2 only; a held solid never re-read or kept on re-read; CartSignRead not set, not read, or not cleared; the parameter named Room again; the held re-check moved after the parked one.
  - The corner item follows CartRollClear (0.31 m brings it back).
  - Allowed()'s cut, LOD or strictness changed is refused.
  - An outside write of CartSignRead unpins. A second DropRollSolid, re-read or flag read is refused.
  - A tree without CartSignRead is judged by round 10's read, and round 10's tree is still read as round 10 read it.
  - Round 14's block log is read: sides W, S, N; held point 3; unrolled points 1, 4, 8. The after-leave reading refuses a parked line after the roll, a trap with no way out, a point left at stage 0, and a log with a point not left.
- `BindingRound11` (2): round 14's block log bound in a git tree closes the block-test and after-she-has-gone items, leaving exactly the trap-sides item (naming E) and TRAP_CODE_R11. Without the held roll the after-leave item names "held mid-roll".
- `CommittedRound14Folders` (1): on a sparse shared clone of 6a26a0b:
  - Round14Block and Round14Day bind.
  - BlockE19, both stopped days and Block3584 do not ("Porter.inl differs").
  - Both bound runs are contended and refused for timing.
- `Round11Verdicts` (1): the recorded verdicts on the R11_COMMIT files (no git tree, nothing bound), which are round 9's, with nothing unparseable.

The suite has 381 tests.

## Gate round 12, part 1 (24 Dec 2026): d14bf47's held start

- Porter.inl changed in one place since 0c2b142: ParkCart's first return is split, so a roll held before it may move at
  all (CartClear: the player within PorterClear of the parked footprint or CartFreesPlayer false; CartWay 0) drops the
  roll's solid, as a step held by CartRollClear does since 0c2b142. Re-read by hand; every other print is round 11's.
- New read: PORTER_HELD_START_R12, PORTER_FILE_PINS_R12 (Porter.inl print 2bd2545f1139e41e), porter_read_r12,
  porter_pins_r12, ROLL_R12 (cart_roll_r11 with held_start=True; DropRollSolid named once more). The 0c2b142 read still
  judges a tree of its shape.
- SY-09: parseable again. TRAP_CODE_R11 (a roll held by the first gate keeps its last step's solid, re-read only through
  the parked place's signature) closes for the d14bf47 read: no held roll keeps a solid now. The note says so.
- CH-12's note names the held start; it writes no stage, clock or pose.
- Tests: RefuteRound12 (the read, SY-09's closed gap, CH-12's note, three breaks: the held start keeping its solid, also
  parking, or held only on CartWay); RefuteRound11's model test now also reads held_start False.
- Not changed: the runtime evidence. Round 15's block test (142e806, contended by the stuck helmet run) binds as a
  correctness test; the timed benches still wait for an uncontended PC.

## Gate round 13 (24 Dec 2026): 3eab9cc's paving floor

- 3eab9cc (Finish5) draws the porter and the cart at the paving's height: PorterGround now takes PorterFloor(Q), the grade plus 0.14 m inside a block's kerbs (OnWalk), the same rule as the player's floor (RiggerFloorZ). X, Y and Yaw still pass to PorterPlace unchanged, so every model of her poses reads what is drawn. ground_r8 accepts that form only with PorterFloor's body exactly `return Height(Q)+(OnWalk(Q)?.14:0.);`, defined once.
- The same commit splays DrawCart's shafts from 0.3 m to 0.41 m at the handles. The footprint check (DrawCart's pieces inside CartGap's ±0.44 m) reads it unchanged and still holds (0.41 + 0.03 m radius = 0.44 m).
- Re-pin: PORTER_FILE_PINS_R13 differs from round 12 only in "Porter.inl (walk-check loops and constants aside)" (e132ebfe2e713047). porter_read_r13 = round 12's shape plus PorterFloor; SY-09 and CH-12 dispatch to it, and the d14bf47 read still judges a tree of its shape.
- Effect at 6h31ix with no round-16 evidence yet: SY-09 and CH-12 parse again (they were "evidence unparseable"). SY-09 now waits only on a bound block test of this source; the PC's Round16/BlockTest (20 points, with parked points north-east and south-east of CartBox) is that run once pushed.

## Gate round 13, part 2 (24 Dec 2026): round 16's evidence

- SY-09: sy09_r6 had no branch for the case where every item its missing list can name is met, so it fell through to UNKNOWN with an empty list. It now returns TESTED_ONLY exactly when there is a bound whole block test where every point left, the trap shown on all four sides, no modelled still-player place reached, the held-start code (d14bf47), CartRollClear at least the corner reach, and both after-leave carts seen. That's the verdict its notes have named since round 7 ("TESTED_ONLY by a bound block test"); safety stays argued by code read. On round 16: TESTED_ONLY. Round16/BlockTest (20 points, uncontended) shows W, E, S and N: the east side comes from the north-east (-2.3, 3.1), (-1.8, 3.1) and south-east (-2.3, -1.85), (-1.0, -1.85) points, since x > CartBox's east edge counts as east.
- SY-07: TESTED_ONLY needed exactly three bound runs a build. Round 16 adds a fourth editor run (the wet Evening bench, -WetStreets). Now every phase on each build is required, and every run's stops are still judged, so an extra run can only add a counterexample. On round 16: stand 63/63, counter 28/28, TESTED_ONLY.
- Summary at 6h31ix with round 16: PROVED 14, DISPROVED 10, TESTED_ONLY 11, UNKNOWN 7; 17 failing (SY-07 and SY-09 left the list).
