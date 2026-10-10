"""Sole P29 production worker. Loading real input happens only in main after P gate."""
from pathlib import Path
import json,time,sys,signal,traceback
from evidence import Evidence,Halt,sha
from qualify import load_inventory,qualify_part
from represent import Representation
from check_representation import Checker
from coherent_bridge import CoherentBridge
import check_fields
from check_coherent import BridgeChecker

R=Path(__file__).resolve().parents[1]
ROOT=next(p for p in R.parents if (p/'AGENTS.md').is_file())
STAGES=['original_plate_field_support_edges','fixed_inventory_and_derived_references','original_protected_edge_derivation','full_R_P_h_W_Q_construction','independent_R_P_h_W_partition','B26.root.1.source_qualification','B26.inner.1.source_qualification','B26.inner.2.source_qualification','B26.inner.3.source_qualification','finite_storage','full_point_mappings_and_error','internal_attachment_mappings_and_error','bidirectional_partitions_and_attachment_domains','all_declared_and_bridge_reference_coverage','shared_and_protected_edge_correspondence','all_actual_protected_and_new_edge_classification','all_G_auxiliary_curves_no_new_ridge','full_original_bridge_XYZ_mapping','all_Q_lower_upper_mapping','full_18_side_and_bridge_plate_roles','all_plate_and_foot_role_ledger','full_3m_and_foot_thickness_pairs','topology','all_3D_pair_checks','component_containment','all_internal_full_domain_volume_occupancy','complete_post_storage_source_and_whole_sole_bearing','whole_foot_minimum_3D_distance','complete_15_role_inventory']

def runtime_audit(reg,E):
 allowed={str(Path(r['path']).resolve()):r['sha256'] for r in reg['runtime_dependencies']}
 allowed.update({str((ROOT/r['path']).resolve()):r['sha256'] for r in reg['scripts']})
 for name,module in sorted(sys.modules.items()):
  path=getattr(module,'__file__',None)
  if path and Path(path).is_file():
   pp=str(Path(path).resolve());E.check(pp in allowed and sha(Path(pp))==allowed.get(pp),'EXECUTION_ERROR','UNREGISTERED_RUNTIME_MODULE',{'module':name,'path':pp})

def main():
 params=json.loads((R/'data/parameters.json').read_text());E=Evidence(R,params['limits']);out=None
 def interrupted(sig,frame):raise Halt('RESOURCE_STOP','owned_worker_termination',{'signal':sig,'phase':E.phase})
 signal.signal(signal.SIGTERM,interrupted)
 try:
  reg=json.loads((R/'data/registration_request.json').read_text());auth=json.loads((R/'data/p_execution_authorization.json').read_text());marker=json.loads((R/'data/execution_started.json').read_text())
  E.check(auth['authorized'] is True and auth['task']==params['task']==reg['task']==marker['task'] and auth['registration_sha256']==sha(R/'data/registration_request.json')==marker['registration_sha256'],'EXECUTION_ERROR','P_REGISTRATION_REQUIRED',{})
  runtime_audit(reg,E)
  refs=json.loads((R/'data/inputs.json').read_text())
  def read(suffix):
   found=[r for r in refs if r['path'].endswith(suffix)];E.check(len(found)==1,'EXECUTION_ERROR','ambiguous_input',{'suffix':suffix,'count':len(found)});r=found[0];E.check(sha(ROOT/r['path'])==r['sha256'],'EXECUTION_ERROR','input_hash_mismatch',r);return json.loads((ROOT/r['path']).read_text())
  E.input_bindings=sorted([dict(r,json_pointer='') for r in refs if r['path'].endswith(('2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json','2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json','2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json'))],key=lambda r:(not r['path'].endswith('bridge_proposal_v3.json'),r['path']))
  E.progress('load_frozen_sources')
  source=read('2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json');proposal=read('2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json');bridge=read('2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json')
  expected_sha=sha(R/'reports/EXPECTED_M_DERIVATION.md');raw,parts,targets,feet,old_br=load_inventory(source,proposal,bridge,E)
  expected={'id':'expected_M','derivation_version':'P29-M-1','derivation_spec_sha256':expected_sha,'derived_from':params['topology_source_refs'],'parts':[{'id':p['id'],'outline':p['geometry'],'feet':[f['id'] for f in p['feet']],'components':1,'genus':0,'adjacency':'foot sole→wall→whole upper internal attachment→plate lower cutout; bridge inside same inner1 plate'} for p in parts],'bridge':{'part_id':'B26.inner.1','original_surfaces':[s['id'] for s in bridge['surfaces']],'side_segments':{k:len(v['segments']) for k,v in bridge['boundary_curves'].items()},'reference_policy':'original S unchanged; whole L candidate G/W per A2048/B46'},'derived_before_K':True};E.emit('expected_M',expected)
  B=CoherentBridge(bridge,E);B.construct();BC=BridgeChecker(B,E);BC.preflight();common=B.install_references(targets)
  cells={}
  for part in parts:cells[part['id']]=qualify_part(part,raw,targets,feet,common,bridge,E)
  expected_fields=check_fields.derive(cells,E)
  rep=Representation(E,targets,feet,expected_sha,B);regions=[]
  for part in parts:regions.extend(rep.add_part(part,cells[part['id']],bridge))
  rep.finalize_vertices();rep.mapping(regions);rep.internal_mapping();BC.bind(rep,parts)
  C=Checker(rep,raw,parts,bridge,E);C.partitions();C.reference_completeness();C.edge_correspondence()
  check_fields.check(rep,expected_fields,E);BC.edge_classification();BC.auxiliary_curves();BC.original_references();BC.completions();BC.side_roles();BC.nonbridge_roles();BC.thickness()
  C.topology();C.intersections();C.containment();BC.internal_volume();C.physical();C.minimum_distances();BC.finish();runtime_audit(reg,E)
  E.check(set(STAGES)<=set(E.completed),'PROOF_INCOMPLETE','missing_required_stage',{'unperformed':sorted(set(STAGES)-set(E.completed))});out={'status':'numeric_certificates_complete_pending_C','first_failure':None}
 except Halt as ex:out={'status':'first_failure_stopped','first_failure':{'category':ex.category,'code':ex.code,'phase':E.phase,'witness':ex.witness}}
 except BaseException as ex:out={'status':'execution_error_stopped','first_failure':{'category':'EXECUTION_ERROR','code':type(ex).__name__,'phase':E.phase,'exception':repr(ex),'traceback':traceback.format_exc()}}
 finally:
  E.close()
  if out is None:out={'status':'execution_error_stopped','first_failure':{'category':'EXECUTION_ERROR','code':'no_outcome'}}
  out.update(task=params['task'],numeric_executions=1,model_executions=0,completed=E.completed,unperformed=[s for s in STAGES if s not in E.completed],elapsed_seconds=time.monotonic()-E.started,counters=E.counts,blocks=E.blocks,inputs_manifest_sha256=sha(R/'data/inputs.json'),Eeval=None,actual_total='unverified',actual_evaluated='unverified',reopened='unverified',visual='unverified',C_review='pending',automatic_retry=False)
  E.save('numeric_result.json',out)
  if out['first_failure']:E.save('first_failure.json',out['first_failure'])
  print(json.dumps({'status':out['status'],'first_failure_code':out['first_failure']['code'] if out['first_failure'] else None,'completed':E.completed,'elapsed_seconds':out['elapsed_seconds'],'counters':dict(E.counts)}))
 return 0 if out['first_failure'] is None else 1
if __name__=='__main__':sys.exit(main())
