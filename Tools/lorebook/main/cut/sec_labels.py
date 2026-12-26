HE='#d9caa9'
def L(x,y,t,s=(),a='start',h=None,c=INK,sz=None):
    for i,l in enumerate([t]+list(s)):
        w_=len(l)*(7.9 if i==0 else 5.9);X0=x-(w_/2 if a=='middle' else w_ if a=='end' else 0);LB.append((X0,y+(-10 if i==0 else 5+(i-1)*14.6),X0+w_,y+(4 if i==0 else 19+(i-1)*14.6)))
    st=f' stroke="{h}" stroke-width="5" stroke-linejoin="round"' if h else ''
    txt.append(f'<text x="{x}" y="{y}" class="t" text-anchor="{a}" fill="{c}"{st}>{t}</text>')
    for i,l in enumerate(s): txt.append(f'<text x="{x}" y="{y+15.5+i*14.6}" class="s" text-anchor="{a}" fill="{c}"{st}>{l}</text>')
txt.append(f'<text x="34" y="50" class="t" style="font-size:13px;letter-spacing:.22em" fill="{INK}">OFFICE OF LEVELS</text><text x="32" y="90" style="font-family:oss;font-size:38px" fill="{INK}">Section through</text><text x="32" y="130" style="font-family:oss;font-size:38px" fill="{INK}">Bell Street</text>')
txt.append(f'<path d="M34 146H384" stroke="{INK}" stroke-width="1.6"/><path d="M34 149.5H384" stroke="{INK}" stroke-width=".5"/>')
for i,l in enumerate(['Looking north. Two copies exist. This is the President’s.']): txt.append(f'<text x="34" y="{168+i*17}" class="s" style="font-size:15px" fill="{INK}">{l}</text>')
L(540,190,'The clock',['Nine floors of bellows.','Top shut nine days.'])
L(1004,140,'Noon cloud',['Dries before it lands.'],h=PA)
L(782,262,'The Exchange',['Sale at noon.' if 0 else 'Two bids, level.'],'end')
L(1218,226,'Kettle Mile',['One boiler of 2,200.'])
L(20,480,'Pilots’ Row',['Front doors left ten feet up','when the river went.'],h=HE)
L(20,762,'Ferry tunnel, disused',['340 metres, drawn short. One pump','keeps the deep brine under the floor.'],h='#ccbb98')
L(396,738,'The dock',['Stock, forty-three.','Treads, forty-four.','Not locked.'],'end','#c6b591')
L(322,870,'The old orchard',['1,100 pears, drowned.','The roots are still open.'],'end','#c0ae89')
L(690,556,'Emergency basin',['The last rain. 10,000 tons, by the float.','Ballast: kerbstones, bells, and others.'],'middle',HE)
L(1086,892-60,'',[]) if 0 else None
L(1190,790,'The fish',['One to','a boiler.'],h='#c9b995')
L(1156,942,'Live bed',['One of seven.','Three years left.'],'middle','#eda45c')
L(1384,950,'Spent bed',['One of twenty-three. Frozen.'],'middle','#dbe8e8')
L(1290,510,'Houses on jacks',['Ice is lifting the street. Each is','let down a quarter turn a month.','Tenants are told it is damp.'],h='#dcdccd')
L(936,566,'Telescope',['2 coppers a look.','Shows painted iron.'],'end',HE)
# scale: one floor is 38 units and 3.5 metres
u=38/3.5;x0,y0=34,962
txt.append(f'<rect x="{x0}" y="{y0}" width="{u*20:.1f}" height="5" fill="{PA}" stroke="{INK}" stroke-width="1"/><rect x="{x0}" y="{y0}" width="{u*5:.1f}" height="5" fill="{INK}"/><rect x="{x0+u*10:.1f}" y="{y0}" width="{u*5:.1f}" height="5" fill="{INK}"/>')
for q in(0,5,10,20): txt.append(f'<text x="{x0+q*u:.1f}" y="{y0-6}" class="n" text-anchor="middle" stroke="#bda985" stroke-width="4">{q}</text>')
txt.append(f'<text x="{x0+u*20+12:.0f}" y="{y0+6}" class="s" fill="{INK}" stroke="#bda985" stroke-width="5">metres</text>')
