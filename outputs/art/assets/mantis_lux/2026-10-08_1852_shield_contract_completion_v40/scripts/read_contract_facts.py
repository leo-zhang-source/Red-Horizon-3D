"""Static saved-structure extraction and hash binding, no geometry or Blender calls."""
from pathlib import Path
import json,hashlib,collections
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());refs=json.loads((R/'data/inputs.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(path,expected=None):
 p=ROOT/path;actual=sha(p)
 if expected:assert actual==expected,path
 if not any(q['path']==path for q in refs):refs.append({'path':path,'sha256':actual})
 return json.loads(p.read_text())
m=read('outputs/knowledge/blender_workflow/2026-10-08_0347_surface_object_mapping_v01/data/mapping.json');s=read('outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20/data/r3_snapshot_a4.json','13e82b1013062f3191f4492354369381a1d68d136091b475f0ae7da789c67dbf')
p=read('outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json');b=read('outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json')
parts=[q for x in p['plates'].values() for q in x['parts']]
for name in ['scripts/build_final.py','scripts/scene_records.py','scripts/extract_candidate_check.py','logs/05_build_final.log']:
 path='outputs/art/assets/mantis_lux/2026-10-08_0354_shield_final_correction_v30/'+name;f=ROOT/path;refs.append({'path':path,'sha256':sha(f)})
facts={'kind':'saved metadata only; no new measurements','target_records':{n:s['objects'][n] for n in m['object_policy']['retain_target_names_and_asset_ids']},'modifier_pipeline_source':'B30 build_final.py planned replacement; B30 stopped before this code, not an executed shield pipeline success','object_policy':m['object_policy'],'parts':[{'id':q['id'],'holes_count':len(q['geometry']['holes']),'source_piece_count':len(q['source_pieces']),'foot_ids':[f['id'] for f in q['feet']],'outline_coordinate_count':len(q['geometry']['boundary'])} for q in parts],'bridge_surface_count':len(b['surfaces']),'bridge_boundary_segments':{k:len(v['segments']) for k,v in b['boundary_curves'].items()},'restoration_records_include_mesh_and_empty':'preserve typed identities; do not assume every restored ID has mesh materials/vertices','current_numeric_budget':0,'current_model_budget':0}
refs=list({q['path']:q for q in refs}.values())
for q in refs:assert sha(ROOT/q['path'])==q['sha256'],q['path']
(R/'data/inputs.json').write_text(json.dumps(refs,indent=2)+'\n');(R/'data/saved_contract_facts.json').write_text(json.dumps(facts,indent=2)+'\n');print(json.dumps({'fixed_refs':len(refs),'parts':facts['parts'],'bridge_surfaces':facts['bridge_surface_count'],'side_segments':facts['bridge_boundary_segments'],'targets_parent_and_matrix':{n:{'parent':v['parent'],'matrix':v['matrix']} for n,v in facts['target_records'].items()}},indent=2))
