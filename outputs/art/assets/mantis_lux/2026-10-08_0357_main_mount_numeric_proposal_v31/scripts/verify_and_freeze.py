from pathlib import Path
import json,hashlib,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
refs=json.loads((RUN/'data/inputs.json').read_text())
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
old=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/fixed_handoff.json').read_text())
for r in old['files']:assert sha(ROOT/r['path'])==r['sha256'],r['path']
for p in (RUN/'scripts').glob('*.py'):ast.parse(p.read_text())
for p in (RUN/'data').glob('*.json'):json.loads(p.read_text())
assert not list(RUN.rglob('*.blend')) and not list(RUN.rglob('*.glb'))
state=json.loads((RUN/'data/state.json').read_text());assert not state['model_write_authorized']
files=[]
for folder in ['data','reports','scripts','renders','logs']:
 for p in sorted((RUN/folder).rglob('*')):
  if not p.is_file() or '__pycache__' in p.parts or p.suffix=='.pyc' or p.name=='.DS_Store':continue
  if folder=='logs' and int(p.name.split('_')[0])>=15:continue
  files.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size})
out=RUN/'data/fixed_handoff.json';assert not out.exists()
packet={'schema_version':1,'role':'B_WEAPONS','assignment':'P12_MAIN_MOUNT_NUMERIC_PROPOSAL','status':'single_numeric_proposal_failed_no_model_authorization','inputs':refs,'B24_all114_fixed_files_verified_unchanged':True,'files':files,'source_model_sha256':sha(ROOT/refs[3]['path']),'model_files_created':0,'attempts_consumed':0,'P02_used':1,'P02_remaining':2,'B_and_P_figures_viewed':['side_comparison.png','front_comparison.png','low_aft_comparison.png'],'review_status':'C/A new proposal review pending; B/P effect failure recorded','remaining':'P receives evidence for A disposition; no automatic modeling or new layout search','excluded':['caches','live logs15+ and later packet verification logs'],'running_processes':False}
out.write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n');print('verified input refs',len(refs),'B24 files',len(old['files']),'frozen proposal files',len(files),'packet SHA',sha(out))
