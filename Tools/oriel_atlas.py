"""Pack independent 1K Cycles renders into one RGBA material atlas."""
from PIL import Image
import studio
from pathlib import Path
A=studio.R/'Art/Oriel'
S=studio.S/'frames/Blender'
def assemble():
    sheet=Image.new('RGBA',(4096,4096))
    for k in range(16):
        tag=('Back' if k<8 else 'Veil')+'_'+str(k%8)
        im=Image.open(S/f'Oriel_{tag}.png')
        assert im.size==(1024,1024)
        im=im.convert('RGBA')
        if k>=8:
            assert im.getchannel('A').getextrema()==(0,255)
        else:assert im.getchannel('A').getextrema()==(255,255)
        sheet.paste(im,(k%4*1024,k//4*1024))
    A.mkdir(exist_ok=True,parents=True)
    sheet.save(A/'T_Lantern.png')
    studio.event('Export','Oriel / 4096','Eight back walls and eight independent foregrounds, one 4K atlas.',A/'T_Lantern.png','Baked')
if __name__=='__main__':assemble()
