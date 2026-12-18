import os
import sys, json, struct, io
from pygltflib import GLTF2
from PIL import Image
import numpy as np
for p in sys.argv[1:]:
    g = GLTF2().load(p)
    blob = g.binary_blob()
    print("=====", p.split('/')[-1])
    print("generator:", g.asset.generator, "| meshes", len(g.meshes), "nodes", len(g.nodes), "skins", len(g.skins), "anims", len(g.animations), "mats", len(g.materials), "imgs", len(g.images))
    tris=0; verts=0; mn=np.array([1e9]*3); mx=-mn
    for m in g.meshes:
        for pr in m.primitives:
            a=g.accessors[pr.attributes.POSITION]; verts+=a.count
            mn=np.minimum(mn,a.min); mx=np.maximum(mx,a.max)
            if pr.indices is not None: tris+=g.accessors[pr.indices].count//3
            attrs=[k for k,v in pr.attributes.__dict__.items() if v is not None]
        print(" mesh",m.name,"prims",len(m.primitives),"attrs",attrs)
    print(" verts",verts,"tris",tris,"bbox",np.round(mn,3),np.round(mx,3),"size",np.round(mx-mn,3))
    for n in g.nodes:
        if n.scale or n.rotation or n.matrix: print(" node",n.name,"s",n.scale,"r",n.rotation,"m",n.matrix is not None)
    for s in g.skins: print(" skin joints",len(s.joints), [g.nodes[j].name for j in s.joints][:70])
    for an in g.animations: print(" anim", an.name, len(an.channels))
    for mt in g.materials:
        pb=mt.pbrMetallicRoughness
        if pb is None: print(' mat', mt.name, 'no PBR block (geometry only)'); continue
        print(" mat",mt.name,"base",pb.baseColorTexture.index if pb.baseColorTexture else None,"mr",pb.metallicRoughnessTexture.index if pb.metallicRoughnessTexture else None,"n",mt.normalTexture.index if mt.normalTexture else None,"occ",mt.occlusionTexture is not None,"emis",mt.emissiveTexture is not None,"alpha",mt.alphaMode,"metal",pb.metallicFactor,"rough",pb.roughnessFactor, "ext", list((mt.extensions or {}).keys()))
    for i,im in enumerate(g.images):
        bv=g.bufferViews[im.bufferView]; data=blob[bv.byteOffset or 0:(bv.byteOffset or 0)+bv.byteLength]
        img=Image.open(io.BytesIO(data)); print(" img",i,im.mimeType,img.size,img.mode,round(bv.byteLength/1e6,2),"MB")
        dump=os.environ.get("GLB_DUMP")
        if dump: (img if img.size[0]<=4096 else img.resize((2048,2048))).save(os.path.join(dump, f"{os.path.basename(p)[:12]}_img{i}.png"))
    print(" textures", [(t.source, t.sampler) for t in g.textures], "extUsed", g.extensionsUsed)
