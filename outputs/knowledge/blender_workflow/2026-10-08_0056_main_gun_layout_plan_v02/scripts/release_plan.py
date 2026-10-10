"""P release of A-authorized interface revision. No Blender operations."""
from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
I=json.loads((R/'data/inputs.json').read_text())
for ref in [I['A_decision'],I['source_candidate'],I['original_contract'],I['original_inputs']['baseline'],I['original_inputs']['design_brief']]+I['original_inputs']['design_references']:
    assert sha(ROOT/ref['path'])==ref['sha256'],ref['path']
groups=I['groups'];ids=sum(groups.values(),[]);assert len(ids)==28==len(set(ids))
checkpath=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19/data/check_a1_detail.json'
check=json.loads(checkpath.read_text());assert check['passed'] and all(check['checks'].values())
assert check['sha256']==I['source_candidate']['sha256']
p=R/'reports/TASK_CONTRACT.md';s=p.read_text().replace('状态：draft；等待B只读接口核对后由P发布，不以本文草案开跑。','状态：released；A实图边界决定与B真实28ID只读核对完成，由P发布。')
s+='\n发布前输入核对：B19 a1作者13项技术检查通过，固定候选SHA不变；a1未渲染，a0同布局视觉失败继续有效。检查证据 `'+str(checkpath.relative_to(ROOT))+'` SHA `'+sha(checkpath)+'`。B真实回传确认28ID/9炮体parent=pitch及原层级/scale可保留；B建议仅作为技术候选，具体新值由B实测、自检、C复验，不是A批准数值。\n'
p.write_text(s);contract={'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
cp=ROOT/'config/blender_workflow_control.json';c=json.loads(cp.read_text());aid='P02_MAIN_GUN_SEATING';assert aid not in c['planning_assignments']
c['approved_planning_contracts'].append(contract)
c['planning_assignments'][aid]={'status':'released','planner_thread_id':c['P_thread'],'B_thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','project_phase':'blockout','operations':['module','inspect','check','render'],'write_scope':'isolated_module','planning_contract':contract,'design_contract':I['original_inputs']['design_brief'],'module_ids':ids,'attribute_groups':groups,'new_object_prefixes':['B21.laser.support.'],'output_root':I['output_root'],'A_boundary_decision':I['A_decision'],'source_candidate':I['source_candidate'],'not_released':['turrets','assembly','production','export'],'history':'v14 visual repairs3 and v19 a0/a1 retained; no old collision pass inherited'}
c['planning_assignments']['P01_WEAPONS_MAIN_SUPPORT_SAMPLE']['status']='superseded_for_new_model_writes'
c['planning_assignments']['P01_WEAPONS_MAIN_SUPPORT_SAMPLE']['successor']=aid
save(cp,c);(ROOT/I['output_root']).mkdir(parents=True,exist_ok=True)
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][R.name]={'title':'P02主炮布局：依据A实图决定细分变换和几何保护','status':'released_in_progress','version':'v02','source_runs':['2026-10-07_2341_p_module_plan_v01','2026-10-08_0051_main_gun_boundary_v08'],'primary_outputs':['reports/TASK_CONTRACT.md','data/inputs.json','data/release.json'],'tags':['blender_workflow','planner','main_gun','interface_revision']};d['runs'][Path(I['output_root']).name]={'title':'主炮低稳贴壳：局部布局修正','status':'in_progress','version':'v21','source_runs':['2026-10-08_0012_weapon_support_sample_v19',R.name],'primary_outputs':[],'tags':['mantis_lux','main_gun','layout','blockout']};save(p,d)
save(R/'data/release.json',{'assignment_id':aid,'contract':contract,'input_hash_checks':len(I['original_inputs']['design_references'])+5,'exact_unique_ids':28,'attribute_groups':groups,'A_decision':I['A_decision'],'source_author_check':{'path':str(checkpath.relative_to(ROOT)),'sha256':sha(checkpath)},'B_readback':'actual message confirms three roots,12 supports+4 webs,9 rigid body objects; no missing ID','time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model_execution':'not performed; B must submit separate technical task'})
p=R/'data/state.json';d=json.loads(p.read_text());d.update(status='released_to_B',next_action='B new layout implementation and independent selfcheck; C same-contract review',contract=contract);d['validation']['plan_checks']='input hashes and28 disjoint grouped IDs verified';save(p,d)
p=R/'reports/PLAN.md';s=p.read_text().replace('当前草案，未注册模型写入。','P02已发布，B获局部模块任务；具体模型命令仍需另行登记。');p.write_text(s)
print(json.dumps({'released':aid,'contract':contract,'ids':28,'scope':'only local main-gun layout; no model execution by P'},ensure_ascii=False))
