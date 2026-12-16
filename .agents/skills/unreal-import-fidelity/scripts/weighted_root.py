"""Inspect an FBX that carries real skin weights on a node of type Root.

Blender 5.3 normally consumes this node as an armature object. Opt in only
for an affected file. The on-disk geometry and weight arrays stay untouched.
"""
from contextlib import contextmanager


def expose_root(tree):
    def elements(label):
        return next(e.elems for e in tree.elems if e.id==label)
    objects=elements(b'Objects')
    links={tuple(e.props[1:3]) for e in elements(b'Connections') if e.props[0]==b'OO'}
    roots=[o for o in objects if o.id==b'Model' and o.props[2]==b'Root']
    if len(roots)!=1:raise ValueError('Expected a single Root model')
    root=roots[0]
    clusters=[o for o in objects if o.id==b'Deformer' and o.props[2]==b'Cluster'
              and (root.props[0],o.props[0]) in links]
    if len(clusters)!=1:raise ValueError('Expected a single root skin cluster')
    arrays={e.id:e.props[0] for e in clusters[0].elems if e.id in (b'Indexes',b'Weights')}
    if len(arrays.get(b'Indexes',()))!=len(arrays.get(b'Weights',())) or not any(arrays.get(b'Weights',())):
        raise ValueError('No paired weights on root')
    print('WEIGHTED ROOT',root.props[1],len(arrays[b'Weights']),flush=True)
    root.props[2]=b'LimbNode'


@contextmanager
def root_as_bone(path):
    from io_scene_fbx import parse_fbx
    from pathlib import Path
    original=parse_fbx.parse
    processed=[]
    def parse(file,*args,**kwargs):
        tree,version=original(file,*args,**kwargs)
        if Path(file).resolve()==path.resolve():
            expose_root(tree)
            processed.append(True)
        return tree,version
    parse_fbx.parse=parse
    try:
        yield
        if len(processed)!=1:raise RuntimeError('Expected exactly one annotated FBX import')
    finally:
        parse_fbx.parse=original
