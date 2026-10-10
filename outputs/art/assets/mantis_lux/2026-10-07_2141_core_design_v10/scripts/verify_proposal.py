"""Read-only input integrity and proposal boundary checks; no DCC execution."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json, hashlib, re
RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/'AGENTS.md').exists())
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def check(name,passed,detail=None):checks.append({'name':name,'passed':bool(passed),'detail':detail})
inputs=load(RUN/'data/inputs.json')
check('All design and legacy source inputs unchanged',all(Path(i['path']).is_file() and sha(Path(i['path']))==i['sha256'] for i in inputs),len(inputs))
protected=load(RUN/'data/protected_files.json');changed=[p for p,h in protected.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
check('Prior Mantis assets and proposals unchanged',not changed,{'count':len(protected),'changed':changed})
check('No model artifacts in new run',not any(p.suffix.lower() in {'.blend','.blend1','.glb','.fbx','.gltf','.obj'} for p in RUN.rglob('*')))
control=load(ROOT/'config/blender_workflow_control.json');state=load(RUN/'data/state.json')
check('No modeling authorization or dispatch',control['project_phase']=='proposal' and control['authorization'] is None and not control['tasks'] and control['mother_scene_writer'] is None and not control['B_threads'] and control['C_thread'] is None)
check('Current proposal points to v10',(ROOT/control['current_proposal_ref'])==RUN/'reports/DESIGN_PROPOSAL.md')
check('User acceptance and inner method not advanced',state['user_design_acceptance']=='pending' and state['method_stage']=='not_entered' and not state['model_execution'])
check('Proposal fingerprint matches',sha(RUN/state['proposal'])==state['proposal_sha256'])
ref=load(RUN/'data/core_manifest_reference.json');scene=load(ROOT/ref['source']);expected=[o for o in scene['objects'] if (o.get('id') or '').startswith('dorsal_core.')]
check('Exact exterior core read-only reference, excluding interior',ref['exterior_reference']==expected and len(expected)==19)
meta=load(RUN/'data/image_generation.json');check('Concept image and prompt saved',sha(RUN/meta['image'])==meta['sha256'] and (RUN/meta['prompt']).is_file())
class Refs(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):self.refs.extend(v for k,v in attrs if k in {'href','src'} and v)
p=RUN/'previews/index.html';parser=Refs();parser.feed(p.read_text());missing=[]
for s in parser.refs:
 u=urlsplit(s)
 if not u.scheme and not (p.parent/unquote(u.path)).exists():missing.append(s)
check('Static review page local resources resolve',not missing,missing)
missing=[]
for p in (RUN/'reports').glob('*.md'):
 for s in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  u=urlsplit(s)
  if not u.scheme and not (p.parent/unquote(u.path)).exists():missing.append([p.name,s])
check('Design report links resolve',not missing,missing)
reg=load(ROOT/'docs/run_registry.json');check('Formal model pointer retained',reg['current']['mantis_lux']=='2026-10-06_2021_orientation_fix_v06')
check('Registry and actual status agree',reg['runs'][RUN.name]['status']==state['status'])
legacy=load(RUN/'data/legacy_reference.json');check('Legacy evidence is source-only, no implementation claim',not legacy['game_run'] and not legacy['gameplay_changes'] and legacy['core_muzzle_distinction'])
result={'scope':'proposal_package_only_not_model_or_game_acceptance','passed':all(c['passed'] for c in checks),'checks':checks,'browser_interaction':'not_tested_known_local_URL_policy','user_acceptance':'pending'}
(RUN/'data/package_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'passed':result['passed'],'checks':len(checks),'failures':[c for c in checks if not c['passed']]},ensure_ascii=False,indent=2))
raise SystemExit(0 if result['passed'] else 1)
