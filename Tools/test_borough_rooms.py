"""Numerical clearance model of BoroughRooms.inl. No Unreal or output files.

Sample limiting doorway positions and changing wing widths on a 10 cm grid.
This tests the plan formulas independently of the engine traversal smoke test.
"""
from itertools import product
import numpy as np
from scipy.ndimage import label


def check(kind,width,depth,lobby,hand,variant):
    gallery=2.24 if kind==3 or width>=21.5 else 0.
    w=max(width/2,9.97+gallery)
    outer=w-gallery
    h,c=(7.97,4.51) if lobby else (6.68,3.89)
    d=max(h+c+3.02+12.7,depth)
    run=d-h-c-3.02
    rows=max(2,int(run/6.25))
    bend=2 if rows==3 and variant else 1
    hub=h+run*bend/rows
    xx=np.arange(-w,w,.1)
    yy=np.arange(0,d,.1)
    free=np.ones((len(xx),len(yy)),bool)

    def block(x,y,a,b):
        free[np.ix_(abs(xx-x)<a/2+.22,abs(yy-y)<b/2+.22)]=False

    block(0,0,w*2,0)
    block(0,d,w*2,0)
    block(-min(4.1,w*.37),.248,3.42,.45)
    tests=[(0,1.6),(0,5.7),(3.8,1.6),(0,d-1.5),(0,hub+c/2)]
    for s in (-1,1):
        block(s*w,d*.5,0,d)
        block(s*(outer-1.36),2.19,.75,2.75)
        if gallery:
            tests.extend((s*(w-gallery/2),y) for y in (1.,d-1.,hub+c/2))
        if not lobby:
            block(s*5.74,4.85,.743,.743)
    if lobby:
        x=-4.17 if kind==0 else 4.15
        block(x,4.62,4.43,.921)
        block(x+1.917,5.63,.596,1.113)
        block(-x,5.72,.927,.927)
    block(6.56*hand,hub+c/2,3.21,1.21)
    block(-7.83*hand,hub+c/2,.895,.895)
    block(-5.48*hand,hub+c/2,2.37,.755)
    for f,(y0,y1,n) in enumerate(((h,hub,bend),(hub+c,d-3.02,rows-bend))):
        core,side={0:((1.94,1.50),(-1.97,1.54)),3:((.47,3.12),(-.54,3.08)),
                   7:((0,3.61),(-1.93,1.54))}[kind][f]
        core*=hand
        if kind==3 or (kind==7 and not f):
            block(core,(y0+y1)/2,2.36 if kind==7 else 1.74,y1-y0-3.32)
        for s in (-1,1):
            edge=side+s*core
            if gallery:
                block(s*outer,(y0+y1)*.5,.14,y1-y0)
            for i in range(n+1):
                block(s*(outer+edge)/2,y0+(y1-y0)*i/n,outer-edge,.144)
            for i in range(n):
                b=(y1-y0)/n
                near=y0+i*b
                a=outer-edge
                assert a>=6.04
                cut=a*(.555 if variant else .47)
                door=b*(.36 if variant else .52)
                flip=bool(variant)^(s<0)

                def point(u,v):
                    return s*(edge+u),near+(b-v if flip else v)

                def local(u,v,du,dv):
                    block(*point(u,v),du,dv)

                def pier(u,v,gap):
                    local(u,(v-gap)/2,.144,v-gap)
                    local(u,(b+v+gap)/2,.144,b-v-gap)

                office=kind==3 or (kind==7 and lobby)
                pier(0,door,1.28 if kind==7 and lobby else .765)
                tests.append(point(.43,door))
                if office:
                    local(a*.539,1.035,a*.69,1.069)
                    local(a*.315,b-.814,2.306,.834)
                    local((a+cut)*.5,b-.238,2.687,.489)
                else:
                    pier(cut,b*(.45 if variant else .60),.81)
                    local(cut*.5,.471,cut-.54,.76)
                    local(cut*.5,b-.666,min(cut-.65,2.53),.834)
                    local((a+cut)*.5,.996,2.093,1.41)
                    local((a+cut)*.5,b-.544,2.05,.781)
                    if kind==7:
                        local(a-.756,b-1.59,.72,.55)
                tests.append(point(a-.75,b*.5))
    groups,_=label(free)
    group=groups[abs(xx).argmin(),abs(yy-1.6).argmin()]
    assert group
    for x,y in tests:
        assert groups[abs(xx-x).argmin(),abs(yy-y).argmin()]==group,(kind,width,depth,lobby,hand,variant,x,y)
    assert free[abs(xx).argmin(),(yy>=1.6)&(yy<=5.7)].all()
    assert free[(xx>=0)&(xx<=3.8),abs(yy-1.6).argmin()].all()
    return 2*rows


def check_shop(shop,a,b,side,odd):
    """Clear from the door to the window between front and rear furniture.

    Use conservative depths across an entire bank, including its widest
    counter return. This also leaves a way out in the mirrored layout.
    """
    tea=shop in (3,8,26)
    books=shop in (1,6,11,14)
    atlas=shop in (10,15)
    auction=shop in (24,29)
    cash=a*(.50 if auction else .639 if atlas else .38 if shop%2 else .548)
    length=min(a*(.40 if tea else .299 if auction else .525 if books else .597),5.24)
    front=.851
    assert cash-length/2>.22 and cash+length/2<a-.22
    if auction:
        front=1.405+.943/2
    elif shop%16 in (0,5,9,12):
        front=1.307+.897/2
    if tea:
        rear=1.75+.669/2
    elif books or shop in (5,13,20):
        rear=1.663+.754/2
    elif atlas:
        rear=1.869+.074/2
    elif auction:
        rear=1.838+.834/2 if shop==24 else 1.091+1.29/2
    else:
        twin=shop in (4,7,12,18,28,30,31) or (shop in (17,19,21,23,25) and not odd)
        span=min(a*(.338 if twin else .737),5.721)
        centres=(.257,.745) if twin else (.52,)
        assert all(.22<a*x-span/2 and a*x+span/2<a-.22 for x in centres)
        rear=1.188+1.307/2
    # The central clear strip, expanded by the pedestrian radius, must
    # intersect the doorway and reach the window at both placement limits.
    door=b*side
    lo=max(front+.22,door-1.28+.22)
    hi=min(b-rear-.22,door+1.28-.22)
    assert hi-lo>.71,(shop,a,b,side,lo,hi)
    assert front+.22<b*.5<b-rear-.22
    return hi-lo


if __name__=='__main__':
    plans=list(product((0,3,7),(10,21.49,21.5,29),(9,28,33,35.8),(False,True),(-1,1),(0,1)))
    suites=sum(check(*args) for args in plans)
    print(f'PASS {len(plans)} tower plans, {suites} reachable suite windows, entrance, lift and common spaces')
    def trade(directory):
        n=(directory*104729+59377)%(64*32*32*26*16)
        s=((n//16)*0x8da6b343 ^ 17*0xd8163841 ^ 333*0xcb1ab31f)&0xffffffff
        s=((s^(s>>16))*0x7feb352d)&0xffffffff
        s=((s^(s>>15))*0x846ca68b)&0xffffffff
        return (n%16+((s^(s>>16))%16))%16
    assert len({trade(48*i) for i in range(500)})==16
    trades={trade(directory)+kind for directory in range(512) for kind in (0,16)}
    assert trades==set(range(32))
    cases=product(trades,(6.04,7.93,10.5,13.08),(5.69,6.4,9.94),(.36,.52),(True,False))
    clearances=[check_shop(*args) for args in cases]
    print(f'PASS 32 trades, {len(clearances)} shop layouts, '
          f'{min(clearances):.2f} m minimum clear doorway overlap after padding')
