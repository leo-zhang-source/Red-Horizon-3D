# -*- coding: utf-8 -*-
from pathlib import Path
import json, hashlib, datetime
R=Path(__file__).resolve().parents[1]
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
review=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0017_c_weapons_stage_review_v01/reports/WEAPONS_STAGE_REVIEW.md'
method=ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2351_weapons_module_v15/reports/METHOD_REVIEW.md'
handoff=method.parents[1]/'data/fixed_handoff.json'
ids=['B14.laser.'+s for s in ['fitted_plinth','foundation','bearing','bearing_inlay','yoke.-1','yoke.1','yoke_trim.-1','yoke_trim.1','trunnion.-1','trunnion.1','axle_cap.-1','axle_cap.1']]
manifest=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/data/scene_manifest.json').read_text())
assert set(ids)<={x['id'] for x in manifest['new']}
cp=ROOT/'config/blender_workflow_control.json'; c=json.loads(cp.read_text())
aid='P01_WEAPONS_MAIN_SUPPORT_SAMPLE'; assert aid not in c['planning_assignments']
p=R/'reports/LOCAL_WEAPONS_MAIN_SUPPORT_SAMPLE.md';s=p.read_text()
s=s.replace('状态：draft_pending_C_diagnostic_findings；技术方法评审，未释放模型写入。','状态：released；C固定武器视觉退回后，P释放限定主炮支持首件。')
import re
s=re.sub(r'(方法报告：[^\n]+ SHA `)[a-f0-9]{64}',lambda m:m[1]+sha(method),s)
s+='\nC退回依据：`'+str(review.relative_to(ROOT))+'` SHA `'+sha(review)+'`；固定诊断交接 `'+str(handoff.relative_to(ROOT))+'` SHA `'+sha(handoff)+'`。本首件只处理WEAP-C01及C03的主炮部分；双炮和顶光件WEAP-C02仍未修改/未通过。\n\nA效果边界（2026-10-08真实消息）：厚光学腔、短厚炮口和同族切角语言保留；低稳贴壳、有真实承托、发光节点嵌入结构均为原要求，无须重复设计批准。固定三挂点和有效主形；如必须改挂点、主轮廓或功能/动作设计，先交A。B具体方法自主，技术自检不覆盖C视觉失败。\n'
p.write_text(s);contract={'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
out='outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19';(ROOT/out).mkdir(parents=True,exist_ok=True)
c['approved_planning_contracts'].append(contract)
c['planning_assignments'][aid]={'status':'released','planner_thread_id':c['P_thread'],'B_thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','project_phase':'blockout','operations':['module','inspect','check','render'],'write_scope':'isolated_module','planning_contract':contract,'design_contract':json.loads((R/'data/inputs.json').read_text())['design_brief'],'module_ids':ids,'new_object_prefixes':['B15.laser.support.'],'output_root':out,'stage':'main_weapon_support_sample','historical_visual_repairs':3,'C_review_ref':{'path':str(review.relative_to(ROOT)),'sha256':sha(review)},'not_released':['turrets','assembly','production','export']}
save(cp,c)
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][Path(out).name]={'title':'主炮支承首件：真实承力与U架避让','status':'in_progress','version':'v19','source_runs':['2026-10-07_2351_weapons_module_v15','2026-10-07_2341_p_module_plan_v01'],'primary_outputs':[],'tags':['mantis_lux','weapon','support_sample','blockout']}
for name,prim in [('2026-10-07_2351_weapons_module_v15',['reports/HANDOFF.md','reports/METHOD_REVIEW.md','data/fixed_handoff.json']),('2026-10-07_2351_surface_propulsion_v17',['reports/METHOD_REVIEW.md','reports/VISUAL_REVIEW.md','data/diagnostic_handoff.json'])]:
    d['runs'][name]['status']='diagnosis_complete_model_not_accepted'; d['runs'][name]['primary_outputs']=prim
save(p,d)
p=R/'data/local_task_drafts.json';d=json.loads(p.read_text())
for row in d:
    if 'WEAPONS' in str(row): row.update({'status':'released','sha256':contract['sha256'],'module_ids':ids})
save(p,d)
save(R/'data/weapon_sample_release.json',{'assignment_id':aid,'contract':contract,'module_ids':ids,'C_review':str(review.relative_to(ROOT)),'model_execution':'not_yet; B authors implementation','time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
print(json.dumps({'assignment':aid,'contract':contract,'ids_verified':len(ids)},ensure_ascii=False))
