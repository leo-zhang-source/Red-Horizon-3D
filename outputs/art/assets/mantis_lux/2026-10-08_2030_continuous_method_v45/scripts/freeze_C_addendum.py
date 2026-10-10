"""Metadata-only addendum for newly received independent C review. Preserve v1."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
 with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2,ensure_ascii=False)
oldp=RUN/'data/fixed_handoff.json';assert sha(oldp)=='0f7a6259e2a91d41ab7ce0f9ab576b315511f4ffd61a0093c886a46a8af49581';old=json.loads(oldp.read_text())
for q in old['files']+old['inputs']:assert sha(ROOT/q['path'])==q['sha256'],q['path']
cp=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2029_c_main_front3_independent_review_v01/reports/INDEPENDENT_FRONT3_REVIEW.md';assert sha(cp)=='05e9cd8692e595a53934941427a09df03584b4d6dab13bb8a610a5084b198a0e'
write('C2029_evidence_addendum.json',{'source':ref(cp),'accepted_scope':['fixed source/foot/boundary/thickness/solid stack','73 actual interface AREA entries','117 actual sampled external triangle surface cases'],'not_accepted':['continuous actual motion','internal finite mask/complement/volume','containment','full moving frame/open hull/entrance','visual/user acceptance'],'replaces_only':'Pending C2029 status in v1 method packet; no new numeric proof or changed method'})
s=json.loads((RUN/'data/state.json').read_text());s['B43_first3']='C2029 independently accepted bounded three subchecks; no continuous/internal/volume inheritance';s['C2029_report']=ref(cp);s['current_handoff']='reports/HANDOFF_C2029_ADDENDUM.md';write('state_v2.json',s)
r=json.loads((RUN/'data/registry_update.json').read_text());r['main_artifacts']=['reports/HANDOFF_C2029_ADDENDUM.md','reports/METHOD_PROPOSAL.md','reports/ASSUMPTIONS_AND_EVIDENCE.md','data/evidence_index.json','data/fixed_handoff_v2.json'];r['note']+=' C2029 front3 acceptance added separately; method/global bound remains pending.';write('registry_update_v2.json',r)
inputs=old['inputs']+[ref(cp)]
excluded={'data/fixed_handoff_v2.json','data/fixed_handoff_v2_verification.json','logs/03_freeze_C_addendum.log','logs/04_verify_C_addendum.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and '__pycache__' not in p.parts and p.suffix!='.pyc' and p.name!='.DS_Store']
write('fixed_handoff_v2.json',{'schema_version':1,'role':'B_WEAPONS','assignment':old['assignment'],'status':'method_proposal_only_actual_continuous_bound_unknown','previous_packet':ref(oldp),'candidate':old['candidate'],'contract':old['contract'],'inputs':inputs,'files':files,'excluded_self_reference_metadata':sorted(excluded),'budget_used':old['budget_used'],'current_handoff':'reports/HANDOFF_C2029_ADDENDUM.md','limits':'C2029 accepts only frozen front3 subchecks; no new production/evaluator/global/volume proof'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff_v2.json'),'files':len(files),'inputs':len(inputs),'production_runs':0},indent=2))
