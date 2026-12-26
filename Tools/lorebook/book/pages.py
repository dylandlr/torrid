import json
B='/home/user/lorebook/book/'
# order of the book: (section, first page, last page)
import os
_w=json.load(open(B+'PL/where.json')) if os.path.exists(B+'PL/where.json') else {}
PN={int(n):v['pages'] for n,v in _w.items()}
PO=[1,2,3,4,9,10,5,11,6,7,8,12] # reading order of the plain chapters
O=[('DV',1,2)]+[(f'P{n}',1,PN[n]) for n in PO if n in PN]+[('DV',3,4)]+[('S1',1,36),('S2a',1,4),('S2b',1,8),('S2a',5,8),('S2b',9,12),('S2a',9,10),('S2a',13,14),('S2b',13,26),('S2a',11,12),('S3a',1,20),('S3b',1,28),('S4a',1,28),('S4b',1,28),('S5a',1,28),('S5b',1,28),('S6',1,40)]
T={'S1':{'One Breath':3,'Lot 1':5,'The Child Who Was Late':7,'Noises, Seventh Year':11,'Coat, One':13,'Horse':15,'Some Letters to the Luckiest Child in Vey':19,'To Look Wet at All Hours':25,'To Be Read Out at the Window End':27,'You Are Wanted':31},
'S2a':{'Women’s Side, Nights':1,'For Worms':3,'Petition of a Licensed Organ':5,'Special Meeting, Sarn Cross':7,'Fish Book: Sarn Cross 214':9,'To Alter a Name':11,'The Twenty-Fourth Coupon':13},
'S2b':{'Account Rendered for a Truce':1,'Slip of Attendance':3,'Umbrellas and Sunshades by the Day':7,'One Fish, One Urn':9,'Thanksgiving at the Headwater':15,'Concerning a Tablecloth':17,'Reply to Six Queries':19},
'S3a':{'How to Be Pip':3,'The Sixteenth Pair':7,'A Wager':9,'Certificate of Drowning No. 31':11,'In Friday, Out Thursday':13,'To Tie the Mint':17,'Ossa’s Prices':19},
'S3b':{'Sums on a Lozenge Box':1,'Noises in the Pipe':3,'At the Wedding of Nan Cutler':7,'The Crossing, Written Out for Mind':11,'Shall We Stop Another Year':17,'This Is Still Walter':21,'Corrections to Forty-Three Certificates':25},
'S4a':{'Vey in a Day':3,'Somebody on This Stair':7,'To Families':11,'With Your New Cup':13,'Shelf 1140':15,'Pinned Inside a Coat':19,'Twelve Doors':23},
'S4b':{'Why He Comes Home Clean':1,'Cordage Street, the Whole':9,'Found on the Night Car':11,'Rain Is Shy':17,'On the Cup That Came Back Light':21,'The Decent Friendly':25,'Register':27},
'S5a':{'For the Keeping Down of Moths':3,'One Hundred Lines':5,'Our Brass Friends':9,'A Notice to Owners of Crick':17,'Range Card':19,'The War Is Over. Why Waste It?':23,'On a Black Pistol, Nine Times Mended':25},
'S5b':{'Retired Fish, with Onions':1,'How This Suit Works':3,'Four Words a Copper':5,'Articles for Mr. Askew and Mr. Askew':13,'Paper for the Turnkey’s Ticket':17,'The Will of Bet Sculley':23,'To Stay on the Key':27},
'S6':{'Fifteen Short Lengths':3,'A Sum, for Checking':5,'Seventy Letters':11,'Standing Stock':15,'On Our Being Floated':19,'Pear, One':23,'Hem of a Hospital Blanket':27,'The Usual Thing on Leaving':31,'Sighted by the Auctioneer':33,'Treads':39}}
def order():
    n=5;out=[]
    for s,a,b in O:
        for k in range(a,b+1): n+=1;out.append((n,s,k))
    return out
if __name__=='__main__':
    pos={(s,k):n for n,s,k in order()};P={}
    for s,d in T.items():
        for t,k in d.items(): P[t]=P[t.replace('’',"'")]=P[t.replace('’','&rsquo;')]=pos[s,k]
    for i,s in enumerate(['S1','S2a','S3a','S4a','S5a','S6'],1): P[f'ch{i}']=pos[s,1]
    for n,v in _w.items():
        P[f'pl{n}']=pos[f'P{n}',1]
        for k,w in v['where'].items():
            if k!='O': P[f'P{n}:{k}']=pos[f'P{n}',w]
    json.dump(P,open(B+'pages.json','w'),ensure_ascii=False,indent=0);print(max(pos.values()),{k:v for k,v in P.items() if k[:2]=='ch'},len(P))
