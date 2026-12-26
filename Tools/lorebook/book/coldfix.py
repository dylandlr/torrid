import glob,re
def fix(files,a,b,need=True):
    n=0
    for f in files:
        t=open(f).read()
        for A,B in ((a,b),(a.replace("’","'"),b.replace("’","'"))):
            if A in t: n+=t.count(A);t=t.replace(A,B)
            if A==a.replace("’","'") and A==a: break
        open(f,'w').write(t)
    print(n,a[:60])
    assert n or not need
D=glob.glob('/home/user/torrid/Docs/LoreBook/chapters/*.md')
def both(s,a,b): fix([f'{s}/words.py'],a,b);fix(D,a,b,False)
both('S4b','with the organ playing. It is called','with the organ playing. They put on old shawls for it, out of a hamper. It is called')
both('S5b','Four onions, dripping','Three onions, dripping')
both('S5b','behind his left shoulder','behind his right shoulder')
both('S1','worked pictures up the insides of the sleeves, in red, where nobody would see. A mill on one arm, a tree on the other. A heap of sand, and a bird on long legs.','worked pictures all over the lining, in red, where nobody would see. A mill on one side, a tree up the back. A heap of sand, and a bird on long legs.')
both('S1','with the coat on back to front, feeling along the sleeve with one finger','with the coat on inside out, feeling along it with one finger')
both('S4b','with nine others.','with thirty others.')
both('S6','I was thirty, and drank it too','I was forty-five, and drank it too')
both('S3a',"in Dyers' Close under the name of the dyer's daughter","on Shuttle Row under the name of a dyer's daughter")
fix(['S3a/spreads.py'],'Sunday. An egg for three.','Sunday at the Cutlers’. An egg for three.')
fix(['S4b/spreads.py'],'The Midwinter Pan. The small man is not sweating.','The Midwinter Pan, Brassworks. Two men, one furnace. Whoever sweats goes up, and whoever goes up has lost. The small man is not sweating.')
fix(['S5a/spreads.py'],'The eleventh night. They had never been introduced.','Shuttle Row, the eleventh night. They had never been introduced.')
t=open('S5b/spreads.py').read();a=",13.55,3.8,.78,9,.03,2)";i=t.index("+obj('tag.png'"+a)
t=t[:i]+"+'<div class=\"stillgoing\">Not retired. Both bags are still in.</div>'"+t[i:];open('S5b/spreads.py','w').write(t)
open('S5b/style.css','a').write("\n.stillgoing{position:absolute;left:12.3in;top:.62in;width:2.2in;font:italic 12pt/1.25 'goudyi','goudy';color:#16110c}\n")
for s in ('S1','S3b','S5a'):
    open(s+'/style.css','a').write("\n.dark .no,.no.pale{text-shadow:0 0 2pt #0b0908,0 0 4pt #0b0908,0 0 8pt rgba(11,9,8,.8)}\n")
