"""Run with Python and the comparison dependencies. No game assets required."""
import unittest
import numpy as np
from compare import compare,normalize_bones
from scipy.sparse import csr_matrix
from compare_maps import compare_map
from PIL import Image
import tempfile
from pathlib import Path
from pixels import measure

class FidelityChecks(unittest.TestCase):
    def setUp(self):
        m=np.zeros((6,12))
        m[:,:3]=[[0,0,0],[1,0,0],[0,1,0],[0,1,0],[1,0,0],[1,1,0]]
        m[:,7]=1
        m[:,3:5]=m[:,:2]
        m[3:5,3:5]+=.1  # coincident vertices on opposite sides of a UV seam
        self.m=m
    def test_reordering_seam_and_winding(self):
        n=self.m[[4,5,3,1,2,0]].copy()
        r=compare(self.m,n,(4096,2048))
        self.assertEqual((r['reversed_faces'],r['uv0_texels']['max']),(0,0))
        n[0,4]+=1/2048
        n[[0,1]]=n[[1,0]]
        r=compare(self.m,n,(4096,2048))
        self.assertEqual((r['reversed_faces'],r['uv0_texels']['max']),(1,1))
    def test_missing_or_ambiguous(self):
        self.assertIn('review',compare(self.m,self.m[:3],(1,1)))
        duplicate=np.vstack([self.m[:3]]*2)
        self.assertIn('review',compare(duplicate,duplicate,(1,1)))
    def test_material_swap_with_equal_totals(self):
        tags=['a','b']
        good=compare(self.m,self.m[[4,5,3,1,2,0]],(1,1),(tags,tags[::-1]))
        self.assertEqual(good['changed_material_faces'],0)
        r=compare(self.m,self.m,(1,1),(tags,tags[::-1]))
        self.assertEqual(r['changed_material_faces'],2)
        self.assertIn('review',r)
    def test_weights(self):
        idx=[4,5,3,1,2,0]
        w=np.vstack([np.linspace(0,1,6),np.linspace(1,0,6)]).T
        v=w[idx,::-1].copy()
        a=csr_matrix(w),{'tip_L':'hand_L','hand_L':'root'}
        def run(matrix):
            b=csr_matrix(matrix),normalize_bones(['hand.L','tip.L'],['root','hand.L'])
            return compare(self.m,self.m[idx],(1,1),weights=(a,b))
        self.assertAlmostEqual(run(v)['skin']['redistributed_mass']['max'],0)
        v[0]=[.45,.55]
        self.assertAlmostEqual(run(v)['skin']['redistributed_mass']['max'],.25)
        v[1]=0
        self.assertIn('review',run(v))
        with self.assertRaises(ValueError):normalize_bones(['hand.L','hand_L'],['',''])
    def test_maps(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b=[Path(folder)/(s+'.png') for s in 'ab']
            im=Image.new('RGB',(3,2),(1,2,3))
            im.save(a)
            im=im.convert('RGBA')
            im.save(b)
            self.assertTrue(compare_map(a,b)['match'])
            im.putpixel((2,1),(1,2,3,254))
            im.save(b)
            self.assertEqual(compare_map(a,b)['peak_rgba'],[0,0,0,1])
            im.resize((4,2)).save(b)
            self.assertFalse(compare_map(a,b)['match'])
    def test_mask(self):
        a=np.zeros((2,2,3),np.uint8)
        b=a.copy();b[0,0]=[1,2,3];b[1,1]=255
        sel=np.array([[True,False],[False,False]])
        self.assertEqual(measure(a,b,sel)['mean_abs_rgb'],2)
        with self.assertRaises(ValueError):measure(a,b,sel&False)
        with self.assertRaises(ValueError):measure(a,b[:1],sel)

if __name__=='__main__':unittest.main()
