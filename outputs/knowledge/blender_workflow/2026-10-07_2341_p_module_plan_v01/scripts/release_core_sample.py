# -*- coding: utf-8 -*-
from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
review=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0008_c_core_stage_review_v01/reports/CORE_STAGE_REVIEW.md'
ids=['B14.core.'+prefix+'.'+suffix for prefix in ['base','pressure','basin','emitter'] for suffix in ['05','06']]+['B14.core.brace.0','B14.core.brace.inset.0']
manifest=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/data/scene_manifest.json').read_text());actual={x['id'] for x in manifest['new']};assert set(ids)<=actual
p=R/'reports/LOCAL_CORE_CONTACT_SAMPLE.md';s=p.read_text().replace('状态：draft_pending_C_diagnostic_findings；技术方法评审，未释放模型写入。','状态：released；C固定核心视觉退回后，P已完成局部替代方法评审，现释放本首件模型任务。')
s+='\nC退回依据：`'+str(review.relative_to(ROOT))+'` SHA `'+sha(review)+'`。本首件覆盖CORE-C02/C03/C04的一个扇区，不关闭全环或CORE-C01。\n\nA设计效果决定（来自A向P的真实消息，2026-10-08）：保留低宽圆形/分段/八支撑；内盆+浅透镜+内部亮核可读，压环/暗结构/环带有真实承托，外脚/肩/内落点清楚。环带外侧保持错位环形来源；在既定设计内可调整支撑局部截面/连接和真实生成面以避免自身遮挡，不减少支撑数量、不写游戏代码。主轮廓或功能关系变化交A；这是修回原设计，非新批准。首件不强制解决整圈弹道，但不得据48/216射线报告冒充C几何通过。\n'
p.write_text(s);contract={'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
cp=ROOT/'config/blender_workflow_control.json';c=json.loads(cp.read_text());c['approved_planning_contracts'].append(contract)
out='outputs/art/assets/mantis_lux/2026-10-08_0012_core_contact_sample_v18';(ROOT/out).mkdir(exist_ok=True,parents=True)
aid='P01_CORE_CONTACT_SAMPLE';c['planning_assignments'][aid]={'status':'released','planner_thread_id':c['P_thread'],'B_thread_id':'01a11a48-c47c-7eb3-8021-e089b2447a10','project_phase':'blockout','operations':['module','inspect','check','render'],'write_scope':'isolated_module','planning_contract':contract,'design_contract':json.loads((R/'data/inputs.json').read_text())['design_brief'],'module_ids':ids,'new_object_prefixes':['B16.core.contact.','B16.core.band_backing.'],'output_root':out,'stage':'single_sector_contact_sample','historical_visual_repairs':3,'C_review_ref':{'path':str(review.relative_to(ROOT)),'sha256':sha(review)},'not_released':['full_core_propagation','lens_rework','assembly','production','export']};save(cp,c)
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][Path(out).name]={'title':'核心单扇区承力首件：P局部方法派发','status':'in_progress','version':'v18','source_runs':['2026-10-07_2351_core_module_v16','2026-10-07_2341_p_module_plan_v01'],'primary_outputs':[],'tags':['mantis_lux','core','contact_sample','blockout']};save(p,d)
p=R/'data/local_task_drafts.json';d=json.loads(p.read_text());d[0].update({'status':'released','sha256':contract['sha256'],'module_ids':ids});save(p,d)
save(R/'data/core_sample_release.json',{'assignment_id':aid,'contract':contract,'module_ids':ids,'id_validation':'all 10 exist in fixed R3 manifest; brace.0 lies +Y between sectors05/06','A_effect_decision':'recorded in task from A message','C_review':{'path':str(review.relative_to(ROOT)),'sha256':sha(review)},'model_execution':'not_yet; B authors implementation','time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
print(json.dumps({'assignment':aid,'contract':contract,'ids_verified':len(ids)},ensure_ascii=False))
