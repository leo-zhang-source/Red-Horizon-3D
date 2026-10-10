from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
P=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01'
d=json.loads((P/'data/inputs.json').read_text());own=json.loads((P/'data/module_ownership.json').read_text());ctl=json.loads((ROOT/'config/blender_workflow_control.json').read_text())
inp={'baseline':d['baseline'],'candidate':d['candidate_inventory'][-1],'design_references':d['design_references'],'design_brief':d['design_brief'],'planning_contract':ctl['approved_planning_contracts'][0],'protected_ids':own['protected_ids'],'module_ids':[o['id'] for o in own['candidate_objects']['B_CORE']]}
(R/'data/inputs.json').write_text(json.dumps(inp,ensure_ascii=False,indent=2))
(R/'reports/SPEC.md').write_text('''# B_CORE read-only diagnosis specification

Task P01_B_CORE_DIAG; B thread 01a11a48-c47c-7eb3-8021-e089b2447a10. Immutable P01-r1, v06/R3 and approved v09/v10 design references and SHA are in data/inputs.json. A confirmed design implementation; this task only permits inspect/check, no model writes, repair or assembly.

Meters; +Y pointed bow, -Y broad stern, +Z up. Core XY=(0,-67.5), tolerance 0.00001m. Low broad inset foundation, segmented thick pressure ring, recessed basin, small shallow red lens and bright center, 6-8 broad braces spanning layers, red emission band. Height/diameter 15-20 percent remains a design intention. True bearing surfaces require <=0.02m gap; optical openings are not bearing surfaces. Whole ship budget 3600 objects / 400000 evaluated triangles.

Read B14.core.* with baseline hull.upper/lower and ext.repair_skin.upper/lower. Preserve internal core.*, entry and every other module. P's 1672 protected set applies; missing 22 objects belong to B_SURFACE restoration. Only this batch reports/JSON/scripts/logs/fixed-geometry diagnostic images may be written. No blend/Godot/current/other B directory/config writes, assets, plugins or model exports.

Concept v09 and v10 images actually viewed. Compare top basin/small lens, side and low-view three physical levels, broad brace connections and deck/emitter relationship. Numeric checks, visual review, C independent review and user acceptance remain separate. Original whole-ship R1/R2/R3 visual repair history is already three; diagnosis does not reset it.
''')
(R/'reports/PLAN.md').write_text('''# B_CORE diagnostic plan

1. Verify published P plan, source and design SHA; read failures and actually view concepts.
2. Send read-only inspect script and task registration JSON to P for serialized registration; do not touch shared config.
3. Read v06 complete shell and protected geometry; reopen fixed R3; measure evaluated bounds, radii/heights, topology, lower bearing candidate surfaces, broad braces, emitter first-path clearance versus shell/armor/spines. No new shapes or model saving.
4. After P schedules a read-only render slot, inspect core_top/low/side/under_support/overall against concepts.
5. Deliver reuse/failure diagnosis, perimeter/height/clearance interfaces, localized alternative methods and next-task self-check plan. P dispatches subsequent bounded repair; C reviews independently; A summarizes.

Inherited model visual repair count is three. Current task has no modeling attempts. Mother-scene sole writer remains 01a11a29-9f49-7192-bd0a-cb0fe370a73c. Measurements/images are diagnosis only. Restore by checking source SHA/current P assignment and continue pending state tasks.
''')
state={'schema_version':1,'run_id':R.name,'source_runs':['2026-10-07_2319_b_design_blockout_v14','2026-10-07_2341_p_module_plan_v01'],'current_task':'P01_B_CORE_DIAG','method_stage':'M2/M5 read-only diagnosis','project_stage_ref':str((P/'reports/PLAN.md').relative_to(ROOT)),'status':'prepared_wait_P_registration','deliverable_kind':'read_only_diagnosis_and_method_review','spec_path':'reports/SPEC.md','plan_path':'reports/PLAN.md','manifest_path':'data/scene_manifest.json','environment_path':'data/inspection_r3.json','candidate':inp['candidate'],'accepted_checkpoint':None,'recovery_baseline':inp['baseline'],'historical_visual_repairs':3,'repair_limit':3,'attempt_count':0,'attempt_count_scope':'read-only diagnostics only; not resetting model failures','validation':{'structural':'not_run','visual':'concepts_viewed_R3_not_rendered','independent_C':'not_run','user_acceptance':'not_run'},'known_issues':['R3 saved but unvalidated','22 protected objects previously removed; restoration owned by B_SURFACE'],'next_action':'P review inspect script and serially register immutable command','model_writes_authorized':False}
(R/'data/state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2))
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b','--python',str((R/'scripts/inspect_core.py').relative_to(ROOT))]
t={'operation':'inspect','role':'B','thread_id':'01a11a48-c47c-7eb3-8021-e089b2447a10','scope_revision':ctl['scope_revision'],'authorization_id':ctl['authorization']['id'],'writes_model':False,'write_scope':None,'planning_assignment_id':'P01_B_CORE_DIAG','planning_contract':inp['planning_contract'],'design_contract':inp['design_brief'],'design_references':inp['design_references'],'task_evidence':ref(R/'reports/SPEC.md'),'inputs':[inp['baseline'],inp['candidate'],ref(R/'scripts/inspect_core.py'),ref(R/'data/inputs.json')],'commands_sha256':[hashlib.sha256(json.dumps(cmd,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()]}
(R/'data/inspect_registration.json').write_text(json.dumps({'task_id':'B16_core_inspect_r3','task':t,'argv':cmd,'review_note':'Opens frozen v06/R3; evaluated meshes converted temporarily then cleared; JSON only; no mesh construction, save, render or config mutation.'},ensure_ascii=False,indent=2))
