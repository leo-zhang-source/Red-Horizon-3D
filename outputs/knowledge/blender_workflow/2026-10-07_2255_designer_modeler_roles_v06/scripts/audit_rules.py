"""Validate rule handoff and protected input files without executing Blender."""
from pathlib import Path
import hashlib
import json
import sys
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from blender_workflow_guard import evidence_ok, ROLES
checks=[]
def check(name, passed, details=None):
    checks.append({'check':name,'passed':bool(passed),'details':details})
control=json.loads((ROOT/'config/blender_workflow_control.json').read_text())
check('A不承担模型制作或技术渲染', all('A' not in ROLES[op] for op in ['blockout','module','assembly','render','export']))
check('C不建模、装配或导出', all('C' not in ROLES[op] for op in ['blockout','module','assembly','export']))
check('B负责全部制作操作', all(ROLES[op]=={'B'} for op in ['blockout','module','assembly','export']))
check('角色指令有真实引用及固定文件',evidence_ok(ROOT,control.get('role_instruction_evidence')))
check('保留原v09v10授权', evidence_ok(ROOT,control['authorization']['evidence']) and evidence_ok(ROOT,control['authorization']['design']))
check('四项设计引用完整且未改',len(control['approved_design_references'])==4 and all(evidence_ok(ROOT,e) for e in control['approved_design_references']))
check('A效果任务单固定',bool(control['approved_design_briefs']) and all(evidence_ok(ROOT,e) for e in control['approved_design_briefs']))
check('已拒绝v11',control['candidate_review']['status']=='rejected_design_conformance')
check('现行无旧A模型任务',all(t['role']!='A' or t['operation']=='inspect' for t in control['tasks'].values()))
files=json.loads((RUN/'data/protected_files.json').read_text())
changed=[p for p,sha in files.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha]
check('已有模型图像及游戏文件哈希不变',not changed,{'count':len(files),'changed':changed})
design_inputs=json.loads((RUN/'data/design_inputs.json').read_text())
check('v06模型基线SHA保持', evidence_ok(ROOT,design_inputs['baseline']) and design_inputs['baseline']['sha256']=='a052ad3da2686bdf2bef557c763c5b9e51bb593930d994c2012a626cbda4988a')
old=ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2202_approved_blockout_v11'
check('旧状态撤回C视觉通过',json.loads((old/'data/state.json').read_text())['validation']['C_independent']=='technical_checks_passed_design_conformance_failed_returned_A')
check('旧预览显示退回且不再待审','设计一致性未通过' in (old/'previews/index.html').read_text() and '整体粗模待审' not in (old/'previews/index.html').read_text())
skill=Path('/Users/leozhang/.codex/skills/blender-modular-workflow')
rules='\n'.join((ROOT/p).read_text() for p in ['AGENTS.md','docs/BLENDER_MODELING_PLAN.md','docs/MODELING_TASK_CONTROL.md'])+'\n'+(skill/'SKILL.md').read_text()+'\n'+(skill/'references/multi-chat-production.md').read_text()
for obsolete in ['粗模任务`blockout`归已派A/B','装配`assembly`归C','A只有承担已授权粗模任务时才可写','C独立检查和统一装配','C先做低细节接口试装']:
    check('移除旧有效角色条款：'+obsolete,obsolete not in rules)
check('技能引用说明存在', all((skill/p).is_file() for p in ['references/multi-chat-production.md','references/project-records.md','agents/openai.yaml']))
result={'checks':checks,'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'models_executed':False}
(RUN/'data/rules_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(bool(result['failed']))
