# every word of the section that is set here, as in arena4/FINAL.md. do not edit.
def q(s): return s.replace("'",'&rsquo;')
FR={k:q(v) for k,v in dict(
vey="Miss Adela Stroud, ninth edition, for the tram passengers of the Steam Office; two years before the sale. The pencil belongs to a packer from Net Wharf who bought the book second-hand, two months before the sale.",
stair="The tenants of Lens Court, Glass Hill, to one another. The November before the sale.",
fam="The Hanging Court, to anyone waiting underneath it. The enamel is sixteen years old at the time of the sale, the pencil about one.",
cup="A forger in Brassworks, to a customer who has paid 20 silver. A year before the sale.",
shelf="Kept by S. Tench, Friday collector for the Gilt Crows' Burial and Benefit, on a tenant in the old mine, past Kettle Mile. Seven years before the sale.",
coat="Two mothers who have never met. Mrs. Stent, Dyers' Close, is married to a Tide Hound; Mrs. Garside, Pilots' Row, to the foreman of the Gilt Crows. The autumn before the sale.",
doors="The Skipping League, to its members; filled in by Tace, aged nine, Tallow Steps, Kettle Mile. Nine years before the sale.").items()}
TOC=[q(x) for x in ["Vey in a Day","Somebody on This Stair","To Families","With Your New Cup","Shelf 1140","Pinned Inside a Coat","Twelve Doors","Why He Comes Home Clean","Cordage Street, the Whole","Found on the Night Car","Rain Is Shy","On the Cup That Came Back Light","The Decent Friendly","Register"]]
# guide leaves: (hour, print) or ('p', pencil); <b> is the guide's own bold
leaves=[
[("","Take one day and your own cup. Look up at noon, when the cloud comes over, and look down again before anybody older than you has noticed."),
 ("7.00","<b>NET WHARF.</b> Arrive with the tide, which comes into the ground floors twice a day. Walk along Cordage Street for its very clean children."),
 ("p","All Cordage St gone. Board up, TO LET. I was on nights. They had my name at the barrier and one seat. I said there are two of us. He said not on here there's not. 11 weeks getting back. Got in at 14. They have painted")],
[("8.00","<b>SAFFRON MARKET,</b> by the north bridge. Do not ask for saffron. Eat crab, one copper."),
 ("p","Showed them his cap. No"),
 ("9.00","<b>THE AQUARIUM,</b> next south. Sit in the only cool room in Vey. Do not stare at the couples in front of the eels."),
 ("10.00","<b>CITY HALL,</b> by the middle bridge. Cups are issued here, one to a name. On a Sunday, hear the service in the chapel on the steps, at which a full cup is passed along the pews and nobody drinks."),
 ("p","Registry. Cannot look for a boy who is not entered"),
 ("p","Chapel. Verger says YES, a boy, October. A gentleman came for him. What gentleman")],
[("11.00","<b>VELVET QUAY</b> for theatres, then <b>FREIGHT CUT,</b> by the south bridge. Nod to the dockers, who are Gilt Crows by day and Tide Hounds by night. Refuse the man with the hot-water bottle. Water without the blue in it is a crime, and his is usually tap."),
 ("12.00","<b>TEN RINGS,</b> the old harbour stair. Go down to the last ring, where a strip of the deep sea lies black and ankle deep. Let in a copper ball on a string, and pull it out flat. Hold on to children."),
 ("1.00","<b>THE HANGING COURT,</b> slung on chains over a dry canal. Watch from the bridge while the judges are let down through the roof in a cage. Do not go underneath."),
 ("1.30","<b>OUTER TRAM.</b> Pass SALT APRON, where the sea is boiled for our water, and the COLD FOUNDRY, shut since the war."),
 ("p","It is not shut. I packed there 6 years. What do they think turns the kids' tongues blue")],
[("2.30","<b>KETTLE MILE,</b> for the boiler houses. Put your hand on any wall, and take it away again."),
 ("4.00","<b>HIGH WARD,</b> at the top of Bell Street. Lower your voice. Admire the Charity Hospital, and the retired ministers behind their hedges of painted tin."),
 ("p","Old gentleman at a gate let me tell him all of it. Said it was very much regretted. Went in"),
 ("","Cross to the LOW GARDENS for the tomatoes. Each has four cups a day and its own number."),
 ("p","four. and a number"),
 ("4.45","Walk south, the BRASSWORKS on your right, DYERS' CLOSE on your left. Read the gutter to see what colour has work.")],
[("5.20","Look up at PILOTS' ROW, right, where every front door is ten feet above a river that has gone. Button your coat for SALT COURT, left, and its fourteen pawnbrokers."),
 ("6.00","<b>THE EXCHANGE.</b> Turn round. Under the street you have just walked lies the last rain, sealed, with the forty-three who drowned the day it fell. Gentlemen, uncover. Then hold on to the hat. On each quarter-hour a wind blows up the street to the great clock, and all the doors go at once."),
 ("p","Grating in the road. Lay down and listened on the quarter. Feet. A lot of feet going upstairs and not getting there. Constable says that is the clock"),
 ("","Catch the 6.10. You have now seen everything."),
 ("p","Kept back half a cup. Going home to see what is under that paint")]]
st=dict(a="NOTICE. Some person on this stair is running water between one and three in the morning. There is one tap to nine households and it is locked at ten. I know what water sounds like.",a2="E. Pruett (Miss), second front",
b="Its over my head and I am third so its Dacres or its God",
c="My husband came in Thursday with a CLEAN NECK. I did not wash it. If she is on this stair I will find her. Mrs. Cobb",
d="We have all seen it Mrs Cobb its lovely",
e="The Water Office gives 5 silver for information. I should be sorry if it came to that. E.P.",
f="Please it is only peas. Dad was forty years on the river and he can't settle without it. I tip a pound of dried peas down the copper lid, slowly, and he thinks it's raining. I will try to do it more quietly. Lucy Dacre, fourth back",
g="I thought it was rain. I got the baby up",
h="They were for our dinner as well.",i="One had a duty to ask. E.P.",j="Nice hat Miss Pruett",
k="Dad went on Saturday about four. Thank you to those who sat. He wanted to know who had stopped it.",l="THEN WHO WASHED MY HUSBANDS NECK")
fam=["No person is hanged here. That was given up as cruel.","The cup is holed and hung on chains beneath the court. Its owner leaves by the front door.","The usual term is nine days.","You may stand below and call. You may not throw things.","Anyone who gives water to a person whose cup is hanging will have their own hung beside it. Couples are hung together if there is room.","When the term is up, the owner may come in person, and the cup is mended free.","Cups not collected go to the hangman."]
fam2=["its been nine days what if he cant come","Round the back, love. Bring something with his name on."]
cup=["Your name is now <b>Leonard Askew</b>. Packer, Glass Hill, 38, left-handed. He passed on Sunday in his sleep and nobody has been told.",
"The cup is genuine. We had it from the hangman. The hole is stopped with pewter, so keep it off the stove. The old name has been beaten flat and yours struck over it. The first E sits high. Our own E was left on a tram, and that one is borrowed.",
"He always drew at Glass Hill, where they know his face. Go to Shuttle Row. The guard there keeps his thumb in each cup as he fills it, down to the first joint, and sells what it saves him. He will not be looking at you.",
"There is a sister. She has had 2 silver, and asks if you would come to dinner once, so that she can hear somebody answer to it.",
"Should you meet another Leonard Askew, he is also ours, and we apologise. He has the even days."]
sh0=("THE OLD MINE. Shelves for the departed, by the week."," Dry and level. No digging. 2 coppers, Fridays. One person to a shelf.")
sh1=[("Tenant:","Arkle, D., deceased. Hill person. No cup."),("Paid by:","Widow. One daughter, eleven.")]
shA=[("Week 1.","2 paid. Widow swept the shelf herself."),("2.","2 paid. She asked could he have a lamp. Lamps are 1."),("3.","2 paid. No lamp."),("4.","Nil."),
("5.","4 paid. She has sold his boots. I had thought he looked different."),("6.","2 paid."),
("7.","2 paid. Found widow and girl asleep on the shelf under, 1141. They have given up their room, it was 10 a week. Told her 1141 is 2. She said that is for the dead, it says so in the front. Looked. It does."),
("8.","2 for him. Nothing for them. Frost on the back wall at that end. There never used to be.")]
shB=[("9.","2 for him. She asked could they have his blanket. It is their blanket."),
("10.","2 for him. The House has made a rate for the living. It is 4, as they use the steps."),("11.","4 for them. Nil for him."),
("12.","4 for them. Nil for him. That is two weeks. Notice to quit has to be given to the tenant so I read it out to him. The girl held the light."),
("13.","Undertaker came from Bell Street. He gives 4 for a grown one, if there was never a cup. Wants to know how much room they take up. That clears the arrears."),
("","Widow asked where he was going. Undertaker said, into water. I said what water, and he said mind your book."),
("","He told her it was clean, and well over his head. She thought he was having a joke with her. Then she sat down. She said Davy used to swim. He had not been wet to the neck since they came down from the hills."),
("","1140 swept and to let."),("","1141, paid 4.")]
sl1=("THE TWO HOUSES, FREIGHT CUT.","One crane, by day the Crows', by night the Hounds'. That neither may harm the other's tackle, each lodges a child. The Hounds' boy sleeps at the Crows'. The Crows' girl is kept days at the Hounds'. They change at six and six. If anything is short the child stops where it is.")
ct=dict(a="Who ever has got my Jem nights. he come back rubbed all over with goose fat I can rub my own son. and I told him its a holiday so what have you told him",
b="He was cold. He told my Lottie he is a hostage. He had to spell it for her. G. Garside, Mrs.",
c="your girl has been in my vats she is blue to the elbow and it dont come off so dont start. I send him with bread for two so who is having the other half",
d="He puts it by in our boot box. I have not said I know. He came with no cup. Please send it.",
e="HE HASNT GOT ONE. why do you think it was him they picked. they are not going to send one the water office would come round asking for are they. has yours",
f="No.",
g="None of ours had that pin. My husband has been on his knees on that quay with a lamp since Tuesday. 9 silver is twelve days money we have not got it we have not got ONE. You wake your man up and you tell him that is a boy of seven he is going to swing out over the black water with everybody stood there. I will come down there I will burn it I will burn the crane and the quay and your house I know which one it is. What sort of a woman are you. Is he eating",
h="He is eating. I went in the boot box for his bread, to see was it mouldy. The pin was under it in one of my husband's socks. I can't say so to anybody and I can't be seen to bring it. Lottie is coming to you at six the same as always. Feel along her hem.",
i="Got it. my man has run up with it now he is to say it was in the net. I give her the liver",
j="They have been for my little one instead. He is four he bites when he is frightened he dont mean it. Is it you he is coming to")
rhyme=["Pilots' Row has a boat for a roof,","Salt Court wants it in ink for proof,","Brassworks, hammer it, Dyers' Close, blue it,","High Ward, sip it, Low Gardens, chew it,","Cold Foundry's shut, so who lit the fire?","Kettle Mile, slide on it, Glass Hill, higher,","Down to the sea, and the sea's gone out.","How many cups in your house? SHOUT!"]
rule="Skip behind somebody your own size. Sing it. If they go quiet at SHOUT, see which door they go in at. Chalk one round nought on the post. Never knock."
box=["under our stairs. a boy","bakers. He sleeps in the flour","twins, does that count 2","coal hole","girl with a goose","her that was sick","he said he had got a cup but he went red","over the stables","Dot. She thought I came to play so I did a bit","Dots cousin","top of the steps, he can't skip he has a bad leg I just asked him","ours"]
