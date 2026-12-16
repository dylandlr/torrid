"""Bake oil-rubbed saddle leather for the 120 mm Livery UV repeat.

python Tools/patina_grain.py
blender -b --factory-startup --disable-autoexec -P Tools/patina_grain.py -- proof [Marl] [sweep]

Loom provides the original undyed grain, relief and calibrated roughness.
Preserve each garment's separate vertex dye. Values in the linear mask are
ambient occlusion, perceptual roughness, metallic (always zero).
"""
from pathlib import Path
import sys, hashlib, json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'Art/Player/Loom'
OUT = ROOT/'Art/Player/Patina'
PREVIEW = ROOT/'Saved/Patina/Grain'
SIZE, MM, SEED = 4096, 120, 354229
TAGS = ('Base', 'Normal', 'Masks')


def strokes(rng, folds):
    """Draw wraparound tool marks and fan-shaped pressure creases separately."""
    from PIL import Image, ImageDraw
    target = Image.new('L',(SIZE,SIZE))
    draw = ImageDraw.Draw(target)
    for _ in range(73 if folds else 172):
        root = rng.uniform(0,SIZE,2)
        angle = rng.normal(-.59 if folds else .22, .71)
        tangent = np.array([np.cos(angle),np.sin(angle)])
        across = np.array([-tangent[1],tangent[0]])
        span = min(1300.,183+rng.exponential(258.)) if folds else min(375.,32+rng.exponential(76.))
        n = int(rng.choice([1,1,2,2,3,4]))
        arc = rng.uniform(-.37,.37) if folds else rng.uniform(-.095,.095)
        phase = rng.uniform(-np.pi,np.pi)
        for k in range(n):
            length = span*rng.uniform(.67,1)
            t = np.linspace(0.,1.,int(length/5)+5)
            width = rng.uniform(3.8,10.) if folds else rng.uniform(1.8,5.0)
            start = root + tangent*rng.uniform(0,span*.35)*k
            side = span*(arc*t*(1-t)+.006*np.sin(9*t+phase))
            side += (9+24*t if folds else 3+7*t)*k
            side += rng.normal(0,.44,len(t))
            line = start + length*t[:,None]*tangent + side[:,None]*across
            weight = rng.uniform(.43,.94)/(1+.26*k)
            fade = (np.sin(t*np.pi)**.55) * rng.uniform(.72,1.,len(t))
            for sx in (-SIZE,0,SIZE):
                for sy in (-SIZE,0,SIZE):
                    q = line + [sx,sy]
                    if np.any(q.max(0)<-12) or np.any(q.min(0)>SIZE+12):
                        continue
                    for i in range(1,len(t)):
                        draw.line([tuple(q[i-1]),tuple(q[i])],
                                  int(255*weight*fade[i]),max(1,round(width*fade[i])))
    return np.asarray(target)


def digest(path):
    with path.open('rb') as f:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def bake():
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    from loom_weft import N, byte, value
    src_info = json.loads((SRC/'Grain.json').read_text())
    assert (src_info['tile_mm'],src_info['pixels'],src_info['normal']) == (MM,SIZE,'DirectX')
    source = {}
    for tag in TAGS:
        path = SRC/('Grain'+tag+'.png')
        assert digest(path) == src_info[tag], 'Loom texture changed, review calibration'
        with Image.open(path) as im:
            assert im.size==(SIZE,SIZE) and im.mode=='RGB'
            source[tag] = np.asarray(im)
    rng = np.random.default_rng(SEED)
    lines = strokes(rng,False)
    creases = strokes(rng,True)
    # Each small follicle depresses the leather and lifts a lip at its edge.
    # Seed irregular clusters instead of one pore per cell of a fixed grid.
    pits = np.zeros((SIZE,SIZE),'B')
    sites = rng.uniform(0,SIZE,(55000,2))
    for radius in (0.,4.1,11.7):
        xy = np.rint(sites+rng.normal(0,radius,sites.shape)).astype('i')%SIZE
        np.maximum.at(pits,(xy[:,0],xy[:,1]),rng.integers(85,256,len(sites),'B'))
    fields = [rng.standard_normal((h,w),dtype='f') for h,w in
              ((7,6),(21,17),(49,68),(99,93),(315,273),(1007,812),(1661,275))]
    pad = 24
    def shade(x0,y0,w,h):
        rows = np.arange(y0-pad,y0+h+pad)%SIZE
        cols = np.arange(x0-pad,x0+w+pad)%SIZE
        grid = np.ix_(rows,cols)
        x = (cols[None,:].astype('f')+.5)*(N/SIZE)
        y = (rows[:,None].astype('f')+.5)*(N/SIZE)
        broad,oil,wear,stain,grain,nap,drag = [value(a,x,y).astype('f') for a in fields]
        def unit(x): return np.clip(x,0.,1.)
        def blur(a,r): return gaussian_filter(a,r,truncate=3.)
        def part(a,dx=0,dy=0): return a[pad+dy:pad+h+dy,pad+dx:pad+w+dx]
        base = source['Base'][grid][:,:,0].astype('f')
        orm = source['Masks'][grid].astype('f')/255
        cavity = 1.-orm[:,:,0]
        crown = unit(.88 - 6.1*cavity + .15*grain)
        wax = unit(.39+.32*broad+.20*oil+.14*wear+.087*stain+.067*drag)
        pressure = wax*(.42+.58*crown)
        dust = unit(.16+.25*wear-.21*broad+.20*grain+.11*nap)
        wound = lines[grid].astype('f')/255
        cut = blur(wound,.82)*unit(.92+.20*nap+.19*grain)
        lip = blur(wound,2.25)
        fold = blur(creases[grid].astype('f')/255,2.8)*unit(.72+.25*stain+.22*wear)
        pores = pits[grid].astype('f')/255
        void = unit(blur(pores,.86)*4.9)*unit(.88+.27*grain-.42*pressure)
        rim = blur(pores,1.61)*4.9
        # Flatten compressed crowns. Decode the original tangent normal to
        # height slopes, then add relief in texels (29.30 microns per unit).
        compression = .95-pressure*.63
        depth = (-1.12*void+.31*rim+.069*nap+.038*drag)*compression
        depth += -3.08*fold - 2.06*cut + .77*lip + .34*grain + .92*stain
        tangent = part(source['Normal'][grid]).astype('f') - 127.5
        slope = part(compression)*np.clip(.786+.16*part(wear),.34,1.07)/tangent[:,:,2]
        # Image Y grows downwards. This sign directly encodes DirectX green.
        dx = slope*tangent[:,:,0]+.5*(part(depth,-1)-part(depth,1))
        dy = slope*tangent[:,:,1]+.5*(part(depth,0,-1)-part(depth,0,1))
        nz = 127.5/np.sqrt(1.+dx*dx+dy*dy)
        normal = byte(127.5+np.stack([dx*nz,dy*nz,nz],axis=2))
        # Oil darkens the hide and fine abrasions reveal warmer undyed fibers.
        # Dye remains a multiplier supplied by each panel's vertex colors.
        raw = 1.94*cut+.66*lip+.42*dust+.10*grain
        albedo = (219. + .85*(base-219.) + 5.8*stain + 1.5*nap + .93*drag
                  - 13.7*wax + 3.2*pressure - 25*fold - 29*void + 6*rim)
        color = byte(np.stack([part(albedo+27*raw+2.1*wax),
                               part(albedo+20*raw-.6*wax),
                               part(albedo+12*raw-3.5*wax)],axis=2))
        rough = (.465+.64*(orm[:,:,1]-.453)-.135*pressure + .074*dust +
                 .014*stain+.013*grain+.009*drag + .10*fold + .21*cut + .088*void)
        # Additional positive horizon slopes occlude the new pits and folds.
        occ = np.zeros_like(dx)
        for i,j in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
            shadow = np.maximum((part(depth,2*i,2*j)-part(depth))/2.,
                                (part(depth,7*i,7*j)-part(depth))/7.)
            occ += np.maximum(0.,shadow)/np.sqrt(i*i+j*j+shadow*shadow)
        masks = np.zeros_like(normal)
        masks[:,:,0] = byte(255*(1.-part(cavity*compression))*(1.-occ/8.))
        masks[:,:,1] = byte(255*part(np.clip(rough,.265,.73)))
        return color,normal,masks

    OUT.mkdir(parents=True,exist_ok=True)
    outputs = [np.empty((SIZE,SIZE,3),'B') for tag in TAGS]
    for y0 in range(0,SIZE,128):
        for dest,strip in zip(outputs,shade(0,y0,SIZE,128)):
            dest[y0:y0+128] = strip
        if y0%512==0: print('Patina leather',y0,flush=True)
    # Re-bake continuous strips across each join, including the corners.
    for x0,y0,w,h in ((-8,-8,16,SIZE+16),(-8,-8,SIZE+16,16)):
        grid = np.ix_(np.arange(y0,y0+h)%SIZE,np.arange(x0,x0+w)%SIZE)
        for dest,strip in zip(outputs,shade(x0,y0,w,h)):
            assert np.array_equal(strip,dest[grid]),'periodic bake mismatch'
    assert not outputs[2][:,:,2].any()
    report = dict(tile_mm=MM,pixels=SIZE,seed=SEED,normal='DirectX',
                  masks='AO roughness metallic',base='sRGB, multiply by leather dye',
                  periodic_checks=['X','Y','corners'],source_manifest=digest(SRC/'Grain.json'))
    report['metrics'] = {}
    for tag,pixels in zip(TAGS,outputs):
        dst = OUT/('Grain'+tag+'.png')
        Image.fromarray(pixels).save(dst,compress_level=4)
        with Image.open(dst) as im:
            assert np.array_equal(np.asarray(im),pixels)
        report[tag] = digest(dst)
        report['metrics'][tag] = {
            'quantiles_01_50_99':np.percentile(pixels[::3,::3],(1,50,99),axis=(0,1)).tolist(),
            'min':[int(x) for x in pixels.min(axis=(0,1))],
            'max':[int(x) for x in pixels.max(axis=(0,1))]}
        print(tag,report[tag],report['metrics'][tag],flush=True)
    (OUT/'Grain.json').write_text(json.dumps(report,indent=2)+'\n')


def proof(ed):
    import bpy
    PREVIEW.mkdir(parents=True, exist_ok=True)
    leather = {}
    from mathutils import Vector as V
    out=SRC/ed
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Previews/Iris'/ed/'Livery.blend'),load_ui=False)
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.type not in ('LIGHT','CAMERA'):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for name in ('SK_Rigger_LoomCoat','SK_Fiber'):
        bpy.ops.import_scene.fbx(filepath=str(out/(name+'.fbx')),use_anim=False,colors_type='SRGB')
    assert len([ob for ob in scene.objects if ob.type=='MESH'])==2
    for ob in scene.objects:
        if ob.type!='MESH':continue
        print(ob.name,ob.matrix_world,ob.dimensions)
        for mat in ob.data.materials:
            key=mat.name.split('.')[0]
            g=mat.node_tree;g.nodes.clear()
            def node(t):return g.nodes.new('ShaderNode'+t)
            link=g.links.new
            outmat=node('OutputMaterial')
            bs=node('BsdfPrincipled')
            link(bs.outputs[0],outmat.inputs['Surface'])
            dye=node('VertexColor')
            dye.layer_name=ob.data.color_attributes[0].name
            albedo=dye.outputs[0]
            if key in ('Twill','Leather'):
                pattern='Weft' if key=='Twill' else 'Grain'
                def texture(tag):
                    nd=node('TexImage')
                    nd.image=bpy.data.images.load(str(out.parent/(pattern+tag+'.png')),check_existing=True)
                    if key=='Leather':leather[tag]=nd
                    if tag!='Base':nd.image.colorspace_settings.name='Non-Color'
                    return nd.outputs[0]
                def product(a,b):
                    mix=node('MixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
                    link(a,mix.inputs[1]);link(b,mix.inputs[2])
                    return mix.outputs[0]
                masks=node('SeparateColor');link(texture('Masks'),masks.inputs[0])
                albedo=product(product(albedo,texture('Base')),masks.outputs[0])
                link(masks.outputs[1],bs.inputs['Roughness']);link(masks.outputs[2],bs.inputs['Metallic'])
                # The authoring PNGs store DirectX tangent Y. Cycles consumes positive Y.
                split=node('SeparateColor');link(texture('Normal'),split.inputs[0])
                neg=node('Math');neg.operation='SUBTRACT';neg.inputs[0].default_value=1
                link(split.outputs[1],neg.inputs[1])
                join=node('CombineColor')
                for k,src in enumerate([split.outputs[0],neg.outputs[0],split.outputs[2]]):link(src,join.inputs[k])
                norm=node('NormalMap');link(join.outputs[0],norm.inputs['Color'])
                link(norm.outputs[0],bs.inputs['Normal'])
            else:
                bs.inputs['Roughness'].default_value=.34 if key=='Brass' else .71
                bs.inputs['Metallic'].default_value=.83 if key=='Brass' else 0.
            link(albedo,bs.inputs['Base Color'])
    assert set(leather)==set(TAGS)
    camera=scene.camera
    camera.data.type='ORTHO'
    camera.data.ortho_scale=9.2
    target=V((-.67,-13.7,152.2) if ed=='Brine' else (-3.8,-13.7,153.73))
    scene.render.resolution_x=1152;scene.render.resolution_y=644;scene.render.resolution_percentage=100
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
    scene.cycles.seed=147
    scene.cycles.use_animated_seed=False
    scene.render.image_settings.file_format='PNG'
    angles=[('Front',(7,-69,166)),('Side',(-32,-62,158))]
    if 'sweep' in sys.argv:
        scene.render.resolution_x=640
        scene.render.resolution_y=352
        scene.render.use_persistent_data=True
        scene.cycles.samples=4
        angles=[]
        for frame,phi in enumerate(np.linspace(0,np.pi,16)):
            u=(1.-np.cos(phi))*.5
            angles.append(('Arc%02d'%frame,(7-39*u,-69+7*u,166-8*u)))
    for version in ('Loom','Patina'):
        if version=='Patina':
            for tag,nd in leather.items():
                nd.image=bpy.data.images.load(str(OUT/('Grain'+tag+'.png')))
                if tag!='Base':nd.image.colorspace_settings.name='Non-Color'
        for angle,pos in angles:
            camera.location=V(pos)
            camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath=str(PREVIEW/(ed+version+angle+'.png'))
            bpy.ops.render.render(write_still=True)
    if 'sweep' in sys.argv:
        import subprocess
        from movies import executable
        # Same positions and lighting on the original (left) and new hide.
        command=[str(executable()),'-loglevel','error','-y']
        for version in ('Loom','Patina'):
            command.extend(['-framerate','12','-i',str(PREVIEW/(ed+version+'Arc%02d.png'))])
        command.extend(['-filter_complex','[0:v][1:v]hstack,split[forward][back];[back]reverse[rev];[forward][rev]concat=n=2:v=1:a=0',
                        '-c:v','libx264','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',
                        str(PREVIEW/(ed+'LeatherComparison.mp4'))])
        subprocess.run(command,check=True)


if __name__=='__main__':
    if 'proof' in sys.argv:
        sys.path.insert(0,str(ROOT/'Tools'))
        proof('Marl' if 'Marl' in sys.argv else 'Brine')
    else:
        bake()

