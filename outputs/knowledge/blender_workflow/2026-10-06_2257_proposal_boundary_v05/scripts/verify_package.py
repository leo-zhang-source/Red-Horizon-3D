from pathlib import Path
import ast
import hashlib
import json
import sys

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p/'AGENTS.md').exists())
SKILL = Path.home()/'.codex/skills/blender-modular-workflow'
sys.path.insert(0, str(ROOT/'tools'))
from blender_workflow_guard import preflight

checks = []
def ck(name, passed, detail=None):
    checks.append({'name':name, 'passed':bool(passed), 'detail':detail})
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

protected = json.loads((RUN/'data/protected_files.json').read_text())
bad = [p for p,h in protected.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
ck('historical Mantis and Godot files unchanged', not bad, {'count':len(protected), 'bad':bad})
old = (RUN/'backups/project/AGENTS.md').read_text()
new = (ROOT/'AGENTS.md').read_text()
ck('AGENTS unrelated game and output rules unchanged',
   old.split('## Blender 大型复杂建模工作流')[0]==new.split('## Blender 大型复杂建模工作流')[0]
   and old.split('## 错误与经验自动留档',1)[1]==new.split('## 错误与经验自动留档',1)[1])
sources = json.loads((RUN/'data/source_files.json').read_text())
ck('pre-edit backups match recorded hashes',all(sha(RUN/e['backup'])==e['sha256'] for e in sources))
copies = list((RUN/'exports/blender-modular-workflow').rglob('*'))
ck('installed skill equals exported snapshot',all(sha(p)==sha(SKILL/p.relative_to(RUN/'exports/blender-modular-workflow')) for p in copies if p.is_file()))
for name in ['tools/project_journal.py','tools/blender_workflow_guard.py','tools/tests/test_blender_workflow_guard.py']:
    ast.parse((ROOT/name).read_text(), filename=name)
ck('modified Python entry and tests parse', True)
cfg = json.loads((ROOT/'config/blender_workflow_control.json').read_text())
ck('outer project stays proposal-only without assigned model work',cfg['project_phase']=='proposal' and cfg['authorization'] is None and not cfg['tasks'] and cfg['mother_scene_writer'] is None and not cfg['B_threads'] and cfg['C_thread'] is None)
v08 = ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2216_propulsion_rework_v08'
command = ['/Applications/Blender.app/Contents/MacOS/Blender','-b','--python-exit-code','1','--python',str(v08/'scripts/build_design.py'),'--','retry']
reason = preflight(ROOT,command,v08/'logs/not_executed.log')
ck('actual former build command is rejected without running Blender',reason is not None,reason)
frozen = json.loads((v08/'data/state.json').read_text())
ck('frozen candidate retained unapproved',frozen['status']=='frozen_after_user_workflow_correction' and frozen['model_writes_allowed'] is False and frozen['accepted_checkpoint'] is None)
before = json.loads((RUN/'backups/project/docs/run_registry.json').read_text())
after = json.loads((ROOT/'docs/run_registry.json').read_text())
ck('formal current artifacts unchanged',before['current']==after['current'])
tests = (RUN/'logs/01_guard_tests.log').read_text()
ck('23 behavioral and runner tests passed','Ran 23 tests' in tests and tests.rstrip().endswith('OK'))
ck('skill format validated','Skill is valid!' in (RUN/'logs/02_skill_format.log').read_text())
ck('reports and outer control references exist',all((ROOT/p).is_file() for p in [cfg['project_plan'],cfg['frozen_candidate_record'],'docs/MODELING_TASK_CONTROL.md']) and all((RUN/p).is_file() for p in ['reports/diagnosis.md','reports/scenario_review.md']))
result={'passed':all(c['passed'] for c in checks),'checks':checks,'scope':'Author workflow/code/package checks. No model execution; no independent agent or B/C production validation.'}
(RUN/'data/package_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False,indent=2))
assert result['passed']
