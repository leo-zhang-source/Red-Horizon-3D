"""Static frozen-data lookup/equality/hashes only; no geometry imports or computation."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());BASE=ROOT/'outputs/art/assets/mantis_lux'
B23=BASE/'2026-10-08_0135_shield_source_probe_v23';B26=BASE/'2026-10-08_0225_shield_partition_proposal_v26';B27=BASE/'2026-10-08_0259_shield_local_bridge_proposal_v27';B37=BASE/'2026-10-08_1755_shield_full_domain_numeric_v37'
C=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_1822_c_shield_atomic_failure_review_v01'
used=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 used.append(p);return json.loads(p.read_text())
def canonical(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
source=load(B23/'data/source_geometry.json');probe=load(B23/'data/source_probe.json');visible=load(B23/'data/visible_domains_v4_root.json');regions=load(B26/'data/source_partitions.json');v1=load(B26/'data/candidate_proposal.json');v2=load(B26/'data/candidate_proposal_v2.json');v3=load(B27/'data/updated_proposal_v3.json');final=load(B27/'data/updated_proposal_final_v3.json');graph=load(B37/'data/graph_B26.root.1.json');audit=load(C/'data/atomic_cell_audit.json')
name='B14.shield.root.1';p1=v1['plates'][name]['parts'][0];p2=v2['plates'][name]['parts'][0];p3=v3['plates'][name]['parts'][0];pf=final['plates'][name]['parts'][0];sp=pf['source_pieces'][4];idx=sp['domain_index'];sid=sp['source']['source_object'];tid=sp['source']['triangle_index'];t=source[sid]['triangles'][tid]
out={'scope':'static saved objects only; equality is structural binary64 JSON equality, not geometric equivalence','source0004':sp,'original_triangle':{'source_object':sid,'triangle_index':tid,'polygon_index':t['polygon_index'],'vertex_indices':t['vertex_indices'],'vertices':[source[sid]['vertices'][i] for i in t['vertex_indices']]},'matching_probe_entries':[q for q in probe[name]['source_pool'] if q['source_object']==sid and q['triangle_index']==tid],'visible_domain_index':idx,'visible_domain':visible[idx],'root_region_summary':[{k:r[k] for k in ['id','domain_indices','area','source_ids']} for r in regions[name]['regions'] if idx in r['domain_indices']],'frozen_outline':pf['geometry'],'saved_stage_equalities':{'v1_v2_sourcepieces':p1['source_pieces']==p2['source_pieces'],'v2_v3_sourcepieces':p2['source_pieces']==p3['source_pieces'],'v3_final_sourcepieces':p3['source_pieces']==pf['source_pieces'],'v1_v2_outline':p1['geometry']==p2['geometry'],'v2_final_outline':p2['geometry']==pf['geometry']},'sourcepieces_canonical_hashes':{k:canonical(p['source_pieces']) for k,p in [('B26_v1',p1),('B26_v2',p2),('B27_v3',p3),('B27_final',pf)]},'graph_source0004':next(q for q in graph['constraints'] if q['id']=='B26.root.1.source.0004'),'C_audit_keys':list(audit),'C_saved_audit':audit}
(R/'data/lineage_saved_extract.json').write_text(json.dumps(out,indent=2)+'\n')
(R/'data/lineage_read_refs.json').write_text(json.dumps([{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in used],indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['C_saved_audit','graph_source0004','root_region_summary']},indent=2))
