"""python -m unittest discover -s Tools/visual_judge/tests -t Tools   (no model, no network)"""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from visual_judge import judge as J
from visual_judge import metrics as M
from visual_judge import backends as B
from visual_judge import calibrate as K


def scene(seed=0, w=640, h=360):
    rng = np.random.default_rng(seed)
    l = 0.25 + 0.5 * rng.random((h // 8, w // 8)).astype(np.float32)
    base = np.stack([l, l * 0.82, l * 0.6], axis=-1)  # ochre: no accidental magenta
    im = Image.fromarray((base * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


class Fake(B.Backend):
    def __init__(self, fn, name="fake"):
        self.fn, self.name = fn, name
        self.n = 0

    def ask(self, images, prompt, temperature=0.0, seed=0, max_tokens=400):
        self.n += 1
        return json.dumps(self.fn(prompt, images))


class Metrics(unittest.TestCase):
    def test_identity_and_blur(self):
        a = scene()
        self.assertAlmostEqual(M.ssim(a, a), 1.0, places=4)
        blurred = np.asarray(M.to_pil(a).filter(ImageFilter.GaussianBlur(8)), dtype=np.float32) / 255
        self.assertLess(M.sharpness(blurred), M.sharpness(a) * 0.5)
        self.assertLess(M.pair_report(a, blurred)["sharpness_ratio"], 0.5)

    def test_magenta_and_shift(self):
        a = scene()
        b = a.copy()
        b[50:150, 50:250] = (1, 0, 1)
        self.assertGreater(M.magenta_fraction(b), 0.05)
        self.assertEqual(M.magenta_fraction(a), 0.0)
        s = np.roll(a, (12, 20), axis=(0, 1))
        dx, dy, _ = M.shift_estimate(a, s)
        self.assertGreater(abs(dx) + abs(dy), 6)

    def test_checker(self):
        a = scene()
        yy, xx = np.mgrid[0:128, 0:256]
        c = (((yy // 16) + (xx // 16)) % 2)[..., None]
        a[100:228, 100:356] = np.where(c, 0.8, 0.45)
        self.assertGreater(M.checker_fraction(a), 0.04)
        self.assertEqual(M.checker_fraction(scene(1)), 0.0)


class Aggregation(unittest.TestCase):
    T = json.loads(json.dumps(J.DEFAULTS))  # tests pin the shipped defaults, not the tuned file

    def vote(self, d, view="full", be="m"):
        return {"defect": d, "confidence": 0.9, "evidence": "e", "box": None, "backend": be, "view": view}

    def test_decisions(self):
        t = self.T
        self.assertEqual(J.aggregate_votes([self.vote(False)] * 5, t)["decision"], "PASS")
        self.assertEqual(J.aggregate_votes([self.vote(True)] * 5, t)["decision"], "FAIL")
        mixed = [self.vote(True)] * 2 + [self.vote(False)] * 3
        self.assertEqual(J.aggregate_votes(mixed, t)["decision"], "UNSURE")
        strict = json.loads(json.dumps(t))
        strict["vlm"]["min_votes"] = 2
        self.assertEqual(J.aggregate_votes([self.vote(True)], strict)["decision"], "UNSURE")  # too few votes
        self.assertEqual(J.aggregate_votes([self.vote(None)] * 5, t)["decision"], "UNSURE")

    def test_one_model_of_two_is_not_a_fail(self):
        v = [self.vote(True, be="a")] * 3 + [self.vote(False, be="b")] * 1
        self.assertEqual(J.aggregate_votes(v, self.T)["decision"], "UNSURE")

    def test_gate_vetoes(self):
        gates = [{"gate": "magenta", "tripped": True, "hard": True}]
        self.assertEqual(J.combine(gates, {"q": {"decision": "PASS"}})[0], "FAIL")
        self.assertEqual(J.combine([], {"q": {"decision": "PASS"}})[0], "PASS")
        warn = [{"gate": "exposure_clip", "tripped": True, "hard": False}]
        self.assertEqual(J.combine(warn, {"q": {"decision": "PASS"}})[0], "UNSURE")


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        Image.fromarray((scene() * 255).astype(np.uint8)).save(self.d / "a.png")
        b = scene()
        b[60:200, 60:300] = (1, 0, 1)
        Image.fromarray((b * 255).astype(np.uint8)).save(self.d / "bad.png")

    def test_hard_gate_skips_model(self):
        fake = Fake(lambda p, i: {"defect": False, "confidence": 1})
        c = J.Caller([fake], self.d / "c")
        r = J.judge_single(self.d / "bad.png", "render_defects", c, 2)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(fake.n, 0)

    def test_clean_pass_and_cache(self):
        fake = Fake(lambda p, i: {"defect": False, "confidence": 0.95, "evidence": "none", "box": None})
        c = J.Caller([fake], self.d / "c")
        r = J.judge_single(self.d / "a.png", "render_defects", c, 3, plan="full")
        self.assertEqual(r["verdict"], "PASS")
        n = fake.n
        r2 = J.judge_single(self.d / "a.png", "render_defects", J.Caller([fake], self.d / "c"), 3, plan="full")
        self.assertEqual(fake.n, n)  # second run answered entirely from cache
        self.assertEqual(r2["verdict"], "PASS")
        self.assertFalse(r["claims_aaa"])

    def test_position_biased_pair_is_unsure(self):
        # always says "yes" regardless of order -> consistent yes; says whatever the first image is -> flips
        flip = Fake(lambda p, i: {"answer": "capture A" in p.split("image 1 is")[1][:12], "confidence": 0.9, "evidence": "x"})
        c = J.Caller([flip], self.d / "c2")
        r = J.judge_pair(self.d / "a.png", self.d / "a.png", "overall_improvement", c, 1)
        self.assertEqual(r["verdict"], "UNSURE")
        self.assertIn("position bias", r["why"])


class Calibration(unittest.TestCase):
    def test_confusion_and_utility(self):
        pairs = [("FAIL", "FAIL"), ("FAIL", "PASS"), ("PASS", "PASS"), ("PASS", "UNSURE")]
        c = K.confusion(pairs)
        self.assertEqual((c["tp"], c["fn"], c["tn"], c["unsure_pass"]), (1, 1, 1, 1))
        self.assertAlmostEqual(K.utility(pairs), (2 - 3.0 * 1) / 4)

    def test_labels_regenerate_deterministically(self):
        from visual_judge import build_labelled_set as L
        rec = {"defect": "magenta_patch", "size": "small", "seed": 5}
        im = Image.fromarray(np.zeros((360, 640, 3), np.uint8))
        a, b = np.asarray(L.apply(rec, im)), np.asarray(L.apply(rec, im))
        self.assertTrue((a == b).all())
        self.assertGreater(M.magenta_fraction(a.astype(np.float32) / 255), 0.005)


if __name__ == "__main__":
    unittest.main()
