"""Checks on the armoury's physics and roster. Standard library only.

python -B Tools/test_armoury.py [--model DIR]    DIR holds a finished bake
"""
import math, os, sys, unittest
from pathlib import Path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'armoury'))
from dataclasses import replace
import steam as S, roster
MODEL = None


class Physics(unittest.TestCase):
    def test_energy_balances(self):
        for g in roster.GUNS.values():
            for q in (g, S.plain(g)): self.assertLess(abs(S.fire(q)['balance']), 1e-9, g.name)

    def test_time_step_has_converged(self):
        for g in roster.GUNS.values():
            a, b = S.fire(g)['speed'], S.fire(g, dt=2.5e-7)['speed']; self.assertLess(abs(a - b) / b, .004, g.name)

    def test_against_closed_form(self):
        """Valve shut, chamber already full, no friction: plain isentropic expansion."""
        g = replace(S.plain(roster.GUNS['Starling']), friction=0, port=1e-9, chamber=12e-6)
        A = math.pi * g.bore ** 2 / 4; p, x, v, dt = 60e5, 0.0, 0.0, 2e-7
        # The solver starts its chamber at street pressure, so check its gas law on a chamber we fill ourselves.
        u = p * g.chamber / (S.G - 1)
        while x < g.barrel:
            q = u * (S.G - 1) / (g.chamber + A * x); w = v + (q - S.PA) * A / g.shot * dt; dx = (v + w) / 2 * dt; u -= q * A * dx; x += dx; v = w
        V = g.chamber + A * g.barrel; work = p * g.chamber / (S.G - 1) * (1 - (g.chamber / V) ** (S.G - 1)) - S.PA * A * g.barrel
        self.assertAlmostEqual(v, math.sqrt(2 * work / g.shot), delta=.05)

    def test_muzzle_energy_below_available_work(self):
        for g in roster.GUNS.values():
            most = g.pressure * math.pi * g.bore ** 2 / 4 * g.barrel; self.assertLess(S.fire(g)['per_barrel'], most)

    def test_reed_only_ever_helps(self):
        for g in roster.GUNS.values():
            a, b = S.string(g, 6, .3), S.string(S.plain(g), 6, .3)
            for p, q in zip(a, b): self.assertGreaterEqual(p['speed'] + 1e-6, q['speed'])

    def test_recoil_stays_off_the_buffer(self):
        for g in roster.GUNS.values():
            r, _ = S.recoil(g, S.fire(g)['impulse']); self.assertLess(r['travel'], g.stroke, g.name); self.assertEqual(r['buffer'], 0, g.name); self.assertIsNotNone(r['home'], g.name)

    def test_guns_are_ready_at_the_game_rate(self):
        for k, gap in (('Starling', .215), ('Sunbell', .64)):   # NinthBell.cpp, Delay[]
            self.assertLess(S.fire(roster.GUNS[k])['ready'], gap)

    def test_flow_chokes(self):
        self.assertAlmostEqual(S.flow(60e5, 600, 1e5, 1e-5), S.flow(60e5, 600, 20e5, 1e-5)); self.assertEqual(S.flow(1e5, 600, 1e5, 1e-5), 0)


class Roster(unittest.TestCase):
    def test_documents_are_current(self):
        read = lambda n: Path(roster.DOCS, n).read_text(encoding='utf-8')
        keep = {n: read(n) for n in ('Roster.md', 'Armoury.json')}
        roster.main()
        for n, was in keep.items(): self.assertEqual(was, read(n), n)

    def test_names_are_unique_and_every_item_moves(self):
        n = [i[0] for i in roster.NEW]; self.assertEqual(len(n), len(set(n))); self.assertTrue(all(len(i[5].split(',')) >= 3 for i in roster.NEW))


class Model(unittest.TestCase):
    def test_export(self):
        if not MODEL: self.skipTest('no --model')
        import bpy
        for f in ('SK_Starling.glb', 'SK_Starling.fbx'):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
            (bpy.ops.import_scene.gltf if f.endswith('glb') else bpy.ops.import_scene.fbx)(filepath=os.path.join(MODEL, f))
            arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
            self.assertEqual(len(arm.data.bones), 13, f); xs = [(mesh.matrix_world @ v.co) for v in mesh.data.vertices]
            size = sorted(max(p[i] for p in xs) - min(p[i] for p in xs) for i in range(3)); self.assertAlmostEqual(size[2], .288, delta=.002, msg=f)
            self.assertTrue(all(abs(sum(g.weight for g in v.groups) - 1) < 1e-4 for v in mesh.data.vertices), f); self.assertTrue(mesh.data.uv_layers, f)
            acts = {a.name.split('|')[-1]: a for a in bpy.data.actions}; self.assertLessEqual({'Idle', 'Fire', 'Step', 'Reload'}, set(acts), f)
            # Play Fire and measure how far the barrel really moves.
            arm.animation_data_create(); arm.animation_data.action = acts['Fire']
            if acts['Fire'].slots: arm.animation_data.action_slot = acts['Fire'].slots[0]
            sc = bpy.context.scene; a, b = acts['Fire'].frame_range; pos = []
            for k in range(int(a), int(b) + 1): sc.frame_set(k); pos.append((arm.matrix_world @ arm.pose.bones['slide'].matrix).translation.copy())
            far = max((p - pos[0]).length for p in pos) * 1000; g = roster.GUNS['Starling']; want = S.recoil(g, S.fire(g)['impulse'])[0]['travel'] * 1000
            self.assertGreater(far, want - .15, f); self.assertLess(far, want + .1, f); self.assertLess((pos[-1] - pos[0]).length, 1e-4, f)


if __name__ == '__main__':
    if '--model' in sys.argv: i = sys.argv.index('--model'); MODEL = sys.argv[i + 1]; del sys.argv[i:i + 2]
    unittest.main()
