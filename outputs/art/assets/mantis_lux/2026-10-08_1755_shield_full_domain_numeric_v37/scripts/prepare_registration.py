"""Metadata and static syntax only. Does not import/execute numeric implementation."""
from pathlib import Path
import ast,json,hashlib,sys
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
assert not (R/'data/execution_started.json').exists(),'Static preparation cannot overwrite records after execution begins'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def write(n,d):(R/'data'/n).write_text(json.dumps(d,indent=2)+'\n')
d=json.loads((R/'data/dispatch.json').read_text());refs=d['inputs']+[d['contract']]
for q in refs:assert sha(ROOT/q['path'])==q['sha256'],q['path']
write('inputs.json',refs)
def load_suffix(s):return json.loads((ROOT/next(q['path'] for q in refs if q['path'].endswith(s))).read_text())
proposal=load_suffix('2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json');bridge=load_suffix('2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json');source=load_suffix('2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json')
parts=[p for x in proposal['plates'].values() for p in x['parts']]
inventory={'kind':'static array lengths and file sizes only, no geometry evaluation','parts':[{'id':p['id'],'outline_ring_lengths':[len(p['geometry']['boundary'])]+[len(h) for h in p['geometry'].get('holes',[])],'source_pieces':len(p['source_pieces']),'source_polygon_coordinate_count':sum(len(s['polygon']['boundary'])+sum(len(h) for h in s['polygon'].get('holes',[])) for s in p['source_pieces']),'feet':len(p['feet'])} for p in parts],'raw_triangle_count':sum(len(s['triangles']) for s in source.values()),'raw_coordinate_count':sum(len(s['vertices']) for s in source.values()),'bridge_faces':len(bridge['surfaces']),'bridge_boundary_segments':{k:len(v['segments']) for k,v in bridge['boundary_curves'].items()},'all_input_file_bytes':sum((ROOT/q['path']).stat().st_size for q in refs)}
write('static_inventory.json',inventory)
write('state.json',{'task':d['assignment'],'status':'awaiting_P_registration','numeric_executions':0,'numeric_execution_budget_remaining':1,'model_budget':0,'candidate_path':None,'last_accepted_model':'unchanged; contextual v06 only, no new model acceptance','spec':'reports/SPEC.md','plan':'reports/PLAN.md','manifest':'data/scene_manifest.json','program_validation':'static syntax and fixed-input hashes only; geometry not executed','visual_review':'not performed; no new figures','independent_C':'not started','user_acceptance':'not requested by numeric task','next':'P static review and exact command registration before the single execution'})
write('scene_manifest.json',{'type':'numeric-only domain manifest, no scene produced','parts':[{'id':p['id'],'source_domains':[{'index':s['domain_index'],'source':s['source']} for s in p['source_pieces']],'feet':[f['id'] for f in p['feet']]} for p in parts],'bridge_face_ids':[s['id'] for s in bridge['surfaces']],'physical_mapping_context_only':{'B14.shield.root.1':['B26.root.1'],'B14.shield.inner.1':['B26.inner.1','B26.inner.2','B26.inner.3']},'protected':'all model objects/materials/transforms/parents/cameras/lights/environment, all historical inputs, current, Godot, old2D; no model write authorized'})
P={'assignment':d['assignment'],'representation':'exact rational coordinates of immutable binary64 inputs, then a single direct IEEE754 binary32 mapping; no grid search','position_tolerance_m':.0001,'bearing_gap_max_m':.02,'watchdog_stop_seconds':1740,'worker_stop_seconds':1680,'watchdog_stop_rss_bytes':6*1024**3,'rss_poll_seconds':.1,'graph_limits':{'max_segments':12000,'max_intersection_pairs':1000000,'max_intersection_events':60000,'max_edges':60000,'max_nodes':50000,'max_cycles':30000,'max_rational_bits':1024},'max_raw_source_count':3863,'max_source_records_in_memory':20000,'max_graph_file_bytes':536870912,'one_execution':True,'model_budget':0}
write('parameters.json',P)
P['max_source_points_per_call']=100000
write('parameters.json',P)
files=[]
for f in sorted((R/'scripts').glob('*.py')):
 ast.parse(f.read_text(),filename=str(f));files.append({'path':str(f.relative_to(ROOT)),'sha256':sha(f),'bytes':f.stat().st_size})
reg={'task':d['assignment'],'status':'awaiting_P_static_review_not_executable','scripts':files,'parameters':{'path':str((R/'data/parameters.json').relative_to(ROOT)),'sha256':sha(R/'data/parameters.json')},'inputs_manifest':{'path':str((R/'data/inputs.json').relative_to(ROOT)),'sha256':sha(R/'data/inputs.json')},'input_count':len(refs),'argv':[sys.executable,str(R/'scripts/run_bounded.py')],'exclusive_start_marker':str((R/'data/execution_started.json').relative_to(ROOT)),'requested_log':str((R/'logs/10_single_numeric_execution.log').relative_to(ROOT)),'journal_timeout_seconds':1775,'numerical_execution_started':(R/'data/execution_started.json').exists()}
reg['scope_records']=[{'path':str(f.relative_to(ROOT)),'sha256':sha(f)} for f in list(sorted((R/'reports').glob('*.md')))+[R/'data/scene_manifest.json',R/'data/static_inventory.json']]
write('registration_request.json',reg);print(json.dumps(reg,indent=2))
