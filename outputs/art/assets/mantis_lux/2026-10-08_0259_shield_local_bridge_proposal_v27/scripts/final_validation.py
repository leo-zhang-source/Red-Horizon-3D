from pathlib import Path
import json,hashlib
from shapely.geometry import Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
load=lambda p:json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
refs=load(R/'data/inputs.json');bad=[q['path'] for q in refs if sha(ROOT/q['path'])!=q['sha256']];assert not bad,bad
old=load(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26/data/candidate_proposal_v2.json')
new=load(R/'data/updated_proposal_final_v3.json');D=load(R/'data/bridge_proposal_v3.json');F=load(R/'data/float32_audit.json');C=load(R/'data/bridge_check_v3.json')
comparisons=[];parts=[];feet=[]
for key,p in old['plates'].items():
 for a,b in zip(p['parts'],new['plates'][key]['parts']):
  assert a['id']==b['id'];assert a['geometry']['boundary']==b['geometry']['boundary'];assert a['feet']==b['feet']
  ismain=a['id']=='B26.inner.1'
  if not ismain:assert a==b
  comparisons.append({'id':a['id'],'outer_boundary_equal':True,'all_feet_equal':True,'entire_record_equal':a==b})
  feet.extend(a['feet']);parts.append({'id':a['id'],'status':'local_profile_override_and_hole_removal' if ismain else 'unchanged_proposed_part','external_boundary':b['geometry']['boundary'],'foot_ids':[x['id'] for x in b['feet']]})
assert len(parts)==4 and len(feet)==12
main=new['plates']['B14.shield.inner.1']['parts'][0];assert main['id']=='B26.inner.1' and not main['geometry']['holes']
assert 'bridge_proposal_v3.surfaces' in main['base_surface_domain_rule'];assert main['local_profile_override']['data']=='bridge_proposal_v3.json'
local=Polygon(D['local_boundary']);assert local.difference(Polygon(main['geometry']['boundary'])).area<1e-8
assert len(D['surfaces'])==F['triangle_count']==1840
assert not F['native_float32_degenerate_faces'] and not F['source_penetrations'] and not C['violations']
assert F['minimum_source_clearance']>0
assert all(q['full_interval_checks']>0 and q['uncovered_parameter_length']<1e-8 for q in F['four_boundary_interval_checks'])
gap=load(R/'data/gap_inventory_check_v3.json');assert gap['new_main_holes']==0 and gap['gap_overlap_with_filled_slot']<1e-8
# The two accepted seams are the old removed domain minus only the rejected internal slot.
op=old['plates']['B14.shield.inner.1'];np=new['plates']['B14.shield.inner.1'];orig=Polygon(op['original_polygon'])
oldunion=unary_union([Polygon(p['geometry']['boundary'],p['geometry']['holes']) for p in op['parts']]);newunion=unary_union([Polygon(p['geometry']['boundary'],p['geometry']['holes']) for p in np['parts']]);slot=Polygon(op['parts'][0]['geometry']['holes'][0]);seamdiff=orig.difference(oldunion).difference(slot).symmetric_difference(orig.difference(newunion)).area;assert seamdiff<1e-8
manifest={'status':'proposed numeric inventory only; no Blender objects created or changed','parts':parts,'local_face_group':'B27.inner1.bridge','owner':'B26.inner.1','separate_object':False,'local_region':D['local_boundary'],'foot_count':len(feet),'source_geometry':'B23 frozen full source_geometry.json, bound in inputs.json','authority':'bridge_proposal_v3.json and updated_proposal_final_v3.json','protected':'All four exterior boundaries, other three entire parts, two approved seams, twelve feet, source geometry and non-target scene. Actual Blender protection remains for a separately authorized model task.'}
(R/'data/scene_manifest.json').write_text(json.dumps(manifest,indent=2))
out={'bound_input_references_verified':len(refs),'input_mismatches':bad,'comparisons':comparisons,'approved_seam_symmetric_difference_m2':seamdiff,'feet_unchanged':len(feet),'new_main_holes':0,'float32_triangles':1840,'float32_source_tests':F['raw_source_tests'],'float32_minimum_clearance_m':F['minimum_source_clearance'],'float32_coordinate_caveat_retained':F['float32_vs_declared_double_boundary'],'status':'final numeric package verified; C pending, no actual model validation'}
(R/'data/final_validation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
