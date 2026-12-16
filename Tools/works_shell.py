"""Mechanical pivots for the four original Works shells. Blender metres, -Y front.

Masks select whole source triangles. UV islands are joined for adjacency
analysis only. None of the original face corners are welded or resampled.
"""
import numpy as np
import bpy
from mathutils import Vector

def _layout(code, q):
    x,y,z = q.T
    u = abs(x)
    labels = np.zeros(len(x), np.int32)
    parts = [('Hull', 0, (0,0,0), None, {})]
    def joint(mask, name, anchor, motions, parent=0, axis=None):
        labels[mask] = len(parts)
        parts.append((name,parent,anchor,axis,motions))
        return len(parts)-1

    if code == 'Dew':
        neck = joint((z>1.48)|((z>1.446)&(y<.075)), 'Cervical', (0,-.072,1.445),
                     {0:'.044*(1-cos(t))',2:'-.1570796327+.13*sin(t)'})
        bend = joint((z>1.806)|((z>1.68)&(y<-.065)), 'Recurve', (0,.331,1.804),
                     {0:'-.065*(1-cos(t))+.041*sin(t)',2:'-.1047197551+.04*sin(t)'}, neck)
        joint(((y<.139)&(z>1.9))|((y<-.065)&(z>1.68)), 'Bill', (0,.135,2.088),
              {0:'.102*(1-cos(t))-.034*sin(t)',2:'-.5235987756+.092*sin(2*t)'}, bend)
        edge = np.interp(z,[.24,.38,.68,.9,1.08,1.22,1.39],[.234,.242,.294,.298,.262,.232,.240])
        wings = (z>.245)&(y>.114)&(u>edge+.065*((y-.34)/.24)**2)
        for s,side in ((-1,'L'),(1,'R')):
            joint(wings&(s*x>0),'Mantle.'+side,(s*.298,.323,1.184),
                  {1:f'{-s*.103}*(1-cos(t))',0:'.039*sin(t)'})

    elif code == 'Sweep':
        hood = joint((y<-.156)&(u<.199)&(z>.147),'Visor',(0,-.149,.349),
                     {0:'-.047*(1-cos(1.5*t))+.022*sin(1.5*t)'})
        joint((y<-.164)&((z<.144)|((z<.174)&(u>.143)&(u<.199))), 'Scoop', (0,-.169,.164),
              {0:'-.115*(1-cos(1.5*t))'})
        for s,side in ((-1,'L'),(1,'R')):
            joint((y<-.26)&((s*x-.1)**2+(z-.224)**2<.037**2),'Optic.'+side,(s*.1,-.25,.224),
                  {2:'.083*sin(1.5*t)',0:'-.032*(1-cos(1.5*t))'},hood)

    elif code == 'Porter':
        joint(z>.918,'Postmaster',(0,.015,.915),
              {2:'.427*sin(.5*t)',0:'.065*(1-cos(.5*t))+.018*sin(t)'})
        for s,side in ((-1,'L'),(1,'R')):
            joint((s*x>.214)&(z>.43)&(z<.87),'Pannier.'+side,(s*.214,.055,.723),
                  {0:f'{s*.119}*sin(.5*t)',1:f'{-s*.035}*(1-cos(.5*t))'})

    elif code == 'Mole':
        for s,side in ((-1,'L'),(1,'R')):
            anchor = (s*.3575,-.1,.522)
            axis = np.array((s*.469,-.514,.7174))
            axis /= np.linalg.norm(axis)
            d = q-anchor
            h = d@axis
            r = np.linalg.norm(d-h[:,None]*axis,axis=1)
            joint((h>-.041)&(r<.082),'Stopcock.'+side,anchor,
                  {2:f'{s*1.19}*sin(2*t)'},axis=axis)
            joint((y<-.117)&((s*x-.127)**2+(z-.597)**2<.031**2),
                  'Sight.'+side,(s*.127,-.121,.597),
                  {0:'.07*sin(2*t)',2:'.104*sin(2*t)'})
    else:
        raise ValueError(code)
    return labels,parts

def _seams(p, faces, labels):
    # Match both half-edges despite GLB splits along UV islands.
    _,weld = np.unique(p.round(6),axis=0,return_inverse=True)
    w = weld.reshape(-1)[faces]
    a,b = w.ravel(),w[:,[1,2,0]].ravel()
    keys = np.minimum(a,b).astype(np.int64)*len(p)+np.maximum(a,b)
    idx = np.argsort(keys)
    i,j = idx[:-1],idx[1:]
    use = (keys[i]==keys[j])&(a[i]==b[j])&(a[i]!=b[i])
    i,j = i[use],j[use]

    # Minimize ragged interlocking teeth. Give a lone triangle to the
    # mechanism which contains two of its three neighbours.
    adj = np.arange(len(labels)).repeat(3)
    adj[i], adj[j] = j//3,i//3
    for step in range(2):
        x,y,z = labels[adj.reshape(-1,3)].T
        majority = np.where((x==y)|(x==z),x,np.where(y==z,y,labels))
        labels[:] = majority
    # Each casting is one connected part. Return isolated slivers (e.g.
    # underside of the overlapping wing scales) to their attached body.
    same = labels[i//3]==labels[j//3]
    left,right = i[same]//3,j[same]//3
    root = np.arange(len(labels))
    while True:
        lo,hi = np.minimum(root[left],root[right]),np.maximum(root[left],root[right])
        different = lo!=hi
        if not different.any():
            break
        np.minimum.at(root,hi[different],lo[different])
        while not np.array_equal(root,root[root]):
            root = root[root]
    sizes = np.bincount(root)
    seed = np.zeros(len(labels),bool)
    for label in np.unique(labels):
        candidates = root[labels==label]
        seed[candidates[sizes[candidates].argmax()]] = True
    while True:
        src,dst = np.concatenate((i,j))//3,np.concatenate((j,i))//3
        frontier = seed[root[src]] & ~seed[root[dst]]
        if not frontier.any():
            break
        owner = root.copy()
        owner[root[dst[frontier]]] = root[src[frontier]]
        labels[:] = labels[owner[root]]
        seed[root[dst[frontier]]] = True
    boundary = labels[i//3]!=labels[j//3]
    i,j = i[boundary],j[boundary]
    swap=labels[i//3]>labels[j//3]
    i[swap],j[swap]=j[swap],i[swap]
    return np.column_stack((labels[i//3],labels[j//3],faces.ravel()[i],faces[:,[1,2,0]].ravel()[i]))

def _read(seq,key,n,dtype=np.float32):
    arr=np.empty(len(seq)*n,dtype)
    seq.foreach_get(key,arr)
    return arr.reshape(-1,n)

def _reveals(index,edges,p,parts,materials,name,skin):
    """Recess the cut into a double lip on each casting. A central iron
    spindle stays across the gap as the two counterbores rotate apart."""
    verts,faces,slots=[],[],[]
    def tri(a,b,c,slot=0):
        faces.append((a,b,c))
        slots.append(slot)
    for first,second in np.unique(edges[:,:2],axis=0):
        if index not in (first,second):
            continue
        a,b = edges[(edges[:,0]==first)&(edges[:,1]==second),2:].T
        if second==index:
            a,b = b,a
        # Iterate independent contours separately, so hinge pairs don't
        # acquire a plate across the open space between their sockets.
        contour,xy=np.unique(np.vstack((p[a],p[b])),axis=0,return_inverse=True)
        ai,bi=xy.reshape(2,-1)
        inward=np.zeros_like(contour)
        inward[ai]=-skin[a]
        inward[bi]=-skin[b]
        component=np.arange(len(contour))
        for start,end in zip(ai,bi):
            if component[start]!=component[end]:
                component[component==component[end]]=component[start]
        for k in np.unique(component):
            subset=component==k
            ring=contour[subset]
            if len(ring)<3:
                continue
            indices=np.cumsum(subset)-1
            use=subset[ai]
            aa,bb=indices[ai[use]],indices[bi[use]]
            centre=ring.mean(0)
            # Area-weighted inward axis and lip depth in casting units.
            cross=np.cross(ring[aa]-centre,ring[bb]-centre).sum(0)
            mag=np.linalg.norm(cross)
            if mag<1.e-10:
                continue
            axis=cross/mag
            depth=min(.011,.083*np.sqrt(mag/(2*np.pi)))
            # Keep the backing clear of the outer enamel, particularly the
            # shallow sight glasses, where the seam is almost tangent.
            optic=any(parts[i][0].startswith(('Optic','Sight')) for i in (first,second))
            recess=inward[subset].copy()
            apron=name.startswith('Sweep ') and not optic
            if optic:
                depth=.007
                recess[:]=(0.,1.9,0.)
            elif apron:
                # Three castings meet in a U around the bucket. A circular
                # spindle would span across the exposed mouth. Roll a
                # deep return under each side of the opening instead.
                depth=.011
                recess[:]=(0.,1.35,0.)
                axis*=.25
            well=depth*recess
            off=len(verts)
            for scale,h in ((1.,0.),(.935,.27),(.855,1.)):
                if apron:
                    scale=1.
                verts.extend(centre+(ring-centre)*scale+axis*(depth*h)+well*min(1.6,h*2))
            n=len(ring)
            verts.append(centre+axis*depth+well.mean(0)*1.6)
            for i,j in zip(aa+off,bb+off):
                tri(j,i,i+n,1)
                tri(i+n,j+n,j,1)
                tri(j+n,i+n,i+2*n)
                tri(i+2*n,j+2*n,j+n)
                if not apron:
                    tri(j+2*n,i+2*n,off+3*n)
            if index!=first or depth<.0008 or optic or apron:
                continue
            # Male register under the moving shell, clear of the outer
            # enamel. The clipped, handed profile follows the real cut.
            off=len(verts)
            for h in (1.2,-.67,-1.8):
                verts.extend(centre+(ring-centre)*.76+axis*(depth*h)+well*1.6)
            verts.append(centre-axis*(depth*1.8)+well.mean(0)*1.6)
            for i,j in zip(aa+off,bb+off):
                tri(i,j,i+n)
                tri(j,j+n,i+n)
                tri(i+n,j+n,i+2*n,1)
                tri(j+n,j+2*n,i+2*n,1)
                tri(j+2*n,i+2*n,off+3*n)
    if not faces:
        return None
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(materials['iron'])
    mesh.materials.append(materials['brass'])
    mesh.polygons.foreach_set('material_index',np.array(slots,np.int32))
    mesh.update()
    return mesh

def build(code,obj,parent,materials,drive):
    source=obj.data
    collection=obj.users_collection[0]
    def link(name,mesh,node,loc):
        out=bpy.data.objects.new(code+' / '+name,mesh)
        collection.objects.link(out)
        out.parent=node
        out.location=loc
        if mesh is None:
            out.empty_display_type='ARROWS'
            out.empty_display_size=.034
        return out

    p=_read(source.vertices,'co',3)
    if len(source.loops)!=3*len(source.polygons):
        raise ValueError('Expected the triangulated source shell')
    f=_read(source.loops,'vertex_index',1,np.int32).reshape(-1,3)
    labels,parts=_layout(code,p[f].mean(axis=1))
    cuts=_seams(p,f,labels)
    uv=[(layer.name,_read(layer.data,'uv',2).reshape(-1,3,2)) for layer in source.uv_layers]
    normals=_read(source.corner_normals,'vector',3).reshape(-1,3,3)
    skin=np.zeros_like(p)
    np.add.at(skin,f.ravel(),normals.reshape(-1,3))
    skin/=np.maximum(1.e-10,np.linalg.norm(skin,axis=1,keepdims=True))
    slots=_read(source.polygons,'material_index',1,np.int32)
    frames=[parent]
    for k,(name,base,anchor,axis,expressions) in enumerate(parts):
        anchor=Vector(anchor)
        if k:
            pivot=link(name+' pivot',None,frames[base],anchor-Vector(parts[base][2]))
            if axis is not None:
                # A permanent bearing frame puts the wheel shaft on local Z.
                # Undo its rest orientation below the driven node.
                orient=Vector(axis).to_track_quat('Z','Y')
                pivot.rotation_euler=orient.to_euler()
                pivot=link(name+' arbor',None,pivot,(0,0,0))
                frame=link(name+' register',None,pivot,(0,0,0))
                frame.rotation_euler=orient.inverted().to_euler()
            else:
                frame=pivot
            frames.append(frame)
            for channel,expression in expressions.items():
                drive(pivot,'rotation_euler',channel,expression)
        take=labels==k
        verts,tri=np.unique(f[take],return_inverse=True)
        if not len(verts):
            raise ValueError('Empty articulation '+name)
        mesh=bpy.data.meshes.new(code+' '+name)
        mesh.from_pydata(p[verts].tolist(),[],tri.reshape(-1,3).tolist())
        for mat in source.materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',slots[take].ravel())
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
        for layer,coords in uv:
            dest=mesh.uv_layers.new(name=layer,do_init=False)
            dest.data.foreach_set('uv',coords[take].ravel())
        mesh.update()
        mesh.normals_split_custom_set(normals[take].reshape(-1,3).tolist())
        if k:
            link(name,mesh,frames[k],-anchor)
        else:
            obj.data=mesh
            obj.parent=parent
        insert=_reveals(k,cuts,p,parts,materials,code+' '+name+' liners',skin)
        if insert:
            link(name+' liners',insert,frames[k],-anchor)
    if code=='Mole':
        # The recess in the casting is almost planar. Give the strainer bars
        # real depth and side faces so the intake reads from a grazing view.
        verts=[];quads=[];mat_ids=[]
        def tube(rings,seg,slot,convert):
            start=len(verts)
            for t,r in rings:
                for j in range(seg):
                    u=j*2*np.pi/seg
                    verts.append(convert(t,r*np.cos(u),r*np.sin(u)))
            for i in range(len(rings)-1):
                for j in range(seg):
                    a=start+i*seg+j;b=start+i*seg+(j+1)%seg
                    quads.append((a,b,b+seg,a+seg));mat_ids.append(slot)
            for i in (0,len(rings)-1):
                ids=tuple(range(start+i*seg,start+(i+1)*seg))
                quads.append(ids if i else ids[::-1]);mat_ids.append(slot)
        z=.262
        for n in range(-4,5):
            x=n*.0236
            h=(.109**2-x*x)**.5
            tube([(-h,.0046),(h,.0046)],10,0,lambda t,u,v:(x+u,-.220+v,z+t))
            tube([(-h+.006,.0017),(h-.006,.0017)],6,1,lambda t,u,v:(x+u,-.2239+v,z+t))
        # Bronze front lip. The centre spindle and rim sit proud of the bars.
        for t in (-.037,.037):
            h=(.103**2-t*t)**.5
            tube([(-h,.002),(h,.002)],6,0,lambda x,u,v:(x,-.216+u,z+t+v))
        tube([(-.231,.010),(-.228,.014),(-.216,.014)],20,2,lambda t,u,v:(u,t,z-v))
        tube([(-.234,.0065),(-.231,.0075)],8,0,lambda t,u,v:(u,t,z-v))
        grill=bpy.data.meshes.new('Mole intake')
        grill.from_pydata(verts,[],quads)
        for key in ('iron','steel','brass'):grill.materials.append(materials[key])
        grill.polygons.foreach_set('material_index',np.array(mat_ids,np.int32))
        grill.update()
        link('Strainer',grill,parent,(0,0,0))
    if source.users==0:
        bpy.data.meshes.remove(source)
