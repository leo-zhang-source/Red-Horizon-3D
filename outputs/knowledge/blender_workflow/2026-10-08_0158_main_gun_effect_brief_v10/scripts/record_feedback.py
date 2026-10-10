from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parents[1]
b=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0056_main_gun_seating_v21'
paths=[b/'workfiles/main_seating_l0.blend',b/'reports/L0_HANDOFF.md',b/'reports/L0_VISUAL_REVIEW.md']+[b/('renders/preview/l0/'+n+'.png') for n in ['main_side','main_front','extreme_pose']]+[ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/renders/concept/exterior_proposal.png',ROOT/'outputs/knowledge/blender_workflow/2026-10-08_0051_main_gun_boundary_v08/reports/DECISION.md']
refs=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]
assert refs[0]['sha256']=='40f4ce91f48f5b07a39a784b07d960b57772ec3f443fe56a5d37567bd4b87de6'
def put(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
put(RUN/'data/inputs.json',refs)
put(RUN/'data/state.json',{'role':'A','status':'design_feedback_complete_model_failed','model_operations':False,'viewed':['main_side','main_front','extreme_pose','v09 concept'],'C_status':'visual rejection received; formal report finalized separately by C','next_action':'P issues scoped correction to B using existing P02 boundary and C formal report; C checks new fixed version'})
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][RUN.name]={'title':'A主炮l0低稳落座效果返工要求','status':'complete','version':'v10','source_runs':['2026-10-08_0056_main_gun_seating_v21','2026-10-08_0051_main_gun_boundary_v08'],'primary_outputs':['reports/DESIGN_FEEDBACK.md','data/state.json','data/inputs.json'],'tags':['blender_workflow','A_design','main_gun','P_handoff']};put(p,d)
print('8 references hashed, l0 unchanged; A design feedback only.')
