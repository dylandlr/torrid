# Hill-climb decisions (composite: geo 30 / tex 25 / visual 35 / cost 10)

| round | cand | total | decision | reason |
|---|---|---|---|---|
| 0 | r0 | 72.8 | baseline | 1.77M tris; no rope pull; 2 non-manifold edges |
| 1 | r1a | 73.9 | reject vs r1b | 1.97M tris; oak yoke reads as chrome (metallic map defect) |
| 1 | r1b | 86.5 | **accept** (best after r1) | face_limit 50k keeps detail; watertight single mesh |
| 1 | r1c | 69.8 | reject | 1.99M tris; lumpy wood; no pull rope |
| 2 | r2a | 92.1 | **accept** (best after r2) | detailed prompt on r1b: every brief element present at 49k tris |
| 2 | r2b | 88.7 | reject | 4K textures but darker bell, plain gantry; 4K export ships RM without AO |
| 2 | r2c | 81.6 | reject | v3.1 quads triangulated in GLB (91,872 tris); 9 pieces, 130 open edges, 1,242 UV islands |
