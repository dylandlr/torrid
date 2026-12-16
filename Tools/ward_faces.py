"""Articulated ward residents. Work in centimetres, +Y facing forward.

Every expression is deformed about the same local hinge as PoseCitizens.
Features of the cranium are sculpted into one continuous surface. A separate
almond, paired lip surfaces and a curved mouth opening use that same profile.
"""
from math import sin, cos, exp, pi, tau, sqrt
from random import Random

# Breadth, gonial width, chin offset, nasal extension, wing width, cheek
# projection, orbital opening, brow lift, smile and relative lip thickness.
CAST=(
 (1.04,1.05,.32,1.15,.98,.58,.84,.12,-.29,.82), # Tovan
 (.94,.86,.19,.93,.86,1.11,1.13,.32,.21,1.14),  # Della
 (1.03,.94,-.02,.91,1.14,.88,.96,.08,.02,1.18),
 (.956,.87,.36,1.21,.94,.41,.81,.32,-.06,.75),
 (1.047,1.07,.29,1.03,1.12,.93,.92,-.04,-.10,.98),
 (.96,.91,.18,1.04,.92,.57,.88,.19,-.23,.89),
 (.95,.98,.04,1.02,1.06,.87,.87,.14,.19,.91),
 (.98,.81,-.03,.88,.91,1.19,1.08,.34,.23,1.11),
 (1.04,.97,.27,.873,1.04,1.23,1.01,.16,.13,1.17),
 (.95,.95,.21,1.13,.86,.68,.93,.08,-.11,.82),
 (1.07,1.05,-.02,1.12,1.19,.56,.93,-.07,-.22,.90),
 (.934,.86,.13,.973,.926,.89,1.17,.31,.22,.98),
 (1.011,1.04,.14,.941,.972,1.01,.92,.23,.21,1.06),
 (.976,.912,.025,.97,.95,.96,1.06,.28,.09,1.02),
 (1.012,.88,.093,.91,1.081,.78,.94,.045,.11,1.14),
 (.98,.87,.29,1.19,.867,.44,.83,.22,-.25,.79),
 (1.017,.922,.197,1.061,.902,.72,.927,.208,-.151,.842), # Nessa
 (.964,1.013,.107,1.024,1.037,1.04,1.012,.114,.144,1.08), # Pavi
 (1.042,1.08,.279,.939,1.189,.799,.891,.081,-.044,1.152), # Corin
 (.945,.85,.119,.974,.958,.843,.972,.205,.139,.986), # Elva
 (.976,.979,.412,1.212,1.025,.472,.796,.089,-.162,.738), # Rusk
 (1.034,.949,.162,.921,1.102,1.115,.98,.144,.018,1.095), # Sela
)
SIDES=(-1,1)
WOMEN=(1,2,5,7,8,11,13,14,16,19,21)
ELDERS=(0,3,5,10,15,16,20)

# A distinct facial structure for each identity. Interocular variation, canthal
# slope, lip span, chin length, cheek height, temple hollow and nasal deviation.
LANDMARKS=(
    (.014,-.011,.993,.152,.06,.14,-.113),   # Tovan
    (.083,.041,1.012,-.091,.218,.031,.043), # Della
    (-.049,.019,1.084,-.124,-.13,.066,.113),
    (.119,-.087,.929,.319,.11,.213,-.151),
    (-.079,-.006,.957,.128,-.222,.107,.208),
    (.043,.026,.992,.279,.151,.161,-.088),
    (.113,.092,1.035,-.092,-.211,.056,.147),
    (-.082,.063,1.059,-.141,.199,.041,-.008),
    (.01,-.06,.979,-.201,-.132,.007,-.081),
    (-.051,-.041,.937,.263,.147,.136,.126),
    (-.093,-.103,1.077,.143,-.245,.12,.082),
    (.063,.008,.975,-.081,.257,.061,-.129),
    (.128,.042,1.021,-.101,-.024,.086,.074),
    (.063,.039,.98,.076,.098,.075,-.051),
    (-.092,-.022,1.091,.041,-.164,.032,-.149),
    (.118,-.084,.918,.368,-.056,.232,.181),
    (.083,-.052,.974,.183,-.098,.178,-.087),
    (-.077,.026,1.069,-.145,.09,.038,.076),
    (.007,.056,1.019,.193,.182,.071,-.178),
    (.004,.086,.947,-.07,.08,.084,.043),
    (.128,-.106,.99,.256,-.216,.161,.265),
    (-.045,.087,.993,-.085,.19,.031,.077),
)
# Hand-mixed local skin and hair colours. A shared paint can make two neighbours
# look related, so these distinguish complexion within the matching neck tones.
FLESH=('a2735d','b77e69','7b5141','c48f7d','94614a','99634d','bd896c',
       'b47a5e','c58a68','835546','bb8974','946048','985e4a','c3846c',
       'a87459','b37d64','885643','ae7c61','784c3c','c8896d','bd907d','9e604d')
LOCKS=('392f2a','382421','524333','674c39','4c332c','302128','372527',
       '5b4035','483129','754b38','46382e','311e1b','5d5145','543423',
       '783f2b','493731','554941','3b271f','231a1c','753d30','66615d','201921')


def finish_face(idx,part,v):
    """Complete the face after the artist-space model becomes UE triangles.

    Positions are now forward, side and up in centimetres. All adjustments below
    live in the existing linear tint and tangent channels. Material styles and
    component pivots are unchanged.
    """
    import numpy as np
    y,x,z=v[:,:3].T
    A=np.abs(x)
    rough=v[:,11]
    tint=v[:,14:17]
    width,jaw,chin,nose,wing,volume,aperture,brow,smile,plump=CAST[idx]
    spacing,tilt,lip_width,length,cheek,temple,skew=LANDMARKS[idx]
    sep=3.126*width+spacing

    def zone(h,k,w,b):
        return np.exp(-((A-h)/w)**2-((z-k)/b)**2)
    def sat(t):
        return np.clip(t,0.,1.)
    def unit(a):
        return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-8)
    def smooth(mask):
        # The general city exporter sharpens angular edges for masonry.
        # Restore smooth normals on anatomical surfaces only. Work directly
        # on triangle corners and blend by corner angle instead of face count.
        ids=np.flatnonzero(mask)
        if not ids.size: return
        pts=v[ids,:3]
        _,keys=np.unique(pts,axis=0,return_inverse=True)
        keys=keys.reshape(-1)
        p=pts.reshape(-1,3,3)
        a=np.roll(p,1,axis=1)-p
        b=np.roll(p,-1,axis=1)-p
        cross=np.cross(a,b).reshape(-1,3)
        size=np.linalg.norm(cross,axis=1)
        angle=np.arctan2(size,(a*b).sum(axis=2).reshape(-1))
        n=unit(cross)
        shared=np.zeros((keys.max()+1,3),dtype=np.float32)
        np.add.at(shared,keys,n*angle[:,None])
        normals=unit(shared)[keys]
        # Preserve orientation on coincident folds.
        old=v[ids,3:6]
        flip=(normals*old).sum(axis=1)<.247
        normals[flip]=old[flip]
        v[ids,3:6]=normals
        tangent=v[ids,6:9]
        t=tangent-normals*(tangent*normals).sum(axis=1,keepdims=True)
        flat=np.linalg.norm(t,axis=1)<1.e-6
        if np.any(flat):
            t[flat]=np.cross(normals[flat],np.eye(3)[np.argmin(abs(normals[flat]),axis=1)])
        v[ids,6:9]=unit(t)

    if part=='H':
        # The three roughness values tag bare skin, fine hairs and cartilage
        # during authoring. Finish each with a varying physical roughness.
        bare=np.isclose(rough,.673)
        hairs=np.isclose(rough,.729)
        smooth(bare)
        front=sat((y-1.9)*.277)
        lid=zone(sep,11.71,2.066,1.272)
        bags=zone(sep-.27,10.391,.983,.39)
        temple_hollow=zone(6.464,13.04,1.321,2.295)
        nasolabial=zone(2.67-.31*(z-5.44),6.72,.295,1.602)
        fold=zone(0,4.317,1.7,.376)
        mouth=zone(2.21,5.451,.921,.444)
        rounded=zone(4.11,9.123+cheek,1.9,1.472)
        nose_tip=zone(.104,8.52,.912,.671)
        alar=zone(1.363,8.104,.826,.674)
        ear=sat((A-6.947*width)*1.01)*zone(7.923,10.748,1.411,2.211)
        old=1. if idx in ELDERS else .27
        # Fine mottling is anchored in the skin, independent of lighting.
        irregular=(.035*np.sin(4.079*x+1.401*z+.82*idx)*np.cos(2.46*z-.37*y)
                   +.026*np.cos(7.98*z+2.863*x+.64*idx)
                   +.018*np.sin(12.055*y+3.282*x+5.318*z))
        freckles=zone(3.83,9.151+cheek,2.335,1.261)*sat((irregular-.034)*23.)
        surface=np.array(list(bytes.fromhex(FLESH[idx])),dtype=np.float32)/255.
        rgb=np.tile(surface**2.2,(len(x),1))
        warm=front*(.873*rounded+.548*nose_tip+.554*alar+.487*zone(0,5.75,2.628,.553))+ear
        rgb[:,0]*=1+.127*warm-.039*front*bags
        rgb[:,1]*=1-.109*warm-.078*front*lid
        rgb[:,2]*=1-.062*warm+.093*front*bags+.039*temple_hollow
        # Cool stubble, slightly warmer pigment across the malar pads.
        if idx not in WOMEN:
            stubble=front*sat((5.216+.414*A-z)*.759)*sat((z-.822)*.841)
            stubble*=.166+.079*sin(idx*2.15)
            rgb[:,0]*=1.-stubble
            rgb[:,1]*=1.-stubble*.637
            rgb[:,2]*=1.-stubble*.281
        # Blend exposed skin into the natural grain of sideburns and beard.
        if idx in (0,4,10,12,20):
            full=idx in (0,10,20)
            reach=(5.91 if full else 3.563)*width*jaw
            u=sat(A/reach)
            height=4.67+.536*np.cos(3.918*u)+(.441 if full else .061)*A
            shadow=front*sat((height-z)*.869)*sat((reach-A)*1.103)
            shadow+=.81*front*zone(1.353,6.439,1.674,.524)
            pigment=np.array(list(bytes.fromhex(LOCKS[idx])),dtype=np.float32)/255.
            rgb+=sat(shadow*(.833+irregular*2.89))[:,None]*(pigment**2.2-rgb)
        ao=front*(.203*lid+(.156*old+.031)*bags+.182*nasolabial+.115*fold+
                  .16*mouth+.191*zone(.938,7.71,1.147,.4)+.085*temple_hollow)
        ao+=.176*sat((A-5.014)*.34)+.172*zone(0,17.254,8.291,1.713)+.27*zone(0,1.26,6.4,1.313)
        coverage=(1.036+irregular-ao-(.097+.093*old)*freckles)
        rgb*=np.clip(coverage,.42,1.097)[:,None]
        tint[bare]=rgb[bare]
        rough[bare]=np.clip(.627+irregular-.142*nose_tip-.052*zone(0,14.1,3.3,2.5)+.049*lid,.438,.732)[bare]
        v[bare,13]=.072
        # Blend short, directional colour flecks through the roots. The temple
        # brightens with age without washing out the deeper hair behind it.
        grain=.051*np.sin(11.66*x+1.16*z+2.1*y)+.074*np.sin(7.011*y+3.26*x+1.016*z)
        grey=old*.145*zone(6.99,13.116,1.218,3.049)
        tint[hairs]*=(1.+grain+grey)[hairs,None]
        rough[hairs]=.689
    elif part=='E':
        # Shadow just beneath the upper lid, moist lower rim, an iris that
        # darkens toward the limbus and catches more light in its lower half.
        white=np.isclose(rough,.317)
        colored=np.isclose(rough,.283)
        eye=sat(.531+z*1.21)
        shade=sat((abs(A-sep)-.316)*.744)
        tint[white]*=(.924-.395*eye-.302*shade)[white,None]
        tint[colored]*=(1.171-.537*eye)[colored,None]
        rough[white]=.303
        rough[colored]=.248
    elif part in ('U','J'):
        # Unify the normals of adjoining lip strips without altering the
        # shared seam. Let only the damp lower edge carry a narrow reflection.
        smooth(np.ones(len(x),dtype=bool))
        crease=np.sin(12.41*x+.39*idx)*np.cos(3.311*z)
        edge=sat((A-1.04)*.693)
        tint*=(1.-.226*edge+.042*crease)[:,None]
        rough[:]=.511+.054*edge+.027*crease
        if part=='J':
            rough[:]-=.131*zone(0,.084,1.691,.143)
    elif part=='Teeth':
        tint*=(.893-.298*sat((A-.593)*.875))[:,None]
    elif part=='M':
        tint*=(.717+.277*sat(-z*2.1))[:,None]


def build(env):
    idx=env['person']
    g=env['g']
    stroke,oval,loft,section,rod=[env[k] for k in ('stroke','oval','loft','section','rod')]
    skin,hair,coat,trimcol=[env[k] for k in ('skin','hair','coat','trimcol')]
    female=idx in WOMEN
    older=idx in ELDERS
    rng=Random(3186+67*idx)
    width,jaw,chin,nose,wing,volume,aperture,brow,smile,plump=CAST[idx]
    eyeZ=11.54
    spacing,slope,breadth,length,cheek,temple,skew=LANDMARKS[idx]
    tilt=(.091 if female else .058)+slope
    sep=3.126*width+spacing
    eyeW=1.416*width*(.956 if older else 1.011)
    mouthW=(2.425 if female else 2.53)*(.965+.066*jaw)*breadth
    eyeTint=('396166','526755','874f2d','766956','4a2b20','41515a',
             '824e2b','436563','5c4324','79523a','557479','4e5646',
             '864d2b','516759','513120','796849','4e3836','706443',
             '4b2d1a','58715e','5c756c','572f21')[idx]

    def paint(name,hexcode,rough=.61,emit=.061):
        name=f'{name}{idx}'
        if name not in env['paints']:
            env['dye'](name,hexcode,2,rough,0,2.6,emit)
        return name

    def blend(name,base,tint,k,rough=.61):
        rgb=bytes(round(a*(1-k)+b*k) for a,b in
                  zip(bytes.fromhex(env['paints'][base][0]),bytes.fromhex(tint)))
        return paint(name,rgb.hex(),rough)

    skin=paint('Complexion',FLESH[idx],.673,.072)
    hair=paint('Locks',LOCKS[idx],.729,.047)
    fold=blend('Fold',skin,'501d1e',.286)
    ridge=blend('Ridge',skin,'fbcfa6',.208)
    lip=blend('Lip',skin,'85383d',.413 if female else .347,.537)
    vermilion=blend('LipBlush',lip,'da887c',.173,.516)
    lash=blend('Lash',hair,'24191c',.711)
    strand=blend('Strand',hair,'dfc9a6',.217 if older else .143,.729)
    root=blend('Root',hair,'120e15',.368,.729)
    sclera=paint('White','c4ada0',.317,.058)
    iris=paint('Iris',eyeTint,.283,.074)
    sparkle=paint('Spark','f6e6c9',.177,.346)
    pupil=paint('Pupil','0a0a0f',.209,.028)
    gum=paint('Inside','2e1318',.652,.018)
    tooth=paint('Tooth','baa08a',.41)

    # z, half width, forward extent, rear extent. The lower jaw tapers
    # continuously into the neck and the cheekbones rise below the temples.
    profile=[
        (1.04,1.37*jaw,6.61+chin,4.4),(1.35,2.47*jaw,7.78+chin,1.67),
        (1.82,3.49*jaw,8.32+chin,-.92),(2.37,4.26*jaw,8.58+chin,-2.55),
        (2.99,4.993*jaw,8.63+chin,-4.29),(3.55,5.57*jaw,8.64,-5.491),
        (4.24,6.09*jaw,8.49,-6.61),(5.03,6.39*jaw,8.602,-7.77),
        (6.15,6.56*jaw,8.66,-8.598),(7.29,6.97*(.52+.48*jaw),8.56,-9.27),
        (8.33,7.16,8.55,-9.95),(9.49,7.46,8.59,-10.42),
        (10.21,7.567,8.55,-10.627),(11.54,7.428,8.56,-10.87),
        (12.66,7.433,8.63,-10.93),(13.37,7.481,8.81,-10.87),
        (14.51,7.56,8.96,-10.74),(15.95,7.68,8.892,-10.48),
        (17.39,7.62,8.46,-10.26),(18.75,7.41,7.93,-9.84),
        (20.43,6.921,6.96,-8.97),(21.79,5.84,5.63,-7.67),
        (22.91,4.19,3.54,-5.75),(23.77,1.96,1.18,-3.63),(23.94,.48,-.52,-1.45)]
    # Cubic interpolation maintains continuous tangents through the jaw and
    # chin. Limit each tangent to the slope of the adjacent profile samples.
    def profile_at(z):
        k=next((j for j in range(1,len(profile)) if z<=profile[j][0]),len(profile)-1)
        a,b=profile[k-1],profile[k]
        span=b[0]-a[0]
        t=max(0,min(1,(z-a[0])/span))
        def slope(j,c):
            if j==0 or j==len(profile)-1: return (b[c]-a[c])/span
            p,q,r=profile[j-1:j+2]
            u=(q[c]-p[c])/(q[0]-p[0])
            v=(r[c]-q[c])/(r[0]-q[0])
            return 2*u*v/(u+v) if u*v>0 else 0
        w,f,b=tuple(a[c]+(b[c]-a[c])*t*t*(3-2*t)
                     +span*t*(1-t)*((1-t)*slope(k-1,c)-t*slope(k,c))
                     for c in (1,2,3))
        w*=1+(.037 if not female else .025)*exp(-((z-4.76)/2.956)**2)
        w*=1-(.009+.012*older)*exp(-((z-7.52)/1.991)**2)
        w*=1-.076*temple*exp(-((z-13.738)/2.211)**2)
        f+=.102*sin(idx*2.17)*exp(-((z-15.4)/1.843)**2)
        return w,f,b
    def skin_y(x,z,row=None):
        w,f,b=profile_at(z) if row is None else row
        u=x/(w*width)
        d=.5*(f+b)+.5*(f-b)*sqrt(max(0,1-u*u))
        if z>19 or abs(u)>.999:
            return d
        def bump(cx,cz,a,r):
            return exp(-((abs(x)-cx)/a)**2-((z-cz)/r)**2)
        # Each side of the face differs in the height of the cheekbone and
        # the fold between cheek and nose. Move muscle, not just pigmentation.
        side=x/sqrt(x*x+.91)
        bias=side*sin(.67+idx*2.45)
        h=.403*bump(4.31,10.143+.142*bias+cheek,1.928,1.187)
        h-=temple*bump(6.36,13.24,1.144,2.191)
        h+=volume*.534*bump(3.831,8.891+.134*bias+cheek,1.941,1.916)
        h+=.182*bump(5.07,11.37,1.927,2.218)
        h-=(.192+.103*older)*bump(4.793,6.804,1.6,1.517)
        h+=.151*bump(5.132,5.219,1.336,1.484)
        h+=(.504+brow*.299)*bump(3.296,13.131+.082*bias,2.196,.918)
        h-=.716*bump(sep,11.786,1.961,1.045)
        h+=.181*bump(2.191,10.372,1.359,.48)
        h-=.099*bump(3.123,10.428+.014*bias,1.227,.201)
        # Nasolabial crease follows the cheek to the corner of the mouth.
        flank=2.575-.358*(z-5.606)+.051*bias
        h-=(.103+.113*older)*bump(flank,6.538,.269,1.591)
        h+=.091*bump(flank+.42,6.465,.422,1.731)
        if older:
            h-=.179*bump(2.952,10.184,1.6,.384)
            h+=.117*bump(3.481,5.213,1.181,1.373)
            h-=.086*bump(5.919,13.974,1.194,1.696)
            h-=.051*bump(.319,13.256,.152,.876)
        # Glabella, bridge, rounded double dome, nostril wings and columella.
        h+=.458*bump(0,12.352,1.111,1.948)
        h+=nose*(1.329*bump(side*skew*.435,10.145,.852*wing,2.083)+
                 1.784*bump(.133+side*skew*.674,8.619+.039*bias,.849*wing,.913))
        h+=.595*bump(0,7.875,.354,.412)+1.034*bump(1.108*wing,8.147,.579*wing,.568)
        h-=.144*bump(1.803*wing,8.183,.319,.608)
        h-=.175*bump(.895*wing,7.858,.431,.156)
        # Muzzle, philtrum columns, hollow beneath the lower lip and chin.
        h+=.262*bump(0,6.208,2.644,1.619)+.187*bump(.437,6.751,.251,.758)
        h-=.077*bump(0,6.882,.218,.637)
        h+=.12*bump(1.30,5.863,.934,.664)-.206*bump(0,4.36,1.648,.414)
        h-=.096*bump(2.479,5.343+smile,.403,.345)
        h+=.221*bump(.411,3.162,1.532,.733)
        return d+h*min(1,max(0,(1-abs(u))/.15))
    zset=sorted(set([r[0] for r in profile]+[1.573,2.68,3.288,3.841,4.628,5.371,5.756,
        6.428,6.701,7.018,7.523,7.73,7.876,8.11,8.573,8.87,9.166,9.803,10.464,10.71,
        10.973,11.218,11.799,12.009,12.294,13.,13.849,14.946,16.61,18.139]))
    # Concentrate samples where nostrils, eye sockets and oral folds meet.
    half=(.029,.057,.087,.121,.155,.189,.225,.261,.305,.349,.393,.441,.489,
          .539,.593,.655,.72,.798,.883,.973,1.079,1.186,1.312,1.447,pi/2)
    angles=[-a for a in reversed(half)]+[0]+list(half)+[pi*.5+j*pi/12 for j in range(1,12)]
    count=len(angles)
    # Continuous skin vertex colours are baked by finish_face().
    for j,z in enumerate(zset):
        w,f,b=row=profile_at(z)
        ring=[]
        for a in angles:
            # A squarer mandibular angle in the heavier faces, slight hollows
            # just below the zygomatic arch and individual left/right breadth.
            x=-w*width*sin(a)
            x+=.103*cos(idx*2.71)*exp(-((z-4.41)/3.074)**2)*cos(a)**2
            y=skin_y(x,z,row) if cos(a)>0 else (f+b)*.5+(f-b)*.5*cos(a)
            jaw_drop=length*exp(-((z-1.18)/1.725)**2)
            ring.append((.01*x,.01*y,.01*(z-jaw_drop)))
        q=g.points(ring)
        if j:g.strip(skin,q-count,count)
        else:g.face(skin,*reversed(range(q,q+count)))
    g.face(skin,*range(q,q+count))

    def surface_stroke(mat,s,path,radii,n=5):
        stroke(mat,[(x*s,skin_y(x*s,z)+d,z) for x,z,d in path],radii,n)

    def eye_xy(s,u):
        x=s*(sep+u*eyeW)
        b=max(.001,1-u*u)**.815
        height=aperture*(.946+.041*s*cos(idx*3.614))
        top=tilt*u+height*b*(.513-.142*u)
        bottom=tilt*u-height*b*(.356+.107*u)
        return x,top,bottom

    def eye_y(s,u,z):
        # The eyeball is convex through the opening, independent of the
        # depression in the skull beneath. Blend its corners into the face.
        a,b=eye_bounds[s]
        base=.5*(a+b)+.5*u*(b-a)
        return base+.115+max(0,1-u*u)*(.719-.331*z*z)
    eye_bounds={s:[skin_y(s*(sep+u*eyeW),eyeZ+tilt*u) for u in (-1,1)] for s in SIDES}
    gentle=blend('UpperFold',skin,'683938',.293 if older else .224)
    rim=blend('Lid',skin,'e99781',.172)
    tear=blend('Duct',skin,'ae4f4b',.49,.36)
    contour=blend('Faint',skin,'613935',.169)
    brow_shadow=blend('BrowShadow',skin,'433136',.35)
    brow_color=blend('BrowHair',hair,'281e25',.201)
    detail=Random(3881+idx*949)

    for s in SIDES:
        # A raised rim around the concha, folded tragus and soft earlobe.
        x=7.34*width
        oval(skin,s*x,-.557,10.49,.946,1.015,2.61,10,6)
        oval(fold,s*(x+.368),.073,10.65,.539,.521,1.879,8,5)
        stroke(skin,[(s*(x+dx),dy,z) for dx,dy,z in
              ((-.161,.24,11.82),(.158,.482,12.67),(.683,.361,12.914),(1.035,-.01,12.26),
               (1.071,-.016,11.264),(.912,.214,9.966),(.435,.284,8.53),(.068,.243,8.382))],
               [.127,.284,.282,.263,.24,.215,.286,.127],6)
        stroke(ridge,[(s*(x+dx),.491,z) for dx,z in
               ((.213,11.969),(.54,11.61),(.505,10.758),(.284,10.18),(.299,9.226))],
               [.023,.112,.133,.142,.023],5)
        oval(skin,s*(x+.183),.462,8.546,.466,.464,.641,8,5)
        if idx in (1,2,5,7,11,13,14,19,21):
            oval('Gold',s*(x+.271),.871,8.512,.283,.166,.272,8,4)
            if idx in (2,5,7,14):
                stroke('Brass',[(s*(x+.312)+.444*cos(tau*k/16),.581,7.587+.849*sin(tau*k/16))
                               for k in range(17)],[.071]*17,4)
                oval('Ivory' if idx!=7 else 'Opal',s*(x+.312),.539,6.393,.309,.309,.558)
        # A recessed nasal opening with a flesh-coloured alar rim.
        nostril=[]
        for i in range(10):
            u=i/9
            nx=wing*(.379+.936*u)
            z=7.791+.098*sin(u*pi)+.079*u
            nostril.append((nx,z,.067))
        surface_stroke('Coffee',s,nostril,[.016,.052,.076,.105,.116,.123,.107,.081,.053,.019],6)
        surface_stroke(rim,s,[(x,z-.096,d-.013) for x,z,d in nostril],
            [.006+.039*sin(pi*j/9) for j in range(10)])
        surface_stroke(contour,s,[(1.142*wing,7.678,.046),(1.634*wing,7.916,.043),
            (1.724*wing,8.231,.032),(1.612*wing,8.59,.031)],[.012,.045,.037,.006])
        # Each brow has a low shadow and two overlapping, tapering hair
        # beds. The hairs turn from upright at the bridge to swept at the tail.
        def brow_at(u):
            x=sep-1.824+(4.312+.237*sin(idx*.91))*u
            arch=.415+.173*cos(2.814*idx)+.114*female
            z=12.957+arch*sin(pi*(u-.124*u*(1-u)))+.049*s+brow-.389*u**4+.108*s*sin(idx+u*3)
            w=(.176 if female else .237)*(.67+.571*sin(pi*u))*(1-u**2.892)+.013
            return x,z,w
        eyebrow=[brow_at(k/14) for k in range(15)]
        for j,(mat,relief,radius) in enumerate(((brow_shadow,.028,1.22),(brow_color,.066,.879))):
            surface_stroke(mat,s,[(x,z+.051*j,relief) for x,z,w in eyebrow],
                           [radius*w for x,z,w in eyebrow],6)
        for j in range(21):
            t=.021+.915*j/21
            x,z,w=brow_at(t)
            u=min(.999,t+.014+.077*t+.031*detail.random())
            a,b,r=brow_at(u)
            shift=detail.uniform(-.9,.46)
            path=[(x,z+w*shift,.061+.61*w),
                ((x+a)*.5,(z+b)*.5+w*(shift+.54),.086+.96*w),
                (a,b+r*(shift+.966),.067+.579*r)]
            surface_stroke((root,brow_color,hair,root,strand)[j%5],s,path,
                           [.026,.031 if j%3 else .039,.005],4)
        # The stationary socket retains its upper fold, tear trough and
        # crow's feet during a blink. The inner rim belongs to the eyelid.
        upper=[]
        lower=[]
        for k in range(15):
            u=k/7-1
            a,zt,zb=eye_xy(s,u)
            t=sin(pi*k/14)
            upper.append((abs(a),eyeZ+zt+.094+.261*t,.036))
            lower.append((abs(a),eyeZ+zb-.111-.236*t,.044))
        surface_stroke(gentle,s,upper,[.008+.034*sin(pi*k/14)**.72 for k in range(15)])
        surface_stroke(rim,s,[(x,z+.096,d) for x,z,d in upper],
                           [.008+.053*sin(pi*k/14) for k in range(15)])
        surface_stroke(contour,s,lower,[.006+.026*sin(pi*k/14) for k in range(15)])
        if older:
            surface_stroke(contour,s,[(x,z-.187,d+.01) for x,z,d in lower],
                           [.008+.033*sin(pi*k/14) for k in range(15)])
            for j in range(2):
                surface_stroke(fold,s,[(sep+1.49,11.64,.029),(sep+2.,11.57-j*.166,.037),
                                  (sep+2.526,11.58-j*.46,.009)],[.013,.046,.012])
            surface_stroke(contour,s,[(1.95,7.836,.021),(2.126,7.19,.056),(2.524,6.47,.043),
                                  (2.866,5.643,.03),(2.829,4.886,.03)],[.017,.044,.049,.041,.01])
    if older:
        for z in (14.42,15.19):
            surface_stroke(fold,1,[(k*.537,z+.112*sin(.67*k),.019) for k in range(-7,8)],
                           [.01+.026*cos(k*pi/14) for k in range(-7,8)])
    if idx in (1,4,7,11,14):
        for j in range(10):
            x=rng.choice(SIDES)*rng.uniform(2.437,4.908)
            z=rng.uniform(8.751,10.306)
            r=rng.uniform(.033,.078)
            oval(fold,x,skin_y(x,z)+.042,z,r,r*.53,r,5,3)

    # Coiffures have a real hairline and temples. Keep the ears and jaw
    # exposed even in profile. Longer locks gather at the nape.
    swept=1 if idx in (0,1,5,6,9,10,13,16,19,20) else -1
    bun=idx in (2,5,8,11,14,16,19,21)
    def hairline(a):
        a=(a+pi)%tau-pi
        f=cos(a)
        if f>0:
            part=exp(-((a+.431*swept)/.203)**2)
            peak=exp(-((a-.067*sin(idx*1.71))/.186)**2)
            recession=exp(-((abs(a)-.82)/.224)**2)
            return (14.03+f*(3.34+.453*sin(2.63*a*swept+.41*idx)
                    +1.466*older+.527*part-.417*peak
                    +(.664+.665*older)*recession))
        return 14.03+6.64*f
    def scalp(a,z,h=.51):
        w,f,b=profile_at(z)
        return ((w*width+h)*sin(a),(f+b)*.5+((f-b)*.5+h)*cos(a),z+h*max(0,z-20)*.248)
    # Tangential emergence at the roots, then increased height away from
    # skin. Keep the shell recessed where it meets the fine flyaway hairs.
    steps=44
    for j,(t,h) in enumerate(((0,-.108),(.021,.083),(.096,.357),(.282,.544),
                                (.591,.571),(.812,.572),(.936,.572),(1,.569))):
        ring=[]
        for k in range(steps):
            a=-tau*k/steps
            z=hairline(a)*(1-t)+23.94*t
            ring.append(tuple(.01*v for v in scalp(a,z,h)))
        q=g.points(ring)
        if j:g.strip(root,q-steps,steps)
    g.face(root,*range(q,q+steps))
    # Thin tapered strands break up the drawn edge of the hair cap.
    for j in range(42):
        a=(j-20.5)*.069+detail.uniform(-.025,.025)
        h=hairline(a)
        curl=(.14+.082*sin(idx+.581*j))*(1 if a*swept>-.432 else -1)*swept
        path=[scalp(a+curl*.57,h-detail.uniform(.16,.83),.028),
              scalp(a+curl*.26,h+.084,.105),scalp(a,h+.612,.306),
              scalp(a-curl*.42,h+1.371,.469)]
        stroke(root if j%4==1 else hair,path,[.009,.041,.069,.042],4)
    for j in range(14):
        a=pi*(.987+1.026*j/13)
        curve=.157*sin(j*.291+idx)+.202*swept
        end=rng.uniform(5.497,8.134) if female and not bun else rng.uniform(7.826,10.912)
        arc=[(w*cos(a+t*curve)*width,-1.64+d*sin(a+t*curve),z) for w,d,z,t in
            [(4.3,4.17,22.71,-1),(7.13,8.63,19.72,-.71),
             (7.68,9.82,15.71,-.39),(7.42,9.57,11.51,0),
             (6.72,9.05,end+.35,.57),(6.07,8.11,end-.88,1)]]
        stroke(root if j%4==1 else hair,arc,[.45,1.28,1.33,1.22,.94,.128],6)
    # Locks radiate from a side part and taper to the actual shapes of
    # the temples. Crown detail is omitted under the millinery.
    strands=14 if bun else 12
    for j in range(strands):
        a=(j/(strands-1)-.5)*2.678
        direction=swept if a*swept>-.432 else -swept
        end=hairline(a)+rng.uniform(-.866,.468)
        turn=direction*(.191+.104*cos(1.47*j))
        path=[scalp(a+turn*.51,end-.511,.037),
              scalp(a+turn*.246,end+.11,.228),
              scalp(a,end+1.189,.381),
              scalp(a-turn*.783,.436*end+12.324,.371)]
        rr=[.034,.41,.773,.956]
        if bun:
            path.extend([scalp(a-turn,22.076,.412),scalp(a-turn*1.37,23.31,.431),
                         (1.28*sin(a)-.671*swept,-3.074,24.046)])
            rr.extend([.981,.813,.174])
        mat=hair if j%5 else root
        stroke(mat,path,rr,6)
        if j%2==0:
            stroke(strand,[(x+r*.919*sin(a),y+r*.916*cos(a),z) for (x,y,z),r in zip(path,rr)],
                   [r*.107 for r in rr],4)
    for s in SIDES:
        x=width*s
        stroke(hair,[(x*6.57,3.07,19.172),(x*7.167,2.428,16.703),
               (x*7.297,2.144,14.426),(x*7.018,2.321,12.18),
               (x*6.889,2.46,10.591 if not female else 11.677)],
               [.951,1.095,.838,.577,.058])
        if female and s==swept:
            stroke(hair,[(x*3.32,6.491,19.72),(x*4.638,6.815,17.058),
                   (x*6.189,5.274,15.767),(x*6.462,5.03,14.346),
                   (x*5.919,5.089,13.218),(x*5.96,4.592,12.709)],
                   [.692,.549,.392,.259,.126,.018])
    if idx in (0,4,10,12,20):
        # A continuous curved beard body carries a second layer of thin,
        # staggered hairs. The jaw remains visible through the upper edge.
        full=idx in (0,10,20)
        span=(4.96 if full else 2.78)*width*jaw
        drop={0:.053,4:1.458,10:.432,12:.819,20:-.557}[idx]
        def chin_lock(u,t,puff=0):
            a=abs(u)
            x=span*u*(.879+.121*t)
            top=3.93+(.994 if full else .182)*a**1.36+.105*sin(4.154*u+idx)
            top+=.383*exp(-(u/.244)**2)-.176*exp(-((a-.412)/.188)**2)
            tip=drop+a**2.33*(3.413 if full else 1.286)+.057*sin(11.617*u)
            z=tip+(top-tip)*t
            rear=skin_y(x,max(z,2.013+.137*abs(x)**1.723))
            y=rear+(.42+.213*full)*sin(pi*t)**.71-.743*(1-t)**4-.051*t**7
            return x,y+puff,z
        n=22 if full else 16
        for j in range(8):
            q=g.points(tuple(v*.01 for v in chin_lock(1-2*k/n,j/7)) for k in range(n+1))
            if j:g.strip(root,q-n-1,n+1,False)
        # Tuck the leading fringe back in beneath the chin in profile.
        for j in range(3):
            row=[]
            for k in range(n+1):
                x,y,z=chin_lock(1-2*k/n,0)
                row.append((x*.01*(1-.067*j),(y-1.36*j)*.01,(z+.624*j*j)*.01))
            q=g.points(row)
            if j:
                for k in range(n):
                    g.face(root,q+k,q+k+1,q+k-n,q+k-n-1)
        strands=37 if full else 23
        for j in range(strands):
            u=2*(j+.52)/strands-1
            path=[]
            turn=rng.uniform(.014,.068)
            for t in (1,.853,.596,.312,.095,0):
                x,y,z=chin_lock(u+turn*sin(j+.16*idx+5.76*t)*(1-abs(u)),t,.017)
                drift=(t-1)*.536*u+.156*sin(j+4*t)*sin(pi*t)
                path.append((x+drift,y,z+rng.uniform(-.121,.206)*abs(1-2*t)**2))
            thickness=(.123+.069*rng.random())*(1 if full else .78)
            stroke(hair if j%5 else root,path,[thickness*c for c in (.091,.561,1,.893,.627,.047)],5)
            if j%3==1:
                stroke(strand,[(x,y+thickness*c,z) for (x,y,z),c in zip(path,(.09,.642,.911,.911,.691,.063))],
                       [.008,.019,.028,.031,.013,.005],4)
    if idx in (0,3,4,10,12,15,18,20):
        # A natural gap at the philtrum, and individually swept ends.
        span=mouthW/2.5
        for s in SIDES:
            for j in range(7):
                f=j/6
                x=(.137+.023*j, .75,1.437,2.221,2.647,2.784+.37*f)
                z=(6.923-.524*f,6.786-.497*f,6.581-.541*f,6.393-.614*f,
                   5.985-.79*f,5.614-.861*f+.21*sin(idx))
                path=[(x[k]*span,z[k]+.024*sin(j+k+s),d) for k,d in
                      enumerate((.026,.101,.139,.125,.091,.022))]
                surface_stroke(root if j%4==2 else hair,s,path,[.017,.096,.117,.112,.086,.011],5)
    if idx in (1,3,5,9,13,16):
        frame='Brass' if idx in (3,13) else 'Gold'
        for s in SIDES:
            path=[(s*(sep+.19+2.251*cos(a)),9.173-.789*cos(a),
                   11.32+(1.61 if idx in (1,9) else 1.94)*sin(a)) for a in
                   (tau*k/22 for k in range(23))]
            stroke(frame,path,[.092]*len(path),5)
            stroke(frame,[path[0],(s*6.913,6.931,11.616),
                    (s*7.617,2.76,12.347),(s*7.83,-.138,12.417)],
                    [.143,.111,.098,.075],5)
        stroke(frame,[(-sep+2.061,9.947,11.53),(-.681,10.148,11.963),
               (0,10.228,12.086),(.681,10.148,11.963),(sep-2.061,9.947,11.53)],[.101]*5)
    from ward_hats import fit
    fit(env,hair,root,strand)
    section('H',0,0,151)

    # A forward-facing (+Y) patch. Eyes and lips retain their own curved
    # silhouettes in profile. The pupil, iris and glints ride the eyelids.
    def patch(mat,n,k,point):
        for j in range(k+1):
            q=g.points((x*.01,y*.01,z*.01) for x,y,z in
                       (point(1-2*i/n,j/k) for i in range(n+1)))
            if j:g.strip(mat,q-n-1,n+1,False)

    # Eye geometry is local to the E blink pivot. Use a single tessellated
    # iris clipped to the two lid curves rather than overlapping flat discs.
    limbus=blend('Limbus',iris,'0e0e16',.558,.258)
    spokes=[blend('Ray'+str(i),iris,c,k,.283) for i,(c,k) in enumerate(
        (('c48548',.276),('c6b36e',.174),('221d24',.301),('baced5',.127)))]
    scleral_edge=blend('TearEdge',sclera,'925856',.161,.317)
    scleral_shade=blend('WhiteShade',sclera,'3e3844',.146,.317)
    water=blend('WaterLine',rim,'f4e0c4',.238,.331)
    for s in SIDES:
        def scleral(u,v):
            x,top,bottom=eye_xy(s,s*u)
            z=bottom+(top-bottom)*v
            return (x,eye_y(s,s*u,z),z)
        for lo,hi,mat in ((0,.126,scleral_edge),(.126,.774,sclera),(.774,1,scleral_shade)):
            patch(mat,20,2,lambda u,v:scleral(u,lo+v*(hi-lo)))
        # Shift the iris toward the bridge by a fraction on each side.
        center=s*(sep-.029)
        axis=.041+.021*cos(.77*idx)
        iris_r=.581+.029*cos(idx*.871)
        pupil_r=iris_r*(.487+.023*sin(idx*.492))
        def globe(x,z):
            u=(s*x-sep)/eyeW
            f=((x-center)**2+(z-axis)**2)/iris_r**2
            return eye_y(s,u,z)+.027+.073*max(0,1-f)
        def iris_point(a,r):
            x=center+cos(a)*r
            z=axis+sin(a)*r
            return (.01*x,.01*globe(x,z),.01*z)
        def edge(a):
            lo,hi=0,iris_r
            for j in range(10):
                r=.5*(lo+hi)
                x=center+cos(a)*r
                z=axis+sin(a)*r
                _,t,b=eye_xy(s,(s*x-sep)/eyeW)
                if b+.005<z<t-.005:lo=r
                else:hi=r
            return lo
        n=32
        pin=g.points([iris_point(0,0)])
        radii=[]
        for k in range(n):
            a=tau*k/n
            r=edge(a)
            # Limit the limbal band to the true iris perimeter. Under the
            # upper lid its outer edge falls into occlusion.
            inner=min(pupil_r,r*.802)
            outer=min(iris_r*.891,r-.007)
            radii.append((inner,inner+(outer-inner)*detail.uniform(.249,.613),outer,r))
        for j in range(4):
            q=g.points(iris_point(tau*k/n,radii[k][j]) for k in range(n))
            for k in range(n):
                next_k=(k+1)%n
                if j==0:
                    g.face(pupil,pin,q+next_k,q+k)
                else:
                    color=(spokes[(k%5)%3] if j==1 else
                        (iris if k%3 else spokes[k%4]) if j==2 else limbus)
                    g.face(color,q-n+k,q-n+next_k,q+next_k,q+k)
        for dx,dz,r in ((-.156,.116,.058),(.153,-.126,.024)):
            x,z=center+dx,axis+dz
            oval(sparkle,x,globe(x,z)+.012,z,r,.034,r*.877,7,4)

        # The skin wraps the globe and turns into a second, thinner wet rim.
        # At the canthi the lid disappears into the skull instead of ending
        # in a round tube. Shape the upper and lower margin independently.
        def lid(u,v,up):
            k=s*u
            x,t,b=eye_xy(s,k)
            span=.05+max(.001,1-k*k)**.683
            v=v if up else 1-v
            bound=t if up else b
            z=bound+v*span*(.397 if up else -.308)
            eye=eye_y(s,k,bound)+.062
            back=skin_y(x,eyeZ+z)+.028
            shape=(.139 if up else .087)*span*sin(pi*v)
            return x,eye*(1-v)+back*v+shape,z
        patch(rim,18,4,lambda u,v:lid(u,v,True))
        patch(skin,18,4,lambda u,v:lid(u,v,False))
        for up,mat in ((True,lash),(False,water)):
            path=[lid(k/9-1,0 if up else 1,up) for k in range(19)]
            stroke(mat,path,[.011+(.068 if female else .052)*sin(pi*k/18)**.61
                      if up else .007+.021*sin(pi*k/18) for k in range(19)],5)
        for j in range(9):
            u=.013+.104*j
            x,y,z=lid(s*u,0,True)
            h=(.055 if female else .037)*(.74+sin((j+1)*.291))
            stroke(lash,[(x,y,z),(x+s*.061,y+.073,z+.038),
                         (x+s*(.083+u*.071),y+.106,z+h)],[.024,.021,.004],4)
        # Triangular pink tear duct blending into the inner corner.
        def duct(u,v):
            k=-.927+(s*u)*.071
            x,t,b=eye_xy(s,k)
            z=b+(t-b)*v
            return x,eye_y(s,k,z)+.031,z
        patch(tear,5,2,duct)
    section('E',0,0,151+eyeZ)

    # The inner veil behind the teeth and two rolled lip borders share the
    # same local smile. The corner remains attached as MouthPose changes.
    def bow(u):
        return smile*u*u+.071*sin(pi*u+idx*.52)*u+.038*abs(u)**.75-.027*exp(-(u/.212)**2)
    def oral_depth(u):
        return 9.132-.642*u*u-.288*u**6
    def gap(u,v):
        span=max(.001,1-u*u)**.757
        return (u*mouthW,oral_depth(u),bow(u)+span*(v*1.037-.517))
    patch(gum,26,4,gap)
    section('M',0,0,156.34)

    # Six distinct upper teeth. The central pair is broader than the lateral
    # incisors and the canines taper away from the camera with the dental arch.
    enamel=blend('Enamel',tooth,'f3d9ba',.263,.418)
    for s in SIDES:
        cuts=(.003,.279,.508,.716)
        for k in range(3):
            def incisor(t,v):
                t*=s
                a,b=cuts[k],cuts[k+1]-.005
                u=.5*((a+b)+t*(b-a)*(1-.061*(1-v)**3))
                h=.104+.042*k+.039*t**4+.019*s*sin(idx*.779+k)
                if k==2:h+=.062*abs(t)
                z=bow(s*u)+h+(.457-h)*v
                y=oral_depth(u)+.059+.043*(1-t*t)-.054*v*v
                return (s*u*mouthW,y,z)
            patch(enamel if k==0 else tooth,5,3,incisor)
    section('Teeth',0,0,156.34)

    seam=blend('InnerLip',lip,'482125',.313,.48)
    outer=blend('LipEdge',lip,env['paints'][skin][0],.376,.588)
    shine=blend('LowerLight',vermilion,'f4b798',.138,.442)
    def upper_lip(u,v):
        span=max(.001,1-u*u)**.747
        cupid=.427+.153*exp(-((abs(u)-.282)/.211)**2)
        z=bow(u)+span*(v*plump*cupid+.033)
        bulge=.176+.079*exp(-(u/.269)**2)
        y=oral_depth(u)+.071+span*(.237*sin(pi*v)+bulge-.456*v*v)
        return (u*mouthW,y,z)
    for mat,a,b,n in ((seam,0,.149,1),(lip,.149,.809,4),(outer,.809,1,2)):
        patch(mat,24,n,lambda u,v:upper_lip(u,a+(b-a)*v))
    section('U',0,0,156.34)

    def lower_lip(u,v):
        span=max(.001,1-u*u)**.836
        fullness=.497+.062*exp(-((abs(u)-.33)/.218)**2)
        z=bow(u)+.24-span*((1-v)*plump*fullness+.039)
        y=oral_depth(u)+.079+span*(.301*sin(pi*v)+.189-.543*(1-v)**2)
        return (u*mouthW,y,z)
    for mat,a,b,n in ((outer,0,.165,1),(vermilion,.165,.603,3),
                      (shine,.603,.758,1),(vermilion,.758,.931,1),(seam,.931,1,1)):
        patch(mat,24,n,lambda u,v:lower_lip(u,a+(b-a)*v))
    section('J',0,0,156.1)
