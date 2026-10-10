from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
review=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0027_c_surface_stage_review_v01/reports/SURFACE_STAGE_REVIEW.md'
handoff=ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2351_surface_propulsion_v17/data/diagnostic_handoff.json'
restore=json.loads((R/'data/module_ownership.json').read_text())['restore_protected_ids'];assert len(restore)==22
edit=['B14.shield.inner.1','B14.shield.root.1'];ids=edit+restore
manifest=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/data/scene_manifest.json').read_text());assert set(edit)<={x['id'] for x in manifest['new']}
cp=ROOT/'config/blender_workflow_control.json';c=json.loads(cp.read_text());aid='P01_SURFACE_RESTORE_SHIELD_SAMPLE';assert aid not in c['planning_assignments']
p=R/'reports/LOCAL_SURFACE_RESTORE_SHIELD_SAMPLE.md';s=p.read_text().replace('状态：draft_pending_C_diagnostic_findings；技术方法评审，未释放模型写入。','状态：released；C固定表面视觉退回后，P释放保护恢复与右翼两件局部首件。')
s+='\nC退回依据：`'+str(review.relative_to(ROOT))+'` SHA `'+sha(review)+'`；固定B17交接 `'+str(handoff.relative_to(ROOT))+'` SHA `'+sha(handoff)+'`。本首件覆盖SURF-C01/C02；同机位repair_zone/top/hero中黑洞须真实消失，不能扩大新装甲遮洞。SURF-C03左root.-1退化面与全局三分区、C04后肩、C05八鳍、C06两脊均继续未通过，后续单独派任务。\n\n本任务24个登记ID=22个仅恢复源属性的保护对象+2个可重建盾板；仅两个盾板允许几何变化，22个恢复不得设计重做。restore manifest分开交，装配者以后只按已验收恢复清单引用，当前不获整体装配权限。\n'
p.write_text(s);contract={'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
out='outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20';(ROOT/out).mkdir(parents=True,exist_ok=True)
c['approved_planning_contracts'].append(contract);c['planning_assignments'][aid]={'status':'released','planner_thread_id':c['P_thread'],'B_thread_id':'01a11a29-9f49-7192-bd0a-cb0fe370a73c','project_phase':'blockout','operations':['module','inspect','check','render'],'write_scope':'isolated_module','planning_contract':contract,'design_contract':json.loads((R/'data/inputs.json').read_text())['design_brief'],'module_ids':ids,'editable_geometry_ids':edit,'restore_unchanged_ids':restore,'new_object_prefixes':['B17.shield.sample.'],'output_root':out,'stage':'restore_and_right_shield_sample','historical_visual_repairs':3,'C_review_ref':{'path':str(review.relative_to(ROOT)),'sha256':sha(review)},'not_released':['left_root','propulsion','fins','spines','assembly','production','export']};save(cp,c)
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][Path(out).name]={'title':'表面首件：恢复22保护对象与右翼盾板','status':'in_progress','version':'v20','source_runs':['2026-10-07_2351_surface_propulsion_v17','2026-10-07_2341_p_module_plan_v01'],'primary_outputs':[],'tags':['mantis_lux','surface','contact_sample','blockout']};save(p,d)
p=R/'data/local_task_drafts.json';d=json.loads(p.read_text())
for row in d:
    if row['id']==aid:row.update(status='released',sha256=contract['sha256'],module_ids=ids)
save(p,d)
save(R/'data/surface_sample_release.json',{'assignment_id':aid,'contract':contract,'editable_geometry_ids':edit,'restore_unchanged_ids':restore,'module_ids':ids,'C_review':str(review.relative_to(ROOT)),'model_execution':'not_yet; B authors implementation','time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
print(json.dumps({'assignment':aid,'contract':contract,'scope':'2 editable plus 22 unchanged restoration'},ensure_ascii=False))
