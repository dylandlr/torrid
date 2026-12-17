"""Tests for Tools/aaa_gate.py: a known-good fixture and a deliberate failure per check family.

Run from the repository root:  python -B -m unittest Tools/test_aaa_gate.py -v

Each fixture is a temporary copy of the files the gate reads, taken from this
checkout. A test then edits one fact in the copy (or leaves it as committed) and
asserts the verdict that edit must produce. The repository itself is never changed.
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import aaa_gate as g  # noqa: E402

FILES = [g.TAILOR, g.MASKS, g.DOC, g.CHEATSHEET, g.CITY]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aaa_gate_"))
        shutil.copytree(REPO / g.SRC, self.tmp / g.SRC)
        (self.tmp / g.D).mkdir(parents=True)
        for p in (REPO / g.D).glob("*.json"):
            shutil.copy(p, self.tmp / g.D / p.name)
        for rel in FILES:
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, self.tmp / rel)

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
        (self.tmp / "Docs/Spindle").mkdir(parents=True, exist_ok=True)
        (self.tmp / "Docs/Spindle/Day.log").write_text(
            "LogTemp: Display: MOTH market Midday\nLogTemp: Display: MOTH market Evening\nLogTemp: Display: MOTH market Morning\n", encoding="utf-8")
        self.assertEqual(self.verdict(g.ch11).verdict, g.TESTED_ONLY)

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
        self.edit(g.RUN, 'Notice=FString::Printf(TEXT("Ice tally     Paid',
                  'Notice=FString::Printf(TEXT("Orso Moth\'s ice tally     Paid')
        self.edit(g.PORTER, "    void ParkCart()", "    void NamePorter(){Notice=PorterName;}\n    void ParkCart()")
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
        self.edit(g.PORTER, "CartX=-3.3,", "CartX=-1.0,")
        r = self.verdict(g.ch12)
        self.assertIn("stages reached [0, 1, 2, 3, 4, 5, 6]", r.measured)
        self.assertEqual(r.verdict, g.UNKNOWN)  # code clauses hold; the run log is still required
        self.assertTrue(r.missing)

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
        self.assertEqual(self.verdict(g.fp10).verdict, g.PROVED)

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
        got = {x.id: x.verdict for x in g.run_checks(REPO)}
        self.assertEqual(got, self.RECORDED)

    def test_every_check_names_a_source(self):
        for x in g.run_checks(REPO):
            self.assertTrue(x.sources, x.id)

    def test_main_exit_code(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = g.main(["--root", str(REPO)])
        self.assertEqual(code, 1)
        self.assertIn("AAA: NOT DECLARED", out.getvalue())


if __name__ == "__main__":
    unittest.main()
