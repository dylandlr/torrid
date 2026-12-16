"""Shared pronunciation and performance parameters. No model imports."""
import hashlib

voices=[
 ('M4',.987,.968),('F1',1.092,1.01),('F4',1.045,.984),('M1',.975,.934),
 ('M3',1.033,.942),('F2',.983,1.024),('M2',1.045,1.036),('F3',1.06,1.025),
 ('F5',1.119,.975),('M4',1.045,1.045),('M5',1.001,.977),('F4',.985,.933),
 ('M1',1.075,1.04),('F1',1.055,.941),('F2',1.08,1.062),('M3',.96,.99),
 ('F4',1.013,.909),('M2',1.086,1.042),('M4',1.003,.95),
 ('F1',1.035,.971),('M3',.948,.908),('F5',1.076,1.012)]

voices+= [('M2',.947,.924),('F3',1.033,.917),('M4',1.029,.897),('M5',1.024,.948),('F1',1.001,.936),('M1',1.049,.943)]

def prepare(node,row):
    person=int(node[8:10])
    # Ludo and Viri use their familiar ward voices during their harbour shifts.
    if node.startswith("dockhand") and person<6:
        person+=22
    name,speed,register=voices[person]
    line=row['text']
    for a,b in [('Vey','Vay'),('quays','keys'),('Quay','Key'),('quay','key'),('Iri','Ear-ee'),('Sef','Seff'),('Odo','Oh doe'),('Hessa','Hess-a'),('·',','),('—',', '),('’',"'")]:line=line.replace(a,b)
    if node=='neighbor03': line=line.replace("I'm about to owe","I'm about to oh")
    if person>=16:
        # Allow unworried recollection to breathe. Tighten the spoken questions.
        if node.endswith('b'):speed*=.968
        if node.endswith('a'):speed*=1.035
        line=line.replace('Sela','Sell-ah').replace('Rusk','Rusk').replace('Ossa','Oss-ah')
    key=hashlib.sha256(repr((line,voices[person]) if person<16 else (line,name,speed,register)).encode()).hexdigest()
    return person,name,speed,register,line,key
