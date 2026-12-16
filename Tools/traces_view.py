"""Print a gallery of the actual Six Wards interiors. Run python -B Tools/traces_view.py [--proof]."""
import base64
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PROOF = '--proof' in sys.argv
FILE = ROOT / ('Saved/Logs/InteriorProof.jpg' if PROOF else 'Previews/InteriorDetails.jpg')
CITY = json.loads((ROOT / 'Content/Models/Streets.json').read_text(encoding='utf8'))
W, H = (300, 200) if PROOF else (768, 512)

# Local target, span at the focus plane in metres, direction toward the camera.
STUDIES = [
    ('The mended rabbit', (3.54,-2.47,1.06), 1.0, (-.56,-.78,.27)),
    ('Pressing mint', (-2.815,-4.33,1.39), 1.24, (.3,1,.47)),
    ('Two silhouettes', (3.025,-4.33,1.43), .93, (-.32,1,.24)),
    ('Nine shoots', (3.175,-4.33,1.38), 1.28, (.31,1,.41)),
    ('A graft in progress', (.06,2.56,.952), 1.3, (.2,-1,.75)),
    ('Two kinds of pie', (3.025,-4.33,1.29), 1.29, (-.49,1,.71)),
    ('Tuning forks', (-1.295,2.71,.675), 1.07, (.49,-1,.33)),
    ('One move left', (2.64,-2.94,1.314), .94, (-.45,-.51,1.7)),
    ('The disputed minute', (-2.87,-4.33,1.36), 1.23, (.45,1,.52)),
    ('A test for indigo', (-3.90,-2.73,1.14), .86, (0,-.49,1.2)),
    ('School lunch', (-2.483,2.612,1.01), .52, (-.49,-1,.82)),
    ('Palm prints', (3.51,-1.3975,.99), 1.41, (-1,-.23,1.3)),
    ('The last spool', (1.79,2.61,.384), .64, (-.68,-1,.91)),
    ('Return tokens', (3.11,-4.33,1.34), 1.2, (.36,1,1.3)),
    ('A sailor’s throw', (-3.91,-3,.957), .69, (.35,-1,1.05)),
    ('Petition seals', (.603,2.893,1.08), .66, (.30,-1,.76)),
    ('A pear for the way home', (1.528,.491,1.16), .81, (.47,1,.70)),
    ('Paper flowers', (-3.446,-2.856,.57), .84, (.27,1,.89)),
]


def worker():
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    for obj in scene.objects:
        obj.hide_render = not obj.name.startswith('WdsQuarter')
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 100
    scene.render.filepath = str(FILE)
    scene.render.film_transparent = False
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 3 if PROOF else 14
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.sample_clamp_indirect = 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Study')
    scene.world.color = (.18,.28,.36)
    def link(data):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        return obj
    cam = scene.camera = link(bpy.data.cameras.new('Portrait'))
    cam.data.lens = 54
    cam.data.sensor_width = 36
    cam.data.clip_start = .01
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 7.1
    lights = []
    for color, energy, size, offset in [
        ((1,.77,.54), 32, .68, (-.78,.42,.87)),
        ((.48,.70,1), 9, .82, (.55,.54,.62)),
        ((1,.61,.24), 23, .42, (.42,-.48,.62))
    ]:
        light = link(bpy.data.lights.new('Bounce', 'AREA'))
        light.data.shape = 'DISK'
        light.data.color = color
        lights.append((light,energy,size,offset))
    up = Vector((0,0,1))
    for idx, (name, target, span, direction) in enumerate(STUDIES):
        home = CITY['homes'][idx]
        x, y = home['center']
        sign = 1 if y > home['door'][1] else -1
        def local(v):
            return Vector((sign*v[0],sign*v[1],v[2]))
        t = Vector((x,y+350,0)) + local(target)
        d = local(direction).normalized()
        dist = span * cam.data.lens / cam.data.sensor_width
        cam.location = t + d*dist
        cam.rotation_euler = (-d).to_track_quat('-Z','Y').to_euler()
        cam.data.dof.focus_distance = dist
        right = up.cross(d).normalized()
        front = right.cross(up)
        for light, power, width, (a,b,c) in lights:
            light.location = t + (a*right+b*front+c*up)*span
            light.rotation_euler = (t-light.location).to_track_quat('-Z','Y').to_euler()
            light.data.energy = power * span**2
            light.data.size = width * span
        bpy.ops.render.render(write_still=True)
        # Stream the JPEG directly to the compositor without retaining 18 local frames.
        print('STUDY '+base64.b64encode(FILE.read_bytes()).decode('ascii'),flush=True)


def gallery():
    import subprocess
    import io
    import collections
    import shutil
    from PIL import Image, ImageDraw, ImageFont
    blend = ROOT / 'Art/Streets.blend'
    log = ROOT / 'Saved/Logs/StreetDress.log'
    if log.exists() and 'Saved as "Streets.blend"' not in log.read_text(encoding='utf8',errors='ignore'):
        raise SystemExit('Wait for the street export to finish.')
    exe = os.getenv('BLENDER_EXE') or shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
    cmd = [exe,'-b',str(blend),'-t','2','--python-exit-code','1','-P',str(Path(__file__).resolve()),'--','--worker']
    if PROOF:
        cmd.append('--proof')
    env = dict(os.environ, OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    def px(v):
        return round(v*W/768)
    def font(size, serif=False):
        return ImageFont.truetype(str(ROOT / 'Content/Story' / ('crimsonpro.ttf' if serif else 'ExchangeSans.ttf')), px(size))
    paper, gold, ink = '#f4e9d8', '#d7ac70', '#101618'
    margin, gap, top, row = px(62),px(24),px(192),H+px(109)
    full = 2*margin+3*W+2*gap
    sheet = Image.new('RGB',(full,top+6*row+px(14)),ink)
    pen = ImageDraw.Draw(sheet)
    pen.text((margin,px(45)), 'T O R R I D    /    T H E   S I X   W A R D S',gold,font(21),anchor='lm')
    pen.text((margin,px(117)), 'The things we leave',paper,font(86,True),anchor='lm')
    pen.text((full-margin,px(126)), 'VEY     /     18 INTERIOR STUDIES', gold,font(24),anchor='rm')
    i = 0
    tail = collections.deque(maxlen=15)
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env) as proc:
        for line in proc.stdout:
            if not line.startswith(b'STUDY '):
                tail.append(line.decode('utf8','replace').rstrip())
                continue
            frame = Image.open(io.BytesIO(base64.b64decode(line[6:]))).convert('RGB')
            x, y = margin+(i%3)*(W+gap),top+(i//3)*row
            sheet.paste(frame, (x,y))
            pen.text((x,y+H+px(34)),STUDIES[i][0],paper,font(38,True),anchor='lm')
            pen.text((x,y+H+px(74)),CITY['homes'][i]['name']+'    /    '+CITY['districts'][i//3],gold,font(23),anchor='lm')
            pen.text((x+W,y+H+px(35)),f'{i+1:02}',gold,font(22),anchor='rm')
            print('Rendered',i+1,flush=True)
            i += 1
        if proc.wait() or i != len(STUDIES):
            raise SystemExit('\n'.join(tail))
    sheet.save(FILE, quality=95, subsampling=0)
    print(FILE)


if __name__ == '__main__':
    worker() if '--worker' in sys.argv else gallery()
