pages.update({501:'Vespers   /   Government steam',509:'Eight historical machines'})
for i,row in enumerate(read('vespers')+read('engines')):
    n=501+i
    title=names[n]
    start(n,title,i in (0,1,4,7,11,15))
    h=333 if i==7 else 350 if i<8 else 384
    plate({502:'v158',503:'v162',508:'v163'}.get(n,f'v{138+i:03}'),0,0,600,h,True)
    if i<8:
        _,s,memo,ref=row
        say(46,h+32,'V E S P E R S     /     '+('THE NIGHT SHIFT    /    PROPOSAL' if i==7 else 'GOVERNMENT STEAM    +    %02d'%(i+1)),'M',11,ac)
        say(44,h+77,title,'R',35,lim=512)
        technical(n,h+101)
        fit(s,h+115,694 if i==0 else 704,z=16)
        if i:
            say(46,728,memo,'M',11,ac,lim=452)
            say(553,728,ref,'M',12,ac,1)
            link(int(ref),44,701,512,44)
        else:
            for j,(q,target) in enumerate([(memo,502),(ref,509)]):
                say(46,711+j*23,q,'M',12,ac)
                link(target,42,694+j*23,510,22)
    else:
        _,machine,history,story,museum,url=row
        say(46,h+32,'HISTORY    /    '+terms[n].upper(),'M',11.5,ac,lim=508)
        say(44,h+77,title,'R',34,lim=508)
        z=15
        while height(lines(history,506,z),z)+height(lines(story,506,z),z)>199:z-=.25
        assert z>=14
        y=body(46,h+95,history,506,z)
        say(46,y+24,'IN VEY    /    FICTION','M',11,ac)
        assert body(46,y+32,story,506,z)<712
        say(46,735,'SOURCE    /    '+museum,'M',11.5,ac,lim=506)
        c.linkURL(url,(43,54,557,86))
    foot('Vespers    /    The living engine' if i<8 else 'Historical machines in Vey')
    c.showPage()
