"""Add expressions and articulated oral geometry to a rest-space Rigger head (cm)."""
from pathlib import Path
import json
import bmesh
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def ease(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def install(face, rig, ed):
    mesh = face.data
    assert 'head' in rig.data.bones and 'TongueTip' not in mesh.shape_keys.key_blocks
    defaults = ([2.74,165.53,1.04,.435,158.56,2.22] if ed == 'Brine'
                else [3.03,165.25,1.47,.50,158.29,2.30])
    cfg = json.loads((ROOT/'Art/Player'/ed/'Cut.json').read_text(encoding='utf-8-sig'))
    ex, ez, ew, eh, mz, mw = cfg.get('landmarks', defaults)

    def seam(x):
        return mz-(.23 if ed == 'Brine' else .33)*(x/mw)**2+.046*np.sin(abs(x)*3.2)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    layers = bm.verts.layers
    colors = layers.float_color['Base']
    group = face.vertex_groups['head'].index
    weights = layers.deform.active
    keys = list(layers.shape)
    uv = bm.loops.layers.uv.active
    slot = mesh.materials.find('VeyFace')
    assert slot >= 0
    # Recover the exact fitted dental arch. Move the dark backing behind the new
    # oral cavity in every existing key so it never travels during a blink.
    backing = [v for v in bm.verts if abs(v.co.z-mz)<2.3 and abs(v.co.x)<mw+.4
               and abs(v[colors][0]-.024)<.0001 and v.co.y < -3]
    assert len(backing) == 66, len(backing)
    arch = np.polyfit([v.co.x for v in backing], [v.co.y-.37 for v in backing], 4)
    for v in backing:
        v.co.y += 1.58
        for k in keys:
            v[k] = v.co

    added = []
    tongue = []
    jaw = layers.shape['Jaw']
    # Latitude rings with two single poles. A closed volume avoids black gaps
    # at the incisal edge as the camera moves around the character.
    def volume(point, segments, steps):
        rings = []
        for i in range(steps+1):
            phase = np.pi*(i/steps-.5)
            row = []
            for j in range(1 if i in (0, steps) else segments):
                a = j*2*np.pi/segments
                x, depth, h, rgb, slide, drop, activation = point(
                    np.cos(a)*np.cos(phase), np.sin(a)*np.cos(phase), np.sin(phase))
                v = bm.verts.new((x,np.polyval(arch,x)+depth,seam(x)+h))
                v[colors] = (*rgb,1)
                v[weights][group] = 1.
                for k in keys:
                    v[k] = v.co
                v[jaw] = (v.co.x,v.co.y+slide,v.co.z-drop)
                if activation is not None:
                    tongue.append((v,*activation))
                row.append(v)
            rings.append(row)
        for bottom, top in zip(rings,rings[1:]):
            for j in range(segments):
                loop = [bottom[(j-1)%len(bottom)],bottom[j%len(bottom)],top[j%len(top)],top[(j-1)%len(top)]]
                f = bm.faces.new(list(dict.fromkeys(loop)))
                f.material_index = slot
                f.smooth = True
                for l, st in zip(f.loops, ((0,0),(1,0),(1,1),(0,1))):
                    l[uv].uv = st
                added.append(f)

    def crown(u,v,w):
        # Flatten labial surfaces while rounding the top and narrowing the root.
        a,b,c = [np.sign(q)*abs(q)**.56 for q in (u,v,w)]
        x = center + .188*a*(.93+.07*c)
        light = (.64+.36*(.5+.5*c))*(1-.17*abs(a))
        return (x,.535+.155*b,-.49+.28*c+.024*np.sin(center*8),
                (.305*light,.222*light,.151*light),.19,.70,None)

    for i in range(-4,4):
        center = (i+.5)*.39
        volume(crown,12,8)

    def dorsum(u,v,w):
        x = 1.23*u
        tip = ease((.28-v)/1.15)
        back = ease((v+.58)/1.1)
        h = -.565+.215*w-.04*np.exp(-(u/.14)**2)*max(0,w)+.052*tip
        light = .6+.4*max(0,w)-.14*v
        return (x,1.34+.44*v,h,(.186*light,.044*light,.046*light),
                .11,.33,(tip,back))

    volume(dorsum,32,14)
    bmesh.ops.triangulate(bm,faces=added)
    bm.verts.index_update()
    tip, back = np.zeros((2,len(bm.verts)))
    for v,t,b in tongue:
        tip[v.index], back[v.index] = t,b
    skin = np.zeros(len(bm.verts),bool)
    for p in bm.faces:
        if p.material_index == 0:
            for v in p.verts:
                skin[v.index] = True
    lower = np.array([v[layers.float['LowerLip']] for v in bm.verts])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    xyz = np.empty((len(mesh.vertices),3),'f')
    mesh.shape_keys.key_blocks['Basis'].data.foreach_get('co',xyz.ravel())
    x,y,z = xyz.T
    h = z-seam(x)
    front = ease((-y-3)/3)*skin
    counts = {}

    def shape(name, dx, dy, dz):
        delta = np.column_stack(np.broadcast_arrays(dx,dy,dz))
        assert np.isfinite(delta).all()
        counts[name] = int(np.count_nonzero(np.linalg.norm(delta,axis=1)>.01))
        assert counts[name] > 15, (ed,name,counts[name])
        key = face.shape_key_add(name=name,from_mix=False)
        key.data.foreach_set('co',(xyz+delta).astype('f').ravel())

    shape('TongueTip',0,-.117*tip,.178*tip)
    shape('TongueBack',0,-.039*back,.225*back)
    for s, side in [(-1,'L'),(1,'R')]:
        outward = s*x
        side_mask = front*ease(outward/.68)

        def region(cx,cz,rx,rz):
            return side_mask*np.exp(-((outward-cx)/rx)**2-((z-cz)/rz)**2)

        cheek = region(ex+.35,ez-2.17,1.64,1.59)*ease((ez-eh-.16-z)/.82)
        shape('Cheek'+side,s*.055*cheek,-.15*cheek,.265*cheek)
        corner = side_mask*np.exp(-((outward-mw*.87)/1.09)**2-(h/.94)**2)
        shape('Corner'+side,s*.217*corner,.044*corner,.365*corner)
        shape('Frown'+side,-s*.078*corner,.067*corner,-.324*corner)
        flare = region(1.16,mz+2.57,.72,.58)
        shape('Nostril'+side,s*.151*flare,-.054*flare,.072*flare)
        brow = region(ex-.64*ew,ez+1.38,1.23,.84)*ease((z-ez-eh-.08)/.54)
        shape('Knit'+side,-s*.232*brow,-.046*brow,-.235*brow)
        sneer = region(1.22,mz+.92,1.,1.21)*(1-lower)
        shape('Sneer'+side,s*.073*sneer,-.085*sneer,.388*sneer)

    chin = front*np.exp(-(x/1.56)**2-((h+1.41)/1.12)**2)*ease(-h/.5)
    shape('ChinRaise',0,-.116*chin,.231*chin)
    bite = front*lower*np.exp(-(x/1.63)**4-(h/.71)**2)
    shape('LipBite',0,.227*bite,.087*bite)
    mesh.update()
    return counts

