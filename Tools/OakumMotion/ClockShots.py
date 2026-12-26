"""Clockwork helmet stills and clip in the real game (-ClockShots). --off runs the same shots without -ClockHelmet."""
import argparse,re,subprocess
from datetime import datetime
from pathlib import Path
import Verify
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--off',action='store_true')
p.add_argument('--set',choices=['all','look','e9','hands','lens','e10','e11','e14','boots'],default='all',help='look: collar, reach and a few standard stills; e9: helmet quarters, goggles and lens; hands: the first-person pair; lens: three opacities; e10: goggles from both sides and lens probes; e11: goggles and four lens speculars; boots: one-sided and two-sided, standing and running. No clip in these')
p.add_argument('--more',default='',help='further game switches, separated by commas')
a=p.parse_args()
real=subprocess.run
def run(cmd,**k):
    cmd=[x for x in cmd if x not in('-OakumCheck','-OakumGeometry')]+['-ClockShots','-AtelierHands=Sef']+([] if a.off else ['-ClockHelmet'])+(['-ClockSet='+a.set] if a.set!='all' else [])+[x for x in a.more.split(',') if x]
    return real(cmd,**{**k,'timeout':2400})
Verify.subprocess.run=run
tag=datetime.now().strftime('%Y%m%d-%H%M%S')+'-clock-'+('off' if a.off else 'on')+('-'+a.set if a.set!='all' else '')
dest=Verify.run_game(tag,'expressions',60,1920,'cycle')
s=(dest/'Torrid.log').read_text(errors='replace')
print('\n'.join(x.split('Display: ')[-1] for x in s.splitlines() if 'CLOCKSHOT' in x or 'COLLAR' in x or 'BOOTS' in x or 'RILL HANDS' in x or 'twist' in x or 'Sleeve' in x or 'TESSERA fitted' in x or 'CLOCKHELMET' in x or 'Error:' in x)[:9000])
print(dest, len(list(dest.rglob('*.png'))),'pngs')
if 'CLOCKSHOT complete' not in s:raise SystemExit('run did not finish')
