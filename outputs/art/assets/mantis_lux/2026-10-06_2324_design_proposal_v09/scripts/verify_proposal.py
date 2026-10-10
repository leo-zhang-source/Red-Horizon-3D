"""Verify design-only deliverable and exact reversible withdrawal, without Blender."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import hashlib, json, re, shutil, subprocess, sys
RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/'AGENTS.md').exists())
sys.path.insert(0,str(ROOT/'tools'))
from project_cleanup import path_digest
results=[]
def check(name,passed,detail=None):
    results.append({'name':name,'passed':bool(passed),'detail':detail})
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=read(RUN/'data/inputs.json')
check('Source paths and hashes',all((ROOT/i['path']).is_file() and sha(ROOT/i['path'])==i['sha256'] for i in inputs),len(inputs))
protected=read(RUN/'data/protected_files.json')
changed=[p for p,h in protected.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
check('Previously captured Mantis files unchanged',not changed,{'count':len(protected),'changed':changed})
receipt=read(RUN/'data/withdrawal.json'); mp=ROOT/receipt['manifest'];manifest=read(mp)
check('Exact v08 scope quarantined',manifest['state']=='quarantined' and len(manifest['entries'])==3 and all(e['path'].startswith('outputs/art/assets/mantis_lux/2026-10-06_2216_propulsion_rework_v08/') for e in manifest['entries']))
check('Withdrawn original paths absent',all(not (ROOT/e['path']).exists() for e in manifest['entries']))
check('Quarantine digests still match',all(path_digest(mp.parent/'files'/e['path'])==e['sha256'] for e in manifest['entries']))
check('Quarantine file count matches receipt',sum(sum(p.is_file() for p in (mp.parent/'files'/e['path']).rglob('*')) for e in manifest['entries'])==receipt['file_count'],receipt['file_count'])
dry=read(RUN/'logs/03_restore_dry_run.log')
check('Restore dry-run has no collisions',dry['mode']=='dry_run' and not dry['collisions'] and len(dry['restored'])==3)
policy=read(ROOT/'config/cleanup_policy.json')
check('Existing retention policy honored',receipt['retention_days']==policy['quarantine_retention_days']==30)
models=[str(p.relative_to(RUN)) for p in RUN.rglob('*') if p.suffix.lower() in {'.blend','.blend1','.glb','.gltf','.fbx','.obj'}]
check('No new model artifacts',not models,models)
control=read(ROOT/'config/blender_workflow_control.json');state=read(RUN/'data/state.json')
check('Outer stage remains proposal without model authorization',control['project_phase']=='proposal' and control['authorization'] is None and control['tasks']=={} and control['mother_scene_writer'] is None and control['B_threads']==[] and control['C_thread'] is None)
check('Current proposal points to this deliverable',(ROOT/control['current_proposal_ref'])==RUN/'reports/DESIGN_PROPOSAL.md')
check('No inner modeling stage or user approval fabricated',state['method_stage']=='not_entered' and state['model_execution'] is False and state['user_design_acceptance']=='pending')
modules=read(RUN/'data/design_modules.json')
check('All six design groups documented',{m['id'] for m in modules}=={'propulsion','laser','turrets','fins','spine','armor'} and all(all(m.get(k) for k in ['feedback','shape','function','proposal','check']) for m in modules))
class Refs(HTMLParser):
    def __init__(self):super().__init__();self.refs=[];self.buttons=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        self.refs += [attrs[k] for k in ['href','src'] if attrs.get(k)]
        if tag=='button':self.buttons.append(attrs)
page=RUN/'previews/index.html';html=page.read_text();parser=Refs();parser.feed(html)
refs=parser.refs+['../references/original_top.png','../references/original_stern.png']
missing=[v for v in refs if not urlsplit(v).scheme and not (page.parent/unquote(urlsplit(v).path)).exists()]
check('All local page resources exist',not missing,missing)
check('Offline page has no remote dependencies',not any(urlsplit(v).scheme in {'http','https'} for v in refs))
check('Three image views and six module selectors',len([b for b in parser.buttons if 'data-view' in b])==3 and len([b for b in parser.buttons if 'data-module' in b])==6)
js=re.search(r'<script>(.*?)</script>',html,re.S).group(1)
node=shutil.which('node')
if node:
    proc=subprocess.run([node,'--check'],input=js,text=True,capture_output=True)
    check('Embedded JavaScript parses',proc.returncode==0,proc.stderr.strip())
else:check('Embedded JavaScript parses',False,'Node unavailable; not checked')
missing_md=[]
for p in (RUN/'reports').glob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        u=urlsplit(link)
        if not u.scheme and not (p.parent/unquote(u.path)).exists():missing_md.append({'file':p.name,'link':link})
check('Report links resolve',not missing_md,missing_md)
meta=read(RUN/'data/image_generation.json')
check('Selected concept image matches metadata',sha(RUN/meta['selected'])==meta['selected_sha256'])
check('Prompts and rejected draft retained',all((RUN/p).is_file() for p in meta['prompts']+[meta['discarded_draft']]))
check('Reference copies match original images',sha(RUN/'references/original_top.png')==inputs[2]['sha256'] and sha(RUN/'references/original_stern.png')==inputs[3]['sha256'])
registry=read(ROOT/'docs/run_registry.json')
check('Formal model pointer retained',registry['current_by_object']['mantis_lux']=='2026-10-06_2021_orientation_fix_v06' if 'current_by_object' in registry else registry.get('current',{}).get('mantis_lux')=='2026-10-06_2021_orientation_fix_v06')
check('v08 registry has no deleted model primary output',registry['runs']['2026-10-06_2216_propulsion_rework_v08']['status']=='withdrawn_user_requested' and all(not p.startswith('workfiles/') for p in registry['runs']['2026-10-06_2216_propulsion_rework_v08']['primary_outputs']))
check('Browser limitation disclosed',read(RUN/'data/browser_review.json')['interaction_verified'] is False and '交互' in (RUN/'reports/VISUAL_REVIEW.md').read_text())
result={'kind':'design_package_checks_not_model_acceptance','passed':all(r['passed'] for r in results),'checks':results,'user_acceptance':'pending','model_or_C_checks':'not_executed'}
(RUN/'data/package_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'passed':result['passed'],'count':len(results),'failures':[r for r in results if not r['passed']]},ensure_ascii=False,indent=2))
raise SystemExit(0 if result['passed'] else 1)
