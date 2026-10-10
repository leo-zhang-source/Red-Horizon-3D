from pathlib import Path
import json,hashlib,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();refs=json.loads((RUN/'data/inputs.json').read_text())
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
prior=[]
for path in ['outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/fixed_handoff.json','outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/fixed_handoff.json']:
 d=json.loads((ROOT/path).read_text())
 for r in d['files']:assert sha(ROOT/r['path'])==r['sha256'],r['path']
 prior.append({'packet':path,'sha256':sha(ROOT/path),'unchanged_file_count':len(d['files'])})
for p in (RUN/'scripts').glob('*.py'):ast.parse(p.read_text())
for p in (RUN/'data').glob('*.json'):json.loads(p.read_text())
assert not list(RUN.rglob('*.blend')) and not list(RUN.rglob('*.glb'))
state=json.loads((RUN/'data/state.json').read_text());assert not state['model_authorized'] and state['model_attempts_consumed']==0
assert not json.loads((RUN/'data/continuous_envelope.json').read_text())['unresolved']
q=json.loads((RUN/'data/continuous_stern_boundary_proof.json').read_text());assert abs(q['continuous_maximum_Y_overhang_m']-3.63292350451286)<1e-9
files=[]
for folder in ['data','reports','scripts','renders','logs']:
 for p in sorted((RUN/folder).rglob('*')):
  if not p.is_file() or '__pycache__' in p.parts or p.suffix=='.pyc' or p.name=='.DS_Store':continue
  if folder=='logs' and int(p.name.split('_')[0])>=21:continue
  files.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size})
out=RUN/'data/fixed_handoff.json';assert not out.exists()
packet={'schema_version':1,'role':'B_WEAPONS','assignment':'P15_LOW_MAIN_MOUNT_PROPOSAL','status':'fixed_single_low_numeric_proposal_with_unapproved_upper_frame_boundary_issue','inputs':refs,'prior_fixed_packages_unchanged':prior,'files':files,'parameters_sha256':sha(RUN/'data/proposed_parameters.json'),'source_model_sha256':next(r['sha256'] for r in refs if r['path'].endswith('/main_seat_correction1.blend')),'model_files_created':0,'attempts_consumed':0,'P02_used':1,'P02_remaining':2,'layout_variants_tested':1,'final_figures_actually_viewed_by_B':['side_comparison.png','front_comparison.png','low_aft_comparison.png'],'review_status':'P->C independent coverage->A upper-frame scope; no modeling release','known_boundary':q['continuous_maximum_Y_overhang_m'],'limits':['numeric analytic boundaries, not actual future mesh topology','original hull open-volume limitation and supplemental source-domain exclusion explicit','full internal joint surface/containment verification remains a future gate','geometric cantilever not stress or final visual acceptance'],'excluded':['cache files','live logs21+ and subsequent packet verification logs'],'running_processes':False}
out.write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n');print('input refs',len(refs),'prior files',[r['unchanged_file_count'] for r in prior],'frozen files',len(files),'packet SHA',sha(out))
