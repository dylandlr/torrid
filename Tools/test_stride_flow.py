"""Image-space test of the tracking shot from Windows. Separate the moving boot from the paving."""
import sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Saved/WorksBakePkgs'))
import cv2 as cv, numpy as np
shot=next((R/'Saved/GaitFilm').rglob('Exchange0132.png')).parent
motion=json.loads((R/'Art/Motion/Editions/Gait/Verified.json').read_text())['Sef_survey']
period=24.*motion['seconds']/motion['cycles']
a=None;rows=[]
for n in range(84):
    b=cv.imread(str(shot/f'Exchange{n+132:04}.png'),0)
    if a is not None:
        half=(n-1)*2/period
        phase=(half%1)/2
        # Use the flat loading phase before the swinging leg occludes the supporting boot.
        if .101<=phase<=.201:
            # At 5.45 m camera range, a planted boot moves ~19.5 screen pixels per game frame.
            centre=round(960+(0.248-phase)*motion['stride_cm']*3.9)
            def track(x,y,w,h,shoe):
                region=a[y:y+h,x:x+w]
                roi=(np.uint8(region<62)*255) if shoe else None
                pts=cv.goodFeaturesToTrack(region,100,.002,4,mask=roi)
                if pts is None:return []
                pts+=np.float32([x,y])
                moved,valid,err=cv.calcOpticalFlowPyrLK(a,b,pts,None,winSize=(13,13))
                dx=(moved-pts)[:,0,0][(valid[:,0]==1)&(err[:,0]<12)]
                return dx
            shoe=track(centre-66,890,132,78,True)
            stone=track(900,968,300,28,False)
            if len(shoe)>=3 and len(stone)>=3:
                rows.append([n,len(shoe),np.median(shoe),np.median(stone)])
    a=b
d=np.array(rows)
assert len(rows)>=15
report=dict(pairs=len(rows),boot_px_per_frame=round(float(np.median(d[:,2])),3),
            paving_px_per_frame=round(float(np.median(d[:,3])),3),
            median_absolute_difference_px=round(float(np.median(abs(d[:,2]-d[:,3]))),3),
            maximum_absolute_difference_px=round(float(max(abs(d[:,2]-d[:,3]))),3))
# Perspective and height above the paving change image velocities. This only
# catches gross skating, the rig test separately checks 3D stance drift.
assert report['median_absolute_difference_px']<1.6 and report['maximum_absolute_difference_px']<3
assert -22<report['boot_px_per_frame']<-17
(R/'Previews/Gait/Footfall.json').write_text(json.dumps(report,indent=2))
print('PASS',report)
