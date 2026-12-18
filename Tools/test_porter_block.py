"""Tests for Tools/porter_block.py's log reading and verdicts (no game is run).

python -B -m unittest Tools/test_porter_block.py -v
"""
import sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import porter_block as pb

SHA='0123456789abcdef0123456789abcdef01234567'
STAMP='[2026.12.18-09.27.33:457][ 31]LogTemp: Display: '
def line(text):return STAMP+text
def point(i,x,y,end='left',rounds=0,rests=0,left=1,seated=1,old=False,overlaps=0,body='1.190',stage=5):
    keys=f'i={i} x={x:.3f} y={y:.3f} stand=1 seated={seated} stage={stage} waits=1 held=3.0 '
    if not old:keys+=f'rounds={rounds} rests={rests} '
    keys+=f'left={left} parked=1 end={end} body={body} cart=0.768 ice=0.706 overlaps={overlaps} residents=0 secs=41.0'
    return [line(f'PORTERBLOCK place i={i} x={x:.3f} y={y:.3f} wx=-1332.039 wy=295.531 stand=1')],[line('PORTERBLOCK point '+keys),
        line(f'PORTERBLOCK exit i={i} side=W path=6.00 miss=0.000 arrived=1'),
        line(f'PORTERBLOCK trap i={i} parked=1 before=1 after=1 arrived=1 trapped=0')]
def log(points,begin_to=None):
    out=[line(f'PORTERBLOCK begin sha={SHA} points={len(points)} from=0 to={begin_to if begin_to is not None else len(points)} timeout=240.0 stuck=30.0 phase=Morning')]
    for place,middle,rest in points:out+=place+middle+rest
    out.append(line(f'PORTERBLOCK complete points={len(points)} overlaps=0 trapped=0'))
    return '\n'.join(out)+'\n'
def leave(overlaps=0):return line(f'MOTH porter waits 1 held 3.0 s overlaps {overlaps} residents 0')
def read(text):
    records,fails,leaves,events=pb.parse(text)
    return pb.judge(records,fails,leaves,events)

class Verdicts(unittest.TestCase):
    def test_stepped_round_point_is_left_and_live(self):
        place,rest=point(0,-10.,2.47,rounds=1)
        middle=[line('MOTH porter steps round player at stage 0 by 0.90 m, back at 21.4 s'),
                line('MOTH porter held by player at stage 0 for 2.51 s'),
                line('MOTH porter waits 1 held 2.5 s'),
                line('MOTH porter stepped round player at stage 0 after 6.12 s'),leave()]
        _,rows,summary=read(log([(place,middle,rest)]))
        self.assertTrue(summary['complete']);self.assertTrue(summary['live']);self.assertTrue(summary['passed'])
        self.assertEqual(summary['steppedRound'],[0])
        self.assertEqual(rows[0]['steppedRound'],[dict(holder='player',stage=0,seconds=6.12)])
        self.assertEqual(rows[0]['plannedRounds'],1)
    def test_rounds_must_match_stepped_lines(self):
        place,rest=point(0,-10.,2.47,rounds=1)
        with self.assertRaises(AssertionError):read(log([(place,[leave()],rest)]))
    def test_stuck_point_is_not_live(self):
        place,rest=point(0,-10.,2.47,end='stuck',left=0,rests=1,stage=0)
        middle=[line('MOTH porter finds no way round player at stage 0'),
                line('MOTH porter sets the ice down for player at stage 0 after 20.01 s')]
        _,rows,summary=read(log([(place,middle,rest)]))
        self.assertFalse(summary['live']);self.assertFalse(summary['passed'])
        self.assertEqual(summary['unfinished']['stuck'],[0]);self.assertEqual(summary['rested'],[0])
        self.assertEqual(rows[0]['noWayRound'],1)
    def test_moved_seat_is_recorded(self):
        place,rest=point(0,-28.25,2.47)
        middle=[line('MOTH porter seated 1.25 m along her haul after 3.0 s with her seat taken'),leave()]
        _,rows,summary=read(log([(place,middle,rest)]))
        self.assertEqual(rows[0]['seatedAlong'],1.25);self.assertEqual(summary['seatedAlong'],[0]);self.assertTrue(summary['live'])
    def test_round8_point_lines_still_read(self):
        place,rest=point(0,-3.65,-1.25,old=True)
        _,rows,summary=read(log([(place,[leave()],rest)]))
        self.assertIsNone(rows[0]['rounds']);self.assertTrue(summary['passed'])
    def test_pass_through_fails_the_run(self):
        place,rest=point(0,-10.,2.47,body='0.300')
        _,_,summary=read(log([(place,[leave()],rest)]))
        self.assertEqual(summary['passThrough'],[0]);self.assertFalse(summary['passed'])
    def test_unknown_point_keys_are_refused(self):
        place,rest=point(0,-10.,2.47)
        rest[0]=rest[0].replace(' rests=0',' rested=0')
        with self.assertRaises(AssertionError):read(log([(place,[leave()],rest)]))
    def test_round8_log(self):
        text=(HERE.parent/'Docs/Spindle/Logs/Round8/PorterBlock.log').read_text(errors='replace')
        _,rows,summary=read(text)
        self.assertTrue(summary['complete']);self.assertFalse(summary['live'])
        self.assertEqual(summary['unfinished'],dict(stuck=[0,2,3,4,7],unseated=[5,6],timeout=[]))

class Folder(unittest.TestCase):
    def test_listed(self):
        import json,tempfile
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            self.assertFalse(pb.listed(folder,'PorterBlock.json'))
            (folder/'run.json').write_text(json.dumps(dict(invocations=[dict(outputs=[dict(file='PorterBlock.json')])])),encoding='utf-8')
            self.assertTrue(pb.listed(folder,'PorterBlock.json'));self.assertFalse(pb.listed(folder,'PorterBlock-0-4.json'))

if __name__=='__main__':unittest.main()
