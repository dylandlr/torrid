"""Checks for Tools/collab.py. Run: python -B Tools/test_collab.py"""
import json
import pathlib
import subprocess
import sys
import tempfile
import time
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

    def repo(self):
        repo = self.root / "repo"
        repo.mkdir()
        self.git("init", "-q")
        for key, value in (("user.name", "t"), ("user.email", "t@t"), ("core.autocrlf", "false")):
            self.git("config", key, value)
        (repo / "Source").mkdir()
        (repo / "Source" / "a.txt").write_text("one\n")
        (repo / "gone.txt").write_text("x\n")
        (repo / ".gitignore").write_text("secret.*\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        (repo / "Source" / "a.txt").write_text("two\n")
        (repo / "Source" / "new.txt").write_text("new\n")
        (repo / "Source" / "secret.key").write_text("no\n")
        (repo / "other.txt").write_text("not mine\n")
        return repo

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root / "repo"), *args], capture_output=True,
                              encoding="utf-8", check=True).stdout

    def test_handoff_carries_uncommitted_work_and_leaves_checkout_alone(self):
        repo = self.repo()
        before = self.git("status", "--porcelain")
        head = self.git("rev-parse", "HEAD")
        out, code = self.run_("handoff", "--as", "codex", "oak", "Next: package", "--to", "claude",
                              "--repo", str(repo), "--paths", "Source/new.txt", "--also", "Source")
        self.assertEqual(code, 0, out)
        self.assertEqual(before, self.git("status", "--porcelain"))
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        out, code = self.run_("take", "--as", "claude/oak", "oak")
        self.assertIn("Next: package", out)
        branch = next(l.split()[1] for l in out.splitlines() if l.startswith("CHANGES"))
        self.assertEqual(self.git("show", branch + ":Source/a.txt"), "two\n")
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", branch).split(),
                         [".gitignore", "Source/a.txt", "Source/new.txt", "gone.txt"])
        self.assertIn("REFUSED", self.run_("take", "--as", "gemini", "oak")[0])
        self.assertIn("I have taken over oak", self.run_("sync", "--as", "codex")[0])

    def test_checkpoint_survives_a_sudden_stop(self):
        repo = self.repo()
        self.run_("claim", "--as", "codex", "oak", "x", "--paths", "Source")
        out, code = self.run_("drop", "--as", "codex", "oak", "checkpoint", "--repo", str(repo), "--hours", "0.0001")
        self.assertEqual(code, 0, out)
        self.assertIn("still holds", self.run_("take", "--as", "claude/oak", "oak")[0])

    def test_lapsed_item_can_be_taken_with_its_checkpoint(self):
        repo = self.repo()
        self.run_("claim", "--as", "codex", "oak", "x", "--paths", "Source", "--hours", "0.001")
        self.run_("drop", "--as", "codex", "oak", "checkpoint", "--repo", str(repo))
        time.sleep(4)
        self.assertIn("CHANGES drop/oak/", self.run_("take", "--as", "claude/oak", "oak")[0])

    def test_nobody_can_hand_off_or_take_held_work(self):
        self.run_("claim", "--as", "codex", "oak", "x")
        self.assertIn("REFUSED", self.run_("handoff", "--as", "claude/a", "oak", "x")[0])
        self.assertIn("REFUSED", self.run_("take", "--as", "claude/a", "oak")[0])

    def test_board_shortens_long_notes_but_sync_does_not(self):
        self.run_("claim", "--as", "codex/a", "oak", "word " * 100 + "END")
        self.assertNotIn("END", self.run_("board")[0])
        self.assertIn("END", self.run_("sync", "--as", "codex/b")[0])

    def test_export_is_json(self):
        self.run_("claim", "--as", "codex", "a", "x")
        self.assertEqual(json.loads(self.run_("export")[0])["items"][0]["owner"], "codex")


if __name__ == "__main__":
    unittest.main()
