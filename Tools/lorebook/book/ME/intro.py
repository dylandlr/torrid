import copy
CH={0:('Front',''),
1:('The Sky','It has not rained on Vey for seventeen years. This chapter says why: what makes a cloud let go, which war was won by stopping it, and what was done with the last boat out. It also goes up on the roofs, where people still call for rain, hire umbrellas against it, and lose their cups for flying kites. At noon each day a black disc crosses the sun and a cloud forms that dries before it lands.'),
2:('The Street','A day in Vey costs six cups of water, and everything else is arranged round that. This chapter walks the street from the public tap to the last tram. It gives the prices, the holidays, the shows and the queues, and the brass Dryhands who ask everyone they meet the same question. One street in it is no longer there. The people who lived in it have been told it was moved to safety.'),
3:('Behind the Door','Every household in Vey lives by one tin cup for each person. Here is what that does indoors, from a baby’s first jug to a dead man’s breath: how people wash in sand, cook over a still, turn to the wall to drink, and marry the dying for a name. Some of it is funny and most of it is thrift. One child in this chapter was late, and it saved her life.'),
4:('The Works','Vey runs on steam, and all its steam begins as sea. This chapter follows the water through the stills and the Blue Wheel to the boilers, each of which is heated by one live fish. Then it opens the cabinets: the patents, the clocks, the brass animals, the cicadas that listen in the mains, the armour, and the arms that armed men carry. Most of these machines do exactly what they were built to do.'),
5:('The Dark Trades','Whatever the law counts, somebody in Vey sells uncounted. This chapter is about the gangs who hold the hours of the night, the market under the disused ferry tunnel, and the congregations who meet where forty people may not breathe together. It gives the prices. It also says who allows all this, and what the city would lose if anyone stopped it.'),
6:('The Deep','The sea at Vey is dying, and the bottom of it has come up to the harbour steps. You can stand in hot sun beside black water no deeper than your ankle and see animals that belong four kilometres down. The water will crush a boot. Read this chapter with the depth chart open.'),
7:('Under the Clock','Forty-three people were declared drowned seventeen years ago. They are alive under the great clock, and this morning they are for sale with the last of the rain. This chapter gives the people who put them there, the people who feed them, the papers that prove it, and the hours before the sale. The two bids are equal. The person who has to choose has not been told what is in the lot.'),
8:('Back','')}
PAPERS={('S2b',1):'Account Rendered for a Truce',('S2b',13):'Thanksgiving at the Headwater',('S2b',7):'Umbrellas by the Day',('S4a',3):'Vey in a Day',('S3a',19):'Ossa’s Prices',('S4b',11):'Found on the Night Car',('S4a',23):'Twelve Doors',('S4b',9):'Cordage Street, the Whole',('S4a',13):'With Your New Cup',('S3a',3):'How to Be Pip',('S1',7):'The Child Who Was Late',('S2a',3):'For Worms',('S4b',1):'Why He Comes Home Clean',('S3b',21):'This Is Still Walter',('S2b',9):'One Fish, One Urn',('S5a',9):'Our Brass Friends',('S5b',3):'How This Suit Works',('S4a',15):'Shelf 1140',('S5b',13):'Articles for Mr. Askew and Mr. Askew',('S2b',17):'Concerning a Tablecloth',('S5b',1):'Retired Fish, with Onions',('S3a',11):'Certificate of Drowning No. 31',('S3b',25):'Corrections to Forty-Three Certificates',('S3b',3):'Noises in the Pipe',('S6',15):'Standing Stock',('S6',39):'Treads',('S6',27):'Hem of a Hospital Blanket',('S6',23):'Pear, One'}
PRINTS={'umbrella':'Bill: Sayer’s Umbrellas','lock':'Bill: The Lock Theatre','swim':'Bill: The Swimming Club','lozenge':'Tin: School Lozenges','water':'Bill: The Water Office','orme':'Bill: Orme’s Clocks','map':'Map of Vey','section':'Section through Bell Street',
'rivermap':'Map of the River and the Sea','cup':'One Tin Cup, Unrolled','tickets':'Tram Tickets','safety':'Moved to Safety','tins':'Six Kitchen Tins','patents1':'Four Patents','hours':'Who Holds Which Hour','wanted':'Wanted','depth':'Depth Chart','catalogue':'The Sale Catalogue',
'a_dryhands':'Dryhands on the Street','a_streets':'Hall Lane','a_streets2':'Twelve Blocks','a_cicada':'The Maker’s Drawings','a_warden':'Warden, Street Pattern','a_oakum':'Oakum, Worn','a_guns':'Arms'}
KIND={k:'dark' for k in 'tickets catalogue tins wanted rivermap a_dryhands a_streets2 a_warden a_oakum a_guns'.split()} # prints on a dark board: name -> 'dark'
FPOS={}
def fix(k,e):
    if k==(9,12): # the painting shows nine coats to a set
        e=copy.deepcopy(e);e['title']='Nine Mourners on a Pole'
        r=[('Twelve Mourners','Nine Mourners'),('hung with twelve black coats','hung with nine black coats'),('Twenty-four of them were coats','Eighteen of them were coats'),('The twenty-one people','The twenty-seven people')]
        t='\n'.join(e['text'])
        for a,b in r: assert a in t,a;t=t.replace(a,b)
        e['text']=t.split('\n');e['facts']=[[a,'nine' if a=='Coats to a set' else b] for a,b in e['facts']]
    return e

SUB={1:'Pears, bloom, the war for the headwater, kites, umbrellas and the last wet boat',2:'Taps, prices, trams, shows, holidays and the brass Dryhands',3:'Jugs, sand baths, suppers, funerals and marriages of thrift',4:'Stills, boilers, patents, cicadas, armour and arms',5:'Gangs, the Undertow, forged cups and the cults',6:'Black water and everything that came up in it',7:'The forty-three, their keepers and the sale'}

COL=['The paintings were made by machine, to a written brief for each one, in a single manner: black tar over a white salt board, with the colour laid under the tar and the tar scraped away.',
'The maps, the section, the bills, the tins, the tickets and the handwriting were drawn in code.',
'The street views, the Dryhands, the street armour, the worn leathers and the arms are pictures of Torrid’s own game models, as they stood in December 2026.',
'This is the main edition. The archive it was cut from runs to 712 pages.']
