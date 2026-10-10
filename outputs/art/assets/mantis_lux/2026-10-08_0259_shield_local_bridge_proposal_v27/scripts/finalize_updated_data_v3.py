from pathlib import Path
import json,hashlib
from shapely.geometry import Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());b=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26';P=json.loads((R/'data/updated_proposal_v3.json').read_text());old=json.loads((b/'data/candidate_proposal_v2.json').read_text());pl=P['plates']['B14.shield.inner.1'];original=Polygon(pl['original_polygon']);polys=[Polygon(p['geometry']['boundary'],p['geometry']['holes']) for p in pl['parts']];union=unary_union(polys);gaps=original.difference(union)
def parts(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in parts(c)]
pl['proposed_gaps']=[{'boundary':list(p.exterior.coords),'holes':[list(h.coords) for h in p.interiors]} for p in parts(gaps)];pl['overlap_area']=sum(p.area for p in polys)-union.area;pl['new_union_area']=union.area;pl['area_removed']=gaps.area;pl['outside_original_area']=union.difference(original).area
main=pl['parts'][0];historical={}
for k in ['full_domain_max_second_interface_distance_m','worst_span_vertex','direct_paths','paths_outside_count','missing_area_from_source_piece_union','neighbor_risks','span_bound_method']:
 if k in main:historical[k]=main.pop(k)
main['historical_B26_prebridge_analysis']=historical;main['current_bridge_analysis']='bridge_check_v3.json / metrics_sections_v3.json';main['current_main_internal_holes']=len(main['geometry']['holes'])
D=json.loads((R/'data/bridge_proposal_v3.json').read_text());local=Polygon(D['local_boundary']);zs=[];nths=[q['normal_thickness'] for q in D['surfaces']]
for q in main['source_pieces']:
 outside=Polygon(q['polygon']['boundary'],q['polygon']['holes']).difference(local)
 for piece in parts(outside):
  if piece.area<1e-12:continue
  e=q['plane'];zs.extend(e[0]*v[0]+e[1]*v[1]+e[2]+.25 for v in piece.exterior.coords);nths.append(3/(1+e[0]*e[0]+e[1]*e[1])**.5)
zs.extend(v[2] for q in D['surfaces'] for v in q['bottom_vertices']);main['bottom_range']=[min(zs),max(zs)];main['top_range']=[min(zs)+3,max(zs)+3];main['minimum_normal_thickness_m']=min(nths);main['base_surface_domain_rule']='source_pieces apply only outside local_profile_override.region; bridge_proposal_v3.surfaces inside. Both are proposed numeric armor surfaces, not source modification.'
slot=Polygon(old['plates']['B14.shield.inner.1']['parts'][0]['geometry']['holes'][0]);check={'gap_area_after':gaps.area,'gap_overlap_with_filled_slot':gaps.intersection(slot).area,'new_main_holes':len(main['geometry']['holes']),'new_union_area':union.area,'area_identity_error':original.area-union.area-gaps.area,'status':'current gap inventory recomputed; old per-main analyses explicitly nested as historical'};assert check['gap_overlap_with_filled_slot']<1e-8;assert check['new_main_holes']==0
(R/'data/updated_proposal_final_v3.json').write_text(json.dumps(P,indent=2));(R/'data/gap_inventory_check_v3.json').write_text(json.dumps(check,indent=2));print(json.dumps(check,indent=2))
