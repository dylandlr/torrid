# Ear pipeline

`Tools/pipeline/ears.py` is the one cartilage model for every Vey head. A character is a JSON file under
`Art/Pipeline/Ears/<Name>.json` layered over the module defaults: the auricular root (`centre`), the lean of the
pinna (`incline`), the ridge polylines of the helix, antihelix, superior crus and scapha, the bell regions of the
tragus, antitragus, lobule, concha (`hollow`) and triangular fossa, their signed `weights`, the gates that bound
the ear on the skull, the tilt terms that turn the top forward, and the jewellery `sockets`.

## Entry points

| Call | Use |
| --- | --- |
| `relief(points, cfg, side)` | Displacement for an existing head mesh. Returns `(delta, face)`: per-point offsets in cm and the smooth mask of the pinna face. Mirrors by the sign of x; pass `side` to work one ear. |
| `build(form, cfg, side, weight, colour, base)` | A fused pinna for the mannequin head (`player_anatomy.Form`). One grid; its root row sits on the head surface returned by `base(x, z)`, so the topology is continuous with the skull. The same field raises the cartilage. |
| `sockets(cfg, side)` | World anchors (position, outward normal, radius) for hoops, sleeves and pendants. |
| `audit(points, cfg, side)` | Height, depth, protrusion and the largest shift of the ear region for reports. |

## Parity

`Brine.json` and `Marl.json` carry the numbers of the shipped Sienna/Ochre auricle. `python -B Tools/test_pipelines.py`
evaluates both against `sienna_form.auricle` on 60,000 head points; the largest difference is 0.0 cm, so running the
pipeline on those heads changes nothing, and any later edit is a visible decision in a config. `Rigger.json` drives the
mannequin ear of the player base (opt-in from a cut's `ears` key, so earlier editions keep their recorded geometry).

## Rules kept from the sculpt stages

- No displacement outside the gated region; orbital rim, lids, lashes, enamel and jewellery slots are untouched by the field.
- Largest shift under 0.79 cm (the sculpt scripts assert the same bound).
- Jewellery moves with its socket (one rigid transform per fitting, as in `patina_form` and `sienna_form`).

## Still short

- The mannequin pinna is a single raised sheet; it has no back wall or lobule undercut yet.
- Sockets are anchors only; placing the hoops and chain is still the character's own stage.
