"""blender -b --factory-startup -P Tools/cicada/film.py -- OUT.mp4 FPS folder[:repeat] [...]  joins numbered pictures into a film."""
import os, sys
import bpy
out, fps, *folders = sys.argv[sys.argv.index("--") + 1:]
s = bpy.context.scene
s.sequence_editor_create()
at = 1
for item in folders:
    folder, _, again = item.partition("*")
    names = sorted(n for n in os.listdir(folder) if n.startswith("f") and n.endswith(".png"))
    for _ in range(int(again or 1)):
        strip = s.sequence_editor.strips.new_image(folder[-8:], os.path.join(os.path.abspath(folder), names[0]), 1, at)
        for n in names[1:]:
            strip.elements.append(n)
        strip.frame_final_duration = len(names)
        at += len(names)
r = s.render
r.fps, s.frame_start, s.frame_end = int(fps), 1, at - 1
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
s.view_settings.view_transform = "Standard"
if hasattr(r.image_settings, "media_type"):
    r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
r.filepath = os.path.abspath(out)
bpy.ops.render.render(animation=True)
