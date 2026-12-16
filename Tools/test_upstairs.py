"""Test the exported Six Wards rooms, landing paths, lift menus and house enquiries.

Run with python Tools/test_upstairs.py after city.py and upper_story.py.
Reads the same world survey, packed triangle coordinates and story JSON as Unreal.
"""
import json
from math import dist, isclose, isfinite
from pathlib import Path
import struct
import zlib

import numpy as np
from scipy.ndimage import label

CONTENT = Path(__file__).resolve().parents[1] / "Content"
PAD = .23   # StreetMove's expanded wall boxes, in metres
LEVELS = (2,1,0,1,0,1,1,2,1,1,2,0,1,2,1,2,1,0)
QUEST_LOTS = ("00_2", "03_1", "08_1", "10_2", "13_2", "16_1")


def read(path):
    return json.loads((CONTENT / path).read_text(encoding="utf-8-sig"))


def packed_quarters():
    groups = {i: [] for i in range(6)}
    with (CONTENT / "Models/Streets.tide").open("rb") as stream:
        magic, count = struct.unpack("<4si", stream.read(8))
        assert magic == b"VEY1"
        for _ in range(count):
            group, style, x, y, z, size, n = struct.unpack("<16si3fii", stream.read(40))
            packed = stream.read(n)
            if not group.startswith(b"WdsQuarter"):
                continue
            assert (x,y,z) == (35000,0,0)
            rows = np.frombuffer(zlib.decompress(packed), dtype="<f4").reshape(-1,3,18)
            assert rows.nbytes == size and np.isfinite(rows).all()
            # Centimetres north/east/up -> metres east/north/up. Keep emission.
            coords = rows[:,:,[1,0,2,13]]
            coords[:,:,:3] /= 100
            groups[int(group.rstrip(b"\0")[-1:])].append(coords)
    return {i: np.concatenate(parts) for i,parts in groups.items()}


def clear_segment(start, end, walls):
    """Exact segment clipping, including endpoint clearance at spawn and return."""
    for box in walls:
        a, b = 0., 1.
        for k in (0,1):
            lo, hi = box[k]-PAD, box[k+2]+PAD
            v = end[k]-start[k]
            if abs(v) < 1e-9:
                if not lo < start[k] < hi:
                    break
                continue
            p, q = (lo-start[k])/v, (hi-start[k])/v
            a, b = max(a,min(p,q)), min(b,max(p,q))
        else:
            assert a >= b, (start,end,"path obstructed",box)


def check_view(mesh, eye, target, key):
    """An unobstructed view up to the final 30 cm occupied by the model itself."""
    assert .65 < dist(eye[:2],target[:2]) < 1.95, (key,eye,target)
    p = mesh[:,:,:3]
    ray = np.subtract(target,eye)
    v0, v1, v2 = p.transpose(1,0,2)
    e, f = v1-v0, v2-v0
    h = np.cross(ray,f)
    dot = lambda x,y: np.sum(x*y,axis=1)
    det = dot(e,h)
    inv = np.divide(1.,det,where=abs(det)>1e-8,out=np.zeros_like(det))
    d = eye-v0
    q = np.cross(d,e)
    u, v, t = inv*dot(d,h), inv*dot(ray,q), inv*dot(f,q)
    hit = (u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1-.30/np.linalg.norm(ray))
    assert not hit.any(), (key,"blocked line of sight",p[hit][0])
    luminous = mesh[:,:,3] >= 4
    assert np.any(luminous & (np.linalg.norm(p-target,axis=2)<.36)), (key,"missing interaction light")


def street_region(city):
    xs = np.arange(-389,390)/10
    ys = np.arange(-490,491)/10
    mask = np.ones((len(ys),len(xs)),dtype=bool)
    for x,y,r,t in city["walls"]:
        mask[np.ix_((ys>y-PAD)&(ys<t+PAD),(xs>x-PAD)&(xs<r+PAD))] = False
    region = label(mask)[0]
    zone = lambda p: region[round(p[1]*10)+490, round(p[0]*10)+389]
    main = zone((0,-47))
    assert main > 0
    return lambda p: zone(p)==main


def survey(city, upstairs):
    packed = packed_quarters()
    connected = street_region(city)
    assert len(city["homes"]) == len(LEVELS)
    entries = {i for i,n in enumerate(LEVELS) if n}
    assert len(city["landings"]) == len(entries) == 14
    assert len(city["upper"]) == sum(LEVELS) == 19
    assert {l["home"] for l in city["landings"]} == entries
    floors = {r["id"][4:]: r for r in city["upper"]}
    assert set(upstairs) == ({"loft"+code for code in floors} |
                             {f"hoist{i:02}" for i in entries})
    for entry in city["landings"]:
        i = entry["home"]
        home = city["homes"][i]
        x,y = home["center"]
        door, spawn, panel = home["door"], entry["spawn"], entry["lift"]
        s = entry["sign"]
        assert s in (-1,1) and (y-door[1])*s > 0
        assert connected(door) and connected(spawn), i
        assert dist(spawn, [x,y-3.07*s,1.67]) < 1e-4
        assert (panel[0]-x)*s > 1 and (spawn[1]-panel[1])*s > 0
        clear_segment(door,spawn,city["walls"])
        m = packed[i//3]
        subset = m[(abs(m[:,0,0]-x)<6) & (abs(m[:,0,1]-y)<6)]
        check_view(subset,spawn,panel,home["name"])
        menu = upstairs[f"hoist{i:02}"]["choices"]
        options = [c["to"] for c in menu]
        crossings = ['@room%02d_3'%i] if i in (1,5,6,8,10,12) else []
        assert options == [f"@room{i:02}_{j}" for j in range(LEVELS[i]+1)] + crossings + [""], (i,options)
        assert all(c["label"].strip() and not c.get("need") and not c.get("block") for c in menu)
        for j in range(1,LEVELS[i]+1):
            code = f"{i:02}_{j}"
            r = floors[code]
            assert (r["id"],r["home"],r["level"],r["sign"]) == ("loft"+code,i,j,s)
            assert r["name"] in menu[j]["label"]
            z, lift, desk = r["z"], r["lift"], r["focus"]
            if j>1:
                assert isclose(z-floors[f"{i:02}_{j-1}"]["z"],2.84)
            assert 4<z<11 and z<desk[2]<z+1.6 and z<lift[2]<z+1.6
            spawn = r["spawn"]
            assert isclose(spawn[2], z+1.67)
            assert (spawn[1]-lift[1])*s > 1 and (desk[1]-spawn[1])*s > 3
            a,b,c,d = r["bounds"]
            assert a < x < c and b < y < d
            assert len(r["walls"])>=6 and len(r["lights"])>=2
            for light in r["lights"]:
                assert len(light)==8 and all(map(isfinite,light))
                assert a<light[0]<c and b<light[1]<d and z<light[2]<z+2.55
                assert light[6]>0 and light[7]>0
            for l,u,h,v in r["walls"]:
                assert a-.02 <= l < h <= c+.02 and b-.02 <= u < v <= d+.02, (code,l,u,h,v)
            near = [desk[0],desk[1]-s*1.18,spawn[2]]
            for p in (spawn,near):
                assert a+PAD<p[0]<c-PAD and b+PAD<p[1]<d-PAD
            clear_segment(spawn,near,r["walls"])
            interior = subset[(subset[:,0,2]>z-.11)&(subset[:,0,2]<z+2.7)]
            check_view(interior,spawn,lift,code)
            check_view(interior,near,desk,code)
            # Probe a body-height corridor through actual render triangles too.
            # Remove carpets and overhead beams. Testing projected triangle boxes
            # is deliberately conservative for angled furniture.
            low = interior[:,:,:3].min(axis=1)
            high = interior[:,:,:3].max(axis=1)
            blocks = (low[:,2] < z+1.86) & (high[:,2] > z+.09)
            clear_segment(spawn,near,np.column_stack((low[blocks,:2],high[blocks,:2])))
            # Guard against an old packet still containing the solid skyline box.
            coords = interior[:,:,:3]
            assert (np.abs(coords[:,:,2]-z)<1e-4).all(axis=1).sum() >= 100, code
            evidence = (np.linalg.norm(coords-desk,axis=2)<.28).all(axis=1)
            assert (evidence & (coords[:,:,2].max(axis=1)>z+.976)).sum()>=12, code
    print("PASS 14 ground approaches, 19 upper walking routes, 52 sight lines and illuminated targets in Streets.tide")
    return floors

def options(row, marks):
    active = [c for c in row["choices"]
              if set(c.get("need",())) <= marks and not marks.intersection(c.get("block",()))]
    assert active and all(c["label"].strip() for c in active)
    result = {c["to"]: c for c in active}
    assert len(result)==len(active), row
    return result


def story(floors, upstairs, residents):
    proofs = {}
    for code,room in floors.items():
        obj = upstairs["loft"+code]
        assert obj["speaker"].strip() and obj["text"].strip()
        available = options(obj,set())
        assert set(available)=={""} and available[""]["set"]==["exam"+code]
        proofs[code] = available[""]["set"][0]
        if code not in QUEST_LOTS:
            assert room["resident"]==-1 and not room["title"]
    assert len(set(proofs.values()))==19
    names = set()
    for i,code in enumerate(QUEST_LOTS,16):
        room = floors[code]
        assert room["resident"]==i and room["title"].strip()
        who, case, solved, met = f"neighbor{i}", f"case{i}", f"solved{i}", f"met{i}"
        proof = proofs[code]
        group = {k:v for k,v in residents.items() if k.startswith(who)}
        assert set(group)=={who+suffix for suffix in ("","a","b","c","d","e")}
        name = group[who]["speaker"]
        assert name and name not in names
        names.add(name)
        for key,row in group.items():
            assert row["speaker"]==name and row["text"].strip()
            assert all(not c["to"] or c["to"] in group for c in row["choices"]), key
        # Other discoveries must never unlock this case's choice.
        assert who+"c" not in options(group[who],set(proofs.values())-{proof})
        for early in (True,False):
            for branch,mark,other in (("d","first","second"),("e","second","first")):
                flags = {proof} if early else set()

                def visit(src, dest):
                    nxt = who+dest if dest else ""
                    active = options(group[who+src],flags)
                    assert nxt in active, (who,src,dest,flags)
                    flags.update(active[nxt].get("set",()))

                if not early:
                    visit("","a")
                    assert {case,met} <= flags
                    visit("a","b")
                    assert who+"c" not in options(group[who+"b"],flags)
                    visit("b","")
                    flags.add(proof)
                visit("","c")
                assert {proof,met,case} <= flags and solved not in flags
                visit("c","")
                assert solved not in flags
                visit("","b")
                visit("b","c")
                visit("c",branch)
                visit(branch,"")
                assert {solved,mark+str(i)} <= flags and other+str(i) not in flags
                assert set(options(group[who],flags)) == {who+"b",who+branch,""}
                assert set(options(group[who+"b"],flags)) == {""}
                visit("",branch)
                visit(branch,"")
    print("PASS all 19 discoveries, 6 resident cases, both outcomes before and after accepting each case, deferral and follow-up")


def check():
    upstairs = read("Story/upstairs.json")["nodes"]
    floors = survey(read("Models/Streets.json"),upstairs)
    story(floors,upstairs,read("Story/neighbors.json")["nodes"])


if __name__=="__main__":
    check()
