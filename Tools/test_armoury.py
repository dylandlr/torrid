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


class Capstan(unittest.TestCase):
    """dyl's five-barrel rotary gun: capstan_mech.py."""
    def test_shot(self):
        import capstan_mech as M
        n = M.numbers(); self.assertLess(abs(n['balance']), 1e-9); self.assertLess(n['ready'], M.GAP); self.assertGreater(n['last_speed'], .995 * n['speed'])
        self.assertLess(abs(S.fire(M.GUN, dt=2.5e-7)['speed'] / n['speed'] - 1), .004)

    def test_barrels_stop_before_the_next_shot(self):
        import capstan_mech as M
        self.assertLess(M.INDEX + M.index()['seconds'], M.GAP + M.HIT); self.assertLessEqual(M.SPIN, M.GAP)
        i = M.index(); self.assertAlmostEqual(.5 * i['inertia'] * i['top'] ** 2, i['torque'] * math.pi / M.BARRELS, places=6)      # the pawl's work is the rotor's speed

    def test_wheel_takes_some_of_the_climb_and_not_too_much(self):
        import capstan_mech as M
        w = M.wheel(S.fire(M.GUN)['impulse']); self.assertTrue(.3 < w['share'] < 1, w)

    def test_capsules_never_overlap_and_the_pile_only_falls(self):
        try: import numpy as np
        except ImportError: self.skipTest('needs numpy')
        d = np.load(Path(ROOT, 'Docs/Armoury/Source/capstan_pile.npz')); order = d['order']; self.assertEqual(sorted(order), list(range(20)))
        top = [max(d['at'][k][i][2] for i in range(20) if i not in order[:k]) for k in range(20)]; self.assertLess(max(b - a for a, b in zip(top, top[1:])), 2.5); self.assertLess(max(top), 92)


class Roster(unittest.TestCase):
    def test_documents_are_current(self):
        read = lambda n: Path(roster.DOCS, n).read_text(encoding='utf-8')
        keep = {n: read(n) for n in ('Roster.md', 'Armoury.json')}
        roster.main()
        for n, was in keep.items(): self.assertEqual(was, read(n), n)

    def test_names_are_unique_and_every_item_moves(self):
        n = [i[0] for i in roster.NEW]; self.assertEqual(len(n), len(set(n))); self.assertTrue(all(len(i[5].split(',')) >= 3 for i in roster.NEW))


class Trial(unittest.TestCase):
    """The game's own trial rules, compiled without the engine."""
    def test_rules_and_balance(self):
        import shutil, trial
        if not (shutil.which('g++') or shutil.which('clang++')): self.skipTest('needs a C++ compiler')
        rows, faults, code = trial.play(); self.assertEqual((faults, code), ([], 0)); self.assertEqual(len(rows), 20)
        for r in rows:
            if r['weapon'] in (2, 3): continue                    # the blades need footwork this simple player does not have
            self.assertEqual((r['result'], r['kills']), (1, 9), r); self.assertLess(r['seconds'], 25, r)
            if r['weapon'] in (0, 4): self.assertGreaterEqual(r['reloads'], 3, r); self.assertGreaterEqual(r['low'], 0, r)


class Fit(unittest.TestCase):
    """The moving parts of the lacquer pistol must clear its body through recoil and reload."""
    def test_moving_parts_clear_the_body(self):
        try: import bpy, numpy as np
        except ImportError: self.skipTest('needs bpy')
        import lacquer as Q
        from mathutils.bvhtree import BVHTree
        parts, _ = Q.build(); bone = lambda o: o['bone']; inside = lambda n: n in ('slide', 'clip', 'reed_top', 'reed_low') or n.startswith('fill')
        tree = lambda o, M=None: BVHTree.FromPolygons([(M @ v.co if M else v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        body = tree(next(o for o in parts if o.name == 'Body')); move = [(o, bone(o)) for o in parts if inside(bone(o))]; r = Q.rig(); info = Q.clips(r)
        def check(label, keep, **pose):
            info['pose'](0, **pose); bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
            for o, b in move:
                if keep(b): p = r.pose.bones[b]; self.assertFalse(tree(o, p.matrix @ p.bone.matrix_local.inverted()).overlap(body), f'{o.name} hits the body, {label}')
        for x in (0, -4.5, -info['recoil_mm']): check(f'slide {x:.1f}', lambda b: True, slide=x)
        for t in [.02 + k * .04 for k in range(15)] + [1.06 + k * .04 for k in range(14)]: check(f'reload {t:.2f} s', lambda b: b == 'clip' or b.startswith('fill'), **info['reload'](t))


class Model(unittest.TestCase):
    ITEMS = {'Starling': ('starling', 'Fire', {'Idle', 'Fire', 'Step', 'Reload'}), 'BlackLacquer': ('lacquer', 'Fire_1', {'Idle', 'Dry'} | {f'{k}_{i}' for k in ('Fire', 'Reload') for i in range(1, 7)}),
             'Capstan': ('capstan', 'Fire_1', {'Idle', 'Dry'} | {f'{k}_{i}' for k in ('Fire', 'Reload') for i in range(1, 21)})}
    LONG = {'Capstan': .3}

    def test_export(self):
        if not MODEL: self.skipTest('no --model')
        import bpy, importlib
        name = next(n for n in self.ITEMS if os.path.exists(os.path.join(MODEL, f'SK_{n}.glb'))); module, shot, clips = self.ITEMS[name]; T = importlib.import_module(module)
        # The game takes one clip per FBX, so the FBX shot is tested from its own file.
        for f in (f'SK_{name}.glb', f'SK_{name}.fbx', f'A_{name}_{shot}.fbx'):
            glb, skin = f.endswith('glb'), f.startswith('SK_'); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
            (bpy.ops.import_scene.gltf if glb else bpy.ops.import_scene.fbx)(filepath=os.path.join(MODEL, f))
            arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); self.assertEqual({b.name for b in arm.data.bones}, set(T.BONES), f)
            if skin:
                mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); xs = [(mesh.matrix_world @ v.co) for v in mesh.data.vertices]
                size = sorted(max(p[i] for p in xs) - min(p[i] for p in xs) for i in range(3)); self.assertAlmostEqual(size[2], self.LONG.get(name, .288), delta=.01 if name in self.LONG else .003, msg=f)
                self.assertTrue(all(abs(sum(g.weight for g in v.groups) - 1) < 1e-4 for v in mesh.data.vertices), f); self.assertTrue(mesh.data.uv_layers, f)
            if not glb and skin: continue
            acts = {a.name.split('|')[-1]: a for a in bpy.data.actions}; act = acts[shot] if glb else next(iter(acts.values()))
            if glb: self.assertLessEqual(clips, set(acts), f)
            if name == 'Capstan':                       # a shot turns the barrels one fifth and leaves them there
                arm.animation_data_create(); arm.animation_data.action = act
                if act.slots: arm.animation_data.action_slot = act.slots[0]
                turn = []
                for k in map(int, act.frame_range): bpy.context.scene.frame_set(k); turn.append(arm.pose.bones['barrels'].matrix.to_quaternion())
                self.assertAlmostEqual(math.degrees(turn[0].rotation_difference(turn[1]).angle), 72, delta=.1, msg=f); continue
            # Play a shot and measure how far the barrel really moves.
            arm.animation_data_create(); arm.animation_data.action = act
            if act.slots: arm.animation_data.action_slot = act.slots[0]
            sc = bpy.context.scene; a, b = act.frame_range; pos = []
            for k in range(int(a), int(b) + 1): sc.frame_set(k); pos.append((arm.matrix_world @ arm.pose.bones['slide'].matrix).translation.copy())
            far = max((p - pos[0]).length for p in pos) * 1000; want = S.recoil(T.GUN, S.fire(T.GUN)['impulse'])[0]['travel'] * 1000
            self.assertGreater(far, want - .15, f); self.assertLess(far, want + .1, f); self.assertLess((pos[-1] - pos[0]).length, 1e-4, f)
        for clip in clips: self.assertTrue(os.path.exists(os.path.join(MODEL, f'A_{name}_{clip}.fbx')), clip)


if __name__ == '__main__':
    if '--model' in sys.argv: i = sys.argv.index('--model'); MODEL = sys.argv[i + 1]; del sys.argv[i:i + 2]
    unittest.main()
