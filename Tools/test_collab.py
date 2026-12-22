"""Checks for Tools/collab.py. Run: python -B Tools/test_collab.py"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

TOOL = pathlib.Path(__file__).with_name("collab.py")


class Collab(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = pathlib.Path(self.dir.name)

    def start(self, *args):
        return subprocess.Popen([sys.executable, "-B", str(TOOL), "--root", str(self.root), *args],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")

    def run_(self, *args):
        p = self.start(*args)
        return p.communicate()[0], p.returncode

    def test_one_winner_when_claims_race(self):
        for n in range(5):
            runs = [self.start("claim", "--as", who, f"race-{n}", "x")
                    for who in ("codex", "claude/a", "claude/b", "gemini")]
            out = [p.communicate()[0] for p in runs]
            self.assertEqual(sum(o.startswith("CLAIMED") for o in out), 1, out)

    def test_one_winner_when_paths_race(self):
        runs = [self.start("claim", "--as", who, item, "x", "--paths", path) for who, item, path in
                (("codex", "one", "Source/Torrid"), ("claude/a", "two", "source\\torrid\\Tide.h"))]
        out = [p.communicate()[0] for p in runs]
        self.assertEqual(sum(o.startswith("CLAIMED") for o in out), 1, out)

    def test_overlap_and_similar_names(self):
        self.run_("claim", "--as", "codex", "rig", "x", "--paths", "Source/Torrid/Player")
        out, code = self.run_("claim", "--as", "claude/a", "b", "x", "--paths", "Source/Torrid/Player/A.inl")
        self.assertIn("REFUSED", out)
        self.assertNotEqual(code, 0)
        self.assertIn("CLAIMED", self.run_("claim", "--as", "claude/a", "c", "x", "--paths",
                                           "Source/Torrid/PlayerTwo")[0])

    def test_only_owner_can_finish_then_item_is_free(self):
        self.run_("claim", "--as", "codex", "unreal", "x")
        self.assertIn("REFUSED", self.run_("done", "--as", "claude/a", "unreal", "x")[0])
        self.assertIn("DONE", self.run_("done", "--as", "codex", "unreal", "x")[0])
        self.assertIn("CLAIMED", self.run_("claim", "--as", "claude/a", "unreal", "x")[0])

    def test_lapsed_claim_can_be_taken(self):
        self.run_("claim", "--as", "codex", "a", "x", "--hours", "0.0001")
        self.assertIn("LAPSED", self.run_("board")[0])
        self.assertIn("CLAIMED", self.run_("claim", "--as", "gemini", "a", "x")[0])

    def test_messages_arrive_once_and_only_to_the_addressee(self):
        self.run_("post", "--as", "claude/a", "--to", "codex", "Café – hello")
        self.assertIn("NEW FOR gemini: 0", self.run_("sync", "--as", "gemini")[0])
        self.assertIn("Café – hello", self.run_("sync", "--as", "codex")[0])
        self.assertIn("NEW FOR codex: 0", self.run_("sync", "--as", "codex")[0])

    def test_limit_never_skips_a_message(self):
        for n in range(5):
            self.run_("post", "--as", "codex", "--to", "claude", f"m{n}")
        text = "".join(self.run_("sync", "--as", "claude/a", "--limit", "2")[0] for _ in range(3))
        for n in range(5):
            self.assertEqual(text.count(f"m{n}"), 1)

    def test_damaged_event_does_not_break_the_board(self):
        self.run_("claim", "--as", "codex", "a", "x")
        (self.root / "events" / "20990101T000000.000000Z-x.json").write_text("{", encoding="utf-8")
        self.assertIn("held", self.run_("board")[0])

    def test_export_is_json(self):
        self.run_("claim", "--as", "codex", "a", "x")
        self.assertEqual(json.loads(self.run_("export")[0])["items"][0]["owner"], "codex")


if __name__ == "__main__":
    unittest.main()
