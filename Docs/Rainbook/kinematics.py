from math import acos,pi,cos,sin,sqrt
from reportlab.lib.colors import HexColor

def sketch(c,k,a,b,fn,index):
    c.saveState()
    c.translate(448,535)
    c.setLineCap(1)
    def line(x,y,X,Y):
        c.line(x,y,X,Y)
    def pin(x,y,r=3):
        c.circle(x,y,r,fill=1,stroke=0)
    def polar(x,y,r,t):
        return x+r*cos(t),y+r*sin(t)
    def wheel(x,y,r,t,teeth=0):
        c.circle(x,y,r)
        if teeth:
            c.setLineWidth(1)
            for j in range(int(teeth)):
                u=t+j*2*pi/teeth
                line(*polar(x,y,r-2,u),*polar(x,y,r+1,u))
            c.setLineWidth(2)
        pin(x,y);line(x,y,*polar(x,y,r-4,t));pin(*polar(x,y,r-5,t),2)
    for v,color in [(0,'#91BDB4'),(.25,'#E8BE79')]:
        c.setStrokeColor(HexColor(color));c.setFillColor(HexColor(color));c.setLineWidth(2)
        t=v*2*pi
        if k in ('gear','drum'):
            r=53*a/b
            d=r+53
            sign=1 if k=='drum' or index in (0,33) else -1
            if sign==1 and index!=0:
                d=101
                u=acos((r-53)/d)
                for theta in (u,-u):line(*polar(-78+r,0,r,theta),*polar(-78+r+d,0,53,theta))
            if index==0:
                wheel(-78+2*r+11,0,11,-t*r/11)
                d+=22
            wheel(-78+r,0,r,t,a if k=='gear' else 0)
            wheel(-78+r+d,0,53,sign*t*r/53,b if k=='gear' else 0)
        elif k=='arm':
            s=155/(a+b)
            x=-76+s*a
            end=polar(x,0,s*b,v*pi*5/6)
            line(-76,0,x,0);line(x,0,*end)
            pin(-76,0);pin(x,0);pin(*end)
        elif k=='lever':
            s=157/(a+b)
            x=-78+a*s
            line(x-10,-17,x,0);line(x,0,x+10,-17)
            for r in (-a*s,b*s):
                end=polar(x,0,r,v*pi/3)
                line(x,0,*end);pin(*end)
            pin(x,0,4)
        elif k=='cross':
            x=72*fn(v)/a;y=72*b*(1-v/2)/a
            for j in (-1,1):
                line(-x,j*y,x,-j*y);line(x*j,-69,x*j,69)
                pin(x,j*y);pin(-x,j*y)
            pin(0,0)
        elif k=='crank':
            s=152/(b+2*a);r=s*a
            x=-76+r;u=-76+s*(fn(v)+b)
            wheel(x,0,r,t);line(*polar(x,0,r,t),u,0)
            c.rect(u-9,-10,18,20);pin(u,0);line(28,-14,86,-14)
        elif k=='cam':
            path=c.beginPath()
            for j in range(201):
                p=polar(0,-19,27+28*fn(j/200)/a,pi/2-j*pi/100+t)
                (path.lineTo if j else path.moveTo)(*p)
            c.drawPath(path);pin(0,-19)
            y=8+28*fn(v)/a;line(0,y,0,75);pin(0,y);line(-15,75,15,75)
        elif k=='rack':
            wheel(-34,11,24,t,a)
            line(-81,-14,80,-14);pin(-55+v*48*pi,-14,5)
            for j in range(-30,31):
                x=-34+48*pi*(j/a+v)
                if -80<x<80:line(x,-15,x,-20)
        elif k=='fluid':
            for x,w,y in [(-45,29*sqrt(a/b),35-120*v),(36,29,10+120*v*a/b)]:
                line(x-w,-42,x-w,42);line(x+w,-42,x+w,42)
                line(x-w,-42,x+w,-42);line(x-w,y,x+w,y);line(x,y,x,y+29)
            line(-45,-42,-45,-55);line(-45,-55,36,-55);line(36,-55,36,-42)
        else:
            line(-75,0,75,0)
            for j in range(15):line(-75+j*10,-7,-67+j*10,7)
            c.rect(-65+v*120,-19,20,38)
    c.restoreState()
