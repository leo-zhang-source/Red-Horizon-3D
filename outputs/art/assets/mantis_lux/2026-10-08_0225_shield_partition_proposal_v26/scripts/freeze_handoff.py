from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def h(p):
 s=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):s.update(b)
 return s.hexdigest()
inputs=json.loads((R/'data/inputs.json').read_text());checks=[]
for r in inputs:
 actual=h(ROOT/r['path']);checks.append({'path':r['path'],'expected':r['sha256'],'actual':actual,'matches':actual==r['sha256']})
assert all(c['matches'] for c in checks)
(R/'data/input_verification.json').write_text(json.dumps(checks,indent=2))
exclude={'data/fixed_handoff.json','logs/22_freeze_handoff.log','logs/23_verify_handoff.log'}
files=[{'path':str(p.relative_to(ROOT)),'sha256':h(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in exclude and p.name!='.DS_Store' and '__pycache__' not in p.parts]
out={'task':'P07_SHIELD_PARTITION_PROPOSAL','candidate':'B26_P1','role':'B_SURFACE','status':'one_readonly_proposal_complete_open_slot_issue_pending_P_A_C','model_changed':False,'new_model_attempts':0,'remaining_final_correction':1,'main_report':str((R/'reports/PROPOSAL.md').relative_to(ROOT)),'authoritative_data':['data/candidate_proposal_v2.json','data/assessment_sections_complete.json','data/supplement.json'],'diagrams':'previews/final','inputs':inputs,'files':files,'excluded_current_and_future_logs':sorted(exclude),'A_specific_edges_approved':False,'C_reviewed_this_package':False,'limitations':['203.8746x1.5m internal slot unresolved','root source-domain numeric residue2.6974e-6m2','numeric profiles and proposed foot/interface geometry only, no new model or actual visual acceptance','adjacent height comparison uses real paired samples at disclosed different XY positions']}
(R/'data/fixed_handoff.json').write_text(json.dumps(out,indent=2));print(json.dumps({'files':len(files),'inputs':len(inputs),'inputs_unchanged':True,'handoff_sha256':h(R/'data/fixed_handoff.json'),'status':out['status']}))
