"""Record A's design boundary and verify cited files; no Blender/model writes."""
from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parents[1]
RUN.joinpath('data').mkdir(exist_ok=True)
base=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19'
paths=[base/'workfiles/main_support_a0.blend',base/'reports/A0_VISUAL_REVIEW.md',base/'reports/SPEC.md']+[base/('renders/preview/a0/'+n+'.png') for n in ['main_side','main_rear','context']]
paths += [ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/renders/concept/exterior_proposal.png']
refs=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]
assert refs[0]['sha256']=='bac771bab4303c49d2a4c140bff93e3da53b7e8fa418ab6f5d7015c9bbca711a'
def put(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
put(RUN/'data/inputs.json',refs)
put(RUN/'data/state.json',{'role':'A','status':'design_boundary_decided_send_P','decision':'reports/DECISION.md','project_stage_ref':'config/blender_workflow_control.json','candidate_verified':refs[0],
 'visual_evidence':'A viewed 3 actual a0 images plus approved v09 concept','decision_scope':'candidate local support/axis arrangement may change; original mounts and approved effects remain protected','model_operations':False,
 'next_action':'P updates precise task/interfaces, B implements, C reviews new fixed version; no user reapproval of existing design'})
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][RUN.name]={'title':'A确认主炮候选支承与轴位调整边界','status':'complete','version':'v08','source_runs':['2026-10-06_2324_design_proposal_v09','2026-10-08_0012_weapon_support_sample_v19'],'primary_outputs':['reports/DECISION.md','data/state.json','data/inputs.json'],'tags':['blender_workflow','design_boundary','main_laser','P_handoff']};put(p,d)
print('7 cited source files verified; a0 SHA matches. A design boundary recorded, no model operation.')
