# main edition, 300 pages. P plain entry, D found paper, G printed graphic (code), A game art (cleared only), X new page
import json,glob,re
PL={}
for i in range(1,13):
    for e in json.load(open(f'/home/user/lorebook/plain/c{i}.json'))['entries']: PL[e['title'].replace('’',"'")]=(i,e['kind'])
PA=set()
for f in glob.glob('/home/user/torrid/Docs/LoreBook/chapters/*.md'):
    for l in open(f):
        if l.startswith('### '): PA.add(l[4:].strip().replace('’',"'"))
C=[('Front',12,'''X Title page 2
G Map of Vey 2 done
P A City Called Vey 2
G Section through Bell Street 2 done
X Contents, drawn as the section 2
P Words You Will Need 2'''),
('1. The Sky',30,'''X Opener 2
P Pears, Dust, Breath, Rain 2
P Why Bloom Turns Cloud to Rain 2
P The Headwater War 4
D Account Rendered for a Truce 2
D Thanksgiving at the Headwater 2
G Map of the river and the sea 2
P The Last Wet Boat 2
P What Passes Over at Noon 2
P The Orrery 2
P Why Kites Are Forbidden 2
G Sayer's umbrella poster 1 done
D Umbrellas and Sunshades by the Day 1
P The Rain-Callers of the Fourth Tower 2
P The Other Wind 2'''),
('2. The Street',50,'''X Opener 2
D Vey in a Day 4
P What It Costs to Live 2
P The Standard Cup 2
G One tin cup, unrolled 2
P The Street Main and the Public Tap 2
P The Queue with Nothing at the End 2
P Ossa 2
D Ossa's Prices 2
P Dryhands and the Asking 2
A Dryhands on the street 2
A Vey's streets 4
P The Wall Tram 2
D Found on the Night Car 2
G Tram tickets and stop signs 2
D Twelve Doors 2
G Lock Theatre poster 1 done
P The Lock Theatre 1
G Swimming Club poster 1 done
P The Swimming Club 1
P Walking the Strip 2
P The Holidays, Month by Month 2
P Where Cordage Street Went 2
G "Moved to safety" notice 2
D Cordage Street, the Whole 2'''),
('3. Behind the Door',44,'''X Opener 2
P The First Week's Jug 2
D With Your New Cup 2
P Buying the Rest of Your Name 2
P Iri Vale and the Fifteen 2
D How to Be Pip 4
P Horse 2
D The Child Who Was Late 2
P Dinner on the Roof 2
P The Sand Bath 2
P Turning to the Wall 2
G Six kitchen tins 2
G School lozenge tin 1 done
P What Bluestone Does in the Body 1
D For Worms 2
P The Kitchen Still 2
G Water Office poster 1 done
P The Half-Tone Trumpet 1
D Why He Comes Home Clean 2
P Deathbed Husbands 2
D This Is Still Walter 2
P The Evening Kiss 2
P Nobody Dies in the Morning 2'''),
('4. The Works',48,'''X Opener 2
P The Sea Stills 2
P How a Cup of Water Is Made 2
P The Blue Wheel 2
P A Vespers Boiler 2
D One Fish, One Urn 2
P The Jacks 2
G Orme's clock bill 1 done
P The Clock That Never Needed Winding 1
P The Patent Room 2
G Three patent drawings 4
P Twelve Mourners on a Pole 2
P The Honest Tap 2
P The Brass Animals 2
D Our Brass Friends 2
P The Mains Cicada 2
A The cicada 2
P Warden 06 2
A Warden 06 on guard 2
D How This Suit Works 2
P Oakum 2
A Oakum and his outfit 2
P Steam Arms 2
A Two guns 2'''),
('5. The Dark Trades',42,'''X Opener 2
P Why Nobody Stops Them 2
G Who holds which hour 2
P The Gilt Crows 2
D Shelf 1140 2
P The Tide Hounds 2
P The Hook War 2
P The Skipping League 2
P The Slow Hearts 2
G Wanted sheets 2
P The Undertow 2
P Mother Culver 2
P What Things Cost 2
P Forged Cups and Dead Men's 2
P First Deal: The Bought Leak 2
P The Chapel on the Steps 2
P The Unwound 2
P The Guests 2
P The Night of Faces 2
D Articles for Mr. Askew and Mr. Askew 2
D Concerning a Tablecloth 2'''),
('6. The Deep',36,'''X Opener 2
G Depth chart, surface to floor 2
P How the Deep Came Up 2
P What Black Water Does to You 2
P The Plank Hands 2
P Widow Lantern 2
P Bell Ray 2
P Understudy 2
P The Bailiff 2
P The Front Room 2
P Queue Fish 2
P The Darner 2
P Mason Shrimp 2
P The Tellers 2
P The Harbourmaster 2
D Retired Fish, with Onions 2
P The Barge That Goes Upstream 2
P The Black Water Went Out 2'''),
('7. Under the Clock',36,'''X Opener 2
P Avel Rinn 2
P Dr. Mara 2
P The Great Clock 2
P Under the Clock 2
P Forty-Three Certificates 2
D Certificate of Drowning No. 31 1
D Corrections to Forty-Three Certificates 1
P Bess Corren and Idris Shaw 2
D Noises in the Pipe 2
P The Word Room 2
D Standing Stock 2
D Treads 2
D Hem of a Hospital Blanket 2
G Sale catalogue 2
P The Last Rain for Sale 2
D Pear, One 2
P The Morning of the Sale 2
P The Tie and the Vote 2'''),
('Back',2,'''P The Years in Order 2''')]
G=dict(P=0,D=0,G=0,A=0,X=0);N=dict(G);seen=set();tot=0;new=[]
for t,w,s in C:
    q=0
    for l in s.split('\n'):
        m=re.match(r'(\w) (.*?) (\d+)( done)?$',l);k,n,p=m[1],m[2],int(m[3]);q+=p;G[k]+=p;N[k]+=1
        assert (k,n) not in seen or k=='X',l
        seen.add((k,n))
        if k=='P' and n not in PL: print('NO PLAIN',n)
        if k=='D' and n not in PA: print('NO PAPER',n)
        if k=='G' and not m[4]: new.append((n,p))
    print(t,q,'want',w);tot+=q
print(tot,G,N,new,len(PL),len(PA))
K=dict(P='Told plainly',D='Found paper',A='Game picture',X='New page');pg=1
for t,w,s in C:
    a=pg;out=[]
    for l in s.split('\n'):
        m=re.match(r'(\w) (.*?) (\d+)( done)?$',l);p=int(m[3]);r=f'{pg}' if p==1 else f'{pg} to {pg+p-1}';pg+=p
        k='Print, drawn' if m[4] else 'Print, to draw' if m[1]=='G' else K[m[1]]
        out.append(f'| {r} | {m[2]} | {k} |')
    print(f'\n## {t}, pages {a} to {pg-1}\n\n| Pages | What | Kind |\n| --- | --- | --- |');print('\n'.join(out))
