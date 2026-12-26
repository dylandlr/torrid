"""Offline audit for the December Windows build. Run after the packaged checks.
Only reads receipts, asset headers, test logs, the staged manifest and archive.
"""
from decimal import Decimal
import hashlib, json, re, struct, wave, zipfile
from movies import ROOT, frame_count

def need(value,why):
    if not value: raise ValueError(why)

def source(name):
    return (ROOT/name).read_text(encoding='utf-8-sig',errors='replace')

def run(runtime_only=False):
    result=[]
    def passed(note):
        print('PASS',note,flush=True)
        result.append(note)
    from test_cast import check
    check()
    nodes={}
    for name in ('story','quay','undercroft','wards','neighbors','upstairs','waterfront','shops'):
        subset=json.loads(source('Content/Story/'+name+'.json'))['nodes']
        need(not nodes.keys() & subset.keys(),'Duplicate story IDs')
        nodes.update(subset)
    variants={k:n['ending'] for k,n in nodes.items() if n.get('ending')}
    choices=[c for n in nodes.values() for c in n['choices']]
    need((len(nodes),len(choices),len(variants),len(set(variants.values())))==(435,1065,12,7),'Story inventory')
    streets=json.loads(source('Content/Models/Streets.json'))
    lifts={'@room'+r['id'][4:] for r in streets['upper']+streets['passages'] if r['home']!=99}|{'@room%02d_0'%b['home'] for b in streets['landings']}
    need(len(lifts)==39 and {c['to'] for c in choices if c['to'].startswith('@room')}==lifts,'Lift choices')
    need(all(c['to'] in nodes or c['to'] in lifts or c['to'] in ('','@deck','@down','@up','@market','@court') for c in choices),'Broken link')
    passed('435 story nodes, 1065 authored choices, seven ending titles and 12 written variants. The seed choice is added at runtime.')
    manifest=source('Builds/Windows/Manifest_UFSFiles_Win64.txt').replace('\\','/').casefold()
    for folder in ('Film','Models','Story','AudioSource'):
        for f in (ROOT/'Content'/folder).glob('*'):
            if f.is_file():
                need(f.relative_to(ROOT).as_posix().casefold() in manifest,'Not staged '+f.name)
    for actor in ('Iona','Sef','Mara','Keeper'):
        path=ROOT/'Content/Models'/(actor+'.tide')
        with path.open('rb') as f:
            magic,n,_,height=struct.unpack('<4siif',f.read(16))
            vertices=f.read(n*32)
        layer=path.with_suffix('.face').read_bytes()
        need(magic==b'FIG1' and len(layer)==12*n,actor+' vertex correspondence')
        facial=garment=0
        for i,(u,v,w) in enumerate(struct.iter_unpack('<3f',layer)):
            need(0<=w<=1 and (w==0 or (0<u<1 and 0<v<1)),actor+' UV range')
            if w>.7:
                x,y,z=struct.unpack_from('<3f',vertices,i*32)
                need(x<0,actor+' projected onto back')
                if z/height>.83: facial+=1
                else: garment+=1
        need(facial>50 and garment>50,actor+' missing detail')
    passed('Four fitted portrait and garment layers matched the indexed meshes and passed coverage and UV checks.')
    audio=list((ROOT/'Content/AudioSource').glob('*.wav'))
    voiced={f.stem[3:] for f in audio if f.stem.startswith('VO_')}
    need(voiced=={i for i,n in nodes.items() if i.startswith(('neighbor','dockhand')) or n['speaker'] in ('Iona','Mara','Sef','Keeper')},'Casting mismatch')
    need(len([f for f in audio if f.stem.startswith('Trial')])==5,'Missing bell cast')
    need(len([f for f in audio if f.stem.startswith('Walk')])==48,'Missing resident cues')
    duration=0
    for f in audio:
        with wave.open(str(f),'rb') as w:
            need((w.getnchannels(),w.getframerate(),w.getsampwidth())==(2,44100,2),f.name)
            need(w.getnframes()*4+44==f.stat().st_size,f.name)
            if f.stem.startswith('VO_'): duration+=w.getnframes()/44100
    passed(f'{len(audio)} staged stereo PCM files, including {len(voiced)} voiced lines lasting {duration:.2f} seconds.')
    shots=set(json.loads(source('Art/Shots.json')))
    need(len(shots)==15,'Film inventory')
    for k in shots:
        with (ROOT/'Content/Film'/(k+'.reel')).open('rb') as f:
            need(frame_count(f)==192,k)
    jobs=json.loads(source('Art/Usage.json'))['requests']
    need(len(jobs)==len({j['request_id'] for j in jobs})==63,'Receipt count')
    need(sum(Decimal(j['usd']) for j in jobs)==50,'Cost mismatch')
    passed('63 distinct fal receipts totaling USD 50.00. This offline check uses the saved billing reconciliation.')
    staged=ROOT/'Builds/Windows/Torrid/Binaries/Win64/Torrid.exe'
    region=ROOT/'Saved/Logs/BoroughTour.log'
    runlog=region.read_text(errors='replace')
    need(region.stat().st_mtime>=staged.stat().st_mtime and all(tag in runlog for tag in
        ['TORRID REGION PASS','TORRID REGION 24 cooked material maps','TORRID REGION four caches',
         'TORRID REGION circuit','TORRID REGION checked','TORRID REGION cab','TORRID REGION restored']),
         'Greater Vey tour missing or incomplete')
    need(not re.search(r'TORRID .* FAIL|: Error:|Fatal error|Ensure condition failed',runlog),'Greater Vey runtime error')
    values=re.findall(r'TORRID MATERIAL (\w+) (\d+)x(\d+)',runlog)
    need(len(set(n for n,_,_ in values))==24 and all(min(int(w),int(h))>=1024 for _,w,h in values),'Borough texture map resolution')
    photos=ROOT/'Saved/TorridQA-Borough/Saved/Screenshots'
    for view in ('Kettle Tram Portico Lobby Tenants Lane Narrows Yard Orchard Hospital SteamCab Trade MarketTrade '
                 'ShopHall MarketHall ShopFloor MarketFloor WaterGate Sewer NightMarket Bunker SaltMine PearClaim Eighteen SaltApron').split():
        shot=photos/(view+'.png')
        need(shot.stat().st_mtime>=staged.stat().st_mtime and shot.stat().st_size>30000,'Regional photograph missing '+view)
    for label in ['Borough.cpp','BoroughBelow.inl','BoroughLetters.inl','BoroughRooms.inl','BoroughVisit.inl','BoroughFacades.inl']:
        need((ROOT/'Source/Torrid'/label).stat().st_mtime<=staged.stat().st_mtime,label+' newer than runtime')
    passed('Greater Vey tram, cab, street circuit, upper floor, two shops, four underground walks and verdict reload.')
    checks={'Bell':['TORRID KIT 62664','TORRID BELL PASS defeat=1 heal=1 dew=1 gear=1 win=1 seal=1 entry=1 retry=1 bonus=1 noTarget=1 still=1 pause=1 toll=1 slip=1 cleanup=1'],
        'Play':['PLAY PASS','aim=quay'],'Files':['FILES PASS'],'Album':['ALBUM PASS count=4'],
        'Archive':['ARCHIVE PASS'],'Alarm':['ALARM PASS'],'Copper':['COPPER PASS'],
        'VaultEnd':['SPAN PASS','ROOTS PASS'],'Mercy':['DECK PASS','Another Childhood'],
        'End':['RESTORE PASS','White Linen'],'Movie':['REEL City presenting'],
        'Festival':['FESTIVAL complete 15'],'Letter':['TEST Letter state=6'],
        'Title':['TEST Title state=0'],'Walk':['TEST Walk state=1'],'Finder':['ALBUM PASS']}
    more={'Origin':2,'Settings':8,'Iona':2,'Book':3,'Seed':3,'Lens':7,
          'Deck':1,'Character':2,'Vault':1,'Sanctum':1,'Gate':1,'Crossing':1,
          'VaultBook':3,'Quay':1,'Market':1,'Airship':1,'QuayBook':3}
    for name in ('Actor','Mara','Sef','KeeperFace','Gallery','Detail','Vista','Pump','Pool'):
        more[name]=1
    for k,state in more.items(): checks[k]=[f'TEST {k} state={state}']
    for view in 'WardPeople,WardFollow,WardWork,Neighbor,Wards,Residents,Infirmary,StreetMap,Avenue,WardEast,WardEntry,WardDye,WardWest,WardBook,CourtYard,WardHall'.split(','):
        checks[view]=['TORRID WARDS PASS houses=18','TORRID DISTRICT Models/Citizens.tide 931520','TORRID DISTRICT Models/Streets.tide 2718267']
    checks['StreetMap'].append('TORRID PATHS PASS 361 pairs')
    checks['Neighbor'].append('TORRID PEOPLE PASS')
    for view in ['WardPeople','WardFollow']:
        checks[view].extend(['TORRID DUTIES PASS','TORRID ROUNDS loaded 22 residents','TORRID SCHEDULE 95 stops 18 interiors'])
    water=ROOT/'Saved/Logs/WaterTour.log'
    data=water.read_text(errors='replace')
    need(water.stat().st_mtime>=staged.stat().st_mtime and 'TORRID WATER PASS 6 bridges 6 islands 6 speakers 5 signatures 2 rulings' in data,'Waterfront tour missing')
    for prefix,num in [('Bridge',6),('Island',6),('Canal',8),('IslandCast',6)]:
        for i in range(num):
            p=ROOT/'Saved/TorridQA-Waterfront/Saved/Screenshots'/f'{prefix}{i:02}.png'
            need(p.stat().st_mtime>=staged.stat().st_mtime and p.stat().st_size>50000,'Waterfront image '+p.name)
    passed('Six bridge traversals, six waterfront districts, six conversations, five signatures and two civic rulings.')
    for test,tag in [('DriverTour','TORRID DRIVER PASS 6 cars 3 boats'),('CityTour','TORRID COUNTERS PASS 24 returns 6 cases')]:
        log=ROOT/'Saved/Logs'/(test+'.log')
        report=log.read_text(errors='replace')
        need(log.stat().st_mtime>=staged.stat().st_mtime and tag in report,test+' missing')
        need('TORRID HARBOUR 22 circuits 146 stops 17 meetings' in report and not re.search(r'TORRID .* FAIL|: Error:|Fatal error|Ensure condition failed',report),'Harbour validation failed')
        passed(tag)
    need(len(checks)==58,'Unexpected coverage')
    for suite,folder,name,count,tag in [('PortraitSeries','Portraits','Portrait',26,'PORTRAITS'),('Frontages','Frontages','Front',18,'FRONTAGES'),('UpperTour','Upstairs','Loft',19,'UPPER')]:
        p=ROOT/'Saved/Logs'/(suite+'.log')
        data=p.read_text(errors='replace')
        need(p.stat().st_mtime>=staged.stat().st_mtime and f'TORRID {tag} PASS {count}' in data,'Missing series '+suite)
        need(p.stat().st_mtime>=(ROOT/'Content/Models/Streets.tide').stat().st_mtime,'Stale city photographs')
        if tag=='UPPER':
            need('14 lifts 12 verdicts 3 trials' in data and data.count('TORRID UPPER ROOM ')==19,'Upper floor inventory')
        need(data.count('TORRID fitted corneas')==4 and 'cornea registration skipped' not in data,'Incomplete registration')
        for i in range(count):
            path=ROOT/('Saved/TorridQA-'+folder)/'Saved/Screenshots'/f'{name}{i:02}.png'
            need(path.stat().st_mtime>=staged.stat().st_mtime and path.stat().st_size>50000,'Stale or missing '+path.name)
        passed(f'{count} views in {suite}, with all four principal eye pairs registered')
    for name,tags in checks.items():
        p=ROOT/'Saved/Logs'/('Check-'+name+'.log')
        data=p.read_text(errors='replace')
        need(p.stat().st_mtime>=staged.stat().st_mtime,'Stale log '+name)
        need('TORRID COURT 2055560' in data and 'TORRID READY 435' in data,name+' wrong scene')
        need(not re.search(r'Using atlas only|TORRID .* FAIL|Fatal error|Ensure condition failed|TORRID REEL (invalid|decode failed)',data),name)
        for tag in tags: need(tag in data,name+' missing '+tag)
        need('TORRID PERFORMANCE 210 speech tracks' in data,name+' missing gestures')
        for actor in ('Iona','Sef','Mara','Keeper'):
            need(f'TORRID JOINTS {actor} 32' in data,name+' missing rig '+actor)
        png=ROOT/'Previews'/(name+'.png')
        with png.open('rb') as f:
            need(struct.unpack_from('>II',f.read(24),16)==(1920,1080),'Capture dimensions '+name)
        if name=='Festival':
            labels=re.findall(r'TORRID REEL (\w+) presenting 192 frames',data)
            need(len(labels)==15 and set(labels)==shots,'Film coverage')
    for ward in ('WardPeople','WardFollow','WardWork','Neighbor','Wards','Residents','Infirmary','StreetMap','Avenue','WardEast','WardEntry','WardDye','WardWest','WardBook','CourtYard','WardHall'):
        need((ROOT/'Saved/Logs'/('Check-'+ward+'.log')).stat().st_mtime>=(ROOT/'Content/Models/Streets.tide').stat().st_mtime,ward+' predates the current mesh')
    passed('58 packaged runtime scenarios at 1920 x 1080. This includes saves, simulated input, album, archive, market, ferry and cistern routes.')
    passed('22 trade timetables, 95 stops in 18 buildings, 48 work and footfall cues. Tracking tests sampled all 22 paths.')
    passed('All 361 combinations of lift and record desks have obstacle-free routes. All 22 resident dialogue entry and exit checks passed.')
    passed('All 15 local 192-frame reels opened in Unreal and completed the sequential playback check.')
    for phase,count in [('Streets',4),('Start',47),('StreetsKept',1),('Finish',40),('Guard',4),('Meet',7),('Directory',17),('City',186)]:
        path=ROOT/f'Saved/Logs/Journey-{phase}.log'
        data=path.read_text(errors='replace')
        need(path.stat().st_mtime>=staged.stat().st_mtime and 'TORRID JOURNEY PASS '+phase in data,phase+' incomplete')
        need(not re.search(r'TORRID JOURNEY FAIL|Fatal error|Ensure condition failed|Torrid audio could not load|: Error:',data),phase+' errors')
        need([int(n) for n in re.findall(r'TORRID STEP '+phase+r' (\d+) ',data)]==list(range(count)),phase+' sequence')
        if phase=='Start': need('bell=1 kills=9' in data,'Input combat win')
        if phase=='Finish': need('node=white' in data or 'state=6' in data,'Input ending')
    passed('Six isolated input runs validated combat, settings, cold resume, navigation, the ending archive and unreadable-slot protection, resident interaction, following and restoring a worker, 18 interiors and all district records.')
    for name,width,height in [('Iona',1280,720),('Origin',1024,768),('Walk',2560,1080),('Settings',2560,1440)]:
        path=ROOT/f'Previews/{name}-{width}.png'
        with path.open('rb') as f:
            need(struct.unpack_from('>II',f.read(24),16)==(width,height),name+' aspect')
        need(path.stat().st_mtime>=staged.stat().st_mtime,'Stale aspect '+name)
    passed('Four alternate resolutions, including 4:3 and ultrawide.')
    if runtime_only: return result
    archive=ROOT/'Builds/Torrid-Windows.zip'
    with archive.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    need(digest==archive.with_suffix('.sha256').read_text().split()[0],'ZIP hash')
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        with z.open('Torrid/Torrid/Binaries/Win64/Torrid.exe') as a, staged.open('rb') as b:
            need(hashlib.file_digest(a,'sha256').digest()==hashlib.file_digest(b,'sha256').digest(),'Archived executable differs from tested build')
        need(all('Torrid/'+s in names for s in ['Torrid.exe','FieldGuide.html','Credits.md','Start.txt','Vey.html','Vey.md','Atlas.html','Islands.html','GreaterVey.html']),'Incomplete archive')
        need(not any('/Saved/' in n or '.env' in n or n.endswith(('.sav','.log','.py')) for n in names),'Development data in archive')
        need(z.read('Torrid/FieldGuide.html')==(ROOT/'Docs/FieldGuide.html').read_bytes(),'Guide mismatch')
        for doc in ('FieldGuide.md','Vey.html','Vey.md','Atlas.html','Islands.html','Credits.md','Start.txt'):
            need(z.read('Torrid/'+doc)==(ROOT/'Docs'/doc).read_bytes(),'Stale '+doc)
        for k in ('pak','ucas','utoc'):
            rel='Torrid/Content/Paks/Torrid-Windows.'+k
            with z.open('Torrid/'+rel) as a, (ROOT/'Builds/Windows'/rel).open('rb') as b:
                need(hashlib.file_digest(a,'sha256').digest()==hashlib.file_digest(b,'sha256').digest(),'Mismatched package '+k)
    clean=ROOT/'Saved/Logs/Portable.log'
    need(clean.stat().st_mtime>=archive.stat().st_mtime and 'TORRID COPPER PASS' in clean.read_text(errors='replace'),'Portable smoke test missing')
    greater=ROOT/'Saved/Logs/PortableRegion.log'
    need(greater.stat().st_mtime>=archive.stat().st_mtime and 'TORRID REGION PASS' in greater.read_text(errors='replace'),'Portable region test missing')
    street=ROOT/'Saved/Logs/PortableWards.log'
    need(street.stat().st_mtime>=archive.stat().st_mtime and 'TORRID PATHS PASS 361 pairs' in street.read_text(errors='replace'),'Archive route test missing')
    directory=ROOT/'Saved/Logs/PortablePeople.log'
    need(directory.stat().st_mtime>=archive.stat().st_mtime and 'TORRID DUTIES PASS' in directory.read_text(errors='replace'),'Archive directory test missing')
    upper=ROOT/'Saved/Logs/PortableUpstairs.log'
    need(upper.stat().st_mtime>=archive.stat().st_mtime and 'TORRID UPPER PASS 19 rooms 14 lifts 12 verdicts 3 trials' in upper.read_text(errors='replace'),'Portable upstairs test missing')
    waterfront=ROOT/'Saved/Logs/PortableWater.log'
    need(waterfront.stat().st_mtime>=archive.stat().st_mtime and 'TORRID WATER PASS 6 bridges 6 islands 6 speakers 5 signatures 2 rulings' in waterfront.read_text(errors='replace'),'Portable ferry test missing')
    passed(f'ZIP hash matches, {len(names)} files, no saves or environment files. Small Change, the directory, all 361 street routes, the upstairs and the ferry passed in the temporary installation.')
    for name,tag in [('DriverTour','TORRID DRIVER PASS'),('CityTour','TORRID COUNTERS PASS')]:
        log=ROOT/'Saved/Logs'/('Portable'+name+'.log')
        need(log.stat().st_mtime>=archive.stat().st_mtime and tag in log.read_text(errors='replace'),'Missing portable '+name)
    passed('Portable vehicle, shop and crew tests passed.')
    print('SHA-256',digest)
    return result

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--runtime-only',action='store_true',help='Check runtime before publishing a new archive')
    run(parser.parse_args().runtime_only)
