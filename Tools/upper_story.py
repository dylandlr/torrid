"""Author the six house enquiries and the nineteen upper-room discoveries.
The first sixteen citizens' records are kept intact. Run before ward_cast.py.
"""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]/'Content'/'Story'
cases=[
('Nessa','Apothecary','The Borrowed Drop','00_2',
 "I've got eleven little blue bottles and twelve people who'll swear they brought me one. Go on. Count them yourself.",
 'Where do you keep the receipts?',
 "Try the Rain Laboratory. Second floor above Charity Hospital. Check the little gauge under the window. My sister used to post her sums there.",
 'What was in the missing bottle?',
 "The first rain that ever fell on my sister's hands. She kept it for her boy. He was born after the clock stopped.",
 "Half a drop in each bottle. Clever girl. If I let the hospital publish her figures they'll put a price on every half drop in this ward.",
 'Publish the measurements under her name.', "Then I'll write her whole name. She hated the way they put a man's initials on her work.",
 'Give the notebook to her boy.', "He's got her fingers. Watch what he does when you give him a pencil."),
('Pavi','Orchard keeper','Nine in a Row','03_1',
 "I planted a whole row for my wedding. We split up before the fruit came in. Now a clerk wants to know which of us owns the shade.",
 'Show me the planting record.',
 "Upstairs at the Seed Exchange. Look at the tray in the Seed Library. We used to scratch our initials in the bottom with a nail.",
 'Why claim the shade?',
 "Market women pay to set up under a pear tree. Even on a cold day. People like to buy a pear where they can see its mother.",
 "Nine names? Oh. The children must have signed when they helped us plant. Half of them have stalls down there now.",
 'Put the row in the children’s names.', "They'll charge me double for a stool. Fair enough. I'll go tell them.",
 'Leave the row open to any seller.', "Then we'll have to bring our own chairs. I'll put two out. She still comes by on Fridays."),
('Corin','Bell tuner','A Minute in Brass','08_1',
 "Put your ear here. Hear that second note? I filed it out on Monday. By Tuesday it was back.",
 'Where can I check the time?',
 "The Clock Inspector keeps a watch in his Regulator Room. First floor up. Tell me where the little hand stops.",
 'Are there two bells?',
 "One bell. Two shifts. A man gets paid when his shift ends. I know a lad who's been standing in a doorway for seventeen years.",
 "A minute short on every hour. Enough stolen time to pay the apprentices. Or enough to give them all a day off together.",
 'Pay the lost wages.', "I'll get the copper scales. Last time we did this they counted the weight of the bags.",
 'Ring a day of rest.', "Get your fingers in your ears. I've been waiting half my life to play this one."),
('Elva','Block printer','A School of Mirrors','10_2',
 "I'm getting complaints about the alphabet. Apparently a child at the laundry reads better than her teacher, provided she stands backwards.",
 'Where did she learn?',
 "Take the lift up twice in the Roll School. There's a lesson lamp in the Lantern Classroom. See what the glass says.",
 'Why teach through glass?',
 "Ossa's girls work through dinner. If I hang the letters in the school window they can read them in the rinse water.",
 "A whole page in her own hand. She wants me to print it. Only, if the owner sees her name, she'll lose her place.",
 'Print it as a lesson by the whole class.', "A hundred copies. I'll take the first bundle down to the trough myself.",
 'Make one private copy for her family.', "I'll bind it in blue. Her mother keeps all the blue things in the house for Sundays."),
('Rusk','Net mender','The Last Mailbag','13_2',
 "Found a letter in my net. Dry as bone. The address just says, to the man on the wrong boat.",
 'Where did the mail come from?',
 "There's a leather pouch above the Fare Office. Dispatch Office, two floors up. See if the lining's torn.",
 'Why would somebody post a letter on the water?',
 "A pilot throws the mail ashore when he knows he won't make the landing. You can get a fair distance with a good arm.",
 "That's my stitch along the tear. So the wrong boat was mine. I could take this down to the widows. Or we could let them sleep.",
 'Read the names at the landing.', "Stand next to me when I do it. I can say the first three. I know I can.",
 'Leave the letter sealed at Reed House.', "I'll put it by the little ferry. A person ought to choose when they hear a thing like that."),
('Sela','Salt assayer','The Light Weight','16_1',
 "This balance tips towards the poor. The bank would like me to correct it. I'd like to know how it learned the trick.",
 'Where are the payments counted?',
 "First floor up at the Relief Bank. Find the abacus in the Counting Room. The white beads are supposed to be salt.",
 'What does a bead buy?',
 "A hot meal. Two if you work in the kitchen. My father used to cut his bead in half and ask for two bowls of broth.",
 "Shells from the kitchen floor. So that's how she fed the night shift. Now I have to sign the inspection.",
 'Certify the lighter measure.', "As weighed in the presence of a witness. There. Nobody ever asks what a witness weighs.",
 'Enter the night shift on the official roll.', "I'll need their names. Sit with me while I write them down. You can have the other half of my bread.")
]
objects={
'00_1':('Cloth rabbit',"A loose seam holds a visiting card folded into quarters. On the blank side a child has drawn two people in beds. A line of stitches joins their hands."),
'00_2':('Rain gauge',"A notebook under the gauge lists twelve gifts, each divided into two equal measures. Eleven donors took their share home. The last half drop went into the water for the nursery. The page is signed Ada Pell."),
'01_1':('Bundle of mint',"The last green leaves are tied up in a strip of old shift roster. Each new name has been stitched over another. Rub the leaf and a cold, sweet smell comes off the paper."),
'03_1':('Seed tray',"Nine scratched names run across the underside. Two adult signatures take up the first inch. Seven smaller hands have used the rest. One letter has roots."),
'05_1':('Glazed jar',"The kitchen counts time by jars. This one is labelled First Winter, though the fruit inside is fresh. A curl of pear skin forms a question mark beneath the wax."),
'06_1':('Tuning fork',"Three dents along the stem are spaced exactly a thumb apart. A note says to strike it once for work and twice for a birth. The second instruction has nearly worn away."),
'07_1':('Paper wing',"A moth traced in charcoal carries a list of deductions. The paper has been cut along the fold. Open it flat and the deductions become a pair of eyes."),
'07_2':('Unfinished game',"Both players have left a piece in reserve. The house rule is pencilled on the underside of the board. Whoever wins must wake the other for the morning shift."),
'08_1':('Inspector’s watch',"The small hand stops at fifty-nine. The inspector has entered the missing minute as polishing time, once every hour, on both shifts. No apprentice has signed for the pay."),
'09_1':('Shuttle',"A strip of thread the colour of wet slate has been worked through the teeth. In tiny knots the weaver has recorded the width of a child's wrist."),
'10_1':('Chalk slate',"Someone has copied the word passenger until the slate ran out of room. The last three letters are on the frame. Below them, a teacher has written a single word. Welcome."),
'10_2':('Lesson lamp',"Letters scratched backwards into the glass throw a paragraph across the far wall. A girl at the laundry has written about the colour of a clean sheet before anyone lies in it. She asks for a printed copy."),
'12_1':('Toy ferry',"The place where a pilot should stand is smooth from a thumb. Hessa made the last seat slide on a brass pin. A child could move it from one bank to the other without upsetting the passengers."),
'13_1':('Cut fare',"Two halves of a token fit together around a notch for string. One bears the fare collector's initials. The other has a baby's tooth mark at the rim."),
'13_2':('Mail pouch',"The lining is torn. A net maker has closed it with a knot that tightens in water. Under the seam is a duplicate passenger list for the night the boats changed berths. Rusk is named as pilot."),
'14_1':('Compass',"North is marked with a fleck of red enamel. Someone has added another point to the compass rose. A little house, no bigger than a grain of rice, lies somewhere west of the harbour."),
'15_1':('Petitions',"Each roll is tied with a different length of blue ribbon. The shortest asks for a single cup of water. It has been waiting the longest."),
'15_2':('Clerk’s stamp',"The word refused can still be read around the edges. A patient hand has filed the middle letters away. Pressed firmly, the stamp now leaves a frame for a thumbprint."),
'16_1':('Abacus',"The white beads are hollow shells cut down in the kitchen. Each weighs half a salt bead. The extra meals went to cleaners and stokers whose names never reached the day roll.")
}

floor_labels={
    "00_1": "Convalescent Ward",
    "00_2": "Rain Laboratory",
    "01_1": "Mint Drying Loft",
    "03_1": "Seed Library",
    "05_1": "Preserving Kitchen",
    "06_1": "Tuning Gallery",
    "07_1": "Pattern Room",
    "07_2": "Apprentice Dormitory",
    "08_1": "Regulator Room",
    "09_1": "Weaving Loft",
    "10_1": "Copy Room",
    "10_2": "Lantern Classroom",
    "12_1": "Hessa’s Room",
    "13_1": "Token Workshop",
    "13_2": "Dispatch Office",
    "14_1": "Pilots’ Lodging",
    "15_1": "Petition Archive",
    "15_2": "Hearing Chamber",
    "16_1": "Counting Room"
}
def build():
    base=root/'neighbors.json'
    data=json.loads(base.read_text(encoding='utf-8-sig'))
    rooms=dict(start='',nodes={},journal=[],objectives=[])
    for code,(name,body) in objects.items():
        rooms['nodes']['loft'+code]=dict(speaker=name,text=body,choices=[{'label':'Leave it as you found it.','to':'','set':['exam'+code]}])
    for i,(name,role,title,room,hello,ask,request,why,history,decide,opt1,end1,opt2,end2) in enumerate(cases,16):
        tag=str(i)
        met='met'+tag
        case='case'+tag
        final='solved'+tag
        proof='exam'+room
        key='neighbor'+tag
        def line(suffix,body,choices):
            data['nodes'][key+suffix]=dict(speaker=name+'   /   '+role,text=body,choices=choices)
        def pick(label,suffix,marks=(),need=(),block=()):
            return dict(label=label,to=key+suffix if suffix is not None else '',set=[met,*marks],need=list(need),block=list(block))
        leave=pick('Leave.',None)
        line('',hello,[pick('I found the evidence upstairs.','c',[case],[proof],[final]),pick(ask,'a',[case],block=[final]),pick(why,'b'),pick('How did it turn out?','d',need=['first'+tag]),pick('How did it turn out?','e',need=['second'+tag]),leave])
        line('a',request,[pick('Tell me more.','b'),pick('I’ll look for it.',None)])
        line('b',history,[pick(ask,'a',[case],block=[final]),pick('I found the evidence upstairs.','c',[case],[proof],[final]),leave])
        line('c',decide,[pick(opt1,'d',[final,'first'+tag]),pick(opt2,'e',[final,'second'+tag]),pick('Give me time to think.',None)])
        line('d',end1,[leave])
        line('e',end2,[leave])
    for tag in sorted({room[:2] for room in floor_labels}):
        choices=[dict(label="G     Street level",to="@room"+tag+"_0")]
        for code,label in floor_labels.items():
            if code.startswith(tag):
                choices.append(dict(label=code[-1]+"      "+label,to="@room"+code))
        from water_story import bridges
        for start,end,title in bridges:
            if int(tag) in (start,end):
                choices.append(dict(label="Bridge    "+title,to="@room"+tag+"_3"))
        choices.append(dict(label="Step away.",to=""))
        rooms["nodes"]["hoist"+tag]=dict(speaker="House lift",text="A row of enamel buttons sits below a bell pull.",choices=choices)
    for dest,book in ((base,data),(root/'upstairs.json',rooms)):
        dest.write_text(json.dumps(book,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(data['nodes']),'resident lines and',len(objects),'upstairs discoveries')
if __name__=='__main__':build()
