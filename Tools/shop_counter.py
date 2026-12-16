"""Generate inspectable records and the unique stock sold across the harbour."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
stock={
0:('Smokehouse parcel','The morning crew sets one place for a fisher with no boat. The parcel is waiting for Iven.'),
3:('Grip chain','Brass links bite into the wet stone. Your cab brakes more quickly.'),
5:('Pear conserve','The kitchen opens its pantry to the people displaced by the breach.'),
6:('Ginger buns','The warm parcel gives you a little more speed on foot in the islands.'),
7:('Roof garden cuttings','The old crew sheds can grow their own greens again.'),
12:('Trim fins','Fins fitted at the stern help your launch turn.'),
13:('Flux cell','This small store of charge increases the top speed of your steam car.'),
15:('Harbour glass','A polished scope brings distant doors into view when you listen.'),
16:('Piano tuning','The cabaret donates an evening performance for the displaced crews.'),
18:('A matinee for two','The projectionist runs the short film twice so workers on both shifts can attend.'),
19:('Marked ferry tea','Your purchase keeps the kettle lit for the crews waiting on the first tram.'),
22:('Matched impellers','Brack has balanced the blades of the canal propeller. The launch can carry more speed.')}
def build():
    rooms=json.loads((root/'Content/Models/Streets.json').read_text(encoding='utf8'))['harbour']
    assert len(rooms)==24
    nodes={}
    for i,r in enumerate(rooms):
        key=r['id']
        stamp='proof%d'%i
        out=[dict(label='Keep a copy in the journal.',to='',set=[stamp],block=[stamp])]
        if i in stock:
            name,detail=stock[i]
            mark='stock%d'%i
            out.append(dict(label=name+'     /     1 copper',to=key+'paid',block=[mark],need=['qpay1'],set=[stamp,mark]))
            out.append(dict(label='Ask the price of '+name.lower()+'.',to=key+'price',block=[mark,'qpay1'],set=[stamp]))
            leave=[dict(label='Step away.',to='')]
            nodes[key+'paid']=dict(speaker=name,text=detail,choices=leave)
            nodes[key+'price']=dict(speaker=name,text='One copper. The crews pay for finished errands. Deliver a cab or a launch to another district to earn your first fare.',choices=leave)
        if i in (21,23):
            crew='crow' if i==21 else 'hound'
            name='Crow valve' if i==21 else 'Hound rudder'
            out.append(dict(label='Collect the '+name+' from the crew.',need=[crew+'ally'],block=[crew+'kit'],set=[stamp,crew+'kit'],to=key+'gift'))
            nodes[key+'gift']=dict(speaker=name,text='Two people spoke for you. The crew fitted a replacement '+('steam valve. Your cab picks up speed more quickly.' if i==21 else 'rudder. The boat can steer in tighter bends.'),choices=[dict(label='Thank the crew.',to='')])
        out.append(dict(label='Leave the counter.',to=''))
        nodes[key]=dict(speaker=r['title'],text=r['desc'],choices=out)
    data=dict(nodes=nodes,stock={str(i):list(row) for i,row in stock.items()},journal=[],objectives=[])
    (root/'Content/Story/shops.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
    print(len(nodes),'unvoiced entries and receipts,',len(stock),'original purchases and two crew rewards')
if __name__=='__main__':build()
