"""Exercise the weighted-root inspection guard with minimal FBX records."""
from types import SimpleNamespace as Record
from weighted_root import expose_root
import unittest


def node(key,*props,children=()):
    return Record(id=key,props=list(props),elems=list(children))


class RootCheck(unittest.TestCase):
    def setUp(self):
        self.root=node(b'Model',1,b'Pin',b'Root')
        self.values=node(b'Weights',[.25,1])
        self.cluster=node(b'Deformer',2,b'pin',b'Cluster',children=[node(b'Indexes',[0,1]),self.values])
        self.objects=node(b'Objects',children=[self.root,self.cluster])
        self.links=node(b'Connections',children=[node(b'C',b'OO',1,2)])
        self.tree=node(b'file',children=[self.objects,self.links])

    def test_real_influence(self):
        expose_root(self.tree)
        self.assertEqual(self.root.props[2],b'LimbNode')
        self.assertEqual(self.values.props[0],[.25,1])

    def test_no_guessing(self):
        for bad in ([],[1],[0,0]):
            self.values.props[0]=bad
            with self.assertRaises(ValueError):expose_root(self.tree)
        self.values.props[0]=[.25,1]
        self.links.elems.clear()
        with self.assertRaises(ValueError):expose_root(self.tree)
        self.assertEqual(self.root.props[2],b'Root')


if __name__=='__main__':
    unittest.main()
