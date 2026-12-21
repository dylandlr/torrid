pages.update({517:'A guide to Vey',525:'Ten steam inventions',535:'Choir shad studies',537:'Glossary'})
for i,(title,s,*more) in enumerate(read('reader')):
    start(517+i,title,i in (0,4,6))
    say(46,61,'VEY    /    READER’S GUIDE     +    %02d OF 08'%(i+1),'M',12,ac)
    say(44,124,title,'R',37,lim=508)
    fit(s,158,606,z=18)
    for j,r in enumerate(more):
        dest=int(r.split(',')[0]);y=655+45*j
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
studies=[('Glass skull','The dome exposes the moving grains. Its reflection looks like an eye.'),('Funnel mouth','The lips suggest a feeding animal. The sensing organs disappear.'),('Horned head','A wide outline reads across the room. The fins hide the lower jaw.'),('Upright fins','A sharp alarm pose. Fold the fins away and the alarm vanishes.'),('Twin sacs   /   Selected','The mouth stays shut while the throat moves. A keeper can read both chambers at a glance.'),('Golden scales','The red seam stands out. Against brass tank fittings the pale body almost disappears.'),('Shovel snout','The long nose suggests a fish that digs for food. It leads the eye away from the throat.'),('Exposed gills','The open ribs look painful even at rest. We need to see a healthy fish turn frightened.')]
for j in range(2):
    start(535+j,'Choir Shad Design Studies '+str(j+1),True)
    say(45,60,'Choir Shad Design Studies','R',32)
    say(46,95,'EIGHT ALTERNATIVE DESIGNS FOR ONE SPECIES    /    '+str(j+1)+' OF 2','M',12,ac)
    for i in range(4):
        x=38+269*(i%2);y=131+280*(i//2);k=4*j+i
        plate('v'+str(154+k),x,y,255,170,True)
        title,s=studies[k]
        say(x,y+198,title,'I',17,ac)
        fit(s,y+209,y+274,248,13,x)
    say(46,729,'502    /    BLIND CHOIR SHAD','M',12,ac);link(502,41,701,508,44)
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
    foot('Glossary    /    Select an entry to visit its page');c.showPage()
