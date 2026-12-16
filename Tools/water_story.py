"""The first night of the flood in the six island districts."""
import json
from pathlib import Path
from upper_story import root
sites=['Net Wharf','Saffron Market','City Hall','The Aquarium','Velvet Quay','Freight Cut']
bridges=[(6,1,'The Night Shift'),(10,5,'Pear Walk'),(12,8,'The Short Hour')]
folk=[
('Iven','Fisher',
"I sleep on the quay now. The boat I used to live on went under with half this street. At least the nets came back.",
"Where did the crew go?",
"Some sleep at the sheds. Some do not sleep much. You can put my name on a petition. Just leave a little room for the fellows still out at sea.",
"Did you salvage anything?",
"My iron, of all things. My shirts are lost and I've still got an iron. Come back after the catch. I'll press your collar."),
('Dita','Market porter',
"I've got thirty yards of good canvas and nowhere to pitch a roof. They moved us out of the dormitories when the canal wall went.",
"Would you sign for a new lodging house?",
"Put me down for the first shift. A bed is no good if you work all night and the man who owns the key goes home at six.",
"What does the market smell like at dawn?",
"Coffee first. Then hot salt. If the wind is blowing in from the fish sheds, they roast another pot of coffee."),
('Vale','City clerk',
"The old tram depot is dry. The council has given me one night to decide what to do with it. I would rather hear from its neighbours first.",
"What do you need for the hearing?",
"Bring three names. Anyone who works these islands can sign. Find the crews on the bridges, at the market, outside the clubs.",
"Keep it open as a permanent night house.",
"Then the first key goes to the night porter. Write your name in the register as a guest whenever you like.",
"Open a workshop with sleeping rooms above it.",
"I'll ask the crews to lend us a lathe. Pay for the beds from the repairs and keep the stairs open all night."),
('Sol','Aquarium mechanic',
"See those silver backs? Last winter you could walk across the harbour on them. Now they come here to look at us.",
"Can you help reopen the tram depot?",
"I'll sign. We can run a line from the warm tanks. I learned to sleep to the sound of a pump in that building.",
"How do you keep the tanks lit?",
"Two flywheels under the tank. They take turns slowing down. When both are still, the shoal gathers under the one red lamp."),
('Rue','Cabaret booker',
"The last singer goes home at four. The first tram comes at seven. Every waiting room on this quay charges by the hour.",
"Will you sign for a place to stay?",
"Gladly. Have them leave a piano there. We can pay the caretaker with a Saturday show.",
"Which house has the best show?",
"The Ruby Wake gets the best singers. At the Black Iris the pianist makes up a new ending every time he sees an unhappy face."),
('Brack','Freight mechanic',
"The Gilt Crows say they own the crane. The Tide Hounds say they own the sky it swings through. Guess who gets paid to settle it.",
"We want to open the old depot. Will you sign?",
"Yes. Neither crew gets to charge rent. I'll make them shake on it, just as soon as they agree on whose table to use.",
"Who maintains the steam cars?",
"My sister. Only person in the yard who can tell one of those engines from another by the way it coughs in the rain.")]

# Each testimony comes from a second worker. Room ids are shared with the
# harbour addresses and can be visited before either conversation.
from dataclasses import dataclass

@dataclass(frozen=True)
class Tie:
    name: str
    witness: int
    room: int
    business: str
    item: str
    question: str
    request: str
    ask: str
    testimony: str
    decide: str
    crow: tuple  # choice, answer, witness's later response, journal
    hound: tuple

ties=[
    Tie('The Cost of a Name',1,1,'Derrick House','salvage ticket',
        "Who paid to lift your boat?",
        "Someone's paid for my boat to come up. Dita went past twice with her eyes on her boots. She's only done that once before, the day she bought me a ring.",
        "Dita, did you pay to raise the boat?",
        "My last copper. I signed the salvage ticket on the back. It's at Derrick House on Net Wharf. We gave the rings back years ago. I still have a key.",
        "That's her hand. The Crows will pay her back if they get my catch all winter. The Hounds want the boat after dark. She'd have a berth of her own.",
        ("Sell the catch to the Gilt Crows.",
         "A copper back in her apron, then. I'll have to teach the union buyer to eat eel. Lots of eel.",
         "He paid me back in a paper twist. Just the one copper and a drawing of a little fish. I've put it away with the key.",
         "The Crows bought Iven's winter catch. Dita got her last copper back."),
        ("Give the Tide Hounds the night crossing.",
         "I'd best oil the lock. She'll come aboard with a sack of onions and complain about my curtains. I hope she does.",
         "I've put a curtain across the bunks. Iven snores like a harbour tug. The night crew can hear him coming through the fog.",
         "The Hounds run night crossings. Dita has her own berth aboard Iven's boat.")),
    Tie('Thirty Yards',3,4,'Glass Arcade','stall leases',
        "How much of the market would that canvas cover?",
        "Sol and I grew up in the machine dormitories. We used to stretch a sheet between the beds and charge admission. Ask Sol who owned the ceiling.",
        "Dita wants to know who owned the ceiling.",
        "We paid rent on the floor. Everything above your nose was free. Look up the stall leases in the Glass Arcade at Saffron Market. Same landlord.",
        "A shared roof, any hour. The Crows can rig a canopy for every fruit stall. Or the Hounds will cut twelve slings for the porters on break. Once I cut, that's it.",
        ("Let the Crows rig a market canopy.",
         "Keep your head down. Sol always ties the first knot too low. I'll have the pear sellers under it before the sun gets round.",
         "I put a little brass eye in each corner. We used to watch the street through the holes in that old sheet.",
         "Dita and Sol put up the Crows' canopy. The pear stalls have shade."),
        ("Cut twelve hammocks for the Hounds.",
         "Two and a half yards apiece. The tall ones can sleep with their feet out. Sol used to have to do that until we got longer beds.",
         "Dita put my name on the longest hammock. I stopped growing twenty years ago. She's still checking.",
         "Dita cut twelve hammocks. The night porters share them between shifts.")),
    Tie('The Pit Roll',4,18,'Black Iris','lost reel',
        "Why are these musicians listed as missing?",
        "Eight people draw wages from the orchestra pit. All eight seem to have died in the flood. Rue and I once shared a desk. Ask her what she did with the names.",
        "What happened to the eight names in the pit?",
        "I gave them stage names. The landlord took half each player's pay if he could find them. The lost reel at the Black Iris on Velvet Quay shows the old payroll.",
        "There they are, holding up the pay sheet for the camera. The Crows can claim arrears in their real names. The Hounds will keep paying the aliases in cash.",
        ("File the claim under their names with the Crows.",
         "I'll send the claim tonight. That gives Rue until morning to find eight new front doors. I've a room she can use.",
         "Vale lent us a room. The bass player is sleeping in a bath. Monday they'll collect nine weeks of wages.",
         "The Crows filed for back pay. Vale lent Rue a room to hide the players."),
        ("Keep the Hounds' cash payroll under stage names.",
         "Eight little paper envelopes. I used to fold them with Rue. We could do a hundred before the kettle boiled.",
         "Vale still folds the flap the wrong way. You could pick out one of our old pay packets in the dark.",
         "The Hounds pay the stage names. The players gave up their claim to arrears.")),
    Tie('The Spare Coil',5,22,'Dry Dock','service book',
        "Why is there a wet blanket on that pump?",
        "It's getting hot again. Brack and I wound a spare coil together when our hands were small enough to fit. Ask him which of us signed it out.",
        "Who signed for the aquarium coil?",
        "Both of us. One of us wrote the date wrong. Take a look at the service book at Dry Dock in Freight Cut. You'll see what two apprentices cost the city.",
        "They ordered two coils. One's still in its box. I can keep the pump running on the other. Where shall we send the spare? The Crows need ice. The Hounds need heat.",
        ("Chill the Crows' fish sheds.",
         "Cold storage for three days' catch. A fish ought to reach a kitchen with its eyes still bright.",
         "Sol sent up a block of ice. There's a date carved in it. The right one, this time.",
         "The Crows put the spare coil in cold storage to save the fleet's catch."),
        ("Heat the Hounds' night shelter.",
         "I'll take a warm line off the tank. Come winter the people on the bunks will hear the same little hum as the fish.",
         "Sol and I sat on the warm pipe for an hour. First time in years we've had our feet off the ground together.",
         "The Hounds have a warm shelter. Brack helped Sol fit the spare coil.")),
    Tie('A Voice on the Water',0,2,'The Net Loft','crew list',
        "Who's the singer on that old playbill?",
        "We used to sing from a boat. I took the high parts and Iven took the rest. He won't admit he ever got paid for it. Try him when he's mending nets.",
        "Did Rue ever pay you to sing?",
        "In herrings. Look in the crew list at the Net Loft on Net Wharf. Under my name, just below the line about keeping the deck clean.",
        "Chorus, paid in kind. He used to take the fish home for his mother. The Crows will buy us a Sunday matinee. The Hounds can put us on the first boat at dawn.",
        ("Book the Gilt Crows' matinee.",
         "I'll put the old price on the poster. One herring, or its fair weight in applause. Save a place for his mother.",
         "Mother's bought a new hat. Wide brim. If you want to see the stage, try the other side of the room.",
         "Rue booked a Sunday matinee with the Crows. Iven's mother will be there."),
        ("Sing for the Tide Hounds at dawn.",
         "We'll start at four. Nobody has to pay for a waiting room if we're still singing on the way home.",
         "Rue made me sing a scale. Halfway up I sounded like a door that needs oil. She knew exactly when to come in.",
         "The Hounds put Rue and Iven on the dawn boat for the night shift.")),
    Tie('First Lift',2,9,'Council Chamber','sealed minutes',
        "Whose cargo goes up first?",
        "The Crows and the Hounds have been taking turns since my father ran this crane. Vale says the council voted to change that. Ask the clerk who won.",
        "Who won the vote on Brack's crane?",
        "Even split. I had to seal the minutes before anyone saw how I'd voted. Check the Council Chamber here at City Hall. Look for the thumbprint.",
        "That's my father's print. He had the deciding vote and left it blank. The Crows have a tram axle waiting. The Hounds have a lifeboat full of people's furniture.",
        ("Lift the Gilt Crows' tram axle first.",
         "A working tram by breakfast. I'll tell the Hounds to keep the chair legs out of the water. My own table's on that boat.",
         "I can hear the tram bell from my desk again. Brack sent me a bill for drying a tablecloth.",
         "The Crows lifted the axle first. The tram can carry passengers again."),
        ("Unload the Tide Hounds' lifeboat first.",
         "Get a hand under that table. My father built it out of the old ticket counter. You can still feel the little hollow where the coins went.",
         "Brack brought his father's table to the chamber. Next vote we'll all have somewhere to sit.",
         "The Hounds saved the furniture. Brack lent the council his father's table."))
]

def option(label,to='',need=(),block=(),give=()):
    row=dict(label=label,to=to)
    if need:row['need']=list(need)
    if block:row['block']=list(block)
    if give:row['set']=list(give)
    return row

def actor(i):
    return f'dockhand{i:02}'

def spoken(book,i,suffix,line,choices):
    key=actor(i)
    node=key+'_'+suffix
    assert node not in book['nodes']
    book['nodes'][node]=dict(speaker=book['nodes'][key]['speaker'],text=line,choices=choices)
    return node

def note(book,text,need,block=()):
    book['journal'].append(dict(text=text,need=list(need),block=list(block)))

def relationships(book):
    book['ties']=[]
    # At a live hearing Vale already offers three responses plus leave.
    # A separate docket keeps both cases available without crowding the HUD.
    docket=spoken(book,2,'docket',
        "I keep the freight papers under the music. Last time they were the other way round I sent a piano to the foundry.",
        [option('Close the docket.')])
    def topic(i,choice):
        branch=docket if i==2 else actor(i)
        book['nodes'][branch]['choices'].insert(-1,choice)
    book['nodes'][actor(2)]['choices'].insert(-1,option("Ask about the orchestra or the crane.",docket))
    for i,t in enumerate(ties):
        w=t.witness
        owner,witness=folk[i][0],folk[w][0]
        start,heard,proof,done=f'thread{i}',f'witness{i}',f'proof{t.room}',f'settled{i}'
        before=f'Ask {witness}'
        middle=f'Find the {t.item} at {t.business}.'
        finish=f'Return to {owner}'
        book['ties'].append(dict(name=t.name,contact=i,witness=w,room=t.room,
                                 before=before,middle=middle,finish=finish))
        def journal(body,need,block=()):
            note(book,t.name+'  /  '+body,need,block)
        journal(before+'. The harbour chart shows their current crossing.',[start],[heard])
        journal(f'{middle} Head for {sites[t.room//4]}.',[heard],[proof])
        journal(finish+'. The harbour chart shows their current crossing.',[heard,proof],[done])
        close=option('Take care.',give=[f'quaymet{i}'])
        request=spoken(book,i,'request',t.request,[
            option(f"I'll ask {witness}.",block=[start],give=[start,f'quaymet{i}']),
            option(f"I'll ask {witness}.",need=[start],block=[heard]),
            option(middle,need=[heard],block=[proof]),
            option('Leave it for now.',block=[start])])
        topic(i,option(t.question,request,block=[heard]))
        topic(i,option(f'Remind me about the {t.item}.',request,[heard],[proof]))
        testimony=spoken(book,w,'testimony',t.testimony,[
            option(middle,block=[proof],give=[f'quaymet{w}']),
            option(f"I've seen it. I'll speak to {owner}.",need=[proof],give=[f'quaymet{w}'])])
        topic(w,option(t.ask,testimony,[start],[done],[heard]))
        verdicts=[]
        for tag,variant in [('crow',t.crow),('hound',t.hound)]:
            label,reaction,reply,memo=variant
            result=tag+str(i)
            outcome=spoken(book,i,tag,reaction,[close])
            after=spoken(book,w,'after'+tag,reply,[option('Take care.',give=[f'quaymet{w}'])])
            verdicts.append(option(label,outcome,give=[done,result,f'quaymet{i}']))
            topic(i,option('How did it go?   /   '+t.name,outcome,[result]))
            topic(w,option(f'How is {owner} doing?',after,[result]))
            journal(memo,[result])
        verdicts.append(option('Give me time to decide.'))
        decision=spoken(book,i,'verdict',t.decide,verdicts)
        topic(i,option(f'I found the {t.item}.',decision,[heard,proof],[done]))

def blue_score(book):
    """A small errand linking the two night jobs to their daytime trades."""
    ludo,viri=actor(6),actor(7)
    for key,title,body in [
        (ludo,'Ludo   /   Gilt Crows',
         "I row for tourists by day. After dark I take the Crows to the cranes. Viri painted a blue stripe on my boat so the Hounds would leave it alone."),
        (viri,'Viri   /   Tide Hounds',
         "Blue cuffs for the Hounds, gold braid for the Crows. Take the coats off and you can see which ones are brothers. Same crooked shoulders.")]:
        book['nodes'][key]=dict(speaker=title,text=body,choices=[option('Take care.')])
    def offer(key,row):
        book['nodes'][key]['choices'].insert(-1,row)
    a,b,c='duetasked','duetreply','duetdone'
    job=spoken(book,6,'lesson',
        "My wife gives music lessons to both crews. Half of them can't read a note. Could Viri put the tune on a strip of cloth? A colour for each sound.",
        [option("I'll ask Viri.",give=[a]),option("Another time.")])
    answer=spoken(book,7,'ribbon',
        "Seven colours. I can do that. Tell Ludo the first strip is free if his wife saves a seat up front. My brother's a Crow. We never get the same night off.",
        [option("I'll take the ribbon to Ludo.",give=[b])])
    done=spoken(book,6,'promise',
        "Two seats in the bow, side by side. I'll take the oars myself. Funny, I've had that blue stripe under my nose for a year. First note of the song.",
        [option("I'll tell Viri.")])
    reply=spoken(book,7,'rehearsal',
        "My brother's come straight from work. He's still got his gold braid on. Hold this end for me. I'm going to sew it right across my sleeve.",
        [option('Enjoy the lesson.')])
    offer(ludo,option("Does your wife still teach music?",job,block=[b]))
    offer(viri,option("Ludo needs a song in colour.",answer,[a],[c],[b]))
    offer(ludo,option("Viri sent you the ribbon.",done,[b],[c],[c]))
    offer(ludo,option("Who took the front seats?",done,[c]))
    offer(viri,option("Two seats in the bow.",reply,[c]))
    note(book,"The Blue Score  /  Find Viri of the Tide Hounds on the harbour chart. Ask about a tune on cloth.",[a],[b])
    note(book,"The Blue Score  /  Take Viri's ribbon to Ludo, the Crows' boatman. Track him on the chart.",[b],[c])
    note(book,"The Blue Score  /  Ludo booked two seats. Viri and her brother can take lessons together.",[c])

def build():
    book=dict(start='',nodes={},journal=[],objectives=[])
    for i,(name,trade,hello,*lines) in enumerate(folk):
        key='dockhand%02d'%i
        def add(s,body,choices):
            book['nodes'][key+s]=dict(speaker=name+'   /   '+trade,text=body,choices=choices)
        leave=dict(label='Take care.',to='',set=['quaymet'+str(i)])
        choices=[]
        for j in range(len(lines)//2):
            label,answer=lines[2*j:2*j+2]
            to=chr(97+j)
            add(to,answer,[leave])
            if i==2:
                choices.append(dict(label=label,to=key+to,need=['islandvote'] if j else [],
                    block=['depotopen'] if not j else ['depotwork' if j==1 else 'depotbeds'],
                    set=[] if not j else ['depotopen','depotbeds' if j==1 else 'depotwork']))
            else:
                choices.append(dict(label=label,to=key+to,set=[] if j else ['island'+str(i)]))
        add('',hello,choices+[leave])
    relationships(book)
    blue_score(book)
    (root/'waterfront.json').write_text(json.dumps(book,ensure_ascii=False,indent=2),encoding='utf-8')
    print(len(book['nodes']),'lines')
if __name__=='__main__':build()
