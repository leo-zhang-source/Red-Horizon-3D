from pathlib import Path
import json,hashlib,re,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
checks=[]
def ck(n,p,d=None):checks.append({'name':n,'passed':bool(p),'detail':d})
s=json.loads((RUN/'data/state.json').read_text());meta=s['accepted_checkpoint'];model=ROOT/meta['path']
ck('checkpoint exists and recorded hash matches',model.is_file() and hashlib.sha256(model.read_bytes()).hexdigest()==meta['sha256'])
ck('actual reopened scene passes',json.loads((RUN/'data/check_reopen.json').read_text())['passed'])
vr=json.loads((RUN/'data/visual_review.json').read_text());ck('13 observed image files retained byte for byte',len(vr['views'])==13 and all(v['observed'] and hashlib.sha256((RUN/v['path']).read_bytes()).hexdigest()==v['sha256'] for v in vr['views']))
html=(RUN/'previews/index.html').read_text();paths=re.findall(r'(?:src|href)="([^"#]+)"',html);bad=[q for q in paths if not q.startswith(('http','data:')) and not(RUN/'previews'/q).exists()]
ck('all static preview links resolve',not bad,bad)
ck('review is offline self contained except relative local images and documents','INLINE_PROJECTION' not in html and 'fetch(' not in html)
ck('state distinguishes review from production acceptance',s['validation']['user_design_review']=='pending' and s['validation']['motion_clearance']=='not_run' and s['validation']['independent_component_review']=='not_run_not_dispatched')
contracts=json.loads((RUN/'data/module_contracts_draft.json').read_text());names={o['id'] for o in json.loads((RUN/'data/scene_manifest.json').read_text())['objects']};bad=[]
for m in contracts['modules']:
 for n in m['source_objects']+m['draft_objects']:
  if n not in names:bad.append(n)
ck('concrete module object lists resolve to manifest',not bad and len(contracts['modules'])==4,bad)
inp=json.loads((RUN/'data/input.json').read_text());ck('source v06 still frozen',hashlib.sha256((ROOT/inp['path']).read_bytes()).hexdigest()==inp['sha256'])
for f in (RUN/'scripts').glob('*.py'):ast.parse(f.read_text())
ck('saved reproduction scripts parse',True)
r={'passed':all(x['passed'] for x in checks),'checks':checks};(RUN/'data/delivery_check.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['passed']
