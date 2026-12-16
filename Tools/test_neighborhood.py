"""Regression for the saved harbour contracts, evidence and crew friendships.

This uses the same choices, gating and persistent set of marks as Tide.cpp.
Run with python -B Tools/test_neighborhood.py after ward_cast.py --dock and
articulation.py. It never opens a player's save slot.
"""
from itertools import permutations,product
import json
from test_waterfront import read,voices,petition

# Independent contract between waterfront.json, the scene and the chart.
# The six rows in the HUD correspond to contacts 0 through 5 in this order.
EVIDENCE=[
    (1,1,'Derrick House','salvage ticket'),
    (3,4,'Glass Arcade','stall leases'),
    (4,18,'Black Iris','lost reel'),
    (5,22,'Dry Dock','service book'),
    (0,2,'The Net Loft','crew list'),
    (2,9,'Council Chamber','sealed minutes')]
NAMES=['Iven','Dita','Vale','Sol','Rue','Brack','Ludo','Viri']
STARTS=[set(),{'islandvote'}, {'islandvote','depotopen','depotbeds'}, {'islandvote','depotopen','depotwork'}]
KEYS=[f'dockhand{i:02}' for i in range(8)]
def allowed(choice,marks):
    return marks.issuperset(choice.get('need',())) and marks.isdisjoint(choice.get('block',()))

class Visits:
    def __init__(self,book):
        self.book=book
        self.nodes=book['nodes']
        self.shops=read('Story/shops.json')['nodes']
        self.rooms=read('Models/Streets.json')['harbour']
        self.visible=set()
        self.used=set()

    def collect(self,r,marks):
        # A clue can be copied without buying anything, even when a job
        # starts before the player has received their first fare.
        room=self.rooms[r]
        shop=self.shops[room['id']]
        assert (shop['speaker'],shop['text'])==(room['title'],room['desc'])
        free=[c for c in shop['choices'] if allowed(c,marks) and not c['to']
              and c.get('set')==[f'proof{r}']]
        assert len(free)==1,(r,marks)
        marks.update(free[0]['set'])
        assert not allowed(free[0],marks)

    def options(self,node,marks):
        raw=self.nodes[node]['choices']
        rows=[choice for choice in raw if allowed(choice,marks)]
        assert 1<=len(rows)<=5,(node,marks,rows)
        assert len({c['label'] for c in rows})==len(rows),(node,'ambiguous controls')
        assert all(not c['to'] or c['to'][:10]==node[:10] for c in rows),(node,'portrait reassigned')
        assert all(c['label'].strip() and len(c['label'])<=62 for c in rows),(node,'long menu',rows)
        self.visible.update((node,idx) for idx,c in enumerate(raw) if c in rows)
        self.used.add(node)
        return rows

    def act(self,node,marks,target=None,index=None):
        rows=self.options(node,marks)
        if index is None:
            matching=[c for c in rows if c['to']==target]
            assert len(matching)==1,(node,target,marks)
            selected=matching[0]
        else:
            selected=rows[index]
            if target is not None:
                assert selected['to']==target,(node,index,target)
        marks.update(selected.get('set',[]))
        return selected['to']

    def side(self,i,marks):
        key=KEYS[i]
        if i==2:
            key=self.act(key,marks,key+'_docket')
        return key

    def visit(self,i,marks,suffix,index=0):
        menu=self.side(i,marks)
        response=self.act(menu,marks,KEYS[i]+'_'+suffix)
        result=self.act(response,marks,index=index)
        if result:
            assert suffix=='verdict' and result==KEYS[i]+('_crow' if index==0 else '_hound')
            self.act(result,marks,'')
        return result

    def entry(self,i,marks):
        title=self.book['ties'][i]['name']+'  /  '
        showing=[r['text'][len(title):] for r in self.book['journal']
                 if r['text'].startswith(title) and allowed(r,marks)]
        assert len(showing)==int(f'thread{i}' in marks), (title,marks,showing)
        return showing[0] if showing else ''

    def exercise(self,i,timing,alignment,base):
        w,r,place,item=EVIDENCE[i]
        row=self.book['ties'][i]
        started,heard,proof,done=f'thread{i}',f'witness{i}',f'proof{r}',f'settled{i}'
        flags=set(base)
        if timing=='early':
            self.collect(r,flags)
        before=flags.copy()
        # Evidence alone cannot award reputation. Decline once, then accept.
        assert KEYS[w]+'_testimony' not in [c['to'] for c in self.options(self.side(w,flags),flags)]
        assert KEYS[i]+'_verdict' not in [c['to'] for c in self.options(self.side(i,flags),flags)]
        self.visit(i,flags,'request',1)
        assert flags==before and not self.entry(i,flags)
        self.visit(i,flags,'request')
        assert started in flags and self.entry(i,flags).startswith(row['before'])
        if timing=='between':
            self.collect(r,flags)
        # An early inspection must not bypass the other person's testimony.
        self.visit(i,flags,'request')
        assert done not in flags and self.entry(i,flags).startswith(row['before'])
        self.visit(w,flags,'testimony')
        assert heard in flags
        if timing=='late':
            assert self.entry(i,flags).startswith(row['middle'])
            self.visit(i,flags,'request')
            self.collect(r,flags)
        assert self.entry(i,flags).startswith(row['finish'])
        self.visit(i,flags,'verdict',2)
        assert done not in flags and self.entry(i,flags).startswith(row['finish'])
        # Simulate a checkpoint/reload without carrying any menu state.
        flags=set(json.loads(json.dumps(sorted(flags))))
        decision='crow' if alignment==0 else 'hound'
        opposite='hound' if alignment==0 else 'crow'
        self.visit(i,flags,'verdict',alignment)
        assert {done,decision+str(i)}<=flags and opposite+str(i) not in flags
        memo=self.entry(i,flags)
        assert memo and memo not in (row['before'],row['middle'],row['finish'])
        saved=set(flags)
        self.visit(i,flags,decision)
        self.visit(w,flags,'after'+decision)
        assert flags==saved and flags.issuperset(base)
        owner={c['to'] for c in self.options(self.side(i,flags),flags)}
        witness={c['to'] for c in self.options(self.side(w,flags),flags)}
        assert not owner.intersection(KEYS[i]+'_'+s for s in ('verdict','request',opposite))
        assert not witness.intersection(KEYS[w]+'_'+s for s in ('testimony','after'+opposite))

    def crew(self):
        flags=set()
        self.options(KEYS[7],flags)
        self.visit(6,flags,'lesson',1)
        assert not flags
        self.visit(6,flags,'lesson')
        assert flags=={'duetasked'}
        self.visit(7,flags,'ribbon')
        assert flags=={'duetasked','duetreply'}
        self.visit(6,flags,'promise')
        assert flags=={'duetasked','duetreply','duetdone'}
        self.visit(6,flags,'promise')
        self.visit(7,flags,'rehearsal')
        assert len(flags)==3
        return flags

    def simultaneous(self,order,alignment):
        marks={'islandvote'}
        for i in order:
            self.visit(i,marks,'request')
        for i in reversed(order):
            w,r,_,_=EVIDENCE[i]
            self.visit(w,marks,'testimony')
            self.collect(r,marks)
        assert sum(allowed(r,marks) for r in self.book['journal'])==6
        for i in order:
            self.visit(i,marks,'verdict',alignment[i])
        assert len([s for s in marks if s.startswith('settled')])==6
        assert len([s for s in marks if s.startswith('hound')])==sum(alignment)
        assert len([s for s in marks if s.startswith('crow')])==6-sum(alignment)
        assert len({self.entry(i,marks) for i in order})==6
        # Side cases cannot close the hearing or shift either ruling's index.
        assert [c['to'] for c in self.options(KEYS[2],marks)][:3]==[KEYS[2]+s for s in 'abc']

    def check(self):
        ties=self.book['ties']
        assert len(ties)==6 and len({s['name'] for s in ties})==6
        assert len(self.nodes)==68 and len(self.book['journal'])==33
        for i,key in enumerate(KEYS):
            assert self.nodes[key]['speaker'].split('/')[0].strip()==NAMES[i]
            assert self.options(key,set())[-1]['to']==''
        assert len(self.rooms)==24
        for i,row in enumerate(ties):
            w,r,place,item=EVIDENCE[i]
            assert (row['contact'],row['witness'],row['room'])==(i,w,r)
            assert row['before']==f'Ask {NAMES[w]}'
            assert place in row['middle'] and item in row['middle']
            room=self.rooms[r]
            assert (room['shop'],room['name'],room['title'].lower())==(r,place,item)
            assert row['finish']==f'Return to {NAMES[i]}'
            assert all(len(row[k])<=50 for k in ('before','middle','finish'))
            for timing,decision,base in product(('early','between','late'),range(2),STARTS):
                self.exercise(i,timing,decision,base)
        print('PASS 144 contracts, with early, intermediate or late proof, deferral, both verdicts and witness reactions.')
        for s in 'abc':
            for i in range(6) if s!='c' else (2,):
                marks={'islandvote'}
                result=self.act(KEYS[i],marks,KEYS[i]+s)
                self.act(result,marks,'')
        for order in permutations(range(6)):
            self.simultaneous(order,[i%2 for i in order])
        for alignment in product((0,1),repeat=6):
            self.simultaneous(range(6),alignment)
        print('PASS 720 closing orders and 64 combinations of Gilt Crow and Tide Hound support.')
        self.crew()
        assert self.used==set(self.nodes),set(self.nodes)-self.used
        possible={(k,j) for k,v in self.nodes.items() for j in range(len(v['choices']))}
        assert self.visible==possible,possible-self.visible
        print('PASS The Blue Score and all',len(possible),'menu choices across',len(self.used),'conversations. Five visible options at most.')

def check():
    book=read('Story/waterfront.json')
    Visits(book).check()
    voices(book['nodes'])
    petition(book['nodes'])

if __name__=='__main__':
    check()
