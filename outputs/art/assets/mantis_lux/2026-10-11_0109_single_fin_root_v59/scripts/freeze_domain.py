"""Post-save metadata conversion only; no Blender import or model execution."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parent.parent
receipt=json.loads((RUN/'data/candidate_receipt.json').read_text());g=json.loads((RUN/'data/candidate_evaluated.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(RUN/receipt['candidate'])==receipt['sha256']
geometry={'vertices':g['vertices'],'triangles':g['triangles']};h=hashlib.sha256(json.dumps(geometry,sort_keys=True,allow_nan=False).encode()).hexdigest()
bearing=receipt['bearing_evaluated_triangle_indices'];free=receipt['free_evaluated_triangle_indices'];assert not set(bearing)&set(free) and set(bearing)|set(free)==set(range(len(g['triangles'])))
domain={'candidate_sha256':receipt['sha256'],'target':receipt['target'],'world_geometry_sha256':h,'triangle_classes':{'bearing':bearing,'free_surface':free},'distance_method':'vertical_upper_envelope','signed_gap_interval_m':[0,0.02],'source_mapping':'data/bearing_domain_pre_save.json','semantic_status':'B classification; C independent review required'}
p=RUN/'data/bearing_domain.json';assert not p.exists(),'Already frozen';p.write_text(json.dumps(domain,ensure_ascii=False,indent=2,allow_nan=False)+'\n');print(str(p),sha(p))
