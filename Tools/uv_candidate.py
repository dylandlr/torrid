"""Offline, read-only UV0 candidate study. Python + NumPy, no Blender or UE session.

python -B Tools/uv_candidate.py
python -B Tools/uv_candidate.py --json

No exporter calls. All proposals are section-local and in memory only.
Do not treat the numerical zero-collapse solution as a production conversion.
"""
import argparse
import json
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.deps'))
import numpy as np

CONTENT = ROOT / 'Content'
REFERENCE_AXIS = 2048.0
MAX_AUTHORED = .5         # Difference from integral translation, per axis
MAX_DISPLAY = 1.0         # Difference after binary16 sampling, per axis
MIN_RATIO, MAX_RATIO = .25, 4.0


def check_wrap():
    maps = sorted((CONTENT / 'Court').glob('*_2k.uasset'))
    if len(maps) < 24:
        raise ValueError('Expected at least 24 Court maps')
    for path in maps:
        payload = path.read_bytes()
        if b'TA_Wrap' not in payload or b'TA_Clamp' in payload or b'TA_Mirror' in payload:
            raise ValueError('Unverified repeat mode on ' + path.name)
    return len(maps)


def triangles(path):
    # Match Court::Load. No indexed UV0 edits on FIG1 character atlases.
    with path.open('rb') as f:
        magic, count = struct.unpack('<4si', f.read(8))
        if magic != b'VEY1' or not 1 <= count <= 1200:
            raise ValueError('Bad VEY1 header in ' + path.name)
        for _ in range(count):
            tag, style, x, y, z, size, packed = struct.unpack('<16si3fii', f.read(40))
            if not (0 <= style < 9 and 0 < size <= 128*1024**2 and size % 216 == 0 and packed > 0):
                raise ValueError('Malformed batch in ' + path.name)
            if not np.isfinite((x, y, z)).all():
                raise ValueError('Nonfinite pivot in ' + path.name)
            data = f.read(packed)
            if len(data) != packed:
                raise ValueError('Short block in ' + path.name)
            raw = zlib.decompress(data)
            if len(raw) != size:
                raise ValueError('Unpacked size mismatch in ' + path.name)
            src = np.frombuffer(raw, '<f4').reshape(-1, 3, 18)
            if not np.isfinite(src).all() or src.flags.writeable:
                raise ValueError('Invalid or mutable geometry')
            yield tag.rstrip(b'\0').decode('ascii'), style, src
        if f.read(1):
            raise ValueError('Trailing bytes in ' + path.name)


def det(q):
    a, b = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    return a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]


def q16(q):
    return q.astype('<f2').astype('<f4')


def center(q):
    # One common integer pair for each triangle, exactly as in _street_finish.
    return q - np.rint((q.min(1) + q.max(1))*.5)[:, None, :]


# For each coordinate try the nearest half and the other enclosing half.
# This is the smallest move within the tested set, not a global optimum.
BITS = ((np.arange(64)[:,None] >> np.arange(6)) & 1).astype(bool)[None,:,:]

def choose(q,sign):
    """Search all nearest/enclosing half-cell choices, with both endpoint signs checked."""
    if len(q)>2048:
        return np.concatenate([choose(q[i:i+2048],sign[i:i+2048]) for i in range(0,len(q),2048)])
    u=q.reshape(-1,6)
    half=u.astype('<f2')
    nearest=half.astype('<f4')
    opposite=np.sign(u-nearest).astype('<f2')*np.float16(65504.)
    other=np.nextafter(half,opposite).astype('<f4')
    other=np.where(nearest==u,nearest,other)
    midpoint=(nearest+other)*np.float32(.5)
    cross=np.where(q16(midpoint)==other,midpoint,np.nextafter(midpoint,other))
    assert np.array_equal(q16(cross),other)
    snapped=np.where(BITS,other[:,None,:],nearest[:,None,:])
    valid=(det(snapped.reshape(-1,3,2)).reshape(-1,64)*sign[:,None])>0
    if not valid.any(1).all():
        raise ValueError('No feasible binary16 bracket for this face')
    # Move to the first float32 on the alternative side of the rounding threshold.
    # If this changes UV handedness, try the exact bracket values for that mask.
    authored=np.where(BITS,cross[:,None,:],u[:,None,:])
    authored_sign=det(authored.reshape(-1,3,2).astype('<f8')).reshape(-1,64)*sign[:,None]
    # Use a valid exact half corner for the whole mask as the fallback.
    authored=np.where((authored_sign>0)[:,:,None],authored,snapped)
    delta=abs(authored-u[:,None,:])
    score=np.where(valid,delta.max(2),np.inf)
    shortlist=score==score.min(1,keepdims=True)
    winner=np.argmin(np.where(shortlist,delta.sum(2),np.inf),axis=1)
    return authored[np.arange(len(q)),winner].reshape(-1,3,2)

def phase(v):
    # Half-open [-.5, .5) avoids rounding a tiny negative residual up to 1.
    return v-np.floor(v.astype('<f8')+.5).astype('<f4')

def continuity(src,active,candidate):
    """Reject inconsistent copies, section by section, until no new splits appear.

    A key is a local position and previously identical wrapped, quantized UV0.
    Matching corners can be stricter than matching full edges. Independent
    section boundaries and close-but-unequal positions are deliberately omitted.
    """
    uv=src[:,:,9:11]
    q0=q16(uv)
    shift=phase(q16(candidate)-q0[active])
    changed=np.any(shift!=0,axis=2)
    if not changed.any():
        return np.ones(len(active),bool),0,0.
    # Canonicalize -0 before comparing bit patterns. Include every untouched
    # face in the search, but sort only keys referenced by a changed endpoint.
    def keys(xyz,sampled):
        a=np.concatenate([xyz,phase(sampled)],axis=-1)
        a[a==0]=0
        return np.ascontiguousarray(a).view('V20').reshape(-1)
    key=keys(src[:,:,:3],q0)
    unique=np.unique(key.reshape(-1,3)[active][changed])
    index=np.searchsorted(unique,key)
    positions=np.flatnonzero(index<len(unique))
    match=positions[unique[index[positions]]==key[positions]]
    gid=index[match]
    lookup=np.full(len(uv),len(active),dtype=np.int32)
    lookup[active]=np.arange(len(active))
    owners=lookup[match//3]
    shifts=np.concatenate([shift,np.zeros((1,3,2),'<f4')])[owners,match%3]
    keep=np.ones(len(active)+1,bool)
    keep[-1]=False
    span=0.
    rounds=0
    while True:
        changed_uv=np.where(keep[owners,None],shifts,0)
        low=np.full((len(unique),2),np.inf,'<f4')
        high=-low
        np.minimum.at(low,gid,changed_uv)
        np.maximum.at(high,gid,changed_uv)
        split=np.any(high!=low,axis=1)
        if rounds==0:
            at_risk=int(split.sum())
            span=float((high-low).max())
        if not split.any():break
        bad=(split[gid]&np.any(changed_uv!=0,axis=1))
        assert bad.any()
        keep[owners[bad]]=False
        rounds+=1
    return keep[:-1],at_risk,span

def islands(src,q0):
    # Join complete triangle rows using previously coincident sampled corners.
    # Safety first, even when unrelated shells only touch at a point.
    a=np.concatenate([src[:,:,:3],phase(q0)],axis=-1)
    a[a==0]=0
    key=np.ascontiguousarray(a).view('V20').reshape(-1)
    keys,corner=np.unique(key,return_inverse=True)
    corner=corner.ravel()
    n=len(src)
    labels=np.arange(n,dtype='int32')
    adjacent=np.full(len(keys),n,dtype='int32')
    while True:
        np.minimum.at(adjacent,corner,labels.repeat(3))
        nxt=adjacent[corner].reshape(-1,3).min(1)
        nxt=nxt[nxt]
        if np.array_equal(nxt,labels):break
        labels=nxt
    return labels

def cluster(src,uv,q0,ref,fail):
    """Prefer one pure integer translation for a connected set of faces."""
    labels=islands(src,q0)
    eligible=np.zeros(len(src),bool)
    eligible[labels[fail]]=True
    take=eligible[labels]
    ids=np.flatnonzero(take)
    roots=labels[ids]
    world=uv[ids]
    low=np.full((len(src),2),np.inf,'<f4')
    high=-low
    np.minimum.at(low,roots,world.min(1))
    np.maximum.at(high,roots,world.max(1))
    tile=np.rint((low[roots]+high[roots])*.5)
    target=world-tile[:,None,:]
    sampled=q16(target)
    ratio=det(sampled)/ref[ids]
    invalid=(abs(sampled-target).max((1,2))*REFERENCE_AXIS>MAX_DISPLAY)
    invalid|=(ratio<MIN_RATIO)|(ratio>MAX_RATIO)|(det(target.astype('<f8'))*ref[ids]<=0)
    invalid|=(abs(world.astype('<f8')-tile[:,None,:]-target).max((1,2))>5e-5)
    eligible[roots[invalid]]=False
    allowed=eligible[roots]
    idx=ids[allowed]
    shifted=target[allowed]
    if len(idx):
        keep,risks,span=continuity(src,idx,shifted)
        eligible[labels[idx[~keep]]]=False
        allowed=eligible[roots]
        idx=ids[allowed]
        shifted=target[allowed]
    return idx,shifted

def verify(src, rows, proposed, signed_area):
    """Only UV0 may change. Check both float32 authoring and sampled handedness."""
    if not len(rows):
        return
    before=src[rows]
    after=before.copy()
    after[:,:,9:11]=proposed
    for part in (slice(0,9),slice(11,None)):
        assert np.array_equal(before[:,:,part].view('<u4'),after[:,:,part].view('<u4'))
    expected=signed_area[rows]
    for q in (proposed.astype('<f8'), proposed, q16(proposed)):
        if not np.isfinite(q).all() or np.any(det(q)*expected<=0):
            raise ValueError('Handedness violation')
    # No silent per-corner wrap. The same whole offset applies to all corners.
    delta=before[:,:,9:11].astype('<f8')-proposed
    distance=np.abs(delta-np.rint(delta[:,:1])).max()*REFERENCE_AXIS
    if distance>MAX_AUTHORED:
        raise ValueError(f'UV0 movement beyond bound {distance}')



def precision(src, ref, high, stats):
    """Simulate UV0 and a scaled UV3 residual. No channel is added to the file."""
    uv = src[:, :, 9:11]
    scale = np.float32(65536)

    def restore(hi, tag):
        lo = q16((uv - hi) * scale)
        restored = hi + lo / scale
        area = det(restored)
        def track(metric, amount):
            k = tag + '_' + metric
            stats[k] = max(stats[k], float(amount))
        stats[tag + '_zero'] += int(np.sum(area == 0))
        stats[tag + '_flip'] += int(np.sum(area * ref < 0))
        track('sample_px', abs(uv - restored).max() * REFERENCE_AXIS)
        track('area_error', abs(1 - area/ref).max())
        track('peak_residue', abs(lo).max())
        return restored

    # Match source positions and the intended periodic UVs, independently of
    # continuity() which instead screens pairs already equal after sampling.
    data = np.concatenate([src[:, :, :3], phase(uv)], axis=-1)
    data[data == 0] = 0
    keys = np.ascontiguousarray(data).view('V20').reshape(-1)
    _, groups, count = np.unique(keys, return_inverse=True, return_counts=True)
    groups = groups.ravel()
    repeated = count[groups] > 1
    gid = groups[repeated]

    def compare(sampled, tag):
        err = phase(sampled - uv).reshape(-1, 2)[repeated]
        low = np.full((len(count), 2), np.inf, '<f4')
        upper = -low
        np.minimum.at(low, gid, err)
        np.maximum.at(upper, gid, err)
        discrepancy = upper > low
        stats[tag + '_source_splits'] += int(np.count_nonzero(discrepancy.any(1)))
        if discrepancy.any():
            k = tag + '_source_gap_px'
            stats[k] = max(stats[k], float((upper-low)[discrepancy].max() * REFERENCE_AXIS))
        return discrepancy

    compare(high, 'raw')
    discrepancy = compare(restore(high, 'split'), 'split')

    # A whole-number repeat can put the same endpoint into a different
    # binary16 exponent range. Use one power-of-two grid at such junctions.
    tied = high
    if discrepancy.any():
        largest = np.zeros((len(count), 2), '<f4')
        np.maximum.at(largest, groups, np.abs(uv.reshape(-1, 2)))
        step = np.spacing(largest.astype('<f2')).astype('<f4')
        spacing = step[groups].reshape(uv.shape)
        affected = discrepancy[groups].reshape(uv.shape)
        tied = np.where(affected, np.rint(uv / spacing) * spacing, high)
        if not np.array_equal(q16(tied), tied):
            raise ValueError('Shared UV0 high component not representable in binary16')
        stats['tied_components'] += int(np.count_nonzero(tied != high))
    compare(restore(tied, 'tied'), 'tied')


def audit(path):
    s={k:0 for k in (
        'sections triangles before_zero before_flip centered_zero centered_flip '
        'local_zero local_flip local_nudges local_risky_keys local_risky_faces '
        'local_area_rejects local_error_rejects coherent_shifted coherent_repaired '
        'guarded_repaired guarded_zero guarded_flip guarded_risky_keys '
        'style3_defects float32_defects style3_zero style3_flip split_zero split_flip '
        'raw_source_splits split_source_splits tied_source_splits tied_components '
        'tied_zero tied_flip'
    ).split()}
    for key in ('write_px','sample_px','nudge_sample_px','split_px','area_max',
                'split_sample_px','split_area_error','split_peak_residue',
                'raw_source_gap_px','split_source_gap_px','tied_source_gap_px',
                'tied_sample_px','tied_area_error','tied_peak_residue'):
        s[key]=0.
    s['area_min']=1.
    per_section=[]
    for name,style,src in triangles(path):
        s['sections']+=1
        s['triangles']+=len(src)
        uv=src[:,:,9:11]
        ref=det(uv.astype('<f8'))
        if (ref==0).any():
            raise ValueError(f'{name} has degenerate source UV0, needs a new unwrap')
        s['float32_defects']+=int(np.sum(det(uv)*ref<=0))
        old=q16(uv)
        precision(src,ref,old,s)
        a=det(old)
        s['before_zero']+=int(np.sum(a==0))
        s['before_flip']+=int(np.sum(a*ref<0))
        c=center(uv)
        b=det(q16(c))
        s['centered_zero']+=int(np.sum(b==0))
        s['centered_flip']+=int(np.sum(b*ref<0))
        fail=ref*a<=0
        idx=np.flatnonzero(fail)
        if not len(idx):
            continue
        per_section.append([name,style,len(idx)])
        if style==3:
            s['style3_defects']+=len(idx)
            s['style3_zero']+=int(np.sum(a==0))
            s['style3_flip']+=int(np.sum(a*ref<0))

        # Local numerical solution. Leave all originally sound faces alone.
        q=c[idx]
        sign=np.sign(ref[idx])
        bad=(b[idx]*sign<=0)
        local=q.copy()
        if bad.any():
            local[bad]=choose(q[bad],sign[bad])
        verify(src,idx,local,ref)
        h=q16(local)
        d=det(h)
        s['local_zero']+=int(np.sum(d==0))
        s['local_flip']+=int(np.sum(d*sign<0))
        s['local_nudges']+=int(bad.sum())
        tile=np.rint((uv[idx].min(1)+uv[idx].max(1))*.5)
        goal=uv[idx].astype('<f8')-tile[:,None,:]
        dx=abs(local-goal).max((1,2))*REFERENCE_AXIS
        dy=abs(h-goal).max((1,2))*REFERENCE_AXIS
        area=d/ref[idx]
        s['write_px']=max(s['write_px'],float(dx.max()))
        s['sample_px']=max(s['sample_px'],float(dy.max()))
        if bad.any():
            s['nudge_sample_px']=max(s['nudge_sample_px'],float(dy[bad].max()))
        s['area_min']=min(s['area_min'],float(area.min()))
        s['area_max']=max(s['area_max'],float(area.max()))
        safe_area=(area>=MIN_RATIO)&(area<=MAX_RATIO)
        safe_error=(dx<=MAX_AUTHORED)&(dy<=MAX_DISPLAY)
        s['local_area_rejects']+=int(np.sum(~safe_area))
        s['local_error_rejects']+=int(np.sum(~safe_error))
        keep,risk,span=continuity(src,idx,local)
        s['local_risky_keys']+=risk
        s['local_risky_faces']+=int(np.sum(~keep))
        s['split_px']=max(s['split_px'],span*REFERENCE_AXIS)

        # Guarded solution. If re-centring helps, first try to move an
        # entire connected island. Every member must pass the same tests.
        fixed=np.zeros(len(src),bool)
        dst=uv.copy()
        if (~bad).any():
            whole,moved=cluster(src,uv,old,ref,fail)
            dst[whole]=moved
            fixed[whole]=True
            s['coherent_shifted']+=len(whole)
            s['coherent_repaired']+=int(fail[whole].sum())
        eligible=~fixed[idx]&safe_area&safe_error
        if eligible.any():
            picks=idx[eligible]
            update=local[eligible]
            accept,_,_=continuity(src,picks,update)
            dst[picks[accept]]=update[accept]
            fixed[picks[accept]]=True
        selected=np.flatnonzero(fixed)
        verify(src,selected,dst[selected],ref)
        if len(selected):
            _,risk,_=continuity(src,selected,dst[selected])
            if risk:
                raise ValueError('Guarded candidate split a shared endpoint')
            s['guarded_risky_keys']+=risk
        final=det(q16(dst))
        s['guarded_repaired']+=int(np.sum(fail&fixed))
        s['guarded_zero']+=int(np.sum(final==0))
        s['guarded_flip']+=int(np.sum(final*ref<0))
    s['largest_defective_sections']=sorted(per_section,key=lambda r:-r[2])[:5]
    assert s['before_zero']+s['before_flip']==s['guarded_zero']+s['guarded_flip']+s['guarded_repaired']
    return s


def smoke():
    # A rectangle crossing tile boundaries retains its shared diagonal.
    corners=np.array([[180.7,-95.1],[180.7,-92.89],[182.38,-92.89],[182.38,-95.1]],'<f4')
    slab=corners[[[0,1,2],[0,2,3]]]
    both=center(slab)
    assert np.array_equal(both[0,[0,2]],both[1,[0,1]])
    assert np.max(abs(det(slab)-det(both)))<1e-5
    # A single moved endpoint must be rejected even if its other copy is untouched.
    src=np.zeros((2,3,18),'<f4')
    src[:,:,9:11]=slab
    src[:,:,:2]=slab
    split=slab[:1].copy()
    split[0,0,1]+=.125
    allowed,risk,_=continuity(src,np.array([0]),split)
    assert risk==1 and not allowed.any()
    # Both orientations inside one rounding cell, with a half-way tie.
    q=np.array([[[.33329,.33329],[.33330,.33329],[.33329,.33330]]],'<f4')
    q=np.concatenate([q,q[:,::-1]])
    assert np.all(det(q16(q))==0)
    signs=np.sign(det(q))
    repaired=choose(q,signs)
    assert (signs*det(repaired)>0).all() and (signs*det(q16(repaired))>0).all()
    assert abs(repaired-q).max()*REFERENCE_AXIS<=MAX_AUTHORED


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--json',action='store_true',help='Detailed measurements to stdout only')
    args=cli.parse_args()
    if not __debug__:
        raise RuntimeError('Use standard Python with assertions enabled')
    smoke()
    maps=check_wrap()
    report={'repeat_maps':maps, 'skipped_FIG1':[], 'VEY1':{}}
    if not args.json:
        print('Model      Triangles   Original    Centered   Local   Guarded   Hi+Lo   Tied   Risk keys')
        print('                         (collapsed/reversed in simulated half UV0)')
    for p in sorted((CONTENT/'Models').glob('*.tide')):
        with p.open('rb') as f:
            magic=f.read(4)
        if magic==b'FIG1':
            report['skipped_FIG1'].append(p.name)
            continue
        with np.errstate(over='raise',invalid='raise',divide='raise'):
            s=audit(p)
        report['VEY1'][p.name]=s
        if not args.json:
            def pair(key):
                return f"{s[key+'_zero']}/{s[key+'_flip']}"
            print(f"{p.stem:10} {s['triangles']:9,} {pair('before'):>12} {pair('centered'):>11} "
                  f"{pair('local'):>6} {pair('guarded'):>12} {pair('split'):>6} {pair('tied'):>6} {s['local_risky_keys']:8,}",flush=True)
    if not report['VEY1']:
        raise ValueError('No VEY1 content to audit')
    if args.json:
        print(json.dumps(report,indent=2))
    else:
        print(f"Dry run only. {maps} wrap maps checked. {len(report['skipped_FIG1'])} FIG1 atlases skipped.")
        print("Risk keys are newly split coincident endpoints in the local numerical solution.")
        print("Guarded results exclude detected splits and large area or phase changes.")
        print("Hi+Lo simulates reconstruction in a future float32 shader. It requires UV3.")
        print("Tied uses a common half grid only for differing UV repeat junctions.")
        print("Use --json for area, precision and repeated endpoint measurements.")


if __name__=='__main__':
    main()
