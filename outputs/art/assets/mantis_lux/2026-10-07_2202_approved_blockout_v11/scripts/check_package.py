from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def check(name,ok,detail=None):checks.append(dict(name=name,passed=bool(ok),detail=detail))
protected=read(RUN/'data/protected_files.json')
changed=[n for n,h in protected.items() if not (ROOT/n).is_file() or sha(ROOT/n)!=h]
check('Prior Mantis files unchanged',not changed,dict(count=len(protected),changed=changed))
state=read(RUN/'data/state.json');handoff=read(RUN/'data/c_handoff.json');control=read(ROOT/'config/blender_workflow_control.json');coord=read(RUN/'data/coordination.json');author=read(RUN/'data/check_surface_v2.json')
candidate=RUN/state['candidate']['path'];digest=sha(candidate)
check('Fixed model hash matches state, C handoff and author check',digest==state['candidate']['sha256']==handoff['candidate']['sha256']==author['candidate_sha256'],digest)
check('Author actual reopen checks pass',author['passed'] and len(author['checks'])==19)
check('Nine fixed rendered images match handoff',len(handoff['previews'])==9 and all((ROOT/x['path']).is_file() and sha(ROOT/x['path'])==x['sha256'] for x in handoff['previews']))
check('Current blockout authorization and roles remain explicit',control['project_phase']=='blockout' and control['authorization']['kind']=='confirmed_design' and control['A_thread']==coord['A']['thread_id'] and control['C_thread']==coord['C']['thread_id'] and not control['B_threads'] and not coord['B'])
check('Formal Mantis pointer remains v06',read(ROOT/'docs/run_registry.json')['current']['mantis_lux']=='2026-10-06_2021_orientation_fix_v06')
check('User blockout acceptance pending',state['validation']['blockout_user_acceptance']=='pending' and state['accepted_checkpoint'] is None)
class Links(HTMLParser):
 def __init__(self):super().__init__();self.values=[]
 def handle_starttag(self,tag,attrs):
  for k,v in attrs:
   if k in ('href','src'):self.values.append(v)
page=RUN/'previews/index.html';parser=Links();parser.feed(page.read_text());links=[x for x in parser.values if not x.startswith('#')]
missing=[x for x in links if not (page.parent/x).resolve().is_file()]
check('Static review links exist and contain no remote dependency',not missing and not any('://' in x for x in links),missing)
for name in ['build_blockout_surface_v2.py','check_surface_v2.py','render_surface_v2.py','make_review_page.py']:
 ast.parse((RUN/'scripts'/name).read_text())
check('Current delivery scripts parse',True)
c_report=coord['C'].get('report_path')
if c_report:
 check('C independent report exists', (ROOT/c_report).is_file(),c_report)
else:check('C independent report exists',False,'still pending')
result=dict(passed=all(x['passed'] for x in checks),checks=checks,candidate_sha256=digest,browser_interaction='not_run; prior file URL policy limitation not bypassed')
(RUN/'data/package_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(0 if result['passed'] else 1)
