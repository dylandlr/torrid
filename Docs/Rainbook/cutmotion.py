"""Encode the three synchronized camera views for the offline reader.
Requires Blender frames from pressfilm.py and an H.264-capable FFmpeg.
"""
from pathlib import Path
import argparse
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TMP = ROOT / 'Saved' / 'Rainproof' / 'abyss' / 'motion'
ANGLES = ('line', 'blank', 'crank')


def image_path(folder, name, frame):
    assert 1 <= frame <= 97
    if name == 'blank':
        # Same bar height on the return. Nothing else moves in this cutaway.
        frame = max(24, 54-abs(54-frame))
    return folder / name / f'{frame:03}.jpg'


def encode(folder, name, encoder):
    files = [image_path(folder, name, f) for f in range(1,98)]
    assert all(f.is_file() for f in files), f'Missing frames for {name}'
    path = HERE/'recorder'/(name+'.mp4')
    # Intra frames every half second for seeking. Show the study at half speed.
    command = [encoder, '-nostdin','-hide_banner','-loglevel','error','-y',
               '-f','image2pipe','-framerate','12','-c:v','mjpeg','-i','pipe:0',
               '-an','-map_metadata','-1','-c:v','libx264','-preset','slow',
               '-crf','15','-pix_fmt','yuv420p','-threads','3','-g','6',
               '-movflags','+faststart',str(path)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as job:
        for src in files:
            data=src.read_bytes()
            assert data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9')
            job.stdin.write(data)
        job.stdin.close()
        if job.wait():
            raise RuntimeError(f'Cannot encode {path}')
    # Decode the file again and count the frames.
    result = subprocess.run([encoder, '-v','error','-nostdin','-i',str(path),
                             '-an','-f','framemd5','pipe:1'],check=True,stdout=subprocess.PIPE)
    hashes = [row.rsplit(b',',1)[-1] for row in result.stdout.splitlines() if row.startswith(b'0,')]
    assert len(hashes)==97 and hashes[23] != hashes[53], name
    print(name, path.stat().st_size, 'bytes', len(hashes), 'frames')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--width',type=int,default=1440)
    parser.add_argument('--samples',type=int,default=32)
    parser.add_argument('--views',default=','.join(ANGLES))
    args = parser.parse_args()
    path = ROOT / '.deps' / 'imageio_ffmpeg' / 'binaries'
    exe = shutil.which('ffmpeg') or next(path.glob('ffmpeg*.exe'),None)
    if not exe:
        raise RuntimeError('FFmpeg is required to encode the three films')
    for angle in args.views.split(','):
        assert angle in ANGLES
        encode(TMP / f'{args.width}x{args.samples}', angle, exe)
