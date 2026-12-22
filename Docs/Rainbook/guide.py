pages.update({517:'A guide to Vey',525:'Ten steam inventions',535:'Choir shad studies',537:'Glossary'})
for i,(title,s,*more) in enumerate(read('reader')):
    start(517+i,title,i in (0,4,6))
    say(46,61,'VEY    /    READER’S GUIDE     +    %02d OF 08'%(i+1),'M',12,ac)
    say(44,124,title,'R',37,lim=508)
    fit(s,158,606,z=18)
    for j,r in enumerate(more):
        dest=int(r);y=655+45*j
        box(46,y-25,508,.6,ac)
        say(46,y+4,'%03d'%dest,'M',14,ac);say(106,y+4,names[dest],'R',17,lim=430)
        link(dest,42,y-24,513,43)
    foot('Vey    /    Reader’s guide')

    c.showPage()
for i,(title,term,s,target) in enumerate(read('inventions')):
    start(525+i,title,i%3==0)
    plate('v'+str(i+164),0,0,600,387,True)
    say(46,420,'VEY    /    PROPOSED INVENTION    +    %02d'%(i+1),'M',11,ac)
    say(44,464,title,'R',34,lim=508);say(46,493,term,'I',17,ac,lim=505)
    fit(s,511,707,z=15)
    say(46,736,'SEE    /    '+target+'    '+names[int(target)],'M',12,ac,lim=506)
    link(int(target),44,714,512,34)
    foot('Government steam');c.showPage()
studies=[
    ('Glass skull','Grains roll inside the dome. A glint on the glass gives this blind fish a watchful eye.'),
    ('Funnel mouth','The lips can sift a whole mouthful of mud. Where would a keeper look for a pulse?'),
    ('Horned head','Even in murky water the horns stand out. The dark frill hides the throat.'),
    ('Upright fins','The fish looks startled. When the fins fold down, the keeper loses the signal.'),
    ('Twin sacs   /   Selected','Even with the mouth shut, two clear sacs pulse under the chin. A keeper can count both beats.'),
    ('Golden scales','A red line runs down the flank. The rest of the fish blends into the brass of a boiler room.'),
    ('Shovel snout','A good nose for digging in silt. Seen from above it would hide a trembling chin.'),
    ('Exposed gills','Even at rest this fish looks hurt. How could a keeper tell when it was in trouble?')]
for j in range(2):
    start(535+j,'Choir Shad Design Studies '+str(j+1),True)
    say(45,56,'Choir Shad Design Studies','R',32)
    say(46,83,'ONE SPECIES    /    EIGHT DESIGNS    /    '+str(j+1)+' OF 2','M',12,ac)
    intro=['A blind fish keeps Vey’s boilers in time with a buried tide. Its keeper watches for a change in the beat of its throat. What could she see across a tank?',
           'A living choir shad lets a boiler draw heat from a buried tide. A fright breaks the rhythm. Which fish could show its keeper the first sign of trouble?'][j]
    fit(intro,96,163,z=15)
    for i in range(4):
        x=39+269*(i%2);y=160+276*(i//2);k=4*j+i
        plate('v'+str(154+k),x,y,254,160,True)
        title,s=studies[k]
        say(x,y+184,title,'I',17,ac)
        fit(s,y+194,y+270,252,14,x)
    say(46,736,'502    /    BLIND CHOIR SHAD','M',12,ac);link(502,41,714,508,34)
    foot('Creature design');c.showPage()
entries=read('glossary')
assert len(entries)==28
for i in range(4):
    title=entries[7*i][0]
    start(537+i,title,i%2==1)
    for j,t in enumerate(['Auction','City life','Steam','Machines']):
        x=45+130*j;say(x,54,str(537+j)+' '+t,'M',12,ac if i==j else fg);link(537+j,x,29,124,38)
    say(44,113,title,'R',36)
    for j,(word,dest,s) in enumerate(entries[7*i+1:7*i+7]):
        y=144+99*j;box(46,y,507,.55,ac)
        say(46,y+26,word,'B',17,ac);say(550,y+26,dest,'M',13,ac,1)
        fit(s,y+34,y+93,z=14.5);link(int(dest),42,y,515,96)
    foot('Glossary    /    Tap an entry');c.showPage()
