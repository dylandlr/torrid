"""Encode and publish the validated Blender study to the local dashboard."""
from pathlib import Path
import json,shutil,subprocess,hashlib
import studio
from movies import executable
from png_public import portable_png
def main():
    render=studio.S/'SpringMotion'
    report=json.loads((render/'Motion.json').read_text())
    assert __debug__ and len(report)==174 and not any(item['overlap_count'] for item in report.values())
    files=sorted(render.glob('Hand???.png'))
    assert len(files)==58 and len({hashlib.sha256(p.read_bytes()).digest() for p in files})>=40
    dest=studio.R/'Docs/HandR'
    dest.mkdir(exist_ok=True)
    movie=dest/'Touch.mp4'
    ff=shutil.which('ffmpeg') or str(executable())
    subprocess.run([ff,'-n','-v','error','-framerate','24','-i',str(render/'Hand%03d.png'),'-frames:v','58','-c:v','libx264','-crf','15','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
    test=subprocess.run([ff,'-loglevel','error','-xerror','-i',str(movie),'-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=58\n' in test.stdout
    shutil.copyfile(render/'Motion.json',dest/'Motion.json')
    shutil.copyfile(studio.R/'Art/HandStudy/Spring.json',dest/'Spring.json')
    (dest/'Touch.png').write_bytes(portable_png((studio.S/'frames/Blender/SpringR_Touch.png').read_bytes()))
    studio.job('Blender','Hand R / revised reach','No non-adjacent triangle intersections at 174 sampled times.', 'done',58,58)
    studio.event('Export','Hand R / Test the water','A 60 fps gesture rendered at 24 fps. Artist-supplied mesh with an independently animated thumb.',movie,'Study')
    studio.event('Review','Hand R / thumb clearance','Nine overlapping pairs at the thumb base in the first gesture. Zero across the revised motion samples.',dest/'Touch.png','Keep',studio.S/'frames/Blender/ReachR_Touch.png')
if __name__=='__main__':main()
