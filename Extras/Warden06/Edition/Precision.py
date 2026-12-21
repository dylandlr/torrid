"""Write a second Blender FBX with double-precision cluster transforms.

Scope is the Warden single-mesh, rigid, 61-joint FBX 7.4 export in cm.
Preserve bind pivots, remove numerical scale and shear from the rigid basis.
Do not alter vertices, UVs, keyframes,
or the FBX object hierarchy. Fail on unexpected or compressed layouts.
"""
from pathlib import Path
from struct import unpack_from
import numpy as np

def resolve_bind(src,dest):
    src,dest=map(Path,(src,dest))
    if src.resolve()==dest.resolve(): raise ValueError('Use a distinct output file.')
    blob=bytearray(src.read_bytes())
    assert blob[:23]==b'Kaydara FBX Binary  \x00\x1a\x00' and unpack_from('<I',blob,23)[0]==7400
    pose,local,link=[],[],[]
    def walk(i,end):
        while i+13<=end:
            nxt,n,l=unpack_from('<III',blob,i)
            if not nxt: break
            assert i+13<=nxt<=end
            h=i+13+blob[i+12]
            k=bytes(blob[i+13:h])
            if k in (b'Matrix',b'Transform',b'TransformLink'):
                assert n==1 and blob[h]==ord('d') and unpack_from('<III',blob,h+1)==(16,0,128)
                (pose if k==b'Matrix' else link if k==b'TransformLink' else local).append(h+13)
            walk(h+l,nxt)
            i=nxt
    walk(27,len(blob))
    assert (len(pose),len(local),len(link))==(63,61,61)
    def mat(i):
        return np.frombuffer(blob,dtype='<f8',count=16,offset=i).reshape(4,4).T
    assert np.array_equal(mat(pose[0]),np.eye(4)) and np.array_equal(mat(pose[1]),np.eye(4))
    initial=final=0.
    for ii,jj,pp in zip(local,link,pose[2:]):
        tgt=mat(ii);bone=mat(jj);bind=mat(pp)
        assert np.array_equal(bind,bone)
        initial=max(initial,float(np.max(np.abs(bone@tgt-np.eye(4)))))
        a,s,bt=np.linalg.svd(bone[:3,:3])
        assert np.max(np.abs(s-1))<.0001 and np.linalg.det(a@bt)>0
        bind[:3,:3]=bone[:3,:3]=a@bt
        tgt[:]=np.linalg.inv(bone)
        final=max(final,float(np.max(np.abs(bone@tgt-np.eye(4)))))
    assert initial<.0005 and final<1e-10
    dest.parent.mkdir(exist_ok=True,parents=True)
    with dest.open('xb') as f:f.write(blob)
    return dict(joints=61,original_error=initial,adjusted_error=final)

def portable_fbx(source,texture_folder='../4K'):
    """Rebuild only Blender FBX 7.4 filename metadata. Preserve all connection, matrix, mesh and motion bytes."""
    from struct import pack,pack_into
    from pathlib import PurePosixPath
    from hashlib import sha256
    import re
    assert __debug__ and source[:23]==b'Kaydara FBX Binary  \x00\x1a\x00' and unpack_from('<I',source,23)==(7400,)
    assert texture_folder in ('../4K','../Edition/4K')
    view=memoryview(source)
    out=bytearray(view[:27])
    changes=[]
    references=set()
    digest=sha256()
    def split(values,num):
        values=bytes(values)
        items=[]
        p=0
        for _ in range(num):
            assert values[p:p+1]==b'S'
            length=unpack_from('<I',values,p+1)[0]
            items.append(values[p+5:p+5+length])
            p+=5+length
        assert p==len(values)
        return items
    def rewrite(keys,values,num):
        altered=None
        if keys in ((b'Objects',b'Video',b'Properties70',b'P'),(b'FBXHeaderExtension',b'SceneInfo',b'Properties70',b'P')):
            if values[0]==83 and num==5:
                prop=bytes(values[5:5+unpack_from('<I',values,1)[0]])
                if prop in (b'Path',b'Original|ApplicationNativeFile'):
                    altered='image' if prop==b'Path' else 'author'
                elif prop.startswith(b'Original|Applicat') and b'.blend' in bytes(values):
                    altered='author'
                elif prop in (b'Original|FileName',b'DocumentUrl',b'SrcDocumentUrl'):
                    altered='document'
        elif keys[:2] in ((b'Objects',b'Video'),(b'Objects',b'Texture')) and len(keys)==3 and keys[-1].lower() in (b'filename',b'relativefilename'):
            altered='image'
        if not altered:return values
        items=split(values,num)
        leaf=PurePosixPath(items[-1].replace(b'\\',b'/').decode('utf8')).name
        if altered=='image':
            assert re.fullmatch(r'T_(Enamel|Works)_(BC|N|ORM)\.png',leaf),leaf
            replacement=texture_folder+'/'+leaf
            references.add(replacement)
        elif altered=='author':
            replacement='Warden06.blend'
        else:replacement='Warden06.fbx'
        if items[-1]!=replacement.encode('utf8'):changes.append(altered)
        items[-1]=replacement.encode('utf8')
        return b''.join(b'S'+pack('<I',len(v))+v for v in items)
    def walk(i,limit,line=()):
        while i<limit:
            nxt,count,length,namelen=unpack_from('<IIIB',view,i)
            if not nxt:
                assert view[i:i+13]==bytes(13)
                out.extend(view[i:i+13])
                return i+13
            h=i+13+namelen
            assert h+length<=nxt<=limit and namelen
            node=bytes(view[i+13:h])
            path=line+(node,)
            old=view[h:h+length]
            new=rewrite(path,old,count)
            digest.update(pack('<II',len(line),count));digest.update(node)
            if new is old:digest.update(old)
            else:digest.update(b'Filename metadata')
            j=len(out)
            out.extend(pack('<IIIB',0,count,len(new),namelen))
            out.extend(node)
            out.extend(new)
            if h+length<nxt:assert walk(h+length,nxt,path)==nxt
            pack_into('<I',out,j,len(out))
            i=nxt
        return i
    end=walk(27,len(view))
    assert source[end:end+16]==bytes.fromhex('fabcab09d0c8d466b176fb831cf7267e')
    out.extend(view[end:end+20])
    out.extend(bytes(16-len(out)%16))
    tail=end+20+(16-(end+20)%16)
    assert source[tail:tail+4]==pack('<I',7400)
    out.extend(view[tail:])
    assert not re.search(rb'(?i)[a-z]:[\\/]users[\\/]',out)
    return bytes(out),dict(data_sha256=digest.hexdigest(),changed=len(changes),maps=sorted(references))
