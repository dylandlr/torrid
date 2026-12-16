"""Bake Livery gameplay curves and the three existing Fish Audio takes into an editable close-up.

blender -b --factory-startup --python-exit-code 1 -P Tools/livery_dialogue.py -- Brine Marl
"""
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
TAKES = [('Bell',7), ('Below',127), ('Signal',256)]
FRAMES = 345


def load_curves(path, names):
    rows = []
    for line in path.read_text(encoding='utf-8-sig',errors='replace').splitlines():
        match = re.search(r'IRIS curves (\d+)\s+(.+)',line)
        if not match:
            continue
        index = int(match[1])
        if index >= FRAMES:
            continue
        if index != len(rows):
            raise ValueError(f'{path}: expected frame {len(rows)}, got {index}')
        pairs = re.findall(r'(\w+)=([+0-9.eE-]+)',match[2])
        row = {k:float(v) for k,v in pairs}
        if set(row) != names or len(pairs) != len(row):
            raise ValueError(f'{path} frame {index}: missing {names-row.keys()}, unexpected {row.keys()-names}, or duplicate channel')
        if not all(math.isfinite(v) for v in row.values()):
            raise ValueError(f'Non-finite values in {path}, frame {index}')
        rows.append(row)
    if len(rows) != FRAMES:
        raise ValueError(f'Expected {FRAMES} samples in {path}, found {len(rows)}')
    return rows


def key_group(name):
    if name.startswith(('Tongue','Lip','Jaw','Press','Wide','Round','Chin')):
        return 'Speech'
    if name.startswith(('Look','Lid','Eye','Pupil','Squint','Blink')):
        return 'Eyes'
    return 'Expression'


def perform(ed):
    folder = ROOT/'Previews/Livery'/ed
    log = ROOT/'Saved/Logs'/f'Livery{ed}Play.log'
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Groom.blend'),load_ui=False)
    prefs = bpy.context.preferences
    prefs.filepaths.save_version = 0
    prefs.edit.keyframe_new_interpolation_type = 'LINEAR'
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 24, 1.
    scene.frame_start, scene.frame_end = 0, FRAMES-1
    scene.sync_mode = 'AUDIO_SYNC'
    actor = scene.objects['SK_Rigger_Groom']
    rig = scene.objects['Armature']
    rig.data.pose_position = 'REST'
    rig.hide_set(True)
    actor.hide_set(False)
    actor.hide_viewport = actor.hide_render = False
    shape = actor.data.shape_keys
    keys = shape.key_blocks
    rows = load_curves(log, {k.name for k in keys if k != shape.reference_key})
    shape.animation_data_clear()
    for index, row in enumerate(rows):
        for name, value in row.items():
            key = keys[name]
            key.value = value
            key.keyframe_insert(data_path='value',frame=index,group=key_group(name))

    seq = scene.sequence_editor_create()
    for channel, (label, first) in enumerate(TAKES,1):
        audio = ROOT/'Content/AudioSource'/f'VO_{label}_{ed}.wav'
        if not audio.is_file():
            raise FileNotFoundError(audio)
        seq.strips.new_sound(f'Fish Audio - {ed} - {label}',str(audio),channel=channel,frame_start=first)
        scene.timeline_markers.new(label,frame=first)
    for name in ('Jaw','LidL','Round','TongueTip','KnitL'):
        if name in rows[0]:
            frame = max(range(FRAMES),key=lambda i:rows[i][name])
            if rows[frame][name] > .01:
                scene.timeline_markers.new(name,frame=frame)

    if not scene.camera:
        def aim(obj):
            obj.rotation_euler = (Vector((0,-4,163))-obj.location).to_track_quat('-Z','Y').to_euler()
        bpy.ops.object.camera_add(location=(9,-69,164))
        scene.camera = bpy.context.object
        scene.camera.data.lens = 84
        aim(scene.camera)
        scene.render.resolution_x = scene.render.resolution_y = 1080
        if not any(obj.type == 'LIGHT' for obj in scene.objects):
            for pos, power, size in [((-49,-63,205),92000,60),((52,-53,177),48000,80),((7,31,202),125000,48)]:
                bpy.ops.object.light_add(type='AREA',location=pos)
                light = bpy.context.object
                light.data.energy, light.data.size = power, size
                aim(light)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_perspective = 'CAMERA'
            view.overlay.show_overlays = False
            # Solid viewport shading renders the corneal shell opaque white.
            view.shading.type = 'MATERIAL'
    bpy.ops.object.select_all(action='DESELECT')
    actor.select_set(True)
    bpy.context.view_layer.objects.active = actor
    scene.frame_set(0)
    bpy.ops.file.pack_all()
    dst = folder/'Dialogue.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dst),load_ui=False)
    scene = bpy.context.scene
    strips = scene.sequence_editor.strips
    for label, first in TAKES:
        strip = strips[f'Fish Audio - {ed} - {label}']
        assert strip.sound.packed_file and strip.frame_start == first
    keys = scene.objects['SK_Rigger_Groom'].data.shape_keys.key_blocks
    for index, row in enumerate(rows):
        scene.frame_set(index)
        for name, value in row.items():
            assert abs(keys[name].value-value) < .0001, (ed,index,name,value,keys[name].value)
    print('LIVERY DIALOGUE PASS',ed,FRAMES,len(rows[0]),dst,flush=True)


if __name__ == '__main__':
    for edition in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):
        if edition not in ('Brine','Marl'):
            raise ValueError(edition)
        perform(edition)
