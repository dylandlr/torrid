"""Project plate details onto existing fal castings, preserving original UVs."""
import works_finish as finish
from works_finish import np, cv, ROOT
from pathlib import Path
import sys
A=ROOT/'Art/Copper'
finish.WORK=ROOT/'Saved/CopperProof'
finish.WORK.mkdir(parents=True,exist_ok=True)
finish.SRC=A
finish.DEST=A/'Finish'
roles=['Coach','Ornament','Font','Registry']
# Keep the final approved cameras in source control, independent of Saved/.
manual={'Coach':[60,17,.419,.501,.49],'Ornament':[0,0,.445,.5,.5],
        'Font':[0.7648379153414848,8.31348749805275,0.45191571087044174,0.4998668478780693,0.5159092014249371],
        'Registry':[1.7689112028994138,24.884135169695224,0.42171614448279604,0.5322947495800971,0.4974774483846526]}
anchors={
'Coach':[(46,239,74,219),(176,288,237,228),(197,292,263,249),(418,261,468,220),(554,238,568,210),(178,500,260,522),(543,439,547,439),(201,397,259,383),(315,373,382,354),(430,349,467,338),(92,224,134,184),(92,389,102,386),(645,250,630,245),(320,209,337,184),(340,499,372,491),(460,151,485,159)],
'Ornament':[(50,67,58,58),(590,67,580,58),(50,573,58,581),(590,573,580,581),(320,320,320,320),(320,252,320,243),(320,383,320,395),(120,320,107,320),(522,320,530,320),(320,137,320,123),(320,499,320,516),(110,115,113,115),(530,115,525,115),(111,525,114,524),(530,525,525,525)],
'Font':[(320,117,320,105),(320,65,320,53),(226,66,223,61),(414,66,417,61),(320,222,320,223),(287,289,285,290),(321,369,320,365),(320,435,320,436),(320,586,320,592),(207,595,203,593),(432,595,435,593),(221,359,226,359),(415,359,414,359)],
'Registry':[(112,101,124,101),(534,106,521,101),(321,230,320,221),(147,320,160,321),(471,321,479,321),(154,394,165,392),(467,394,477,392),(316,507,319,514),(69,533,81,550),(548,538,555,550),(586,299,589,322),(72,457,80,476),(553,454,553,476)]}
def main():
    for name in roles:
        ref=cv.imread(str(A/(name+'.png')))
        data=finish.glb(A/(name+'.glb'))
        if '--align' in sys.argv:
            fit=manual[name] if '--solve' not in sys.argv else finish.align(name,ref,*data)
            finish.calibrate(name,ref,fit,*data)
            continue
        finish.POSE[name]=manual[name]
        finish.LANDMARKS[name]=anchors[name]
        finish.bake(name,ref,*data)
if __name__=='__main__':main()
