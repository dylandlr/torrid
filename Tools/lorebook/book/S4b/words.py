# every word of the section that is set here, as in arena4/FINAL.md. do not edit.
def q(s): return s.replace("'",'&rsquo;')
import re as _r
def Q(s):   # straight double quotes to curly, by turns
    n=[0]
    def f(m): n[0]+=1;return '&ldquo;' if n[0]%2 else '&rdquo;'
    return _r.sub('"(?![^<]*>)',f,s).replace("'",'&rsquo;')
FR={k:q(v) for k,v in dict(
clean="Miss E. Varley, confidential enquiries, Notary's Cut, Salt Court, to Mrs. Ruth Cobb, Lens Court, Glass Hill. The December before the sale.",
cord="Harbottle & Nye, Fare Street, for the Relief Bank, to gentlemen with capital. The October before the sale.".replace('&','&amp;'),
car="J. Cropper, conductor, night cars, Old Chimes to Net Wharf, to the depot. Two years before the sale.",
shy="Constable Peter Amble, in plain clothes, to his Superintendent, who sent the slips on. Four years before the sale.",
cup="Canon Aubrey Thrale, the chapel on the steps, City Hall, to his congregation, who asked for copies. The end of the October before the sale.",
dec="Mrs. G. Pomfret, treasurer, to the members of a burial club on Velvet Quay, at the yearly meeting. Two years before the sale, in the winter.",
reg="J. Ostrey, eight, 14 Cordage Street, Net Wharf. One week of the October before the sale.").items()}
clean1=["Mrs. Cobb,",
"You wished to know who is washing your husband. You said that a man can't get clean to the back of the neck on six cups a day, that on Thursdays he smells of soap, and that he will not look at the boy. I followed him last Thursday. You can stop reading where you like.",
"<b>Glass Hill.</b> He left at five with his bread. He gave the bread to a dog.",
"<b>Freight Cut.</b> He did his morning on the cranes with the other Crows. At noon he told the foreman it was his wife's chest again. You have been dying since August, and are very well thought of. A tin came round for the wreath and I put in a copper.",
"<b>The Hanging Court.</b> Everyone goes the long way about, because of the noise the cups make. He went underneath and took his cap off.",
"<b>Bell Street.</b> The wind got up on the quarter, as it does there, and slammed every door in the street. He caught one and held it for me. I had to thank him, and after that I wore the other hat."]
clean2=["<b>High Ward.</b> He went in at the side of the chapel on Hospital Reach. I went in at the front, and paid 8 coppers for the gallery.",
"On the City Hall steps they only pass a cup along. Here they read out from the Book of Losses, in which all the water wasted in Vey is written down, and most of the ladies have baths. They feel it. So on Thursdays at three a poor man is led out in a sheet and sat in a stone basin, and six of them wash him, in forty cups, warm, with the organ playing. They put on old shawls for it, out of a hamper. It is called the Giving Back.",
"They used to have a new poor man each week. I am told that one of them asked for things. Mr. Cobb does not ask for things. He has been the Poor Man since August, at 14 coppers a time, which is five more than the cranes pay for a whole day. They like him not to eat beforehand, for the ribs. He keeps his eyes shut and his hands on his knees. The lady who does the neck told me that he is a widower.",
"So there is no woman, in the sense you meant."]
clean3=["When the ladies have gone in to tea the verger draws the basin off by a tap at the back. He bottles it and puts on a blue wax seal, and sells it at the yard door, 2 coppers, as Chapel Water, for children with fever.",
"Mr. Cobb has to leave by the same door. He came out with his collar up, and then he went back in, and stood behind it until one of the women had been served and was gone. She had on a brown coat with an odd button.",
"When you engaged me you were kind enough to pour me a drink. It was out of the boy's bottle, and I said I couldn't, and you said it was doing him so much good that you never missed a Thursday. I noticed the seal. I also noticed your coat.",
"I would not go on with it.","E. Varley"]
sums=[("Trams,","2 coppers"),("Gallery,","8"),("Your wreath,","1"),("Fee,","2 silver")]
cord0="<b>NET WHARF.</b> To let furnished, in one hand, a street of forty-one houses."
cord1="Former tenants now in safety. The first street in Vey so favoured. By degrees from the harbour end, then the last nineteen houses in a night, and the contents in consequence very much as in use. Safety from what, no part of our instructions."
cord2=[("Hall.","Sea water twice daily, to the third stair. Cooling."),("Kitchen.","Range. Table, laid for two. One cup, named, now void."),
("Front room.","Bed on pulleys. Door frame marked in feet and inches, with dates, as far as 4 ft. 1. Suitable for continuation by an incoming family."),
("Back room.","Fitted cupboard, painted green, of good depth. Locked. Key on the inside. A knock from our Mr. Nye on Wednesday, with his name and business. No reply."),
("Water.","None from Thursday, the street being empty."),("Neighbours.","None."),("School.","Closed.")]
cord3="<b>Rent.</b> 10 coppers the room usual hereabouts. For the 123 rooms together, 100 silver the week."
cord4="<b>SLIP. Second inspection, the Monday following.</b> Cupboard at No. 14 now open. Empty, and exceptionally clean. Room for six coats and a broom. Some writing on the inside of the door. One coat of distemper ample."
rule6="Rule 6. An article found in a car belongs to the district it is found in, and must be handed in there."
car=[("ARTICLE.","Man, one, seated, window side. About sixty. Clean collar, good boots. Ticket to Net Wharf, paid, 2 coppers. Went to wake him and he was cold."),
("HANDED IN AT:",""),
("OLD CHIMES.","Beadle says he must have died moving, so he is the next stop's."),
("GLASS HILL.","Bottle works. The woman who does the sand baths leaned in and scrubbed his face and hands for nothing."),
("KETTLE MILE.","Butcher offered a hook in his cellar, 10 coppers a week."),
("COLD FOUNDRY.","Shut. A man with blue hands came to the gate and told me there was nobody there."),
("BELL STREET.","The wind took his hat. Porter from the Charity Hospital was very sorry, they could only take him ill."),
("FREIGHT CUT.","No."),
("VELVET QUAY.","Miss Harker, who sings at the Ruby Wake until four, sat down by him and went to sleep on his shoulder. I did not like to say anything. She told me he was the only gentleman on the line."),
("CITY HALL.","They wanted his cup, to get his name. There was none on him. The night clerk says you can't strike a man off the roll until he is on it. Gave me the form for a birth."),
("THE AQUARIUM.","Rang twice."),
("SAFFRON MARKET.","Setting up. Offered 2 silver for the boots."),
("NET WHARF.","End of the line. Sea in as far as the second step. Rule 9, articles left at the terminus go back to the depot, at Old Chimes."),
("SECOND NIGHT.","Same stops. Charged him 2 coppers."),
("THIRD NIGHT.","Same. No smell, it is a dry city. The regulars say good evening to him."),
("FOURTH NIGHT.","Inspector rode with us from Kettle Mile. Tickets all in order."),
("FIFTH NIGHT.","Claimed, by Miss Harker.")]
claim=[("Relation to article:","\"We've been travelling together.\""),("Name of article:","She had a good look at him and said Harold."),("Owing:","8 coppers, for four nights. Paid, in halves.")]
car9=["She is in a burial club and thinks they will stretch.","His hat turned up. It was against the clock doors at the top of Bell Street, with thirty others."]
sl1=["<u>First Sunday.</u> Unlicensed preaching, ringing loft, fourth tower, Old Chimes. Shutters closed. The preacher is Barnaby Sleath, thirty years a bird-catcher on the salt flats. I got this down on my cuff.",
"\"Rain is shy. Thirteen years you've stood out in the road at noon, when the cloud comes over, with your faces up and your buckets held out. I never took so much as a sparrow like that. If you want a thing to come to your hand you go in and shut the door. You sit close. You keep warm. And you <u>don't look at it.</u>\"",
"He won't be counted. He says rain never comes near anything that has been counted. They won't touch the tap, tap water being measured, and drink a laundress's wringings, 2 coppers a cup, which taste of pears. I had one, so as not to be remarked on.",
"36 present."]
sl2=["<u>Fourth Sunday.</u> 38. Same sermon. Most have got a cough and he is glad of it. Brass moths all over the outside of the shutters. My wife asks if I am getting a chest."]
sl3=["<u>Ninth Sunday.</u> 41, counting a man who had come about the stairs. We sat very close. At noon he had the shutters opened a hand's breadth, so that it could smell us, and told us to keep our heads down. Then a child said oh.",
"I went to the gap with the others. I ought to put that in. The cloud had gone dark underneath, over our tower and nowhere else, and it was coming down out of it, slantwise, quite fast. It got thinner all the way and had dried up before it was at the roofs. A woman near me ran to get her washing in. It was Sunday and she had none out.",
"Mr. Sleath had his face to the wall the whole time. He was shouting at us not to look. I made it a minute and a half.",
"He has told them it was their own fault and they quite see that. No offence disclosed.",
"I ask to be kept on this duty."]
memo="<b>GAUGE OFFICE to the Superintendent.</b> Thank you for sight of these. Mr. Sleath is not to be troubled. A free soup kitchen will open on the ground floor of the tower, Sundays at eleven. The soup will be made with tap water. Constable Amble should have a blue lozenge for that chest, night and morning. He need not write so much. We only want the number."
sl4=["<u>Tenth Sunday.</u> 33."];sl5=["<u>Eleventh Sunday.</u> 24. It is pea."]
sl6=["<u>Twelfth Sunday.</u> 15. Mr. Sleath preached on patience. He said somebody must have counted.","He asked me straight out did I know who. I had the bowl in my hand."]
ser=[["My text is from the Book of Losses, under Sunday last. <i>At the chapel on the steps, one cup. Drunk.</i>","Is there a rebuke in that? I can find none, so I must supply it myself.","One cup of clear water, which the verger draws on Saturday, sets out from this rail, goes from hand to hand along every pew, and comes home full. I have watched a docker, in August, hold it under his chin with his eyes shut, and pass it on."],
["Last Sunday it came home empty.","It had got as far as the seat beside the door, which is free. Some of you saw him. He took it in both hands, as we teach, tipped it right up, and drank it to the bottom. The lady next to him was waiting with her hand out. He gave it to her."],
["I went down. I was not angry. I asked if he knew what he had done, and he inquired if it was every Sunday or only this one. I asked his name. He stood up, put his arms by his sides and said, \"Ostrey, J., present.\" He added that his mother was just outside. The verger looked, and she was not."],
["He had no cup of his own. What is one to do? The registry cannot look into a child who is not entered. I wrote a note to a gentleman who takes an interest. The boy slept in the vestry. There were nine biscuits in the tin that night, and in the morning he told me that there had been four. He was in some anxiety about the tide, and the verger very sensibly locked the door."],
["The gentleman came on Monday, and had thought to bring a cup with him. He carries them in a fitted case, eleven loops by four, a good many of them filled. The boy's own name was to go on it. He spelt it out for the gentleman twice, and asked whether Miss Sayle at his school could be told. I have not heard since, and I take that for good news."],
["Three of you have written to say that he might have been given another. Would those friends count the pews? If everyone thirsty were to drink, the cup would never get past the second row.","Where, then, was the fault? I have lain awake over it, and I find that it was ours. We had put the cup within his reach.","Mrs. Strake has most generously given a lid."]]
acc=[("Subscriptions","244"),("Gift to tea fund, Mr. Stote","8"),("<em>Less</em> clean sand, 12 members rubbed down","24"),("<em>Less</em> sinking off Ten Rings, 4 members","24"),("<em>Less</em> trams there, two friends each","16"),("<em>Less</em> onions, for those who can't spare the tears","1"),("<em>Less</em> cake","9"),("In hand","178")]
dec=["<b>A word on sinking.</b> Members will ask why twelve were rubbed down and only four paid for. The other eight had no cup and no papers. Mr. Stote, our undertaker, will not take a copper for that sort. That is <s2>48 coppers</s2> saved.",
"He fetches them himself, after midnight. He would rather friends did not come. He sews them up in his own canvas, pitched inside and out so that no water can get in. I call that thoughtful.",
"The 8 coppers were for Mr. Hurrell, who was stout.",
"<b>Guests.</b> One. Harold, brought by Miss Harker off the night tram. Already rubbed down, at Glass Hill. No papers. Mr. Stote was very willing.",
"<b>Questions.</b> Miss Harker said that she had walked behind the cart, not liking Harold to go by himself. It should have kept along the harbour to Ten Rings. It went up Bell Street and in at a door beside the clock, and she sat across the road until it was light. She said there is nothing down there but the city's tank, with the last of the rain in it, and that is sealed. She asked what he wanted with a tank.",
"The Treasurer said that we could hardly ask a man his business when he was not charging for it."]
reg=[("Mon.","Tarrant, moved. Roe, moved. Fitch R., moved. Fitch I., moved. Ostrey, present."),("Tues.","Ostrey, present. Tide came twice. Had the bread."),("Wed.","Present. A man knocked. Mum says not for anybody. He said please."),("Thurs.","Present. Tap has stopped."),("Fri.","Present. That was the jug."),("Sat.","<s>Present.</s> Late. Went next door for a look. Had their jam."),("Sun.","Gone over the bridge to the chapel. Miss Sayle said they hand round a cup. Back before the tide. Please put this down as leave.")]
