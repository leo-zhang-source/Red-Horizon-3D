"""Check workflow migration evidence only; does not launch Blender."""
from pathlib import Path
import hashlib,json,sys
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from blender_workflow_guard import evidence_ok,ROLES,PHASES
c=json.loads((ROOT/'config/blender_workflow_control.json').read_text());before=json.loads((RUN/'data/control_transition.json').read_text())
checks=[]
def ck(name,v,detail=None):checks.append({'name':name,'passed':bool(v),'detail':detail})
ck('真实P登记及即时执行',c['P_thread']=='01a11a3c-0039-74d2-bbd6-3ea560c215ce' and c['planner_required'])
ck('旧技术任务保留',all(c['tasks'].get(k)==v for k,v in before['tasks_before'].items()),len(before['tasks_before']))
old=json.loads((RUN/'backups/project/config/blender_workflow_control.json').read_text())
ck('原授权与设计引用保留',all(c[k]==old[k] for k in ['authorization','scope_revision','approved_design_references','approved_design_briefs']))
ck('用户切换证据固定',evidence_ok(ROOT,c['planner_transition']['instruction_evidence']))
ck('P无模型或检查代签角色',all('P' not in ROLES[op] for op in ['blockout','module','assembly','export','render','check']))
ck('粗模阶段允许多隔离模块和试装',{'module','assembly'}.issubset(PHASES['blockout']) and 'export' not in PHASES['blockout'])
preserved=json.loads((RUN/'data/preserved_B_files.json').read_text());changed=[p for p,h in preserved.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
ck('固定v14模型图像脚本保持',not changed,{'count':len(preserved),'changed':changed})
ck('设计图文原SHA仍有效',all(evidence_ok(ROOT,e) for e in c['approved_design_references']))
ck('模型操作仍全归B',all(ROLES[op]=={'B'} for op in ['blockout','module','assembly','export']))
skill=Path('/Users/leozhang/.codex/skills/blender-modular-workflow')
for rel in ['AGENTS.md','docs/BLENDER_MODELING_PLAN.md','docs/MODELING_TASK_CONTROL.md']:
 text=(ROOT/rel).read_text();ck('外层包含P计划：'+rel,'P' in text and '计划' in text)
for rel in ['SKILL.md','references/multi-chat-production.md','references/project-records.md','agents/openai.yaml']:
 text=(skill/rel).read_text();ck('技能衔接P计划：'+rel,'P' in text and '自检' in text)
text=(ROOT/'docs/BLENDER_MODELING_PLAN.md').read_text()
ck('单件与整体独检明确','单件都过不等于整体过' in text and '结论同时交A/P' in text)
ck('不删除及不代写模型明确','保留、不删除' in text and '不代写生产模型代码' in text)
result={'checks':checks,'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'model_operations_by_A':False}
(RUN/'data/transition_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(bool(result['failed']))
