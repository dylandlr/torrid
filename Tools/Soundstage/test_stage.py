"""Lightweight offline contract tests. No asset writes, provider calls or game launch."""
import unittest

import numpy as np
import bank
import stage


class Soundstage(unittest.TestCase):
    def setUp(self):
        self.t = np.arange(44100)/44100
        self.tone = .25*np.sin(self.t*2*np.pi*1000)
        self.params = bank.profiles()

    def test_wave(self):
        b = bank.encode(self.tone)
        self.assertEqual(len(b), 44+4*len(self.tone))
        np.testing.assert_allclose(bank.decode(b)[:,0], self.tone, atol=1/32768)
        for bad in (b[:-4], b[:36]+b"JUNK"+b[40:], b[:22]+b"\1\0"+b[24:]):
            self.assertRaises(ValueError,bank.decode,bad)
        self.assertRaises(ValueError,bank.encode,self.tone*5)

    def test_reject_phase_cancellation(self):
        self.assertRaises(ValueError,bank.validate_mono,np.column_stack([self.tone,-self.tone]))

    def test_no_voice_or_music_as_effects(self):
        for key in ["VO_sef","TrialBoss","Eclipse","../escape"]:
            self.assertRaises(ValueError,bank.effect,key,{key:{}},{},set())

    def test_fish_timing(self):
        x, meta = bank.voice(bank.load(bank.HERE/"Quay.json")["speech"]["Sef"])
        self.assertEqual(meta["provider"],"Fish Audio")
        self.assertEqual(len(x),146305)
        self.assertAlmostEqual(bank.integrated(x),-20,places=1)

    def render(self, path, tone=None):
        return stage.spatial(self.tone if tone is None else tone, self.params["spaces"]["Machine"],
                             self.params["curve"],path)[0]

    def test_crossing(self):
        y = self.render([[0,1,-3,0],[1,1,3,0]])
        a,b = np.mean(y[:8000]**2,axis=0)
        c,d = np.mean(y[-8000:]**2,axis=0)
        self.assertGreater(a,2*b)
        self.assertGreater(d,2*c)
        self.assertRaises(ValueError,self.render,[[0,1,1,1],[0,2,3,1]])

    def test_distance_and_occlusion(self):
        near = self.render([[0,2,0,0]])
        far = self.render([[0,0,0,12]])
        self.assertLess(np.linalg.norm(far),.4*np.linalg.norm(near))
        self.assertFalse(self.render([[0,17,0,0]]).any())
        bright = np.sin(2*np.pi*9500*self.t)
        open_ = self.render([[0,2,0,0]],bright)
        shut = self.render([[0,2,0,0,1]],bright)
        self.assertLess(np.linalg.norm(shut),.3*np.linalg.norm(open_))

    def test_acoustics(self):
        rooms = self.params["rooms"]
        self.assertGreater(len(stage.response(rooms["Undercroft"])),len(stage.response(rooms["Deck"])))

    def test_mix(self):
        scene = dict(frames=4*44100,room="Quay",events=[[1,"Line","Voice",0,[[0,1,0,0]]]],
                     speech={"Line":{}},music={"Bed":{}},intensity=[[0,0]])
        sounds = dict(Line=bank.stereo(self.tone),Bed=bank.stereo(np.tile(self.tone,4)))
        _, buses = stage.mix(scene,sounds,self.params)
        x = buses["Music"].reshape(4,44100,2)
        gain = np.interp(np.arange(4*44100)/44100,[0,.81,1,2,2.64,4],[1,1,.33,.33,1,1])
        np.testing.assert_allclose(x.reshape(-1,2),sounds["Bed"]*gain[:,None],atol=1e-7)
        self.assertFalse(buses["Dialogue"][:44100].any())


if __name__ == "__main__":
    unittest.main()
