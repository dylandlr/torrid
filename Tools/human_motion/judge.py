"""How far is a stride from real people? Fitted on one group of people, checked on others.

distance = root mean square of (stride - typical person at this speed) / spread between people, over 7 stride
numbers and 27 joint curves, each block counting once. A person's own percentile is found with that person left out.

That average hides one bad joint among many good ones, so there is a second number. worst = mean of the three oddest
parts, where a part is the size of one joint's movement (log), its shape, how jerky it is, or a stride number, each in
spreads between people. A walk passes only if both numbers are inside the range of 95% of real people."""
import numpy as np
from measure import vector,CURVES,SCALARS,N

BLOCK=[slice(i,i+1) for i in range(len(SCALARS))]+[slice(len(SCALARS)+i*N,len(SCALARS)+(i+1)*N) for i in range(len(CURVES))]
NAMES=SCALARS+CURVES
SKIP={'speed'}
def basis(v):
    v=(np.atleast_1d(v)-.4)/.12
    return np.stack([np.ones_like(v),v,v*v],1)

class Judge:
    def __init__(self,people,ridge=2.):
        """people: {name: [stride, ...]}"""
        self.people=people;self.ridge=ridge
        self.X,self.v,self.w,self.who=[],[],[],[]
        for p,ss in people.items():
            for s in ss:self.X.append(vector(s));self.v.append(s['scalars']['speed']);self.w.append(1/np.sqrt(len(ss)));self.who.append(p)
        self.X=np.array(self.X);self.v=np.array(self.v);self.w=np.array(self.w);self.who=np.array(self.who)
        self.fit(np.ones(len(self.X),bool))
    def fit(self,keep):
        B=basis(self.v[keep]);w=self.w[keep][:,None]
        reg=np.diag([1e-6,self.ridge,self.ridge*2])
        self.coef=np.linalg.solve(B.T@(w*B)+reg,B.T@(w*self.X[keep]))
        r=self.X[keep]-B@self.coef
        var=(w*r*r).sum(0)/w.sum()
        self.sd=np.empty(len(var))
        # One spread for a whole curve, eased by the local one: a joint that every person holds still counts more there.
        for b in BLOCK:self.sd[b]=np.sqrt(.5*var[b]+.5*var[b].mean())
        q=np.array([self.parts(x,b) for x,b in zip(self.X[keep],B)])
        m=(w*q).sum(0)/w.sum();self.mid=m;self.wide=np.sqrt((w*(q-m)**2).sum(0)/w.sum())
        return self
    def parts(self,x,b):
        want=b@self.coef;n=len(SCALARS)
        a,c=x[n:].reshape(-1,N),want[n:].reshape(-1,N);a=a-a.mean(1,keepdims=True);c=c-c.mean(1,keepdims=True)
        sa,sc=a.std(1)+1e-5,c.std(1)+1e-5;soft=.15*self.sd[n:].reshape(-1,N).mean(1)
        k=np.abs(np.fft.rfft(a,axis=1))
        return np.concatenate([(x[:n]-want[:n])/self.sd[:n],np.log((sa+soft)/(sc+soft)),
                               np.arctanh(np.clip((a*c).mean(1)/sa/sc,-.98,.98)),np.log((k[:,5:16]**2).sum(1)**.5+.02*k[:,1:5].max(1)+1e-9)-np.log(k[:,1:5].max(1)+1e-9)])
    def odd(self,x,v):
        z=(self.parts(x,basis(v)[0])-self.mid)/self.wide;z[0]=0
        n=len(SCALARS)+len(CURVES)
        z[n:n+len(CURVES)]=np.minimum(z[n:n+len(CURVES)],0)      # a shape can be too different, never too alike
        return np.abs(z)
    def worst(self,x,v):return float(np.sort(self.odd(x,v))[-3:].mean())
    def both(self,s):x=vector(s);v=s['scalars']['speed'];return np.array([self.distance(x,v),self.worst(x,v)])
    def blocks(self,x,v):
        z=(x-(basis(v)@self.coef)[0])/self.sd
        return np.array([np.sqrt((z[b]**2).mean()) for b in BLOCK])
    def distance(self,x,v):
        z=self.blocks(x,v);k=[i for i,n in enumerate(NAMES) if n not in SKIP]
        return float(np.sqrt((z[k]**2).mean()))
    def of(self,s):return self.distance(vector(s),s['scalars']['speed'])
    def crowd(self,two=False):
        """Each person judged by all the others: the scale that a character is read against."""
        out={}
        for p in self.people:
            self.fit(self.who!=p)
            out[p]=np.median([self.both(s) for s in self.people[p]],0) if two else float(np.median([self.of(s) for s in self.people[p]]))
        self.fit(np.ones(len(self.X),bool))
        return out
    def report(self,ss,top=8):
        b=np.median([self.blocks(vector(s),s['scalars']['speed']) for s in ss],0)
        return sorted(zip(NAMES,b.round(2)),key=lambda t:-t[1])[:top]
    def oddest(self,ss,top=8):
        z=np.median([self.odd(vector(s),s['scalars']['speed']) for s in ss],0)
        return sorted(zip(SCALARS+['size of '+c for c in CURVES]+['shape of '+c for c in CURVES]+['jerkiness of '+c for c in CURVES],z.round(1)),key=lambda t:-t[1])[:top]
