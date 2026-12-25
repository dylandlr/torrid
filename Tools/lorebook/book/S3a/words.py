# every word of the section that is set here, as in arena3/FINAL.md. do not edit.
import re as _r
def q(s): return s.replace("'",'&rsquo;')
FR={k:q(v) for k,v in dict(
pip="Neve, eleven, to the fourteen other children who draw their water in Dyers' Close under the name of the dyer's daughter. The summer before the sale.",
pair="Sela, assayer at the Relief Bank, to Stores, and back again. Ten years before the sale.",
wager="Amos Tull, who gauges the city's last rain, and Sela of the Relief Bank, to whoever holds the stakes. Entered seven months before the sale, settled two months before it.",
cert="Signed by Iona, roll clerk at the ferry landing. Returned with corrections by Berrin Linn, Linn Lane, to the Relief Tribunal, Salt Court. Seventeen years before the sale, ten days after the ferry was lost.",
friday="F. Graul, pawnbroker, Salt Court, who by law must take a statement from anyone presenting a ticket that is not his own. The speaker is Sef Linn, rigger, aged twenty-seven. Six weeks before the sale.",
mint="Ada Pell, gauge clerk, working out a sum for the Minister's office, seventeen years before the sale. The ink is her sister Nessa's, apothecary, three years after.",
ossa="Ossa, laundress, Bell Street, to her customers. The month before the sale.").items()}
TOC=[q(x) for x in ["How to Be Pip","The Sixteenth Pair","A Wager","Certificate of Drowning No. 31","In Friday, Out Thursday","To Tie the Mint","Ossa's Prices","Sums on a Lozenge Box","Noises in the Pipe","At the Wedding of Nan Cutler","The Crossing, Written Out for Mind","Shall We Stop Another Year","This Is Still Walter","Corrections to Forty-Three Certificates"]]
# (number, text); [d]..[/d] is Dara
pip1=[("h","LEARN THIS AND GIVE IT BACK. Do not take it to the tap."),
("1.","There is one cup and it says PIP VALE. There are fifteen of us. When you have the cup you are Pip. Say it as if you are bored. Your cuff says PIP on the outside and your own name on the inside. You can look at it. Not in the queue."),
("2.","Pip died when she was six days old but the water office never heard, so she is sixteen. If they say you don't look it, say it's the bluestone. Boys have a sore throat."),
("3.","There are three taps and they never talk to each other. Lio is seven so Lio only goes to the Dry Quay, where the man doesn't lean over. If there is a Pip in front of you, go home. DO NOT WAVE."),
("4.","Three taps is eighteen cups. NEVER draw all eighteen. Somebody at the water office might be able to add. So every day somebody goes without and it is on the door who. [d]It was me Tuesday AND Friday. Dara[/d]"),
("5.","One cup in six is Mrs. Vale's. Dara asked what for. Mrs. Vale said for the lend of the name. Dara said well Pip's not using it. Then Mrs. Vale had to go and see to a vat. [d]I only said.[/d]"),
("6.","School. Pip has to go or they send a man. Her report said she has grown nine inches since Tuesday and takes both parts in the singing, so only go if you are near the size of the last one. Miss Frayne knitted for the real Pip and got it back at the end of the week, washed. When she calls the register she looks out of the window.")]
pip2=[("7.","If a girl with a little book asks have you got your own cup, you have. If somebody is skipping behind you, don't go home. Go round and round the market until they are called in for tea."),
("8.","If there is a round nought on your doorpost in blue chalk, rub it off with bread. Then eat the bread. We did it for the two boys over the yard and they went anyway. There is a man in that room now who says it was always his."),
("9.","If Mrs. Vale says the blue won't take, or this wool is greasy, there is somebody in the shop. Stay in the cupboard. If she says it and there is NOBODY in the shop, go and stand near her."),
("10.","They might ask what Pip likes. We never settled this and Lio has been saying sausages."),
("lio","I LIKE SAUSIGES"),
("","I asked Mrs. Vale what to put. She took the pencil and it broke."),
("iri","The lamp. If you carried it across the room she would turn her head. She did it on the fifth day and the sixth"),
("","So stop saying sausages. Everybody change it to the lamp."),
("11.","Nobody has to be Pip in here. In here you are")]
names=[("NEVE","h-neve"),("DARA","h-dara"),("LIO","h-lio")]+[(n,f"h-k{i+1}") for i,n in enumerate("TAM WREN OLLY BIRDIE JOSS PIKE SUKE HAL ESME CORBY MINNOW".split())]
pair=[("p","Wanted:"),("e","Gloves, white cotton, one pair."),
("s","You have had fifteen. They last a year. Where are they"),
("e","In the files. Each pair was worn once, to close a pension from the ferry <u>Little Mercy</u>, and was put away with it. I should not care to put them on again."),
("s","What is wrong with the files"),
("e","Nothing. The widow is informed that her pension has lapsed on review. I conduct the review. The date is supplied to me by another office, and I have asked what happened on it."),
("s","What did"),("e","I was told that it is a date."),("s","Who is this pair for"),("e","Mrs. Lomax. Today.")]
cert=[("Name.","Odo Linn.","yes"),("Occupation.","Fare keeper, ferry <u>Little Mercy</u>.","yes"),
("Place of death.","The river, a lock having failed, with forty-two others.","he come in Thursday night gone two. He was wet through and he had on a nightshirt that is not ours with 31 sewn at the neck. He would not have the good chair because of the wet"),
("Marks.","Nick in left ear, from a hook. <s>Counts</s> Counted aloud.","right ear. It is left if he is looking at you"),
("Effects recovered.","None.","he has the fare purse and it is all there we counted it out on the table 82 coppers. He had walked home in his bare feet as the night tram is 2 coppers and he said they were not his 2 coppers. It wants to go back to the right window and he does not know which window that is now. He went round by the Row first to hang up an umbrella"),
("Next of kin.","Berrin, wife. Sef, son, aged ten.","he looked in at the boy but would not go near because of his cough. I have not heard a cough like it since they brought in the blue water. The boy sat up and looked straight at him. I have told him he dreamed it till I hear from you what he is to be told"),
("Body seen by the undersigned.","No.","well then"),
("Relief payable to widow.","4 coppers a day, for as long as he is dead.","not wanted thank you he is in work. He asked what they pay me for him and I said and he worked something out on the table with his finger. Then he said he could not stop because if he was not in by the count they would only fetch somebody. I said fetch who. He said Berrin is there any more bread")]
cert0="Sirs I am sending this back as he is not dead. I have put it right where it was wrong"
cert9="I have told nobody only Mrs Tansy and her sister. If you know what office has him I could bring him his boots"
ruling=("RELIEF TRIBUNAL. RULING.","On the claimant's own evidence the deceased was living on the ninth day after his death. Pension refused, she being no widow. Certificate to stand. Purse admitted to be in his possession. Pass to Thefts.","One copy to the Orchard Office, which has asked for something to read aloud.")
st=["Linn. Sef. Rigger. It's my mother's ticket, she's in bed with her chest, she never sent me, it was in the tea tin and I, are you putting that? Spanners, man, put boots.",
"My father's. Well they can't be, that's what I'm telling you, she always said he went down in them. Fare keeper. The <u>Mercy</u>. Go on, say it, I've had thief off bigger men than you and one of them's still got my mallet mark on his",
"No, you asked. I was ten. He stood in our kitchen door with nothing on his feet and he looked at me and he coughed, and I sat up, and in the morning she says I dreamed it. The floor was wet! She says she'd washed it. Who washes a floor, at a copper a day for water?",
"I've been down that Tribunal every pay day since I was tall enough to reach the knocker. I've had their door off, twice, properly, I kept the screws. And she won't come with me. She won't walk down that side of the street. Seventeen years they've had him down as a thief, and by the saw and the plumb line that woman has never sent them so much as a letter.",
"I'm not paying, I haven't come to pay. I want a look at them."]
gr=["Put them on to show me they would not fit. Stood about in them till I had to light the gas. Wiped them after and asked me not to say.",
"Thursday Mrs. L. came. She has them out every Thursday before I shut, as she wants them in the house that night, and back they come Friday. Seventeen years of halves is 442 coppers, on boots that were 36 new. She has had them soled twice and nobody had worn them.",
"I tie a bow. She saw the knot in the laces and asked what he had said, so I read her this. She had me go back to the floor.",
"Paid the 6 and a half and left them on the counter. Said he might want them Friday."]
