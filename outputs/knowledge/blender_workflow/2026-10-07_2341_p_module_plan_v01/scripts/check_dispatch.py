from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());c=json.loads((ROOT/'config/blender_workflow_control.json').read_text());old=json.loads((R/'data/control_before_dispatch.json').read_text());co=json.loads((R/'data/coordination.json').read_text());checks={}
checks['old_tasks_preserved']=all(c['tasks'].get(k)==v for k,v in old['tasks'].items())
checks['authorization_preserved']=c['authorization']==old['authorization']
checks['design_preserved']=c['approved_design_briefs']==old['approved_design_briefs'] and c['approved_design_references']==old['approved_design_references']
checks['three_distinct_B']=len({co[k]['thread_id'] for k in ['B_SURFACE','B_WEAPONS','B_CORE']})==3
checks['single_assembly_B']=c['mother_scene_writer']==co['B_SURFACE']['thread_id']
checks['published_contract']=co['planning_contract'] in c['approved_planning_contracts'] and hashlib.sha256((ROOT/co['planning_contract']['path']).read_bytes()).hexdigest()==co['planning_contract']['sha256']
checks['three_diagnosis_assignments']=all(c['planning_assignments'][co[k]['assignment']]['B_thread_id']==co[k]['thread_id'] and c['planning_assignments'][co[k]['assignment']]['operations']==['inspect','check'] for k in ['B_SURFACE','B_WEAPONS','B_CORE'])
checks['R3_still_frozen']=hashlib.sha256((ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/workfiles/candidate_r3.blend').read_bytes()).hexdigest()=='a71df660d14d2745116829f671b6ebde88621e9d4ae9f28595e56fb753685749'
out={'passed':all(checks.values()),'checks':checks,'scope':'dispatch/authorization/frozen-file integrity; no model acceptance'};(R/'data/dispatch_checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));raise SystemExit(not out['passed'])
