"""The game's own WinderSpring.h, compiled with g++ for the Blender preview, the sounds and the tests."""
import ctypes, hashlib, subprocess, tempfile
from pathlib import Path

STATES = ['running', 'stopping', 'off', 'winding', 'waking']
FIELDS = ['Rate', 'Nod', 'Tilt', 'Slump', 'Jaw', 'Lid', 'Glow', 'Key', 'Hum']
CONST = ['StopTime', 'StrokeTime', 'Strokes', 'WindTime', 'WakeTime', 'StrokeTurn', 'JawOpen', 'LidShut', 'StopTicks']


def spring():
    src = Path(__file__).resolve().parents[1]/'Source/Torrid/WinderSpring.h'
    code = f'#include "{src}"\nusing namespace WinderSpring;extern "C" {{void look(int s,double t,double*o){{auto L=At(s,t);double v[]={{{",".join("L."+f for f in FIELDS)}}};for(int i=0;i<9;++i)o[i]=v[i];}}' \
           f'double number(int i){{double v[]={{{",".join("double("+c+")" for c in CONST)}}};return v[i];}}double tick(int w,int i){{return w?WakeTick(i):StopTick(i);}}}}'
    so = Path(tempfile.gettempdir())/f'winderspring_{hashlib.sha1(code.encode()+src.read_bytes()).hexdigest()[:12]}.so'
    if not so.exists(): subprocess.run(['g++', '-shared', '-fPIC', '-O1', '-Wall', '-Werror', '-x', 'c++', '-', '-o', so], input=code.encode(), check=True)
    lib = ctypes.CDLL(str(so)); lib.look.argtypes = [ctypes.c_int, ctypes.c_double, ctypes.POINTER(ctypes.c_double)]; lib.number.restype = lib.tick.restype = ctypes.c_double
    def look(state, t):
        o = (ctypes.c_double*9)(); lib.look(STATES.index(state), t, o); return dict(zip((f.lower() for f in FIELDS), o))
    look.const = {c: lib.number(i) for i, c in enumerate(CONST)}; look.const['StopTicks'] = int(look.const['StopTicks'])
    look.const['stop'] = [lib.tick(0, i) for i in range(look.const['StopTicks'])]; look.const['wake'] = [lib.tick(1, i) for i in range(16)]
    return look
