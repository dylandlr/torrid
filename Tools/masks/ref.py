"""dyl's original shell with its own materials, fitted, shut"""
import sys; from view import *; import view; from dark import dark
import os
K='oakum'; W=pickle.load(open('wear_oakum.pkl','rb')); real=pickle.load
def load_(f):
    P=real(f)
    if 'tide' in f.name: st=P['parts']['Strap'],P['parts']['Buckle']; P=dict(P); P['parts']={n:q for n,q in W['parts'].items() if 'Faceplate' in n}
    return P
view.pickle=type('p',(),dict(load=staticmethod(load_))); view.NEW=False; os.environ['X']='1'
src=open('view.py').read(); 
view.NEW=True; ex=view.extra
s0=set(); view.extra=ex
def build():
    ns=dict(view.__dict__); exec(src.replace("and not(NEW and m.name.startswith('Blacktide |'))",""),ns); ns['pickle']=view.pickle; return ns['build'](K)
s,P,parts,O=build(); setup(s,K,int(os.environ.get('SMP',24))); H=M.Vector((0,-3,163.3-2)); dark(s,K,H); R=int(os.environ.get('RES',900))
for i,a in enumerate(sys.argv[2:]): az,el,z=map(float,a.split(',')); shot(H,az,el,z,f'/root/w/o/{sys.argv[1]}{i}.png',(R,R))
