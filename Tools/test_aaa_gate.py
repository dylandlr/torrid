"""Tests for Tools/aaa_gate.py: a known-good fixture and a deliberate failure per check family.

Run from the repository root:  python -B -m unittest Tools/test_aaa_gate.py -v

Each fixture is a temporary copy of the files the gate reads, taken from this
checkout. A test then edits one fact in the copy (or leaves it as committed) and
asserts the verdict that edit must produce. The repository itself is never changed.
"""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
# Fixtures and the recorded verdicts are pinned to the commit the contract was frozen on, so the
# suite gives the same answers whatever branch is checked out. The live checkout is judged by
# running the gate itself, not by these tests.
BASE_COMMIT = "36b026d"
BASE = None
# The source the round 3 checks were re-derived from (gate/r3 before that round): the Plans table in DressPitch and the
# porter's hold rule. Pinned the same way, for the R3 tests only.
R3_COMMIT = "186920d"
BASE_R3 = None
# Round 4: the source after the salt cod (Spindle.inl's Moth tail) and the porter's swept step (Porter.inl).
R4_COMMIT = "a68737b"
BASE_R4 = None
# Round 5: Exchange.inl's beat, the porter's sweeps and cart (Porter.inl), the run folders under Docs/Spindle/Logs/.
R5_COMMIT = "e22c58a"
BASE_R5 = None
R5_PATHS = ("Source", "Config", "Torrid.uproject", "Docs", "Tools", "Assets.json",
            ".agents", ".gitignore")
# Gate round 6: the round-10 porter (fix10/porter c0dfd83) merged into gate/r6. The source and the run folders as merged.
R6_COMMIT = "729c3a9b61cf93d8b64f8d1efa4d3384189fafe5"
BASE_R6 = None
# Gate round 7: the round-11 porter (842c506's game inputs) and the round 11 run folders, as merged into gate/r7.
R7_COMMIT = "4454043f6cab807c4a43fa054fb2c50f78be1cea"
BASE_R7 = None
# Gate round 8: the round-14 porter (PorterGround, the rolling cart) and the heaped salt, at the base of gate/r8.
R8_COMMIT = "a9dbfca013be459e382612502b0ca2198195fea7"
BASE_R8 = None
# Gate round 9: main 20b769d's rain score merged (6abd9dc, 3584aa2) and round 14's block test, at the base of gate/r9.
R9_COMMIT = "d5d6cd4"
BASE_R9 = None
# Gate round 10: b56a353's solid rolling cart and re-read ways (Porter.inl), at the base of gate/r10.
R10_COMMIT = "4c2bcc9"
BASE_R10 = None
# Gate round 11: cdaf43d, e19a818 and 0c2b142 (the held roll, the re-read ways), round 14's block test and market day, at
# the base of gate/r11. Only the paths the gate reads (Docs/ is large).
R11_COMMIT = "6a26a0b6816048b91e2b9eb48fdc44c455e511a1"
R11_PATHS = ("Source", "Config", "Torrid.uproject", "Docs/Spindle", "Docs/Spindle.md", "Docs/CityProduction.md", "Docs/Owner", "Tools",
             "Assets.json", ".agents", ".gitignore")
BASE_R11 = None


def _extract(commit, *paths):
    import subprocess
    import tarfile
    out = Path(tempfile.mkdtemp(prefix="aaa_base_"))
    data = subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", commit, *paths],
                          capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        try:
            t.extractall(out, filter="data")
        except TypeError:  # Python without tarfile filters; the archive is our own commit
            t.extractall(out)
    return out


def setUpModule():
    global BASE, BASE_R3, BASE_R4, BASE_R5, BASE_R6, BASE_R7, BASE_R8, BASE_R9, BASE_R10, BASE_R11
    BASE = _extract(BASE_COMMIT)
    BASE_R11 = _extract(R11_COMMIT, *R11_PATHS)
    BASE_R10 = _extract(R10_COMMIT, *R5_PATHS)
    BASE_R9 = _extract(R9_COMMIT, *R5_PATHS)
    BASE_R8 = _extract(R8_COMMIT, *R5_PATHS)
    BASE_R7 = _extract(R7_COMMIT, *R5_PATHS)
    BASE_R5 = _extract(R5_COMMIT, *R5_PATHS)
    BASE_R6 = _extract(R6_COMMIT, *R5_PATHS)
    BASE_R3 = _extract(R3_COMMIT, "Source", "Docs/Spindle", "Docs/Spindle.md")
    BASE_R4 = _extract(R4_COMMIT, "Source", "Docs/Spindle", "Docs/Spindle.md")


def tearDownModule():
    shutil.rmtree(BASE, ignore_errors=True)
    shutil.rmtree(BASE_R3, ignore_errors=True)
    shutil.rmtree(BASE_R4, ignore_errors=True)
    shutil.rmtree(BASE_R5, ignore_errors=True)
    shutil.rmtree(BASE_R6, ignore_errors=True)
    shutil.rmtree(BASE_R7, ignore_errors=True)
    shutil.rmtree(BASE_R8, ignore_errors=True)
    shutil.rmtree(BASE_R9, ignore_errors=True)
    shutil.rmtree(BASE_R10, ignore_errors=True)
    shutil.rmtree(BASE_R11, ignore_errors=True)
sys.path.insert(0, str(HERE))
import aaa_gate as g  # noqa: E402

FILES = [g.TAILOR, g.MASKS, g.DOC, g.CHEATSHEET, g.CITY]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_"))
        shutil.copytree(BASE / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        for rel in FILES:
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(BASE / rel, self.tmp / rel)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, rel, old, new, count=1):
        p = self.tmp / rel
        text = p.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), count, f"fixture edit anchor in {rel}: {old!r}")
        p.write_text(text.replace(old, new), encoding="utf-8")

    def jedit(self, rel, fn):
        p = self.tmp / rel
        d = json.loads(p.read_text(encoding="utf-8"))
        fn(d)
        p.write_text(json.dumps(d), encoding="utf-8")

    def verdict(self, check):
        (res,) = g.run_checks(self.tmp, [check])
        return res


class LaterShapes(Fixture):
    """Shapes introduced by the gaps pass. A real fix must pass, and a near-miss must still fail."""

    GUARD = ("    const bool bSameSong = Score.IsValid() && Score->IsPlaying() &&\n"
             "        FCString::Strcmp(TidePcm::Locations[Next].Music, TidePcm::Locations[Area].Music) == 0;\n")
    OPEN = "    if (Next == Area && Score.IsValid() && Score->IsPlaying())\n    {\n        return;\n    }\n"

    def test_same_song_guard_returns_before_restart(self):
        self.edit(g.TIDE, self.OPEN, self.OPEN + self.GUARD + "    if (bSameSong)\n    {\n        Mix(.9f);\n        return;\n    }\n")
        self.assertEqual(self.verdict(g.au08).verdict, g.PROVED)

    def test_same_song_flag_without_early_return_still_restarts(self):
        self.edit(g.TIDE, self.OPEN, self.OPEN + self.GUARD + "    (void)bSameSong;\n")
        self.assertEqual(self.verdict(g.au08).verdict, g.DISPROVED)

    def test_more_spatial_loops_still_pass(self):
        self.edit(g.AUDIO, 'StartLoop(TEXT("WardLoom")', 'StartLoop(TEXT("SlipWind"),Mount,FVector::ZeroVector,.2f,false);\n    StartLoop(TEXT("WardLoom")')
        self.assertEqual(self.verdict(g.au01).verdict, g.PROVED)

    def test_gate_records_are_not_evidence(self):
        (self.tmp / "Docs/AAA").mkdir(parents=True, exist_ok=True)
        (self.tmp / "Docs/AAA/OldChimesContract.json").write_text('{"note": "MOTH market"}', encoding="utf-8")
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_quoted_phrase_elsewhere_is_not_a_run_log(self):
        (self.tmp / "Docs/Notes").mkdir(parents=True, exist_ok=True)
        (self.tmp / "Docs/Notes/copy.json").write_text('{"note": "MOTH market"}', encoding="utf-8")
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_run_log_with_all_three_turns_counts(self):
        # Refuter round 5: an unbound log outside the run folders no longer counts (BindingRound5 has the bound case).
        (self.tmp / "Docs/Spindle").mkdir(parents=True, exist_ok=True)
        (self.tmp / "Docs/Spindle/Day.log").write_text(
            "LogTemp: Display: MOTH market Midday\nLogTemp: Display: MOTH market Evening\nLogTemp: Display: MOTH market Morning\n", encoding="utf-8")
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    LATTICE = ("static int VeyTowerStyle(const FLot& L)\n{\n"
               "    const int Ix=FMath::FloorToInt(L.Front.X/45.),Iy=FMath::FloorToInt(L.Front.Y/45.);\n"
               "    return ((Ix+10*Iy)%96+96)%96;\n}\n")

    def test_lattice_crowns_are_not_a_neighbour_pass(self):
        self.edit(g.TOWERS, "static int VeyTowerFamily(const FLot& L)", self.LATTICE + "static int VeyTowerFamily(const FLot& L)")
        self.edit(g.DOC, "the lower floors of the towers are unchanged, ", "")
        self.edit(g.DOC, "towers whose lower floors repeat, ", "")
        self.assertEqual(self.verdict(g.en10).verdict, g.DISPROVED)

    def test_reworded_lower_floor_admission_still_fails(self):
        self.edit(g.TOWERS, "static int VeyTowerFamily(const FLot& L)", "static int VeyTowerFamily(const FLot& L,const FLot* Neighbour)")
        self.edit(g.DOC, "the lower floors of the towers are unchanged", "the lower storeys still repeat")
        self.edit(g.DOC, "towers whose lower floors repeat, ", "")
        self.assertEqual(self.verdict(g.en10).verdict, g.DISPROVED)

    def _broken_guard(self, guard_text):
        self.edit(g.TIDE, self.OPEN, self.OPEN + guard_text)
        return self.verdict(g.au08).verdict

    def test_guard_in_comment_fails(self):
        self.assertEqual(self._broken_guard(self.GUARD + "    // if (bSameSong) { return; }\n"), g.DISPROVED)

    def test_guard_in_if0_fails(self):
        self.assertEqual(self._broken_guard(self.GUARD + "#if 0\n    if (bSameSong)\n    {\n        return;\n    }\n#endif\n"), g.DISPROVED)

    def test_flag_forced_false_fails(self):
        bad = self.GUARD.replace("const bool bSameSong = ", "const bool bSameSong = false && ")
        self.assertEqual(self._broken_guard(bad + "    if (bSameSong)\n    {\n        return;\n    }\n"), g.DISPROVED)

    def test_restart_inside_guard_fails(self):
        self.assertEqual(self._broken_guard(self.GUARD + "    if (bSameSong)\n    {\n        Score = StartLoop(TidePcm::Locations[Area].Music, ScoreLevel(), 1.f);\n        return;\n    }\n"), g.DISPROVED)

    def test_unreachable_guard_fails(self):
        self.assertEqual(self._broken_guard(self.GUARD + "    if (false) if (bSameSong)\n    {\n        return;\n    }\n"), g.DISPROVED)

    def test_2d_cue_in_market_audio_fails(self):
        self.edit(g.AUDIO, 'StartLoop(TEXT("WardLoom")', 'PlayCue(Bell,nullptr,nullptr);\n    StartLoop(TEXT("WardLoom")')
        self.assertEqual(self.verdict(g.au01).verdict, g.DISPROVED)


# Shapes from the source-fixes round (fix/all, 2026-12-18), copied verbatim so the tests do not need that checkout.
NEW_PLANS = '    // Each permit lays out its own stock from one of twelve plans per trade,\n    // picked by its place in the trade\'s register (SpindleRows), so no two\n    // houses of one trade in the charter show the same plan.\n    const int Layout=Pitch.Order%12;\n    if(Kind==0)\n    {\n        // Shallow zinc trays with pairs of upright brined fish. Moth\'s trays\n        // run full in the morning and down to one fish and salt by evening.\n        // Along the row each house has sold down its own way: one tray empty,\n        // or fish left in only one, the rest heaped with salt or stacked with\n        // the next delivery\'s parcels.\n        const int Odd=Layout%3-1;\n        const bool Heap=Layout/3%2==0;\n        for(int N=-1;N<=1;++N)\n        {\n            Tray(N*.844,.388,0x668284);\n            const bool Fish=Moth || (Layout<6)==(N!=Odd);\n            if(Fish)\n                if(!Moth || Phase<MarketEvening || N==0)\n                    Stock(TEXT("S02"),N*.844,0,Tall+.061,1.21-.12*N,Twist+N*24.+(N==1?180.:0.));\n            // Each casting is 50,000 triangles, so the morning\'s extra stock is\n            // paper-wrapped parcels tied with twine rather than more fish.\n            if(Moth && Phase==MarketMorning)for(int J=0;J<3;++J)\n            {\n                const double X=N*.844+(J-1)*.2+.05*FMath::Sin(N*3.+J),Y=.33+.03*J;\n                P.Box(X,Y,Tall+.1+.012*J,.17,.11,.07,J%2?0xd9c9a4:0xc9b893,8);\n                P.Beam({X,Y-.06,Tall+.14+.012*J},{X,Y+.06,Tall+.14+.012*J},.008,0x6b5a3c);\n            }\n            if(Moth && Phase==MarketEvening && N!=0)\n                D.Flare(N*.844+.05*N,.03,Tall+.061,Tall+.118,.27,.03,0xe9e3d3,0.,12);\n            if(!Fish && Heap)\n                D.Flare(N*.844+.05*N,.03,Tall+.061,Tall+.118,.27,.03,0xe9e3d3,0.,12);\n            if(!Fish && !Heap)for(int J=0;J<3;++J)\n            {\n                const double X=N*.844+(J-1)*.2,Y=(J-1)*.04;\n                P.Box(X,Y,Tall+.1+.012*J,.17,.11,.07,J%2?0xd9c9a4:0xc9b893,8);\n                P.Beam({X,Y-.06,Tall+.14+.012*J},{X,Y+.06,Tall+.14+.012*J},.008,0x6b5a3c);\n            }\n        }\n    }\n    else if(Kind==1)\n    {\n        for(int N=-1;N<=1;++N)Tray(N*.81,.352,Oak);\n        // The house\'s best pear takes one of the three trays. The other two\n        // hold a lesser pear and a pitcher in the order the house keeps, two\n        // pitchers, or two lesser pears.\n        const int Best=Layout%3-1,Fill=Layout/3;\n        Stock(TEXT("S10"),Best*.81,0,Tall+.061,1.97,Twist+161.);\n        for(int N=-1,Slot=0;N<=1;++N)\n        {\n            if(N==Best)continue;\n            const bool Pitcher=Fill==2 || (Fill<2 && (Slot==0)==(Fill==0));\n            ++Slot;\n            Stock(Pitcher?TEXT("S03"):TEXT("S10"),N*.81,0,Tall+.061,Pitcher?1.32:1.6,Twist+(Pitcher?-55.:0.));\n        }\n    }\n    else if(Kind==2)\n    {\n        // A winged basin at one of three places and the large pitcher at either\n        // of the other two. Half the potters set a second, smaller basin in\n        // place of the small pitcher.\n        const double Spot[]={Hand*.914,0.,-Hand*.882};\n        const int Basin=Layout%3;\n        const bool Flip=Layout/3%2==1,Twin=Layout>=6;\n        Stock(TEXT("S03"),Spot[(Basin+(Flip?2:1))%3],0,Tall,1.39,Twist+13.);\n        Stock(TEXT("S01"),Spot[Basin],0,Tall,Basin==1?1.48:1.16,Twist);\n        Stock(Twin?TEXT("S01"):TEXT("S03"),Spot[(Basin+(Flip?1:2))%3],0,Tall,Twin?1.02:1.11,Twist-86.);\n    }\n    else\n    {\n        // The bell hangs at one of three places. Beside it stand the saltbush\n        // and the cuttlefish in either order, or a pair of one of them.\n        const double Spot[]={-.815*Hand,0.,Hand*.87};\n        const int Bell=Layout%3,Pick=Layout/3;\n        const int Fore=Pick%2,Aft=Pick%3==0?1:0;\n        const TCHAR* Pair[]={TEXT("S05"),TEXT("S09")};\n        const double Grow[]={1.12,1.05};\n        Stock(TEXT("S07"),Spot[Bell],0,Tall,1.34,Twist-29.);\n        Stock(Pair[Fore],Spot[(Bell+1)%3],0,Tall,Grow[Fore],Twist);\n        Stock(Pair[Aft],Spot[(Bell+2)%3],0,Tall,Grow[Aft],Twist+10.);\n    }\n'
MOTH_LINKS = "    // The dressing adds no casting beyond the weights, so the other two trades\n    // are turned and boxed here. Brine weeps through an unglazed body: Orso\n    // ladles it from a salt-glazed crock bought on the potters' row, banded\n    // in their guild green under the rim.\n    const double CX=-.42,CY=.44;\n    D.Flare(CX,CY,Tall,Tall+.05,.075,.1,0x8b6b4a,0.,16);\n    D.Flare(CX,CY,Tall+.05,Tall+.17,.1,.085,0x8b6b4a,0.,16);\n    D.Flare(CX,CY,Tall+.17,Tall+.19,.085,.07,Colours[2],0.,16);\n    D.Flare(CX,CY,Tall+.19,Tall+.2,.07,.076,0x8b6b4a,0.,16);\n    D.Spun({CX,CY,Tall+.18},{CX,CY,Tall+.185},.071,.071,Wet,7);\n    P.Beam({CX+.02,CY,Tall+.12},{CX+.1,CY-.06,Tall+.33},.008,Oak);\n    // The instrument makers' hand bell hangs from the vendor-side post to call\n    // the ice porters. Orso pays for it in isinglass: dried swim bladders for\n    // their glue pot, wrapped and tagged in their guild colour, wait on the\n    // counter for collection.\n    P.Beam({-2.17,1.38,2.02},{-1.9,1.38,2.02},.016,Brass);\n    D.Bell(-1.9,1.38,2.02,.22);\n    P.Box(-.78,.47,Tall+.035,.16,.1,.07,0xd9c9a4,8);\n    P.Beam({-.78,.42,Tall+.072},{-.78,.52,Tall+.072},.008,0x6b5a3c);\n    P.Box(-.695,.47,Tall+.04,.006,.04,.05,Colours[3],8);\n"
ENTRY = ("            int Entry=Main?0:Chartered?(ParcelI==-12?4:7):Key(Parcel,Trade,613)%12;\n"
         "            for(const auto& Other:Block.Pitches)if(Other.Trade==Trade)++Entry;\n"
         "            FSpindle Lease{Room.Mid,U,Trade,Seed,Sign,Entry};")
ABS_CARRY = "const double Carry=FMath::Abs(CartX+1.35)/PorterSpeed*1.2;"
EASED_STAGE5 = "(T-Stages[4])/Haul);Y=FMath::Lerp(1.95,WalkY,FMath::Min(1.,(T-Stages[4])/1.5));"
PORTER_LOG = ("LogTemp: Display: MOTH porter Wes Claywyn speed 1.11 path 56 samples clear 56\n"
              + "".join(f"LogTemp: Display: MOTH porter Wes Claywyn stage {k} at {t} s\n" for k, t in ((1, 21.4), (2, 22.9), (3, 25.0), (4, 29.5), (5, 31.6)))
              + "LogTemp: Display: MOTH porter Wes Claywyn left\n")
# Extra walk-check lines across the stage 1 step and the stage 5 diagonal (0.15 m apart, 0.25 m steps).
CROSS_CHECK = "".join(f"        for(double X=-5.5;X<=CartX;X+=.25)Check(X,{y});\n" for y in (2.1, 2.25, 2.4))
# With CROSS_CHECK the walk check takes 56 + 3 x 9 = 83 samples; a log must report this code's count.
CROSS_LOG = PORTER_LOG.replace("path 56 samples clear 56", "path 83 samples clear 83")


class SourceFixesRound(Fixture):
    """2026-12-18 shapes: abs carry and eased stage 5 (CH-12, FP-10), the porter's name in any sink (CH-15),
    register-ordered stock plans (EN-07) and procedural trade links in the Moth tail (EN-08)."""

    def porter_fixed(self):
        self.edit(g.PORTER, "const double Carry=(CartX+1.35)/PorterSpeed*1.2;", ABS_CARRY)
        self.edit(g.PORTER, "(T-Stages[4])/Haul);Y=WalkY;", EASED_STAGE5)

    def log(self, text, rel="Docs/Spindle/PorterMorning.log"):
        (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.tmp / rel).write_text(text, encoding="utf-8")

    # ---- CH-12
    def test_abs_carry_reaches_every_stage_continuously(self):
        self.porter_fixed()
        r = self.verdict(g.ch12)
        self.assertIn("Carry=abs(-3.3+1.35)/v*1.2 = 2.108 s", r.measured)
        self.assertIn("stages reached [0, 1, 2, 3, 4, 5, 6]", r.measured)
        self.assertIn("largest position jump 0.00 m", r.measured)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("morning-run log", r.missing[0])

    def test_signed_carry_keeps_its_negative_semantics(self):
        self.edit(g.PORTER, "(T-Stages[4])/Haul);Y=WalkY;", EASED_STAGE5)
        r = self.verdict(g.ch12)
        self.assertIn("= -2.108 s", r.measured)
        self.assertIn("stages reached [0, 1, 3, 5, 6]", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)

    def test_abs_carry_in_a_comment_does_not_count(self):
        self.edit(g.PORTER, "const double Carry=(CartX+1.35)/PorterSpeed*1.2;", "//" + ABS_CARRY + "\n        const double Carry=(CartX+1.35)/PorterSpeed*1.2;")
        self.edit(g.PORTER, "(T-Stages[4])/Haul);Y=WalkY;", EASED_STAGE5)
        self.assertEqual(self.verdict(g.ch12).verdict, g.DISPROVED)

    def test_abs_carry_with_a_jump_back_still_fails(self):
        self.porter_fixed()
        self.edit(g.PORTER, "else if(Stage==4){X=FMath::Lerp(-1.35,CartX,", "else if(Stage==4){X=FMath::Lerp(-1.0,CartX,")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("largest position jump 0.35 m (stage 3->4", r.measured)

    def test_unread_carry_is_unknown_not_a_crash(self):
        self.edit(g.PORTER, "const double Carry=(CartX+1.35)/PorterSpeed*1.2;", "const double Carry=FMath::Max(CartX+1.35,.5)/PorterSpeed*1.2;")
        for check in (g.ch12, g.fp10):
            r = self.verdict(check)
            self.assertEqual(r.verdict, g.UNKNOWN, check.__name__)
            self.assertIn("parse: Carry formula", r.missing)

    def test_fp10_reads_the_abs_carry(self):
        self.porter_fixed()
        r = self.verdict(g.fp10)
        self.assertNotEqual(r.verdict, g.UNKNOWN)
        self.assertIn("+ 52.9 s", r.measured)  # 2 x 21.35 + 1.5 + 4.5 + 2 x 2.108 at 1.11 m/s

    def test_run_log_without_cross_over_checks_stays_unknown(self):
        self.porter_fixed()
        self.log(PORTER_LOG)
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertTrue(any("stage [1, 5] positions" in m for m in r.missing), r.missing)  # unbound log: the walk-check gap is listed after the log

    def test_run_log_with_covering_walk_check_is_tested_only(self):
        self.porter_fixed()
        self.edit(g.PORTER, "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n",
                  "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n" + CROSS_CHECK)
        self.log(CROSS_LOG)
        # Round 5 (second refuter): a log outside a bound run folder is no longer evidence for CH-12 (a planted one made it
        # TESTED_ONLY); BoundPorterRound5 holds the bound positive control.
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("in a run folder whose run.json binds it", r.missing[0])

    def test_run_log_with_blocked_samples_fails(self):
        self.porter_fixed()
        self.log(PORTER_LOG.replace("samples clear 56", "samples clear 54"))
        self.assertEqual(self.verdict(g.ch12).verdict, g.DISPROVED)

    def test_run_log_skipping_a_stage_fails(self):
        self.porter_fixed()
        self.log(PORTER_LOG.replace("stage 4 at 29.5 s\n", ""))
        self.assertEqual(self.verdict(g.ch12).verdict, g.DISPROVED)

    def test_two_mornings_in_one_log_count(self):
        self.porter_fixed()
        self.edit(g.PORTER, "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n",
                  "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n" + CROSS_CHECK)
        self.log(CROSS_LOG + CROSS_LOG)
        self.assertEqual(self.verdict(g.ch12).verdict, g.UNKNOWN)  # unbound (round 5, second refuter); no counterexample either

    def test_run_cut_short_is_incomplete_not_a_counterexample(self):
        self.porter_fixed()
        self.log("".join(l + "\n" for l in PORTER_LOG.splitlines()[:4]))  # path line and stages 1-3, no 'left'
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("morning-run log", r.missing[0])

    def test_porter_log_in_gate_records_is_not_evidence(self):
        self.porter_fixed()
        self.edit(g.PORTER, "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n",
                  "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n" + CROSS_CHECK)
        self.log(PORTER_LOG, "Docs/AAA/PorterMorning.log")
        self.assertEqual(self.verdict(g.ch12).verdict, g.UNKNOWN)

    # ---- CH-15
    TALLY = 'Notice=FString::Printf(TEXT("Ice tally     Paid for 240 litres. The porter\'s chit says 240. The drum took 190."));'
    SIGNED_FOR = 'Notice=FString::Printf(TEXT("Ice tally     Paid for 240 litres. The porter\'s chit says 240. The drum took 190.    Signed for: %s"),*PorterRegisterName());'
    DOCKET = 'Notice=FString::Printf(TEXT("%d / 4     %s"),After,Slips[Stall->Trade]);'
    ORSO = DOCKET + '\n        if(Stall->Title.StartsWith(TEXT("Moth Salt Fish")))Notice+=TEXT("    Signed: Orso Moth");'

    def test_porter_name_in_a_notice_elsewhere_counts(self):
        self.edit(g.RUN, self.TALLY, self.SIGNED_FOR)
        self.edit(g.RUN, self.DOCKET, self.ORSO)
        r = self.verdict(g.ch15)
        self.assertEqual(r.verdict, g.PROVED)
        self.assertIn("SpindleRun.inl:111 Notice", r.measured)

    def _porter_variant(self, porter_line):
        self.edit(g.RUN, self.DOCKET, self.ORSO)
        self.edit(g.RUN, self.TALLY, self.TALLY + "\n            " + porter_line)
        return self.verdict(g.ch15).verdict

    def test_porter_name_in_ue_log_does_not_count(self):
        self.assertEqual(self._porter_variant('UE_LOG(LogTemp,Display,TEXT("Notice=%s"),*PorterRegisterName());'), g.DISPROVED)

    def test_porter_name_in_a_comment_does_not_count(self):
        self.assertEqual(self._porter_variant('// Notice=FString::Printf(TEXT("%s"),*PorterRegisterName());'), g.DISPROVED)

    def test_porter_name_in_a_block_comment_does_not_count(self):
        self.assertEqual(self._porter_variant('/* Notice+=PorterName; */'), g.DISPROVED)

    def test_porter_name_under_if0_does_not_count(self):
        self.assertEqual(self._porter_variant('\n#if 0\n            Notice+=PorterName;\n#endif\n'), g.DISPROVED)

    def test_porter_name_inside_a_string_does_not_count(self):
        self.assertEqual(self._porter_variant('Notice+=TEXT("PorterRegisterName()");'), g.DISPROVED)

    def test_local_named_notice_is_not_a_sink(self):
        self.assertEqual(self._porter_variant('const FString Notice=PorterRegisterName();'), g.DISPROVED)

    def test_sink_in_an_uncalled_function_does_not_count(self):
        self.edit(g.RUN, self.DOCKET, self.ORSO)
        self.edit(g.PORTER, "    void ParkCart()", "    void NamePorter(){Notice=PorterName;}\n    void ParkCart()")
        self.assertEqual(self.verdict(g.ch15).verdict, g.DISPROVED)

    def test_orso_in_a_comment_does_not_count(self):
        self.edit(g.RUN, self.TALLY, self.SIGNED_FOR)
        self.edit(g.RUN, self.DOCKET, self.DOCKET + '\n        // Notice+=TEXT("    Signed: Orso Moth");')
        self.assertEqual(self.verdict(g.ch15).verdict, g.DISPROVED)

    # ---- EN-07
    def plans(self, plans=NEW_PLANS):
        p = self.tmp / g.SPINDLE
        text = p.read_text(encoding="utf-8")
        a, b = text.index("    if(Kind==0)\n"), text.index("    // The tin measure rack")
        p.write_text(text[:a] + plans + text[b:], encoding="utf-8")
        self.edit(g.SPINDLE, "            FSpindle Lease{Room.Mid,U,Trade,Seed,Sign};", ENTRY)
        self.edit(g.BOROUGH, "    FString Title;\n", "    FString Title;\n    int Order=0;\n")

    def test_register_plans_are_modelled(self):
        self.plans()
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("34 charter pitches", r.measured)
        self.assertIn("'pear houses': [(0, 5)", r.measured)
        self.assertIn("'potters': [(0, 2), (0, 3)", r.measured)
        self.assertIn("count as different 0", r.measured)  # the verdict rests on the contract's ASSUMPTION, and says so
        self.assertIn("rests on the contract's ASSUMPTION", r.notes)

    def test_comment_only_edit_keeps_the_model(self):
        self.plans(NEW_PLANS.replace("// The house's best pear", "// The best pear of the house"))
        self.assertEqual(self.verdict(g.en07).verdict, g.DISPROVED)

    def test_changed_plan_code_is_unknown_not_proved(self):
        self.plans(NEW_PLANS.replace("const int Best=Layout%3-1,Fill=Layout/3;", "const int Best=Layout%3-1,Fill=Layout/3%4;"))
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("pear houses", r.notes)

    def test_order_not_passed_to_the_pitch_is_unknown(self):
        self.plans()
        self.edit(g.SPINDLE, "FSpindle Lease{Room.Mid,U,Trade,Seed,Sign,Entry};", "FSpindle Lease{Room.Mid,U,Trade,Seed,Sign};")
        self.assertEqual(self.verdict(g.en07).verdict, g.UNKNOWN)

    def test_distinct_plans_would_prove(self):
        self.plans()
        original = g.stock_plan_r1
        g.stock_plan_r1 = lambda kind, layout: ((f"T{kind}L{layout}", 1.0), ("x", 1.0), ("y", 1.0))
        try:
            self.assertEqual(self.verdict(g.en07).verdict, g.PROVED)
        finally:
            g.stock_plan_r1 = original

    def test_clash_only_on_an_optional_order_is_unknown(self):
        self.plans()
        original = g.stock_plan_r1
        g.stock_plan_r1 = lambda kind, layout: ((f"T{kind}L{5 if layout == 6 else layout}", 1.0), ("x", 1.0), ("y", 1.0))
        try:
            r = self.verdict(g.en07)
            self.assertEqual(r.verdict, g.UNKNOWN)
            self.assertIn("Salt", r.missing[0])
        finally:
            g.stock_plan_r1 = original

    # ---- EN-08
    ANCHOR = '    Stock(TEXT("S10"),SX-.27,SY,Tall+.145,.55,Twist+40.);\n'

    def links(self, block=MOTH_LINKS):
        self.edit(g.SPINDLE, self.ANCHOR, self.ANCHOR + block)

    def test_procedural_trade_links_count(self):
        self.links()
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.PROVED)
        self.assertIn("'potters': ['D.Flare in Colours[2]", r.measured)
        self.assertIn("'instrument makers': ['P.Box in Colours[3] 0.006x0.04x0.05 m']", r.measured)
        self.assertEqual(self.verdict(g.en02).verdict, g.PROVED)  # no new casting: EN-02's 4/4/2 still holds

    def test_comments_alone_do_not_link(self):
        self.links("".join(l + "\n" for l in MOTH_LINKS.splitlines() if l.strip().startswith("//")))
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("fish-trade links 1/3", r.measured)

    def test_links_outside_the_moth_tail_do_not_count(self):
        self.edit(g.SPINDLE, "    if(!Moth)return;\n", MOTH_LINKS + "    if(!Moth)return;\n")
        self.assertEqual(self.verdict(g.en08).verdict, g.DISPROVED)

    def test_one_trade_colour_does_not_count_for_another(self):
        self.links(MOTH_LINKS.replace(".05,Colours[3],8);", ".05,Colours[2],8);"))
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("'instrument makers': []", r.measured)

    def test_bell_without_a_trade_colour_does_not_link(self):
        self.links(MOTH_LINKS.replace("    P.Box(-.695,.47,Tall+.04,.006,.04,.05,Colours[3],8);\n", ""))
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("'instrument makers': []", r.measured)

    def test_zero_size_tag_does_not_link(self):
        self.links(MOTH_LINKS.replace(".006,.04,.05,Colours[3]", "0,0,0,Colours[3]"))
        self.assertEqual(self.verdict(g.en08).verdict, g.DISPROVED)

    def test_conditional_or_unreachable_tag_does_not_link(self):
        for block in (MOTH_LINKS.replace("    P.Box(-.695", "    if(false)P.Box(-.695"), "    return;\n" + MOTH_LINKS):
            with self.subTest(block=block[:20]):
                self.tearDown()
                self.setUp()
                self.links(block)
                self.assertEqual(self.verdict(g.en08).verdict, g.DISPROVED)



class RefuteRound2(Fixture):
    """2026-12-18 adversarial review of the source fixes round: each test is a source state that breaks the
    contract property but that the round's first version scored PROVED or TESTED_ONLY."""

    # The fixture helpers of SourceFixesRound, without re-running its tests.
    porter_fixed, log, _porter_variant = SourceFixesRound.porter_fixed, SourceFixesRound.log, SourceFixesRound._porter_variant
    plans, links = SourceFixesRound.plans, SourceFixesRound.links
    TALLY, SIGNED_FOR, DOCKET, ORSO, ANCHOR = (SourceFixesRound.TALLY, SourceFixesRound.SIGNED_FOR, SourceFixesRound.DOCKET,
                                               SourceFixesRound.ORSO, SourceFixesRound.ANCHOR)

    def covered(self, log=CROSS_LOG):
        self.porter_fixed()
        self.edit(g.PORTER, "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n",
                  "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n" + CROSS_CHECK)
        self.log(log)

    # ---- CH-12
    def test_covered_log_still_tested_only(self):  # round 5 (second refuter): an unbound log is not evidence any more
        self.covered()
        self.assertEqual(self.verdict(g.ch12).verdict, g.UNKNOWN)

    def test_teleport_after_the_stage_chain_is_not_continuous(self):
        self.covered()
        self.edit(g.PORTER, "        // The rig looks down its local", "        if(Stage==2)X=0.;\n        // The rig looks down its local")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("X/Y written only in the stage branches", r.notes)

    def test_abs_carry_in_a_lambda_does_not_hide_the_signed_one(self):
        self.covered()
        self.edit(g.PORTER, ABS_CARRY, "const double Carry=(CartX+1.35)/PorterSpeed*1.2;")
        self.edit(g.PORTER, "        const double Haul=(CartX-FarX)/PorterSpeed;",
                  "        auto Unused=[&]{" + ABS_CARRY + "return Carry;};\n        const double Haul=(CartX-FarX)/PorterSpeed;")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("one top-level definition of Carry", r.notes)

    def test_shadowed_constant_is_not_modelled(self):
        self.covered()
        self.edit(g.PORTER, "        const double Haul=(CartX-FarX)/PorterSpeed;", "        const double CartX=-1.0;\n        const double Haul=(CartX-FarX)/PorterSpeed;")
        self.assertEqual(self.verdict(g.ch12).verdict, g.UNKNOWN)

    def test_coarse_check_loop_does_not_widen_the_tolerance(self):
        self.porter_fixed()
        self.edit(g.PORTER, "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n",
                  "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n        for(double X=CartX;X<=CartX;X+=10.)Check(X,2.2);\n")
        self.log(PORTER_LOG.replace("path 56 samples clear 56", "path 57 samples clear 57"))
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("more than 0.25 m off", r.measured)
        self.assertTrue(any("stage [5] positions" in m for m in r.missing), r.missing)  # unbound log: the walk-check gap is listed after the log

    def test_log_with_another_codes_sample_count_does_not_count(self):
        self.covered(PORTER_LOG)  # 56 samples: the check before CROSS_CHECK was added
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("has 56 samples, not this code's 83", r.missing[0])

    def test_walk_check_that_counts_clear_unconditionally(self):
        self.covered()
        self.edit(g.PORTER, "if(Allowed(Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y,false))++Clear;",
                  "++Clear;if(!Allowed(Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y,false))")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("walk check counts Allowed() results", r.notes)

    # ---- CH-15 (Orso is on his docket in each case unless the test says otherwise)
    def test_assigned_local_notice_is_not_a_sink(self):
        self.assertEqual(self._porter_variant("{FString Notice;Notice=PorterRegisterName();}"), g.DISPROVED)

    def test_name_only_in_a_condition_is_not_shown(self):
        self.assertEqual(self._porter_variant('Notice=PorterRegisterName().IsEmpty()?TEXT("Ice"):TEXT("Ice.");'), g.DISPROVED)

    def test_printf_argument_without_a_placeholder_is_not_shown(self):
        self.assertEqual(self._porter_variant('Notice=FString::Printf(TEXT("Ice tally"),*PorterRegisterName());'), g.DISPROVED)

    def test_field_of_a_local_object_is_not_a_sink(self):
        self.assertEqual(self._porter_variant("struct FDbg{FString Notice;} Dbg;Dbg.Notice=PorterName;"), g.DISPROVED)

    def test_store_overwritten_by_the_next_statement_is_not_shown(self):
        self.assertEqual(self._porter_variant('Notice=PorterName;Notice=TEXT("Ice tally");'), g.DISPROVED)

    def test_sink_reached_only_from_itself_does_not_count(self):
        self.edit(g.RUN, self.DOCKET, self.ORSO)
        self.edit(g.PORTER, "    void ParkCart()", "    void NamePorter(int N){if(N>0)NamePorter(N-1);Notice=PorterName;}\n    void ParkCart()")
        self.assertEqual(self.verdict(g.ch15).verdict, g.DISPROVED)

    def test_sink_reached_only_from_dead_code_does_not_count(self):
        self.edit(g.RUN, self.DOCKET, self.ORSO)
        self.edit(g.PORTER, "    void ParkCart()", "    void NamePorter(){Notice=PorterName;}\n    void NeverRun(){NamePorter();}\n    void ParkCart()")
        self.assertEqual(self.verdict(g.ch15).verdict, g.DISPROVED)

    def test_sink_after_a_nested_if_inside_if0_is_dead(self):
        self.assertEqual(self._porter_variant("\n#if 0\n#if 1\n#endif\n            Notice+=PorterName;\n#endif\n"), g.DISPROVED)

    def test_sink_under_if_false_is_dead(self):
        self.assertEqual(self._porter_variant("\n#if false\n            NoticeTime=7.;Notice+=PorterName;\n#endif\n"), g.DISPROVED)

    def test_sink_compiled_out_of_shipping_is_not_player_visible(self):
        self.assertEqual(self._porter_variant("\n#if !UE_BUILD_SHIPPING\n            NoticeTime=7.;Notice+=PorterName;\n#endif\n"), g.DISPROVED)

    def test_orso_only_in_a_condition_is_not_shown(self):
        self.edit(g.RUN, self.TALLY, self.SIGNED_FOR)
        self.edit(g.RUN, self.DOCKET, self.DOCKET + '\n        Notice+=FString(TEXT("Orso")).IsEmpty()?TEXT(""):TEXT(" ");')
        self.assertEqual(self.verdict(g.ch15).verdict, g.DISPROVED)

    # ---- EN-07
    def test_short_street_survey_does_not_prove(self):
        self.plans()

        def short(d):
            d["markets"] = [re.sub(r"pitches \d+", "pitches 4", m) for m in d["markets"]]
        self.jedit(g.D + "Street.json", short)
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("all 34 charter pitches (it records 12)", r.missing[0])

    # ---- EN-08
    def test_table_indexed_by_kind_but_never_drawn_is_no_trade_colour(self):
        self.edit(g.SPINDLE, "    const uint32 Hue=Colours[Kind],Silk=Awnings[Kind];\n",
                  "    const uint32 Hue=Colours[Kind],Silk=Awnings[Kind];\n    const uint32 Tags[]={0x010101,0x020202,0x030303,0x040404};\n"
                  "    const uint32 Unused=Tags[Kind];\n")
        self.links(MOTH_LINKS.replace("Colours[2]", "Tags[2]").replace("Colours[3]", "Tags[3]"))
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("trade colour tables ['Awnings', 'Colours']", r.measured)

    def test_sub_centimetre_pieces_do_not_link(self):
        self.links(MOTH_LINKS.replace("Tall+.17,Tall+.19,.085,.07,Colours[2]", "Tall+.17,Tall+.170001,.085,.07,Colours[2]")
                   .replace(".006,.04,.05,Colours[3]", ".000001,.000001,.000001,Colours[3]"))
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("fish-trade links 1/3", r.measured)

    def test_pieces_buried_under_the_paving_do_not_link(self):
        self.links(MOTH_LINKS.replace("D.Flare(CX,CY,Tall+.17,Tall+.19,", "D.Flare(CX,CY,-10.,-9.,")
                   .replace("P.Box(-.695,.47,Tall+.04,", "P.Box(-.695,.47,-10.,"))
        self.assertIn("fish-trade links 1/3", self.verdict(g.en08).measured)

    def test_trade_colours_that_cannot_be_told_apart_tie_to_neither(self):
        self.edit(g.SPINDLE, "0x215749,0x522539}", "0x215749,0x21574a}")
        self.links()
        r = self.verdict(g.en08)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("'potters': [], 'instrument makers': []", r.measured)


class R3Fixture(Fixture):
    """A copy of the R3_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r3_"))
        shutil.copytree(BASE_R3 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R3 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R3 / g.DOC, self.tmp / g.DOC)

    def put(self, rel, text):
        (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.tmp / rel).write_text(text, encoding="utf-8")

    @contextlib.contextmanager
    def patched(self, name, value):
        original = getattr(g, name)
        setattr(g, name, value)
        try:
            yield
        finally:
            setattr(g, name, original)


UNIQUE_MOTH = lambda: {"midday": (("moth-only", 1.0),) * 3}  # noqa: E731
GOOD_LEAVE = "LogTemp: Display: MOTH porter waits 2 held 7.4 s overlaps 0 residents 1\n"


class RefuteRound3(R3Fixture):
    """2026-12-18 round 3: EN-07 re-derived for the Plans table, SY-09 for the porter's hold rule, and the edits
    that try to make either say better than the source is."""

    # ---- EN-07: the model
    def test_plans_table_model_matches_a_hand_reading(self):
        # Pear houses, order 2 = Plans[2] = {1,0,2}: pitcher, best pear, empty tray (N=-1..1 reads Plan[N+1]).
        self.assertEqual(g.stock_plan(1, 2), (("S03", 1.32), ("S10", 1.97), ("empty tray", 1.0)))
        # Potters, order 1 = {0,0,1}: Spot[N] = .914, 0, -.882 with Hand=+1, so left to right reads Plan[2], [1], [0];
        # the first pitcher in N order is the large one.
        self.assertEqual(g.stock_plan(2, 1), (("S03", 1.39), ("S01", 1.48), ("S01", 1.16)))
        self.assertEqual(g.stock_plan(2, 4), (("S03", 1.11), ("S03", 1.39), ("S01", 1.16)))
        # Instrument makers, order 7 = {0,2,1}: bell, cuttlefish, saltbush.
        self.assertEqual(g.stock_plan(3, 7), (("S07", 1.34), ("S09", 1.05), ("S05", 1.12)))
        for k in range(4):  # the twelve rows are twelve mirror classes, so each trade has twelve distinct plans
            self.assertEqual(len({g.plan_strict(g.stock_plan(k, L)) for L in range(12)}), 12)

    def test_plans_table_source_is_unknown_on_the_moth_evening_clash(self):
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("Plans table; 34 charter pitches", r.measured)
        self.assertIn("for every Salt and Moth order {}", r.measured)
        self.assertIn("[('Moth evening', 6)]", r.measured)
        self.assertIn("Salt", r.missing[0])
        self.assertIn("Moth evening", r.missing[1])

    def test_without_the_moth_clash_it_would_prove(self):
        with self.patched("moth_plans", UNIQUE_MOTH):
            self.assertEqual(self.verdict(g.en07).verdict, g.PROVED)

    # ---- EN-07: edits that must not prove (each starts from the PROVED state above)
    def assert_not_proved(self, rel, old, new):
        self.edit(rel, old, new)
        with self.patched("moth_plans", UNIQUE_MOTH):
            r = self.verdict(g.en07)
        self.assertNotEqual(r.verdict, g.PROVED, r.notes)
        return r

    def test_dead_plans_table_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "const int* Plan=Plans[Layout];", "const int* Plan=Plans[0];")

    def test_plan_repointed_after_its_declaration_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "const int* Plan=Plans[Layout];", "const int* Plan=Plans[Layout];Plan=Plans[0];")

    def test_shadowed_plan_in_a_scope_does_not_prove(self):
        self.edit(g.SPINDLE, "    // The tin measure rack is common", "    }\n    // The tin measure rack is common")
        r = self.assert_not_proved(g.SPINDLE, "const int* Plan=Plans[Layout];\n    if(Kind==0)",
                                   "const int* Plan=Plans[Layout];\n    {const int* Plan=Plans[0];\n    if(Kind==0)")
        self.assertIn("in sequence", r.missing[0])

    def test_changed_table_row_is_unknown(self):
        r = self.assert_not_proved(g.SPINDLE, "{2,0,2},{0,0,0}}", "{2,0,2},{0,1,2}}")
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("Plans table in the source differs", r.notes)

    def test_early_return_before_the_stock_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "    static const int Plans[12][3]", "    if(!Moth)return;\n    static const int Plans[12][3]")

    def test_exhibits_cleared_after_the_branches_do_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "    // The tin measure rack is common", "    P.Exhibits.Reset();\n    // The tin measure rack is common")

    def test_one_mesh_for_every_id_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, 'SM_Vey_%s.SM_Vey_%s"),ID,ID)', 'SM_Vey_%s.SM_Vey_%s"),TEXT("S02"),TEXT("S02"))')

    def test_macro_renaming_the_order_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "static void DressPitch(", "#define Order Trade\nstatic void DressPitch(")

    def test_order_overwritten_before_dressing_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "            if(Control)continue;\n            DressPitch(P,Lease);",
                               "            if(Control)continue;\n            Lease.Order=0;\n            DressPitch(P,Lease);")

    def test_exhibits_dropped_after_dressing_do_not_prove(self):
        r = self.assert_not_proved(g.SPINDLE, "            DressPitch(P,Lease);\n", "            DressPitch(P,Lease);\n            P.Exhibits.SetNum(0);\n")
        self.assertIn("Exhibits", r.missing[0])

    def test_another_dress_function_called_does_not_prove(self):
        self.assert_not_proved(g.SPINDLE, "            DressPitch(P,Lease);", "            DressFlat(P,Lease);")

    # ---- SY-09: the model
    def test_unchecked_stage_1_step_walks_into_a_still_player(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("of which not hold-checked [1]", r.measured)
        self.assertIn("(-3.3, 1.85) m", r.notes)  # 0.62 m off the walk line: outside her stage 0 lane and the CartBox
        self.assertIn("resumes through a blocker", r.notes)
        self.assertIn("no longer a function of time alone", r.notes)
        self.assertNotIn("function of time only", r.notes)

    def test_stage_1_in_afoot_with_the_lane_still_along_the_row_is_still_disproved(self):
        self.edit(g.PORTER, "const bool Afoot=PorterStage==0 ||", "const bool Afoot=PorterStage==0 || PorterStage==1 ||")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("of which not hold-checked []", r.measured)

    def test_lane_hold_with_a_time_release_is_disproved(self):
        self.edit(g.PORTER, "PorterBlocked(PorterAt,PorterStage<4?Stall->Axis:-Stall->Axis);",
                  "PorterBlocked(PorterAt,PorterStage<4?Stall->Axis:-Stall->Axis) && !(PorterWaiting && Now-PorterWaitSince>3.);")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("reads a clock", r.measured)

    def test_time_release_moved_into_waiting_is_disproved(self):
        self.edit(g.PORTER, "const bool Waiting=Blocked || Parking;",
                  "const bool Waiting=(Blocked && !(PorterWaiting && Now-PorterWaitSince>3.)) || Parking;")
        self.assertEqual(self.verdict(g.sy09).verdict, g.DISPROVED)

    def test_release_hidden_in_a_macro_is_not_passed(self):
        self.edit(g.PORTER, "    TWeakObjectPtr<USkeletalMeshComponent> Porter;",
                  "#define PORTER_HOLD(b) ((b) && !(PorterWaiting && Now-PorterWaitSince>3.))\n    TWeakObjectPtr<USkeletalMeshComponent> Porter;")
        self.edit(g.PORTER, "const bool Blocked=Stall && Afoot && PorterBlocked(PorterAt,PorterStage<4?Stall->Axis:-Stall->Axis);",
                  "const bool Blocked=PORTER_HOLD(Stall && Afoot && PorterBlocked(PorterAt,PorterStage<4?Stall->Axis:-Stall->Axis));")
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        with self.patched("porter_walk_into_r3", lambda run, hold: []):
            self.assertIn(self.verdict(g.sy09).verdict, (g.UNKNOWN, g.DISPROVED))

    def test_stage_1_turned_into_a_jump_is_still_disproved(self):
        self.edit(g.PORTER, "Y=FMath::Lerp(WalkY,1.95,(T-Stages[0])/1.5);Yaw=90.;", "Y=1.95;Yaw=90.;")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("(-3.3, 1.85) m", r.notes)

    def test_hold_clock_wound_on_elsewhere_voids_the_model(self):
        # A release outside TendPorter: after 3 s held, skip her clock past the blocker. Not in the model, so no log counts.
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        self.edit(g.PORTER, "        if(!Cart || PorterParked)return;",
                  "        if(PorterWaiting && FPlatformTime::Seconds()-PorterWaitSince>3.)PorterHeld-=2.;\n        if(!Cart || PorterParked)return;")
        r = self.log_verdict()
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("state written only as modelled", r.missing[0])

    def test_porter_moved_outside_the_schedule_voids_the_model(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        self.edit(g.PORTER, "        if(!Cart || PorterParked)return;",
                  "        if(Porter.IsValid())Porter->AddRelativeLocation(FVector(30.,0.,0.));\n        if(!Cart || PorterParked)return;")
        self.assertEqual(self.log_verdict().verdict, g.UNKNOWN)

    # ---- SY-09: the runtime log, with a model that finds nothing
    def log_verdict(self):
        with self.patched("porter_walk_into_r3", lambda run, hold: []):
            return self.verdict(g.sy09)

    def test_no_log_is_unknown(self):
        r = self.log_verdict()
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("overlaps 0", r.missing[0])

    def test_block_test_log_with_no_overlap_is_unknown_without_trapping(self):
        # Round 4 (hardening): UNKNOWN, not TESTED_ONLY; trapping (the contract's second clause) is not covered.
        self.put("Saved/Logs/Torrid.log", "LogTemp: Display: MOTH porter Wes Claywyn left\n" + GOOD_LEAVE)
        r = self.log_verdict()
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertEqual(r.missing, [g.TRAP_MISSING])

    def test_log_with_an_overlap_is_disproved(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE + GOOD_LEAVE.replace("overlaps 0", "overlaps 3"))
        self.assertEqual(self.log_verdict().verdict, g.DISPROVED)

    def test_logs_that_do_not_count(self):
        for rel, text in (("Docs/AAA/Block.log", GOOD_LEAVE), ("Saved/AAA/Block.txt", GOOD_LEAVE),
                          ("Docs/Spindle/Block.md", GOOD_LEAVE), ("Saved/Logs/Torrid.log", GOOD_LEAVE.replace("waits 2", "waits 0")),
                          (g.SRC + "PorterLog.inl", "// " + GOOD_LEAVE)):
            with self.subTest(rel=rel):
                self.tearDown()
                self.setUp()
                self.put(rel, text)
                self.assertEqual(self.log_verdict().verdict, g.UNKNOWN)

    def test_weakened_overlap_counter_voids_the_log(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        for old, new in (("if((Here-PorterAt).Size()<.45)++PorterOverlaps;", "if((Here-PorterAt).Size()<.01)++PorterOverlaps;"),
                         ("if((Here-PorterAt).Size()<.45)++PorterOverlaps;", "if(false){if((Here-PorterAt).Size()<.45)++PorterOverlaps;}"),
                         ("else {Porter->SetVisibility(false,true);", "else {PorterOverlaps=0;Porter->SetVisibility(false,true);")):
            with self.subTest(new=new[:40]):
                self.tearDown()
                self.setUp()
                self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
                self.edit(g.PORTER, old, new)
                self.assertEqual(self.log_verdict().verdict, g.UNKNOWN)

    def test_seated_onto_a_player_holds_back_tested_only(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        with self.patched("porter_walk_into_r3", lambda run, hold: [(-27.3, 2.47, .3, 0, False, True)]):
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("her seat", r.missing[0])


class R4Fixture(R3Fixture):
    """A copy of the R4_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r4_"))
        shutil.copytree(BASE_R4 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R4 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R4 / g.DOC, self.tmp / g.DOC)

    def tail(self):
        """moth_tail() on the fixture's DressPitch, and the tail's fingerprint as the gate computes it."""
        code = g.blank((self.tmp / g.SPINDLE).read_text(encoding="utf-8"))
        dpb = g.body(code, g.DRESS)
        fp = g.hashlib.sha256(re.sub(r"\s+", "", dpb[dpb.index("if(!Moth)return;"):]).encode()).hexdigest()[:16]
        return code, dpb, fp


COD_LOOP = "    for(int K=0;K<3-Phase;++K)\n"
COD_BOX = "P.Box(CodX,CodY,CodZ+.006,.3,.13,.012,0x8f8a7e,7);"
COD_DECL = "const double CodX=.03*(K%2?-1.:1.),CodY=-.215+.012*K,CodZ=Tall+.061+.015*K;"


class RefuteRound4(R4Fixture):
    """2026-12-18 round 4: EN-07 reads the Moth tail's salt cod, SY-09 models the swept step, the seat and the cart.
    Each EN-07 requirement on a tail item is shown failing on its own: the cod is then not counted, and the evening
    clash with salt-fish order 6 that round 3 found comes back."""

    # ---- EN-07: the salt cod, read from the tail
    def test_salt_cod_is_read_from_the_tail(self):
        code, dpb, fp = self.tail()
        shape, goods, why = g.moth_tail(code, dpb)
        self.assertEqual(shape, "a68737b")
        self.assertEqual(goods, {"morning": {1: ["salt cod"]}, "midday": {1: ["salt cod"]}, "evening": {1: ["salt cod"]}})
        self.assertEqual(why, [])

    def test_salt_cod_tail_proves(self):
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.PROVED, r.notes)
        self.assertIn("Moth tail a68737b", r.measured)
        self.assertIn("'evening': ('salt heap', 'S02+salt cod', 'salt heap')", r.measured)
        self.assertIn("for some Salt {}", r.measured)
        self.assertIn("other salt-fish orders []", r.measured)
        self.assertEqual(r.missing, [])

    def test_no_permit_assignment_meets_the_moth_plan(self):
        # Every order any Salt could give the fish trade (0..11 covers the 0..9 the charter can hold, order 6 included),
        # every phase: the Moth goods match no plan, mirror or not.
        moth = {"morning": ("S02+parcels", "S02+parcels+salt cod", "S02+parcels"), "midday": ("S02", "S02+salt cod", "S02"),
                "evening": ("salt heap", "S02+salt cod", "salt heap")}
        for ph, ids in moth.items():
            for order in range(12):
                with self.subTest(phase=ph, order=order):
                    self.assertNotEqual(g.plan_strict(tuple((x, 1.0) for x in ids)), g.plan_strict(g.stock_plan(0, order)))
        self.assertEqual(g.plan_strict(g.moth_plans()["evening"]), g.plan_strict(g.stock_plan(0, 6)))  # without the cod

    def test_any_tail_edit_is_unknown_until_re_derived(self):
        self.edit(g.SPINDLE, COD_BOX, COD_BOX.replace("0x8f8a7e", "0x8f8a7f"))
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("re-derive moth_tail", r.notes)

    def edited_tail(self, old, new, goods=()):
        """EN-07 with one tail edit accepted as a known tail recording the given goods."""
        self.edit(g.SPINDLE, old, new)
        _, dpb, fp = self.tail()
        # Round 4 (hardening): the cod also needs the rest of DressPitch as read; the edit is accepted there too.
        with self.patched("MOTH_TAIL_CODE", dict(g.MOTH_TAIL_CODE, **{fp: ("edited", goods)})), \
                self.patched("COD_PINS", dict(g.COD_PINS, DressPitch=(g._fp(dpb),))):
            return self.verdict(g.en07)

    def assert_cod_not_counted(self, r, reason=None):
        self.assertEqual(r.verdict, g.UNKNOWN, r.notes)
        self.assertIn("[('Moth evening', 6)]", r.measured)
        if reason:
            self.assertIn(reason, r.measured)

    def test_cod_missing_in_a_phase_is_not_counted_there(self):
        r = self.edited_tail(COD_LOOP, COD_LOOP.replace("K<3-Phase", "K<2-Phase"), ("salt cod",))
        self.assert_cod_not_counted(r, "salt cod not drawn in the evening (2-Phase = 0)")
        self.assertIn("'midday': ('S02', 'S02+salt cod', 'S02')", r.measured)

    def test_degenerate_cod_is_not_counted(self):
        r = self.edited_tail(COD_BOX, COD_BOX.replace(".3,.13,.012", ".005,.005,.012"), ("salt cod",))
        self.assert_cod_not_counted(r, "is degenerate")

    def test_cod_below_the_tray_is_not_counted(self):
        r = self.edited_tail(COD_DECL, COD_DECL.replace("CodZ=Tall+.061+.015*K", "CodZ=Tall+.02+.015*K"), ("salt cod",))
        self.assert_cod_not_counted(r, "below the tray top")

    def test_cod_outside_the_centre_tray_is_not_counted(self):
        r = self.edited_tail(COD_DECL, COD_DECL.replace("CodX=.03*", "CodX=.6+.03*"), ("salt cod",))
        self.assert_cod_not_counted(r, "outside the centre tray")

    def test_conditional_cod_is_not_counted(self):
        r = self.edited_tail(COD_LOOP, "    if(Seed%2)\n" + COD_LOOP)
        self.assert_cod_not_counted(r)

    def test_cod_after_an_early_return_is_not_counted(self):
        r = self.edited_tail(COD_LOOP, "    if(Seed%7==0)return;\n" + COD_LOOP)
        self.assert_cod_not_counted(r)

    def test_cod_after_a_basis_change_is_not_counted(self):
        r = self.edited_tail(COD_LOOP, "    P.Basis(Origin,U,0,true);\n" + COD_LOOP)
        self.assert_cod_not_counted(r)

    def test_parser_and_fingerprint_must_agree(self):
        r = self.edited_tail(COD_LOOP, "    if(Seed%2)\n" + COD_LOOP, ("salt cod",))
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("differ from the recorded", r.notes)

    def test_far_tier_return_after_the_stock_is_unknown(self):
        # The cod must share the stock's Near gate: a Near return between the stock and the tail splits them.
        self.edit(g.SPINDLE, "    if(!Moth)return;\n    // A day's work", "    if(!Near)return;\n    if(!Moth)return;\n    // A day's work")
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN)

    def test_earlier_tails_read_no_tray_goods(self):
        for base in (BASE, BASE_R3):
            with self.subTest(base=str(base)):
                code = g.blank((base / g.SPINDLE).read_text(encoding="utf-8"))
                shape, goods, _ = g.moth_tail(code, g.body(code, g.DRESS))
                self.assertIn(shape, ("36b026d", "gate/r3 186920d"))
                self.assertEqual(goods, {"morning": {}, "midday": {}, "evening": {}})

    # ---- SY-09: the swept step, the seat and the cart
    def test_the_hold_rule_is_read_into_numbers(self):
        hold = g.porter_hold(g.blank((self.tmp / g.PORTER).read_text(encoding="utf-8")))
        self.assertEqual((hold["ahead"], hold["reach"], hold["nearer"], hold["seat"], hold["release"], hold["radius"], hold["pad"]),
                         (.45, .55, True, .6, 3.0, .45, .22))
        self.assertEqual(hold["cart_pull"], (-1.25, 90.0))
        self.assertEqual(hold["cart_spawn"], ("FarX-1.25", "WalkY", 90.0))
        self.assertEqual((min(p[0] for p in hold["parts"]), max(p[1] for p in hold["parts"])), (-.44, .44))
        self.assertAlmostEqual(min(p[2] for p in hold["parts"]), -1.515)

    def test_porter_blocked_by_hand(self):
        hold = {"eps": 1e-6, "ahead": .45, "reach": .55, "nearer": True}
        self.assertTrue(g.porter_blocked((0, 0), (.05, 0), (1.0, 0), hold))     # the step plus 0.45 m comes to 0.5 m
        self.assertFalse(g.porter_blocked((0, 0), (.05, 0), (1.1, 0), hold))    # 0.6 m: clear
        self.assertFalse(g.porter_blocked((0, 0), (.05, 0), (.5, .56), hold))   # 0.56 m beside her line: never held
        self.assertFalse(g.porter_blocked((0, 0), (.05, 0), (-.3, 0), hold))    # behind her: she moves away
        self.assertFalse(g.porter_blocked((0, 0), (0, 0), (.1, 0), hold))       # no step, no hold
        self.assertTrue(g.porter_blocked((0, 0), (0, -.05), (0, -.9), hold))    # across the row (stage 1) too

    def test_cart_passes_through_a_player_beside_the_walk_line(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("0 walking (0 after the parking hold), 0 seated onto", r.measured)
        self.assertIn("the cart passes through them", r.notes)
        self.assertIn(", 3.1) m", r.notes)  # 0.63 m off the 2.47 m walk line: outside her reach, inside the cart's
        self.assertIn("ParkCart checks only CartBox", r.notes)
        self.assertIn("a moving player", r.notes)

    def test_her_own_hold_never_walks_into_a_still_player(self):
        po = (self.tmp / g.PORTER).read_text(encoding="utf-8")
        model = g.porter_model(po)
        hold = g.porter_hold(g.blank(po))
        for speed in (.3, 1.11, 3.34):
            with self.subTest(speed=speed):
                hits = g.porter_walk_into(g.porter_run(model, speed), hold)
                self.assertEqual([h for h in hits if h[5] in ("walk", "seated")], [])
                self.assertTrue([h for h in hits if h[5] == "cart pass"])

    def test_a_shorter_reach_walks_into_a_still_player(self):
        self.edit(g.PORTER, "return D<.55 && D<(Who-From).Size();", "return D<.3 && D<(Who-From).Size();")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertNotIn(" 0 walking", r.measured)
        self.assertIn("She walks to", r.notes)

    def test_a_smaller_seat_radius_seats_her_onto_a_player(self):
        self.edit(g.PORTER, "if((Here-Seat).Size()<.6)return false;", "if((Here-Seat).Size()<.2)return false;")
        r = self.verdict(g.sy09)
        self.assertNotIn(", 0 seated onto", r.measured)

    def test_clock_release_of_the_step_hold_is_disproved(self):
        self.edit(g.PORTER, "const bool Blocked=Stall && PorterBlocked(PorterAt,Next);",
                  "const bool Blocked=Stall && PorterBlocked(PorterAt,Next) && !(PorterWaiting && Now-PorterWaitSince>3.);")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("reads a clock", r.measured)

    def test_clock_in_the_seat_check_is_disproved(self):
        self.edit(g.PORTER, "if((Here-Seat).Size()<.6)return false;", "if((Here-Seat).Size()<.6 && FPlatformTime::Seconds()<9.)return false;")
        self.assertEqual(self.verdict(g.sy09).verdict, g.DISPROVED)

    def test_shapes_the_model_does_not_read_are_unknown(self):
        for old, new in (("if(Pulling && Cart)Cart->SetRelativeTransform(PorterPlace(X-1.25,Y,90.));",
                          "if(Pulling && Cart)Cart->SetRelativeTransform(PorterPlace(X-1.25,Y,90.));Cart->AddRelativeLocation(FVector(1.,0.,0.));"),
                         ("P.Box(.16,-.1,.69,.22,.2,.06,Ice,7);", "P.Box(.16,-.1,.69,.22,.2,.06,Ice,7);P.Face(0,0,1,1,1,Ice,7);"),
                         ("    TWeakObjectPtr<USkeletalMeshComponent> Porter;", "#define PorterSeatFree(S) true\n    TWeakObjectPtr<USkeletalMeshComponent> Porter;"),
                         ("        PorterWaiting=Waiting;", "        PorterWaiting=Waiting;PorterDue=false;"),
                         ("PorterAt=Next;", "PorterAt=Next;PorterAt.X+=.1;"),
                         ("if(PorterDue)return;", "if(PorterDue && PorterHeld<1.)return;"),
                         ("if(Stall && CartBox(*Stall).Contains(Here))return;", "")):
            with self.subTest(new=new[:50]):
                self.tearDown()
                self.setUp()
                self.edit(g.PORTER, old, new)
                r = self.verdict(g.sy09)
                self.assertIn(r.verdict, (g.UNKNOWN, g.DISPROVED))
                self.assertIn("unparseable", r.measured)

    # ---- SY-09: the verdict rules once the model finds nothing
    def clean_model(self, hits=()):
        return self.patched("porter_walk_into", lambda run, hold: list(hits))

    def test_clean_model_and_a_good_log_is_unknown_without_trapping(self):
        # Round 4 (hardening): no longer TESTED_ONLY. The contract also asks that the player is never trapped, which
        # neither the model nor the leave line covers, so a clean model and a clean log leave SY-09 UNKNOWN.
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        with self.clean_model():
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertEqual(r.missing, [g.TRAP_MISSING])

    def test_clean_model_without_a_log_is_unknown(self):
        with self.clean_model():
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("overlaps 0", r.missing[0])

    def test_clean_model_and_an_overlap_log_is_disproved(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE.replace("overlaps 0", "overlaps 2"))
        with self.clean_model():
            self.assertEqual(self.verdict(g.sy09).verdict, g.DISPROVED)

    def test_logs_in_the_gate_folders_or_with_no_hold_do_not_count(self):
        for rel, text in (("Docs/AAA/Block.log", GOOD_LEAVE), ("Saved/AAA/Block.txt", GOOD_LEAVE),
                          ("Saved/Logs/Torrid.log", GOOD_LEAVE.replace("waits 2", "waits 0"))):
            with self.subTest(rel=rel):
                self.tearDown()
                self.setUp()
                self.put(rel, text)
                with self.clean_model():
                    self.assertEqual(self.verdict(g.sy09).verdict, g.UNKNOWN)

    def test_placed_onto_at_spawn_holds_back_tested_only(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        for kind in ("seated", "cart spawn"):
            with self.subTest(kind=kind), self.clean_model([(-28.0, 2.47, .1, -1, False, kind)]):
                r = self.verdict(g.sy09)
                self.assertEqual(r.verdict, g.UNKNOWN)
                self.assertIn("kept clear", r.missing[0])

    def test_even_a_token_cart_runs_over_a_player_behind_her(self):
        # A token cart (10 cm square at its origin) misses everyone beside her line and is never parked onto anyone, but
        # it still trails 1.25 m behind her: a player standing on her line just behind her seat is not in her way, so
        # she is seated and walks off, and the cart she pulls rolls through them.
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        with self.patched("cart_parts", lambda code: [(-.05, .05, -.05, .05, "box")]):
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED, r.notes)
        self.assertIn("0 parked onto", r.measured)
        self.assertIn("the cart passes through them", r.notes)

TAIL_CUT = "    if(!Moth)return;\n"
FAKE_DEAD = "#if 0 /*\n*/ || 1\n{}#endif\n"


class RefuteRound4Hardening(R4Fixture):
    """2026-12-18 round 4, after the refuters: each test is one attack that got through the first round 4 gate (42250cc),
    with the patch the refuter used. EN-07 must not stay PROVED and SY-09 must not report better than the source is."""

    def en07_not_proved(self, why=None):
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN, r.measured[-300:])
        if why:
            self.assertIn(why, r.measured + r.notes)
        return r

    # ---- EN-07: the preprocessor and the line splice
    def test_fake_dead_block_with_a_live_return_in_the_tail(self):  # attack 9
        self.edit(g.SPINDLE, TAIL_CUT, TAIL_CUT + FAKE_DEAD.format("    if(Phase==MarketEvening)return;\n"))
        self.en07_not_proved("carries a preprocessor directive")

    def test_fake_dead_block_defining_a_macro_in_the_tail(self):  # attack 20
        self.edit(g.SPINDLE, "    for(int K=0;K<3-Phase;++K)\n", FAKE_DEAD.format("#define Phase (Phase+1)\n") + "    for(int K=0;K<3-Phase;++K)\n")
        self.en07_not_proved("carries a preprocessor directive")

    def test_fake_dead_block_between_the_stock_and_the_tail(self):  # attack 19
        self.edit(g.SPINDLE, TAIL_CUT, FAKE_DEAD.format("    if(Moth)P.Alt-=5.;\n") + TAIL_CUT)
        self.en07_not_proved("carries a preprocessor directive")

    def test_a_backslash_splice_is_unparsed(self):
        self.edit(g.SPINDLE, TAIL_CUT, TAIL_CUT + "    // the cod, three by morning \\\n")
        self.en07_not_proved("backslash line splice")

    def test_tail_compiled_out_by_an_undefined_ifdef(self):  # attack 11
        sp = (self.tmp / g.SPINDLE).read_text(encoding="utf-8")
        m = re.search(g.DRESS, sp)
        _, end = g.brace_body(sp, sp.index("{", m.end()))
        sp = sp[:end - 1] + "}\n#else\n}\n#endif" + sp[end:]
        (self.tmp / g.SPINDLE).write_text(sp.replace(TAIL_CUT, "#ifdef TORRID_NEVER_DEFINED\n" + TAIL_CUT, 1), encoding="utf-8")
        self.en07_not_proved("holds no preprocessor directive")

    def test_spindle_included_under_a_condition(self):
        self.edit(g.BOROUGH, '#include "Spindle.inl"\n', '#if defined(TORRID_MODEL_ONLY)\n#include "Spindle.inl"\n#else\n#include "SpindleShip.inl"\n#endif\n')
        self.en07_not_proved("included once, outside any #if")

    def test_macro_in_a_dead_block_or_a_build_definition_still_counts(self):
        for rel, old, new in ((g.BOROUGH, "struct FBatch\n", "#if 0\n#define Tall 0\n#endif\nstruct FBatch\n"),
                              (SRC_BUILD, "PublicDependencyModuleNames", 'PublicDefinitions.Add("Phase=3");\n        PublicDependencyModuleNames')):
            with self.subTest(rel=rel):
                self.tearDown()
                self.setUp()
                self.edit(rel, old, new)
                self.en07_not_proved("no macro named like an identifier DressPitch reads")

    # ---- EN-07: the pen's basis, the phase, and the code the cod is drawn through
    def test_writes_to_the_pen_or_the_phase_before_the_tail(self):  # attacks 10, 16, 17, 12
        for line in ("    if(Moth)P.Alt-=5.;\n", "    if(Moth&&Phase==MarketEvening)P.Base+=U*50.;\n",
                     "    P.Contour=Moth;P.Alt=-100;\n", "    if(Moth)const_cast<int&>(Phase)=3;\n"):
            with self.subTest(line=line):
                self.tearDown()
                self.setUp()
                self.edit(g.SPINDLE, TAIL_CUT, line + TAIL_CUT)
                self.en07_not_proved("salt cod not counted: the salt cod is drawn through ['DressPitch']")

    def test_pen_that_skips_the_cod(self):  # attacks 13, 18
        for old, new in (("        Z Q[]={World(A),World(C),World(D),World(E)};", "        if(RGB==0xd8cdb0)return;\n        Z Q[]={World(A),World(C),World(D),World(E)};"),
                         ("if(Norm.IsNearlyZero())return;", "if(Norm.IsNearlyZero()||(Style==7&&FMath::Abs(Norm.Z)>.99&&A.Z>.95&&A.Z<1.1))return;")):
            with self.subTest(new=new[:40]):
                self.tearDown()
                self.setUp()
                self.edit(g.BOROUGH, old, new)
                self.en07_not_proved("salt cod not counted: the salt cod is drawn through ['FPen']")

    def test_caller_drops_the_moth_geometry(self):  # attack 15b
        self.edit(g.SPINDLE, "            DressPitch(P,Lease);\n",
                  "            DressPitch(P,Lease);\n            if(Lease.Title.StartsWith(TEXT(\"Moth Salt Fish\")))P.B[7].Indices.Reset();\n")
        self.en07_not_proved("salt cod not counted: the salt cod is drawn through ['SpindleRows']")

    def test_geometry_removed_anywhere_else(self):
        self.edit(g.MOTH, "        TendPorter();", "        if(auto* B=Blocks.Find({-12,4}))for(auto& G:B->Solid)G.Half*=1.;TendPorter();")
        self.assertEqual(self.verdict(g.en07).verdict, g.PROVED)  # an edit that touches no geometry changes nothing
        self.tearDown()
        self.setUp()
        self.edit(g.SRC + "BoroughCanopy.inl", "    FBatch& G=P.B[FPen::Suncloth];", "    P.B[7].Indices.SetNum(0);FBatch& G=P.B[FPen::Suncloth];")
        self.en07_not_proved("the statements that can change pen geometry")

    def test_phase_outside_the_three_values(self):  # attack 14
        self.edit(g.MOTH, "        GMarketPhase=Phase;\n        return Phase;", "        GMarketPhase=Phase+(Phase==MarketEvening);\n        return Phase;")
        self.en07_not_proved("GMarketPhase written only as read")

    # ---- SY-09: the run logs
    def test_a_quoted_leave_line_is_not_a_run(self):  # attack 1a (prose quote)
        self.put("Docs/notes.txt", "expected NOT: MOTH porter waits 2 held 4.1 s overlaps 0 residents 0\n")
        with self.patched("porter_walk_into", lambda run, hold: []):
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("run logs with the leave line 0", r.measured)

    def test_a_failing_log_counts_whatever_its_letter_case(self):  # attack 1c
        self.put("Saved/Logs/a.txt", GOOD_LEAVE)
        self.put("Saved/Logs/real.LOG", GOOD_LEAVE.replace("overlaps 0", "overlaps 7"))
        with self.patched("porter_walk_into", lambda run, hold: []):
            self.assertEqual(self.verdict(g.sy09).verdict, g.DISPROVED)

    # ---- SY-09: what the model reads must be what is built
    def sy09_unparsed(self, why):
        r = self.verdict(g.sy09)
        self.assertEqual(r.measured, "evidence unparseable", r.notes)
        self.assertIn(why, r.notes)

    def test_counter_reset_through_a_neighbouring_field(self):  # attacks 5b, 5c
        for line in ("(&PorterBrushes)[-1]=0;", "FMemory::Memzero(&PorterBrushes-1,sizeof(int));"):
            with self.subTest(line=line):
                self.tearDown()
                self.setUp()
                self.edit(g.MOTH, "        TendPorter();", "        " + line + "TendPorter();")
                self.sy09_unparsed("no address of porter state")

    def test_raw_memory_write_elsewhere(self):
        self.edit(g.MOTH, "        TendPorter();", "        FMemory::Memzero(this,8);TendPorter();")
        self.sy09_unparsed("write memory by address")

    def test_modelled_body_under_an_ifdef(self):  # attack 6
        self.edit(g.PORTER, "    bool PorterBlocked(const V& From,const V& To)const\n    {",
                  "    bool PorterBlocked(const V& From,const V& To)const\n#ifdef TORRID_PORTER_MODEL_ONLY\n    {")
        self.edit(g.PORTER, "        return false;\n    }\n    // She is seated", "        return false;\n    }\n#else\n    {return false;}\n#endif\n    // She is seated")
        self.sy09_unparsed("holds no preprocessor directive")

    def test_cart_moved_or_resized_outside_the_model(self):  # attack 7
        for rel, old, new in ((g.MOTH, "        TendPorter();", "        TendPorter();if(Cart)Cart->SetRelativeScale3D(FVector(3.));"),
                              (g.MOTH, "        TendPorter();", "        TendPorter();if(Cart)Cart->ResetRelativeTransform();"),
                              (g.MOTH, "        TendPorter();", "        TendPorter();if(Cart)Cart->MoveComponent(FVector(100.,0.,0.),FQuat::Identity,false);"),
                              (g.MOTH, "        TendPorter();", "        TendPorter();if(IceCarried)IceCarried->SetRelativeScale3D(FVector(3.));"),
                              (g.MOTH, "        TendPorter();", "        TendPorter();if(Porter.IsValid())Porter->SetRelativeScale3D(FVector(3.));")):
            with self.subTest(new=new[-50:]):
                self.tearDown()
                self.setUp()
                self.edit(rel, old, new)
                self.sy09_unparsed("moved only")

    def test_a_shadowing_local_in_seat_or_tend_porter(self):  # attack 8
        for old, new in (("        const auto* B=Blocks.Find({-12,4});\n        const FSpindle* Stall=MothPitch();\n        if(!Stall || !B || !B->Mesh)",
                          "        const double FarX=-60.;\n        const auto* B=Blocks.Find({-12,4});\n        const FSpindle* Stall=MothPitch();\n        if(!Stall || !B || !B->Mesh)"),
                         ("        const double Beat=4.5;", "        const double Beat=4.5,WalkY=3.6;")):
            with self.subTest(new=new[:40]):
                self.tearDown()
                self.setUp()
                self.edit(g.PORTER, old, new)
                self.sy09_unparsed("as read on a68737b")

    # ---- SY-09: the model's new pieces
    def test_the_carried_ice_swings_into_a_still_player(self):
        po = (self.tmp / g.PORTER).read_text(encoding="utf-8")
        hold = g.porter_hold(g.blank(po))
        self.assertEqual([tuple(round(v, 4) for v in p[:4]) for p in hold["ice"]], [(-.169, .169, .21, .47), (-.1742, .1742, .314, .366)])
        self.assertEqual((hold["yaw"][1], hold["carry"][1], hold["carry"][3]), (90., True, False))
        hits = g.porter_walk_into(g.porter_run(g.porter_model(po), 1.11), hold)
        ice = {(h[0], h[1]): h for h in hits if h[5] == "ice"}
        self.assertIn((-3.3, 3.1), ice)  # 0.63 m off her line, behind her as she steps to the counter; she faces +Y
        self.assertEqual(ice[(-3.3, 3.1)][3], 1)
        seated = {(h[0], h[1]) for h in hits if h[5] == "ice seated"}
        self.assertIn((-26.45, 2.2), seated)  # outside the 0.6 m seat check, inside the ice's reach on her first frame

    def test_ice_alone_disproves(self):
        # With every cart finding left out, the ice she carries still reaches a still player.
        real = g.porter_walk_into
        with self.patched("porter_walk_into", lambda run, hold: [h for h in real(run, hold) if not h[5].startswith("cart")]):
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED, r.notes)
        self.assertIn("0 pulled through, 0 parked onto", r.measured)
        self.assertIn("The ice block she carries reaches a player standing still at (-3.3, 3.1) m in stage 1", r.notes)

    def test_midday_draws_the_cart_onto_a_player(self):
        po = (self.tmp / g.PORTER).read_text(encoding="utf-8")
        hits = g.porter_walk_into(g.porter_run(g.porter_model(po), 1.11), g.porter_hold(g.blank(po)))
        midday = {(h[0], h[1]) for h in hits if h[5] == "cart midday"}
        self.assertIn((-3.65, -1.25), midday)  # the handles, outside CartBox
        self.assertIn("drawn onto when a midday starts", self.verdict(g.sy09).measured)

    def test_placed_onto_only_is_unknown_and_names_trapping(self):
        self.put("Saved/Logs/Torrid.log", GOOD_LEAVE)
        for kind in ("ice seated", "cart midday"):
            with self.subTest(kind=kind), self.patched("porter_walk_into", lambda run, hold, kind=kind: [(-26.45, 2.2, .1, 0, False, kind)]):
                r = self.verdict(g.sy09)
                self.assertEqual(r.verdict, g.UNKNOWN)
                self.assertIn("kept clear", r.missing[0])
                self.assertIn(g.TRAP_MISSING, r.missing)


SRC_BUILD = g.SRC + "Torrid.Build.cs"


class CodeReadFamily(Fixture):
    """Exhaustive reads of committed source (gear ratio, phase table, keys, audio path)."""

    def test_gear_ratio_good(self):
        self.assertEqual(self.verdict(g.en05).verdict, g.PROVED)

    def test_gear_ratio_broken(self):
        self.edit(g.MOTH, "-HelperTheta*.5", "-HelperTheta*.4")
        self.assertEqual(self.verdict(g.en05).verdict, g.DISPROVED)

    def test_phase_table_good(self):
        self.assertEqual(self.verdict(g.ch07).verdict, g.PROVED)

    def test_phase_table_broken(self):
        self.edit(g.MOTH, "{{0,1,0},{1,2,3},{4,1,4}}", "{{0,1,0},{1,2,2},{4,1,4}}")
        self.assertEqual(self.verdict(g.ch07).verdict, g.DISPROVED)

    def test_greeting_cut_good(self):
        self.assertEqual(self.verdict(g.ch10).verdict, g.PROVED)

    def test_greeting_cut_broken(self):
        self.edit(g.MOTH, "if(Customer && Segment!=MothGreeting)Orso->SetPosition(float(MothGreeting*MothAction+Rest),false);",
                  "if(Customer && Segment!=MothGreeting)Orso->SetPosition(float(Rest),false);")
        self.assertEqual(self.verdict(g.ch10).verdict, g.DISPROVED)

    def test_docket_keys_good(self):
        self.assertEqual(self.verdict(g.sy03).verdict, g.PROVED)

    def test_docket_keys_broken(self):
        self.edit(g.VISIT, "if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)) && (R.CallBell() || R.ReadPitch()))",
                  "if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Bottom)) && (R.CallBell() || R.ReadPitch()))")
        self.assertEqual(self.verdict(g.sy03).verdict, g.DISPROVED)

    def test_spatial_path_good(self):
        self.assertEqual(self.verdict(g.au01).verdict, g.PROVED)

    def test_spatial_path_broken(self):
        self.edit(g.TIDE, "A.bSpatialize = true;", "A.bSpatialize = false;")
        self.assertEqual(self.verdict(g.au01).verdict, g.DISPROVED)

    def test_music_restart_fixed(self):
        self.edit(g.TIDE, "    TidePcm::FadeGroup(Cues,TEXT(\"Trade\"),.28f);",
                  "    if (TidePcm::Locations[Next].Music == TidePcm::Locations[Area].Music) { Area = Next; return; }\n"
                  "    TidePcm::FadeGroup(Cues,TEXT(\"Trade\"),.28f);")
        self.assertEqual(self.verdict(g.au08).verdict, g.PROVED)

    def test_music_restart_committed(self):
        self.assertEqual(self.verdict(g.au08).verdict, g.DISPROVED)

    def test_named_proprietor_good(self):
        # 2026-12-18: the sink must be reachable, so NamePorter() now needs a caller (it had none here before).
        self.edit(g.RUN, 'Notice=FString::Printf(TEXT("Ice tally     Paid',
                  'Notice=FString::Printf(TEXT("Orso Moth\'s ice tally     Paid')
        self.edit(g.PORTER, "    void ParkCart()", "    void NamePorter(){Notice=PorterName;}\n    void ParkCart()")
        self.edit(g.PORTER, "if(Stage==1 && Cart)ParkCart();", "if(Stage==1 && Cart){ParkCart();NamePorter();}")
        self.assertEqual(self.verdict(g.ch15).verdict, g.PROVED)

    def test_named_proprietor_committed(self):
        self.assertEqual(self.verdict(g.ch15).verdict, g.DISPROVED)

    def test_layered_clothes_good(self):
        self.edit(g.VENDORS, "if(!Her)for(const TCHAR* Part:", "for(const TCHAR* Part:")
        self.edit(g.PORTER, "C->PlayAnimation(PorterWalk,true);", "C->PlayAnimation(PorterWalk,true);Coat->SetLeaderPoseComponent(C);")
        self.assertEqual(self.verdict(g.ch04).verdict, g.PROVED)

    def test_layered_clothes_committed(self):
        self.assertEqual(self.verdict(g.ch04).verdict, g.DISPROVED)


class ModelFamily(Fixture):
    """Small exact models replayed from the code (castings, porter schedule, docket order)."""

    def test_castings_good(self):
        self.assertEqual(self.verdict(g.en02).verdict, g.PROVED)

    def test_castings_broken(self):
        self.edit(g.SPINDLE, "if(!Moth || Phase<MarketEvening || N==0)", "if(!Moth || Phase<=MarketEvening || N==0)")
        r = self.verdict(g.en02)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("[4, 4, 4]", r.measured)

    def test_porter_schedule_good(self):
        # 2026-12-18: a positive carry alone (CartX=-1.0) no longer passes: the old stage 5 steps 0.52 m sideways,
        # which the position model now catches (see test_positive_carry_with_sideways_step_fails). The good shape
        # is the fix's: FMath::Abs carry and a stage 5 that eases Y back to the walk.
        self.edit(g.PORTER, "const double Carry=(CartX+1.35)", "const double Carry=FMath::Abs(CartX+1.35)")
        self.edit(g.PORTER, "(T-Stages[4])/Haul);Y=WalkY;", "(T-Stages[4])/Haul);Y=FMath::Lerp(1.95,WalkY,FMath::Min(1.,(T-Stages[4])/1.5));")
        r = self.verdict(g.ch12)
        self.assertIn("stages reached [0, 1, 2, 3, 4, 5, 6]", r.measured)
        self.assertIn("largest position jump 0.00 m", r.measured)
        self.assertEqual(r.verdict, g.UNKNOWN)  # code clauses hold; the run log is still required
        self.assertTrue(r.missing)

    def test_positive_carry_with_sideways_step_fails(self):
        self.edit(g.PORTER, "CartX=-3.3,", "CartX=-1.0,")
        r = self.verdict(g.ch12)
        self.assertIn("stages reached [0, 1, 2, 3, 4, 5, 6]", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("largest position jump 0.52 m (stage 4->5", r.measured)

    def test_porter_schedule_committed(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("stages reached [0, 1, 3, 5, 6]", r.measured)

    def test_docket_orders_good(self):
        r = self.verdict(g.sy02)
        self.assertEqual(r.verdict, g.PROVED)
        self.assertIn("384/384", r.measured)

    def test_docket_orders_changed_code(self):
        self.edit(g.RUN, "Total+=Clippings.Contains(Flag)||Pawn->Has(Flag);", "Total+=1;")
        self.assertEqual(self.verdict(g.sy02).verdict, g.UNKNOWN)  # the proven model no longer matches

    def test_market_clock_good_code(self):
        r = self.verdict(g.ch11)
        self.assertIn("['Midday', 'Midday', 'Evening', 'Evening', 'Morning']", r.measured)
        self.assertEqual(r.verdict, g.UNKNOWN)

    def test_market_clock_broken(self):
        self.edit(g.MOTH, "MarketStart=FPlatformTime::Seconds()-MarketDay/3.;", "MarketStart=FPlatformTime::Seconds()-MarketDay/3.*0.;")
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)  # unrecognised clock is never PROVED

    def test_route_shows_delivery_good(self):
        self.edit(g.PORTER, "FarX=-27.;", "FarX=-200.;")
        # Round 5 (second refuter): 'not gone yet' in the model is not 'shown'; only a bound morning bench log shows it.
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertTrue(any("Ice cart stop" in m for m in r.missing), r.missing)

    def test_route_shows_delivery_committed(self):
        self.assertEqual(self.verdict(g.fp10).verdict, g.DISPROVED)


class RecordFamily(Fixture):
    """Checks over the committed Bench*.json / BenchCompareChimes.json / VendorPerf.json records."""

    def test_stand_good(self):
        for _, _, rel in g.BENCH:
            self.jedit(rel, lambda d: [s.__setitem__("stand", True) for s in d["stops"]])
        self.assertEqual(self.verdict(g.sy07).verdict, g.TESTED_ONLY)

    def test_stand_committed(self):
        r = self.verdict(g.sy07)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("Skyline frame 3600 stand false", r.notes)

    def test_frame_delta_good(self):
        self.assertEqual(self.verdict(g.fp06).verdict, g.TESTED_ONLY)

    def test_frame_delta_broken(self):
        def worse(d):
            d["Evening"]["stops"][3]["meanDelta"] = 4.2
            d["worstMeanDelta"] = 4.2
        self.jedit(g.D + "BenchCompareChimes.json", worse)
        self.assertEqual(self.verdict(g.fp06).verdict, g.DISPROVED)

    def test_prompts_good(self):
        self.assertEqual(self.verdict(g.sy08).verdict, g.TESTED_ONLY)

    def test_prompts_broken(self):
        self.jedit(g.D + "BenchMiddayChimes.json", lambda d: d["stops"][5].__setitem__("prompt", False))
        self.assertEqual(self.verdict(g.sy08).verdict, g.DISPROVED)

    def test_room_good(self):
        self.edit(g.AUDIO, "const bool InMarket=(Here-Stall->Centre).Size()<70.;", "const bool InMarket=InCharter(Here);")
        for _, _, rel in g.BENCH:
            self.jedit(rel, lambda d: [s.__setitem__("audio", s["audio"].replace("room street", "room Old Chimes"))
                                       for s in d["stops"] if s["name"] == "Instruments"])
        self.assertEqual(self.verdict(g.au03).verdict, g.TESTED_ONLY)

    def test_room_committed(self):
        r = self.verdict(g.au03)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("Instruments frame 2568", r.notes)

    def test_npc_band_good(self):
        self.jedit(g.D + "VendorPerf.json", lambda d: d["frameTimeMs"]["LodMoth"].__setitem__(
            "vendors", ["15 triangles 300000 maps 24 bytes 1 near 450000 full 4187960"]))
        self.assertNotEqual(self.verdict(g.ch14).verdict, g.DISPROVED)

    def test_npc_band_committed(self):
        self.assertEqual(self.verdict(g.ch14).verdict, g.DISPROVED)


class TowerFamily(Fixture):
    """Tower family assignment and the per-pair attribute comparison."""

    def test_families_good(self):
        self.edit(g.FACADES, "else if(Family==TowerBell){Tiers=2;", "else if(Family==TowerBell){Tiers=4;")
        self.assertEqual(self.verdict(g.en09).verdict, g.PROVED)

    def test_families_committed(self):
        r = self.verdict(g.en09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("('Pressure', 'Bell')", r.measured)

    def test_neighbour_pass_good(self):
        self.edit(g.TOWERS, "static int VeyTowerFamily(const FLot& L)", "static int VeyTowerFamily(const FLot& L,const FLot* Neighbour)")
        self.edit(g.DOC, "the lower floors of the towers are unchanged", "the lower floors now vary")
        self.edit(g.DOC, "towers whose lower floors repeat, ", "")
        self.assertEqual(self.verdict(g.en10).verdict, g.PROVED)

    def test_neighbour_pass_committed(self):
        self.assertEqual(self.verdict(g.en10).verdict, g.DISPROVED)


class DocsAndProvenanceFamily(Fixture):
    """Spindle.md completeness, recorded restore result and record provenance."""

    def test_doc_good(self):
        p = self.tmp / g.DOC
        text = p.read_text(encoding="utf-8")
        for old, new in (("PORTER_TABLE", "| porter | table |"), ("DECAL_TABLE", "| decal | table |"),
                         ("no daily routine yet; the game exposes no clock", "a market clock drives his day"),
                         ("skipped two times in three", "skipped three times in four"),
                         ("no ice porter", "a porter"), ("no delivery discrepancy", "a delivery discrepancy")):
            text = text.replace(old, new)
        p.write_text(text, encoding="utf-8")
        self.assertEqual(self.verdict(g.fp15).verdict, g.PROVED)

    def test_doc_committed(self):
        self.assertEqual(self.verdict(g.fp15).verdict, g.DISPROVED)

    def test_restore_record_removed(self):
        self.edit(g.DOC, "`Tools/restore_runtime.py --verify` now stops at `SK_EX_Mara.uasset`", "Restore notes")
        r = self.verdict(g.fp14)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertTrue(r.missing)

    def test_restore_record_committed(self):
        self.assertEqual(self.verdict(g.fp14).verdict, g.DISPROVED)

    def test_provenance_good(self):
        editor = json.loads((self.tmp / g.D / "BenchMorning.json").read_text())["module"]
        packaged = json.loads((self.tmp / g.D / "BenchMorningChimes.json").read_text())["module"]
        self.jedit(g.MOTHJSON, lambda d: d.__setitem__("module", editor))
        self.jedit(g.D + "Street.json", lambda d: d.__setitem__("module", packaged))
        original = g.Repo.git
        g.Repo.git = lambda self, *a: (0, "")  # stands in for an empty `git diff 5abdae9 HEAD -- Source`
        try:
            self.assertEqual(self.verdict(g.fp21).verdict, g.PROVED)
        finally:
            g.Repo.git = original

    def test_provenance_committed(self):
        self.assertEqual(self.verdict(g.fp21).verdict, g.DISPROVED)


class MissingEvidenceFamily(Fixture):
    """Missing evidence is UNKNOWN, never PROVED, and makes the gate exit non-zero."""

    def test_missing_bench_file(self):
        (self.tmp / g.D / "BenchEveningChimes.json").unlink()
        for check in (g.sy07, g.sy08, g.au01, g.fp10, g.ch01):
            r = self.verdict(check)
            self.assertEqual(r.verdict, g.UNKNOWN, check.__name__)
            self.assertIn(g.D + "BenchEveningChimes.json", r.missing)

    def test_missing_source(self):
        (self.tmp / g.MOTH).unlink()
        for check in (g.en05, g.ch07, g.ch10):
            self.assertEqual(self.verdict(check).verdict, g.UNKNOWN, check.__name__)

    def test_gate_fails_when_only_evidence_is_missing(self):
        # A check set that would otherwise prove: remove its evidence and run main's decision.
        good = g.run_checks(self.tmp, [g.en05, g.sy03])
        self.assertEqual(g.failing(good), [])
        (self.tmp / g.VISIT).unlink()
        bad = g.run_checks(self.tmp, [g.en05, g.sy03])
        self.assertEqual([x.id for x in g.failing(bad)], ["SY-03"])

    def test_listed_obligations_are_never_proved(self):
        for x in g.listed():
            self.assertIn(x.verdict, (g.TESTED_ONLY, g.UNKNOWN))
            self.assertFalse(x.mandatory and x.kind == "deterministic")


class R5Fixture(R3Fixture):
    """A copy of the R5_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r5_"))
        shutil.copytree(BASE_R5 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R5 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R5 / g.DOC, self.tmp / g.DOC)

    def repo(self):
        return g.Repo(self.tmp)


class RefuteRound5(R5Fixture):
    """2026-12-18 round 5: CH-12/FP-10 read Beat=ExchangeBeat() (both values), SY-09 models the e22c58a porter (sweeps,
    seat, parking and the drawn cart and ice). The pinned shapes of rounds 3 and 4 keep their verdicts (RefuteRound3/4)."""

    def test_exchange_beats_read(self):
        r = self.repo()
        self.assertEqual(g.exchange_beats(r.text(g.EXCHANGE), g.source_texts(r)), (11.0, 4.5))
        model = g.read_porter_model(r, r.text(g.PORTER))
        self.assertEqual(model["beats"], (11.0, 4.5))

    def test_exchange_pin_edit_is_unknown(self):
        self.edit(g.EXCHANGE, "double ExchangeBeat()", "double ExchangeBeat()//\n", 1)
        self.assertEqual(self.verdict(g.ch12).verdict, g.UNKNOWN)  # comment only: still parses
        text = (self.tmp / g.EXCHANGE).read_text(encoding="utf-8")
        body = g.body(g.blank(text), r"bool CheckExchange\(\)")
        first = body.strip().split(";")[0] + ";"
        self.edit(g.EXCHANGE, first, first + "ExchangeReady=true;")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("CheckExchange as read on e22c58a", r.missing[0])
        # Round 5 (second refuter): FP-10's film records disprove it whether or not the porter model parses.
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("porter model unread", r.measured)

    def test_exchange_extra_latch_write_is_unknown(self):
        self.edit(g.PORTER, "    void PutCart(double X,double Y,double Yaw,bool Show)\n",
                  "    void Relatch(){ExchangeChecked=false;}\n    void PutCart(double X,double Y,double Yaw,bool Show)\n")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("ExchangeChecked/ExchangeReady written only in CheckExchange", r.missing[0])

    def test_ch12_parses_both_beats(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("ExchangeBeat() 11 or 4.5 s, both modelled", r.measured)
        self.assertIn("stages [1, 5]", r.measured)
        self.assertTrue(any("walk check that samples the stage [1, 5]" in m for m in r.missing))
        self.put(g.RUNS + "Morning/Run.log", PORTER_LOG)
        self.assertTrue(any("no run.json in any of the 1 run folders" in m for m in self.verdict(g.ch12).missing))

    def test_fp10_parses_and_film_mismatch_disproves(self):
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("editor film sha == Films.json [('Morning', False)", r.measured)

    def test_sy09_r5_model_clean_is_unknown(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("0 by her, 0 by the ice, 0 by the pulled cart, 0 parked onto, 0 drawn onto at midday, 0 on her first frame",
                      r.measured)
        self.assertIn("Beat 11 and 4.5 s modelled", r.measured)
        self.assertIn(g.TRAP_MISSING_R5, r.missing)
        self.assertTrue(any("block-test log" in m for m in r.missing))

    def test_sy09_r5_pinned_function_edit_is_unknown(self):
        self.edit(g.PORTER, "    void PutCart(double X,double Y,double Yaw,bool Show)\n    {\n",
                  "    void PutCart(double X,double Y,double Yaw,bool Show)\n    {\n        Show=true;\n")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("PutCart as read on e22c58a", r.missing[0])

    def test_sy09_r5_small_pad_disproves(self):
        self.edit(g.PORTER, "PorterPad=.35,", "PorterPad=.1,")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("Counterexample: a player standing still", r.notes)

    def test_sy09_r5_extra_cart_put_is_unknown(self):
        self.edit(g.PORTER, "        PutCart(CartX,CartY,0.,true);\n", "        PutCart(CartX,CartY,0.,true);\n        PutCart(CartX,CartY+1.,0.,true);\n")
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("the cart is put only where modelled", r.missing[0])

    def test_sy09_r5_model_finds_weakened_hold(self):
        r = self.repo()
        po = r.text(g.PORTER)
        hold = g.porter_hold_r5(g.blank(po))
        model = g.read_porter_model(r, po)
        weak = dict(hold, pad=0.)
        hits = g.porter_walk_into_r5(g.porter_run(model, 1.11, 11.), weak)
        kinds = {h[5] for h in hits}
        self.assertIn("cart pass", kinds)
        self.assertIn("ice", kinds)

    def test_unbound_run_folder_logs_are_not_evidence(self):
        # An unbound log that would otherwise prove an unswitched day, or log the porter's leave line, counts for nothing.
        day = ("LogInit: Command Line: -game\nLogTemp: Display: MOTH market Midday\nLogTemp: Display: MOTH market Evening\n"
               "LogTemp: Display: MOTH market Morning\n" + GOOD_LEAVE)
        self.put(g.RUNS + "Day/Run.log", day)
        for check in (g.ch11, g.sy06):
            r = self.verdict(check)
            self.assertEqual(r.verdict, g.UNKNOWN, check.__name__)
            self.assertIn("no run.json in any of the 1 run folders", r.missing[0])
        self.assertIn("leave lines in unbound logs 1 (not evidence)", self.verdict(g.sy09).measured)

    def test_en16_helper_loop_shared(self):
        r = self.verdict(g.en16)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("helper loop WorksMole, also named in ['Source/Torrid/ServiceRun.inl']", r.measured)

    def test_en16_helper_loop_own(self):
        text = (self.tmp / g.SRC / "ServiceRun.inl").read_text(encoding="utf-8")
        n = text.count('"WorksMole"')
        self.assertGreaterEqual(n, 1)
        self.edit(g.SRC + "ServiceRun.inl", '"WorksMole"', '"WorksMoleJob"', n)
        r = self.verdict(g.en16)
        self.assertIn("helper loop WorksMole, also named in []", r.measured)
        # Round 5 (second refuter): 'Mole' (the service jobs' codes) and 'Works' are literals that can build the name at
        # run time, so it is not established as the helper's own.
        self.assertTrue(r.measured.startswith("present 4/5"), r.measured)
        self.assertIn("'own sound': None", r.measured)
        self.assertEqual(r.verdict, g.UNKNOWN)


GATE_FILES_R5 = ("Torrid.uproject", "Assets.json", "Tools/moth_tailor.py", "Tools/import_moth.py")


class R5Bound(R5Fixture):
    """Run folders bound by a committed run.json, in a git work tree made from the R5_COMMIT files."""

    def setUp(self):
        super().setUp()
        shutil.copytree(BASE_R5 / "Config", self.tmp / "Config")
        for rel in GATE_FILES_R5 + tuple(FILES):
            if (BASE_R5 / rel).is_file() and not (self.tmp / rel).is_file():
                (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE_R5 / rel, self.tmp / rel)
        self.commit = self.git_commit("source")

    WHEN = "2026-12-01T00:00:00+00:00"  # before the CombinedTip logs' stamps, so they may come from these commits

    def git(self, *args, check=True):
        import os
        import subprocess
        env = {**os.environ, "GIT_AUTHOR_DATE": self.WHEN, "GIT_COMMITTER_DATE": self.WHEN}
        return subprocess.run(["git", "-C", str(self.tmp), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, check=check, env=env).stdout.strip()

    def git_commit(self, msg):
        if not (self.tmp / ".git").exists():
            self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def blob(self, rel):
        return g._blob((self.tmp / rel).read_bytes())

    def make_run(self, folder, outputs, build="editor", contended=False, commit=None, dirty=False, assets=(), files=None, inputs=None,
            commit_it=True):
        """Write a run folder: outputs {name: text} and a run.json binding them to self.commit, then commit it."""
        d = g.RUNS + folder
        for name, text in outputs.items():
            self.put(d + "/" + name, text)
        if inputs is None:
            inputs = g.game_inputs(self.repo()) + list(g.IMPORT_INPUTS)
        have = g.assets_json(self.repo())
        m = {"commit": commit or self.commit, "dirty": dirty, "build": build, "contended": contended,
             "files": files if files is not None else {p: self.blob(p) for p in inputs},
             "assets": {a: have[a] for a in assets},
             "outputs": {name: self.blob(d + "/" + name) for name in outputs}}
        self.put(d + "/" + g.MANIFEST, json.dumps(m, indent=1))
        if commit_it:
            self.git_commit("run " + folder)
        return d

    def tip(self, name):
        return (BASE_R5 / g.RUNS / "CombinedTip" / name).read_text(encoding="utf-8")


DAY = ("LogInit: Command Line: -game -AshStairs\n[2026.12.18-06.00.00:000][  0]LogTemp: Display: MOTH market Midday\n"
       "[2026.12.18-06.04.00:000][1]LogTemp: Display: MOTH market Evening\n[2026.12.18-06.08.00:000][  2]LogTemp: Display: MOTH market Morning\n")


class BindingRound5(R5Bound):
    def test_bound_unswitched_day_is_tested(self):
        self.make_run("Day", {"Run.log": DAY})
        for check in (g.ch11, g.sy06):
            self.assertEqual(self.verdict(check).verdict, g.TESTED_ONLY, check.__name__)

    def test_switched_or_short_day_is_not(self):
        self.make_run("Day", {"Run.log": DAY.replace("-AshStairs", "-AshStairs -MarketPhase=Evening")})
        self.make_run("Short", {"Run.log": DAY.replace("LogTemp: Display: MOTH market Morning\n", "")})
        self.make_run("NoCmd", {"Run.log": DAY.replace("LogInit: Command Line: -game -AshStairs\n", "")})
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_binding_failures(self):
        cases = {
            "dirty": dict(dirty=True),
            "unknown commit": dict(commit="0" * 40),
            "short commit": dict(commit=self.commit[:8]),
            "wrong blob": dict(files={**{p: self.blob(p) for p in g.game_inputs(self.repo())}, g.PORTER: "0" * 40}),
            "input not listed": dict(files={p: self.blob(p) for p in g.game_inputs(self.repo()) if p != g.PORTER}),
        }
        for why, kw in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                self.make_run("Day", {"Run.log": DAY}, **kw)
                self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN, why)

    def test_manifest_or_output_not_committed(self):
        self.make_run("Day", {"Run.log": DAY}, commit_it=False)
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)
        self.git_commit("run")
        self.assertEqual(self.verdict(g.ch11).verdict, g.TESTED_ONLY)
        self.put(g.RUNS + "Day/Run.log", DAY + "LogTemp: Display: later\n")
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_source_changed_after_run_is_unbound(self):
        self.make_run("Day", {"Run.log": DAY})
        self.edit(g.PORTER, "PorterPad=.35,", "PorterPad=.36,")
        self.git_commit("edit")
        r = self.verdict(g.ch11)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("differs between", r.missing[0])
        self.edit(g.PORTER, "PorterPad=.36,", "PorterPad=.35,")
        self.put(g.SRC + "Extra.inl", "// new file\n")
        self.git_commit("add")
        r = self.verdict(g.ch11)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("game inputs added or removed", r.missing[0])

    def test_not_a_git_tree(self):
        self.make_run("Day", {"Run.log": DAY})
        shutil.rmtree(self.tmp / ".git")
        r = self.verdict(g.ch11)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("not a git work tree", r.missing[0])

    def test_ch08_bound_curve_dump(self):
        log = self.tip("MothImport.log")
        self.make_run("Import", {"MothImport.log": log}, build="import", inputs=list(g.IMPORT_INPUTS))
        r = self.verdict(g.ch08)
        self.assertEqual(r.verdict, g.TESTED_ONLY, r.measured)
        self.assertIn("bound import run", r.measured)

    def test_ch08_zero_curves_disprove(self):
        zero = ("[2026.12.18-06.00.00:000][  0]LogPython: MOTH_CURVES A_Counter {\"LidL\": 0.0, \"Jaw\": 0.0}\nLogPython: MOTH_LOADED A_Counter\n"
                "LogPython: MOTH_OK\n")
        self.make_run("Import", {"MothImport.log": zero}, build="import", inputs=list(g.IMPORT_INPUTS))
        self.assertEqual(self.verdict(g.ch08).verdict, g.DISPROVED)

    def test_ch08_script_changed_is_unbound(self):
        self.make_run("Import", {"MothImport.log": self.tip("MothImport.log")}, build="import", inputs=list(g.IMPORT_INPUTS))
        self.edit(g.IMPORT_INPUTS[1], "MOTH_CURVES", "MOTH_CURVES", 1)
        (self.tmp / g.IMPORT_INPUTS[1]).write_text((self.tmp / g.IMPORT_INPUTS[1]).read_text(encoding="utf-8") + "\n# edit\n",
                                                   encoding="utf-8")
        self.git_commit("edit")
        r = self.verdict(g.ch08)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("run.json binds it", r.missing[0])

    def vendor_assets(self, log):
        return sorted({"Content/" + p + ".uasset" for _, p in re.findall(r"MOTH vendor mips (\w+) source .*? /Game/(\S+)\.\1\s*$", log, re.M)})

    def test_fp05_bound_vendor_maps(self):
        log = self.tip("BenchMorning.log")
        self.make_run("Bench", {"BenchMorning.log": log}, assets=self.vendor_assets(log))
        r = self.verdict(g.fp05)
        self.assertEqual(r.verdict, g.UNKNOWN, r.measured)
        self.assertIn("in bound runs: 0 of 24", r.measured)
        self.assertTrue(r.missing and "px/m" in r.missing[0])

    def test_fp05_small_bound_map_disproves(self):
        log = self.tip("BenchMorning.log").replace("MOTH vendor map T_Sef_Coat_MR 4096x4096", "MOTH vendor map T_Sef_Coat_MR 512x512")
        self.make_run("Bench", {"BenchMorning.log": log}, assets=self.vendor_assets(log))
        self.assertEqual(self.verdict(g.fp05).verdict, g.DISPROVED)
        self.assertIn("in bound runs: 1 of 24", self.verdict(g.fp05).measured)

    def test_fp05_asset_hash_mismatch_falls_back(self):
        log = self.tip("BenchMorning.log")
        d = self.make_run("Bench", {"BenchMorning.log": log}, assets=self.vendor_assets(log)[1:], commit_it=True)
        r = self.verdict(g.fp05)
        self.assertNotIn("in bound runs", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)  # Moth.json's small maps stand
        self.assertTrue(d)

    def bench(self, folder, build, contended=False, edit=None):
        logs = {f"Bench{p}.log": self.tip(f"Bench{p}.log") for p in g.PHASES}
        if build == "packaged":  # a packaged run loads no editor modules (refuter round 5), and is not the editor run's file
            logs = {k: v.replace("UnrealEditor", "Torrid") for k, v in logs.items()}
        if edit:
            logs = {k: edit(v) for k, v in logs.items()}
        return self.make_run(folder, logs, build=build, contended=contended)

    def test_sy07_bound_bench_logs(self):
        self.bench("Editor", "editor")
        r = self.verdict(g.sy07)
        self.assertIn("from bound run logs: {'editor'", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)  # the canonical packaged JSONs still fail
        self.bench("Packaged", "packaged")
        r = self.verdict(g.sy07)
        self.assertEqual(r.verdict, g.TESTED_ONLY, r.measured)
        self.assertIn("stand 54/54 over 6 runs; counter centre blocked 24/24", r.measured)

    def test_sy07_bound_stand_failure(self):
        self.bench("Editor", "editor", edit=lambda t: re.sub(r"(BENCH stop 1 Market row frame \d+ stand )1", r"\g<1>0", t))
        self.bench("Packaged", "packaged")
        r = self.verdict(g.sy07)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("Market row", r.notes)

    def test_au03_bound_bench_logs(self):
        self.bench("Packaged", "packaged")
        self.bench("Editor", "editor")
        r = self.verdict(g.au03)
        self.assertIn("market stops outside the room 0; from bound run logs", r.measured)
        self.assertEqual(r.verdict, g.TESTED_ONLY)  # bound logs of both builds replace the canonical JSONs

    def test_au03_bound_room_failure(self):
        self.bench("Packaged", "packaged")
        self.bench("Editor", "editor", edit=lambda t: re.sub(r"(BENCH audio 2 [^\n]*)room Old Chimes", r"\1room street", t))
        r = self.verdict(g.au03)
        self.assertIn("market stops outside the room 3", r.measured)
        self.assertIn("Orso's counter", r.notes)

    def test_contended_runs_never_count_for_timing(self):
        self.make_run("Contended", {"Run.log": DAY}, contended=False)
        self.make_run("Busy", {"Run.log": DAY + "\n"}, contended=True)
        rf = g.run_folders(g.Repo(self.tmp))
        got, why = rf.outputs(g.game_inputs(g.Repo(self.tmp)), game=True, timing=True)
        self.assertEqual(got, [])
        self.assertEqual(sorted(w for w in why if "contended" in w),
                         [g.RUNS + "Busy: contended, never evidence for timing", g.RUNS + "Contended: contended, never evidence for timing"])
        got, _ = rf.outputs(g.game_inputs(g.Repo(self.tmp)), game=True)
        self.assertEqual(len(got), 2)


class BindingRefuteRound5(R5Bound):
    """Refuter round 5: forged, misplaced or reused run evidence never makes a verdict better."""

    def bench(self, folder, build, logs=None):
        logs = logs or {f"Bench{p}.log": self.tip(f"Bench{p}.log") for p in g.PHASES}
        return self.make_run(folder, logs, build=build)

    def test_one_log_filed_as_both_builds_is_neither(self):
        self.bench("Editor", "editor")
        self.bench("Packaged", "packaged")  # byte-identical copies of the editor logs
        for check in (g.sy07, g.au03):
            self.assertEqual(self.verdict(check).verdict, g.DISPROVED, check.__name__)

    def test_editor_log_labelled_packaged_is_not_read(self):
        self.bench("Editor", "editor")
        self.bench("Packaged", "packaged", {f"Bench{p}.log": self.tip(f"Bench{p}.log") + "\n" for p in g.PHASES})
        self.assertNotIn("'packaged'", self.verdict(g.sy07).measured)
        self.assertEqual(self.verdict(g.au03).verdict, g.DISPROVED)

    def test_log_older_than_its_commit_is_not_read(self):
        self.WHEN = "2026-12-19T00:00:00+00:00"  # the manifest's commit is made after the logs' stamps
        self.put("Docs/x.md", "x")
        self.commit = self.git_commit("later")
        self.make_run("Day", {"Run.log": DAY})
        r = self.verdict(g.ch11)
        self.assertEqual(r.verdict, g.UNKNOWN)

    def test_unstamped_or_short_day_is_not_read(self):
        self.make_run("Plain", {"Run.log": re.sub(r"\[[^\]\n]*\]", "", DAY)})
        self.make_run("Fast", {"Run.log": DAY.replace("06.04.00", "06.00.01").replace("06.08.00", "06.00.02")})
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_commit_must_be_an_ancestor_commit(self):
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.make_run("Tree", {"Run.log": DAY}, commit=tree)
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)
        shutil.rmtree(self.tmp / g.RUNS)
        self.git_commit("drop")
        side = self.git("commit-tree", "HEAD^{tree}", "-m", "side")
        self.make_run("Side", {"Run.log": DAY}, commit=side)
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_unbound_text_outside_run_folders_never_counts(self):
        for rel in ("Docs/Spindle/day.txt", "Docs/Spindle/logs/Day/Run.log", "Docs/aaa/day.log"):
            self.put(rel, DAY)
        self.git_commit("texts")
        for check in (g.ch11, g.sy06):
            self.assertEqual(self.verdict(check).verdict, g.UNKNOWN, check.__name__)

    def test_import_log_must_be_an_import_run(self):
        self.make_run("Import", {"MothImport.log": self.tip("MothImport.log")}, build="editor", inputs=list(g.IMPORT_INPUTS))
        self.assertEqual(self.verdict(g.ch08).verdict, g.UNKNOWN)

    def test_partial_vendor_run_does_not_supersede(self):
        log = self.tip("BenchMorning.log")
        keep = "T_Loom_Twill_Base"
        lines = [l for l in log.splitlines(True) if "MOTH vendor " not in l or keep in l]
        part = "".join(lines)
        part = re.sub(r"(MOTH vendors \d+ triangles \d+ maps )\d+", r"\g<1>1", part)
        assets = sorted({"Content/" + p + ".uasset" for _, p in re.findall(r"MOTH vendor mips (\w+) source .*? /Game/(\S+)\.\1\s*$", part, re.M)})
        self.make_run("Bench", {"BenchMorning.log": part}, assets=assets)
        r = self.verdict(g.fp05)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertNotIn("in bound runs", r.measured)

    def test_content_changed_after_run_is_unbound(self):
        self.make_run("Day", {"Run.log": DAY})
        self.assertEqual(self.verdict(g.ch11).verdict, g.TESTED_ONLY)
        self.put("Assets.json", (self.tmp / "Assets.json").read_text(encoding="utf-8") + "\n")
        self.git_commit("content")
        self.assertEqual(self.verdict(g.ch11).verdict, g.UNKNOWN)

    def test_contended_folder_any_case(self):
        self.make_run("contended", {"Run.log": DAY}, contended=False)
        rf = g.run_folders(g.Repo(self.tmp))
        got, _ = rf.outputs(g.game_inputs(g.Repo(self.tmp)), game=True, timing=True)
        self.assertEqual(got, [])


class RecordsRefuteRound5(R5Bound):
    """Refuter round 5: a planted record outside the run folders never makes FP-07 PROVED or AU-04 TESTED_ONLY."""

    def test_review_sentence_is_not_proof(self):
        self.put("Docs/Notes/review.md", "Geometry review approved.\n")
        self.assertEqual(self.verdict(g.fp07).verdict, g.DISPROVED)  # round 5, second refuter: prose is no record

    def test_empty_ledger_is_not_a_ledger(self):
        self.put("Docs/Notes/x.ledger.json", "{}\n")
        r = self.verdict(g.au04)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertTrue(r.missing)


# Round 5, second refuter. Walk-check loops that sample stage 1 and the stage 5 diagonal at every pace the code can take.
WALK_ANCHOR = "        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);\n"
COVER_ALL = "".join(f"        for(double X=-9.;X<=CartX;X+=.25)Check(X,{y});\n" for y in (2.08, 2.21, 2.34))
# The refuter's loops: they cover the stage 5 diagonal at Spindle.md's pace only.
COVER_ONE_PACE = "".join(f"        for(double X=CartX-2.;X<=CartX;X+=.25)Check(X,{y});\n" for y in (2.08, 2.21, 2.34))


class PorterRefuteRound5b(R5Bound):
    """Round 5, second refuter: CH-12 reads only bound logs, checks their stage times and re-seats, models C++ integer
    division, guards macros and pins the porter's whole code; SY-09 pins the helpers its functions call."""

    def covered(self, extra_edits=()):
        self.edit(g.PORTER, WALK_ANCHOR, WALK_ANCHOR + COVER_ALL)
        for rel, old, new in extra_edits:
            self.edit(rel, old, new)
        self.commit = self.git_commit("walk check")
        r = self.repo()
        try:
            model = g.porter_model(r.text(g.PORTER), r.text(g.EXCHANGE), g.source_texts(r))
        except g.Unparsed:
            model = None
        return model

    def morning(self, model, stages=None, beat=11.0):
        run = g.porter_run(model, 1.11, beat)
        n, st = g.walk_check_gap(model, run)[0], run["st"]
        stages = stages if stages is not None else [(k, st[k - 1] + .02) for k in range(1, 6)]
        lines = [f"[2026.12.18-07.00.00:000][  0]LogTemp: Display: MOTH porter Wes Claywyn speed 1.11 path {n} samples clear {n}"]
        lines += [f"[2026.12.18-07.00.{min(59, int(t)):02d}:000][  1]LogTemp: Display: MOTH porter Wes Claywyn stage {k} at {t:.1f} s"
                  for k, t in stages]
        lines += ["[2026.12.18-07.01.00:000][  2]LogTemp: Display: MOTH porter waits 1 held 0.5 s overlaps 0 residents 0",
                  "[2026.12.18-07.01.00:000][  2]LogTemp: Display: MOTH porter Wes Claywyn left"]
        return "\n".join(lines) + "\n"

    def test_bound_morning_is_tested_only(self):  # the positive control for the cases below
        model = self.covered()
        self.make_run("Morning", {"Porter.log": self.morning(model)})
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.TESTED_ONLY, r.missing)

    def test_unbound_copy_is_not_evidence(self):
        model = self.covered()
        self.put("Docs/Spindle/PorterMorning.log", self.morning(model))
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("in a run folder whose run.json binds it", r.missing[0])

    def test_short_beat_disproves(self):
        model = self.covered()
        st = g.porter_run(model, 1.11, 11.0)["st"]
        stages = [(1, st[0] + .02), (2, st[1] + .02), (3, st[2] + .02), (4, st[2] + .52), (5, st[2] + .52 + st[4] - st[3])]
        self.make_run("Morning", {"Porter.log": self.morning(model, stages)})
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("stage times off the schedule", r.notes)

    def test_reseated_morning_is_not_counted(self):
        model = self.covered()
        st = g.porter_run(model, 1.11, 11.0)["st"]
        first = self.morning(model).splitlines()[:4]  # path line, stages 1-3, no 'left': then she is seated again
        self.make_run("Morning", {"Porter.log": "\n".join(first) + "\n" + self.morning(model)})
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("re-seat her mid-morning", r.missing[0])

    def test_integer_division_is_a_teleport(self):
        self.edit(g.PORTER, "Y=FMath::Lerp(WalkY,1.95,(T-Stages[0])/1.5);", "Y=FMath::Lerp(WalkY,1.95,(T-Stages[0])*(2/3));")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("largest position jump 0.52 m (stage 1->2", r.measured)

    def _bound_after(self, rel, old, new):
        model = self.covered([(rel, old, new)])
        self.make_run("Morning", {"Porter.log": self.morning(model)})
        return self.verdict(g.ch12)

    def test_hidden_after_her_line_is_not_tested(self):
        r = self._bound_after(g.EXCHANGE, "        if(Porter.IsValid())Porter->SetVisibility(true,false);\n",
                              "        if(Porter.IsValid() && ExchangeLine<-1)Porter->SetVisibility(true,false);\n")
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("Exchange.inl", r.missing[-1])
        self.assertIn("the gate re-read", r.missing[-1])

    def test_evening_cart_is_not_tested(self):
        r = self._bound_after(g.PORTER, "            if(GMarketPhase==MarketEvening)return;\n", "")
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("no cart built in the evening False", r.measured)

    def test_macro_beat_is_not_read(self):
        r = self._bound_after(g.RUN, '#include "Porter.inl"\n', '#define ExchangeBeat() .5\n#include "Porter.inl"\n#undef ExchangeBeat\n')
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertEqual(r.measured, "evidence unparseable")

    def test_mirrored_porter_local_is_not_modelled(self):
        old = "return V(Dot(D,Stall.Axis),Dot(D,Left(Stall.Axis)));}"
        self.edit(g.PORTER, old, old.replace("Dot(D,Left", "-Dot(D,Left"))
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertNotIn("0 by her", r.measured)
        self.assertTrue(any("porter code as read on e22c58a" in m for m in r.missing), r.missing)

    def test_walk_check_gap_at_every_pace(self):
        self.edit(g.PORTER, WALK_ANCHOR, WALK_ANCHOR + COVER_ONE_PACE)
        r = self.verdict(g.ch12)
        self.assertIn("in stages [5]", r.measured)
        self.assertIn("over every pace and Beat", r.measured)

    def test_sy09_measured_at_every_pace(self):
        self.assertIn("paces [0.3, 1.11, 3.34] m/s", self.verdict(g.sy09).measured)


class FilmRefuteRound5b(R5Bound):
    """Round 5, second refuter: FP-10's film records cannot be made to agree by hand, and the delivery is shown only by a
    bound morning bench log."""

    def sync_films(self, release=None):
        bench = {p: json.loads((self.tmp / g.D / f"Bench{p}.json").read_text(encoding="utf-8")) for p in g.PHASES}
        by_film = {d["film"]: d["filmSha"] for d in bench.values()}

        def fix(d):
            for f in d["films"]:
                f["sha256"] = by_film[f["source"]]
            if release:
                d["release"] = release
        self.jedit(g.D + "Films.json", fix)

    def test_bench_record_edited_to_match_stays_disproved(self):
        films = json.loads((self.tmp / g.D / "Films.json").read_text(encoding="utf-8"))
        sha = {f["source"]: f["sha256"] for f in films["films"]}
        for p in g.PHASES:
            self.jedit(g.D + f"Bench{p}.json", lambda d: d.update(filmSha=sha[d["film"]]))
        self.git_commit("records agree")
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("filmSha differed from Films.json for release spindle-1 at", r.notes)

    def test_films_synced_and_doc_pace_is_not_proved(self):
        self.sync_films()
        self.edit(g.DOC, "(1.11 m/s)", "(0.40 m/s)")
        self.git_commit("records agree, slower doc pace")
        self.assertEqual(self.verdict(g.fp10).verdict, g.DISPROVED)

    def delivery_log(self, on_route):
        t = self.tip("BenchMorning.log")
        leave = [l for l in t.splitlines(keepends=True) if "MOTH porter waits" in l and "overlaps" in l or "Claywyn left" in l]
        self.assertEqual(len(leave), 2)
        if on_route:
            for l in leave:
                t = t.replace(l, "")
            t += "".join(leave)
        return t

    def test_new_release_and_bound_delivery_is_tested_only(self):
        self.sync_films("spindle-2")
        self.commit = self.git_commit("release spindle-2 from the films that were run")
        self.make_run("Morning", {"BenchMorning.log": self.delivery_log(True)})
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.TESTED_ONLY, (r.notes, r.missing))

    def test_bound_bench_where_she_left_first_disproves(self):
        self.sync_films("spindle-2")
        self.commit = self.git_commit("release spindle-2")
        self.make_run("Morning", {"BenchMorning.log": self.delivery_log(False)})
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("the porter has left before the Ice cart stop", r.notes)


class HelperRefuteRound5b(R5Fixture):
    """Round 5, second refuter: EN-16 reads literals as the compiler joins them, and code, not comments or strings."""

    def test_split_literal_is_still_shared(self):
        self.edit(g.SRC + "ServiceRun.inl", 'TEXT("WorksMole")};', 'TEXT("Works" "Mole")};')
        r = self.verdict(g.en16)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("also named in ['Source/Torrid/ServiceRun.inl']", r.measured)

    def test_commented_schedule_and_inspection_are_absent(self):
        self.edit(g.SRC + "ServiceRun.inl", '"WorksMole"', '"WorksMoleJob"')
        self.edit(g.MOTH, "const int Phase=GMarketPhase;\n        constexpr double Pump[3]", "const int Phase=0; // was GMarketPhase\n        constexpr double Pump[3]")
        self.edit(g.MOTH, "    void InspectHelper()\n    {\n", "    void InspectHelper()\n    {\n        return;\n")
        self.edit(g.VISIT, "{R.InspectHelper();return true;}", "{/* R.InspectHelper(); */return false;}")
        r = self.verdict(g.en16)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("'schedule': False", r.measured)
        self.assertIn("'inspection view': False", r.measured)

    def test_early_return_in_inspection_is_not_present(self):
        self.edit(g.MOTH, "    void InspectHelper()\n    {\n", "    void InspectHelper()\n    {\n        return;\n")
        self.assertIn("'inspection view': None", self.verdict(g.en16).measured)

    def test_distinct_helper_loop_name_proves(self):  # the positive control
        self.edit(g.AUDIO, '"WorksMole"', '"QuernCrank"', 3)
        r = self.verdict(g.en16)
        self.assertEqual(r.verdict, g.PROVED, r.measured)


class ReviewRefuteRound5b(R5Bound):
    """Round 5, second refuter: a review record is a committed JSON entry per exceeded trigger at its measured count."""

    def counts(self):
        doc, mj = (self.tmp / g.DOC).read_text(encoding="utf-8"), json.loads((self.tmp / g.MOTHJSON).read_text(encoding="utf-8"))
        arrival = int(re.search(r"Arrival geometry with the tower families \| ([\d,]+) faces", doc).group(1).replace(",", ""))
        return arrival, int(re.search(r"full (\d+)", mj["vendors"][0]).group(1))

    def record(self, entries, commit=True):
        self.put("Docs/Notes/geometry-review.json", json.dumps({"geometryReview": [
            {"trigger": t, "measured": n, "reviewer": "R. Vale", "date": "2026-12-18", "decision": "accepted"} for t, n in entries]}))
        if commit:
            self.git_commit("review")

    def test_record_per_trigger_is_unknown(self):
        arrival, vend = self.counts()
        self.record([("arrival", arrival), ("vendors LOD0", vend)])
        self.assertEqual(self.verdict(g.fp07).verdict, g.UNKNOWN)

    def test_record_of_another_count_or_one_trigger_is_not_a_review(self):
        arrival, vend = self.counts()
        self.record([("arrival", arrival + 1), ("vendors LOD0", vend)])
        self.assertEqual(self.verdict(g.fp07).verdict, g.DISPROVED)
        self.record([("arrival", arrival)])
        self.assertEqual(self.verdict(g.fp07).verdict, g.DISPROVED)

    def test_uncommitted_record_is_not_read(self):
        arrival, vend = self.counts()
        self.record([("arrival", arrival), ("vendors LOD0", vend)], commit=False)
        self.assertEqual(self.verdict(g.fp07).verdict, g.DISPROVED)

    def test_fp08_sentence_is_not_a_review(self):
        self.put("Docs/Notes/review.md", "Geometry review approved.\n")
        self.git_commit("note")
        self.assertEqual(self.verdict(g.fp08).verdict, g.DISPROVED)


class Round5Verdicts(unittest.TestCase):
    """The gate on the R5_COMMIT files (not a git tree, so no run folder is bound)."""

    RECORDED = {
        "CH-01": "TESTED_ONLY", "CH-02a": "DISPROVED", "CH-04": "DISPROVED", "CH-06": "TESTED_ONLY", "CH-07": "PROVED",
        "CH-08": "UNKNOWN", "CH-10": "PROVED", "CH-11": "UNKNOWN", "CH-12": "UNKNOWN", "CH-14": "DISPROVED",
        "CH-15": "PROVED", "EN-01": "TESTED_ONLY", "EN-02": "PROVED", "EN-03": "TESTED_ONLY", "EN-05": "PROVED",
        "EN-16": "DISPROVED", "EN-06": "TESTED_ONLY", "EN-07": "PROVED", "EN-08": "PROVED", "EN-09": "PROVED",
        "EN-10": "DISPROVED", "SY-01": "PROVED", "SY-02": "PROVED", "SY-03": "PROVED", "SY-06": "UNKNOWN",
        "SY-07": "DISPROVED", "SY-08": "TESTED_ONLY", "SY-09": "UNKNOWN", "AU-01": "PROVED", "AU-03": "DISPROVED",
        "AU-04": "UNKNOWN", "AU-08": "PROVED", "FP-02": "UNKNOWN", "FP-04": "UNKNOWN", "FP-05": "DISPROVED",
        "FP-06": "TESTED_ONLY", "FP-07": "DISPROVED", "FP-08": "DISPROVED", "FP-10": "DISPROVED", "FP-21": "DISPROVED",
        "FP-14": "DISPROVED", "FP-15": "PROVED",
    }

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R5)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])


# ---------------------------------------------------------------- gate round 6 (the round-10 porter)

class R6Fixture(R5Fixture):
    """A copy of the R6_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md) and its run folders."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r6_"))
        shutil.copytree(BASE_R6 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R6 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R6 / g.DOC, self.tmp / g.DOC)

    def logs(self):
        shutil.copytree(BASE_R6 / g.RUNS, self.tmp / g.RUNS)

    def model_and_hold(self):
        r = self.repo()
        po = r.text(g.PORTER)
        model = g.read_porter_model(r, po)
        return model, g.porter_hold_r6(g.blank(po), model)


R8_SHA = "723d022c89a176b50cf21cdaf562071c0400075d"
# Points on every side of the parked CartBox (x -3.96..-2.64, y -1.285..1.445), and the block test's Known points.
SIDES = [(-5.0, 0.0), (-1.6, 0.0), (-3.3, -2.0), (-3.3, 2.0)]


def block_text(sha, points, rounds=True, complete=None):
    """A PorterBlock.log in the harness's own line shapes. points: dicts with x, y and optional end, overlaps, parked,
    trapped, rounds, stepped (the 'stepped round' lines logged before the point line)."""
    st = "[2026.12.20-10.%02d.%02d:000][  1]LogTemp: Display: "
    out = [st % (0, 0) + f"PORTERBLOCK begin sha={sha} points={len(points)} from=0 to={len(points)} timeout=240.0 stuck=30.0 phase=Morning"]
    over = trapped = 0
    for i, p in enumerate(points):
        m, s = divmod(i + 1, 60)
        out.append(st % (m, s) + f"PORTERBLOCK place i={i} x={p['x']:.3f} y={p['y']:.3f} wx=0.000 wy=0.000 stand=1")
        for _ in range(p.get("stepped", p.get("rounds", 0))):
            out.append(st % (m, s) + "MOTH porter stepped round player at stage 0 after 3.20 s")
        end = p.get("end", "left")
        rr = f" rounds={p.get('rounds', 0)} rests=0" if rounds else ""
        out.append(st % (m, s) + f"PORTERBLOCK point i={i} x={p['x']:.3f} y={p['y']:.3f} stand=1 seated=1 stage=5 waits=1 held=3.0{rr} "
                   f"left={int(end == 'left')} parked={int(p.get('parked', 0))} end={end} body=0.800 cart=0.500 ice=0.600 "
                   f"overlaps={p.get('overlaps', 0)} residents=0 secs=60.0")
        out.append(st % (m, s) + f"PORTERBLOCK trap i={i} parked={int(p.get('parked', 0))} before=15 after=15 arrived=4 trapped={int(p.get('trapped', 0))}")
        over += p.get("overlaps", 0)
        trapped += p.get("trapped", 0)
    c = complete or (len(points), over, trapped)
    out.append(st % (59, 0) + f"PORTERBLOCK complete points={c[0]} overlaps={c[1]} trapped={c[2]}")
    return "\n".join(out) + "\n"


def known_points(r):
    return [{"x": x, "y": y} for x, y in g.block_known(r)]


class RefuteRound6(R6Fixture):
    """Gate round 6: CH-12, FP-10 and SY-09 read the round-10 porter (PorterStages/PorterScheduled, the named hold, the
    seat moved past a taken seat, the way round), pinned whole as read on the round-10 tip."""

    def test_model_reads_round10_schedule(self):
        model, _ = self.model_and_hold()
        self.assertEqual(model["shape"], "r6")
        self.assertEqual(model["beats"], (11.0, 4.5))
        run = g.porter_run(model, 1.11)
        # The schedule the round 8 bench logged at 1.11 m/s: stage 1 at 21.3 s, 2 at 22.8, 3 at 24.9, 4 at 35.9, 5 at 38.0/38.1.
        self.assertEqual([s for s, _ in run["seen"]], [0, 1, 2, 3, 4, 5, 6])
        self.assertEqual([round(t, 1) for _, t in run["seen"][1:6]], [21.4, 22.9, 25.0, 36.0, 38.1])
        self.assertEqual(max(j[0] for j in run["jumps"]), 0.0)
        self.assertEqual(model["pulls"], {0: True, 1: False, 2: False, 3: False, 4: False, 5: False})
        self.assertEqual(model["carries"], {0: True, 1: True, 2: True, 3: False, 4: False, 5: False})

    def test_ch12_parses_round10(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("code as read on the round-10 tip True", r.measured)
        self.assertIn("for any frame length", r.notes)
        self.assertTrue(any("walk check that samples the stage [1, 5]" in m for m in r.missing))
        self.assertNotEqual(r.measured, "evidence unparseable")

    def test_fp10_reads_the_round10_model(self):
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertNotIn("porter model unread", r.measured)
        # Gate round 7: the round-10 bench already held her seating (BenchHoldPorter), so her leave is not timed from spawn.
        self.assertIn("porter seated by the bench's own hold", r.measured)

    def test_outside_porter_edit_unpins(self):
        # A write to her hold clock outside Porter.inl (here the bench's porter hold) changes no Porter.inl pin, but it
        # changes what the models read: every porter verdict falls to UNKNOWN until the gate is re-read.
        self.edit(g.SRC + "Benchmark.inl", "PorterFailed=true;BenchPorterHold=1;", "PorterFailed=true;PorterHeld=0.;BenchPorterHold=1;")
        self.assertIn("porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl", g.porter_pins(self.repo()))
        r = self.verdict(g.sy09)
        self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"))
        self.assertTrue(any("differ from the the round-10 tip read" in m or "round-10 tip read" in m for m in self.verdict(g.ch12).missing))

    def test_block_harness_edit_unpins(self):
        self.edit(g.SRC + "PorterBlock.inl", "double BlockTimeout=240.,BlockStuck=30.", "double BlockTimeout=240.,BlockStuck=3000.")
        r = self.verdict(g.sy09)
        self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"))
        self.assertIn("PorterBlock.inl", r.notes)

    def test_sy09_r6_clean_is_unknown(self):
        self.logs()
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("0 by her, 0 by the ice, 0 by the pulled cart, 0 parked onto, 0 drawn onto at midday, 0 on her first frame", r.measured)
        self.assertIn("a taken seat moved along her haul", r.measured)
        self.assertIn("Liveness is not provable from the source", r.notes)
        self.assertIn(g.TRAP_CODE_R6, r.missing)
        self.assertIn(g.AFTER_LEAVE_R6, r.missing)
        self.assertTrue(any("scripted block-test log of this source" in m for m in r.missing))
        # The round 8 block test (723d022) is reported, never counted: 5 points stuck there.
        self.assertIn("Docs/Spindle/Logs/Round8/PorterBlock.log: block test at 723d022c (round 8 lines)", r.notes)
        self.assertIn("'stuck': 5", r.notes)
        self.assertIn("bound block-test logs 0", r.measured)

    def test_weakened_hold_is_found_by_the_simulation(self):
        model, hold = self.model_and_hold()
        weak = dict(hold, reach=0.0, pad=0.0)
        hits, _, _ = g.porter_hits_r6(model, weak, 1.11)
        self.assertTrue(any(h[5] == "walk" for h in hits))
        self.assertTrue(any(h[5] in ("cart pass", "ice") for h in hits))
        self.assertEqual(g.porter_hits_r6(model, hold, 1.11)[0], [])

    def test_seat_past_moves_her_seat_clear(self):
        model, hold = self.model_and_hold()
        env = model["env"]
        a = g.porter_seat_past((env["FarX"], env["WalkY"]), hold, env)
        self.assertIsNotNone(a)
        self.assertGreaterEqual(a - env["FarX"], hold["seat"])
        # A player standing where every later seat is held from (on the walk line just past the last one) leaves her
        # unseated, as SeatPorter does (PorterSeatPast returns CartX).
        self.assertLess(a, env["CartX"] - hold["past"][1] + 1e-9)

    def test_round8_block_log_is_a_liveness_counterexample_for_723d022_only(self):
        r = self.repo()
        d = g.porter_block_log((BASE_R6 / g.RUNS / "Round8" / "PorterBlock.log").read_text(encoding="utf-8"))
        self.assertEqual((d["sha"], d["format"], d["complete"], d["errors"]), (R8_SHA, "round 8", (8, 0, 0), []))
        self.assertEqual([p["end"] for p in d["points"]], ["stuck", "left", "stuck", "stuck", "stuck", "unseated", "unseated", "stuck"])
        k = model_k = self.model_and_hold()[1]["k"]
        cb = (k["CartX"] - .66, k["CartX"] + .66, -1.285, 1.445)
        safe, live, trap, why = g.block_judgement(d, R8_SHA, g.block_known(r), cb)
        self.assertFalse(safe or live or trap)  # a round 8 log is not this harness's format
        self.assertEqual(len(why["notleft"]), 7)
        self.assertTrue(model_k)

    def test_block_log_strict(self):
        r = self.repo()
        pts = known_points(r)
        good = g.porter_block_log(block_text(R8_SHA, pts))
        self.assertEqual(good["errors"], [])
        bad = block_text(R8_SHA, pts).replace("PORTERBLOCK point i=3 ", "PORTERBLOCK point  i=3 ")
        self.assertIn("a PORTERBLOCK line in an unknown shape", g.porter_block_log(bad)["errors"])
        two = block_text(R8_SHA, pts) + block_text(R8_SHA, pts)
        self.assertIn("2 begin lines", g.porter_block_log(two)["errors"])
        short = block_text(R8_SHA, pts, complete=(9, 0, 0))
        self.assertIn("the complete line's count differs from the point lines", g.porter_block_log(short)["errors"])

    def test_run_folder_report(self):
        self.logs()
        lines = g.run_folder_report(self.repo())
        r8 = next(x for x in lines if x.startswith(g.RUNS + "Round8:"))
        self.assertIn("not bound", r8)
        self.assertIn("['PorterBlock.json', 'PorterBlock.log']", r8)
        self.assertIn("PorterBlock.log (unlisted): block test at 723d022c", r8)
        bench = next(x for x in lines if x.startswith(g.RUNS + "Round8Bench:"))
        for x in ("dirty True", "contended True (never timing)", "10.9 dB", "11.2 dB", "12.1 dB", "left 59.5 s after her first seating",
                  "overlaps 0", "at the Ice cart stop gone"):
            self.assertIn(x, bench)


class RefuteRound6Holes(R6Fixture):
    """Refuter round 6: holes found in the round-6 gate and closed."""

    def test_unread_porter_constants_are_pinned(self):
        # PorterRoundPace sets how fast she steps out sideways on a way round, PorterRoundEase how fast she eases back.
        # No model reads them, and the 'static constexpr double' lists were cut from the Porter.inl pin, so a change
        # to either changed no pin and CH-12 still reported no position jump.
        for old, new in (("PorterRoundPace=.6", "PorterRoundPace=600."), ("PorterRoundEase=2.5", "PorterRoundEase=0."),
                         ("PorterSeatAfter=3.;", "PorterSeatAfter=3.,PorterSpare=1.;"), ("GiveWayClear=1.5", "GiveWayClear=.1")):
            with self.subTest(old):
                self.tearDown()
                self.setUp()
                self.edit(g.PORTER, old, new)
                self.assertIn("Porter.inl constants no model reads", g.porter_pins(self.repo()))
        self.tearDown()
        self.setUp()
        r = self.verdict(g.ch12)
        self.assertNotIn("differs", r.measured)
        self.edit(g.PORTER, "PorterRoundPace=.6", "PorterRoundPace=600.")
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("Porter.inl constants no model reads", r.measured)
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_repeated_outside_statement_unpins(self):
        # A second 'RetirePorter();' in Moth.inl, which already has one (in RetireMoth), retires her mid-walk; the
        # outside statements were a set, so the copy changed no pin.
        self.edit(g.SRC + "Moth.inl", "        const int Phase=MarketClock();\n",
                  "        const int Phase=MarketClock();\n        RetirePorter();\n")
        self.assertIn("porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl", g.porter_pins(self.repo()))

    def test_outside_statement_under_a_new_condition_unpins(self):
        # The bench's release 'PorterFailed=false;' put under a new braced condition: the statement itself is unchanged,
        # so only the enclosing headers, now kept with it, show the change.
        self.edit(g.SRC + "Benchmark.inl", "        PorterFailed=false;BenchPorterHold=2;",
                  "        if(N>1){PorterFailed=false;}BenchPorterHold=2;")
        self.assertIn("porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl", g.porter_pins(self.repo()))

    def test_block_log_lines_must_agree(self):
        r = self.repo()
        pts = known_points(r)
        good = block_text(R8_SHA, pts)
        self.assertEqual(g.porter_block_log(good)["errors"], [])
        # left=0 with end=left: before, end alone made the point 'left'.
        odd = good.replace("left=1 parked=0 end=left", "left=0 parked=0 end=left", 1)
        self.assertTrue(any(e.startswith("left= and end= disagree") for e in g.porter_block_log(odd)["errors"]))
        # A complete line with overlaps (or trapped points) the point and trap lines do not show.
        for c in ((len(pts), 5, 0), (len(pts), 0, 1)):
            with self.subTest(c):
                d = g.porter_block_log(block_text(R8_SHA, pts, complete=c))
                self.assertTrue(any("complete line's overlaps and trapped" in e for e in d["errors"]))
        # A consistent log with an overlap is still read (and disproves when bound).
        pts2 = [dict(p, overlaps=2) if i == 3 else p for i, p in enumerate(pts)]
        self.assertEqual(g.porter_block_log(block_text(R8_SHA, pts2))["errors"], [])


class R6Bound(R5Bound):
    """Run folders bound by a committed run.json, in a git work tree made from the R6_COMMIT files."""

    def setUp(self):
        R6Fixture.setUp(self)
        shutil.copytree(BASE_R6 / "Config", self.tmp / "Config")
        for rel in GATE_FILES_R5 + tuple(FILES):
            if (BASE_R6 / rel).is_file() and not (self.tmp / rel).is_file():
                (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE_R6 / rel, self.tmp / rel)
        self.commit = self.git_commit("source")

    def points(self, change=None):
        """The Known points and one point on each side of CartBox, all parked and left; change: {index: {key: value}}."""
        pts = known_points(self.repo()) + [{"x": x, "y": y, "parked": 1} for x, y in SIDES]
        for i, kw in (change or {}).items():
            pts[i] = dict(pts[i], **kw)
        return pts

    def block(self, text, folder="Block"):
        self.make_run(folder, {"PorterBlock.log": text})
        return self.verdict(g.sy09)


class BindingRound6(R6Bound):
    def test_whole_block_test_is_read_but_trap_code_keeps_unknown(self):
        r = self.block(block_text(self.commit, self.points({0: {"rounds": 1}})))
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("bound block-test logs 1 (whole and safe 1, every point left 1, trap shown 1)", r.measured)
        self.assertFalse(any("scripted block-test log of this source" in m for m in r.missing))
        self.assertFalse(any(m.startswith("trapping by test") for m in r.missing))
        self.assertEqual(r.missing, [g.TRAP_CODE_R6, g.AFTER_LEAVE_R6])

    def test_stuck_point_is_not_liveness_evidence(self):
        r = self.block(block_text(self.commit, self.points({2: {"end": "stuck"}})))
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("every point left 0", r.measured)
        self.assertIn("Liveness counterexample (bound)", r.notes)
        self.assertTrue(any("scripted block-test log of this source" in m for m in r.missing))
        for end in ("timeout", "unseated"):
            with self.subTest(end):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                r = self.block(block_text(self.commit, self.points({1: {"end": end}})))
                self.assertIn("every point left 0", r.measured)

    def test_bound_overlap_or_trap_disproves(self):
        r = self.block(block_text(self.commit, self.points({3: {"overlaps": 2}})))
        self.assertEqual(r.verdict, g.DISPROVED)
        shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
        r = self.block(block_text(self.commit, self.points({8: {"trapped": 1}})))
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("trapped", r.notes)

    def test_log_not_one_whole_run_of_this_source_is_not_read(self):
        cases = {
            "round 8 lines": block_text(self.commit, self.points(), rounds=False),
            "another commit": block_text(R8_SHA, self.points()),
            "rounds without lines": block_text(self.commit, self.points({0: {"rounds": 2, "stepped": 1}})),
            "Known point missing": block_text(self.commit, self.points()[1:]),
        }
        for why, text in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                r = self.block(text)
                self.assertEqual(r.verdict, g.UNKNOWN, why)
                self.assertIn("whole and safe 0", r.measured)
                self.assertIn("not read as one whole run", r.notes)
                self.assertTrue(any("scripted block-test log of this source" in m for m in r.missing), why)

    def test_no_trap_sides_keeps_trap_missing(self):
        pts = [dict(p, parked=0) for p in self.points()]
        r = self.block(block_text(self.commit, pts))
        self.assertIn("every point left 1, trap shown 0", r.measured)
        self.assertTrue(any(m.startswith("trapping by test") for m in r.missing))

    def test_unlisted_block_log_is_not_read(self):
        d = self.make_run("Block", {"Other.log": "[2026.12.20-10.00.00:000][  1]LogTemp: Display: nothing\n"}, commit_it=False)
        self.put(d + "/PorterBlock.log", block_text(self.commit, self.points()))
        self.git_commit("run")
        r = self.verdict(g.sy09)
        self.assertIn("bound block-test logs 0", r.measured)
        line = next(x for x in g.run_folder_report(self.repo()) if x.startswith(d + ":"))
        self.assertIn("bound for the game checks", line)
        self.assertIn("does not list, never evidence: ['PorterBlock.log']", line)

    def test_manifest_without_files_does_not_bind(self):
        # A format-1 record (Tools/run_manifest.py) whose runner never called bind(): no files, no outputs, no build.
        d = g.RUNS + "Format1"
        self.put(d + "/PorterBlock.log", block_text(self.commit, self.points()))
        rec = {"format": 1, "run": "Format1", "commit": self.commit, "dirty": False, "contended": False,
               "invocations": [{"tool": "Tools/porter_block.py", "outputs": [{"file": "PorterBlock.log"}]}]}
        self.put(d + "/" + g.MANIFEST, json.dumps(rec))
        self.git_commit("format 1")
        ok, why = g.run_folders(self.repo()).bind(d, g.game_inputs(self.repo()), game=True)
        self.assertFalse(ok)
        self.assertIn("not listed", why)
        self.assertIn("bound block-test logs 0", self.verdict(g.sy09).measured)
        # The same folder with every input listed but one also stays unbound.
        files = {p: self.blob(p) for p in g.game_inputs(self.repo()) if p != g.PORTER}
        self.make_run("Partial", {"PorterBlock.log": block_text(self.commit, self.points())}, files=files)
        self.assertIn("bound block-test logs 0", self.verdict(g.sy09).measured)

    def test_dirty_docs_only_does_not_bind(self):
        # Round8Bench's case: the tree was dirty only under Docs/, and dirty is still not false.
        self.make_run("Bench", {"PorterBlock.log": block_text(self.commit, self.points())}, dirty=True)
        self.assertIn("bound block-test logs 0", self.verdict(g.sy09).measured)

    def test_contended_run_never_counts_for_timing(self):
        text = "[2026.12.20-10.00.00:000][  1]LogTemp: Display: BENCH duck rest 0.00001 margin over score and rest 10.9 dB span 24.0 s\n"
        for name, contended in (("Calm", False), ("Busy", True), ("Unknown", None)):
            self.make_run(name, {"Bench.log": text.replace("10.9", {"Calm": "10.9", "Busy": "11.2", "Unknown": "12.1"}[name])}, contended=contended)
        rf = g.run_folders(self.repo())
        inputs = g.game_inputs(self.repo())
        timed, why = rf.outputs(inputs, game=True, timing=True)
        self.assertEqual([d for d, *_ in timed], [g.RUNS + "Calm"])
        self.assertTrue(any("Busy: contended, never evidence for timing" in w for w in why))
        self.assertTrue(any("Unknown: contended, never evidence for timing" in w for w in why))
        untimed, _ = rf.outputs(inputs, game=True)
        self.assertEqual(sorted(d for d, *_ in untimed), [g.RUNS + n for n in ("Busy", "Calm", "Unknown")])


class R7Fixture(R5Fixture):
    """A copy of the R7_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md) and, with logs(), its run folders."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r7_"))
        shutil.copytree(BASE_R7 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R7 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R7 / g.DOC, self.tmp / g.DOC)

    def logs(self):
        shutil.copytree(BASE_R7 / g.RUNS, self.tmp / g.RUNS)

    def model_and_hold(self):
        r = self.repo()
        po = r.text(g.PORTER)
        model = g.read_porter_model(r, po)
        return model, g.porter_hold_r6(g.blank(po), model)

    def fresh(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        R7Fixture.setUp(self)


LEAVE_LINES = {"off": "MOTH porter leaves 0.19 m off her lane end past player at stage 5",
               "short": "MOTH porter leaves short of her lane end by 1.20 m for player at stage 5",
               "gaveup": "MOTH porter gives up her round for player at stage 2 after 15.01 s held"}


def block_text11(sha, points, complete=None, fmt=True, leave_field=True):
    """A round-11 PorterBlock.log (format=11, leave= on every point line). points: dicts as for block_text, plus leave
    (end, off, short, gaveup; default end when left) and lines (the leave lines logged for it; default its own)."""
    st = "[2026.12.20-10.%02d.%02d:000][  1]LogTemp: Display: "
    out = [st % (0, 0) + f"PORTERBLOCK begin sha={sha} points={len(points)} from=0 to={len(points)} timeout=240.0 stuck=30.0 phase=Morning"
           + (" format=11" if fmt else "")]
    over = trapped = 0
    for i, p in enumerate(points):
        m, s = divmod(i + 1, 60)
        end = p.get("end", "left")
        leave = p.get("leave", "end" if end == "left" else "none")
        out.append(st % (m, s) + f"PORTERBLOCK place i={i} x={p['x']:.3f} y={p['y']:.3f} wx=0.000 wy=0.000 stand=1")
        for k in p.get("lines", [leave] if leave in LEAVE_LINES else []):
            out.append(st % (m, s) + LEAVE_LINES[k])
        for _ in range(p.get("stepped", p.get("rounds", 0))):
            out.append(st % (m, s) + "MOTH porter stepped round player at stage 0 after 3.20 s")
        lv = f" leave={leave}" if leave_field else ""
        out.append(st % (m, s) + f"PORTERBLOCK point i={i} x={p['x']:.3f} y={p['y']:.3f} stand=1 seated=1 stage=5 waits=1 held={p.get('held', 3.0):.1f} "
                   f"rounds={p.get('rounds', 0)} rests=0{lv} left={int(end == 'left')} parked={int(p.get('parked', 0))} end={end} body={p.get('body', '0.800')} cart={p.get('cart', '0.500')} "
                   f"ice={p.get('ice', '0.600')} overlaps={p.get('overlaps', 0)} residents=0 secs=60.0")
        out.append(st % (m, s) + f"PORTERBLOCK trap i={i} parked={int(p.get('parked', 0))} before=15 after=15 arrived=4 trapped={int(p.get('trapped', 0))}")
        over += p.get("overlaps", 0)
        trapped += p.get("trapped", 0)
    c = complete or (len(points), over, trapped)
    out.append(st % (59, 0) + f"PORTERBLOCK complete points={c[0]} overlaps={c[1]} trapped={c[2]}")
    return "\n".join(out) + "\n"


class RefuteRound7(R7Fixture):
    """Gate round 7: CH-12, FP-10 and SY-09 read the round-11 porter (PorterLeave, PorterStillHeld, PorterHoldMost), pinned
    whole as read on the round-11 tip."""

    def test_model_reads_round11(self):
        model, hold = self.model_and_hold()
        self.assertEqual(model["shape"], "r7")
        self.assertEqual(model["leave"], {"most": 15.0, "rest": 8.0, "short": 3.0, "still": .05, "after": 2.5, "retry": 2.0})
        self.assertEqual((hold["reach"], hold["pad"], hold["ahead"], hold["sw_ahead"]), (.55, .35, .45, .45))
        self.assertEqual(g.porter_pins(self.repo()), [])
        run = g.porter_run(model, 1.11)
        self.assertEqual([s for s, _ in run["seen"]], [0, 1, 2, 3, 4, 5, 6])

    def test_ch12_parses_round11(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("code as read on the round-11 tip True", r.measured)
        self.assertIn("after 15 s in all held by one still holder", r.notes)
        self.assertTrue(any("walk check that samples the stage [1, 5]" in m for m in r.missing))

    def test_sy09_r7_clean_is_unknown_with_liveness_argued(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertNotEqual(r.measured, "evidence unparseable")
        self.assertIn("0 by her, 0 by the ice, 0 by the pulled cart, 0 parked onto, 0 drawn onto at midday, 0 on her first frame", r.measured)
        self.assertIn("Liveness against one still holder, proved by code read", r.notes)
        self.assertIn("at 15 s she gives up her round", r.notes)
        self.assertIn("Not bounded by it: holds that alternate between two holders", r.notes)
        self.assertIn(g.TRAP_CODE_R6, r.missing)
        self.assertIn(g.AFTER_LEAVE_R6, r.missing)

    def test_fp10_reads_the_round11_model_and_bench_hold(self):
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)  # spindle-2's films are round 10's, not the benches recorded here
        self.assertNotIn("porter model unread", r.measured)
        self.assertIn("porter seated by the bench's own hold", r.measured)
        self.assertNotIn("s wall", r.measured)  # no wall time from the contended runs' frame times
        self.assertIn("BenchMorning.json filmSha differs from Films.json", r.notes)

    def test_hold_bound_and_leave_constants_are_pinned(self):
        for old, new in (("PorterHoldMost=15.", "PorterHoldMost=1500."), ("PorterRestAfter=8.", "PorterRestAfter=80."),
                         ("PorterRoundSlack=.01", "PorterRoundSlack=-.2"), ("PorterLeaveShort=3.", "PorterLeaveShort=30.")):
            with self.subTest(old):
                self.fresh()
                self.edit(g.PORTER, old, new)
                self.assertIn("Porter.inl constants no model reads", g.porter_pins(self.repo()))
                r = self.verdict(g.sy09)
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"))
                self.assertIn("round-11 tip", r.notes)

    def test_leave_rule_edits_unpin_or_fail_the_read(self):
        cases = {
            # She would leave by drawing first: the early leave after the draw.
            "leave after the draw": ("PorterLeave(Now,Leaves);\n            return;", "PorterLeave(Now,Leaves);"),
            # The hold bound reset on every hold, so alternating breaks never add up.
            "reset per hold": ("if(!PorterWaiting || !Same){PorterStillSince=Now;", "if(!PorterWaiting || !Same){PorterStillHeld=0.;PorterStillSince=Now;"),
            # PorterLeave leaves the cart she pulls standing in the row.
            "cart left": ("if(PorterPose.Pulls && Cart && !PorterParked){Cart->DestroyComponent();Cart=nullptr;CartShown=false;}", ""),
        }
        for why, (old, new) in cases.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                self.assertTrue(g.porter_pins(self.repo()), why)
                for check in (g.sy09, g.ch12):
                    self.assertIn(self.verdict(check).verdict, (g.UNKNOWN,), (why, check.__name__))

    def test_leave_read_without_the_pin(self):
        # The exact reads stand on their own too: with the pins bypassed, each leave edit still fails porter_leave_r7.
        code = g.blank(self.repo().text(g.PORTER))
        flat = re.sub(r"\s+", "", g.body(code, r"void TendPorter\(\)"))
        self.assertTrue(g.porter_leave_r7(code, flat))
        for old, new in (("PorterStillHeld+=Lapse;", ""), ("Leaves=TEXT(\"gaveup\");", "Leaves=nullptr;"),
                         ("PorterLeave(Now,Leaves);return;", "PorterLeave(Now,Leaves);")):
            with self.subTest(old):
                with self.assertRaises(g.Unparsed):
                    g.porter_leave_r7(code, flat.replace(old, new, 1))
        # A write to PorterStillHeld anywhere else under Source/ is not the read.
        srcs = g.source_texts(self.repo()) + ["void X(){PorterStillHeld=0.;}"]
        with self.assertRaises(g.Unparsed):
            g.porter_leave_r7(code, flat, srcs)

    def test_round11_block_log_reads_as_one_whole_run(self):
        self.logs()
        d = g.porter_block_log((self.tmp / g.RUNS / "Round11" / "PorterBlock.log").read_text(encoding="utf-8"))
        self.assertEqual((d["format"], d["errors"], d["complete"]), ("round 11", [], (8, 0, 0)))
        self.assertEqual([p["leave"] for p in d["points"]], ["end"] * 5 + ["off", "end", "end"])
        r = self.repo()
        k = self.model_and_hold()[1]["k"]
        cb = (k["CartX"] - k["CartSide"] - .22, k["CartX"] + k["CartSide"] + .22, k["CartY"] + k["CartHandles"] - .22, k["CartY"] + k["CartTail"] + .22)
        safe, live, trap, why = g.block_judgement(d, d["sha"], g.block_known(r), cb, "round 11")
        self.assertEqual((safe, live, trap), (True, True, False))
        self.assertEqual((why["off"], why["gaveup"], why["held"], why["sides"]), ([5], [], 10.1, ["N", "W"]))
        # The same log judged as a round-10 harness's is not read.
        self.assertFalse(g.block_judgement(d, d["sha"], g.block_known(r), cb, "round 10")[0])

    def test_round11_log_shapes(self):
        pts = known_points(self.repo())
        sha = "0" * 40
        self.assertEqual(g.porter_block_log(block_text11(sha, pts))["errors"], [])
        cases = {
            "format=11 without leave=": (block_text11(sha, pts, leave_field=False), "without leave="),
            "leave= without format=11": (block_text11(sha, pts, fmt=False), "without format=11"),
            "a later format": (block_text11(sha, pts).replace("format=11", "format=12"), "format=12"),
            "off without its line": (block_text11(sha, [dict(pts[0], leave="off", lines=[])] + pts[1:]), "leave= disagrees"),
            "end with a give-up line": (block_text11(sha, [dict(pts[0], lines=["gaveup"])] + pts[1:]), "leave= disagrees"),
            "gaveup with two lines": (block_text11(sha, [dict(pts[0], leave="gaveup", lines=["gaveup", "gaveup"])] + pts[1:]), "leave= disagrees"),
            "none yet left": (block_text11(sha, [dict(pts[0], leave="none")] + pts[1:]), "leave= disagrees"),
            "a word not a leave": (block_text11(sha, [dict(pts[0], leave="away")] + pts[1:]), "leave= disagrees"),
        }
        for why, (text, err) in cases.items():
            with self.subTest(why):
                d = g.porter_block_log(text)
                self.assertTrue(any(err in e for e in d["errors"]), (why, d["errors"]))


class R7Bound(R5Bound):
    """Run folders bound by a committed run.json, in a git work tree made from the R7_COMMIT files."""

    def setUp(self):
        R7Fixture.setUp(self)
        shutil.copytree(BASE_R7 / "Config", self.tmp / "Config")
        for rel in GATE_FILES_R5 + tuple(FILES):
            if (BASE_R7 / rel).is_file() and not (self.tmp / rel).is_file():
                (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE_R7 / rel, self.tmp / rel)
        self.commit = self.git_commit("source")

    def points(self, change=None):
        pts = known_points(self.repo()) + [{"x": x, "y": y, "parked": 1} for x, y in SIDES]
        for i, kw in (change or {}).items():
            pts[i] = dict(pts[i], **kw)
        return pts

    def block(self, text, folder="Block"):
        self.make_run(folder, {"PorterBlock.log": text})
        return self.verdict(g.sy09)

    def r11(self, name):
        return (BASE_R7 / g.RUNS / name).read_text(encoding="utf-8")


MORNING = ("LogInit: Command Line: -game -MarketPhase=Morning\n"
           "[2026.12.20-10.00.00:000][  1]LogTemp: Display: MOTH porter Wes Claywyn speed 1.11 path 56 samples clear 56\n"
           "[2026.12.20-10.00.21:400][  2]LogTemp: Display: MOTH porter Wes Claywyn stage 1 at 21.4 s\n"
           "[2026.12.20-10.00.22:900][  3]LogTemp: Display: MOTH porter Wes Claywyn stage 2 at 22.9 s\n"
           "[2026.12.20-10.00.25:000][  4]LogTemp: Display: MOTH porter Wes Claywyn stage 3 at 25.0 s\n"
           "[2026.12.20-10.00.36:000][  5]LogTemp: Display: MOTH porter Wes Claywyn stage 4 at 36.0 s\n"
           "[2026.12.20-10.00.38:100][  6]LogTemp: Display: MOTH porter Wes Claywyn stage 5 at 38.1 s\n"
           "{early}"
           "[2026.12.20-10.01.00:000][  7]LogTemp: Display: MOTH porter waits 1 held 15.0 s overlaps 0 residents 0\n"
           "[2026.12.20-10.01.00:000][  7]LogTemp: Display: MOTH porter Wes Claywyn left\n")


class BindingRound7(R7Bound):
    def test_round11_block_test_bound_reads_but_code_items_keep_unknown(self):
        r = self.block(self.r11("Round11/PorterBlock.log").replace("sha=842c506f9720d6d32f250d265a08250adeb4f8be", "sha=" + self.commit))
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("bound block-test logs 1 (whole and safe 1, every point left 1 (by giving up her round at some point 0), trap shown 0)", r.measured)
        self.assertIn("leaves end 7, off [5], short [], gave up [], most held 10.1 s", r.measured)
        self.assertTrue(any(m.startswith("trapping by test") for m in r.missing))
        self.assertIn(g.TRAP_CODE_R6, r.missing)

    def test_gaveup_point_counts_for_liveness_but_is_listed(self):
        r = self.block(block_text11(self.commit, self.points({1: {"leave": "gaveup", "held": 15.0}})))
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("every point left 1 (by giving up her round at some point 1)", r.measured)
        self.assertIn("gave up [1]", r.measured)
        self.assertEqual(r.missing, [g.TRAP_CODE_R6, g.AFTER_LEAVE_R6])

    def test_round11_log_missing_leave_is_rejected(self):
        for text in (block_text11(self.commit, self.points(), leave_field=False), block_text(self.commit, self.points())):
            with self.subTest(text[:60]):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                r = self.block(text)
                self.assertIn("whole and safe 0", r.measured)
                self.assertIn("not read as one whole run", r.notes)
                self.assertTrue(any("format=11" in m for m in r.missing))

    def test_gaveup_is_not_a_delivery(self):
        # A morning that logs every stage and leaves, but by giving up her round (or short of her lane end), is not a
        # whole morning for CH-12; one that leaves beside her lane end (off) is.
        for early, whole in (("", 1), (LEAVE_LINES["off"], 1), (LEAVE_LINES["gaveup"], 0), (LEAVE_LINES["short"], 0)):
            with self.subTest(early or "end"):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                line = f"[2026.12.20-10.00.59:000][  6]LogTemp: Display: {early}\n" if early else ""
                self.make_run("Morning", {"Morning.log": MORNING.replace("{early}", line)})
                r = self.verdict(g.ch12)
                self.assertIn(f"whole mornings in them {whole}", r.notes)
                if not whole:
                    self.assertIn("left early, not counted as whole mornings", r.notes)
                    self.assertTrue(any("morning-run log" in m for m in r.missing))

    def test_bench_folder_whose_files_differ_does_not_bind(self):
        files = {p: self.blob(p) for p in g.game_inputs(self.repo())}
        files[g.PORTER] = g._blob(b"not this Porter.inl")
        self.make_run("Morning", {"BenchMorning.log": self.r11("Round11Morning/BenchMorning.log")}, files=files)
        ok, why = g.run_folders(self.repo()).bind(g.RUNS + "Morning", g.game_inputs(self.repo()), game=True)
        self.assertFalse(ok)
        self.assertIn(g.PORTER, why)
        r = self.verdict(g.fp10)
        self.assertIn("bound morning bench logs with her on the route at the stop 0", r.measured)
        self.assertEqual(g.bench_frame_times(self.repo())[0], {})
        # The same log with the right files binds (contended, so still no frame times).
        self.make_run("Morning2", {"BenchMorning.log": self.r11("Round11Morning/BenchMorning.log") + "\n"}, contended=True)
        self.assertIn("bound morning bench logs with her on the route at the stop 1", self.verdict(g.fp10).measured)

    def test_contended_bench_never_counts_for_frame_times(self):
        log = self.r11("Round11Morning/BenchMorning.log")
        self.make_run("Busy", {"BenchMorning.log": log}, contended=True)
        self.make_run("Unknown", {"BenchMorning.log": log + "\n"}, contended=None)
        self.make_run("Quiet/Contended", {"BenchMorning.log": log + "\n\n"}, contended=False)
        times, why = g.bench_frame_times(self.repo())
        self.assertEqual(times, {})
        self.assertTrue(any("contended, never evidence for timing" in w for w in why))
        lines = g.run_folder_report(self.repo())
        busy = next(x for x in lines if x.startswith(g.RUNS + "Busy:"))
        self.assertIn("frame times not read", busy)
        self.make_run("Calm", {"BenchMorning.log": log + "\n\n\n"}, contended=False)
        times, _ = g.bench_frame_times(self.repo())
        self.assertEqual(list(times), [g.RUNS + "Calm/BenchMorning.log"])
        self.assertEqual(times[g.RUNS + "Calm/BenchMorning.log"][1][0], 143.82)
        calm = next(x for x in g.run_folder_report(self.repo()) if x.startswith(g.RUNS + "Calm:"))
        self.assertIn("frame times mean ms per stop [144, 107", calm)

    def framed_run(self, log, folder="Morning", record=True):
        outs = {"BenchMorning.log": log}
        if record:
            outs["BenchMorning.json"] = (BASE_R7 / g.RUNS / "Round11Morning" / "BenchMorning.json").read_text(encoding="utf-8")
        self.make_run(folder, outs)
        return self.verdict(g.fp10)

    def test_framed_delivery_is_read_and_checked(self):
        log = self.r11("Round11Morning/BenchMorning.log")
        r = self.framed_run(log)
        self.assertIn("with the delivery framed [('Morning', 'set down at 108.5 s of film, the camera settled at 102.5 s')]", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)  # the released films are round 10's
        self.assertNotIn("not framed at the Ice cart stop", r.notes)
        cases = {
            "hand-edited second": log.replace("Ice cart at 108.5 s of film", "Ice cart at 104.5 s of film"),
            "settled elsewhere": log.replace("the camera settled at 102.5 s", "the camera settled at 99.5 s"),
            "two lines": log.replace("BENCH porter delivery framed 1:", "BENCH porter delivery framed 1: x\n[2026.12.18-13.43.48:769][465]LogTemp: Display: BENCH porter delivery framed 1:", 1),
        }
        for why, text in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                r = self.framed_run(text)
                self.assertIn("with the delivery framed [], not framed 0", r.measured, why)

    def test_framed_zero_disproves_and_other_film_is_not_shown(self):
        log = self.r11("Round11Morning/BenchMorning.log")
        zero = re.sub(r"Display: BENCH porter delivery framed 1: .*", "Warning: BENCH porter delivery framed 0: set down in stop -1 at -1.0 s "
                      "of film (the camera settled at 102.5 s), stage 5 at the end of stop 3 Ice cart", log)
        r = self.framed_run(zero)
        self.assertIn("the bench logs the delivery not framed at the Ice cart stop", r.notes)
        shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
        r = self.framed_run(log, record=False)  # no record of which film it ran
        self.assertIn("framed but of another film than BenchMorning.json's ['" + g.RUNS + "Morning/BenchMorning.log']", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)

    def test_bound_day_retiring_another_block_disproves_sy06(self):
        day = self.r11("Round11Day/MarketDay.log")
        self.make_run("Day", {"MarketDay.log": day})
        self.assertEqual(self.verdict(g.sy06).verdict, g.TESTED_ONLY)
        shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
        self.make_run("Day", {"MarketDay.log": day.replace("MOTH market retire -11,3 built", "MOTH market retire -10,3 built", 1)})
        r = self.verdict(g.sy06)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertIn("('-10', '3')", r.notes)


TIDE = g.SRC + "TideAudio.cpp"
STEAM_COMMIT = "a233e44"


def _steam_tide(fixed=True):
    """a233e44's TideAudio.cpp (main's procedural steam), with the brace its merge dropped put back when fixed."""
    import subprocess
    t = subprocess.run(["git", "-C", str(REPO), "show", f"{STEAM_COMMIT}:{TIDE}"], capture_output=True, check=True, text=True).stdout
    if fixed:
        assert t.count("        return Bytes;\n    // Procedural steam") == 1
        t = t.replace("        return Bytes;\n    // Procedural steam", "        return Bytes;\n    }\n\n    // Procedural steam")
    return t


class RefuteRound7b(R7Fixture):
    """Refuter round 7: holes found in the round-7 change, and the a233e44 merge (main's procedural steam)."""

    def test_step_out_bound_counts_retries_within_one_hold(self):
        lv = {"most": 15., "after": 2.5, "retry": 2.}
        self.assertEqual(g.step_outs_r7(lv), 7)  # plans at 2.5, 4.5, ..., 14.5 s of one hold, all below 15
        self.assertEqual(g.step_outs_r7({**lv, "most": 14.5}), 6)  # 14.5 itself is the give-up tick, no plan
        self.assertEqual(g.step_outs_r7({**lv, "retry": 3.}), 5)  # a new hold (2.5 s) comes round sooner than a retry
        self.assertEqual(g.step_outs_r7({**lv, "most": 2.5}), 0)
        r = self.verdict(g.sy09)
        self.assertIn("at most 7 step-outs of a way round", r.notes)
        self.assertNotIn("at most 6 step-outs", r.notes)

    def test_leave_blocks_must_run(self):
        code = g.blank(self.repo().text(g.PORTER))
        flat = re.sub(r"\s+", "", g.body(code, r"void TendPorter\(\)"))
        self.assertTrue(g.porter_leave_r7(code, flat))  # the real code has 'if(...)return;' before both: conditional
        self.assertEqual(g._unconditional_returns("if(a)return;if(b){return;}else{return;}for(;;){return;}[](){return;};"), [])
        self.assertEqual(g._unconditional_returns("x;{y;return;}"), [5])
        for block in (g.STILL_R7, g.STAGE6_R7):
            for wrapped in ("if(false){" + block + "}", "{return;}" + block, "return;" + block, "do{return;}while(false);" + block):
                with self.subTest(block=block[:30], wrapped=wrapped[:12]):
                    with self.assertRaises(g.Unparsed):
                        g.porter_leave_r7(code, flat.replace(block, wrapped, 1))

    def test_unbalanced_braces_stop_the_memory_read(self):
        r = self.repo()
        g.require_geometry_sites(r, "x")
        g.require_geometry_sites(r, "x", memory_only=True)
        # Braces inside comments, strings and character literals are not code.
        self.edit(TIDE, "namespace TidePcm\n{", "namespace TidePcm\n{\n    // {\n    static const char* Brace = \"{{\"; static const char Open = '{';")
        self.assertEqual(g.unbalanced_braces(self.repo()), [])
        g.require_geometry_sites(self.repo(), "x", memory_only=True)
        self.edit(TIDE, "static const char Open = '{';", "static const char Open = '{'; {")
        self.assertEqual(g.unbalanced_braces(self.repo()), [(TIDE, 1)])
        with self.assertRaises(g.Unparsed):
            g.require_geometry_sites(self.repo(), "x", memory_only=True)

    def test_merged_steam_is_unbalanced_and_reads_nothing(self):
        (self.tmp / TIDE).write_text(_steam_tide(fixed=False), encoding="utf-8")
        self.assertEqual(g.unbalanced_braces(self.repo()), [(TIDE, 1)])
        self.assertNotEqual(self.verdict(g.en07).verdict, g.PROVED)
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_steam_statements_are_the_new_reading(self):
        (self.tmp / TIDE).write_text(_steam_tide(), encoding="utf-8")
        r = self.repo()
        self.assertEqual(g.unbalanced_braces(r), [])
        g.require_geometry_sites(r, "x")
        g.require_geometry_sites(r, "x", memory_only=True)
        self.assertEqual(self.verdict(g.en07).verdict, g.PROVED)
        self.assertNotEqual(self.verdict(g.sy09).measured, "evidence unparseable")
        # One more write by address, anywhere, is neither reading.
        for old, new in (("        FMemory::Memcpy(Header + 40, &DataBytes, 4);",
                          "        FMemory::Memcpy(Header + 40, &DataBytes, 4);\n        FMemory::Memcpy(Header + 44, &DataBytes, 4);"),
                         ("FMemory::Memcpy(Header + 40, &DataBytes, 4);", "FMemory::Memcpy(Header + 36, &DataBytes, 4);")):
            with self.subTest(new[-40:]):
                (self.tmp / TIDE).write_text(_steam_tide().replace(old, new, 1), encoding="utf-8")
                with self.assertRaises(g.Unparsed):
                    g.require_geometry_sites(self.repo(), "x", memory_only=True)
                self.assertNotEqual(self.verdict(g.en07).verdict, g.PROVED)
        # The old reading with the new file's count, or the new count without its statements, is not accepted either.
        (self.tmp / TIDE).write_text(_steam_tide().replace("        int16* Pcm = reinterpret_cast<int16*>(Header + HeaderBytes);",
                                                           "        int16* Pcm = (int16*)(Header + HeaderBytes);"), encoding="utf-8")
        with self.assertRaises(g.Unparsed):
            g.require_geometry_sites(self.repo(), "x", memory_only=True)


    def test_c_style_and_const_casts_are_memory_sites(self):
        for line in ("*(uint32*)(Bytes.GetData() + 4) = 0;", "auto* P = (const int16 *) Bytes.GetData();",
                     "const_cast<TArray<uint8>&>(Bytes).Reset();"):
            with self.subTest(line):
                self.fresh()
                self.edit(TIDE, "namespace TidePcm\n{", "namespace TidePcm\n{\n    void Poke(TArray<uint8>& Bytes) { " + line + " }")
                self.assertTrue(any(line[:12].replace(" ", "") in st for _, st in g.geometry_sites(self.repo(), True)), line)
                with self.assertRaises(g.Unparsed):
                    g.require_geometry_sites(self.repo(), "x", memory_only=True)


class BindingRefute7(R7Bound):
    """Refuter round 7: a bound block test is safe only by porter_block.py's own passesThrough rule."""

    def test_near_seated_point_is_not_safe(self):
        r = self.block(block_text11(self.commit, self.points()))
        self.assertIn("whole and safe 1", r.measured)  # control: the same log with every distance clear
        for k, v in (("body", "0.440"), ("cart", "0.210"), ("ice", "0.000"), ("body", "-0.100"), ("cart", "x")):
            with self.subTest(k=k, v=v):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                r = self.block(block_text11(self.commit, self.points({2: {k: v}})))
                self.assertIn("whole and safe 0", r.measured)
                self.assertEqual(r.verdict, g.DISPROVED)
                self.assertIn("seated points [2]", r.notes)
        for k, v in (("body", "0.450"), ("cart", "none"), ("ice", "0.220")):
            with self.subTest(k=k, v=v):
                shutil.rmtree(self.tmp / g.RUNS, ignore_errors=True)
                r = self.block(block_text11(self.commit, self.points({2: {k: v}})))
                self.assertIn("whole and safe 1", r.measured)


class Round7Verdicts(unittest.TestCase):
    """The gate on the R7_COMMIT files (not a git tree, so no run folder is bound)."""

    RECORDED = {
        "CH-01": "TESTED_ONLY", "CH-02a": "DISPROVED", "CH-04": "DISPROVED", "CH-06": "TESTED_ONLY", "CH-07": "PROVED",
        "CH-08": "UNKNOWN", "CH-10": "PROVED", "CH-11": "UNKNOWN", "CH-12": "UNKNOWN", "CH-14": "DISPROVED",
        "CH-15": "PROVED", "EN-01": "TESTED_ONLY", "EN-02": "PROVED", "EN-03": "TESTED_ONLY", "EN-05": "PROVED",
        "EN-16": "PROVED", "EN-06": "TESTED_ONLY", "EN-07": "PROVED", "EN-08": "PROVED", "EN-09": "PROVED",
        "EN-10": "DISPROVED", "SY-01": "PROVED", "SY-02": "PROVED", "SY-03": "PROVED", "SY-06": "UNKNOWN",
        "SY-07": "DISPROVED", "SY-08": "TESTED_ONLY", "SY-09": "UNKNOWN", "AU-01": "PROVED", "AU-03": "DISPROVED",
        "AU-04": "UNKNOWN", "AU-08": "PROVED", "FP-02": "UNKNOWN", "FP-04": "UNKNOWN", "FP-05": "DISPROVED",
        "FP-06": "TESTED_ONLY", "FP-07": "DISPROVED", "FP-08": "DISPROVED", "FP-10": "DISPROVED", "FP-21": "DISPROVED",
        "FP-14": "DISPROVED", "FP-15": "PROVED",
    }

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R7)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])


class R8Fixture(R5Fixture):
    """A copy of the R8_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r8_"))
        shutil.copytree(BASE_R8 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R8 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R8 / g.DOC, self.tmp / g.DOC)

    def fresh(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        R8Fixture.setUp(self)

    def model_and_hold(self):
        r = self.repo()
        po = r.text(g.PORTER)
        model = g.read_porter_model(r, po)
        return model, g.porter_hold_r6(g.blank(po), model)


# Edits to the round-14 ParkCart that must never pass: each breaks what SY-09's roll argument rests on.
ROLL_BREAKS = {
    # The step is drawn without the clearance check.
    "no hold for anyone": ("            if(RollBlocked)return;\n", ""),
    # The player is not tested, only the residents.
    "player not tested": ("bool RollBlocked=CartGap(PorterLocal(*Stall,Here),RollAt.X,RollAt.Y,RollYaw)<CartRollClear;", "bool RollBlocked=false;"),
    # The residents are not tested.
    "residents not tested": ("if(PorterResident(I) && CartGap(", "if(false && PorterResident(I) && CartGap("),
    # The step is drawn before it is tested.
    "drawn before the test": ("            RollLast=Now;\n", "            RollLast=Now;PutCart(RollFrom.X,RollFrom.Y,RollYawFrom,true);\n"),
    # The solid is added when the roll starts, not when it ends.
    "solid at the start": ("CartRolling=true;RollFrom=CartAt;", "CartRolling=true;B->Solid.Add(CartBox(*Stall));RollFrom=CartAt;"),
    # The solid is added on every step of the roll.
    "solid each step": ("if(RollTo<RollLength){PutCart(RollAt.X,RollAt.Y,RollYaw,true);return;}",
                        "if(RollTo<RollLength){PutCart(RollAt.X,RollAt.Y,RollYaw,true);B->Solid.Add(CartBox(*Stall));return;}"),
    # A weaker clearance than the one read (the step tested against a smaller gap).
    "a smaller gap": ("RollAt.X,RollAt.Y,RollYaw)<CartRollClear;\n", "RollAt.X,RollAt.Y,RollYaw)<CartRollClear*.5;\n"),
    # The parking no longer waits for CartClear.
    "no CartClear": ("if(!B || !Stall || !CartClear(*Stall) || !CartWay)return;", "if(!B || !Stall || !CartWay)return;"),
}


class RefuteRound8(R8Fixture):
    """Gate round 8: the round-14 porter (PorterGround, the ice hidden while she pulls, the rolling cart) and the heaped
    salt, re-read by hand and re-pinned; each new read refuses the edits that would break what it rests on."""

    def test_model_reads_round14(self):
        model, hold = self.model_and_hold()
        self.assertEqual((model["shape"], model["ground"]), ("r7", True))
        self.assertEqual(g.porter_pins(self.repo()), [])
        self.assertEqual({k: round(v, 3) for k, v in hold["roll"].items()},
                         {"clear": .3, "near": .02, "turn": .5, "least": 2.0, "pace": .8, "step": .1, "move": .12, "turn_step": 6.75})
        self.assertEqual((hold["reach"], hold["pad"], hold["pad_player"]), (.55, .35, .22))
        run = g.porter_run(model, 1.11)
        self.assertEqual([s for s, _ in run["seen"]], [0, 1, 2, 3, 4, 5, 6])

    def test_ch12_parses_round14(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("code as read on the round-14 tip True", r.measured)
        self.assertIn("largest position jump 0.00 m", r.measured)
        self.assertIn("Round 14 draws her at the ground's height", r.notes)
        self.assertTrue(any("walk check that samples the stage [1, 5]" in m for m in r.missing))

    def test_sy09_r8_reads_the_roll(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertNotEqual(r.measured, "evidence unparseable")
        self.assertIn("each roll pose drawn only 0.3 m clear of the player and every resident", r.measured)
        self.assertIn("0 by her, 0 by the ice, 0 by the pulled cart, 0 parked onto, 0 drawn onto at midday, 0 on her first frame", r.measured)
        self.assertIn("The rolling cart (round 14), by code read", r.notes)
        self.assertIn("at most 7 step-outs of a way round", r.notes)
        self.assertIn(g.AFTER_LEAVE_R8, r.missing)
        self.assertNotIn(g.AFTER_LEAVE_R6, r.missing)
        self.assertIn(g.TRAP_CODE_R6, r.missing)

    def test_fp10_reads_the_model_and_the_aimed_release(self):
        r = self.verdict(g.fp10)
        self.assertEqual(r.verdict, g.DISPROVED)
        self.assertNotIn("porter model unread", r.measured)
        self.assertIn("porter seated by the bench's own hold", r.measured)
        self.assertIn("until the film reaches ReleaseAt", r.notes)
        self.assertNotIn("at most BenchPorterLead s", r.notes)
        # A release with another rule is not described as the aimed one.
        self.edit(g.BENCHSRC, "BenchPorterHaul*FilmPerWall;", "BenchPorterHaul*FilmPerWall*2.;")
        r = self.verdict(g.fp10)
        self.assertNotIn("until the film reaches ReleaseAt", r.notes)

    def test_en07_proved_with_the_heaped_salt(self):
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.PROVED)
        self.assertIn("'evening': ('salt heap', 'S02+salt cod', 'salt heap')", r.measured)

    def test_salt_heap_edits_unpin_en07(self):
        cases = {
            # A casting in the heap: the branch is no longer the read one.
            "a casting in the heap": ("        auto SaltHeap=[&](double CX,double CY,int HeapSide)\n        {\n",
                                      "        auto SaltHeap=[&](double CX,double CY,int HeapSide)\n        {\n            Stock(TEXT(\"S02\"),CX,CY,Tall,1.,0.);\n"),
            # The heap only at the Moth pitch: a non-Moth tray whose plan says salt is left empty.
            "no heap at other pitches": ("if(!Fish && Good==1)SaltHeap(N*.844+.05*N,.03,N);", ""),
            # A heap that differs by pitch, not only by slot.
            "a heap by pitch": ("if(!Fish && Good==1)SaltHeap(N*.844+.05*N,.03,N);", "if(!Fish && Good==1)SaltHeap(N*.844+.05*N,.03,N+Seed);"),
        }
        for why, (old, new) in cases.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.SPINDLE, old, new)
                r = self.verdict(g.en07)
                self.assertEqual(r.verdict, g.UNKNOWN, why)
                self.assertIn("re-derive stock_plan", r.notes)

    def test_dresspitch_edit_outside_the_branches_leaves_the_cod_uncounted(self):
        # The round-14 DressPitch print is accepted beside the a68737b one, and only it: a write to the pen before the tail
        # still leaves the cod uncounted, and the Moth evening clash with order 6 comes back.
        self.edit(g.SPINDLE, TAIL_CUT, "    if(Moth)P.Alt-=5.;\n" + TAIL_CUT)
        r = self.verdict(g.en07)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("salt cod not counted: the salt cod is drawn through ['DressPitch']", r.measured)

    def test_roll_breaks_fail_the_read_without_the_pins(self):
        code = g.blank(self.repo().text(g.PORTER))
        k = g.porter_consts(code)
        self.assertTrue(g.cart_roll_r8(code, k, g.source_texts(self.repo())))
        for why, (old, new) in ROLL_BREAKS.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                r = self.repo()
                code = g.blank(r.text(g.PORTER))
                with self.assertRaises(g.Unparsed):
                    g.cart_roll_r8(code, g.porter_consts(code), g.source_texts(r))

    def test_roll_breaks_never_pass_sy09(self):
        for why, (old, new) in ROLL_BREAKS.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                self.assertIn("Porter.inl (walk-check loops and constants aside)", g.porter_pins(self.repo()), why)
                r = self.verdict(g.sy09)
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"), why)
                # With the pins bypassed, the exact roll read still refuses it.
                with self.patched("porter_pins_r8", lambda r_: []):
                    r = self.verdict(g.sy09)
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"), why)
                self.assertIn("ParkCart", r.notes)

    def test_roll_clearance_below_the_padding_is_refused(self):
        self.edit(g.PORTER, "static constexpr double CartRollClear=.3;", "static constexpr double CartRollClear=.1;")
        self.assertIn("Porter.inl constants no model reads", g.porter_pins(self.repo()))
        with self.patched("porter_pins_r8", lambda r_: []):
            r = self.verdict(g.sy09)
        self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"))
        self.assertIn("CartRollClear 0.1 m at least the player padding 0.22 m", r.notes)

    def test_roll_state_written_elsewhere_unpins(self):
        # The round-6 names would not see an outside write of the roll's state; the round-14 names do.
        before6 = g.porter_outside_r6(self.repo())
        before8 = g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R8)
        self.assertEqual(before6, before8)
        self.edit(g.BENCHSRC, "    double BenchFrameMs=0.;\n", "    double BenchFrameMs=0.;\n    void BenchRoll(){CartRolling=false;RollDone=RollLength;}\n")
        self.assertEqual(g.porter_outside_r6(self.repo()), before6)
        self.assertNotEqual(g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R8), before8)
        self.assertIn("porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl", g.porter_pins(self.repo()))
        code = g.blank(self.repo().text(g.PORTER))
        with self.assertRaises(g.Unparsed):
            g.cart_roll_r8(code, g.porter_consts(code), g.source_texts(self.repo()))
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_a_second_solid_or_put_elsewhere_is_refused(self):
        code = g.blank(self.repo().text(g.PORTER))
        k = g.porter_consts(code)
        for extra in ("void X(){if(auto*B=Blocks.Find({-12,4}))B->Solid.Add(CartBox(*MothPitch()));}", "void X(){PutCart(0.,0.,45.,true);}"):
            with self.subTest(extra):
                with self.assertRaises(g.Unparsed):
                    g.cart_roll_r8(code, k, g.source_texts(self.repo()) + [extra])

    def test_ground_edits_fail_the_model(self):
        cases = {
            # The ground rule moves her along the row, not only up.
            "moves her": ("return PorterPlace(X,Y,Yaw,Height(Q)-Height(PorterCentre));", "return PorterPlace(X+.5,Y,Yaw,Height(Q)-Height(PorterCentre));"),
            # It turns her.
            "turns her": ("return PorterPlace(X,Y,Yaw,Height(Q)-Height(PorterCentre));", "return PorterPlace(X,Y,Yaw+10.,Height(Q)-Height(PorterCentre));"),
            # Her frame tilts: a pitch in the frame would make the height move her across the plane.
            "tilted frame": ("PorterFrame=FTransform(FRotator(0,Z(Stall->Axis,0).Rotation().Yaw,0),", "PorterFrame=FTransform(FRotator(5.,Z(Stall->Axis,0).Rotation().Yaw,0),"),
            # The ice in her hands shown while she pulls, against the read (it rides in the bed then).
            "ice shown while pulling": ("IceCarried->SetVisibility(Carrying && !Pulling);", "IceCarried->SetVisibility(Carrying || Pulling);"),
        }
        for why, (old, new) in cases.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                with self.patched("porter_pins_r8", lambda r_: []):
                    for check in (g.sy09, g.ch12):
                        r = self.verdict(check)
                        self.assertEqual(r.verdict, g.UNKNOWN, (why, check.__name__))
                        if check is g.sy09:
                            self.assertEqual(r.measured, "evidence unparseable", why)
        # PorterCentre written outside SeatPorter is not the read.
        self.fresh()
        with self.assertRaises(g.Unparsed):
            g.ground_r8(g.blank(self.repo().text(g.PORTER)), g.source_texts(self.repo()) + ["void X(){PorterCentre=V(1.,2.);}"])

    def test_round11_pins_still_judge_the_round11_shape(self):
        # A Porter.inl without PorterGround is judged by the round-11 read, not the round-14 one.
        r = self.repo()
        code = g.blank(r.text(g.PORTER))
        self.assertTrue(g.porter_read_r8(code))
        self.assertEqual(g.porter_read_name(code), "the round-14 tip")
        self.edit(g.PORTER, "    FTransform PorterGround(double X,double Y,double Yaw)const", "    FTransform PorterLevel(double X,double Y,double Yaw)const")
        code = g.blank(self.repo().text(g.PORTER))
        self.assertEqual(g.porter_read_name(code), "the round-11 tip")
        self.assertIn("Porter.inl (walk-check loops and constants aside)", g.porter_pins(self.repo()))


class Round8Verdicts(unittest.TestCase):
    """The gate on the R8_COMMIT files (not a git tree, so no run folder is bound)."""

    RECORDED = {**Round7Verdicts.RECORDED, "AU-04": "TESTED_ONLY"}  # the owner's spend record (Docs/Owner) is in this tree

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R8)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])


class Round6Verdicts(unittest.TestCase):
    """The gate on the R6_COMMIT files (not a git tree, so no run folder is bound)."""

    RECORDED = {
        "CH-01": "TESTED_ONLY", "CH-02a": "DISPROVED", "CH-04": "DISPROVED", "CH-06": "TESTED_ONLY", "CH-07": "PROVED",
        "CH-08": "UNKNOWN", "CH-10": "PROVED", "CH-11": "UNKNOWN", "CH-12": "UNKNOWN", "CH-14": "DISPROVED",
        "CH-15": "PROVED", "EN-01": "TESTED_ONLY", "EN-02": "PROVED", "EN-03": "TESTED_ONLY", "EN-05": "PROVED",
        "EN-16": "PROVED", "EN-06": "TESTED_ONLY", "EN-07": "PROVED", "EN-08": "PROVED", "EN-09": "PROVED",
        "EN-10": "DISPROVED", "SY-01": "PROVED", "SY-02": "PROVED", "SY-03": "PROVED", "SY-06": "UNKNOWN",
        "SY-07": "DISPROVED", "SY-08": "TESTED_ONLY", "SY-09": "UNKNOWN", "AU-01": "PROVED", "AU-03": "DISPROVED",
        "AU-04": "UNKNOWN", "AU-08": "PROVED", "FP-02": "UNKNOWN", "FP-04": "UNKNOWN", "FP-05": "DISPROVED",
        "FP-06": "TESTED_ONLY", "FP-07": "DISPROVED", "FP-08": "DISPROVED", "FP-10": "DISPROVED", "FP-21": "DISPROVED",
        "FP-14": "DISPROVED", "FP-15": "PROVED",
    }

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R6)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])


class CommittedRepository(unittest.TestCase):
    """The gate on this checkout agrees with the recorded verdicts and exits non-zero."""

    RECORDED = {
        "CH-01": "TESTED_ONLY", "CH-02a": "DISPROVED", "CH-04": "DISPROVED", "CH-06": "TESTED_ONLY", "CH-07": "PROVED",
        "CH-08": "DISPROVED", "CH-10": "PROVED", "CH-11": "UNKNOWN", "CH-12": "DISPROVED", "CH-14": "DISPROVED",
        "CH-15": "DISPROVED", "EN-01": "TESTED_ONLY", "EN-02": "PROVED", "EN-03": "TESTED_ONLY", "EN-05": "PROVED",
        "EN-16": "DISPROVED", "EN-06": "TESTED_ONLY", "EN-07": "DISPROVED", "EN-08": "DISPROVED", "EN-09": "DISPROVED",
        "EN-10": "DISPROVED", "SY-01": "PROVED", "SY-02": "PROVED", "SY-03": "PROVED", "SY-06": "UNKNOWN",
        "SY-07": "DISPROVED", "SY-08": "TESTED_ONLY", "SY-09": "DISPROVED", "AU-01": "PROVED", "AU-03": "DISPROVED",
        "AU-04": "UNKNOWN", "AU-08": "DISPROVED", "FP-02": "UNKNOWN", "FP-04": "UNKNOWN", "FP-05": "DISPROVED",
        "FP-06": "TESTED_ONLY", "FP-07": "DISPROVED", "FP-08": "DISPROVED", "FP-10": "DISPROVED", "FP-21": "DISPROVED",
        "FP-14": "DISPROVED", "FP-15": "DISPROVED",
    }

    def test_verdicts_match_record(self):
        got = {x.id: x.verdict for x in g.run_checks(BASE)}
        self.assertEqual(got, self.RECORDED)

    def test_every_check_names_a_source(self):
        for x in g.run_checks(BASE):
            self.assertTrue(x.sources, x.id)

    def test_main_exit_code(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = g.main(["--root", str(BASE)])
        self.assertEqual(code, 1)
        self.assertIn("AAA: NOT DECLARED", out.getvalue())


if __name__ == "__main__":
    unittest.main()


class OwnerAttestation(R5Bound):
    """AU-04's spend clause: only the owner's exact, complete record lifts it, and only to TESTED_ONLY."""

    GOOD = {"obligation": "AU-04", "owner": "dyl", "said": "no unapproved spend on Old Chimes",
            "at": "2026-12-22T22:25:34Z", "where": "project thread message cmsg_x"}

    def put_records(self, recs):
        self.put(g.OWNER_RECORDS, json.dumps(recs))

    def test_exact_record_is_tested_only(self):
        self.put_records([self.GOOD])
        r = self.verdict(g.au04)
        self.assertEqual(r.verdict, g.TESTED_ONLY)
        self.assertFalse(r.missing)

    def test_incomplete_or_altered_records_do_not_count(self):
        for bad in ({**self.GOOD, "said": "no unapproved spend"}, {**self.GOOD, "owner": "claude"},
                    {**self.GOOD, "where": " "}, {**self.GOOD, "at": "today"}, {**self.GOOD, "obligation": "AU-03"}):
            self.put_records([bad])
            self.assertEqual(self.verdict(g.au04).verdict, g.UNKNOWN, bad)

    def test_unparsable_records_do_not_count(self):
        self.put(g.OWNER_RECORDS, "{not json")
        self.assertEqual(self.verdict(g.au04).verdict, g.UNKNOWN)

    def test_attestation_never_hides_a_voice_violation(self):
        self.put_records([self.GOOD])
        self.edit(g.AUDIO, "    // Route audio", "    void Talk(){Speak(TEXT(\"x\"));}\n    // Route audio")
        self.assertEqual(self.verdict(g.au04).verdict, g.DISPROVED)


RAIN = g.SRC + "RainScore.h"
# Edits to the rain score's writes by address that must never pass the round-9 reading: each one changes what was read.
RAIN_BREAKS = {
    "WordAt copies 8 bytes into its 4-byte local": (RAIN, "std::memcpy(&Value, Data, 4);", "std::memcpy(&Value, Data, 8);"),
    "a PCM pair copied over the bus ramp": (RAIN, "std::memcpy(Pair, Data+4*F, 4);", "std::memcpy(&Bus, Data+4*F, 4);"),
    "Fill writes through a non-const view": (TIDE, "reinterpret_cast<const uint8*>(Buffer)", "reinterpret_cast<uint8*>(Buffer)"),
    "Render clears more than its output": (RAIN, "            while (Frames>0)\n            {\n                constexpr int Quantum",
                                           "            std::memset(Output, 0, Frames*8);\n            while (Frames>0)\n            {\n                constexpr int Quantum"),
    "a C-style cast write into the bank": (RAIN, "            Pcm = Data+12;", "            Pcm = Data+12;\n            *(uint32_t*)(Pcm) = 0;"),
    "a second WordAt copy": (RAIN, "        std::memcpy(&Value, Data, 4);", "        std::memcpy(&Value, Data, 4);\n        std::memcpy(&Value, Data, 4);"),
}


class R9Fixture(R5Fixture):
    """A copy of the R9_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r9_"))
        shutil.copytree(BASE_R9 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R9 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R9 / g.DOC, self.tmp / g.DOC)

    def fresh(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        R9Fixture.setUp(self)


class RefuteRound9(R9Fixture):
    """Gate round 9: the rain score's three new writes by address, read by hand and pinned; the held roll read from a block
    test; the contention record held to run_manifest's idle rule; the score a duck margin was measured against."""

    def test_rain_reading_is_accepted(self):
        r = self.repo()
        self.assertEqual(g.unbalanced_braces(r), [])
        g.require_geometry_sites(r, "x")
        g.require_geometry_sites(r, "x", memory_only=True)
        new = [x for x in g.geometry_sites(r, True) if x[0] == RAIN or "QueueAudio" in x[1]]
        self.assertEqual(new, [(RAIN, "std::memcpy(&Value,Data,4)"), (RAIN, "std::memcpy(Pair,Data+4*F,4)"),
                               (TIDE, "Stream->QueueAudio(reinterpret_cast<constuint8*>(Buffer),Count*4)")])
        self.assertEqual(self.verdict(g.en07).verdict, g.PROVED)
        self.assertIn("salt cod", self.verdict(g.en07).measured)
        self.assertNotEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_rain_breaks_match_no_reading(self):
        for name, (rel, old, new) in RAIN_BREAKS.items():
            with self.subTest(name):
                self.fresh()
                self.edit(rel, old, new)
                with self.assertRaises(g.Unparsed):
                    g.require_geometry_sites(self.repo(), "x", memory_only=True)
                self.assertNotEqual(self.verdict(g.en07).verdict, g.PROVED)
                self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_reading_needs_its_counts_and_its_text(self):
        # The rain fingerprint with another per-file split, or the old counts with the new statements, is refused.
        r = self.repo()
        with self.patched("MEMORY_SITES_RAIN", (g.MEMORY_SITES_RAIN[0], {**g.MEMORY_SITES_RAIN[1], RAIN: 1, TIDE: 14})):
            with self.assertRaises(g.Unparsed):
                g.require_geometry_sites(r, "x", memory_only=True)
        with self.patched("MEMORY_SITES_RAIN", g.MEMORY_SITES):
            with self.assertRaises(g.Unparsed):
                g.require_geometry_sites(r, "x", memory_only=True)

    def test_held_roll_read_from_the_block_log(self):
        import subprocess
        log = subprocess.run(["git", "-C", str(REPO), "show", f"{R9_COMMIT}:{g.RUNS}Round14/PorterBlock.log"],
                             capture_output=True, check=True, text=True).stdout
        b = g.porter_block_log(log)
        self.assertEqual(b["errors"], [])
        self.assertEqual([p["i"] for p in b["points"] if p["roll_held"]], [3])
        self.assertEqual([p["i"] for p in b["points"] if p["rolls"]], [0, 2, 3, 5, 6, 7])
        self.assertEqual([p["i"] for p in b["points"] if p["parked"]], [0, 2, 5, 6, 7])
        p3 = b["points"][3]
        self.assertEqual((p3["rolls"][-1][1], p3["parked"], p3["cart"]), (3.32, False, .301))
        note = g.held_roll_note([("L", b, (True, True, False, {}))])
        self.assertIn("point 3 (-3.3, 1.85): the cart began a 3.32 m roll at 2026-12-23 03:45:04Z", note)
        self.assertIn("not a player standing inside that cart after she has gone", note)
        # An unsafe or unread log shows nothing, and a parked line after the roll means it was not held.
        self.assertEqual(g.held_roll_note([("L", b, (False, False, False, {}))]), "")
        parked = log.replace("place over 4.1 s\n", "place over 4.1 s\n[2026.12.23-03.45.09:000][900]LogTemp: Display: MOTH porter cart parked after rolling\n", 1)
        self.assertNotEqual(parked, log)
        self.assertEqual([p["i"] for p in g.porter_block_log(parked)["points"] if p["roll_held"]], [])

    def test_contended_record_follows_the_idle_rule(self):
        idle = {"name": "UnrealEditor.exe", "pid": 1, "idle": True, "cpuSeconds": .2}
        def m(top=False, inv=False, others=(idle,), limit=1.):
            return {"contended": top, "invocations": [{"contended": inv, "contention": {"contended": inv, "others": list(others),
                                                                                         "idleCpuSeconds": limit}}]}
        self.assertFalse(g.contended_run("R", m()))
        self.assertFalse(g.contended_run("R", m(others=())))
        self.assertFalse(g.contended_run("R", {"contended": False}))  # the gate's own fixtures: no invocations
        self.assertTrue(g.contended_run("R", m(top=True)))
        self.assertTrue(g.contended_run("R", m(top=None)))
        self.assertTrue(g.contended_run("R/Contended", m()))
        self.assertTrue(g.contended_run("R", m(inv=True)))
        for o in ({"name": "blender.exe"}, dict(idle, idle=False), dict(idle, cpuSeconds=None), dict(idle, cpuSeconds=1.0),
                  dict(idle, cpuSeconds=-1), dict(idle, cpuSeconds=True), "blender.exe"):
            with self.subTest(o):
                self.assertTrue(g.contended_run("R", m(others=(o,))))
        # A record that claims a looser threshold is held to 1 s.
        self.assertTrue(g.contended_run("R", m(others=(dict(idle, cpuSeconds=3.),), limit=5.)))
        self.assertTrue(g.contended_run("R", {"contended": False, "invocations": ["x"]}))

    def test_duck_margin_names_its_score(self):
        log = (BASE_R9 / g.RUNS / "Round13bMorning" / "BenchMorning.log").read_text(encoding="utf-8")
        self.assertIn("against the location loops (no 'TORRID SCORE orchestra online' line)", g.bench_summary(log))
        on = log.replace("\n", "\n[2026.12.23-03.40.37:271][  0]LogTemp: Display: TORRID SCORE orchestra online, 298111600 bytes\n", 1)
        self.assertIn("dB against the orchestra score", g.bench_summary(on))
        self.assertNotIn("orchestra score", g.bench_summary(log.replace("\n", "\nTORRID SCORE orchestra online, 1 bytes\n", 1)))

    def test_report_says_the_stopped_day_failed(self):
        lines = [l for l in g.run_folder_report(g.Repo(BASE_R9)) if l.startswith(g.RUNS + "Round14/Stopped/Round14Day:")]
        self.assertEqual(len(lines), 1)
        self.assertIn("runner status failed (exit 4294967295): checks failed", lines[0])

    def test_au08_reads_the_orchestra_path(self):
        r = self.verdict(g.au08)
        self.assertEqual(r.verdict, g.PROVED)
        self.assertIn("SetLocation starts no loop", r.notes)
        self.assertNotIn("SetLocation starts no loop", g.au08(g.Repo(BASE_R8)).notes)
        # The orchestra branch after StartLoop, or a cue per area, is not the read path: no note (the verdict is the loops').
        self.edit(RAIN, "const Cue Place = Area==2 ? Vault : Streets;", "const Cue Place = Area==5 ? Vault : Streets;")
        self.assertNotIn("SetLocation starts no loop", self.verdict(g.au08).notes)

    def test_fp21_prints_every_module(self):
        r = g.fp21(g.Repo(BASE_R9))
        self.assertIn("bench modules {editor:7e14bf70/e508a252, packaged:8e910a7f}", r.measured)
        self.assertEqual(r.verdict, g.DISPROVED)


class R9Bound(R5Bound):
    """Run folders bound by a committed run.json, in a git work tree made from the R9_COMMIT files."""

    def setUp(self):
        R9Fixture.setUp(self)
        shutil.copytree(BASE_R9 / "Config", self.tmp / "Config")
        for rel in GATE_FILES_R5 + tuple(FILES):
            if (BASE_R9 / rel).is_file() and not (self.tmp / rel).is_file():
                (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE_R9 / rel, self.tmp / rel)
        self.commit = self.git_commit("source")


class BindingRound9(R9Bound):
    def test_round14_block_test_bound_shows_the_held_roll(self):
        log = (BASE_R9 / g.RUNS / "Round14" / "PorterBlock.log").read_text(encoding="utf-8")
        log = log.replace("sha=3584aa2467b0915f8f2bb70cb18aadc1097ea586", "sha=" + self.commit)
        self.make_run("Block", {"PorterBlock.log": log})
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("bound block-test logs 1 (whole and safe 1, every point left 1", r.measured)
        self.assertIn("a bound block test shows it: Docs/Spindle/Logs/Block/PorterBlock.log point 3 (-3.3, 1.85): the cart began a "
                      "3.32 m roll at 2026-12-23 03:45:04Z", r.notes)
        # The held roll is a note, not a test of the player inside the cart after she has gone: that item stays missing.
        self.assertTrue(any("cart left unparked, or held mid-roll, on the walk after she has gone" in x for x in r.missing))
        self.assertFalse(any("a scripted block-test log of this source" in x for x in r.missing))


class Round9Verdicts(unittest.TestCase):
    """The gate on the R9_COMMIT files (not a git tree, so no run folder is bound)."""

    # Round 8's, with SY-07 and AU-03 TESTED_ONLY: Docs/Spindle/Bench*Chimes.json are now round 13b's packaged benches
    # (module 8e910a7f), which hold every stand and the room at every market stop; the 5abdae9 package's records did not.
    RECORDED = {**Round8Verdicts.RECORDED, "SY-07": "TESTED_ONLY", "AU-03": "TESTED_ONLY"}

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R9)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])


class R10Fixture(R5Fixture):
    """A copy of the R10_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r10_"))
        shutil.copytree(BASE_R10 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R10 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R10 / g.DOC, self.tmp / g.DOC)

    def fresh(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        R10Fixture.setUp(self)

    def model_and_hold(self):
        r = self.repo()
        po = r.text(g.PORTER)
        model = g.read_porter_model(r, po)
        return model, g.porter_hold_r6(g.blank(po), model)


# Edits to b56a353's solid roll and re-read ways that must never pass: each breaks what SY-09's round-10 note rests on.
SOLID_BREAKS = {
    # A step's solid added without the way check.
    "solid without the way check": ("if(CartLeavesWayAt(StepBox,false)){B->Solid.Add(StepBox);", "if(true){B->Solid.Add(StepBox);"),
    # The previous step's solid not dropped before the next is added: two transient solids stand at once.
    "previous solid kept": ("PutCart(RollAt.X,RollAt.Y,RollYaw,true);\n                DropRollSolid();\n",
                            "PutCart(RollAt.X,RollAt.Y,RollYaw,true);\n"),
    # The transient solid kept beside the parked one at the end of the roll.
    "transient kept at the end": ("        DropRollSolid();\n        PutCart(CartX,CartY,0.,true);\n", "        PutCart(CartX,CartY,0.,true);\n"),
    # The solid put where the roll started, not where the cart is drawn.
    "solid where it is not drawn": ("CartBoxAt(*Stall,RollAt,RollYaw)", "CartBoxAt(*Stall,RollFrom,RollYawFrom)"),
    # The solid added before the step is tested against the player.
    "solid before the test": ("            bool RollBlocked=", "            B->Solid.Add(CartBoxAt(*Stall,RollAt,RollYaw));\n            bool RollBlocked="),
    # Unparked, a change of the solids round its place no longer re-reads CartWay.
    "never re-reads": ("if(!PorterParked){CartWay=-1;return;}", "if(!PorterParked)return;"),
    # Parked, a cart that would now close a way keeps its solid.
    "parked solid kept": ("        CartWay=0;\n        if(auto* B=Blocks.Find({-12,4})){const FObstacle Box=CartBox(Stall);B->Solid.RemoveAll([&](const FObstacle& O){return SameSolid(O,Box);});}\n",
                          "        CartWay=0;\n"),
    # Parked, the way is never tested again.
    "parked never re-tested": ("if(CartWay==0 || CartLeavesWayAt(CartBox(Stall),false))return;", "return;"),
    # The signature is not recorded at parking, so the first change after parking is taken as a first reading.
    "no signature at parking": ("        PorterParked=true;\n        CartSign=CartNearSign(*Stall);\n", "        PorterParked=true;\n"),
    # The signature never changes.
    "a blind signature": ("const uint32 Now=CartNearSign(Stall);", "const uint32 Now=CartSign;"),
    # The roll's own solid counted against itself in the way check.
    "roll solid tested against": ("for(const auto& O:Pair.Value.Solid)if(!IsRollSolid(O) && (O.Mid-Box.Mid).Size()",
                                  "for(const auto& O:Pair.Value.Solid)if((O.Mid-Box.Mid).Size()"),
    # A roll step that writes CartRoom (CartFreesPlayer would then read a moving box's room).
    "roll writes CartRoom": ("        if(Room)CartRoom.Init(0,NX*NY);\n", "        CartRoom.Init(0,NX*NY);\n"),
    # The two pads differ.
    "unequal pads": ("V(CartSide+.22,(CartTail-CartHandles)*.5+.22)", "V(CartSide+.22,(CartTail-CartHandles)*.5+.1)"),
    # A retired porter leaves the transient solid in the block.
    "retire keeps the solid": ("        DropRollSolid();\n        CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;\n",
                               "        CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;\n"),
    # DropRollSolid forgets to say the solid is gone.
    "drop keeps the flag": ("return SameSolid(O,RollSolid);});\n        RollSolidOn=false;\n", "return SameSolid(O,RollSolid);});\n"),
    # TendPorter no longer reads the ways again.
    "no TendCartWay call": ("        if(Cart)if(const FSpindle* WayStall=MothPitch())TendCartWay(*WayStall);\n", ""),
}


class RefuteRound10(R10Fixture):
    """Gate round 10: b56a353's rolling cart, solid where it is drawn, and the ways round it read again when the solids near
    its place change; re-read by hand and re-pinned, with what it does not cover stated."""

    def test_model_reads_the_solid_roll(self):
        model, hold = self.model_and_hold()
        code = g.blank(self.repo().text(g.PORTER))
        self.assertTrue(g.porter_read_r10(code))
        self.assertEqual(g.porter_read_name(code), "the round-14 solid-cart tip (b56a353)")
        self.assertEqual(g.porter_pins(self.repo()), [])
        roll = hold["roll"]
        self.assertEqual({k: (round(v, 3) if isinstance(v, float) else v) for k, v in roll.items()},
                         {"clear": .3, "near": .02, "turn": .5, "least": 2.0, "pace": .8, "step": .1, "move": .12, "turn_step": 6.75,
                          "solid": True, "pad": .22, "corner": .311, "grid": (128, 156), "edges_on_grid": True})
        self.assertTrue(g.cart_roll_r10(code, g.porter_consts(code), g.source_texts(self.repo())))
        # Round 8's exact roll read does not take b56a353's ParkCart.
        with self.assertRaises(g.Unparsed):
            g.cart_roll_r8(code, g.porter_consts(code))

    def test_sy09_states_the_solid_roll_and_its_gaps(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("solid where it is drawn (the footprint padded 0.22 m, corners 0.311 m) only where CartLeavesWayAt holds", r.measured)
        self.assertIn("0 by her, 0 by the ice, 0 by the pulled cart, 0 parked onto, 0 drawn onto at midday, 0 on her first frame", r.measured)
        self.assertIn("since b56a353 the cart is solid where it is drawn while it rolls", r.notes)
        self.assertIn("CartSign 0 doubles as 'not yet read'", r.notes)
        self.assertIn("128 x 156 = 19968 cells", r.notes)
        self.assertIn("whose corners reach 0.311 m", r.notes)
        self.assertNotIn("the cart is shown and not solid, so it cannot trap anyone", r.notes)
        self.assertIn(g.TRAP_CODE_R10.format(nx=128, ny=156), r.missing)
        self.assertIn(g.CORNER_R10.format(clear=.3, corner=.22 * 2 ** .5, pad=.22), r.missing)
        self.assertIn(g.AFTER_LEAVE_R10, r.missing)
        for old in (g.TRAP_CODE_R6, g.AFTER_LEAVE_R8, g.AFTER_LEAVE_R6):
            self.assertNotIn(old, r.missing)
        self.assertTrue(any(x.startswith("trapping by test") for x in r.missing))

    def test_ch12_parses_the_solid_roll(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("code as read on the round-14 solid-cart tip (b56a353) True", r.measured)
        self.assertIn("neither writes her stage, her clock or her pose", r.notes)
        self.assertFalse(any("the gate re-read" in m for m in r.missing))

    def test_solid_breaks_fail_the_read_without_the_pins(self):
        for why, (old, new) in SOLID_BREAKS.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                r = self.repo()
                code = g.blank(r.text(g.PORTER))
                with self.assertRaises(g.Unparsed):
                    model = g.read_porter_model(r, r.text(g.PORTER))
                    g.porter_hold_r6(code, model)
                    g.cart_roll_r10(code, g.porter_consts(code), g.source_texts(r))

    def test_solid_breaks_never_pass_sy09(self):
        for why, (old, new) in SOLID_BREAKS.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                self.assertIn("Porter.inl (walk-check loops and constants aside)", g.porter_pins(self.repo()), why)
                r = self.verdict(g.sy09)
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"), why)
                with self.patched("porter_pins_r10", lambda r_: []):
                    r = self.verdict(g.sy09)
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"), why)

    def test_corner_item_follows_the_numbers(self):
        # With CartRollClear at least the solid's corner reach the corner item and note go; below it they stay.
        self.edit(g.PORTER, "static constexpr double CartRollClear=.3;", "static constexpr double CartRollClear=.32;")
        self.assertIn("Porter.inl constants no model reads", g.porter_pins(self.repo()))
        with self.patched("porter_pins_r10", lambda r_: []):
            r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertNotIn("whose corners reach", r.notes)
        self.assertFalse(any("never puts its solid round a still player" in x for x in r.missing))
        self.fresh()
        self.edit(g.PORTER, "static constexpr double CartRollClear=.3;", "static constexpr double CartRollClear=.31;")
        with self.patched("porter_pins_r10", lambda r_: []):
            r = self.verdict(g.sy09)
        self.assertTrue(any("CartRollClear (0.31 m) at least the solid's corner reach (0.311 m" in x for x in r.missing))
        # A pad other than the player's padding is refused.
        self.fresh()
        self.edit(g.PORTER, "V(CartSide+.22,(CartTail-CartHandles)*.5+.22)", "V(CartSide+.1,(CartTail-CartHandles)*.5+.1)")
        with self.patched("porter_pins_r10", lambda r_: []):
            r = self.verdict(g.sy09)
        self.assertEqual(r.measured, "evidence unparseable")
        self.assertIn("the roll's solid padded 0.1 m, the player padding 0.22 m", r.notes)

    def test_solid_state_written_elsewhere_unpins(self):
        # The round-8 names do not see an outside write of the solid's state or a call of the new pieces; round 10's do.
        before8 = g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R8)
        before10 = g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R10)
        self.assertEqual(before8, before10)
        for extra in ("void BenchSolid(){RollSolidOn=false;}", "void BenchSolid(){CartSign=0;}", "void BenchSolid(){DropRollSolid();}"):
            with self.subTest(extra):
                self.fresh()
                self.edit(g.BENCHSRC, "    double BenchFrameMs=0.;\n", "    double BenchFrameMs=0.;\n    " + extra + "\n")
                self.assertEqual(g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R8), before8)
                self.assertNotEqual(g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R10), before10)
                self.assertIn("porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl", g.porter_pins(self.repo()))
                code = g.blank(self.repo().text(g.PORTER))
                with self.assertRaises(g.Unparsed):
                    g.cart_roll_r10(code, g.porter_consts(code), g.source_texts(self.repo()))
                self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_a_second_step_solid_is_refused(self):
        code = g.blank(self.repo().text(g.PORTER))
        k = g.porter_consts(code)
        for extra in ("void X(){if(auto*B=Blocks.Find({-12,4}))B->Solid.Add(StepBox);}",
                      "void X(){if(auto*B=Blocks.Find({-12,4}))B->Solid.RemoveAll([](const FObstacle&){return true;});}",
                      "void X(){TendCartWay(*MothPitch());}"):
            with self.subTest(extra):
                with self.assertRaises(g.Unparsed):
                    g.cart_roll_r10(code, k, g.source_texts(self.repo()) + [extra])

    def test_round14_pins_still_judge_the_round14_shape(self):
        # A Porter.inl without TendCartWay is judged by round 8's read (and fails it: ParkCart is not round 8's).
        self.edit(g.PORTER, "    void TendCartWay(const FSpindle& Stall)\n", "    void TendCartWays(const FSpindle& Stall)\n")
        code = g.blank(self.repo().text(g.PORTER))
        self.assertFalse(g.porter_read_r10(code))
        self.assertEqual(g.porter_read_name(code), "the round-14 tip")
        self.assertIn("Porter.inl (walk-check loops and constants aside)", g.porter_pins(self.repo()))
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")
        # And round 8's tree is still read as round 8 read it.
        self.assertEqual(g.porter_pins(g.Repo(BASE_R8)), [])
        self.assertIn(g.TRAP_CODE_R6, g.sy09(g.Repo(BASE_R8)).missing)


class R10Bound(R5Bound):
    """Run folders bound by a committed run.json, in a git work tree made from the R10_COMMIT files."""

    def setUp(self):
        R10Fixture.setUp(self)
        shutil.copytree(BASE_R10 / "Config", self.tmp / "Config")
        for rel in GATE_FILES_R5 + tuple(FILES):
            if (BASE_R10 / rel).is_file() and not (self.tmp / rel).is_file():
                (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE_R10 / rel, self.tmp / rel)
        self.commit = self.git_commit("source")


class BindingRound10(R10Bound):
    def test_round14_block_test_rebound_names_the_solid_held_roll(self):
        # Round 14's block log, as if run on this source: the held roll's note says the cart may be solid where it stood,
        # and the trap and after-she-has-gone items stay missing.
        log = (BASE_R10 / g.RUNS / "Round14" / "PorterBlock.log").read_text(encoding="utf-8")
        log = log.replace("sha=3584aa2467b0915f8f2bb70cb18aadc1097ea586", "sha=" + self.commit)
        self.make_run("Block", {"PorterBlock.log": log})
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("bound block-test logs 1 (whole and safe 1, every point left 1", r.measured)
        self.assertIn("solid where it stood if that step passed CartLeavesWayAt, else passable", r.notes)
        self.assertIn(g.AFTER_LEAVE_R10, r.missing)
        self.assertFalse(any("a scripted block-test log of this source" in x for x in r.missing))


class Round10Verdicts(unittest.TestCase):
    """The gate on the R10_COMMIT files (not a git tree, so no run folder is bound): round 9's verdicts."""

    RECORDED = dict(Round9Verdicts.RECORDED)

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R10)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])


class R11Fixture(R5Fixture):
    """A copy of the R11_COMMIT source (Source/, Docs/Spindle/*.json, Docs/Spindle.md)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_r11_"))
        shutil.copytree(BASE_R11 / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (BASE_R11 / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        shutil.copy(BASE_R11 / g.DOC, self.tmp / g.DOC)

    def fresh(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        R11Fixture.setUp(self)

    def read_r11(self, extra=()):
        r = self.repo()
        code = g.blank(r.text(g.PORTER))
        return g.cart_roll_r11(code, g.porter_consts(code), g.source_texts(r) + list(extra), r.text(g.BOROUGH))

    def sy09_unpinned(self):
        """SY-09 with the porter pins bypassed, so only the exact reads can refuse an edit."""
        with self.patched("porter_pins_r11", lambda r_: []), self.patched("porter_pins_r10", lambda r_: []):
            return self.verdict(g.sy09)


_R11_SRC = None


def r11_porter():
    global _R11_SRC
    if _R11_SRC is None:
        _R11_SRC = (BASE_R11 / g.PORTER).read_text(encoding="utf-8")
    return _R11_SRC


# Edits to 0c2b142's held roll and re-read ways that must never pass: each breaks what SY-09's round-11 note rests on.
HELD_BREAKS = {
    # A step held by CartRollClear keeps its solid (e19a818's shape: the solid that closed her way round the player).
    "held step keeps its solid": ("if(RollBlocked){DropRollSolid();return;}", "if(RollBlocked)return;"),
    # The held step drops the solid but takes the step anyway.
    "held step still steps": ("if(RollBlocked){DropRollSolid();return;}", "if(RollBlocked){DropRollSolid();}"),
    # The parked re-check tests the cart's own solid again (round 10's shape).
    "re-check against its own solid": ("if(!IsRollSolid(O) && !SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);",
                                       "if(!IsRollSolid(O) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);"),
    # The way check leaves out every solid, not only a copy of the box.
    "every solid left out": ("if(!IsRollSolid(O) && !SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);",
                             "if(!IsRollSolid(O) && SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);"),
    # The signature counts the parked solid (so removing it reads as a change).
    "signature counts the parked solid": ("            if(!IsRollSolid(O) && !SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+CartMargin*1.5)\n",
                                          "            if(!IsRollSolid(O) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+CartMargin*1.5)\n"),
    # The way check reads fewer blocks than Allowed() does.
    "way check cut narrower": ("if(Pair.Value.LOD>=1)if((Pair.Value.Site-Box.Mid).SizeSquared()<=156*156)",
                               "if(Pair.Value.LOD>=1)if((Pair.Value.Site-Box.Mid).SizeSquared()<=56*56)"),
    # The signature reads fewer blocks than the way check.
    "signature cut narrower": ("if(Pair.Value.LOD>=1 && (Pair.Value.Site-Box.Mid).SizeSquared()<=156*156)",
                               "if(Pair.Value.LOD>=1 && (Pair.Value.Site-Box.Mid).SizeSquared()<=56*56)"),
    # The signature drops LOD 1 blocks the way check reads.
    "signature LOD 2 only": ("if(Pair.Value.LOD>=1 && (Pair.Value.Site-Box.Mid).SizeSquared()<=156*156)",
                             "if(Pair.Value.LOD>=2 && (Pair.Value.Site-Box.Mid).SizeSquared()<=156*156)"),
    # A held roll's solid is never read again.
    "held solid never re-read": ("if(RollSolidOn && !CartLeavesWayAt(RollSolid,false))", "if(false && !CartLeavesWayAt(RollSolid,false))"),
    # A held roll's solid that would now close a way is kept.
    "held solid kept on re-read": ("        {\n            DropRollSolid();\n            UE_LOG(LogTemp,Warning,TEXT(\"MOTH porter rolling cart",
                                   "        {\n            UE_LOG(LogTemp,Warning,TEXT(\"MOTH porter rolling cart"),
    # The first reading is never recorded: every frame re-reads, and the parked branch runs on a stale flag.
    "first reading never recorded": ("CartSign=Now;CartSignRead=true;", "CartSign=Now;"),
    # CartSign 0 taken as 'not read' again.
    "sign 0 as unread": ("if(CartSignRead && Now==CartSign)return;", "if(Now==CartSign)return;"),
    # The flag not set at parking: the first change after parking is taken as a first reading.
    "flag not set at parking": ("CartSign=CartNearSign(*Stall);CartSignRead=true;", "CartSign=CartNearSign(*Stall);"),
    # A retired porter leaves the flag set: the next seating's first reading re-checks against the old signature.
    "retire keeps the flag": ("CartSign=0;CartSignRead=false;", "CartSign=0;"),
    # A roll step fills CartRoom.
    "roll writes CartRoom": ("        if(FillRoom)CartRoom.Init(0,NX*NY);\n", "        CartRoom.Init(0,NX*NY);\n"),
    # The roll's own solid counted against itself in the way check.
    "roll solid tested against": ("if(!IsRollSolid(O) && !SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);",
                                  "if(!SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);"),
    # A retired porter leaves the transient solid in the block.
    "retire keeps the solid": ("        DropRollSolid();\n        CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;CartSignRead=false;\n",
                               "        CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;CartSignRead=false;\n"),
    # The parameter named Room again (it hides FRun::Room: a compile error with shadowing warnings as errors).
    "parameter hides Room": ("bool CartLeavesWayAt(const FObstacle& Box,bool FillRoom)", "bool CartLeavesWayAt(const FObstacle& Box,bool Room)"),
    # The parked re-check runs before the held roll's, and returns before it for a parked cart that keeps its way.
    "held re-check after the parked one": (
        "        if(RollSolidOn && !CartLeavesWayAt(RollSolid,false))\n",
        "        if(PorterParked && CartWay!=0 && CartLeavesWayAt(CartBox(Stall),false))return;\n        if(RollSolidOn && !CartLeavesWayAt(RollSolid,false))\n"),
}


def held_breaks():
    """HELD_BREAKS with round 10's SOLID_BREAKS whose anchor 0c2b142 still has, exactly once."""
    src = r11_porter()
    out = {"r10 " + k: v for k, v in SOLID_BREAKS.items() if src.count(v[0]) == 1}
    out.update(HELD_BREAKS)
    return out


_HELD_START_OLD = "if(!B || !Stall || !CartClear(*Stall) || !CartWay)return;"
_HELD_START_NEW = "if(!B || !Stall)return;\n        if(!CartClear(*Stall) || !CartWay){DropRollSolid();return;}"


class RefuteRound12(R11Fixture):
    """Gate round 12: d14bf47 splits ParkCart's first return so a roll held before it moves drops its solid too. Built on
    0c2b142's files with that one edit, which is all Porter.inl changed between them."""

    def setUp(self):
        super().setUp()
        self.edit(g.PORTER, _HELD_START_OLD, _HELD_START_NEW)

    def test_reads_the_held_start(self):
        r = self.repo()
        code = g.blank(r.text(g.PORTER))
        self.assertTrue(g.porter_read_r12(code))
        self.assertEqual(g.porter_read_name(code), "the held-start tip (d14bf47)")
        self.assertEqual(g.porter_pins(r), [])
        roll = g.cart_roll_r11(code, g.porter_consts(code), g.source_texts(r), r.text(g.BOROUGH), held_start=True)
        self.assertTrue(roll["held_start"])
        # 0c2b142's read does not take the split return.
        with self.assertRaises(g.Unparsed):
            g.cart_roll_r11(code, g.porter_consts(code), g.source_texts(r), r.text(g.BOROUGH))

    def test_sy09_drops_the_held_start_gap(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertNotEqual(r.measured, "evidence unparseable")
        self.assertIn("Since d14bf47 a roll held by ParkCart's first gate", r.notes)
        self.assertNotIn("mid-roll holds it with its solid up", r.notes)
        self.assertNotIn(g.TRAP_CODE_R11, r.missing)

    def test_ch12_names_the_held_start(self):
        r = self.verdict(g.ch12)
        self.assertIn("Since d14bf47 a roll held before it moves", r.notes)

    def test_breaks_of_the_held_start(self):
        # Each keeps the shape the r12 read looks for or breaks it; none may pass the exact read.
        for why, (old, new) in {
                "held start keeps the solid": ("!CartWay){DropRollSolid();return;}", "!CartWay){return;}"),
                "held start also parks": ("!CartWay){DropRollSolid();return;}", "!CartWay){DropRollSolid();PorterParked=true;return;}"),
                "held start only on CartWay": ("if(!CartClear(*Stall) || !CartWay){", "if(!CartWay){"),
        }.items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, _HELD_START_OLD, _HELD_START_NEW)
                self.edit(g.PORTER, old, new)
                r = self.repo()
                code = g.blank(r.text(g.PORTER))
                with self.assertRaises(g.Unparsed):
                    g.cart_roll_r11(code, g.porter_consts(code), g.source_texts(r), r.text(g.BOROUGH), held_start=g.porter_read_r12(code))


_FLOOR_OLD = """    FTransform PorterGround(double X,double Y,double Yaw)const
    {
        const V Q=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;
        return PorterPlace(X,Y,Yaw,Height(Q)-Height(PorterCentre));
    }"""
_FLOOR_NEW = """    // Inside a block's kerbs the paving stands 0.14 m above the grade, as the player's floor does (RiggerFloorZ): with
    // the grade alone her feet and the cart's wheels sank a seventh of a metre into the court, a fifth of each wheel
    // (round 14's cart-roll stills, 110 and 111 s).
    double PorterFloor(const V& Q)const{return Height(Q)+(OnWalk(Q)?.14:0.);}
    FTransform PorterGround(double X,double Y,double Yaw)const
    {
        const V Q=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;
        return PorterPlace(X,Y,Yaw,PorterFloor(Q)-Height(PorterCentre));
    }"""
_SHAFT_OLD = "            P.Beam({S*.3,-.75,.74},{S*.3,-1.5,.98},.03,Oak);"
_SHAFT_NEW = ("            // The shafts splay to 0.41 m at the handles (0.44 m with their radius, the wheels' reach), so she stands\n"
              "            // between them: at 0.3 m they passed through her skirt (round 14's cart-roll stills).\n"
              "            P.Beam({S*.3,-.75,.74},{S*.41,-1.5,.98},.03,Oak);")
_BAR_OLD = "        P.Beam({-.3,-1.5,.98},{.3,-1.5,.98},.03,Oak);"
_BAR_NEW = "        P.Beam({-.41,-1.5,.98},{.41,-1.5,.98},.03,Oak);"


class RefuteRound13(R11Fixture):
    """Gate round 13: 3eab9cc draws her and the cart at the paving's height (PorterFloor) and splays the cart's shafts.
    Built on d14bf47's files (RefuteRound12's edit) with those edits, which are all Porter.inl changed between them."""

    def setUp(self):
        super().setUp()
        self.floor()

    def floor(self, height=".14", splay=".41"):
        self.edit(g.PORTER, _HELD_START_OLD, _HELD_START_NEW)
        self.edit(g.PORTER, _FLOOR_OLD, _FLOOR_NEW.replace("?.14:", f"?{height}:"))
        self.edit(g.PORTER, _SHAFT_OLD, _SHAFT_NEW.replace("S*.41", f"S*{splay}"))
        self.edit(g.PORTER, _BAR_OLD, _BAR_NEW.replace(".41", splay))

    def test_reads_the_paving_floor(self):
        r = self.repo()
        code = g.blank(r.text(g.PORTER))
        self.assertTrue(g.porter_read_r13(code))
        self.assertEqual(g.porter_read_name(code), "the paving-floor tip (3eab9cc)")
        self.assertEqual(g.porter_pins(r), [])
        g.ground_r8(code)  # does not raise

    def test_ch12_and_sy09_parse(self):
        for fn in (g.ch12, g.sy09):
            with self.subTest(fn.__name__):
                self.assertNotEqual(self.verdict(fn).measured, "evidence unparseable")
        self.assertIn("Since 3eab9cc she and the cart stand at the paving's height", self.verdict(g.ch12).notes)

    def test_breaks_of_the_floor(self):
        # A floor that is not the player's (another height), or shafts outside CartGap's footprint, must not pass.
        self.fresh()
        self.floor(height=".2")
        with self.assertRaises(g.Unparsed):
            g.ground_r8(g.blank(self.repo().text(g.PORTER)))
        self.fresh()
        self.floor(splay=".45")
        self.assertNotEqual(g.porter_pins(self.repo()), [])
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")


class RefuteRound11(R11Fixture):
    """Gate round 11: cdaf43d, e19a818 and 0c2b142 (the held roll drops its solid, the re-read ways leave the cart's own solid
    out, CartSignRead, CartRollClear 0.32 m), re-read by hand and re-pinned, with what they do not cover stated."""

    def test_model_reads_the_held_roll(self):
        model, hold = self.model_and_hold()
        r = self.repo()
        code = g.blank(r.text(g.PORTER))
        self.assertTrue(g.porter_read_r11(code))
        self.assertEqual(g.porter_read_name(code), "the round-14 held-roll tip (0c2b142)")
        self.assertEqual(g.porter_pins(r), [])
        roll = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in hold["roll"].items()}
        self.assertEqual(roll, {"clear": .32, "near": .02, "turn": .5, "least": 2.0, "pace": .8, "step": .1, "move": .12, "turn_step": 6.75,
                                "solid": True, "pad": .22, "corner": .311, "grid": (128, 156), "edges_on_grid": True, "held_drops": True,
                                "held_start": False, "cut": 156.0, "reach": 5.063, "cut_less": 145.875, "porter_clear": .45})
        self.assertTrue(self.read_r11())
        # The claims the read rests on: the clearance passes the padded corner; the held step drops its solid before it
        # returns; the way check leaves out the roll's own solid and a copy of the box tested.
        self.assertGreater(roll["clear"], .22 * 2 ** .5)
        flat = re.sub(r"\s+", "", code)
        self.assertIn("if(RollBlocked){DropRollSolid();return;}", flat)
        self.assertEqual(flat.count("!IsRollSolid(O)&&!SameSolid(O,Box)&&"), 2)
        # Round 10's exact read does not take 0c2b142's ParkCart, nor round 8's.
        for old in (g.cart_roll_r10, g.cart_roll_r8):
            with self.assertRaises(g.Unparsed):
                old(code, g.porter_consts(code))

    def model_and_hold(self):
        r = self.repo()
        po = r.text(g.PORTER)
        model = g.read_porter_model(r, po)
        return model, g.porter_hold_r6(g.blank(po), model)

    def test_sy09_states_the_held_roll_and_its_gaps(self):
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("each roll pose drawn only 0.32 m clear of the player", r.measured)
        self.assertIn("0 by her, 0 by the ice, 0 by the pulled cart, 0 parked onto, 0 drawn onto at midday, 0 on her first frame", r.measured)
        self.assertIn("Since 0c2b142 a step held by CartRollClear", r.notes)
        self.assertIn("a player who walks to within PorterClear of the parked place mid-roll holds it with its solid up", r.notes)
        self.assertIn("CartSignRead says the signature has been read", r.notes)
        self.assertIn("CartRollClear 0.32 m is at least the solid's corner reach (0.311 m", r.notes)
        self.assertIn("within the grid's reach, 5.06 m, of 156 m", r.notes)
        self.assertNotIn("CartSign 0 doubles as 'not yet read'", r.notes)
        self.assertNotIn("whose corners reach", r.notes)
        self.assertIn(g.TRAP_CODE_R11, r.missing)
        self.assertIn(g.AFTER_LEAVE_R11.format(missing="left where she let it go (never solid) and held mid-roll (passable when "
                                               "CartRollClear holds it)"), r.missing)
        for old in (g.TRAP_CODE_R10.format(nx=128, ny=156), g.TRAP_CODE_R10B, g.AFTER_LEAVE_R10, g.TRAP_CODE_R6, g.AFTER_LEAVE_R8):
            self.assertNotIn(old, r.missing)
        self.assertFalse(any("never puts its solid round a still player" in x for x in r.missing))
        self.assertTrue(any(x.startswith("a scripted block-test log of this source") for x in r.missing))
        self.assertTrue(any(x.startswith("trapping by test") for x in r.missing))

    def test_ch12_parses_the_held_roll(self):
        r = self.verdict(g.ch12)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("code as read on the round-14 held-roll tip (0c2b142) True", r.measured)
        self.assertIn("Since 0c2b142 a held roll step drops the cart's solid", r.notes)

    def test_held_breaks_cover_round10s(self):
        # Most of round 10's breaks still apply to 0c2b142's text; the ones that do not are replaced by HELD_BREAKS.
        reused = [k for k in held_breaks() if k.startswith("r10 ")]
        self.assertGreaterEqual(len(reused), 11, reused)

    def test_held_breaks_fail_the_read_without_the_pins(self):
        for why, (old, new) in held_breaks().items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                r = self.repo()
                code = g.blank(r.text(g.PORTER))
                with self.assertRaises(g.Unparsed):
                    model = g.read_porter_model(r, r.text(g.PORTER))
                    g.porter_hold_r6(code, model)
                    self.read_r11()

    def test_held_breaks_never_pass_sy09(self):
        for why, (old, new) in held_breaks().items():
            with self.subTest(why):
                self.fresh()
                self.edit(g.PORTER, old, new)
                self.assertTrue(g.porter_pins(self.repo()), why)
                r = self.verdict(g.sy09)
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"), why)
                r = self.sy09_unpinned()
                self.assertEqual((r.verdict, r.measured), (g.UNKNOWN, "evidence unparseable"), why)

    def test_corner_item_follows_the_numbers(self):
        self.edit(g.PORTER, "static constexpr double CartRollClear=.32;", "static constexpr double CartRollClear=.31;")
        self.assertIn("Porter.inl constants no model reads", g.porter_pins(self.repo()))
        r = self.sy09_unpinned()
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("whose corners reach 0.311 m", r.notes)
        self.assertNotIn("is at least the solid's corner reach", r.notes)
        self.assertTrue(any("CartRollClear (0.31 m) at least the solid's corner reach (0.311 m" in x for x in r.missing))
        # Below the player padding it is refused outright.
        self.fresh()
        self.edit(g.PORTER, "static constexpr double CartRollClear=.32;", "static constexpr double CartRollClear=.2;")
        self.assertEqual(self.sy09_unpinned().measured, "evidence unparseable")

    def test_allowed_must_match_the_way_check(self):
        # The way check mirrors Allowed(): the same block cut, and a point refused only strictly inside a solid.
        for old, new in (("(B.Site-Q).SizeSquared()>156*156", "(B.Site-Q).SizeSquared()>200*200"),
                         ("return FMath::Abs(Dot(A,X))<Half.X && FMath::Abs(Dot(A,Left(X)))<Half.Y;",
                          "return FMath::Abs(Dot(A,X))<=Half.X && FMath::Abs(Dot(A,Left(X)))<Half.Y;"),
                         ("if(B.LOD<1 || (B.Site-Q)", "if(B.LOD<2 || (B.Site-Q)")):
            with self.subTest(new):
                self.fresh()
                self.edit(g.BOROUGH, old, new)
                with self.assertRaises(g.Unparsed):
                    self.read_r11()
                self.assertEqual(self.sy09_unpinned().measured, "evidence unparseable")

    def test_flag_written_elsewhere_unpins(self):
        # Round 10's names do not see an outside write of CartSignRead; round 11's do, and the read refuses it.
        before10 = g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R10)
        before11 = g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R11)
        self.assertEqual(before10, before11)
        self.edit(g.BENCHSRC, "    double BenchFrameMs=0.;\n", "    double BenchFrameMs=0.;\n    void BenchSolid(){CartSignRead=false;}\n")
        self.assertEqual(g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R10), before10)
        self.assertNotEqual(g.porter_outside_r6(self.repo(), g._PORTER_NAMES_R11), before11)
        self.assertIn("porter state and calls outside Porter.inl, Exchange.inl and PorterBlock.inl", g.porter_pins(self.repo()))
        with self.assertRaises(g.Unparsed):
            self.read_r11()
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")

    def test_a_second_drop_or_reread_is_refused(self):
        for extra in ("void X(){DropRollSolid();}", "void X(){CartLeavesWayAt(RollSolid,false);}", "void X(){bool B=CartSignRead;}",
                      "void X(){if(auto*B=Blocks.Find({-12,4}))B->Solid.Add(StepBox);}"):
            with self.subTest(extra):
                with self.assertRaises(g.Unparsed):
                    self.read_r11([extra])

    def test_round10_pins_still_judge_the_round10_shape(self):
        # A Porter.inl without the CartSignRead flag is judged by round 10's read (and fails it).
        self.edit(g.PORTER, "    bool CartSignRead=false;\n", "")
        code = g.blank(self.repo().text(g.PORTER))
        self.assertFalse(g.porter_read_r11(code))
        self.assertEqual(g.porter_read_name(code), "the round-14 solid-cart tip (b56a353)")
        self.assertIn("Porter.inl (walk-check loops and constants aside)", g.porter_pins(self.repo()))
        self.assertEqual(self.verdict(g.sy09).measured, "evidence unparseable")
        # And round 10's tree is still read as round 10 read it.
        self.assertEqual(g.porter_pins(g.Repo(BASE_R10)), [])
        r10 = g.sy09(g.Repo(BASE_R10))
        self.assertIn(g.TRAP_CODE_R10.format(nx=128, ny=156), r10.missing)
        self.assertIn(g.AFTER_LEAVE_R10, r10.missing)

    def block(self, log=None):
        txt = log if log is not None else (BASE_R11 / g.RUNS / "Round14Block" / "PorterBlock.log").read_text(encoding="utf-8")
        d = g.porter_block_log(txt)
        known = g.block_known(self.repo())
        k = g.porter_consts(g.blank(self.repo().text(g.PORTER)))
        cb = (k["CartX"] - k["CartSide"] - .22, k["CartX"] + k["CartSide"] + .22, k["CartY"] + k["CartHandles"] - .22, k["CartY"] + k["CartTail"] + .22)
        return [("B.log", d, g.block_judgement(d, d["sha"], known, cb, "round 11"))]

    def test_round14_block_log_read(self):
        # Round 14's block test on 0c2b142: whole, safe, every point left; parked points on W, S and N of CartBox, none on E
        # (at (-2.35, 0.1) the cart did not park); the cart left unparked after she had gone at points 1, 3, 4 and 8.
        blocks = self.block()
        s_, l_, t_, j = blocks[0][2]
        self.assertEqual((s_, l_, t_), (True, True, False))
        self.assertEqual(j["sides"], ["N", "S", "W"])
        held, unrolled = g.after_leave_seen(blocks)
        self.assertEqual([x[1] for x in held], [3])
        self.assertEqual([x[1] for x in unrolled], [1, 4, 8])
        self.assertIn("a cart held mid-roll at B.log point 3 (-3.3, 1.85; the cart came 0.32 m", g.after_leave_note(held, unrolled))
        self.assertEqual(g.after_leave_note([], []), "")

    def test_after_leave_needs_a_free_player_after_she_left(self):
        txt = (BASE_R11 / g.RUNS / "Round14Block" / "PorterBlock.log").read_text(encoding="utf-8")
        # A 'parked after rolling' after point 3's roll: not held.
        cut = txt.index("PORTERBLOCK point i=3 ")
        line = txt.rindex("\n", 0, cut) + 1
        parked = txt[:line] + "[2026.12.23-08.14.39:000][  1]LogTemp: Display: MOTH porter cart parked after rolling\n" + txt[line:]
        self.assertEqual(g.after_leave_seen(self.block(parked))[0], [])
        # A trap line without a way out: not counted (and the log no longer shows every point safe and free).
        bad = txt.replace("trap i=3 parked=0 before=15 after=15 arrived=4 trapped=0", "trap i=3 parked=0 before=15 after=0 arrived=0 trapped=0")
        self.assertEqual(g.after_leave_seen(self.block(bad))[0], [])
        # A point she left while still pulling the cart (stage 0: PorterLeave destroys it) leaves no cart behind.
        early = txt.replace("stage=5 waits=11 held=9.5 rounds=0 rests=0 leave=end left=1 parked=0",
                            "stage=0 waits=11 held=9.5 rounds=0 rests=0 leave=end left=1 parked=0")
        self.assertEqual([x[1] for x in g.after_leave_seen(self.block(early))[1]], [4, 8])
        # A log where a point did not end left is no evidence at all.
        stuck = txt.replace("leave=end left=1 parked=0 end=left body=3.219", "leave=none left=0 parked=0 end=stuck body=3.219")
        self.assertEqual(g.after_leave_seen(self.block(stuck)), ([], []))


class R11Bound(R5Bound):
    """Run folders bound by a committed run.json, in a git work tree made from the R11_COMMIT files."""

    def setUp(self):
        R11Fixture.setUp(self)
        shutil.copytree(BASE_R11 / "Config", self.tmp / "Config")
        for rel in GATE_FILES_R5 + tuple(FILES):
            if (BASE_R11 / rel).is_file() and not (self.tmp / rel).is_file():
                (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE_R11 / rel, self.tmp / rel)
        self.commit = self.git_commit("source")

    def block_log(self):
        log = (BASE_R11 / g.RUNS / "Round14Block" / "PorterBlock.log").read_text(encoding="utf-8")
        return log.replace("sha=e54e1a33665103584a0032b1b9a197d25adbb78a", "sha=" + self.commit)


class BindingRound11(R11Bound):
    def test_round14_block_test_bound_closes_after_leave(self):
        self.make_run("Block", {"PorterBlock.log": self.block_log()})
        r = self.verdict(g.sy09)
        self.assertEqual(r.verdict, g.UNKNOWN)
        self.assertIn("bound block-test logs 1 (whole and safe 1, every point left 1 (by giving up her round at some point 0), trap shown 0)", r.measured)
        self.assertIn("a cart held mid-roll at Docs/Spindle/Logs/Block/PorterBlock.log point 3 (-3.3, 1.85;", r.notes)
        self.assertIn("passable if CartRollClear held it", r.notes)
        self.assertFalse(any("after she has gone" in x for x in r.missing))
        self.assertFalse(any("a scripted block-test log of this source" in x for x in r.missing))
        self.assertIn(g.TRAP_CODE_R11, r.missing)
        trap = [x for x in r.missing if x.startswith("trapping by test")]
        self.assertEqual(len(trap), 1)
        self.assertTrue(trap[0].endswith("(bound block tests where every point left show W, S, N; none on E)"), trap[0])
        self.assertEqual(len(r.missing), 2)

    def test_after_leave_stays_without_a_held_roll(self):
        log = self.block_log()
        cut = log.index("PORTERBLOCK point i=3 ")
        line = log.rindex("\n", 0, cut) + 1
        log = log[:line] + "[2026.12.23-08.14.39:000][  1]LogTemp: Display: MOTH porter cart parked after rolling\n" + log[line:]
        self.make_run("Block", {"PorterBlock.log": log})
        r = self.verdict(g.sy09)
        self.assertIn(g.AFTER_LEAVE_R11.format(missing="held mid-roll (passable when CartRollClear holds it)"), r.missing)


class CommittedRound14Folders(unittest.TestCase):
    """The committed round-14 run folders, in a sparse clone of R11_COMMIT that shares this repository's objects: the block
    test and the market day bind; the e19a818 block test and the stopped days are history and do not; every one is
    contended, so none is timing evidence."""

    @classmethod
    def setUpClass(cls):
        import subprocess
        cls.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_clone_"))
        run = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, check=True)  # noqa: E731
        run("clone", "-q", "--shared", "--no-checkout", str(REPO), str(cls.tmp))
        run("-C", str(cls.tmp), "sparse-checkout", "set", "--no-cone", "/Source/", "/Config/", "/Torrid.uproject", "/Assets.json",
            "/Docs/Spindle/Logs/Round14/", "/Docs/Spindle/Logs/Round14Block/", "/Docs/Spindle/Logs/Round14Day/")
        run("-C", str(cls.tmp), "-c", "advice.detachedHead=false", "checkout", "-q", R11_COMMIT)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_bound_and_history(self):
        r = g.Repo(self.tmp)
        rf = g.run_folders(r)
        got, why = rf.outputs(g.game_inputs(r), game=True)
        bound = sorted({d for d, *_ in got})
        self.assertEqual(bound, [g.RUNS + "Round14Block", g.RUNS + "Round14Day"])
        for hist in ("Round14/BlockE19", "Round14/Stopped/Round14Day-e19a818", "Round14/Stopped/Round14Day", "Round14/Block3584"):
            self.assertTrue(any(w.startswith(g.RUNS + hist + ": Source/Torrid/Porter.inl differs") for w in why), hist)
        for d in bound:
            self.assertTrue(g.contended_run(d, rf.manifests[d]), d)
        _, why_t = rf.outputs(g.game_inputs(r), game=True, timing=True)
        for d in bound:
            self.assertIn(d + ": contended, never evidence for timing", why_t)


class Round11Verdicts(unittest.TestCase):
    """The gate on the R11_COMMIT files (not a git tree, so no run folder is bound): round 9's verdicts."""

    RECORDED = dict(Round9Verdicts.RECORDED)

    def test_verdicts_match_record(self):
        res = g.run_checks(BASE_R11)
        self.assertEqual({x.id: x.verdict for x in res}, self.RECORDED)
        self.assertEqual([x.id for x in res if x.measured == "evidence unparseable"], [])
