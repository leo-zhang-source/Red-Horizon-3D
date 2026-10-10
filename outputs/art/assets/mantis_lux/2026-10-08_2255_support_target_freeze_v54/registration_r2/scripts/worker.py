"""Registered production entry. Never import or execute in synthetic preparation."""
import time
START=time.monotonic()
import os,sys,json,hashlib,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
sys.dont_write_bytecode=True
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(20000)
from fractions import Fraction as Q
import math_core as M
import source_proof as S
import area_freeze as A
import runtime_support as U
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());VERSION=Path(__file__).resolve().parents[1];RUN=VERSION.parent

def main():
 request_path=VERSION/'data/registration_request.json';raw=request_path.read_bytes();req=json.loads(raw)
 marker=json.loads((RUN/'data/production_attempt_started.json').read_text())
 if marker.get('registration_sha256')!=hashlib.sha256(raw).hexdigest() or marker.get('supervisor_pid')!=os.getppid() or marker.get('launch_nonce')!=os.environ.get('B54_LAUNCH_NONCE'):raise RuntimeError('Worker has no matching exclusive supervisor launch')
 param_entry=req['parameters'];config=U.load_bound_json(ROOT,param_entry,1048576);limits=config['limits'];budget=M.Budget(config['math_limits'],time.monotonic,START+limits['worker_seconds']);M.set_budget(budget)
 out=RUN/'data/production';out.mkdir(exist_ok=True);journal=U.Journal(RUN,out,limits);completed=[];stage='input_consumption';failure=None;result=None
 def check():budget.tick('worker_checks')
 def emit(v):check();journal.emit(v)
 refs={x['path']:x for x in req['project_inputs']}
 try:
  d31=U.load_bound_json(ROOT,refs[config['source_json']],limits['input_json_bytes'],check)
  d38=U.load_bound_json(ROOT,refs[config['actual_json']],limits['input_json_bytes'],check)
  p52=U.load_bound_json(ROOT,refs[config['parameter_source']],1048576,check)
  if p52['definitions']['b']!='76.5+4*h((y+781)/8)' or p52['definitions']['yc']!='(80.5 - 881.2836908722468)/1.005502953211931':raise M.Stop('INPUT_CHANGED',{'kind':'bound B52 formula differs'})
  source_objects=d31['source_deck']
  if sorted(source_objects)!=config['source_ids']:raise M.Stop('UNPROVED',{'source_ids':sorted(source_objects)})
  for n in config['source_ids']:
   for key in ['vertices','triangles']:
    if source_objects[n][key]!=d38['source_deck'][n][key]:raise M.Stop('UNPROVED',{'source':n,'field':key,'B31_B38_disagree':True})
  shell_objects={n:source_objects[n] for n in config['source_ids']}
  for n,location in config['additional_shell_sources'].items():shell_objects[n]=d31[location][n]
  foundation=d38['candidate'][config['foundation_id']]
  roots={n:d38['candidate'][n]['matrix'] for n in config['root_ids']}
  emit({'type':'input_manifest','source_JSON':refs[config['source_json']],'actual_JSON':refs[config['actual_json']],'source_objects':[{ 'id':n,'vertices':len(v['vertices']),'triangles':len(v['triangles']),'triangle_identity':'stored zero-based original indices','matrix':v['matrix'],'coordinates':'stored evaluated WORLD; no matrix reapplied'} for n,v in source_objects.items()],'shell_sources':list(shell_objects),'roots':roots,'foundation_matrix':foundation['matrix'],'S_definition':'highest valid complete source triangle fibre; positive-area envelope plus explicit maximum closed strata','shell_policy':config['shell_policy'],'decimal_definition_policy':config['definition_number_policy']})
  source_records=S.records(source_objects);shell_records=S.records(shell_objects);del d31,d38,source_objects,shell_objects
  completed.append(stage);stage='annulus_and_declared_domains'
  triangles,outer,inner,denominator=S.annulus(foundation,emit);del foundation
  footprint=M.ccw([tuple(Q(str(v)) for v in xy) for xy in p52['unchanged']['fixed_seat_footprint']]);del p52
  if footprint!=[tuple(Q(str(v)) for v in xy) for xy in config['F']]:raise M.Stop('INPUT_CHANGED',{'footprint':'not exact registered F'})
  yc=(Q('80.5')-Q('881.2836908722468'))/Q('1.005502953211931');ann=[r['poly'] for r in triangles]
  D=[]
  for i,p in enumerate(ann):
   part=M.clip_line(p,(0,1,-yc))
   if part and M.area(part)>0:
    if any(not S.inside(v,footprint) for v in part):raise M.Stop('COUNTEREXAMPLE',{'condition':'D full closed F coverage','A_triangle':triangles[i]['source_triangle'],'D_piece':part})
    D.append(part)
  pts=footprint+outer;box=M.box(pts);rectangle=[(box[0],box[1]),(box[2],box[1]),(box[2],box[3]),(box[0],box[3])]
  emit({'type':'declared_domains','F':footprint,'A38_bottom_triangle_IDs':[r['source_triangle'] for r in triangles],'D_convex_pieces':D,'yc_exact':yc,'rectangle':rectangle,'XY_denominator_exact':denominator,'D_source':'predeclared A38 intersect y>=yc; not candidate-derived'})
  completed.append(stage);stage='full_source_upper_envelope'
  for role,rows in [('S',source_records),('shell',shell_records)]:
   for r in rows:emit({'type':'source_triangle_inventory','role':role,'id':r['id'],'XY_bounds':r['box'],'zero_XY_projection':r['plane'] is None,'overlaps_enclosing_rectangle':M.overlap(r['box'],box)})
  cells,relevant=S.build_envelope(source_records,rectangle,emit)
  completed.append(stage);stage='positive_area_qualifications'
  S.qualify_cells(cells,footprint,ann,D,emit)
  completed.append(stage);stage='closed_edges_vertices_vertical_fibres'
  S.all_closed(cells,relevant,rectangle,footprint,ann,D,emit)
  completed.append(stage);stage='complete_original_shell_exclusion'
  S.shell_check(shell_records,ann,emit)
  completed.append(stage);stage='independent_area_targets'
  budget.limits=dict(budget.limits,fraction_bits=config['math_limits']['area_fraction_bits'])
  result=A.freeze(D,denominator,emit,Q(config['area_abs_width']),Q(config['area_relative_width']))
  completed.append(stage);stage='worker_finalization';check()
 except M.Stop as e:
  try:e=S.qualify_negative_witness(e,source_records) if 'source_records' in locals() else e
  except M.Stop as witness_error:e=witness_error
  failure={'kind':e.kind,'detail':e.detail,'stage':stage}
 except BaseException as e:failure={'kind':'EXECUTION_FAULT','detail':{'exception':repr(e),'traceback':traceback.format_exc(limit=12)},'stage':stage}
 finally:
  try:journal.close()
  except BaseException as e:failure={'kind':'EVIDENCE_CLOSE_FAILURE','detail':repr(e),'prior_failure':failure,'stage':stage}
  if time.monotonic()-START>limits['worker_seconds']:failure=failure or {'kind':'RESOURCE_STOP','detail':'worker deadline includes close','stage':stage}
  status='QUALIFIED_TARGET_FROZEN' if failure is None and completed==config['stages'] else 'STOPPED'
  final={'status':status,'completed_stages':completed,'unexecuted_stages':[x for x in config['stages'] if x not in completed],'all_stages_complete':completed==config['stages'],'failure':failure,'targets':result if status=='QUALIFIED_TARGET_FROZEN' else None,'math_counts':budget.counts,'record_attempts':journal.attempts,'records_committed':journal.records,'proof_bytes_committed':journal.bytes,'proof_files':[str(x.relative_to(ROOT)) for x in journal.files],'within_worker_deadline':time.monotonic()-START<=limits['worker_seconds'],'worker_elapsed_before_result_close':time.monotonic()-START,'numeric_attempt':1,'retry':False,'model':0,'Blender':0,'limits':['physical contact/air connectivity/new model not verified','95 old pair proofs not restored','E1/entry/Mask/copper and original-light visual unknown','integration uncertainty is not physical tolerance']}
  U.write_exclusive(out/'worker_result.json',final,limits,RUN,reserve=True)
  end=time.monotonic()-START
  U.write_exclusive(out/'worker_finished.json',{'result_sha256':U.hash_file(out/'worker_result.json'),'elapsed_after_result_closed':end,'within_deadline':end<=limits['worker_seconds'],'success':status=='QUALIFIED_TARGET_FROZEN' and end<=limits['worker_seconds']},limits,RUN,reserve=True)
  final_elapsed=time.monotonic()-START
  print(json.dumps({'worker_status':status,'failure_kind':failure['kind'] if failure else None,'elapsed_after_terminal_file_close':final_elapsed,'records':journal.records}),flush=True)
  return 0 if status=='QUALIFIED_TARGET_FROZEN' and final_elapsed<=limits['worker_seconds'] else 2
if __name__=='__main__':raise SystemExit(main())
