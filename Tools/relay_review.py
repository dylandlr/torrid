"""Generate review reels from actual Relay Windows frames and check the middle shoe."""
import json, math, re, sys
from velum_review import V,P,encode,still,sha,studio
def courier():
    d=V/'Relay'
    log=(d/'Run.log').read_text(errors='replace')
    rows=re.findall(r'LISTENER sample (\d+) ([\d.]+) ([\d.]+) X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)',log)
    assert len(rows)==144 and 'REEDS PASS' in log and 'VELUM queue VO_EX_SefQueue' in log
    assert [int(r[0]) for r in rows]==list(range(144))
    assert abs(float(rows[-1][1])-48.02)<.01
    # Samples report the previous evaluated skeleton. Compare consecutive
    # contact interiors only, excluding the change of support on both ends.
    drifts=[]
    for a,b in zip(rows,rows[1:]):
        if .1<float(a[2])<float(b[2])<.48:
            drifts.append(10*math.dist(list(map(float,a[3:])),list(map(float,b[3:]))))
    stats=dict(frames=len(rows),stroke_cm=float(rows[-1][1]),planted_intervals=len(drifts),max_midfoot_drift_mm=max(drifts))
    print(stats)
    assert len(drifts)>25 and max(drifts)<.75
    (P/'Footfall.json').write_bytes((json.dumps(stats,indent=2)+'\n').encode())
    f=d/'Saved/Screenshots'
    still(f/'Listener0040.png','Counter.webp')
    p=encode(['-framerate','24','-i',str(f/'Listener%04d.png')],'Relay.mp4',['-frames:v','144'])
    studio.event('Export','Nine Reeds / Windows','Claim accepted. The courier traverses seven complete cycles and comes to rest.',p,'Keep')
def hands():
    results={}
    for edition,name in [('Brine','BrineHD'),('Marl','MarlRelay')]:
        d=V/name
        data=json.loads((d/'Result.json').read_text())
        ref=json.loads((V/(edition+'Control')/'Result.json').read_text())
        for k in ('samples','poses','mask'):assert data[k]==ref[k]
        assert len(data['frames'])==480 and data['log']==sha(d/'Run.log')
        maps=[line for line in data['maps'] if '4096x4096 mips 13/13' in line]
        assert len(maps)==27
        results[edition]=dict(size=data['size'],module=data['module'],frames=len(data['frames']),actions=data['mask'],samples=len(data['samples']),maps=maps)
        if edition=='Brine':
            f=d/'Saved/Screenshots'
            for n in (96,126,170):
                frame=f/f'Rigger{n:04}.png'
                assert sha(frame)==data['frames'][n]
                still(frame,'Full'+str(n)+'.webp')
            p=encode(['-framerate','24','-start_number','74','-i',str(f/'Rigger%04d.png')],'Full.mp4',['-frames:v','148'])
            studio.event('Export','Hands / Relay','Close-range performance recorded in the packaged game at 1920 × 1080.',p,'Keep')
    assert results['Brine']['module']==results['Marl']['module']
    (P/'Relay.json').write_bytes((json.dumps(results,indent=2)+'\n').encode())
if __name__=='__main__':
    if '--hands' in sys.argv:hands()
    else:courier()
