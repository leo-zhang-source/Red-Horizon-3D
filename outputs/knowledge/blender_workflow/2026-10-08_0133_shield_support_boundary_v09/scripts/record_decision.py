from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parents[1];(RUN/'data').mkdir(exist_ok=True)
base=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20'
paths=[base/'workfiles/candidate_a4.blend',base/'reports/ALTERNATIVE_SUPPORT_METHOD.md',base/'reports/DELIVERY.md',base/'data/fixed_handoff.json']+[base/('renders/preview/candidate_a4/'+n+'.png') for n in ['hero','shield_detail','root_edge']]
paths += [ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0027_c_surface_stage_review_v01/reports/SURFACE_STAGE_REVIEW.md']
refs=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]
assert refs[0]['sha256']=='2f7f39dfab9de26d6f7d0e58e000984502f9eca17b523c33c6ec8fe081cf88cc'
def put(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
put(RUN/'data/inputs.json',refs)
put(RUN/'data/state.json',{'role':'A','status':'design_boundary_decided','decision':'reports/DECISION.md','model_operations':False,'C_method_review':'requested from real C; P incorporates before releasing precise task','next_action':'P finalizes measurable bounds and independent checks, B implements scoped support method, C checks new fixed candidate','validation':'8 cited inputs hashed; failed A4 SHA matches; A actually viewed 3 images'})
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][RUN.name]={'title':'A确认两块翼盾局部支座的设计边界','status':'complete','version':'v09','source_runs':['2026-10-06_2324_design_proposal_v09','2026-10-08_0012_surface_contact_sample_v20','2026-10-08_0027_c_surface_stage_review_v01'],'primary_outputs':['reports/DECISION.md','data/state.json','data/inputs.json'],'tags':['blender_workflow','design_boundary','shield_support','P_handoff']};put(p,d)
print('8 cited files verified; A4 unchanged. Design boundary only, no modeling.')
