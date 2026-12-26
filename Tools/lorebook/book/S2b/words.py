# every word of the section that is set here, as in arena2/FINAL.md. do not edit.
P=lambda s:f'<b class="pr">{s}</b>'
loy=[("Reading your text in both languages.","One day. "+P("3 silver.")),
("Advising that it would not do.","In hill speech the person who inspects a well is the <u>forelip</u>. He drinks first, from the common cup, and after that he is believed. Your text promised the League four hundred mouths. "+P("No charge for advice.")),
("Finding another word.","I was asked for one that was honest, that the League would not stop at, and that obliged nobody to drink. The word is <u>overlooker</u>. It is said of a man counting sheep across a wall. Old women also say it of the evil eye. I put both meanings in my note. Three days. "+P("9 silver.")),
("Attending at the bridge.","The League&rsquo;s delegate asked whether the overlookers would be armed, and was told no. He asked what they ate, and was told that they were Dryhands, errand clockwork, which neither eats nor drinks. He asked what was in the satchels. Your officer said, &ldquo;What they need for the work.&rdquo; I gave him that exactly. Half a day. "+P("1 silver 6 coppers.")),
("Correcting the delegate&rsquo;s copy.","From habit he had written <u>forelip</u>. I pointed out the slip. He thanked me and wrote the new word above it himself. One hour. "+P("6 coppers.")),
("Travelling.","Nothing claimed. The bridge is an hour from my sister&rsquo;s house at Ladder."),
("Sworn statement that the two texts say the same thing.","They do. "+P("Stamp, 4 coppers."))]
um1='''<p class="hd">Hire 1 copper. Deposit 4. Brought back wet, 1 stopped for drying.</p>
<p><b>4th.</b> Let 2. One back wet. Not a drop fell on the Row, I had bedding out. Stopped her the copper.</p>
<p><b>6th.</b> Four back wet, all off the <u>Little Mercy</u>. They are dipping them in the water butt to be funny.</p>
<p><b>7th.</b> Went down and watched her in. It was raining on her. I could have stood with one foot in it.</p>
<p><b>9th.</b> Have looked into who comes back wet and it is the coughers. The whole Row used to cough of a morning, you could set a clock by it, and that stopped after they put the blue in the water. But the <u>Mercy</u> people have a drink out of her butt with their fare, which is only what runs off the canopy, and they bark all the way across and smell of fruit. Chalked up new rule. <span style="white-space:nowrap;font-size:.94em">ANY PERSON WITH A COUGH, DEPOSIT 8.</span></p>
<p><b>15th.</b> Gentleman from the Gauge Office. No cough. Asked what my rule was for so I told him. Gave me 5 silver for a page of this book. Asked which boat.</p>'''
um2='''<p><b>21st.</b> Eleven out on the noon boat, all at 8. About one it came down on Bell Street like the old days, people out in the road with their mouths open, and me with an empty rack. She has not come in. They are saying a lock failed.</p>'''
um3='''<p><b>24th.</b> Eleven at 8 is 88 coppers. Am told a deposit is mine if the hirer is dead. Entered it.</p>
<p><b>30th.</b> Took down the shutters and No. 7 was on the hook outside. That was the fare keeper&rsquo;s, out on the noon boat with the rest. Rolled properly. Dry, so he is owed the whole 8.</p>'''
fish='''*Private Teb Marrin, Spring Party. Charged: first, absent nine days before the enemy; second, theft of one live fish, choir shad, value ninety silver; third, theft of one urn, tea.*
PRESIDENT: You took the fish out of the wagon.
MARRIN: Yes, sir. I'd lifted it in myself that morning. I knew it by the holes in the cheek.
PRESIDENT: What did you carry it in?
MARRIN: The sergeants' urn, sir. They want cold and they want squeezing, so I packed ice round and strapped the lid down.
PRESIDENT: And you walked nineteen miles to Sarn Cross with it. Why?
MARRIN: I was taking it back. ~~It's theirs, sir. Us eight used to have them out of the churchyard at night, with nets. Now there's a man sells them and we only meet his cart. We thought they were for eating. Then a keeper told me in drink that a shad hears the heat under the place it hatched, and you set one by a boiler in Vey and the heat comes up there instead. That's what's in the lamps at home.~~
PRESIDENT: Strike that.
MARRIN: ~~Then they put us on the ridge with a glass, and there's a woman at the well with an axe. She lifts out a plate of ice as big as a cartwheel. The corn was burnt white. She'd a straw hat on, and two coats tied round her feet.~~
PRESIDENT: And that. You felt sorry for them.
MARRIN: No, sir. They shut the river when my mum was on the fever ward. I'm not soft on them.
PRESIDENT: Leave that in. What did the enemy do with the fish?
MARRIN: ~~I said put it back in your spring, and perhaps it goes the other way. I stood up in a bakehouse and told them all about the lamps. There was a Miss Tibbet believed me. The rest of them said if one fish could do that, they'd been letting them go too cheap.~~ They sold it, sir. The man with the cart was due.
QUARTERMASTER: It came in on the Friday, sir. We paid Mr. Coyle his usual.
PRESIDENT: For our own fish.
QUARTERMASTER: It's on a boiler now, sir.
PRESIDENT: You then stayed with the enemy. Doing what?
MARRIN: Chopping, sir. ~~There's the wells to keep open, for three hundred of them. And they'd some people to bury, and I had the good boots.~~
PRESIDENT: You dug graves for them.
MARRIN: ~~We never got that far down, sir.~~
PRESIDENT: How did you come back to us?
MARRIN: They sold me and all, sir. Two sacks of coal, over the wire. They've put the little ones in one room at the school. The mayor shook hands.
PRESIDENT: Whose coal?
QUARTERMASTER: Ours, sir. It's down as Weather.
*Finding. First charge, proved. Second, proved. Third, dismissed, urn returned, dented.*
*The prisoner's friend submitted that the fish has been returned also. The court finds that it was purchased, and that ninety silver is still owing.*
*Sentence. The penalty is death. The court is advised that ninety silver cannot be got from a dead man. Private Marrin will work in the cold gallery of a government boiler house in Vey, for his keep, until the fish is paid for.*'''.split('\n')
# print (number, title, rest), pencil
th=[("1.","THE BAND."," &ldquo;Fill High, Fair Vey.&rdquo;","Twice through. Guests late. 9 min."),
("2.","THE KEYS OF THE RIVER"," are surrendered by the Mayor of Sarn Cross.","The Town Clerk came. The Mayor is in the school coal store with some others until the ground softens. The Clerk had the keys in a mitten and asked for a receipt. I wrote one. 3 min."),
("3.","ADDRESS"," by the Chaplain: &ldquo;What the River Teaches.&rdquo;","I found I had nothing. I said so and sat down. Under 1 min."),
("4.","THE MINISTER OPENS THE GATE."," Here the river is released. <i>Guests in the front row are advised to lift their hems.</i>","Wheel stiff. Gate up. The front row lifted their hems. We waited 4 min. by my watch. Some leaves came down, and a boot. Then the bandmaster took the quiet for his cue."),
("5.","THE BAND."," &ldquo;See How She Comes.&rdquo;","All five verses. 6 min."),
("6.","THE TOAST,"," drunk in water of the river.","Drunk in tap water, brought up from Vey on our train, there being no other. The Sarn Cross party were given glasses. The Clerk stood a wooden spoon in his and it came out blue, and he showed it to the man beside him. I asked what that signified. He said it meant a well had been visited. I told him no, this was our own water at home, our own government puts it in. He said he was sorry to hear it. They did not drink. 2 min."),
("7.","THREE CHEERS.","","One.")]
thend="Whole service 26 min., where 75 were allowed. If it is to be yearly I would leave out 4."
br='''<p>To the office that has the flags,</p>
<p>It is my tablecloth I am writing about. It is eight foot by five, drawn-thread hem, H.B. in one corner and a gravy mark towards the middle that I never could shift. It went down the hill on a hay fork the last morning of the war and Mr. Garrad said I&rsquo;d have it back by dinner.</p>
<p>I would not have lent it only it was the last white one in the street, the others had gone for bandages. The men had gone out first with their picks. That was for the wells, they were froze again and you can&rsquo;t get a drink any other way. Your soldiers saw eighty men coming with picks. So then something white was wanted quick.</p>
<p>My husband was at the front because he had his own pick.</p>
<p>My girl is getting married and I&rsquo;ve nothing to lay. If it&rsquo;s dirty send it dirty.</p>
<p class="sg">Hanne Brock, Mrs.</p>'''
cl='''<p>Madam,</p>
<p>We hold no tablecloth. The article you describe is entered as Captured Colours, Sarn Cross, No. 1, and hangs in the Victory Room at City Hall. Captured colours are not returned.</p>
<p>The letters H.B. are given in the catalogue as Hill Brigade. The mark towards the middle is given as the blood of the standard-bearer, and the Curator would take it kindly if you did not mention gravy to the newspapers.</p>
<p>You may see it on any weekday, entrance one copper. The doorman will ask for your cup, to prove your name. Hill persons, having no cup, may see part of it from the street when the door is open.</p>'''
q12='''<p>Sir,</p><p>You have stopped my fees until I answer. I take your queries in order.</p>
<p><u>1. Why the joints from Nine Gallery double in the last week of each quarter.</u> Because water arrears are struck on quarter day.</p>
<p><u>2. Why the finger in jar 40 shows no frost at the second joint.</u> The hand was B. Cope, who scrapes the pipe along the brine wall. The tip was black. You pay four silver the joint, and she owed seven. I took it at the second, which made eight, and she went home a silver to the good.</p>'''
q3='''<p><u>3. Whether I encourage this.</u> I do not. I was eight years with the army in the hills, where I took more for nothing. I have rules. No thumbs for arrears, since a person must be able to hold a cup. Nothing off the right hand of anyone who sews. I send away those who have somebody waiting for them on the stairs. They come back alone, and say there was nobody.</p>'''
q4a='''<p><u>4. For the words the hands are singing on the stairs, and who wrote them.</u> I don&rsquo;t know who. It goes to the verse the city had printed when the tram first climbed the wall.</p>'''
song=[("Fill high, fair Vey, the golden cup,","Fill high, fair Vey, and stir the cup"),("The lamps are lit, the tram goes up,","With Annie&rsquo;s finger. Drink it up."),("And not a hand in all the town","She used to count her pay on ten."),("Need carry coal or water down.","She&rsquo;ll never be so rich again.")]
q4b='''<p>I was on the wall that night. It came up past us lit from end to end, and a stranger kissed me, and I sang the first of these at the top of my voice. I have had a warm room ever since.</p>'''
q5='''<p><u>5. Why D. Roper, shad keeper, was charged as two joints when he has all his fingers.</u> A keeper&rsquo;s heart keeps time to his fish. When the old one was lifted out Roper went down beside the tank. He had no pulse that I could find. The new fish took forty minutes to find the beat. When it did, so did he. Your schedule has no line for hearts, and two joints came nearest to my time.</p>'''
q6='''<p><u>6. Whether my own claim is regular.</u> Left hand, fourth finger, first joint, dated the last day of the quarter: claimant, surgeon and witness are all myself. There is frost in the gallery, and I go down to it. You had by then stopped my fees.</p>
<p>The jar is enclosed. My landlady has the others for plums.</p>
<p class="sg">E. Stannard</p>'''
