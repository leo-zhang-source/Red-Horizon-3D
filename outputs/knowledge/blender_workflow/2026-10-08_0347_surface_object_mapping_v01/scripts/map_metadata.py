from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());load=lambda p:json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
B20=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20';B27=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27';r=load(B20/'data/r3_snapshot_a4.json');s=load(B20/'data/source_snapshot_a4.json');m=load(B20/'data/restore_manifest_a4.json');p=load(B27/'data/updated_proposal_final_v3.json');ownership=load(ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/data/module_ownership.json');prot=ownership.get('protected_ids',ownership.get('protected',[]));prot=[x['name'] if isinstance(x,dict) else x for x in prot];targets=['B14.shield.root.1','B14.shield.inner.1'];restore=m['ids'];non=sorted(set(r['objects'])-set(targets));assert len(r['objects'])==1937 and len(non)==1935 and len(prot)==1672 and len(restore)==22;assert not set(restore)&set(r['objects']);assert set(prot)<=set(r['objects'])|set(restore);assert set(prot).isdisjoint(targets)
# Verify frozen metadata through B20 manifest, and entire B27 immutable handoff.
f=load(B20/'data/fixed_handoff_r2.json')
for rel in ['data/r3_snapshot_a4.json','data/source_snapshot_a4.json','data/restore_manifest_a4.json']:
 rec=next(x for x in f['files'] if x['path']==rel);assert sha(B20/rel)==rec['sha256']
f27=load(B27/'data/fixed_handoff.json')
for q in f27['files']+f27['inputs']:assert sha(ROOT/q['path'])==q['sha256']
rows=[]
for t in targets:
 for i,part in enumerate(p['plates'][t]['parts'],1):
  rows.append({'physical_object_name':t,'object_asset_id':t,'logical_part_id':part['id'],'part_code':i,'feet':[{'logical_id':x['id'],'foot_code':j} for j,x in enumerate(part['feet'],1)],'bridge_domain':{'id':'B27.inner1.bridge','attribute_value':1} if part['id']=='B26.inner.1' else None})
refs=[B20/'data/fixed_handoff_r2.json',B20/'data/r3_snapshot_a4.json',B20/'data/source_snapshot_a4.json',B20/'data/restore_manifest_a4.json',B27/'data/fixed_handoff.json',B27/'data/updated_proposal_final_v3.json',ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/data/module_ownership.json']
out={'status':'proposed implementation metadata only; no model operation authorized or performed','mapping':rows,'object_policy':{'retain_target_names_and_asset_ids':targets,'target_parent':None,'target_matrix_basis':'retain R3 identity','target_material_slots':['B14.ceramic_violet'],'target_module_property':'armor','new_model_objects':[],'restore_only_new_objects':restore,'expected_object_count':1959,'count_formula':'1935 unchanged R3 + 2 retained edited targets + 22 restored source = 1959','physical_components':'root object: one connected plate with four integrated feet. inner object: three intentional disconnected plate solids separated by the two approved seams; each plate connected to its own feet. Main bridge belongs to the continuous main solid, never a separate object or overlapping cover.'},'mesh_face_attributes':{'rh_part_id':'INT/FACE; per-object part_code in mapping','rh_foot_id':'INT/FACE; 0 for body, per-part foot_code for each foot surface','rh_surface_role':{'0':'body_top','1':'body_nonbearing_bottom','2':'body_external_rim','3':'foot_bearing_bottom','4':'foot_wall'},'rh_bridge_domain':'INT/FACE; 1 on local main-body top/bottom bridge domain, 0 elsewhere; no seam sidewall'},'protection':{'R3_unchanged_object_ids':non,'v06_unchanged_source_ids':prot,'restored_source_records':m['source_records'],'all_materials_world_camera_light_records':'retain R3; restored22 use original v06 records and existing matching material datablocks. No material/world edits or duplicate materials allowed.','not_disjoint_counts':'1672 source IDs overlap the unchanged R3 set and restored22; do not add 1672 again.'},'input_refs':[{'path':str(q.relative_to(ROOT)),'sha256':sha(q)} for q in refs],'attempts':{'new_model_attempts':0,'remaining_last_correction':1}}
assert len({x['logical_id'] for row in rows for x in row['feet']})==12
(R/'data/mapping.json').write_text(json.dumps(out,indent=2));print(json.dumps({'r3_count':len(r['objects']),'nontarget_count':len(non),'source_protected_count':len(prot),'restore_count':len(restore),'new_model_objects':[],'expected_total':1959,'mapping':rows,'B27_frozen_refs_verified':112,'mapping_sha256':sha(R/'data/mapping.json')},indent=2))
