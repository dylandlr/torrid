"""Check reachable door centres and approaches in real HallCheck collision snapshots."""
import sys,re,json
import numpy as np
from scipy.ndimage import label
import studio
from studio_streets import D,digest

def audit(tag):
    assert __debug__ and tag in ('GuildFit','GuildGame','GuildTrial','Tower','TowerFit','TowerSoft','TowerControl','TowerCut','TowerLive','TowerGame','TowerKiln','TowerWells','LatheWindowsRooms','LatheLiveValveRooms','ShadeBase','ShadeLinen','ShadeSpandrel','ShadeMain','ShadeCity','CasesFit','CasesMain','CasesLive','CasesFirst')
    log=D/tag/'Run.log'
    text=log.read_text(encoding='utf8',errors='replace')
    assert ('VEY LATHE ROOMS PASS' if tag in ('LatheWindowsRooms','LatheLiveValveRooms') else 'VEY HALL PASS') in text
    results=[]
    for kind in range(8):
        def rows(what):
            return [[float(x) for x in s.split()] for s in re.findall(r'VEY '+what+' '+str(kind)+r' ([0-9. -]+)',text)]
        (width,height,x,y),=rows('Bounds')
        doors=rows('Portal')
        walls=rows('Wall')
        assert len(walls)>10 and 4<=len(doors)<=8 and len(set(d[0] for d in doors))==len(doors)
        # Cardinal moves only. Unreal has already padded each wall for player clearance.
        xs,ys=np.arange(-width+.025,width,.05),np.arange(.025,height,.05)
        grid=np.ones((xs.size,ys.size),bool)
        for l,b,r,t in walls:
            grid[np.ix_((xs>=l)&(xs<=r),(ys>=b)&(ys<=t))]=False
        ids,_=label(grid)
        def at(x,y):return ids[np.abs(xs-x).argmin(),np.abs(ys-y).argmin()]
        start=at(x,y)
        assert start and start==at(0.,.52) and start==at(3.8,.68)
        for suite,u,v,gap in doors:
            offset=.69 if int(suite)%2==0 else -.69
            ends=[int(at(u+d,v)) for d in (-offset,0,offset)]
            assert ends==[start]*3,(kind,suite,ends)
        results.append(dict(kind=kind,doors=len(doors),collision_boxes=len(walls),accessible_area_m2=round(float(np.sum(ids==start))*.0025,2)))
    data=dict(tag=tag,log=digest(log),doors=sum(r['doors'] for r in results),spacing_cm=5,rooms=results)
    studio.write(D/tag/'Paths.json',json.dumps(data,indent=2))
    print('Verified',data['doors'],'door centres, both approaches, exit and lift in 8 buildings')
if __name__=='__main__':audit(sys.argv[1])
