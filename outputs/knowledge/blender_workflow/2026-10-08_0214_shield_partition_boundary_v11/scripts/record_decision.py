from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parents[1]
b=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23'
paths=[b/'reports/METHOD_PROPOSAL.md',b/'data/fixed_handoff.json',b/'data/source_probe.json',ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/reports/DESIGN_PROPOSAL.md',ROOT/'outputs/knowledge/blender_workflow/2026-10-08_0133_shield_support_boundary_v09/reports/DECISION.md']
refs=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]
assert refs[1]['sha256']=='b1e4dd1f4033a3d333c0e6fde39540d73a3f3a822ec3e761fdd8521d6f26daa2'
def put(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
put(RUN/'data/inputs.json',refs);put(RUN/'data/state.json',{'role':'A','status':'bounded_method_proposal_requested','model_operations':False,'supersedes':'A0133 exact two-plate XY/area lock only; other protection retained','C_status':'source review pending','next_action':'P requests B local boundary/partition proposal; A reviews actual effect difference before P model task'})
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());d['runs'][RUN.name]={'title':'A翼盾局部边线与叠接设计边界修订','status':'complete','version':'v11','source_runs':['2026-10-08_0135_shield_source_probe_v23','2026-10-08_0133_shield_support_boundary_v09','2026-10-06_2324_design_proposal_v09'],'primary_outputs':['reports/DECISION.md','data/state.json','data/inputs.json'],'tags':['blender_workflow','A_design','shield_partition','P_handoff']};put(p,d)
print('Five references hashed; frozen v23 handoff matches. No modeling.')
