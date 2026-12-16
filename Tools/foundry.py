"""Build the production register and next-credit queue. Offline by design.
No service imports, no secret loading, no network submissions and no local receipts.
"""
from pathlib import Path
import json, csv, hashlib, re
from collections import Counter
from decimal import Decimal, ROUND_CEILING
import argparse
from io import StringIO

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'Art'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def local(p):
    path=(ROOT/p).resolve()
    assert path.is_relative_to(ROOT) and path.is_file(),p
    return path

STYLE=("Original Torrid, the city of Vey. A parched salt basin under hard pale sun. Close-cut stone, fine brass bearing edges, "
       "dark peacock enamel, vermilion cloth, dry burnt umber, worn bone-white ceramic. Warm rake and cool fill. "
       "Let broad broken brush marks follow the planes while the nearest touch surfaces stay sharply drawn. "
       "Pressure, paper and calibrated springs carry information. Give every attachment a job. "
       "A little salt grows only where water has escaped. Keep shadows legible. "
       "No modern screens, plastic, glowing circuitry, ornamental gear scatter, unrelated runes, logos or lettering.")
HANDS=("One adult municipal worker, left and right hands in their natural proportions. Short unpolished nails, flat right thumbnail, "
       "subtle creases and worn pads, clean thumb web, left dark indigo cuff with two tally seams and a small brass bezel around a pearwood splinter. "
       "The left palm carries a single wet line. Weighty sleeve and a pressed edge at the wrist. Preserve handedness, skin continuity, age and scale. "
       "Use the rig for framing and logic only. Recover real anatomy and skin detail from observation.")
CRICK=("Crick is a crooked knee-high pressure inspector. Two large felt tyres, one trailing roller, a repaired salt-white kettle with "
       "a peacock base and an off-centre handle, one glass eye, a single brass listening spoon, an eighteen-step dial, and a pearwood shim. "
       "Stance low to the left. Never add humanoid eyes, a second arm or ornamental wheels.")
# Frame identities are immutable. A paid request later must map each role to a
# real approved reference. The paths here are local production records only.
def gather():
    rows=[]
    for path in ['CityKits','Clockworks','PlayerKits']:
        group=read(ART/(path+'.csv'))
        for r in group:
            assert len(r)==9 and all(v and v.strip() for v in r.values()),r
            assert re.fullmatch('[A-Z0-9_]+',r['id']) and r['priority'] in ('P0','P1','P2','P3')
            assert r['method'] in ('generate','procedural','model')
            local(r['source'])
            r['family']=path
        rows+=group
    ids={r['id']:r for r in rows}
    assert len(ids)==len(rows) and all(f'ST_{i:02}' in ids for i in range(1,33))
    clips=read(ART/'FirstPersonClips.csv')
    assert len(set(c['clip_id'] for c in clips))==len(clips)
    assert all(0<=int(c['accent_ms'])<=int(c['duration_ms']) for c in clips)
    return rows,ids,clips

def references():
    cut=load(ART/'Reference/Cut.json')
    assert sha(local('Previews/'+cut['source']))==cut['sha256']
    refs={}
    for f in cut['frames']:
        p='Art/Reference/'+f['code']+'.jpg'
        assert sha(local(p))==f['sha256']
        refs[f['code']]=dict(path=p,sha256=f['sha256'],role=f['role'],frame=f['frame'])
    for code,name,role in [
            ('hands','HandsRig','pose proxy only'),('crick','Crick','machine identity'),
            ('shop','AshStairs','modular geometry'),('alley','GreaterVey','live game layout'),
            ('cave','NamelessMarket','live game layout'),('sun','SaltApron','live game layout')]:
        p='Previews/'+name+'.jpg'
        refs[code]=dict(path=p,sha256=sha(local(p)),role=role)
    return refs
def make_queue(ids,refs):
    queue=[]
    def job(key,item,kind,anchors,shot,check,depends=(),optional=False,priority=None):
        assert item in ids
        refs_used=[dict(id=k,**refs[k]) for k in anchors.split()]
        queue.append(dict(id=key,asset=item,priority=priority or ids[item]['priority'],kind=kind,
            depends=list(depends),optional=optional,references=refs_used,
            prompt=shot,accept=check,price=None,endpoint=None,state='planned'))
    job('A01','FP_01','reference','hands mantle',STYLE+' '+HANDS+
        ' One still life study from the wearer’s eye. Left palm up, right index floating over a single dark seed. '
        'Both wrists and all visible digits readable, palms distinct. Observe how tendons, creases and nail beds change as the index extends. No face.',
        'Five anatomically possible digits on each hand, intact web, one left bezel, seed contact legible, reveal the same two arms as the rig.')
    job('A02','FP_01','turnaround','mantle',STYLE+' '+HANDS+
        ' From the accepted hand study, draw one coherent sheet of the same pair in neutral light. Dorsal, palmar and ulnar views at a common scale, '
        'fingers slightly apart with soft flex. Include the cuff ends. No labels or shadows across the silhouettes.',
        'Compare landmarks to A01, count digits, check handedness and wrist depth. Reject drift before modelling.',('A01',))
    job('A03','FP_07','reference','mantle cloth',STYLE+' '+HANDS+
        ' Costume study, one rolled clerk cuff turned inside out beside its pearwood inset. Show where the stitched band passes beneath the low brass clasp. '
        'Clear seam on the inside and rubbing only on the underside of the wrist, no hand or lettering.',
        'Cuff can be made from cloth, clears the wrist cage and keeps the existing two seams and bezel.',('A01',),True)
    job('A04','FC_07','look study','shop alley cloth',STYLE+
        ' One image at a pedestrian’s eye, 35 mm. Looking obliquely up Ash Stairs at the weighing shop. '
        'Lock the shop opening, corner of the raised curb and two upper sills to the supplied geometry. '
        'Vary the long blade boards, canvas valances, home laundry screens and overhead pressure lines on neighbouring fronts. '
        'Conflicting signs of occupancy, quiet summer haze on stacked houses, six flights visible. Leave all type fields blank.',
        'Project onto the actual shop outline. No changes to the door clear zone, lane width or staging. Neighboring upper homes read separately.')
    job('A05','CLK_SHELL','reference','crick bird glass',STYLE+' '+CRICK+
        ' Three-quarter inspection study of the same removable shell, shoulder joint blanked, eye bezel and handle detached. '
        'Keep the crescent chip at the rim and three generations of narrow staple repair in the white enamel. No stand. '
        'Only consider if the current local shell cannot carry the final surface finish.',
        'Compare with local Crick. Match removable collar, pale shoulder and chip side. Reject a solid interior or built-in limbs.',(),True)
    job('A06','EI_06','look study','cave porcelain',STYLE+
        ' A single low-lit unlicensed ration counter, eighteen cup-shaped holes punched into sheet metal catching light from a service bulb. '
        'Heavy cloth gives way to an open void below the counter. The counter has two separate evidence positions and an exit lit by an amber lamp. '
        'Look from one step inside. No crowds or new doorways.',
        'Preserve counter and escape path. Rebuild exact hole count and all paper labels locally. Read brass and enamel in low light.',(),True)
    job('A07','CAST_02','reference','mantle',STYLE+
        ' A single adult salt-account runner in their sixties. Lean jaw, soft folds, windward copper-brown cheek, early white at the right temple, '
        'padded carry strap over a bleached umber shirt. Resting, looking at the weight of an empty bowl. Neutral eye-level character study. '
        'This is a new resident. The reference supplies brushwork and cloth weight only.',
        'Original face, readable age, credible sun exposure. No resemblance to a principal. Match coat and ledger contact.',(),False,'P1')
    job('A08','CLK_BLISTER','reference','porcelain sun',STYLE+
        ' A hand-width mineral hollow left by three tiny vanished pear roots. One accidental split has the profile of a knuckle. '
        'One dry halite specimen, neutral grazing side light, one occluded chip where a root turns. No glow, text, imposed symbol or figurine.',
        'Resembles a naturally broken inclusion without context. Branching scar must fit the same washer seen in the city.',(),False,'P2')
    # Exact project-specific prompts for difficult organic and ornamental shapes.
    source={
      'AS_05':('bird escapement','Flatten the back to a mounting plane. Show negative space between folded pinions. No clock face or entire bird.'),
      'ST_23':('cloth','One curled desiccated river fish, scaly skin, closed gill plates, clean and intact, all fins clear of the ground. No stall.'),
      'NM_06':('porcelain glass','Isolate the ceramic body and its ear handle with open gap. Show staggered stitch holes, no loose staples. Paint the mend line into its glaze.'),
      'SA_02':('sun','Three natural wind facets, wide footing, pitting on the lee side and only one shallow salt shelf. No floating fragments.'),
      'VG_01':('sun','Desert bush skeleton only, trunk and six major branches with true open forks and exposed roots. Foliage is added locally.'),
      'PC_04':('sun','One fossilised pear base in salt, buttress roots touching ground at three points. Broad empty cut for later marks. No lettering.'),
      'CLK_CHIME':('escapement','Cast shell with a worn rim, no striker or hanger attached. Keep the mouth open and pivot bed clean.'),
      'SP_07':('tram','One terre-cuite civic maquette, bowl and two hands integral, a rounded coat hem and stable kneeling feet. No surrounding architecture.'),
      'HQ_05':('glass bird','One rising finial, twin folded fins and a single curled outer arm, with open ironwork gaps and flat base. No aquarium gate.'),
      'HK_05':('porcelain','A dry salt fruit with a single stem and two shallow hollows. The cut flesh is crystalline. One object only.'),
      'CLK_MOULD':('sun escapement','A freestanding empty condenser mould with a pear fork left in negative space, no surrounding platform or pipes.'),
    }
    for i,(item,(anchors,extra)) in enumerate(source.items(),1):
        r=ids[item]
        job('S%02d'%i,item,'isolated study',anchors,STYLE+' '+r['part']+'. '+r['material'].capitalize()+'. '+extra+
           ' One object, complete silhouette with margin, slight top view, front three-quarter angle, diffuse neutral studio light, '
           'plain grey background, no shadows fused to the base. Keep any moving pieces off this sculpt.',
           r['fit']+'. Confirm silhouette, joint gaps, scale reference and rear mounting surface.')
    for item in [*source,'CLK_SHELL','CLK_BLISTER']:
        r=ids[item]
        primary=next(j for j in queue if j['asset']==item and j['kind'] in ('reference','isolated study'))
        job('G_'+item,item,'raw 3D','',
            'Reconstruct one mesh from the accepted isolated study. Preserve '+r['part'].lower()+'. '+r['fit']+
            '. '+r['variation']+'. Rebuild the hidden side and contact base in Blender. Use the image as visual input. '
            'This text is the artist handoff for image-only routes.',
            'Inspect the full turn, underside, open holes, thin wall stability and silhouette. Rebuild UVs and sockets. '+r['material']+'.',
            (primary['id'],),primary['optional'])
    assert {q['asset'] for q in queue if q['kind']=='raw 3D'}=={k for k,r in ids.items() if r['method']=='generate'}
    seen=set()
    for j in queue:
        assert j['id'] not in seen and set(j['depends'])<=seen
        seen.add(j['id'])
    return sorted(queue,key=lambda j:j['priority'])

def costed(rows,receipts,cap):
    """A conservative one-wave estimate, with no side effects. Round per job."""
    if not cap.is_finite() or cap<0 or cap.as_tuple().exponent < -2:raise ValueError('Use non-negative USD with at most two decimals')
    gross=int(cap*100)
    limit=gross*80//100
    available=limit
    if len({row['id'] for row in receipts})!=len(receipts):raise ValueError('Duplicate quote')
    meta={j['id']:j for j in rows}
    if set(r['id'] for r in receipts)-meta.keys():raise ValueError('Unknown job')
    refs={q['id']:q for q in receipts}
    def ok(jid):
        r=refs.get(jid,{})
        return r.get('accepted')=='yes' and bool(re.fullmatch(r'[0-9a-f]{64}',r.get('accepted_sha256','')))
    ready=[]
    if any(r.get('accepted','') not in ('no','yes','') for r in receipts):raise ValueError('Invalid approval')
    if any(r.get('accepted')=='yes' and not ok(r['id']) for r in receipts):raise ValueError('Approved parent needs a SHA-256')
    for j in rows:
        q=refs.get(j['id'],{})
        if ok(j['id']) or not all(ok(d) for d in j['depends']):continue
        if j['optional'] and q.get('include_optional')!='yes':continue
        # The first hand sheet and shop lighting study are separate review points.
        if j['id'] not in ('A01','A04') and (not ok('A01') or not ok('A04')):continue
        if j['priority']!='P0' and q.get('pilot_passed')!='yes':continue
        if not q.get('endpoint') or not q.get('max_usd') or not q.get('quote_basis'): continue
        amount=Decimal(q['max_usd'])
        if not amount.is_finite() or amount<=0:raise ValueError('Unknown or nonpositive quote')
        cents=int((amount*100).to_integral_value(rounding=ROUND_CEILING))
        if cents<=available:
            available-=cents
            ready.append(dict(id=j['id'],endpoint=q['endpoint'],ceiling_cents=cents))
    return dict(dry_run=True,cap_cents=gross,held_cents=gross-limit,ceiling_cents=limit-available,unassigned_cents=available,candidates=ready)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',action='store_true',help='Rebuild the brief and blank quote template from local sources')
    parser.add_argument('--quotes',type=Path,help='A separate completed CSV for a single prospective wave')
    parser.add_argument('--cap',type=Decimal,default=Decimal(0),help='New remaining USD for this wave only. Does not authorise purchases.')
    args=parser.parse_args()
    rows,ids,clips=gather()
    refs=references()
    jobs=make_queue(ids,refs)
    manifest=dict(version=1,default_cap_usd=0,spend_enabled=False,receipt_policy='Do not put credentials or receipts in this file.',
        style=STYLE,hands=HANDS,crick=CRICK,references=refs,
        counts=dict(parts=len(rows),clips=len(clips),method=dict(Counter(r['method'] for r in rows)),
             priority=dict(Counter(r['priority'] for r in rows)),planned=dict(Counter(j['kind'] for j in jobs))),
        jobs=jobs)
    if args.build:
        dump(ART/'Generation.json',manifest)
        with (ART/'QuoteTemplate.csv').open('w',newline='',encoding='utf-8') as f:
            o=csv.writer(f)
            o.writerow('id endpoint quote_basis max_usd accepted accepted_sha256 include_optional pilot_passed'.split())
            for j in jobs:o.writerow([j['id'],'','','','no','','no','no'])
    else:assert manifest==load(ART/'Generation.json'),'Brief or source changed. Rebuild after review.'
    print(json.dumps(manifest['counts']))
    report=costed(jobs,read(args.quotes) if args.quotes else [],args.cap)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()

