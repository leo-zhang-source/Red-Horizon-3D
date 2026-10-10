"""P22 one registered production numeric execution. No imports execute production geometry."""
from pathlib import Path
import json,time,sys,signal,traceback
from evidence import Evidence,Halt,sha
from qualify import load_inventory,qualify_part
from represent import Representation
from check_representation import Checker

R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
STAGES=['fixed_inventory_and_derived_references','B26.root.1.source_qualification','B26.inner.1.source_qualification','B26.inner.2.source_qualification','B26.inner.3.source_qualification','finite_storage','full_point_mappings_and_error','internal_attachment_mappings_and_error','bidirectional_partitions_and_attachment_domains','all_declared_and_bridge_reference_coverage','shared_and_protected_edge_correspondence','topology','all_3D_pair_checks','component_containment','complete_post_storage_source_and_whole_sole_bearing','whole_foot_minimum_3D_distance']

def main():
 params=json.loads((R/'data/parameters.json').read_text());E=Evidence(R,params['limits']);out=None
 def interrupted(sig,frame):raise Halt('RESOURCE_STOP','owned_worker_termination',{'signal':sig,'phase':E.phase})
 signal.signal(signal.SIGTERM,interrupted)
 try:
  E.check((R/'data/execution_started.json').exists(),'EXECUTION_ERROR','unregistered_direct_worker',{})
  refs=json.loads((R/'data/inputs.json').read_text())
  def read(suffix):
   found=[r for r in refs if r['path'].endswith(suffix)];E.check(len(found)==1,'EXECUTION_ERROR','ambiguous_input',{'suffix':suffix,'count':len(found)});r=found[0];E.check(sha(ROOT/r['path'])==r['sha256'],'EXECUTION_ERROR','input_hash_mismatch',r);return json.loads((ROOT/r['path']).read_text())
  E.progress('load_frozen_sources')
  source=read('2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json');proposal=read('2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json');bridge=read('2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json')
  expected_sha=sha(R/'reports/EXPECTED_M_DERIVATION.md');raw,parts,targets,feet,br=load_inventory(source,proposal,bridge,E)
  expected={'id':'expected_M','derivation_version':'P22-M-1','derivation_spec_sha256':expected_sha,'derived_from':params['topology_source_refs'],'parts':[{'id':p['id'],'outline':p['geometry'],'feet':[f['id'] for f in p['feet']],'components':1,'genus':0,'adjacency':'each foot sole→foot wall→whole top attachment→plate lower cutout; plate upper→outline wall→lower exterior'} for p in parts],'bridge':{'part_id':'B26.inner.1','surfaces':[s['id'] for s in bridge['surfaces']],'side_segments':{k:len(v['segments']) for k,v in bridge['boundary_curves'].items()},'relation':'same physical component, fixed field priority'},'derived_before_K':True};E.emit('expected_M',expected)
  cells={}
  for p in parts:cells[p['id']]=qualify_part(p,raw,targets,feet,br,bridge,E)
  representation=Representation(E,targets,feet,expected_sha);regions=[]
  for p in parts:regions.extend(representation.add_part(p,cells[p['id']],bridge))
  representation.finalize_vertices();representation.mapping(regions);representation.internal_mapping()
  C=Checker(representation,raw,parts,bridge,E);C.partitions();C.reference_completeness();C.edge_correspondence();C.topology();C.intersections();C.containment();C.physical();C.minimum_distances()
  E.check(set(STAGES)<=set(E.completed),'PROOF_INCOMPLETE','missing_required_stage',{'unperformed':sorted(set(STAGES)-set(E.completed))})
  out={'status':'numeric_certificates_complete_pending_C','first_failure':None}
 except Halt as ex:
  out={'status':'first_failure_stopped','first_failure':{'category':ex.category,'code':ex.code,'phase':E.phase,'witness':ex.witness}}
 except BaseException as ex:
  out={'status':'execution_error_stopped','first_failure':{'category':'EXECUTION_ERROR','code':type(ex).__name__,'phase':E.phase,'exception':repr(ex),'traceback':traceback.format_exc()}}
 finally:
  E.close()
  if out is None:out={'status':'execution_error_stopped','first_failure':{'category':'EXECUTION_ERROR','code':'no_outcome'}}
  out.update(task=params['task'],numeric_executions=1,model_executions=0,completed=E.completed,unperformed=[s for s in STAGES if s not in E.completed],elapsed_seconds=time.monotonic()-E.started,counters=E.counts,blocks=E.blocks,inputs_manifest_sha256=sha(R/'data/inputs.json'),expected_M_spec_sha256=sha(R/'reports/EXPECTED_M_DERIVATION.md'),schema_sha256=sha(R/'data/schema.json'),Eeval=None,actual_total='unverified',actual_evaluated='unverified',reopened='unverified',visual='unverified',C_review='pending',automatic_retry=False)
  E.save('numeric_result.json',out)
  if out['first_failure']:E.save('first_failure.json',out['first_failure'])
  print(json.dumps({'status':out['status'],'first_failure_code':out['first_failure']['code'] if out['first_failure'] else None,'completed':E.completed,'elapsed_seconds':out['elapsed_seconds'],'counters':dict(E.counts)}))
 return 0 if out['first_failure'] is None else 1

if __name__=='__main__':sys.exit(main())
