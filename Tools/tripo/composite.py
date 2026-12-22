"""Composite score for the Tripo bell trial.

python -I composite.py scores.jsonl visual.json
  geometry cleanliness 30%, texture/PBR completeness 25%, visual fidelity 35%, cost/time 10%.
visual.json maps candidate -> 0..100 rubric score judged from the renders
(prompt adherence: bronze bell, oak yoke, iron straps, rope pull, salt/wear; fidelity; artifacts).
"""
import json, sys

def geo(r):
    t = r["tris"]
    budget = 100 if t <= 50_000 else 80 if t <= 100_000 else 40 if t <= 500_000 else 10
    isl = r["mesh_islands"]
    islands = 100 if isl <= 50 else 80 if isl <= 120 else 60 if isl <= 200 else 40
    clean = 100 - min(100, r["non_manifold_edges"] * 0.5 + r["loose_verts"] * 0.5
                      + r.get("boundary_edges", 0) * 0.05)   # open edges = holes / unsealed cuts
    uv = max(0, 100 - r.get("uv_overlap_pct", 0) * 4)
    return 0.45 * budget + 0.2 * islands + 0.15 * clean + 0.2 * uv

def tex(r):
    maps = set(r["pbr_maps"])
    s = 15 * len(maps & {"base", "normal", "roughness", "metallic", "ao"})
    res = max((max(v) for v in r["textures"].values()), default=0)
    s += 25 if res >= 4096 else 15 if res >= 2048 else 5
    return min(100, s)

def cost(r):
    return max(0, 100 - (r.get("ref_credits", 45) - 35) * 1.0 - max(0, r.get("gen_s", 60) - 60) / 3)

scores = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
visual = json.load(open(sys.argv[2], encoding="utf-8"))
rows = []
for r in scores:
    c = r["candidate"]
    if c not in visual: continue
    g, t, v, k = geo(r), tex(r), visual[c], cost(r)
    rows.append((round(0.30 * g + 0.25 * t + 0.35 * v + 0.10 * k, 1), c, round(g), round(t), v, round(k), r["tris"]))
print(f"{'cand':6} {'total':>6} {'geo':>4} {'tex':>4} {'vis':>4} {'cost':>4} {'tris':>9}")
for tot, c, g, t, v, k, tris in sorted(rows, reverse=True):
    print(f"{c:6} {tot:6} {g:4} {t:4} {v:4} {k:4} {tris:9}")
