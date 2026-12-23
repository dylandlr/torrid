"""The gun effects' shader code as Unreal Custom nodes take it. Imported by import_gunfx.py and import_lacquer.py; needs no Unreal.

A Custom node is the inside of one function, and HLSL has no functions in functions. So the shared files go into a struct.
"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
read = lambda name: (HERE / name).read_text(encoding='utf-8-sig')
VOLUME = '''#define GS_VOLUME Texture3D Vol,SamplerState VolSampler,
#define GS_PASS Vol,VolSampler,
#define GS_READ(u) Vol.SampleLevel(VolSampler,u,0).rgb
'''


def wrap(files, body, volume=False):
    return (VOLUME if volume else '') + 'struct FGunFX\n{\n' + '\n'.join(read(f) for f in files) + '\n};\nFGunFX Fx;\n' + body


# Eye, Pixel: the camera and this pixel in the box's own space, 100 units wide, Y to the right. Near, Far: depth of this pixel and of the scene behind it.
# The far side of the box draws, so the effect stays when the eye is inside it. S: the box's size, O: its middle, both in the effect's own units.
RAY = '''if(Side>0.)return {none};
float3 E=float3(Eye.x,-Eye.y,Eye.z)*.01*({S})+({O}),X=float3(Pixel.x,-Pixel.y,Pixel.z)*.01*({S})+({O});
float3 D=X-E;float L=max(length(D),1e-5);D/=L;
float Limit=L*Far/max(Near,1e-3);
'''
FRAME = ('Eye', 'Pixel', 'Near', 'Far', 'Side')
ray = lambda S, O='float3(0.,0.,0.)', none='0.': RAY.format(S=S, O=O, none=none)

LIQUID = wrap(['GunOoze.ush'], ray('Half.xyz*2.') + '''return Fx.OzLook(E,D,Limit,Half.xyz,Kind,Up.xyz,Level,Hump,Froth,Rise,Drift,Film,Glow,Heat,Drop,Deep.xyz,Mid.xyz,Hot.xyz,Thick,Back,normalize(float3(-.4,.5,.75)),Clock);''')
MUZZLE = wrap(['GunOoze.ush', 'GunSteam.ush'], ray('float3(1.12,.36,.36)', 'float3(.52,0.,0.)') + 'return Fx.GsMuzzle(Cloud,CloudSampler,E,D,Limit,Age,.45,Strength,Seed);', True)
WAKE = wrap(['GunOoze.ush', 'GunSteam.ush'], ray('float3(Long,.12,.12)', 'float3(Long*.5,0.,0.)') + 'return Fx.GsWake(E,D,Limit,Long,Age,Speed);', True)
BURST = wrap(['GunOoze.ush', 'GunSteam.ush'], ray('float3(.44,.44,.24)', 'float3(0.,0.,.10)') + 'return Fx.GsBurst(E,D,Limit,Age,.22,Seed);', True)
SPLAT = wrap(['GunOoze.ush', 'GunSteam.ush'], 'return Fx.GsSplat(Uv*2.-1.,Age,Seed);', True)
# Ahead: the muzzle's direction in the mesh's own space, so an import turned about Z still works.
PULSE = wrap(['GunOoze.ush', 'GunPulse.ush'], '''float3 P=float3(dot(Rest.xy,Ahead.xy),dot(Rest.xy,float2(Ahead.y,-Ahead.x)),Rest.z)*10.;
return Fx.GpMain(E,Base,Metal,P,From.xyz,Front,Power,Slow,SlowPower,Swell,Charge,Clock);''')
