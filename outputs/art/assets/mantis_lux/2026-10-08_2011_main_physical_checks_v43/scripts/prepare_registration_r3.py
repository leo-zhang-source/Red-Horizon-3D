"""Metadata-only P entrance-size erratum; numerical scripts and supervisor unchanged."""
from pathlib import Path
import json,hashlib,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
r=json.loads((RUN/'data/registration_front_checks_r2.json').read_text());refs={q['path']:q for q in r['task']['inputs']}
for q in refs.values():assert sha(ROOT/q['path'])==q['sha256'],q['path']
a=(RUN/'scripts/run_stage_sequence_r2.py').read_text();b=(RUN/'scripts/run_stage_sequence_r3.py').read_text();assert a==b.replace('registration_front_checks_r3.json','registration_front_checks_r2.json')
for p in [RUN/'scripts/run_stage_sequence_r3.py',Path(__file__).resolve(),RUN/'reports/SPEC_R2.md',RUN/'data/registration_front_checks_r2.json',ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2011_main_physical_checks_plan_v24/reports/ENTRY_DIMENSION_ERRATUM.md']:
 if p.suffix=='.py':ast.parse(p.read_text())
 refs[str(p.relative_to(ROOT))]=ref(p)
r['task_id']='B43_FRONT_PHYSICAL_CHECKS_R3';r['argv'][-1]=str(RUN/'scripts/run_stage_sequence_r3.py');r['task']['task_evidence']=ref(RUN/'reports/SPEC_R2.md');r['task']['inputs']=list(refs.values());r['task']['commands_sha256']=[hashlib.sha256(json.dumps(r['argv'],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()];r['journal_log']=str((RUN/'logs/04_registered_front_checks_r3.log').relative_to(ROOT));r['erratum']='2610x1800 is original hull width/length, not entrance dimensions. SPEC_R2 supersedes this phrase in retained historical SPEC. No change to3 numerical predicates.'
with (RUN/'data/registration_front_checks_r3.json').open('x') as f:json.dump(r,f,indent=2)
print(json.dumps({'registration':ref(RUN/'data/registration_front_checks_r3.json'),'inputs':len(refs),'supervisor_only_changed_request_filename':True,'production_runs':0},indent=2))
