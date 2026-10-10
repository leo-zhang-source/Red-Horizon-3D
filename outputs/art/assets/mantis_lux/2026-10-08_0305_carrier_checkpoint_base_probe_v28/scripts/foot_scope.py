import json,hashlib,collections,math
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
p=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_core_contact_sample_v18/data/check_a4.json';d=json.loads(p.read_text());g=collections.defaultdict(list)
for x in d['bottom_contact_samples']:
 if x['object']=='B16.core.contact.outer.1':g[x['triangle']].append(x['point'])
assert all(len(x)==7 for x in g.values())
tri=[{'id':k,'xyz':v[:3]} for k,v in sorted(g.items())];edge=collections.Counter()
for t in tri:
 for a,b in zip(t['xyz'],t['xyz'][1:]+t['xyz'][:1]):edge[tuple(sorted((tuple(a),tuple(b))))]+=1
patch=[x for x in d['brace_patch_samples'] if x['patch']=='outer' and x['xy'][0]>0]
v=[p for t in tri for p in t['xyz']]
out={'object':'B16.core.contact.outer.1','source_path':str(p.relative_to(ROOT)),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actual_a4_downward_triangles':tri,'extraction':'first three of each seven samples are actual evaluated triangle vertices, per frozen check_sample_a4.py','bottom_bounds':[[min(p[i] for p in v),max(p[i] for p in v)] for i in range(3)],'bottom_perimeter_edges':[e for e,n in edge.items() if n==1],'existing_brace_contact_samples':patch,'existing_brace_gap_range':[min(x['gap'] for x in patch),max(x['gap'] for x in patch)],'proposed_allowed':'lower-contact faces0..163 and adjacent wall lower vertices required for closed attachment; preserve XY perimeter exactly; no top or upper wall vertex edits','must_protect':'all top-face geometry, brace-facing contact and upper wall boundary, object transforms/materials/parent; base inner97 including carrier61, base underside and cap outer contour','missing_before_model_contract':'full shoe raw/evaluated topology/top-face IDs/sidewall mapping not extracted by this P09 command; obtain registered read-only extraction and bind exact complete face/vertex IDs before any construction. Historical20 brace samples are evidence, not complete top-face geometry.'}
(R/'data/outer_shoe_scope.json').write_text(json.dumps(out,indent=2));print(json.dumps({'bottom_triangles':len(tri),'perimeter_edges':len(out['bottom_perimeter_edges']),'bottom_bounds':out['bottom_bounds'],'brace_samples':len(patch),'brace_gap_range':out['existing_brace_gap_range'],'not_complete_topology_contract':True}))
