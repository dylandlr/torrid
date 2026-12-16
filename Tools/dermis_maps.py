"""Generate facial masks from the original Rigger UV atlas, and a shared DirectX pore normal."""
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'Art' / 'Player'
WEAVE = ROOT / 'Weave'


def write(path, rgb):
    Image.fromarray(np.rint(np.clip(rgb, 0, 1)*255).astype(np.uint8)).save(path)


def ramp(a, lo, hi):
    t = np.clip((a-lo)/(hi-lo), 0, 1)
    return t*t*(3-2*t)


def dermis(edition):
    base = ROOT / edition
    r, g, b = np.asarray(Image.open(base/'T_Rigger_Head_Base.png').convert('RGB'), np.float32).transpose(2,0,1)
    mr = np.asarray(Image.open(base/'T_Rigger_Head_MR.png').convert('RGB'), np.float32)/255
    # Reject dark hair, grey streaks, goggle glass and metal. The automatic
    # metalness on blond highlights and lit skin is unreliable on its own.
    skin = ramp(r, 44, 94)*ramp(r-g, 9, 28)*ramp(r-b, 11, 26)*(1-ramp(mr[:,:,2], .42, .85))
    skin = np.asarray(Image.fromarray(np.uint8(skin*255)).filter(ImageFilter.GaussianBlur(1.25)), np.float32)/255
    assert .02 < skin.mean() < .6, (edition, skin.mean())
    # Preserve the original non-skin response. Slightly oilier on lighter peaks.
    rough = np.clip(.535+.32*(mr[:,:,1]-.65)-.077*ramp(r, 100, 220), .395, .64)
    pack = np.stack([skin, rough*skin+mr[:,:,1]*(1-skin), mr[:,:,2]*(1-skin)], axis=-1)
    write(base/'T_Orbit_Dermis.png', pack)
    print(edition, 'skin coverage %.2f%%; mean roughness %.3f' % (100*skin.mean(), np.average(rough,weights=skin)))


def pores():
    h = Image.open(WEAVE/'Pores.png').convert('L')
    assert h.width == h.height and h.width >= 1024
    detail = np.asarray(h,np.float32)-np.asarray(h.filter(ImageFilter.GaussianBlur(9)),np.float32)
    def slope(axis):
        d = np.roll(detail,1,axis)-np.roll(detail,-1,axis)
        assert d.std() > .01
        return np.clip(d*(.065/d.std()),-.19,.19)
    x, y = slope(1), slope(0)
    n = np.stack([x,y,np.ones_like(x)],axis=-1)
    write(WEAVE/'T_Orbit_Pores_NDX.png', .5+.5*n/np.linalg.norm(n,axis=-1,keepdims=True))


if __name__ == '__main__':
    for ed in ('Brine','Marl'):
        dermis(ed)
    pores()
