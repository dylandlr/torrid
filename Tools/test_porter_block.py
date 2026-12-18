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
def point(i,x,y,end='left',rounds=0,rests=0,left=1,seated=1,old=False,overlaps=0,body='1.190',stage=5,leave=None):
    keys=f'i={i} x={x:.3f} y={y:.3f} stand=1 seated={seated} stage={stage} waits=1 held=3.0 '
    if not old:keys+=f'rounds={rounds} rests={rests} '
    if leave:keys+=f'leave={leave} '
    keys+=f'left={left} parked=1 end={end} body={body} cart=0.768 ice=0.706 overlaps={overlaps} residents=0 secs=41.0'
    return [line(f'PORTERBLOCK place i={i} x={x:.3f} y={y:.3f} wx=-1332.039 wy=295.531 stand=1')],[line('PORTERBLOCK point '+keys),
        line(f'PORTERBLOCK exit i={i} side=W path=6.00 miss=0.000 arrived=1'),
        line(f'PORTERBLOCK trap i={i} parked=1 before=1 after=1 arrived=1 trapped=0')]
def log(points,begin_to=None,form=None):
    out=[line(f'PORTERBLOCK begin sha={SHA} points={len(points)} from=0 to={begin_to if begin_to is not None else len(points)} timeout=240.0 stuck=30.0 phase=Morning'
              +(f' format={form}' if form else ''))]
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
    def test_round10_log(self):
        text=(HERE.parent/'Docs/Spindle/Logs/Round10b/PorterBlock.log').read_text(errors='replace')
        _,rows,summary=read(text)
        self.assertTrue(summary['complete']);self.assertFalse(summary['live']);self.assertEqual(summary['format'],'10')
        self.assertEqual(summary['unfinished'],dict(stuck=[5],unseated=[],timeout=[]))
        self.assertEqual(summary['heldMost'],82.1);self.assertIsNone(rows[0]['leave'])
    def test_round8_log(self):
        text=(HERE.parent/'Docs/Spindle/Logs/Round8/PorterBlock.log').read_text(errors='replace')
        _,rows,summary=read(text)
        self.assertTrue(summary['complete']);self.assertFalse(summary['live'])
        self.assertEqual(summary['unfinished'],dict(stuck=[0,2,3,4,7],unseated=[5,6],timeout=[]))

class Round11(unittest.TestCase):
    '''The round 11 point line (format=11, leave=) and her lines for leaving beside, short of and before her lane end.'''
    def test_left_off_her_lane_end(self):
        place,rest=point(0,-26.45,2.2,rounds=1,leave='off')
        middle=[line('MOTH porter seated 3.00 m along her haul after 3.0 s with her seat taken'),
                line('MOTH porter steps round player at stage 5 by 0.45 m, back at 59.4 s'),
                line('MOTH porter leaves 0.45 m off her lane end past player at stage 5'),
                line('MOTH porter stepped round player at stage 5 after 3.20 s'),leave()]
        _,rows,summary=read(log([(place,middle,rest)],form=11))
        self.assertTrue(summary['passed']);self.assertEqual(summary['leftOff'],[0]);self.assertEqual(rows[0]['leave'],'off')
        self.assertEqual(summary['format'],'11')
    def test_left_short_of_her_lane_end(self):
        place,rest=point(0,-26.45,2.2,leave='short')
        middle=[line('MOTH porter finds no way round player at stage 5'),
                line('MOTH porter leaves short of her lane end by 1.55 m for player at stage 5'),
                line('MOTH porter held by player at stage 5 for 2.51 s'),line('MOTH porter waits 1 held 3.0 s'),leave()]
        _,rows,summary=read(log([(place,middle,rest)],form=11))
        self.assertTrue(summary['passed']);self.assertEqual(summary['leftShort'],[0])
    def test_given_up_round_is_left_but_not_live(self):
        place,rest=point(0,-10.,2.47,rests=1,leave='gaveup',stage=0)
        middle=[line('MOTH porter finds no way round player at stage 0'),
                line('MOTH porter sets the ice down for player at stage 0 after 8.00 s'),
                line('MOTH porter gives up her round for player at stage 0 after 15.00 s held'),leave()]
        _,rows,summary=read(log([(place,middle,rest)],form=11))
        self.assertTrue(summary['complete']);self.assertFalse(summary['live']);self.assertFalse(summary['passed'])
        self.assertEqual(summary['gaveUp'],[0]);self.assertEqual(rows[0]['end'],'left')
    def test_leave_needs_its_line(self):
        place,rest=point(0,-26.45,2.2,leave='short')
        with self.assertRaises(AssertionError):read(log([(place,[leave()],rest)],form=11))
        place,rest=point(0,-26.45,2.2,leave='end')
        middle=[line('MOTH porter leaves short of her lane end by 1.55 m for player at stage 5'),leave()]
        with self.assertRaises(AssertionError):read(log([(place,middle,rest)],form=11))
    def test_leave_none_only_when_not_left(self):
        place,rest=point(0,-10.,2.47,leave='none')
        with self.assertRaises(AssertionError):read(log([(place,[leave()],rest)],form=11))
        place,rest=point(0,-10.,2.47,leave='none',left=0,end='stuck')
        _,_,summary=read(log([(place,[],rest)],form=11))
        self.assertEqual(summary['unfinished']['stuck'],[0])
    def test_format11_log_holds_its_point_lines(self):
        # A format=11 log whose point line lacks leave= (or rounds=) is refused, not read as an older format.
        place,rest=point(0,-10.,2.47)
        with self.assertRaises(AssertionError):read(log([(place,[leave()],rest)],form=11))
        place,rest=point(0,-10.,2.47,old=True)
        with self.assertRaises(AssertionError):read(log([(place,[leave()],rest)],form=11))
    def test_older_logs_hold_one_format(self):
        a,ra=point(0,-10.,2.47);b,rb=point(1,-15.15,3.1,old=True)
        with self.assertRaises(AssertionError):read(log([(a,[leave()],ra),(b,[leave()],rb)]))
        # A round 11 point line without format=11 on the begin line is refused.
        a,ra=point(0,-10.,2.47,leave='end')
        with self.assertRaises(AssertionError):read(log([(a,[leave()],ra)]))
    def test_round8_format_cannot_hold_way_round_lines(self):
        # Without rounds= nothing would check her way-round lines, so a log of that format may not have any.
        place,rest=point(0,-10.,2.47,old=True)
        middle=[line('MOTH porter steps round player at stage 0 by 0.90 m, back at 21.4 s'),leave()]
        with self.assertRaises(AssertionError):read(log([(place,middle,rest)]))
    def test_round10_format_cannot_hold_round11_lines(self):
        place,rest=point(0,-26.45,2.2)
        middle=[line('MOTH porter leaves short of her lane end by 1.55 m for player at stage 5'),leave()]
        with self.assertRaises(AssertionError):read(log([(place,middle,rest)]))

class Folder(unittest.TestCase):
    def test_listed(self):
        import json,tempfile
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            self.assertFalse(pb.listed(folder,'PorterBlock.json'))
            (folder/'run.json').write_text(json.dumps(dict(invocations=[dict(outputs=[dict(file='PorterBlock.json')])])),encoding='utf-8')
            self.assertTrue(pb.listed(folder,'PorterBlock.json'));self.assertFalse(pb.listed(folder,'PorterBlock-0-4.json'))

if __name__=='__main__':unittest.main()
