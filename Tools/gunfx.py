"""The gun effects' shader code as Unreal Custom nodes take it. Imported by import_gunfx.py and import_lacquer.py; needs no Unreal.

A Custom node is the inside of one function, and HLSL has no functions in functions. So the shared files go into a struct.
"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
read = lambda name: (HERE / name).read_text(encoding='utf-8-sig')
# The solved cloud lies in a flat picture, 16 tiles across of 128 by 32 cells, one tile a slice. An Unreal volume texture 1536 slices deep
# came out with its slices mixed (first film, 23 Dec 2026), so this finds the tiles itself and blends the two nearest slices.
VOLUME = '''#define GS_VOLUME Texture2D Vol,SamplerState VolSampler,
#define GS_PASS Vol,VolSampler,
#define GS_READ(u) GsTile(Vol,VolSampler,u)
'''
TILES = '''float3 GsSlice(Texture2D Vol,SamplerState VolSampler,float2 Cell,float Slice)
{
    float Row=floor(Slice/16.+.001);
    return Vol.SampleLevel(VolSampler,(float2(Slice-Row*16.,Row)*float2(128.,32.)+Cell)/float2(2048.,3072.),0).rgb;
}
float3 GsTile(Texture2D Vol,SamplerState VolSampler,float3 u)
{
    // Half a cell in from the edge, or the next tile would bleed in.
    float2 Cell=clamp(u.xy*float2(128.,32.),.5,float2(127.5,31.5));
    float z=clamp(u.z*1536.-.5,0.,1535.),Low=floor(z);
    return lerp(GsSlice(Vol,VolSampler,Cell,Low),GsSlice(Vol,VolSampler,Cell,min(Low+1.,1535.)),z-Low);
}
'''


def wrap(files, body, volume=False):
    return (VOLUME if volume else '') + 'struct FGunFX\n{\n' + (TILES if volume else '') + '\n'.join(read(f) for f in files) + '\n};\nFGunFX Fx;\n' + body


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
MUZZLE = wrap(['GunOoze.ush', 'GunSteam.ush'], ray('float3(1.12,.36,.36)', 'float3(.52,0.,0.)') + 'return Fx.GsMuzzle(Cloud,CloudSampler,E,D,Limit,Age,.70,Strength,Spent,Seed);', True)
WAKE = wrap(['GunOoze.ush', 'GunSteam.ush'], ray('float3(Long,.12,.12)', 'float3(Long*.5,0.,0.)') + 'return Fx.GsWake(E,D,Limit,Long,Age,Speed);', True)
BURST = wrap(['GunOoze.ush', 'GunSteam.ush'], ray('float3(.44,.44,.24)', 'float3(0.,0.,.10)') + 'return Fx.GsBurst(E,D,Limit,Age,.22,Seed);', True)
SPLAT = wrap(['GunOoze.ush', 'GunSteam.ush'], 'return Fx.GsSplat(Uv*2.-1.,Age,Seed);', True)
# Ahead: the muzzle's direction in the mesh's own space, so an import turned about Z still works.
PULSE = wrap(['GunOoze.ush', 'GunPulse.ush'], '''float3 P=float3(dot(Rest.xy,Ahead.xy),dot(Rest.xy,float2(Ahead.y,-Ahead.x)),Rest.z)*10.;
return Fx.GpMain(E,Base,Metal,P,From.xyz,Front,Power,Slow,SlowPower,Swell,Charge,Clock,Gain,Bolt.xyz);''')
