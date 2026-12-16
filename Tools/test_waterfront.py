"""Offline waterfront regression. Run python -B Tools/test_waterfront.py.

Read the same geometry, walk rectangles, story, VO and facial tracks as the
game. Distances below are Blender metres, with east before north. This checks
the authored walkways and scripted routes. Rendering and player input are
covered separately by Unreal's WaterTour.
"""
from itertools import permutations
import json
import math
from pathlib import Path
import struct
import wave
import zlib

import numpy as np
from scipy.ndimage import label

from ward_lines import prepare

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT/'Content'
# UpperRooms.cpp contracts the area and expands obstacles independently.
WALL_PAD, EDGE_PAD = .23, .24
PIERS = [(214 if i % 2 == 0 else 266, 34-34*(i//2)) for i in range(6)]
SKYWALKS = ((6, 1, 'The Night Shift'), (10, 5, 'Pear Walk'), (12, 8, 'The Short Hour'))
SIGNERS = (0, 1, 3, 4, 5)


def read(name):
    return json.loads((CONTENT/name).read_text(encoding='utf-8-sig'))


def geometry(file, requested):
    """Collect selected triangle positions and emission, checking packet framing."""
    sections, pivots, groups = set(), {}, {}
    with (CONTENT/'Models'/file).open('rb') as stream:
        magic, count = struct.unpack('<4si', stream.read(8))
        assert magic == b'VEY1' and 1 <= count <= 1200
        for _ in range(count):
            key, style, x, y, z, size, packed = struct.unpack('<16si3fii', stream.read(40))
            name = key.rstrip(b'\0').decode('ascii')
            assert 0 <= style < 9 and packed > 0 and 0 < size <= 128*1024**2 and size % 216 == 0, name
            assert (name, style) not in sections
            sections.add((name, style))
            raw = stream.read(packed)
            assert len(raw) == packed
            if name not in requested:
                continue
            pivot = (x, y, z)
            assert pivots.setdefault(name, pivot) == pivot
            assert np.isfinite(pivot).all()
            if name.startswith('Wds'):
                original = name.startswith(('WdsQuarter','WdsIsle','WdsPassages','WdsCanals'))
                assert pivot == ((35000,0,0) if original else (0,0,0)), (name, pivot)
            data = np.frombuffer(zlib.decompress(raw), '<f4').reshape(-1,3,18)
            assert data.nbytes == size and np.isfinite(data).all(), name
            verts = data[:, :, [1,0,2,13]]
            verts[:, :, :3] *= .01
            groups.setdefault(name, []).append(verts)
        assert not stream.read(1)
    assert set(groups) == requested, (file, requested-set(groups))
    return {name: np.concatenate(secs) for name, secs in groups.items()}


def actor_meshes():
    controls = ['T','H','E','M','Teeth','U','J','Job']
    controls += [side+part for side in 'LR' for part in ('Toe','A','B','D','F','L','U','W')]
    crew = geometry('Waterfolk.tide', {f'Bay{i}{part}' for i in range(6) for part in controls})
    for i in range(6):
        for part in ('H','T','Job'):
            v = crew[f'Bay{i}{part}'][:,:,:3].reshape(-1,3)
            assert len(v)>150 and (np.ptp(v,axis=0)>.01).all(), (i,part)
    print('PASS 6 dock workers and 144 separate animation controls.')


def segment(a,b,boxes,margin=WALL_PAD):
    """Segment vs. expanded boxes, including the start and end."""
    for box in boxes:
        enter, leave = 0., 1.
        for dim in (0,1):
            lo, hi = box[dim]-margin, box[dim+2]+margin
            d = b[dim]-a[dim]
            if abs(d)<1.e-8:
                if not lo < a[dim] < hi:
                    break
                continue
            u,v = (lo-a[dim])/d, (hi-a[dim])/d
            enter,leave = max(enter,min(u,v)), min(leave,max(u,v))
        else:
            assert enter>=leave, ('blocked segment',a,b,box)


def aisle(mesh,rect,z,where):
    """Check the packed geometry itself, including decorative obstructions."""
    x,y,u,v = rect
    low = mesh[:,:,:3].min(axis=1)
    high = mesh[:,:,:3].max(axis=1)
    overlap = ((low[:,0]<u) & (high[:,0]>x) & (low[:,1]<v) & (high[:,1]>y))
    intrusions = overlap & (low[:,2]<z+1.96) & (high[:,2]>z+.10)
    assert not intrusions.any(), (where,'blocked render mesh',mesh[intrusions][0])
    # Along the longer axis, require continuous backing beneath the joint
    # gaps between planks. The lowest bridge backing is 10.5 cm below zero.
    flat = overlap & (low[:,2]>z-.12) & (high[:,2]<z+.048) & (high[:,2]-low[:,2]<.001)
    assert flat.any(), (where,'missing deck')
    k = 0 if u-x > v-y else 1
    for offset in (.16,.50,.84):
        cross = rect[1-k]*(1-offset)+rect[3-k]*offset
        support = flat & (low[:,1-k] <= cross) & (high[:,1-k] >= cross)
        end = rect[k]
        for start,stop in sorted(zip(low[support,k],high[support,k])):
            assert start <= end+.035, (where,'deck gap',end,start)
            end = max(end, stop)
        assert end >= rect[k+2]-.035, (where,'short deck',end)


def skywalks(city,mesh):
    menus = read('Story/upstairs.json')['nodes']
    sky = [p for p in city['passages'] if p['level']==3]
    doors = {r['home']: r for r in sky}
    assert len(sky) == len(doors) == 6
    assert {v['home'] for v in city['landings']} >= set(doors)
    for south,north,label_ in SKYWALKS:
        for home,other,sign in ((south,north,1),(north,south,-1)):
            r,back = doors[home], doors[other]
            assert (r['id'],r['name'],r['other'],r['sign']) == (f'loft{home:02}_3',label_,other,sign)
            assert r['bounds']==back['bounds'] and r['z']==back['z']
            assert r['focus']==back['lift'] and r['lift']==back['focus']
            assert r['lights'] and r['lights']==back['lights']
            menu = menus[f'hoist{home:02}']['choices']
            assert menu[0]['to']==f'@room{home:02}_0' and menu[-2]['to']==f'@room{home:02}_3'
            assert not menu[-1]['to'] and all(not c.get('need') and not c.get('block') for c in menu)
            x0,y0,x1,y1 = r['bounds']
            x,y,z = (x0+x1)/2,(y0+y1)/2,r['z']
            assert x0+EDGE_PAD < x-1 < x+1 < x1-EDGE_PAD
            for a,b in ((home,-sign),(other,sign)):
                cx,cy = city['homes'][a]['center']
                assert abs(cx-x)<.01 and 7 < b*(cy-y)<8, (home,other,'wrong facades')
            assert math.isclose(r['spawn'][2],z+1.67)
            near = [x,r['focus'][1]-1.12*sign,z+1.67]
            segment(r['spawn'],near,r['walls'])
            for eye,target in ((r['spawn'],r['lift']),(near,r['focus'])):
                assert abs(eye[0]-x)<.01 and y0+EDGE_PAD < eye[1] < y1-EDGE_PAD
                assert .8<math.dist(eye,target)<1.45
                sources = mesh[mesh[:,:,3]>1,:3]
                assert np.linalg.norm(sources-target,axis=1).min() < .18, (home,'missing lift control')
            aisle(mesh,(x-1.01,y-2.21,x+1.01,y+2.21),z,label_)
    print('PASS three skywalks in both directions, with linked lift menus, decks and six lit controls.')


def walk_grid(room):
    x0,y0,x1,y1 = room['bounds']
    xs = np.arange(math.ceil((x0+EDGE_PAD)*10), math.floor((x1-EDGE_PAD)*10)+1)/10
    ys = np.arange(math.ceil((y0+EDGE_PAD)*10), math.floor((y1-EDGE_PAD)*10)+1)/10
    mask = np.ones((len(ys),len(xs)),dtype=bool)
    for x,y,u,v in room['walls']:
        assert x<u and y<v and np.isfinite([x,y,u,v]).all()
        mask[np.ix_((ys>y-WALL_PAD)&(ys<v+WALL_PAD),(xs>x-WALL_PAD)&(xs<u+WALL_PAD))] = False
    regions = label(mask)[0]

    def zone(p):
        x,y = p[:2]
        assert x0+EDGE_PAD<=x<=x1-EDGE_PAD and y0+EDGE_PAD<=y<=y1-EDGE_PAD, p
        return regions[round((y-ys[0])*10),round((x-xs[0])*10)]

    main = zone(room['spawn'])
    assert main>0 and zone(room['lift'])==zone(room['focus'])==main
    # Verify the water barriers too. Allow only the seven authored crossings.
    for y in ys:
        if min(abs(y-h) for h in (-34,0,34))>2.45:
            assert zone((240,y))==0, ('walkable canal',y)
    for x in xs:
        if min(abs(x-u) for u in (214,266))>2.45:
            assert zone((x,17))==zone((x,-17))==0, ('walkable canal',x)
    return lambda p: zone(p)==main, np.count_nonzero(regions==main)/100

def islands(city,meshes):
    survey = city['passages']
    assert len(survey)==7
    room = survey[-1]
    assert (room['id'],room['home'],room['level'])==('loft99_1',99,4)
    connected,area = walk_grid(room)
    walls = room['walls']
    # Validate each street marker and arrival point against the same flood fill
    # as the piers. A shop with a good local approach can still be cut off.
    assert len(walls)==360 and len(city['harbour'])==24
    for i,shop in enumerate(city['harbour']):
        x,y=shop['door'][:2]
        l,b,r,t=walls[336+i]
        assert shop['shop']==i and l<=x<=r and b<=y<=t,('wrong marker',i)
        assert connected(shop['return']),('isolated address',i)
        assert not connected(shop['door']),('missing collision',i)
    print('PASS all 24 business markers and street arrival points connected to the ferry.')
    lamps = np.array(room['lights'])
    assert lamps.shape[1]==8 and np.isfinite(lamps).all() and (lamps[:,6:]>0).all()
    for i,(x,y) in enumerate(PIERS):
        assert connected((x,y)), ('isolated pier',i)
        assert np.count_nonzero((abs(lamps[:,0]-x)<18)&(abs(lamps[:,1]-y)<12))>=6
        isle = meshes[f'WdsIsle{i}']
        aisle(isle,(x-20.86,y-1.83,x+20.86,y+1.83),0,('east-west',i))
        aisle(isle,(x-1.83,y-13.95,x+1.83,y+13.95),0,('north-south',i))
        for side in (-1,1):
            # Reach the ends of the cross streets and the workers on each
            # lateral route, including their maximum 61 cm sidestep.
            lane = 1.44*side
            segment((x-17,y+lane),(x+17,y+lane),walls,.36)
            segment((x+lane,y-11.7),(x+lane,y+11.7),walls,.36)
            for end in ((x+17*side,y),(x,y+11.7*side)):
                assert connected(end), ('cul-de-sac',i,end)
        p = isle[:,:,:3].reshape(-1,3)
        # A bridge can look walkable even with all furnishings omitted. Check
        # for actual walls, props and playable space in each quadrant.
        for s in (-1,1):
            for t in (-1,1):
                dx,dy = s*(p[:,0]-x),t*(p[:,1]-y)
                body = (dx>2.1)&(dy>2.1)&(dx<18)&(dy<12)&(p[:,2]>.10)&(p[:,2]<2.4)
                assert body.sum() > 100, ('empty quadrant',i,s,t)
                assert any(connected((x+s*k,y+t*j)) for k in range(5,16) for j in range(4,11)), (i,s,t)
    # Check both the five crossings used by WaterTour and the two not on
    # that itinerary. All seven have their own canal mesh and collision data.
    canals = meshes['WdsCanals']
    for a,b in ((0,1),(2,3),(4,5),(0,2),(1,3),(2,4),(3,5)):
        first,second = PIERS[a],PIERS[b]
        segment(first,second,walls,1.85)
        x,y = np.mean([first,second],axis=0)
        w,d = (4.97,1.85) if first[1]==second[1] else (1.85,2.99)
        aisle(canals,(x-w,y-d,x+w,y+d),0,(a,b))
    segment(room['spawn'],PIERS[0],walls)
    print(f'PASS 6 islands, 7 canal bridges, 12 clear avenues and {area:.2f} square metres connected.')


def transit(meshes):
    for group,n,lo,hi in (('Cab',6,[1.8,3.9,1.9],[2.5,4.6,2.6]),
                          ('Boat',3,[2.4,7.9,1.9],[3.,8.7,2.81]),
                          ('Fish',12,[.11,.75,.21],[.24,1.,.55])):
        for j in range(n):
            obj = meshes[f'Wds{group}{j}']
            size = np.ptp(obj[:,:,:3].reshape(-1,3),axis=0)
            assert (size>=lo).all() and (size<=hi).all(), (group,j,size)
            if group!='Fish':
                assert np.any(obj[:,:,3] > 1), (group,j,'missing lamps')
    print('PASS 6 steam cabs, 3 canal boats and 12 aquarium fish with independent pivots.')


def survey():
    city = read('Models/Streets.json')
    groups = {'WdsCanals','WdsPassages'}
    for prefix,n in [('Isle',6),('Cab',6),('Boat',3),('Fish',12)]:
        groups.update(f'Wds{prefix}{i}' for i in range(n))
    meshes = geometry('Streets.tide',groups)
    skywalks(city,meshes['WdsPassages'])
    islands(city,meshes)
    transit(meshes)
    check_clearance(meshes)
    rear_walls(city)

def check_clearance(meshes):
    """One full orbit of IslandTraffic, using the exported hull envelopes."""
    hulls = [meshes[f'WdsBoat{i}'][:,:,:3].reshape(-1,3) for i in range(3)]
    all_boats = np.concatenate(hulls)
    width,length,roof = np.max(np.abs(all_boats),axis=0)
    angle = np.linspace(0,math.tau,1441)[:,None]+np.arange(3)*2.0944
    # Centre line, with a unit vector in the direction of the tangent.
    east = 240.-2.10*np.cos(angle)
    north = 53.4*np.sin(angle)
    dx,dy = 2.10*np.sin(angle),53.4*np.cos(angle)
    scale = np.hypot(dx,dy)
    fx,fy = dx/scale,dy/scale
    # Cover the full pitch, roll and bob envelope, even though these peaks
    # occur at different phases in the game.
    pitch,roll = np.radians((1.4,2.41))
    extent = np.abs(fy)*(width+roof*roll)+np.abs(fx)*(length+roof*pitch)
    assert np.max((np.abs(east-240)+extent)[abs(north)<=48+length]) < 4.91
    # Separating axes of two oriented hulls. No time step may overlap.
    for i in range(3):
        j = (i+1)%3
        sx,sy = east[:,j]-east[:,i],north[:,j]-north[:,i]
        clear = np.zeros(len(sx),dtype=bool)
        for k in (i,j):
            for a,b in ((fx[:,k],fy[:,k]),(-fy[:,k],fx[:,k])):
                reach = sum(np.abs(a*fx[:,p]+b*fy[:,p])*(length+roof*pitch)
                            +np.abs(a*fy[:,p]-b*fx[:,p])*(width+roof*roll) for p in (i,j))
                clear |= np.abs(a*sx+b*sy) > reach
        assert clear.all(), ('hulls overlap',i,j)
    canals = meshes['WdsCanals'][:,:,:3]
    high,low = canals.max(axis=1),canals.min(axis=1)
    for centre in (-34,0,34):
        bridge = ((low[:,0]<244.4)&(high[:,0]>235.6)&(high[:,1]>centre-2.6)
                  &(low[:,1]<centre+2.6)&(high[:,2]>-1.5))
        underside = low[bridge,2].min()
        assert -3.24+.05+roof+length*pitch+width*roll < underside, ('bridge strike',centre)
    print('PASS canal lane, vessel separation and overhead clearance across 1,441 orbital samples.')


def rear_walls(city):
    """Check the neighbouring quarter packets too, in case an awning or
    fire escape has grown into a skywalk since its collision was authored.
    """
    for i in {r['home']//3 for r in city['passages'] if r['level']==3}:
        tag = f'WdsQuarter{i}'
        xyz = geometry('Streets.tide',{tag})[tag][:,:,:3]
        low,high = xyz.min(axis=1),xyz.max(axis=1)
        for bridge in city['passages']:
            if bridge['level']!=3 or bridge['home']//3!=i:
                continue
            x0,y0,x1,y1 = bridge['bounds']
            x,y,z = (x0+x1)/2,(y0+y1)/2,bridge['z']
            intrusion = ((low[:,0]<x+1.07)&(high[:,0]>x-1.07)
                         &(low[:,1]<y+2.25)&(high[:,1]>y-2.25)
                         &(low[:,2]<z+1.95)&(high[:,2]>z+.10))
            assert not intrusion.any(), (bridge['name'],tag,xyz[intrusion][0])

def voices(nodes):
    cast = read('../Art/IslandCast.json')
    motions = read('Story/articulation.json')
    assert (motions['fps'],motions['stride']) == (50,4)
    files = {p.stem[3:]: p for p in (CONTENT/'AudioSource').glob('VO_dockhand*.wav')}
    assert len(nodes) == 68 and set(nodes)==set(cast)==set(files)
    assert set(nodes)=={k for k in motions['lines'] if k.startswith('dockhand')}
    for key,row in nodes.items():
        i = int(key[8:10])
        who,style,speed,pitch,_,signature = prepare(key,row)
        ref = cast[key]
        assert who==(22+i if i<6 else i) and (style,speed,pitch,signature)==(
            ref['style'],ref['speed'],ref['pitch'],ref['hash']), key
        assert row['speaker']==ref['speaker']==nodes[key[:10]]['speaker'], key
        assert row['text'].strip()
        motion = np.array(motions['lines'][key]).reshape(-1,4)
        assert np.isfinite(motion).all() and np.all(motion>=[0,-1,0,0]) and (motion<=1).all(), key
        assert np.ptp(motion[:,0])>.02, (key,'no jaw movement')
        with wave.open(str(files[key])) as stream:
            assert stream.getparams()[:3]==(2,2,44100)
            seconds = stream.getnframes()/44100
            assert abs(seconds-ref['seconds'])<.001 and len(motion)==math.ceil(50*seconds)+1, key
            samples = np.frombuffer(stream.readframes(stream.getnframes()),'<i2').astype('i4')
            assert 8000 < np.abs(samples).max() < 32767 and len(samples)>44100, key
    # The two crew contacts have the same casting on their evening shifts.
    day = read('../Art/SixWardCast.json')
    for i in (6,7):
        original=day[f'neighbor{i:02}']
        lead=cast[f'dockhand{i:02}']
        for k in ['style','speed','pitch']:
            assert lead[k]==original[k],(i,k)
        assert lead['speaker'].split('/')[0]==original['speaker'].split('/')[0]
    print('PASS all 68 island lines, eight roles, current casting hashes, stereo recordings and jaw tracks.')


def petition(nodes):
    originals = {f'dockhand{i:02}{suffix}' for i in range(6)
                for suffix in (('','a','b','c') if i==2 else ('','a','b'))}
    assert originals<=set(nodes) and len({nodes[k]['speaker'] for k in originals})==6
    for k,node in nodes.items():
        for c in node['choices']:
            assert c['label'].strip() and (not c['to'] or c['to'] in nodes), (k,c)

    def choices(i,flags,part=''):
        key = f'dockhand{i:02}'
        raw = nodes[key+part]['choices']
        active = [c for c in raw if set(c.get('need',())) <= flags and flags.isdisjoint(c.get('block',()))]
        assert 1 <= len(active) <= 5 and len({c['to'] for c in active})==len(active)
        assert all(not c['to'] or c['to'].startswith(key) for c in active), (key,part)
        # WaterTour addresses dialogue by index. Optional conversations
        # may sit only between the last hearing choice and the leave action.
        original = [c for c in active if c['to'] in originals]
        assert active[:len(original)]==original and active[-1]['to']=='', (key,part)
        if part:
            assert len(active)==1
        acts = {c['to'][10:]: c for c in original+[active[-1]]}
        assert acts['']['set'] == [f'quaymet{i}']
        return acts

    def visit(i,flags,reply):
        # Match Choose(): marks persist as a set. Duplicate signatures never
        # advance the vote, and the clerk cannot contribute a signature.
        acts = choices(i,flags)
        assert reply in acts, (i,flags,reply)
        result = flags.union(acts[reply].get('set',()))
        if sum('island'+str(j) in result for j in SIGNERS)>=3:
            result.add('islandvote')
        if reply:
            answers = choices(i,result,reply)
            assert set(answers)=={''}
            result.update(answers['']['set'])
        return result

    for i in range(6):
        known = {f'quaymet{i}'}
        assert visit(i,set(),'')==known
        assert visit(i,set(),'a' if i==2 else 'b')==known

    hearings = attempts = 0
    sets = set()
    for count in range(6):
        for order in permutations(SIGNERS,count):
            attempts += 1
            sets.add(frozenset(order))
            flags = set()
            for i in order:
                assert set(choices(i,flags))=={'','a','b'}
                flags = visit(i,flags,'a')
                assert 'island'+str(i) in flags
                assert flags==visit(i,flags,'a')==visit(i,flags,'b')
            expected = {f'island{i}' for i in order}|{f'quaymet{i}' for i in order}
            eligible = count>=3
            if eligible:
                expected.add('islandvote')
            assert flags==expected, order
            assert set(choices(2,flags))==({'','a','b','c'} if eligible else {'','a'})
            # Leaving or asking for instructions never commits to a ruling.
            deferred = visit(2,flags,'')
            assert deferred==visit(2,flags,'a')==flags|{'quaymet2'}
            if not eligible:
                continue
            for reply,mark in (('b','depotbeds'),('c','depotwork')):
                decided = visit(2,deferred,reply)
                assert decided==deferred|{'depotopen',mark}, order
                # A later signature must not reopen the opposite ruling.
                for i in SIGNERS:
                    decided = visit(i,decided,'a')
                assert set(choices(2,decided))=={'',reply}
                assert visit(2,decided,reply)==decided
                hearings += 1
    assert len(sets)==32 and attempts==326 and hearings==600
    print('PASS all 32 signature subsets, 326 signing orders and 600 rulings with repeat visits.')


def check():
    survey()
    actor_meshes()
    nodes = read('Story/waterfront.json')['nodes']
    voices(nodes)
    petition(nodes)


if __name__=='__main__':
    check()
