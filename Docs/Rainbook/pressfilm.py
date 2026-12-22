"""Check the saved model of the vote recorder and render synchronized views.
Run after recorder.py. See the Rainbook README for the Blender commands.
A frame covers 1/24 s in the scene. The web study slows it for inspection.
"""
import ast
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

assert bpy.app.background
scene = bpy.context.scene
base = Path(__file__).resolve().parent
local = base.parents[1] / 'Saved' / 'Rainproof' / 'abyss'
out = local / 'motion'
data = bpy.data
tree = ast.parse((base / 'warrants.py').read_text(encoding='utf-8-sig'))
votes = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
             and getattr(n.targets[0], "id", None) == "votes")
assert sum(votes) == 7 and votes[3:5] == [True, False]


def close(a, b, kind):
    assert abs(a-b) < 0.00005, (kind, scene.frame_current, a, b)


def bounds(o):
    # Absolute top and bottom of the rigid metal pieces in a pivot's local group.
    z = [(p.matrix_world @ Vector(c)).z for p in o.children if p.type == 'MESH'
         for c in p.bound_box]
    return min(z), max(z)


def test_saved():
    assert (scene.frame_start, scene.frame_end) == (1, 97)
    close(scene.unit_settings.scale_length, .1, 'units')
    scene.frame_set(1)
    beam = data.objects['Press bar   |   stroke 21 mm']
    shaft = data.objects['Crankshaft   |   one revolution']
    pin = min(shaft.children, key=lambda p: (p.matrix_world.translation - Vector((2.317,.9,2.465))).length)
    close(pin.matrix_world.translation.z, 2.465, 'shaft pin at rest')
    gap = 10
    for f in range(1, 98):
        scene.frame_set(f)
        angle = math.tau * max(0, min(60,f-24)) / 60
        height = pin.matrix_world.translation.z
        depth = .105 * (math.cos(angle)-1)
        close(shaft.rotation_euler.x, angle, 'angle')
        close(height, 2.465 + depth, 'pin')
        close(beam.matrix_world.translation.z, depth, 'yoke')
        press_face = 1.94 + depth
        for n, selected in enumerate(votes, 1):
            def part(name):
                return data.objects[f'Seat {n:02}  |  {name}']
            key_z = part('Key').matrix_world.translation.z
            oil_y = part('Oil piston').matrix_world.translation.y
            shoe = part('Sliding block')
            punch = part('Punch')
            close(oil_y, -2.25*key_z, 'master and follower displacement')
            close(shoe.matrix_world.translation.y, oil_y, 'fork')
            close(shoe.matrix_world.translation.z, depth, 'block')
            if 24 <= f <= 84 or f in [1,97]:
                close(key_z, -.16 if selected and 24 <= f <= 84 else 0, 'key travel')
            close(punch.matrix_world.translation.z, depth if selected else 0, 'punch motion')
            close(part('Return spring').matrix_world.to_scale().z,
                  1+(depth/.245 if selected else 0), 'spring')
            low, high = bounds(punch)
            close(high, 1.68+(depth if selected else 0), 'top of punch')
            cut = selected and f >= 39
            assert data.objects[f'Paper disc {n:02}'].hide_render == cut, (n, f, 'vote')
            if f <= 54:
                assert (low < 1.18) == cut, (n, f, low, 'first contact')
            if selected and 24 <= f <= 84:
                close(high, press_face-.26, 'selected head')
            if not selected:
                gap = min(gap, press_face-high)
                assert low > 1.18
        switch = data.objects['Clerk R2 • Proxy  |  Cutter']
        assert data.objects['Proxy offcut'].hide_render == (f >= 32), f
        if f <= 54:
            assert (bounds(switch)[0] < 1.18) == (f >= 32), f
    close(gap, .05, 'minimum blank clearance')
    print(f'Verified all 97 frames. Minimum clearance at a blank seat {gap*100:.3f} mm. '
          'Seven holes in the published columns. Proxy notch first.', flush=True)


test_saved()


def render(view, width, samples, proof):
    assert view in ('line','blank','crank') and width % 6 == 0
    # The full scene is the saved, open model. Expose the requested sliver only.
    for col in data.collections:
        if view == 'crank':
            visible = not col.name.startswith(('30  |','23  |','21  |'))
        else:
            seat = '04' if view == 'line' else '05'
            visible = col.name.startswith(('21  |','22  |','23  |','24  |',
                                           '30  |  Cut face '+seat,'10  |  Seat '+seat))
        col.hide_render = col.hide_viewport = not visible
    if view == 'crank':
        cam = data.objects['04  •  Scotch yoke']
    else:
        cam = data.objects['05  •  Key, piston and punch']
        # A matched eyeline gives identical positions for the two adjacent stations.
        cam.location.x = 5.07 + (.32 if view == 'blank' else 0)
    scene.camera = cam
    scene.render.resolution_x = width
    scene.render.resolution_y = width*2//3
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.use_animated_seed = False
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 96
    dest = out / f'{width}x{samples}' / view
    dest.mkdir(parents=True, exist_ok=True)
    # On the blank section the only thing that moves is the bar. On the return
    # it visits the same heights in reverse order. No paper has been cut here.
    frames = list(range(24,55) if view == 'blank' else range(1,98))
    if proof:
        frames = [24,54]
    for f in frames:
        img = dest / f'{f:03}.jpg'
        if img.is_file() and img.stat().st_size > 0 and img.read_bytes()[-2:] == b'\xff\xd9':
            continue
        scene.frame_set(f)
        scene.render.filepath = str(img)
        bpy.ops.render.render(write_still=True)
        if f in (1,24,39,54,84,97):
            print(f'{view} frame {f} rendered',flush=True)


if '--' in sys.argv:
    parts = sys.argv[sys.argv.index('--')+1:]
    if 'optix' in parts:
        # This only affects the factory-startup session. No preferences are saved.
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = dev.type == 'OPTIX'
        assert any(d.use for d in prefs.devices), 'No OptiX device available. Omit optix to use CPU.'
        scene.cycles.device = 'GPU'
        print('Using OptiX', flush=True)
    for view in parts[0].split(','):
        render(view, int(parts[1]), int(parts[2]), 'proof' in parts)
