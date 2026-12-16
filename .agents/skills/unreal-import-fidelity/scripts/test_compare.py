"""Run with Python and the comparison dependencies. No game assets required."""
import unittest
import numpy as np
from compare import compare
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
    def test_mask(self):
        a=np.zeros((2,2,3),np.uint8)
        b=a.copy();b[0,0]=[1,2,3];b[1,1]=255
        sel=np.array([[True,False],[False,False]])
        self.assertEqual(measure(a,b,sel)['mean_abs_rgb'],2)
        with self.assertRaises(ValueError):measure(a,b,sel&False)
        with self.assertRaises(ValueError):measure(a,b[:1],sel)

if __name__=='__main__':unittest.main()
